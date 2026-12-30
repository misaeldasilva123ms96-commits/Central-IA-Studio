import json
import asyncio
import tempfile
import zipfile
from pathlib import Path
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from backend.app import create_app
from backend import api_config, api_probe, media_exports
from backend.media_domain import MediaParameters
from backend.media_service import MediaService
from backend.media_store import MediaStore
from backend.storage import Store


def test_keep_completed_export_source(tmp_path):
    db=MediaStore(Store(tmp_path))
    original=db.create_job('wan',{},tmp_path)['id']
    db.change_job(original,status='completed')
    child=db.create_job('wan',{},tmp_path,dict(source_job=original))['id']
    db.change_job(child,status='completed')
    with pytest.raises(ValueError,match='derivada'):
        db.remove_generation(original)
    db.remove_generation(child)
    db.remove_generation(original)


def test_missing_model_unlink(tmp_path):
    service=MediaService(Store(tmp_path),None)
    key='local-'+'a'*64
    path=tmp_path/'keep.gguf'
    path.write_bytes(b'original')
    service.db.register_package(key,dict(paths={'model':str(tmp_path/'missing'),'vae':str(path)},owned={}))
    assert any(m['id']==key for m in service.bootstrap()['models'])
    service.uninstall(key)
    assert path.read_bytes()==b'original' and not service.db.package(key)


def test_missing_context():
    assert api_probe.model_limits({'max_output_tokens':512})['context'] is None


@pytest.mark.parametrize('mode',['auto','default','manual'])
def test_restart_mode(mode):
    fields=dict(base_url='https://provider.example/v1',model='test',max_output=512,context=4096,key='dummy123',token_mode=mode)
    data=api_config.validate(fields)
    raw=json.dumps(dict(data,revision='a'*32)).encode()
    vault=type('Fake',(),{'read':lambda self:raw})
    assert api_config.public(api_config.read(vault()))['token_mode']==mode


@pytest.mark.parametrize('fmt,encoder',[('mp4','libopenh264'),('webm','libvpx-vp9')])
def test_conversion_failure(tmp_path,monkeypatch,fmt,encoder):
    frame=tmp_path/'frame_000000.png'
    Image.new('RGB',(32,32)).save(frame)
    original=frame.read_bytes()
    def fail(cmd,*a,**k):
        Path(cmd[-1]).write_bytes(b'partial')
        return {'returncode':1}
    monkeypatch.setattr(media_exports,'run_owned',fail)
    with pytest.raises(ValueError,match='conversão'):
        media_exports.export_video('ffmpeg','probe',tmp_path,tmp_path/('out.'+fmt),
            MediaParameters(frames=1,width=32,height=32),encoder,print)
    assert list(tmp_path.iterdir())==[frame] and frame.read_bytes()==original


def test_zip_failure(tmp_path,monkeypatch):
    app=create_app(tmp_path)
    db=app.state.media.db
    jid=db.create_job('wan',{},tmp_path)['id']
    db.change_job(jid,status='completed')
    folder=tmp_path/jid
    folder.mkdir()
    frame=folder/'frame_000000.png'
    frame.write_bytes(b'original')
    def fail(*a,**kw):
        raise OSError('disk full')
    monkeypatch.setattr(zipfile.ZipFile,'write',fail)
    with TestClient(app,raise_server_exceptions=False) as c:
        assert c.get('/api/media/jobs/'+jid+'/frames').status_code>=400
    assert list(folder.iterdir())==[frame] and frame.read_bytes()==b'original'


def test_zip_disconnect_closes_stream():
    from backend.media_api import FrameDownload
    file=tempfile.TemporaryFile()
    file.write(b'data')
    async def interrupt(event):
        raise RuntimeError('disconnected')
    with pytest.raises(RuntimeError,match='disconnected'):
        asyncio.run(FrameDownload(file,'id')({'type':'http','asgi':{'spec_version':'2.4'}},None,interrupt))
    assert file.closed


def test_legacy_limits_retained():
    fields=dict(base_url='https://provider.example/v1',model='test',max_output=128,context=1024,key='dummy123',revision='b'*32)
    vault=type('Fake',(),{'read':lambda self:json.dumps(fields).encode()})
    result=api_config.public(api_config.read(vault()))
    assert (result['token_mode'],result['max_output'],result['context'])==('manual',128,1024)


def test_cancel_during_probe_preserves_originals(tmp_path,monkeypatch):
    frame=tmp_path/'frame_000000.png'
    Image.new('RGB',(32,32)).save(frame)
    personal=tmp_path/'out.partial.mp4'
    personal.write_bytes(b'keep')
    stopped=[]
    def probe(*a,**kw):
        stopped.append(True)
        return json.dumps({'streams':[dict(codec_type='video',width=32,height=32,nb_read_frames=1)]})
    monkeypatch.setattr(media_exports,'native_text',probe)
    monkeypatch.setattr(media_exports,'run_owned',lambda *a,**kw:dict(returncode=0))
    with pytest.raises(ValueError,match='cancelada'):
        media_exports.export_video('ffmpeg','probe',tmp_path,tmp_path/'out.mp4',
            MediaParameters(frames=1,width=32,height=32),'libopenh264',print,lambda:bool(stopped))
    assert set(tmp_path.iterdir())=={frame,personal} and personal.read_bytes()==b'keep'


def test_download_from_completed_derivative(tmp_path):
    app=create_app(tmp_path)
    db=app.state.media.db
    original=db.create_job('wan',{},tmp_path)['id']
    db.change_job(original,status='completed')
    child=db.create_job('wan',{},tmp_path,dict(source_job=original))['id']
    db.change_job(child,status='completed')
    folder=tmp_path/original
    folder.mkdir()
    (folder/'frame_000000.png').write_bytes(b'original')
    with TestClient(app) as c:
        result=c.get('/api/media/jobs/'+child+'/frames')
        assert result.status_code==200
        import io
        with zipfile.ZipFile(io.BytesIO(result.content)) as archive:
            assert archive.read('frame_000000.png')==b'original'
