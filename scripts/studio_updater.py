"""Standalone entry point. The desktop parent launches this outside the server Job."""
from pathlib import Path
import ctypes
import json
import os
import re
import subprocess
import sys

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
    target, manifest = load(base, request['generation'], current, request['channel'])
    try:
        bundle.activate(base, request['generation'], manifest, probe)
        launch(target, '--updated')
    except Exception:
        if pointer.exists() and pointer.read_text(encoding='ascii') == request['generation']:
            if previous:
                restore = base/'restore.tmp'
                restore.write_text(previous, encoding='ascii')
                os.replace(restore, pointer)
            else:
                pointer.unlink()
        launch(root)
        raise


if __name__ == '__main__':
    try:
        main(Path(sys.executable).resolve().parent, sys.argv[1])
    except Exception:
        ctypes.windll.user32.MessageBoxW(None, 'Não foi possível validar ou iniciar a atualização. Seus dados foram preservados.', 'Central IA Studio', 16)
        sys.exit(1)
