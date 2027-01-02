"""Isolated browser check. A disposable key and metadata never enter the shipped catalog."""

import base64
import json
import os
from pathlib import Path
import secrets
import socket
import sys
import tempfile
import threading
import time

import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.app import create_app
from backend.model_catalog import CatalogCache


def run(directory):
    app = create_app(directory)
    secret = secrets.token_hex(32)
    app.state.desktop_session = secret
    key = Ed25519PrivateKey.generate()
    cache = CatalogCache(directory, key.public_key().public_bytes_raw())
    entry = dict(
        id="fixture",
        name="Modelo local de teste",
        publisher="Qwen",
        repository="Qwen/Demo",
        revision="a" * 40,
        filename="demo.gguf",
        size=123,
        sha256="a" * 64,
        license="Apache-2.0",
        architecture="qwen35",
        quantization="Q4_0",
        capabilities=["chat"],
        min_engine="0.9.2",
        ram_mib=1048576,
        released="2026-01-01",
        validated="2026-02-01",
        benchmarks=[],
    )
    raw = json.dumps(
        dict(kind="central-chat-catalog", schema_version=1, version=7, models=[entry])
    ).encode()
    cache.install(raw, base64.b64encode(key.sign(raw)))
    app.state.chat_library.catalog = cache
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                time.sleep(0.1)
            assert server.started
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    channel="msedge" if sys.platform == "win32" else None,
                    executable_path=None
                    if sys.platform == "win32" or os.environ.get("CENTRAL_USE_BUNDLED_BROWSER") == "1"
                    else "/usr/bin/chromium"
                )
                page = browser.new_page(viewport={"width": 1280, "height": 800})
                page.context.add_cookies(
                    [dict(name="central_desktop", value=secret, url=url)]
                )
                errors = []
                requests = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda request: requests.append(request.url))
                ready = False
                def low_memory(route):
                    response = route.fetch()
                    data = response.json()
                    data.update(free_mib=512, recommended=False)
                    data["profile"]["max_gguf_mib"] = 0
                    data["balanced"] = dict(ready=ready, required_mib=4096, size=1396198496)
                    if ready:
                        data["free_mib"] = 4608
                        data["profile"]["max_gguf_mib"] = 1024
                    route.fulfill(response=response, json=data)
                page.route("**/api/chat-model/status", low_memory)
                page.goto(url)
                welcome = page.get_by_role(
                    "dialog", name="Bem-vindo ao Central IA Studio!"
                )
                expect(welcome).to_be_visible()
                next_step = welcome.get_by_role("button", name="Continuar", exact=True)
                expect(welcome.get_by_text("1 de 3")).to_be_visible(timeout=2000)
                expect(welcome.get_by_text("Sem medições comparáveis para este computador.")).to_be_visible()
                next_step.click()
                expect(welcome.get_by_text("2 de 3")).to_be_visible()
                expect(welcome.get_by_role("radio", name="Neste computador")).to_be_checked(timeout=2500)
                expect(welcome).to_contain_text("4096 MiB livres")
                welcome.get_by_role("radio", name="Usar uma API").check()
                expect(welcome.get_by_role("button", name="Continuar")).to_be_visible()
                welcome.get_by_role("radio", name="Neste computador").check()
                next_step.click()
                expect(welcome.get_by_text("3 de 3")).to_be_visible()
                back = welcome.get_by_role("button", name="Voltar")
                back.click()
                back.click()
                expect(welcome).to_contain_text("Pouca memória")
                expect(welcome).to_contain_text("Feche outros programas")
                expect(welcome).to_contain_text("cobrança")
                expect(welcome).to_contain_text("fora do computador")
                expect(welcome.get_by_role("button", name="Configurar API")).to_be_visible()
                assert not any("/provider/" in u for u in requests)
                ready = True
                welcome.get_by_role("button", name="Concluir sem baixar modelo").click()
                mode = page.get_by_label("Modo de processamento", exact=True)
                expect(mode).to_have_value("local")
                assert not any("/provider/" in u or "/install" in u for u in requests)
                page.get_by_title("Escolher modelo na biblioteca").click()
                expect(page.locator(".smart-grid .highlight")).to_contain_text("Qwen3.5 2B")
                page.get_by_role("button", name="Baixar Qwen3.5 2B").click()
                assert not any("/chat-model/balanced" in u for u in requests)
                reopen = page.get_by_role("button", name="Abrir assistente de primeiro acesso")
                expect(page.get_by_role("tab", name="Recomendados")).to_have_attribute("aria-selected", "true")
                expect(page.locator("#models-library")).to_be_hidden()
                page.get_by_role("tab", name="Meus modelos").click()
                expect(page.locator("#models-library")).to_be_visible()
                hub = page.locator("#models-library").get_by_label("Motor local", exact=True)
                expect(hub).to_have_value("central")
                hub.select_option("ollama")
                expect(page.get_by_label("Porta em 127.0.0.1")).to_have_value("11434")
                hub.select_option("lmstudio")
                expect(page.get_by_label("Porta em 127.0.0.1")).to_have_value("1234")
                assert not any("/local-services/test" in u for u in requests)
                page.route("**/api/local-services/test",lambda route: route.fulfill(json={"models":[{"id":"Demo","context":2048}]}))
                page.get_by_role("button",name="Detectar e testar conexão").click()
                page.get_by_label("Modelo carregado",exact=True).select_option("Demo")
                expect(page.get_by_role("button",name="Usar este motor local")).to_be_enabled()
                assert not any("/local-services/select" in u for u in requests)
                hub.select_option("central")
                performance = page.get_by_label("Perfil de execução")
                expect(performance).to_have_value("custom")
                expect(performance.locator("option")).to_have_count(6)
                performance.select_option("eco")
                expect(page.get_by_label("Descarregar motor local")).to_have_value("0")
                page.get_by_role("tab", name="Recomendados").click()
                ready = False
                reopen.click()
                welcome.get_by_role("button", name="Configurar API").click()
                expect(page.get_by_role("heading", name="Biblioteca de modelos")).to_be_visible()
                expect(page.get_by_label("Chave de API", exact=True)).to_be_visible()
                assert not any("/provider/test" in u or "/provider/save" in u for u in requests)
                page.get_by_role("button", name="Conversas", exact=True).click()
                expect(mode).to_have_value("local")
                page.get_by_title("Escolher modelo na biblioteca").click()
                reopen.click()
                welcome.get_by_role("button", name="Explorar todos os modelos").click()
                expect(
                    page.get_by_text("Catálogo de modelos · revisão 7")
                ).to_be_visible()
                expect(page.get_by_role("heading", name="Modelos recomendados")).to_be_visible()
                tier = page.get_by_label("Categoria de hardware", exact=True)
                expect(tier.locator("option")).to_have_count(6)
                expect(tier).to_contain_text("Especialista")
                expect(tier).to_contain_text("Essencial")
                page.get_by_text("Comparar modelos por finalidade", exact=True).click()
                page.get_by_label("Prioridade do comparativo").select_option("tools")
                expect(page.get_by_text("As tarefas de texto",exact=False)).to_be_visible()
                page.get_by_text("Comparar modelos por finalidade", exact=True).click()
                tier.select_option("8")
                expect(page.get_by_text("Não recomendados neste computador")).to_be_visible()
                page.get_by_role("tab", name="Recomendados").press("ArrowRight")
                expect(page.get_by_role("tab", name="Meus modelos")).to_be_focused()
                page.get_by_role("tab", name="Meus modelos").press("ArrowLeft")
                field = page.get_by_role("searchbox")
                field.fill("inexistente")
                expect(
                    page.get_by_text("Nenhum modelo corresponde aos filtros.")
                ).to_be_visible()
                field.fill("Q4_0")
                page.get_by_role(
                    "button", name="Revisar download de Modelo local de teste"
                ).click()
                dialog = page.get_by_role("dialog", name="Confirmar download")
                expect(dialog).to_contain_text("a" * 64)
                expect(dialog).to_contain_text("https://huggingface.co/Qwen/Demo/tree/" + "a"*40)
                expect(dialog).to_contain_text("Apache-2.0")
                expect(dialog).to_contain_text("sem homologação")
                dialog.get_by_role("button", name="Cancelar").click()
                assert not any(
                    "/catalog/install" in u or "/catalog/refresh" in u for u in requests
                )
                page.get_by_role(
                    "button", name="Abrir assistente de primeiro acesso"
                ).click()
                next_step.click()
                next_step.click()
                welcome.get_by_role("button", name="Experimentar agora").click()
                expect(welcome).to_have_count(0)
                page.reload()
                expect(page.locator(".chat-host:visible")).to_have_count(1)
                expect(welcome).to_have_count(0)
                page.get_by_role("button",name="Conhecimento",exact=True).click()
                page.get_by_label("Novo projeto").fill("Estudos")
                page.get_by_role("button",name="Criar projeto").click()
                page.get_by_label("Importar documento").set_input_files(
                    {"name":"nota.md","mimeType":"text/plain","buffer":"Café mineiro".encode()})
                expect(page.locator(".knowledge article")).to_contain_text("nota.md",timeout=30000)
                page.get_by_label("Pesquisar neste projeto").fill("cafe")
                page.get_by_role("button",name="Pesquisar",exact=True).click()
                expect(page.locator(".knowledge blockquote")).to_have_text("Café mineiro")
                page.get_by_role("button",name="Excluir índice").click()
                expect(page.get_by_role("button",name="Recriar índice")).to_be_visible()
                expect(page.locator(".knowledge blockquote")).to_have_count(0)
                assert not errors, errors
                browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=15)
            assert not thread.is_alive()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder))
    print("Welcome and offline catalog passed")
