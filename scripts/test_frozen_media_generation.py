"""Authorized, opt-in proof using only the two real Windows distributions."""
import hashlib
import json
from zipfile import ZipFile
import os
import shutil
from pathlib import Path
import tempfile
import time

from PIL import Image
from playwright.sync_api import sync_playwright, expect
from test_windows_distribution import App, ROOT

WAN = 'wan21-t2v-1.3b-q4'
SD = 'sd15-q4'
EVIDENCE = ROOT / 'work/frozen-media-evidence'

def wait_job(app, jid):
    deadline = time.monotonic() + 3600
    previous = None
    while time.monotonic() < deadline:
        result = app.api('/api/media/jobs/' + jid)
        if result['status'] != previous:
            print(jid, result['status'], flush=True)
            previous = result['status']
        if previous in ('failed','cancelled'):
            raise AssertionError((result['error'], result['logs'][-12:]))
        if previous == 'completed':
            return result
        time.sleep(2)
    raise TimeoutError(jid)

def install(page, app, model):
    page.get_by_role('button',name='Instalar gerador de '+('vídeos' if model==WAN else 'imagens')).click()
    page.get_by_role('button',name='Aceitar licenças e instalar').click()
    deadline = time.monotonic() + 3600
    while time.monotonic() < deadline:
        record = next((x for x in app.api('/api/media/installations') if x['id']==model), {})
        if record.get('status')=='installed':return
        if record.get('status') in ('paused','failed'):raise AssertionError(record)
        time.sleep(2)
    raise TimeoutError(model)

def compare_profile(app, page, mode, baseline, baseline_path):
    """Run a longer sample with the exact same trained weights, seed and prompt."""
    video = baseline['model_id'] == WAN
    studio = app.api('/api/media')
    profile = 'amostra' if video else 'economico'
    presets = studio['profiles' if video else 'image_profiles']
    params = dict(presets[profile]['parameters'], prompt=baseline['parameters']['prompt'],
                  negative_prompt=baseline['parameters']['negative_prompt'], seed=42,
                  backend='cpu', output_format='mp4' if video else 'png')
    # The UI selects a host-dependent thread count. Validate that choice first,
    # then keep it fixed when varying only resolution and diffusion steps.
    suggested = studio['recommendation']
    auto = presets[suggested['video' if video else 'image']]['parameters']
    threads = baseline['runtime']['resolved_parameters']['threads']
    assert threads == min(auto['threads'], suggested['threads'])
    params['threads'] = threads
    name = 'wan-amostra' if video else 'sd15-economico'
    width, steps = (192, 8) if video else (384, 16)
    assert (params['width'], params['height'], params['steps']) == (width, width, steps)
    assert baseline['parameters']['steps'] == 2 and baseline['seed'] == params['seed']
    payload = dict(confirmed=True, experimental=True, model_id=baseline['model_id'], parameters=params)
    job = wait_job(app, app.api('/api/media/jobs', payload)['id'])
    resolved = job['runtime']['resolved_parameters']
    for key in ('seed', 'prompt', 'negative_prompt', 'sampler', 'cfg_scale', 'frames', 'backend', 'threads'):
        assert resolved[key] == baseline['runtime']['resolved_parameters'][key], key
    for key in ('width', 'height', 'steps'):
        assert resolved[key] == params[key], key
    assert job['runtime']['engine_sha256'] == baseline['runtime']['engine_sha256']
    url = '/api/media/assets/' + job['outputs'][0] + '/file'
    response = app.http.get(url)
    response.raise_for_status()
    output = EVIDENCE / (name + ('.mp4' if video else '.png'))
    output.write_bytes(response.content)
    if video:
        frames = app.http.get('/api/media/jobs/' + job['id'] + '/frames')
        frames.raise_for_status()
        original_frames = EVIDENCE / (name + '-frames.zip')
        original_frames.write_bytes(frames.content)
        with ZipFile(original_frames) as archive:
            assert len([n for n in archive.namelist() if n.endswith('.png')]) == params['frames']
            strip = Image.new('RGB', (width * params['frames'], width))
            for index in range(params['frames']):
                with archive.open(f'frame_{index:06d}.png') as stream, Image.open(stream) as frame:
                    assert frame.size == (width, width)
                    strip.paste(frame.convert('RGB'), (width * index, 0))
            strip.save(EVIDENCE / (name + '-contato.png'))
        dimensions = page.evaluate("""async url => {
            const video = document.createElement('video');
            video.muted = true;
            const ended = new Promise((resolve, reject) => {
                video.onended = () => resolve([video.videoWidth, video.videoHeight]);
                video.onerror = () => reject(Error('Falha no MP4'));
                setTimeout(() => reject(Error('Tempo de reprodução excedido')), 15000);
            });
            video.src = url;
            await video.play();
            return ended;
        }""", url)
        assert dimensions == [width, width]
    else:
        with Image.open(output) as image:
            image.load()
            assert image.size == (width, width)
    model = next(m for m in studio['models'] if m['id'] == baseline['model_id'])
    record = {'commit': app.bootstrap['commit'], 'distribution': mode, 'profile': profile,
              'baseline_job': baseline['id'], 'job': job, 'components': model['components'],
              'scheduler': 'engine default', 'visual_review': 'pending',
              'sha256': {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                         for f in (baseline_path, output)}}
    (EVIDENCE / (name + '.json')).write_text(json.dumps(record, indent=2), encoding='utf-8')


def main():
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='Central multimídia ') as tmp, sync_playwright() as pw:
        root = Path(tmp)
        browser = pw.chromium.launch()
        for mode, relative in [('onedir','dist/CentralIAStudio/CentralIAStudio.exe'),('onefile','dist/onefile/CentralIAStudio.exe')]:
            app = App(ROOT/relative, os.environ.copy(), root/mode, ['--data-dir',str(root/'dados compartilhados')])
            page = browser.new_page()
            try:
                print(f'Validando geração multimídia no {mode.upper()}', flush=True)
                page.goto(f'http://127.0.0.1:{app.port}')
                page.get_by_role('button',name='Studio Multimídia',exact=True).click()
                if mode=='onefile':
                    installed = {m['id'] for m in app.api('/api/media')['models'] if m['installed']}
                    assert WAN in installed, 'ONEFILE não reconheceu o Wan instalado pelo ONEDIR'
                    shared_video = app.http.get('/api/media/assets/'+video_asset+'/file')
                    shared_video.raise_for_status()
                    assert shared_video.content == (EVIDENCE/'wan.mp4').read_bytes()
                    assert any(a['id']==video_asset for a in app.api('/api/media/gallery'))
                    page.get_by_role('button',name='Texto para imagem',exact=True).click()
                video = mode=='onedir'
                install(page,app,WAN if video else SD)
                page.get_by_text('Ajustes avançados',exact=True).click()
                backend = page.get_by_role('combobox', name='Processamento' if video else 'Backend')
                backend.select_option('cpu')
                expect(backend).to_have_value('cpu')
                for label,value in [('Largura',128),('Altura',128),('Steps',2),('Seed (−1 para aleatória)',42)]+([('Quadros',5)] if video else []):
                    page.get_by_label(label,exact=True).fill(str(value))
                page.get_by_label('Descreva o vídeo' if video else 'Descreva a imagem').fill('A small sailboat moving across a sunlit blue lake')
                page.get_by_role('button',name='Gerar vídeo' if video else 'Gerar imagem',exact=True).click()
                page.get_by_role('button',name='Iniciar geração',exact=True).click()
                page.get_by_role('button',name='Detalhes',exact=True).first.wait_for()
                deadline=time.monotonic()+20
                while True:
                    job=next((j for j in app.api('/api/media/jobs') if j['model_id']==(WAN if video else SD)),None)
                    if job:break
                    if time.monotonic()>=deadline:raise AssertionError('O formulário não criou a tarefa')
                    time.sleep(.2)
                result=wait_job(app,job['id'])
                aid=result['outputs'][0]
                response=app.http.get('/api/media/assets/'+aid+'/file')
                response.raise_for_status()
                output=EVIDENCE/('wan.mp4' if video else 'sd15.png')
                output.write_bytes(response.content)
                if video:
                    video_asset = aid
                    page.get_by_role('button',name='Visualizar resultado').first.click()
                    player=page.locator('dialog video')
                    expect(player).to_be_visible()
                    assert player.evaluate("""async video => {video.muted=true;const ended=new Promise((resolve,reject)=>{video.onended=()=>resolve(true);video.onerror=reject;setTimeout(()=>reject(Error('timeout')),15000)});await video.play();return ended}""")
                    gif=wait_job(app,app.api('/api/media/jobs/'+job['id']+'/export',{'confirmed':True,'format':'gif'})['id'])
                    response=app.http.get('/api/media/assets/'+gif['outputs'][0]+'/file')
                    response.raise_for_status()
                    (EVIDENCE/'wan.gif').write_bytes(response.content)
                else:
                    with Image.open(output) as img:
                        img.load()
                        assert img.size==(128,128)
                page.screenshot(path=str(EVIDENCE/(mode+'.png')))
                record={'distribution':mode,'commit':app.bootstrap['commit'],'job':result,'benchmark':app.api('/api/media/benchmarks')}
                (EVIDENCE/(mode+'.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
                compare_profile(app, page, mode, result, output)
            except Exception:
                try:
                    page.screenshot(path=str(EVIDENCE/(mode+'-failure.png')), timeout=5000)
                except Exception as diagnostic:
                    print(f'Captura de falha indisponível: {diagnostic}', flush=True)
                try:
                    shutil.copyfile(app.directory/'app.log', EVIDENCE/(mode+'-app.log'))
                except OSError as diagnostic:
                    print(f'Log do aplicativo indisponível: {diagnostic}', flush=True)
                raise
            finally:
                page.close()
                app.close()
        browser.close()
        app = App(ROOT/'dist/CentralIAStudio/CentralIAStudio.exe', os.environ.copy(),
                  root/'onedir-reopen', ['--data-dir',str(root/'dados compartilhados')])
        try:
            installed = {m['id'] for m in app.api('/api/media')['models'] if m['installed']}
            assert {WAN, SD} <= installed, 'ONEDIR não reconheceu os dois modelos após a troca'
            assets = {a['id'] for a in app.api('/api/media/gallery')}
            assert {video_asset, aid} <= assets, 'A galeria não preservou o vídeo e a imagem'
            shared_image = app.http.get('/api/media/assets/'+aid+'/file')
            shared_image.raise_for_status()
            assert shared_image.content == (EVIDENCE/'sd15.png').read_bytes()
        finally:
            app.close()

if __name__=='__main__':main()
