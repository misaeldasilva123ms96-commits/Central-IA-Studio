"""Match GitHub metadata against the verified stable-channel Ed25519 files."""
import json
import sys
from pathlib import Path

EXPECTED = {
    "desktop.json": "sha256:dc4481f53fca3c33fa3c65db5f9246d20ee62a43ac836a248a548cb49ef0235d",
    "desktop.sig": "sha256:73bd8b62c2b7121c9dab0aa728a76fcef97709e0a435e126a5787e78b41cd4a9",
    "studio.json": "sha256:1e3857595728bf35db43351ee4cd153ea94554469405181c04c03fc08073e60e",
    "studio.sig": "sha256:939ceaf31dc3a8f8d53b7b149e3a66c6a46f5b80f76843c21145160a8b27c313",
}


def validate(release):
    if (release.get("tag_name") != "v0.9.3"
            or release.get("draft") is not False
            or release.get("prerelease") is not False):
        raise ValueError("Expected published v0.9.3 on the stable channel")
    for name, digest in EXPECTED.items():
        matches = [asset for asset in release["assets"] if asset["name"] == name]
        if len(matches) != 1 or matches[0].get("state") != "uploaded" or matches[0].get("digest") != digest:
            raise ValueError(f"Missing or unexpected release asset: {name}")


if __name__ == "__main__":
    validate(json.loads(Path(sys.argv[1]).read_bytes()))
