import base64
import hashlib
import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
import httpx
import pytest

from backend import chat_library as chat, update_bundle as bundle
from backend.app import create_app
from backend.media_budget import MIB, budget
from scripts.pack_update import pack


def test_chat_download_allowlist_hash_and_reuse(tmp_path,monkeypatch):
    data=b'GGUF-not-a-real-model'
    monkeypatch.setitem(chat.CODER,'size',len(data))
    monkeypatch.setitem(chat.CODER,'sha256',hashlib.sha256(data).hexdigest())
    lib=chat.ChatLibrary(tmp_path)
    requests=[]
    def serve(req):
        assert str(req.url)==chat.CODER['url']
        requests.append(req)
        return httpx.Response(200,stream=httpx.ByteStream(data))
    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        with pytest.raises(ValueError):
            lib.install([],client,verify_only=True)
        assert not requests
        installed=lib.install([],client)
        assert not installed['reused']
        assert lib.install([],client)['reused']
        assert len(requests)==1
        assert lib.scan([])['models'][0]['path']==installed['path']
        other=tmp_path/'external'
        other.mkdir()
        (other/'original.gguf').write_bytes(data)
        result=chat.ChatLibrary(tmp_path/'separate').install([other],client)
        assert result['reused'] and len(requests)==1
        assert (other/'original.gguf').read_bytes()==data
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,stream=httpx.ByteStream(b'X'*len(data))))) as client:
        with pytest.raises(ValueError):
            chat.ChatLibrary(tmp_path/'bad').install([],client)


def test_consent_and_csrf(tmp_path):
    with TestClient(create_app(tmp_path)) as client:
        token=client.get('/api/bootstrap').json()['token']
        assert client.get('/api/chat-model/status').json()['size']==1117320768
        assert client.post('/api/chat-model/balanced?confirmed=true').status_code==403
        headers={'X-Central-Token':token}
        assert client.post('/api/chat-model/balanced',headers=headers).status_code==400
        response=client.post('/api/chat-model/balanced?confirmed=true&verify_only=true',headers=headers)
        assert response.status_code==400 and 'SHA-256' in response.text
        assert client.post('/api/chat-model/install?confirmed=true').status_code==403
        assert client.post('/api/chat-model/install',headers={'X-Central-Token':token}).status_code==400


def test_recommendations_and_budget():
    hw=dict(cpu_physical=2,ram_total=8000*MIB,devices=[])
    assert chat.advice(hw,3000*MIB)['recommended']
    assert not chat.advice(dict(hw,devices=[{'backend':'vulkan'}]),3000*MIB)['recommended']
    assert not chat.advice(dict(hw,cpu_physical=1),4000*MIB)['recommended']
    assert not chat.advice(dict(hw,gpus=[{'dedicated_bytes':128*MIB}]),3000*MIB)['recommended']
    assert chat.advice(dict(hw,gpus=[{'dedicated_bytes':4096*MIB}]),3000*MIB)['recommended']
    for tier,preset in [(8,'amostra'),(16,'teste_rapido'),(32,'equilibrado')]:
        assert budget(tier*1024*MIB,6000*MIB)['preset']==preset
    assert not budget(8000*MIB,3400*MIB,256,256,5)['sufficient']
    assert budget(8000*MIB,4400*MIB,192,192,5)['sufficient']
    assert budget(8000*MIB,4400*MIB,192,192,5)['sequential']


def test_reject_wrong_key_and_revocation(tmp_path,monkeypatch):
    src=tmp_path/'app'
    for name in bundle.REQUIRED:
        f=src/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(json.dumps(dict(version='0.8.2',schema=1,commit='a'*40)))
    raw=pack(src,tmp_path/'packages','experimental')
    key=Ed25519PrivateKey.generate()
    pub=key.public_key().public_bytes_raw()
    sig=base64.b64encode(key.sign(raw))
    args=('0.8.1','experimental','v0.8.2')
    assert bundle.authenticated(raw,sig,pub,*args)
    for bad in [bundle.PUBLIC_KEY,Ed25519PrivateKey.generate().public_key().public_bytes_raw()]:
        with pytest.raises(ValueError):
            bundle.authenticated(raw,sig,bad,*args)
    monkeypatch.setattr(bundle,'REVOKED',(hashlib.sha256(pub).hexdigest(),))
    with pytest.raises(ValueError):
        bundle.authenticated(raw,sig,pub,*args)


@pytest.mark.parametrize('external,expected', [(True,[]),(False,['stop','execute','resume'])])
def test_queue_respects_ownership_and_restores_after_error(tmp_path,monkeypatch,external,expected):
    import asyncio
    from types import SimpleNamespace
    from backend.domain import Profile
    from backend.media_service import MediaService
    from backend.storage import Store

    events=[]
    model=tmp_path/'local.gguf'
    model.write_bytes(b'fixture')
    profile=Profile(threads=2,context=1024).model_dump()

    class Engine:
        async def status(self):
            active='stop' not in events
            return dict(connected=active,owned=active and not external,model='test',
                        active_path=str(model),launch_profile=profile)
        def stop(self):
            events.append('stop')
        def start(self,path,options):
            assert path==str(model) and options.model_dump()==profile
            events.append('resume')

    async def exercise():
        engine=Engine()
        engine.generation_lock=asyncio.Lock()
        engine.lifecycle_lock=asyncio.Lock()
        svc=MediaService(Store(tmp_path/'session'),engine)
        monkeypatch.setattr(svc,'probe_available',lambda:None)
        monkeypatch.setattr('backend.media_service.psutil.virtual_memory',
                            lambda:SimpleNamespace(total=8*1024**3,available=4096*MIB))
        def generate(*args):
            events.append('execute')
            raise ValueError('interrupted')
        monkeypatch.setattr(svc,'_execute',generate)
        await svc.start()
        try:
            job=svc.db.create_job('wan',dict(task='text-to-video'),tmp_path,dict(auto_memory=True))
            svc.wake.set()
            for _ in range(200):
                if svc.db.job(job['id'])['status']=='failed' and not svc.active:break
                await asyncio.sleep(.02)
            else:pytest.fail('job did not exit')
            assert events==expected
        finally:await svc.close()
    asyncio.run(exercise())

def test_official_key_and_conservative_recommendation():
    assert hashlib.sha256(bundle.PUBLIC_KEY).hexdigest() == '4f81c856d5d06c971867f5668f6f242e14e811b2b45d4e13a6d37afe1aa9ecb3'
    hw = dict(cpu_logical=2, ram_total=8000*MIB, gpus=[], gpu_detection='pending-native-probe')
    assert not chat.advice(hw,4000*MIB)['recommended']
    probing = chat.advice(dict(hw,cpu_physical=2),3000*MIB)
    assert probing['probing'] and not probing['recommended']
    plan = budget(8000*MIB,3723*MIB,256,256,5)
    assert plan['deficit_mib']==plan['minimum_mib']-3723 and plan['reserve_mib']==768
