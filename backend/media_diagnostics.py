"""Offline preflight report. This is not an inference benchmark or GPU certificate."""
from pathlib import Path
from copy import deepcopy
import re
import subprocess
from .media_catalog import builtin_models
from .media_domain import VIDEO_PRESETS
from .media_native import detect_hardware, probe_engine

def preflight(directory, *, executable=None, allow_execution=False):
    hardware=detect_hardware(directory)
    models=[]
    for model in builtin_models():
        models.append(dict(model,total_bytes=sum(c['size'] for c in model['components']),
                           installed=False,installation_verified=False))
    report=dict(report_version=1,phase='preflight',hardware=hardware,models=models,
                profiles=deepcopy(VIDEO_PRESETS),engine=None,can_generate=False,inference_validated=False,
                notes=['Este relatório não executa inferência e não baixa arquivos.',
                       'Instalações de modelos não foram verificadas neste diagnóstico.',
                       'A RX 550 requer validação física; detecção de dispositivos não certifica compatibilidade.',
                       'Fila, interface multimídia, exportação e validação de inferência permanecem pendentes.'])
    if executable:
        if allow_execution is not True:raise ValueError('É necessária autorização para executar o motor selecionado')
        observed=probe_engine(executable)
        report['engine']=observed
        if observed['capabilities']['list_devices']:
            result=subprocess.run([observed['executable'],'--list-devices'],stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                                  encoding='utf-8',errors='replace',timeout=30,shell=False)
            observed['devices_output']=result.stdout
            observed['devices_returncode']=result.returncode
            if result.returncode==0:
                for line in result.stdout.splitlines():
                    match=re.fullmatch(r'((vulkan|cuda)([0-9]+))\t(.+)',line.strip(),re.I)
                    if match:
                        hardware['devices'].append(dict(id=match[1],backend=match[2].lower(),
                                                        index=int(match[3]),description=match[4],
                                                        inference_validated=False))
                hardware['gpu_detection']='observed-native-device-list'
    # Deliberately never set can_generate from help/device detection alone.
    return report
