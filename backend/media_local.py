"""Recognize local image and video weights without loading tensors or trusting filenames."""
import hashlib
import struct
from pathlib import Path

from .media_files import files, header, classify, suggestions, ROLES
from .media_catalog import builtin_models
from .media_downloads import verify_file, DownloadCancelled


def family(info):
    shapes = info.get('wan_shapes', {})
    for width, channels, name in ((1536, 16, 'wan21'), (3072, 48, 'wan22')):
        if (all(shapes.get(f'blocks.{i}.self_attn.q.weight') == [width, width] for i in (0, 29))
                and shapes.get('head.head.weight') == [width, channels*4]
                and shapes.get('patch_embedding.weight') in
                ([2, 2, 1, channels, width], [2, 2, 1, channels*width])):
            return name


def scan(root, packages):
    root = Path(root).resolve()
    known = {Path(p).resolve() for key, pkg in packages.items() if not key.startswith('local-')
             for p in pkg['paths'].values()}
    seen = set()
    options=list(files(root))
    for path in options:
        try:
            if path in known or path in seen:
                continue
            seen.add(path)
            stat=path.stat()
            info=header(path,stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns)
            if not info or info.get('tensors',1)==0:
                continue
            kind=family(info)
            tasks=classify(path,info)
            if not kind and not tasks:
                continue
            identity = str((path, stat.st_size, stat.st_mtime_ns))
            mid = 'local-' + hashlib.sha256(identity.encode()).hexdigest()
            if not kind:
                pkg=packages.get(mid,{})
                mapping=pkg.get('paths') or suggestions(path,options,info)
                components=[]
                for role,filename in mapping.items():
                    f=Path(filename)
                    components.append(dict(role=role,filename=f.name,size=f.stat().st_size if f in options else 0,
                                           sha256=pkg.get('source_hashes',{}).get(role)))
                yield dict(id=mid,local=True,local_path=str(path),family='native',name=path.stem,
                           capabilities=tasks,architecture=info.get('general.architecture') or 'Detecção pelo motor',
                           categories=['Imagem' if t=='text-to-image' else 'Vídeo' for t in tasks],
                           quantization=info.get('quantization'),experimental=True,components=components,
                           suggested=mapping,inference_validated=False)
                continue
            model = next(m for m in builtin_models() if m['family'] == kind)
            model.update(id=mid, name=path.stem, local=True, validated_runs=[],
                         quantization=info.get('quantization'), description='GGUF local experimental',
                         local_path=str(path))
            model['components'][0] = dict(role='diffusion', filename=path.name, size=stat.st_size,
                sha256=packages.get(mid, {}).get('source_hashes', {}).get('diffusion'))
            yield model
        except (OSError, ValueError, struct.error, OverflowError, TypeError, RecursionError):
            continue


def digest(path, stopped):
    sha = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024*1024), b''):
            if stopped():
                raise DownloadCancelled()
            sha.update(chunk)
    return sha.hexdigest()


def register(service, model, root, stopped, selection=None):
    if model['family']=='native':
        mapping=selection or model['suggested']
        primary=set(mapping) & {'model','diffusion-model'}
        if len(primary)!=1 or set(mapping)-primary-set(ROLES) or mapping[next(iter(primary))]!=model['local_path']:
            raise ValueError('Seleção de componentes inválida.')
        allowed={str(p) for p in files(root)}
        if not set(mapping.values()) <= allowed:
            raise ValueError('Componente fora da pasta ou ausente.')
        hashes={}
        previous=service.db.package(model['id'])
        for role,filename in mapping.items():
            hashes[role]=digest(filename,stopped)
            if previous and (previous['paths'].get(role)!=filename or previous['source_hashes'].get(role)!=hashes[role]):
                raise ValueError('Componente alterado. Desvincule o modelo e verifique sua origem.')
        if previous and set(previous['paths'])!=set(mapping):
            raise ValueError('Desvincule o modelo antes de alterar componentes.')
        if stopped():
            raise DownloadCancelled()
        service.db.register_package(model['id'],dict(paths=mapping,owned={},root=str(root),source_hashes=hashes))
        return dict(progress=None,error=None)
    path = Path(model['local_path'])
    paths = {'diffusion': str(path)}
    components = model['components']
    hashes = {'diffusion': digest(path, stopped)}
    if components[0]['sha256'] and components[0]['sha256'] != hashes['diffusion']:
        raise ValueError('O GGUF foi alterado. Confira a origem do arquivo.')
    candidates = list(service.local_components(model, root))
    for c in components[1:]:
        if stopped():
            raise DownloadCancelled()
        match = next((p for p in candidates if verify_file(p, c)), None)
        if not match:
            raise ValueError('Instale o pacote base ou coloque na pasta de modelos o componente: '+c['filename'])
        paths[c['role']] = str(match)
        hashes[c['role']] = c['sha256']
    if stopped():
        raise DownloadCancelled()
    service.db.register_package(model['id'], dict(paths=paths, owned={}, root=str(root), source_hashes=hashes))
    return dict(progress=None, error=None)
