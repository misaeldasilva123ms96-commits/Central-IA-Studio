import React,{useState,useEffect} from 'react';
import {api,uploadFile,exportOriginal} from './api';
import './knowledge.css';

export default function Knowledge(){
 const [spaces,setSpaces]=useState([]),[name,setName]=useState(''),[id,setId]=useState('');
 const [files,setFiles]=useState([]),[folder,setFolder]=useState(''),[category,setCategory]=useState('');
 const [query,setQuery]=useState(''),[result,setResult]=useState(null);
 const [busy,setBusy]=useState(''),[notice,setNotice]=useState('');
 const base='/knowledge/'+id;
 async function run(task,fn){
   setBusy(task);setNotice('');
   try{await fn();}catch(e){setNotice(e.message);}finally{setBusy('');}
 }
 async function select(key){
   setId(key);setResult(null);setFiles([]);setQuery('');setFolder('');setCategory('');
   if(key)setFiles(await api('/knowledge/'+key));
 }
 useEffect(()=>{
   run('Projetos',async()=>{
     const list=await api('/knowledge');setSpaces(list);
     if(list.length)await select(list[0].id);
   });
 },[]);
 function create(e){
   e.preventDefault();
   run('Projeto',async()=>{
     const added=await api('/knowledge',{name});
     setSpaces([...spaces,added]);setName('');await select(added.id);
   });
 }
 function importFile(e,old){
   const file=e.target.files[0];e.target.value='';
   if(!file||old&&!window.confirm('Substituir a cópia de '+old.name+' neste projeto? O arquivo de origem será preservado.'))return;
   run('Indexação',async()=>{
     const data=await uploadFile(file,{id,params:old?{replace:old.id}:{folder,category}});
     setResult(null);setFiles(await api(base));setNotice(data.warning||'Documento indexado.');
   });
 }
 function toggle(file){
   run('Índice',async()=>{
     await api(base+'/files/'+file.id+'/index',{},file.indexed?'DELETE':'POST');
     setResult(null);setFiles(await api(base));
   });
 }
 function search(action){
   setResult(null);
   run(action==='answer'?'Resposta local':'Pesquisa',async()=>{
     setResult(await api(base+'/'+action,{query}));
   });
 }
 return <section className="page knowledge">
  <h2>Central de Conhecimento</h2>
  <p>Pesquise aqui mesmo sem um modelo carregado. Os documentos ficam na base local e nos backups do Studio.</p>
  {notice&&<p role="status">{notice}</p>}
  {busy&&<p role="status">{busy} em andamento… {busy==='Resposta local'&&<button onClick={()=>api(base+'/cancel',{}).catch(e=>setNotice(e.message))}>Parar</button>}</p>}
  <fieldset disabled={!!busy}>
   <div className="panel">
    <form onSubmit={create} className="knowledge-row">
     {!!spaces.length&&<label className="field">Projeto
      <select value={id} onChange={e=>{const key=e.target.value;run('Projeto',()=>select(key));}}>
       {spaces.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}
      </select></label>}
     <label className="field">Novo projeto<input maxLength={90} value={name} placeholder="Ex. Estudos" onChange={e=>setName(e.target.value)}/></label>
     <button disabled={!name.trim()}>Criar projeto</button>
    </form>
   </div>
   {id&&<>
    <div className="panel">
     <form className="knowledge-row" onSubmit={e=>{e.preventDefault();search('search');}}>
      <label className="field">Pesquisar neste projeto<input maxLength={400} value={query} onChange={e=>{setQuery(e.target.value);setResult(null);}} placeholder="Digite uma pergunta ou palavras-chave"/></label>
      <button className="primary" disabled={!query.trim()}>Pesquisar</button>
      <button type="button" disabled={!query.trim()} onClick={()=>search('answer')}>Responder com Central Engine</button>
     </form>
     <small>A resposta usa os dois principais trechos no motor integrado, sem API, internet ou ferramentas. Confira a interpretação nas fontes.</small>
     {result&&<div aria-live="polite">
      {result.answer&&<p className="knowledge-text">{result.answer}</p>}
      {!result.sources.length&&!result.answer&&<p>Sem evidências suficientes neste projeto.</p>}
      {result.sources.map((s,i)=><article key={s.id+'-'+s.start}>
       <strong>[{i+1}] {s.name} {s.page?'· página '+s.page:''}</strong>
       <small> · caractere {s.start+1} · {s.folder} {s.category}</small>
       <blockquote className="knowledge-text">{s.excerpt}</blockquote>
       <details><summary>Verificar fonte</summary>SHA-256 · {s.sha256}</details>
      </article>)}
     </div>}
    </div>
    <div className="panel">
     <h3>Documentos · {files.length}</h3>
     <div className="knowledge-row">
      <label className="field">Pasta virtual<input maxLength={80} value={folder} onChange={e=>setFolder(e.target.value)}/></label>
      <label className="field">Categoria<input maxLength={80} value={category} onChange={e=>setCategory(e.target.value)}/></label>
      <label className="field">Importar documento<input type="file" onChange={e=>importFile(e)}/></label>
     </div>
     <small>PDF, DOCX, XLSX, TXT, CSV, Markdown, código e imagens · até 8 MiB por arquivo. Imagens e digitalizações sem texto ficam sem pesquisa. Sem OCR.</small>
     {files.map(f=><article key={f.id}>
      <strong>{f.name}</strong> · {f.folder||'Raiz'} · {f.category||'Sem categoria'} · {f.indexed?'Indexado':'Sem índice'}
      {f.warning&&<p className="warning">{f.warning}</p>}
      <div className="actions">
       <button onClick={()=>toggle(f)}>{f.indexed?'Excluir índice':'Recriar índice'}</button>
       <button onClick={()=>run('Exportação',()=>exportOriginal(id,f))}>Exportar original</button>
       <details><summary>Atualizar documento</summary><input type="file" aria-label={'Substituir '+f.name} onChange={e=>importFile(e,f)}/></details>
      </div>
      <small>SHA-256 · {f.sha256}</small>
     </article>)}
     <p>Excluir o índice retira o documento da busca e mantém a cópia local.</p>
     <button onClick={()=>run('Backup',async()=>setNotice('Backup criado · '+(await api('/backup',{})).file))}>Criar backup da base completa</button>
    </div>
   </>}
  </fieldset>
 </section>;
}
