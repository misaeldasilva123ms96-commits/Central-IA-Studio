"""Optional Linux-only test harness. Do not distribute Qt with the Windows app."""

import json
import os
import pathlib
import subprocess
import sys
import time
import traceback
from tempfile import TemporaryDirectory
from threading import Event

import webview
from PyQt6.QtCore import QObject, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtNetwork import QNetworkCookie


class Bridge(QObject):
    send = pyqtSignal()

    @pyqtSlot()
    def set_cookie(self):
        cookie = QNetworkCookie(b"central_desktop", key.encode())
        cookie.setPath("/")
        cookie.setHttpOnly(True)
        cookie.setSameSitePolicy(QNetworkCookie.SameSite.Strict)
        w.native.profile.cookieStore().setCookie(cookie, QUrl(url))


bridge = Bridge()
bridge.send.connect(bridge.set_cookie)
if len(sys.argv) != 2 or sys.platform != "linux" or not __debug__:
    raise SystemExit(
        "Run on Linux with an absolute service launcher argument, without -O."
    )
launcher = pathlib.Path(sys.argv[1]).resolve(strict=True)
passed = Event()
profile = TemporaryDirectory(prefix="studio-poc-")
p = subprocess.Popen(
    [launcher, "--desktop", "--no-browser"],
    cwd=launcher.parent,
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    env=dict(os.environ, CENTRAL_DATA_DIR=profile.name),
)
port, key = p.stdout.readline().decode().split()
url = "http://127.0.0.1:" + port
w = webview.create_window(
    "Studio POC", html="<html><body>Iniciando</body></html>", width=1100, height=720
)


def test():
    try:
        time.sleep(1)
        bridge.send.emit()
        time.sleep(0.5)
        w.load_url(url)
        time.sleep(6)
        assert w.run_js("!!document.querySelector('.app-shell')")
        print(
            w.run_js(
                """(()=>{const t=document.querySelector('.chat-host:not([hidden]) textarea[aria-label="Mensagem"]');Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(t,'Quanto é 2 + 2? Responda em **negrito**.');t.dispatchEvent(new Event('input',{bubbles:true}));return t.value})()"""
            ),
            flush=True,
        )
        time.sleep(0.3)
        w.run_js(
            """document.querySelector('.chat-host:not([hidden]) button.send-button').click()"""
        )
        for _ in range(25):
            time.sleep(1)
            if not w.run_js("!!document.querySelector('button.stop-button')"):
                break
        print(w.run_js("document.body.innerText.slice(-600)"), flush=True)
        print(
            w.run_js(
                "Array.from(document.querySelectorAll('.messages strong')).map(x=>x.innerText)"
            ),
            flush=True,
        )

        def click(label):
            assert w.run_js(
                "(()=>{let b=[...document.querySelectorAll('button')].find(b=>b.offsetWidth&&(b.innerText.trim()==="
                + json.dumps(label)
                + "||b.ariaLabel==="
                + json.dumps(label)
                + ")); if(!b)return false;b.click();return true;})()"
            ), label
            time.sleep(0.65)

        def check(label):
            assert label in w.run_js("document.body.innerText"), label
            print("PASS", label, flush=True)

        assert (
            "4"
            in w.run_js(
                "document.querySelector('.chat-host:not([hidden]) .messages').innerText"
            ).split("Você")[-1]
        )
        click("Studio Multimídia")
        check("Gerar vídeo")
        click("Escolher modelo na biblioteca")
        check("Biblioteca de modelos")
        check("Wan 2.1")
        check("Stable Diffusion")
        click("Selecionar para imagem")
        check("Criar imagem")
        click("Plugins e Habilidades")
        check("Calculadora")
        click("Agente")
        check("Internet")
        click("Abrir ajustes do Central IA")
        click("Usar tema claro")
        assert w.run_js("document.documentElement.dataset.theme") == "light"
        print("PASS tema claro", flush=True)
        click("Abrir ajustes do Central IA")
        click("Configurações")
        check("Atualizações do Studio")
        w.resize(720, 560)
        time.sleep(1)
        assert w.run_js("document.documentElement.scrollWidth<=innerWidth")
        print("PASS largura 720")
        passed.set()
    except Exception:
        traceback.print_exc()
    finally:
        w.destroy()


try:
    webview.start(test, gui="qt", private_mode=True)
finally:
    p.stdin.close()
    try:
        code = p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
        raise
    finally:
        profile.cleanup()
if code or not passed.is_set():
    raise SystemExit(1)
