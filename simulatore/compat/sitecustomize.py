# Python 3.11 ha rimosso il modo 'U' di open(), usato dai testlib più vecchi.
# Windows scrive \r\n nei file di testo, ma i test confrontano byte per byte con file che hanno \n.
import builtins
import os

_open = builtins.open


def _apri(file, mode="r", *args, **kwargs):
    if isinstance(mode, str):
        mode = mode.replace("U", "")
        if os.name == "nt" and "b" not in mode and set(mode) & set("wax") and len(args) < 4:
            kwargs.setdefault("newline", "\n")
    return _open(file, mode, *args, **kwargs)


builtins.open = _apri


def _segui_righe(destinazione):
    """Annota, per ogni test, la riga di program.py da cui è uscita l'ultima eccezione. Non cambia l'esecuzione."""
    import atexit
    import os
    import sys

    trovate, mon = {}, sys.monitoring

    def uscita(codice, _, errore):
        if not codice.co_filename.endswith("program.py"):
            return
        f = sys._getframe(1).f_back
        if f is None or f.f_code.co_filename.endswith("program.py"):  # chiamata interna: conta quella esterna
            return
        riga, tb = None, errore.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename.endswith("program.py"):
                riga = tb.tb_lineno
            tb = tb.tb_next
        if riga and isinstance(errore, SystemExit):
            trovate["_uscita"] = ("SystemExit", riga)
        while f and not f.f_code.co_name.startswith("test"):
            f = f.f_back
        if f and riga:
            trovate[f.f_code.co_name] = (type(errore).__name__, riga)

    def scrivi(pid=os.getpid()):
        if trovate and os.getpid() == pid:
            with _open(destinazione, "w", encoding="utf-8") as out:
                out.writelines(f"{t}\t{tipo}\t{riga}\n" for t, (tipo, riga) in trovate.items())

    mon.use_tool_id(4, "simulatore")
    mon.register_callback(4, mon.events.PY_UNWIND, uscita)
    mon.set_events(4, mon.events.PY_UNWIND)
    atexit.register(scrivi)


def _avvia():
    import os
    if destinazione := os.environ.pop("SIM_RIGHE", None):
        _segui_righe(destinazione)


_avvia()
