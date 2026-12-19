"""Separate media settings; existing text/agent settings stay untouched."""
import os,sys
from pathlib import Path
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,field_validator

class MediaConfig(BaseModel):
    model_config=ConfigDict(extra='forbid')
    models_directory:str=Field('',max_length=4096)
    outputs_directory:str=Field('',max_length=4096)
    components_directory:str=Field('',max_length=4096)
    backend:Literal['auto','cpu','vulkan','cuda']='auto'
    threads:int=Field(0,ge=0,le=256)
    allow_cpu_fallback:bool=False
    unload_text_on_generate:bool=False
    experimental_enabled:bool=False
    welcome_completed:bool=False
    engine_cpu:str=Field('',max_length=4096)
    engine_vulkan:str=Field('',max_length=4096)
    engine_cuda:str=Field('',max_length=4096)
    ffmpeg:str=Field('',max_length=4096)
    @field_validator('models_directory','outputs_directory','components_directory')
    @classmethod
    def durable_directory(cls,value):
        if not value:return value
        if '\x00' in value:raise ValueError('Pasta inválida')
        path=Path(value).expanduser().resolve()
        extraction=getattr(sys,'_MEIPASS',None)
        if extraction and path.is_relative_to(Path(extraction).resolve()):
            raise ValueError('Modelos e mídia não podem ficar na pasta de extração do ONEFILE')
        return str(path)
    @field_validator('engine_cpu','engine_vulkan','engine_cuda','ffmpeg')
    @classmethod
    def executable_path(cls,value):
        if not value:return ''
        path=Path(value).expanduser().resolve()
        if not path.is_file() or (os.name=='nt' and path.suffix.lower()!='.exe'):
            raise ValueError('Selecione um executável local existente')
        return str(path)

def load_config(store):
    saved=store.get('media_settings',{})
    defaults=dict(models_directory=str(store.directory/'media/models'),
                  outputs_directory=str(store.directory/'media/outputs'),
                  components_directory=str(store.directory/'media/runtime'))
    return MediaConfig(**(defaults|saved))
