"""Manual offline ceremony. No implicit generation and no private material on stdout."""
import argparse
from getpass import getpass
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import BestAvailableEncryption, Encoding, PrivateFormat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate-ed25519', type=Path, required=True)
    path = parser.parse_args().generate_ed25519.resolve()
    if path.is_relative_to(Path(__file__).resolve().parents[1]) or path.exists():
        parser.error('Use um arquivo novo fora do projeto em um volume privado criptografado.')
    password = getpass('Frase secreta nova (mínimo de 20 caracteres): ')
    if len(password) < 20 or password != getpass('Repita a frase: '):
        parser.error('Frase curta ou divergente.')
    key = Ed25519PrivateKey.generate()
    with path.open('xb') as stream:
        stream.write(key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8,
                                       BestAvailableEncryption(password.encode())))
    print('Chave pública Ed25519 em hexadecimal:', key.public_key().public_bytes_raw().hex())


if __name__ == '__main__':
    main()
