import React, {useEffect, useState} from 'react';
import {api, bytes} from './api';
import {tiers} from './Selector';
import Dialog from './Dialog';

const states = {recommended:'Recomendado', compatible:'Compatível',
  experimental:'Experimental', not_recommended:'Não recomendado'};

const labels = {chat:'Conversa', code:'Programação', tools:'Ferramentas', reasoning:'Raciocínio',
  documents:'Documentos', vision:'Visão', json:'JSON'};

export default function ModelCatalog({folder,expanded,info, scan, notify, busy, setBusy}) {
  const [catalog,setCatalog] = useState(null);
  const [advice,setAdvice] = useState(null);
  const [preference,setPreference] = useState('balanced');
  const [query,setQuery] = useState('');
  const [tier,setTier] = useState('');
  const ceiling=tiers.find(([id])=>String(id)===tier)?.[2];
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
  useEffect(()=>{
    let active=true;
    if(!catalog)return;
    setAdvice(null);
    api('/chat-model/recommendations?purpose='+encodeURIComponent(purpose||'chat')+(ceiling?'&max_size_gib='+ceiling:''),{folder}).then(result=>{
      if(active && result.version===catalog.version)setAdvice(result);
    }).catch(e=>{if(active)setError(e.message);});
    return ()=>{active=false;};
  },[catalog,purpose,ceiling,folder,info.free_mib,info.probing]);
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
      const result=await api('/chat-model/catalog/install?'+params,{folder});
      await scan();
      notify(result.reused?'Modelo verificado e localizado na biblioteca.':'Modelo verificado e salvo na biblioteca.');
    } catch(e){notify(e.message,true);}
    finally {setBusy(false);}
  }
  const assessments=new Map(advice?.entries.map(item=>[item.id,item]));
  const models=(catalog?.models||[]).filter(m=>
    (!ceiling||m.size<=ceiling*1024**3) &&
    (!purpose||m.capabilities.includes(purpose)) &&
    [m.name,m.publisher,m.quantization,m.architecture].join(' ').toLocaleLowerCase()
      .includes(query.trim().toLocaleLowerCase()));
  const preferred=models.find(m=>m.id===advice?.choices[preference]);
  const groups=[['Modelos disponíveis','available'],['Experimentais · validação pendente','experimental'],['Não recomendados neste computador','not_recommended']];
  const focusCatalog=React.useCallback(node=>{
    if(node&&expanded){node.open=true;node.scrollIntoView({block:'start'});}
  },[expanded]);
  return <details ref={focusCatalog}>
    <summary>Catálogo de modelos {catalog && '· revisão '+catalog.version}</summary>
    <p>O catálogo fica salvo neste computador. A consulta ao GitHub não envia o diagnóstico de hardware nem instala modelos.</p>
    <button disabled={busy||refreshing} onClick={refresh}>{refreshing?'Consultando…':'Consultar catálogo no GitHub'}</button>
    {error&&<p role="alert">{error}</p>}
    {catalog&&<>
      <label>Preferência para {labels[purpose||'chat'].toLowerCase()}
        <select value={preference} onChange={e=>setPreference(e.target.value)}>
          <option value="memory">Menor consumo medido</option>
          <option value="speed">Velocidade</option>
          <option value="balanced">Equilíbrio</option>
          <option value="quality">Inteligência · respostas exatas</option>
        </select>
      </label>
      {advice && !query.trim() && <div role="status">{preferred?<p>
        Sugestão · <strong>{preferred.name}</strong> · {preferred.quantization}.
        {' '}CPU, {advice.threads} threads e contexto de {advice.context} tokens.
        {' '}Há memória e espaço para a estimativa atual. A comparação usa velocidade e respostas curtas em teste de referência.
        {' '}O resultado pode variar neste computador.
      </p>:<p>{advice.warning||'Sem recomendação segura com medições comparáveis neste perfil.'}</p>}</div>}
      <label>Categoria de hardware
        <select aria-label="Categoria de hardware" value={tier} onChange={e=>setTier(e.target.value)}>
          <option value="">Todas</option>
          {tiers.map(([id,label,size,range])=><option key={id} value={id}>{label} · até {id} GB · {range} · arquivos até {size} GiB</option>)}
        </select>
      </label>
      <p>O filtro limita o tamanho dos arquivos. As recomendações usam os recursos reais deste computador.</p>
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
      {groups.map(([title,group])=>{
        const items=models.filter(m=>{
          const state=assessments.get(m.id)?.compatibility;
          return (state==='not_recommended'?state:(!state||state==='experimental'?'experimental':'available'))===group;
        });
        if(!items.length)return null;
        return <section key={title} className="smart-results"><h3>{title}</h3>
        {items.map(m=><article key={m.id}>
        <strong>{states[assessments.get(m.id)?.compatibility]||'Avaliação indisponível'}</strong>
        <h4>{m.name} · {m.quantization}</h4>
        <p>{m.publisher} · {m.architecture} · {bytes(m.size)} · {m.license}</p>
        <p>Finalidades declaradas · {m.capabilities.map(c=>labels[c]).join(' · ')}</p>
        <p>Parâmetros · {m.name.match(/\b\d+(?:\.\d+)?B\b/i)?.[0]||'não informados'} · Central Engine CPU · referência de contexto 2.048</p>
        <p>RAM livre estimada · {assessments.get(m.id)?.required_mib ?? m.ram_mib} MiB.</p>
        {assessments.get(m.id)?.reasons.map(reason=><p key={reason}>{reason}</p>)}
        {m.benchmarks.map(b=><p key={b.suite+b.hardware+b.context}>
          Teste de referência · {b.hardware} · {b.context} tokens · {b.hits}/{b.samples} respostas exatas · {b.tokens_per_second} tokens/s · pico do motor {b.peak_mib} MiB
        </p>)}
        <p>Data da fonte · {m.released} · Última verificação · {m.validated} · Studio mínimo · {m.min_engine}</p>
        <details><summary>Fonte e integridade</summary>
          <p style={{overflowWrap:'anywhere'}}><a href={'https://huggingface.co/'+m.repository+'/tree/'+m.revision} target="_blank" rel="noopener noreferrer">{m.repository} · revisão {m.revision}</a><br/>{m.filename}<br/>SHA-256 · {m.sha256}</p>
        </details>
        <button disabled={busy||refreshing} onClick={()=>setSelected(m)}>Revisar download de {m.name}</button>
      </article>)}</section>;
      })}
    </>}
    {selected&&<Dialog title="Confirmar download" onClose={()=>setSelected(null)}>
      <p>{selected.name} · {selected.quantization} · {bytes(selected.size)}</p>
      <p>Destino · {folder?folder+' / CentralIAStudio':'Pasta do Studio'}</p>
      <p>O Studio procura uma cópia local antes de baixar do Hugging Face. O modelo atual será mantido.</p>
      {!selected.benchmarks.length&&<p className="warning">Candidato sem homologação no catálogo. A execução pode falhar mesmo com um arquivo íntegro.</p>}
      <p style={{overflowWrap:'anywhere'}}>Origem · https://huggingface.co/{selected.repository}/tree/{selected.revision}<br/>{selected.filename}<br/>SHA-256 · {selected.sha256}</p>
      {selected.repository==='LiquidAI/LFM2.5-1.2B-Instruct-GGUF'&&<p style={{overflowWrap:'anywhere'}}>Confira os termos de uso comercial antes de baixar. Licença · https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct/blob/main/LICENSE</p>}
      <button onClick={()=>setSelected(null)}>Cancelar</button>
      <button disabled={busy} onClick={install}>Aceitar licença {selected.license} e baixar</button>
    </Dialog>}
  </details>;
}
