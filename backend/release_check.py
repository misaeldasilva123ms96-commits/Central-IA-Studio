"""Opt-in release discovery and authenticated staging. Never execute downloaded code."""
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Literal
import shutil
import sqlite3
import tempfile
import time
from contextlib import asynccontextmanager, closing, suppress

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import httpx
from fastapi import APIRouter, Request
from pydantic import BaseModel, StrictBool

from .runtime import build_info

# Pin a reviewed 32-byte Ed25519 public key in source before enabling downloads.
# Never retrieve the trust root from the release, environment or local settings.
PUBLIC_KEY = b''
Channel = Literal['stable', 'experimental']


class Preferences(BaseModel):
    channel: Channel = 'stable'
    automatic: StrictBool = False


def read_preferences(store):
    try:
        return Preferences(**store.get('updates.preferences', {}))
    except (TypeError, ValueError):
        return Preferences()


async def periodic(app):
    while True:
        try:
            await scheduled_check(app.state.store)
        except (sqlite3.Error, TypeError, ValueError):
            # A missed optional check must not break startup or shutdown.
            pass
        await asyncio.sleep(60)


async def scheduled_check(store):
    settings = read_preferences(store)
    if settings.automatic and time.time() >= store.get('updates.next', 0):
        try:
            result = await check(settings.channel)
        except ValueError:
            store.put('updates.next', time.time() + 3600)
        else:
            if settings == read_preferences(store):
                store.put('updates.last', result)
                store.put('updates.next', time.time() + 86400)



@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(periodic(app))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


router = APIRouter(lifespan=lifespan)
REPO = 'misaeldasilva123ms96-commits/Central-IA-Studio'


def candidate(releases, current, experimental):
    choices = []
    for release in releases:
        tag = release.get('tag_name', '')
        match = re.fullmatch(r'v([0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5})', tag)
        if not match or release.get('draft') or (release.get('prerelease') and not experimental):
            continue
        version = tuple(map(int, match[1].split('.')))
        if version <= tuple(map(int, current.split('.'))):
            continue
        name = f'CentralIAStudio-Setup-{match[1]}-x64.exe'
        for asset in release.get('assets', []):
            if (asset.get('name') == name and asset.get('state') == 'uploaded'
                    and type(asset.get('size')) is int and 0 < asset['size'] <= 2**31):
                choices.append((version, dict(tag=tag, size=asset['size'],
                    channel='experimental' if release.get('prerelease') else 'stable',
                    notes=(release.get('body') or '')[:4000],
                    url=f'https://github.com/{REPO}/releases/tag/{tag}')))
    return max(choices, key=lambda item: item[0])[1] if choices else None


@router.post('/api/updates/check')
async def check(channel: Literal['stable', 'experimental'] = 'stable'):
    current = build_info()['version']
    try:
        async with httpx.AsyncClient(timeout=12, trust_env=True, follow_redirects=False) as client:
            response = await client.get(f'https://api.github.com/repos/{REPO}/releases?per_page=100')
            response.raise_for_status()
            releases = response.json()
            update = candidate(releases, current, channel == 'experimental')
    except (ValueError, TypeError, KeyError, AttributeError, httpx.HTTPError):
        raise ValueError('Consulta indisponível. Verifique a conexão e o acesso ao GitHub.') from None
    return {'current': current, 'update': update}


@router.post('/api/updates/preferences')
def preferences(request: Request, value: Preferences):
    store = request.app.state.store
    store.put('updates.preferences', value.model_dump())
    store.put('updates.last', None)
    store.put('updates.next', 0)
    return value


@router.get('/api/updates/status')
def status(request: Request):
    state = request.app.state
    store = state.store
    result = store.get('updates.last')
    current = build_info()['version']
    prepared = store.get('updates.prepared')
    if prepared and prepared.get('channel') == 'experimental' and read_preferences(store).channel != 'experimental':
        prepared = None
    return {
        'trusted': len(PUBLIC_KEY) == 32,
        'preferences': read_preferences(store),
        'last': result if result and result.get('current') == current else None,
        'progress': getattr(state, 'update_progress', None),
        'prepared': prepared if prepared and prepared.get('base') == current else None,
    }


def verify_manifest(raw, signature, tag, channel, current):
    if len(PUBLIC_KEY) != 32:
        raise ValueError('A chave pública de atualização ainda não foi configurada nesta versão.')
    try:
        Ed25519PublicKey.from_public_bytes(PUBLIC_KEY).verify(
            base64.b64decode(signature, validate=True), raw)
        manifest = json.loads(raw)
    except (InvalidSignature, ValueError):
        raise ValueError('Manifesto ou assinatura inválida.') from None
    if not re.fullmatch(r'v[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}', tag):
        raise ValueError('Versão inválida.')
    version = tag[1:]
    name = f'CentralIAStudio-Setup-{version}-x64.exe'
    if (tuple(map(int, version.split('.'))) <= tuple(map(int, current.split('.')))
            or not isinstance(manifest, dict) or manifest.get('repo') != REPO
            or manifest.get('tag') != tag or manifest.get('channel') != channel
            or manifest.get('name') != name or channel not in ('stable', 'experimental')
            or type(manifest.get('size')) is not int or not 0 < manifest['size'] <= 2**31
            or not re.fullmatch('[a-f0-9]{64}', str(manifest.get('sha256', '')))):
        raise ValueError('Pacote incompatível ou versão anterior à permitida.')
    return manifest


async def chunks(client, url, limit):
    for _ in range(4):
        async with client.stream('GET', url, headers={'Accept-Encoding': 'identity'}) as response:
            if response.is_redirect:
                url = response.url.join(response.headers['location'])
                if (url.scheme != 'https' or url.port or url.userinfo or
                        url.host not in ('github.com', 'release-assets.githubusercontent.com',
                                         'objects.githubusercontent.com')):
                    raise ValueError('Origem de atualização não autorizada.')
                continue
            response.raise_for_status()
            if response.status_code != 200 or response.headers.get('content-encoding', 'identity') != 'identity':
                raise ValueError('Resposta inválida do servidor.')
            total = 0
            async for chunk in response.aiter_raw(256 * 1024):
                total += len(chunk)
                if total > limit:
                    raise ValueError('Arquivo maior que o previsto.')
                yield chunk
            return
    raise ValueError('Redirecionamentos em excesso.')


async def stage(client, store, item, current, progress):
    tag = item['tag']
    base = f'https://github.com/{REPO}/releases/download/{tag}/'
    raw = b''.join([part async for part in chunks(client, base+'studio.json', 16384)])
    sig = b''.join([part async for part in chunks(client, base+'studio.sig', 256)])
    manifest = verify_manifest(raw, sig, tag, item['channel'], current)
    total = manifest['size']
    if total != item['size']:
        raise ValueError('Tamanho divergente do manifesto assinado.')
    if shutil.disk_usage(store.directory).free < total + store.path.stat().st_size + 64 * 1024**2:
        raise ValueError('Sem espaço para o instalador e o backup.')
    progress.update(received=0, total=total)
    folder = Path(tempfile.mkdtemp(prefix='studio-update-', dir=store.directory))
    target = folder / manifest['name']
    partial = folder / 'download.part'
    digest = hashlib.sha256()
    try:
        with partial.open('xb') as output:
            async for chunk in chunks(client, base+target.name, total):
                output.write(chunk)
                digest.update(chunk)
                progress['received'] += len(chunk)
            output.flush()
            os.fsync(output.fileno())
        if progress['received'] != total or digest.hexdigest() != manifest['sha256']:
            raise ValueError('Integridade do instalador não confirmada.')
        partial.rename(target)
        record = dict(folder=folder.name, name=target.name, tag=tag, base=current,
                      channel=item['channel'], manifest=raw.decode('utf-8'), signature=sig.decode('ascii'))
        store.put('updates.prepared', record)
        return record
    finally:
        partial.unlink(missing_ok=True)
        with suppress(OSError):
            folder.rmdir()  # empty staging folder on cancellation


@router.post('/api/updates/prepare')
async def prepare(request: Request, tag: str, channel: Channel):
    state = request.app.state
    if len(PUBLIC_KEY) != 32:
        raise ValueError('Download bloqueado até configurar a chave oficial no aplicativo.')
    if getattr(state, 'update_progress', None) is not None:
        raise ValueError('Outra atualização está em preparação.')
    state.update_progress = {}
    try:
        result = await check(channel)
        item = result['update']
        if not item or item['tag'] != tag:
            raise ValueError('A oferta mudou. Consulte as versões novamente.')
        async with httpx.AsyncClient(timeout=45, follow_redirects=False) as client:
            return await stage(client, state.store, item, result['current'], state.update_progress)
    except (OSError, httpx.HTTPError, sqlite3.Error):
        raise ValueError('Falha ao preparar a atualização. Confira a rede e o espaço livre.') from None
    finally:
        state.update_progress = None


def verify_and_backup(store, current):
    record = store.get('updates.prepared')
    if not record or record['base'] != current:
        raise ValueError('Nenhuma atualização preparada para esta versão.')
    if record['channel'] == 'experimental' and read_preferences(store).channel != 'experimental':
        raise ValueError('A atualização preparada pertence ao canal experimental.')
    manifest = verify_manifest(record['manifest'].encode(), record['signature'],
                               record['tag'], record['channel'], current)
    if not re.fullmatch(r'studio-update-[a-z0-9_]+', record['folder']) or record['name'] != manifest['name']:
        raise ValueError('Diretório de atualização inválido.')
    folder = store.directory / record['folder']
    target = folder / manifest['name']
    if (target.is_symlink() or folder.is_symlink() or folder.resolve() != store.directory.resolve()/folder.name
            or not target.is_file() or target.stat().st_size != manifest['size']):
        raise ValueError('O instalador preparado foi alterado.')
    with target.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != manifest['sha256']:
            raise ValueError('O instalador preparado foi alterado.')
    # New, private destination. Never overwrite an existing database.
    backup = Path(tempfile.mkdtemp(prefix='backup-update-', dir=store.directory)) / 'central.sqlite3'
    with store.db() as source, closing(sqlite3.connect(backup)) as dest:
        source.backup(dest)
    with closing(sqlite3.connect(backup.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
            raise ValueError('Falha ao validar o backup.')
    return dict(backup=str(backup), installer=str(target), sha256=manifest['sha256'])


@router.post('/api/updates/backup')
def backup(request: Request):
    try:
        return verify_and_backup(request.app.state.store, build_info()['version'])
    except (OSError, sqlite3.Error):
        raise ValueError('Não foi possível conferir o instalador e criar o backup.') from None
