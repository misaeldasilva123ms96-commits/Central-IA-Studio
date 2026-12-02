"""Pinned model package contracts: metadata checks do not prove inference."""
from copy import deepcopy
from pathlib import Path
import os
import subprocess
import pytest
from backend.media_catalog import builtin_models, get_model, validate_manifest, component_target

def test_wan_is_one_package_with_three_verified_source_components():
    model=get_model('wan21-t2v-1.3b-q4')
    assert model['family']=='wan21' and model['capabilities']==['text-to-video']
    assert model['experimental'] is True and model['inference_validated'] is False
    assert {c['role'] for c in model['components']}=={'diffusion','text_encoder','vae'}
    assert sum(c['size'] for c in model['components'])==4725021654
    expected={
      'diffusion':'82788a4a3ce6e206edd3e8e5fe512b2a75344a3d272d80f07cd4e48b60b7aaf7',
      'text_encoder':'17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40',
      'vae':'2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b',
    }
    for c in model['components']:
        assert c['sha256']==expected[c['role']]
        assert '/resolve/'+c['revision']+'/' in c['url']
        assert len(c['revision'])==40 and c['required']
        assert c['license']=='Apache-2.0'
    assert model['minimum_ram_bytes'] is None and model['minimum_vram_bytes'] is None

@pytest.mark.parametrize('field,value',[
    ('sha256','unknown'),('sha256',''),('revision','main'),
    ('revision','latest'),('size',-1),('filename','../outside.gguf'),
    ('filename','D:\\outside.gguf'),('filename','weights.gguf:payload'),
    ('url','http://127.0.0.1/private'),('url','https://example.org/model.gguf'),
])
def test_unverified_or_unsafe_sources_cannot_be_install_manifests(field,value):
    model=get_model('wan21-t2v-1.3b-q4')
    model['components'][0][field]=value
    with pytest.raises(ValueError):
        validate_manifest(model)

def test_component_role_is_not_guessed_from_gguf_extension():
    model=get_model('wan21-t2v-1.3b-q4')
    model['components'][1]['role']='diffusion'
    with pytest.raises(ValueError,match='component'):
        validate_manifest(model)

def test_missing_required_vae_prevents_registration():
    model=get_model('wan21-t2v-1.3b-q4')
    model['components']=[c for c in model['components'] if c['role']!='vae']
    with pytest.raises(ValueError,match='component'):
        validate_manifest(model)

def test_shared_component_storage_uses_hash_identity_without_model_duplication(tmp_path):
    c=get_model('wan21-t2v-1.3b-q4')['components'][1]
    target=component_target(tmp_path,c)
    assert target.is_relative_to(tmp_path.resolve())
    assert c['sha256'] in target.name
    another=deepcopy(c)
    assert component_target(tmp_path,another)==target

def test_symlink_component_directory_cannot_escape_model_root(tmp_path):
    root=tmp_path/'models';root.mkdir()
    outside=tmp_path/'outside';outside.mkdir()
    if os.name=='nt':
        subprocess.run(['cmd','/c','mklink','/J',str(root/'components'),str(outside)],check=True,capture_output=True)
    else:
        (root/'components').symlink_to(outside,target_is_directory=True)
    with pytest.raises(ValueError,match='pasta'):
        component_target(root,get_model('wan21-t2v-1.3b-q4')['components'][0])

def test_catalog_returns_independent_copies():
    old=builtin_models()
    changed=get_model('wan21-t2v-1.3b-q4')
    changed['components'][0]['sha256']='0'*64
    assert builtin_models()==old

def test_unknown_model_does_not_fall_back_to_a_conversation_model():
    with pytest.raises(ValueError,match='catálogo'):
        get_model('some-random-llm.gguf')
