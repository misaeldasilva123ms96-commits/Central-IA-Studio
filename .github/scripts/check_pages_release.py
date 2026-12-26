"""Match GitHub metadata against the verified stable-channel Ed25519 files."""
import json
import sys
from pathlib import Path

EXPECTED = {
    "desktop.json": "sha256:9b79c9ec6fbbec209998369a372213660c58eb5bd4ffaf1efa0b7ff9313cb467",
    "desktop.sig": "sha256:f5d3468f9eb5f595efdc4cbd5e9030ca8e121f36fa617482faf45118b42adbaa",
    "studio.json": "sha256:f1754ffc940b795c60801af161636c8a58e6132318a06343fd6cd6ae884579ef",
    "studio.sig": "sha256:144d5ebbff57a17c1210172d12edff0968c724d7aa71965d42b8d38c349e1d38",
}


def validate(release):
    if (release.get("tag_name") != "v0.9.2"
            or release.get("draft") is not False
            or release.get("prerelease") is not False):
        raise ValueError("Expected published v0.9.2 on the stable channel")
    for name, digest in EXPECTED.items():
        matches = [asset for asset in release["assets"] if asset["name"] == name]
        if len(matches) != 1 or matches[0].get("state") != "uploaded" or matches[0].get("digest") != digest:
            raise ValueError(f"Missing or unexpected release asset: {name}")


if __name__ == "__main__":
    validate(json.loads(Path(sys.argv[1]).read_bytes()))
