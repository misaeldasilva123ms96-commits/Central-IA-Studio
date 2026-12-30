"""Immutable, source-verified packages. Source metadata is not an inference certificate."""
from copy import deepcopy
from pathlib import Path
import re
from urllib.parse import quote

WAN_REV = '1ba777b2426d5717dd0fddb1100078604a9d4667'
COMPANION_REV = '18b5ae5e93799acd6cd20819f898ff60f4b822d1'

def _component(role, repository, revision, filename, size, sha256, folder=""):
    return dict(role=role, repository=repository, revision=revision, filename=filename,
                size=size, sha256=sha256, required=True, license='Apache-2.0',
                url=f'https://huggingface.co/{repository}/resolve/{revision}/{folder}{quote(filename, safe="")}',
                hash_source='Hugging Face LFS metadata', source_verified=True)

_WAN = dict(
    validated_runs=[dict(backend='cpu',system='Windows x64',width=256,height=256,frames=9,steps=8,
                         native_elapsed_seconds=244.125,peak_sampled_rss_bytes=4047355904,
                         evidence='https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/46919271948')],
    id='wan21-t2v-1.3b-q4', name='Wan 2.1 T2V 1.3B — Q4',
    description='Geração local de vídeo a partir de texto. Candidato experimental para pouca memória.',
    family='wan21', architecture='Wan2.1-T2V-1.3B', quantization='Q4_K_S',
    categories=['Geração de vídeos'], capabilities=['text-to-video'],
    experimental=True, inference_validated=False, hardware_certified=False,
    minimum_ram_bytes=None, minimum_vram_bytes=None,
    backends=['cpu','vulkan','cuda'], optional_components=[],
    requirements=['Central Media Engine compatível e diagnosticado',
                  'Encoder UMT5 e VAE Wan obrigatórios',
                  'Validação física da RX 550 pendente; não há desempenho certificado'],
    components=[
        _component('diffusion','off-grid-ai/Wan2.1-T2V-1.3B-GGUF',WAN_REV,
                   'Wan2.1-T2V-1.3B-calibrated-Q4_K_S.gguf',816061024,
                   '82788a4a3ce6e206edd3e8e5fe512b2a75344a3d272d80f07cd4e48b60b7aaf7'),
        _component('text_encoder','off-grid-ai/Video-Companions-GGUF',COMPANION_REV,
                   'umt5-xxl-encoder-Q4_K_M.gguf',3655145312,
                   '17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40'),
        _component('vae','off-grid-ai/Video-Companions-GGUF',COMPANION_REV,
                   'wan_2.1_vae.safetensors',253815318,
                   '2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b'),
    ])

_WAN22 = dict(_WAN, id='wan22-ti2v-5b-q4-1', name='Wan 2.2 TI2V 5B — Q4_1',
              family='wan22', architecture='Wan2.2-TI2V-5B', quantization='Q4_1',
              description='Texto para vídeo experimental. Mais pesado que o Wan 2.1 1.3B.',
              requirements=['UMT5 e VAE exclusivo do Wan 2.2 TI2V 5B', 'Perfil experimental de alta memória'],
              validated_runs=[], components=[
    _component('diffusion','QuantStack/Wan2.2-TI2V-5B-GGUF','57437632ddd08bdcbd1508c866aa22e126ed51d2',
               'Wan2.2-TI2V-5B-Q4_1.gguf',3253219680,
               'dac5c36bf2ae51d5423f6daf7067c185ffe72881f4c0615600b323746770df18'),
    _WAN['components'][1],
    _component('vae','Comfy-Org/Wan_2.2_ComfyUI_Repackaged','5df3a4a3ed0628002308022198249dbbbd045d09',
               'wan2.2_vae.safetensors',1409400960,
               'e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156',
               folder='split_files/vae/'),
])

def validate_component(component):
    c = component
    for key, pattern in [('sha256',r'[0-9a-f]{64}'), ('revision',r'[0-9a-f]{40}'),
                         ('repository',r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+'),
                         ('filename',r'[A-Za-z0-9][A-Za-z0-9_.-]{0,239}')]:
        if not isinstance(c.get(key),str) or not re.fullmatch(pattern,c[key]):
            raise ValueError(f'Fonte de componente inválida: {key}')
    if c['filename'] in ('.','..') or not c['filename'].endswith(('.gguf','.safetensors')):
        raise ValueError('Nome de componente inválido')
    if type(c.get('size')) is not int or c['size'] <= 0:
        raise ValueError('Tamanho de componente inválido')
    folder='split_files/vae/' if c['repository']=='Comfy-Org/Wan_2.2_ComfyUI_Repackaged' else ''
    expected=f'https://huggingface.co/{c["repository"]}/resolve/{c["revision"]}/{folder}{quote(c["filename"],safe="")}'
    if c.get('url') != expected or not c.get('license'):
        raise ValueError('URL ou licença de componente inválida')
    return c

def validate_manifest(model):
    if model.get('family') not in ('wan21','wan22','sd15'):
        raise ValueError('Família multimídia não suportada')
    components=model.get('components',[])
    required={'diffusion','text_encoder','vae'} if model['family'] in ('wan21','wan22') else {'checkpoint'}
    roles=[c.get('role') for c in components]
    if len(set(roles))!=len(roles) or set(roles)!=required or not all(c.get('required') is True for c in components):
        raise ValueError('Pacote incompleto ou componentes duplicados')
    for c in components: validate_component(c)
    return model


_SD15_COMPONENT=_component('checkpoint','second-state/stable-diffusion-v1-5-GGUF',
                          'f41080936c76af537542aedf67f0dab94e1f337f',
                          'stable-diffusion-v1-5-pruned-emaonly-Q4_0.gguf',1566768416,
                          'b8944e9fe0b69b36ae1b5bb0185b3a7b8ef14347fe0fa9af6c64c4829022261f')
_SD15_COMPONENT['license']='CreativeML-OpenRAIL-M'
_SD15=dict(id='sd15-q4',name='Stable Diffusion 1.5 — Q4',
           description='Modelo leve para geração local de imagens. Requer diagnóstico do motor instalado.',
           family='sd15',architecture='Stable Diffusion 1.5',quantization='Q4_0',
           categories=['Geração de imagens'],capabilities=['text-to-image'],
           experimental=True,inference_validated=False,hardware_certified=False,
           minimum_ram_bytes=None,minimum_vram_bytes=None,backends=['cpu','vulkan','cuda'],
           optional_components=[],requirements=['Central Media Engine','Licença CreativeML OpenRAIL-M'],
           components=[_SD15_COMPONENT])

def builtin_models():
    return [deepcopy(validate_manifest(model)) for model in (_WAN,_SD15,_WAN22)]

def get_model(model_id):
    for model in builtin_models():
        if model['id']==model_id:return model
    raise ValueError('Modelo ausente do catálogo multimídia')

def component_target(root, component):
    validate_component(component)
    root=Path(root).resolve()
    target=root/'components'/(component['sha256']+'-'+component['filename'])
    if not target.resolve().is_relative_to(root):
        raise ValueError('Componente aponta para fora da pasta de modelos')
    return target
