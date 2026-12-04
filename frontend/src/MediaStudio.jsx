import React, {useEffect, useRef, useState} from 'react';
import {api, bytes} from './api';
import Dialog from './Dialog';
import FolderPicker from './FolderPicker';

const VIDEO='text-to-video', IMAGE='text-to-image';
const tabs=[[VIDEO,'Texto para vídeo'],[IMAGE,'Texto para imagem'],['image-to-video','Imagem para vídeo'],['gallery','Galeria']];
const finished=['completed','failed','cancelled'];
const labels={waiting:'Aguardando',preparing:'Preparando',loading:'Carregando modelo',generating:'Gerando',decoding:'Decodificando',exporting:'Exportando',completed:'Concluído',failed:'Falhou',cancelled:'Cancelado'};
const numeric=[['width','Largura'],['height','Altura'],['frames','Quadros'],['fps','FPS de exportação'],['steps','Steps'],['threads','Threads CPU'],['cfg_scale','CFG'],['seed','Seed (−1 para aleatória)']];
const confirmBody={confirmed:true};

export default function MediaStudio({notify,active,choice,onModels}){
 const [data,setData]=useState(null),[jobs,setJobs]=useState([]),[assets,setAssets]=useState([]);
 const [tab,setTab]=useState(VIDEO),[profile,setProfile]=useState('teste_rapido'),[options,setOptions]=useState({});
 const [prompt,setPrompt]=useState(''),[negative,setNegative]=useState(''),[fallback,setFallback]=useState(false),[unload,setUnload]=useState(false);
 const [dialog,setDialog]=useState(''),[picker,setPicker]=useState(''),[busy,setBusy]=useState(false),[tick,refresh]=useState(0);
 const [filter,setFilter]=useState(''),[favorites,setFavorites]=useState(false),[detail,setDetail]=useState(null),[view,setView]=useState(null);
 const [assisting,setAssisting]=useState(false),[operation,setOperation]=useState('expand'),[suggestion,setSuggestion]=useState('');
 const [backend,setBackend]=useState('auto'),[format,setFormat]=useState('mp4');
 const [modelIds,setModelIds]=useState({});
 const appliedChoice=useRef(null);
 useEffect(()=>{
   if(!choice||choice===appliedChoice.current)return;
   appliedChoice.current=choice;
   setModelIds(ids=>({...ids,[choice.task]:choice.id}));
   if(choice.task!==tab)select(choice.task);
 },[choice,tab]);
 useEffect(()=>{
   if(!active)return;
   let polling=true,timer;
   async function poll(){
     try{
       const [studio,queue,gallery]=await Promise.all([api('/media'),api('/media/jobs'),api('/media/gallery')]);
       if(polling){setData(studio);setJobs(queue);setAssets(gallery);}
     }catch(e){if(polling)notify(e.message,true);}
     if(polling)timer=setTimeout(poll,2400);
   }
   poll();return()=>{polling=false;clearTimeout(timer);};
 },[active,tick,notify]);
 async function act(fn){
   if(busy)return;
   setBusy(true);
   try{await fn();refresh(i=>i+1);}catch(e){notify(e.message,true);}finally{setBusy(false);}
 }
 if(!data)return <section className="page" role="status">Abrindo o Studio Multimídia…</section>;
 const compatible=data.models.filter(m=>m.capabilities.includes(tab));
 const model=compatible.find(m=>m.id===modelIds[tab])??compatible[0];
 const video=tab===VIDEO, preset=data.profiles[profile];
 const parameters={...(video?preset.parameters:{width:512,height:512,frames:1,steps:20,threads:4}),cfg_scale:video?6:7,seed:-1,...options,task:tab,prompt,negative_prompt:negative,backend,allow_cpu_fallback:fallback,output_format:format};
 const inst=model?.installation, progress=inst?.progress, installing=data.summary.installing.includes(model?.id);
 function select(mode){
   setSuggestion('');setTab(mode);setOptions({});setProfile('teste_rapido');setFormat(mode===IMAGE?'png':'mp4');
 }
 function setOption(k,v){setOptions(o=>({...o,[k]:v}));}
 function install(extra={}){return act(async()=>{await api('/media/install',{...confirmBody,model_id:model.id,accept_license:true,...extra});setDialog('');});}
 function useAsset(asset){
   const p=asset.metadata.parameters;select(p.task);if(asset.metadata.model_id)setModelIds(ids=>({...ids,[p.task]:asset.metadata.model_id}));setOptions(p);setPrompt(p.prompt);setNegative(p.negative_prompt||'');setBackend(p.backend);setFormat(p.output_format);setView(null);
 }
 return <section className="page media-studio">
 {!data.config.welcome_completed&&<details className="panel"><summary>Primeiros passos no Studio</summary><p>{data.hardware.cpu} · {bytes(data.hardware.ram_total)} de RAM · {bytes(data.hardware.disk_free)} livres no disco dos modelos.</p><p>Escolha o modelo na biblioteca e, para vídeo, comece pelo perfil Teste rápido. Em computadores com pouca memória, o encoder e o VAE podem usar a CPU. A geração experimental pode demorar.</p><div className="actions"><button onClick={()=>setPicker('models_directory')}>Escolher pasta dos modelos</button><button onClick={()=>act(()=>api('/media/settings',{...confirmBody,config:{...data.config,welcome_completed:true}},'PUT'))}>Concluir introdução</button></div></details>}
 <div className="actions media-tabs">{tabs.map(([key,name])=><button key={key} aria-pressed={tab===key} onClick={()=>select(key)}>{name}</button>)}<button className="model-switch" onClick={onModels}>Escolher modelo na biblioteca</button></div>
 {tab==='image-to-video'&&<p>O Wan 2.1 instalado gera vídeo a partir de texto. A animação de imagens aguarda validação com um modelo condicionado por imagem.</p>}
 {model&&<>
 <section className="panel"><h2>{model.name}</h2><p>{model.description}</p><small>{bytes(model.total_bytes)} · {model.quantization} · {model.installed?'Instalado':'Disponível para instalação'}</small>
 <div className="actions">{installing?<button onClick={()=>act(()=>api('/media/installations/'+model.id+'/cancel',confirmBody))}>Pausar instalação</button>:<>
 {!model.installed&&<button className="primary" onClick={()=>setDialog('install')}>{inst?.status==='paused'?'Continuar instalação':video?'Instalar gerador de vídeos':'Instalar gerador de imagens'}</button>}
 <button onClick={()=>setPicker('import')}>Importar pasta</button>
 {model.installed&&<><button onClick={()=>install({verify_only:true})}>Verificar arquivos</button><button onClick={()=>setDialog('remove')}>Desinstalar</button></>}</>}
 <button onClick={()=>setDialog('setup')}>Armazenamento e diagnóstico</button></div>
 {installing&&<p role="status">{inst?.component} {progress&&<><progress value={progress.overall_received} max={progress.overall_total}/> {bytes(progress.overall_received)} de {bytes(progress.overall_total)} · {((progress.bytes_per_second||0)/1e6).toFixed(1)} MB/s</>}</p>}
 {inst?.error&&<p role="alert">{inst.error}</p>}</section>
 <section className="panel"><label className="field">Descreva {video?'o vídeo':'a imagem'}<textarea value={prompt} onChange={e=>setPrompt(e.target.value)} rows={3}/></label>
 <div className="parameter-grid">{video&&<label className="field">Perfil de geração<select value={profile} onChange={e=>{setProfile(e.target.value);setOptions({});}}>{Object.entries(data.profiles).map(([k,v])=><option key={k} value={k}>{v.name}</option>)}</select></label>}
 <label className="field">Formato<select value={format} onChange={e=>setFormat(e.target.value)}>{(video?['mp4','gif','webm','frames']:['png','jpg']).map(x=><option key={x}>{x}</option>)}</select></label></div>
 {video&&<p>{parameters.width} × {parameters.height} · {parameters.frames} quadros · {(parameters.frames/parameters.fps).toLocaleString('pt-BR',{maximumFractionDigits:2})} s de reprodução. Para alterar a duração, ajuste Quadros e FPS nos ajustes avançados.</p>}
 <details><summary>Aprimorar descrição com o modelo de conversa</summary><select aria-label="Tipo de sugestão" value={operation} onChange={e=>setOperation(e.target.value)}>{[['expand','Expandir descrição'],['translate','Traduzir para inglês'],['camera','Sugerir movimento de câmera'],['negative','Sugerir prompt negativo']].map(([k,v])=><option key={k} value={k}>{v}</option>)}</select><button disabled={assisting||!prompt.trim()} onClick={async()=>{setAssisting(true);try{setSuggestion((await api('/media/enhance',{operation,prompt})).result);}catch(e){notify(e.message,true);}finally{setAssisting(false);}}}>Solicitar sugestão local</button>{suggestion&&<p>{suggestion} <button onClick={()=>{(operation==='negative'?setNegative:setPrompt)(suggestion);setSuggestion('');}}>Usar sugestão</button></p>}</details>
 <details><summary>Ajustes avançados</summary><div className="parameter-grid">{numeric.filter(([k])=>video||!['fps','frames'].includes(k)).map(([k,name])=><label className="field" key={k}>{name}<input type="number" value={parameters[k]??''} onChange={e=>setOption(k,e.target.value===''?'':Number(e.target.value))}/></label>)}
 <label className="field">Backend<select value={backend} onChange={e=>setBackend(e.target.value)}><option value="auto">Automático</option><option value="cpu">CPU</option>{Array.from(new Set(data.hardware.devices.map(d=>d.backend))).map(b=><option key={b}>{b}</option>)}</select></label>
 {video&&<label className="field">Flow shift<input type="number" min="0" step="0.1" value={parameters.flow_shift??3} onChange={e=>setOption('flow_shift',Number(e.target.value))}/></label>}
 {['offload_to_cpu','text_encoder_cpu','vae_cpu','vae_tiling'].map((k,i)=><label key={k}><input type="checkbox" checked={parameters[k]??true} onChange={e=>setOption(k,e.target.checked)}/>{['Transferir parâmetros para CPU','Encoder textual na CPU','Decodificar VAE na CPU','VAE em blocos'][i]}</label>)}
 <label className="field">Limite de VRAM (GiB)<input type="number" min="0.1" step="0.1" disabled={backend==='cpu'} value={parameters.max_vram_gib??''} onChange={e=>setOption('max_vram_gib',e.target.value?Number(e.target.value):null)}/></label>
 <label className="field">Flash attention<select value={parameters.flash_attention??'auto'} onChange={e=>setOption('flash_attention',e.target.value)}><option value="auto">Automática pelo motor</option><option value="off">Desativada</option></select></label>
 <label className="field">Prompt negativo<textarea value={negative} onChange={e=>setNegative(e.target.value)}/></label></div>
 <label><input type="checkbox" checked={unload} onChange={e=>setUnload(e.target.checked)}/> Descarregar modelo de conversa antes de gerar</label></details>
 <label><input type="checkbox" checked={fallback} onChange={e=>setFallback(e.target.checked)}/> Usar CPU se nenhuma GPU estiver disponível</label>
 <div className="actions"><button className="primary" disabled={busy||!model.installed||!prompt.trim()} onClick={()=>setDialog('generate')}>{video?'Gerar vídeo':'Gerar imagem'}</button></div></section>
 </>}
 {tab==='gallery'&&<section><div className="actions"><input aria-label="Pesquisar na galeria" placeholder="Pesquisar na galeria" value={filter} onChange={e=>setFilter(e.target.value)}/><label><input type="checkbox" checked={favorites} onChange={e=>setFavorites(e.target.checked)}/> Favoritos</label></div>
 <div className="media-gallery">{assets.filter(a=>(!favorites||a.favorite)&&a.title.toLocaleLowerCase().includes(filter.toLocaleLowerCase())).map(a=><button key={a.id} onClick={()=>setView(a)}><img loading="lazy" alt="" src={'/api/media/assets/'+a.id+'/thumbnail'}/>{a.title}</button>)}</div>{!assets.length&&<p>Nenhum resultado na galeria.</p>}</section>}
 {jobs.length>0&&<section className="panel"><h3>Fila e histórico</h3>{data.summary.memory&&<p>RAM em uso pelo motor · {bytes(data.summary.memory.rss)} · VRAM dedicada do processo · {bytes(data.summary.memory.vram_bytes)}</p>}{jobs.map(j=><div key={j.id} className="media-job"><span>{j.parameters.prompt} · {j.phase||labels[j.status]||j.status}</span>
 {j.progress?.total_steps>0&&<progress value={j.progress.completed_steps} max={j.progress.total_steps}/>}
 {j.error&&<p role="alert">{j.error}</p>}<div className="actions"><button onClick={()=>act(async()=>setDetail(await api('/media/jobs/'+j.id)))}>Detalhes</button>
 {!finished.includes(j.status)&&<button onClick={()=>act(()=>api('/media/jobs/'+j.id+'/cancel',confirmBody))}>Cancelar tarefa</button>}{assets.filter(a=>a.job===j.id).map(a=><button key={a.id} onClick={()=>setView(a)}>Visualizar resultado</button>)}</div></div>)}</section>}
 {dialog==='install'&&model&&<Dialog className="media-dialog" title="Autorizar instalação" onClose={()=>setDialog('')}><p>{model.name} · {bytes(model.total_bytes)} de modelos, além dos componentes de execução que estiverem ausentes.</p>{model.components.map(c=><p key={c.role}><a href={c.url} target="_blank" rel="noreferrer">{c.filename}</a><br/><small>{c.license}</small></p>)}<button className="primary" disabled={busy} onClick={()=>install()}>Aceitar licenças e instalar</button></Dialog>}
 {dialog==='remove'&&<Dialog className="media-dialog" title="Desinstalar modelo" onClose={()=>setDialog('')}><p>Excluir os componentes baixados pelo Studio e remover o registro deste modelo? Arquivos importados ficam no disco.</p><button disabled={busy} onClick={()=>act(async()=>{await api('/media/models/'+model.id,confirmBody,'DELETE');setDialog('');})}>Desinstalar modelo</button></Dialog>}
 {dialog==='generate'&&<Dialog className="media-dialog" title="Iniciar geração experimental" onClose={()=>setDialog('')}><p>{model.name} · {parameters.width} × {parameters.height} · {parameters.steps} steps. O tempo depende do computador. A RX 550 ainda aguarda validação física.</p>{backend==='auto'&&!data.hardware.devices.length&&<label><input type="checkbox" checked={fallback} onChange={e=>setFallback(e.target.checked)}/> Autorizar geração na CPU deste computador</label>}<button className="primary" disabled={busy||(backend==='auto'&&!data.hardware.devices.length&&!fallback)} onClick={()=>act(async()=>{await api('/media/jobs',{...confirmBody,model_id:model.id,parameters,experimental:true,unload_text:unload});setDialog('');})}>Iniciar geração</button></Dialog>}
 {dialog==='setup'&&<Dialog className="media-dialog" title="Armazenamento multimídia" onClose={()=>setDialog('')}>{[['models_directory','Modelos'],['outputs_directory','Resultados']].map(([k,label])=><p key={k}>{label} · {data.config[k]} <button onClick={()=>{setDialog('');setPicker(k);}}>Escolher pasta de {label.toLowerCase()}</button></p>)}<p>{data.hardware.cpu} · RAM disponível · {bytes(data.hardware.ram_available)}</p>
 {data.hardware.gpus.map((gpu,i)=><p key={i}>{gpu.name} · VRAM dedicada · {bytes(gpu.dedicated_bytes)}</p>)}
 <p>Dispositivos do motor · {data.hardware.devices.map(d=>d.description).join(', ')||'CPU'}</p>
 <button disabled={busy} onClick={()=>act(()=>api('/media/diagnostic',confirmBody))}>Detectar hardware novamente</button>
 {video&&model?.installed&&<button disabled={busy} onClick={()=>act(async()=>{await api('/media/jobs',{...confirmBody,experimental:true,purpose:'diagnostic',model_id:model.id,unload_text:unload,parameters:{...data.profiles.teste_rapido.parameters,backend,allow_cpu_fallback:fallback,output_format:'mp4',prompt:'Um barco pequeno em um lago ensolarado'}});setDialog('');})}>Executar teste rápido de vídeo</button>}
 <p><a href="/api/media/benchmarks?format=csv" download>Salvar benchmarks CSV</a> · <a href="/api/media/benchmarks?format=json" download="multimidia.json">Salvar JSON</a></p></Dialog>}
 {picker&&<FolderPicker onClose={()=>setPicker('')} onSelect={folder=>{const k=picker;setPicker('');if(k==='import')install({directory:folder});else act(()=>api('/media/settings',{...confirmBody,config:{...data.config,[k]:folder}},'PUT'));}}/>}
 {detail&&<Dialog className="media-dialog" title="Detalhes da tarefa" onClose={()=>setDetail(null)}><p>{detail.phase||labels[detail.status]} · {detail.backend}</p><pre>{detail.logs.map(l=>l.text).join('\n')||'Sem registros do motor.'}</pre>{detail.parameters.task===VIDEO&&['completed','failed'].includes(detail.status)&&<div className="actions">{['mp4','gif','frames'].map(fmt=><button key={fmt} onClick={()=>act(async()=>{await api('/media/jobs/'+(detail.runtime.source_job||detail.id)+'/export',{...confirmBody,format:fmt});setDetail(null);})}>Exportar {fmt.toUpperCase()}</button>)}</div>}</Dialog>}
 {view&&<Dialog className="media-dialog" title={view.title} onClose={()=>setView(null)}>{view.kind==='video'&&!view.path?.endsWith('.gif')?<video controls src={'/api/media/assets/'+view.id+'/file'}/>:<img alt={view.title} src={'/api/media/assets/'+view.id+(view.kind==='frames'?'/thumbnail':'/file')}/>}
 <div className="actions"><a href={'/api/media/assets/'+view.id+'/file?download=true'} download>Salvar arquivo</a><button onClick={()=>{const title=window.prompt('Nome do resultado',view.title)?.trim();if(title)act(async()=>setView(await api('/media/assets/'+view.id,{title},'PATCH')));}}>Renomear</button><button onClick={()=>{if(window.confirm('Excluir este resultado da galeria?'))act(async()=>{await api('/media/assets/'+view.id,confirmBody,'DELETE');setView(null);});}}>Excluir</button>{view.kind==='video'&&<button onClick={()=>act(async()=>{await api('/media/jobs/'+view.metadata.source_job+'/export',{...confirmBody,format:view.path.endsWith('.gif')?'mp4':'gif'});setView(null);})}>Exportar {view.path.endsWith('.gif')?'MP4':'GIF'}</button>}<button onClick={()=>useAsset(view)}>Reutilizar parâmetros</button><button onClick={()=>act(async()=>setView(await api('/media/assets/'+view.id,{favorite:!view.favorite},'PATCH')))}>{view.favorite?'Remover dos favoritos':'Favoritar'}</button><button onClick={()=>act(()=>api('/media/open-folder',{...confirmBody,kind:'asset',asset_id:view.id}))}>Abrir pasta</button></div></Dialog>}
 </section>;
}
