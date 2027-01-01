"""Explicit, CPU-only launch plans. Never mutate an active profile."""
import asyncio
import logging
import time
import subprocess

import psutil

MIB = 1024**2
# threads cap, context cap, batch, reply cap, prompt cache MiB, compaction threshold
PRESETS = {
    "eco": (2, 2048, 32, 384, 0, .65),
    "fast": (6, 2048, 128, 512, 0, .75),
    "balanced": (6, 4096, 128, 768, 64, .80),
    "quality": (8, 8192, 128, 2048, 128, .85),
    "max": (16, 8192, 512, 1536, 256, .80),
}


def free_bytes():
    return psutil.virtual_memory().available


def plan(profile, mode, cores, available, weights, projector=0):
    free = available // MIB
    files = (weights + projector + MIB - 1) // MIB
    room = free - files - 2048
    if mode != "custom":
        if mode not in PRESETS:
            raise ValueError("Perfil de execução desconhecido")
        cap, context, batch, reply, cache, threshold = PRESETS[mode]
        cores = max(1, cores or 1)
        threads = min(cap, max(1, cores - int(mode == "eco" or (cores > 2 and mode != "max"))))
        context = min(context, 2048 if room < 2048 else 4096 if room < 4096 else 8192)
        profile = profile.model_copy(update=dict(
            threads=threads, blas_threads=threads, context=context,
            batch_size=min(batch, 128 if room < 2048 else 512),
            cache_kv="f16" if mode == "quality" and room >= 4096 else "q8_0",
            flash_attention=True, gpu_layers=0, cache_ram_mib=cache if room >= 2048 else 0,
            prompt_cache=mode != "eco", max_output=min(reply, context//2),
            auto_compact=True, compact_trigger=threshold,
        ))
    # Planning allowance, not an architecture-specific KV calculation.
    kv = (profile.context + 7)//8 * (2 if profile.cache_kv in ("f16", "bf16") else 1)
    batch = profile.batch_size if profile.batch_size > 0 else 512
    required = files + 2048 + 256 + batch + kv + profile.cache_ram_mib
    return dict(profile=profile.model_dump(), available_mib=free, required_mib=required,
                risk=free < required, files_mib=files, kv_mib=kv)


class ActivityLock(asyncio.Lock):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine

    def release(self):
        self.engine.last_activity = time.monotonic()
        super().release()


async def unload_idle(engine, now):
    if (not engine.idle_minutes or engine.process is None
            or engine.ready_process is not engine.process or engine.process.poll() is not None
            or engine.generation_lock.locked() or engine.lifecycle_lock.locked()
            or now - engine.last_activity < engine.idle_minutes * 60):
        return False
    async with engine.generation_lock, engine.lifecycle_lock:
        await asyncio.to_thread(engine.stop)
    return True


async def monitor(engine, done):
    while not done.is_set():
        try:
            await asyncio.wait_for(done.wait(), timeout=30)
        except asyncio.TimeoutError:
            try:
                await unload_idle(engine, time.monotonic())
            except (OSError, RuntimeError, subprocess.TimeoutExpired):
                logging.getLogger(__name__).warning("Falha ao liberar o motor ocioso")
