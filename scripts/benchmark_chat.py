"""Run from the project root via python -m scripts.benchmark_chat. Use trusted local files."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
import socket
import subprocess
import threading
import time

import httpx
import psutil

from backend.domain import build_command, Profile
from backend.gguf import metadata
from scripts.evaluate_chat import cases, correct
from scripts import benchmark_094


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def free():
    return psutil.virtual_memory().available // 1048576


def run(p, exe, context, w, suite='092'):
    m = metadata(p)
    r = dict(
        suite=suite,
        system=platform.system(),
        cpu=platform.processor(),
        ram_bytes=psutil.virtual_memory().total,
        threads=2,
        temperature=0,
        max_tokens=24,
        context=context,
        model=p.name,
        arch=m["general.architecture"],
        template=m["has_template"],
        thinking=m["thinking_switch_in_template"],
        free=free(),
        peak=0,
    )
    print(r, flush=True)
    required = (p.stat().st_size + 1048575) // 1048576 + 2048
    if context >= 4096:
        required = max(required, 3072)
    if free() < required:
        return r | dict(skip="RAM")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    args = build_command(
        exe, p, Profile(threads=2, context=context, cache_ram_mib=0), port
    )
    start = time.monotonic()
    with (
        (w / (suite + "-" + str(context) + "-" + p.stem + ".log")).open("xb") as log,
        httpx.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=90
        ) as c,
    ):
        proc = subprocess.Popen(
            args,
            stdout=log,
            stderr=log,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

        def guard():
            ps = psutil.Process(proc.pid)
            while proc.poll() is None:
                available = free()
                if available < 1536 or time.monotonic() - start > 900:
                    r["stopped"] = available
                    r["reason"] = "RAM" if available < 1536 else "timeout"
                    proc.terminate()
                    return
                try:
                    r["peak"] = max(r["peak"], ps.memory_info().rss // 1048576)
                except psutil.NoSuchProcess:
                    return
                time.sleep(0.15)

        t = threading.Thread(target=guard)
        t.start()
        try:
            while proc.poll() is None:
                try:
                    if c.get("/props").is_success:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.3)
            if proc.poll() is not None:
                return r | dict(exit=proc.returncode)
            r["load"] = round(time.monotonic() - start, 2)
            answers = r["answers"] = []

            questions = benchmark_094.cases if suite == 'central100-v1' else cases
            for domain, question, expected in questions():
                payload = dict(
                    messages=[dict(role="user", content=question)],
                    temperature=0,
                    max_tokens=24,
                    stream=True,
                )
                if r["thinking"]:
                    payload["chat_template_kwargs"] = {"enable_thinking": False}
                begin = time.monotonic()
                first = None
                answer = ""
                finished = False
                with c.stream("POST", "/v1/chat/completions", json=payload) as resp:
                    resp.raise_for_status()
                    for line in resp.iter_lines():
                        if line.strip() == "data: [DONE]":
                            finished = True
                            break
                        if line.startswith("data: ") and "[DONE]" not in line:
                            data = json.loads(line[6:])
                            if data.get("choices"):
                                piece = data["choices"][0]["delta"].get("content") or ""
                                if piece and first is None:
                                    first = round(time.monotonic() - begin, 3)
                                answer += piece
                if not finished:
                    return r | dict(error="incomplete_stream")
                answers.append(
                    [
                        domain,
                        correct(answer, expected),
                        first,
                        round(time.monotonic() - begin, 3),
                        answer,
                    ]
                )
            if suite == "central100-v1":
                r["areas"] = benchmark_094.summarize(answers)
            r["complete"] = True
        except httpx.HTTPError as e:
            r["error"] = type(e).__name__
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(20)
            t.join()
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("092", "central100-v1"), default="092")
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--context", type=int, choices=(2048, 4096))
    parser.add_argument("models", type=Path, nargs="+")
    args = parser.parse_args()
    if args.engine.stem != "central-engine-nocuda" or not args.engine.is_file():
        parser.error("Selecione o Central Engine CPU local.")
    if len({p.stem.casefold() for p in args.models}) != len(args.models):
        parser.error("Use modelos com nomes distintos.")
    args.out.mkdir(parents=True, exist_ok=False)
    engine_hash = digest(args.engine)
    contexts = (args.context,) if args.context else (2048, 4096)
    for context in contexts:
        for model in args.models:
            sha = digest(model)
            result = run(model, args.engine, context, args.out, args.suite)
            result.update(
                sha256=sha, engine_sha256=engine_hash, bytes=model.stat().st_size
            )
            report = args.out / f"{args.suite}-{context}-{model.stem}.json"
            report.write_text(json.dumps(result, indent=2), encoding="utf8")
            time.sleep(3)


if __name__ == "__main__":
    main()
