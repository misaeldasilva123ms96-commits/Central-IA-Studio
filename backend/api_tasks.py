"""Confirmed native tool calls use the same broker, executor and policies as local turns."""
import json
import math
import re
from contextlib import aclosing
from pathlib import Path

from jsonschema import Draft202012Validator

from . import api_config, context_memory, extensions
from .api_secrets import check
from .agent_tools import definitions, conversation_urls, user_query
from .domain import Profile
from .turns import configure_messages, run_turn


class TaskError(Exception):
    """Only fixed local messages may escape the task boundary."""


def configure(store, value, history, payload, mcp, record):
    compact = bool(value.compact and history)
    agent = value.kind == "agent"
    limit = value.max_calls if agent else 1 + int(compact)
    if compact and limit < 2:
        raise ValueError("A compactação precisa de uma chamada além da resposta.")
    eligible = []
    if agent:
        if record.get("tool_support") == "unsupported":
            raise ValueError("Modelo sem suporte a ferramentas. Use o chat convencional.")
        if value.workspace and not Path(value.workspace).expanduser().is_dir():
            raise ValueError("Escolha uma pasta de projeto existente.")
        eligible = extensions.automatic_skills(store, value.skills, value.auto_skills)
        ids = value.skills + [s["id"] for s in eligible]
        tools = extensions.tools_for(store, definitions("agent", value.agent_mode,
                                                       value.workspace, value.internet))
        tools += extensions.activation_definition(eligible)
        tools += extensions.resource_definition(store, ids, "agent", value.agent_mode, value.workspace)
        tools += mcp.definitions("agent", value.agent_mode, value.internet)
        if not tools:
            raise ValueError("Nenhuma ferramenta disponível. Use o chat convencional.")
        messages = extensions.apply_skills(store, payload["messages"], value.skills)
        messages = extensions.automatic_context(messages, eligible)
        payload["messages"] = configure_messages(messages, tools, True, value.agent_mode)
        payload["tools"] = tools
    return dict(compact=compact, max_calls=limit, eligible_skills=[s["id"] for s in eligible])


def protect_transfer(action, options):
    # Leave the local decision intact for full access and installed skill reads.
    if options["access"] == "full" or action["name"] in ("load_skill", "read_skill_resource"):
        return
    indirect = action.get("provider") or action["name"] in (
        "run_command", "run_skill_script")
    path = Path(action.get("path") or "")
    sensitive_name = any(part.lower().rstrip(" .").startswith(
        ("credential", "secret", ".env", ".netrc", ".npmrc", ".pypirc", "id_ecdsa", "id_dsa"))
        or part.lower().rstrip(" .").endswith((".kdbx", ".keystore", ".ppk", ".jks"))
        for part in path.parts)
    if action.get("sensitive") or sensitive_name or action.get("outside") or indirect:
        action["approval"] = True
        warning = ("Atenção: arquivo ou resultado potencialmente sensível. O conteúdo sairá "
                   "do computador e será enviado a " + options["api_host"] + ".")
        action["preview"] = warning + "\n" + (action.get("preview") or "")


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def invalid_constant(_):
    raise ValueError


def checked_calls(fragments, tools, secret):
    calls = {}
    for part in fragments:
        index = part.get("index", 0)
        if type(index) is not int or not 0 <= index < 8 or part.get("type", "function") != "function":
            raise ValueError
        current = calls.setdefault(index, {"index":index, "id":"", "type":"function",
                                           "function":{"name":"", "arguments":""}})
        if part.get("id"):
            if current["id"] and part["id"] != current["id"]:
                raise ValueError
            current["id"] = part["id"]
        for field in ("name", "arguments"):
            current["function"][field] += part.get("function", {}).get(field) or ""
        if len(current["function"]["arguments"]) > 180000:
            raise ValueError
    schemas = {t["function"]["name"]:t["function"]["parameters"] for t in tools}
    for call in calls.values():
        fn = call["function"]
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", call["id"]) or fn["name"] not in schemas:
            raise ValueError
        args = json.loads(fn["arguments"], object_pairs_hook=unique_fields,
                          parse_constant=invalid_constant)
        schema = schemas[fn["name"]]
        if not isinstance(args, dict) or not Draft202012Validator(schema).is_valid(args):
            raise ValueError
        # Local tools require actual integers, even when JSON Schema accepts 1.0.
        for field, spec in schema.get("properties", {}).items():
            if field in args and isinstance(spec, dict) and spec.get("type") == "integer" and type(args[field]) is not int:
                raise ValueError
        check(call, secret)
        check(args, secret)
    if len({c["id"] for c in calls.values()}) != len(calls):
        raise ValueError
    return list(calls.values())


class TaskProvider:
    def __init__(self, provider, record, stats, store, value, generate):
        self.provider, self.record, self.stats = provider, record, stats
        self.store, self.value, self.generate = store, value, generate
        self.abort_event = provider.abort_event
        self.calls_left = stats["max_calls"]
        stats.update(calls=0, task_tokens=0, activities=[], estimate=0)
        self.complete_usage = True

    def check_result(self, result):
        check(result, self.record["key"])

    async def prepare(self, messages, profile, tools=None):
        payload = dict(model=self.record["model"], messages=messages, stream=True)
        payload[self.record["parameter"]] = profile.max_output
        if tools:
            payload["tools"] = tools
        if self.value.include_usage:
            payload["stream_options"] = {"include_usage": True}
        return payload, {}

    async def stream(self, payload):
        if self.abort_event.is_set():
            return
        if not self.calls_left:
            raise TaskError("Limite de chamadas atingido.")
        if api_config.read(api_config.WindowsVault()) != self.record:
            raise TaskError("Configuração alterada. Inicie uma nova tarefa.")
        self.check_result(payload)
        factor = self.store.get("api-factor:"+self.value.revision, 1.25)
        size = len(json.dumps(payload, ensure_ascii=False))
        estimate = math.ceil(size/3 * factor) + payload[self.record["parameter"]]
        if estimate > self.record["context"]:
            raise TaskError("A próxima chamada excederia o contexto. Tarefa interrompida.")
        total = self.stats["used"] + self.stats["task_tokens"]
        if self.value.budget and total + estimate > self.value.budget:
            raise TaskError("A próxima chamada excederia o limite de tokens da conversa.")
        self.calls_left -= 1
        self.stats["calls"] += 1
        self.stats["estimate"] += estimate
        self.stats["task_tokens"] += estimate
        self.store.put("api-used:"+self.value.conversation, total+estimate)
        step = dict(usage={}, finish_reason=None)
        fragments = []
        async with aclosing(self.generate(self.provider, self.record, payload, step)) as source:
            async for kind, data in source:
                if kind == "error":
                    self.stats["usage_rejected"] = step.get("usage_rejected", False)
                    raise TaskError(data)
                if kind == "calls":
                    fragments.extend(data)
                elif kind == "delta":
                    yield {"choices":[{"delta":{"content":data}}]}
        if self.abort_event.is_set():
            return
        usage = step["usage"]
        if "total_tokens" not in usage and {"prompt_tokens","completion_tokens"} <= usage.keys():
            usage["total_tokens"] = usage["prompt_tokens"] + usage["completion_tokens"]
        if usage.get("total_tokens"):
            self.stats["task_tokens"] += usage["total_tokens"]-estimate
        else:
            self.complete_usage = False
        for k, v in usage.items():
            self.stats["usage"][k] = self.stats["usage"].get(k,0)+v
        if not self.complete_usage:
            self.stats["usage"].pop("total_tokens", None)
        if step.get("model"):
            self.stats["model"] = step["model"]
        finish = step["finish_reason"]
        if fragments and finish == "stop":
            finish = "tool_calls"
        if bool(fragments) != (finish == "tool_calls"):
            raise ValueError
        delta = {}
        if fragments:
            delta["tool_calls"] = checked_calls(fragments, payload["tools"], self.record["key"])
        yield {"choices":[{"delta":delta,"finish_reason":finish}], "usage":usage}


async def run(provider, record, payload, stats, store, value, broker, mcp, history, generate):
    engine = TaskProvider(provider, record, stats, store, value, generate)
    profile = Profile(max_output=record["max_output"])
    messages = payload["messages"]
    tools = payload.get("tools", [])
    options = value.model_dump(include={"kind","agent_mode","access","internet","workspace","skills","auto_skills"})
    options.update(api_host=stats["host"], mcp=mcp, eligible_skills=stats["eligible_skills"],
                   loaded_skills=list(value.skills), typed_query=user_query(value.content),
                   trusted_urls=conversation_urls(history, value.content) if value.internet else set())
    activities = {}
    try:
        if stats["compact"]:
            previous = [m for m in messages[:-1] if m["role"] != "system"]
            summary_request, _ = await engine.prepare([
                {"role":"system", "content":context_memory.RULES},
                {"role":"user", "content":json.dumps(previous, ensure_ascii=False)}],
                Profile(max_output=min(512, profile.max_output)))
            summary = ""
            finish = None
            async for chunk in engine.stream(summary_request):
                choice = chunk["choices"][0]
                summary += choice["delta"].get("content","")
                finish = choice.get("finish_reason")
            if provider.cancelled:
                return
            if not summary.strip() or finish != "stop":
                raise TaskError("Compactação incompleta. O histórico original foi preservado.")
            messages = context_memory.inject_memory(messages, len(previous), summary)
            payload, _ = await engine.prepare(messages, profile, tools)
        async with aclosing(run_turn(engine,store,broker,value.conversation,messages,
                                     profile,payload,tools,True,options)) as turn:
            async for name, data in turn:
                if provider.cancelled:
                    return
                if name == "activity":
                    engine.check_result(data)
                    activities[data["id"]] = data
                    yield "activity", data
                if name == "chunk":
                    for choice in data.get("choices", []):
                        if choice.get("finish_reason"):
                            stats["finish_reason"] = choice["finish_reason"]
                        text = choice.get("delta",{}).get("content")
                        if text:
                            yield "delta", text
    except TaskError as exc:
        yield "error", str(exc)
    except Exception:
        yield "error", "Tarefa interrompida. Verifique a ferramenta, os argumentos e o provedor."
    finally:
        for activity in activities.values():
            if activity.get("status") in ("running", "approval"):
                activity.update(status="interrupted")
                activity.pop("approval_id", None)
        stats["activities"] = list(activities.values())
