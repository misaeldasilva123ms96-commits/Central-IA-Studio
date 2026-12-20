"""Check the installed helper on an empty, isolated, non-ASCII CI profile without downloads."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys


def check(service, data, library):
    if data.exists() or library.exists():
        raise ValueError('O teste precisa de pastas novas.')
    run = subprocess.run(
        [service, '--setup-library'], input=f'{library}\n\n'.encode(),
        capture_output=True, timeout=120,
        env=dict(os.environ, CENTRAL_DATA_DIR=str(data), PYTHONIOENCODING='utf-8'))
    if run.returncode or b'100|' not in run.stdout:
        raise RuntimeError('Falha no assistente de biblioteca: ' + run.stdout.decode('utf-8', 'replace')[-256:])
    with sqlite3.connect((data/'central.sqlite3').resolve().as_uri()+'?mode=ro', uri=True) as db:
        saved = dict(db.execute('SELECT key,value FROM settings'))
        assert Path(json.loads(saved['starter_library'])) == library
        assert Path(json.loads(saved['media_settings'])['models_directory']) == library
        assert db.execute('pragma integrity_check').fetchone() == ('ok',)
    assert library.is_dir()


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Teste exclusivo de CI')
    check(Path(sys.argv[1]), Path(os.environ['CENTRAL_DATA_DIR']),
          Path(os.environ['RUNNER_TEMP'])/'Modelos de geração')
