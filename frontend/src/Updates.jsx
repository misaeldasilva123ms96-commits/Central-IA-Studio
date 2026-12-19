import React,{useState} from 'react';
import {api} from './api';

export default function Updates(){
 const [channel,setChannel]=useState('stable');
 const [busy,setBusy]=useState(false);
 const [result,setResult]=useState(null);
 const [error,setError]=useState('');
 async function check(){
   setBusy(true); setError(''); setResult(null);
   try { setResult(await api('/updates/check?channel='+channel,{})); }
   catch(e){ setError(e.message); }
   finally { setBusy(false); }
 }
 const update=result?.update;
 return <section className="panel">
   <h3>Atualizações do Studio</h3>
   <p>A consulta acessa o GitHub. Nenhum arquivo será instalado automaticamente.</p>
   <label className="field">Canal
    <select disabled={busy} value={channel} onChange={e=>{setChannel(e.target.value);setResult(null);setError('');}}>
     <option value="stable">Estável</option><option value="experimental">Incluir experimentais</option>
    </select>
   </label>
   <button disabled={busy} onClick={check}>{busy?'Consultando…':'Consultar versões'}</button>
   <div role="status">{error || (result && <p>Versão atual {result.current}. {update ?
    <a href={update.url} target="_blank" rel="noopener noreferrer">Ver {update.tag} no GitHub ({Math.ceil(update.size/1048576)} MiB)</a>
    :'Nenhum instalador mais recente encontrado.'}</p>)}</div>
   {update && <p style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{update.notes}</p>}
 </section>;
}
