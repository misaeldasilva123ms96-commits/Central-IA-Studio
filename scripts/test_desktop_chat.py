"""Exercise a clean installed desktop service and its real local model on CI."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

import httpx
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.desktop_starter import FILENAME, SHA256


def check_chat(client, secret, model, started):
    if client.get('/api/bootstrap').status_code != 403:
        raise RuntimeError('Bootstrap acessível sem a sessão desktop.')
    client.cookies.set('central_desktop', secret)
    info = client.get('/api/bootstrap').raise_for_status().json()
    if info.get('warning'):
        raise RuntimeError(info['warning'])
    client.headers['x-central-token'] = info['token']
    until = time.monotonic() + 120
    while time.monotonic() < until:
        status = client.get('/api/engine').raise_for_status().json()
        if not status['owned']:
            raise RuntimeError('Motor integrado não iniciou ou encerrou prematuramente.')
        if status['connected']:
            break
        time.sleep(.3)
    else:
        raise TimeoutError('Motor não ficou pronto em 120 segundos.')
    ready = time.monotonic() - started
    if status['kind'] != 'central' or Path(status['active_path']) != model:
        raise RuntimeError('Motor ou modelo diferente do distribuído.')
    engine = psutil.Process(status['pid'])
    if engine.ppid() != info['runtime']['pid']:
        raise RuntimeError('Processo de inferência não pertence ao aplicativo.')
    png = (Path(__file__).resolve().parents[1] / 'frontend/dist/central-mark.png').read_bytes()
    upload = client.post('/api/attachments', params={'name':'studio.png'}, content=png,
                         headers={'Content-Type':'application/octet-stream'}, timeout=40)
    item = upload.raise_for_status().json()
    original = client.get('/api/attachments/' + item['id'] + '/content').raise_for_status()
    if item['kind'] != 'image' or original.content != png:
        raise RuntimeError('O PNG recuperado não corresponde ao original.')
    print('PNG verificado pelo serviço instalado.', flush=True)
    cid = client.post('/api/conversations', json={}).raise_for_status().json()['id']
    prompt = 'Qual é a capital da França? Responda em português com o nome da cidade.'
    request = {'conversation': cid, 'content': prompt,
               'profile': {'temperature': 0, 'max_output': 64}}
    chunks = []
    stats = None
    kind = None
    with client.stream('POST', '/api/generate', json=request) as response:
        response.raise_for_status()
        if not response.headers['content-type'].startswith('text/event-stream'):
            raise RuntimeError('Resposta sem SSE.')
        for line in response.iter_lines():
            if line.startswith('event: '):
                kind = line[7:]
            elif line.startswith('data: '):
                data = json.loads(line[6:])
                if kind == 'error':
                    raise RuntimeError(data['detail'])
                if kind == 'delta':
                    chunks.append(data['content'])
                if kind == 'done':
                    stats = data
    answer = ''.join(chunks)
    if not stats or stats.get('error') or not stats.get('generated_tokens') or not answer.strip():
        raise RuntimeError('Inferência incompleta.')
    if not re.search(r'\bParis\b', answer, re.IGNORECASE):
        raise RuntimeError('Resposta incorreta no teste factual do modelo inicial: ' + answer)
    messages = client.get('/api/conversations/' + cid).raise_for_status().json()
    if messages[-1]['role'] != 'assistant' or messages[-1]['content'] != answer:
        raise RuntimeError('A conversa persistida diverge do streaming.')
    result = {'commit': info['commit'], 'model': model.name, 'sha256': SHA256,
              'png_verified_bytes': len(png), 'prompt': prompt, 'answer': answer, 'deltas': len(chunks),
              'ready_seconds': ready, 'engine_rss_bytes': engine.memory_info().rss,
              'contains_paris': 'paris' in answer.casefold(),
              'stats': {k: stats[k] for k in ('generated_tokens', 'ttft', 'tokens_per_second',
                                             'finish_reason', 'total_elapsed')}}
    return result, engine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--exe', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    folder = Path(os.environ['CENTRAL_DATA_DIR'])
    if not folder.is_absolute() or (folder / 'central.sqlite3').exists():
        raise RuntimeError('O teste exige um perfil novo, isolado e com caminho absoluto.')
    exe = args.exe.resolve(strict=True)
    started = time.monotonic()
    process = subprocess.Popen([exe, '--desktop', '--no-browser'], cwd=exe.parent,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    timer = threading.Timer(150, process.kill)
    timer.start()
    try:
        line = process.stdout.readline().decode('ascii').strip()
        timer.cancel()
        if not re.fullmatch(r'[0-9]{1,5} [0-9a-f]{64}', line):
            raise RuntimeError('Falha na inicialização do serviço desktop.')
        port, secret = line.split()
        with httpx.Client(base_url=f'http://127.0.0.1:{port}', trust_env=False, timeout=150) as client:
            report, engine = check_chat(client, secret, exe.parent / 'starter' / FILENAME, started)
    finally:
        timer.cancel()
        process.stdin.close()
        try:
            process.wait(timeout=45)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise
        process.stdout.close()
    if process.returncode or engine.is_running():
        raise RuntimeError('Falha ao encerrar o serviço ou motor.')
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Inferência desktop e conversa persistida verificadas.')


if __name__ == '__main__':
    main()
