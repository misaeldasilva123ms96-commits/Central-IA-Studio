"""Exercise configuration with an in-memory vault and a fake transport only."""
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
from unittest.mock import AsyncMock, patch

import uvicorn
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.app import create_app


def run(directory):
    with patch("backend.api_config.WindowsVault") as vault, patch(
        "backend.api_config.probe", new_callable=AsyncMock, return_value={"code": "supported"}
    ) as probe, socket.socket() as sock:
        vault.return_value.read.return_value = None
        vault.return_value.write.side_effect = lambda data: setattr(vault.return_value.read, "return_value", data)
        app = create_app(directory)
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                time.sleep(.1)
            assert server.started
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge" if sys.platform == "win32" else None)
                page = browser.new_page()
                page.goto(url)
                page.get_by_role("button", name="Abrir ajustes do Central IA").click()
                page.get_by_role("menuitem", name="Configurações").click()
                page.get_by_role("button", name="Configurar API externa").click()
                page.get_by_label("Endereço base HTTPS").fill("https://provider.example/v1")
                page.get_by_label("Identificador do modelo").fill("demo")
                key = page.get_by_label("Chave de API", exact=True)
                key.fill("synthetic-only")
                page.get_by_role("button", name="Salvar no cofre").click()
                test = page.get_by_role("button", name="Testar conexão da API")
                expect(test).to_be_enabled()
                assert not key.input_value()
                test.click()
                consent = page.get_by_role("dialog", name="Confirmar teste da API")
                expect(consent).to_contain_text("provider.example")
                expect(consent).to_contain_text("cobrança")
                consent.get_by_role("button", name="Cancelar").click()
                probe.assert_not_awaited()
                probe.side_effect = [{"code": "limit_rejected"}, {
                    "code": "supported", "parameter": "max_completion_tokens"}]
                test.click()
                confirm = consent.get_by_role("button", name="Confirmar teste", exact=True)
                confirm.click()
                retry = page.get_by_role("button", name="Tentar max_completion_tokens")
                retry.click()
                expect(consent).to_contain_text("max_completion_tokens")
                consent.get_by_role("button", name="Cancelar").click()
                probe.assert_awaited_once()
                retry.click()
                confirm.click()
                expect(page.get_by_text("O modelo retornou a chamada de teste.")).to_be_visible()
                assert probe.await_count == 2
                assert probe.await_args.args[0]["parameter"] == "max_completion_tokens"
                page.get_by_label("Endereço base HTTPS").fill("https://second.example/v1")
                expect(test).to_be_disabled()
                page.get_by_role("button", name="Remover credencial").click()
                page.get_by_role("button", name="Confirmar remoção").click()
                expect(test).to_be_disabled()
                expect(page.get_by_text("Credencial removida.")).to_be_visible()
                vault.return_value.delete.assert_called_once()
                browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=15)
            assert not thread.is_alive()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder))
    print("API configuration, consent, cancellation and removal passed")
