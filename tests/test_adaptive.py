import asyncio
from unittest.mock import Mock

import pytest

from backend.adaptive import plan, unload_idle
from backend.domain import Profile
from backend.engine import Engine

M = 1024**2


@pytest.mark.parametrize("mode", ["eco", "fast", "balanced", "quality", "max", "custom"])
def test_plan_pure_cpu(mode):
    original = Profile(gpu_layers=4, temperature=.3)
    result = plan(original, mode, 2, 4096*M, 1332*M)
    candidate = Profile(**result["profile"])
    assert original.gpu_layers == 4
    assert candidate.temperature == .3
    if mode == "custom":
        assert candidate == original
    else:
        assert candidate.gpu_layers == 0 and candidate.threads <= 2
        assert candidate.context <= 2048 and candidate.max_output < candidate.context
        assert candidate.flash_attention and candidate.auto_compact
        assert result["required_mib"] <= 4096


def test_pressure_and_limits():
    assert plan(Profile(), "eco", 1, 512*M, 1300*M)["risk"]
    assert plan(Profile(), "quality", 16, 24000*M, 2000*M)["profile"]["context"] > 2048
    assert plan(Profile(), "fast", 2, 4096*M, 500*M, 4000*M)["risk"]
    with pytest.raises(ValueError):
        plan(Profile(), "unknown", 2, 4096*M, 500*M)


def test_idle_only_when_enabled_ready_and_free():
    async def run():
        engine = Engine(Mock())
        engine.process = Mock()
        engine.process.poll.return_value = None
        engine.stop = Mock()
        engine.last_activity = 0
        assert not await unload_idle(engine, 500)
        engine.idle_minutes = 5
        assert not await unload_idle(engine, 500)
        engine.ready_process = engine.process
        async with engine.generation_lock:
            assert not await unload_idle(engine, 500)
        assert not await unload_idle(engine, engine.last_activity + 299)
        assert await unload_idle(engine, engine.last_activity + 301)
        engine.stop.assert_called_once()
    asyncio.run(run())

def test_resume_preserves_session_options(tmp_path,monkeypatch):
    from backend.media_service import MediaService
    from unittest.mock import AsyncMock
    service = MediaService.__new__(MediaService)
    service.closing = asyncio.Event()
    service.db = Mock()
    engine = service.text_engine = Engine(Mock())
    engine.status = AsyncMock(return_value={"connected": False})
    engine.start = Mock()
    file = tmp_path / "demo.gguf"
    file.write_bytes(b"fixture")
    service.resume_chat = (str(file), Profile().model_dump(), 15, True)
    monkeypatch.setattr("backend.media_service.psutil.virtual_memory",lambda:Mock(available=8192*M))
    asyncio.run(service._resume("test"))
    engine.start.assert_called_once()
    assert engine.economy and engine.idle_minutes == 15
