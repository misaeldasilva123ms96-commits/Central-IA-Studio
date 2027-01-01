import React,{useEffect,useRef,useState,useCallback} from 'react';
import {createPortal} from 'react-dom';
import ConversationHistory from './ConversationHistory';
import {copyChatSelection} from './chatClipboard';
import MessageItem from './MessageItem';
import Composer from './Composer';
import ContextBudget from './ContextBudget';
import Dialog from './Dialog';
import {ArrowDown,Download,SlidersHorizontal,Paperclip} from 'lucide-react';
import {api,generate,uploadFile} from './api';
export default function Chat({remote,setRemote,onVaultChange,engine,profile,notify,onConfigure,onConfigureApi,onModels,onNavigate,historyHost,benchmark=false,onStats,defaultSystemPrompt,active=true,kind='chat',onBusy,otherBusy=false,toolsHost,extensions=[],onExtensions,automation=true}){
 const [conversations,setConversations]=useState([]),[cid,setCid]=useState(''),[messages,setMessages]=useState([]),[text,setText]=useState(''),[system,setSystem]=useState(defaultSystemPrompt),[query,setQuery]=useState(''),[busy,setBusy]=useState(false),[live,setLive]=useState(null),[limits,setLimits]=useState(null),[away,setAway]=useState(false),[editing,setEditing]=useState(null),[saving,setSaving]=useState(false),[historyLoading,setHistoryLoading]=useState(false),[historyError,setHistoryError]=useState(false),[historyVersion,setHistoryVersion]=useState(0);
 const [starterTools,setStarterTools]=useState(false);
 const [preview,setPreview]=useState(null),[checking,setChecking]=useState(false);
 const [includeUsage,setIncludeUsage]=useState(true);
 const [budgets,setBudgets]=useState({});
 const [remember,setRemember]=useState(false);
 const [chatConsent,setChatConsent]=useState('');
 const external=!!remote && !benchmark;
 const blocked=external&&remote.blocked;
 const [maxCalls,setMaxCalls]=useState(4),[compact,setCompact]=useState(false);
 const scope=external&&!blocked&&cid&&kind==='chat'&&!compact
   ?JSON.stringify([cid,remote.revision,remote.base_url,remote.model,system,includeUsage,budgets[cid]||'']):'';
 const authorized=!!scope&&scope===chatConsent;
 useEffect(()=>{setChatConsent('');},[scope]);
 useEffect(()=>{
   if(blocked){setPreview(null);return;}
   if(!external||!active)return;
   let alive=true;
   const refresh=()=>api('/provider/status',{}).then(config=>{
     if(alive)onVaultChange(config);
   }).catch(()=>{if(alive)onVaultChange({});});
   refresh();
   window.addEventListener('focus',refresh);
   return ()=>{alive=false;window.removeEventListener('focus',refresh);};
 },[active,external,blocked,remote?.revision,onVaultChange]);
 const changeMode=async mode=>{
   if(mode==='local'){setCompact(false);setRemote(null);return;}
   setChecking(true);
   try{
     const config=await api('/provider/status',{});
     onVaultChange(config);
     if(!config.configured){onConfigureApi();return;}
     if(kind==='agent'&&config.tool_support==='unsupported')throw Error('Modelo sem suporte a ferramentas. Use o chat convencional.');
     setIncludeUsage(true);setRemote(config);
   }catch(e){notify(e.message,true);}finally{setChecking(false);}
 };
 const starterChat=!external && kind==='chat' && engine?.active_path?.replaceAll('\\','/').toLowerCase().endsWith('/starter/qwen3.5-0.8b-q4_k_m.gguf');
 const [memory,setMemory]=useState(null),[contextJob,setContextJob]=useState(null);
 const [items,setItemsState]=useState([]),[agentMode,setAgentMode]=useState('build'),[access,setAccess]=useState('ask'),[internet,setInternet]=useState(false),[workspace,setWorkspace]=useState(''),[dragging,setDragging]=useState(false),[skills,setSkills]=useState([]),[autoSkills,setAutoSkills]=useState(true);
 const messageArea=useRef(),created=useRef(null),sending=useRef(false),follow=useRef(true),composer=useRef(),dragDepth=useRef(0),drafts=useRef({}),activeRef=useRef(active),itemsRef=useRef([]);
 const setItems=useCallback(value=>{const next=typeof value==='function'?value(itemsRef.current):value;itemsRef.current=next;setItemsState(next);},[]);
 activeRef.current=active;
 useEffect(()=>{setSkills(previous=>{const next=previous.filter(id=>extensions.some(i=>i.id===id&&i.installed&&i.enabled));return next.length===previous.length?previous:next;});},[extensions,skills.join('|')]);
 const listPath='/conversations?kind='+kind+'&q='+encodeURIComponent(query);
 useEffect(()=>{const copy=e=>copyChatSelection(e,messageArea.current);document.addEventListener('copy',copy);return()=>document.removeEventListener('copy',copy);},[]);
 const refresh=async()=>setConversations(await api(listPath));
 useEffect(()=>{let current=true;api(listPath).then(rows=>{if(current)setConversations(rows);}).catch(e=>{if(current)notify(e.message,true);});return()=>{current=false;};},[query,kind]);
 useEffect(()=>{
   let current=true;follow.current=true;setAway(false);setLimits(null);setHistoryError(false);
   if(cid&&created.current===cid){created.current=null;setHistoryLoading(false);return;}
   if(cid){
     setMessages([]);setHistoryLoading(true);
     Promise.all([api('/conversations/'+cid),api('/system-prompt/'+cid),api('/conversations/'+cid+'/search-consent')]).then(([rows,prompt,consent])=>{if(current){setGrant(consent.enabled?cid:null);setMessages(rows);setSystem(prompt.content);const o=prompt.options||{};setAgentMode(o.agent_mode||'build');setAccess(o.access||'ask');setInternet(Boolean(o.internet));setWorkspace(o.workspace||'');setSkills(o.skills||[]);setAutoSkills(o.auto_skills!==false);}}).catch(e=>{if(current){setHistoryError(true);notify(e.message,true);}}).finally(()=>{if(current)setHistoryLoading(false);});
   }else{setMessages([]);setSystem(defaultSystemPrompt);setHistoryLoading(false);}
   return()=>{current=false;};
 },[cid,defaultSystemPrompt,historyVersion]);
 useEffect(()=>{const area=messageArea.current;if(active&&area&&follow.current)area.scrollTop=area.scrollHeight;},[live,messages,active]);
 useEffect(()=>{
   let current=true;setMemory(null);setContextJob(null);
   if(!cid||!active)return;
   const read=()=>api('/conversations/'+cid+'/context').then(data=>{if(current){setMemory(data.memory);setContextJob(data.job);}}).catch(()=>{});
   read();const timer=busy?setInterval(read,1200):null;
   return()=>{current=false;if(timer)clearInterval(timer);};
 },[cid,busy,active]);
 const clearMemory=async()=>{try{await api('/conversations/'+cid+'/context',{},'DELETE');setMemory(null);setLimits(v=>v?{...v,compaction:{active:false}}:null);notify('Memória descartada. O próximo envio reconsidera o histórico completo e suas opções de compactação.');}catch(e){notify(e.message,true);}};
 const selectConversation=id=>{
   if(itemsRef.current.some(i=>i.uploading))return;
   drafts.current[cid||'new']={text,items};
   const draft=drafts.current[id]||{text:'',items:[]};
   // Lock the composer in the same render that selects the conversation.
   setHistoryLoading(true);
   setText(draft.text);setItems(draft.items);setCid(id);
   setHistoryVersion(n=>n+1);onNavigate?.();
 };
 const newConversation=()=>{if(sending.current||itemsRef.current.some(i=>i.uploading))return;drafts.current[cid||'new']={text,items};setCid('');setMessages([]);setText('');setItems([]);setAccess('ask');setInternet(false);setSkills([]);setAutoSkills(true);setSystem(defaultSystemPrompt);setLimits(null);follow.current=true;onNavigate?.();composer.current?.focus();};
 useEffect(()=>{const shortcut=e=>{if(!historyHost||document.querySelector('dialog[open]'))return;if((e.ctrlKey||e.metaKey)&&e.shiftKey&&e.key.toLowerCase()==='o'){e.preventDefault();newConversation();}};window.addEventListener('keydown',shortcut);return()=>window.removeEventListener('keydown',shortcut);},[historyHost,busy,text,items,defaultSystemPrompt]);
 const addFiles=async files=>{
   if(external){notify('Anexos disponíveis apenas no modo local nesta etapa.',true);return;}
   if(busy||otherBusy||historyLoading)return;
   if(itemsRef.current.length+files.length>6){notify('Você pode anexar até seis arquivos por mensagem.',true);return;}
   const pending=files.map(file=>({id:'upload-'+crypto.randomUUID(),name:file.name,uploading:true,file}));setItems(v=>[...v,...pending]);
   for(const item of pending){try{if(item.file.size>8*1024*1024)throw Error('Arquivo maior que 8 MiB.');const saved=await uploadFile(item.file);setItems(v=>v.map(a=>a.id===item.id?saved:a));}catch(e){setItems(v=>v.map(a=>a.id===item.id?{...a,uploading:false,error:e.message}:a));notify(e.message,true);}}
 };
 const create=async()=>{const title=(text||items[0]?.name||(kind==='agent'?'Nova tarefa':'Nova conversa'));const c=await api('/conversations',{title:Array.from(title).slice(0,60).join(''),kind});created.current=c.id;setCid(c.id);await refresh();return c.id;};
 const [grant,setGrant]=useState(null),[confirmSearch,setConfirmSearch]=useState(null),[updatingGrant,setUpdatingGrant]=useState(false);
 const searchesAllowed=!!cid&&grant===cid;
 const changeSearch=async enabled=>{
   setUpdatingGrant(true);
   try{
     const id=cid||await create();
     const saved=await api('/conversations/'+id+'/search-consent',{enabled},'PUT');
     setGrant(saved.enabled?id:null);
     setConfirmSearch(null);
   }catch(e){notify(e.message,true);}
   finally{setUpdatingGrant(false);}
 };
 const toggleInternet=enabled=>{
   setInternet(enabled);
   if(!enabled&&searchesAllowed)changeSearch(false);
 };
 const run=async(action='send',approved=null)=>{
   if(blocked||updatingGrant)return;
   if(external && !approved){
     if(checking||preview||busy||otherBusy||!text.trim())return;
     if(items.length){notify('Remova os anexos ou selecione Local.',true);return;}
     setChecking(true);
     try{
       const conversation=cid||await create();
       const budget=Number(budgets[cid||'new']||0);
       if(!cid)setBudgets(v=>({...v,[conversation]:budget,new:0}));
       const policy=kind==='agent'?{agent_mode:agentMode,access,workspace,internet,skills,auto_skills:autoSkills,max_calls:Number(maxCalls)}:{};
       const info=await api('/chat-api/preview',{conversation,kind,compact,...policy,revision:remote.revision,content:text,system,budget,include_usage:includeUsage});
       const next={...info,conversation,text,system};
       if(authorized&&!info.compact){
         setChecking(false);
         return run(action,next);
       }
       setRemember(false);
       setPreview(next);
     }catch(e){notify(e.message,true);}finally{setChecking(false);}
     return;
   }
   if(approved && (!external||cid!==approved.conversation||text!==approved.text||system!==approved.system))return;
   if(sending.current||otherBusy||historyLoading||historyError||items.some(i=>i.uploading||i.error)||(action==='send'&&!text.trim()&&!items.length))return;
   sending.current=true;follow.current=true;setAway(false);
   const sentItems=action==='send'?items:[];
   if(action==='send'){setMessages(v=>[...v,{id:'pending-user-'+Date.now(),role:'user',content:text,attachments:sentItems,stats:{},created:Date.now()/1000}]);setText('');setItems([]);}
   setBusy(true);onBusy?.(kind);setLive({content:'',reasoning:'',activities:[],timeline:[],created:Date.now()/1000});setLimits(null);
   let currentId=cid;
   try{currentId=cid||await create();delete drafts.current[currentId];await generate(external?{token:approved.token,confirmed:true}:{conversation:currentId,content:text,system,profile,action,benchmark,attachments:sentItems.map(a=>a.id),kind,agent_mode:agentMode,access,internet,workspace,skills,auto_skills:autoSkills,starter_tools:starterChat && starterTools || false},(event,data)=>{
     if(event==='limits')setLimits(previous=>({...data,compaction:data.compaction||previous?.compaction}));
     if(event==='delta')setLive(v=>{const timeline=[...(v?.timeline||[])];for(const [type,content] of [['reasoning',data.reasoning],['text',data.content]]){if(!content)continue;const previous=timeline.at(-1);if(previous?.type===type)timeline[timeline.length-1]={...previous,content:previous.content+content};else timeline.push({type,content});}return {...v,content:(v?.content||'')+(data.content||''),reasoning:(v?.reasoning||'')+(data.reasoning||''),timeline};});
     if(event==='activity'){setLive(v=>{const known=v?.activities?.some(a=>a.id===data.id);return {...v,activities:known?v.activities.map(a=>a.id===data.id?data:a):[...(v?.activities||[]),data],timeline:known?v.timeline:[...(v?.timeline||[]),{type:'activity',id:data.id}]};});if(data.status==='approval'&&!activeRef.current)notify((kind==='agent'?'Agente':'Conversa')+' aguarda sua aprovação.');}
     if(event==='error'){if(external)setChatConsent('');notify(data.detail,true);}
     if(event==='done'){if(external&&data.usage_rejected)setText(text);onStats?.(data);if(data.truncated&&!external)notify('A resposta atingiu o limite de saída. Você pode continuar a geração.');}
   },external);}
   catch(e){if(external)setChatConsent('');if(action==='send'){setText(text);setItems(sentItems);}notify(e.message,true);}
   finally{try{const [history,list]=await Promise.all([currentId?api('/conversations/'+currentId):Promise.resolve([]),api(listPath)]);setMessages(history);setConversations(list);}catch(e){notify(e.message,true);}finally{sending.current=false;setBusy(false);onBusy?.(null);setLive(null);}}
 };
 const saveEdit=async()=>{if(saving)return;setSaving(true);try{
   if(editing.type==='rename')await api('/conversations/'+editing.target.id,{title:editing.value},'PATCH');
   if(editing.type==='delete'){await api('/conversations/'+editing.target.id,{},'DELETE');if(cid===editing.target.id)newConversation();}
   if(editing.type==='message'){setChatConsent('');await api('/messages/'+editing.target.id,{content:editing.value},'PATCH');setMessages(await api('/conversations/'+cid));}
   await refresh();setEditing(null);
 }catch(e){notify(e.message,true);}finally{setSaving(false);}};
 return <div className={'chat-module '+(kind==='agent'?'agent-module':'')} onDragEnter={e=>{if(e.dataTransfer.types.includes('Files')){e.preventDefault();dragDepth.current++;setDragging(true);}}} onDragOver={e=>{if(e.dataTransfer.types.includes('Files'))e.preventDefault();}} onDragLeave={e=>{if(e.dataTransfer.types.includes('Files')){dragDepth.current--;if(dragDepth.current<=0)setDragging(false);}}} onDrop={e=>{if(!e.dataTransfer.types.includes('Files'))return;e.preventDefault();dragDepth.current=0;setDragging(false);addFiles(Array.from(e.dataTransfer.files));}}>
 {dragging&&<div className="drop-overlay"><Paperclip size={36}/><strong>Solte arquivos ou imagens aqui</strong><span>Até 6 arquivos · 8 MiB por arquivo</span></div>}
 {historyHost&&createPortal(<ConversationHistory {...{conversations,cid,query,setQuery}} agent={kind==='agent'} busy={busy||items.some(i=>i.uploading)} onNew={newConversation} onSelect={selectConversation} onRename={c=>setEditing({type:'rename',target:c,value:c.title})} onDelete={c=>setEditing({type:'delete',target:c,value:''})}/>,historyHost)}
 {toolsHost&&createPortal(<div className="chat-tools"><details className="system"><summary><SlidersHorizontal size={14}/>Mensagem de sistema</summary><textarea aria-label="Mensagem de sistema" value={system} disabled={busy||historyLoading||historyError} onChange={e=>setSystem(e.target.value)} placeholder="Instruções para esta conversa (salvas ao gerar)"/></details>{cid&&<div className="export-actions"><a className="button" title="Exportar conversa em Markdown" href={'/api/conversations/'+cid+'/export?format=md'}><Download size={14}/>MD</a><a className="button" title="Exportar conversa em JSON" href={'/api/conversations/'+cid+'/export'}>JSON</a></div>}</div>,toolsHost)}
 <div className="messages" ref={messageArea} aria-live="polite" onScroll={e=>{const el=e.currentTarget;const atEnd=el.scrollHeight-el.scrollTop-el.clientHeight<70;follow.current=atEnd;setAway(!atEnd);}}><div className="message-column">{historyLoading&&<p role="status">Carregando conversa…</p>}{historyError&&<div className="history-error"><p>Não foi possível carregar a conversa.</p><button onClick={()=>setHistoryVersion(n=>n+1)}>Tentar novamente</button></div>}{messages.length===0&&!live&&!historyLoading&&!historyError&&<div className="empty-chat"><img src="/central-mark.png" alt=""/><h2>{kind==='agent'?'O que vamos construir?':'Como posso ajudar?'}</h2><p>{external?'Chat por API. Apenas texto, sem ferramentas.':engine.connected?(kind==='agent'?'Escolha seu projeto e use Build para agir ou Plan para planejar.':'Seu modelo está pronto. Adicione arquivos ou comece uma conversa.'):'Escolha um modelo local para começar a conversar.'}</p>{!external&&!engine.connected&&<div className="empty-actions"><button className="primary" onClick={onModels}>Escolher modelo</button><button onClick={onConfigure}>Configurar conexão</button></div>}<div className="suggestions">{(kind==='agent'?['Revise o projeto','Planeje uma refatoração','Crie testes']:['Explique um conceito','Revise meu código','Planeje comigo']).map(s=><button key={s} onClick={()=>{setText(s==='Explique um conceito'?'Explique de forma simples: ':s==='Revise meu código'?'Revise este código e sugira melhorias:\n\n':s==='Planeje comigo'?'Ajude-me a planejar: ':s+' ');composer.current?.focus();}}>{s}</button>)}</div></div>}
 {messages.map((m,i)=><MessageItem key={m.id} message={m} {...{notify,busy}} last={!external&&i===messages.length-1} canUndo={kind==='agent'&&agentMode==='build'&&!busy&&!otherBusy} onEdit={m=>setEditing({type:'message',target:m,value:m.content})} onRegenerate={()=>run('regenerate')} onContinue={()=>run('continue')}/>)}
 {live&&<MessageItem message={{...live,role:'assistant'}} notify={notify} busy live/>}</div></div>
 <div className="composer-area">{away&&<button className="jump-latest" aria-label="Ir para a última mensagem" onClick={()=>{follow.current=true;messageArea.current.scrollTop=messageArea.current.scrollHeight;setAway(false);}}><ArrowDown size={18}/></button>}
 {starterChat && <button type="button" onClick={onModels} title="Encontrar modelos melhores para meu computador">Qwen3.5 0.8B — Demonstração · Trocar modelo</button>}
 {starterChat && <label style={{display:'flex',alignItems:'center',gap:8,fontSize:13}} title="Anexos de documentos, internet e habilidades selecionadas já ativam as ferramentas."><input type="checkbox" style={{width:'auto'}} checked={starterTools} disabled={busy} onChange={e=>setStarterTools(e.target.checked)}/>Usar ferramentas e habilidades automáticas com o modelo inicial</label>}
 {!benchmark&&<div className="chat-mode">
   <label>Modo <select aria-label={kind==='agent'?'Processamento do agente':'Modo de processamento'} value={external?'api':'local'} disabled={checking||busy||otherBusy||!!preview} onChange={e=>changeMode(e.target.value)}>
     <option value="local">Local</option><option value="api">API</option>
   </select></label>
   {blocked&&<><span role="alert">Configuração da API alterada ou indisponível. Envio bloqueado. Escolha Local ou configure a API novamente.</span>
     <button type="button" onClick={onConfigureApi}>Configurar API</button>
     <button type="button" disabled={checking} onClick={()=>changeMode('api')}>Reler configuração</button></>}
   {external&&!blocked&&<>
     {authorized&&<button type="button" aria-label="Voltar a confirmar cada envio" disabled={checking} onClick={()=>setChatConsent('')}>Confirmar sempre</button>}
     <details><summary>Opções da API{compact?' · +1 chamada':''}</summary><div>
     {kind==='agent'&&<label>Máximo de chamadas <input type="number" min="1" max="8" style={{width:60}} value={maxCalls} disabled={busy||checking} onChange={e=>setMaxCalls(e.target.value)}/></label>}
     <label><input type="checkbox" checked={compact} disabled={busy||checking} onChange={e=>setCompact(e.target.checked)}/> Compactar histórico na API (+1 chamada)</label>
     <label><input type="checkbox" checked={includeUsage} disabled={busy||checking||!!preview}
       onChange={e=>setIncludeUsage(e.target.checked)}/> Solicitar consumo</label>
     <label>Limite estimado de tokens <input type="number" style={{width:105}} min="1" placeholder="Sem limite" disabled={busy||checking}
       value={budgets[cid||'new']||''} onChange={e=>setBudgets({...budgets,[cid||'new']:e.target.value})}/></label>
     <button type="button" disabled={busy||checking} onClick={()=>changeMode('api')}>Reler configuração</button></div></details></>}
 </div>}
 {preview&&!blocked&&<Dialog title="Confirmar envio à API" onClose={()=>setPreview(null)}>
   <p><bdi>{remote.base_url}</bdi> · {preview.model}</p>
   <p>Sairão do computador a mensagem atual, as instruções do sistema e o texto do histórico ({preview.history} mensagens), inclusive conversas locais anteriores. </p>
   {kind==='agent'&&<>
     <p><strong>Esta confirmação vale para a tarefa inteira. Poderá haver várias chamadas cobradas, até {preview.max_calls} no total.</strong></p>
     <p>O provedor receberá o conteúdo de arquivos lidos, instruções de habilidades e resultados das ferramentas. Parar interrompe o ciclo.</p>
     {access==='full'?<p role="alert"><strong>Acesso completo. Comandos e conteúdo de arquivos, inclusive sensíveis, podem ser enviados ao provedor sem nova pergunta. Em Build, o agente pode executar comandos e alterar arquivos. Conteúdo malicioso pode apagar ou vazar seus dados.</strong></p>:<p>Arquivos sensíveis do projeto exigem aprovação separada. Habilidades e recursos autorizados seguem as permissões locais.</p>}
     <p>{agentMode} · acesso {access} · internet {internet?'ligada':'desligada'} · {workspace||'Sem pasta de projeto'}</p>
   </>}
   {preview.compact&&<p role="alert"><strong>Compactação por API.</strong> O histórico textual será enviado para uma chamada adicional cobrada, incluída no limite de {preview.max_calls}. O resumo será usado apenas nesta tarefa. Os originais ficam locais.</p>}
   {preview.has_attachments&&<p role="alert"><strong>Há anexos no histórico. O conteúdo dos arquivos não será enviado à API.</strong> Trechos já copiados nas mensagens fazem parte do texto enviado.</p>}
   <p>{preview.include_usage?'Solicitar consumo ao provedor (stream_options.include_usage).':'Enviar sem stream_options. O consumo pode ficar apenas estimado.'}</p>
   <p>Estimativa inicial de {preview.estimate} tokens, incluindo reserva de {preview.reserve} para a resposta. Consumo acumulado de {preview.used} tokens, estimado quando não informado.</p>
   <p><strong>O limite de tokens é estimativo e não garante um teto de gastos.</strong> Novas chamadas e resultados de ferramentas podem ampliar o consumo. O envio pode gerar cobrança. Parar a resposta pode não impedir cobranças pelo processamento já realizado.</p>
   {scope&&!preview.compact&&<label><input type="checkbox" style={{width:'auto'}} checked={remember} onChange={e=>setRemember(e.target.checked)}/> Não perguntar de novo nesta conversa enquanto eu usar esta API. Cada mensagem poderá gerar cobrança.</label>}
   <div className="dialog-actions"><button onClick={()=>setPreview(null)}>Cancelar</button>
   <button className="primary" onClick={()=>{setChatConsent(remember&&!preview.compact?scope:'');setPreview(null);run('send',preview);}}>Confirmar envio</button></div>
 </Dialog>}
 {!external&&<ContextBudget {...{limits,memory,busy}} job={contextJob} onClear={clearMemory}/>}
 {(searchesAllowed||(internet&&access!=='full'&&(!external||kind==='agent')))&&
   <button type="button" className={'search-consent'+(searchesAllowed?' primary':'')} aria-pressed={searchesAllowed}
     aria-label="Permitir pesquisas nesta conversa" disabled={updatingGrant||(!searchesAllowed&&(historyLoading||historyError||busy||!!preview))}
     onClick={()=>searchesAllowed?changeSearch(false):setConfirmSearch(cid)}>
     {searchesAllowed?'Pesquisas sem revisão · Desativar':'Permitir pesquisas nesta conversa'}
   </button>}
 {confirmSearch===cid&&<Dialog title="Permitir pesquisas nesta conversa?" onClose={()=>setConfirmSearch(null)}>
   <p>Consultas escritas pelo modelo serão enviadas ao serviço de busca sem revisão e podem incluir dados da conversa ou dos arquivos.</p>
   <p>Vale só para pesquisas nesta conversa até você desativar ou fechar o aplicativo. Links desconhecidos continuam exigindo aprovação fora do acesso completo. Desativar não desfaz envios já iniciados.</p>
   <div className="dialog-actions"><button onClick={()=>setConfirmSearch(null)}>Cancelar</button>
     <button className="primary" disabled={updatingGrant||!internet} onClick={()=>changeSearch(true)}>Permitir</button></div>
 </Dialog>}
 <Composer external={external} {...{text,setText,items,setItems,engine,kind,agentMode,setAgentMode,access,setAccess,internet,setInternet:toggleInternet,workspace,setWorkspace,notify,extensions,skills,setSkills,onExtensions,autoSkills,setAutoSkills,automation}} inputRef={composer} busy={busy} disabled={updatingGrant||blocked||checking||!!preview||historyLoading||historyError||otherBusy} onFiles={addFiles} onSend={()=>run()}/></div>
 {editing&&<Dialog title={editing.type==='rename'?'Renomear conversa':editing.type==='delete'?'Excluir conversa':'Editar mensagem'} onClose={()=>{if(!saving)setEditing(null);}}>{editing.type==='delete'?<p>Excluir “{editing.target.title}” e suas mensagens/anexos? Esta ação não pode ser desfeita.</p>:<label className="field"><span>{editing.type==='rename'?'Título':'Conteúdo'}</span>{editing.type==='rename'?<input autoFocus maxLength={200} value={editing.value} onChange={e=>setEditing({...editing,value:e.target.value})}/>:<textarea autoFocus value={editing.value} onChange={e=>setEditing({...editing,value:e.target.value})}/>}</label>}<div className="dialog-actions"><button disabled={saving} onClick={()=>setEditing(null)}>Cancelar</button><button className={editing.type==='delete'?'danger':'primary'} disabled={saving||(editing.type==='rename'&&!editing.value.trim())} onClick={saveEdit}>{editing.type==='delete'?'Excluir conversa':'Salvar'}</button></div></Dialog>}
 </div>;
}
