"""Offline defaults for a new desktop profile. Never execute a saved command."""
import hashlib
import socket
from pathlib import Path

from .domain import Profile, Settings, thinking_value
from .runtime import executable_directory

FILENAME = 'Qwen3.5-0.8B-Q4_K_M.gguf'
SHA256 = 'bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517'
SIZE = 532517120
KEY = 'desktop_starter_v1'


def chat_profile(profile):
    """Reserve the demo response budget for visible text unless reasoning was requested."""
    if thinking_value(profile) == 'default':
        return profile.model_copy(update={'thinking': 'off'})
    return profile


def starter_path():
    return executable_directory() / 'starter' / FILENAME


def verify_starter():
    model = starter_path()
    if (model.resolve() != model or not model.is_file() or
            model.stat().st_size != SIZE):
        raise ValueError('Modelo inicial ausente ou incompleto. Repare a instalação do Studio.')
    with model.open('rb') as source:
        if hashlib.file_digest(source, 'sha256').hexdigest() != SHA256:
            raise ValueError('O modelo inicial não passou na verificação SHA-256. Repare a instalação.')
    return model


def start_default(engine, fresh):
    """Only resume the default on profiles still using our untouched settings."""
    store = engine.store
    saved = store.get('settings')
    previous = store.get(KEY)
    extra = store.get('starter_library')
    folders = [str(starter_path().parent)] + ([extra] if extra else [])
    if saved is None:
        if not fresh and previous != {'pending': True}:
            return
        # Retry on next launch if the first installation needs a repair.
        store.put(KEY, {'pending': True})
    elif not isinstance(saved, dict) or saved != previous or saved.get('executable'):
        return
    elif saved.get('folders') != folders:
        # Only relocate an untouched bundled starter from the same installation.
        current = executable_directory()
        old = saved.get('folders')
        if (current.name != 'app' or current.parent.parent.name != 'versions'
                or not isinstance(old, list) or not old or old[1:] != folders[1:]
                or not isinstance(old[0], str)):
            return
        base = current.parents[2]
        prior = Path(old[0])
        if prior != base/'starter' and not (prior.name == 'starter' and
                prior.parent.name == 'app' and prior.parent.parent.parent == base/'versions'):
            return

    model = verify_starter()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    settings = Settings(engine_url=f'http://127.0.0.1:{port}',
                        folders=folders).model_dump()
    store.put('settings', settings)
    store.put(KEY, settings)
    engine.start(str(model), Profile(context=2048, threads=2, cache_ram_mib=0))
