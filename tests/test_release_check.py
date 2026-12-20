import asyncio
import base64
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from backend import release_check as updates
from backend.release_check import candidate
from backend.data_paths import migrate
from backend.storage import Store
from backend.app import create_app


def test_only_newer_published_setup_in_selected_channel():
    asset = dict(name='CentralIAStudio-Setup-0.9.0-x64.exe', state='uploaded', size=123)
    row = dict(tag_name='v0.9.0', prerelease=True, assets=[asset])
    assert candidate([row], '0.8.0', False) is None
    assert candidate([row], '0.9.0', True) is None
    assert candidate([row], '0.10.0', True) is None
    assert candidate([dict(row, draft=True)], '0.8.0', True) is None
    assert candidate([dict(row, tag_name='v0.9.0/other')], '0.8.0', True) is None
    assert candidate([row], '0.8.0', True)['size'] == 123


def test_no_trust_root_blocks_download_and_periodic_opt_in_is_persistent(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, 'PUBLIC_KEY', b'')
    with TestClient(create_app(tmp_path)) as client:
        headers = {'X-Central-Token': client.get('/api/bootstrap').json()['token']}
        state = client.get('/api/updates/status').json()
        assert not state['trusted'] and not state['preferences']['automatic']
        assert client.post('/api/updates/prepare?tag=v0.9.0&channel=stable', headers=headers).status_code == 400
        settings = dict(channel='experimental', automatic=True)
        assert client.post('/api/updates/preferences', json=settings, headers=headers).json() == settings
        assert client.get('/api/updates/status').json()['preferences'] == settings
        assert client.post('/api/updates/preferences', json=dict(automatic=False), headers=headers).is_success
    assert not Store(tmp_path).get('updates.preferences')['automatic']


@pytest.fixture
def signed(monkeypatch):
    # Ephemeral key verifies the protocol in isolation. It is never shipped.
    key = Ed25519PrivateKey.generate()
    monkeypatch.setattr(updates, 'PUBLIC_KEY', key.public_key().public_bytes_raw())
    payload = b'test-only-integrity-input'
    item = dict(tag='v0.9.0', channel='stable', size=len(payload))
    raw = json.dumps(dict(**item, repo=updates.REPO, name='CentralIAStudio-Setup-0.9.0-x64.exe',
                          sha256=hashlib.sha256(payload).hexdigest())).encode()
    return item, raw, base64.b64encode(key.sign(raw)), payload


def test_manifest_integrity_channel_and_rollback(signed):
    item, raw, signature, payload = signed
    assert updates.verify_manifest(raw, signature, item['tag'], 'stable', '0.8.0')['size'] == len(payload)
    for body, sig, tag, channel, current in [
        (raw+b' ', signature, item['tag'], 'stable', '0.8.0'),
        (raw, b'invalid', item['tag'], 'stable', '0.8.0'),
        (raw, signature, 'v0.9.1', 'stable', '0.8.0'),
        (raw, signature, item['tag'], 'experimental', '0.8.0'),
        (raw, signature, item['tag'], 'stable', '0.9.0'),
        (raw, signature, item['tag'], 'stable', '1.0.0'),
    ]:
        with pytest.raises(ValueError):
            updates.verify_manifest(body, sig, tag, channel, current)


def stream(data):
    class Data(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield data
    return httpx.Response(200, stream=Data())


@pytest.mark.parametrize('fault', [None, 'corrupted', 'interrupted', 'redirect'])
def test_atomic_stage_and_revalidation_before_backup(tmp_path, signed, fault):
    item, raw, signature, payload = signed
    store = Store(tmp_path)
    store.put('test', 'preservar')
    progress = {}

    def handle(request):
        if request.url.path.endswith('.json'):
            return stream(raw)
        if request.url.path.endswith('.sig'):
            return stream(signature)
        if fault == 'redirect':
            return httpx.Response(302, headers={'Location': 'https://untrusted.invalid/'})
        if fault == 'interrupted':
            return stream(payload[:-1])
        if fault == 'corrupted':
            return stream(b'X'+payload[1:])
        return stream(payload)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            return await updates.stage(client, store, item, '0.8.0', progress)

    if fault:
        with pytest.raises(ValueError):
            asyncio.run(run())
        assert not store.get('updates.prepared')
        assert not list(tmp_path.rglob('*.exe'))
        assert not list(tmp_path.rglob('*.part'))
        return
    record = asyncio.run(run())
    assert progress['received'] == progress['total'] == len(payload)
    result = updates.verify_and_backup(Store(tmp_path), '0.8.0')
    with closing(sqlite3.connect(result['backup'])) as db:
        assert db.execute('SELECT value FROM settings WHERE key="test"').fetchone()[0] == '"preservar"'
    store.put('test', 'posterior')
    recovered = tmp_path/'restaurado com espaços'
    source = Path(result['backup']).parent
    assert migrate(source, recovered)['source_preserved']
    assert Store(recovered).get('test') == 'preservar'
    assert store.get('test') == 'posterior'
    with pytest.raises(ValueError):
        migrate(source, recovered)
    (tmp_path / record['folder'] / record['name']).write_bytes(b'X'+payload[1:])
    with pytest.raises(ValueError):
        updates.verify_and_backup(store, '0.8.0')


def test_daily_check_uses_saved_channel_without_downloading(tmp_path, monkeypatch):
    import time
    store = Store(tmp_path)
    store.put('updates.preferences', dict(automatic=True, channel='experimental'))
    channels = []

    async def check(channel):
        channels.append(channel)
        return {'current': updates.build_info()['version'], 'update': None}

    monkeypatch.setattr(updates, 'check', check)
    start = time.time()
    with TestClient(create_app(tmp_path)) as client:
        assert client.get('/api/updates/status').json()['last'] is not None
    assert store.get('updates.next') >= start + 86400
    with TestClient(create_app(tmp_path)):
        pass
    assert channels == ['experimental']
    assert not store.get('updates.prepared')


def test_reminder_survives_port_and_profile_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, 'build_info', lambda: {'version': '0.8.0'})
    with TestClient(create_app(tmp_path)) as client:
        headers = {'X-Central-Token': client.get('/api/bootstrap').json()['token']}
        assert client.post('/api/updates/dismiss?tag=v0.8.1').status_code == 403
        assert client.post('/api/updates/dismiss?tag=v0.8.1', headers=headers).is_success
    store = Store(tmp_path)
    store.put('updates.target', 'v0.8.0')
    with TestClient(create_app(tmp_path)) as client:
        state = client.get('/api/updates/status').json()
        assert state['deferred']['tag'] == 'v0.8.1'
        assert state['deferred']['until'] > updates.time.time() + 86000
        assert state['completed'] == '0.8.0'
        headers = {'X-Central-Token': client.get('/api/bootstrap').json()['token']}
        assert client.post('/api/updates/dismiss?tag=v0.8.0', headers=headers).is_success
        assert client.get('/api/updates/status').json()['completed'] is None
