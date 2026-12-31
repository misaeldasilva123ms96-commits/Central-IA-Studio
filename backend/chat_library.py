"""Optional, explicitly requested GGUF. No calls to the Hub at startup."""
from pathlib import Path
import platform
import threading
import shutil
from .chat_recommendations import recommend

import httpx
import psutil
from fastapi import HTTPException
from . import desktop_starter
from .gguf import discover
from .runtime import build_info
from .update_bundle import version
from .model_catalog import CatalogCache, refresh
from .media_budget import hardware_profile
from .media_catalog import _component, component_target
from .media_downloads import download_component, verify_file, DownloadCancelled

LEGACY = _component('chat', 'Qwen/Qwen2.5-0.5B-Instruct-GGUF',
                    '9217f5db79a29953eb74d5343926648285ec7e67',
                    'qwen2.5-0.5b-instruct-q4_k_m.gguf', 491400032,
                    '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db')

CODER = _component('chat', 'Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF',
                   'f86cb2c1fa58255f8052cc32aeede1b7482d4361',
                   'qwen2.5-coder-1.5b-instruct-q4_k_m.gguf', 1117320768,
                   'cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046')


def checked_starter():
    return {"path": str(desktop_starter.verify_starter())}


def selector_summary(hardware):
    # Browsing bands only. Never round up the executable model budget.
    total = max(0, hardware.get("ram_total") or 0)
    gib = total / 1024**3
    category = None
    if gib:
        category = next((n for n in (4, 8, 16, 32) if gib <= n), 64 if gib >= 64 else 32)
    return dict(category=category, total_mib=total // 1024**2,
                architecture=platform.machine(), system=platform.system(),
                logical=hardware.get("cpu_logical"),
                gpu_names=[g["name"] for g in hardware.get("gpus") or [] if g.get("name")])


def advice(hardware, available):
    cores = hardware.get('cpu_physical') or hardware.get('cpu_logical') or 1
    devices = hardware.get('devices', [])
    adapters = hardware.get('gpus') or []
    gpu = bool(adapters) or any(d.get('backend') in ('cuda','vulkan') for d in devices)
    dedicated = max((int(g.get('dedicated_bytes') or 0) for g in adapters), default=0)
    # Shared GPU memory is not additional RAM. Use CPU measurements as the floor.
    reserve = 3072 if gpu and dedicated < 2*1024**3 else 2816
    # A logical pair can be a single physical core. Avoid promising the larger model
    # until the CPU topology and, on Windows, the graphics probe are known.
    if hardware.get('cpu_physical') is None:
        cores = max(1, cores // 2)
    pending = 'gpus' in hardware and hardware.get('gpu_detection') in (None, 'pending-native-probe') and not gpu
    if pending:
        reserve = max(reserve, 3072)
    ok = cores >= 2 and hardware.get('ram_total',0) >= 7*1024**3 and available >= reserve*1024**2
    return dict(selector=selector_summary(hardware), profile=hardware_profile(hardware,available), recommended=ok, probing=pending, cores=cores, gpu=gpu, dedicated_mib=dedicated//1024**2, free_mib=available//1024**2,
                required_mib=reserve, size=CODER['size'])


class ChatLibrary:
    def __init__(self, directory):
        self.catalog = CatalogCache(directory)
        self.root = Path(directory)/'chat-packages'
        self.busy = threading.Lock()
        self.cancel = threading.Event()
        self.progress = {}

    def scan(self, folders):
        managed = self.root / 'components'
        return discover([*folders, managed] if managed.is_dir() else folders)

    def catalog_component(self, model_id, digest, current):
        catalog = self.catalog.read()
        model = next((item for item in catalog.models if item.id == model_id), None) if catalog else None
        if not model or model.sha256 != digest:
            raise ValueError('Modelo alterado. Confira o catálogo e confirme novamente.')
        if version('v'+current) < version('v'+model.min_engine):
            raise ValueError('Este modelo requer uma versão mais recente do motor.')
        return dict(model.model_dump(), url=model.url, role='chat', required=True)

    def match(self, models, component=None):
        component = component or CODER
        for m in models:
            if m['size']==component['size'] and verify_file(Path(m['path']), component):
                return m['path']

    def install(self, folders, client, verify_only=False, *, component=None):
        component = component or CODER
        if not self.busy.acquire(False):
            raise HTTPException(409,'Download em andamento.')
        try:
            self.cancel.clear()
            self.progress = {}
            existing = self.match(self.scan(folders)['models'], component)
            if existing:
                return dict(path=existing, reused=True)
            if verify_only:
                raise ValueError('O GGUF local não corresponde ao SHA-256 oficial. O arquivo foi preservado.')
            target = component_target(self.root, component)
            if target.exists():
                raise ValueError('Arquivo local divergente. Preserve-o e confira a biblioteca.')
            path = download_component(component,self.root,client,authorized=True,
                                      cancelled=self.cancel.is_set,progress=self.progress.update)
            return dict(path=str(path), reused=False)
        finally:
            self.busy.release()


def mount(app, library, folders, media):
    @app.get('/api/chat-model/catalog')
    def catalog():
        return library.catalog.read()

    @app.get('/api/chat-model/recommendations')
    def suggestions(purpose: str='chat', max_size_gib: int | None = None):
        if max_size_gib not in (None, 1, 4, 10, 24, 50):
            raise HTTPException(422, 'Faixa de tamanho desconhecida.')
        data = library.catalog.read()
        if data is None:
            return dict(version=None, entries=[], choices={})
        return dict(version=data.version, **recommend(
            data.models, hardware=media.hardware, available=psutil.virtual_memory().available,
            disk=shutil.disk_usage(library.root.parent).free, current=build_info()['version'],
            purpose=purpose, max_size_gib=max_size_gib))

    @app.post('/api/chat-model/catalog/refresh')
    def refresh_catalog(confirmed: bool=False):
        try:
            with httpx.Client(timeout=15, trust_env=False) as client:
                return refresh(library.catalog, client, confirmed=confirmed,
                               current=build_info()["version"])
        except (httpx.HTTPError, OSError):
            raise ValueError('Falha ao consultar o GitHub. O catálogo local foi preservado.') from None

    @app.get('/api/chat-model/status')
    def status():
        starter = desktop_starter.starter_path()
        try:
            present = (starter.is_file() and starter.resolve() == starter
                       and starter.stat().st_size == desktop_starter.SIZE)
        except OSError:
            present = False
        return dict(**advice(media.hardware,psutil.virtual_memory().available),
                    starter_present=present, starter_path=str(starter), starter_size=desktop_starter.SIZE,
                    downloading=library.busy.locked(),progress=library.progress.copy())

    app.post('/api/chat-model/verify-starter')(checked_starter)

    @app.post('/api/chat-model/cancel')
    def cancel():
        library.cancel.set()
        return {'ok':True}

    @app.post('/api/chat-model/catalog/install')
    def catalog_install(model_id: str, sha256: str, confirmed: bool=False):
        if not confirmed:
            raise ValueError('Confirme a licença e o download do modelo.')
        component = library.catalog_component(model_id, sha256, build_info()['version'])
        return transfer(False, component)

    @app.post('/api/chat-model/install')
    def install(confirmed: bool=False, verify_only: bool=False):
        if not confirmed:
            raise ValueError('Confirme a licença Apache 2.0 e o download.')
        return transfer(verify_only, None)

    @app.post('/api/chat-model/legacy')
    def legacy(confirmed: bool=False):
        if not confirmed:
            raise ValueError('Confirme a licença e o download do Qwen2.5.')
        return transfer(False, LEGACY)

    def transfer(verify_only, component):
        try:
            with httpx.Client(timeout=60,follow_redirects=False) as client:
                return library.install(folders(), client, verify_only, component=component)
        except DownloadCancelled:
            raise ValueError('Download interrompido. Tente novamente para retomar.') from None
        except (httpx.HTTPError,OSError):
            raise ValueError('Confira a conexão com o Hugging Face e o espaço em disco.') from None
