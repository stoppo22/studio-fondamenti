"""Perché un test è fallito: il risultato dello studente accanto a quello atteso."""

import ast
import difflib
import json
import os
import re
import shutil
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import percorsi, runner, soluzioni

MAX_RIGHE = 2000
MAX_TESTO = 20_000
FORMATO = ".4"  # cambia quando cambia ciò che lo strumento scrive: gli attesi si ricalcolano
_lock_attesi = threading.Lock()


def leggi_dati(file: Path) -> dict:
    """Un file scritto nella sandbox: si accetta solo se è un file vero, piccolo, con un dizionario dentro."""
    try:
        if file.parent.is_symlink() or file.is_symlink() or not file.is_file() or file.stat().st_size > 30_000_000:
            return {}
        dati = json.loads(file.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError, RecursionError):
        return {}
    return dati if isinstance(dati, dict) else {}


def _copia_png(sim: Path, nome, destinazione: Path) -> bool:
    if not isinstance(nome, str) or not re.fullmatch(r"f\d+", nome):
        return False
    f = sim / nome
    if sim.is_symlink() or f.is_symlink() or not f.is_file():
        return False
    shutil.copyfile(f, destinazione)
    return True


def attesi(prova, test) -> tuple[dict, Path]:
    """Il test eseguito con la soluzione ufficiale. Si calcola una volta sola."""
    cartella = percorsi.DATI / "attesi" / prova["id"] / f"{test}{FORMATO}"
    if dati := leggi_dati(cartella / "dati.json"):
        return dati, cartella
    with _lock_attesi:
        if dati := leggi_dati(cartella / "dati.json"):
            return dati, cartella
        codice = soluzioni.codice_per(prova, runner.esercizio_di(test))
        if codice is None:
            return {}, cartella
        richiesta = {"modo": "confronto", "test": test}
        with runner.strumento(prova, codice, richiesta, runner.ATTESA_TEST_SINGOLO, soluzioni.riservata()) as (c, scaduto, punti):
            dati = leggi_dati(c / ".sim" / "dati.json")
            if scaduto or not punti or not dati:
                return {}, cartella
            cartella.parent.mkdir(parents=True, exist_ok=True)
            nuova = Path(tempfile.mkdtemp(dir=cartella.parent))
            for f in (c / ".sim").iterdir():
                if f.is_file() and not f.is_symlink():
                    shutil.copyfile(f, nuova / f.name)
        shutil.rmtree(cartella, ignore_errors=True)
        os.replace(nuova, cartella)
        return dati, cartella


# ---------------------------------------------------------------- valori

def _parentesi(n) -> tuple[str, str]:
    t = n["t"]
    base = {"list": ("[", "]"), "tuple": ("(", ",)" if len(n["c"]) == 1 else ")"), "dict": ("{", "}"), "set": ("{", "}")}
    if t in base:
        return base[t]
    return f"{t}(" + {"s": "[", "m": "{", "i": "{"}[n["k"]], {"s": "]", "m": "}", "i": "}"}[n["k"]] + ")"


def _nidificato(a: dict) -> str:
    nodi = {n["id"]: n for n in a["nodi"]}

    def testo(i, prof):
        if i is None:
            return "None"
        n = nodi[i]
        if prof > 30:
            return "..."
        figli = [testo(f, prof + 1) for f in n["figli"]]
        return f"[{', '.join([n['valore'], *figli])}]"
    return testo(a["radice"], 0)


def ordine(n: dict):
    """Chiave di ordinamento naturale: numeri come numeri, stringhe come stringhe, tipi diversi a gruppi."""
    if n.get("k") == "s":
        return (2, [ordine(x) for x in n["c"]])
    r, t = n.get("r", ""), n["t"]
    try:
        if t in ("int", "float", "bool"):
            return (0, float(1 if r == "True" else 0 if r == "False" else r))
        if t == "str":
            return (1, ast.literal_eval(r))
    except (ValueError, SyntaxError, OverflowError):
        pass
    return (3, t, r)


def compatto(n: dict) -> str:
    k = n.get("k")
    if k == "a":
        return f"{n['t']} {_nidificato(n['albero'])}"
    if not k:
        return n["r"]
    if not n["c"]:
        return {"list": "[]", "tuple": "()", "dict": "{}"}.get(n["t"], f"{n['t']}()")
    da, a = _parentesi(n)
    if k == "m":
        dentro = [f"{compatto(x)}: {compatto(y)}" for x, y in n["c"]]
    else:
        dentro = [compatto(x) for x in (sorted(n["c"], key=ordine) if k == "i" else n["c"])]
    if n.get("tronco"):
        dentro.append("...")
    return da + ", ".join(dentro) + a


def righe_di(n: dict, prefisso="", larghezza=80) -> list[str]:
    """repr su più righe quando è lungo."""
    testo = prefisso + compatto(n)
    if len(testo) <= larghezza or n.get("k") not in ("s", "m", "i") or not n["c"]:
        return [testo]
    da, a = _parentesi(n)
    res = [prefisso + da]
    voci = [(f"{compatto(x)}: ", y) for x, y in n["c"]] if n["k"] == "m" else [("", x) for x in n["c"]]
    if n["k"] == "i":
        voci.sort(key=lambda v: ordine(v[1]))
    for chiave, x in voci:
        res += ["  " + r for r in righe_di(x, chiave, larghezza - 2)]
        res[-1] += ","
    return [*res, a]


def ordinato(n: dict) -> dict:
    """I dizionari con le chiavi in ordine: due uguali scritti in ordine diverso danno le stesse righe."""
    k = n.get("k")
    if k == "m":
        return {**n, "c": sorted(([x, ordinato(y)] for x, y in n["c"]), key=lambda c: ordine(c[0]))}
    if k in ("s", "i"):
        return {**n, "c": [ordinato(x) for x in n["c"]]}
    return n


def canonico(n) -> str:
    """Uguaglianza nostra, usata solo dove il grader non ha detto la sua."""
    if n is None:
        return "\0"
    k = n.get("k")
    if k == "m":
        return n["t"] + "{" + ",".join(sorted(f"{canonico(x)}:{canonico(y)}" for x, y in n["c"])) + "}"
    if k in ("s", "i"):
        figli = [canonico(x) for x in n["c"]]
        return n["t"] + "[" + ",".join(sorted(figli) if k == "i" else figli) + "]" + str(n.get("n"))
    if k == "a":
        return _nidificato(n["albero"])
    return f"{n['t']}:{n['r']}"


def mostra(n) -> dict | None:
    if n is None:
        return None
    testo = "\n".join(righe_di(n))
    return {"tipo": n["t"], "testo": testo[:MAX_TESTO], "troncato": bool(n.get("tronco")) or len(testo) > MAX_TESTO,
            "albero": n["albero"] if n.get("k") == "a" else None}


# ---------------------------------------------------------------- parti

def _segni(a: str, b: str) -> tuple[list, list]:
    if len(a) > 2000 or len(b) > 2000:
        return [[0, len(a)]], [[0, len(b)]]
    op = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
    return [[i, j] for _, i, j, _, _ in op if j > i], [[i, j] for _, _, _, i, j in op if j > i]


def _riga(mio, atteso, stato, segni=([], [])):
    return {"mio": mio, "atteso": atteso, "stato": stato, "segni_mio": segni[0], "segni_atteso": segni[1]}


def allinea(mie: list[str], attese: list[str], chiave=str) -> list[dict]:
    res = []
    op = difflib.SequenceMatcher(None, [chiave(x) for x in mie], [chiave(x) for x in attese]).get_opcodes()
    for tipo, i1, i2, j1, j2 in op:
        for k in range(max(i2 - i1, j2 - j1)):
            a = mie[i1 + k] if i1 + k < i2 else None
            b = attese[j1 + k] if j1 + k < j2 else None
            if tipo == "equal":
                res.append(_riga(a, b, "uguale"))
            elif a is None:
                res.append(_riga(None, b, "manca"))
            elif b is None:
                res.append(_riga(a, None, "in_piu"))
            else:
                res.append(_riga(a, b, "diversa", _segni(a, b)))
    return res


def _elementi(n: dict) -> list[str]:
    """Una riga (o più, se lungo) per elemento."""
    k = n.get("k")
    if not n["c"] if k else False:
        return []
    if k == "s":
        return [r for x in n["c"] for r in righe_di(x)]
    if k == "i":
        return [r for x in sorted(n["c"], key=ordine) for r in righe_di(x)]
    if k == "m":
        return [r for x, y in n["c"] for r in righe_di(y, f"{compatto(x)}: ")]
    return righe_di(n)


def righe_valori(mio, atteso) -> list[dict]:
    mio, atteso = mio and ordinato(mio), atteso and ordinato(atteso)
    if mio is None:
        return [_riga(None, r, "manca") for r in _elementi(atteso)] if atteso else []
    if atteso is None:
        return [_riga(r, None, "in_piu") for r in _elementi(mio)]
    if mio.get("k") != atteso.get("k") and ("m" in (mio.get("k"), atteso.get("k")) or not mio.get("k") or not atteso.get("k")):
        return allinea(righe_di(mio), righe_di(atteso))
    if mio.get("k") == "m":
        miei = {compatto(x): y for x, y in mio["c"]}
        suoi = {compatto(x): y for x, y in atteso["c"]}
        chiavi = {compatto(x): ordine(x) for x, _ in [*mio["c"], *atteso["c"]]}
        res = []
        for c in sorted(chiavi, key=chiavi.get):
            a = righe_di(miei[c], f"{c}: ") if c in miei else []
            b = righe_di(suoi[c], f"{c}: ") if c in suoi else []
            res += allinea(a, b)
        return res
    if mio.get("k") == "s" == atteso.get("k") and len(mio["c"]) == len(atteso["c"]):
        # stessa lunghezza: indice per indice
        return [r for x, y in zip(mio["c"], atteso["c"]) for r in allinea(righe_di(x), righe_di(y))]
    return allinea(_elementi(mio), _elementi(atteso))


def taglia(righe: list[dict]) -> tuple[list[dict], int]:
    if len(righe) <= MAX_RIGHE:
        return righe, 0
    tieni = set()
    for i, r in enumerate(righe):
        if r["stato"] != "uguale":
            tieni.update(range(max(0, i - 3), min(len(righe), i + 4)))
        if len(tieni) >= MAX_RIGHE:
            break
    scelte = [righe[i] for i in sorted(tieni or range(MAX_RIGHE))[:MAX_RIGHE]]
    return scelte, len(righe) - len(scelte)


def parte_righe(di, titolo, righe, uguale, mio_tipo, atteso_tipo) -> dict:
    if uguale:
        for r in righe:
            r.update(stato="uguale", segni_mio=[], segni_atteso=[])
    righe, tagliate = taglia(righe)
    for r in righe:  # un output enorme non diventa una risposta enorme
        r["mio"], r["atteso"] = (x if x is None else x[:2000] for x in (r["mio"], r["atteso"]))
    return {"tipo": "righe", "di": di, "titolo": titolo, "uguale": uguale, "mio_tipo": mio_tipo,
            "atteso_tipo": atteso_tipo, "righe": righe, "tagliate": tagliate}


def nodi_diversi(mio: dict | None, atteso: dict) -> tuple[list[int], list[int]]:
    """Confronto per posizione: un nodo è diverso se cambia il valore o non ha il corrispondente."""
    a = {n["id"]: n for n in mio["nodi"]} if mio else {}
    b = {n["id"]: n for n in atteso["nodi"]}
    miei, suoi = [], []
    pila = [(mio["radice"] if mio else None, atteso["radice"])]
    while pila:
        i, j = pila.pop()
        x, y = a.get(i), b.get(j)
        if x and y and x["valore"] == y["valore"]:
            pass
        else:
            if x:
                miei.append(i)
            if y:
                suoi.append(j)
        f, g = (x or {}).get("figli", []), (y or {}).get("figli", [])
        for k in range(max(len(f), len(g))):
            coppia = (f[k] if k < len(f) else None, g[k] if k < len(g) else None)
            if coppia != (None, None):
                pila.append(coppia)
    return sorted(miei), sorted(suoi)


def parte_valore(titolo, mio, atteso, uguale) -> dict:
    """mio e atteso sono strutture dello strumento; mio None = nessun valore."""
    if atteso and atteso.get("k") == "a" and (mio is None or mio.get("k") == "a"):
        a = mio and mio["albero"]
        miei, suoi = ([], []) if uguale else nodi_diversi(a, atteso["albero"])
        return {"tipo": "albero", "titolo": titolo, "uguale": uguale, "mio": a, "atteso": atteso["albero"],
                "diversi_mio": miei, "diversi_atteso": suoi}
    return parte_righe("valore", titolo, righe_valori(mio, atteso), uguale,
                       mio and mio["t"], atteso and atteso["t"])


class _Parti:
    def __init__(self, url, dest: Path, sim: Path, sim_attesi: Path, coda=""):
        self.coda = coda
        self.url, self.dest, self.sim, self.sim_attesi = url, dest, sim, sim_attesi
        self.parti, self.frasi = [], []

    def valore(self, titolo, mio, atteso, uguale, frase=None):
        parte = parte_valore(titolo, mio, atteso, uguale)
        # il risultato e l'argomento modificato possono essere la stessa struttura: una parte sola
        uguali = ("tipo", "uguale", "mio", "atteso", "righe")
        if any(p["titolo"].startswith("Risultato") and all(p.get(k) == parte.get(k) for k in uguali)
               for p in self.parti):
            return
        self.parti.append(parte)
        self.frasi.append(None if uguale else frase or frase_valori(mio, atteso))

    def file(self, c, mio_voce, atteso_voce, uguale, sim_mio):
        """c: la voce dello strumento (tipo e nome); sim_mio/atteso presi ciascuno dalla sua cartella."""
        nome, tipo = c["nome"], c["tipo"]
        titolo = f"File {nome}"
        if tipo == "immagine":
            self.immagine(nome, c, mio_voce, atteso_voce, uguale, sim_mio)
        elif tipo == "json":
            self.parti.append(parte_valore(titolo, mio_voce, atteso_voce, uguale))
            self.frasi.append(None if uguale else
                              f"Il file {nome} non è stato creato." if mio_voce is None else
                              f"Il file {nome} non è un JSON valido." if c.get("non_json") else
                              frase_valori(mio_voce, atteso_voce))
        else:
            a, b = (None if x is None else x.splitlines() for x in (mio_voce, atteso_voce))
            chiave = str.strip if c.get("da_grader") else str
            righe = allinea(a or [], b or [], chiave)
            parte = parte_righe("file", titolo, righe, uguale, None if a is None else "testo", "testo")
            self.parti.append(parte)
            self.frasi.append(None if uguale else frase_testo(nome, mio_voce, atteso_voce, parte["righe"]))

    def immagine(self, nome, c, mio, atteso, uguale, sim_mio):
        n = len(self.parti)
        figure = {}
        for chi, voce, sim in (("mio", mio, sim_mio), ("atteso", atteso, self.sim_attesi)):
            figure[chi] = None
            if isinstance(voce, dict) and _copia_png(sim, voce.get("file"), self.dest / f"{chi}-{n}.png"):
                figure[chi] = {"url": f"{self.url}/{chi}-{n}.png{self.coda}", "larghezza": int(voce["w"]),
                               "altezza": int(voce["h"])}
        if figure["atteso"] is None:
            return
        a, b = figure["mio"], figure["atteso"]
        diversi, primo = c.get("diversi"), c.get("primo")
        self.parti.append({"tipo": "immagine", "titolo": f"Immagine {nome}", "uguale": uguale, **figure,
                           "diversi": 0 if uguale else diversi, "primo": None if uguale else primo})
        frase = None
        if not uguale:
            if a is None:
                frase = f"L'immagine {nome} non si apre: non è un PNG valido." if mio else \
                    f"L'immagine {nome} non è stata creata."
            elif (a["larghezza"], a["altezza"]) != (b["larghezza"], b["altezza"]):
                frase = f"L'immagine è {a['larghezza']}x{a['altezza']} invece di {b['larghezza']}x{b['altezza']}."
            elif diversi:
                frase = (f"L'immagine ha {diversi} pixel diversi, il primo in x={primo[0]}, y={primo[1]}."
                         if diversi > 1 else f"L'immagine ha un pixel diverso, in x={primo[0]}, y={primo[1]}.")
            else:
                frase = f"L'immagine {nome} non è quella attesa."
        self.frasi.append(frase)


# ---------------------------------------------------------------- frasi

NOMI = {"list": ("una", "lista"), "tuple": ("una", "tupla"), "dict": ("un", "dizionario"), "set": ("un", "insieme"),
        "str": ("una", "stringa"), "int": ("un", "numero intero"), "float": ("un", "numero con la virgola"),
        "bool": ("un", "booleano")}


ARTICOLO = {"lista": "La ", "tupla": "La ", "insieme": "L'"}


def _un(t):
    if t == "NoneType":
        return "None"
    articolo, nome = NOMI.get(t, ("un oggetto", t))
    return f"{articolo} {nome}"


def _corto(n) -> str:
    t = compatto(n)
    return t if len(t) <= 60 else t[:57] + "..."


PIGRI = {"map", "filter", "zip", "generator", "reversed", "enumerate"}
CONTENITORI = {"tuple": ("tupla", "tuple"), "set": ("insieme", "set"), "dict": ("dizionario", "dict")}


def _coppia(x, y) -> str:
    """"hai X invece di Y", accorciando attorno al primo carattere diverso."""
    a, b = compatto(x), compatto(y)
    if max(len(a), len(b)) > 40:
        k = next((i for i, (p, q) in enumerate(zip(a, b)) if p != q), min(len(a), len(b)))
        da = max(0, k - 15)
        a, b = (("..." if da else "") + t[da:da + 37] + ("..." if len(t) > da + 37 else "") for t in (a, b))
    return f"hai {a} invece di {b}"


def frase_valori(mio, atteso, dove="Il risultato", percorso=()) -> str:
    """La prima differenza vera, scendendo nei dizionari."""
    if mio is None:
        return "Non c'è un risultato da confrontare."
    if atteso is None:
        return f"{dove} non è quello atteso."
    qui = ", ".join(percorso)
    qui = ("All'" if qui.startswith("indice") else "Alla ") + qui if qui else ""

    def di(frase):
        return f"{qui}: {frase[0].lower()}{frase[1:]}" if qui else frase

    if mio["t"] in PIGRI and atteso["t"] != mio["t"]:
        nome, funzione = CONTENITORI.get(atteso["t"], ("lista", "list"))
        return di(f"La funzione ritorna un oggetto {mio['t']}: trasformalo in {nome} con {funzione}(...).")
    if mio["t"] != atteso["t"]:
        if percorso:
            return di(f"Hai {_un(mio['t'])} invece di {_un(atteso['t'])}.")
        return f"{dove} è {'None' if mio['t'] == 'NoneType' else _un(mio['t'])} invece di {_un(atteso['t'])}."
    k, tipo = mio.get("k"), NOMI.get(mio["t"], ("", mio["t"]))[1]
    if k == "m":
        miei, suoi = {compatto(x): y for x, y in mio["c"]}, {compatto(x): y for x, y in atteso["c"]}
        chiavi = [compatto(x) for x, _ in sorted(atteso["c"], key=lambda c: ordine(c[0]))]
        if manca := [c for c in chiavi if c not in miei]:
            return di(f"Manca la chiave {manca[0][:60]}." if len(manca) == 1
                      else f"Mancano {len(manca)} chiavi, fra cui {manca[0][:60]}.")
        if piu := [c for c in miei if c not in suoi]:
            return di(f"C'è una chiave di troppo: {piu[0][:60]}.")
        for c in chiavi:
            if canonico(miei[c]) != canonico(suoi[c]):
                return frase_valori(miei[c], suoi[c], dove, (*percorso, f"chiave {c[:60]}"))
    elif k in ("s", "i"):
        if mio["n"] != atteso["n"]:
            elementi = "elemento" if mio["n"] == 1 else "elementi"
            return di(f"{ARTICOLO.get(tipo, 'La struttura ')}{tipo} ha {mio['n']} {elementi} invece di {atteso['n']}.")
        if k == "i":
            return di("L'insieme ha elementi diversi da quelli attesi.")
        for i, (x, y) in enumerate(zip(mio["c"], atteso["c"])):
            if canonico(x) != canonico(y):
                if x.get("k") == "m" == y.get("k"):
                    return frase_valori(x, y, dove, (*percorso, f"indice {i}"))
                if percorso:
                    return f"{qui}, indice {i}: {_coppia(x, y)}."
                return f"Il primo elemento diverso è quello di indice {i}: {_coppia(x, y)}."
    elif k == "a":
        miei, suoi = nodi_diversi(mio["albero"], atteso["albero"])
        n = max(len(miei), len(suoi))
        if n:
            return di(f"L'albero è diverso in {n} nod{'o' if n == 1 else 'i'}.")
    elif mio["r"] != atteso["r"]:
        if percorso:
            return f"{qui}: {_coppia(mio, atteso)}."
        return f"{dove} è {_corto(mio)} invece di {_corto(atteso)}."
    return di(f"{dove} non è quello atteso.")


def frase_testo(nome, mio, atteso, righe) -> str:
    if mio is None:
        return f"Il file {nome} non è stato creato."
    if "".join(mio.split()) == "".join(atteso.split()):
        return f"Il file {nome} è diverso solo negli spazi o negli a capo."
    for i, r in enumerate(righe, 1):
        if r["stato"] != "uguale":
            return f"Il file {nome} è diverso a partire dalla riga {i}."
    return f"Il file {nome} è diverso negli a capo."


# ---------------------------------------------------------------- composizione

def _stato(s: dict, scaduto, punti) -> str:
    if scaduto:
        return "timeout"
    if punti:
        return "ok"
    errore = s.get("errore")
    if punti is None or (errore and errore["tipo"] == "SystemExit"):
        return "errore" if errore and errore["tipo"] != "SystemExit" else "non_eseguito"
    chiamate = s.get("chiamate", [])
    if errore and errore["riga"] is not None:
        return "errore"
    if chiamate and all(c["controllo"] for c in chiamate) and chiamate[-1]["finita"]:
        return "non_ricorsivo"
    return "fallito"


def _chiamate(s: dict, e: dict) -> list[dict]:
    mie = [c for c in s.get("chiamate", []) if not c["controllo"]] or s.get("chiamate", [])
    sue = [c for c in e.get("chiamate", []) if not c["controllo"]]
    res = []
    for i, c in enumerate(mie or sue):
        atteso = sue[i] if i < len(sue) else None
        mia = c if mie else None
        modificati = []
        for j, a in enumerate(c["argomenti"]):
            prima = canonico(a["valore"])
            x = mia["dopo"][j] if mia and mia["dopo"] else None
            y = atteso["dopo"][j] if atteso and atteso["dopo"] and j < len(atteso["dopo"]) else None
            if any(v is not None and canonico(v) != prima for v in (x, y)):
                modificati.append({"nome": a["nome"], "mio": x, "atteso": y})
        res.append({"funzione": c["funzione"], "argomenti": c["argomenti"],
                    "risultato": mia and mia["risultato"], "atteso": atteso and atteso["risultato"],
                    "modificati": modificati})
    return res


def _titolo(mio, atteso, chiamate) -> str:
    for c in chiamate:
        if c["risultato"] is not None and mio == c["risultato"] or c["atteso"] is not None and atteso == c["atteso"]:
            return f"Risultato di {c['funzione']}"
        for m in c["modificati"]:
            if mio == m["mio"] and atteso == m["atteso"]:
                return f"Argomento {m['nome']} dopo la chiamata"
    return "Valore controllato"


def _solo_vero(atteso, chiamate) -> bool:
    """Il grader ha controllato una condizione sua (check(x == y, True)): da sola non dice niente."""
    return bool(atteso) and atteso["t"] == "bool" and all(c["atteso"] and c["atteso"]["t"] != "bool" for c in chiamate)


def _valore_mio(atteso, chiamate):
    for c in chiamate:
        for mio, suo in [(c["risultato"], c["atteso"]), *((m["mio"], m["atteso"]) for m in c["modificati"])]:
            if suo is not None and suo == atteso:
                return mio
    return None


# ---------------------------------------------------------------- argomenti e codice

SOGGETTI = {"list": ("La lista", "a", "una lista nuova"), "dict": ("Il dizionario", "o", "un dizionario nuovo"),
            "set": ("L'insieme", "o", "un insieme nuovo")}


def _definizione(codice: str, nome: str):
    try:
        albero = ast.parse(codice.removeprefix("\ufeff"))
    except (SyntaxError, ValueError, RecursionError):
        return None, {}
    funzioni = {n.name: n for n in albero.body if isinstance(n, ast.FunctionDef)}
    return funzioni.get(nome), funzioni


def _riassegna(codice: str, funzione: str, nome: str) -> bool:
    f = _definizione(codice, funzione)[0]
    return bool(f) and any(isinstance(n, ast.Name) and n.id == nome and isinstance(n.ctx, ast.Store)
                           for x in ast.walk(f) if isinstance(x, (ast.Assign, ast.AnnAssign)) for n in ast.walk(x))


def _frase_argomento(codice, c, nome, mio, atteso) -> str:
    prima = next((a["valore"] for a in c["argomenti"] if a["nome"] == nome), None)
    if prima and mio and atteso and canonico(mio) == canonico(prima) != canonico(atteso):
        soggetto, fine, nuovo = SOGGETTI.get(prima["t"], ("L'argomento", "o", "un oggetto nuovo"))
        if prima.get("k") == "a":
            soggetto, nuovo = "L'albero", "un albero nuovo"
        frase = f"{soggetto} {nome} non è stat{fine} modificat{fine}"
        if _riassegna(codice, c["funzione"], nome):
            return f"{frase}: assegnare {nome} = ... crea {nuovo} e non cambia quell{fine} ricevut{fine}."
        return f"{frase}."
    return _dopo_la_chiamata(mio, atteso, nome)


def _dopo_la_chiamata(mio, atteso, nome) -> str:
    """Una frase sola sull'argomento modificato, con il suo nome."""
    soggetto = SOGGETTI.get((atteso or {}).get("t"), ("L'argomento",))[0]
    if (atteso or {}).get("k") == "a":
        soggetto = "L'albero"
    frase = frase_valori(mio, atteso, f"{soggetto} {nome}")
    if not mio or not atteso:
        return f"Dopo la chiamata, l'argomento {nome} non è quello atteso."
    # "La lista ha 3 elementi..." -> "La lista x ha 3 elementi..."
    if not frase.startswith(f"{soggetto} {nome}"):
        generico = re.match(r"(La lista|La tupla|L'insieme|Il dizionario|L'albero|La struttura) (?=ha |è )", frase)
        if generico:
            frase = f"{generico[1]} {nome} {frase[generico.end():]}"
        else:
            nel = {"La lista": "nella lista", "Il dizionario": "nel dizionario"}.get(
                soggetto, "nell'" + soggetto.split("'")[-1])
            virgola = "," if frase.startswith("All") else ""
            frase = f"{nel} {nome}{virgola} {frase[0].lower()}{frase[1:]}"
    return f"Dopo la chiamata, {frase[0].lower()}{frase[1:]}"


def _argomento_di(titolo, chiamate):
    for c in chiamate:
        for m in c["modificati"]:
            if titolo == f"Argomento {m['nome']} dopo la chiamata":
                return c, m
    return None


def _controllo_valore(p: _Parti, codice, chiamate, mio, atteso, uguale, titolo):
    frase = None
    if not uguale and (trovato := _argomento_di(titolo, chiamate)):
        frase = _frase_argomento(codice, trovato[0], trovato[1]["nome"], mio, atteso)
    p.valore(titolo, mio, atteso, uguale, frase)


def _stampa_albero(p: _Parti, mio, atteso, di, chiamate, uguale):
    """Il grader ha confrontato due stampe: si mostrano i due alberi."""
    if mio is None and chiamate:  # il grader si è fermato prima: l'albero com'è rimasto
        c = chiamate[0]
        if di is None:
            mio = c["risultato"]
        else:
            mio = next((m["mio"] for m in c["modificati"] if m["nome"] == di), None) \
                or next((a["valore"] for a in c["argomenti"] if a["nome"] == di), None)
        uguale = bool(mio) and canonico(mio) == canonico(atteso)
    titolo = f"Risultato di {chiamate[0]['funzione']}" if di is None and chiamate else f"Albero {di} dopo la chiamata"
    frase = None
    if not uguale and mio and mio.get("k") == "a":
        n = max(map(len, nodi_diversi(mio["albero"], atteso["albero"])))
        dove = "L'albero ritornato" if di is None else f"Dopo la chiamata, l'albero {di}"
        frase = f"{dove} è diverso in {n} nod{'o' if n == 1 else 'i'}." if n else None
    p.valore(titolo, mio, atteso, uguale, frase)


def _parti(p: _Parti, stato, s, e, chiamate, codice):
    ok = stato == "ok"
    miei, suoi = s.get("controlli", []), e.get("controlli", [])
    for i, c in enumerate(miei):
        uguale = ok or c["ok"]
        if c["tipo"] != "valore":
            p.file({**c, "da_grader": True}, c["mio"], c["atteso"], uguale, p.sim)
        elif i < len(suoi) and "albero" in suoi[i]:
            _stampa_albero(p, c.get("albero"), suoi[i]["albero"], suoi[i]["di"], chiamate, uguale)
        elif not (uguale and _solo_vero(c["atteso"], chiamate)):
            _controllo_valore(p, codice, chiamate, c["mio"], c["atteso"], uguale,
                              _titolo(c["mio"], c["atteso"], chiamate))
    for i, c in enumerate(suoi):
        if i < len(miei) or ok:
            continue
        if c["tipo"] == "valore":
            if "albero" in c:
                _stampa_albero(p, None, c["albero"], c["di"], chiamate, False)
                continue
            if _solo_vero(c["atteso"], chiamate):
                continue
            mio = _valore_mio(c["atteso"], chiamate)  # il grader si è fermato prima di guardarlo
            if mio is None and any(x["risultato"] for x in chiamate):
                continue  # non si sa cosa avrebbe confrontato: meglio niente che "nessun risultato"
            _controllo_valore(p, codice, chiamate, mio, c["atteso"], canonico(mio) == canonico(c["atteso"]),
                              _titolo(None, c["atteso"], chiamate))
            continue
        r = s.get("rimasti", {}).get(str(i))
        uguale = False
        if r and c["tipo"] == "testo" and r["mio"] is not None:
            uguale = [x.strip() for x in r["mio"].splitlines()] == [x.strip() for x in c["atteso"].splitlines()]
        elif r and c["tipo"] == "json" and r["mio"] is not None:
            uguale = canonico(r["mio"]) == canonico(c["atteso"])
        elif r and c["tipo"] == "immagine":
            uguale = r.get("diversi") == 0
        p.file({**(r or c), "da_grader": True}, r and r["mio"], c["atteso"], uguale, p.sim)

    # Grader che confrontano da sé (raise e assert), o controlli tutti passati in un test fallito.
    controllati = {os.path.normpath(c["a"]) for c in [*miei, *suoi] if isinstance(c.get("a"), str)}
    if miei or suoi:
        if ok or any(not x["uguale"] for x in p.parti):
            return
        aggiungi = lambda uguale: not uguale
    else:
        aggiungi = lambda uguale: True
    for c in chiamate:
        # prima gli argomenti che la soluzione modifica: è lì che il grader guarda
        cambiati, altri = [], []
        for m in c["modificati"]:
            prima = next((a["valore"] for a in c["argomenti"] if a["nome"] == m["nome"]), None)
            if m["atteso"] is not None:
                (cambiati if canonico(m["atteso"]) != canonico(prima) else altri).append(m)

        def argomento(m):
            uguale = ok or canonico(m["mio"]) == canonico(m["atteso"])
            if aggiungi(uguale):
                _controllo_valore(p, codice, chiamate, m["mio"], m["atteso"], uguale,
                                  f"Argomento {m['nome']} dopo la chiamata")

        for m in cambiati:
            argomento(m)
        atteso, mio = c["atteso"], c["risultato"]
        # se la soluzione lavora sull'argomento e ritorna None, il ritorno il grader lo ignora
        ignorato = cambiati and atteso and atteso["t"] == "NoneType" and any(not x["uguale"] for x in p.parti)
        if atteso is not None and not ignorato and (atteso["t"] != "NoneType" or mio and mio["t"] != "NoneType"):
            uguale = ok or canonico(mio) == canonico(atteso)
            if aggiungi(uguale):
                p.valore(f"Risultato di {c['funzione']}", mio, atteso, uguale)
        if not any(not x["uguale"] for x in p.parti):  # modificare ciò che la soluzione lascia stare
            for m in altri:
                argomento(m)
    creati = {f["nome"]: f for f in s.get("file", [])}
    for f in e.get("file", []):
        if os.path.normpath(f["nome"]) in controllati:
            continue
        mio = creati.get(f["nome"], {}).get("mio")
        if f["tipo"] == "immagine":
            a, b = (x if isinstance(x, dict) else {} for x in (mio, f["mio"]))
            uguale = ok or _stessi_byte(p.sim, a.get("file"), p.sim_attesi, b.get("file"))
        else:
            uguale = ok or mio == f["mio"]
        if aggiungi(uguale):
            p.file(f, mio, f["mio"], uguale, p.sim)


def _stessi_byte(a: Path, x, b: Path, y) -> bool:
    try:
        return not (a / x).is_symlink() and (a / x).read_bytes() == (b / y).read_bytes()
    except (OSError, TypeError):
        return False


def _vuota(f) -> bool:
    return all(isinstance(n, ast.Pass)
               or isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
               or isinstance(n, ast.Return) and (n.value is None or isinstance(n.value, ast.Constant)
                                                 and n.value.value is None) for n in f.body)


def _ritorna_qualcosa(f) -> bool:
    coda = list(f.body)
    while coda:
        n = coda.pop()
        if isinstance(n, ast.Return) and n.value is not None \
                and not (isinstance(n.value, ast.Constant) and n.value.value is None):
            return True
        if not isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Lambda)):
            coda += ast.iter_child_nodes(n)
    return False


def _stampato_contiene(stampato: str, atteso: dict) -> bool:
    forme = {compatto(atteso)}
    if atteso["t"] == "str":
        try:
            forme.add(ast.literal_eval(atteso["r"]))
        except (ValueError, SyntaxError):
            pass
    righe = [r.strip() for r in stampato.splitlines()]
    return any(f and (r == f or r.endswith((" " + f, ":" + f, "=" + f))) for f in forme for r in righe)


def _ricorsione(codice, chiamate, rientro) -> str:
    """Perché il grader dice che manca la ricorsione."""
    nome = chiamate[0]["funzione"]
    f, funzioni = _definizione(codice, nome)
    if f is None:
        return "Il grader non vede nessuna chiamata ricorsiva."
    usati = lambda g: {n.id for n in ast.walk(g) if isinstance(n, ast.Name)}
    raggiunte, coda = set(), [nome]
    while coda:
        g = coda.pop()
        if g in funzioni and g not in raggiunte:
            raggiunte.add(g)
            coda += usati(funzioni[g])

    def torna(g):  # g richiama se stessa, anche passando da altre
        visti, coda = set(), [x for x in usati(funzioni[g]) if x in funzioni]
        while coda:
            x = coda.pop()
            if x == g:
                return True
            if x not in visti:
                visti.add(x)
                coda += [y for y in usati(funzioni[x]) if y in funzioni]
        return False

    ricorsive = [funzioni[g] for g in raggiunte if torna(g)]
    interne = any(isinstance(h, ast.FunctionDef) and h is not funzioni[g] and h.name in usati(h)
                  for g in raggiunte for h in ast.walk(funzioni[g]))
    if ricorsive:
        if rientro:
            generatore = any(isinstance(n, (ast.Yield, ast.YieldFrom)) for g in ricorsive for n in ast.walk(g))
            return "La ricorsione c'è, ma il grader non la riconosce: " + (
                "con yield ogni chiamata si chiude prima della successiva. Usa return." if generatore
                else "la funzione va richiamata direttamente per nome.")
        primo = next((a["valore"] for a in chiamate[0]["argomenti"] if a["valore"].get("k") == "a"), None)
        inizio = "La ricorsione c'è, ma su questo input non avviene nessuna chiamata ricorsiva. Il grader ne vuole almeno una"
        if primo and primo["albero"]["binario"]:
            return (f"{inizio}, anche su un albero di un solo nodo: di solito si ottiene togliendo il controllo "
                    "prima della chiamata e gestendo None nel caso base.")
        return f"{inizio}, anche sul caso più semplice."
    if interne:
        return ("La funzione ricorsiva è definita dentro un'altra funzione: il grader non la vede. "
                "Va spostata fuori, al livello del file.")
    return "La funzione deve essere ricorsiva e la tua non richiama se stessa."


def _frase(stato, errore, parti: _Parti, chiamate, codice, stampato, rientro) -> str:
    if stato == "ok":
        return "Il test passa."
    if stato == "timeout":
        return f"Il codice non termina: il test è stato fermato dopo {runner.ATTESA_TEST_SINGOLO} secondi."
    if stato == "non_eseguito":
        riga = f" alla riga {errore['riga']}" if errore and errore.get("riga") else ""
        return f"Il test non è arrivato in fondo: il programma si chiude da solo (sys.exit o exit{riga})."
    if stato == "errore" and errore:
        riga = f" alla riga {errore['riga']}" if errore["riga"] else ""
        if errore["tipo"] == "RecursionError":
            return f"La ricorsione non si ferma mai (RecursionError{riga})."
        return f"Il codice solleva {errore['tipo']}{riga}."
    f = _definizione(codice, chiamate[0]["funzione"])[0] if chiamate else None
    if f and _vuota(f):
        return "La funzione non è ancora scritta: ritorna None."
    if stato == "non_ricorsivo" and chiamate:
        return _ricorsione(codice, chiamate, rientro)
    prima = next(((x, frase) for x, frase in zip(parti.parti, parti.frasi) if not x["uguale"] and frase), None)
    c = chiamate[0] if chiamate else None
    if f and c["risultato"] and c["risultato"]["t"] == "NoneType" and c["atteso"] and c["atteso"]["t"] != "NoneType" \
            and not (prima and prima[0]["titolo"].startswith(("Argomento", "Albero", "File", "Immagine"))):
        if stampato.strip():
            if _stampato_contiene(stampato, c["atteso"]):
                return "La funzione stampa il risultato ma non lo ritorna: serve return."
            if not _ritorna_qualcosa(f):
                return "La funzione ritorna None: manca un return?"
    if errore and errore["tipo"] == "NotImplemented" and chiamate:
        return "La funzione ritorna None."
    if prima:
        return prima[1]
    return (errore or {}).get("messaggio", "").strip().split("\n")[0][:300] or "Il grader non accetta il risultato."


def componi(test, s, e, scaduto, punti, url, dest, sim, sim_attesi, errore=None, coda="", codice="") -> dict:
    stato = "errore" if errore else _stato(s, scaduto, punti)
    errore = errore or (None if stato in ("ok", "timeout", "non_ricorsivo") else s.get("errore"))
    chiamate = _chiamate(s, e)
    parti = _Parti(url, dest, sim, sim_attesi, coda)
    _parti(parti, stato, s, e, chiamate, codice)
    rientro = any(c.get("rientro") for c in s.get("chiamate", []))
    frase = _frase(stato, errore, parti, chiamate, codice, str(s.get("stampato", ""))[:20_000], rientro)
    return {
        "test": test, "esercizio": runner.esercizio_di(test), "stato": stato, "errore": errore, "frase": frase,
        "chiamate": [{
            "funzione": c["funzione"],
            "argomenti": [{"nome": a["nome"], "valore": mostra(a["valore"])} for a in c["argomenti"]],
            "risultato": mostra(c["risultato"]), "atteso": mostra(c["atteso"]),
            "modificati": [{"nome": m["nome"], "mio": mostra(m["mio"]), "atteso": mostra(m["atteso"])}
                           for m in c["modificati"]],
        } for c in chiamate],
        "parti": parti.parti, "stampato": str(s.get("stampato", ""))[:20_000],
    }


def errore_di_sintassi(codice) -> dict | None:
    try:
        compile(codice.removeprefix("\ufeff"), "program.py", "exec", dont_inherit=True)
    except SyntaxError as x:
        return {"tipo": type(x).__name__, "messaggio": str(x.msg), "riga": x.lineno}
    except ValueError as x:
        return {"tipo": "ValueError", "messaggio": str(x), "riga": None}


def non_eseguito(c: dict, errore: dict | None) -> dict:
    riga = (errore or {}).get("riga")
    dove = f" alla riga {riga}" if riga else ""
    return {**c, "stato": "non_eseguito", "parti": [],
            "errore": {"tipo": "SystemExit", "messaggio": "", "riga": riga},
            "frase": f"Il test non è stato eseguito: il programma si è chiuso prima (sys.exit o exit{dove})."}


def calcola(prova, codice: str, test: str, dest: Path, url: str, coda: str = "") -> dict:
    """Confronto del test; le immagini finiscono in `dest`, che deve esistere."""
    sintassi = errore_di_sintassi(codice)
    with ThreadPoolExecutor(1) as pool:
        futuro = pool.submit(attesi, prova, test)
        if sintassi:
            e, sim_attesi = futuro.result()
            return componi(test, {}, e, False, None, url, dest, dest / "nessuna", sim_attesi, sintassi, coda, codice)
        e, sim_attesi = futuro.result()
    richiesta = {"modo": "confronto", "test": test,
                 "attesi": [{k: c.get(k) for k in ("tipo", "a", "b")} for c in e.get("controlli", [])]}
    with runner.strumento(prova, codice, richiesta, runner.ATTESA_TEST_SINGOLO) as (cartella, scaduto, punti):
        sim = cartella / ".sim"
        s = leggi_dati(sim / "dati.json")
        try:
            return componi(test, s, e, scaduto, punti, url, dest, sim, sim_attesi, coda=coda, codice=codice)
        except (KeyError, TypeError, ValueError, IndexError, AttributeError, RecursionError):
            # i dati scritti dalla sandbox non hanno la forma attesa
            return componi(test, {}, e, scaduto, punti, url, dest, sim, sim_attesi, coda=coda, codice=codice)
