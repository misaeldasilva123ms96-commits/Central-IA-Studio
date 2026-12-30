import React, {useEffect, useRef, useState} from 'react';
import {api} from './api';
import Dialog from './Dialog';

const defaults = {max_output:512, context:4096};
const autoDefaults = defaults;
const initial = {base_url:'', model:'', ...autoDefaults};
const presets = {
  OpenRouter:'https://openrouter.ai/api/v1',
  OpenAI:'https://api.openai.com/v1',
  Groq:'https://api.groq.com/openai/v1',
  DeepSeek:'https://api.deepseek.com',
};
const presetFor = url => Object.keys(presets).find(name=>presets[name]===url) || 'Personalizado';
const results = {
  no_catalog:'O provedor não retornou uma lista compatível. Digite o identificador manualmente.',
  truncated:'Teste inconclusivo. A resposta foi cortada pelo limite de tokens.',
  balance:'Saldo insuficiente no provedor (HTTP 402).',
  limit_rejected:'O provedor recusou max_tokens. Você pode tentar max_completion_tokens com nova confirmação.',
  supported:'O modelo retornou a chamada de teste.',
  plain:'O provedor respondeu ao teste simples. Ferramentas não verificadas.',
  inconclusive:'O modelo respondeu, mas o suporte a ferramentas ficou inconclusivo.',
  unsupported:'O provedor rejeitou o uso de ferramentas. Você pode testar sem ferramentas.',
  auth:'Autenticação recusada. Confira a chave.',
  permission:'Permissão insuficiente para esta operação.',
  quota:'O provedor informou saldo ou cota insuficiente.',
  rate:'Limite de requisições atingido. Aguarde antes de tentar novamente.',
  model:'Modelo não encontrado. Confira o identificador.',
  temporary:'Serviço temporariamente indisponível. O suporte a ferramentas não foi determinado.',
  timeout:'Tempo de conexão esgotado.',
  connection:'Não foi possível conectar ao provedor.',
  blocked:'Destino bloqueado. Use um endereço público.',
  tls:'Falha na conexão TLS. Confira o certificado e o endereço.',
  redirect:'Redirecionamento bloqueado. Confira o endereço base.',
  incompatible:'Resposta incompatível. Confira o endereço base e o modelo.',
};

export default function ApiSettings({startOpen=false,onVaultChange}) {
  const [open,setOpen] = useState(startOpen);
  const [saved,setSaved] = useState(null);
  const [form,setForm] = useState(initial);
  const [alternative,setAlternative] = useState(false);
  const parameter = alternative ? 'max_completion_tokens' : saved?.parameter;
  const [busy,setBusy] = useState(false);
  const [message,setMessage] = useState('');
  const [dialog,setDialog] = useState('');
  const [tools,setTools] = useState(true);
  const [hasKey,setHasKey] = useState(false);
  const key = useRef(null);
  const [preset,setPreset] = useState('Personalizado');
  const [models,setModels] = useState([]);
  const [limits,setLimits] = useState({});
  const [tokenMode,setTokenMode] = useState('auto');
  const [freeOnly,setFreeOnly] = useState(false);
  const [filter,setFilter] = useState('');
  const visible = models.filter(m=>(!freeOnly||m.endsWith(':free')||m==='openrouter/free')&&m.toLowerCase().includes(filter.trim().toLowerCase()));
  const clearList = ()=>{setModels([]);setLimits({});setFilter('');setFreeOnly(false);};
  const automatic = (id,table=limits)=>{
    const entry=Object.hasOwn(table,id)?table[id]:null;
    const context=Number.isInteger(entry?.context)&&entry.context>=128?entry.context:defaults.context;
    const output=Number.isInteger(entry?.max_output)&&entry.max_output>0?entry.max_output:defaults.max_output;
    return {context,max_output:Math.min(output,Math.floor(context/4))};
  };
  const knownContext=Object.hasOwn(limits,form.model)&&Number.isInteger(limits[form.model]?.context);
  const validTokens=Number.isInteger(form.max_output)&&form.max_output>0&&form.max_output<=524288&&
    Number.isInteger(form.context)&&form.context>=128&&form.context<=2097152&&form.max_output<form.context;
  const chooseTokens = mode=>{
    setTokenMode(mode);
    if(mode!=='manual')setForm(old=>({...old,...(mode==='auto'?automatic(old.model):defaults)}));
    setMessage('');
  };
  const changeProvider = (name,url) => {
    setPreset(name);
    setForm({...initial,base_url:url});
    setTokenMode('auto');
    key.current.value='';
    setHasKey(false);
    clearList();
    setAlternative(false);
    setMessage('');
  };
  const keyChanged = e=>{
    const value=e.target.value.trim();
    if(!form.base_url && value.startsWith('sk-or-v1-')){
      setPreset('OpenRouter');
      setForm(old=>({...old,base_url:presets.OpenRouter,model:''}));
    }
    setHasKey(Boolean(value));
    clearList();
    setMessage('');
  };
  const panel=useRef(null);
  useEffect(()=>{
    if(startOpen){
      setOpen(true);
      run('status');
      panel.current?.scrollIntoView({block:'start'});
    }
  },[startOpen]);
  const dirty = hasKey || !saved || tokenMode!==saved.token_mode || Object.keys(initial).some(k=>form[k]!==saved[k]);
  const edit = (name,value) => {
    setForm(old=>({...old,[name]:value,...(name==='model'&&tokenMode==='auto'?automatic(value):{})}));
    setMessage('');
    setAlternative(false);
  };

  async function run(action) {
    if(busy) return;
    setBusy(true);
    setMessage('');
    setDialog('');
    try {
      let data={};
      if(action==='save') {
        data={...form,token_mode:tokenMode,key:key.current.value.trim()};
        key.current.value='';
        setHasKey(false);
      }
      if(action==='models') data={base_url:form.base_url,key:key.current.value.trim(),revision:saved?.revision??null,confirmed:true};
      if(action==='remove') data={revision:saved.revision};
      if(action==='test') data={revision:saved.revision,confirmed:true,tools,parameter};
      const res=await api('/provider/'+action,data);
      if(action==='models'){
        clearList();
        if(res.code==='ok'){
          setModels(res.models);
          setLimits(res.limits||{});
          if(tokenMode==='auto'&&form.model)setForm(old=>({...old,...automatic(old.model,res.limits||{})}));
          setMessage(res.models.length+' modelos encontrados. A disponibilidade depende da conta e do tipo de solicitação.');
        }else setMessage(results[res.code]||results.no_catalog);
        return;
      }
      if(action==='save'||action==='remove')onVaultChange?.(res);
      if(action==='test') {
        setAlternative(res.code==='limit_rejected');
        if(res.parameter) setSaved({...saved,parameter:res.parameter});
        setMessage((results[res.code] || results.incompatible)+(res.model?' Modelo retornado: '+res.model:''));
        return;
      }
      setAlternative(false);
      if(action!=='save'){
        clearList();
        setTokenMode(res.configured?res.token_mode:'auto');
      }
      setPreset(presetFor(res.base_url));
      setSaved(res.configured ? res : null);
      setForm(res.configured ? {
        base_url:res.base_url, model:res.model, max_output:res.max_output, context:res.context
      } : initial);
      if(action==='save') setMessage('Configuração salva no cofre. Selecione API ou releia a configuração para usá-la.');
      if(action==='remove') {
        key.current.value='';
        setHasKey(false);
        setMessage('Credencial removida.');
      }
    } catch(error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  return <div className="panel" ref={panel}>
    <h3>API externa opcional</h3>
    <p>Cada abertura começa em Local. Selecione API na conversa ou no agente e confirme o envio. Não é necessário baixar um modelo local.</p>
    <button disabled={busy} aria-expanded={open} onClick={()=>{
      if(!open) run('status');
      if(open)clearList();
      setOpen(!open);
      setHasKey(false);
    }}>{open?'Fechar configuração da API':'Configurar API externa'}</button>
    {open && <>
      <p>Uma configuração por usuário do Windows, compartilhada entre instalações. O Gerenciador de Credenciais guarda a chave e os limites fora dos backups do Studio.</p>
      <label className="field">Provedor de API
        <select aria-label="Provedor de API" disabled={busy} value={preset} onChange={e=>changeProvider(e.target.value,presets[e.target.value]||'')}>
          <option>Personalizado</option>
          {Object.keys(presets).map(name=><option key={name}>{name}</option>)}
        </select>
      </label>
      <label className="field">Endereço base HTTPS
        <input disabled={busy} autoComplete="off" spellCheck={false} placeholder="https://api.exemplo.com/v1"
          readOnly={preset!=='Personalizado'} value={form.base_url} onChange={e=>changeProvider('Personalizado',e.target.value.trim())}/>
      </label>
      <label className="field">Chave de API
        <input type="password" ref={key} disabled={busy} autoComplete="off" spellCheck={false}
          placeholder={saved && saved.base_url===form.base_url?'Deixe em branco para manter a chave':'Informe a chave deste endereço'}
          onChange={keyChanged}/>
      </label>
      <button type="button" disabled={busy||!form.base_url||(!hasKey&&saved?.base_url!==form.base_url)}
        onClick={()=>setDialog('models')}>Carregar modelos</button>
      {models.length>0 && <>
        <label className="field">Filtrar modelos
          <input type="search" disabled={busy} value={filter} placeholder={preset==='OpenRouter'?'Nome ou :free':'Nome do modelo'}
            onChange={e=>setFilter(e.target.value)}/>
        </label>
        {preset==='OpenRouter'&&<label><input type="checkbox" style={{width:'auto'}} checked={freeOnly}
          onChange={e=>setFreeOnly(e.target.checked)}/> Mostrar apenas :free e openrouter/free</label>}
        <label className="field">Modelos do provedor
          <select aria-label="Modelos do provedor" disabled={busy||!visible.length} value={visible.includes(form.model)?form.model:''}
            onChange={e=>edit('model',e.target.value)}>
            <option disabled value="">{visible.length?'Escolha entre '+visible.length+' modelos':'Nenhum resultado'}</option>
            {visible.map(id=><option key={id} value={id}>{id}</option>)}
          </select>
        </label>
      </>}
      <label className="field">Identificador do modelo
        <input disabled={busy} autoComplete="off" value={form.model} onChange={e=>edit('model',e.target.value)}/>
      </label>
      <label className="field">Ajuste de tokens
        <select aria-label="Ajuste de tokens" disabled={busy} value={tokenMode} onChange={e=>chooseTokens(e.target.value)}>
          <option value="auto">Automático pelo modelo</option>
          <option value="default">Padrão · 512 / 4.096</option>
          <option value="manual">Manual</option>
        </select>
      </label>
      {tokenMode==='auto'&&<p>{knownContext
        ?'Sugestão do Studio com base no catálogo. Reserva de até 2.048 tokens por resposta. Limites ausentes usam valores conservadores.'
        :'Contexto não informado ou catálogo não carregado. Os valores exibidos são limites locais, não a capacidade confirmada do modelo. Escolha Manual para ajustá-los.'}</p>}
      {form.max_output<1024&&form.context>=4096&&<button type="button" disabled={busy} onClick={()=>{
        setTokenMode('manual');
        setForm(old=>({...old,max_output:Math.min(1024,automatic(old.model).max_output)}));
      }}>Ampliar resposta até 1.024 tokens</button>}
      {[['max_output','Tokens por resposta'],['context','Contexto em tokens']].map(([field,label])=>
        <label key={field} className="field">{label}
          <input disabled={busy} readOnly={tokenMode!=='manual'} type="number" min={field==='context'?128:1} value={form[field]}
            onChange={e=>edit(field,e.target.value===''?'':Number(e.target.value))}/>
        </label>)}
      <p>Selecione na lista ou digite o identificador manualmente. Salvar substitui a configuração anterior.</p>
      <p>Use os limites documentados pelo provedor. Ao editar o endereço, digite a chave novamente.</p>
      <button disabled={busy || !validTokens || !form.base_url || !form.model || (!hasKey && saved?.base_url!==form.base_url)}
        onClick={()=>run('save')}>Salvar no cofre</button>
      <button disabled={busy || dirty} onClick={()=>{if(!alternative) setTools(true);setDialog('test');}}>{alternative?'Tentar max_completion_tokens':'Testar conexão da API'}</button>
      <button disabled={busy || !saved} onClick={()=>setDialog('remove')}>Remover credencial</button>
      <p role="status">{busy?'Aguarde…':message}</p>
    </>}
    {dialog==='models' && <Dialog title="Consultar catálogo de modelos" onClose={()=>setDialog('')}>
      <p>A chave será enviada apenas para autenticar a consulta em <bdi>{form.base_url.replace(/\/+$/,'')}{form.base_url.replace(/\/+$/,'')===presets.OpenRouter?'/models/user':'/models'}</bdi>.</p>
      <p>Não envia conversas ou arquivos, não gera respostas e não salva a chave.</p>
      <div className="dialog-actions"><button onClick={()=>setDialog('')}>Cancelar</button>
        <button className="primary" onClick={()=>run('models')}>Consultar modelos</button></div>
    </Dialog>}
    {dialog==='test' && <Dialog title="Confirmar teste da API" onClose={()=>setDialog('')}>
      <p>Destino: <bdi>{saved.base_url}/chat/completions</bdi></p>
      <p>Modelo: <bdi>{saved.model}</bdi></p>
      <p>O provedor receberá a chave para autenticação, o modelo e uma mensagem fixa. O teste pode gerar cobrança, mesmo se for interrompido. Limite solicitado de {Math.min(128,saved.max_output)} tokens de resposta com <code>{parameter}</code>.</p>
      <p>O uso de uma API pode enviar mensagens, anexos e conteúdo autorizado para fora do computador. Este teste não envia conversas ou arquivos e não autoriza outras operações.</p>
      <label><input type="checkbox" checked={tools} onChange={e=>setTools(e.target.checked)}/> Verificar ferramentas com uma função fictícia, sem executá-la</label>
      <div className="dialog-actions"><button onClick={()=>setDialog('')}>Cancelar</button>
        <button className="primary" onClick={()=>run('test')}>Confirmar teste</button></div>
    </Dialog>}
    {dialog==='remove' && <Dialog title="Remover configuração da API" onClose={()=>setDialog('')}>
      <p>Remover do cofre a chave e a configuração de <bdi>{saved.base_url}</bdi>? Para revogar a chave no provedor, use o painel dele.</p>
      <div className="dialog-actions"><button onClick={()=>setDialog('')}>Cancelar</button>
        <button onClick={()=>run('remove')}>Confirmar remoção</button></div>
    </Dialog>}
  </div>;
}
