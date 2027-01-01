import asyncio
import json
from unittest.mock import Mock

import httpx
import pytest

from backend.domain import Profile
from backend.engine import Engine
from backend.engine_hub import Hub, Target
from backend.storage import Store


def fixture(tmp_path, handler):
    engine = Engine(Store(tmp_path))
    return Hub(engine, httpx.MockTransport(handler))


def reply(req):
    assert req.url.host == "127.0.0.1"
    assert "authorization" not in req.headers
    if req.url.path == "/api/ps":
        return httpx.Response(200,json={"models":[
            dict(name="demo:latest",size=100,context_length=4096),
            dict(name="remote:cloud",size=100,context_length=4096)]})
    if req.url.path == "/api/show":
        return httpx.Response(200,json={"capabilities":["completion","tools"]})
    if req.url.path == "/api/v1/models":
        return httpx.Response(200,json={"models":[
            dict(type="llm",size_bytes=100, capabilities={"vision":True},
                 loaded_instances=[dict(id="demo",config=dict(context_length=2048))]),
            dict(type="embedding",loaded_instances=[dict(id="bad")])]})
    assert req.url.path == "/v1/chat/completions"
    body=json.loads(req.content)
    assert body["stream"] and "genkey" not in body and body["model"] in ("demo","demo:latest")
    return httpx.Response(200,text='data: {"choices":[{"delta":{"content":"oi"},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n')


@pytest.mark.parametrize("kind,port,model",[("ollama",11434,"demo:latest"),("lmstudio",1234,"demo")])
def test_local_stream(tmp_path,kind,port,model):
    async def run():
        hub=fixture(tmp_path,reply)
        assert hub.active=="central"
        target=Target(kind=kind,port=port,model=model)
        assert [x["id"] for x in await hub.probe(target)]==[model]
        await hub.select(target)
        hub=Hub(hub._engine,httpx.MockTransport(reply))
        assert hub.active==kind
        hub.begin()
        payload,limits=await hub.prepare([dict(role="user",content="oi")],Profile())
        assert limits["effective_output"]>0
        chunks=[x async for x in hub.stream(dict(payload,genkey="unused"))]
        assert chunks[0]["choices"][0]["delta"]["content"]=="oi"
        hub.end()
        async with hub._engine.generation_lock:
            with pytest.raises(ValueError):
                await hub.select(Target(kind="central"))
        await hub.select(Target(kind="central"))
        assert hub.active=="central" and hub.settings()["targets"][kind]["model"]==model
    asyncio.run(run())


def test_local_boundaries(tmp_path):
    for extra in [dict(port=443),dict(url="https://example.com"),dict(kind="api")]:
        with pytest.raises(ValueError):
            Target(**({"kind":"ollama","port":11434}|extra))
    attempts=[]
    def redirect(req):
        attempts.append(req)
        return httpx.Response(307,headers={"location":"https://example.com"})
    hub=fixture(tmp_path,redirect)
    with pytest.raises(ValueError):
        asyncio.run(hub.select(Target(kind="ollama",port=11434,model="demo")))
    assert len(attempts)==1 and hub.active=="central"


def test_cancel(tmp_path):
    async def run():
        started=asyncio.Event()
        async def handler(req):
            if req.url.path!="/v1/chat/completions":
                return reply(req)
            started.set()
            await asyncio.Event().wait()
        hub=fixture(tmp_path,handler)
        await hub.select(Target(kind="ollama",port=11434,model="demo:latest"))
        hub.begin()
        payload,_=await hub.prepare([],Profile())
        async def read():
            return [x async for x in hub.stream(payload)]
        task=asyncio.create_task(read())
        await asyncio.wait_for(started.wait(),2)
        await hub.abort()
        assert await asyncio.wait_for(task,2)==[] and hub.cancelled
    asyncio.run(run())

@pytest.mark.parametrize("bad",["cloud","gone","protected","invalid"])
def test_no_fallback_or_leaking_response(tmp_path,bad):
    requests=[]
    def handler(req):
        requests.append(req.url.path)
        if bad=="cloud" and req.url.path=="/api/show":
            return httpx.Response(200,json=dict(remote_host="cloud",capabilities=["completion"]))
        if bad=="gone":
            return httpx.Response(200,json={"models":[]})
        if bad=="protected":
            return httpx.Response(401,text="secret-sentinel")
        if bad=="invalid":
            return httpx.Response(200,text="secret-sentinel")
        return reply(req)
    async def run():
        hub=fixture(tmp_path,reply)
        await hub.select(Target(kind="ollama",port=11434,model="demo:latest"))
        hub.transport=httpx.MockTransport(handler)
        status=await hub.status()
        assert not status["connected"] and "secret-sentinel" not in status["error"]
        with pytest.raises(ValueError):
            await hub.prepare([],Profile())
        assert hub.active=="ollama"
        assert set(requests)<={"/api/ps","/api/show"}
    asyncio.run(run())


def test_oversize_context_and_missing_tools(tmp_path):
    async def run():
        hub=fixture(tmp_path,reply)
        await hub.select(Target(kind="lmstudio",port=1234,model="demo"))
        with pytest.raises(ValueError,match="Contexto"):
            await hub.prepare([{"role":"user","content":"x"*8000}],Profile())
        with pytest.raises(ValueError,match="Ferramentas"):
            await hub.prepare([],Profile(),tools=[{}])
    asyncio.run(run())
