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
                                                       'version': '0.8.2'}}, 'components': components})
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
                mem = process.memory_info()
                try:
                    uss = process.memory_full_info().uss
                except (psutil.AccessDenied, AttributeError, OSError):
                    uss = None
                rows.append({'pid': process.pid, 'created': process.create_time(), 'name': process.name(),
                             'rss': mem.rss, 'private_commit': getattr(mem, 'private', None),
                             'uss': uss, 'shared_rss_estimate': max(0, mem.rss - uss) if uss is not None else None,
                             'cpu_seconds': cpu.user + cpu.system, 'read_bytes': io.read_bytes,
                             'write_bytes': io.write_bytes})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return rows


def smoke(install, attempt):
    with tempfile.TemporaryDirectory(prefix='CentralSmoke-') as folder:
        run_window(install, attempt, Path(folder))
    if attempt == '1':
        inventory(install)


def run_window(install, attempt, folder):
    start = time.monotonic()
    child = subprocess.Popen([str(install / 'CentralDesktop.exe'), '--smoke'],
                             env=dict(os.environ, CENTRAL_SMOKE_OUTPUT=str(folder), CENTRAL_SMOKE_ATTEMPT=attempt))
    root = psutil.Process(child.pid)
    samples, events, observed = [], {}, set()
    while child.poll() is None:
        elapsed = time.monotonic() - start
        if elapsed > 300:
            child.kill()
            child.wait()
            raise TimeoutError('Tempo esgotado no teste da janela')
        for stage in ('ready', 'engine', 'chat'):
            if stage not in events and (folder / stage).exists():
                events[stage] = elapsed
        rows = snapshot(root)
        observed.update((r['pid'], r['created']) for r in rows)
        samples.append({'seconds': elapsed, 'processes': rows, 'rss_bytes': sum(r['rss'] for r in rows),
                        'uss_bytes': sum(r['uss'] or 0 for r in rows),
                        'shared_rss_estimate_bytes': sum(r['shared_rss_estimate'] or 0 for r in rows),
                        'missing_uss': sum(r['uss'] is None for r in rows)})
        time.sleep(.15)
    exit_time = time.monotonic() - start
    if child.returncode or len(events) != 3 or not (folder / 'closing').exists():
        log = folder / 'error.log'
        if log.is_file():
            print(log.read_text(encoding='utf-8-sig', errors='replace')[-2048:])
        raise RuntimeError(f'Falha na abertura instalada, código {child.returncode}')
    remaining = []
    for pid, created in observed:
        try:
            process = psutil.Process(pid)
            if process.create_time() == created:
                remaining.append(process)
        except psutil.NoSuchProcess:
            continue
    _, alive = psutil.wait_procs(remaining, timeout=15)
    if alive:
        raise RuntimeError(f'Processos remanescentes após 15 s: {[p.pid for p in alive]}')
    if not any('msedgewebview2' in p['name'].lower() for s in samples for p in s['processes']):
        raise RuntimeError('Processos do WebView2 ausentes da medição')
    ui = read(folder / 'ui.json')
    idle = next(s for s in samples if s['seconds'] >= events['engine'] + 60 and s['processes'])
    chat = [s for s in samples if events['chat'] <= s['seconds'] <= events['chat'] + ui['chatMs'] / 1000]
    if not chat or idle['seconds'] >= events['chat']:
        raise RuntimeError('Sem amostras de ociosidade ou de inferência')
    # LastWriteTime and time.time() use the same wall-clock domain.
    write(f'launch-{attempt}.json', {'ready_seconds': events['ready'], 'engine_seconds': events['engine'],
                                     'chat_start_seconds': events['chat'], 'elapsed_seconds': exit_time,
                                     'shutdown_tree_seconds': time.time() - (folder / 'closing').stat().st_mtime,
                                     'peak_sampled_rss_bytes': max(s['rss_bytes'] for s in samples),
                                     'idle_after_60s': idle, 'chat_peak_rss_sample': max(chat,key=lambda s: s['rss_bytes']),
                                     'ui': ui, 'samples': samples})


def finalize():
    build = read('BUILD_REPORT.json')
    tests = read('TEST_RESULTS.json')
    desktop = read(OUT / 'desktop-report.json')
    setup = OUT / 'CentralIAStudio-Setup-0.8.2-x64.exe'
    if (build['commit'] != desktop['commit'] or tests['commit'] != desktop['commit']
            or digest(setup) != desktop['sha256'] or not tests['passed']):
        raise ValueError('Divergência entre relatórios e instalador')
    launches = [read(OUT / f'launch-{n}.json') for n in (1, 2)]
    build['desktop'] = dict(desktop, installer_bytes=setup.stat().st_size,
                            installed_payload_bytes=read(OUT / 'components.json')['installed_payload_bytes'])
    tests['desktop'] = desktop
    tests['webview2'] = [launch['ui'] for launch in launches]
    tests['desktop_chat'] = read(OUT / 'inference.json')
    write('TEST_RESULTS.json', tests)
    write('BUILD_REPORT.json', build)
    write('performance.json', {'host': build['host'], 'commit': desktop['commit'],
                               'launches': [{k: v for k, v in launch.items() if k != 'samples'} for launch in launches],
                               'limitations': ['Windows CI runner, not the target laptop.',
                                               'RSS sums can count shared pages repeatedly.',
                                               '150 ms polling plus collection time. Exited and inaccessible tasks may be missed.',
                                               'CPU and I/O counters are cumulative per PID.',
                                               'RSS minus USS estimates non-exclusive resident pages per process. Missing USS is counted.',
                                               'Idle follows 60 seconds with the engine connected. Chat timing includes rendering.']})


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Apenas CI')
    if sys.argv[1:] == ['finalize']:
        finalize()
    else:
        smoke(Path(sys.argv[1]), sys.argv[2])
