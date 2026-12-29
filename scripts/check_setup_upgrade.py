"""Exercise an in-place Setup upgrade on a disposable Windows runner only."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile

from test_windows_distribution import App, ROOT, Store, firewall, start_engine, wait_dead


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def run():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.name != "nt":
        raise RuntimeError("Requires a disposable Windows runner")
    root = Path(tempfile.mkdtemp(dir=os.environ["RUNNER_TEMP"], prefix="upgrade-"))
    install, data = root / "Studio", root / "profile"
    exe = install / "CentralIAStudio.exe"
    old = root / "CentralIAStudio-Setup-0.9.2-x64.exe"
    new = ROOT / "work/desktop-output/CentralIAStudio-Setup-0.9.3-x64.exe"
    subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location",
                    "--proto", "=https", "--retry", "3", "--output", str(old),
                    "https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/download/v0.9.2/" + old.name],
                   check=True, timeout=600)
    assert digest(old) == "b006f42cdc4049524f3c178aceeeb93998da56b743bf987ae5830d7ecab5cb62"
    assert digest(new) == json.loads((new.parent / "desktop-report.json").read_bytes())["sha256"]
    model = root / "external" / "tiny.gguf"
    model.parent.mkdir()
    shutil.copyfile(ROOT / "work/tiny.gguf", model)
    bundled = install / "starter/Qwen3.5-0.8B-Q4_K_M.gguf"
    env = dict(os.environ, CENTRAL_DATA_DIR=str(data))
    rules = []
    try:
        for program in (old, new, exe, install / "CentralDesktop.exe", install / "_internal/engine/central-engine-nocuda.exe"):
            rule = root.name + "-" + program.name
            firewall(program, rule)
            rules.append((program, rule))
        for version, setup in [("0.9.2", old), ("0.9.3", new)]:
            subprocess.run([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                            "/DIR=" + str(install)], check=True, env=env, timeout=420)
            assert bundled.is_file()
            app = App(exe, env, root / version, ("--data-dir", str(data)))
            try:
                assert app.bootstrap["version"] == version
                assert Path(app.bootstrap["runtime"]["data_directory"]).samefile(data)
                if setup == old:
                    ids = [app.api("/api/conversations", {"title": kind, "kind": kind})["id"]
                           for kind in ("chat", "agent")]
                    for index, cid in enumerate(ids):
                        response = app.http.post("/api/attachments?name=example.txt", content=f"fixture-{index}".encode())
                        aid = response.raise_for_status().json()["id"]
                        store = Store(data)
                        store.add_message(cid, "user", "Pergunta", attachments=[aid])
                        store.add_message(cid, "assistant", "Resposta")
                else:
                    assert app.bootstrap["settings"]["folders"] == [str(model.parent)]
                messages = [app.api("/api/conversations/" + cid) for cid in ids]
                for index, rows in enumerate(messages):
                    assert [m["content"] for m in rows] == ["Pergunta", "Resposta"]
                    aid = rows[0]["attachments"][0]["id"]
                    assert app.http.get("/api/attachments/" + aid + "/content").raise_for_status().content == f"fixture-{index}".encode()
                state = messages, digest(model), digest(bundled)
                if setup == old:
                    before = state
                else:
                    assert state == before
                pid, _, _ = start_engine(app, model)
                app.api("/api/engine/stop", {})
                assert wait_dead(pid)
            finally:
                app.close()
            with sqlite3.connect(data / "central.sqlite3") as db:
                assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
                if setup == old:
                    with sqlite3.connect(root / "backup.sqlite3") as backup:
                        db.backup(backup)
        report = dict(previous=digest(old), candidate=digest(new), conversations=len(ids),
                      messages=sum(map(len, messages)), linked_attachments=2,
                      external_model=state[1], bundled_model=state[2], integrity="ok")
        (ROOT / "work/test-setup-upgrade.json").write_text(json.dumps(report), encoding="utf-8")
        print("SETUP_UPGRADE", json.dumps(report))
    finally:
        for program, rule in rules:
            firewall(program, rule, False)


if __name__ == "__main__":
    run()
