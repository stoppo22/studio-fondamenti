"""Una shell vera in un pty, nella sandbox della cartella di lavoro."""

import threading
import fcntl
import json
import os
import pty
import select
import signal
import struct
import subprocess
import termios

import anyio
from anyio.to_thread import run_sync

from starlette.websockets import WebSocket, WebSocketDisconnect

from . import runner

SHELL = ["/bin/zsh", "-f", "-i"]
# os.login_tty in un processo a parte: niente preexec_fn in un server con più thread
AGGANCIA = "import os,sys; os.login_tty(0); os.execv(sys.argv[1], sys.argv[1:])"


def apri(cartella):
    """(processo, fd del lato server)."""
    comando = runner.comando_sandbox(cartella, SHELL, terminale=True)
    padrone, schiavo = pty.openpty()
    try:
        processo = subprocess.Popen([runner.PYTHON, "-I", "-c", AGGANCIA, *comando], cwd=cartella,
                                    env={**runner.ambiente(cartella), "PS1": "$ "},
                                    stdin=schiavo, stdout=schiavo, stderr=schiavo)
    except BaseException:
        os.close(padrone)
        raise
    finally:
        os.close(schiavo)
    return processo, padrone


def dimensiona(fd, colonne, righe):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", righe, colonne, 0, 0))


def chiudi(processo, fd):
    """Uccide tutta la sessione del terminale, compresi i gruppi dei lavori in background."""
    pid = processo.pid
    elenco = subprocess.run(["/bin/ps", "-axo", "pid="], capture_output=True, text=True).stdout.split()
    for altro in map(int, elenco):
        try:
            if os.getsid(altro) == pid:
                os.kill(altro, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    processo.kill()
    os.close(fd)  # prima di wait: l'uscita dal pty può bloccarsi finché c'è output non letto
    processo.wait()


def _leggi(fd, fermo):
    try:
        while not fermo.is_set():
            if select.select([fd], [], [], 0.1)[0]:
                return os.read(fd, 65536)
    except (OSError, ValueError):  # shell uscita o fd già chiuso
        pass
    return b""


def _scrivi(fd, dati, fermo):
    while dati and not fermo.is_set():
        if select.select([], [fd], [], 0.1)[1]:
            dati = dati[os.write(fd, dati[:512]):]


async def collega(ws: WebSocket, cartella):
    processo, fd = apri(cartella)
    fermo = threading.Event()

    async def esce(gruppo):
        try:
            while blocco := await run_sync(_leggi, fd, fermo, abandon_on_cancel=True):
                await ws.send_bytes(blocco)
        except (WebSocketDisconnect, RuntimeError, OSError):
            pass
        gruppo.cancel_scope.cancel()

    async def entra(gruppo):
        try:
            while True:
                testo = await ws.receive_text()
                try:
                    m = json.loads(testo)
                    if m["t"] == "i":
                        await run_sync(_scrivi, fd, str(m["d"]).encode(errors="replace"), fermo, abandon_on_cancel=True)
                    elif m["t"] == "r":
                        dimensiona(fd, max(1, min(int(m["c"]), 1000)), max(1, min(int(m["r"]), 1000)))
                except (ValueError, KeyError, TypeError, OverflowError, struct.error):
                    continue  # messaggio malformato: si ignora
        except (WebSocketDisconnect, RuntimeError, KeyError, OSError):
            pass
        gruppo.cancel_scope.cancel()

    try:
        async with anyio.create_task_group() as gruppo:
            gruppo.start_soon(esce, gruppo)
            gruppo.start_soon(entra, gruppo)
    finally:  # niente await prima di chiudi: deve girare anche se il server ci annulla
        fermo.set()
        chiudi(processo, fd)
    try:
        await ws.close()
    except (RuntimeError, WebSocketDisconnect):
        pass
