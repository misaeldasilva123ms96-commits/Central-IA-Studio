"""Run the new offline diagnostic in each actual frozen distribution."""
import json
import os
from pathlib import Path
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.media_native import run_owned
from backend.runtime import build_info

def main():
    expected=build_info()
    work=ROOT/'work'/('media preflight acentuação '+uuid.uuid4().hex)
    work.mkdir(parents=True)
    reports=[]
    for mode,binary in [('onedir',ROOT/'dist/CentralIAStudio/CentralIAStudio.exe'),
                        ('onefile',ROOT/'dist/onefile/CentralIAStudio.exe')]:
        if not binary.is_file():raise ValueError('Distribuição ausente: '+mode)
        data=work/('dados '+mode)
        destination=work/(mode+'.json')
        lines=[]
        result=run_owned([str(binary),'--media-diagnostic','--no-browser',
                          '--data-dir',str(data),'--media-report',str(destination)],
                         work,lines.append,timeout=60)
        if result['returncode']!=0 or result.get('timed_out'):
            raise AssertionError(mode+' falhou: '+'\n'.join(lines)[-4000:])
        report=json.loads('\n'.join(lines))
        saved=json.loads(destination.read_text(encoding='utf-8'))
        assert report==saved,'Relatório salvo difere da saída'
        assert report['build']['distribution']==mode
        for key in ('version','commit','schema'):
            assert report['build'][key]==expected[key],key
        assert report['phase']=='preflight' and report['inference_validated'] is False
        assert report['can_generate'] is False and report['engine'] is None
        assert report['hardware']['hardware_certified'] is False
        assert report['hardware']['ram_total']>0 and report['hardware']['disk_free']>0
        assert report['models'][0]['total_bytes']==4725021654
        assert not data.exists(),'O pré-diagnóstico não deve criar dados ou banco'
        reports.append(dict(distribution=mode,passed=True,build=report['build'],
                            elapsed=result['elapsed'],peak_ram_bytes=result['peak_ram_bytes'],
                            checks=['frozen_media_module_imports','no_database_created','no_http_server_started',
                                    'explicit_new_json_report','same_version_commit_schema','no_inference_claim']))
    output=ROOT/'work/test-media-distributions.json'
    output.write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
    print('MEDIA_DISTRIBUTION_PREFLIGHT '+json.dumps(reports,ensure_ascii=True),flush=True)

if __name__=='__main__':main()
