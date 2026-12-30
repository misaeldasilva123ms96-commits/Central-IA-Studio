"""No real provider, secret, personal profile or production vault in this suite."""
import asyncio
import json
import socket
import ssl
import sys
from unittest.mock import AsyncMock

import pytest

from backend import api_config as config, api_probe as probe
from backend.api_vault import WindowsVault
from test_central import client, fake_engine

MARK = "".join(("sk-teste-", "XYZ123BUSCA"))
BASE = "https://provider.example/v1"
OPTIONS = dict(base_url=BASE, model="org/test", max_output=128, context=2048)
ROOT = "/api/provider/"


class FakeVault:
    data = None

    def read(self):
        return self.data

    def write(self, data):
        self.data = data

    def delete(self):
        self.data = None


@pytest.fixture
def vault(client, monkeypatch):
    vault = FakeVault()
    monkeypatch.setattr(config, "WindowsVault", lambda: vault)
    return vault


def save(client, **changes):
    return client.post(ROOT + "save", json=OPTIONS | {"key": MARK} | changes)


def test_no_implicit_connection_or_secret_persistence(client, vault, monkeypatch, caplog):
    call = AsyncMock()
    monkeypatch.setattr(config, "probe", call)
    assert client.post(ROOT + "status", json={}).json() == {"configured": False}
    result = save(client)
    assert result.is_success and MARK not in result.text
    rev = result.json()["revision"]
    assert MARK not in client.post(ROOT + "status", json={}).text
    assert client.post(ROOT + "test", json={"revision": rev}).status_code == 400
    cid = client.post("/api/conversations", json={}).json()["id"]
    assert client.post("/api/generate", json={"conversation": cid, "content": "Oi"}).is_success
    call.assert_not_awaited()
    client.app.state.store.backup()
    assert MARK not in caplog.text
    for file in client.app.state.store.directory.rglob("*"):
        if file.is_file():
            assert MARK.encode() not in file.read_bytes()
    assert client.post(ROOT + "remove", json={"revision": rev}).is_success
    assert vault.data is None


def test_change_requires_key_and_renewed_test(client, vault, monkeypatch):
    rev = save(client).json()["revision"]
    other = "https://different.example/v1"
    assert save(client, base_url=other, key="").status_code == 400
    assert save(client, key="", model="next").is_success
    updated = save(client, base_url=other, key="another-test-value").json()
    assert updated["revision"] != rev
    call = AsyncMock(return_value={"tools": "inconclusive"})
    monkeypatch.setattr(config, "probe", call)
    consent = dict(revision=rev, confirmed=True, tools=True)
    assert client.post(ROOT+"test", json=consent).status_code == 409
    assert client.post(ROOT+"remove", json={"revision": rev}).status_code == 409
    call.assert_not_awaited()
    consent["revision"] = updated["revision"]
    assert client.post(ROOT+"test", json=consent).is_success
    call.assert_awaited_once()


@pytest.mark.parametrize("bad", ["http://host.example", "https://localhost", "https://127.1",
    "https://[::1]", "https://169.254.169.254", "https://user@host.example",
    "https://host.example/path?secret=x", "https://host.example/#fragment",
    "https://host.example/../x", "https://host.example/%2e", "https://host.example\\x",
    "https://host.example\n", "https://metadata.google.internal"])
def test_invalid_address_no_storage(client, vault, bad):
    result = save(client, base_url=bad)
    assert result.status_code == 400 and MARK not in result.text
    assert vault.data is None


def test_bad_input_never_reflected(client, vault, caplog):
    for fields in ({"context": 64}, {"key": MARK+"\r\nX: y"}, {"model": MARK},
                   {"max_output": True}, {"extra": MARK}, {"model": ["secret", MARK]}):
        result = save(client, **fields)
        assert result.status_code == 400 and MARK not in result.text
    assert MARK not in caplog.text
    assert vault.data is None


def test_unavailable_vault_fails_closed(client, monkeypatch, caplog):
    monkeypatch.setattr(config, "WindowsVault", lambda: (_ for _ in ()).throw(OSError(MARK)))
    result = save(client)
    assert result.status_code == 503 and MARK not in result.text + caplog.text


@pytest.mark.skipif(sys.platform != "win32", reason="Windows Credential Manager")
def test_native_vault_isolated_target(monkeypatch):
    import uuid
    monkeypatch.setattr(WindowsVault, "target", "CentralIA-Test-" + uuid.uuid4().hex)
    vault = WindowsVault()
    assert vault.read() is None
    try:
        vault.write(b"synthetic-fixture")
        assert vault.read() == b"synthetic-fixture"
    finally:
        vault.delete()
    assert vault.read() is None


@pytest.mark.parametrize("ip", ["127.0.0.1", "169.254.169.254", "168.63.129.16",
    "10.0.0.2", "100.100.100.200", "::1", "::ffff:7f00:1", "fc00::1", "fe80::1",
    "64:ff9b::7f00:1", "2002:7f00:1::", "224.0.0.1", "192.0.2.1"])
def test_mixed_dns_blocked_before_connect(monkeypatch, ip):
    async def run():
        loop = asyncio.get_running_loop()
        answers = [(socket.AF_INET, 1, 6, "", ("8.8.8.8", 443)),
                   (socket.AF_INET6 if ":" in ip else socket.AF_INET, 1, 6, "", (ip, 443))]
        monkeypatch.setattr(loop, "getaddrinfo", AsyncMock(return_value=answers))
        connect = AsyncMock()
        monkeypatch.setattr(loop, "sock_connect", connect)
        with pytest.raises(probe.Blocked):
            await probe.connect("provider.example", 443)
        connect.assert_not_awaited()
    asyncio.run(run())


def test_ip_pinned_and_dns_rechecked(monkeypatch):
    async def run():
        loop = asyncio.get_running_loop()
        dns = AsyncMock(side_effect=[[(socket.AF_INET, 1, 6, "", (ip, 443))]
                                     for ip in ("8.8.8.8", "127.0.0.1")])
        monkeypatch.setattr(loop, "getaddrinfo", dns)
        connect = AsyncMock()
        monkeypatch.setattr(loop, "sock_connect", connect)
        monkeypatch.setattr(socket.socket, "getpeername", lambda self: ("8.8.8.8", 443))
        tls = AsyncMock(side_effect=ssl.SSLCertVerificationError("fixture"))
        monkeypatch.setattr(asyncio, "open_connection", tls)
        with pytest.raises(ssl.SSLCertVerificationError):
            await probe.connect("provider.example", 443)
        assert connect.await_args.args[1] == ("8.8.8.8", 443)
        options = tls.await_args.kwargs
        assert options["server_hostname"] == "provider.example"
        assert options["ssl"].check_hostname and options["ssl"].verify_mode == ssl.CERT_REQUIRED
        with pytest.raises(probe.Blocked):
            await probe.connect("provider.example", 443)
        connect.assert_awaited_once()
    asyncio.run(run())


@pytest.mark.parametrize("status,body,expected", [
    *[(s, {}, "redirect") for s in (301, 302, 303, 307, 308)],
    (401, {}, "auth"), (403, {}, "permission"), (429, {}, "rate"),
    (429, {"error":{"code":"insufficient_quota"}}, "quota"),
    (404, {"error":{"code":"model_not_found"}}, "model"),
    (400, {"error":{"code":"unsupported_parameter","param":"tools"}}, "unsupported"),
    (503, {}, "temporary"), (200, {}, "incompatible"),
    (200, {"choices":[{"message":{"role":"assistant","content":"OK"}}]}, "inconclusive"),
    (200, {"choices":[{"message":{"role":"assistant","tool_calls":[
        {"type":"function","function":{"name":"studio_ping","arguments":"{}"}}]}}]}, "supported")
])
def test_one_request_untrusted_response(client, vault, monkeypatch, caplog, status, body, expected):
    revision = save(client).json()["revision"]
    raw = json.dumps(body | {"echo": "Authorization: Bearer " + MARK}).encode()
    send = AsyncMock(return_value=(status, raw))
    monkeypatch.setattr(probe, "exchange", send)
    result = client.post(ROOT+"test", json=dict(confirmed=True, revision=revision, tools=True))
    assert MARK not in result.text + caplog.text
    assert "Authorization" not in result.text
    assert result.json()["code"] == expected
    send.assert_awaited_once()


@pytest.mark.parametrize("failure,expected", [(TimeoutError,"timeout"),
    (ssl.SSLCertVerificationError,"tls"), (ConnectionError,"connection")])
def test_error_sanitization(client, vault, monkeypatch, caplog, failure, expected):
    revision = save(client).json()["revision"]
    send = AsyncMock(side_effect=failure("Authorization: Bearer " + MARK))
    monkeypatch.setattr(probe, "exchange", send)
    response = client.post(ROOT+"test", json=dict(confirmed=True, revision=revision, tools=False))
    assert response.json()["code"] == expected
    assert MARK not in response.text + caplog.text
    send.assert_awaited_once()


@pytest.mark.parametrize("status", [200, 301, 302, 303, 307, 308])
def test_http_wire_is_fixed_and_never_follows_location(monkeypatch, status):
    class Writer:
        closed = False

        def __init__(self):
            self.sent = bytearray()

        def write(self, chunk):
            self.sent.extend(chunk)

        async def drain(self):
            pass

        def close(self):
            self.closed = True

    async def run():
        writer = Writer()
        reader = asyncio.StreamReader()
        response = json.dumps({"choices":[{"message":{"role":"assistant","content":"OK"}}]}).encode()
        reader.feed_data(f"HTTP/1.1 {status} Reply\r\nLocation: https://other.example/\r\n"
                         f"Content-Length: {len(response)}\r\n\r\n".encode() + response)
        reader.feed_eof()
        connect = AsyncMock(return_value=(reader, writer))
        monkeypatch.setattr(probe, "connect", connect)
        result = await probe.probe(OPTIONS | {"history": "private", "attachments": ["private"]},
                                   MARK, False)
        connect.assert_awaited_once_with("provider.example", 443)
        assert writer.closed
        header, body = writer.sent.split(b"\r\n\r\n")
        assert header.startswith(b"POST /v1/chat/completions HTTP/1.1")
        assert header.count(MARK.encode()) == 1
        assert json.loads(body) == {"model":"org/test","max_tokens":128,"stream":False,
                                   "messages":[{"role":"user","content":"Reply only OK."}]}
        assert result == {"code":"plain" if status == 200 else "redirect"}
    asyncio.run(run())


def test_untrusted_tool_never_reported_as_probe():
    answer = {"choices":[{"message":{"role":"assistant","tool_calls":[
        {"type":"function","function":{"name":"read_file","arguments":"{}"}}]}}]}
    assert probe.classify(200, json.dumps(answer), True) == "incompatible"


def test_failed_write_cannot_return_key(client, vault, monkeypatch, caplog):
    def fail(data):
        raise OSError(data)
    monkeypatch.setattr(vault, "write", fail)
    response = save(client)
    assert response.status_code == 503
    assert MARK not in response.text + caplog.text and vault.data is None


def test_cross_site_and_bad_consent_do_not_send(client, vault, monkeypatch):
    call = AsyncMock()
    monkeypatch.setattr(config, "probe", call)
    revision = save(client).json()["revision"]
    body = dict(revision=revision, confirmed=True, tools=True)
    assert client.post(ROOT+"test", json=body, headers={"Origin":"https://other.example"}).status_code == 403
    for extra in ({"confirmed":1}, {"tools":"yes"}, {"history":[]}, {"messages":[]}):
        assert client.post(ROOT+"test", json=body | extra).status_code == 400
    call.assert_not_awaited()


def test_response_size_limit(monkeypatch):
    from unittest.mock import Mock

    async def run():
        reader = asyncio.StreamReader()
        reader.feed_data(b"HTTP/1.1 200 OK\r\nContent-Length: 150000\r\n\r\n" + b"x"*150000)
        reader.feed_eof()
        writer = Mock(drain=AsyncMock())
        monkeypatch.setattr(probe, "connect", AsyncMock(return_value=(reader, writer)))
        with pytest.raises(ValueError):
            await probe.exchange(BASE, MARK, {})
        writer.close.assert_called_once()
    asyncio.run(run())


def test_reject_suffix_after_ipv6_literal():
    with pytest.raises(ValueError):
        probe.normalize("https://[2606:4700:4700::1111]other.example/v1")


def test_other_model_is_reported(monkeypatch):
    raw = json.dumps({"model": "different", "choices": [
        {"message": {"role": "assistant", "content": "OK"}}]}).encode()
    monkeypatch.setattr(probe, "exchange", AsyncMock(return_value=(200, raw)))
    assert asyncio.run(probe.probe(OPTIONS, MARK, False)) == {"code": "plain", "model": "different"}


@pytest.mark.parametrize("tools", [False, True])
def test_truncated_answer(tools):
    assert probe.classify(200, b'{"choices":[{"finish_reason":"length"}]}', tools) == "truncated"


def test_payment_and_parameter_errors():
    assert probe.classify(402, b"not json", False) == "balance"
    assert probe.classify(400, b'{"error":{"message":"max_tokens is not supported"}}', False) == "limit_rejected"
    assert probe.classify(400, b'{"error":{"message":"max_tokens too large"}}', False) == "incompatible"


def test_confirm_and_remember_parameter(client, vault, monkeypatch):
    rev = save(client).json()["revision"]
    rejection = b'{"error":{"code":"unsupported_parameter","param":"max_tokens"}}'
    ok = b'{"choices":[{"message":{"role":"assistant","content":"OK"}}]}'
    send = AsyncMock(side_effect=[(400, rejection), (200, ok), (200, ok)])
    monkeypatch.setattr(probe, "exchange", send)
    consent = dict(confirmed=True, revision=rev, tools=False)
    assert client.post(ROOT+"test", json=consent).json()["code"] == "limit_rejected"
    alternate = dict(consent, parameter="max_completion_tokens")
    for invalid in (dict(alternate, confirmed=False), dict(consent, parameter="messages")):
        assert client.post(ROOT+"test", json=invalid).status_code == 400
    send.assert_awaited_once()
    assert client.post(ROOT+"test", json=alternate).json()["code"] == "plain"
    assert client.post(ROOT+"status", json={}).json()["parameter"] == "max_completion_tokens"
    assert client.post(ROOT+"test", json=consent).json()["code"] == "plain"
    for call in send.await_args_list[1:]:
        assert call.args[2]["max_completion_tokens"] == 128 and "max_tokens" not in call.args[2]
    assert save(client, key="", max_output=64).json()["parameter"] == "max_completion_tokens"
    assert save(client, key="", model="other").json()["parameter"] == "max_tokens"


def test_next_ip_only_before_send(monkeypatch):
    async def run():
        loop = asyncio.get_running_loop()
        ips = ["8.8.8.8", "1.1.1.1", "9.9.9.9"]
        answers = [(socket.AF_INET, 1, 6, "", (ip, 443)) for ip in ips]
        monkeypatch.setattr(loop, "getaddrinfo", AsyncMock(return_value=answers))
        connect = AsyncMock(side_effect=[ConnectionRefusedError(), None, None])
        monkeypatch.setattr(loop, "sock_connect", connect)
        monkeypatch.setattr(socket.socket, "getpeername", lambda self: (ips[1], 443))
        from unittest.mock import Mock
        writer = Mock()
        writer.write.side_effect = ConnectionResetError()
        tls = AsyncMock(return_value=(None, writer))
        monkeypatch.setattr(asyncio, "open_connection", tls)
        assert await probe.probe(OPTIONS, MARK, False) == {"code": "connection"}
        assert [c.args[1][0] for c in connect.await_args_list] == ips[:2]
        tls.assert_awaited_once()
        writer.write.assert_called_once()
    asyncio.run(run())


def test_removed_during_probe_is_not_restored(client, vault, monkeypatch):
    rev = save(client).json()["revision"]

    async def delayed(*args):
        vault.delete()
        return {"code": "plain"}

    monkeypatch.setattr(config, "probe", delayed)
    response = client.post(ROOT+"test", json=dict(confirmed=True, revision=rev, tools=False,
                                                  parameter="max_completion_tokens"))
    assert response.status_code == 409 and vault.data is None


def test_list_models_requires_consent_and_exact_vault_scope(client, vault, monkeypatch):
    listing = AsyncMock(return_value={"code": "ok", "models": ["org/a"]})
    monkeypatch.setattr(config, "list_models", listing)
    path = ROOT + "models"
    data = dict(base_url=BASE, key=MARK, confirmed=True, revision=None)
    assert client.post(path, json=data | {"confirmed": 1}).status_code == 400
    assert client.post(path, json=data | {"base_url": "http://internal"}).status_code == 400
    assert client.post(path, json=data | {"history": "private"}).status_code == 400
    listing.assert_not_awaited()
    assert client.post(path, json=data).json()["models"] == ["org/a"]
    assert vault.data is None
    rev = save(client).json()["revision"]
    previous = vault.data
    reuse = data | {"key": "", "revision": rev}
    assert client.post(path, json=reuse | {"base_url": "https://other.example/v1"}).status_code == 400
    assert client.post(path, json=reuse | {"revision": "stale"}).status_code == 409
    assert client.post(path, json=reuse).is_success
    assert listing.await_count == 2 and previous == vault.data


@pytest.mark.parametrize("status,code", [(200, "ok"), (301, "redirect"), (302, "redirect"),
    (303, "redirect"), (307, "redirect"), (308, "redirect"), (401, "auth"), (403, "permission"),
    (404, "no_catalog"), (429, "rate"), (503, "temporary")])
def test_model_catalog_transport(monkeypatch, status, code):
    from unittest.mock import Mock

    async def run():
        reader = asyncio.StreamReader()
        body = json.dumps({"data": [{"id": "org/demo:free", "description": MARK},
                                    {"id": "org/demo:free"}, {"id": MARK}, {"id": "<html>"}, {"id": "~org/new"}, None],
                           "ignored": "x" * 150000}).encode()
        reader.feed_data(f"HTTP/1.1 {status} Reply\r\nLocation: https://other.example/\r\n"
                         f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
        reader.feed_eof()
        writer = Mock()
        writer.drain = AsyncMock()
        connect = AsyncMock(return_value=(reader, writer))
        monkeypatch.setattr(probe, "connect", connect)
        result = await probe.list_models("https://openrouter.ai/api/v1", MARK)
        connect.assert_awaited_once_with("openrouter.ai", 443)
        sent = b"".join(c.args[0] for c in writer.write.call_args_list)
        assert sent.startswith(b"GET /api/v1/models/user HTTP/1.1") and sent.endswith(b"\r\n\r\n")
        assert sent.count(MARK.encode()) == 1 and MARK not in str(result)
        assert result["code"] == code
        if status == 200:
            assert result["models"] == ["org/demo:free", "~org/new"]
    asyncio.run(run())


@pytest.mark.parametrize("item,expected", [
    ({}, {"context":4096, "max_output":1024}),
    ({"context_length":100000, "top_provider":{"context_length":32000, "max_completion_tokens":768}},
     {"context":32000, "max_output":768}),
    ({"context_length":2048, "max_output_tokens":300}, {"context":2048, "max_output":300}),
    ({"context_window":8192, "max_completion_tokens":99999}, {"context":8192, "max_output":2048}),
    ({"context_length":False, "max_tokens":"bad", "top_provider":[]}, {"context":4096, "max_output":1024}),
    ({"context_length":128}, {"context":128, "max_output":32}),
])
def test_model_token_defaults(item, expected):
    assert probe.model_limits(item) == expected
