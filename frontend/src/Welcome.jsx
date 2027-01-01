import React,{useEffect,useState} from 'react';
import {Monitor,Cloud,Box} from 'lucide-react';
import {Hardware,canRecommend} from './Selector';
import Dialog from './Dialog';
import {api} from './api';

export function MemoryAdvice({status,onConfigure}){
 const lowDemo=status?.profile?.max_gguf_mib < 508;
 if(!lowDemo && !(status?.free_mib < status?.required_mib))return null;
 return <section className="panel" role="status">
   <h3>Pouca memória livre para {lowDemo?'carregar o modelo de demonstração':'o Qwen Coder 1,5B'}</h3>
   <p>Feche outros programas para liberar RAM e tente novamente, ou configure uma API externa.</p>
   <p>Com a API, o texto e o histórico autorizados são enviados para fora do computador. O provedor pode fazer uma cobrança por uso. Configurar a API não ativa o envio.</p>
   {onConfigure?<button onClick={onConfigure}>Configurar API</button>:<p>Para configurar a API, abra Modelos → API.</p>}
 </section>;
}

function Comparison(){
 const [choices,setChoices]=useState(null);
 useEffect(()=>{
  let active=true;
  Promise.all([api('/chat-model/catalog'),api('/chat-model/recommendations?purpose=chat')])
   .then(([catalog,result])=>{
    if(!active)return;
    if(!catalog||catalog.version!==result.version){setChoices([]);return;}
    const labels={speed:'Velocidade',quality:'Inteligência · respostas exatas',balanced:'Equilíbrio'};
    setChoices(Object.entries(labels).flatMap(([key,label])=>{
     const model=catalog.models.find(m=>m.id===result.choices[key]);
     return model?[[label,model.name]]:[];
    }));
   }).catch(()=>{if(active)setChoices([]);});
  return ()=>{active=false;};
 },[]);
 if(!choices)return <p>Consultando o catálogo local…</p>;
 if(!choices.length)return <p>Sem medições comparáveis para este computador.</p>;
 return <section><h3>Comparação de referência · conversa</h3>
  <dl className="smart-comparison">{choices.map(([label,name])=><div key={label}><dt>{label}</dt><dd>{name}</dd></div>)}</dl>
  <small>Resultados do catálogo com contexto de 2.048 tokens. O desempenho neste computador pode variar.</small>
 </section>;
}

export default function Welcome({onFinish}){
 const [step,setStep]=useState(1);
 const [remote,setRemote]=useState(false);
 const [status,setStatus]=useState(null);
 const [error,setError]=useState('');
 useEffect(()=>{
   let active=true;
   api('/chat-model/status').then(s=>{if(active)setStatus(s);})
     .catch(()=>{if(active)setError('Diagnóstico indisponível. Você pode tentar novamente em Modelos.');});
   return ()=>{active=false;};
 },[]);
 const progress=<><span>Primeiro acesso</span><span className="smart-progress" aria-live="polite">
   {[1,2,3].map(n=><i key={n} className={step>=n?'filled':''}/>)} {step} de 3</span></>;
 return <Dialog className="smart-welcome" heading={progress} title="Bem-vindo ao Central IA Studio!" onClose={()=>onFinish('chat')}>
   {step===1&&<>
     <h2>Conheça seu computador</h2>
     <p>O Studio começa no modo local. Você pode continuar sem chave de API e sem baixar outros modelos.</p>
     {status&&<Hardware info={status}/>}
     {status?.balanced?.ready&&<p><strong>Recomendado para 8 GB · Qwen3.5 2B</strong> · Download opcional</p>}
     <Comparison/>
     <MemoryAdvice status={status} onConfigure={()=>onFinish('api')}/>
     <div className="smart-links">
       <button onClick={()=>onFinish('catalog')}>Explorar todos os modelos</button>
       <button onClick={()=>onFinish('import')}>Importar meu próprio modelo</button>
     </div>
   </>}
   {step===2&&<>
     <h2>Como você quer usar o Studio?</h2>
     <p>Você pode mudar essa escolha depois.</p>
     <div className="smart-option">
       <label>
         <input type="radio" name="processing" aria-label="Neste computador" checked={!remote} onChange={()=>setRemote(false)}/>
         <Monitor/><span><strong>Neste computador</strong> {(status?.balanced?.ready||canRecommend(status))&&<b>Recomendado</b>}
         <small>Converse offline. Suas mensagens ficam no computador.</small></span>
       </label>
       {status?.balanced&&<p>{status.balanced.ready?'Recomendado para 8 GB · Qwen3.5 2B. Escolha em Trocar modelo.':'Qwen3.5 2B é opcional para 8 GB. Deixe '+status.balanced.required_mib+' MiB livres antes de usar.'}</p>}
       <div className="smart-installed"><Box/> Qwen3.5 0.8B
         <span>{status?.starter_present?'✓ Já instalado':'Integrado ao instalador'}</span>
         <button onClick={()=>onFinish('suggest')}>Trocar modelo</button>
       </div>
     </div>
     <div className="smart-option"><label>
       <input type="radio" name="processing" aria-label="Usar uma API" checked={remote} onChange={()=>setRemote(true)}/>
       <Cloud/><span><strong>Usar uma API</strong>
       <small>Requer internet e chave de API. O provedor recebe as mensagens e pode cobrar pelo uso.</small></span>
     </label></div>
     {status&&<details className="smart-info"><summary>Ver detalhes do computador</summary><Hardware info={status}/></details>}
   </>}
   {step===3&&<>
     <h2>{remote?'Configure seu provedor':'Comece uma conversa local'}</h2>
     <p>{remote?'A configuração não ativa o envio. Escolha API no chat para usar o provedor. O texto e o histórico autorizados poderão sair do computador e gerar cobranças.':'O modelo integrado é pequeno e pode errar em tarefas complexas. Perfis personalizados serão preservados.'}</p>
     {!remote&&<button onClick={()=>onFinish('suggest')}>Ver modelos recomendados</button>}
   </>}
   {error&&<p role="status">{error}</p>}
   <footer>
     {step>1&&<button onClick={()=>setStep(step-1)}>Voltar</button>}
     <button className="smart-later" onClick={()=>onFinish('chat')}>{step===1?'Concluir sem baixar modelo':'Configurar depois'}</button>
     {step<3?<button className="primary" onClick={()=>setStep(step+1)}>Continuar</button>:
       <button className="primary" onClick={()=>onFinish(remote?'api':'chat')}>{remote?'Configurar API':'Experimentar agora'}</button>}
   </footer>
 </Dialog>;
}
