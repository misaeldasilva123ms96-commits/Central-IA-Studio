"""Trusted, pinned multimedia runtimes; downloaded scripts are never installed."""
import hashlib,json,os,re,shutil,stat,time,uuid,zipfile
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from .runtime import resource_root
from .media_downloads import DownloadCancelled

RUNTIME_SPECS={
  "cpu": {
    "url": "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1171-f93d45b/sd-master-f93d45b-bin-win-cpu-x64.zip",
    "sha256": "edd4cd388e2d18eddfdd8f04b911342b998f2f388fccf83cab26b9e8827ec28c",
    "size": 19101774,
    "revision": "f93d45bb33bccf15ccfd8df63202b63431c7dc83",
    "filename": "sd-cli.exe",
    "license": "MIT"
  },
  "vulkan": {
    "url": "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1171-f93d45b/sd-master-f93d45b-bin-win-vulkan-x64.zip",
    "sha256": "9373dc79588d8c251dd7d775ec2b75008515f354b4de836b33b64bf3848f3a96",
    "size": 31139756,
    "revision": "f93d45bb33bccf15ccfd8df63202b63431c7dc83",
    "filename": "sd-cli.exe",
    "license": "MIT"
  },
  "ffmpeg": {
    "url": "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-11-30-12-45/ffmpeg-n8.1.3-1018-g945159fc5b-win64-lgpl-shared-8.1.zip",
    "sha256": "ee25bbe9f737686b2184ff119cada3f3db3371e73d9a5839c63feaee84537d4e",
    "size": 81589449,
    "release": "autobuild-2026-11-30-12-45",
    "license": "LGPL build; consult bundled LICENSE.txt and ffmpeg -L",
    "revision": "945159fc5ba05803b630b64bfe62ace6d50b85ad",
    "filename": "ffmpeg.exe"
  }
}
def file_sha(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):value.update(chunk)
    return value.hexdigest()

def trusted_url(url,initial=False):
    parts=urlsplit(url);host=(parts.hostname or '').lower()
    if parts.scheme!='https' or parts.username or parts.password or parts.port not in (None,443):return False
    if initial:
        return any(url.startswith(prefix) for prefix in (
            'https://github.com/leejet/stable-diffusion.cpp/releases/download/',
            'https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/'))
    return host in ('github.com','api.github.com','objects.githubusercontent.com','release-assets.githubusercontent.com')

def download_archive(spec,target,client,*,authorized=False,cancelled=lambda:False,progress=lambda value:None):
    if authorized is not True:raise ValueError('É necessária autorização para instalar componentes')
    if not trusted_url(spec['url'],True) or not re.fullmatch('[0-9a-f]{64}',spec['sha256']) or type(spec['size'])is not int or spec['size']<=0:
        raise ValueError('Fonte de componente inválida')
    target=Path(target).resolve();target.parent.mkdir(parents=True,exist_ok=True)
    if target.is_file() and target.stat().st_size==spec['size'] and file_sha(target)==spec['sha256']:return target
    if shutil.disk_usage(target.parent).free<spec['size']+16*1024*1024:raise ValueError('Sem espaço para o componente')
    temporary=target.with_name(target.name+'.part')
    if temporary.is_symlink() or target.is_symlink():raise ValueError('Link de componente não permitido')
    url=spec['url']
    for redirect in range(6):
        with client.stream('GET',url,follow_redirects=False,headers={'Accept-Encoding':'identity'}) as response:
            if response.status_code in (301,302,303,307,308):
                url=urljoin(url,response.headers.get('location',''))
                if redirect==5 or not trusted_url(url):raise ValueError('Redirecionamento de componente não autorizado')
                continue
            response.raise_for_status();received=0;sha=hashlib.sha256();started=time.monotonic()
            try:
                with temporary.open('wb') as stream:
                    for block in response.iter_bytes(1024*1024):
                        if cancelled():raise DownloadCancelled('Instalação cancelada')
                        received+=len(block)
                        if received>spec['size']:raise ValueError('Componente excedeu o tamanho da fonte')
                        sha.update(block);stream.write(block)
                        progress(dict(received=received,total=spec['size'],remaining=spec['size']-received,
                                      bytes_per_second=received/max(.001,time.monotonic()-started),verified=False))
                if received!=spec['size'] or sha.hexdigest()!=spec['sha256']:raise ValueError('SHA-256 ou tamanho do componente incorreto')
                if cancelled():raise DownloadCancelled('Instalação cancelada')
                temporary.replace(target);progress(dict(received=received,total=received,remaining=0,verified=True,bytes_per_second=0))
                return target
            except BaseException:
                temporary.unlink(missing_ok=True);raise
    raise ValueError('Muitos redirecionamentos')

def safe_extract_zip(archive,destination):
    destination=Path(destination).resolve()
    with zipfile.ZipFile(archive) as source:
        entries=source.infolist()
        if len(entries)>20000 or sum(i.file_size for i in entries)>2*1024**3:raise ValueError('Arquivo de componente excessivo')
        for info in entries:
            name=info.filename.replace('\\','/')
            if ':' in name or '\x00' in name:raise ValueError('Caminho de componente inválido')
            path=(destination/name).resolve()
            if not path.is_relative_to(destination) or (info.external_attr>>16)&0o170000==stat.S_IFLNK:
                raise ValueError('Caminho ou link fora da pasta do componente')
        destination.mkdir(parents=True,exist_ok=True)
        for info in entries:
            path=(destination/info.filename.replace('\\','/')).resolve()
            if info.is_dir() or path.suffix.lower() not in ('.exe','.dll','.txt','.md','.json'):continue
            path.parent.mkdir(parents=True,exist_ok=True)
            with source.open(info) as original,path.open('wb') as output:shutil.copyfileobj(original,output)
    return destination

class RuntimeComponents:
    def __init__(self,store):
        self.store=store
    def roots(self,config,kind):
        return [Path(config.components_directory)/kind,resource_root()/'media'/kind,
                resource_root()/'work/media-runtime'/kind]
    def locate(self,config,kind):
        custom=getattr(config,'ffmpeg' if kind=='ffmpeg' else 'engine_'+kind,'')
        if custom:return Path(custom).resolve() if Path(custom).is_file() else None
        filename='ffmpeg.exe' if kind=='ffmpeg' else 'sd-cli.exe'
        for root in self.roots(config,kind):
            if (root/filename).is_file():return (root/filename).resolve()
        return None
    def status(self,config):
        return {kind:dict(available=bool(self.locate(config,kind)),bundled=any((r/RUNTIME_SPECS[kind]['filename']).is_file() for r in self.roots(config,kind)[1:]),
                          download_bytes=RUNTIME_SPECS[kind]['size'],revision=RUNTIME_SPECS[kind]['revision'])
                for kind in RUNTIME_SPECS}
    def verify(self,path):
        path=Path(path);manifest=path.parent/'component.json'
        if not manifest.is_file():return dict(executable=str(path),source='external-selected',source_revision_verified=False)
        data=json.loads(manifest.read_text(encoding='utf-8'))
        for name,sha in data.get('files',{}).items():
            target=(path.parent/name).resolve()
            if not target.is_relative_to(path.parent.resolve()) or not target.is_file() or file_sha(target)!=sha:
                raise ValueError('Componente modificado ou incompleto: '+name)
        return data
    def ensure(self,config,kind,client,*,authorized=False,cancelled=lambda:False,progress=lambda value:None):
        path=self.locate(config,kind)
        if path:
            self.verify(path);return path
        if kind not in RUNTIME_SPECS:raise ValueError('Backend sem componente distribuído')
        if os.name!='nt':raise ValueError('Selecione um sd-cli/FFmpeg nativo nas configurações avançadas; os componentes distribuídos são Windows x64')
        if authorized is not True:raise ValueError('Autorize a instalação dos componentes necessários')
        spec=RUNTIME_SPECS[kind];root=Path(config.components_directory).resolve();root.mkdir(parents=True,exist_ok=True)
        stage=root/('staging-'+uuid.uuid4().hex);stage.mkdir()
        try:
            archive=download_archive(spec,stage/'runtime.zip',client,authorized=True,cancelled=cancelled,progress=progress)
            extracted=safe_extract_zip(archive,stage/'extracted')
            binaries=[p for p in extracted.rglob(spec['filename']) if p.is_file()]
            if len(binaries)!=1:raise ValueError('Executável esperado ausente ou duplicado no componente')
            final=stage/'normalized';final.mkdir()
            for candidate in binaries[0].parent.iterdir():
                if candidate.is_file() and candidate.suffix.lower() in ('.exe','.dll'):
                    if candidate.suffix.lower()=='.exe' and candidate.name not in ('sd-cli.exe','ffmpeg.exe','ffprobe.exe'):continue
                    shutil.copy2(candidate,final/candidate.name)
            for candidate in extracted.rglob('*'):
                if candidate.is_file() and candidate.suffix.lower() in ('.txt','.md'):
                    target=final/'licenses'/candidate.relative_to(extracted);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(candidate,target)
            files={p.relative_to(final).as_posix():file_sha(p) for p in final.rglob('*') if p.is_file()}
            (final/'component.json').write_text(json.dumps(dict(kind=kind,revision=spec['revision'],archive_sha256=spec['sha256'],source_url=spec['url'],license=spec['license'],files=files),indent=2),encoding='utf-8')
            destination=root/kind
            if destination.exists():raise ValueError('Pasta de componente já existe; preserve-a antes de reparar')
            final.replace(destination)
            return destination/spec['filename']
        finally:shutil.rmtree(stage)
