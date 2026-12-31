import React from 'react';
import {Monitor, MessageSquare, Code2, Layers, CheckCircle2, Download, Lock} from 'lucide-react';
import './selector.css';

export const tiers = [
  [4,'Ultra leve',1], [8,'Forte e leve',4], [16,'Equilibrado',10],
  [32,'Forte e pesado',24], [64,'Máxima inteligência',50]
];

export function canRecommend(info) {
 return Boolean(info?.starter_present && info.profile.max_gguf_mib>=508 &&
   !info.profile.unconfirmed_cpu?.length && !info.profile.below_minimum);
}

export function Hardware({info,children}) {
 const hw=info.profile, summary=info.selector;
 const tier=tiers.find(([id])=>id===summary?.category);
 return <details className="smart-hardware">
  <summary><Monitor size={20}/><span>{hw.cpu||'CPU não identificada'} · {summary?.total_mib ?
    (summary.total_mib/1024).toLocaleString('pt-BR',{maximumFractionDigits:1})+' GiB utilizáveis' : 'RAM desconhecida'}
    {summary?.gpu_names?.length>0 && ' · '+summary.gpu_names.join(', ')}
    {tier && <small>{tier[1]} · {info.free_mib} MiB livres</small>}</span><u>Ver detalhes</u></summary>
  <p>{summary?.system} {summary?.architecture} · {info.cores} núcleos · {summary?.logical||'?'} threads · {info.dedicated_mib} MiB de vídeo dedicados</p>
  <p>A categoria é uma estimativa. A memória compartilhada já faz parte da RAM. O diagnóstico permanece neste computador.</p>
  {children}
 </details>;
}

export function Picks({info,models,choose,coder,details}) {
 const starter=models.find(m=>m.path===info.starter_path&&m.size===info.starter_size&&!m.projector);
 const recommended=starter&&canRecommend(info);
 return <>
 <div className="smart-grid">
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
 <p className="smart-note"><Lock size={16}/> Os dois modelos funcionam offline após a instalação.</p>
 </>;
}
