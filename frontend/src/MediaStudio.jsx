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
const videoExamples=[
 ['Dinossauro no palco','Um dinossauro canta em um palco iluminado, luzes coloridas suaves, câmera fixa, estilo animação.'],
 ['Barco ao pôr do sol','Um pequeno barco cruza um lago calmo ao pôr do sol, câmera acompanha de lado, reflexos dourados na água.'],
 ['Chuva na cidade','Uma rua à noite sob chuva leve, reflexos de neon no asfalto, câmera avança lentamente.'],
];

export default function MediaStudio({notify,active,choice,onModels}){
 const [data,setData]=useState(null),[jobs,setJobs]=useState([]),[assets,setAssets]=useState([]);
 const [tab,setTab]=useState(VIDEO),[profile,setProfile]=useState('automatico'),[options,setOptions]=useState({});
 const [prompt,setPrompt]=useState(''),[negative,setNegative]=useState(''),[fallback,setFallback]=useState(false),[unload,setUnload]=useState(false);
 const [dialog,setDialog]=useState(''),[picker,setPicker]=useState(''),[busy,setBusy]=useState(false),[tick,refresh]=useState(0);
 const [filter,setFilter]=useState(''),[favorites,setFavorites]=useState(false),[detail,setDetail]=useState(null),[view,setView]=useState(null);
 const [assisting,setAssisting]=useState(false),[operation,setOperation]=useState('expand'),[suggestion,setSuggestion]=useState('');
 const [backend,setBackend]=useState('auto'),[format,setFormat]=useState('mp4');
 const [duration,setDuration]=useState(null);
 const generationForm=useRef(null), promptField=useRef(null);
 const [modelIds,setModelIds]=useState({});
 const [bindings,setBindings]=useState({});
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
 const video=tab===VIDEO, profiles=tab===IMAGE?data.image_profiles:data.profiles;
 const plan=data.memory_plan;
 const automatic=video?(data.recommendation?.video||plan?.preset||'amostra'):(data.recommendation?.image||'economico');
 const preset=profiles[profile==='automatico'?automatic:profile]??profiles.equilibrado;
 const parameters={...preset.parameters,...(profile==='automatico'&&data.recommendation?{threads:Math.min(preset.parameters.threads,data.recommendation.threads)}:{}),seed:-1,...options,task:tab,prompt,negative_prompt:negative,backend,allow_cpu_fallback:fallback,output_format:format};
 const singlePass=video&&parameters.cfg_scale===1;
 if(singlePass)parameters.negative_prompt='';
 const durationValue=Number(duration);
 const validDuration=duration===null||(durationValue>0&&durationValue<=4097/parameters.fps);
 if(video&&duration!==null&&validDuration){
   parameters.frames=Math.max(1,Math.min(4097,1+4*Math.round((durationValue*parameters.fps-1)/4)));
 }
 const estimate=3840+(model?.family==='wan22'?5120:0)+Math.ceil(128*parameters.width*parameters.height/192**2*Math.ceil(parameters.frames/4));
 const needsCpuPermission=backend==='auto'&&data.config.backend==='auto'&&!data.hardware.devices.length;
 const playback=(parameters.frames/parameters.fps).toLocaleString('pt-BR',{maximumFractionDigits:2});
 const backendPicker=<label className="field">{video?'Processamento':'Backend'}<select value={backend} onChange={e=>setBackend(e.target.value)}><option value="auto">Automático</option><option value="cpu">CPU</option>{Array.from(new Set(data.hardware.devices.map(d=>d.backend))).map(b=><option key={b} value={b}>{b==='vulkan'?'GPU (Vulkan)':'GPU (CUDA)'}</option>)}</select></label>;
 const recentVideos=assets.filter(asset=>asset.kind==='video').slice(0,4);
 const inst=model?.installation, progress=inst?.progress, installing=data.summary.installing.includes(model?.id);
 function select(mode){
   setSuggestion('');setDuration(null);setTab(mode);setOptions({});setProfile('automatico');setFormat(mode===IMAGE?'png':'mp4');
 }
 function setOption(k,v){if(k==='frames')setDuration(null);setOptions(o=>({...o,[k]:v}));}
 function install(extra={}){return act(async()=>{await api('/media/install',{...confirmBody,model_id:model.id,accept_license:true,...extra});setDialog('');});}
 function loadParameters(p,modelId){
   select(p.task);
   if(modelId)setModelIds(ids=>({...ids,[p.task]:modelId}));
   setOptions(p);setPrompt(p.prompt);setNegative(p.negative_prompt||'');
   setBackend(p.backend);setFormat(p.output_format);setFallback(p.allow_cpu_fallback??false);
 }
 function useAsset(asset){
   loadParameters(asset.metadata.parameters,asset.metadata.model_id);setView(null);
 }
 function retryVideo(job){
   loadParameters(job.parameters,job.model_id);
   setOptions({});setProfile('leve');setBackend('cpu');setDetail(null);
   requestAnimationFrame(()=>generationForm.current?.scrollIntoView({block:'start'}));
 }
 const tooLarge=video&&estimate>data.hardware.ram_total/1048576;
 const selection=model&&(bindings[model.id]||model.suggested);
 const setSelection=next=>setBindings({...bindings,[model.id]:next});
 const label=video?'Modelo de vídeo':'Modelo de imagem';
 const selector=model&&compatible.length>1&&<div className="media-selector">
   <label>{label}<select aria-label={label} value={model.id} disabled={busy} onChange={e=>setModelIds({...modelIds,[tab]:e.target.value})}>
     {compatible.map(m=><option key={m.id} value={m.id}>{m.name} · {m.installed?'Instalado':m.local_candidate?'Verificar arquivos':'Instalar'}</option>)}
   </select></label>
   {model.local&&<small>Arquivo local · {model.architecture} · confira a origem antes de usar. O hash local detecta alterações posteriores.</small>}
   {model.family==='native'&&<>
     <small>Experimental · {model.capabilities.length>1?'Tipo incerto. ':''}A compatibilidade será confirmada pelo motor ao gerar. Use apenas arquivos de origem confiável.</small>
     <details><summary>Componentes do modelo · {Object.keys(selection).length} arquivo(s)</summary>
       <label>Arquivo principal<select disabled={installing||model.installed} value={selection.model?'model':'diffusion-model'}
         onChange={e=>{const next={...selection};delete next.model;delete next['diffusion-model'];next[e.target.value]=model.local_path;setSelection(next);}}>
         <option value="model">Modelo completo</option><option value="diffusion-model">Difusão separada</option>
       </select></label>
       {data.component_roles.map(role=><label key={role}>{role}<select disabled={installing||model.installed} value={selection[role]||''} onChange={e=>{
         const next={...selection};if(e.target.value)next[role]=e.target.value;else delete next[role];setSelection(next);
       }}><option value="">Sem arquivo separado</option>{data.weight_files.filter(f=>f!==model.local_path).map(f=><option key={f} value={f}>{f.slice(data.config.models_directory.length+1)}</option>)}</select></label>)}
       {model.installed&&<small>Para trocar componentes, desinstale o vínculo. Os arquivos locais serão preservados.</small>}
     </details>
   </>}
   {model.family==='wan22'&&<small>Experimental · texto para vídeo · requer VAE 2.2 e UMT5. Mais pesado que o Wan 2.1.</small>}
   {tooLarge&&<p role="alert">A estimativa de {estimate} MiB supera a RAM total deste computador. Escolha um modelo ou perfil menor.</p>}
   {!model.installed&&!installing&&model.local_candidate&&<button onClick={()=>install(model.family==='native'?{selection}:{directory:data.config.models_directory})}>Verificar e usar arquivos locais</button>}
 </div>;
 return <section className="page media-studio">
 <div className="actions media-tabs">{tabs.map(([key,name])=><button key={key} aria-pressed={tab===key} onClick={()=>{if(key==='gallery')setTab(key);else if(key!==tab)select(key);}}>{name}</button>)}</div>
 {tab==='image-to-video'&&<p>O Wan 2.1 instalado gera vídeo a partir de texto. A animação de imagens aguarda validação com um modelo condicionado por imagem.</p>}
 {model&&<>
 <section className="panel media-generator" ref={generationForm}>
 <div className="media-model-row"><div><h2>{video?'Criar vídeo':'Criar imagem'}</h2>{selector}<p className="muted">{!selector&&model.name+' · '}{model.installed?'Instalado':bytes(model.total_bytes)+' para instalar'}</p></div>
 <div className="actions">{installing?<button onClick={()=>act(()=>api('/media/installations/'+model.id+'/cancel',confirmBody))}>Pausar instalação</button>:<>
 {!model.local&&!model.installed&&<button className="primary" onClick={()=>setDialog('install')}>{inst?.status==='paused'?'Continuar instalação':video?'Instalar gerador de vídeos':'Instalar gerador de imagens'}</button>}
 <button onClick={()=>setDialog('setup')}>Gerenciar modelo</button>
 </>}</div></div>
 {installing&&<p role="status">{inst?.component} {progress&&<><progress value={progress.overall_received} max={progress.overall_total}/> {bytes(progress.overall_received)} de {bytes(progress.overall_total)} · {((progress.bytes_per_second||0)/1e6).toFixed(1)} MB/s</>}</p>}
 {inst?.error&&<p role="alert">{inst.error}</p>}
 <div className={video?'media-composer':undefined}>
 <label className="field media-prompt">Descreva {video?'o vídeo':'a imagem'}<textarea ref={promptField} value={prompt} onChange={e=>setPrompt(e.target.value)} rows={video?4:3} placeholder={video?'Descreva a cena, a ação e o movimento da câmera.':undefined}/></label>
 {video&&plan&&<p className={estimate>plan.available_mib?'warning':''}>Estimativa de RAM livre para vídeo · {estimate} MiB necessários · {plan.available_mib} MiB disponíveis. {estimate>plan.available_mib?'Abaixo da estimativa. A geração pode ficar lenta ou falhar. ':''}O modo automático pode pausar o chat gerenciado e retomar o perfil após a geração.</p>}
 <div className="parameter-grid"><label className="field">Perfil de geração<select value={profile} onChange={e=>{setProfile(e.target.value);setOptions({});setDuration(null);}}><option value="automatico">Automático · {plan?.tier||8} GB · {profiles[automatic]?.name}</option>{Object.entries(profiles).map(([k,v])=><option key={k} value={k}>{v.name}</option>)}</select></label>
 {video&&<label className="field">Duração desejada (s)<input type="number" min="0.1" step="0.1" value={duration??(parameters.frames/parameters.fps).toFixed(2)} onChange={e=>setDuration(e.target.value)} aria-invalid={!validDuration}/></label>}
 {video&&backendPicker}
 <label className="field">Formato<select value={format} onChange={e=>setFormat(e.target.value)}>{(video?['mp4','gif','webm','frames']:['png','jpg']).map(x=><option key={x}>{x}</option>)}</select></label></div>
 {video&&<p className="media-generation-summary">{parameters.width} × {parameters.height} · {parameters.frames} quadros · {playback} s de reprodução</p>}
 <p className="media-generation-summary">{!video&&parameters.width+' × '+parameters.height+' · '}{parameters.steps} etapas · CFG {parameters.cfg_scale} · {parameters.sampler??'euler'} · Seed {parameters.seed===-1?'aleatória':parameters.seed}</p>
 {parameters.steps<=2&&<p className="warning">Diagnóstico rápido para testar o motor. Com tão poucas etapas, a cena pode ficar irreconhecível. Para avaliar a descrição, experimente o perfil Equilibrado.</p>}
 {video&&profile==='qualidade'&&<p className="warning">O perfil Qualidade exige mais memória e tempo. Não há validação em computadores com 8 GB.</p>}
 {singlePass&&<p className="media-generation-summary">CFG 1 economiza memória e desativa o prompt negativo. A cena pode seguir menos fielmente a descrição.</p>}
 {video&&!validDuration&&<p role="alert">Informe uma duração válida para o FPS selecionado.</p>}
 {video&&duration!==null&&validDuration&&parameters.frames>preset.parameters.frames&&<p className="warning">Mais quadros aumentam o tempo de geração e o uso de memória.</p>}
 <div className="actions media-generate-actions"><button className="primary" disabled={busy||tooLarge||!model.installed||!prompt.trim()||(video&&!validDuration)} onClick={()=>setDialog('generate')}>{video?'Gerar vídeo':'Gerar imagem'}</button>
 {backend==='auto'&&<label className="media-check"><input type="checkbox" checked={fallback} onChange={e=>setFallback(e.target.checked)}/> Permitir CPU sem GPU disponível</label>}</div>
 </div>
 {video&&<div className="media-examples" role="group" aria-label="Exemplos de descrição">
 {videoExamples.map(([title,description])=><button key={title} onClick={()=>{setPrompt(description);promptField.current?.focus();}}>{title}</button>)}</div>}
 <details><summary>Aprimorar descrição com o modelo de conversa</summary><select aria-label="Tipo de sugestão" value={operation} onChange={e=>setOperation(e.target.value)}>{[['expand','Expandir descrição'],['translate','Traduzir para inglês'],['camera','Sugerir movimento de câmera'],['negative','Sugerir prompt negativo']].map(([k,v])=><option key={k} value={k}>{v}</option>)}</select><button disabled={assisting||!prompt.trim()} onClick={async()=>{setAssisting(true);try{setSuggestion((await api('/media/enhance',{operation,prompt})).result);}catch(e){notify(e.message,true);}finally{setAssisting(false);}}}>Solicitar sugestão local</button>{suggestion&&<p>{suggestion} <button onClick={()=>{(operation==='negative'?setNegative:setPrompt)(suggestion);setSuggestion('');}}>Usar sugestão</button></p>}</details>
 <details><summary>Ajustes avançados</summary><div className="parameter-grid">{numeric.filter(([k])=>video||!['fps','frames'].includes(k)).map(([k,name])=><label className="field" key={k}>{name}<input type="number" value={parameters[k]??''} onChange={e=>setOption(k,e.target.value===''?'':Number(e.target.value))}/></label>)}
 {!video&&backendPicker}
 {video&&<label className="field">Flow shift<input type="number" min="0" step="0.1" value={parameters.flow_shift??3} onChange={e=>setOption('flow_shift',Number(e.target.value))}/></label>}
 {['offload_to_cpu','text_encoder_cpu','vae_cpu','vae_tiling'].map((k,i)=><label className="media-check" key={k}><input type="checkbox" checked={parameters[k]??true} onChange={e=>setOption(k,e.target.checked)}/>{['Transferir parâmetros para CPU','Encoder textual na CPU','Decodificar VAE na CPU','VAE em blocos'][i]}</label>)}
 <label className="field">Limite de VRAM (GiB)<input type="number" min="0.1" step="0.1" disabled={backend==='cpu'} value={parameters.max_vram_gib??''} onChange={e=>setOption('max_vram_gib',e.target.value?Number(e.target.value):null)}/></label>
 <label className="field">Flash attention<select value={parameters.flash_attention??'auto'} onChange={e=>setOption('flash_attention',e.target.value)}><option value="auto">Automática pelo motor</option><option value="off">Desativada</option></select></label>
 <label className="field">Prompt negativo<textarea disabled={singlePass} value={negative} onChange={e=>setNegative(e.target.value)}/></label></div>
 <label className="media-check"><input type="checkbox" checked={unload} onChange={e=>setUnload(e.target.checked)}/> Descarregar modelo de conversa antes de gerar</label></details>
 </section>
 </>}
 {video&&recentVideos.length>0&&<section className="panel media-recent">
 <div className="media-model-row"><h3>Vídeos recentes</h3><button onClick={()=>{setTab('gallery');setFilter('');setFavorites(false);}}>Abrir galeria</button></div>
 <div className="media-gallery">{recentVideos.map(asset=><button key={asset.id} onClick={()=>setView(asset)}><img loading="lazy" alt="" src={'/api/media/assets/'+asset.id+'/thumbnail'}/>{asset.title}</button>)}</div>
 </section>}
 {tab==='gallery'&&<section><div className="actions"><input aria-label="Pesquisar na galeria" placeholder="Pesquisar na galeria" value={filter} onChange={e=>setFilter(e.target.value)}/><label><input type="checkbox" checked={favorites} onChange={e=>setFavorites(e.target.checked)}/> Favoritos</label></div>
 <div className="media-gallery">{assets.filter(a=>(!favorites||a.favorite)&&a.title.toLocaleLowerCase().includes(filter.toLocaleLowerCase())).map(a=><button key={a.id} onClick={()=>setView(a)}><img loading="lazy" alt="" src={'/api/media/assets/'+a.id+'/thumbnail'}/>{a.title}</button>)}</div>{!assets.length&&<p>Nenhum resultado na galeria.</p>}</section>}
 {!data.config.welcome_completed&&<details className="panel"><summary>Primeiros passos no Studio</summary><p>{data.hardware.cpu} · {bytes(data.hardware.ram_total)} de RAM · {bytes(data.hardware.disk_free)} livres no disco dos modelos.</p><p>Escolha o modelo na biblioteca e, para vídeo, comece pelo perfil Teste rápido. Em computadores com pouca memória, o encoder e o VAE podem usar a CPU. A geração experimental pode demorar.</p><div className="actions"><button onClick={()=>setPicker('models_directory')}>Escolher pasta dos modelos</button><button onClick={()=>act(()=>api('/media/settings',{...confirmBody,config:{...data.config,welcome_completed:true}},'PUT'))}>Concluir introdução</button></div></details>}
 {jobs.length>0&&<section className="panel"><h3>Fila e histórico</h3>{data.summary.memory&&<p>RAM em uso pelo motor · {bytes(data.summary.memory.rss)} · VRAM dedicada do processo · {bytes(data.summary.memory.vram_bytes)}</p>}{jobs.map(j=><div key={j.id} className="media-job"><span>{j.parameters.prompt} · {j.phase||labels[j.status]||j.status}</span>
 {j.progress?.total_steps>0&&<progress value={j.progress.completed_steps} max={j.progress.total_steps}/>}
 {j.error&&<p role="alert">{j.error}</p>}<div className="actions"><button onClick={()=>act(async()=>setDetail(await api('/media/jobs/'+j.id)))}>Detalhes</button>
  {finished.includes(j.status)&&<button disabled={busy} onClick={()=>{
   if(window.confirm('Excluir esta geração do histórico e da galeria? Os arquivos da pasta de resultados serão preservados.'))
     act(()=>api('/media/jobs/'+j.id,confirmBody,'DELETE'));
 }}>Excluir geração</button>}
 {!finished.includes(j.status)&&<button onClick={()=>act(()=>api('/media/jobs/'+j.id+'/cancel',confirmBody))}>Cancelar tarefa</button>}{assets.filter(a=>a.job===j.id).map(a=><button key={a.id} onClick={()=>setView(a)}>Visualizar resultado</button>)}</div></div>)}</section>}
 {dialog==='install'&&model&&<Dialog className="media-dialog" title="Autorizar instalação" onClose={()=>setDialog('')}><p>{model.name} · {bytes(model.total_bytes)} de modelos, além dos componentes de execução que estiverem ausentes.</p>{model.components.map(c=><p key={c.role}><a href={c.url} target="_blank" rel="noreferrer">{c.filename}</a><br/><small>{c.license}</small></p>)}<button className="primary" disabled={busy} onClick={()=>install()}>Aceitar licenças e instalar</button></Dialog>}
 {dialog==='remove'&&<Dialog className="media-dialog" title="Desinstalar modelo" onClose={()=>setDialog('')}><p>Excluir os componentes baixados pelo Studio e remover o registro deste modelo? Arquivos importados ficam no disco.</p><button disabled={busy} onClick={()=>act(async()=>{await api('/media/models/'+model.id,confirmBody,'DELETE');setDialog('');})}>Desinstalar modelo</button></Dialog>}
 {dialog==='generate'&&<Dialog className="media-dialog" title="Iniciar geração experimental" onClose={()=>setDialog('')}>{selector}{!model.installed&&<p>Instale ou importe o modelo antes de gerar.</p>}<p>{model.name} · {parameters.width} × {parameters.height}{video&&' · '+playback+' s de reprodução'} · {parameters.steps} etapas · CFG {parameters.cfg_scale}</p>{needsCpuPermission&&<label className="media-check"><input type="checkbox" checked={fallback} onChange={e=>setFallback(e.target.checked)}/> Autorizar geração na CPU deste computador</label>}<button className="primary" disabled={busy||!model.installed||tooLarge||(needsCpuPermission&&!fallback)} onClick={()=>act(async()=>{await api('/media/jobs',{...confirmBody,model_id:model.id,parameters,experimental:true,auto_memory:video&&profile==="automatico",unload_text:unload});setDialog('');})}>Iniciar geração</button></Dialog>}
 {dialog==='setup'&&<Dialog className="media-dialog" title="Gerenciar modelo e armazenamento" onClose={()=>setDialog('')}>{selector}<div className="actions">
 {model&&!model.local&&<button onClick={()=>{setDialog('');setPicker('import');}}>Importar pasta</button>}
 {model?.installed&&!installing&&<><button onClick={()=>install({verify_only:true})}>Verificar arquivos</button><button onClick={()=>setDialog('remove')}>Desinstalar</button></>}</div>{[['models_directory','Modelos'],['outputs_directory','Resultados']].map(([k,label])=><p key={k}>{label} · {data.config[k]} <button onClick={()=>{setDialog('');setPicker(k);}}>Escolher pasta de {label.toLowerCase()}</button></p>)}<p>{data.hardware.cpu} · RAM disponível · {bytes(data.hardware.ram_available)}</p>
 {data.hardware.gpus.map((gpu,i)=><p key={i}>{gpu.name} · VRAM dedicada · {bytes(gpu.dedicated_bytes)}{gpu.shared_bytes!=null&&<> · limite compartilhado {bytes(gpu.shared_bytes)} (parte da RAM)</>}{gpu.probe_local_budget_bytes!=null&&<> · orçamento DXGI da sonda {bytes(gpu.probe_local_budget_bytes)} (pode diferir do motor)</>}</p>)}
 <p>Dispositivos do motor · {data.hardware.devices.map(d=>d.description).join(', ')||'CPU'}</p>
 <button disabled={busy} onClick={()=>act(()=>api('/media/diagnostic',confirmBody))}>Detectar hardware novamente</button>
 {video&&model?.installed&&<button disabled={busy} onClick={()=>act(async()=>{await api('/media/jobs',{...confirmBody,experimental:true,purpose:'diagnostic',model_id:model.id,auto_memory:video&&profile==="automatico",unload_text:unload,parameters:{...data.profiles.wan_leve.parameters,backend,allow_cpu_fallback:fallback,output_format:'mp4',prompt:'Um barco pequeno em um lago ensolarado'}});setDialog('');})}>Executar teste rápido de vídeo</button>}
 <p><a href="/api/media/benchmarks?format=csv" download>Salvar benchmarks CSV</a> · <a href="/api/media/benchmarks?format=json" download="multimidia.json">Salvar JSON</a></p></Dialog>}
 {picker&&<FolderPicker onClose={()=>setPicker('')} onSelect={folder=>{const k=picker;setPicker('');if(k==='import')install({directory:folder});else act(()=>api('/media/settings',{...confirmBody,config:{...data.config,[k]:folder}},'PUT'));}}/>}
 {detail&&<Dialog className="media-dialog" title="Detalhes da tarefa" onClose={()=>setDetail(null)}><p>{detail.phase||labels[detail.status]} · {detail.backend}</p>{detail.error&&<p role="alert">{detail.error}</p>}<details><summary>Registro do motor</summary><pre>{detail.logs.map(l=>l.text).join('\n')||'Sem registros do motor.'}</pre></details>{detail.parameters.task===VIDEO&&(detail.status==='completed'||(detail.status==='failed'&&(detail.runtime.frames_ready||detail.runtime.source_job)))&&<div className="actions">{['mp4','gif','frames'].map(fmt=><button key={fmt} onClick={()=>act(async()=>{await api('/media/jobs/'+(detail.runtime.source_job||detail.id)+'/export',{...confirmBody,format:fmt});setDetail(null);})}>Exportar {fmt.toUpperCase()}</button>)}</div>}{detail.parameters.task===VIDEO&&detail.status==='failed'&&!detail.runtime.frames_ready&&!detail.runtime.source_job&&<button onClick={()=>retryVideo(detail)}>Preparar nova tentativa leve na CPU</button>}</Dialog>}
 {view&&<Dialog className="media-dialog" title={view.title} onClose={()=>setView(null)}>{view.kind==='video'&&!view.path?.endsWith('.gif')?<video controls src={'/api/media/assets/'+view.id+'/file'}/>:<img alt={view.title} src={'/api/media/assets/'+view.id+(view.kind==='frames'?'/thumbnail':'/file')}/>}
 <div className="actions"><a href={'/api/media/assets/'+view.id+'/file?download=true'} download>Salvar arquivo</a><button onClick={()=>{const title=window.prompt('Nome do resultado',view.title)?.trim();if(title)act(async()=>setView(await api('/media/assets/'+view.id,{title},'PATCH')));}}>Renomear</button><button onClick={()=>{if(window.confirm('Excluir este resultado da galeria?'))act(async()=>{await api('/media/assets/'+view.id,confirmBody,'DELETE');setView(null);});}}>Excluir</button>{view.kind==='video'&&<button onClick={()=>act(async()=>{await api('/media/jobs/'+view.metadata.source_job+'/export',{...confirmBody,format:view.path.endsWith('.gif')?'mp4':'gif'});setView(null);})}>Exportar {view.path.endsWith('.gif')?'MP4':'GIF'}</button>}<button onClick={()=>useAsset(view)}>Reutilizar parâmetros</button><button onClick={()=>act(async()=>setView(await api('/media/assets/'+view.id,{favorite:!view.favorite},'PATCH')))}>{view.favorite?'Remover dos favoritos':'Favoritar'}</button><button onClick={()=>act(()=>api('/media/open-folder',{...confirmBody,kind:'asset',asset_id:view.id}))}>Abrir pasta</button></div></Dialog>}
 </section>;
}
