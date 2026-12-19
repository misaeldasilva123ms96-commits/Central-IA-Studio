import React,{useEffect,useState} from 'react';
import {api} from './api';

export default function Updates(){
 const [settings,setSettings]=useState(null);
 const [busy,setBusy]=useState('');
 const [result,setResult]=useState(null);
 const [error,setError]=useState('');
 const [progress,setProgress]=useState(null);
 const [backup,setBackup]=useState(null);
 useEffect(()=>{
   let active=true;
   api('/updates/status').then(data=>{
     if(active){setSettings(data);setResult(data.last);}
   }).catch(e=>{if(active)setError(e.message);});
   return ()=>{active=false;};
 },[]);
 const prefs=settings?.preferences;
 async function run(message,action){
   setBusy(message); setError('');
   try {await action();}
   catch(e){setError(e.message);}
   finally{setBusy('');}
 }
 function save(changes){
   run('Salvando…',async()=>{
     const preferences=await api('/updates/preferences',{...prefs,...changes});
     setSettings({...settings,preferences});setResult(null);
   });
 }
 function check(){
   run('Consultando…',async()=>{
     setResult(null);
     setResult(await api('/updates/check?channel='+prefs.channel,{}));
   });
 }
 const update=result?.update;
 function prepare(){
   run('Verificando assinatura e baixando…',async()=>{
     setBackup(null);
     const timer=setInterval(async()=>{
       try{setProgress((await api('/updates/status')).progress);}
       catch{/* A requisição principal sinaliza a falha do download. */}
     },1000);
     try{
       const prepared=await api('/updates/prepare?channel='+prefs.channel+'&tag='+encodeURIComponent(update.tag),{});
       setSettings({...settings,prepared});
     } finally{clearInterval(timer);setProgress(null);}
   });
 }
 const staged=settings?.prepared;
 return <section className="panel">
   <h3>Atualizações do Studio</h3>
   <p>A consulta acessa o GitHub. Nenhum instalador será executado automaticamente.</p>
   {prefs && <>
     <label className="field">Canal
      <select disabled={!!busy} value={prefs.channel} onChange={e=>save({channel:e.target.value})}>
       <option value="stable">Estável</option><option value="experimental">Incluir experimentais</option>
      </select>
     </label>
     <label><input type="checkbox" disabled={!!busy} checked={prefs.automatic}
      onChange={e=>save({automatic:e.target.checked})}/> Consultar diariamente enquanto o Studio estiver aberto</label>
     <button disabled={!!busy} onClick={check}>Consultar versões</button>
   </>}
   <div role="status">{error || busy || (result && <p>Versão atual {result.current}. {update ?
    <a href={update.url} target="_blank" rel="noopener noreferrer">Ver {update.tag} no GitHub ({Math.ceil(update.size/1048576)} MiB)</a>
    :'Nenhum instalador mais recente encontrado.'}</p>)}</div>
   {update && <p style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{update.notes}</p>}
   {settings && !settings.trusted && <p>Download integrado bloqueado. Esta versão ainda não possui a chave pública oficial para verificar assinaturas.</p>}
   {update && settings?.trusted && <button disabled={!!busy} onClick={prepare}>Baixar e verificar {update.tag}</button>}
   {busy && progress?.total && <progress aria-label="Download do instalador" value={progress.received} max={progress.total}/>}
   {staged && settings?.trusted && <>
    <p>Pacote preparado {staged.tag} ({staged.channel}). Finalize as tarefas antes de prosseguir.</p>
    <button disabled={!!busy} onClick={()=>run('Conferindo e criando backup…',async()=>{
      setBackup(null);setBackup(await api('/updates/backup',{}));
    })}>Verificar novamente e criar backup</button>
    {backup && <div style={{overflowWrap:'anywhere'}}>
      <p>Backup do banco em {backup.backup}</p>
      <p>Após fechar o Studio, confira o SHA-256 e a assinatura do editor antes de executar {backup.installer}</p>
      <code>{backup.sha256}</code>
      <p>Copie esses caminhos antes de encerrar. A instalação é manual.</p>
      <button disabled={!!busy} onClick={()=>run('Encerrando…',()=>api('/shutdown',{}))}>Encerrar o Studio</button>
    </div>}
   </>}
 </section>;
}
