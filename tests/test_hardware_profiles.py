import pytest

from backend.media_budget import hardware_profile, MIB, budget
from backend.media_domain import VIDEO_PRESETS, IMAGE_PRESETS


@pytest.mark.parametrize("tier,cores", [(8, 2), (16, 4), (32, 8), (64, 12)])
@pytest.mark.parametrize("graphics", ["cpu", "shared", "dedicated"])
def test_resource_profiles(tier, cores, graphics):
    hw = dict(ram_total=tier*1024*MIB, cpu_physical=cores, instructions=['avx2'])
    if graphics != 'cpu':
        hw.update(gpus=[dict(dedicated_bytes=(128 if graphics=='shared' else 8192)*MIB,
                             shared_bytes=16384*MIB)],
                  devices=[dict(id='vulkan0', backend='vulkan')])
    rec = hardware_profile(hw, tier*768*MIB)
    assert rec['tier']==min(32,tier) and rec['graphics']==graphics
    assert rec['video'] in VIDEO_PRESETS and rec['image'] in IMAGE_PRESETS
    assert rec['threads']<=cores and rec['instructions']==['avx2']
    assert rec['backends']==([] if graphics=='cpu' else ['vulkan'])
    assert (rec['video']=='equilibrado') == (tier>=32 and graphics=='dedicated')
    low = hardware_profile(hw, 1500*MIB)
    assert low['max_gguf_mib']==0 and low['context']==1024
    assert low['video']=='amostra' and low['image']=='diagnostico'
    assert not budget(hw['ram_total'],1500*MIB)['sufficient']


def test_unknown_hardware_and_unavailable_device():
    assert hardware_profile({},0)['below_minimum']
    hw = dict(ram_total=32*1024*MIB,cpu_physical=8,gpus=[dict(dedicated_bytes=8192*MIB)])
    rec = hardware_profile(hw, 16000*MIB)
    assert rec['backends']==[] and rec['video']!='equilibrado'

@pytest.mark.parametrize('installed', [2, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 256, 512])
def test_chat_capacity_tracks_available_memory(installed):
    hw = dict(ram_total=installed*1024*MIB, cpu_physical=4,
              gpus=[dict(shared_bytes=16*1024*MIB, dedicated_bytes=128*MIB)])
    low = hardware_profile(hw, 1400*MIB)
    assert low['ram_class_gib'] == (0 if installed < 4 else min(installed, 256))
    assert low['max_gguf_mib'] == 0
    assert low['reserve_mib'] == 2048
    normal = hardware_profile(hw, hw['ram_total']*3//4)
    assert normal['max_gguf_mib'] <= max(0, installed*768-2048)*2//3
    assert normal['max_gguf_mib'] == hardware_profile(
        dict(hw, gpus=[dict(dedicated_bytes=128*MIB)]), hw['ram_total']*3//4)['max_gguf_mib']


def test_chat_capacity_invalid_readings():
    assert hardware_profile({}, 32*1024*MIB)['max_gguf_mib'] == 0
    assert hardware_profile({'ram_total': 8*1024*MIB}, -1)['max_gguf_mib'] == 0
