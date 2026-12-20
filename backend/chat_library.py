"""Optional, explicitly requested GGUF. No calls to the Hub at startup."""
from pathlib import Path
import threading

import httpx
import psutil
from fastapi import HTTPException
from .gguf import discover
from .media_catalog import _component, component_target
from .media_downloads import download_component, verify_file, DownloadCancelled

CODER = _component('chat', 'Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF',
                   'f86cb2c1fa58255f8052cc32aeede1b7482d4361',
                   'qwen2.5-coder-1.5b-instruct-q4_k_m.gguf', 1117320768,
                   'cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046')


def advice(hardware, available):
    cores = hardware.get('cpu_physical') or hardware.get('cpu_logical') or 1
    gpu = any(d.get('backend') in ('cuda','vulkan') for d in hardware.get('devices', []))
    # Shared GPU memory is not additional RAM. Use CPU measurements as the floor.
    reserve = 3072 if gpu and not hardware.get('vram_total') else 2816
    ok = cores >= 2 and hardware.get('ram_total',0) >= 7*1024**3 and available >= reserve*1024**2
    return dict(recommended=ok, cores=cores, gpu=gpu, free_mib=available//1024**2,
                required_mib=reserve, size=CODER['size'])


class ChatLibrary:
    def __init__(self, directory):
        self.root = Path(directory)/'chat-packages'
        self.busy = threading.Lock()
        self.cancel = threading.Event()
        self.progress = {}

    def scan(self, folders):
        target = component_target(self.root, CODER)
        result = discover(folders)
        if target.is_file() and not any(m['path']==str(target) for m in result['models']):
            extra = discover([target.parent])
            result['models'].extend(m for m in extra['models'] if m['path']==str(target))
        return result

    def match(self, models):
        for m in models:
            if m['size']==CODER['size'] and verify_file(Path(m['path']), CODER):
                return m['path']

    def install(self, folders, client):
        if not self.busy.acquire(False):
            raise HTTPException(409,'Download em andamento.')
        try:
            self.cancel.clear()
            self.progress = {}
            existing = self.match(self.scan(folders)['models'])
            if existing:
                return dict(path=existing, reused=True)
            target = component_target(self.root, CODER)
            if target.exists():
                raise ValueError('Arquivo local divergente. Preserve-o e confira a biblioteca.')
            path = download_component(CODER,self.root,client,authorized=True,
                                      cancelled=self.cancel.is_set,progress=self.progress.update)
            return dict(path=str(path), reused=False)
        finally:
            self.busy.release()


def mount(app, library, folders, media):
    @app.get('/api/chat-model/status')
    def status():
        return dict(**advice(media.hardware,psutil.virtual_memory().available),
                    downloading=library.busy.locked(),progress=library.progress.copy())

    @app.post('/api/chat-model/cancel')
    def cancel():
        library.cancel.set()
        return {'ok':True}

    @app.post('/api/chat-model/install')
    def install(confirmed: bool=False):
        if not confirmed:
            raise ValueError('Confirme a licença Apache 2.0 e o download.')
        try:
            with httpx.Client(timeout=60,follow_redirects=False) as client:
                return library.install(folders(), client)
        except DownloadCancelled:
            raise ValueError('Download interrompido. Tente novamente para retomar.') from None
        except (httpx.HTTPError,OSError):
            raise ValueError('Confira a conexão com o Hugging Face e o espaço em disco.') from None
