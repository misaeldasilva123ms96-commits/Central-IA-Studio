import asyncio
import json
import ssl
from unittest.mock import AsyncMock

import pytest

from backend import api_chat, api_probe
from test_api_config import MARK, save, vault, client, fake_engine


@pytest.fixture
def plan(client, vault):
    cid = client.post("/api/conversations", json={}).json()["id"]
    rev = save(client).json()["revision"]
    return dict(conversation=cid, revision=rev, content="Oi", system="Português")


def preview(client, plan):
    return client.post("/api/chat-api/preview", json=plan)


def send(client, token):
    return client.post("/api/chat-api/send", json={"token": token, "confirmed": True})


def test_consent_stream_usage_and_replay(client, plan, monkeypatch):
    requests = []

    async def stream(base, key, payload, **kwargs):
        requests.append(payload)
        for chunk in [b'data: {"model":"alias","choices":[{"delta":{"content":"Ol',
                      b'a"}}]}\r\n\r\ndata: {"choices":[{"delta":{"content":"!"},"finish_reason":"stop"}],"usage":{"prompt_tokens":60,"completion_tokens":2,"total_tokens":62}}\n\ndata: [DONE]\n\n']:
            yield 200, chunk
    monkeypatch.setattr(api_probe, "wire", stream)
    info = preview(client, plan).json()
    assert info["estimate"] > 128 and not requests
    assert client.post("/api/chat-api/send", json={"token": info["token"]}).status_code >= 400
    assert not requests
    token = preview(client, plan).json()["token"]
    response = send(client, token)
    assert response.text.count("event: delta") == 2 and MARK not in response.text
    assert send(client, token).status_code == 409
    assert len(requests) == 1 and requests[0]["stream"] and "tools" not in requests[0]
    last = client.app.state.store.messages(plan["conversation"])[-1]
    assert last["content"] == "Ola!" and last["stats"]["usage"]["total_tokens"] == 62
    assert last["stats"]["model"] == "alias"
    assert preview(client, dict(plan, budget=63)).status_code == 400


def test_no_tools_or_changed_provider(client, plan):
    assert preview(client, dict(plan, tools=["file"])).status_code >= 400
    assert preview(client, dict(plan, content="z"*7000)).status_code == 400
    token = preview(client, plan).json()["token"]
    save(client, model="next")
    assert send(client, token).status_code == 409


@pytest.mark.parametrize("status,expected", [(401,"Chave"),(403,"Permissão"),(402,"Saldo"),
    (429,"requisições"),(307,"Redirecionamento"),(503,"temporariamente")])
def test_errors(client, plan, monkeypatch, status, expected):
    async def wire(*args, **kwargs):
        yield status, MARK.encode()
    monkeypatch.setattr(api_probe, "wire", wire)
    result = send(client, preview(client, plan).json()["token"])
    assert expected in result.text and MARK not in result.text


def test_abort_waiting(monkeypatch):
    async def run():
        started = asyncio.Event()
        async def wire(*args, **kwargs):
            started.set()
            await asyncio.sleep(30)
            yield 200, b""
        monkeypatch.setattr(api_probe, "wire", wire)
        provider = api_chat.ApiProvider()
        provider.begin()
        async def consume():
            return [x async for x in provider.stream({"base_url":"x","key":MARK}, {})]
        task = asyncio.create_task(consume())
        await asyncio.wait_for(started.wait(), 2)
        await provider.abort()
        assert await asyncio.wait_for(task, 1) == []
    asyncio.run(run())


def test_media_and_local_chat_never_use_api(client, plan, monkeypatch):
    transport = AsyncMock()
    monkeypatch.setattr(api_probe, "wire", transport)
    response = client.post("/api/media/enhance", json={"prompt": "Teste"})
    assert response.is_success and response.json()["local"]
    assert client.post("/api/generate", json=dict(
        conversation=plan["conversation"], content="Local")).is_success
    transport.assert_not_called()


@pytest.mark.parametrize("failure,expected", [
    (ssl.SSLCertVerificationError, "Certificado"), (TimeoutError, "Tempo"),
    (ConnectionResetError, "Falha de conexão"), (api_probe.Blocked, "bloqueado"),
])
def test_network_errors_private(client, plan, monkeypatch, caplog, failure, expected):
    async def wire(*args, **kwargs):
        raise failure("Authorization: Bearer " + MARK)
        yield
    monkeypatch.setattr(api_probe, "wire", wire)
    result = send(client, preview(client, plan).json()["token"])
    assert expected in result.text and MARK not in result.text + caplog.text
    client.app.state.store.backup()
    for path in client.app.state.store.directory.rglob("*"):
        if path.is_file():
            assert MARK.encode() not in path.read_bytes()


def test_secret_spanning_chunks_and_untrusted_tools(client, plan, monkeypatch):
    async def wire(*args, **kwargs):
        for part in (MARK[:6], MARK[6:]):
            item = {"choices":[{"delta":{"content":part}}]}
            yield 200, b"data: " + json.dumps(item).encode() + b"\n\n"
    monkeypatch.setattr(api_probe, "wire", wire)
    result = send(client, preview(client, plan).json()["token"])
    assert "event: error" in result.text and "event: delta" not in result.text

    async def tool(*args, **kwargs):
        yield 200, b'data: {"choices":[{"delta":{"tool_calls":[{"name":"command"}]}}]}\n\n'
    monkeypatch.setattr(api_probe, "wire", tool)
    result = send(client, preview(client, plan).json()["token"])
    assert "event: error" in result.text and "command" not in result.text


def test_stale_history_and_agent_blocked(client, plan):
    token = preview(client, plan).json()["token"]
    client.app.state.store.add_message(plan["conversation"], "user", "mudou")
    assert send(client, token).status_code == 409
    cid = client.post("/api/conversations", json={"kind":"agent"}).json()["id"]
    assert preview(client, dict(plan, conversation=cid)).status_code == 400
