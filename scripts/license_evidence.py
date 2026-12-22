"""Record evidence for each installed dependency. Missing notices require review."""
from importlib import metadata
from pathlib import Path
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
evidence = []
texts = []
pattern = re.compile(r'^(licen[cs]e|copying|notice|copyright|authors|third.party)', re.I)


def record(source, name, version, files, installed=True):
    notices = []
    for path in sorted(files):
        if not path.is_file() or not pattern.match(path.name):
            continue
        raw = path.read_bytes()
        if not raw.strip() or b'\0' in raw:
            continue
        notices.append(dict(file=path.name, sha256=hashlib.sha256(raw).hexdigest()))
        texts.append(f'{source} {name} {version} / {path.name}\n'+raw.decode('utf8', 'replace'))
    evidence.append(dict(source=source, name=name, version=version, notices=notices,
                         status=('not-installed' if not installed else
                                 'evidence' if notices else 'review')))


def generate(out):
    runtime = Path(sys.base_prefix)/'LICENSE.txt'
    if not runtime.is_file():
        raise ValueError('Licença da distribuição CPython ausente')
    record('runtime', 'CPython', sys.version.split()[0], [runtime])
    for dist in sorted(metadata.distributions(), key=lambda d:d.metadata['Name'].lower()):
        files = [dist.locate_file(f) for f in dist.files or []
                 if '.dist-info/' in str(f) and '..' not in f.parts]
        record('PyPI', dist.metadata['Name'], dist.version, files)
    lock = json.loads((ROOT/'frontend/package-lock.json').read_bytes())
    for key, pkg in lock['packages'].items():
        if not key:
            continue
        folder = (ROOT/'frontend'/key).resolve()
        if not folder.is_relative_to((ROOT/'frontend/node_modules').resolve()):
            raise ValueError('Caminho npm inesperado')
        if folder.is_dir() and json.loads((folder/'package.json').read_bytes())['version'] != pkg['version']:
            raise ValueError('Versão npm divergente '+key)
        record('npm', key, pkg['version'], folder.glob('*'), folder.is_dir())
    out.mkdir(exist_ok=True, parents=True)
    (out/'dependency-evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
    (out/'THIRD_PARTY_RUNTIME.txt').write_text('\n\n'.join(texts),encoding='utf8')
    print(len(evidence), 'entries', [r['name'] for r in evidence if r['status']=='review'])


if __name__ == '__main__':
    generate(ROOT/'work/license-evidence')
