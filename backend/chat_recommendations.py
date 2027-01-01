"""Conservative CPU recommendations for a signed, benchmarked catalog."""

from .chat_pilot import FLOORS, PILOT
from .media_budget import MIB, hardware_profile
from .update_bundle import version


def recommend(models, *, hardware, available, disk, current, purpose, max_size_gib=None):
    profile = hardware_profile(hardware, available)
    entries = []
    eligible = []
    for model in models:
        if max_size_gib is not None and model.size > max_size_gib * 1024 * MIB:
            continue
        reasons = []
        blocked = []
        weights = (model.size + MIB - 1) // MIB
        # The measured peak already includes resident weights and the 2048-token KV cache.
        # Keep a separate floor for cold loads, unpaged weights and allocator overhead.
        scores = [b for b in model.benchmarks if b.context == 2048 and b.samples >= 100]
        peak = max((b.peak_mib for b in scores), default=0)
        required = max(
            model.ram_mib, profile["reserve_mib"] + max(weights + 384, peak + 128)
        )
        ref = PILOT.get(model.id)
        measured = (ref and ref["sha256"] == getattr(model, "sha256", None)
                    and ref["size"] == model.size and hardware.get("ram_total", 0) >= 7168 * MIB)
        if measured:
            required = max(required, FLOORS[model.id], ref["peak"] + 2048)
        if not scores or len(scores) != 1:
            reasons.append("Sem medição comparável a 2.048 tokens")
        if purpose not in model.capabilities:
            reasons.append("Finalidade não confirmada")
        if profile["unconfirmed_cpu"] or (hardware.get("cpu_physical") or 0) < 2:
            reasons.append("CPU ou instruções sem confirmação")
        if (
            available < required * MIB
            or (not measured and weights > profile["max_gguf_mib"])
            or profile["below_minimum"]
        ):
            blocked.append("Memória insuficiente para recomendar agora")
        if disk < model.size + 256 * MIB:
            blocked.append("Espaço insuficiente para novo download")
        if version("v" + current) < version("v" + model.min_engine):
            blocked.append("Atualize o Studio para usar este modelo")
        status = "not_recommended" if blocked else "experimental" if reasons else "compatible"
        reasons.extend(blocked)
        entries.append(dict(id=model.id, required_mib=required, reasons=reasons,
                            compatibility=status))
        if not reasons:
            eligible.append((model.id, scores[0]))
    result = dict(
        choices={},
        entries=entries,
        context=2048,
        backend="cpu",
        threads=min(2, profile["threads"]),
        disk_mib=disk // MIB,
    )
    if not eligible:
        return result
    groups = {(b.suite, b.hardware, b.context, b.samples) for _, b in eligible}
    if len(groups) != 1:
        return result | dict(
            warning="Resultados de ambientes ou avaliações diferentes."
        )
    fastest = max(b.tokens_per_second for _, b in eligible)
    best = max(b.hits for _, b in eligible)
    if not best:
        return result

    # Maximize the weaker of relative throughput and exact-match score.
    def balanced(b):
        return min(b.tokens_per_second / fastest, b.hits / best)

    result["choices"]["memory"] = min(eligible, key=lambda pair: pair[1].peak_mib)[0]
    for label, score in (
        ("speed", lambda b: b.tokens_per_second),
        ("quality", lambda b: b.hits),
        ("balanced", balanced),
    ):
        result["choices"][label] = max(
            eligible, key=lambda pair: (score(pair[1]), -pair[1].peak_mib)
        )[0]
    for entry in entries:
        if entry["id"] == result["choices"]["balanced"]:
            entry["compatibility"] = "recommended"
    return result
