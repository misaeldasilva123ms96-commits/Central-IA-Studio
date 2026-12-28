"""Confirmed API requests. Only agent tasks may enter the shared tool loop."""
import asyncio
import json
import math
import secrets
import ssl
import time
from contextlib import aclosing
from typing import Literal
from urllib.parse import urlsplit

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from . import api_config, api_probe, api_tasks


class Preview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["chat", "agent"] = "chat"
    agent_mode: Literal["plan", "build"] = "plan"
    access: Literal["ask", "auto", "full"] = "ask"
    workspace: str = Field("", max_length=4096)
    internet: StrictBool = False
    skills: list[str] = Field(default_factory=list, max_length=3)
    auto_skills: StrictBool = False
    compact: StrictBool = False
    max_calls: int = Field(4, ge=1, le=8, strict=True)
    conversation: str
    revision: str
    content: str = Field(min_length=1, max_length=200000)
    system: str = Field("", max_length=100000)
    include_usage: StrictBool = True
    budget: int = Field(0, ge=0, le=10**9)


class Confirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str
    confirmed: StrictBool


ERRORS = {
    "unsupported": "Modelo sem suporte a ferramentas. Use o chat convencional.",
    "auth": "Chave inválida ou recusada.",
    "permission": "Permissão insuficiente.",
    "balance": "Saldo insuficiente.",
    "quota": "Saldo ou cota insuficiente.",
    "rate": "Limite de requisições atingido.",
    "model": "Modelo indisponível.",
    "usage_rejected": "O provedor recusou stream_options. Desmarque Solicitar consumo e confirme um novo envio.",
    "limit_rejected": "Limite recusado. Teste max_completion_tokens nas configurações.",
    "redirect": "Redirecionamento bloqueado.",
    "temporary": "Provedor temporariamente indisponível.",
    "tls": "Certificado ou conexão TLS inválida.",
    "timeout": "Tempo de resposta esgotado.",
    "connection": "Falha de conexão.",
    "blocked": "Destino bloqueado.",
    "incompatible": "Resposta de streaming incompatível ou incompleta.",
}


def settings(revision):
    try:
        record = api_config.read(api_config.WindowsVault())
    except Exception:
        raise HTTPException(503, "Cofre indisponível.") from None
    if not record or record["revision"] != revision:
        raise HTTPException(409, "Configuração alterada. Selecione a API novamente.")
    return record


def usage_refused(raw):
    try:
        error = json.loads(raw)["error"]
        param = error.get("param") or ""
        message = str(error.get("message", "")).lower()
        return (param in ("stream_options", "stream_options.include_usage", "include_usage")
                or "stream_options" in message or "include_usage" in message)
    except (KeyError, AttributeError, TypeError, ValueError, RecursionError):
        return False


async def frames(record, payload):
    buf = bytearray()
    lines = []
    async with aclosing(api_probe.wire(record["base_url"], record["key"], payload,
                                      maximum=8*1024*1024)) as response:
        async for status, chunk in response:
            buf.extend(chunk)
            if status != 200:
                if len(buf) > 131072:
                    buf.clear()
                    break
                continue
            while b"\n" in buf:
                pos = buf.index(10)
                line = bytes(buf[:pos]).rstrip(b"\r")
                del buf[:pos+1]
                if line.startswith(b"data:"):
                    lines.append(line[5:].lstrip())
                if not line and lines:
                    data = b"\n".join(lines)
                    lines.clear()
                    if data == b"[DONE]":
                        return
                    item = json.loads(data)
                    if "error" in item:
                        if "stream_options" in payload and usage_refused(data):
                            yield {"failure": "usage_rejected"}
                            return
                        raise ValueError
                    yield item
            if len(buf) > 524288:
                raise ValueError
        if status != 200:
            if status in (400, 422) and "stream_options" in payload and usage_refused(buf):
                yield {"failure": "usage_rejected"}
            else:
                yield {"failure": api_probe.classify(status, buf, False)}
        elif buf.strip() or lines:
            raise ValueError


class ApiProvider:
    def __init__(self):
        self.request_key = None
        self.cancelled = False
        self.pending = None
        self.abort_event = asyncio.Event()

    def begin(self):
        self.abort_event = asyncio.Event()
        self.request_key = secrets.token_hex(16)
        self.cancelled = False

    def end(self):
        self.request_key = None

    async def abort(self):
        self.abort_event.set()
        self.cancelled = True
        if self.pending:
            self.pending.cancel()
        return {"aborted": True}

    async def stream(self, record, payload):
        async with aclosing(frames(record, payload)) as source:
            while not self.cancelled:
                self.pending = asyncio.create_task(anext(source))
                try:
                    item = await asyncio.wait_for(self.pending, 90)
                except StopAsyncIteration:
                    return
                except asyncio.CancelledError:
                    if self.cancelled:
                        return
                    raise
                finally:
                    self.pending = None
                if not self.cancelled:
                    yield item


def prepare(store, value, record, mcp=None):
    cid = value.conversation
    with store.db() as db:
        row = db.execute("SELECT kind FROM conversations WHERE id=?", (cid,)).fetchone()
    if not row or row[0] != value.kind or not value.content.strip():
        raise ValueError("Use uma conversa de texto.")
    history = store.messages(cid)
    messages = [{"role": "system", "content": value.system}] if value.system else []
    # Retain rejected attempts in the local history, but send a retried prompt once.
    for index, message in enumerate(history):
        if message["role"] not in ("user", "assistant") or not message["content"]:
            continue
        if message["role"] == "user" and index+1 < len(history):
            reply = history[index+1]
            following = history[index+2] if index+2 < len(history) else {"role":"user", "content":value.content}
            if (reply["role"] == "assistant" and not reply["content"]
                    and reply.get("stats", {}).get("usage_rejected")
                    and following["role"] == "user" and following["content"] == message["content"]):
                continue
        messages.append({"role": message["role"], "content": message["content"]})
    messages.append({"role": "user", "content": value.content})
    output = record["max_output"]
    payload = {"model": record["model"], "messages": messages, "stream": True,
               record["parameter"]: output}
    if value.include_usage:
        payload["stream_options"] = {"include_usage": True}
    task = api_tasks.configure(store, value, history, payload, mcp, record)
    chars = len(json.dumps(payload, ensure_ascii=False))
    if any(record["key"] in m["content"] for m in messages):
        raise ValueError("Remova a credencial do texto antes de enviar.")
    used = store.get("api-used:"+cid, 0)
    factor = store.get("api-factor:"+value.revision, 1.25)
    estimate = math.ceil(chars / 3 * factor) + output
    if estimate > record["context"]:
        raise ValueError("Estimativa acima do contexto. Reduza o texto ou abra outra conversa.")
    if value.budget and estimate + used > value.budget:
        raise ValueError("Estimativa acima do limite de tokens da conversa.")
    return payload, dict(**task, estimate=estimate, used=used, reserve=output, chars=chars,
                         include_usage=value.include_usage,
                         has_attachments=any(m.get("attachments") for m in history),
                         history=len(history), model=record["model"], host=urlsplit(record["base_url"]).hostname)


def event(name, data):
    return "event: "+name+"\ndata: "+json.dumps(data, ensure_ascii=False)+"\n\n"


def safe_prefix(text, secret):
    # Hold possible secret/header prefixes across SSE boundaries.
    hold = 0
    for pattern in (secret.lower(), "authorization:"):
        lower = text.lower()
        if pattern in lower:
            raise ValueError
        for length in range(min(len(lower), len(pattern)-1), hold, -1):
            if lower.endswith(pattern[:length]):
                hold = length
                break
    return text[:len(text)-hold], text[len(text)-hold:]


async def generate(provider, record, payload, stats):
    buffered = ""
    try:
        async with aclosing(provider.stream(record, payload)) as stream:
            async for item in stream:
                if "failure" in item:
                    stats["usage_rejected"] = item["failure"] == "usage_rejected"
                    yield "error", ERRORS.get(item["failure"], ERRORS["incompatible"])
                    return
                model = api_probe.safe_model(item.get("model"), record["key"])
                if model:
                    stats["model"] = model
                usage = item.get("usage")
                if isinstance(usage, dict):
                    stats["usage"].update({k: usage[k] for k in (
                        "prompt_tokens", "completion_tokens", "total_tokens")
                        if type(usage.get(k)) is int and 0 <= usage[k] <= 10**9})
                for choice in item.get("choices", []):
                    delta = choice.get("delta") or {}
                    if delta.get("tool_calls") and payload.get("tools"):
                        yield "calls", delta["tool_calls"]
                    elif delta.get("tool_calls") or delta.get("function_call"):
                        raise ValueError
                    text, buffered = safe_prefix(buffered + (delta.get("content") or ""), record["key"])
                    if text:
                        yield "delta", text
                    reason = choice.get("finish_reason")
                    if reason == "tool_calls" and payload.get("tools"):
                        stats["finish_reason"] = reason
                    if reason in ("stop", "length", "content_filter"):
                        stats["finish_reason"] = reason
        if provider.cancelled:
            return
        if not stats["finish_reason"]:
            raise ValueError
        if buffered:
            yield "delta", buffered
        return
    except api_probe.Blocked:
        code = "blocked"
    except ssl.SSLError:
        code = "tls"
    except TimeoutError:
        code = "timeout"
    except OSError:
        code = "connection"
    except Exception:
        code = "incompatible"
    yield "error", ERRORS[code]


def mount(app, store, lock, broker, mcp):
    provider = ApiProvider()
    pending = {}

    @app.post("/api/chat-api/preview")
    async def preview(value: Preview):
        record = settings(value.revision)
        payload, info = prepare(store, value, record, mcp)
        token = secrets.token_urlsafe()
        pending.clear()
        pending[token] = (time.monotonic()+120, value, payload, info)
        asyncio.get_running_loop().call_later(120, pending.pop, token, None)
        return info | {"token": token}

    @app.post("/api/chat-api/send")
    async def send(confirm: Confirmation):
        plan = pending.pop(confirm.token, None)
        if not confirm.confirmed or not plan or time.monotonic() > plan[0]:
            raise HTTPException(409, "Confirme novamente o envio.")
        _, value, payload, info = plan
        record = settings(value.revision)
        if lock.locked() or prepare(store, value, record, mcp) != (payload, info):
            raise HTTPException(409, "Conversa ocupada ou alterada. Confira novamente.")
        history = store.messages(value.conversation)
        await lock.acquire()
        provider.begin()
        cid = value.conversation
        try:
            store.add_message(cid, "user", value.content)
            store.put("system:"+cid, value.system)
            store.put("api-used:"+cid, info["used"]+info["estimate"])
        except BaseException:
            provider.end()
            lock.release()
            raise

        async def events():
            started = time.monotonic()
            stats = info | dict(engine_kind="api", usage={}, finish_reason=None)
            parts = []
            try:
                if value.kind == "agent" or info["compact"]:
                    source = api_tasks.run(provider, record, payload, stats, store, value, broker, mcp, history, generate)
                else:
                    source = generate(provider, record, payload, stats)
                async with aclosing(source) as stream:
                    async for name, data in stream:
                        if name == "activity":
                            yield event("activity", data)
                        elif name == "error":
                            stats.update(error=data, finish_reason="erro")
                            yield event("error", {"detail": data})
                        else:
                            parts.append(data)
                            yield event("delta", {"content": data})
            finally:
                try:
                    if provider.cancelled or not stats["finish_reason"]:
                        stats["finish_reason"] = "interrompida"
                    stats["elapsed"] = time.monotonic() - started
                    stats["truncated"] = stats["finish_reason"] == "length"
                    usage = stats["usage"]
                    if not stats.get("calls") and "total_tokens" not in usage and {"prompt_tokens","completion_tokens"} <= usage.keys():
                        usage["total_tokens"] = usage["prompt_tokens"] + usage["completion_tokens"]
                    stats["generated_tokens"] = usage.get("completion_tokens")
                    used = stats.get("task_tokens") or usage.get("total_tokens") or info["estimate"]
                    store.put("api-used:"+cid, info["used"]+used)
                    if usage.get("prompt_tokens") and not stats.get("calls"):
                        factor = max(1.25, 3.75*usage["prompt_tokens"]/info["chars"])
                        store.put("api-factor:"+value.revision, factor)
                    store.add_message(cid, "assistant", "".join(parts), stats=stats)
                finally:
                    provider.end()
                    lock.release()
            yield event("done", stats)
        return StreamingResponse(events(), media_type="text/event-stream")

    return provider
