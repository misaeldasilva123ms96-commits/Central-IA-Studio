import struct
from types import SimpleNamespace

import pytest
from backend import media_service
from backend.media_local import scan
from backend.gguf import discover
from backend.media_budget import MIB


@pytest.mark.parametrize('width,channels,expected', [(1536,16,'wan21'),(3072,48,'wan22'),(1536,36,None)])
def test_detect_renamed_wan(tmp_path,width,channels,expected):
    path=tmp_path/'arbitrary-name.gguf'
    tensors={'blocks.0.self_attn.q.weight':[width,width],
             'blocks.29.self_attn.q.weight':[width,width],
             'head.head.weight':[width,channels*4],
             'patch_embedding.weight':[2,2,1,channels,width]}
    with path.open('wb') as f:
        f.write(struct.pack('<4sIQQ',b'GGUF',3,len(tensors),0))
        for name,shape in tensors.items():
            f.write(struct.pack('<Q',len(name))+name.encode())
            f.write(struct.pack('<I',len(shape)))
            for n in shape:
                f.write(struct.pack('<Q',n))
            f.write(bytes(12))
    models=list(scan(tmp_path,{}))
    assert [m['family'] for m in models]==([expected] if expected else [])
    assert discover([tmp_path])['models']==[]
    path.unlink()
    assert not list(scan(tmp_path,{}))


def test_video_memory_advisory(monkeypatch):
    service=SimpleNamespace(hardware={}, db=SimpleNamespace(change_job=lambda *a,**k:None))
    p=SimpleNamespace(task='text-to-video',width=192,height=192,frames=5)
    monkeypatch.setattr(media_service.psutil,'virtual_memory',
                        lambda:SimpleNamespace(total=8192*MIB,available=3350*MIB))
    plan=media_service.MediaService._check_memory(service,dict(id='job',runtime={}),p)
    assert plan['minimum_mib']==4096 and not plan['sufficient']


def weights(path, arch='',key='transformer_blocks.0.weight'):
    import json
    data=json.dumps({'__metadata__':{'modelspec.architecture':arch},
                     key:{'dtype':'F32','shape':[1],'data_offsets':[0,4]}}).encode()
    path.write_bytes(struct.pack('<Q',len(data))+data+bytes(4))
    return str(path.resolve())


@pytest.mark.parametrize('arch,task', [('flux.1-dev','image'),('stable-diffusion-xl','image'),
                                      ('ltx-video','video'),('hunyuanvideo','video')])
def test_native_weights_without_known_filename(tmp_path,arch,task):
    sub=tmp_path/'sub'
    sub.mkdir()
    path=weights(sub/'unnamed.safetensors',arch)
    vae=weights(sub/'vae.safetensors')
    (sub/'invalid.safetensors').write_bytes(b'wrong')
    (sub/'ignored.gguf.part').write_bytes(b'wrong')
    model,=scan(tmp_path,{})
    assert model['capabilities']==['text-to-'+task]
    assert model['suggested']=={'diffusion-model':path,'vae':vae}


def test_native_local_register_command_and_isolation(tmp_path):
    import threading
    from backend.storage import Store
    from backend.media_domain import MediaParameters,cli_capabilities
    from backend.media_native import build_command
    service=media_service.MediaService(Store(tmp_path),None)
    root=service.store.directory/'weights'
    root.mkdir()
    cfg=service.config().model_copy(update={'models_directory':str(root)})
    service.config=lambda:cfg
    path=weights(root/'model.safetensors','flux')
    clip=weights(root/'clip_l.safetensors')
    outside=weights(tmp_path/'outside.safetensors')
    model,=scan(root,{})
    key=model['id']
    for bad in [{'model':outside},{'model':path,'vae':outside},{'model':path,'output':clip}]:
        with pytest.raises(ValueError):
            service._install(key,threading.Event(),None,False,bad)
    service._install(key,threading.Event(),None,False,{'diffusion-model':path,'clip_l':clip})
    found=service.resolve_model(key)
    args=build_command('engine',found,service.db.package(key)['paths'],
        MediaParameters(task='text-to-image',frames=1,backend='cpu',prompt='teste'),
        cli_capabilities('--mode --diffusion-model --clip_l --prompt --negative-prompt --output --width --height --steps --seed --threads --sampling-method --cfg-scale --backend --auto-fit --offload-to-cpu --vae-tiling'))
    assert args[args.index('--clip_l')+1]==clip
    assert args[args.index('--diffusion-model')+1]==path
    weights(root/'clip_l.safetensors','changed')
    with pytest.raises(ValueError,match='alterado'):
        service._install(key,threading.Event(),None,True)
    service.uninstall(key)
    assert (root/'model.safetensors').exists() and (root/'clip_l.safetensors').exists()


def test_unknown_checkpoint_is_not_deserialized(tmp_path):
    (tmp_path/'custom.ckpt').write_bytes(bytes([128,4])+b'not a real pickle')
    model,=scan(tmp_path,{})
    assert model['capabilities']==['text-to-image','text-to-video']
