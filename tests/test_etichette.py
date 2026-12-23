import json
import re
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CATALOGO = json.loads((RADICE / "dati/catalogo.json").read_text(encoding="utf-8"))
ETICHETTE = json.loads((RADICE / "simulatore/etichette.json").read_text(encoding="utf-8"))
ATTESI = {(p, e["id"]) for p, v in CATALOGO.items() if v["stato"] in ("verificata", "parziale")
          for e in v["esercizi"] if e["verificato"]}

TIPI = {"stringhe", "liste", "dizionari", "file di testo", "json", "immagini", "matrici", "alberi binari",
        "alberi n-ari", "cartelle", "ricorsione su sequenze", "combinazioni e giochi"}
CONCETTI = {"ordinamento con più criteri", "conteggi", "raggruppare", "modifica sul posto", "insiemi",
            "slicing e indici", "conversioni di tipo", "maiuscole e punteggiatura", "parsing di righe",
            "scrittura su file", "formato dell'output", "coordinate e bordi", "disegno di figure",
            "ricerca di figure", "rotazioni e copie", "caso base", "valore dai figli al padre",
            "valore dal padre ai figli", "accumulo nella ricorsione", "profondità e livelli", "percorsi",
            "costruzione di alberi", "modifica di alberi", "esplorazione di cartelle",
            "generare tutte le combinazioni", "evitare doppioni", "simulazione a passi", "massimo e minimo",
            "aritmetica", "unione di dati da più fonti"}
CODICE = re.compile(r"\b(func|es|ex)\d|[=<>\[\]{}()_`#]|\w\.\w|\b(def|return|lambda|len|range|sorted)\b")


def voci():
    return {(p, e): x for p, v in ETICHETTE.items() for e, x in v.items()}


def riciclati():
    """Gruppo di ogni esercizio secondo i legami `simili` del catalogo."""
    capo = {}

    def radice(k):
        while capo.get(k, k) != k:
            k = capo[k]
        return k

    for p, v in CATALOGO.items():
        for s in v["simili"]:
            for mio, suo in s["esercizi"]:
                capo[radice((p, mio))] = radice((s["prova_id"], suo))
    return radice


def test_copertura_esatta():
    assert len(ATTESI) == 291
    assert set(voci()) == ATTESI


def test_valori_ammessi():
    errori = []
    for chiave, x in voci().items():
        c = x.get("concetti", [])
        if not (set(x) == {"tipo", "concetti", "difficolta", "minuti", "breve"}
                and x["tipo"] in TIPI and 1 <= len(c) <= 4 and len(set(c)) == len(c) and set(c) <= CONCETTI
                and x["difficolta"] in (1, 2, 3) and x["minuti"] > 0 and x["minuti"] % 5 == 0
                and 0 < len(x["breve"]) <= 60 and not CODICE.search(x["breve"])):
            errori.append(chiave)
    assert not errori, errori


def test_breve_unico_fra_non_riciclati():
    radice, visti, errori = riciclati(), {}, []
    for chiave, x in voci().items():
        primo = visti.setdefault(x["breve"].lower(), chiave)
        if radice(primo) != radice(chiave):
            errori.append((primo, chiave))
    assert not errori, errori


def test_minuti_prove_2025_2026():
    totali = [sum(x["minuti"] for x in v.values()) for p, v in ETICHETTE.items() if p.startswith("2025-2026")]
    assert 90 <= sum(totali) / len(totali) <= 180
