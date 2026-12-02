"""Authorized, opt-in proof using only the two real Windows distributions."""
import json
import os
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

def main():
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='Central multimídia ') as tmp, sync_playwright() as pw:
        root = Path(tmp)
        browser = pw.chromium.launch()
        for mode, relative in [('onedir','dist/CentralIAStudio/CentralIAStudio.exe'),('onefile','dist/onefile/CentralIAStudio.exe')]:
            app = App(ROOT/relative, os.environ.copy(), root/mode, ['--data-dir',str(root/'dados compartilhados')])
            page = browser.new_page()
            try:
                page.goto(f'http://127.0.0.1:{app.port}')
                page.get_by_role('button',name='Studio Multimídia',exact=True).click()
                if mode=='onefile':
                    assert any(a['metadata']['model_id']==WAN for a in app.api('/api/media/gallery'))
                    page.get_by_role('button',name='Texto para imagem',exact=True).click()
                video = mode=='onedir'
                install(page,app,WAN if video else SD)
                page.get_by_text('Ajustes avançados',exact=True).click()
                page.get_by_label('Backend',exact=True).select_option('cpu')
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
            finally:
                page.close()
                app.close()
        browser.close()

if __name__=='__main__':main()
