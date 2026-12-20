"""Optional library preparation for Setup. Runs in a separate process with the profile locked."""

import os
import shutil
import sys
import threading
import time
from pathlib import Path

import httpx

from .data_paths import DataLock, resolve_data
from .desktop_starter import KEY, starter_path
from .domain import Settings
from .media_catalog import component_target, get_model
from .media_config import load_config
from .media_downloads import DownloadCancelled, download_component, verify_file
from .media_store import MediaStore
from .runtime import executable_directory
from .storage import Store


def library_path(raw):
    path = Path(raw)
    if (
        not path.is_absolute()
        or path == path.parent
        or ".." in path.parts
        or str(path).startswith(("\\\\", "//"))
    ):
        raise ValueError(
            "Selecione uma pasta local de modelos, fora da raiz da unidade."
        )
    for part in (path, *path.parents):
        if part.is_symlink() or getattr(part, "is_junction", lambda: False)():
            raise ValueError("Escolha uma biblioteca sem links ou junções.")
    path = path.resolve()
    if path.is_relative_to(
        executable_directory()
    ) or executable_directory().is_relative_to(path):
        raise ValueError("Separe a biblioteca da pasta de instalação.")
    return path


def configure(store, root, fresh):
    media = MediaStore(store)
    if media.has_pending():
        raise ValueError("Conclua as tarefas de mídia antes de mudar a biblioteca.")
    settings = store.get("settings")
    folders = [str(starter_path().parent), str(root)]
    if fresh or (settings is None and store.get(KEY) == {"pending": True}):
        store.put(KEY, {"pending": True})
        store.put("starter_library", str(root))
    elif settings:
        updated = Settings(**settings)
        updated.folders = list(dict.fromkeys(updated.folders + [str(root)]))
        if len(updated.folders) > 64:
            raise ValueError("Limite de pastas de modelos atingido.")
        if settings == store.get(KEY) and settings.get("folders") == folders[:1]:
            store.put("starter_library", str(root))
            store.put(KEY, updated.model_dump())
        store.put("settings", updated.model_dump())
    else:
        store.put("settings", Settings(folders=[str(root)]).model_dump())
    config = load_config(store)
    config.models_directory = str(root)
    store.put("media_settings", config.model_dump())
    return media


def select_components(media, root, packages):
    plan = []
    required = 0
    for model in packages:
        previous = media.package(model["id"]) or {}
        for c in model["components"]:
            target = component_target(root, c)
            saved = previous.get("paths", {}).get(c["role"])
            options = ([Path(saved)] if saved else []) + [root / c["filename"], target]
            existing = next(
                (p for p in options if not p.is_symlink() and verify_file(p, c)), None
            )
            if not existing:
                if target.exists() or target.is_symlink():
                    raise ValueError(
                        "Arquivo existente com hash inválido. Escolha outra biblioteca."
                    )
                partial = target.with_name(target.name + ".part")
                required += (
                    c["size"] - min(partial.stat().st_size, c["size"])
                    if partial.is_file()
                    else c["size"]
                )
            plan.append((model, c, existing))
    if shutil.disk_usage(root).free < required + 16 * 1024**2:
        raise ValueError(
            f"Espaço insuficiente na unidade da biblioteca. Necessários {required / 1024**3:.2f} GiB mais reserva."
        )
    return plan


def prepare(media, root, packages, paused, emit):
    plan = select_components(media, root, packages)
    total = sum(c["size"] for _, c, _ in plan)
    done = 0
    last = 0
    with httpx.Client(timeout=30) as client:
        for model in packages:
            key = model["id"]
            paths, owned = {}, {}
            old = media.package(key) or {}
            for entry, c, existing in plan:
                if entry != model:
                    continue
                role = c["role"]

                def progress(event):
                    nonlocal last
                    if time.monotonic() - last >= 0.25 or event["verified"]:
                        emit(
                            int((done + event["received"]) * 100 / total), c["filename"]
                        )
                        last = time.monotonic()

                if paused():
                    raise DownloadCancelled()
                path = existing or download_component(
                    c,
                    root,
                    client,
                    authorized=True,
                    cancelled=paused,
                    progress=progress,
                )
                paths[role] = str(path)
                owned[role] = not existing or (
                    old.get("paths", {}).get(role) == str(path)
                    and old.get("owned", {}).get(role, False)
                )
                done += c["size"]
                emit(int(done * 100 / total), c["filename"])
            media.register_package(
                key,
                dict(
                    paths=paths,
                    owned=owned,
                    root=str(root),
                    verified=time.time(),
                    source_hashes={c["role"]: c["sha256"] for c in model["components"]},
                ),
            )
            media.set_install(key, "installed", dict(error=None, progress=None))
    emit(100, "Biblioteca configurada.")


def main():
    # WinForms sends UTF-8 regardless of the console code page. A frozen
    # interpreter can ignore PYTHONIOENCODING during bootstrap.
    sys.stdin.reconfigure(encoding="utf-8", errors="strict")
    sys.stdout.reconfigure(encoding="utf-8", errors="strict")

    def emit(percent, label):
        print(f"{percent}|{label}", flush=True)

    try:
        root = library_path(sys.stdin.readline().strip())
        choices = sys.stdin.readline().strip().split()
        packages = [get_model(key) for key in dict.fromkeys(choices)]
        if packages and sys.stdin.readline().strip() != "ACCEPT":
            raise ValueError("Aceite as licenças antes de iniciar os downloads.")
        event = threading.Event()

        def watch():
            os.read(sys.stdin.fileno(), 1)
            event.set()

        threading.Thread(target=watch, daemon=True).start()
        root.mkdir(parents=True, exist_ok=True)
        data, _ = resolve_data()
        with DataLock(data):
            fresh = not (data / "central.sqlite3").exists()
            store = Store(data)
            media = configure(store, root, fresh)
            emit(0, "Verificando componentes existentes e espaço em disco…")
            prepare(media, root, packages, event.is_set, emit)
        return 0
    except DownloadCancelled:
        emit(0, "Pausado. Os arquivos parciais foram preservados.")
        return 3
    except ValueError as exc:
        emit(0, str(exc))
    except (OSError, httpx.HTTPError):
        emit(0, "Verifique a rede, o espaço e a permissão de escrita. Tente novamente.")
    return 2
