"""Persistent multimedia metadata must preserve all pre-existing tables."""
import json,sqlite3
from pathlib import Path
import pytest
from backend.storage import Store
from backend.media_store import MediaStore,safe_output

def test_additive_media_tables_preserve_history_and_backup_once(tmp_path):
    store=Store(tmp_path)
    cid=store.conversation('Preservar conversa');store.add_message(cid,'user','histórico intacto')
    store.put('plugins',{'enabled':['web']});media=MediaStore(store)
    assert store.messages(cid)[0]['content']=='histórico intacto'
    assert store.get('plugins')=={'enabled':['web']}
    snapshots=list(tmp_path.glob('backup-media-*.sqlite3'));assert len(snapshots)==1
    with sqlite3.connect(snapshots[0]) as db:assert db.execute('SELECT content FROM messages').fetchone()[0]=='histórico intacto'
    MediaStore(store);assert len(list(tmp_path.glob('backup-media-*.sqlite3')))==1

def test_job_persists_and_terminal_state_cannot_restart(tmp_path):
    media=MediaStore(Store(tmp_path))
    job=media.create_job('wan21-t2v-1.3b-q4',{'prompt':'bola','frames':9},str(tmp_path/'outputs'))
    assert job['status']=='waiting' and len(job['id'])==32
    media.change_job(job['id'],status='preparing');media.change_job(job['id'],status='failed',error='erro real')
    assert MediaStore(Store(tmp_path)).job(job['id'])['error']=='erro real'
    with pytest.raises(ValueError):media.change_job(job['id'],status='generating')

def test_only_one_generation_can_be_active(tmp_path):
    media=MediaStore(Store(tmp_path))
    first=media.create_job('wan',{},str(tmp_path/'out'));second=media.create_job('wan',{},str(tmp_path/'out'))
    media.change_job(first['id'],status='preparing')
    with pytest.raises(ValueError,match='tarefa'):media.change_job(second['id'],status='preparing')
    media.change_job(first['id'],status='cancelled')
    assert media.change_job(second['id'],status='preparing')['status']=='preparing'

def test_recovery_preserves_waiting_and_marks_interrupted_work_failed(tmp_path):
    media=MediaStore(Store(tmp_path))
    first=media.create_job('wan',{},str(tmp_path/'out'));queued=media.create_job('wan',{},str(tmp_path/'out'))
    media.change_job(first['id'],status='preparing');media.recover()
    assert media.job(first['id'])['status']=='failed'
    assert 'interromp' in media.job(first['id'])['error'].lower()
    assert media.job(queued['id'])['status']=='waiting'

def test_gallery_metadata_and_favorites_survive_restart(tmp_path):
    media=MediaStore(Store(tmp_path));job=media.create_job('wan',{},str(tmp_path/'out'))
    asset=media.add_asset(job['id'],'video','clip.mp4','Meu vídeo',{'frames':9,'fps':8})
    media.edit_asset(asset['id'],title='Novo título',favorite=True)
    items=MediaStore(Store(tmp_path)).assets()
    assert items[0]['favorite'] is True and items[0]['title']=='Novo título'
    assert items[0]['metadata']['frames']==9

@pytest.mark.parametrize('relative',['../outside.mp4','/outside.mp4','D:\\outside.mp4','clip.mp4:stream'])
def test_output_path_cannot_escape_or_use_windows_streams(tmp_path,relative):
    with pytest.raises(ValueError):safe_output(tmp_path,relative)

def test_registered_package_paths_are_not_duplicated(tmp_path):
    media=MediaStore(Store(tmp_path));paths={'diffusion':str(tmp_path/'external.gguf')}
    media.register_package('wan',{'paths':paths,'owned':False})
    assert MediaStore(Store(tmp_path)).package('wan')['paths']==paths
    assert not (tmp_path/'external.gguf').exists()


@pytest.mark.parametrize('status',['failed','cancelled','completed'])
def test_remove_generation_keeps_files_and_other_jobs(tmp_path,status):
    media=MediaStore(Store(tmp_path))
    jid=media.create_job('wan',{},str(tmp_path))['id']
    with pytest.raises(ValueError):
        media.remove_generation(jid)
    media.change_job(jid,status=status)
    result=tmp_path/'video.mp4'
    result.write_bytes(b'original')
    media.add_asset(jid,'video',result.name,'test',{})
    other=media.create_job('wan',{},str(tmp_path),dict(source_job=jid))
    with pytest.raises(ValueError):
        media.remove_generation(jid)
    media.change_job(other['id'],status='cancelled')
    media.remove_generation(jid)
    assert not media.assets() and result.read_bytes()==b'original'
    assert [j['id'] for j in media.jobs()]==[other['id']]
