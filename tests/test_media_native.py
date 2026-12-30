"""Native adapter tests do not claim diffusion inference."""
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import pytest
from backend.media_native import build_command, run_owned, probe_engine, detect_hardware, select_backend
from backend.media_domain import MediaParameters, cli_capabilities
from backend.media_catalog import get_model

HELP=' '.join('--'+s for s in ['mode','diffusion-model','t5xxl','vae','model','prompt','negative-prompt','output','output-begin-idx','width','height','steps','seed','threads','sampling-method','cfg-scale','flow-shift','video-frames','fps','backend','params-backend','auto-fit','offload-to-cpu','vae-tiling','flash-attn','max-vram','list-devices'])

def paths(tmp_path):
    model=get_model('wan21-t2v-1.3b-q4')
    components={}
    for c in model['components']:
        p=tmp_path/c['filename'];p.write_bytes(b'fixture-not-weights');components[c['role']]=str(p)
    return model,components

def test_wan_arguments_are_separate_and_output_is_a_frame_sequence(tmp_path):
    model,components=paths(tmp_path)
    prompt='A car; echo injected && $(whoami) "test"'
    p=MediaParameters(prompt=prompt,backend='vulkan')
    command=build_command('/trusted/sd-cli',model,components,p,cli_capabilities(HELP))
    assert command[command.index('--prompt')+1]==prompt
    assert command[command.index('--mode')+1]=='vid_gen'
    assert command[command.index('--backend')+1]=='te=cpu,vae=cpu,diffusion=vulkan0'
    assert command[command.index('--auto-fit')+1]=='off'
    assert 'frame_%06d.png' in command[command.index('--output')+1]
    assert command[command.index('--video-frames')+1]=='9'
    assert '--offload-to-cpu' in command
    assert '--diffusion-fa' not in command

def test_unavailable_required_cli_flag_fails_without_starting(tmp_path):
    model,components=paths(tmp_path)
    with pytest.raises(ValueError,match='suporta'):
        build_command('sd-cli',model,components,MediaParameters(prompt='test',backend='cpu'),cli_capabilities('--mode --prompt'))

def test_automatic_backend_cannot_silently_fall_back_to_cpu():
    hw={'devices':[],'backend_inference_validated':False}
    with pytest.raises(ValueError,match='CPU'):
        select_backend('auto',hw,allow_cpu_fallback=False)
    assert select_backend('auto',hw,allow_cpu_fallback=True)=='cpu'

def test_missing_requested_gpu_cannot_silently_use_cpu():
    with pytest.raises(ValueError,match='dispositivo'):
        select_backend('vulkan',{'devices':[]},allow_cpu_fallback=True)

def test_detection_does_not_claim_certification(tmp_path):
    result=detect_hardware(tmp_path)
    assert result['ram_total']>0 and result['ram_available']>0
    assert result['disk_free']>0
    assert result['hardware_certified'] is False
    assert result['vram_available'] is None
    assert result['vram_note']

def test_owned_process_captures_real_output_and_exit_code(tmp_path):
    lines=[]
    result=run_owned([sys.executable,'-c','import sys;print("actual stdout");print("actual stderr",file=sys.stderr)'],tmp_path,lines.append)
    assert result['returncode']==0
    assert any('actual stdout' in x for x in lines) and any('actual stderr' in x for x in lines)

def test_cancellation_stops_owned_process(tmp_path):
    cancel=threading.Event();lines=[]
    def line(value):
        lines.append(value)
        if 'ready' in value:cancel.set()
    started=time.monotonic()
    result=run_owned([sys.executable,'-u','-c','import time;print("ready");time.sleep(120)'],tmp_path,line,cancelled=cancel.is_set)
    assert result['cancelled'] is True and time.monotonic()-started<15

def test_cli_probe_is_read_only_and_reports_observed_flags(tmp_path):
    # A real subprocess exercises the boundary; this is not an inference fixture.
    result=probe_engine(sys.executable,help_args=['-c','print("--backend --video-frames --list-devices")'])
    assert result['capabilities']['backend'] is True
    assert result['inference_validated'] is False

def test_parent_exit_does_not_leave_owned_child_holding_output_open(tmp_path):
    import psutil
    lines=[]
    script=('import subprocess,sys; '
            'child=subprocess.Popen([sys.executable,"-c","import time;time.sleep(6)"],'
            'stdout=sys.stdout,stderr=sys.stderr); '
            'print("child:"+str(child.pid),flush=True)')
    started=time.monotonic()
    result=run_owned([sys.executable,'-u','-c',script],tmp_path,lines.append,timeout=10)
    assert result['returncode']==0
    assert time.monotonic()-started<4
    child_id=int(next(line.split(':')[1] for line in lines if line.startswith('child:')))
    try:
        child=psutil.Process(child_id)
        assert not child.is_running() or child.status()==psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        pass  # Termination between observations is the expected successful result.

def test_live_metrics_come_from_owned_process_measurements(tmp_path):
    samples=[]
    result=run_owned([sys.executable,'-u','-c','import time;print("live");time.sleep(.4)'],tmp_path,lambda line:None,on_metrics=samples.append)
    assert result['returncode']==0
    assert samples and any(s['rss']>0 for s in samples)
    assert max(s['peak_rss'] for s in samples)<=result['peak_ram_bytes']
    assert all(s['pid']>0 for s in samples)


def test_wan22_video_command_and_chat_filter(tmp_path):
    from backend.gguf import media_weights
    model=get_model('wan22-ti2v-5b-q4-1')
    components={}
    for c in model['components']:
        p=tmp_path/c['filename']
        p.write_bytes(b'fixture')
        components[c['role']]=str(p)
    args=build_command('/trusted/sd-cli',model,components,MediaParameters(prompt='bola',backend='cpu'),cli_capabilities(HELP))
    assert args[args.index('--vae')+1].endswith('wan2.2_vae.safetensors')
    assert args[args.index('--diffusion-model')+1].endswith('Wan2.2-TI2V-5B-Q4_1.gguf')
    assert media_weights('renamed.gguf',{'general.architecture':'wan'})
    assert not media_weights('wan2.2.gguf',{'general.architecture':'qwen2'})
