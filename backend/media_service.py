"""App-owned, serialized local multimedia jobs and assisted installations."""
import asyncio,json,logging,os,re,secrets,shutil,sys,threading,time,uuid
from logging.handlers import RotatingFileHandler
from pathlib import Path
import httpx,psutil
from PIL import Image,ImageOps
from . import media_local
from .media_catalog import builtin_models,get_model,component_target
from .media_config import MediaConfig,load_config
from .media_components import RuntimeComponents,file_sha
from .media_domain import MediaParameters,VIDEO_PRESETS,IMAGE_PRESETS,validate_for_model
from .media_downloads import download_component,verify_file,DownloadCancelled
from .media_exports import validate_frames,export_image,export_gif,export_video,probe_ffmpeg,choose_encoder,read_progress
from .media_native import build_command,probe_engine,run_owned,detect_hardware,select_backend
from .media_windows_hardware import measure
from .media_store import MediaStore,safe_output,ACTIVE,TERMINAL
from .runtime import resource_root
from .media_budget import budget, MIB, hardware_profile
from .domain import Profile

RAM_CAPACITY = re.compile(
    r'RAM (weight|graph) capacity exceeded\. Requested (\d+) bytes, (\d+) bytes available',
    re.IGNORECASE,
)


def ram_capacity_message(match):
    kind, requested, available = match.groups()
    required_gib = f'{int(requested) / 1024**3:.2f}'.replace('.', ',')
    available_gib = f'{int(available) / 1024**3:.2f}'.replace('.', ',')
    stage = 'carregar os pesos do modelo' if kind.lower() == 'weight' else 'executar o modelo'
    action = ('Libere RAM e tente novamente.' if kind.lower() == 'weight'
              else 'Libere RAM ou reduza a resolução e a quantidade de quadros.')
    if int(available)==0:
        return ('O motor ficou sem memória disponível após reservar espaço para o sistema. '
                'Feche aplicativos, confira a memória virtual do Windows e tente o perfil Leve. '
                'Se usou Vulkan, teste em CPU.')
    return f'RAM insuficiente para {stage}. O motor solicitou {required_gib} GiB e podia usar {available_gib} GiB. {action}'


class MediaService:
    def __init__(self,store,text_engine):
        self.store=store;self.text_engine=text_engine;self.db=MediaStore(store);self.components=RuntimeComponents(store)
        self.wake=asyncio.Event();self.closing=threading.Event();self.worker=None;self.probing=None
        self.installations={};self.cancellations={};self.active=None;self.native_pid=None;self.live_sample=None
        self.resume_chat=None
        self.hardware=detect_hardware(store.directory);self.hardware['gpus']=[]
        self.probes={};self.ffmpeg_probe=None;self.encoder=None;self.runtime_error=None
    def config(self):
        try:return load_config(self.store)
        except ValueError as error:
            self.runtime_error='Configuração inválida preservada: '+str(error)
            return MediaConfig(models_directory=str(self.store.directory/'media/models'),outputs_directory=str(self.store.directory/'media/outputs'),components_directory=str(self.store.directory/'media/runtime'))
    async def start(self):
        self.db.recover();self.closing.clear();self.worker=asyncio.create_task(self._work())
        self.probing=asyncio.create_task(asyncio.to_thread(self.probe_available))
        self.wake.set()
    async def close(self):
        self.closing.set();self.wake.set()
        for event,task in list(self.installations.values()):event.set()
        for event in self.cancellations.values():event.set()
        tasks=[task for event,task in self.installations.values()]
        if self.worker:tasks.append(self.worker)
        if self.probing:tasks.append(self.probing)
        if tasks:await asyncio.gather(*tasks,return_exceptions=True)
    def save_config(self,value):
        if self.db.has_pending() or self.installations:
            raise ValueError('Conclua ou cancele as tarefas antes de alterar as pastas e o motor')
        values=value.model_dump()
        defaults=load_config(type('Defaults',(),{'directory':self.store.directory,'get':lambda self,key,default:default})()).model_dump()
        for key in ('models_directory','outputs_directory','components_directory'):
            if not values[key]:values[key]=defaults[key]
        for key in ('engine_cpu','engine_vulkan','engine_cuda','ffmpeg'):
            if values[key] and not Path(values[key]).is_file():raise ValueError('Executável selecionado não existe: '+key)
        checked=MediaConfig(**values);self.store.put('media_settings',checked.model_dump())
        self.probes.clear();self.ffmpeg_probe=None;self.encoder=None
        self.hardware=detect_hardware(checked.models_directory);self.hardware['gpus']=[]
        return checked.model_dump()
    def probe_available(self):
        config=self.config();errors={}
        extra=measure(cpu=True)
        if isinstance(extra,dict):
            flags=set(self.hardware['instructions'])
            flags.update(k for k in ('fma','f16c','bmi2') if extra.get(k) is True)
            self.hardware['instructions']=sorted(flags)
        self.hardware['gpus']=measure() or []
        for backend in ('cpu','vulkan','cuda'):
            if self.closing.is_set():return
            path=self.components.locate(config,backend)
            if not path:continue
            if backend=='vulkan' and os.name=='nt':
                try:
                    import ctypes
                    handle=ctypes.WinDLL('vulkan-1.dll')
                except OSError:
                    errors[backend]='Carregador Vulkan/driver não disponível; CPU permanece independente.';continue
            try:
                self.components.verify(path);observed=probe_engine(path)
                self.probes[backend]=observed
                if observed['capabilities']['list_devices']:
                    lines=[];result=run_owned([str(path),'--list-devices'],path.parent,lines.append,cancelled=self.closing.is_set,timeout=30)
                    observed['devices_output']='\n'.join(lines);observed['devices_returncode']=result['returncode']
                    if result['returncode']==0:
                        for line in lines:
                            match=re.fullmatch(r'((vulkan|cuda)([0-9]+))\t(.+)',line.strip(),re.I)
                            if match:
                                device=dict(id=match[1],backend=match[2].lower(),index=int(match[3]),description=match[4],inference_validated=False)
                                if not any(d['id']==device['id'] for d in self.hardware['devices']):self.hardware['devices'].append(device)
            except Exception as error:errors[backend]=str(error)
        self.hardware['runtime_errors']=errors
        self.hardware['gpu_detection']='observed-native-device-list' if self.hardware['devices'] else 'no-native-gpu-observed'
        ffmpeg=self.components.locate(config,'ffmpeg')
        if ffmpeg and not self.closing.is_set():
            try:self.components.verify(ffmpeg);self.ffmpeg_probe=probe_ffmpeg(ffmpeg)
            except Exception as error:errors['ffmpeg']=str(error)
        return self.hardware
    def local_components(self, model, root):
        # Reuse pinned files from earlier installations without copying them.
        packages=self.db.packages()
        for c in model['components']:
            role=c['role']
            for package in packages.values():
                if package.get('source_hashes',{}).get(role)==c['sha256'] and role in package['paths']:
                    candidate=Path(package['paths'][role])
                    if candidate.is_file():
                        yield candidate
            path=root/c['filename']
            if path.is_file() and path.resolve().is_relative_to(root.resolve()):
                yield path

    def resolve_model(self, model_id):
        if not model_id.startswith('local-'):
            return get_model(model_id)
        for model in media_local.scan(self.config().models_directory, self.db.packages()):
            if model['id']==model_id:
                return model
        raise ValueError('Modelo local alterado ou removido. Selecione novamente.')

    def bootstrap(self):
        config=self.config();packages=self.db.packages();models=[]
        for model in [*builtin_models(), *media_local.scan(config.models_directory, packages)]:
            package=packages.get(model['id']);present=bool(package) and all(Path(p).is_file() for p in package.get('paths',{}).values())
            busy=model['id'] in self.installations
            local=Path(config.models_directory)/model['components'][0]['filename']
            available=bool(model.get('local')) or local.is_file() and local.stat().st_size==model['components'][0]['size']
            models.append(dict(model,local_candidate=available,total_bytes=sum(c['size'] for c in model['components']),installed=present and not busy,
                               installation=self.db.install(model['id']),package=package,
                               status='installing' if busy else 'installed' if present else 'not-installed'))
        visible={m['id'] for m in models}
        for key,package in packages.items():
            if key.startswith('local-') and key not in visible:
                paths=package['paths']
                primary=next((paths[r] for r in ('model','diffusion-model','diffusion') if r in paths),key)
                models.append(dict(id=key,name=Path(primary).name,local=True,unavailable=True,
                                   categories=['Vínculo local'],capabilities=[],installed=False,package=package,
                                   quantization='—',total_bytes=0))
        ram=psutil.virtual_memory()
        return dict(config=config.model_dump(),models=models,
                    weight_files=[str(p) for p in media_local.files(config.models_directory)],
                    component_roles=media_local.ROLES,hardware=dict(self.hardware,ram_available=ram.available),
                    memory_plan=budget(ram.total,ram.available),
                    recommendation=hardware_profile(self.hardware,ram.available),runtimes=self.components.status(config),
                    runtime_error=self.runtime_error,probes={k:dict(executable=v['executable'],sha256=v['sha256'],capabilities=v['capabilities'],revision_verified=v['revision_verified']) for k,v in self.probes.items()},
                    ffmpeg=self.ffmpeg_probe,profiles=VIDEO_PRESETS,image_profiles=IMAGE_PRESETS,summary=self.summary())
    def summary(self):
        return dict(active_job=self.active,native_pid=self.native_pid,memory=self.live_sample,installing=list(self.installations),queued=sum(j['status']=='waiting' for j in self.db.jobs(200)),experimental=True)
    def excluded_paths(self):
        return {str(Path(path).resolve()) for package in self.db.packages().values() for path in package.get('paths',{}).values()}
    def begin_install(self,model_id,*,directory=None,verify_only=False,selection=None):
        self.resolve_model(model_id)
        if self.installations:raise ValueError('Aguarde a instalação em andamento antes de instalar outro modelo.')
        if self.db.has_pending(model_id):raise ValueError('Aguarde a conclusão das tarefas deste modelo.')
        event=threading.Event()
        self.db.set_install(model_id,'preparing',dict(progress=None,component=None,error=None,total_bytes=sum(c['size'] for c in self.resolve_model(model_id)['components']),operation='import' if directory else 'verify' if verify_only else 'download'))
        async def run():
            try:
                result=await asyncio.to_thread(self._install,model_id,event,directory,verify_only,selection)
            except DownloadCancelled:
                status,result='paused',dict(error=None,notice='Cancelado com arquivos parciais preservados. Utilize Continuar.',progress=None)
            except Exception as error:
                status,result='failed',dict(error=str(error),progress=None)
            else:
                status='installed'
            finally:self.installations.pop(model_id,None)
            # Publish readiness on the event loop only after probing completes.
            self.db.set_install(model_id,status,result)
        task=asyncio.create_task(run());self.installations[model_id]=(event,task)
        return self.db.install(model_id)
    def _install(self,model_id,event,directory,verify_only,selection=None):
        model=self.resolve_model(model_id);config=self.config();root=Path(config.models_directory)
        stopped=lambda:event.is_set() or self.closing.is_set()
        total=sum(c['size'] for c in model['components']);done=0;paths={};owned={}
        if model.get('local'):
            return media_local.register(self,model,root,stopped,selection)
        if directory:
            source=Path(directory).expanduser().resolve()
            if not source.is_dir():raise ValueError('Pasta de importação não encontrada')
            candidates=[]
            for path in source.rglob('*'):
                if stopped():raise DownloadCancelled()
                if path.is_file() and path.suffix.lower() in ('.gguf','.safetensors') and path.resolve().is_relative_to(source):
                    candidates.append(path.resolve())
                    if len(candidates)>10000:raise ValueError('Pasta muito extensa; selecione a pasta específica do modelo')
            candidates=list(dict.fromkeys([*candidates,*self.local_components(model,root)]))
        if verify_only:
            package=self.db.package(model_id)
            if not package:raise ValueError('Modelo não instalado')
        with httpx.Client(timeout=httpx.Timeout(25,connect=15),trust_env=False) as client:
            if not directory and not verify_only:
                root.mkdir(parents=True,exist_ok=True)
                needed=0
                for component in model['components']:
                    target=component_target(root,component)
                    if target.is_file() and target.stat().st_size==component['size']:continue
                    partial=target.with_name(target.name+'.part')
                    reusable=min(partial.stat().st_size,component['size']) if partial.is_file() else 0
                    needed+=component['size']-reusable
                if shutil.disk_usage(root).free<needed:
                    raise ValueError('Sem espaço suficiente para instalar o pacote completo na pasta de modelos')
                self.db.set_install(model_id,'preparing',dict(component='Motor multimídia',progress=None,total_bytes=total))
                self.components.ensure(config,'cpu',client,authorized=True,cancelled=stopped)
                if config.backend=='vulkan':self.components.ensure(config,'vulkan',client,authorized=True,cancelled=stopped)
                self.components.ensure(config,'ffmpeg',client,authorized=True,cancelled=stopped)
            for component in model['components']:
                if stopped():raise DownloadCancelled()
                self.db.set_install(model_id,'verifying',dict(component=component['filename'],progress=None,total_bytes=total,verified_bytes=done))
                if directory:
                    matches=[p for p in candidates if p.is_file() and p.stat().st_size==component['size'] and (p.name==component['filename'] or p.name.endswith('-'+component['filename']))]
                    path=next((p for p in matches if verify_file(p,component)),None)
                    if not path:raise ValueError('Componente ausente ou SHA-256 incorreto: '+component['filename'])
                    owned[component['role']]=False
                elif verify_only:
                    path=Path(package['paths'][component['role']])
                    if not verify_file(path,component):raise ValueError('Arquivo ausente, alterado ou SHA-256 incorreto: '+component['filename'])
                    owned[component['role']]=package.get('owned',{}).get(component['role'],False)
                else:
                    last=[0.]
                    def progress(value):
                        if stopped():raise DownloadCancelled()
                        now=time.monotonic()
                        if value['verified'] or now-last[0]>=.5:
                            self.db.set_install(model_id,'verifying' if value['verified'] else 'downloading',
                                                dict(component=component['filename'],progress=dict(value,overall_received=done+value['received'],overall_total=total),total_bytes=total))
                            last[0]=now
                    path=download_component(component,root,client,authorized=True,cancelled=stopped,progress=progress)
                    owned[component['role']]=True
                paths[component['role']]=str(path);done+=component['size']
            if stopped():raise DownloadCancelled()
            self.db.register_package(model_id,dict(paths=paths,owned=owned,root=package.get('root',str(root.resolve())) if verify_only else str(root.resolve()),verified=time.time(),
                                                  source_hashes={c['role']:c['sha256'] for c in model['components']}))
        self.probe_available()
        return dict(total_bytes=total,verified_bytes=total,progress=dict(received=total,total=total,remaining=0,verified=True),error=None)
    def cancel_install(self,model_id):
        if model_id in self.installations:self.installations[model_id][0].set()
        return dict(requested=True)
    def uninstall(self,model_id,delete_files=True):
        package=self.db.package(model_id)
        if model_id.startswith('local-'):
            delete_files=False
        else:
            model=self.resolve_model(model_id)
        if model_id in self.installations or self.db.has_pending(model_id):
            raise ValueError('Cancele as tarefas deste modelo antes de desinstalar')
        if not package:raise ValueError('Modelo não instalado')
        others=[p for key,p in self.db.packages().items() if key!=model_id]
        if delete_files:
            for component in model['components']:
                role=component['role'];path=Path(package['paths'][role])
                if not package.get('owned',{}).get(role):continue
                expected=component_target(package['root'],component)
                shared=any(path==Path(other).resolve() for p in others for other in p.get('paths',{}).values())
                if path==expected and not shared and not path.is_symlink() and verify_file(path,component):
                    path.unlink()
        self.db.remove_package(model_id);self.db.set_install(model_id,'removed',dict(progress=None,error=None))
        return dict(removed=True,imported_files_preserved=True)

    def enqueue(self,model_id,parameters,*,experimental=False,unload_text=False,allow_external_overlap=False,purpose='generation',auto_memory=False):
        if model_id in self.installations:raise ValueError('Aguarde a instalação ou verificação do modelo.')
        model=self.resolve_model(model_id);validate_for_model(model,parameters)
        if model['family']=='wan22':
            ram=psutil.virtual_memory()
            minimum=budget(ram.total,ram.available,parameters.width,parameters.height,parameters.frames)['minimum_mib']+5120
            if minimum*MIB>ram.total:
                raise ValueError(f'Wan 2.2 TI2V requer uma estimativa de {minimum} MiB livres, superior à RAM total. Escolha um modelo ou perfil menor.')
        package=self.db.package(model_id)
        if not package:raise ValueError('Instale ou importe o modelo e todos os componentes antes de gerar')
        if experimental is not True:raise ValueError('Confirme o uso experimental deste motor e modelo')
        config=self.config()
        if not parameters.prompt.strip():raise ValueError('Descreva o conteúdo que deseja gerar')
        for component in model['components']:
            path=Path(package['paths'].get(component['role'],''))
            if not path.is_file() or path.stat().st_size!=component['size']:raise ValueError('Instalação incompleta; verifique os arquivos do modelo')
        runtime=dict(experimental=True,auto_memory=auto_memory,unload_text=unload_text or config.unload_text_on_generate,
                     allow_external_overlap=allow_external_overlap,purpose=purpose)
        job=self.db.create_job(model_id,parameters.model_dump(),config.outputs_directory,runtime)
        self.cancellations[job['id']]=threading.Event();self.wake.set()
        return job
    def cancel_job(self,jid):
        job=self.db.job(jid)
        if job['status'] in TERMINAL:return job
        self.cancellations.setdefault(jid,threading.Event()).set()
        return self.db.change_job(jid,status='cancelled' if job['status']=='waiting' else None,cancel_requested=True)
    def enqueue_export(self,jid,fmt):
        with self.db.lock:
            return self._queue_export(jid,fmt)

    def _queue_export(self,jid,fmt):
        if fmt not in ('mp4','gif','webm','png','jpg','frames'):raise ValueError('Formato não suportado')
        original=self.db.job(jid)
        if original['status'] not in TERMINAL:raise ValueError('Aguarde a geração terminar para exportar')
        source=original.get('runtime',{}).get('source_job')
        if source:
            original=self.db.job(source)
            jid=source
        parameters=MediaParameters(**original['parameters']);parameters.output_format=fmt
        folder=safe_output(original['output_root'],original['id'])
        if original['status'] not in TERMINAL:raise ValueError('Aguarde a geração terminar para exportar')
        validate_frames(folder,parameters.frames,parameters.width,parameters.height)
        job=self.db.create_job(original['model_id'],parameters.model_dump(),original['output_root'],
                               dict(purpose='export',source_job=jid,experimental=True))
        self.cancellations[job['id']]=threading.Event();self.wake.set();return job
    async def _work(self):
        while not self.closing.is_set():
            await self.wake.wait();self.wake.clear()
            while not self.closing.is_set():
                job=self.db.next_waiting()
                if not job:break
                # Give interactive requests a turn between queued background jobs.
                await asyncio.sleep(.1)
                event=self.cancellations.setdefault(job['id'],threading.Event())
                while self.text_engine.generation_lock.locked() and not self.closing.is_set() and not event.is_set():
                    await asyncio.sleep(.15)
                if self.closing.is_set() or event.is_set():
                    self.db.change_job(job['id'],status='cancelled',cancel_requested=True);continue
                async with self.text_engine.generation_lock:
                    self.active=job['id']
                    self.db.change_job(job['id'],status='preparing',started=time.time(),phase='Verificando arquivos e recursos')
                    try:
                        if job['runtime'].get('purpose')!='export':
                            async with self.text_engine.lifecycle_lock:
                                status=await self.text_engine.status()
                                if status['owned']:
                                    ram=psutil.virtual_memory()
                                    automatic=job['runtime'].get('auto_memory') and (
                                        job['parameters']['task']=='text-to-video' or ram.available < 6*1024*MIB or ram.total < 14*1024*MIB)
                                    if automatic and status.get('active_path') and status.get('launch_profile'):
                                        self.resume_chat=(status['active_path'],status['launch_profile'],
                                                          getattr(self.text_engine,'idle_minutes',0),
                                                          getattr(self.text_engine,'economy',False))
                                    if not automatic and not job['runtime'].get('unload_text'):
                                        raise ValueError('Há um modelo textual gerenciado carregado. Autorize descarregá-lo antes da geração multimídia.')
                                    self.db.log(job['id'],'Descarregando o modelo textual gerenciado com autorização; histórico e perfil preservados.')
                                    await asyncio.to_thread(self.text_engine.stop)
                                elif status['connected'] and status.get('model') and not job['runtime'].get('allow_external_overlap'):
                                    raise ValueError('Motor textual externo ativo. Pause-o ou autorize a concorrência experimental; o Studio não encerra processos externos.')
                        await asyncio.to_thread(self._execute,job,event)
                    except DownloadCancelled:
                        current=self.db.job(job['id'])
                        if current['status'] not in TERMINAL:self.db.change_job(job['id'],status='cancelled',phase='Cancelado; originais preservados')
                    except Exception as error:
                        current=self.db.job(job['id'])
                        if current['status'] not in TERMINAL:
                            message=str(error)
                            self.db.change_job(job['id'],status='cancelled' if event.is_set() or self.closing.is_set() else 'failed',
                                               error=None if event.is_set() else message,phase='Falhou' if not event.is_set() else 'Cancelado')
                    finally:
                        current=self.db.job(job['id'])
                        if current.get('started'):self.db.change_job(job['id'],elapsed=time.time()-current['started'],completed=time.time())
                        if self.resume_chat and not self.db.next_waiting():
                            await self._resume(job['id'])
                        self.active=None;self.native_pid=None;self.cancellations.pop(job['id'],None)
    async def _resume(self,jid):
        async with self.text_engine.lifecycle_lock:
            if self.closing.is_set() or not self.resume_chat:
                return
            path,profile,idle,economy=self.resume_chat
            self.resume_chat=None
            try:
                size=Path(path).stat().st_size
                if psutil.virtual_memory().available < size+1536*MIB:
                    self.db.log(jid,'Pouca RAM para retomar o chat. Reabra o modelo na biblioteca.')
                    return
                if not (await self.text_engine.status())['connected']:
                    await asyncio.to_thread(self.text_engine.start,path,Profile(**profile))
                    self.text_engine.idle_minutes=idle
                    self.text_engine.economy=economy
                    self.db.log(jid,'Reiniciando o modelo de conversa com o perfil anterior.')
            except Exception:
                self.db.log(jid,'A sessão foi mantida. Retome o modelo na biblioteca.')

    def _check_memory(self,job,p):
        ram=psutil.virtual_memory()
        self.hardware=dict(self.hardware,ram_total=ram.total,ram_available=ram.available)
        plan=budget(ram.total,ram.available,p.width,p.height,p.frames)
        if p.task=='text-to-video' and job.get('model_id') and self.resolve_model(job['model_id'])['family']=='wan22':
            # Conservative extra headroom for larger diffusion weights and 2.2 VAE.
            plan['minimum_mib']+=5120
            plan['deficit_mib']=max(0,plan['minimum_mib']-plan['available_mib'])
            plan['sufficient']=not plan['deficit_mib']
        if p.task=='text-to-video' and not plan['sufficient']:
            self.db.change_job(job['id'],runtime=dict(job['runtime'],memory_plan=plan))
            if plan['available_mib'] < plan['reserve_mib'] or plan['minimum_mib'] > ram.total//MIB:
                raise ValueError(f"Estimativa para vídeo: {plan['minimum_mib']} MiB livres. Disponíveis: {plan['available_mib']} MiB. Faltam {plan['deficit_mib']} MiB, incluindo a reserva de {plan['reserve_mib']} MiB. Feche aplicativos ou escolha um perfil menor.")
        return plan

    def _execute(self,job,event):
        stopped=lambda:event.is_set() or self.closing.is_set()
        config=self.config();p=MediaParameters(**job['parameters'])
        folder=safe_output(job['output_root'],job['id']);folder.mkdir(parents=True,exist_ok=True)
        handler=RotatingFileHandler(folder/'engine.log',maxBytes=2*1024*1024,backupCount=2,encoding='utf-8')
        logger=logging.getLogger('central.media.'+job['id']);logger.setLevel(logging.INFO);logger.addHandler(handler);logger.propagate=False
        last=[0.];phase=['loading'];tail=[]
        timings={}
        capacity_failure=None
        capacity_detail=None
        stage_names={'loading tensors':'load_seconds','computing condition graph':'text_encoding_seconds',
                     'sampling':'sampling_seconds','computing vae decode graph':'decoding_seconds'}
        def line(text):
            nonlocal capacity_failure,capacity_detail
            capacity_match=RAM_CAPACITY.search(text)
            if capacity_match:
                capacity_failure=capacity_match
                kind,needed,remaining=capacity_match.groups()
                capacity_detail=dict(stage=kind.lower(),requested_bytes=int(needed),
                                     engine_available_bytes=int(remaining),
                                     host_available_bytes=psutil.virtual_memory().available)
            logger.info(text);tail.append(text)
            if len(tail)>100:del tail[:-100]
            now=time.monotonic();lower=text.lower()
            timing=re.search(r'(loading tensors|computing condition graph|sampling|computing vae decode graph) completed, taking ([0-9]+(?:\.[0-9]+)?)\s*(ms|s)\b',lower)
            if timing:
                key=stage_names[timing[1]]
                timings[key]=timings.get(key,0)+float(timing[2])/(1000 if timing[3]=='ms' else 1)
            # Native diagnostics can mention the VAE during setup or repeat
            # sampling messages. Only advance on phase markers, never rewind.
            if phase[0]=='loading' and 'sampling started:' in lower:
                self.db.change_job(job['id'],status='generating',phase='Gerando',progress=None)
                phase[0]='generating'
            progress=None
            if phase[0]=='generating':
                if re.search(r'\bcomputing vae decode graph (?:started|completed)\b',lower):
                    self.db.change_job(job['id'],status='decoding',phase='Decodificando VAE',progress=None)
                    phase[0]='decoding'
                else:
                    progress=read_progress(text,p.steps)
                    if progress:
                        self.db.change_job(job['id'],status='generating',phase='Gerando quadros' if p.task!='text-to-image' else 'Gerando imagem',progress=progress)
            if now-last[0]>.5 or progress or capacity_match or 'images saved' in lower or '(failure)' in lower or 'error' in lower or 'failed' in lower:
                self.db.log(job['id'],text);last[0]=now
        try:
            native_result=None;source_job=job
            if job['runtime'].get('purpose')=='export':
                source_job=self.db.job(job['runtime']['source_job'])
                original=safe_output(source_job['output_root'],source_job['id'])
                self.db.change_job(job['id'],status='exporting',phase='Reexportando quadros originais')
            else:
                model=self.resolve_model(job['model_id']);package=self.db.package(job['model_id'])
                if not package:raise ValueError('Modelo não instalado')
                # Avoid reading multi-GiB weights on a machine already under pressure.
                # The second check just before launch handles concurrent changes.
                # The OS may release the just-stopped engine's pages asynchronously.
                # Only wait near the threshold, and never launch on a transient estimate.
                if self.resume_chat and p.task=='text-to-video':
                    for _ in range(8):
                        ram=psutil.virtual_memory()
                        gap=budget(ram.total,ram.available,p.width,p.height,p.frames)['deficit_mib']
                        if not 0 < gap <= 512:break
                        if stopped() or event.wait(.25):raise DownloadCancelled()
                self._check_memory(job,p)
                for component in model['components']:
                    if stopped():raise DownloadCancelled()
                    path=Path(package['paths'][component['role']])
                    if model['family']=='native':
                        if (path.is_symlink() or not path.resolve().is_relative_to(Path(config.models_directory).resolve())
                                or media_local.digest(path,stopped)!=component['sha256']):
                            raise ValueError('Verifique a origem e a integridade dos componentes locais.')
                        continue
                    if model.get('local') and component['role']=='diffusion':
                        if str(path)!=model['local_path'] or media_local.digest(path,stopped)!=component['sha256']:
                            raise ValueError('Integridade do GGUF local inválida')
                        continue
                    if not verify_file(path,component):raise ValueError('Integridade do modelo inválida: '+component['filename'])
                if not self.probes:self.probe_available()
                requested=p.backend if p.backend!='auto' else config.backend
                selected=select_backend(requested,self.hardware,allow_cpu_fallback=p.allow_cpu_fallback or config.allow_cpu_fallback)
                p.backend=selected
                if selected=='cpu':p.max_vram_gib=None
                engine=self.components.locate(config,selected)
                if not engine:raise ValueError('Motor '+selected+' não instalado; instale os componentes ou use o backend CPU')
                self.components.verify(engine)
                observed=self.probes.get(selected)
                if not observed or observed['executable']!=str(engine):observed=probe_engine(engine)
                if p.seed==-1:p.seed=secrets.randbelow(2**31)
                plan=self._check_memory(job,p)
                command=build_command(str(engine),model,package['paths'],p,observed['capabilities'])
                if plan['sequential'] and (p.task=='text-to-video' or model['family']=='sd15'):
                    options=observed['capabilities'].get('options',[])
                    if 'disable-prefetch' in options and '--disable-prefetch' not in command:
                        command.append('--disable-prefetch')
                    if p.task=='text-to-video' and 'conditioning-cache-size' in options:
                        command.extend(['--conditioning-cache-size','0'])
                    self.db.log(job['id'],'Memória limitada. Pré-busca e cache de condicionamento reduzidos quando disponíveis.')
                if stopped():raise DownloadCancelled()
                self.db.change_job(job['id'],status='loading',backend=selected,phase='Carregando modelo e codificando prompt',
                                   seed=p.seed,command=command,runtime=dict(job['runtime'],resolved_parameters=p.model_dump(),memory_plan=plan,hardware=self.hardware,engine_sha256=observed['sha256']))
                peak_vram=[None]
                last_vram=[-4.]
                current_vram=[None]
                def sample_memory(sample):
                    self.native_pid=sample['pid']
                    if selected!='cpu' and sample['elapsed']-last_vram[0]>=3:
                        current_vram[0]=measure(sample['pid'])
                        if current_vram[0] is not None:
                            peak_vram[0]=max(peak_vram[0] or 0,current_vram[0])
                        last_vram[0]=sample['elapsed']
                    self.live_sample=dict(sample,vram_bytes=current_vram[0])
                try:
                    native_result=run_owned(command,folder,line,cancelled=stopped,on_metrics=sample_memory)
                finally:
                    self.native_pid=None
                    self.live_sample=None
                if capacity_detail:
                    native_result['allocation_failure']=capacity_detail
                native_result.update(timings,peak_vram_bytes=peak_vram[0])
                self.db.change_job(job['id'],metrics=dict(native=native_result,vram_peak_bytes=None))
                if native_result.get('low_memory'):
                    raise ValueError('Geração interrompida para proteger o sistema. RAM disponível abaixo de 768 MiB. Feche aplicativos e descarregue o modelo de texto.')
                if stopped() or native_result.get('cancelled'):raise DownloadCancelled()
                if native_result['returncode']!=0:
                    if capacity_failure:raise ValueError(ram_capacity_message(capacity_failure))
                    details='\n'.join(tail)[-3500:]
                    memory=bool(re.search(r'out.of.*memory|bad_alloc|failed.*alloc|VK_ERROR_OUT_OF|insufficient.memory',details,re.I))
                    suggestion=' Reduza resolução e quadros; mantenha encoder e VAE na CPU e use Teste rápido.' if memory else ''
                    raise ValueError('O motor falhou (código '+str(native_result['returncode'])+').'+suggestion+'\n'+details)
                if p.task=='text-to-image':
                    image=folder/'image.png'
                    if not image.is_file():
                        candidates=sorted(folder.glob('*.png'))
                        if len(candidates)!=1:raise ValueError('O motor não produziu a imagem esperada')
                        image=candidates[0]
                    with Image.open(image) as loaded:
                        loaded.load()
                        if loaded.size!=(p.width,p.height):raise ValueError('Dimensões da imagem não correspondem à solicitação')
                    self.db.change_job(job['id'],status='exporting',phase='Salvando imagem')
                    fmt=p.output_format if p.output_format in ('png','jpg') else 'png'
                    output=folder/('result.'+fmt);export_image(image,output,fmt)
                    asset=self._asset(job,p,output,'image',image,native_result)
                    self.db.change_job(job['id'],status='completed',phase='Concluído',outputs=[asset['id']],progress=None,metrics=dict(native=native_result,vram_peak_bytes=None))
                    return
                if phase[0]!='decoding':self.db.change_job(job['id'],status='decoding',phase='Verificando quadros decodificados',progress=None)
                original=folder;validate_frames(original,p.frames,p.width,p.height)
                self.db.change_job(job['id'],runtime=dict(self.db.job(job['id'])['runtime'],frames_ready=True))
                self.db.change_job(job['id'],status='exporting',phase='Exportando vídeo',metrics=dict(native=native_result,vram_peak_bytes=None))
            if stopped():raise DownloadCancelled()
            frames=validate_frames(original,p.frames,p.width,p.height)
            if p.output_format=='frames':
                output=original/frames[0].name
                asset=self._asset(job,p,output,'frames',frames[0],native_result,source_job=source_job)
                exported=dict(format='frames',frames=len(frames))
            elif p.output_format=='gif':
                output=folder/'result.gif';exported=export_gif(frames,output,p.fps,cancelled=stopped)
                asset=self._asset(job,p,output,'video',frames[0],native_result,source_job=source_job)
            elif p.output_format in ('png','jpg'):
                output=folder/('result.'+p.output_format);exported=export_image(frames[0],output,p.output_format)
                asset=self._asset(job,p,output,'image',frames[0],native_result,source_job=source_job)
            else:
                ffmpeg=self.components.locate(config,'ffmpeg')
                if not ffmpeg:raise ValueError('FFmpeg não instalado. Os quadros originais foram preservados para reexportação.')
                ffprobe=ffmpeg.parent/('ffprobe.exe' if os.name=='nt' else 'ffprobe')
                if not ffprobe.is_file():raise ValueError('ffprobe ausente; quadros preservados')
                if not self.ffmpeg_probe:self.ffmpeg_probe=probe_ffmpeg(ffmpeg)
                encoder='libvpx-vp9' if p.output_format=='webm' else self.encoder
                if p.output_format=='mp4' and not encoder:
                    encoder=choose_encoder(ffmpeg,folder,self.ffmpeg_probe,cancelled=stopped);self.encoder=encoder
                output=folder/('result.'+p.output_format)
                phase[0]='exporting'
                exported=export_video(ffmpeg,ffprobe,original,output,p,encoder,line,cancelled=stopped)
                asset=self._asset(job,p,output,'video',frames[0],native_result,source_job=source_job)
            if stopped():raise DownloadCancelled()
            self.db.change_job(job['id'],status='completed',phase='Concluído',outputs=[asset['id']],progress=None,
                               metrics=dict(native=native_result,export=exported,vram_peak_bytes=None))
            if job['runtime'].get('purpose')=='diagnostic':
                proof=self.store.get('media_device_diagnostics',{})
                proof[job['model_id']+':'+p.backend]=dict(success=True,job=job['id'],parameters=p.model_dump(),created=time.time(),hardware=self.hardware)
                self.store.put('media_device_diagnostics',proof)
        finally:
            handler.close();logger.removeHandler(handler)

    def _asset(self,job,p,output,kind,thumbnail_source,native_result,source_job=None):
        source_job=source_job or job
        folder=safe_output(job['output_root'],job['id']);thumb=folder/'thumbnail.jpg'
        with Image.open(thumbnail_source) as image:
            preview=ImageOps.contain(image.convert('RGB'),(480,320));preview.save(thumb,format='JPEG',quality=85);preview.close()
        relative=Path(output).resolve().relative_to(Path(job['output_root']).resolve()).as_posix()
        metadata=dict(model_id=job['model_id'],prompt=p.prompt,negative_prompt=p.negative_prompt,parameters=p.model_dump(),
                      source_job=source_job['id'],thumbnail=thumb.relative_to(Path(job['output_root']).resolve()).as_posix(),
                      native=native_result,experimental=True,hardware_certified=False)
        return self.db.add_asset(job['id'],kind,relative,p.prompt.replace('\n',' ')[:100] or 'Mídia local',metadata)
    def asset_thumbnail(self,aid):
        asset=self.db.asset(aid);job=self.db.job(asset['job'])
        relative=asset['metadata'].get('thumbnail')
        return safe_output(job['output_root'],relative) if relative else self.db.asset_file(aid)
    def delete_asset(self,aid):
        asset=self.db.asset(aid);job=self.db.job(asset['job'])
        if job['status'] in ACTIVE:raise ValueError('Aguarde a conclusão ou cancele a tarefa')
        path=self.db.asset_file(aid)
        if asset['kind']!='frames':path.unlink(missing_ok=True)
        self.db.remove_asset(aid)
        return dict(deleted=True,original_frames_and_history_preserved=True)
    def diagnostic(self):
        self.hardware=detect_hardware(self.config().models_directory)|dict(devices=[],gpus=[])
        self.probe_available()
        return dict(hardware=self.hardware,probes={key:dict(capabilities=value['capabilities'],sha256=value['sha256'],inference_validated=False) for key,value in self.probes.items()},
                    ffmpeg=self.ffmpeg_probe,local_generation_tests=self.store.get('media_device_diagnostics',{}),
                    experimental=True,rx550_physically_validated=False)
    def benchmark_rows(self):
        rows=[]
        for job in self.db.jobs(200):
            if job['status'] not in TERMINAL:continue
            params=job['runtime'].get('resolved_parameters',job['parameters'])
            native=(job.get('metrics') or {}).get('native') or {}
            export=(job.get('metrics') or {}).get('export') or {}
            rows.append(dict(id=job['id'],created=job['created'],model=job['model_id'],backend=job.get('backend'),
                             quantization='GGUF local' if job['model_id'].startswith('local-') else get_model(job['model_id'])['quantization'],width=params.get('width'),
                             height=params.get('height'),frames=params.get('frames'),fps=params.get('fps'),
                             steps=params.get('steps'),seed=job.get('seed',params.get('seed')),elapsed=job.get('elapsed'),
                             generation_seconds=native.get('elapsed'),export_seconds=export.get('elapsed'),
                             load_seconds=native.get('load_seconds'),text_encoding_seconds=native.get('text_encoding_seconds'),
                             sampling_seconds=native.get('sampling_seconds'),decoding_seconds=native.get('decoding_seconds'),
                             peak_ram_sampled_bytes=native.get('peak_ram_bytes'),peak_vram_bytes=native.get('peak_vram_bytes'),
                             ram_measurement='Maximum sampled sum of owned-process RSS (50 ms)',
                             status=job['status'],error=job.get('error'),prompt=params.get('prompt'),
                             hardware=job['runtime'].get('hardware'),inference_validated=job['status']=='completed' and job['runtime'].get('purpose')!='export'))
        return rows
