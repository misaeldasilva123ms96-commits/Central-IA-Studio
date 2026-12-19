"""Bateria reproduzível com conversas sintéticas e modelo treinado no Central Engine."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time

import httpx
import psutil


CASES = [
    ('geral', 'Qual é o maior planeta do Sistema Solar? Responda apenas com o nome.', 'Júpiter'),
    ('geral', 'Em qual continente fica o Chile? Responda apenas com o continente.', 'América do Sul'),
    ('cálculo', 'Quanto é 17 + 26? Responda apenas com o número.', '43'),
    ('cálculo', 'Um café custa 7 reais. Comprei três e paguei com 50 reais. Qual o troco? Responda apenas com o número.', '29'),
    ('interpretação', 'Rita chegou antes de João. João chegou antes de Lia. Quem chegou por último? Responda apenas com o nome.', 'Lia'),
    ('interpretação', 'O trem de sexta foi cancelado e a passagem de Bia foi remarcada para domingo. Em qual dia Bia viajará? Responda apenas com o dia.', 'domingo'),
    ('resumo', 'Resuma em uma frase de até 20 palavras: A biblioteca do bairro fechará na terça-feira para pintura. O atendimento voltará na quinta-feira, no horário habitual.', None),
    ('redação', 'Escreva em português um convite educado de duas frases para uma reunião na sexta-feira às 14h. Peça confirmação de presença.', None),
    ('instrução', 'Responda exatamente com a palavra AZUL em letras maiúsculas, sem pontuação.', 'AZUL'),
    ('instrução', 'Ordene os números 7, 2 e 5 em ordem crescente. Use somente dígitos separados por vírgulas, sem espaços.', '2,5,7'),
    ('conversa', 'Minha bicicleta é verde. Responda apenas OK.', 'OK'),
    ('conversa', 'De que cor é a minha bicicleta? Responda apenas com a cor.', 'verde'),
]


def run(client):
    info = client.get('/api/bootstrap').raise_for_status().json()
    client.headers['x-central-token'] = info['token']
    for _ in range(200):
        status = client.get('/api/engine').raise_for_status().json()
        if status['connected'] and status['owned'] and status['kind'] == 'central':
            break
        time.sleep(.2)
    else:
        raise RuntimeError('Motor indisponível')
    model = Path(status['active_path'])
    with model.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    results = []
    profile = {'temperature': 0, 'max_output': 128}
    for i, (category, question, reference) in enumerate(CASES):
        if i == 0 or category != 'conversa' or CASES[i-1][0] != category:
            cid = client.post('/api/conversations', json={}).raise_for_status().json()['id']
        payload = {'conversation': cid, 'content': question, 'auto_skills': False, 'profile': profile}
        response = client.post('/api/generate', json=payload).raise_for_status()
        stats = None
        answer = ''
        for line in response.iter_lines():
            if line.startswith('event: '):
                event = line[7:]
            if line.startswith('data: '):
                data = json.loads(line[6:])
                if event == 'delta':
                    answer += data['content']
                elif event == 'done':
                    stats = data
                elif event == 'error':
                    raise RuntimeError(data['detail'])
        if not stats or stats['error'] or not stats['generated_tokens']:
            raise RuntimeError('Geração incompleta')
        exact = None
        if reference is not None:
            if category == 'instrução':
                exact = answer.strip() == reference
            else:
                exact = answer.strip().rstrip('.!').casefold() == reference.casefold()
        results.append(dict(category=category, question=question, answer=answer,
                            reference=reference, exact=exact, tokens=stats['generated_tokens'],
                            ttft=stats['ttft'], seconds=stats['total_elapsed'],
                            rss_bytes=psutil.Process(status['pid']).memory_info().rss))
        print(i, exact, answer[:95], flush=True)
    return dict(model=model.name, sha256=digest, profile=profile, cases=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('launcher', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    launcher = args.launcher.resolve(strict=True)
    with tempfile.TemporaryDirectory() as profile_dir:
        process = subprocess.Popen([launcher, '--desktop', '--no-browser'], cwd=launcher.parent,
                                   env=dict(os.environ, CENTRAL_DATA_DIR=profile_dir),
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        timeout = threading.Timer(150, process.kill)
        timeout.start()
        try:
            line = process.stdout.readline().decode('ascii').strip()
            timeout.cancel()
            if not re.fullmatch(r'[0-9]{1,5} [0-9a-f]{64}', line):
                raise RuntimeError('Falha na inicialização do serviço')
            port, secret = line.split()
            with httpx.Client(base_url=f'http://127.0.0.1:{port}', trust_env=False, timeout=180,
                              cookies={'central_desktop': secret}) as client:
                report = run(client)
        finally:
            timeout.cancel()
            process.stdin.close()
            try:
                process.wait(timeout=45)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
            process.stdout.close()
        if process.returncode:
            raise RuntimeError('Falha ao fechar o serviço')
    with args.output.open('x', encoding='utf-8') as out:
        json.dump(report, out, indent=2, ensure_ascii=False)
