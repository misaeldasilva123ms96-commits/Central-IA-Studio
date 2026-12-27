"""Characterize the existing HTTP contract using only the loopback fixture."""
import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from backend.domain import Profile
from backend.engine import Engine
from backend.providers import LocalProvider

from test_central import client, fake_engine


def test_local_status_matches_metrics(client):
    status = client.get("/api/engine").json()
    assert status == client.get("/api/metrics").json()["engine"]
    assert status["state"] == "ready"
    assert status["kind"] == "koboldcpp"
    assert status["context"] == 8192
    assert status["model"] == "modelo-fixture"
    assert not status["owned"] and not status["tools"]


def test_local_turn_shares_request_and_releases_lock(client, fake_engine, monkeypatch):
    engine = client.app.state.engine
    original = engine.stream
    observed = []

    async def capture(payload):
        observed.append((engine.request_key, payload["genkey"], engine.generation_lock.locked()))
        async for chunk in original(payload):
            yield chunk

    monkeypatch.setattr(engine, "stream", capture)
    cid = client.post("/api/conversations", json={}).json()["id"]
    response = client.post("/api/generate", json={
        "conversation": cid, "content": "Oi", "profile": {"max_output": 96},
    })
    assert response.status_code == 200
    events = [line for line in response.text.splitlines() if line.startswith("event:")]
    assert events[0] == "event: limits" and events[-1] == "event: done"
    assert "event: delta" in events
    sent = [data for kind, data in fake_engine[1].payloads if kind == "generate"]
    assert len(sent) == 1 and sent[0]["max_tokens"] == 96
    key = sent[0]["genkey"]
    assert key and observed == [(key, key, True)]
    assert engine.request_key is None and not engine.generation_lock.locked()
    assert client.post("/api/abort").json() == {"interrupted": False}
    assert not fake_engine[1].aborts


@pytest.mark.parametrize("kind", ["central", "koboldcpp"])
def test_abort_preserves_local_protocol(client, fake_engine, kind):
    engine = client.app.state.engine
    engine.kind = kind
    engine.request_key = "local-test"
    result = client.post("/api/abort").json()
    assert engine.cancelled and engine.abort_event.is_set()
    if kind == "central":
        assert result == {"interrupted": True, "method": "disconnect"}
        assert not fake_engine[1].aborts
    else:
        assert result == {"success": True}
        assert fake_engine[1].aborts == [{"genkey": "local-test"}]


def test_provider_delegates_without_copying_request_or_stream():
    engine = Engine(None)
    provider = LocalProvider(engine)
    assert provider.request_key is None
    engine.request_key = "next-turn"
    assert provider.request_key == engine.request_key
    assert provider.abort_event is engine.abort_event
    assert asyncio.run(provider.thinking_control()) is None

    messages, profile, tools = [], Profile(), [{"type": "function"}]
    result = ({"max_tokens": 0}, {"effective_output": 0})
    engine.prepare = AsyncMock(return_value=result)
    assert asyncio.run(provider.prepare(messages, profile, tools, allow_overflow=True)) is result
    engine.prepare.assert_awaited_once_with(messages, profile, tools, allow_overflow=True)
    engine.stream = Mock()
    assert provider.stream(result[0]) is engine.stream.return_value
    engine.stream.assert_called_once_with(result[0])


def test_provider_propagates_preparation_failure_once():
    engine = Engine(None)
    failure = ValueError("context")
    engine.prepare = AsyncMock(side_effect=failure)
    with pytest.raises(ValueError) as caught:
        asyncio.run(LocalProvider(engine).prepare([], Profile()))
    assert caught.value is failure
    engine.prepare.assert_awaited_once()
