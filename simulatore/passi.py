"""Esecuzione passo passo di un test."""

from . import runner
from .confronto import errore_di_sintassi, leggi_dati

LIMITE_BYTE = 5_000_000
FINI = ("ritorno", "eccezione", "passi", "tempo")


def calcola(prova, codice: str, test: str) -> dict:
    esercizio = runner.esercizio_di(test)
    vuota = {"test": test, "esercizio": esercizio, "funzione": esercizio, "passi": [], "valori": [], "frame": [],
             "alberi": [], "stampato": "", "fine": "eccezione"}
    if errore_di_sintassi(codice):
        return vuota
    richiesta = {"modo": "passi", "test": test}
    with runner.strumento(prova, codice, richiesta, runner.ATTESA_TEST_SINGOLO) as (cartella, scaduto, _):
        file = cartella / ".sim" / "passi.json"
        if file.is_file() and file.stat().st_size > LIMITE_BYTE:
            return {**vuota, "fine": "passi"}
        d = leggi_dati(file)
    liste = ("passi", "valori", "frame", "alberi")
    if not all(isinstance(d.get(k), list) for k in liste) or d.get("fine") not in FINI:
        return {**vuota, "fine": "tempo" if scaduto else "eccezione"}
    primo = d["frame"][0] if d["frame"] and isinstance(d["frame"][0], dict) else {}
    return {**vuota, "funzione": str(primo.get("funzione", esercizio))[:100], **{k: d[k] for k in liste}, "passi": d["passi"][:5000],
            "stampato": str(d.get("stampato", ""))[:20_000], "fine": d["fine"]}
