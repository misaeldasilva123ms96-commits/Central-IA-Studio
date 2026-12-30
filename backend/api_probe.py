"""Single, owner-confirmed compatibility probe. No chat history or executable tools."""
import asyncio
import ipaddress
import json
import re
import socket
import ssl
from urllib.parse import urlsplit

import h11

from .web import public_address


class Blocked(ValueError):
    pass


def public_ip(value):
    ip = ipaddress.ip_address(value)
    if not public_address(str(ip)) or str(ip) == "168.63.129.16":
        raise Blocked
    if ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo
                            or ip not in ipaddress.ip_network("2000::/3")):
        raise Blocked
    return ip


def normalize(url):
    if (not isinstance(url, str) or len(url) > 512 or not url.isascii()
            or not re.fullmatch(r"https://[a-zA-Z0-9.\[\]:-]+(?:/[a-zA-Z0-9._~-]+)*/?", url)):
        raise Blocked
    u = urlsplit(url)
    host = u.hostname
    if not host or u.netloc.endswith(":") or u.port == 0 or any(
            p in (".", "..") for p in u.path.split("/")):
        raise Blocked
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if (not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]", host)
                or host.endswith((".local", ".internal", ".localhost", ".lan", ".home.arpa"))):
            raise Blocked from None
    else:
        public_ip(host)
    authority = f"[{host}]" if ":" in host else host
    if u.netloc.lower() != authority + (f":{u.port}" if u.port else ""):
        raise Blocked
    if u.port and u.port != 443:
        authority += f":{u.port}"
    return "https://" + authority + u.path.rstrip("/")


async def connect(host, port):
    loop = asyncio.get_running_loop()
    answers = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not answers:
        raise ConnectionError
    addresses = [public_ip(row[4][0]) for row in answers]
    addresses = list(dict.fromkeys(addresses))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    deadline = loop.time() + 18
    for index, ip in enumerate(addresses):
        remaining = len(addresses) - index
        try:
            async with asyncio.timeout((deadline - loop.time()) / remaining):
                return await connect_ip(loop, host, port, ip, context)
        except ssl.SSLError:
            raise
        except OSError:
            if remaining == 1:
                raise


async def connect_ip(loop, host, port, ip, context):
    sock = socket.socket(socket.AF_INET6 if ip.version == 6 else socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.setblocking(False)
        await loop.sock_connect(sock, (str(ip), port))
        if public_ip(sock.getpeername()[0]) != ip:
            raise Blocked
        return await asyncio.open_connection(sock=sock, ssl=context, server_hostname=host)
    except BaseException:
        sock.close()
        raise


async def exchange(base, key, payload):
    raw = bytearray()
    async for status, chunk in wire(base, key, payload):
        raw.extend(chunk)
    return status, bytes(raw)


OPENROUTER = "https://openrouter.ai/api/v1"
MODEL_ID = re.compile(r"[a-zA-Z0-9_./:@+~-]{1,200}")


async def wire(base, key, payload, *, maximum=131072, catalog=False):
    url = urlsplit(normalize(base))
    reader, writer = await connect(url.hostname, url.port or 443)
    try:
        body = b"" if catalog else json.dumps(payload).encode()
        conn = h11.Connection(h11.CLIENT)
        headers = [(b"Host", url.netloc.encode()), (b"Content-Type", b"application/json"),
                   (b"Authorization", b"Bearer " + key.encode("ascii")),
                   (b"Content-Length", str(len(body)).encode()), (b"Connection", b"close")]
        suffix = "/chat/completions"
        if catalog:
            suffix = "/models/user" if normalize(base) == OPENROUTER else "/models"
        request = h11.Request(method=b"GET" if catalog else b"POST",
                              target=(url.path + suffix).encode(), headers=headers)
        for event in (request, h11.Data(data=body), h11.EndOfMessage()):
            writer.write(conn.send(event))
        await writer.drain()
        status, received = None, 0
        while True:
            event = conn.next_event()
            if event is h11.NEED_DATA:
                chunk = await reader.read(16384)
                received += len(chunk)
                if received > maximum:
                    raise ValueError
                conn.receive_data(chunk)
            elif isinstance(event, h11.Response):
                status = event.status_code
                yield status, b""
                if 300 <= status < 400:
                    return
            elif isinstance(event, h11.Data):
                yield status, bytes(event.data)
            elif isinstance(event, h11.EndOfMessage):
                return
            elif not isinstance(event, h11.InformationalResponse):
                raise ValueError
    finally:
        writer.close()


def classify(status, raw, tools, model=None):
    if 300 <= status < 400:
        return "redirect"
    if status in (401, 403):
        return "auth" if status == 401 else "permission"
    if status == 402:
        return "balance"
    if status >= 500:
        return "temporary"
    try:
        body = json.loads(raw)
    except (ValueError, RecursionError):
        body = {}
    if not isinstance(body, dict):
        body = {}
    error = body.get("error")
    error = error if isinstance(error, dict) else {}
    code = error.get("code") or error.get("type")
    if status in (400, 429) and code in ("insufficient_quota", "insufficient_balance"):
        return "quota"
    if status == 429:
        return "rate"
    if status in (400, 404) and code == "model_not_found":
        return "model"
    if status in (400, 422):
        message = error.get("message")
        message = message.lower() if isinstance(message, str) else ""
        if ((error.get("param") == "max_tokens" and code in (
                "unsupported_parameter", "unknown_parameter", "unrecognized_parameter"))
                or ("max_tokens" in message and any(term in message for term in (
                    "not supported", "unsupported parameter", "unknown parameter",
                    "unrecognized request argument", "use max_completion_tokens")))):
            return "limit_rejected"
    if tools and status in (400, 422) and (code == "tools_not_supported" or (
            code == "unsupported_parameter" and error.get("param") == "tools")):
        return "unsupported"
    if status != 200 or "error" in body:
        return "incompatible"
    try:
        choice = body["choices"][0]
        if isinstance(choice, dict) and choice.get("finish_reason") == "length":
            return "truncated"
        msg = choice["message"]
        if msg["role"] != "assistant":
            return "incompatible"
        calls = msg.get("tool_calls")
        if tools and isinstance(calls, list) and len(calls) == 1:
            fn = calls[0]["function"]
            if (calls[0]["type"] == "function" and fn["name"] == "studio_ping"
                    and json.loads(fn["arguments"]) == {}):
                return "supported"
        if isinstance(msg.get("content"), str) and msg["content"].strip():
            return "inconclusive" if tools else "plain"
    except (TypeError, KeyError, IndexError, ValueError, RecursionError):
        pass
    return "incompatible"


async def probe(settings, key, tools):
    prompt = "Call studio_ping with no arguments." if tools else "Reply only OK."
    payload = dict(model=settings["model"], messages=[dict(role="user", content=prompt)],
                   stream=False)
    parameter = settings.get("parameter", "max_tokens")
    payload[parameter] = min(settings["max_output"], 128)
    if tools:
        payload["tools"] = [dict(type="function", function=dict(
            name="studio_ping", parameters={"type": "object", "properties": {}}))]
    try:
        async with asyncio.timeout(20):
            status, raw = await exchange(settings["base_url"], key, payload)
        code = classify(status, raw, tools, settings["model"])
        if code == "limit_rejected" and parameter != "max_tokens":
            code = "incompatible"
    except Blocked:
        code = "blocked"
    except ssl.SSLError:
        code = "tls"
    except TimeoutError:
        code = "timeout"
    except OSError:
        code = "connection"
    except Exception:
        code = "incompatible"
    result = {"code": code}
    if code in ("plain", "supported", "truncated", "inconclusive"):
        model = safe_model(json.loads(raw).get("model"), key)
        if model and model != settings["model"]:
            result["model"] = model
    return result


def safe_model(value, key):
    if (isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_./:@+~ -]{1,200}", value)
            and key not in value):
        return value
    return None


def model_limits(item):
    """Use conservative response reservations, never the full output allowance."""
    top = item.get("top_provider")
    sources = [item, top] if isinstance(top, dict) else [item]

    def smallest(names, minimum, default):
        values = (source.get(name) for source in sources for name in names)
        return min((v for v in values if type(v) is int and v >= minimum), default=default)

    window = smallest(("context_length", "context_window", "max_context_length"), 128, None)
    context = min(window, 2097152) if window else None
    output = smallest(("max_completion_tokens", "max_output_tokens"), 1, 2048)
    return {"context": context, "max_output": min(output, context // 4, 2048) if context else min(output,512)}


async def list_models(base, key):
    """Read only model identifiers. No inference, redirects, retries or persistence."""
    try:
        async with asyncio.timeout(25):
            body = bytearray()
            async for status, chunk in wire(base, key, None, maximum=8*1024*1024, catalog=True):
                body.extend(chunk)
            if status in (404, 405, 501):
                return {"code": "no_catalog"}
            if status != 200:
                return {"code": classify(status, bytes(body), False)}
            data = json.loads(body)["data"]
            if not isinstance(data, list) or len(data) > 10000:
                return {"code": "no_catalog"}
            models = {}
            for item in data:
                value = item.get("id") if isinstance(item, dict) else None
                if (isinstance(value, str) and MODEL_ID.fullmatch(value)
                        and key not in value and not value.lower().startswith("sk-")):
                    models[value] = model_limits(item)
            if models:
                return {"code": "ok", "models": sorted(models, key=str.casefold), "limits": models}
            return {"code": "no_catalog"}
    except Blocked:
        return {"code": "blocked"}
    except ssl.SSLError:
        return {"code": "tls"}
    except TimeoutError:
        return {"code": "timeout"}
    except OSError:
        return {"code": "connection"}
    except Exception:
        return {"code": "no_catalog"}
