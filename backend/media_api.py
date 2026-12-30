"""Studio routes use the application's existing Host, Origin and CSRF guards."""
import asyncio,csv,io,json,os,re,tempfile,zipfile
from pathlib import Path
from typing import Literal
from fastapi import APIRouter,HTTPException,Query
from fastapi.responses import FileResponse,Response
from pydantic import BaseModel,ConfigDict,Field
from starlette.responses import StreamingResponse


from .providers import InferenceProvider
from .media_config import MediaConfig
from .media_domain import MediaParameters
from .media_service import MediaService
from .media_store import safe_output
from .domain import Profile

class FrameDownload(StreamingResponse):
    def __init__(self, file, aid):
        self.file=file
        size=file.tell()
        file.seek(0)
        super().__init__(iter(lambda:file.read(256*1024),b''),media_type='application/zip',
                         headers={'Content-Disposition':f'attachment; filename="quadros-{aid}.zip"',
                                  'Content-Length':str(size)})

    async def __call__(self,scope,receive,send):
        try:
            await super().__call__(scope,receive,send)
        finally:
            self.file.close()

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid')
class Confirm(Strict):
    confirmed:Literal[True]
class SettingsInput(Confirm):
    config:MediaConfig
class InstallInput(Confirm):
    model_id:str=Field(max_length=160)
    accept_license:Literal[True]
    directory:str|None=Field(None,max_length=4096)
    verify_only:bool=False
    selection:dict[str,str]|None=Field(None,max_length=16)
class GenerateInput(Confirm):
    model_id:str=Field(max_length=160)
    parameters:MediaParameters=Field(default_factory=MediaParameters)
    experimental:Literal[True]
    unload_text:bool=False
    auto_memory:bool=False
    allow_external_overlap:bool=False
    purpose:Literal['generation','diagnostic']='generation'
class ExportInput(Confirm):
    format:Literal['mp4','gif','webm','png','jpg','frames']='mp4'
class RemoveInput(Confirm):
    delete_files:bool=True
class AssetInput(Strict):
    title:str|None=Field(None,min_length=1,max_length=160)
    favorite:bool|None=None
class FolderInput(Confirm):
    kind:Literal['models','outputs','components','asset']
    asset_id:str|None=None
class EnhanceInput(Strict):
    prompt:str=Field(min_length=1,max_length=16000)
    operation:Literal['expand','translate','camera','negative']='expand'

def mount_media(app,media,store,engine,provider: InferenceProvider):
    router=APIRouter(prefix='/api/media')
    def asset(aid):
        try:return media.db.asset(aid)
        except ValueError as error:raise HTTPException(404,str(error)) from error
    def job(jid):
        try:return media.db.job(jid)
        except ValueError as error:raise HTTPException(404,str(error)) from error
    @router.get('')
    def bootstrap():return media.bootstrap()
    @router.put('/settings')
    async def settings(value:SettingsInput):
        result=media.save_config(value.config)
        asyncio.create_task(asyncio.to_thread(media.probe_available))
        return result
    @router.post('/install')
    async def install(value:InstallInput):
        return media.begin_install(value.model_id,directory=value.directory,verify_only=value.verify_only,selection=value.selection)
    @router.get('/installations')
    def installs():return media.db.installs()
    @router.post('/installations/{model_id}/cancel')
    def cancel_install(model_id:str,value:Confirm):return media.cancel_install(model_id)
    @router.delete('/models/{model_id}')
    def uninstall(model_id:str,value:RemoveInput):return media.uninstall(model_id,value.delete_files)
    @router.post('/jobs')
    async def generate(value:GenerateInput):
        return media.enqueue(value.model_id,value.parameters,experimental=value.experimental,unload_text=value.unload_text,auto_memory=value.auto_memory,
                             allow_external_overlap=value.allow_external_overlap,purpose=value.purpose)
    @router.get('/jobs')
    def jobs():
        return [{k:v for k,v in item.items() if k not in ('logs','command')} for item in media.db.jobs()]
    @router.get('/jobs/{jid}')
    def get_job(jid:str):return job(jid)
    @router.delete('/jobs/{jid}')
    def remove_generation(jid:str,value:Confirm):
        job(jid)
        return media.db.remove_generation(jid)
    @router.post('/jobs/{jid}/cancel')
    def cancel(jid:str,value:Confirm):job(jid);return media.cancel_job(jid)
    @router.post('/jobs/{jid}/export')
    async def reexport(jid:str,value:ExportInput):job(jid);return media.enqueue_export(jid,value.format)
    @router.get('/gallery')
    def gallery(q:str=Query('',max_length=2000),kind:Literal['','image','video','frames']='',favorites:bool=False):
        return media.db.assets(query=q,kind=kind,favorites=favorites)
    @router.patch('/assets/{aid}')
    def edit_asset(aid:str,value:AssetInput):asset(aid);return media.db.edit_asset(aid,title=value.title,favorite=value.favorite)
    @router.delete('/assets/{aid}')
    def delete_asset(aid:str,value:Confirm):asset(aid);return media.delete_asset(aid)
    @router.get('/assets/{aid}/thumbnail')
    def thumbnail(aid:str):
        asset(aid);path=media.asset_thumbnail(aid)
        if not path.is_file():raise HTTPException(404,'Miniatura não encontrada')
        return FileResponse(path,media_type='image/jpeg')
    @router.get('/assets/{aid}/file')
    def content(aid:str,download:bool=False):
        item=asset(aid)
        if item['kind']=='frames':return frame_download(item)
        path=media.db.asset_file(aid)
        if not path.is_file():raise HTTPException(404,'Arquivo não encontrado; histórico preservado')
        mime={'.mp4':'video/mp4','.webm':'video/webm','.gif':'image/gif','.png':'image/png','.jpg':'image/jpeg'}.get(path.suffix)
        if not mime:raise HTTPException(400,'Formato não permitido')
        name=re.sub(r'[<>:"/\\|?*\x00\r\n]','_',item['title'])[:100]+path.suffix
        return FileResponse(path,media_type=mime,filename=name,content_disposition_type='attachment' if download else 'inline')
    def frame_download(item):
        parent=job(item['metadata'].get('source_job',item['job']))
        folder=safe_output(parent['output_root'],parent['id'])
        paths=sorted(folder.glob('frame_*.png'))
        if not paths:raise HTTPException(404,'Quadros originais não encontrados')
        file=tempfile.TemporaryFile(mode='w+b')
        try:
            with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED) as archive:
                for index,path in enumerate(paths):
                    if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
                        raise ValueError('Quadro fora da pasta gerenciada')
                    archive.write(path,f'frame_{index:06d}.png')
                archive.writestr('metadata.json',json.dumps(item['metadata'],ensure_ascii=False,indent=2))
            return FrameDownload(file,item['id'])
        except BaseException:
            file.close()
            raise
    @router.get('/jobs/{jid}/frames')
    def frames(jid:str):
        current=job(jid)
        return frame_download(dict(id=jid,job=jid,metadata=dict(source_job=current['runtime'].get('source_job',jid),parameters=current['parameters'])))
    @router.post('/open-folder')
    def open_folder(value:FolderInput):
        config=media.config()
        if value.kind=='asset':
            if not value.asset_id:raise ValueError('Selecione uma mídia')
            asset(value.asset_id);path=media.db.asset_file(value.asset_id).parent
        else:path=Path(getattr(config,{'models':'models_directory','outputs':'outputs_directory','components':'components_directory'}[value.kind]))
        if not path.is_dir():raise ValueError('Pasta ainda não existe')
        if os.name=='nt':os.startfile(str(path));return dict(opened=True,path=str(path))
        return dict(opened=False,path=str(path))
    @router.post('/diagnostic')
    async def diagnostic(value:Confirm):return await asyncio.to_thread(media.diagnostic)
    @router.get('/benchmarks')
    def benchmarks(format:Literal['json','csv']='json'):
        rows=media.benchmark_rows()
        if format=='json':return rows
        fields=list(rows[0]) if rows else ['id','created','model','backend','width','height','frames','steps','elapsed','peak_ram_sampled_bytes','peak_vram_bytes','status','error']
        stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in rows:
            safe={}
            for key,value in row.items():
                if isinstance(value,(dict,list)):value=json.dumps(value,ensure_ascii=False)
                if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')):value="'"+value
                safe[key]=value
            writer.writerow(safe)
        return Response(stream.getvalue(),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=benchmarks-multimidia.csv'})
    @router.post('/enhance')
    async def enhance(value:EnhanceInput):
        if engine.generation_lock.locked():raise HTTPException(409,'Aguarde a geração em andamento')
        instructions={
            'expand':'Expanda o prompt preservando a intenção. Acrescente ambiente, iluminação e enquadramento. Responda apenas com o novo prompt no idioma original.',
            'translate':'Traduza o prompt para inglês, preservando a intenção e sem adicionar conteúdo. Responda apenas com a tradução.',
            'camera':'Melhore o prompt sugerindo movimentos de câmera coerentes. Preserve a intenção. Responda apenas com o novo prompt.',
            'negative':'Sugira um prompt negativo curto para evitar artefatos visuais. Responda apenas com o prompt negativo.'}
        async with engine.generation_lock:
            engine.abort_event.clear();engine.cancelled=False
            payload,stats=await provider.prepare([dict(role='system',content=instructions[value.operation]),dict(role='user',content=value.prompt)],Profile(max_output=512,temperature=.5))
            text=[]
            async for event in provider.stream(payload):
                for choice in event.get('choices',[]):
                    content=(choice.get('delta') or {}).get('content')
                    if isinstance(content,str):text.append(content)
            result=''.join(text).strip()
            if not result:raise ValueError('O modelo local não retornou um prompt; original preservado')
            return dict(original=value.prompt,result=result,operation=value.operation,local=True)
    app.include_router(router)
