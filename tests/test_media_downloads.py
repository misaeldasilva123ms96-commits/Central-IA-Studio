"""Download failure contracts. HTTP mock transports never stand in for inference."""
import hashlib
import json
from pathlib import Path
import httpx
import pytest
from backend.media_downloads import download_component, DownloadCancelled, verify_file
from backend.media_catalog import get_model

def component(data=b'abcdef'):
    c=get_model('wan21-t2v-1.3b-q4')['components'][0]
    c.update(size=len(data),sha256=hashlib.sha256(data).hexdigest())
    return c

def test_download_requires_authorization_before_any_network_or_directory(tmp_path):
    calls=[]
    with httpx.Client(transport=httpx.MockTransport(lambda req:calls.append(req))) as client:
        with pytest.raises(ValueError,match='autoriz'):
            download_component(component(),tmp_path/'new',client,authorized=False)
    assert calls==[] and not (tmp_path/'new').exists()

def test_success_reports_real_bytes_and_verifies_hash(tmp_path):
    updates=[]
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,content=b'abcdef'))) as client:
        path=download_component(component(),tmp_path,client,authorized=True,progress=updates.append)
    assert path.read_bytes()==b'abcdef'
    assert updates[-1]['received']==6 and updates[-1]['remaining']==0
    assert updates[-1]['verified'] is True and verify_file(path,component())

def test_bad_sha_never_becomes_an_installed_component(tmp_path):
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,content=b'xxxxxx'))) as client:
        with pytest.raises(ValueError,match='SHA-256'):
            download_component(component(),tmp_path,client,authorized=True)
    assert not list((tmp_path/'components').glob('*.gguf'))

def test_missing_file_and_wrong_size_are_not_verified(tmp_path):
    assert not verify_file(tmp_path/'missing',component())
    p=tmp_path/'bad';p.write_bytes(b'a')
    assert not verify_file(p,component())

def test_insufficient_disk_rejects_before_network(tmp_path,monkeypatch):
    import backend.media_downloads as module
    monkeypatch.setattr(module.shutil,'disk_usage',lambda _:type('Disk',(),{'free':1})())
    calls=[]
    with httpx.Client(transport=httpx.MockTransport(lambda req:calls.append(req))) as client:
        with pytest.raises(ValueError,match='espaço'):
            download_component(component(),tmp_path,client,authorized=True)
    assert not calls

def test_cancel_preserves_checked_partial_for_range_resume(tmp_path):
    c=component();updates=[]
    def stop():
        return bool(updates)
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,content=b'abcdef',headers={'ETag':'"v1"'}))) as client:
        with pytest.raises(DownloadCancelled):
            download_component(c,tmp_path,client,authorized=True,cancelled=stop,progress=updates.append,chunk_size=3)
    partials=list((tmp_path/'components').glob('*.part'))
    assert len(partials)==1 and partials[0].read_bytes()==b'abc'
    seen=[]
    def resume(req):
        seen.append(dict(req.headers))
        return httpx.Response(206,content=b'def',headers={'ETag':'"v1"','Content-Range':'bytes 3-5/6'})
    with httpx.Client(transport=httpx.MockTransport(resume)) as client:
        result=download_component(c,tmp_path,client,authorized=True)
    assert seen[0]['range']=='bytes=3-' and seen[0]['if-range']=='"v1"'
    assert result.read_bytes()==b'abcdef' and not partials[0].exists()

def test_changed_partial_is_discarded_before_resume(tmp_path):
    c=component();updates=[]
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,content=b'abcdef'))) as client:
        with pytest.raises(DownloadCancelled):
            download_component(c,tmp_path,client,authorized=True,cancelled=lambda:bool(updates),progress=updates.append,chunk_size=3)
    list((tmp_path/'components').glob('*.part'))[0].write_bytes(b'bad')
    seen=[]
    with httpx.Client(transport=httpx.MockTransport(lambda req:(seen.append(dict(req.headers)) or httpx.Response(200,content=b'abcdef')))) as client:
        result=download_component(c,tmp_path,client,authorized=True)
    assert 'range' not in seen[0] and result.read_bytes()==b'abcdef'

def test_server_ignoring_range_restarts_instead_of_appending(tmp_path):
    c=component();updates=[]
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,content=b'abcdef'))) as client:
        with pytest.raises(DownloadCancelled):
            download_component(c,tmp_path,client,authorized=True,cancelled=lambda:bool(updates),progress=updates.append,chunk_size=3)
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,content=b'abcdef'))) as client:
        assert download_component(c,tmp_path,client,authorized=True).read_bytes()==b'abcdef'

def test_invalid_content_range_is_rejected(tmp_path):
    c=component();updates=[]
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,content=b'abcdef'))) as client:
        with pytest.raises(DownloadCancelled):
            download_component(c,tmp_path,client,authorized=True,cancelled=lambda:bool(updates),progress=updates.append,chunk_size=3)
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(206,content=b'def',headers={'Content-Range':'bytes 0-2/6'}))) as client:
        with pytest.raises(ValueError,match='retomada'):
            download_component(c,tmp_path,client,authorized=True)

def test_redirect_must_not_be_silently_followed(tmp_path):
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(302,headers={'Location':'http://127.0.0.1/secret'}))) as client:
        with pytest.raises(ValueError,match='redirecionamento'):
            download_component(component(),tmp_path,client,authorized=True)
