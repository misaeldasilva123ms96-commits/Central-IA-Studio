import React,{useEffect,useState} from 'react';
import {api} from './api';

export function UpdateNotice(){
 const [offer,setOffer]=useState(null);
 useEffect(()=>{
  let active=true;
  async function poll(){
   try{
    const data=await api('/updates/status');
    if(!active || !data.desktop)return;
    if(data.completed){
     setOffer({completed:data.completed});return;
    }
    const tag=data.last?.update?.tag;
    const later=data.deferred?.tag===tag && data.deferred.until*1000>Date.now();
    if(data.preferences.automatic && tag && !later)setOffer(data);
    else setOffer(null);
   }catch{/* A janela continua disponível offline. */}
  }
  poll();const id=setInterval(poll,60000);
  return ()=>{active=false;clearInterval(id);};
 },[]);
 if(!offer)return null;
 const close=()=>{
  const tag=offer.completed?'v'+offer.completed:offer.last.update.tag;
  api('/updates/dismiss?tag='+encodeURIComponent(tag),{}).catch(()=>{});
  setOffer(null);
 };
 return <aside style={{position:'fixed',right:18,bottom:18,zIndex:1000,width:'min(400px,92vw)',maxHeight:'80vh',overflow:'auto',background:'#202426',padding:16,border:'1px solid #52605d',borderRadius:14}} aria-live="polite">
 {offer.completed?<><p>Studio atualizado para {offer.completed}.</p><button onClick={close}>Fechar</button></>:<Offer data={offer} result={offer.last} close={close}/>}
 </aside>;
}

function Offer({data,result,close}){
 const [busy,setBusy]=useState(false),[progress,setProgress]=useState(null),[error,setError]=useState('');
 const update=result.update;
 async function install(){
  setBusy(true);setError('');
  const timer=setInterval(async()=>{
   try{setProgress((await api('/updates/status')).progress);}catch{/* Reinício do serviço. */}
  },800);
  try{await api('/updates/install?tag='+encodeURIComponent(update.tag),{});}
  catch(e){setError(e.message);setBusy(false);}
  finally{clearInterval(timer);}
 }
 return <>
  <h3>Atualização disponível · {update.tag}</h3>
  <p>Instalada {result.current} · {update.channel==='stable'?'Estável':'Experimental'} · Instalador completo {Math.ceil(update.size/1048576)} MiB</p>
  <p style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{update.notes || 'Sem notas de versão.'}</p>
  {!data.trusted && <p>Aguardando a chave oficial de assinatura.</p>}
  {!data.desktop && <p>A instalação integrada requer a edição Desktop com atualizador.</p>}
  {busy && <div role="status">{progress?.total && progress.received<progress.total?
    <><progress aria-label="Download" max={progress.total} value={progress.received}/> {Math.floor(progress.received*100/progress.total)}% de {Math.ceil(progress.total/1048576)} MiB</>:
    'Verificando arquivos e preparando o reinício…'}</div>}
  {error && <p role="alert">{error}</p>}
  <button disabled={busy||!data.trusted||!data.desktop} onClick={install}>Atualizar agora</button>
  <button disabled={busy} onClick={close}>Lembrar mais tarde</button>
 </>;
}

export default function Updates(){
 const [data,setData]=useState(null),[result,setResult]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 useEffect(()=>{api('/updates/status').then(d=>{setData(d);setResult(d.last);}).catch(e=>setError(e.message));},[]);
 const prefs=data?.preferences;
 async function runDismiss(tag){
  try{
   await api('/updates/dismiss?tag='+encodeURIComponent(tag),{});
   setResult(null);
  }catch(e){setError(e.message);}
 }
 async function run(changes){
  setBusy(true);setError('');setResult(null);
  try{
   if(changes){
    const preferences=await api('/updates/preferences',{...prefs,...changes});
    setData({...data,preferences});
   }else setResult(await api('/updates/check?channel='+prefs.channel,{}));
  }catch(e){setError(e.message);}
  finally{setBusy(false);}
 }
 return <section className="panel">
   <h3>Atualizações do Studio</h3>
   <p>Consulte as versões publicadas no GitHub. Ao atualizar, o Studio fará um backup e reiniciará.</p>
   {prefs && <>
    <label className="field">Canal
     <select disabled={busy} value={prefs.channel} onChange={e=>run({channel:e.target.value})}>
      <option value="stable">Estável</option><option value="experimental">Incluir experimentais</option>
     </select>
    </label>
    <label><input type="checkbox" disabled={busy} checked={prefs.automatic} onChange={e=>run({automatic:e.target.checked})}/> Consultar diariamente enquanto o Studio estiver aberto</label>
    <button disabled={busy} onClick={()=>run()}>Consultar versões</button>
   </>}
   <div role="status">{error || (busy?'Aguarde…':result&&!result.update?'Nenhum instalador mais recente encontrado.':'')}</div>
   {result?.update && <Offer data={data} result={result} close={()=>runDismiss(result.update.tag)}/>}
 </section>;
}
