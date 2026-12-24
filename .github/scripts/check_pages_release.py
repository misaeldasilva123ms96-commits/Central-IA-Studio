"""Match GitHub metadata against the verified stable-channel Ed25519 files."""
import json
import sys
from pathlib import Path

EXPECTED = {
    "desktop.json": "sha256:ba78402dc44f4db0e07dce409e9e889c519b26d6ec79d8dd98934f33c4e1ab2b",
    "desktop.sig": "sha256:12d09472ff67ceee05a4c342d5d23e916f7ad74e84a19c0d4d7b042d42ef8848",
    "studio.json": "sha256:d79efa20926f91195ed9bc45c16fc1456dd405c96570043584375cd16754c2cc",
    "studio.sig": "sha256:9134d7b6205a61937993fc85de1e8d1e221c83d3af30ccde2337ffd15030a24d",
}


def validate(release):
    if (release.get("tag_name") != "v0.9.0"
            or release.get("draft") is not False
            or release.get("prerelease") is not False):
        raise ValueError("Expected published v0.9.0 on the stable channel")
    for name, digest in EXPECTED.items():
        matches = [asset for asset in release["assets"] if asset["name"] == name]
        if len(matches) != 1 or matches[0].get("state") != "uploaded" or matches[0].get("digest") != digest:
            raise ValueError(f"Missing or unexpected release asset: {name}")


if __name__ == "__main__":
    validate(json.loads(Path(sys.argv[1]).read_bytes()))
