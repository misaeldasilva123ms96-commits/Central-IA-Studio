import pytest

from backend.chat_library import advice

GIB = 1024**3


@pytest.mark.parametrize("total,tier", [(0,None),(4,4),(6,8),(7.90,8),(8,8),(12,16),(16,16),(24,32),(32,32),(48,32),(64,64),(96,64)])
def test_selector_class_is_not_free_memory(total, tier):
    hw = dict(ram_total=int(total*GIB), cpu_physical=2, cpu_logical=4,
              gpus=[dict(name="Shared", shared_bytes=4*GIB, dedicated_bytes=128*1024**2)])
    low = advice(hw, 400*1024**2)
    high = advice(hw, int(total*GIB))
    assert low["selector"]["category"] == high["selector"]["category"] == tier
    assert low["selector"]["total_mib"] == int(total*1024)
    assert low["selector"]["gpu_names"] == ["Shared"]
    assert low["profile"]["max_gguf_mib"] == 0
    assert not low["recommended"]


def test_selector_no_invented_gpu_or_ram():
    result = advice({}, 8*GIB)["selector"]
    assert result["category"] is None
    assert result["gpu_names"] == []
    assert result["total_mib"] == 0


def test_selector_verifies_installed_starter(tmp_path, monkeypatch):
    import hashlib
    from backend import desktop_starter
    from backend.chat_library import checked_starter

    monkeypatch.setattr(desktop_starter, "executable_directory", lambda: tmp_path)
    path = desktop_starter.starter_path()
    path.parent.mkdir()
    path.write_bytes(b"GGUF")
    monkeypatch.setattr(desktop_starter, "SIZE", 4)
    monkeypatch.setattr(desktop_starter, "SHA256", hashlib.sha256(b"GGUF").hexdigest())
    assert checked_starter() == {"path": str(path)}
    path.write_bytes(b"FAKE")
    with pytest.raises(ValueError, match="SHA-256"):
        checked_starter()
    assert path.read_bytes() == b"FAKE"
