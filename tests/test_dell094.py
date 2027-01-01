import json
from pathlib import Path
from backend.chat_library import advice, BALANCED
from scripts.benchmark_chat import run, DELL_MINIMUM
from inspect import signature


def test_8gb_recommendation():
    hw = dict(cpu_physical=2, ram_total=7900 << 20, instructions=['avx2','f16c','fma','bmi2'])
    def pick(free, **changes):
        return advice(hw | changes, free << 20)['balanced']
    assert pick(4096)['ready']
    assert not pick(4095)['ready']
    assert not pick(5000, instructions=[])
    assert not pick(5000, ram_total=6 << 30)
    assert not pick(5000, cpu_physical=1)


def test_original_benchmark_defaults():
    params = signature(run).parameters
    assert params['max_tokens'].default == 24
    assert params['batch'].default == 128


def test_exact_balanced_variant():
    catalog = Path(__file__).resolve().parents[1] / 'catalog/chat-v2.json'
    item = next(m for m in json.loads(catalog.read_bytes())['models'] if m['id'] == 'qwen35-2')
    for key in ('repository', 'revision', 'filename', 'size', 'sha256'):
        assert BALANCED[key] == item[key]


def test_guard_for_the_measured_files():
    catalog = Path(__file__).resolve().parents[1] / 'catalog/chat-v2.json'
    items = {m['id']: m['sha256'] for m in json.loads(catalog.read_bytes())['models']}
    assert DELL_MINIMUM[items['granite42-3']] >= 4953 - 1384 + 2048
    assert DELL_MINIMUM[items['qwen35-4']] >= 4983 - 1376 + 2048
    assert DELL_MINIMUM[items['qwen35-2']] >= 1911 + 2048


def test_guard_blocks_before_start(monkeypatch, tmp_path):
    from scripts import benchmark_chat as bench
    path = tmp_path / 'tiny.gguf'
    path.write_bytes(b'GGUF')
    monkeypatch.setattr(bench, 'metadata', lambda p: {
        'general.architecture': 'test', 'has_template': True, 'thinking_switch_in_template': False})
    monkeypatch.setattr(bench, 'free', lambda: 5000)
    for sha, minimum in DELL_MINIMUM.items():
        if minimum > 5000:
            result = run(path, None, 1024, tmp_path, model_sha=sha, max_tokens=96, batch=32)
            assert result['skip'] == 'RAM'
            assert result['required_mib'] == minimum
            assert result['max_tokens'] == 96 and result['batch'] == 32
