"""Il terminale su Windows: PowerShell in una ConPTY. Stesse funzioni di terminale_posix."""

from winpty import PtyProcess

from . import runner

SHELL = ["powershell.exe", "-NoLogo", "-NoProfile", "-NoExit", "-Command", "function prompt {'$ '}"]


def apri(cartella):
    """(processo, processo): qui si legge e si scrive dallo stesso oggetto."""
    p = PtyProcess.spawn(SHELL, cwd=str(cartella), env=runner.ambiente(cartella), dimensions=(24, 80))
    return p, p


def dimensiona(p, colonne, righe):
    p.setwinsize(righe, colonne)


def chiudi(p, _):
    runner.uccidi_albero(p.pid)
    p.close(force=True)


def leggi(p, fermo):
    try:
        while not fermo.is_set():
            if testo := p.read(65536):
                return testo.encode(errors="replace")
    except (EOFError, OSError):  # shell uscita o terminale chiuso
        pass
    return b""


def scrivi(p, dati, fermo):
    p.write(dati.decode(errors="replace"))
