"""Observe an installed Windows desktop and bind its evidence to the frozen build."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import psutil

WORK = Path('work')
OUT = WORK / 'desktop-output'
STAGE = WORK / 'desktop-stage/CentralIAStudio'
MODEL = 'starter/qwen2.5-0.5b-instruct-q4_k_m.gguf'
SOURCE = ('https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/'
          '9217f5db79a29953eb74d5343926648285ec7e67/' + Path(MODEL).name)
EXPECTED = '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2), encoding='utf-8')


def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def inventory(install):
    components = []
    sizes = {}
    for path in sorted(STAGE.rglob('*')):
        if not path.is_file():
            continue
        name = path.relative_to(STAGE).as_posix()
        sha = digest(path)
        if digest(install / name) != sha:
            raise ValueError('Instalação divergente: ' + name)
        sizes[name] = path.stat().st_size
        components.append({'type': 'file', 'name': name, 'hashes': [{'alg': 'SHA-256', 'content': sha}]})
    if MODEL not in sizes or digest(install / MODEL) != EXPECTED:
        raise ValueError('Modelo inicial ausente ou incorreto')
    runtime = WORK / 'WebView2-x64.exe'
    components.append({'type': 'file', 'name': runtime.name,
                       'hashes': [{'alg': 'SHA-256', 'content': digest(runtime)}]})
    write('SBOM.cdx.json', {'bomFormat': 'CycloneDX', 'specVersion': '1.5', 'version': 1,
                            'metadata': {'component': {'type': 'application', 'name': 'Central IA Studio',
                                                       'version': '0.8.0'}}, 'components': components})
    write('components.json', {'installed_payload_bytes': sum(sizes.values()), 'payload_files_bytes': sizes,
                              'webview2_redistributable_bytes': runtime.stat().st_size,
                              'starter': {'source': SOURCE, 'sha256': EXPECTED, 'license': 'Apache-2.0'}})


def snapshot(root):
    rows = []
    try:
        processes = [root, *root.children(recursive=True)]
    except psutil.NoSuchProcess:
        return rows
    for process in processes:
        try:
            with process.oneshot():
                cpu = process.cpu_times()
                io = process.io_counters()
                rows.append({'pid': process.pid, 'name': process.name(), 'rss': process.memory_info().rss,
                             'cpu_seconds': cpu.user + cpu.system, 'read_bytes': io.read_bytes,
                             'write_bytes': io.write_bytes})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return rows


def smoke(install, attempt):
    marker = Path(os.environ.get('TMP') or os.environ.get('TEMP') or tempfile.gettempdir()) / 'central-desktop-ready.txt'
    if marker.exists():
        raise RuntimeError('Marcador de inicialização preexistente')
    start = time.monotonic()
    child = subprocess.Popen([str(install / 'CentralDesktop.exe'), '--smoke'])
    root = psutil.Process(child.pid)
    samples = []
    ready = None
    while child.poll() is None:
        elapsed = time.monotonic() - start
        if elapsed > 240:
            child.kill()
            child.wait()
            raise TimeoutError('Tempo esgotado na abertura da janela')
        if ready is None and marker.is_file():
            ready = elapsed
        rows = snapshot(root)
        samples.append({'seconds': elapsed, 'processes': rows, 'rss_bytes': sum(r['rss'] for r in rows)})
        time.sleep(.15)
    if child.returncode or ready is None:
        log = marker.with_name('central-desktop-smoke.log')
        if log.is_file():
            print(log.read_text(encoding='utf-8-sig', errors='replace')[-2048:])
        raise RuntimeError(f'Falha na abertura instalada, código {child.returncode}')
    marker.unlink()
    if not any('msedgewebview2' in p['name'].lower() for s in samples for p in s['processes']):
        raise RuntimeError('Processos do WebView2 ausentes da medição')
    write(f'launch-{attempt}.json', {'ready_seconds': ready, 'elapsed_seconds': time.monotonic() - start,
                                     'peak_sampled_rss_bytes': max(s['rss_bytes'] for s in samples),
                                     'samples': samples})
    if attempt == '1':
        inventory(install)


def finalize():
    build = read('BUILD_REPORT.json')
    tests = read('TEST_RESULTS.json')
    desktop = read(OUT / 'desktop-report.json')
    setup = OUT / 'CentralIAStudio-Setup-0.8.0-x64.exe'
    if (build['commit'] != desktop['commit'] or tests['commit'] != desktop['commit']
            or digest(setup) != desktop['sha256'] or not tests['passed']):
        raise ValueError('Divergência entre relatórios e instalador')
    launches = [read(OUT / f'launch-{n}.json') for n in (1, 2)]
    build['desktop'] = dict(desktop, installer_bytes=setup.stat().st_size,
                            installed_payload_bytes=read(OUT / 'components.json')['installed_payload_bytes'])
    tests['desktop'] = desktop
    tests['desktop_chat'] = read(OUT / 'inference.json')
    write('TEST_RESULTS.json', tests)
    write('BUILD_REPORT.json', build)
    write('performance.json', {'host': build['host'], 'commit': desktop['commit'],
                               'launches': [{k: v for k, v in launch.items() if k != 'samples'} for launch in launches],
                               'limitations': ['Windows CI runner, not the target laptop.',
                                               'RSS sums can count shared pages repeatedly.',
                                               '150 ms polling plus collection time. Exited and inaccessible tasks may be missed.',
                                               'CPU and I/O counters are cumulative per PID. Smoke holds for 2s after UI readiness.',
                                               'These are launch observations, not sustained idle measurements.']})


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Apenas CI')
    if sys.argv[1:] == ['finalize']:
        finalize()
    else:
        smoke(Path(sys.argv[1]), sys.argv[2])
