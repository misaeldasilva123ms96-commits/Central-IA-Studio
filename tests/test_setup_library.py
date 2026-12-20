import hashlib
import shutil
from pathlib import Path

import pytest

from backend import desktop_starter
from backend import setup_library as wizard
from backend.media_catalog import component_target, get_model
from backend.media_downloads import DownloadCancelled
from backend.storage import Store


def test_setup_respects_profile_and_requires_regular_library(tmp_path):
    store = Store(tmp_path / "data")
    root = tmp_path / "Biblioteca de modelos"
    root.mkdir()
    assert wizard.library_path(str(root)) == root.resolve()
    for path in [Path("relative"), Path(root.anchor), root / ".." / "other"]:
        with pytest.raises(ValueError):
            wizard.library_path(str(path))
    wizard.configure(store, root, True)
    assert store.get(desktop_starter.KEY) == {"pending": True}
    assert store.get("starter_library") == str(root)
    assert store.get("media_settings")["models_directory"] == str(root)
    store.put("settings", {"executable": "meu-motor.exe", "folders": [str(tmp_path)]})
    wizard.configure(store, root, False)
    assert store.get("settings")["executable"] == "meu-motor.exe"
    assert store.get("settings")["folders"] == [str(tmp_path), str(root)]


def test_reuse_pause_and_integrity(tmp_path, monkeypatch):
    store = Store(tmp_path / "data")
    media = wizard.configure(store, tmp_path, True)
    model = get_model("sd15-q4")
    c = model["components"][0]
    payload = b"integrity-test"
    c.update(size=len(payload), sha256=hashlib.sha256(payload).hexdigest())
    local = tmp_path / c["filename"]
    local.write_bytes(payload)
    with pytest.raises(DownloadCancelled):
        wizard.prepare(media, tmp_path, [model], lambda: True, lambda *args: None)
    assert not media.package(model["id"])
    events = []
    wizard.prepare(
        media, tmp_path, [model], lambda: False, lambda *args: events.append(args)
    )
    assert events[-1][0] == 100
    assert media.package(model["id"])["owned"] == {"checkpoint": False}
    assert local.read_bytes() == payload
    local.write_bytes(b"changed")
    monkeypatch.setattr(shutil, "disk_usage", lambda _: type("Disk", (), {"free": 0})())
    with pytest.raises(ValueError, match="Espaço"):
        wizard.select_components(media, tmp_path, [model])
    target = component_target(tmp_path, c)
    target.parent.mkdir()
    target.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="inválido"):
        wizard.select_components(media, tmp_path, [model])
    assert target.read_bytes() == b"corrupt"
