"""Standalone entry point. The desktop parent launches this outside the server Job."""
from pathlib import Path
import ctypes
import json
import os
import re
import sqlite3
from contextlib import closing
import subprocess
import sys
import time
import uuid

from backend import update_bundle as bundle
from backend.data_paths import DataLock


def locate(root):
    if root.name == 'app' and root.parent.parent.name == 'versions':
        return root.parents[2]
    return root


def load(base, generation, current, required_channel=None):
    if not re.fullmatch(r'gen-[a-z0-9_]{8,32}', generation):
        raise ValueError('Identificador inválido.')
    folder = base/'versions'/generation
    if folder.resolve() != folder or (folder/'app').resolve() != folder/'app':
        raise ValueError('Destino inválido.')
    raw = (folder/'desktop.json').read_bytes()
    info = json.loads(raw)
    sig = (folder/'desktop.sig').read_bytes()
    manifest = bundle.authenticated(raw, sig, bundle.PUBLIC_KEY, current,
                                    required_channel or info['channel'], info['tag'])
    return folder/'app', manifest


def launch(root, *args):
    return subprocess.Popen([str(root/'CentralDesktop.exe'), *args], cwd=root)


def probe(root):
    child = launch(root, '--verify-install')
    try:
        if child.wait(timeout=300):
            raise ValueError('Teste do Studio falhou.')
    except subprocess.TimeoutExpired:
        child.terminate()
        child.wait(20)
        raise


def trial(root, manifest):
    """Keep the previous pointer until the real window survives startup."""
    probe(root)
    bundle.verify(root, manifest)
    nonce = uuid.uuid4().hex
    marker = root.parent / ('ready-' + nonce)
    child = launch(root, '--updated', nonce)
    try:
        deadline = time.monotonic() + 150
        while not marker.is_file():
            if child.poll() is not None or time.monotonic() >= deadline:
                raise ValueError('A nova janela não iniciou.')
            time.sleep(.25)
        try:
            child.wait(timeout=15)
            raise ValueError('A nova versão encerrou durante a confirmação.')
        except subprocess.TimeoutExpired:
            pass
        return child
    except Exception:
        if child.poll() is None:
            child.terminate()
            child.wait(20)
        raise
    finally:
        marker.unlink(missing_ok=True)


def compatible(directory, schema):
    """Never let an older build modify a migrated or damaged database."""
    db = directory / 'central.sqlite3'
    if not db.is_file() or db.resolve() != db:
        return False
    try:
        with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as conn:
            return (conn.execute('PRAGMA user_version').fetchone()[0] == schema
                    and conn.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
                    and conn.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name IN ('settings','conversations','messages')").fetchone()[0] == 3)
    except sqlite3.Error:
        return False


def wait_for_shutdown(directory, timeout=45):
    """The WebView may exit several seconds before its backend releases SQLite."""
    deadline = time.monotonic() + timeout
    while True:
        if not directory.is_dir() or directory.resolve() != directory:
            raise ValueError('Pasta de dados inválida para recuperação.')
        try:
            with DataLock(directory):
                return
        except ValueError as exc:
            if not isinstance(exc.__cause__, OSError):
                raise
            if time.monotonic() >= deadline:
                raise ValueError('A pasta de dados continua em uso. Aguarde o encerramento antes de reabrir.') from exc
            time.sleep(.25)


def recover(root, base, previous, schema):
    pointer = base / 'active.txt'
    if (pointer.read_text(encoding='ascii') if pointer.exists() else None) != previous:
        raise ValueError('A versão ativa mudou durante a recuperação.')
    directory = Path(os.environ.get('CENTRAL_DATA_DIR') or
                     Path(os.environ['LOCALAPPDATA']) / 'CentralIAStudio').expanduser().resolve()
    wait_for_shutdown(directory)
    if not compatible(directory, schema):
        raise ValueError('Base incompatível. Preserve a origem e restaure uma cópia do backup.')
    if previous:
        target, manifest = load(base, previous, '0.0.0')
        if target != root:
            raise ValueError('Destino de recuperação divergente.')
        bundle.verify(target, manifest)
    launch(root, '--recovered')


def main(root, mode):
    base = locate(root)
    pointer = base/'active.txt'
    build = json.loads((root/'_internal/build-info.json').read_text(encoding='utf-8'))
    current = build['version']
    previous = pointer.read_text(encoding='ascii') if pointer.exists() else None
    if mode == 'open':
        target, manifest = load(base, previous, current)
        bundle.verify(target, manifest)
        launch(target)
        return
    if mode != 'apply' or (previous and root != base/'versions'/previous/'app'):
        raise ValueError('Versão em uso mudou.')
    ticket = base/'pending.json'
    running = []
    try:
        request = json.loads(ticket.read_bytes())
        ticket.unlink()
        target, manifest = load(base, request['generation'], current, request['channel'])
        bundle.activate(base, request['generation'], manifest, lambda path: running.append(trial(path, manifest)))
    except Exception:
        if running and running[0].poll() is None:
            running[0].terminate()
            running[0].wait(20)
        recover(root, base, previous, build['schema'])
        raise


if __name__ == '__main__':
    try:
        main(Path(sys.executable).resolve().parent, sys.argv[1])
    except Exception:
        ctypes.windll.user32.MessageBoxW(None, 'Não foi possível validar ou iniciar a atualização. Se a versão anterior não abrir, mantenha a base e consulte o guia de recuperação do backup-update no manual.', 'Central IA Studio', 16)
        sys.exit(1)
