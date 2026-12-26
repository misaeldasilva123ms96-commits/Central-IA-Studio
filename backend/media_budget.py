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


def hardware_profile(hw, available):
    """Conservative suggestions only. Never add shared GPU memory to host RAM."""
    total = max(0, hw.get('ram_total') or 0)
    available = max(0, min(total, available))
    # Keep the validated media presets independent of chat capacity classes.
    classes = (4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 256)
    ram_class = max((g for g in classes if total >= g*1024*MIB), default=0)
    tier = budget(total, available)['tier']
    cores = hw.get('cpu_physical') or max(1, (hw.get('cpu_logical') or 1)//2)
    adapters = hw.get('gpus') or []
    devices = hw.get('devices') or []
    backends = sorted({d['backend'] for d in devices
                       if d.get('id') and d.get('backend') in ('cuda', 'vulkan')})
    vram = max((g.get('dedicated_bytes') or 0 for g in adapters), default=0)
    # Low-VRAM discrete adapters receive the same limits as shared graphics.
    graphics = ('dedicated' if vram >= 2*1024*MIB else
                'shared' if adapters or backends else 'cpu')
    free = available//MIB
    reserve = 2048 if graphics == 'shared' else 1536
    usable = max(0, free-reserve)
    # Leave room for KV cache, scratch buffers and model-specific metadata.
    # A class limits the candidate list. Free memory is always the hard ceiling.
    limit = {0: 256, 4: 576, 6: 1024, 8: 1536, 12: 3072, 16: 5120,
             24: 8192, 32: 12288, 48: 18432, 64: 24576, 96: 36864,
             128: 49152, 256: 98304}[ram_class]
    gguf = min(limit, usable*2//3)
    context = min({8:2048,16:4096,32:8192}[tier],
                  1024 if free < 3072 else 2048 if free < 6000 else 8192)
    video = 'amostra'
    if tier >= 16 and free >= 6144 and cores >= 4:
        video = 'teste_rapido'
    if tier == 32 and free >= 12288 and cores >= 6 and vram >= 6*1024*MIB and backends:
        video = 'equilibrado'
    image = 'diagnostico' if free < 3072 else 'economico'
    if tier >= 16 and free >= 6144 and cores >= 4:
        image = 'equilibrado'
    flags=hw.get('instructions') or []
    return dict(unconfirmed_cpu=sorted({'avx2','f16c','fma','bmi2'}-set(flags)),
                ram_class_gib=ram_class, reserve_mib=reserve,
                tier=tier, graphics=graphics, backends=backends,
                cpu=hw.get('cpu',''), instructions=hw.get('instructions') or [],
                threads=min(cores,{8:2,16:4,32:8}[tier]), context=context,
                max_gguf_mib=gguf, video=video, image=image,
                below_minimum=total < 7*1024*MIB)
