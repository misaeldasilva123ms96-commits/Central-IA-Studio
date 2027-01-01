import {Pilot,Hardware,Picks} from './Selector';
import {MemoryAdvice} from './Welcome';
import ApiSettings from './ApiSettings';
import Updates from "./Updates";
import React,{useEffect,useState} from 'react';
import {FolderPlus,FolderOpen,Play,Square,RefreshCw} from 'lucide-react';
import {api,bytes,download} from './api';
import FolderPicker from './FolderPicker';
import Dialog from './Dialog';
import EngineHub from './EngineHub';
import ModelCatalog from './ModelCatalog';
export function Settings({settings,setSettings,notify,engine,runtime={},onShutdown}){
 const [closing,setClosing]=useState(false),[licenses,setLicenses]=useState(null);
 const save=async()=>{try{const v=await api('/settings',settings,'PUT');setSettings(v);notify('Configuração salva. Abra Modelos para verificar suas pastas.');}catch(e){notify(e.message,true);}};
 return <section className="page"><h2>Configuração inicial</h2><Updates/><p>Use o Central Engine incluído no pacote ou conecte um KoboldCpp local.</p><div className="panel"><label className="field"><span>Endereço do motor</span><input value={settings.engine_url} onChange={e=>setSettings({...settings,engine_url:e.target.value})}/><small>Somente HTTP local. Padrão: http://127.0.0.1:5001</small></label><label className="field"><span>Caminho completo do executável</span><input value={settings.executable} placeholder="C:\IA\central-engine-nocuda.exe" onChange={e=>setSettings({...settings,executable:e.target.value})}/><small>O Central Engine é detectado automaticamente quando incluído no pacote. Você também pode selecionar um KoboldCpp. Nenhum modelo é baixado.</small></label><button className="primary" onClick={save}>Salvar conexão</button><button onClick={async()=>{const v=await api('/engine/managed-status');notify(v.connected?'Conectado a '+v.model:v.error,!v.connected);}}>Testar conexão</button></div><div className="panel"><h3>Dados locais</h3><p>Conversas, perfis e benchmarks ficam na pasta persistente indicada abaixo, compartilhada por ONEFILE e ONEDIR. O backup inclui conversas, anexos, perfis e revisões salvas pelo agente. A pasta do projeto e os modelos GGUF não são copiados.</p><button onClick={async()=>{const r=await api('/backup',{});notify('Backup criado em '+runtime.data_directory+'/'+r.file);}}>Criar backup do banco</button><p className="muted">Sem telemetria. O gerenciador escuta em 127.0.0.1. Apenas processos iniciados pelo Central podem ser encerrados por ele.</p><p><code>{runtime.data_directory||'Pasta selecionada na inicialização'}</code></p><p>Versão {runtime.version} · commit {runtime.commit} · {runtime.distribution} · esquema {runtime.schema}</p>{runtime.migration?.notice&&<p className="warning">{runtime.migration.notice}</p>}{runtime.migration?.status==='migrated'&&<p>Base antiga copiada com backup. Origem preservada: {runtime.migration.source}</p>}<a href="/api/source">Código-fonte desta versão</a><button onClick={()=>api('/licenses').then(r=>setLicenses(r.licenses)).catch(e=>notify(e.message,true))}>Licenças e avisos</button><button onClick={()=>setClosing(true)}>Encerrar aplicativo</button></div>{licenses&&<Dialog title="Licenças e avisos" onClose={()=>setLicenses(null)}>{licenses.map(item=><details key={item.name}><summary>{item.name}</summary><pre>{item.text}</pre></details>)}</Dialog>}{closing&&<Dialog title="Encerrar aplicativo" onClose={()=>setClosing(false)}><p>Encerrar o gerenciador e seus processos? Uma tarefa em andamento será interrompida. Motores externos não serão encerrados.</p><div className="dialog-actions"><button onClick={()=>setClosing(false)}>Cancelar</button><button onClick={async()=>{try{await api('/shutdown',{});onShutdown?.();setClosing(false);notify('Aplicativo encerrando. Você pode fechar esta aba.');}catch(e){notify(e.message,true);}}}>Encerrar agora</button></div></Dialog>}</section>;
}
function Transfer({progress,notify}){
 const {received=0,total,bytes_per_second:rate,remaining}=progress;
 const seconds=rate>0?Math.ceil(remaining/rate):null;
 return <div className="smart-transfer" role="status">
   <progress aria-label="Download do modelo" max={total||1} value={received}/>
   {total? <span>{Math.floor(100*received/total)}% · {bytes(received)} de {bytes(total)}</span>:'Preparando arquivos…'}
   {seconds>0&&<span>{(rate/1048576).toFixed(1)} MiB/s · cerca de {seconds>=60?Math.ceil(seconds/60)+' min':seconds+' s'}</span>}
   <button onClick={()=>api('/chat-model/cancel',{}).catch(e=>notify(e.message,true))}>Cancelar download</button><small>Para pausar, cancele e repita o download depois. O Studio tenta aproveitar a parte já baixada e verifica o arquivo completo.</small>
 </div>;
}

function ChatSuggestion({section,scan,notify,models,choose,folders}){
 const [location,setLocation]=useState('');
 const folder=folders.includes(location)?location:'';
 const [info,setInfo]=useState(null),[busy,setBusy]=useState(false);
 useEffect(()=>{
  let active=true;
  const refresh=()=>api('/chat-model/status').then(x=>{if(active)setInfo(x)}).catch(()=>{});
  refresh();const timer=setInterval(refresh,busy||info?.downloading?700:12000);
  return ()=>{active=false;clearInterval(timer)};
 },[busy,info?.downloading]);
 const useCallbackRef=React.useCallback(node=>{
   if(node && section==='suggest')node.closest('.smart-page')?.scrollIntoView({block:'start'});
 },[section]);
 if(!info)return null;
 const downloading=busy||info.downloading;
 const install=async(verifyOnly=false,legacy=false,balanced=false)=>{
  setBusy(true);
  try{
   const result=await api(legacy?'/chat-model/legacy?confirmed=true':'/chat-model/'+(balanced?'balanced':'install')+'?confirmed=true&verify_only='+verifyOnly,{folder:verifyOnly?'':folder});
   const verified=models.find(m=>m.path===result.path);
   if(verifyOnly&&verified)await choose(verified);
   await scan();
   notify(result.reused?'Modelo encontrado na biblioteca. Nenhuma cópia criada.':'Modelo validado e instalado na biblioteca.');
  }catch(e){notify(e.message,true)}finally{setBusy(false)}
 };
 const selectStarter=async model=>{
  if(downloading)return;
  setBusy(true);
  try{
   const verified=await api('/chat-model/verify-starter',{});
   if(verified.path!==model.path)throw new Error('Atualize a biblioteca antes de selecionar o modelo.');
   await choose(model);
  }catch(e){notify(e.message,true)}finally{setBusy(false)}
 };
 const hw=info.profile;
 const local=models.find(m=>m.size===info.size && m.name.toLowerCase().endsWith('qwen2.5-coder-1.5b-instruct-q4_k_m.gguf') && m.metadata?.['general.architecture']);
 const external=models.filter(m=>m.metadata?.['general.architecture']&&m.size>0&&m!==local&&!m.name.toLowerCase().startsWith('qwen2.5-0.5b-instruct-'));
 return <section className="smart-panel" ref={useCallbackRef}>
  <h2><span className="smart-logo" aria-hidden="true"/>Modelos recomendados</h2><p>Escolha de acordo com o que você quer fazer.</p>

  <Hardware info={info}>
  <p>{info.cores} núcleos · {info.free_mib} MiB livres · {info.probing?'GPU em verificação':info.gpu?'GPU detectada'+(info.dedicated_mib?' · '+info.dedicated_mib+' MiB dedicados':''):'CPU como referência'}. Para o Coder, recomendamos ao menos {info.required_mib} MiB livres, 8 GB de RAM e dois núcleos.</p>
  {hw&&<details><summary>Orçamento de execução · {{cpu:'CPU',shared:'GPU compartilhada ou limitada',dedicated:'GPU dedicada'}[hw.graphics]}</summary>
   <p>{hw.cpu} · {hw.instructions.join(', ')||'instruções não identificadas'}. Dispositivos de mídia detectados: {hw.backends.join(', ')||'sem GPU confirmada'}.</p>
   {hw.unconfirmed_cpu?.length>0&&<p className="warning">Instruções do motor integrado ainda não confirmadas · {hw.unconfirmed_cpu.join(', ')}. Confira a compatibilidade antes de iniciar.</p>}
   <p>Para começar, use {hw.threads} threads e contexto de {hw.context} tokens. Ajustes manuais são preservados.</p>
   <p>Reserva de {hw.reserve_mib} MiB para o sistema. Estimativa conservadora para GGUF externo · até {hw.max_gguf_mib} MiB por arquivo. O consumo varia com a arquitetura e o contexto.</p>
   {external.length>0&&<ul>{external.map(m=><li key={m.path}>{m.name} · {m.size<=hw.max_gguf_mib*1048576?'dentro da estimativa':'acima da estimativa atual'}</li>)}</ul>}
  </details>}
  </Hardware>
  <Pilot info={info}/>
  <details className="smart-explain"><summary>Destino dos downloads · {folder||'Pasta do Studio'}</summary>
   <label className="field">Salvar novos modelos em
    <select disabled={downloading} value={folder} onChange={e=>setLocation(e.target.value)}>
     <option value="">Pasta do Studio</option>
     {folders.map(f=><option key={f} value={f}>{f} / CentralIAStudio</option>)}
    </select>
   </label>
   <small>Para escolher outro disco, adicione a pasta em Meus modelos. Vale enquanto esta tela estiver aberta. Para retomar, escolha a mesma pasta e o mesmo modelo.</small>
  </details>
  {info.downloading&&<Transfer progress={info.progress} notify={notify}/>}
  <Picks {...{info,models,downloading}} selectBalanced={local=>install(local,false,true)} choose={selectStarter} coder={local} details={<>
  {downloading?<span>Operação em andamento</span>:local?<button onClick={()=>install(true)}>Verificar e selecionar Coder 1,5B local</button>:<>
   <button onClick={()=>{if(window.confirm('Baixar o Qwen Coder do Hugging Face e aceitar a licença Apache 2.0? O SHA-256 será verificado.'))install(false)}}>Baixar modelo</button>
  </>}
  <details><summary>Detalhes</summary>Q4_K_M · {bytes(info.size)} · Apache 2.0 · Qwen no Hugging Face. Recomendamos {info.required_mib} MiB livres e dois núcleos.</details>
  </>}/>
  <details className="smart-explain"><summary>Como escolhemos estes modelos?</summary>
   <p>O Qwen3.5 é a opção para conversas. O Coder é especializado em código. A indicação considera a memória livre, as instruções do processador e a reserva do sistema. A GPU compartilhada não soma RAM.</p>
  </details>
  <MemoryAdvice status={info}/>
  <details><summary>Qwen2.5 0,5B · opção de baixo consumo</summary>
   <p>Modelo original da 0.9.1. O Studio procura uma cópia idêntica na biblioteca antes de baixar do Hugging Face.</p>
   <button disabled={downloading} onClick={()=>install(false,true)}>Aceitar Apache 2.0 e obter Qwen2.5 · {bytes(491400032)}</button>
  </details>
  <ModelCatalog folder={folder} expanded={section==="catalog"} {...{info,scan,notify,setBusy}} busy={downloading}/>
 </section>
}

export function Models({onVaultChange,initialSection,onWelcome,onSectionReady,settings,setSettings,profile,setProfile,selected,setSelected,engine,notify,refreshEngine,onMediaModel}){
 const [mediaModels,setMediaModels]=useState([]),[mediaError,setMediaError]=useState('');
 const [library,setLibrary]=useState({models:[],errors:[]}),[folder,setFolder]=useState(''),[loading,setLoading]=useState(false),[diagnostic,setDiagnostic]=useState(null),[picker,setPicker]=useState(initialSection==="import"),[starting,setStarting]=useState(false);
 const scan=async()=>{
   setLoading(true);
   setMediaError('');
   const [text,media]=await Promise.allSettled([api('/models'),api('/media')]);
   if(text.status==='fulfilled')setLibrary(text.value);
   else notify(text.reason.message,true);
   if(media.status==='fulfilled')setMediaModels(media.value.models);
   else setMediaError(media.reason.message);
   setLoading(false);
 };
 useEffect(()=>{scan();},[]);
 const [section,setSection]=useState(initialSection);
 const [target,setTarget]=useState('suggest');
 useEffect(()=>{
   if(!initialSection)return;
   setSection(initialSection);
   setTarget(initialSection==='api'?'api':initialSection==='import'?'library':'suggest');
   if(initialSection==='import')setPicker(true);
   onSectionReady?.();
 },[initialSection]);
 const folders=async values=>{try{const v=await api('/settings',{...settings,folders:values},'PUT');setSettings(v);await scan();}catch(e){notify(e.message,true);}};
 const choose=async m=>{try{if(m.projector){if(!selected){notify('Selecione primeiro o modelo de visão e depois seu projetor.',true);return;}setProfile(p=>({...p,projector:m.path}));setDiagnostic(m);notify('Projetor definido no perfil. Reinicie o motor para aplicar.');return;}const next=await api('/profiles?model='+encodeURIComponent(m.path));setProfile(next);setSelected(m.path);setDiagnostic(m);}catch(e){notify(e.message,true);}};
 const [performance,setPerformance]=useState('custom'),[idle,setIdle]=useState(0);
 const [review,setReview]=useState(null);
 const start=async m=>{
   if(starting)return;
   setStarting(true);
   try{
     const plan=await api('/engine/preview',{path:m.path,profile,performance});
     setReview({...plan,model:m});
   }catch(e){notify(e.message,true);}finally{setStarting(false);}
 };
 const launch=async()=>{
   if(starting||!review)return;
   setStarting(true);
   try{
     await api('/engine/start',{path:review.model.path,profile:review.profile,performance,
       idle_minutes:idle,accept_risk:review.risk});
     setProfile(review.profile);
     notify('Motor iniciando. Acompanhe o carregamento em Monitoramento.');
     refreshEngine();
   }catch(e){notify(e.message,true);}finally{setReview(null);setStarting(false);}
 };
 const visibility=async(path,visible)=>{
   try{
     await api('/chat-model/visibility',{path,visible});
     if(!visible&&selected===path){setSelected('');setDiagnostic(null);}
     await scan();
   }catch(e){notify(e.message,true);}
 };
 const tabs=[['suggest','Recomendados'],['library','Meus modelos'],['api','API']];
 const navigate=(e,i)=>{
  const index={ArrowLeft:(i+2)%3,ArrowRight:(i+1)%3,Home:0,End:2}[e.key];
  if(index===undefined)return;
  e.preventDefault();
  setTarget(tabs[index][0]);
  e.currentTarget.parentElement.children[index].focus();
 };
 return <section className="page smart-page">
 <nav role="tablist" aria-label="Biblioteca de modelos" className="smart-nav">
  {tabs.map(([key,name],i)=><button key={key} id={'tab-'+key} role="tab" aria-selected={target===key}
    aria-controls={'models-'+key} tabIndex={target===key?0:-1} onKeyDown={e=>navigate(e,i)}
    onClick={()=>setTarget(key)}>{name}</button>)}
 </nav>
 <div id="models-suggest" role="tabpanel" aria-labelledby="tab-suggest" hidden={target!=='suggest'}>
 <ChatSuggestion folders={settings.folders} section={section} scan={scan} notify={notify} choose={async model=>{await choose(model);setTarget("library");}} models={library.models}/>
 <button onClick={()=>{setSection('');onWelcome();}}>Abrir assistente de primeiro acesso</button>
 </div>
 <div id="models-api" role="tabpanel" aria-labelledby="tab-api" hidden={target!=='api'}><h2>Biblioteca de modelos</h2> <ApiSettings startOpen={initialSection==='api'} onVaultChange={onVaultChange}/>
</div>
 <div id="models-library" role="tabpanel" aria-labelledby="tab-library" hidden={target!=='library'}>
 {target==='library'&&<EngineHub {...{engine,refreshEngine,notify}}/>}
 <div className="section-top"><div><h2>Biblioteca de modelos</h2><p>Seus GGUF permanecem nas pastas originais.</p></div><button disabled={loading} onClick={scan}><RefreshCw size={16}/>Atualizar</button></div>
 <label className="field"><span>Pasta com modelos (GGUF)</span><div className="inline"><input aria-label="Pasta com modelos (GGUF)" value={folder} placeholder="D:\MODELO LOCAL" onChange={e=>setFolder(e.target.value)}/><button onClick={()=>setPicker(true)}><FolderOpen size={17}/>Selecionar pasta</button><button onClick={async()=>{if(folder.trim()){await folders([...settings.folders,folder]);setFolder('');}}}><FolderPlus size={17}/>Adicionar pasta</button></div></label>{picker&&<FolderPicker initial={folder||settings.folders[0]||''} onClose={()=>setPicker(false)} onSelect={path=>{setFolder(path);setPicker(false);}}/>}<div className="folder-list">{settings.folders.map(f=><div key={f}><code>{f}</code><button title="Remover pasta da busca; não apaga arquivos" onClick={()=>folders(settings.folders.filter(x=>x!==f))}>Remover</button></div>)}</div>
 {library.hidden?.length>0&&<details><summary>Modelos ocultos · {library.hidden.length}</summary>
  {library.hidden.map(path=><p key={path}>{path} <button onClick={()=>visibility(path,true)}>Restaurar na biblioteca</button></p>)}
 </details>}
 {library.errors.map((e,i)=><p className="warning" key={i}>{e.path}: {e.error}</p>)}
 <div className="session-grid">
  <label className="field">Perfil de execução
   <select value={performance} onChange={e=>setPerformance(e.target.value)}>
    <option value="custom">Personalizado · manter ajustes</option>
    <option value="eco">Econômico</option><option value="fast">Rápido</option>
    <option value="balanced">Equilibrado</option><option value="quality">Alta qualidade</option>
    <option value="max">Desempenho máximo</option>
   </select>
  </label>
  <label className="field">Descarregar motor local após inatividade
   <select value={idle} onChange={e=>setIdle(Number(e.target.value))}>
    <option value={0}>Nunca</option>
    {[5,15,30,60].map(n=><option key={n} value={n}>{n} minutos</option>)}
   </select>
  </label>
 </div>
 <small>Vale para a próxima inicialização. Perfis automáticos usam CPU. Após descarregar, inicie o modelo novamente aqui.</small>
 {review&&<Dialog title="Conferir inicialização" onClose={()=>!starting&&setReview(null)}>
  <strong>{review.model.name}</strong>
  <p>RAM disponível {review.available_mib} MiB · Estimativa com reserva {review.required_mib} MiB</p>
  <p>Arquivos {review.files_mib} MiB · Cache KV estimado {review.kv_mib} MiB. O consumo real varia com a arquitetura.</p>
  <p>{review.profile.threads} threads · Contexto {review.profile.context} · Lote {review.profile.batch_size} · Saída até {review.profile.max_output} tokens</p>
  <p>KV {review.profile.cache_kv} · Flash Attention {review.profile.flash_attention?'ativa':'inativa'} · Cache adicional {review.profile.cache_ram_mib} MiB · Camadas GPU {review.profile.gpu_layers}</p>
  <p>Compactação {review.profile.auto_compact?Math.round(review.profile.compact_trigger*100)+'%':'desligada'} · Inatividade {idle?idle+' min':'sem limite'}</p>
  {review.risk&&<p role="alert" className="warning">{review.unknown_projector?'Tamanho do projetor desconhecido.':'RAM abaixo da estimativa.'} Há risco de lentidão ou falha. Libere memória ou escolha um modelo menor.</p>}
  <div className="actions"><button disabled={starting} onClick={()=>setReview(null)}>Cancelar</button>
   <button className="primary" disabled={starting} onClick={launch}>{review.risk?'Iniciar mesmo assim':'Confirmar início'}</button></div>
 </Dialog>}
 <div className="table-wrap"><table><thead><tr><th>Modelo (GGUF)</th><th>Tamanho</th><th>Quantização</th><th>Ações</th></tr></thead><tbody>{library.models.map(m=><tr key={m.path} className={selected===m.path?'selected':''}><td><button className="text-button" onClick={()=>choose(m)}>{m.name}</button><small>{m.path}</small>{m.projector&&<small className="accent">Projetor de visão (mmproj)</small>}{engine.active_path===m.path&&<small className="accent">Em execução</small>}</td><td>{bytes(m.size)}</td><td>{m.metadata.quantization||'Não identificada'}</td><td><div className="actions"><button onClick={()=>choose(m)}>{m.projector?'Usar projetor':'Selecionar'}</button><button disabled={['ollama','lmstudio'].includes(engine.kind)||m.projector||selected!==m.path||engine.owned||starting||!m.metadata.gguf_version} onClick={()=>start(m)}><Play size={14}/>{starting?'Iniciando…':'Iniciar'}</button><button title="Remover da lista sem apagar o arquivo" disabled={loading||starting||engine.active_path===m.path} onClick={()=>visibility(m.path,false)}>Ocultar</button></div></td></tr>)}</tbody></table>{!library.models.length&&<div className="table-empty"><h3>{loading?'Buscando arquivos…':'Nenhum GGUF encontrado.'}</h3><p>Adicione uma pasta com arquivos .gguf para listar os modelos.</p></div>}</div>
 <h3>Modelos de imagem e vídeo</h3>
 {mediaError&&<p role="alert">{mediaError}</p>}
 {mediaModels.length>0&&<div className="table-wrap"><table><thead><tr><th>Modelo</th><th>Tamanho</th><th>Quantização</th><th>Ações</th></tr></thead><tbody>
 {mediaModels.map(model=><tr key={model.id}><td><strong>{model.name}</strong><small>{model.categories.join(' · ')} · {model.unavailable?'Arquivo ausente, movido ou alterado':model.installed?'Instalado':model.local_candidate?'Arquivo local · verificar':'Disponível para instalação'}</small></td><td>{bytes(model.total_bytes)}</td><td>{model.quantization}</td><td><div className="actions"> {model.local&&model.package&&<button disabled={loading} onClick={async()=>{
   if(!window.confirm('Desvincular '+model.name+'? Os arquivos serão preservados. Para refazer o vínculo, selecione o modelo e verifique os arquivos novamente.'))return;
   try{await api('/media/models/'+model.id,{confirmed:true,delete_files:false},'DELETE');await scan();}
   catch(error){setMediaError(error.message);}
 }}>Desvincular</button>}{model.capabilities.map(task=><button key={task} onClick={()=>onMediaModel(model.id,task)}>Selecionar para {task==='text-to-image'?'imagem':task==='image-to-video'?'animar imagem':'vídeo'}</button>)}</div></td></tr>)}
 </tbody></table></div>}
 {engine.state==='starting'&&<p role="status">Carregando modelo no motor. Acompanhe o progresso em Monitoramento.</p>}{engine.state==='error'&&<p className="warning">O motor encerrou (código {engine.exit_code}). Confira a RAM em Monitoramento e tente iniciar de novo com o perfil Econômico.</p>}{engine.owned&&<button className="danger" onClick={async()=>{await api('/engine/stop',{});notify('Motor gerenciado encerrado');refreshEngine();}}><Square size={15}/>Parar motor para trocar modelo</button>}
 {diagnostic&&<div className="panel"><h3>Diagnóstico · {diagnostic.name}</h3><p>{diagnostic.status}</p><p>Arquitetura: {diagnostic.metadata['general.architecture']||'Não identificada'} · Template: {diagnostic.metadata.has_template?'Presente':'Ausente'} · Variável enable_thinking: {diagnostic.metadata.thinking_switch_in_template?'Encontrada':'Não encontrada'}</p><p className="warning">A leitura de metadados não comprova compatibilidade de inferência. {diagnostic.size>3*1024**3?'Este arquivo pode pressionar a RAM de um sistema com 8 GB. ':''}Reserve RAM para o Windows, cache KV e aplicativo.</p><details><summary>Metadados verificáveis</summary><pre>{JSON.stringify(diagnostic.metadata,null,2)}</pre></details></div>}
 </div></section>;
}
export function Monitor({metrics,notify}){
 const [logs,setLogs]=useState({});const update=()=>api('/logs').then(setLogs).catch(e=>notify(e.message,true));useEffect(()=>{update();},[]);
 return <section className="page"><h2>Monitoramento local</h2><p>Medições do sistema em que este gerenciador está rodando.</p><div className="metric-grid">{[['RAM do sistema',bytes(metrics?.ram_total)],['RAM disponível',bytes(metrics?.ram_available)],['RAM do motor gerenciado',bytes(metrics?.engine_ram)],['CPU do sistema',metrics?metrics.cpu_percent+'%':'—'],['Swap em uso',bytes(metrics?.swap_used)],['Estado do backend',metrics?.engine?.connected?'Conectado':'Desconectado']].map(([label,value])=><div className="metric" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div><div className="panel"><h3>Execução</h3><p>Modelo: {metrics?.engine?.model||'Nenhum modelo'}</p><p>Contexto alocado: {metrics?.engine?.context??'Não disponível'}</p><p>Geração: {metrics?.generating?'Em andamento':'Ociosa'}</p><p>Paginação acumulada · entrada: {bytes(metrics?.paging_in_bytes)} · saída: {bytes(metrics?.paging_out_bytes)}</p><button onClick={()=>api('/abort',{}).catch(e=>notify(e.message,true))}>Interromper geração do Central</button><button disabled={!metrics?.engine?.owned} onClick={()=>api('/engine/stop',{}).catch(e=>notify(e.message,true))}>Encerrar motor gerenciado</button></div><div className="section-top"><h3>Logs locais</h3><button onClick={update}><RefreshCw size={15}/>Atualizar logs</button></div>{Object.entries(logs).map(([name,text])=><details open key={name}><summary>{name}</summary><pre className="logs">{text||'Nenhum registro disponível.'}</pre></details>)}</section>;
}
export function Benchmarks({notify}){
 const [rows,setRows]=useState([]),[a,setA]=useState(''),[b,setB]=useState('');const load=()=>api('/benchmarks').then(setRows).catch(e=>notify(e.message,true));useEffect(()=>{load();},[]);
 const options=rows.map(r=><option value={r.id} key={r.id}>{new Date(r.created*1000).toLocaleString('pt-BR')} · {r.value.model||'Resposta anterior'}</option>);
 return <section className="page"><div className="section-top"><div><h2>Benchmarks e avaliações</h2><p>Ative “Registrar benchmark” na conversa antes de gerar. Nenhuma medição é simulada.</p></div><button onClick={load}><RefreshCw size={16}/>Atualizar</button></div><div className="actions"><button onClick={()=>download('benchmarks.json',rows)}><Download size={16}/>Exportar JSON</button><a className="button" href="/api/benchmarks?format=csv">Exportar CSV</a></div><div className="table-wrap"><table><thead><tr><th>Modelo</th><th>Tokens</th><th>Tokens/s</th><th>Tempo</th><th>Primeiro token</th><th>Finalização</th></tr></thead><tbody>{rows.map(r=><tr key={r.id}><td>{r.value.model||'Resposta regenerada'}</td><td>{r.value.stats?.generated_tokens??'—'}</td><td>{r.value.stats?.tokens_per_second?.toFixed(2)??'—'}</td><td>{r.value.stats?.elapsed?.toFixed(2)??'—'} s</td><td>{r.value.stats?.ttft?.toFixed(2)??'—'} s</td><td>{r.value.stats?.finish_reason||'—'}</td></tr>)}</tbody></table>{!rows.length&&<div className="table-empty">Nenhuma avaliação registrada.</div>}</div><h3>Comparar respostas lado a lado</h3><div className="comparison">{[[a,setA],[b,setB]].map(([v,set],i)=><div key={i}><select aria-label={'Resposta '+(i+1)} value={v} onChange={e=>set(e.target.value)}><option value="">Escolher resposta</option>{options}</select><pre>{rows.find(r=>r.id===v)?.value.result||'Selecione um resultado registrado.'}</pre></div>)}</div></section>;
}
