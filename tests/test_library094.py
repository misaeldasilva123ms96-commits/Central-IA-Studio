from pathlib import Path

import pytest

from backend.chat_library import advice
from backend.model_catalog import Catalog

MIB = 2**20
CPU = dict(cpu_physical=2, instructions=['avx2','f16c','fma','bmi2'])


@pytest.mark.parametrize('total,band', [(0,None),(4,8),(7.9,8),(8,8),(9,16),(24,32),(48,64),(96,128),(128,128),(192,128)])
def test_public_memory_band(total,band):
    hw = dict(CPU,ram_total=int(total*1024*MIB))
    assert advice(hw,0)['selector']['band'] == band


def test_local_pilot():
    hw = dict(CPU,ram_total=8090*MIB,gpus=[dict(shared_bytes=4*1024*MIB)])
    picks = advice(hw,4096*MIB)['pilot']
    assert picks['balanced']=='qwen35-2'
    assert picks['portuguese']=='qwen35-2'
    assert picks['memory']==picks['speed']=='qwen35-demo'
    assert 'tools' not in picks
    assert 'qwen35-2' not in advice(hw,4000*MIB)['pilot'].values()
    assert not advice(hw,500*MIB)['pilot']
    assert not advice(hw|{'instructions':[]},6000*MIB)['pilot']


def test_reviewed_catalog_and_pilot_have_matching_hashes():
    from backend.chat_pilot import PILOT
    raw = (Path(__file__).parents[1]/'catalog/chat-v2.json').read_bytes()
    models = {m.id:m for m in Catalog.model_validate_json(raw).models}
    assert {'smollm2-17','internlm25-18','phi35-mini','ministral3-3','mistral-7','deepseek-r1-15'} <= models.keys()
    for key,record in PILOT.items():
        assert record['sha256']==models[key].sha256
        assert record['size']==models[key].size
    assert len({m.sha256 for m in models.values()})==len(models)


def test_hide_restore_and_destination(tmp_path):
    from backend.chat_library import ChatLibrary
    from backend.storage import Store
    data=tmp_path/"data"
    data.mkdir()
    root=tmp_path/"library"
    root.mkdir()
    model=root/"demo.gguf"
    model.write_bytes(b"GGUF")
    lib=ChatLibrary(data, Store(data))
    folders=[str(root)]
    lib.set_visible(folders, str(model), False)
    reopened=ChatLibrary(data, Store(data))
    assert reopened.scan(folders)["models"] == []
    assert reopened.scan(folders)["hidden"] == [str(model)]
    assert reopened.destination(folders,str(root)) == root/"CentralIAStudio"
    with pytest.raises(ValueError):
        reopened.destination(folders,str(root/".."))
    with pytest.raises(ValueError):
        reopened.set_visible([],str(model),True)
    reopened.set_visible(folders,str(model),True)
    assert len(reopened.scan(folders)["models"])==1
    assert model.read_bytes()==b"GGUF"

def test_pilot_memory_floor_and_identity():
    from backend.chat_recommendations import recommend
    m = next(x for x in Catalog.model_validate_json((Path(__file__).parents[1]/'catalog/chat-v2.json').read_bytes()).models if x.id=='qwen35-2')
    def check(model,free):
        return recommend([model], hardware=dict(CPU,ram_total=8090*MIB,gpus=[dict(shared_bytes=4096*MIB)]),available=free*MIB,disk=8192*MIB,current='0.9.4',purpose='chat')['entries'][0]
    assert check(m,4096)['compatibility']=='experimental'
    assert check(m,4095)['compatibility']=='not_recommended'
    assert check(m.model_copy(update={'sha256':'0'*64}),4096)['compatibility']=='not_recommended'
