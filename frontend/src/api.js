let token = '';
export async function api(path, data, method='POST') {
  const res=await fetch('/api'+path, data===undefined ? {} : {method,headers:{'Content-Type':'application/json','X-Central-Token':token},body:JSON.stringify(data)});
  if(!res.ok) {let e=await res.json().catch(()=>({detail:res.statusText})); throw Error(typeof e.detail==='string'?e.detail:JSON.stringify(e.detail));}
  return res.json();
}
export async function bootstrap(){const b=await api('/bootstrap');token=b.token;return b;}
export async function generate(data,onEvent,external=false){
  const res=await fetch(external?'/api/chat-api/send':'/api/generate',{method:'POST',headers:{'Content-Type':'application/json','X-Central-Token':token},body:JSON.stringify(data)});
  if(!res.ok){const e=await res.json();throw Error(e.detail||'Falha na geração');}
  const reader=res.body.getReader(), decoder=new TextDecoder();let buffer='';
  function parse(block){let kind='message',parts=[];for(const line of block.split('\n')){if(line.startsWith('event:'))kind=line.slice(6).trim();if(line.startsWith('data:'))parts.push(line.slice(5).trimStart());}if(parts.length)onEvent(kind,JSON.parse(parts.join('\n')));}
  while(true){const {done,value}=await reader.read();buffer+=decoder.decode(value||new Uint8Array(),{stream:!done}).replaceAll('\r\n','\n');let end;while((end=buffer.indexOf('\n\n'))>=0){parse(buffer.slice(0,end));buffer=buffer.slice(end+2);}if(done)break;}
}
export function download(name, value, type='application/json'){const a=document.createElement('a'),url=URL.createObjectURL(new Blob([typeof value==='string'?value:JSON.stringify(value,null,2)],{type}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
export const bytes=n=>n==null?'Não disponível':(n/1024**3).toFixed(2)+' GB';

export async function uploadFile(file,knowledge=null){
 // Send bounded bytes directly. WebView2 may defer reading file-backed blobs
 // until after React clears the file input.
 if(!file.size || file.size>8*1024*1024)throw Error('Cada arquivo deve ter entre 1 byte e 8 MiB.');
 const body=await file.arrayBuffer();
 const dest=knowledge?'/api/knowledge/'+encodeURIComponent(knowledge.id)+'/files?'+new URLSearchParams(knowledge.params)+'&':'/api/attachments?';
 const res=await fetch(dest+'name='+encodeURIComponent(file.name),{method:'POST',headers:{'Content-Type':'application/octet-stream','X-Central-Token':token},body});
 if(!res.ok){const error=await res.json().catch(()=>({detail:res.statusText}));throw Error(error.detail||'Não foi possível anexar o arquivo.');}
 return res.json();
}

export async function exportOriginal(space,file){
 const res=await fetch('/api/knowledge/'+encodeURIComponent(space)+'/files/'+encodeURIComponent(file.id)+'/export',
   {method:'POST',headers:{'X-Central-Token':token}});
 if(!res.ok)throw Error('Não foi possível exportar o arquivo.');
 const url=URL.createObjectURL(await res.blob()),a=document.createElement('a');
 a.href=url;a.download=file.name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}

export async function importExtension(file,previewOnly=true,digest=''){
 const res=await fetch('/api/extensions/import?name='+encodeURIComponent(file.name)+'&confirm='+(!previewOnly),{method:'POST',headers:{'Content-Type':'application/octet-stream','X-Central-Token':token,'X-Import-Digest':digest},body:file});
 const data=await res.json();if(!res.ok)throw Error(data.detail||'Não foi possível importar o pacote.');return data;
}
