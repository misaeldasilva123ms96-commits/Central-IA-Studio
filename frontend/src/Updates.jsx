import React,{useEffect,useRef,useState} from 'react';
import {createPortal} from 'react-dom';
import {Download,Check,X,RotateCw,AlertCircle} from 'lucide-react';
import {api} from './api';
import './updates.css';

const size=n=>(n/1048576).toLocaleString('pt-BR',{maximumFractionDigits:1})+' MiB';
const labels={offer:'Confirmando a versão e a assinatura',reuse:'Conferindo componentes locais',download:'Baixando atualização',verify:'Verificando assinatura e integridade',backup:'Preparando o backup',install:'Instalando e reiniciando o Studio'};
const trigger=()=>window.dispatchEvent(new Event('studio-update'));
const canOffer=d=>d?.trusted && d.desktop && d.last?.update?.authenticated;

function UpdateDialog({data,close}){
 const dialog=useRef(null),[progress,setProgress]=useState(null),[error,setError]=useState('');
 const update=data.last?.update,done=data.completed;
 const busy=!!progress;
 useEffect(()=>{
  const el=dialog.current;el.showModal();
  return ()=>el.close();
 },[]);
 async function install(){
  setError('');setProgress({phase:'offer'});
  let active=true;
  const poll=async()=>{
   try{
    const {progress:p}=await api('/updates/status');
    if(active && p?.phase)setProgress(p);
   }catch{/* The request below reports connection loss. */}
  };
  const timer=setInterval(poll,400);
  try{
   await api('/updates/install?tag='+encodeURIComponent(update.tag),{});
   setProgress({phase:'install',received:update.download,total:update.download});
  }catch(e){
   setError(e.message==='Failed to fetch'?'A conexão foi interrompida. Confira a rede e tente novamente.':e.message);
   setProgress(null);
  }finally{active=false;clearInterval(timer);}
 }
 const total=progress?.total??update?.download;
 const received=progress?.received??0;
 const percent=total?Math.min(100,Math.floor(100*received/total)):0;
 return createPortal(<dialog ref={dialog} className="studio-update" aria-labelledby="update-title" onCancel={e=>{e.preventDefault();if(!busy)close();}}>
  <div className="update-top"><img src="/central-mark.png" alt=""/>Central IA Studio
   <button disabled={busy} onClick={close} aria-label="Fechar atualização"><X size={18}/></button>
  </div>
  <h2 id="update-title">{done?'Atualização concluída':busy?'Atualizando o Studio':'Atualização disponível'}</h2>
  {done?<><p>O Studio foi atualizado para a versão {done}.</p><footer><button className="primary" onClick={close}><Check size={16}/>Concluir</button></footer></>:<>
   <div className="update-versions"><span>{data.last.current}</span> → <strong>{update.tag.slice(1)}</strong><small>{update.channel==='stable'?'Estável':'Experimental'}</small></div>
   {!busy && <>
    <h3>Novidades e correções</h3>
    <ul>{(update.notes||'Esta versão não inclui notas.').split(/\r?\n/).filter(s=>s.trim()).map((s,i)=><li key={i}>{s.replace(/^\s*[-*#]+\s*/,'')}</li>)}</ul>
    <div className="update-bytes"><span>Download necessário</span><strong>{size(total)}</strong></div>
    <p>O Studio fará um backup e reiniciará automaticamente.</p>
   </>}
   {busy && <div role="status" className="update-progress">
    <div className="update-bytes"><strong>{labels[progress.phase]}</strong>{progress.total>0 && <span>{percent}%</span>}</div>
    <progress aria-label="Progresso da atualização" max={100} value={progress.total?percent:undefined}/>
    {progress.total>0 && <span>{size(received)} de {size(total)}</span>}
   </div>}
   {error && <p role="alert"><AlertCircle size={17}/>{error}</p>}
   {!busy && <footer><button onClick={close}>Mais tarde</button><button className="primary" onClick={install}>{error?<RotateCw size={16}/>:<Download size={16}/>}{error?'Tentar novamente':'Atualizar agora'}</button></footer>}
  </>}
 </dialog>,document.body);
}

export function UpdateNotice(){
 const [data,setData]=useState(null),[modal,setModal]=useState(null);
 useEffect(()=>{
  let active=true;
  async function refresh(open=false){
   try{
    const d=await api('/updates/status');
    if(!active)return;
    setData(d);
    if(d.completed || (open && canOffer(d)))setModal(m=>m||d);
   }catch{/* Local use remains available offline. */}
  }
  const show=()=>refresh(true),id=setInterval(()=>refresh(),12000);
  refresh();
  window.addEventListener('studio-update',show);
  return ()=>{active=false;clearInterval(id);window.removeEventListener('studio-update',show);};
 },[]);
 function close(){
  const tag=modal.completed?'v'+modal.completed:modal.last.update.tag;
  api('/updates/dismiss?tag='+encodeURIComponent(tag),{}).catch(()=>{});
  setModal(null);
 }
 const later=data?.deferred?.tag===data?.last?.update?.tag && data?.deferred?.until*1000>Date.now();
 return <>
  {canOffer(data) && !data.completed && <button type="button" className={'update-trigger'+(later?' later':'')} title="Nova atualização disponível" aria-label="Nova atualização disponível" aria-haspopup="dialog" onClick={()=>setModal(data)}><Download size={18} strokeWidth={2.2}/></button>}
  {modal && <UpdateDialog data={modal} close={close}/>}
 </>;
}

export default function Updates(){
 const [data,setData]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 useEffect(()=>{api('/updates/status').then(setData).catch(e=>setError(e.message));},[]);
 const prefs=data?.preferences;
 async function run(changes){
  setBusy(true);setError('');
  try{
   if(changes)await api('/updates/preferences',{...prefs,...changes});
   else await api('/updates/check?channel='+prefs.channel,{});
   const d=await api('/updates/status');setData(d);
   if(!changes && canOffer(d))trigger();
  }catch(e){setError(e.message);}
  finally{setBusy(false);}
 }
 return <section className="panel">
   <h3>Atualizações do Studio</h3>
   <p>Beta 0.9.2 sem Authenticode. Os manifestos de atualização usam Ed25519. Se o Windows bloquear a instalação, interrompa o processo.</p>
   <p>A consulta usa o GitHub. O download começa apenas quando você confirmar.</p>
   {prefs && <>
    <label className="field">Canal
     <select disabled={busy} value={prefs.channel} onChange={e=>run({channel:e.target.value})}>
      <option value="stable">Estável</option><option value="experimental">Incluir experimentais</option>
     </select>
    </label>
    <label><input type="checkbox" disabled={busy} checked={prefs.automatic} onChange={e=>run({automatic:e.target.checked})}/> Consultar diariamente enquanto o Studio estiver aberto</label>
    <button disabled={busy} onClick={()=>run()}>Consultar versões</button>
   </>}
   <div role="status">{error || (busy?'Consultando…':data?.last&&!data.last.update?'Você já usa a versão mais recente deste canal.':'')}</div>
   {canOffer(data) && <button onClick={trigger}>Ver atualização {data.last.update.tag}</button>}
   {data?.last?.update && !canOffer(data) && <p>Esta edição ainda não pode validar e instalar atualizações integradas.</p>}
 </section>;
}
