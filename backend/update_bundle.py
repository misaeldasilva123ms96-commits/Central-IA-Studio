"""Signed Desktop generations. Only the active pointer changes during activation."""
import base64
import hashlib
import json
from pathlib import Path, PureWindowsPath
import os
import re
import shutil
import tempfile
import zipfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

REPO = 'misaeldasilva123ms96-commits/Central-IA-Studio'
PUBLIC_KEY = bytes.fromhex('3bbae951a5fc5d7289132f745dd0e78f50004696372d183b737e67e6ae20498c')
REVOKED = ()
REQUIRED = {'CentralDesktop.exe', 'CentralIAStudio.exe', 'StudioUpdate.exe', '_internal/build-info.json'}


def version(tag):
    if not re.fullmatch(r'v(?:0|[1-9]\d{0,4})(?:\.(?:0|[1-9]\d{0,4})){2}', tag, re.ASCII):
        raise ValueError('Versão inválida.')
    return tuple(map(int, tag[1:].split('.')))


def describe(path):
    with path.open('rb') as stream:
        return dict(size=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def safe(name):
    p = PureWindowsPath(name)
    if (not p.parts or p.anchor or p.as_posix() != name or ':' in name or
            any(s == '..' or s.rstrip(' .') != s or PureWindowsPath(s).is_reserved() for s in p.parts)):
        raise ValueError('Caminho de atualização inválido.')
    return name


def authenticated(raw, signature, key, current, channel, tag):
    if len(key) != 32 or hashlib.sha256(key).hexdigest() in REVOKED:
        raise ValueError('Chave de atualização indisponível.')
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(signature, validate=True), raw)
        m = json.loads(raw)
        if (m['format'] != 1 or m['repo'] != REPO or m['tag'] != tag or
                m['channel'] != channel or channel not in ('stable', 'experimental') or
                version(tag) <= version('v'+current) or m['schema'] != 1):
            raise ValueError
        seen = set()
        files = set()
        for part in m['parts']:
            if not re.fullmatch(r'studio-[a-z0-9-]+\.zip', part['name']) or part['name'] in seen:
                raise ValueError
            seen.add(part['name'])
            for item in [part, *part['files'].values()]:
                if (type(item['size']) is not int or not 0 <= item['size'] <= 2**31 or
                        not re.fullmatch('[a-f0-9]{64}', item['sha256'])):
                    raise ValueError
            for name in part['files']:
                if safe(name).casefold() in files:
                    raise ValueError
                files.add(name.casefold())
        if not REQUIRED.issubset(inventory(m)):
            raise ValueError
        return m
    except (InvalidSignature, KeyError, AttributeError, TypeError, ValueError):
        raise ValueError('Assinatura, canal, versão ou arquivos inválidos.') from None


def inventory(m):
    return {name: info for part in m['parts'] for name, info in part['files'].items()}


def matches(root, name, info):
    p = root/name
    return (p.is_file() and p.resolve() == root.resolve()/name and
            p.stat().st_size == info['size'] and describe(p) == info)


def verify(root, manifest):
    files = inventory(manifest)
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if actual != set(files) or not all(matches(root, n, d) for n, d in files.items()):
        raise ValueError('A versão preparada foi alterada.')
    build = json.loads((root/'_internal/build-info.json').read_text(encoding='utf-8'))
    if ('v'+build['version'] != manifest['tag'] or build['schema'] != manifest['schema']
            or build['commit'] != manifest['commit']):
        raise ValueError('Compilação incompatível.')


def unpack(archive, part, dest):
    if describe(archive) != {k: part[k] for k in ('size','sha256')}:
        raise ValueError('Pacote alterado ou incompleto.')
    with zipfile.ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted(part['files']):
            raise ValueError('Conteúdo inesperado.')
        for name, info in part['files'].items():
            if z.getinfo(name).file_size != info['size']:
                raise ValueError('Tamanho inválido.')
            target = dest/safe(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, target.open('xb') as out:
                shutil.copyfileobj(src, out, 1024*1024)


def reusable(source, part):
    return all(matches(source, n, d) for n,d in part['files'].items())


def reuse(source, part, dest):
    for name in part['files']:
        target = dest/safe(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        with (source/name).open('rb') as src, target.open('xb') as out:
            shutil.copyfileobj(src, out, 1024*1024)


def activate(base, generation, manifest, probe):
    folder = base/'versions'/generation/'app'
    verify(folder, manifest)
    probe(folder)
    verify(folder, manifest)
    with tempfile.NamedTemporaryFile(dir=base, delete=False) as f:
        f.write(generation.encode('ascii'))
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, base/'active.txt')
