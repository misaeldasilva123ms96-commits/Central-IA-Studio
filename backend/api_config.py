"""Explicit local configuration. No credentials in Settings, Store or validation errors."""
import asyncio
import json
import re
import secrets

from fastapi import Request
from fastapi.responses import JSONResponse

from .api_probe import MODEL_ID, list_models, normalize, probe
from .api_vault import WindowsVault

_PARAMETERS = ("max_tokens", "max_completion_tokens")
_FIELDS = {"base_url", "model", "max_output", "context", "key"}


def validate(data, previous=None):
    if set(data) - {'token_mode'} != _FIELDS:
        raise ValueError
    base = normalize(data["base_url"])
    model, output, context = data["model"], data["max_output"], data["context"]
    if (not isinstance(model, str) or not MODEL_ID.fullmatch(model)
            or type(output) is not int or not 1 <= output <= 524288
            or type(context) is not int or not 128 <= context <= 2097152 or output >= context):
        raise ValueError
    mode = data.get('token_mode', 'default' if (output,context)==(512,4096) else 'manual')
    if mode not in ('manual','default','auto') or (mode=='default' and (output,context)!=(512,4096)):
        raise ValueError
    key = data["key"]
    if key == "" and previous and base == previous["base_url"]:
        key = previous["key"]
    if not isinstance(key, str) or not re.fullmatch(r"[!-~]{1,1536}", key):
        raise ValueError
    for secret in (key, previous and previous["key"]):
        if secret and (secret in model or secret.lower() in base.lower()):
            raise ValueError
    tool_support = "unknown"
    parameter = "max_tokens"
    if previous and (base, model) == (previous["base_url"], previous["model"]):
        parameter = previous["parameter"]
        if previous["key"] == key:
            tool_support = previous["tool_support"]
    return dict(base_url=base, model=model, max_output=output, context=context, key=key,
                parameter=parameter, tool_support=tool_support, token_mode=mode)


def read(vault):
    raw = vault.read()
    if raw is None:
        return None
    record = json.loads(raw)
    revision = record.pop("revision")
    if not re.fullmatch("[0-9a-f]{32}", revision):
        raise ValueError
    parameter = record.pop("parameter", "max_tokens")
    support = record.pop("tool_support", "unknown")
    if support not in ("unknown","supported","unsupported") or parameter not in _PARAMETERS:
        raise ValueError
    return validate(record) | {"revision": revision, "parameter": parameter, "tool_support": support}


def public(record):
    if not record:
        return {"configured": False}
    return {k: record[k] for k in ("base_url", "model", "max_output", "context", "revision", "parameter", "tool_support", "token_mode")} | {
        "configured": True}


def error(status, detail):
    return JSONResponse({"detail": detail}, status_code=status)


async def body(request):
    # Never put the key into FastAPI's validation response or an HTTP exception.
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
        raise ValueError
    buf = bytearray()
    async for chunk in request.stream():
        if len(buf) + len(chunk) > 8192:
            raise ValueError
        buf.extend(chunk)
    data = json.loads(buf)
    if not isinstance(data, dict):
        raise ValueError
    return data


def mount(app):
    lock = asyncio.Lock()

    @app.post("/api/provider/{action}", include_in_schema=False)
    async def configure(action: str, request: Request):
        if action not in ("status", "save", "remove", "test", "models"):
            return error(404, "Ação desconhecida.")
        try:
            data = await body(request)
        except Exception:
            return error(400, "Solicitação inválida.")
        if lock.locked():
            return error(409, "Aguarde o término da operação.")
        async with lock:
            try:
                vault = WindowsVault()
                record = read(vault)
                if action == "status":
                    return public(record)
                if action == "models":
                    if set(data) != {"base_url", "key", "confirmed", "revision"} or data["confirmed"] is not True:
                        return error(400, "Confirme a consulta de modelos.")
                    if data["key"] == "" and (not record or record["revision"] != data["revision"]):
                        return error(409, "Configuração alterada. Reabra o painel.")
                    try:
                        base = normalize(data["base_url"])
                        key = data["key"]
                        if key == "" and base == record["base_url"]:
                            key = record["key"]
                        if (not isinstance(key, str) or not re.fullmatch(r"[!-~]{1,1536}", key)
                                or key.lower() in base.lower()):
                            raise ValueError
                    except ValueError:
                        return error(400, "Confira o endereço HTTPS e informe a chave desse provedor.")
                    return await list_models(base, key)
                if action == "save":
                    try:
                        updated = validate(data, record)
                    except ValueError:
                        return error(400, "Confira o HTTPS, o modelo, os limites e a chave. "
                                     "Ao mudar o endereço, informe a chave novamente.")
                    updated["revision"] = secrets.token_hex(16)
                    vault.write(json.dumps(updated).encode())
                    return public(updated)
                if not record or data.get("revision") != record["revision"]:
                    return error(409, "Configuração alterada. Reabra as configurações.")
                if action == "remove":
                    vault.delete()
                    return public(None)
            except Exception:
                return error(503, "Gerenciador de Credenciais do Windows indisponível.")
            parameter = data.pop("parameter", record["parameter"])
            if (parameter not in _PARAMETERS or set(data) != {"revision", "confirmed", "tools"}
                    or data["confirmed"] is not True or type(data["tools"]) is not bool):
                return error(400, "Confirme o teste e o possível custo.")
            result = await probe(public(record) | {"parameter": parameter}, record["key"], data["tools"])
            changes = {}
            if parameter != record["parameter"] and result.get("code") in ("plain", "supported", "inconclusive"):
                changes["parameter"] = parameter
            if data["tools"] and result.get("code") in ("supported", "unsupported"):
                changes["tool_support"] = result["code"]
            if changes:
                try:
                    if read(vault) != record:
                        return error(409, "Configuração alterada durante o teste. Reabra o painel.")
                    vault.write(json.dumps(record | changes).encode())
                except Exception:
                    return error(503, "Teste realizado. Não foi possível salvar o parâmetro no cofre.")
                result.update(changes)
            return result
