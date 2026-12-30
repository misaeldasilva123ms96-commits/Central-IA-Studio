"""Read bounded local weight headers. Never deserialize PyTorch objects here."""
import json
import re
import struct
from functools import lru_cache
from pathlib import Path

from .gguf import metadata, media_weights

EXTENSIONS = {'.gguf', '.safetensors', '.ckpt', '.pt', '.pth'}
ROLES = ('vae', 'clip_l', 'clip_g', 't5xxl', 'llm', 'llm_vision', 'clip_vision',
         'high-noise-diffusion-model', 'uncond-diffusion-model', 'embeddings-connectors', 'audio-vae')
VIDEO = re.compile(r'wan[._ -]?[12]?|ltx|hunyuan.?video|lingbot|ti2v|t2v|video|minimax.?h3')
IMAGE = re.compile(r'flux|sdxl|sd[123]|stable.?diffusion|image|chroma|pixart|hidream|lumina|auraflow|unet')
AUX = re.compile(r'(^|[-_. ])(vae|clip|umt5|t5xxl|lora|controlnet|mmproj|taesd|upscaler|encoder|connectors)([-_. ]|$)')


def files(root):
    root = Path(root).resolve()
    for entry in root.rglob('*'):
        try:
            if entry.suffix.lower() not in EXTENSIONS or entry.is_symlink():
                continue
            path = entry.resolve()
            if path.is_relative_to(root) and path.is_file():
                yield path
        except (OSError, RuntimeError):
            continue


@lru_cache(maxsize=128)
def header(path, size, mtime, ctime):
    if path.suffix.lower()=='.gguf':
        return metadata(path)
    with path.open('rb') as f:
        if path.suffix.lower()!='.safetensors':
            if not f.read(4).startswith((b'PK\x03\x04', b'\x80')):
                return None
            return {'quantization':'PyTorch'}
        length, = struct.unpack('<Q', f.read(8))
        if not 2 <= length <= min(size-8, 8*1024*1024):
            return None
        data=json.loads(f.read(length))
    if not isinstance(data,dict):
        return None
    meta=data.pop('__metadata__',{})
    if not data or not isinstance(meta,dict):
        return None
    keys=set()
    for name,t in data.items():
        if not isinstance(t,dict):
            return None
        start,end=t.get('data_offsets',[])
        if not (type(start) is type(end) is int and 0<=start<=end<=size-8-length):
            return None
        keys.add(name.removeprefix('model.diffusion_model.').split('.')[0]+'.')
    return {'general.architecture':str(meta.get('modelspec.architecture',''))[:128],
            'diffusion_keys':sorted(keys),'quantization':'Safetensors'}


def classify(path, info):
    arch=str(info.get('general.architecture','')).lower()
    keys=set(info.get('diffusion_keys',()))
    name=path.stem.lower()
    if 'lora_down.' in keys or any(k.startswith(('lora_', 'controlnet_')) for k in keys):
        return
    if path.suffix.lower()=='.gguf' and (arch in ('clip','t5encoder') or
            (not media_weights(path,info) and (any(k.endswith('.context_length') for k in info) or
             arch in ('llama','qwen2','qwen3','gemma','gemma3','mistral','bert')))):
        return
    if AUX.search(name) or (keys and keys.issubset({'encoder.','decoder.','quant_conv.','post_quant_conv.'})):
        return
    shapes=info.get('wan_shapes',{})
    if shapes.get('patch_embedding.weight') in ([2,2,1,36,1536],[2,2,1,55296]):
        return
    if shapes or keys & {'temporal_transformer.','video_embeddings_connector.'} or VIDEO.search(arch):
        return ['text-to-video']
    if IMAGE.search(arch):
        return ['text-to-image']
    if VIDEO.search(name):
        return ['text-to-video']
    if IMAGE.search(name) or keys & {'first_stage_model.','input_blocks.','down_blocks.','joint_blocks.'}:
        return ['text-to-image']
    # Unknown native checkpoints can be tested in either text generation mode.
    return ['text-to-image','text-to-video']


def suggestions(path, options, info):
    result={}
    for role in ROLES:
        matches=[p for p in options if p!=path and p.parent==path.parent and
                 p.stem.lower().replace('_','-').startswith(role.replace('_','-'))]
        if len(matches)==1:
            result[role]=str(matches[0])
    keys=info.get('diffusion_keys',[])
    if 'first_stage_model.' in keys or 'cond_stage_model.' in keys:
        return {'model':str(path)}
    primary='diffusion-model' if result or 'patch_embedding.' in keys else 'model'
    return {primary:str(path),**result}
