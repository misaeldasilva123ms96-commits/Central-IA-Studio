"""Additive multimedia metadata in the existing SQLite database."""
from contextlib import closing
import json,re,sqlite3,threading,time,uuid
from pathlib import Path,PurePosixPath

ACTIVE=('preparing','loading','generating','decoding','exporting')
TERMINAL=('completed','cancelled','failed')
ORDER={'waiting':0,'preparing':1,'loading':2,'generating':3,'decoding':4,'exporting':5,'completed':6}

def safe_output(root,relative):
    if not isinstance(relative,str) or not relative or any(c in relative for c in (':','\\','\x00')):
        raise ValueError('Caminho de saída inválido')
    path=PurePosixPath(relative)
    if path.is_absolute() or '..' in path.parts:raise ValueError('Saída fora da pasta gerenciada')
    root=Path(root).resolve();target=(root/relative).resolve()
    if not target.is_relative_to(root):raise ValueError('Saída fora da pasta gerenciada')
    return target

def encoded(value):return json.dumps(value,ensure_ascii=False,allow_nan=False)

class MediaStore:
    def __init__(self,store):
        self.store=store;self.lock=threading.RLock()
        if store.get('media_schema',0)>1:raise ValueError('Esquema multimídia mais recente; dados preservados')
        with store.db() as db:
            exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='media_jobs'").fetchone()
        if not exists:
            backup=store.directory/('backup-media-'+str(time.time_ns())+'.sqlite3')
            with store.db() as source,closing(sqlite3.connect(backup)) as target:source.backup(target)
        with store.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS media_packages(id TEXT PRIMARY KEY,created REAL NOT NULL,value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS media_jobs(id TEXT PRIMARY KEY,status TEXT NOT NULL,created REAL NOT NULL,updated REAL NOT NULL,value TEXT NOT NULL);
            CREATE UNIQUE INDEX IF NOT EXISTS media_single_active ON media_jobs((1)) WHERE status IN ('preparing','loading','generating','decoding','exporting');
            CREATE TABLE IF NOT EXISTS media_assets(id TEXT PRIMARY KEY,job TEXT NOT NULL REFERENCES media_jobs(id),created REAL NOT NULL,title TEXT NOT NULL,favorite INTEGER NOT NULL DEFAULT 0,kind TEXT NOT NULL,path TEXT NOT NULL,metadata TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS media_installs(id TEXT PRIMARY KEY,status TEXT NOT NULL,updated REAL NOT NULL,value TEXT NOT NULL);
            """)
        store.put('media_schema',1)

    def register_package(self,model_id,value):
        with self.lock,self.store.db() as db:
            db.execute('INSERT OR REPLACE INTO media_packages VALUES (?,?,?)',(model_id,time.time(),encoded(value)))
        return self.package(model_id)

    def package(self,model_id):
        with self.store.db() as db:row=db.execute('SELECT value FROM media_packages WHERE id=?',(model_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def packages(self):
        with self.store.db() as db:return {r['id']:json.loads(r['value']) for r in db.execute('SELECT * FROM media_packages')}

    def remove_package(self,model_id):
        with self.lock,self.store.db() as db:db.execute('DELETE FROM media_packages WHERE id=?',(model_id,))

    def create_job(self,model_id,parameters,output_root,runtime=None):
        now=time.time();jid=uuid.uuid4().hex
        value=dict(model_id=model_id,parameters=parameters,output_root=str(Path(output_root).resolve()),
                   runtime=runtime or {},logs=[],progress=None,error=None,outputs=[],elapsed=None,
                   backend=parameters.get('backend','auto'),cancel_requested=False)
        with self.lock,self.store.db() as db:
            db.execute('INSERT INTO media_jobs VALUES (?,?,?,?,?)',(jid,'waiting',now,now,encoded(value)))
        return self.job(jid)

    def _job(self,row):
        if not row:raise ValueError('Tarefa multimídia não encontrada')
        return dict({'logs':[]},**json.loads(row['value']))|dict(id=row['id'],status=row['status'],created=row['created'],updated=row['updated'])

    def job(self,jid):
        with self.store.db() as db:return self._job(db.execute('SELECT * FROM media_jobs WHERE id=?',(jid,)).fetchone())

    def remove_generation(self,jid):
        # Remove library references atomically. Never unlink user files or frame directories.
        with self.lock,self.store.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT status FROM media_jobs WHERE id=?',(jid,)).fetchone()
            if not row or row['status'] not in TERMINAL:
                raise ValueError('Aguarde a geração terminar ou cancele a tarefa.')
            if db.execute("""SELECT 1 FROM media_jobs WHERE json_extract(value,'$.runtime.source_job')=?
                           AND status NOT IN ('completed','failed','cancelled')""",(jid,)).fetchone():
                raise ValueError('Aguarde a exportação terminar.')
            if db.execute("""SELECT 1 FROM media_jobs WHERE json_extract(value,'$.runtime.source_job')=?
                           AND status='completed' LIMIT 1""",(jid,)).fetchone():
                raise ValueError('Esta geração mantém os quadros de uma exportação derivada. Remova primeiro a exportação derivada do histórico.')
            db.execute('DELETE FROM media_assets WHERE job=?',(jid,))
            db.execute('DELETE FROM media_jobs WHERE id=?',(jid,))
        return dict(deleted=True,files_preserved=True)

    def jobs(self,limit=60):
        with self.store.db() as db:
            return [self._job(r) for r in db.execute("SELECT id,status,created,updated,json_remove(value,'$.logs','$.command') AS value FROM media_jobs ORDER BY created DESC LIMIT ?",(max(1,min(limit,200)),))]

    def has_pending(self,model_id=None):
        with self.store.db() as db:
            return db.execute("""SELECT 1 FROM media_jobs WHERE status IN
                ('waiting','preparing','loading','generating','decoding','exporting')
                AND (? IS NULL OR json_extract(value,'$.model_id')=?) LIMIT 1""",
                (model_id,model_id)).fetchone() is not None

    def next_waiting(self):
        with self.store.db() as db:row=db.execute("SELECT * FROM media_jobs WHERE status='waiting' ORDER BY created LIMIT 1").fetchone()
        return self._job(row) if row else None

    def change_job(self,jid,status=None,**changes):
        allowed={'error','progress','logs','elapsed','started','completed','backend','outputs','metrics','runtime','command','encoder','phase','warnings','seed','cancel_requested'}
        if set(changes)-allowed:raise ValueError('Campo de tarefa não permitido')
        with self.lock,self.store.db() as db:
            row=db.execute('SELECT * FROM media_jobs WHERE id=?',(jid,)).fetchone();old=self._job(row)
            target=status or old['status']
            if target not in (*ORDER,*TERMINAL):raise ValueError('Estado de tarefa inválido')
            if old['status'] in TERMINAL and target!=old['status']:raise ValueError('Tarefa finalizada não pode reiniciar')
            if target not in TERMINAL and ORDER[target]<ORDER[old['status']]:raise ValueError('Transição regressiva de tarefa')
            value=json.loads(row['value']);value.update(changes)
            try:db.execute('UPDATE media_jobs SET status=?,updated=?,value=? WHERE id=?',(target,time.time(),encoded(value),jid))
            except sqlite3.IntegrityError as error:raise ValueError('Outra tarefa multimídia já está em execução') from error
        return self.job(jid)

    def log(self,jid,line):
        with self.lock:
            job=self.job(jid);logs=job['logs'][-499:]+[dict(time=time.time(),text=str(line)[:4000])]
            return self.change_job(jid,logs=logs)

    def recover(self):
        with self.store.db() as db:
            interrupted=[self._job(r) for r in db.execute("SELECT * FROM media_jobs WHERE status IN ('preparing','loading','generating','decoding','exporting')")]
        for job in interrupted:self.change_job(job['id'],status='failed',error='Execução interrompida pelo encerramento do aplicativo; originais preservados.')
        with self.store.db() as db:
            rows=list(db.execute("SELECT * FROM media_installs WHERE status IN ('preparing','downloading','verifying')"))
        for row in rows:self.set_install(row['id'],'paused',dict(json.loads(row['value']),notice='Download interrompido; utilize Continuar.'))

    def add_asset(self,jid,kind,path,title,metadata):
        job=self.job(jid);safe_output(job['output_root'],path)
        if kind not in ('image','video','frames'):raise ValueError('Tipo de mídia inválido')
        aid=uuid.uuid4().hex
        with self.lock,self.store.db() as db:
            db.execute('INSERT INTO media_assets VALUES (?,?,?,?,?,?,?,?)',(aid,jid,time.time(),title[:160],0,kind,path,encoded(metadata)))
        return self.asset(aid)

    def _asset(self,row):
        if row is None:raise ValueError('Mídia não encontrada')
        return dict(row)|dict(favorite=bool(row['favorite']),metadata=json.loads(row['metadata']))

    def asset(self,aid):
        with self.store.db() as db:return self._asset(db.execute('SELECT * FROM media_assets WHERE id=?',(aid,)).fetchone())

    def assets(self,query='',kind='',favorites=False,limit=200):
        with self.store.db() as db:
            rows=db.execute("SELECT * FROM media_assets WHERE (title LIKE ? OR metadata LIKE ?) AND (?='' OR kind=?) AND (?=0 OR favorite=1) ORDER BY created DESC LIMIT ?",
                            ('%'+query+'%','%'+query+'%',kind,kind,int(favorites),max(1,min(limit,500))))
            return [self._asset(r) for r in rows]

    def edit_asset(self,aid,*,title=None,favorite=None):
        with self.lock:
            old=self.asset(aid)
            title=old['title'] if title is None else title.strip()
            if not title or len(title)>160 or '\x00' in title:raise ValueError('Título deve ter de 1 a 160 caracteres')
            with self.store.db() as db:
                db.execute('UPDATE media_assets SET title=?,favorite=? WHERE id=?',(title,int(old['favorite'] if favorite is None else bool(favorite)),aid))
        return self.asset(aid)

    def remove_asset(self,aid):
        old=self.asset(aid)
        with self.lock,self.store.db() as db:db.execute('DELETE FROM media_assets WHERE id=?',(aid,))
        return old

    def asset_file(self,aid):
        asset=self.asset(aid);job=self.job(asset['job'])
        return safe_output(job['output_root'],asset['path'])

    def set_install(self,model_id,status,value):
        with self.lock,self.store.db() as db:
            db.execute('INSERT OR REPLACE INTO media_installs VALUES (?,?,?,?)',(model_id,status,time.time(),encoded(value)))
        return self.install(model_id)

    def install(self,model_id):
        with self.store.db() as db:row=db.execute('SELECT * FROM media_installs WHERE id=?',(model_id,)).fetchone()
        return dict(json.loads(row['value']),id=row['id'],status=row['status'],updated=row['updated']) if row else None

    def installs(self):
        with self.store.db() as db:rows=list(db.execute('SELECT * FROM media_installs ORDER BY updated DESC'))
        return [dict(json.loads(r['value']),id=r['id'],status=r['status'],updated=r['updated']) for r in rows]
