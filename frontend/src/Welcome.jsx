import React,{useEffect,useState} from 'react';
import {Monitor,Cloud,Box} from 'lucide-react';
import {Hardware} from './Selector';
import Dialog from './Dialog';
import {api} from './api';

export function MemoryAdvice({status,onConfigure}){
 const lowDemo=status?.profile?.max_gguf_mib < 508;
 if(!lowDemo && !(status?.free_mib < status?.required_mib))return null;
 return <section className="panel" role="status">
   <h3>Pouca memória livre para {lowDemo?'carregar o modelo de demonstração':'o Qwen Coder 1,5B'}</h3>
   <p>Feche outros programas para liberar RAM e tente novamente, ou configure uma API externa.</p>
   <p>Com a API, o texto e o histórico autorizados são enviados para fora do computador. O provedor pode fazer uma cobrança por uso. Configurar a API não ativa o envio.</p>
   {onConfigure?<button onClick={onConfigure}>Configurar API</button>:<p>Para configurar a API, abra Modelos → Configurar API externa.</p>}
 </section>;
}

export default function Welcome({onFinish}){
 const [remote,setRemote]=useState(false);
 const [status,setStatus]=useState(null);
 const [error,setError]=useState('');
 useEffect(()=>{
   let active=true;
   api('/chat-model/status').then(s=>{if(active)setStatus(s);})
     .catch(()=>{if(active)setError('Diagnóstico indisponível. Você pode tentar novamente em Modelos.');});
   return ()=>{active=false;};
 },[]);
 return <Dialog className="smart-welcome" title="Bem-vindo ao Central IA Studio!" onClose={()=>onFinish('chat')}>
   <h2>Como você quer usar o Studio?</h2>
   <p>Você pode mudar essa escolha depois.</p>
   <label className="smart-option">
    <input type="radio" name="processing" aria-label="Neste computador" checked={!remote} onChange={()=>setRemote(false)}/>
    <Monitor/><span><strong>Neste computador</strong> <b>{status?.profile?.max_gguf_mib>=508&&!status.profile.unconfirmed_cpu?.length?'Recomendado':'Local'}</b>
    <small>Converse offline. Suas mensagens ficam no computador.</small>
    <small><Box size={16}/> Qwen3.5 0.8B · modelo integrado no instalador</small></span>
   </label>
   <label className="smart-option">
    <input type="radio" name="processing" aria-label="Usar uma API" checked={remote} onChange={()=>setRemote(true)}/>
    <Cloud/><span><strong>Usar uma API</strong>
    <small>Requer internet e chave de API. O provedor recebe as mensagens e pode cobrar pelo uso.</small></span>
   </label>
   <button className="smart-change" onClick={()=>onFinish('suggest')}>Trocar modelo</button>
   <details><summary>Sobre os modelos</summary><p>Experimente o chat offline com o modelo de demonstração. É um modelo pequeno e pode errar ou ter dificuldade com tarefas complexas.</p>
   <p>Você escolhe qual inteligência artificial usar. A qualidade, a velocidade e os recursos variam conforme o modelo, o motor e seu computador.</p></details>
   {status&&<Hardware info={status}>
     <h3>Este computador</h3>
     <p>{status.profile.cpu||'Processador não identificado'} · {status.cores} núcleos · {status.free_mib} MiB de RAM livres</p>
     <p>{status.profile.graphics==='shared'?'A memória compartilhada da GPU já faz parte da RAM. ':''}
       {status.profile.below_minimum?'Abaixo dos 8 GB recomendados para o Desktop. ':''}
       O diagnóstico permanece no computador.</p>
   </Hardware>}
   <MemoryAdvice status={status} onConfigure={()=>onFinish('api')}/>
   <p>O modo Local é o padrão. Você pode concluir sem chave de API e sem baixar modelos adicionais.</p>
   {error&&<p role="status">{error}</p>}
   <footer>
     <button className="primary" onClick={()=>onFinish(remote?'api':'chat')}>Continuar</button>
     <button onClick={()=>onFinish('chat')}>Configurar depois</button>
   </footer>
   <div className="smart-links">
     <button onClick={()=>onFinish('chat')}>Experimentar agora</button>
     <button onClick={()=>onFinish('chat')}>Concluir sem baixar modelo</button>

     <button onClick={()=>onFinish('catalog')}>Explorar todos os modelos</button>
     <button onClick={()=>onFinish('import')}>Importar meu próprio modelo</button>
   </div>
 </Dialog>;
}
