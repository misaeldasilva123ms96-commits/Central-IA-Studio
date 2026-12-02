"""Authorized real Wan CPU validation. No weights are uploaded or cached."""
import hashlib,json,os,shutil,sys,time,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import httpx,psutil
from PIL import Image
from backend.media_catalog import get_model
from backend.media_domain import MediaParameters
from backend.media_downloads import download_component
from backend.media_native import probe_engine,run_owned,build_command,detect_hardware
CPU={"url":"https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1171-f93d45b/sd-master-f93d45b-bin-win-cpu-x64.zip","sha256":"edd4cd388e2d18eddfdd8f04b911342b998f2f388fccf83cab26b9e8827ec28c","size":19101774,"revision":"f93d45bb33bccf15ccfd8df63202b63431c7dc83"}
FFMPEG={"url":"https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-11-30-12-45/ffmpeg-n8.1.3-1018-g945159fc5b-win64-lgpl-shared-8.1.zip","sha256":"ee25bbe9f737686b2184ff119cada3f3db3371e73d9a5839c63feaee84537d4e","size":81589449,"release":"autobuild-2026-11-30-12-45","license":"LGPL-2.1-or-later"}
def emit(kind,**values):print('MEDIA_REAL '+json.dumps(dict(event=kind,**values),ensure_ascii=True),flush=True)
def binary(root,name):
    found=[p for p in root.rglob('*') if p.is_file() and p.name.lower()==name]
    if len(found)!=1:raise ValueError('Expected one executable: '+name)
    return found[0]
def install_tool(spec,root):
    root.mkdir(parents=True,exist_ok=True);archive=root/'download.zip'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    sha=hashlib.sha256();received=0
    with opener.open(urllib.request.Request(spec['url'],headers={'User-Agent':'CentralIAStudio-Authorized-CI/0.7'}),timeout=90) as response,archive.open('wb') as output:
        for block in iter(lambda:response.read(1024*1024),b''):
            received+=len(block)
            if received>spec['size']:raise ValueError('Tool archive exceeded source size')
            sha.update(block);output.write(block)
    if received!=spec['size'] or sha.hexdigest()!=spec['sha256']:raise ValueError('Tool SHA-256 mismatch')
    with zipfile.ZipFile(archive) as source:
        if sum(i.file_size for i in source.infolist())>2*1024**3:raise ValueError('Unexpected archive expansion')
        for info in source.infolist():
            path=Path(info.filename.replace('\\','/'));target=(root/path).resolve()
            if path.is_absolute() or not target.is_relative_to(root.resolve()):raise ValueError('Unsafe archive path')
            if info.is_dir() or path.suffix.lower() not in ('.exe','.dll','.txt','.md'):continue
            if (info.external_attr>>16)&0o170000==0o120000:raise ValueError('Archive symlink')
            target.parent.mkdir(parents=True,exist_ok=True)
            with source.open(info) as original,target.open('wb') as output:shutil.copyfileobj(original,output)
    archive.unlink();emit('tool_verified',source=spec['url'],sha256=spec['sha256'],bytes=received)
    return root
def command(argv,folder,log_name,timeout=120):
    lines=[]
    with (folder/log_name).open('w',encoding='utf-8') as output:
        def line(value):lines.append(value);output.write(value+'\n');output.flush()
        result=run_owned([str(x) for x in argv],folder,line,timeout=timeout)
    if result['returncode']!=0 or result.get('timed_out'):raise RuntimeError(log_name+': '+'\n'.join(lines)[-5000:])
    return result,'\n'.join(lines)
def codec(ffmpeg,folder):
    _,encoders=command([ffmpeg,'-hide_banner','-encoders'],folder,'ffmpeg-encoders.txt')
    Image.new('RGB',(128,128),(200,20,30)).save(folder/'codec-fixture.png')
    attempts=[]
    candidates=[('libaom-av1',['-cpu-used','8','-crf','38','-threads','2']),('libsvtav1',['-preset','12','-crf','38','-threads','2']),('h264_mf',['-b:v','1M'])]
    for name,options in candidates:
        if name not in encoders:continue
        try:
            command([ffmpeg,'-y','-hide_banner','-loglevel','error','-loop','1','-framerate','8','-i',folder/'codec-fixture.png','-frames:v','2','-an','-c:v',name,*options,'-pix_fmt','yuv420p','-movflags','+faststart',folder/'codec-test.mp4'],folder,'codec-'+name+'.log')
            emit('codec_verified',encoder=name);return name,options
        except Exception as error:attempts.append(dict(encoder=name,error=str(error)))
    raise RuntimeError('No tested MP4 encoder: '+json.dumps(attempts))
def playback(folder,mp4):
    from playwright.sync_api import sync_playwright
    (folder/'playback.html').write_text('<!doctype html><meta charset="utf-8"><video controls muted src="'+mp4.name+'"></video>',encoding='utf-8')
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--autoplay-policy=no-user-gesture-required'])
        page=browser.new_page();page.goto((folder/'playback.html').as_uri())
        page.wait_for_function("document.querySelector('video').readyState>=2",timeout=45000)
        info=page.locator('video').evaluate('(v)=>({width:v.videoWidth,height:v.videoHeight,duration:v.duration})')
        page.locator('video').evaluate('(v)=>v.play()')
        page.wait_for_function("document.querySelector('video').ended",timeout=45000)
        page.screenshot(path=str(folder/'playback.png'));browser.close()
    return dict(info,played=True)
def export_video(ffmpeg,ffprobe,folder,p,chosen):
    name,options=chosen;mp4=folder/'wan-real.mp4';timings={}
    started=time.monotonic()
    command([ffmpeg,'-y','-hide_banner','-loglevel','error','-framerate',p.fps,'-start_number','0','-i',folder/'frame_%06d.png','-frames:v',p.frames,'-an','-c:v',name,*options,'-pix_fmt','yuv420p','-fps_mode','passthrough','-movflags','+faststart',mp4],folder,'export-mp4.log')
    timings['mp4_seconds']=time.monotonic()-started;started=time.monotonic()
    command([ffmpeg,'-y','-hide_banner','-loglevel','error','-framerate',p.fps,'-start_number','0','-i',folder/'frame_%06d.png','-frames:v',p.frames,'-filter_complex','[0:v]split[a][b];[a]palettegen[p];[b][p]paletteuse','-loop','0',folder/'wan-real.gif'],folder,'export-gif.log')
    timings['gif_seconds']=time.monotonic()-started
    _,text=command([ffprobe,'-v','error','-count_frames','-show_streams','-show_format','-of','json',mp4],folder,'ffprobe.json')
    probe=json.loads(text);stream=next(s for s in probe['streams'] if s['codec_type']=='video')
    if int(stream['nb_read_frames'])!=p.frames or stream['width']!=p.width or stream['height']!=p.height:raise RuntimeError('Export changed frames or dimensions')
    command([ffmpeg,'-v','error','-i',mp4,'-f','null','-'],folder,'decode-mp4.log')
    return dict(encoder=name,probe=probe,playback=playback(folder,mp4),**timings)
def main():
    evidence=ROOT/'work/media-validation-evidence';evidence.mkdir(parents=True,exist_ok=True)
    temporary=Path(os.environ['RUNNER_TEMP'])/('central-authorized-wan-'+str(os.getpid()));temporary.mkdir()
    report=dict(phase='real-inference',model='wan21-t2v-1.3b-q4',engine_revision=CPU['revision'],hardware=detect_hardware(temporary),hardware_certified=False,rx550_physically_validated=False,downloads=[],runs=[],completed=False)
    started=time.monotonic()
    try:
        engine=binary(install_tool(CPU,temporary/'cpu'),'sd-cli.exe')
        tools=install_tool(FFMPEG,temporary/'ffmpeg');ffmpeg=binary(tools,'ffmpeg.exe');ffprobe=binary(tools,'ffprobe.exe')
        observed=probe_engine(engine);(evidence/'engine-help.txt').write_text(observed['help'],encoding='utf-8');report['engine']=observed
        command([ffmpeg,'-version'],evidence,'ffmpeg-version.txt');command([ffmpeg,'-L'],evidence,'ffmpeg-license.txt');chosen=codec(ffmpeg,evidence)
        model=get_model(report['model']);components={}
        with httpx.Client(timeout=httpx.Timeout(90,connect=30),trust_env=False) as client:
            for component in model['components']:
                last=[0.]
                def progress(value):
                    now=time.monotonic()
                    if value['verified'] or now-last[0]>10:emit('model_download',role=component['role'],**value);last[0]=now
                tick=time.monotonic();path=download_component(component,temporary/'models',client,authorized=True,progress=progress)
                components[component['role']]=str(path)
                report['downloads'].append(dict(role=component['role'],bytes=component['size'],sha256=component['sha256'],verified=True,seconds=time.monotonic()-tick))
        for label,width,height,frames,steps in [('small',128,128,5,2),('quick',256,256,9,8)]:
            folder=evidence/label;folder.mkdir()
            p=MediaParameters(prompt='A small red ball rolling slowly from left to right on a wooden table, fixed camera, bright daylight.',backend='cpu',width=width,height=height,frames=frames,steps=steps,threads=4,fps=8,seed=42)
            argv=build_command(str(engine),model,components,p,folder,observed['capabilities']);emit('inference_started',profile=label,parameters=p.model_dump())
            with (folder/'engine.log').open('w',encoding='utf-8') as output:
                def line(value):output.write(value+'\n');output.flush();print('WAN_NATIVE '+value,flush=True)
                result=run_owned(argv,folder,line,timeout=75*60)
            if result['returncode']!=0 or result.get('timed_out'):raise RuntimeError('Real Wan inference failed; original logs preserved')
            paths=sorted(folder.glob('frame_*.png'))
            if len(paths)!=p.frames:raise RuntimeError('Expected real decoded PNG frames')
            for path in paths:
                with Image.open(path) as image:
                    image.load()
                    if image.size!=(p.width,p.height):raise RuntimeError('Incorrect decoded geometry')
            survivors=[]
            for proc in psutil.process_iter(['pid','exe']):
                try:
                    if proc.info['exe'] and Path(proc.info['exe']).resolve()==engine.resolve():survivors.append(proc.pid)
                except (OSError,psutil.Error):pass
            if survivors:raise RuntimeError('Native process did not release: '+str(survivors))
            exported=export_video(ffmpeg,ffprobe,folder,p,chosen)
            record=dict(profile=label,parameters=p.model_dump(),generation=result,export=exported,native_processes_released=True,vram_peak_bytes=None,ram_measurement='Maximum sampled owned-process RSS at 50 ms; not physical RX550 data',frames=[dict(name=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size) for f in paths])
            report['runs'].append(record);emit('inference_verified',profile=label,seconds=result['elapsed'],peak_ram_sampled_bytes=result['peak_ram_bytes'],frames=p.frames,mp4_played=True)
            (evidence/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        report['completed']=True
    except BaseException as error:report['error']=str(error);emit('failure',error=str(error));raise
    finally:
        report['total_seconds']=time.monotonic()-started
        (evidence/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        shutil.rmtree(temporary,ignore_errors=False);emit('temporary_models_removed',directory=str(temporary))
if __name__=='__main__':main()
