import React, {useEffect, useState} from 'react';
import {api, bytes} from './api';
import Dialog from './Dialog';

const labels = {chat:'Conversa', code:'Programação', tools:'Ferramentas', reasoning:'Raciocínio',
  documents:'Documentos', vision:'Visão', json:'JSON'};

export default function ModelCatalog({expanded,info, scan, notify, busy, setBusy}) {
  const [catalog,setCatalog] = useState(null);
  const [query,setQuery] = useState('');
  const [purpose,setPurpose] = useState('');
  const [selected,setSelected] = useState(null);
  const [refreshing,setRefreshing] = useState(false);
  const [error,setError] = useState('');
  useEffect(()=>{
    let active=true;
    api('/chat-model/catalog').then(data=>{if(active)setCatalog(data);})
      .catch(e=>{if(active)setError(e.message);});
    return ()=>{active=false;};
  },[]);
  async function refresh(){
    setRefreshing(true);
    try {
      const next=await api('/chat-model/catalog/refresh?confirmed=true',{});
      setCatalog(next);
      setError('');
    } catch(e){setError(e.message);}
    finally {setRefreshing(false);}
  }
  async function install(){
    const model=selected;
    setSelected(null);
    setBusy(true);
    try {
      const params=new URLSearchParams({model_id:model.id,sha256:model.sha256,confirmed:true});
      const result=await api('/chat-model/catalog/install?'+params,{});
      await scan();
      notify(result.reused?'Modelo verificado e localizado na biblioteca.':'Modelo verificado e salvo na biblioteca.');
    } catch(e){notify(e.message,true);}
    finally {setBusy(false);}
  }
  const models=(catalog?.models||[]).filter(m=>
    (!purpose||m.capabilities.includes(purpose)) &&
    [m.name,m.publisher,m.quantization,m.architecture].join(' ').toLocaleLowerCase()
      .includes(query.trim().toLocaleLowerCase()));
  const focusCatalog=React.useCallback(node=>{
    if(node&&expanded){node.open=true;node.scrollIntoView({block:'start'});}
  },[expanded]);
  return <details ref={focusCatalog}>
    <summary>Catálogo de modelos {catalog && '· revisão '+catalog.version}</summary>
    <p>O catálogo fica salvo neste computador. A consulta ao GitHub não envia o diagnóstico de hardware nem instala modelos.</p>
    <button disabled={busy||refreshing} onClick={refresh}>{refreshing?'Consultando…':'Consultar catálogo no GitHub'}</button>
    {error&&<p role="alert">{error}</p>}
    {catalog&&<>
      <label>Buscar modelo, fabricante ou quantização
        <input type="search" value={query} onChange={e=>setQuery(e.target.value)}/>
      </label>
      <label>Finalidade
        <select value={purpose} onChange={e=>setPurpose(e.target.value)}>
          <option value="">Todas</option>
          {Object.entries(labels).map(([id,label])=><option key={id} value={id}>{label}</option>)}
        </select>
      </label>
      {!models.length&&<p>Nenhum modelo corresponde aos filtros.</p>}
      {models.map(m=><article key={m.id}>
        <h4>{m.name} · {m.quantization}</h4>
        <p>{m.publisher} · {m.architecture} · {bytes(m.size)} · {m.license}</p>
        <p>{m.capabilities.map(c=>labels[c]).join(' · ')}</p>
        <p>{info.free_mib<m.ram_mib || m.size>info.profile.max_gguf_mib*1048576
          ?'Pode faltar memória para executar agora.':'Dentro da estimativa de memória para o arquivo.'}
          {' '}Estimativa de RAM livre necessária · {m.ram_mib} MiB.</p>
        <p>Lançamento · {m.released} · Validação · {m.validated} · Motor mínimo · {m.min_engine}</p>
        <button disabled={busy||refreshing} onClick={()=>setSelected(m)}>Revisar download de {m.name}</button>
      </article>)}
    </>}
    {selected&&<Dialog title="Confirmar download" onClose={()=>setSelected(null)}>
      <p>{selected.name} · {selected.quantization} · {bytes(selected.size)}</p>
      <p>O Studio procura uma cópia local antes de baixar do Hugging Face. O modelo atual será mantido.</p>
      <p style={{overflowWrap:'anywhere'}}>Origem · {selected.repository} · {selected.filename}<br/>SHA-256 · {selected.sha256}</p>
      <button onClick={()=>setSelected(null)}>Cancelar</button>
      <button disabled={busy} onClick={install}>Aceitar licença {selected.license} e baixar</button>
    </Dialog>}
  </details>;
}
