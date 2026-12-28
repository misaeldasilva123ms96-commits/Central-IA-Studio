import React, {useEffect, useRef, useState} from 'react';
import {api} from './api';
import Dialog from './Dialog';

const initial = {base_url:'', model:'', max_output:512, context:4096};
const results = {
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
  useEffect(()=>{if(startOpen)run('status');},[startOpen]);
  const dirty = hasKey || !saved || Object.keys(initial).some(k=>form[k]!==saved[k]);
  const edit = (name,value) => {
    setForm(old=>({...old,[name]:value}));
    setMessage('');
    setAlternative(false);
    if(name==='base_url') {
      key.current.value='';
      setHasKey(false);
    }
  };

  async function run(action) {
    if(busy) return;
    setBusy(true);
    setMessage('');
    setDialog('');
    try {
      let data={};
      if(action==='save') {
        data={...form,key:key.current.value};
        key.current.value='';
        setHasKey(false);
      }
      if(action==='remove') data={revision:saved.revision};
      if(action==='test') data={revision:saved.revision,confirmed:true,tools,parameter};
      const res=await api('/provider/'+action,data);
      if(action==='save'||action==='remove')onVaultChange?.(res);
      if(action==='test') {
        setAlternative(res.code==='limit_rejected');
        if(res.parameter) setSaved({...saved,parameter:res.parameter});
        setMessage((results[res.code] || results.incompatible)+(res.model?' Modelo retornado: '+res.model:''));
        return;
      }
      setAlternative(false);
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

  return <div className="panel">
    <h3>API externa opcional</h3>
    <p>Cada abertura começa em Local. Selecione API na conversa ou no agente e confirme o envio. Não é necessário baixar um modelo local.</p>
    <button disabled={busy} aria-expanded={open} onClick={()=>{
      if(!open) run('status');
      setOpen(!open);
      setHasKey(false);
    }}>{open?'Fechar configuração da API':'Configurar API externa'}</button>
    {open && <>
      <p>Uma configuração por usuário do Windows, compartilhada entre instalações. O Gerenciador de Credenciais guarda a chave e os limites fora dos backups do Studio.</p>
      <label className="field">Endereço base HTTPS
        <input disabled={busy} autoComplete="off" spellCheck={false} placeholder="https://api.exemplo.com/v1"
          value={form.base_url} onChange={e=>edit('base_url',e.target.value)}/>
      </label>
      <label className="field">Chave de API
        <input type="password" ref={key} disabled={busy} autoComplete="off" spellCheck={false}
          placeholder={saved && saved.base_url===form.base_url?'Deixe em branco para manter a chave':'Informe a chave deste endereço'}
          onChange={e=>{setHasKey(Boolean(e.target.value));setMessage('');}}/>
      </label>
      <label className="field">Identificador do modelo
        <input disabled={busy} autoComplete="off" value={form.model} onChange={e=>edit('model',e.target.value)}/>
      </label>
      {[['max_output','Tokens por resposta'],['context','Contexto em tokens']].map(([field,label])=>
        <label key={field} className="field">{label}
          <input disabled={busy} type="number" min={field==='context'?128:1} value={form[field]}
            onChange={e=>edit(field,e.target.value===''?'':Number(e.target.value))}/>
        </label>)}
      <p>Use os limites documentados pelo provedor. Ao editar o endereço, digite a chave novamente.</p>
      <button disabled={busy || !form.base_url || !form.model || (!hasKey && saved?.base_url!==form.base_url)}
        onClick={()=>run('save')}>Salvar no cofre</button>
      <button disabled={busy || dirty} onClick={()=>{if(!alternative) setTools(true);setDialog('test');}}>{alternative?'Tentar max_completion_tokens':'Testar conexão da API'}</button>
      <button disabled={busy || !saved} onClick={()=>setDialog('remove')}>Remover credencial</button>
      <p role="status">{busy?'Aguarde…':message}</p>
    </>}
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
