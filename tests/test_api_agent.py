"""Agent security and billing boundaries with an offline simulated provider."""
import asyncio
import json

import pytest

from backend import api_probe
from test_api_chat import preview, send
from test_api_config import MARK, save, vault, client, fake_engine


@pytest.fixture
def task(client, vault, tmp_path):
    cid = client.post("/api/conversations", json={"kind":"agent"}).json()["id"]
    rev = save(client, context=32768).json()["revision"]
    return dict(conversation=cid, revision=rev, content="Teste", kind="agent",
                workspace=str(tmp_path), agent_mode="plan", access="auto", max_calls=3)


def call(name, args):
    return {"tool_calls":[{"index":0,"type":"function","id":"abc",
                           "function":{"name":name,"arguments":json.dumps(args)}}]}


def fake(monkeypatch, *deltas):
    calls = []
    async def wire(base, key, payload, **kwargs):
        calls.append(json.loads(json.dumps(payload)))
        delta = deltas[min(len(calls)-1, len(deltas)-1)]
        reason = "tool_calls" if "tool_calls" in delta else "stop"
        data = {"choices":[{"delta":delta,"finish_reason":reason}]}
        yield 200, b"data: "+json.dumps(data).encode()+b"\n\n"
    monkeypatch.setattr(api_probe, "wire", wire)
    return calls


def start(client, task):
    info = preview(client, task)
    assert info.is_success, info.text
    return send(client, info.json()["token"])


@pytest.mark.parametrize("name,args", [
    ("run_command", {"argv":["forbidden"]}), ("write_file", {"path":"demo","content":"x"}),
    ("read_file", {"path":123}), ("read_file", {"path":"demo","access":"full"}),
    ("web_search", {"query":"secret"}), ("mcp_unknown", {})])
def test_untrusted_tools(client, task, monkeypatch, tmp_path, name, args):
    calls = fake(monkeypatch, call(name,args), {"content":"fim"})
    response = start(client, task)
    assert len(calls) <= 2 and not (tmp_path/"demo").exists()
    assert '"status": "done"' not in response.text
    assert 'event: error' in response.text or '"status": "error"' in response.text


def test_loop_bound(client, task, monkeypatch, tmp_path):
    (tmp_path/"demo").write_text("allowed")
    calls = fake(monkeypatch, call("read_file", {"path":"demo"}))
    response = start(client, task)
    assert len(calls) == 3 and "allowed" in str(calls[1])
    assert "limite" in response.text.lower()
    assert not client.app.state.engine.generation_lock.locked()


@pytest.mark.parametrize("access", ["ask","auto","full"])
def test_sensitive_read_separate(client, task, monkeypatch, tmp_path, access):
    (tmp_path/".env").write_text("secret-content")
    calls = fake(monkeypatch, call("read_file", {"path":".env"}), {"content":"fim"})
    broker = client.app.state.approvals
    proposals = []
    async def reject(aid, abort):
        proposals.append(broker.pending[aid]["proposal"])
        return False
    monkeypatch.setattr(broker, "wait", reject)
    response = start(client, dict(task,access=access))
    assert len(proposals) == 1 and "sairá" in proposals[0]["preview"]
    assert "secret-content" not in response.text + str(calls)
    assert not broker.pending


def test_stop_during_approval(client, task, monkeypatch):
    calls = fake(monkeypatch, call("read_file", {"path":".env"}))
    broker = client.app.state.approvals
    wait = broker.wait
    async def stop(aid, abort):
        await asyncio.to_thread(client.post, "/api/abort", json={})
        return await wait(aid, abort)
    monkeypatch.setattr(broker, "wait", stop)
    response = start(client, task)
    assert len(calls) == 1 and "interrompida" in response.text and not broker.pending


def test_explicit_memory(client, task, monkeypatch):
    store = client.app.state.store
    cid = task["conversation"]
    store.add_message(cid, "user", "anterior")
    store.add_message(cid, "assistant", "histórico")
    calls = fake(monkeypatch, {"content":"resumo"}, {"content":"fim"})
    assert preview(client, task).json()["compact"] is False
    assert not calls
    response = start(client, dict(task, compact=True))
    assert len(calls) == 2 and "tools" not in calls[0] and "tools" in calls[1]
    assert "resumo" in str(calls[1]) and "anterior" not in str(calls[1]["messages"][-1]["content"].split("]")[-1])
    assert "fim" in response.text and store.messages(cid)[0]["content"] == "anterior"


def test_approved_only_after_consent(client, task, monkeypatch, tmp_path):
    (tmp_path/".env").write_text("approved-fixture")
    calls = fake(monkeypatch, call("read_file", {"path":".env"}), {"content":"fim"})
    broker = client.app.state.approvals
    async def approve(aid, abort):
        assert len(calls) == 1 and "approved-fixture" not in str(calls)
        return True
    monkeypatch.setattr(broker, "wait", approve)
    start(client, task)
    assert len(calls) == 2 and "approved-fixture" in str(calls[1])


def test_stop_before_next_call_on_budget(client, task, monkeypatch, tmp_path):
    (tmp_path/"demo").write_text("OK")
    calls = fake(monkeypatch, call("read_file", {"path":"demo"}))
    limit = preview(client, task).json()["estimate"]
    result = start(client, dict(task, budget=limit))
    assert len(calls) == 1 and "limite de tokens" in result.text


def test_vault_change_stops_task(client, task, monkeypatch, vault):
    calls = fake(monkeypatch, call("read_file", {"path":".env"}))
    async def change(aid, abort):
        vault.delete()
        return False
    monkeypatch.setattr(client.app.state.approvals, "wait", change)
    result = start(client, task)
    assert len(calls) == 1 and "Configuração alterada" in result.text


def test_text_chat_compaction_never_enables_tools(client, task, monkeypatch):
    cid = client.post("/api/conversations", json={}).json()["id"]
    client.app.state.store.add_message(cid, "user", "anterior")
    calls = fake(monkeypatch, {"content":"resumo"}, {"content":"fim"})
    result = start(client, dict(task, kind="chat", conversation=cid, compact=True))
    assert "fim" in result.text and len(calls) == 2 and all("tools" not in c for c in calls)


def test_model_without_tools_keeps_chat(client, task, monkeypatch):
    async def unsupported(*args, **kwargs):
        return {"code":"unsupported"}
    monkeypatch.setattr("backend.api_config.probe", unsupported)
    assert client.post("/api/provider/test",json=dict(revision=task["revision"],
                       tools=True,confirmed=True)).is_success
    assert preview(client, task).status_code == 400
    cid = client.post("/api/conversations", json={}).json()["id"]
    assert preview(client, dict(task, kind="chat",conversation=cid)).is_success


def test_command_denied_in_build(client, task, monkeypatch):
    calls = fake(monkeypatch, call("run_command", {"argv":["fixture-command"]}), {"content":"fim"})
    async def deny(aid, abort):
        return False
    monkeypatch.setattr(client.app.state.approvals, "wait", deny)
    result = start(client, dict(task, agent_mode="build"))
    assert "denied" in result.text and len(calls) == 2


def test_secret_in_result_never_forwarded(client, task, monkeypatch, tmp_path):
    (tmp_path/"demo").write_text(MARK)
    calls = fake(monkeypatch, call("read_file", {"path":"demo"}), {"content":"fim"})
    result = start(client, task)
    assert MARK not in result.text + str(calls)
    assert MARK not in str(client.app.state.store.messages(task["conversation"]))
