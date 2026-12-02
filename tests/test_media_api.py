"""Local media HTTP contracts. Missing engines/models never become fake results."""
from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient
from backend.app import create_app

def client(tmp_path):
    return TestClient(create_app(tmp_path))

def headers(c):
    return {'X-Central-Token':c.get('/api/bootstrap').json()['token']}

def test_studio_bootstrap_is_local_and_preserves_conversations(tmp_path):
    with client(tmp_path) as c:
        token=headers(c)
        cid=c.post('/api/conversations',headers=token,json={'title':'Meu histórico'}).json()['id']
        data=c.get('/api/media').json()
        assert data['models'][0]['id']=='wan21-t2v-1.3b-q4'
        assert data['config']['models_directory'] and data['config']['outputs_directory']
        assert data['hardware']['hardware_certified'] is False
        assert c.get('/api/conversations').json()[0]['id']==cid

def test_media_mutations_use_existing_local_token_guard(tmp_path):
    with client(tmp_path) as c:
        assert c.put('/api/media/settings',json={}).status_code==403
        assert c.post('/api/media/install',json={}).status_code==403
        assert c.get('/api/media',headers={'Host':'evil.example'}).status_code==403

def test_install_requires_explicit_confirmation_and_known_package(tmp_path):
    with client(tmp_path) as c:
        token=headers(c)
        assert c.post('/api/media/install',headers=token,json={'model_id':'wan21-t2v-1.3b-q4'}).status_code==422
        result=c.post('/api/media/install',headers=token,json={'model_id':'unknown','confirmed':True,'accept_license':True})
        assert result.status_code==400

def test_generation_requires_confirmation_and_installed_components(tmp_path):
    with client(tmp_path) as c:
        token=headers(c)
        body={'model_id':'wan21-t2v-1.3b-q4','parameters':{'prompt':'uma bola','backend':'cpu'},'confirmed':True,'experimental':True}
        response=c.post('/api/media/jobs',headers=token,json=body)
        assert response.status_code==400 and 'instal' in response.json()['detail'].lower()
        body['confirmed']=False
        assert c.post('/api/media/jobs',headers=token,json=body).status_code==422

def test_media_settings_persist_without_replacing_global_settings(tmp_path):
    with client(tmp_path) as c:
        token=headers(c);before=c.get('/api/bootstrap').json()['settings']
        media=c.get('/api/media').json()['config']
        media.update(models_directory=str(tmp_path/'modelos acentuados'),outputs_directory=str(tmp_path/'saídas'),backend='cpu')
        response=c.put('/api/media/settings',headers=token,json={'config':media,'confirmed':True})
        assert response.status_code==200,response.text
        assert c.get('/api/bootstrap').json()['settings']==before
    with client(tmp_path) as c:assert c.get('/api/media').json()['config']['backend']=='cpu'

def test_model_directory_cannot_use_onefile_extraction(tmp_path,monkeypatch):
    with client(tmp_path) as c:
        token=headers(c);settings=c.get('/api/media').json()['config']
        extraction=tmp_path/'_MEI-fixture';extraction.mkdir()
        monkeypatch.setattr(sys,'_MEIPASS',str(extraction),raising=False)
        settings['models_directory']=str(extraction/'models')
        response=c.put('/api/media/settings',headers=token,json={'config':settings,'confirmed':True})
        assert response.status_code==422 and 'extra' in response.json()['detail'][0]['msg'].lower()

def test_unknown_asset_has_no_arbitrary_path_access(tmp_path):
    with client(tmp_path) as c:
        assert c.get('/api/media/assets/not-a-real-asset/file').status_code==404
        assert c.get('/api/media/gallery').json()==[]
        assert c.get('/api/media/jobs').json()==[]

def test_benchmarks_have_explicit_empty_export(tmp_path):
    with client(tmp_path) as c:
        assert c.get('/api/media/benchmarks?format=json').json()==[]
        csv=c.get('/api/media/benchmarks?format=csv')
        assert csv.status_code==200 and 'model' in csv.text and 'elapsed' in csv.text

def test_sd15_manifest_has_pinned_source_and_separate_image_capability():
    from backend.media_catalog import get_model
    model=get_model('sd15-q4')
    assert model['family']=='sd15' and model['capabilities']==['text-to-image']
    component=model['components'][0]
    assert component['role']=='checkpoint' and component['size']==1566768416
    assert component['revision']=='f41080936c76af537542aedf67f0dab94e1f337f'
    assert component['sha256']=='b8944e9fe0b69b36ae1b5bb0185b3a7b8ef14347fe0fa9af6c64c4829022261f'
    assert component['license']=='CreativeML-OpenRAIL-M'
