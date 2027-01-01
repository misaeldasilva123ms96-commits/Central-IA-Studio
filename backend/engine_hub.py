"""Explicit local inference services. No cloud credentials or remote destinations."""
import json
from contextlib import asynccontextmanager
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field

from .providers import LocalProvider


class Target(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["central", "ollama", "lmstudio"]
    port: int = Field(default=11434, ge=1024, le=65535, strict=True)
    model: str = Field(default="", max_length=256)


def local_id(name):
    return (isinstance(name, str) and 0 < len(name) <= 256 and name.isprintable()
            and not any(x in name.lower() for x in ("cloud", "://", "..", "\\")))


def check(response):
    if response.is_success:
        return
    if response.is_redirect:
        raise ValueError("Redirecionamento local recusado.")
    if response.status_code in (401, 403):
        raise ValueError("Serviço protegido. Este adaptador local não envia credenciais.")
    raise ValueError(f"Serviço local retornou HTTP {response.status_code}. Confira a porta e o modelo.")


@asynccontextmanager
async def connection(target, transport):
    try:
        async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{target.port}",
                                     trust_env=False, follow_redirects=False,
                                     timeout=httpx.Timeout(4, connect=2), transport=transport) as client:
            yield client
    except httpx.TimeoutException:
        raise ValueError("Tempo de espera do serviço local esgotado.") from None
    except httpx.HTTPError:
        raise ValueError("Serviço local indisponível. Confira se está em execução e verifique a porta.") from None
    except (json.JSONDecodeError, UnicodeError, KeyError, TypeError, AttributeError):
        raise ValueError("Resposta incompatível do serviço local.") from None


async def metadata(client, path, body=None):
    async with client.stream("POST" if body else "GET", path, json=body) as response:
        check(response)
        data = bytearray()
        async for part in response.aiter_bytes():
            if len(data) + len(part) > 4*1024**2:
                raise ValueError("Metadados locais grandes demais.")
            data.extend(part)
        return json.loads(data)


class Hub(LocalProvider):
    def __init__(self, engine, transport=None):
        super().__init__(engine)
        self.transport = transport
        saved = engine.store.get("local_services", {})
        self.active = saved.get("active", "central")
        self.targets = {key: Target.model_validate(value)
                        for key, value in saved.get("targets", {}).items()}

    def settings(self):
        return dict(active=self.active, targets={k:v.model_dump() for k,v in self.targets.items()})

    async def probe(self, target):
        if target.kind == "central":
            raise ValueError("Use o estado do motor integrado.")
        ollama = target.kind == "ollama"
        result = []
        async with connection(target, self.transport) as client:
            data = await metadata(client, "/api/ps" if ollama else "/api/v1/models")
            if not isinstance(data["models"], list):
                raise ValueError("Lista de modelos inválida.")
            for item in data["models"]:
                if item.get("remote_host") or item.get("remote_model"):
                    continue
                if ollama:
                    if item.get("size", 0) <= 0:
                        continue
                    instances = [(item["name"], item.get("context_length"))]
                else:
                    if item.get("type") != "llm" or item.get("size_bytes", 0) <= 0:
                        continue
                    instances = [(i["id"], i["config"].get("context_length"))
                                 for i in item["loaded_instances"]]
                for name, context in instances:
                    if not local_id(name) or type(context) is not int or context < 256:
                        continue
                    caps = item.get("capabilities") or {}
                    tools = not ollama and caps.get("trained_for_tool_use") is True
                    vision = not ollama and caps.get("vision") is True
                    if ollama and name == target.model:
                        info = await metadata(client, "/api/show", {"model":name, "verbose":False})
                        if info.get("remote_host") or info.get("remote_model"):
                            continue
                        flags = info.get("capabilities") or []
                        if "completion" not in flags:
                            continue
                        tools, vision = "tools" in flags, "vision" in flags
                    result.append(dict(id=name, context=context, tools=tools, vision=vision))
        return result

    async def current(self, target):
        matches = [m for m in await self.probe(target) if m["id"] == target.model]
        if len(matches) != 1:
            raise ValueError("Modelo local indisponível. Carregue-o no serviço e teste novamente.")
        return matches[0]

    async def select(self, target):
        if target.kind != "central":
            await self.current(target)
        engine = self._engine
        if engine.generation_lock.locked() or engine.lifecycle_lock.locked():
            raise ValueError("Aguarde a tarefa terminar para trocar de motor.")
        if engine.process and engine.process.poll() is None:
            raise ValueError("Pare o motor gerenciado antes de trocar.")
        state = self.settings()
        state["active"] = target.kind
        if target.kind != "central":
            state["targets"][target.kind] = target.model_dump()
        engine.store.put("local_services",state)
        self.active = target.kind
        if target.kind != "central":
            self.targets[target.kind] = target
        return state

    async def status(self):
        if self.active == "central":
            return await super().status()
        target = self.targets[self.active]
        base = dict(kind=target.kind, owned=False, model=target.model, active_path=None, pid=None)
        try:
            model = await self.current(target)
            return dict(base, state="ready", connected=True, context=model["context"],
                        tools=model["tools"], vision=model["vision"])
        except ValueError as error:
            return dict(base, state="disconnected", connected=False, error=str(error))

    async def thinking_control(self):
        return await super().thinking_control() if self.active == "central" else None

    async def prepare(self, messages, profile, tools=None, allow_overflow=False):
        if self.active == "central":
            return await super().prepare(messages, profile, tools, allow_overflow)
        target = self.targets[self.active]
        model = await self.current(target)
        if tools and not model["tools"]:
            raise ValueError("Ferramentas nativas não confirmadas pelo serviço.")
        if any(isinstance(m.get("content"), list) and any(p.get("type")=="image_url"
               for p in m["content"]) for m in messages):
            raise ValueError("Use o Central Engine com projetor para anexos visuais nesta etapa.")
        payload = dict(model=target.model, messages=messages, stream=True,
                       temperature=profile.temperature, top_p=profile.top_p)
        if tools:
            payload["tools"] = tools
        window = min(model["context"], profile.context)
        occupied = (len(json.dumps(payload,ensure_ascii=False))*5+11)//12
        output = max(0, min(profile.max_output, window - occupied - 8))
        if not output and not allow_overflow:
            raise ValueError("Contexto local esgotado. Reduza o histórico.")
        payload["max_tokens"] = output
        return payload, dict(model=target.model, requested_output=profile.max_output,
            effective_output=output, allocated_context=model["context"], request_context=window,
            occupied_context=occupied, thinking_requested=profile.thinking, thinking_applied=None,
            thinking_template_control=None, thinking_confirmed=False,
            warning="Contagem estimada. O serviço local controla o template e o raciocínio.")

    async def read(self, target, payload):
        await self.current(target)
        async with connection(target, self.transport) as client:
            async with client.stream("POST", "/v1/chat/completions", json=payload,
                                     timeout=httpx.Timeout(180,connect=3)) as response:
                check(response)
                finished = False
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if raw == "[DONE]":
                        break
                    chunk = json.loads(raw)
                    if chunk.get("error") or not isinstance(chunk.get("choices"),list):
                        raise ValueError("Falha na resposta do motor local.")
                    if len(chunk["choices"]) > 1:
                        raise ValueError("Resposta local com várias alternativas inesperadas.")
                    usage = chunk.get("usage")
                    if usage is not None:
                        if not isinstance(usage, dict):
                            raise ValueError("Consumo local inválido.")
                        chunk["usage"] = {k:v for k,v in usage.items()
                                          if k in ("prompt_tokens","completion_tokens","total_tokens")
                                          and type(v) is int and 0 <= v < 2**31}
                    chunk.pop("timings", None)
                    for choice in chunk["choices"]:
                        delta = choice.get("delta")
                        if not isinstance(delta, dict) or any(
                            delta.get(k) is not None and not isinstance(delta[k], str)
                            for k in ("content", "reasoning_content")
                        ):
                            raise ValueError("Trecho de resposta local inválido.")
                        if choice.get("finish_reason"):
                            finished = True
                    yield chunk
                if not finished:
                    raise ValueError("Resposta local interrompida ou incompleta.")

    def stream(self, payload):
        if self.active == "central":
            return super().stream(payload)
        clean = {k:v for k,v in payload.items() if k != "genkey"}
        return self._engine.cancellable(self.read(self.targets[self.active], clean))

    async def abort(self):
        if self.active == "central":
            return await super().abort()
        self._engine.cancelled = True
        self.abort_event.set()
        return {"interrupted":True, "method":"disconnect"}
