"""Inference contract. Process ownership and scheduling stay with the local engine."""
import asyncio
import uuid
from collections.abc import AsyncIterator
from typing import Protocol

from .domain import Profile
from .engine import Engine


class InferenceProvider(Protocol):
    def begin(self) -> None: ...

    def end(self) -> None: ...

    @property
    def cancelled(self) -> bool: ...

    @property
    def abort_event(self) -> asyncio.Event: ...

    @property
    def request_key(self) -> str | None: ...

    async def status(self) -> dict: ...

    async def thinking_control(self) -> bool | None: ...

    async def prepare(
        self, messages: list, profile: Profile, tools: list | None = None,
        allow_overflow: bool = False,
    ) -> tuple[dict, dict]: ...

    def stream(self, payload: dict) -> AsyncIterator[dict]: ...

    async def abort(self) -> dict: ...


class LocalProvider:
    def __init__(self, engine: Engine):
        self._engine = engine

    def begin(self):
        self._engine.request_key = uuid.uuid4().hex
        self._engine.cancelled = False
        self.abort_event.clear()

    def end(self):
        self._engine.request_key = None

    @property
    def cancelled(self):
        return self._engine.cancelled

    @property
    def abort_event(self) -> asyncio.Event:
        return self._engine.abort_event

    @property
    def request_key(self) -> str | None:
        return self._engine.request_key

    async def status(self) -> dict:
        return await self._engine.status()

    async def thinking_control(self) -> bool | None:
        return await self._engine.thinking_control()

    async def prepare(
        self, messages: list, profile: Profile, tools: list | None = None,
        allow_overflow: bool = False,
    ) -> tuple[dict, dict]:
        return await self._engine.prepare(messages, profile, tools, allow_overflow=allow_overflow)

    def stream(self, payload: dict) -> AsyncIterator[dict]:
        # Preserve the original iterator and its cleanup on cancellation.
        return self._engine.stream(payload)

    async def abort(self) -> dict:
        return await self._engine.abort()
