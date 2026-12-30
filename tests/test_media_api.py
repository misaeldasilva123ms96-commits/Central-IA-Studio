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


@pytest.mark.parametrize('model_id,task,mode,frames,fmt,kind,ram_failure', [
    ('wan21-t2v-1.3b-q4', 'text-to-video', 'vid_gen', 5, 'gif', 'video', False),
    ('wan21-t2v-1.3b-q4', 'text-to-video', 'vid_gen', 5, 'gif', 'video', True),
    ('wan21-t2v-1.3b-q4', 'text-to-video', 'vid_gen', 5, 'gif', 'video', 'preflight'),
    ('sd15-q4', 'text-to-image', 'img_gen', 1, 'png', 'image', False),
])
def test_installed_package_runs_the_real_service_command_builder(
        tmp_path, monkeypatch, model_id, task, mode, frames, fmt, kind, ram_failure):
    from hashlib import sha256
    from time import monotonic, sleep
    from PIL import Image
    from backend import media_service
    from backend.media_catalog import get_model
    from backend.media_domain import cli_capabilities

    model = get_model(model_id)
    blob = b'test-only data, not model weights'
    paths = {}
    for component in model['components']:
        path = tmp_path / component['filename']
        path.write_bytes(blob)
        component.update(size=len(blob), sha256=sha256(blob).hexdigest())
        paths[component['role']] = str(path)
    engine = tmp_path / 'sd-cli-fixture'
    engine.touch()
    options = ('mode diffusion-model t5xxl vae model prompt negative-prompt output '
               'output-begin-idx width height steps seed threads sampling-method cfg-scale '
               'flow-shift video-frames backend auto-fit offload-to-cpu vae-tiling mmap')
    capabilities = cli_capabilities(' '.join('--'+option for option in options.split()))
    # The native fixture exercises progress and engine errors independently of host RAM.
    from types import SimpleNamespace
    monkeypatch.setattr(media_service.psutil, 'virtual_memory',
                        lambda: SimpleNamespace(total=16*1024**3, available=8*1024**3))
    if ram_failure=='preflight':
        monkeypatch.setattr(media_service.psutil, 'virtual_memory',
                            lambda: SimpleNamespace(total=8*1024**3, available=512*1024**2))
        monkeypatch.setattr(media_service,'verify_file',lambda *_:pytest.fail('unexpected weight read'))
    run_commands = []

    def native_fixture(command, folder, line, *, cancelled, on_metrics):
        run_commands.append(command)
        args = lambda name: command[command.index('--'+name)+1]
        assert args('mode') == mode
        assert args('backend') == 'te=cpu,vae=cpu,diffusion=cpu'
        assert args('prompt') == 'Uma bola vermelha'
        assert not cancelled()
        assert command.count('--mmap') == 1  # Both Wan and SD 1.5 advertise support here.
        if ram_failure:
            line('[I] Conditioner model weights: 3479.75 MiB')
            line('[E] RAM weight capacity exceeded. Requested 3648778240 bytes, 615014400 bytes available, 0 bytes resident')
            line('[E] generate failed: prompt encoding failed')
            return {'returncode': 1, 'elapsed': 0.02}
        assert not Path(args('output')).is_absolute()
        target = folder / args('output')
        assert target.parent == folder
        # Engine setup can mention VAE decode before sampling; after a true
        # decode begins, a duplicate/late sample message must not rewind the job.
        jid = folder.name
        line('[I] computing condition graph completed, taking 25 ms --- conditioner.hpp:1492')
        line('[I] VAE decode backend initialized')
        line('1/2')
        before_sampling = svc.db.job(jid)['status']
        line('[I] sampling started: 2 steps')
        assert before_sampling == 'loading'
        line('1/2')
        assert svc.db.job(jid)['status'] == 'generating'
        assert svc.db.job(jid)['progress'] == {'completed_steps': 1, 'total_steps': 2}
        line('[I] computing vae decode graph completed, taking 15 ms')
        line('[I] sampling started: delayed diagnostic')
        assert svc.db.job(jid)['status'] == 'decoding'
        for frame in range(frames):
            name = target.name % frame if frames > 1 else target.name
            with Image.new('RGB', (32, 32), (40 * frame, 10, 10)) as image:
                image.save(folder / name)
        return {'returncode': 0, 'elapsed': 0.02}

    async def offline_text():
        return {'owned': False, 'connected': False}

    app = create_app(tmp_path / 'data')
    svc = app.state.media
    monkeypatch.setattr(media_service, 'get_model',
                        lambda key: model if key == model_id else get_model(key))
    monkeypatch.setattr(media_service, 'run_owned', native_fixture)
    monkeypatch.setattr(svc, 'probe_available', lambda: None)
    monkeypatch.setattr(svc.components, 'locate', lambda config, backend: engine)
    monkeypatch.setattr(svc.components, 'verify', lambda path: None)
    monkeypatch.setattr(svc.text_engine, 'status', offline_text)
    svc.probes['cpu'] = {'executable': str(engine), 'sha256': 'a'*64,
                         'capabilities': capabilities}
    svc.db.register_package(model_id, {'paths': paths})

    with TestClient(app) as c:
        request = {'model_id': model_id, 'experimental': True, 'confirmed': True,
                   'parameters': {'task': task, 'prompt': 'Uma bola vermelha', 'backend': 'cpu',
                                  'width': 32, 'height': 32, 'frames': frames, 'steps': 2,
                                  'output_format': fmt}}
        response = c.post('/api/media/jobs', headers=headers(c), json=request)
        assert response.is_success, response.text
        jid = response.json()['id']
        deadline = monotonic() + 12
        while True:
            job = c.get('/api/media/jobs/'+jid).json()
            if job['status'] in {'completed', 'failed', 'cancelled'}:
                break
            if monotonic() >= deadline:
                pytest.fail(f"Multimedia job did not finish: {job}")
            sleep(0.05)
        if ram_failure=='preflight':
            assert not run_commands and job['status']=='failed'
            assert job['runtime']['memory_plan']['available_mib']==512
            assert 'Estimativa' in job['error']
            return
        assert len(run_commands) == 1
        if ram_failure:
            assert job['status'] == 'failed'
            assert job['error'] == ('RAM insuficiente para carregar os pesos do modelo. '
                                    'O motor solicitou 3,40 GiB e podia usar 0,57 GiB. Libere RAM e tente novamente.')
            failure = job['metrics']['native']['allocation_failure']
            assert failure['engine_available_bytes']==615014400
            assert failure['host_available_bytes']==8*1024**3
            assert failure['requested_bytes']==3648778240
            assert any('RAM weight capacity exceeded' in log['text'] for log in job['logs'])
            assert c.get('/api/media/gallery').json() == []
            return
        assert job['status'] == 'completed', job.get('error')
        asset, = c.get('/api/media/gallery').json()
        assert asset['id'] == job['outputs'][0]
        assert asset['kind'] == kind
        assert asset['metadata']['model_id'] == model_id
        assert asset['path'].endswith('.' + fmt)


def test_uninstall_preserves_replaced_model_files(tmp_path):
    from backend.media_catalog import get_model, component_target
    app = create_app(tmp_path / 'data')
    service = app.state.media
    model = get_model('sd15-q4')
    root = tmp_path / 'models'
    path = component_target(root, model['components'][0])
    path.parent.mkdir(parents=True)
    path.write_bytes(b'user replacement')
    service.db.register_package(model['id'], dict(root=str(root), paths={'checkpoint':str(path)},
                                                  owned={'checkpoint':True}))
    service.uninstall(model['id'])
    assert path.read_bytes() == b'user replacement'

def test_install_ready_only_after_probe_and_unlock(tmp_path, monkeypatch):
    import asyncio
    import hashlib
    from backend import media_service

    model_id = 'sd15-q4'
    payload = b'local fixture'
    component = media_service.get_model(model_id)['components'][0]
    (tmp_path / component['filename']).write_bytes(payload)
    component.update(size=len(payload), sha256=hashlib.sha256(payload).hexdigest())
    monkeypatch.setattr(media_service, 'get_model', lambda _: dict(components=[component]))
    service = create_app(tmp_path).state.media
    observed = []

    def probe():
        observed.append(service.db.install(model_id)['status'])

    monkeypatch.setattr(service, 'probe_available', probe)
    original = service.db.set_install

    def record(key, status, value):
        if status == 'installed':
            assert key not in service.installations
        return original(key, status, value)

    monkeypatch.setattr(service.db, 'set_install', record)

    async def run():
        service.begin_install(model_id, directory=str(tmp_path))
        await service.installations[model_id][1]

    asyncio.run(run())
    assert observed == ['verifying']
    assert service.db.install(model_id)['status'] == 'installed'
