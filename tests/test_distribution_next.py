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
        assert client.post('/api/chat-model/install?confirmed=true').status_code==403
        assert client.post('/api/chat-model/install',headers={'X-Central-Token':token}).status_code==400


def test_recommendations_and_budget():
    hw=dict(cpu_physical=2,ram_total=8000*MIB,devices=[])
    assert chat.advice(hw,3000*MIB)['recommended']
    assert not chat.advice(dict(hw,devices=[{'backend':'vulkan'}]),3000*MIB)['recommended']
    assert not chat.advice(dict(hw,cpu_physical=1),4000*MIB)['recommended']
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
