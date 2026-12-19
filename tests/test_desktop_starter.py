import hashlib

import pytest

from backend import desktop_starter as starter
from backend.engine import Engine
from backend.storage import Store


def test_starter_only_initializes_new_desktop_profiles(tmp_path, monkeypatch):
    monkeypatch.setattr(starter, 'executable_directory', lambda: tmp_path)
    engine = Engine(Store(tmp_path / 'data'))
    starter.start_default(engine, False)
    assert engine.store.get(starter.KEY) is None
    with pytest.raises(ValueError, match='ausente'):
        starter.start_default(engine, True)
    assert engine.store.get('settings') is None
    with pytest.raises(ValueError, match='ausente'):
        starter.start_default(engine, False)
    user = {'folders': [str(tmp_path)], 'executable': 'custom.exe'}
    engine.store.put('settings', user)
    starter.start_default(engine, False)
    assert engine.store.get('settings') == user and engine.process is None


def test_starter_rejects_modified_weights_even_when_same_size(tmp_path, monkeypatch):
    monkeypatch.setattr(starter, 'executable_directory', lambda: tmp_path)
    path = starter.starter_path()
    path.parent.mkdir()
    path.write_bytes(b'GGUF')
    monkeypatch.setattr(starter, 'SIZE', 4)
    monkeypatch.setattr(starter, 'SHA256', hashlib.sha256(b'GGUF').hexdigest())
    assert starter.verify_starter() == path
    path.write_bytes(b'GGU0')
    with pytest.raises(ValueError, match='SHA-256'):
        starter.verify_starter()
