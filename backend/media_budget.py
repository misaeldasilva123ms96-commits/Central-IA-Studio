"""Conservative planning for shared-memory laptops. Estimates are not reservations."""
import math

MIB = 1024**2


def budget(total, available, width=192, height=192, frames=5):
    tier = 32 if total >= 28*1024*MIB else 16 if total >= 14*1024*MIB else 8
    preset = {8:'amostra',16:'teste_rapido',32:'equilibrado'}[tier]
    # Observed ~3 GiB during Wan text encoding. Add headroom for Windows,
    # buffers and temporal/spatial growth. Never treat shared VRAM as free RAM.
    graph = math.ceil(256 * (width * height / 192**2) * ((frames+3)//4) / 2)
    required = 3072 + 768 + graph
    return dict(graph_mib=graph, deficit_mib=max(0,required-available//MIB), tier=tier, preset=preset, available_mib=available//MIB,
                minimum_mib=required, sufficient=available>=required*MIB,
                reserve_mib=768, sequential=tier==8 or available<6*1024*MIB)
