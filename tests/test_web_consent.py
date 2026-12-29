"""Exercise the actual approval broker before either web transport can start."""
import asyncio
import io
import json
from unittest.mock import AsyncMock

import pytest
from PIL import Image
from test_central import client, fake_engine
from test_features04 import upload

from backend import agent_tools
from backend.domain import Profile
from backend.turns import run_turn


@pytest.mark.parametrize("mode", ["plan", "build"])
@pytest.mark.parametrize("access", ["ask", "auto", "full"])
@pytest.mark.parametrize("context", ["workspace", "document", "trusted", "none", "offline", "granted", "other", "revoked"])
@pytest.mark.parametrize("native", [True, False])
@pytest.mark.parametrize("name,key,value", [
    ("web_search", "query", "a" * 390 + "  final123"),
    ("web_fetch", "url", "https://example.org/?q=" + "a" * 2020 + "&x=42"),
])
def test_web_consent(monkeypatch, tmp_path, mode, access, context, native, name, key, value):
    workspace = str(tmp_path) if context in ("workspace", "offline") else ""
    documents = ["doc"] if context == "document" else []
    options = dict(kind="agent", agent_mode=mode, access=access, workspace=workspace,
                   attachment_ids=documents, internet=context != "offline")
    tools = agent_tools.definitions("agent", mode, workspace, options["internet"], bool(documents))
    options["trusted_urls"] = {value} if context in ("trusted", "offline") else set()
    options["typed_query"] = value if context == "trusted" else None
    required = context not in ("trusted", "offline") and access != "full"
    if context == "granted" and name == "web_search":
        required = False
    args = {key: value}

    class Engine:
        def __init__(self):
            self.abort_event = asyncio.Event()

        async def stream(self, payload):
            if payload.get("finished"):
                delta = {"content": "Done"}
            elif native:
                delta = {"tool_calls": [{"index": 0, "id": "request", "function": {
                    "name": name, "arguments": json.dumps(args)}}]}
            else:
                delta = {"content": json.dumps({"tool": name, "arguments": args})}
            yield {"choices": [{"delta": delta, "finish_reason": "stop"}],
                   "usage": {"completion_tokens": 8}}

        async def prepare(self, *args):
            return {"max_tokens": 100, "finished": True}, {}

    async def check(allow):
        broker = agent_tools.ApprovalBroker()
        if context in ("offline", "granted", "other", "revoked"):
            broker.search_grants.add("other" if context == "other" else "test")
        search = AsyncMock(return_value={})
        fetch = AsyncMock(return_value={})
        monkeypatch.setattr(agent_tools, "search_web", search)
        monkeypatch.setattr(agent_tools, "fetch_page", fetch)
        states = []
        async for event, data in run_turn(Engine(), None, broker, "test", [], Profile(),
                                          {"max_tokens": 100}, tools, native, options):
            if event != "activity":
                continue
            if context == "revoked" and name == "web_search" and access != "full" and data["status"] == "running" and "test" in broker.search_grants:
                broker.search_grants.discard("test")
                continue
            states.append(data["status"])
            if data["status"] == "approval":
                search.assert_not_called()
                fetch.assert_not_called()
                aid = data["approval_id"]
                assert broker.pending[aid]["proposal"]["summary"] == data["summary"] == value
                broker.decide(aid, allow)
        assert not broker.pending
        if context == "offline" or (required and not allow):
            assert states == (["error"] if context == "offline" else ["approval", "denied"])
            search.assert_not_called()
            fetch.assert_not_called()
        else:
            assert states == (["approval"] if required else []) + ["running", "done"]
            called, unused = (fetch, search) if name == "web_fetch" else (search, fetch)
            if name == "web_fetch":
                called.assert_awaited_once_with(value, check_redirects=access != "full")
            else:
                called.assert_awaited_once_with(value)
            unused.assert_not_called()

    if required:
        asyncio.run(check(False))
    asyncio.run(check(True))


@pytest.mark.parametrize("image", [False, True])
def test_attachment_url_does_not_authorize_fetch(client, monkeypatch, image):
    engine = client.app.state.engine
    broker = client.app.state.approvals
    original_status = engine.status
    original_wait = broker.wait
    search = AsyncMock(return_value={})
    fetch = AsyncMock(return_value={})
    monkeypatch.setattr(agent_tools, "search_web", search)
    monkeypatch.setattr(agent_tools, "fetch_page", fetch)

    async def status(*args, **kwargs):
        return dict(await original_status(*args, **kwargs), vision=True, tools=False)

    async def deny(aid, abort):
        broker.decide(aid, False)
        return await original_wait(aid, abort)

    replies = iter(['{"tool":"web_fetch","arguments":{"url":"https://example.org"}}', "Done"] * 2)

    async def stream(payload):
        yield {"choices": [{"delta": {"content": next(replies)}, "finish_reason": "stop"}],
               "usage": {"completion_tokens": 8}}

    monkeypatch.setattr(engine, "status", status)
    monkeypatch.setattr(engine, "stream", stream)
    monkeypatch.setattr(broker, "wait", deny)
    if image:
        buf = io.BytesIO()
        Image.new("RGB", (12, 9), "red").save(buf, format="PNG")
        item = upload(client, "picture.png", buf.getvalue())
    else:
        item = upload(client, "note.txt", b"Read https://example.org")
    cid = client.post("/api/conversations", json={}).json()["id"]
    for attachments in ([item["id"]], []):
        response = client.post("/api/generate", json=dict(
            conversation=cid, content="Test", internet=True, access="auto", attachments=attachments))
        assert response.status_code == 200, response.text
        search.assert_not_called()
        fetch.assert_not_called()
        messages = client.get("/api/conversations/" + cid).json()
        assert messages[-1]["stats"]["activities"][0]["status"] == "denied"


@pytest.mark.parametrize("access", ["ask", "auto"])
def test_exact_conversation_provenance(access):
    user = "https://example.org/path?q=%20&x=5"
    found = "https://result.example.org/"
    hidden = "https://untrusted.example.org/"
    history = [
        {"role": "user", "content": "Read " + user},
        {"role": "assistant", "content": hidden, "stats": {"activities": [
            {"name": "web_search", "status": "done", "result": {
                "results": [{"url": found, "summary": hidden}]}},
            {"name": "web_fetch", "status": "done", "result": {"url": hidden}},
            {"name": "web_search", "status": "error", "result": {"results": [{"url": hidden}]}},
        ]}},
    ]
    urls = agent_tools.conversation_urls(history, "Now https://current.example.org")
    assert urls == {user, found, "https://current.example.org"}
    assert not agent_tools.conversation_urls([], "")
    for url in [hidden, user + "&more=1", user[:-1], user.replace("%20", "+"),
                user.replace("path", "Path"), user.replace("https:", "http:")]:
        action = agent_tools.prepare_action("web_fetch", {"url": url}, "chat", "plan",
                                            "", True, access, trusted_urls=urls)
        assert action["approval"] and action["summary"] == url
        assert "enviar dados" in action["preview"]


@pytest.mark.parametrize("access", ["ask", "auto", "full"])
@pytest.mark.parametrize("allow", [False, True])
def test_search_then_redirect(monkeypatch, access, allow):
    import httpx
    from backend import web

    start = "https://example.org/page"
    destination = start + "?changed=1"
    calls = []
    resolved = []
    real_client = httpx.AsyncClient

    async def resolve(url):
        resolved.append(url)
        return httpx.URL(url), "example.org", "example.org"

    def respond(request):
        calls.append(str(request.url))
        if len(calls) == 1:
            return httpx.Response(302, headers={"Location": "?changed=1"})
        return httpx.Response(200, headers={"Content-Type": "text/plain"},
                              stream=httpx.ByteStream(b"ok"))

    monkeypatch.setattr(web, "public_target", resolve)
    monkeypatch.setattr(web.httpx, "AsyncClient", lambda **kw: real_client(
        transport=httpx.MockTransport(respond), **kw))
    monkeypatch.setattr(agent_tools, "search_web", AsyncMock(return_value={
        "results": [{"url": start, "summary": destination}]}))

    class Engine:
        def __init__(self):
            self.abort_event = asyncio.Event()
            self.steps = iter([json.dumps({"tool": name, "arguments": args}) for name, args in [
                ("web_search", {"query": "test"}), ("web_fetch", {"url": start})]] + ["Done"])

        async def stream(self, payload):
            yield {"choices": [{"delta": {"content": next(self.steps)}, "finish_reason": "stop"}],
                   "usage": {"completion_tokens": 8}}

        async def prepare(self, *args):
            return {"max_tokens": 100}, {}

    async def check():
        broker = agent_tools.ApprovalBroker()
        options = dict(kind="agent", agent_mode="plan", internet=True, access=access, workspace="", typed_query="test")
        tools = agent_tools.definitions("agent", "plan", "", True)
        approvals = []
        async for event, data in run_turn(Engine(), None, broker, "test", [], Profile(),
                                          {"max_tokens": 100}, tools, False, options):
            if event == "activity" and data["status"] == "approval":
                approvals.append(data["summary"])
                assert resolved == calls == [start]
                assert "enviar dados" in data["preview"]
                broker.decide(data["approval_id"], allow)
        assert approvals == ([] if access == "full" else [destination])
        assert resolved == calls == ([start, destination] if allow or access == "full" else [start])

    asyncio.run(check())


@pytest.mark.parametrize("text,expected", [
    ("Pesquise Python documentação oficial", "Python documentação oficial"),
    ("Buscar: modelos locais", "modelos locais"),
    ("Qual a previsão?", "Qual a previsão?"),
    ("", None),
    ("Pesquise:\nsegunda linha", None),
])
def test_only_explicit_search_text_is_authorized(text, expected):
    typed = agent_tools.user_query(text)
    assert typed == expected
    for query in ("Python documentação oficial", "modelos locais", "Qual a previsão?", "Qual a previsão? hoje"):
        action = agent_tools.prepare_action("web_search", {"query": query}, "chat", "plan",
                                            "", True, "auto", typed_query=typed)
        assert action["approval"] == (query != expected)


@pytest.mark.parametrize("url", [
    "http://localhost/", "http://printer.local/", "http://[::1]/", "http://127.0.0.1/",
    "https://example.org:0/", "https://user@example.org/", "http://224.0.0.1/",
    "http://[::ffff:127.0.0.1]/", "http://[fe80::1]/", "http://10.0.0.1/",
])
def test_nonpublic_destination_rejected_before_resolution(monkeypatch, url):
    from backend import web

    async def check():
        resolve = AsyncMock(side_effect=AssertionError("unexpected resolution"))
        monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", resolve)
        with pytest.raises(ValueError):
            await web.public_target(url)
        resolve.assert_not_called()

    asyncio.run(check())


def test_typed_url_boundaries():
    url = "https://example.org/wiki/One_(two)?a=(x)&b=1,2#part"
    for suffix in [".", "!", "?", "…", ",", ";", ":", ").", "]."]:
        assert agent_tools.conversation_urls([], "Leia " + url + suffix) == {url}
    assert agent_tools.conversation_urls([{"role": "user", "content": "(" + url + ")."}], "") == {url}
    assert agent_tools.conversation_urls([], "<" + url + ".>") == {url + "."}
    assert agent_tools.conversation_urls([], "https://example.org/a(b).") == {"https://example.org/a(b)"}


def test_search_grant_lifecycle(client, tmp_path):
    from backend.app import create_app
    from fastapi.testclient import TestClient
    def new_path():
        cid = client.post("/api/conversations", json={"title": "Teste"}).json()["id"]
        return "/api/conversations/" + cid + "/search-consent"
    path, other = new_path(), new_path()
    assert client.get(path).json() == {"enabled": False}
    assert client.put(path, json={"enabled": "true"}).status_code == 422
    assert client.put(path, json={"enabled": True}, headers={"X-Central-Token": "invalid"}).status_code == 403
    assert client.put("/api/conversations/unknown/search-consent", json={"enabled": True}).status_code == 404
    assert client.put(path, json={"enabled": True}).json() == {"enabled": True}
    assert client.get(other).json() == {"enabled": False}
    assert client.get(path).json() == {"enabled": True}
    assert client.put(path, json={"enabled": False}).json() == {"enabled": False}
    assert client.get(path).json() == {"enabled": False}
    client.put(path, json={"enabled": True})
    with TestClient(create_app(tmp_path/"data")) as restarted:
        assert restarted.get(path).json() == {"enabled": False}
    assert client.delete(path.rsplit("/", 1)[0]).is_success
    assert not client.app.state.approvals.search_grants


def test_revoke_between_searches(client, monkeypatch):
    cid = client.post("/api/conversations", json={"title": "Teste"}).json()["id"]
    path = f"/api/conversations/{cid}/search-consent"
    assert client.put(path, json={"enabled": True}).is_success
    broker = client.app.state.approvals
    search = AsyncMock(return_value={"results": []})
    monkeypatch.setattr(agent_tools, "search_web", search)

    class Engine:
        def __init__(self):
            self.abort_event = asyncio.Event()
            self.steps = iter([json.dumps({"tool": "web_search", "arguments": {"query": q}})
                               for q in ("first", "second")] + ["Done"])

        async def stream(self, payload):
            yield {"choices": [{"delta": {"content": next(self.steps)}, "finish_reason": "stop"}],
                   "usage": {"completion_tokens": 8}}

        async def prepare(self, *args):
            return {"max_tokens": 100}, {}

    async def check():
        options = dict(kind="agent", agent_mode="plan", internet=True, access="auto", workspace="")
        tools = agent_tools.definitions("agent", "plan", "", True)
        states = []
        async for event, data in run_turn(Engine(), None, broker, cid, [], Profile(),
                                          {"max_tokens": 100}, tools, False, options):
            if event != "activity":
                continue
            states.append(data["status"])
            if data["status"] == "done":
                assert client.put(path, json={"enabled": False}).is_success
            if data["status"] == "approval":
                assert data["summary"] == "second"
                broker.decide(data["approval_id"], False)
        assert states == ["running", "done", "approval", "denied"]
        search.assert_awaited_once_with("first")

    asyncio.run(check())
