"""Prepare one verified media payload for both Windows distributions."""
import base64,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import httpx
from backend.media_components import RuntimeComponents,file_sha,RUNTIME_SPECS
from backend.media_config import MediaConfig
from backend.media_native import probe_engine
from backend.media_exports import probe_ffmpeg

def git_artifact(run,name,destination):
    subprocess.run(['gh','run','download',str(run),'-n',name,'-D',str(destination)],cwd=ROOT,check=True)
def main():
    root=ROOT/'work/media-runtime';root.mkdir(parents=True,exist_ok=True)
    config=MediaConfig(models_directory=str(ROOT/'work/no-models'),outputs_directory=str(ROOT/'work/no-outputs'),components_directory=str(root))
    manager=RuntimeComponents(None)
    with httpx.Client(timeout=httpx.Timeout(90,connect=30),trust_env=False) as client:
        cpu=manager.ensure(config,'cpu',client,authorized=True)
        ffmpeg=manager.ensure(config,'ffmpeg',client,authorized=True)
        # Reuse our successful source build; never treat unrelated failing RED
        # tests in that development run as a Vulkan compilation failure.
        vk=root/'vulkan'
        if not (vk/'sd-cli.exe').is_file():
            git_artifact(46922716187,'Central-Media-Engine-Vulkan-f93d45b',vk)
        data=manager.verify(vk/'sd-cli.exe')
        if data.get('revision')!='f93d45bb33bccf15ccfd8df63202b63431c7dc83':raise ValueError('Unexpected Vulkan revision')
        for candidate in (vk/'licenses').rglob('*'):
            if candidate.is_file():
                target=cpu.parent/'licenses/upstream'/candidate.relative_to(vk/'licenses')
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(candidate,target)
        licenses=['thirdparty/zip.c','thirdparty/miniz.h']
        for name in licenses:
            url='https://raw.githubusercontent.com/leejet/stable-diffusion.cpp/f93d45bb33bccf15ccfd8df63202b63431c7dc83/'+name
            response=client.get(url);response.raise_for_status()
            target=cpu.parent/'licenses/upstream'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(response.content)
    # Files from the official VS redistributable directory are legal runtime
    # payloads; no VC installer or administrative operation is needed by users.
    vswhere=Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Microsoft Visual Studio/Installer/vswhere.exe'
    vs=Path(subprocess.check_output([str(vswhere),'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip())
    folders=list((vs/'VC/Redist/MSVC').glob('*/x64/Microsoft.VC143.CRT'))
    if not folders:raise ValueError('MSVC redistributable runtime missing from build machine')
    crt=max(folders,key=lambda p:tuple(int(x) for x in p.parents[1].name.split('.')))
    for kind in ('cpu','vulkan'):
        destination=root/kind
        for path in crt.glob('*.dll'):shutil.copy2(path,destination/path.name)
        (destination/'licenses/Microsoft-VC-Runtime.txt').write_text(
            'Microsoft Visual C++ Runtime redistributable DLLs from the official Visual Studio REDIST directory.\n'
            'Redistribution documentation and terms: https://learn.microsoft.com/cpp/windows/redistributing-visual-cpp-files\n',encoding='utf-8')
    # Copy the Vulkan loader shipped by the signed SDK when available.
    loader_candidates=[Path(os.environ.get('VULKAN_SDK','C:/VulkanSDK/1.4.328.1'))/'Bin/vulkan-1.dll',
                       Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/vulkan-1.dll']
    for candidate in loader_candidates:
        if candidate.is_file():shutil.copy2(candidate,root/'vulkan/vulkan-1.dll');break
    for kind in ('cpu','vulkan','ffmpeg'):
        destination=root/kind;manifest=destination/'component.json'
        metadata=json.loads(manifest.read_text(encoding='utf-8'))
        metadata['files']={p.relative_to(destination).as_posix():file_sha(p) for p in sorted(destination.rglob('*')) if p.is_file() and p!=manifest}
        metadata['experimental']=True;metadata['rx550_physically_validated']=False
        manifest.write_text(json.dumps(metadata,indent=2),encoding='utf-8')
        manager.verify(destination/('ffmpeg.exe' if kind=='ffmpeg' else 'sd-cli.exe'))
    observed=probe_engine(cpu);ff=probe_ffmpeg(ffmpeg)
    report=dict(cpu=observed,ffmpeg=ff,vulkan=data,models_bundled=False)
    (ROOT/'work/media-runtime-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('MEDIA_RUNTIME_READY '+json.dumps(dict(cpu_sha256=observed['sha256'],cpu_options=observed['capabilities']['options'],
          ffmpeg_encoders=ff['encoders'],ffmpeg_license=ff['license'],vulkan_revision=data['revision'])),flush=True)
    # Collect an existing small evidence artifact, never model weights.
    proof=ROOT/'work/wan-proof'
    git_artifact(46919271948,'Evidencia-Wan-CPU-real',proof)
    record=json.loads((proof/'report.json').read_text(encoding='utf-8'))
    print('WAN_REAL_REPORT '+json.dumps(record,ensure_ascii=True),flush=True)
    picture=proof/'quick/frame_000000.png'
    if picture.is_file():print('WAN_REAL_FRAME_BASE64 '+base64.b64encode(picture.read_bytes()).decode('ascii'),flush=True)

if __name__=='__main__':main()
