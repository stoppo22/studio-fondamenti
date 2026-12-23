"""Il terminale su macOS e Linux: una shell in un pty."""

import fcntl
import os
import pty
import select
import signal
import struct
import subprocess
import termios

from . import runner

SHELL = ["/bin/zsh", "-f", "-i"] if runner.MAC else ["/bin/bash", "--norc", "--noprofile", "-i"]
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
    elenco = subprocess.run(["ps", "-axo", "pid="], capture_output=True, text=True).stdout.split()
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


def leggi(fd, fermo):
    try:
        while not fermo.is_set():
            if select.select([fd], [], [], 0.1)[0]:
                return os.read(fd, 65536)
    except (OSError, ValueError):  # shell uscita o fd già chiuso
        pass
    return b""


def scrivi(fd, dati, fermo):
    while dati and not fermo.is_set():
        if select.select([], [fd], [], 0.1)[1]:
            dati = dati[os.write(fd, dati[:512]):]
