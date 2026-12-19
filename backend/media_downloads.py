"""Authorized streaming downloads. No network is performed at import or startup."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import time
from urllib.parse import urlsplit, urljoin
from .media_catalog import validate_component, component_target

class DownloadCancelled(Exception):
    pass

def _digest(path):
    sha=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):sha.update(block)
    return sha.hexdigest()

def verify_file(path, component):
    validate_component(component)
    path=Path(path)
    return path.is_file() and path.stat().st_size==component['size'] and _digest(path)==component['sha256']

def _safe_path(path, root):
    if path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError('Arquivo aponta para fora da pasta de modelos')

def _redirect_allowed(url):
    parts=urlsplit(url)
    host=(parts.hostname or '').lower()
    return (parts.scheme=='https' and not parts.username and not parts.password and
            parts.port in (None,443) and
            (host=='huggingface.co' or host.endswith('.huggingface.co') or
             host=='hf.co' or host.endswith('.hf.co')))

def download_component(component, root, client, *, authorized=False,
                       cancelled=lambda:False, progress=lambda event:None,
                       chunk_size=1024*1024):
    if authorized is not True:
        raise ValueError('É necessária autorização antes do download')
    validate_component(component)
    root=Path(root).resolve()
    target=component_target(root,component)
    partial=target.with_name(target.name+'.part')
    metadata=target.with_name(target.name+'.part.json')
    temporary=metadata.with_name(metadata.name+'.tmp')
    for path in (target,partial,metadata,temporary):_safe_path(path,root)
    target.parent.mkdir(parents=True,exist_ok=True)
    if verify_file(target,component):
        progress(dict(received=component['size'],remaining=0,total=component['size'],bytes_per_second=0,verified=True))
        return target
    checkpoint={}
    try:checkpoint=json.loads(metadata.read_text(encoding='utf-8'))
    except (OSError,ValueError):pass
    offset=partial.stat().st_size if partial.is_file() else 0
    trusted=(0<offset<component['size'] and checkpoint.get('received')==offset and
             checkpoint.get('source')==component['url'] and checkpoint.get('expected')==component['sha256'] and
             checkpoint.get('partial_sha256')==_digest(partial))
    if not trusted:
        offset=0
        partial.unlink(missing_ok=True);metadata.unlink(missing_ok=True)
        checkpoint={}
    if shutil.disk_usage(root).free < component['size']-offset+16*1024*1024:
        raise ValueError('Sem espaço livre suficiente para concluir o download')
    if cancelled():raise DownloadCancelled('Download cancelado')
    headers={'Accept-Encoding':'identity'}
    if offset:
        headers['Range']=f'bytes={offset}-'
        if checkpoint.get('etag'):headers['If-Range']=checkpoint['etag']
    url=component['url']
    # Follow only the public HF/CDN trust boundary; never a model-provided URL.
    for redirect in range(6):
        with client.stream('GET',url,headers=headers,follow_redirects=False) as response:
            if response.status_code in (301,302,303,307,308):
                url=urljoin(url,response.headers.get('location',''))
                if redirect==5 or not _redirect_allowed(url):
                    raise ValueError('Destino de redirecionamento não autorizado')
                continue
            response.raise_for_status()
            if response.status_code==206:
                expected=f'bytes {offset}-{component["size"]-1}/{component["size"]}'
                if response.headers.get('content-range')!=expected:
                    raise ValueError('Resposta de retomada inválida')
                if checkpoint.get('etag') and response.headers.get('etag') not in (None,checkpoint['etag']):
                    raise ValueError('Fonte mudou durante a retomada')
            elif response.status_code==200:
                offset=0
            else:raise ValueError('Resposta inesperada do servidor de downloads')
            sha=hashlib.sha256()
            if offset:
                with partial.open('rb') as stream:
                    for block in iter(lambda:stream.read(1024*1024),b''):sha.update(block)
            received=offset;started=time.monotonic()
            def save_checkpoint():
                value=dict(source=component['url'],expected=component['sha256'],received=received,
                           partial_sha256=sha.hexdigest(),etag=response.headers.get('etag'))
                temporary.write_text(json.dumps(value),encoding='utf-8')
                os.replace(temporary,metadata)
            try:
                with partial.open('ab' if offset else 'wb') as stream:
                    for block in response.iter_bytes(chunk_size=chunk_size):
                        if cancelled():raise DownloadCancelled('Download cancelado')
                        if received+len(block)>component['size']:
                            raise ValueError('Download excedeu o tamanho informado na fonte')
                        stream.write(block);sha.update(block);received+=len(block)
                        elapsed=max(time.monotonic()-started,0.001)
                        progress(dict(received=received,total=component['size'],remaining=component['size']-received,
                                      bytes_per_second=(received-offset)/elapsed,verified=False))
                    stream.flush();os.fsync(stream.fileno())
            finally:
                save_checkpoint()
            if received!=component['size'] or sha.hexdigest()!=component['sha256']:
                partial.unlink(missing_ok=True);metadata.unlink(missing_ok=True)
                raise ValueError('Integridade SHA-256 ou tamanho do download incorreto')
            if cancelled():raise DownloadCancelled('Download cancelado')
            _safe_path(target,root)
            os.replace(partial,target);metadata.unlink(missing_ok=True)
            progress(dict(received=received,total=received,remaining=0,bytes_per_second=(received-offset)/max(time.monotonic()-started,0.001),verified=True))
            return target
    raise ValueError('Limite de redirecionamento excedido')
