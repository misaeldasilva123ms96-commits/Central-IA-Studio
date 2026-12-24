import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from backend.data_paths import migrate
from backend.storage import Store
from scripts import studio_updater as worker


@pytest.mark.parametrize('version', ['040', '070', '084'])
def test_historical_copy(tmp_path, version):
    source, target = tmp_path/'old', tmp_path/'new'
    source.mkdir()
    db = source/'central.sqlite3'
    model = source/'model.gguf'
    model.write_bytes(b'fixture')
    settings = json.dumps({'folders': [str(source), str(tmp_path/'external')]})
    with closing(sqlite3.connect(db)) as conn:
        conn.executescript(Path(__file__).with_name('schema_'+version+'.sql').read_text())
        conn.execute("INSERT INTO settings VALUES('settings',?)", (settings,))
        conn.executescript("""
            INSERT INTO conversations(id,title,created) VALUES('c','Teste',0);
            INSERT INTO messages(id,conversation,role,content) VALUES(1,'c','user','Teste');
            INSERT INTO attachments VALUES('a','a.txt','text/plain','document',1,'A',x'41',NULL,'','hash',0);
            INSERT INTO message_attachments VALUES(1,'a');
            INSERT INTO agent_revisions(id,conversation,path,previous,after_sha,created) VALUES('r','c','f',x'42','h',0);
            INSERT INTO profiles VALUES('model','{}');
        """)
        if version != '040':
            conn.executescript("""
                INSERT INTO imported_extensions(id,kind,name,description,version,source) VALUES
                    ('p','plugin','p','','1','local'),('s','skill','s','','1','local');
                INSERT INTO extension_files(package,path,data) VALUES('s','SKILL.md',x'43');
                INSERT INTO mcp_servers(id,name,config) VALUES('m','MCP','{}');
                INSERT INTO media_jobs VALUES('j','completed',1,1,'{}');
                INSERT INTO media_assets VALUES('i','j',1,'img',0,'image','gallery/a.png','{}');
            """)
            (source/'gallery').mkdir()
            (source/'gallery/a.png').write_bytes(b'asset')
        rows = {t:conn.execute('SELECT * FROM '+t).fetchall()
                for t, in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    original = db.read_bytes()
    result = migrate(source, target)
    assert (target/result['backup']).exists()
    assert not (target/model.name).exists() and model.read_bytes() == b'fixture'
    if version != '040':
        assert (target/'gallery/a.png').read_bytes() == b'asset'
    with Store(target).db() as conn:
        for table, records in rows.items():
            current = conn.execute('SELECT * FROM '+table).fetchall()
            for row in records:
                assert any(tuple(record)[:len(row)] == row for record in current)
    with pytest.raises(ValueError):
        migrate(source, target)
    assert db.read_bytes() == original


@pytest.mark.parametrize('fault', ['power', 'bad_ticket', 'backend', 'corrupt', 'disk', 'migration', 'future'])
def test_failed_activation(tmp_path, monkeypatch, fault):
    data = tmp_path/'data'
    store = Store(data)
    store.put('sentinel', 'keep')
    monkeypatch.setenv('CENTRAL_DATA_DIR', str(data))
    (tmp_path/'_internal').mkdir()
    (tmp_path/'_internal/build-info.json').write_text('{"version":"0.8.4","schema":1}')
    ticket = tmp_path/'pending.json'
    ticket.write_text('{' if fault=='bad_ticket' else '{"generation":"gen-12345678","channel":"experimental"}')
    launches = []
    monkeypatch.setattr(worker, 'launch', lambda *args: launches.append(args))
    monkeypatch.setattr(worker, 'load', lambda *args: (None, {}))

    def verify(*args):
        if fault == 'corrupt':
            raise ValueError('corrupt')

    def trial(*args):
        if fault == 'backend':
            raise ValueError('backend')
        if fault == 'future':
            with store.db() as db:
                db.execute('PRAGMA user_version=2')
            raise ValueError('future')
        if fault == 'migration':
            with store.db() as db:
                db.execute("DELETE FROM settings")
                raise sqlite3.OperationalError('migration')
        return type('Exited', (), {'poll': lambda self: 1})()

    def fail_replace(*args):
        if fault == 'power':
            raise SystemExit()
        raise OSError(28, 'disk full')

    monkeypatch.setattr(worker.bundle, 'verify', verify)
    monkeypatch.setattr(worker, 'trial', trial)
    monkeypatch.setattr(worker.os, 'replace', fail_replace)
    with pytest.raises((SystemExit, OSError, sqlite3.Error, ValueError)):
        worker.main(tmp_path, 'apply')
    assert not (tmp_path/'active.txt').exists()
    assert store.get('sentinel') == 'keep'
    assert launches == ([] if fault in ('power','future') else [(tmp_path,'--recovered')])


def test_refuse_broken_db(tmp_path):
    (tmp_path/'central.sqlite3').write_bytes(b'broken')
    assert not worker.compatible(tmp_path, 1)


def test_waits_for_backend_before_recovery(tmp_path, monkeypatch):
    store = Store(tmp_path)
    store.put('sentinel', 'kept')
    monkeypatch.setenv('CENTRAL_DATA_DIR', str(tmp_path))
    calls = []
    lock = worker.DataLock(tmp_path)
    with lock:
        def release(_):
            calls.append('released')
            lock.__exit__(None, None, None)
        monkeypatch.setattr(worker.time, 'sleep', release)
        monkeypatch.setattr(worker, 'launch', lambda *_: calls.append('launch'))
        worker.recover(tmp_path, tmp_path, None, 1)
    assert calls == ['released', 'launch']
    assert store.get('sentinel') == 'kept'


def test_never_breaks_a_busy_profile_lock(tmp_path):
    with worker.DataLock(tmp_path):
        with pytest.raises(ValueError, match='continua em uso'):
            worker.wait_for_shutdown(tmp_path, timeout=0)
        with pytest.raises(ValueError):
            with worker.DataLock(tmp_path):
                pytest.fail('lock lost')
