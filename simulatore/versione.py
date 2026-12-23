"""C'è una versione nuova su GitHub? Si confronta il numero in pyproject.toml: va alzato a ogni pubblicazione."""

import re
import urllib.request
from functools import lru_cache
from importlib.metadata import version

from . import percorsi

PUBBLICATA = "https://raw.githubusercontent.com/stoppo22/studio-fondamenti/main/pyproject.toml"


def _numeri(testo: str) -> tuple[int, ...]:
    return tuple(int(n) for n in testo.split("."))


@lru_cache  # shortcut: un controllo per avvio; se l'app resta accesa per giorni l'avviso arriva al riavvio
def ce_n_e_una_nuova() -> bool:
    if percorsi.DA_GIT:  # chi ha scaricato il progetto si aggiorna con git
        return False
    try:
        with urllib.request.urlopen(PUBBLICATA, timeout=5) as r:
            pubblicata = re.search(r'(?m)^version = "([\d.]+)"', r.read(20_000).decode())[1]
        return _numeri(pubblicata) > _numeri(version("simulatore"))
    except (OSError, ValueError, TypeError):  # senza rete, o risposta inattesa: nessun avviso
        return False
