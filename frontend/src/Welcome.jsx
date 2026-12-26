import React,{useEffect,useState} from 'react';
import Dialog from './Dialog';
import {api} from './api';

export default function Welcome({onFinish}){
 const [status,setStatus]=useState(null);
 const [error,setError]=useState('');
 useEffect(()=>{
   let active=true;
   api('/chat-model/status').then(s=>{if(active)setStatus(s);})
     .catch(()=>{if(active)setError('Diagnóstico indisponível. Você pode tentar novamente em Modelos.');});
   return ()=>{active=false;};
 },[]);
 return <Dialog title="Bem-vindo ao Central IA Studio!" onClose={()=>onFinish('chat')}>
   <p>Experimente o chat offline com o modelo de demonstração. É um modelo pequeno e pode errar ou ter dificuldade com tarefas complexas.</p>
   <p>Você escolhe qual inteligência artificial usar. A qualidade, a velocidade e os recursos variam conforme o modelo, o motor e seu computador.</p>
   {status&&<section className="panel">
     <h3>Este computador</h3>
     <p>{status.profile.cpu||'Processador não identificado'} · {status.cores} núcleos · {status.free_mib} MiB de RAM livres</p>
     <p>{status.profile.graphics==='shared'?'A memória compartilhada da GPU já faz parte da RAM. ':''}
       {status.profile.below_minimum?'Abaixo dos 8 GB recomendados para o Desktop. ':''}
       O diagnóstico permanece no computador.</p>
   </section>}
   {error&&<p role="status">{error}</p>}
   <footer>
     <button className="primary" onClick={()=>onFinish('chat')}>Experimentar agora</button>
     <button onClick={()=>onFinish('suggest')}>Ver modelos recomendados</button>
     <button onClick={()=>onFinish('catalog')}>Explorar todos os modelos</button>
     <button onClick={()=>onFinish('import')}>Importar meu próprio modelo</button>
   </footer>
 </Dialog>;
}
