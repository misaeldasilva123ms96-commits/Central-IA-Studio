"""Exercise the actual Studio UI without authorizing a model download."""
from pathlib import Path
import re
import socket
import sys
import tempfile
import threading
import uvicorn
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.app import create_app

with tempfile.TemporaryDirectory() as directory, socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    server = uvicorn.Server(uvicorn.Config(create_app(directory), log_level='error'))
    thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(f'http://127.0.0.1:{sock.getsockname()[1]}')
            page.get_by_role('button', name='Studio Multimídia', exact=True).click()
            install = page.get_by_role('button', name='Instalar gerador de vídeos', exact=True)
            install.click()
            dialog = page.get_by_role('dialog')
            expect(dialog.get_by_text('Apache-2.0', exact=True).first).to_be_visible()
            page.keyboard.press('Escape')
            expect(page.get_by_role('button', name='Gerar vídeo', exact=True)).to_be_disabled()
            page.get_by_role('button', name='Dinossauro no palco', exact=True).click()
            expect(page.get_by_label('Descreva o vídeo')).to_have_value(re.compile(r'^Um dinossauro canta'))
            page.set_viewport_size({'width': 390, 'height': 844})
            expect(page.get_by_role('button', name='Gerar vídeo', exact=True)).to_be_visible()
            assert page.locator('.media-generator').evaluate('(el) => el.scrollWidth <= el.clientWidth')
            page.set_viewport_size({'width': 1280, 'height': 720})
            page.get_by_label('Perfil de geração').select_option('leve')
            expect(page.get_by_label('CFG',exact=True)).to_have_value('1')
            expect(page.locator('.media-generator textarea[disabled]')).to_have_count(1)
            page.get_by_label('Perfil de geração').select_option('teste_rapido')
            expect(page.get_by_label('CFG',exact=True)).to_have_value('6')
            duration = page.get_by_label('Duração desejada (s)')
            expect(duration).to_be_visible()
            duration.fill('3')
            expect(page.get_by_text(re.compile(r'25 quadros · 3,13 s'))).to_be_visible()
            page.get_by_label('Perfil de geração').select_option('economico')
            page.get_by_text('Ajustes avançados', exact=True).click()
            expect(page.get_by_label('Quadros', exact=True)).to_have_value('17')
            backend = page.get_by_role('combobox', name='Processamento')
            backend.select_option('cpu')
            expect(backend).to_have_value('cpu')
            backend.select_option('auto')
            expect(backend).to_have_value('auto')
            page.get_by_role('button', name='Escolher modelo na biblioteca', exact=True).click()
            expect(page.get_by_role('heading', name='Biblioteca de modelos')).to_be_visible()
            expect(page.get_by_role('cell', name=re.compile(r'^Wan 2.1 T2V 1.3B'))).to_be_visible()
            expect(page.get_by_role('cell', name=re.compile(r'^Stable Diffusion 1.5'))).to_be_visible()
            page.get_by_role('button', name='Selecionar para vídeo', exact=True).click()
            expect(page.get_by_label('Quadros', exact=True)).to_have_value('17')
            page.get_by_role('button', name='Escolher modelo na biblioteca', exact=True).click()
            page.get_by_role('button', name='Selecionar para imagem', exact=True).click()
            expect(page.get_by_role('heading', name='Criar imagem')).to_be_visible()
            expect(page.get_by_text(re.compile(r'^Stable Diffusion 1.5 — Q4 ·'))).to_be_visible()
            expect(page.get_by_role('button', name='Instalar gerador de imagens')).to_be_visible()
            profiles = page.get_by_label('Perfil de geração')
            expect(profiles).to_have_value('automatico')
            expect(profiles.locator('option:checked')).to_contain_text('Automático')
            profiles.select_option('equilibrado')
            expect(profiles).to_have_value('equilibrado')
            expect(page.get_by_label('Largura', exact=True)).to_have_value('512')
            expect(page.get_by_label('Steps', exact=True)).to_have_value('20')
            profiles.select_option('diagnostico')
            expect(page.get_by_text(re.compile('Diagnóstico rápido para testar o motor'))).to_be_visible()
            profiles.select_option('economico')
            expect(page.get_by_label('Largura', exact=True)).to_have_value('384')
            expect(page.get_by_label('Steps', exact=True)).to_have_value('16')
            profiles.select_option('qualidade')
            expect(page.get_by_label('Largura', exact=True)).to_have_value('512')
            expect(page.get_by_label('Steps', exact=True)).to_have_value('32')
            page.get_by_role('button', name='Galeria', exact=True).click()
            expect(page.get_by_text('Nenhum resultado na galeria.')).to_be_visible()
            assert page.request.get(page.url.rstrip('/') + '/api/media/installations').json() == []
            browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=10)
