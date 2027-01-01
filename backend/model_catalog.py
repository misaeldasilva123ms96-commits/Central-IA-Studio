"""Signed chat model metadata. Discovery and installation are separate operations."""

import base64
import hashlib
from . import update_bundle
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path, PureWindowsPath
from typing import Annotated, Literal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .update_bundle import PUBLIC_KEY

MAX_BYTES = 2 * 1024**2
Text = Annotated[str, Field(min_length=1, max_length=128, pattern=r"^[^\x00-\x1f]+$")]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Capability = Literal[
    "chat", "code", "tools", "reasoning", "documents", "vision", "json"
]


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)


class Benchmark(Record):
    suite: Digest
    hardware: Text
    context: int = Field(ge=256, le=1048576)
    samples: int = Field(gt=0)
    hits: int = Field(ge=0)
    peak_mib: int = Field(gt=0)
    tokens_per_second: float = Field(gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def valid_score(self):
        if self.hits > self.samples:
            raise ValueError("Resultado de avaliação inválido.")
        return self


# Additional publishers are restricted to the reviewed conversion, not all their repositories.
REVIEWED_REPOSITORIES = frozenset({
    "HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF",
    "bartowski/Mistral-7B-Instruct-v0.3-GGUF",
    "bartowski/Phi-3.5-mini-instruct-GGUF",
    "internlm/internlm2_5-1_8b-chat-gguf",

    "ibm-granite/granite-4.2-3b-GGUF",
    "openbmb/MiniCPM5-2B-GGUF",
    "LiquidAI/LFM2.5-1.2B-Instruct-GGUF",
    "bartowski/Qwen_Qwen3.5-2B-GGUF",
})


class Model(Record):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,79}$")
    name: Text
    publisher: Text
    repository: str = Field(
        pattern=r"^[a-zA-Z0-9_-]+/[a-zA-Z0-9][a-zA-Z0-9_-]*(\.[a-zA-Z0-9_-]+)*$",
        max_length=120,
    )
    revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    filename: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*\.gguf$", max_length=160)
    size: int = Field(gt=0, le=1024**4)
    sha256: Digest
    license: Text
    architecture: Text
    quantization: Text
    capabilities: list[Capability] = Field(min_length=1, max_length=7)
    min_engine: str = Field(pattern=r"^[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}$")
    ram_mib: int = Field(gt=0, le=1048576)
    released: date
    validated: date
    benchmarks: list[Benchmark] = Field(max_length=100)

    @field_validator("repository")
    @classmethod
    def trusted_repository(cls, value):
        if value.split("/", 1)[0] not in ("Qwen", "ggml-org", "unsloth") and value not in REVIEWED_REPOSITORIES:
            raise ValueError("Repositório de modelos não autorizado.")
        return value

    @property
    def url(self):
        return f"https://huggingface.co/{self.repository}/resolve/{self.revision}/{self.filename}"

    @model_validator(mode="after")
    def validate_metadata(self):
        if (
            self.validated < self.released
            or PureWindowsPath(self.filename).is_reserved()
        ):
            raise ValueError("Data ou nome de arquivo inválido.")
        return self


class Catalog(Record):
    kind: Literal["central-chat-catalog"]
    schema_version: Literal[1]
    version: int = Field(gt=0, le=2**53 - 1)
    models: list[Model] = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def unique(self):
        for field in ("id", "sha256", "filename"):
            if len({getattr(m, field).casefold() for m in self.models}) != len(
                self.models
            ):
                raise ValueError("Modelo duplicado.")
        return self


class CatalogCache:
    """Store both signed bytes and signature in one atomic SQLite transaction."""

    def __init__(self, directory, key=PUBLIC_KEY):
        self.path = Path(directory) / "model-catalog.sqlite3"
        self.key = Ed25519PublicKey.from_public_bytes(key)

    def verify(self, raw, signature):
        if hashlib.sha256(self.key.public_bytes_raw()).hexdigest() in update_bundle.REVOKED:
            raise ValueError("Chave revogada.")
        if len(raw) > MAX_BYTES or len(signature) != 88:
            raise ValueError("Tamanho de catálogo ou assinatura inválido.")
        try:
            self.key.verify(base64.b64decode(signature, validate=True), raw)
        except InvalidSignature as exc:
            raise ValueError("Assinatura de catálogo inválida.") from exc
        return Catalog.model_validate_json(raw)

    def read(self):
        if not self.path.exists():
            return None
        with closing(
            sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as db:
            row = db.execute(
                "SELECT data, signature FROM catalog WHERE id=1"
            ).fetchone()
            return self.verify(*row) if row else None

    def install(self, raw, signature):
        candidate = self.verify(raw, signature)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS catalog(id INTEGER PRIMARY KEY, data BLOB, signature BLOB)"
            )
            row = db.execute(
                "SELECT data, signature FROM catalog WHERE id=1"
            ).fetchone()
            if row:
                current = self.verify(*row)
                if raw == row[0]:
                    return current
                if candidate.version <= current.version:
                    raise ValueError(
                        "A nova revisão do catálogo deve ser superior à atual."
                    )
            db.execute("INSERT OR REPLACE INTO catalog VALUES(1,?,?)", (raw, signature))
        return candidate


def refresh(cache, client, *, confirmed=False, current="0.9.3"):
    """Only contact the project's repository after an explicit user action."""
    from .update_bundle import REPO

    if confirmed is not True:
        raise ValueError("Confirme a consulta ao GitHub.")
    # Older clients reject the additional publishers. Keep the original feed intact.
    channel = "chat-v2" if update_bundle.version("v" + current) >= (0, 9, 4) else "chat"
    base = f"https://raw.githubusercontent.com/{REPO}/main/catalog/{channel}"

    def fetch(suffix, limit):
        with client.stream(
            "GET",
            base + suffix,
            follow_redirects=False,
            headers={"Accept-Encoding": "identity"},
        ) as response:
            if (
                response.status_code != 200
                or response.headers.get("content-encoding", "identity") != "identity"
            ):
                raise ValueError(
                    "Catálogo indisponível. A última versão local foi preservada."
                )
            content = bytearray()
            for chunk in response.iter_bytes(65536):
                if len(content) + len(chunk) > limit:
                    raise ValueError("Arquivo do catálogo acima do limite.")
                content.extend(chunk)
            return bytes(content)

    return cache.install(fetch(".json", MAX_BYTES), fetch(".sig", 88))
