"""Process-isolated Central Media Engine adapter.

This module never downloads components or claims device certification.
"""
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import threading
import time
import psutil
from .media_process import start_owned
from .media_domain import cli_capabilities, validate_for_model

ENGINE_REVISION='f93d45bb33bccf15ccfd8df63202b63431c7dc83'
ENGINE_RELEASE='master-1171-f93d45b'
ENGINE_STATUS='candidate-pending-real-inference'

def select_backend(requested, hardware, *, allow_cpu_fallback=False):
    devices=hardware.get('devices',[])
    available={d['backend'] for d in devices if d.get('id') and d.get('backend') in ('vulkan','cuda')}
    if requested=='cpu':return 'cpu'
    if requested in ('vulkan','cuda'):
        if requested not in available:raise ValueError('O dispositivo solicitado não foi observado pelo motor')
        return requested
    for backend in ('vulkan','cuda'):
        if backend in available:return backend
    if allow_cpu_fallback:return 'cpu'
    raise ValueError('Nenhuma GPU observada. Autorize explicitamente o uso da CPU.')

def build_command(executable, model, components, parameters, capabilities):
    p=validate_for_model(model,parameters)
    if not p.prompt.strip():raise ValueError('Descreva o conteúdo que deseja gerar')
    if p.backend=='auto':raise ValueError('Resolva o backend antes de preparar a execução')
    required_roles={'diffusion','text_encoder','vae'} if model['family'] in ('wan21','wan22') else {'checkpoint'}
    if model['family']=='native':
        from .media_files import ROLES
        primary=set(components) & {'model','diffusion-model'}
        if len(primary)!=1 or set(components)-primary-set(ROLES):
            raise ValueError('Componentes inválidos')
        required_roles={c['role'] for c in model['components']}
    if set(components)!=required_roles:raise ValueError('Os componentes obrigatórios estão incompletos')
    checked={}
    for role,value in components.items():
        path=Path(value).resolve()
        if not path.is_file():raise ValueError('Arquivo de componente ausente: '+role)
        checked[role]=str(path)
    options=set(capabilities.get('options',[]))
    argv=[str(executable)]
    def add(option,value=None):
        if option not in options:raise ValueError('O executável instalado não suporta --'+option)
        argv.append('--'+option)
        if value is not None:argv.append(str(value))
    video=p.task=='text-to-video'
    add('mode','vid_gen' if video else 'img_gen')
    if model['family']=='native':
        for flag,path in checked.items():
            add(flag,path)
    elif model['family'] in ('wan21','wan22'):
        for role,flag in [('diffusion','diffusion-model'),('text_encoder','t5xxl'),('vae','vae')]:add(flag,checked[role])
    else:add('model',checked['checkpoint'])
    add('prompt',p.prompt);add('negative-prompt',p.negative_prompt)
    # The job folder is the process cwd. Keep directory names out of the CLI's printf pattern.
    add('output','frame_%06d.png' if video else 'image.png')
    if video:add('output-begin-idx',0)
    for flag,value in [('width',p.width),('height',p.height),('steps',p.steps),('seed',p.seed),
                       ('threads',p.threads),('sampling-method',p.sampler),('cfg-scale',p.cfg_scale)]:add(flag,value)
    if video:
        add('video-frames',p.frames);add('flow-shift',p.flow_shift)
    device='cpu' if p.backend=='cpu' else p.backend+str(p.device_index)
    assignments=['te='+('cpu' if p.text_encoder_cpu else device),
                 'vae='+('cpu' if p.vae_cpu else device),'diffusion='+device]
    add('backend',','.join(assignments))
    # Disable automatic device reassignment: selecting Vulkan must not silently
    # turn into an unapproved CPU run. Parameter offload is an explicit choice.
    add('auto-fit','off')
    # Map supported Wan and SD 1.5 weights on demand without changing precision.
    if 'mmap' in options and (video or model['family']=='sd15'):add('mmap')
    if video and p.cfg_scale==1 and 'disable-prefetch' in options:
        add('disable-prefetch')
    if p.offload_to_cpu:add('offload-to-cpu')
    if p.vae_tiling:add('vae-tiling')
    if p.flash_attention!='auto':add('flash-attn',p.flash_attention)
    if p.max_vram_gib is not None:
        if p.backend=='cpu':raise ValueError('Limite de VRAM requer uma GPU')
        add('max-vram',device+'='+str(p.max_vram_gib))
    return argv

def detect_hardware(directory):
    directory=Path(directory).resolve()
    while not directory.exists() and directory!=directory.parent:directory=directory.parent
    ram=psutil.virtual_memory()
    cpu=platform.processor()
    instructions=[]
    if os.name=='nt':
        import ctypes
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
                cpu=winreg.QueryValueEx(key,'ProcessorNameString')[0].strip()
        except OSError:
            pass
        for feature,name in [(6,'sse'),(10,'sse2'),(39,'avx'),(40,'avx2')]:
            if ctypes.windll.kernel32.IsProcessorFeaturePresent(feature):instructions.append(name)
    elif Path('/proc/cpuinfo').is_file():
        text=Path('/proc/cpuinfo').read_text(errors='replace')
        match=re.search(r'^flags\s*:\s*(.*)$',text,re.M)
        if match:instructions=sorted(set(match.group(1).split()) & {'sse','sse2','sse4_1','sse4_2','avx','avx2','avx512f','fma','f16c','bmi2'})
    return dict(cpu=cpu,system=platform.platform(),cpu_logical=psutil.cpu_count(),
                cpu_physical=psutil.cpu_count(logical=False),instructions=instructions,
                ram_total=ram.total,ram_available=ram.available,disk_free=shutil.disk_usage(directory).free,
                disk_path=str(directory),devices=[],vram_total=None,vram_available=None,
                vram_note='VRAM não medida. A detecção do motor e o teste físico ainda são necessários.',
                gpu_detection='pending-native-probe',backend_inference_validated=False,hardware_certified=False)

def probe_engine(executable, *, help_args=None):
    path=Path(executable).resolve()
    if not path.is_file():raise ValueError('Executável do Central Media Engine não encontrado')
    if os.name=='nt' and path.suffix.lower()!='.exe':raise ValueError('Selecione um executável .exe, não um script')
    lines=[]
    result=run_owned([str(path),*(help_args if help_args is not None else ['--help'])],
                     path.parent,lines.append,timeout=30)
    help_text='\n'.join(lines)
    if result.get('timed_out'):raise ValueError('O diagnóstico --help excedeu o tempo limite')
    if result['returncode']:raise ValueError('O diagnóstico --help do motor falhou: '+help_text[-2000:])
    sha=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):sha.update(block)
    return dict(executable=str(path),sha256=sha.hexdigest(),help=help_text,
                capabilities=cli_capabilities(help_text),inference_validated=False,
                expected_revision=ENGINE_REVISION,revision_verified=False)

def _stop_tree(process, job=None):
    if job is not None:
        job.terminate()
        try:process.wait(timeout=3)
        except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)
        return
    # The process group remains ours even after its leader exits.
    try:parent=psutil.Process(process.pid);children=parent.children(recursive=True)
    except psutil.NoSuchProcess:parent=None;children=[]
    try:os.killpg(process.pid,signal.SIGTERM)
    except ProcessLookupError:return
    if parent is not None:
        try:process.wait(timeout=1)
        except subprocess.TimeoutExpired:pass
    if children:psutil.wait_procs(children,timeout=1)
    elif parent is None:threading.Event().wait(.15)
    try:os.killpg(process.pid,signal.SIGKILL)
    except ProcessLookupError:pass

def run_owned(argv, directory, on_line, *, cancelled=lambda:False, timeout=None, on_metrics=None):
    if not isinstance(argv,list) or not argv or not all(isinstance(x,str) for x in argv):
        raise ValueError('Argumentos do motor inválidos')
    started=time.monotonic()
    if cancelled():return dict(returncode=None,cancelled=True,elapsed=0,peak_ram_bytes=0)
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    process,job=start_owned(argv,cwd=directory,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',
                             shell=False,start_new_session=os.name!='nt',
                             creationflags=(subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP) if os.name=='nt' else 0)
    finished=threading.Event();state=dict(cancelled=False,timed_out=False,peak_ram_bytes=0)
    def watch():
        last_sample = None
        while not finished.wait(.05):
            try:
                parent=psutil.Process(process.pid)
                processes=[parent]+parent.children(recursive=True)
                rss=0
                for child in processes:
                    try:rss+=child.memory_info().rss
                    except psutil.NoSuchProcess:pass
                if on_metrics:
                    available=psutil.virtual_memory().available
                    state['minimum_available_bytes']=min(available,state.get('minimum_available_bytes',available))
                if on_metrics and available < 768 * 1024**2:
                    state['low_memory'] = True
                    _stop_tree(process,job)
                    return
                state['peak_ram_bytes']=max(state['peak_ram_bytes'],rss)
                elapsed = time.monotonic() - started
                if on_metrics and (last_sample is None or elapsed - last_sample >= .5):
                    on_metrics(dict(pid=process.pid, rss=rss, peak_rss=state['peak_ram_bytes'], elapsed=elapsed))
                    last_sample = elapsed
            except (psutil.NoSuchProcess, psutil.AccessDenied):pass
            expired=timeout is not None and time.monotonic()-started>timeout
            if cancelled() or expired:
                state['cancelled']=bool(cancelled());state['timed_out']=expired
                _stop_tree(process,job);return
            if process.poll() is not None:
                _stop_tree(process,job);return
    watcher=threading.Thread(target=watch,name='central-media-owned-process',daemon=True);watcher.start()
    try:
        for line in iter(lambda:process.stdout.readline(65536),''):on_line(line.rstrip('\r\n'))
        code=process.wait()
    except BaseException:
        _stop_tree(process,job);raise
    finally:
        finished.set();watcher.join(timeout=4)
        process.stdout.close()
        try:_stop_tree(process,job)
        finally:
            if job is not None:job.close()
    return dict(returncode=code,elapsed=time.monotonic()-started,**state)
