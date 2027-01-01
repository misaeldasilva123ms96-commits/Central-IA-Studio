"""Exercise configuration with an in-memory vault and a fake transport only."""
from pathlib import Path
import asyncio
import json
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
                page.get_by_role("menuitem", name="Modelos", exact=True).click()
                page.get_by_role("tab", name="API", exact=True).click()
                page.get_by_role("button", name="Configurar API externa").click()
                provider = page.get_by_label("Provedor de API", exact=True)
                key = page.get_by_label("Chave de API", exact=True)
                key.fill("sk-or-v1-synthetic")
                expect(provider).to_have_value("OpenRouter")
                with patch("backend.api_config.list_models", new_callable=AsyncMock,
                           return_value={"code": "ok", "models": ["org/demo", "~org/small:free"],
                                         "limits": {"~org/small:free": {"context": 32768, "max_output": 768}}}) as listing:
                    page.get_by_role("button", name="Carregar modelos").click()
                    listing.assert_not_awaited()
                    page.get_by_role("button", name="Consultar modelos").click()
                    page.get_by_label("Modelos do provedor").select_option("org/demo")
                    expect(page.get_by_text("Contexto não informado",exact=False)).to_be_visible()
                    page.get_by_label("Filtrar modelos").fill("small")
                    page.get_by_label("Modelos do provedor").select_option("~org/small:free")
                    expect(page.get_by_label("Identificador do modelo")).to_have_value("~org/small:free")
                    expect(page.get_by_label("Contexto em tokens")).to_have_value("32768")
                    expect(page.get_by_label("Tokens por resposta")).to_have_value("768")
                    policy = page.get_by_label("Ajuste de tokens", exact=True)
                    policy.select_option("default")
                    expect(page.get_by_label("Contexto em tokens")).to_have_value("4096")
                    policy.select_option("manual")
                    page.get_by_label("Tokens por resposta").fill("333")
                    policy.select_option("auto")
                    expect(page.get_by_label("Tokens por resposta")).to_have_value("768")
                    listing.assert_awaited_once()
                    vault.return_value.write.assert_not_called()
                provider.select_option("Groq")
                expect(key).to_have_value("")
                expect(page.get_by_label("Identificador do modelo")).to_have_value("")
                expect(page.get_by_label("Modelos do provedor")).to_have_count(0)
                provider.select_option("Personalizado")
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
                expect(policy).to_have_value("auto")
                page.get_by_role("button", name="Remover credencial").click()
                page.get_by_role("button", name="Confirmar remoção").click()
                expect(test).to_be_disabled()
                expect(page.get_by_text("Credencial removida.")).to_be_visible()
                vault.return_value.delete.assert_called_once()
                vault.return_value.read.return_value = vault.return_value.write.call_args.args[0]
                page.reload()
                mode = page.get_by_label("Modo de processamento", exact=True)
                expect(mode).to_have_value("local")
                mode.select_option("api")
                expect(page.get_by_text("API · provider.example", exact=True)).to_be_visible()
                calls = []

                async def wire(*args, **kwargs):
                    calls.append(args[2])
                    if len(calls) == 2:
                        yield 400, b'{"error":{"message":"stream_options unsupported"}}'
                        return
                    if len(calls) == 3:
                        yield 200, b'data: {"choices":[{"delta":{"content":"Parcial"},"finish_reason":"length"}]}\n\n'
                        return
                    yield 200, b'data: {"model":"alias","choices":[{"delta":{"content":"Streaming OK"}}]}\n\n'
                    await asyncio.sleep(30)

                with patch("backend.api_probe.wire", wire):
                    page.get_by_role("textbox", name="Mensagem", exact=True).fill("Oi")
                    submit = page.get_by_role("button", name="Enviar", exact=True)
                    submit.click()
                    prompt = page.get_by_role("dialog", name="Confirmar envio à API")
                    expect(prompt).to_contain_text("cobrança")
                    expect(prompt).to_contain_text("não garante um teto de gastos")
                    expect(prompt.get_by_role("checkbox")).not_to_be_checked()
                    prompt.get_by_role("button", name="Cancelar").click()
                    assert not calls
                    submit.click()
                    prompt.get_by_role("checkbox").check()
                    prompt.get_by_role("button", name="Confirmar envio", exact=True).click()
                    expect(page.get_by_text("Streaming OK", exact=True)).to_be_visible()
                    page.get_by_role("button", name="Interromper", exact=True).click()
                    expect(page.get_by_text("API · provider.example · alias", exact=False)).to_be_visible()
                    expect(mode).to_have_value("api")
                    assert len(calls) == 1
                    alerts = page.get_by_role("alert")
                    expect(alerts.filter(has_text="Resposta interrompida")).to_be_visible()
                    page.get_by_role("textbox", name="Mensagem", exact=True).fill("Teste")
                    submit.click()
                    confirm_send = prompt.get_by_role("button", name="Confirmar envio", exact=True)
                    expect(alerts.filter(has_text="Erro na resposta")).to_be_visible()
                    expect(prompt).to_have_count(0)
                    assert len(calls) == 2 and calls[-1]["stream_options"]["include_usage"]
                    options = page.locator(".chat-mode summary")
                    options.click()
                    page.get_by_label("Solicitar consumo", exact=True).uncheck()
                    options.click()
                    submit.click()
                    expect(prompt).to_contain_text("sem stream_options")
                    prompt.get_by_role("button", name="Cancelar").click()
                    assert len(calls) == 2
                    submit.click()
                    expect(prompt.get_by_role("checkbox")).not_to_be_checked()
                    prompt.get_by_role("checkbox").check()
                    confirm_send.click()
                    expect(alerts.filter(has_text="Resposta truncada")).to_be_visible()
                    assert len(calls) == 3 and "stream_options" not in calls[-1]
                    page.get_by_role("button", name="Voltar a confirmar cada envio").click()
                    page.get_by_role("textbox", name="Mensagem", exact=True).fill("Revisar")
                    submit.click()
                    expect(prompt).to_be_visible()
                    prompt.get_by_role("button", name="Cancelar").click()
                    assert len(calls) == 3
                    mode.select_option("local")
                page.get_by_role("button", name="Agente", exact=True).click()
                agent = page.locator(".chat-host:not([hidden])")
                agent.get_by_label("Processamento do agente").select_option("api")
                agent.get_by_label("Modo do agente").select_option("plan")
                project = directory/"project"
                project.mkdir()
                (project/".env").write_text("private-fixture")
                agent.get_by_role("button", name="Escolher projeto", exact=True).click()
                picker = page.get_by_role("dialog", name="Selecionar pasta do projeto")
                picker.get_by_role("textbox", name="Caminho da pasta").fill(str(project))
                picker.get_by_role("button", name="Abrir caminho").click()
                expect(picker.locator(".directory-list")).to_have_attribute("aria-label", "Pastas em "+str(project))
                picker.get_by_role("button", name="Usar esta pasta").click()
                sent = []

                async def agent_wire(base, key, payload, **kwargs):
                    sent.append(json.dumps(payload))
                    if len(sent) in (1, 3):
                        delta = {"tool_calls":[{"id":"read1", "index":0, "function":{
                            "name":"read_file","arguments":json.dumps({"path":".env"})}}]}
                        finish = "stop"
                    else:
                        delta, finish = {"content":"Finalizado"}, "stop"
                    data = {"choices":[{"delta":delta, "finish_reason":finish}]}
                    yield 200, b"data: "+json.dumps(data).encode()+b"\n\n"

                with patch("backend.api_probe.wire", agent_wire):
                    agent.get_by_role("textbox", name="Mensagem", exact=True).fill("Teste")
                    agent.get_by_role("button", name="Enviar", exact=True).click()
                    expect(prompt).to_contain_text("várias chamadas cobradas")
                    assert not sent
                    confirm_send.click()
                    approval = agent.get_by_role("region", name="Aprovação pendente")
                    expect(approval).to_contain_text("sairá do computador")
                    approval.get_by_role("button", name="Negar").click()
                    expect(agent.get_by_text("Finalizado", exact=True)).to_be_visible()
                    assert len(sent) == 2 and "private-fixture" not in str(sent)
                    agent.locator(".access-trigger").click()
                    page.get_by_role("menuitemradio", name="Acesso completo").click()
                    page.get_by_role("button", name="Ativar acesso completo", exact=True).click()
                    agent.get_by_role("textbox", name="Mensagem", exact=True).fill("Teste full")
                    agent.get_by_role("button", name="Enviar", exact=True).click()
                    expect(prompt).to_contain_text("inclusive sensíveis")
                    expect(prompt).to_contain_text("sem nova pergunta")
                    assert len(sent) == 2
                    confirm_send.click()
                    expect(agent.get_by_text("Finalizado", exact=True)).to_have_count(2)
                    expect(approval).to_have_count(0)
                    assert len(sent) == 4 and "private-fixture" in sent[-1]
                page.reload()
                expect(mode).to_have_value("local")
                expect(page.get_by_test_id("processing-mode")).to_have_text("Local")
                mode.select_option("api")
                expect(page.get_by_test_id("processing-mode")).to_contain_text("provider.example")
                page.get_by_role("button", name="Abrir ajustes do Central IA").click()
                page.get_by_role("menuitem", name="Modelos", exact=True).click()
                page.get_by_role("tab", name="API", exact=True).click()
                page.get_by_role("button", name="Configurar API externa").click()
                page.get_by_role("button", name="Remover credencial").click()
                page.get_by_role("button", name="Confirmar remoção").click()
                expect(page.get_by_text("Credencial removida.")).to_be_visible()
                page.get_by_role("button", name="Conversas", exact=True).click()
                expect(mode).to_have_value("api")
                expect(page.get_by_test_id("processing-mode")).to_have_text("API indisponível")
                expect(page.get_by_role("textbox", name="Mensagem", exact=True)).to_be_disabled()
                mode.select_option("local")
                expect(page.get_by_test_id("processing-mode")).to_have_text("Local")
                expect(page.get_by_role("textbox", name="Mensagem", exact=True)).to_be_enabled()
                browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=15)
            assert not thread.is_alive()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder))
    print("API configuration, consent, cancellation and removal passed")
