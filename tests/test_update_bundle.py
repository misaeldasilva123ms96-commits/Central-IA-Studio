import asyncio
import base64
import json
from pathlib import Path
import shutil

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from backend import update_bundle as bundle, release_check as updates
from scripts.pack_update import pack


def fixture(root, number):
    for name in bundle.REQUIRED:
        path = root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(number.encode())
    (root/'_internal/build-info.json').write_text(json.dumps(dict(
        version=number, schema=1, commit='b'*40)))
    (root/'starter').mkdir()
    (root/'starter/test.gguf').write_bytes(b'x'*1048576)


@pytest.mark.parametrize('fault', ['full','delta','disconnect','tamper','signature','truncated','disk','probe','locked','restart'])
def test_generation(tmp_path, monkeypatch, fault):
    old, new, feed = [tmp_path/n for n in ('old','new','feed')]
    fixture(old,'0.8.1')
    fixture(new,'0.8.2')
    if fault == 'full':
        (old/'starter/test.gguf').write_bytes(b'corrupt')
    raw = pack(new, feed, 'experimental')
    key = Ed25519PrivateKey.generate()
    monkeypatch.setattr(updates, 'PUBLIC_KEY', key.public_key().public_bytes_raw())
    signature = base64.b64encode(key.sign(raw))
    (feed/'desktop.sig').write_bytes(signature if fault!='signature' else b'x')
    requested = []

    class Stream(httpx.AsyncByteStream):
        async def __aiter__(self):
            if fault == 'disconnect' and self.name.endswith('.zip'):
                yield self.data[:16]
                raise httpx.ReadError('connection lost')
            yield self.data

    def respond(request):
        assert request.url.host == 'github.com'
        name = Path(request.url.path).name
        requested.append(name)
        stream = Stream()
        stream.name = name
        stream.data = (feed/name).read_bytes()
        if name.endswith('.zip'):
            if fault == 'tamper':
                stream.data = b'X'+stream.data[1:]
            if fault == 'truncated':
                stream.data = stream.data[:-1]
        return httpx.Response(200, stream=stream)

    async def stage():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            item = dict(tag='v0.8.2',channel='experimental')
            await updates.authenticate_offer(client,item,'0.8.1',old)
            assert item['authenticated'] and item['download'] > 0
            assert not any(n.endswith('.zip') for n in requested)
            progress = {}
            result = await updates.desktop_stage(client,old,old,item,'0.8.1',progress)
            assert item['download'] == progress['received'] == progress['total']
            return result

    if fault == 'disk':
        monkeypatch.setattr(shutil,'disk_usage',lambda path: type('Disk',(),dict(free=0)))
    pointer = old/'active.txt'
    if fault == 'disconnect':
        with pytest.raises(httpx.ReadError):
            asyncio.run(stage())
        assert not pointer.exists() and not list((old/'versions').glob('gen-*'))
        requested.clear()
        fault = 'delta'
    if fault in ('signature','tamper','truncated','disk'):
        with pytest.raises(ValueError):
            asyncio.run(stage())
        assert not pointer.exists()
        return
    generation = asyncio.run(stage())
    assert any(n.startswith('studio-component') for n in requested) == (fault=='full')
    m = bundle.authenticated(raw,signature,updates.PUBLIC_KEY,'0.8.1','experimental','v0.8.2')
    for v,c in [('0.8.3','experimental'),('0.8.2','experimental'),('0.8.1','stable')]:
        with pytest.raises(ValueError):
            bundle.authenticated(raw,signature,updates.PUBLIC_KEY,v,c,'v0.8.2')
    if fault == 'restart':
        assert not pointer.exists()
        (old/'versions'/generation/'app/CentralDesktop.exe').write_bytes(b'bad')
        with pytest.raises(ValueError):
            bundle.activate(old,generation,m,lambda _:pytest.fail('tampered'))
        return
    def probe(path):
        assert not pointer.exists()
        if fault == 'probe':
            raise RuntimeError()
    if fault == 'locked':
        def locked(*args):
            raise PermissionError()
        monkeypatch.setattr(bundle.os,'replace',locked)
    if fault in ('probe','locked'):
        with pytest.raises((RuntimeError,PermissionError)):
            bundle.activate(old,generation,m,probe)
        assert not pointer.exists()
    else:
        bundle.activate(old,generation,m,probe)
        assert pointer.read_text() == generation
    assert (old/'CentralDesktop.exe').read_bytes()==b'0.8.1'


@pytest.mark.parametrize('name', ['../x','/absolute','C:/evil','foo:ads','aux.txt','./x','dir\\file','.. /x'])
def test_unsafe_path(name):
    with pytest.raises(ValueError):
        bundle.safe(name)

@pytest.mark.parametrize('failure', ['early', 'late', 'clean_exit', 'healthy'])
def test_real_window_trial(tmp_path, monkeypatch, failure):
    from scripts import studio_updater as worker
    root = tmp_path/'app'
    root.mkdir()
    class Window:
        def poll(self):
            return 0 if failure == 'clean_exit' else 1 if failure in ('early', 'late') else None

        def wait(self, timeout):
            assert timeout == 15
            if failure == 'healthy':
                raise worker.subprocess.TimeoutExpired('window', timeout)
            return 0 if failure == 'clean_exit' else 1

        def terminate(self):
            pass

    def launch(folder, arg, nonce):
        assert arg == '--updated'
        if failure != 'early':
            (folder.parent/('ready-'+nonce)).touch()
        return Window()

    monkeypatch.setattr(worker, 'launch', launch)
    monkeypatch.setattr(worker, 'probe', lambda path: None)
    monkeypatch.setattr(bundle, 'verify', lambda path, manifest: None)
    if failure == 'healthy':
        assert isinstance(worker.trial(root, {}), Window)
    else:
        with pytest.raises(ValueError):
            worker.trial(root, {})
    assert not list(tmp_path.glob('ready-*'))
