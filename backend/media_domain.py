"""Validated multimedia request contracts, independent of either inference process.

Device detection is not evidence of inference compatibility. Presets below are
experimental candidates; task execution must validate installed CLI capabilities.
"""
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class MediaParameters(BaseModel):
    model_config = ConfigDict(extra='forbid', validate_assignment=True)
    task: Literal['text-to-image', 'text-to-video', 'image-to-video'] = 'text-to-video'
    prompt: str = Field('', max_length=16000)
    negative_prompt: str = Field('', max_length=16000)
    width: int = Field(256, ge=16, le=16384)
    height: int = Field(256, ge=16, le=16384)
    frames: int = Field(9, ge=1, le=4097)
    fps: int = Field(8, ge=1, le=120)
    steps: int = Field(8, ge=1, le=1000)
    cfg_scale: float = Field(6, ge=0, le=100, allow_inf_nan=False)
    flow_shift: float = Field(3, ge=0, le=100, allow_inf_nan=False)
    seed: int = Field(42, ge=-1, le=9223372036854775807)
    threads: int = Field(4, ge=1, le=256)
    sampler: str = Field('euler', max_length=48)
    backend: Literal['auto', 'cpu', 'vulkan', 'cuda'] = 'auto'
    device_index: int = Field(0, ge=0, le=255)
    offload_to_cpu: bool = True
    text_encoder_cpu: bool = True
    vae_cpu: bool = True
    vae_tiling: bool = True
    flash_attention: Literal['auto', 'off', 'on'] = 'auto'
    max_vram_gib: float | None = Field(None, gt=0, le=1048576, allow_inf_nan=False)
    allow_cpu_fallback: bool = False
    output_format: Literal['mp4', 'webm', 'gif', 'png', 'jpg', 'frames'] = 'webm'

    @field_validator('sampler')
    @classmethod
    def sampler_identifier(cls, value):
        if not re.fullmatch(r'[a-z][a-z0-9_+.-]{0,47}', value):
            raise ValueError('Selecione um sampler informado pelo motor instalado.')
        return value

    @property
    def playback_seconds(self):
        return self.frames / self.fps


def validate_for_model(model, parameters):
    """Validate a declared model family, never infer a family from a filename."""
    p = parameters
    if p.task not in model.get('capabilities', []):
        raise ValueError('Este pacote não suporta a operação selecionada.')
    family = model.get('family')
    if family in ('wan21','wan22'):
        if family == 'wan22' and (p.width % 32 or p.height % 32):
            raise ValueError('Wan 2.2 TI2V exige dimensões múltiplas de 32.')
        if p.width % 16 or p.height % 16:
            raise ValueError('Wan 2.1 exige largura e altura múltiplas de 16.')
        if (p.frames - 1) % 4:
            raise ValueError('Wan exige quantidade de quadros no formato 4n+1.')
    elif family == 'native' and model.get('local'):
        if p.width % 8 or p.height % 8:
            raise ValueError('Use dimensões múltiplas de 8 para modelos locais.')
    elif family == 'sd15':
        if p.width % 8 or p.height % 8:
            raise ValueError('Stable Diffusion 1.5 exige dimensões múltiplas de 8.')
    else:
        raise ValueError('A família deste modelo ainda não possui adaptador validado.')
    if p.task == 'text-to-image' and p.frames != 1:
        raise ValueError('Geração de imagem utiliza exatamente um quadro.')
    return p


def cli_capabilities(help_text):
    """Expose only documented options; inference still requires a real test."""
    options = set(re.findall(r'(?<![\w-])--([a-z][a-z0-9_-]*)', help_text))
    flash = next((name for name in ('flash-attn', 'fa', 'diffusion-fa') if name in options), None)
    return {
        'options': sorted(options),
        'backend': 'backend' in options,
        'params_backend': 'params-backend' in options,
        'list_devices': 'list-devices' in options,
        'video_frames': 'video-frames' in options,
        'offload_to_cpu': 'offload-to-cpu' in options,
        'vae_tiling': 'vae-tiling' in options,
        'max_vram': 'max-vram' in options,
        'flash_attention': flash,
        'inference_validated': False,
    }


def _preset(name, width, height, frames, fps, steps, threads, quality=False, cfg_scale=6):
    return {
        'name': name,
        'experimental': True,
        'hardware_certified': False,
        'candidate_for_rx550_4gb': True,
        'automatic_recommendation': False,
        'requires_memory_diagnostic': quality,
        'parameters': {
            'task': 'text-to-video', 'width': width, 'height': height,
            'frames': frames, 'fps': fps, 'steps': steps, 'threads': threads, 'cfg_scale': cfg_scale,
            'backend': 'vulkan', 'offload_to_cpu': True,
            'vae_tiling': True, 'text_encoder_cpu': True, 'vae_cpu': True,
        },
    }


VIDEO_PRESETS = {
    'diagnostico': _preset('Diagnóstico rápido', 128, 128, 5, 8, 2, 4),
    'amostra': _preset('Amostra curta', 192, 192, 5, 8, 8, 4),
    'leve': _preset('Leve', 192, 192, 5, 8, 6, 4, cfg_scale=1),
    'wan_leve': _preset('Wan leve · 256 × 256 · 5 quadros', 256, 256, 5, 8, 2, 2),
    'teste_rapido': _preset('Teste rápido', 256, 256, 9, 8, 8, 4),
    'economico': _preset('Econômico', 256, 256, 17, 8, 12, 4),
    'equilibrado': _preset('Equilibrado', 384, 256, 33, 12, 20, 5),
    'qualidade': _preset('Qualidade', 832, 480, 49, 16, 30, 6, quality=True),
}


def _image_preset(name, size, steps):
    return {
        'name': name, 'experimental': True, 'hardware_certified': False,
        'automatic_recommendation': False, 'requires_memory_diagnostic': size >= 512,
        'parameters': {
            'task': 'text-to-image', 'width': size, 'height': size,
            'frames': 1, 'steps': steps, 'threads': 4, 'cfg_scale': 7,
            'sampler': 'euler', 'output_format': 'png',
        },
    }


IMAGE_PRESETS = {
    'diagnostico': _image_preset('Diagnóstico rápido', 128, 2),
    'economico': _image_preset('Econômico', 384, 16),
    'equilibrado': _image_preset('Equilibrado', 512, 20),
    'qualidade': _image_preset('Qualidade', 512, 32),
}
