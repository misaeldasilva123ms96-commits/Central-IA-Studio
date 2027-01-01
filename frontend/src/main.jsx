import React,{useEffect,useState,useRef,useCallback} from 'react';
import {createRoot} from 'react-dom/client';
import {MessageSquare,Bot,BookOpen,SlidersHorizontal,Puzzle,Clapperboard,PanelLeft,ChevronDown,X} from 'lucide-react';
import {api,bootstrap,bytes} from './api';
import {Parameters} from './Parameters';
import Chat from './Chat';
import SidebarFooter from './SidebarFooter';
import Knowledge from './Knowledge';
import Extensions from './Extensions';
import MediaStudio from './MediaStudio';
import './media.css';

import Dialog from './Dialog';
import {Settings,Models,Monitor,Benchmarks} from './Modules';
import './style.css';
const tabs=[['Conversas',MessageSquare],['Agente',Bot],['Conhecimento',BookOpen],['Studio Multimídia',Clapperboard],['Plugins e Habilidades',Puzzle]];
import Welcome from './Welcome';
function App(){
 const [welcome,setWelcome]=useState(false),[modelSection,setModelSection]=useState('');
 const [closed,setClosed]=useState(false),[buildRuntime,setBuildRuntime]=useState({}),[ready,setReady]=useState(false),[tab,setTab]=useState('Conversas'),[settings,setSettings]=useState({}),[profile,setProfile]=useState({}),[restart,setRestart]=useState([]),[engine,setEngine]=useState({}),[metrics,setMetrics]=useState(null),[selected,setSelected]=useState(''),[notice,setNotice]=useState(null),[light,setLight]=useState(localStorage.getItem('central-theme')==='light'),[menu,setMenu]=useState(window.innerWidth>=800),[benchmark,setBenchmark]=useState(false),[stats,setStats]=useState(null),[defaultSystemPrompt,setDefaultSystemPrompt]=useState(''),[historyHost,setHistoryHost]=useState(null),[adjustments,setAdjustments]=useState(false),[historyKind,setHistoryKind]=useState('chat'),[busyKind,setBusyKind]=useState(null),[toolsHost,setToolsHost]=useState(null);
 const [extensions,setExtensions]=useState([]),[modePresets,setModePresets]=useState({}),[catalogKind,setCatalogKind]=useState('plugin'),[automation,setAutomation]=useState(true);
 const [mediaMounted,setMediaMounted]=useState(false),[mediaChoice,setMediaChoice]=useState(null);
 const [providers,setProviders]=useState({});
 const currentKind=tab==='Conversas'?'chat':tab==='Agente'?'agent':null;
 const remote=currentKind && providers[currentKind];
 const serviceName={ollama:'Ollama',lmstudio:'LM Studio',central:'Central Engine',koboldcpp:'KoboldCpp'}[engine.kind];
 const modeLabel=!remote?(serviceName?'Local · '+serviceName:'Local'):remote.blocked?'API indisponível':'API · '+new URL(remote.base_url).hostname;
 const onVaultChange=useCallback(config=>{
   setProviders(previous=>{
     const next={...previous};
     for(const kind of ['chat','agent']){
       const item=previous[kind];
       if(item && (item.revision!==config.revision || (kind==='agent'&&config.tool_support==='unsupported'))){
         next[kind]={blocked:true};
       }
     }
     return next;
   });
 },[]);
 const contentArea=useRef();
 const notify=useCallback((text,error=false)=>setNotice({text,error}),[]);
 useEffect(()=>{
   if(!engine.economy)return;
   const style=document.createElement('style');
   style.textContent='*,*::before,*::after{animation-duration:1ms!important;animation-iteration-count:1!important;transition-duration:0s!important;scroll-behavior:auto!important}';
   document.head.appendChild(style);
   return ()=>style.remove();
 },[engine.economy]);
 const refreshEngine=()=>api('/engine').then(setEngine).catch(e=>notify(e.message,true));
 useEffect(()=>{bootstrap().then(async b=>{setBuildRuntime({version:b.version,commit:b.commit,distribution:b.distribution,...b.runtime});setSettings(b.settings);setModePresets(b.mode_presets||{});setExtensions(b.extensions||[]);setAutomation(b.skill_automation?.enabled!==false);setProfile(await api('/profiles'));setRestart(b.restart_fields);setDefaultSystemPrompt(b.default_system_prompt);setReady(true);setWelcome(Boolean(b.show_welcome));if(b.warning)notify(b.warning,true);}).catch(e=>notify(e.message,true));},[]);
 useEffect(()=>{if(!ready||closed)return;let alive=true;const poll=async()=>{try{const m=await api('/metrics');if(alive){setMetrics(m);setEngine(m.engine);}}catch(e){if(alive)notify(e.message,true);}};poll();const id=setInterval(poll,engine.economy?12000:4000);return()=>{alive=false;clearInterval(id);};},[ready,closed,engine.economy]);
 useEffect(()=>{document.documentElement.dataset.theme=light?'light':'dark';localStorage.setItem('central-theme',light?'light':'dark');},[light]);
 useEffect(()=>{if(contentArea.current)contentArea.current.scrollTop=0;},[tab]);
 useEffect(()=>{const mq=window.matchMedia('(min-width:800px)');const resize=e=>setMenu(e.matches);mq.addEventListener('change',resize);return()=>mq.removeEventListener('change',resize);},[]);
 useEffect(()=>{const close=e=>{if(e.key==='Escape'&&window.innerWidth<800)setMenu(false);};window.addEventListener('keydown',close);return()=>window.removeEventListener('keydown',close);},[]);
 const changeTab=useCallback(t=>{setTab(t);if(t==='Studio Multimídia')setMediaMounted(true);if(t==='Conversas'||t==='Agente')setHistoryKind(t==='Agente'?'agent':'chat');setAdjustments(false);if(window.innerWidth<800)setMenu(false);},[]);
 if(closed)return <div className="loading">Central IA Studio encerrado. Você pode fechar esta aba.</div>;
 if(!ready)return <div className="loading">{notice?.text||'Abrindo Central IA Studio…'}</div>;
 return <div className={'app-shell '+(menu?'sidebar-visible':'sidebar-hidden')}>

 {menu&&<button className="sidebar-scrim" aria-label="Fechar navegação" onClick={()=>setMenu(false)}/>}
 <aside className="sidebar" aria-label="Navegação principal"><a className="brand" href="#" onClick={e=>{e.preventDefault();changeTab('Conversas');}}><img src="/central-mark.png" alt=""/><div><strong>Central IA</strong><span>/ Studio</span></div></a><div className="sidebar-scroll"><nav>{tabs.map(([name,Icon])=><button key={name} className={tab===name?'active':''} onClick={()=>{if(name==='Plugins e Habilidades')setCatalogKind('plugin');changeTab(name);}}><Icon size={18}/>{name}</button>)}</nav><div className="sidebar-history" ref={setHistoryHost}/></div><SidebarFooter runtime={buildRuntime} engine={engine} light={light} onTheme={()=>setLight(!light)} onSettings={()=>changeTab('Configurações')} onNavigate={changeTab}/></aside>
 {welcome&&<Welcome onFinish={async action=>{
   try{await api('/welcome/dismiss',{});}catch(e){notify(e.message,true);}
   setWelcome(false);
   if(action==='chat'){changeTab('Conversas');return;}
   setModelSection(action);
   changeTab('Modelos');
 }}/>}
 <main><header><div className="heading"><button aria-label={menu?'Recolher menu':'Abrir menu'} aria-expanded={menu} onClick={()=>setMenu(!menu)}><PanelLeft size={20}/></button>{(tab==='Conversas'||tab==='Agente')?<><strong className="processing-mode" data-testid="processing-mode" title={modeLabel}>{modeLabel}</strong>{!remote&&<button className="model-switch" title="Escolher modelo na biblioteca" onClick={()=>changeTab('Modelos')}><span>{engine.model||'Escolher modelo'}</span><ChevronDown size={16}/></button>}</>:<h1>{tab}</h1>}</div><div className="header-actions">{!remote&&<span role="status" className={'connection '+(engine.connected?'online':'')}><span className="dot"/>{engine.connected?'Conectado':engine.state==='starting'?'Carregando…':engine.state==='error'?'Falha no motor':'Desconectado'}</span>}{(tab==='Conversas'||tab==='Agente')&&<button className="adjustments-button" aria-label="Ajustes da sessão" onClick={()=>setAdjustments(true)}><SlidersHorizontal size={18}/><span>Ajustes</span></button>}</div></header>
 {busyKind&&tab!==(busyKind==='agent'?'Agente':'Conversas')&&<div className="task-status" role="status"><span>{busyKind==='agent'?'Agente':'Conversa'} em andamento</span><button onClick={()=>changeTab(busyKind==='agent'?'Agente':'Conversas')}>Voltar à tarefa</button></div>}
 {notice&&<div role="alert" className={'notice '+(notice.error?'error':'')}><span>{notice.text}</span><button aria-label="Fechar aviso" onClick={()=>setNotice(null)}><X size={16}/></button></div>}
 <div className="workspace"><div className="main-content" ref={contentArea}>{[['chat','Conversas'],['agent','Agente']].map(([kind,name])=><div className="chat-host" key={kind} hidden={tab!==name}><Chat remote={providers[kind]} setRemote={config=>setProviders(prev=>({...prev,[kind]:config}))} onVaultChange={onVaultChange} automation={automation} extensions={extensions} onExtensions={()=>{setCatalogKind('skill');changeTab('Plugins e Habilidades');}} kind={kind} active={tab===name} historyHost={historyKind===kind?historyHost:null} toolsHost={historyKind===kind?toolsHost:null} onNavigate={()=>changeTab(name)} defaultSystemPrompt={defaultSystemPrompt} engine={engine} profile={profile} notify={notify} onConfigure={()=>changeTab('Configurações')} onConfigureApi={()=>{setModelSection('api');changeTab('Modelos');}} onModels={()=>changeTab('Modelos')} benchmark={benchmark} onStats={setStats} onBusy={setBusyKind} otherBusy={Boolean(busyKind&&busyKind!==kind)}/></div>)}
 {tab==='Conhecimento'&&<Knowledge/>}
 {mediaMounted&&<div hidden={tab!=='Studio Multimídia'}><MediaStudio notify={notify} active={tab==='Studio Multimídia'} choice={mediaChoice} onModels={()=>changeTab('Modelos')}/></div>}
 {tab==='Plugins e Habilidades'&&<Extensions automation={automation} onAutomation={setAutomation} initialKind={catalogKind} items={extensions} onChange={setExtensions} notify={notify} busy={Boolean(busyKind)}/>}
 {tab==='Modelos'&&<Models onVaultChange={onVaultChange} initialSection={modelSection} onWelcome={()=>setWelcome(true)} onSectionReady={()=>setModelSection('')} {...{settings,setSettings,profile,setProfile,selected,setSelected,engine,notify,refreshEngine}} onMediaModel={(id,task)=>{setMediaChoice({id,task});changeTab('Studio Multimídia');}}/>}
 {tab==='Parâmetros'&&<section className="page"><h2>Controle de geração</h2><p>Perfil: {selected||'Padrão'} · ↻ exige reinício do motor gerenciado.</p>{engine.connected&&!engine.owned&&<p className="warning">Motor externo: configurações de inicialização precisam ser aplicadas no próprio motor.</p>}<Parameters presets={modePresets} {...{profile,setProfile,restart,notify}} model={selected}/></section>}
 {tab==='Benchmarks'&&<Benchmarks notify={notify}/>}{tab==='Monitoramento'&&<Monitor metrics={metrics} notify={notify}/>}{tab==='Configurações'&&<Settings onShutdown={()=>setClosed(true)} runtime={buildRuntime} {...{settings,setSettings,notify,engine}}/>}</div></div>
 {adjustments&&<Dialog title="Ajustes da sessão" className="session-dialog" onClose={()=>setAdjustments(false)}>{remote?<div className="session-model"><small>{modeLabel}</small><strong>{remote.model||'Reconfigure a API ou escolha Local'}</strong></div>:<div className="session-model"><small>MODELO DA SESSÃO</small><strong title={engine.model}>{(engine.model||'Nenhum modelo carregado').split(/[\\/]/).at(-1)}</strong><span>{engine.connected?'Conectado':'Desconectado'} · Contexto carregado: {engine.context??'—'} tokens</span></div>}<section className="session-section"><h3>Instruções e histórico</h3><div ref={setToolsHost}/></section><Parameters presets={modePresets} compact disabled={Boolean(busyKind)} {...{profile,setProfile,restart,notify}} model={selected}/><button className="full all-parameters" onClick={()=>changeTab('Parâmetros')}>Todos os parâmetros</button><div className="session-stats"><label className="check"><input type="checkbox" disabled={Boolean(busyKind||providers.chat||providers.agent)} checked={benchmark} onChange={e=>setBenchmark(e.target.checked)}/>Registrar benchmark</label><p>RAM disponível <strong>{bytes(metrics?.ram_available)}</strong></p><p>Tokens/s no total <strong>{stats?.tokens_per_second?.toFixed(2)??'—'}</strong></p>{stats&&<><p>Gerados <strong>{stats.generated_tokens??'Não informado'}</strong></p><p>Finalização <strong>{stats.finish_reason}</strong></p></>}<small>Imagens exigem modelo de visão e projetor compatível. Ferramentas dependem da capacidade do modelo. O thinking depende do modelo e do template. Parâmetros com ↻ são aplicados ao iniciar o motor.</small></div></Dialog>}</main></div>;
}
createRoot(document.getElementById('root')).render(<App/>);
