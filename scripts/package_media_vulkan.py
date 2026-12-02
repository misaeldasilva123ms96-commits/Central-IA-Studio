"""Package our pinned Vulkan build and all its licenses, with provenance."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
source=Path(sys.argv[1]).resolve();build=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve()
revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()
if revision!='f93d45bb33bccf15ccfd8df63202b63431c7dc83':raise ValueError('Unexpected multimedia source revision')
out.mkdir(parents=True,exist_ok=True)
binaries=list(build.glob('bin/Release/*.dll'))+list(build.glob('bin/Release/sd-cli.exe'))
if not any(p.name=='sd-cli.exe' for p in binaries):raise ValueError('Compiled sd-cli is missing')
for path in binaries:shutil.copy2(path,out/path.name)
for path in source.rglob('*'):
    if '.git' in path.parts or not path.is_file():continue
    if path.name.upper().startswith(('LICENSE','COPYING','NOTICE')):
        target=out/'licenses'/path.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
result=subprocess.run([str(out/'sd-cli.exe'),'--help'],cwd=out,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=30)
if result.returncode:raise RuntimeError(result.stdout+result.stderr)
(out/'help.txt').write_text(result.stdout+result.stderr,encoding='utf-8')
files={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file()}
manifest=dict(kind='central-media-vulkan',revision=revision,files=files,inference_validated=False,rx550_physically_validated=False,
              compilation='MSVC x64, Vulkan SDK 1.4.328.1, dynamic GGML backends and CPU variants')
(out/'component.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('MEDIA_VULKAN_COMPILED '+json.dumps(dict(revision=revision,files=list(files),inference_validated=False)),flush=True)
