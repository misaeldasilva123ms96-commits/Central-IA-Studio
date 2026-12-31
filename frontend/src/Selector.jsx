import React from 'react';
import {Monitor, MessageSquare, Code2, Layers, CheckCircle2, Download, Lock} from 'lucide-react';
import './selector.css';

export const tiers = [
  [8,'Essencial',4,'0,5–3B'], [16,'Intermediário',10,'1,5–8B'],
  [32,'Avançado',24,'7–20B'], [64,'Profissional',50,'14–40B'], [128,'Especialista',96,'30–70B+']
];

export function canRecommend(info) {
 return Boolean(info?.starter_present && info.profile.max_gguf_mib>=508 &&
   !info.profile.unconfirmed_cpu?.length && !info.profile.below_minimum);
}

export function Hardware({info,children}) {
 const hw=info.profile, summary=info.selector;
 const tier=tiers.find(([id])=>id===summary?.band);
 return <details className="smart-hardware">
  <summary><Monitor size={20}/><span>{hw.cpu||'CPU não identificada'} · {summary?.total_mib ?
    (summary.total_mib/1024).toLocaleString('pt-BR',{maximumFractionDigits:1})+' GiB utilizáveis' : 'RAM desconhecida'}
    {summary?.gpu_names?.length>0 && ' · '+summary.gpu_names.join(', ')}
    {tier && <small>{tier[1]} · {tier[3]} · {info.free_mib} MiB livres</small>}</span><u>Ver detalhes</u></summary>
  <p>{summary?.system} {summary?.architecture} · {info.cores} núcleos · {summary?.logical||'?'} threads · {info.dedicated_mib} MiB de vídeo dedicados</p>
  <p>A categoria é uma estimativa. A memória compartilhada já faz parte da RAM. O diagnóstico permanece neste computador.</p>
  {children}
 </details>;
}

const purposes=[
 ['balanced','Equilíbrio'],['quality','Respostas exatas'],['speed','Velocidade'],
 ['portuguese','Português'],['code','Programação'],['reasoning','Lógica'],
 ['memory','Menor consumo'],['tools','Ferramentas']
];

export function Pilot({info}){
 const [goal,setGoal]=React.useState('balanced');
 const row=info.measurements?.[info.pilot?.[goal]];
 if(!info.measurements)return null;
 return <details className="smart-explain">
  <summary>Comparar modelos por finalidade</summary>
  <label className="field">Prioridade do comparativo
   <select value={goal} onChange={e=>setGoal(e.target.value)}>
    {purposes.map(([id,name])=><option key={id} value={id}>{name}</option>)}
   </select>
  </label>
  <div aria-live="polite">{row?<><strong>{row.name} · Q4_K_M</strong>
   <p>{row.quality}/100 respostas exatas · {row.speed.toLocaleString('pt-BR')} tokens/s · pico do motor {row.peak} MiB</p>
   <p>Português {row.portuguese}/15 · Programação {row.code}/25 · Lógica {row.reasoning}/20</p>
   <small>Referência no Dell i5-7200U · CPU · 2 threads · contexto 2.048 · saída 96. O desempenho pode variar. A escolha não ativa nem baixa modelos.</small>
   </>:<p>{goal==='tools'?'As tarefas de texto não comprovam chamadas de ferramentas. Aguardando validação.':'Nenhum resultado positivo com margem de memória e CPU confirmadas.'}</p>}</div>
  <details><summary>Experimentais · arquiteturas especiais</summary><p>Loyal 6GB e Bonsai 27B exigem validação do motor e da memória. Sem recomendação automática ou download nesta etapa.</p></details>
 </details>;
}

export function Picks({info,models,choose,coder,details,selectBalanced,downloading}) {
 const starter=models.find(m=>m.path===info.starter_path&&m.size===info.starter_size&&!m.projector);
 const balanced=info.balanced;
 const candidate=balanced&&models.some(m=>!m.projector&&m.size===balanced.size);
 const recommended=!balanced?.ready&&starter&&canRecommend(info);
 return <>
 <div className="smart-grid">
  {balanced&&<article className={balanced.ready?'highlight':''}>
   <header><MessageSquare/><h3>Qwen3.5 2B<small>Conversas e escrita</small></h3>
    {balanced.ready&&<b>Recomendado para 8 GB</b>}</header>
   <p>Para conversas e instruções mais detalhadas. Use contexto de 2.048 tokens e duas threads.</p>
   <span><Layers/> {balanced.ready?'Memória disponível para o perfil de 8 GB':'Para usar com folga, deixe '+balanced.required_mib+' MiB livres. Prefira o integrado por enquanto.'}</span>
   <div>{candidate&&<button disabled={downloading} onClick={()=>selectBalanced(true)}>Verificar e selecionar 2B local</button>}
   <button disabled={downloading} onClick={()=>{
    if(window.confirm('Baixar Qwen3.5 2B do Hugging Face (bartowski, 1,40 GB) e aceitar Apache 2.0? O SHA-256 será verificado.'))selectBalanced(false);
   }}>Baixar Qwen3.5 2B</button>
   <details><summary>Detalhes</summary>Q4_K_M · 1,40 GB · Apache 2.0 · bartowski. A seleção não inicia o motor.</details></div>
  </article>}
  <article className={recommended?'highlight':''}>
   <header><MessageSquare/><h3>Qwen3.5 0.8B<small>Conversas e escrita</small></h3>
    {recommended&&<b>Recomendado</b>}</header>
   <p>Para tirar dúvidas, resumir textos e escrever em português.</p>
   <span><Layers/> Baixo consumo de memória</span>
   <span>{starter?<><CheckCircle2/> Já instalado</>:'Não localizado na biblioteca'}</span>
   <div>{starter&&<button className="primary" onClick={()=>choose(starter)}>Usar modelo</button>}
   <details><summary>Detalhes</summary>Q4_K_M · 508 MiB. Modelo pequeno, pode errar em tarefas complexas. A seleção não inicia o motor.</details></div>
  </article>
  <article>
   <header><Code2/><h3>Qwen2.5 Coder 1.5B<small>Programação</small></h3></header>
   <p>Para criar, explicar e corrigir código.</p>
   <span><Layers/> Consumo moderado de memória</span>
   <span>{coder?<><CheckCircle2/> Encontrado na biblioteca</>:<><Download/> Download opcional</>}</span>
   <div>{details}</div>
  </article>
 </div>
 <p className="smart-note"><Lock size={16}/> Os modelos funcionam offline após a instalação.</p>
 </>;
}
