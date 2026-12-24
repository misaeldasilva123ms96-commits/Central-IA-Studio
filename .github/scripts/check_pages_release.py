"""Match GitHub metadata against the verified stable-channel Ed25519 files."""
import json
import sys
from pathlib import Path

EXPECTED = {
    "desktop.json": "sha256:a7c73925b156617bb89e25325071546bd2ddd4818641e803c525e1422af0e398",
    "desktop.sig": "sha256:1a08ed11144402d794e4d89e61679bc77d3f78c624d4ecdb635afeead6ca8599",
    "studio.json": "sha256:69ccaacd3b920687286da2e8bb1e27263a8ed0d4e23fe140cc96f321be2ae344",
    "studio.sig": "sha256:0c11efcc6e0d91c5e8af04df1b0197070c5f36570cf6bc0deb1a14b645bcca6d",
}


def validate(release):
    if (release.get("tag_name") != "v0.9.1"
            or release.get("draft") is not False
            or release.get("prerelease") is not False):
        raise ValueError("Expected published v0.9.1 on the stable channel")
    for name, digest in EXPECTED.items():
        matches = [asset for asset in release["assets"] if asset["name"] == name]
        if len(matches) != 1 or matches[0].get("state") != "uploaded" or matches[0].get("digest") != digest:
            raise ValueError(f"Missing or unexpected release asset: {name}")


if __name__ == "__main__":
    validate(json.loads(Path(sys.argv[1]).read_bytes()))
