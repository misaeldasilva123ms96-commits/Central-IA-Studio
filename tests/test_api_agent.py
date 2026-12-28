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


def fake(monkeypatch, *deltas, finish="tool_calls"):
    calls = []
    async def wire(base, key, payload, **kwargs):
        calls.append(json.loads(json.dumps(payload)))
        delta = deltas[min(len(calls)-1, len(deltas)-1)]
        reason = finish if "tool_calls" in delta else "stop"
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


@pytest.mark.parametrize("access", ["ask","auto"])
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


@pytest.mark.parametrize("finish", ["tool_calls", "stop"])
@pytest.mark.parametrize("access", ["full", "ask", "auto"])
def test_sensitive_policy_with_either_finish(client, task, monkeypatch, tmp_path, access, finish):
    (tmp_path/".env").write_text("sensitive-fixture")
    calls = fake(monkeypatch, call("read_file", {"path":".env"}), {"content":"fim"}, finish=finish)
    approvals = []
    async def deny(aid, abort):
        approvals.append(aid)
        return False
    monkeypatch.setattr(client.app.state.approvals, "wait", deny)
    result = start(client, dict(task, access=access))
    assert len(calls) == 2 and "fim" in result.text
    assert len(approvals) == int(access != "full")
    assert ("sensitive-fixture" in str(calls[1])) == (access == "full")


@pytest.mark.parametrize("args", ['{', '[]', '{"path":4}', '{"path":"a","path":"b"}',
                                  '{"path":"a","start_line":0}', '{"path":"a","access":"full"}'])
def test_invalid_stop_call_never_executes(client, task, monkeypatch, args):
    delta = call("read_file", {})
    delta["tool_calls"][0]["function"]["arguments"] = args
    calls = fake(monkeypatch, delta, finish="stop")
    result = start(client, dict(task, access="full"))
    assert "event: error" in result.text and "event: activity" not in result.text
    assert len(calls) == 1


def test_header_in_file_message_history_and_delta(client, task, monkeypatch, tmp_path):
    client.app.state.store.add_message(task["conversation"], "user", "hist Authorization: exemplo")
    (tmp_path/"demo").write_text("file Authorization: exemplo")
    calls = fake(monkeypatch, call("read_file", {"path":"demo"}), {"content":"ok Authorization: exemplo"})
    result = start(client, dict(task, content="msg Authorization: exemplo"))
    assert len(calls) == 2
    assert all(part+" Authorization:" in str(calls[1]) for part in ("hist","file","msg"))
    assert "ok Authorization:" in result.text


@pytest.mark.parametrize("source", ["file","message","history","response","arguments"])
def test_json_escaped_key_blocked(client, task, monkeypatch, tmp_path, source):
    escaped = json.dumps({"text": "".join("\\u%04x" % ord(c) for c in MARK)})
    delta = call("read_file", {"path":"demo"})
    if source == "file":
        (tmp_path/"demo").write_text(escaped)
    if source == "history":
        client.app.state.store.add_message(task["conversation"], "user", escaped)
    if source == "message":
        task["content"] = escaped
    if source == "response":
        delta = {"content":escaped}
    if source == "arguments":
        delta = call("read_file", {"path":escaped})
    calls = fake(monkeypatch, delta, {"content":"fim"})
    if source in ("message", "history"):
        assert preview(client, task).status_code == 400 and not calls
    else:
        result = start(client, task)
        assert escaped not in str(client.app.state.store.messages(task["conversation"]))
        assert not any(escaped in m.get("content","") for c in calls for m in c["messages"] if m.get("content"))
        assert "error" in result.text


@pytest.mark.parametrize("access", ["ask","auto","full"])
@pytest.mark.parametrize("name", ["load_skill","read_skill_resource","run_command","run_skill_script","mcp_local"])
def test_transfer_respects_local_policy(name, access):
    from backend.api_tasks import protect_transfer
    required = name not in ("load_skill","read_skill_resource") and access != "full"
    action = dict(name=name, approval=required, provider=name.startswith("mcp_"))
    protect_transfer(action, dict(access=access, api_host="provider.example"))
    assert action["approval"] is required


@pytest.mark.parametrize("key", [MARK, 'synthetic"slash\\credential'], ids=["marker", "escaped-punctuation"])
def test_nested_escaped_secret_and_split_stream(key):
    from backend.api_secrets import check, safe_prefix
    value = json.dumps(json.dumps(dict(token=key)))
    with pytest.raises(ValueError):
        check({"content":value}, key)
    encoded = "".join("\\u%04x" % ord(c) for c in key)
    for data in (encoded, json.dumps(encoded)[1:-1], json.dumps(key)[1:-1]):
        pending = ""
        with pytest.raises(ValueError):
            for char in data:
                visible, pending = safe_prefix(pending+char, key)
                assert not visible


def test_stop_rejects_mixed_batch_before_execution(client, task, monkeypatch, tmp_path):
    delta = call("write_file", {"path":"never.txt","content":"must not run"})
    bad = call("read_file", {"path":"demo","start_line":-1})["tool_calls"][0]
    delta["tool_calls"].append(dict(bad, index=1, id="bad"))
    fake(monkeypatch, delta, finish="stop")
    result = start(client, dict(task, agent_mode="build", access="full"))
    assert "event: error" in result.text and not (tmp_path/"never.txt").exists()
