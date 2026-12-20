"""Standalone entry point. The desktop parent launches this outside the server Job."""
from pathlib import Path
import ctypes
import json
import os
import re
import subprocess
import sys
import time
import uuid

from backend import update_bundle as bundle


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
            if child.wait(timeout=15):
                raise ValueError('A nova versão encerrou inesperadamente.')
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


def main(root, mode):
    base = locate(root)
    pointer = base/'active.txt'
    current = json.loads((root/'_internal/build-info.json').read_text(encoding='utf-8'))['version']
    previous = pointer.read_text(encoding='ascii') if pointer.exists() else None
    if mode == 'open':
        target, manifest = load(base, previous, current)
        bundle.verify(target, manifest)
        launch(target)
        return
    if mode != 'apply' or (previous and root != base/'versions'/previous/'app'):
        raise ValueError('Versão em uso mudou.')
    ticket = base/'pending.json'
    request = json.loads(ticket.read_bytes())
    ticket.unlink()
    running = []
    try:
        target, manifest = load(base, request['generation'], current, request['channel'])
        bundle.activate(base, request['generation'], manifest, lambda path: running.append(trial(path, manifest)))
    except Exception:
        if running and running[0].poll() is None:
            running[0].terminate()
            running[0].wait(20)
        launch(root, '--recovered')
        raise


if __name__ == '__main__':
    try:
        main(Path(sys.executable).resolve().parent, sys.argv[1])
    except Exception:
        ctypes.windll.user32.MessageBoxW(None, 'Não foi possível validar ou iniciar a atualização. Seus dados foram preservados.', 'Central IA Studio', 16)
        sys.exit(1)
