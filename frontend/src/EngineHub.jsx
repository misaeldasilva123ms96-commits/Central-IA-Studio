import React,{useState,useEffect} from 'react';
import {api} from './api';

const names={central:'Central Engine / KoboldCpp',ollama:'Ollama',lmstudio:'LM Studio'};
const defaults={ollama:11434,lmstudio:1234};

export default function EngineHub({engine,refreshEngine,notify}){
 const [state,setState]=useState(null),[choice,setChoice]=useState('central');
 const [port,setPort]=useState(''),[model,setModel]=useState('');
 const [list,setList]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 function choose(kind,data){
   setChoice(kind);setList(null);setError('');
   setPort(data.targets[kind]?.port??defaults[kind]??'');
   setModel(data.targets[kind]?.model??'');
 }
 useEffect(()=>{
   let live=true;
   api('/local-services').then(data=>{
     if(live){setState(data);choose(data.active,data);}
   }).catch(e=>{if(live)setError(e.message);});
   return ()=>{live=false;};
 },[]);
 const target={kind:choice,...(choice==='central'?{}:{port:Number(port),model})};
 const current=list?.find(m=>m.id===model);
 async function submit(test){
   setBusy(true);setError('');
   try{
     if(test){
       setList(null);
       const data=await api('/local-services/test',target);
       setList(data.models);
       if(!data.models.some(m=>m.id===model))setModel('');
     }else{
       const data=await api('/local-services/select',target);
       setState(data);choose(data.active,data);await refreshEngine();
       notify('Motor local selecionado · '+names[data.active]);
     }
   }catch(e){setError(e.message);}finally{setBusy(false);}
 }
 return <section className="panel">
  <h3>Motores locais</h3>
  {state&&<>
   <p>Selecionado · {names[state.active]} {state.targets[state.active]?.model}</p>
   <div className="session-grid">
    <label className="field">Motor local
     <select aria-label="Motor local" disabled={busy} value={choice} onChange={e=>choose(e.target.value,state)}>
      {Object.entries(names).map(([key,label])=><option key={key} value={key}>{label}</option>)}
     </select>
    </label>
    {choice!=='central'&&<label className="field">Porta em 127.0.0.1
     <input type="number" min="1024" max="65535" disabled={busy} value={port}
       onChange={e=>{setPort(e.target.value);setList(null);setModel('');setError('');}}/>
    </label>}
   </div>
   {choice!=='central'?<>
    <p>Abra o serviço e carregue um modelo local. Use somente servidores confiáveis, com recursos de nuvem desativados. O serviço receberá mensagens, histórico e conteúdo autorizado no modo local.</p>
    <button disabled={busy||!Number.isInteger(+port)||port<1024||port>65535} onClick={()=>submit(true)}>Detectar e testar conexão</button>
    {list&&(!list.length?<p role="status">Conectado, sem modelos locais carregados com contexto identificado.</p>:
     <label className="field">Modelo carregado
      <select aria-label="Modelo carregado" disabled={busy} value={current?model:''} onChange={e=>setModel(e.target.value)}>
       <option value="">Escolha um modelo</option>
       {list.map(m=><option key={m.id} value={m.id}>{m.id} · contexto {m.context}</option>)}
      </select>
     </label>)}
    {current&&<small>Chat por texto · {current.tools?'Ferramentas declaradas':'Ferramentas nativas a confirmar'} · Sem envio de imagens nesta etapa.</small>}
   </>:<p>Configure o executável e a conexão em Configurações. Inicie o GGUF na biblioteca ou conecte o motor existente.</p>}
   {engine.owned&&<p>Pare o motor gerenciado antes de trocar.</p>}
   <button className="primary" disabled={busy||engine.owned||(choice==='central'?state.active==='central':!current)}
      onClick={()=>submit(false)}>Usar este motor local</button>
   <small>A escolha não altera o modo Local/API. Provedores externos ficam na aba API.</small>
  </>}
  {error&&<p role="alert" className="warning">{error}</p>}
 </section>;
}
