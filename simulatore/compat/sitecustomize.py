# Python 3.11 ha rimosso il modo 'U' di open(), usato dai testlib più vecchi.
import builtins

_open = builtins.open


def _apri(file, mode="r", *args, **kwargs):
    if isinstance(mode, str):
        mode = mode.replace("U", "")
    return _open(file, mode, *args, **kwargs)


builtins.open = _apri
