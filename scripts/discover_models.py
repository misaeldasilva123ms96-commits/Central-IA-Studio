"""Collect public metadata only. Never download weights or promote a model."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re

import httpx

SOURCES = """
Qwen/Qwen3.5-0.8B Qwen/Qwen3.5-2B Qwen/Qwen3.5-4B Qwen/Qwen3.5-9B
Qwen/Qwen3.5-27B Qwen/Qwen3-Coder-30B-A3B-Instruct Qwen/Qwen3.6-35B-A3B
Qwen/Qwen2.5-0.5B-Instruct Qwen/Qwen2.5-Coder-1.5B-Instruct
LiquidAI/LFM2.5-230M-Base LiquidAI/LFM2.5-350M LiquidAI/LFM2.5-1.2B-Instruct
LiquidAI/LFM2-2.6B LiquidAI/LFM3-1.7B LiquidAI/LFM3-VL-2B LiquidAI/LFM3-Omni-2B
Nanbeige/Nanbeige4.3-3B ibm-granite/granite-4.2-3b ibm-granite/granite-4.2-8b
google/gemma-4-E2B-it google/gemma-4-E4B-it IFM/K2-Horizon-3.7B IFM/K2-Horizon-7B
nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B
openbmb/MiniCPM5-2B mistralai/Ministral-3-3B-Instruct-2512 microsoft/Phi-4-mini-instruct
HuggingFaceTB/SmolLM3-3B meta-llama/Llama-3.2-1B-Instruct mistralai/Mistral-7B-Instruct-v0.3
openai/whisper-tiny openai/whisper-small BAAI/bge-m3 BAAI/bge-reranker-v2-m3
microsoft/trocr-small-printed stabilityai/sd-turbo Wan-AI/Wan2.1-T2V-1.3B
hexgrad/Kokoro-82M HuggingFaceTB/SmolVLM-256M-Instruct
""".split()


PUBLISHERS = sorted({name.split("/")[0] for name in SOURCES})
IDENTIFIER = re.compile(r"[\w-]+/[\w-]+(?:\.[\w-]+)*", re.ASCII)


def discover(client, publisher):
    if publisher not in PUBLISHERS:
        raise ValueError("Fabricante não cadastrado")
    params = dict(author=publisher, sort="createdAt", direction=-1, limit=5)
    with client.stream(
        "GET",
        "https://huggingface.co/api/models",
        params=params,
        follow_redirects=False,
    ) as response:
        response.raise_for_status()
        raw = bytearray()
        for chunk in response.iter_bytes(65536):
            if len(raw) + len(chunk) > 2**20:
                raise ValueError("Lista acima do limite")
            raw.extend(chunk)
    rows = json.loads(raw)
    if not isinstance(rows, list):
        raise ValueError("Formato de resposta inválido")
    names = [item.get("id") for item in rows[:5] if isinstance(item, dict)]
    return [
        name
        for name in names
        if isinstance(name, str)
        and name.startswith(publisher + "/")
        and IDENTIFIER.fullmatch(name)
    ]


def inspect(client, repo):
    if not re.fullmatch(r"[\w-]+/[\w-]+(?:\.[\w-]+)*", repo, re.ASCII):
        raise ValueError("Identificador inválido")
    result = dict(repository=repo, reviewed=False)
    with client.stream(
        "GET", "https://huggingface.co/api/models/" + repo, follow_redirects=False
    ) as response:
        if response.status_code != 200:
            return dict(result, status=response.status_code)
        raw = bytearray()
        for chunk in response.iter_bytes(65536):
            if len(raw) + len(chunk) > 2**21:
                raise ValueError("Metadados acima do limite")
            raw.extend(chunk)
    item = json.loads(raw)
    if item["id"].casefold() != repo.casefold() or not re.fullmatch(
        "[0-9a-f]{40}", item["sha"]
    ):
        raise ValueError("Origem não confirmada")
    return dict(
        result,
        revision=item["sha"],
        created=item.get("createdAt"),
        license=(item.get("cardData") or {}).get("license"),
        architecture=(item.get("config") or {}).get("architectures"),
        task=item.get("pipeline_tag"),
        gated=item.get("gated"),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--recent", action="append", choices=PUBLISHERS, default=[])
    args = parser.parse_args()
    results = []
    with httpx.Client(timeout=15) as client:
        discoverable = list(SOURCES)
        for author in dict.fromkeys(args.recent):
            discoverable.extend(discover(client, author))
        for repo in dict.fromkeys(discoverable):
            try:
                results.append(inspect(client, repo))
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                results.append(
                    dict(repository=repo, reviewed=False, error=type(exc).__name__)
                )
    with args.report.open("x", encoding="utf8") as out:
        json.dump(
            dict(checked=datetime.now(timezone.utc).isoformat(), candidates=results),
            out,
            indent=2,
        )


if __name__ == "__main__":
    main()
