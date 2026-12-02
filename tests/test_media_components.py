import hashlib,io,stat,zipfile
from pathlib import Path
import httpx,pytest
from backend.media_components import safe_extract_zip,download_archive
def archive(entries):
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w') as z:
        for name,value in entries.items():z.writestr(name,value)
    return data.getvalue()
def test_runtime_archives_never_extract_traversal(tmp_path):
    source=tmp_path/'bad.zip';source.write_bytes(archive({'../outside.exe':b'MZ'}))
    with pytest.raises(ValueError):safe_extract_zip(source,tmp_path/'runtime')
    assert not (tmp_path/'outside.exe').exists()
def test_runtime_archives_do_not_execute_or_install_scripts(tmp_path):
    source=tmp_path/'good.zip';source.write_bytes(archive({'bin/sd-cli.exe':b'MZ','bin/start.bat':b'bad','LICENSE.txt':b'license'}))
    safe_extract_zip(source,tmp_path/'runtime')
    assert (tmp_path/'runtime/bin/sd-cli.exe').read_bytes()==b'MZ'
    assert not (tmp_path/'runtime/bin/start.bat').exists()
def test_runtime_download_needs_consent_and_correct_sha(tmp_path):
    data=b'bytes';spec=dict(url='https://github.com/leejet/stable-diffusion.cpp/releases/download/pinned/test.zip',size=len(data),sha256=hashlib.sha256(data).hexdigest())
    calls=[]
    with httpx.Client(transport=httpx.MockTransport(lambda req:(calls.append(req) or httpx.Response(200,content=data)))) as client:
        with pytest.raises(ValueError,match='autoriz'):download_archive(spec,tmp_path/'a.zip',client,authorized=False)
        assert not calls
        assert download_archive(spec,tmp_path/'a.zip',client,authorized=True).read_bytes()==data
    spec['sha256']='0'*64
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,content=data))) as client:
        with pytest.raises(ValueError,match='SHA'):download_archive(spec,tmp_path/'bad.zip',client,authorized=True)
    assert not (tmp_path/'bad.zip').exists()
def test_runtime_redirect_cannot_read_local_network(tmp_path):
    data=b'a';spec=dict(url='https://github.com/leejet/stable-diffusion.cpp/releases/download/pinned/test.zip',size=1,sha256=hashlib.sha256(data).hexdigest())
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(302,headers={'location':'http://127.0.0.1/private'}))) as client:
        with pytest.raises(ValueError):download_archive(spec,tmp_path/'a.zip',client,authorized=True)
