"""Offline release engineering only. Publish nothing and never create a key."""
import argparse
import base64
from getpass import getpass
import hashlib
import json
from pathlib import Path
import re
import sys

from cryptography.hazmat.primitives.serialization import load_pem_private_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.release_check import PUBLIC_KEY, REPO
from backend.update_bundle import authenticated, describe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('setup', type=Path)
    parser.add_argument('key', type=Path, help='Encrypted Ed25519 PEM outside the project')
    parser.add_argument('channel', choices=['stable', 'experimental'])
    parser.add_argument('--passphrase-stdin', action='store_true')
    args = parser.parse_args()
    desktop = args.setup.with_name('desktop.json')
    name = args.setup.name
    match = re.fullmatch(r'CentralIAStudio-Setup-([0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5})-x64\.exe', name)
    if not PUBLIC_KEY or not match:
        parser.error('Configure the official public key and select a versioned Setup first.')
    if args.key.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error('Signing keys must remain outside the source tree.')
    password = (sys.stdin.buffer.readline().rstrip(b'\r\n') if args.passphrase_stdin
                else getpass('Senha da chave: ').encode())
    key = load_pem_private_key(args.key.read_bytes(), password)
    if not isinstance(key, Ed25519PrivateKey) or key.public_key().public_bytes_raw() != PUBLIC_KEY:
        parser.error('Key does not match pinned release key.')
    contents = desktop.read_bytes()
    signature = base64.b64encode(key.sign(contents))
    manifest = authenticated(contents, signature, PUBLIC_KEY, '0.0.0', args.channel, 'v'+match[1])
    for part in manifest['parts']:
        if describe(desktop.with_name(part['name'])) != {k: part[k] for k in ('sha256','size')}:
            parser.error('Archive does not match manifest.')
    with desktop.with_suffix('.sig').open('xb') as file:
        file.write(signature)
    with args.setup.open('rb') as file:
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
    raw = json.dumps(dict(repo=REPO, tag='v'+match[1], name=name, channel=args.channel,
                          size=args.setup.stat().st_size, sha256=digest), sort_keys=True).encode()
    with args.setup.with_name('studio.json').open('xb') as file:
        file.write(raw)
    with args.setup.with_name('studio.sig').open('xb') as file:
        file.write(base64.b64encode(key.sign(raw)))


if __name__ == '__main__':
    main()
