"""Contracts for multimedia parameters. These tests do not simulate inference."""
from copy import deepcopy
import math
import pytest
from pydantic import ValidationError
from backend.media_domain import MediaParameters, VIDEO_PRESETS, validate_for_model, cli_capabilities

WAN={'id':'wan21-t2v-1.3b-q4','family':'wan21','capabilities':['text-to-video'],'experimental':True}
SD15={'id':'sd15','family':'sd15','capabilities':['text-to-image'],'experimental':True}

@pytest.mark.parametrize('name,width,height,frames,fps,steps,threads',[
    ('wan_leve',256,256,5,8,2,2),
    ('teste_rapido',256,256,9,8,8,4),
    ('economico',256,256,17,8,12,4),
    ('equilibrado',384,256,33,12,20,5),
    ('qualidade',832,480,49,16,30,6),
])
def test_rx550_profiles_remain_explicit_experiments(name,width,height,frames,fps,steps,threads):
    preset=VIDEO_PRESETS[name]
    p=MediaParameters(**preset['parameters'])
    assert (p.width,p.height,p.frames,p.fps,p.steps,p.threads)==(width,height,frames,fps,steps,threads)
    assert preset['experimental'] is True
    assert preset['hardware_certified'] is False
    assert p.backend=='vulkan' and p.offload_to_cpu
    validate_for_model(WAN,p)
    if name=='qualidade':
        assert preset['automatic_recommendation'] is False
        assert preset['requires_memory_diagnostic'] is True

def test_export_fps_does_not_create_generated_frames():
    a=MediaParameters(task='text-to-video',frames=9,fps=8)
    b=MediaParameters(task='text-to-video',frames=9,fps=16)
    assert a.frames==b.frames==9
    assert a.playback_seconds==pytest.approx(9/8)
    assert b.playback_seconds==pytest.approx(9/16)

@pytest.mark.parametrize('frames',[0,2,4,8,16,32,48])
def test_wan_rejects_misaligned_frame_counts(frames):
    with pytest.raises((ValueError,ValidationError)):
        validate_for_model(WAN,MediaParameters(task='text-to-video',frames=frames))

@pytest.mark.parametrize('width,height',[(257,256),(256,258),(383,256)])
def test_wan_rejects_dimensions_not_divisible_by_16(width,height):
    with pytest.raises(ValueError,match='16'):
        validate_for_model(WAN,MediaParameters(task='text-to-video',width=width,height=height,frames=9))

def test_t2v_does_not_advertise_image_animation():
    with pytest.raises(ValueError,match='suporta'):
        validate_for_model(WAN,MediaParameters(task='image-to-video',frames=9))

def test_image_model_does_not_silently_accept_video_requests():
    with pytest.raises(ValueError,match='suporta'):
        validate_for_model(SD15,MediaParameters(task='text-to-video',frames=9))

def test_image_request_has_exactly_one_frame():
    validate_for_model(SD15,MediaParameters(task='text-to-image',frames=1,width=512,height=512))
    with pytest.raises(ValueError,match='quadro'):
        validate_for_model(SD15,MediaParameters(task='text-to-image',frames=9))

@pytest.mark.parametrize('field,value',[
    ('cfg_scale',float('nan')),('flow_shift',float('inf')),('fps',0),
    ('steps',0),('threads',0),('seed',-2),('width',-1),
    ('backend','vulkan; powershell'),('sampler','euler --output stolen.png'),
])
def test_rejects_invalid_or_executable_parameter_values(field,value):
    with pytest.raises(ValidationError):
        MediaParameters(**{field:value})

def test_no_implicit_cpu_fallback_or_hidden_extra_cli_arguments():
    assert MediaParameters().allow_cpu_fallback is False
    with pytest.raises(ValidationError):
        MediaParameters(extra_args=['--model','untrusted'])

def test_untrusted_prompt_is_data_and_is_not_rewritten():
    prompt='a cat; $(not-a-command) " --output anything'
    assert MediaParameters(prompt=prompt).prompt==prompt

def test_only_options_in_the_installed_help_are_available():
    help_text='''Usage: sd-cli [options]
  --diffusion-model PATH
  --t5xxl PATH
  --vae PATH
  --video-frames N
  --backend NAME
  --params-backend NAME
  --offload-to-cpu
  --vae-tiling
  --flash-attn MODE
  --max-vram SIZE
'''
    c=cli_capabilities(help_text)
    assert c['backend'] and c['params_backend'] and c['video_frames']
    assert c['flash_attention']=='flash-attn'
    assert c['max_vram'] and c['vae_tiling']
    legacy=cli_capabilities('  --diffusion-fa\n  --vae-tiling\n')
    assert legacy['flash_attention']=='diffusion-fa'
    assert not legacy['backend'] and not legacy['max_vram']
    absent=cli_capabilities('This engine does not document these options.')
    assert absent['flash_attention'] is None and not absent['video_frames']

def test_profiles_are_not_mutated_by_request_validation():
    old=deepcopy(VIDEO_PRESETS)
    validate_for_model(WAN,MediaParameters(**VIDEO_PRESETS['economico']['parameters']))
    assert VIDEO_PRESETS==old


@pytest.mark.parametrize('name,size,steps', [
    ('diagnostico', 128, 2), ('economico', 384, 16),
    ('equilibrado', 512, 20), ('qualidade', 512, 32),
])
def test_sd15_image_profiles(name, size, steps):
    from backend.media_domain import IMAGE_PRESETS
    profile = IMAGE_PRESETS[name]
    params = MediaParameters(**profile['parameters'])
    validate_for_model(SD15, params)
    assert (params.width, params.height, params.steps) == (size, size, steps)
    assert params.frames == 1 and params.output_format == 'png'
    assert params.sampler == 'euler' and params.cfg_scale == 7
    assert not profile['hardware_certified']


@pytest.mark.parametrize('name,size,steps', [('diagnostico', 128, 2), ('amostra', 192, 8)])
def test_wan_short_video_profiles(name, size, steps):
    params = MediaParameters(**VIDEO_PRESETS[name]['parameters'])
    validate_for_model(WAN, params)
    assert (params.width, params.height, params.steps) == (size, size, steps)
    assert params.frames == 5 and params.cfg_scale == 6
    assert not VIDEO_PRESETS[name]['hardware_certified']
