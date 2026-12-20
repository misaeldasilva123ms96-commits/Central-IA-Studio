"""Create component archives from a complete Desktop stage, without private keys."""
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.update_bundle import REPO, describe, safe, version


def pack(root, target, channel):
    build = json.loads((root/'_internal/build-info.json').read_text(encoding='utf-8'))
    tag = 'v'+build['version']
    version(tag)
    target.mkdir(parents=True, exist_ok=True)
    groups = {}
    for path in sorted(root.rglob('*')):
        if not path.is_file():
            continue
        name = safe(path.relative_to(root).as_posix())
        info = describe(path)
        group = 'app'
        if name.startswith(('starter/', 'engine/', '_internal/media/', 'runtimes/')):
            group = 'component-'+info['sha256'] if info['size'] >= 1024**2 else 'support'
        groups.setdefault(group, {})[name] = info
    parts = []
    for group, files in groups.items():
        archive = target/('studio-'+group+'.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for name in files:
                z.write(root/name, name)
        parts.append(dict(name=archive.name,files=files,**describe(archive)))
    raw = json.dumps(dict(format=1,repo=REPO,tag=tag,channel=channel,parts=parts,
                          commit=build['commit'],schema=build['schema']),sort_keys=True).encode()
    with (target/'desktop.json').open('xb') as out:
        out.write(raw)
    return raw


if __name__ == '__main__':
    pack(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
