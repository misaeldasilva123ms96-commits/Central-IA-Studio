import sqlite3
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.storage import Store


def test_library(tmp_path):
    with TestClient(create_app(tmp_path)) as c:
        base='/api/knowledge'
        assert c.post(base,json={'name':'Teste'}).status_code==403
        c.headers['X-Central-Token']=c.get('/api/bootstrap').json()['token']
        def space(name):
            return base+'/'+c.post(base,json={'name':name}).json()['id']
        a,b=space('Projeto A'),space('Projeto B')
        def query(path,q='cafe'):
            return c.post(path+'/search',json={'query':q}).json()['sources']
        data='Café de Minas'.encode()
        doc=c.post(a+'/files',params={'name':'../nota.md','folder':'Notas','category':'Compras'},content=data).json()
        assert doc['name']=='nota.md'
        assert not query(b)
        hit=query(a)[0]
        assert hit['sha256']==doc['sha256'] and hit['excerpt']=='Café de Minas'
        assert hit['folder']=='Notas' and hit['category']=='Compras'
        assert not query(a,'termoausente')
        assert c.post(a+'/answer',json={'query':'ausente'}).json()['sources']==[]
        assert c.post(a+'/answer',json={'query':'cafe'}).status_code==400
        assert c.post(a+'/search',json={'query':'*""'}).status_code==400
        path='/files/'+doc['id']
        assert c.delete(b+path+'/index').status_code==404
        assert c.delete(a+path+'/index').is_success and not query(a)
        assert c.post(a+path+'/export').content==data
        assert c.post(a+path+'/index').is_success and query(a)
        assert c.post(a+'/files',params={'name':'nota.md','replace':doc['id']},content=b'\0').status_code==400
        assert query(a)
        assert c.post(a+'/files',params={'name':'nota.md','replace':doc['id']},content=b'Novo').is_success
        assert not query(a) and query(a,'novo')
        assert c.get(a).json()[0]['category']=='Compras'
        backup=c.app.state.store.backup()
    with sqlite3.connect(backup) as db:
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        assert db.execute('select count(*) from knowledge_fts').fetchone()[0]==1
    with TestClient(create_app(tmp_path)) as c:
        c.headers['X-Central-Token']=c.get('/api/bootstrap').json()['token']
        assert query(a,'novo')


def test_pages_and_rebuild(tmp_path):
    from backend.knowledge import Library
    from backend.attachments import ingest
    lib=Library(Store(tmp_path))
    sid=lib.create('PDF')['id']
    item=ingest('t.txt',b'primeira\n\nsegunda')
    item.update(name='t.pdf',pages=[0,10])
    lib.save(sid,item,'','',None)
    source=lib.search(sid,'segunda')[0]
    assert source['page']==2 and source['start']==10
    assert source['excerpt']=='segunda'


def test_answer_only_bundled_engine(tmp_path,monkeypatch):
    from unittest.mock import Mock, AsyncMock
    from backend.knowledge import Library
    from backend.attachments import ingest
    with TestClient(create_app(tmp_path)) as c:
        c.headers['X-Central-Token']=c.get('/api/bootstrap').json()['token']
        state=c.app.state
        lib=Library(state.store)
        sid=lib.create('Relatorio')['id']
        lib.save(sid,ingest('nota.txt',b'financas receita 50'),'','',None)
        endpoint='/api/knowledge/'+sid+'/answer'
        engine,hub=state.engine,state.hub
        monkeypatch.setattr("backend.knowledge.bundled_engine",lambda: str(tmp_path/'central-engine-nocuda'))
        proc=Mock(args=[str(tmp_path/'outro')])
        proc.poll.return_value=None
        engine.process=proc
        engine.status=AsyncMock(return_value=dict(owned=True,kind='central'))
        hub.prepare=AsyncMock(return_value=({},{}))
        async def stream(payload):
            yield {'choices':[{'delta':{'content':'Receita 50 [1]'},'finish_reason':'stop'}]}
        hub.stream=stream
        try:
            def ask():
                return c.post(endpoint,json={'query':'receita'})
            assert ask().status_code==400
            proc.args=[str(tmp_path/'central-engine-nocuda')]
            for service in ['ollama','lmstudio']:
                hub.active=service
                assert ask().status_code==400
            hub.prepare.assert_not_called()
            hub.active='central'
            result=ask().json()
            assert result['answer']=='Receita 50 [1]'
            assert result['sources'][0]['name']=='nota.txt'
            assert not hub.request_key and not engine.generation_lock.locked()
            assert len(hub.prepare.call_args.args)==2
        finally:
            hub.active='central'
            engine.process=None


def test_real_pdf_pages(tmp_path):
    from io import BytesIO
    from pypdf import PdfWriter
    from pypdf.generic import NameObject,DecodedStreamObject,DictionaryObject
    from backend.knowledge import Library
    from backend.attachments import ingest
    writer=PdfWriter()
    writer.add_blank_page(200,200)
    page=writer.add_blank_page(200,200)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),
                           NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
    stream=DecodedStreamObject()
    stream.set_data(b'BT /F1 12 Tf 10 100 Td (Relatorio mensal) Tj ET')
    page[NameObject('/Contents')]=stream
    buf=BytesIO()
    writer.write(buf)
    lib=Library(Store(tmp_path))
    sid=lib.create('Arquivo')['id']
    lib.save(sid,ingest('teste.pdf',buf.getvalue()),'','',None)
    assert lib.search(sid,'mensal')[0]['page']==2
