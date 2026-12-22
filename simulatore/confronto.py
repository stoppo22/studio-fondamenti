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
    cartella = percorsi.DATI / "attesi" / prova["id"] / test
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
        dentro = [compatto(x) for x in n["c"]]
        if k == "i":
            dentro.sort()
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
        voci.sort(key=lambda v: compatto(v[1]))
    for chiave, x in voci:
        res += ["  " + r for r in righe_di(x, chiave, larghezza - 2)]
        res[-1] += ","
    return [*res, a]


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
        return [r for x in sorted(n["c"], key=compatto) for r in righe_di(x)]
    if k == "m":
        return [r for x, y in n["c"] for r in righe_di(y, f"{compatto(x)}: ")]
    return righe_di(n)


def righe_valori(mio, atteso) -> list[dict]:
    if mio is None:
        return [_riga(None, r, "manca") for r in _elementi(atteso)] if atteso else []
    if atteso is None:
        return [_riga(r, None, "in_piu") for r in _elementi(mio)]
    if mio.get("k") != atteso.get("k") and ("m" in (mio.get("k"), atteso.get("k")) or not mio.get("k") or not atteso.get("k")):
        return allinea(righe_di(mio), righe_di(atteso))
    if mio.get("k") == "m":
        miei = {compatto(x): y for x, y in mio["c"]}
        suoi = {compatto(x): y for x, y in atteso["c"]}
        res = []
        for c in [*suoi, *(c for c in miei if c not in suoi)]:
            a = righe_di(miei[c], f"{c}: ") if c in miei else []
            b = righe_di(suoi[c], f"{c}: ") if c in suoi else []
            res += allinea(a, b)
        return res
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
    def __init__(self, url, dest: Path, sim: Path, sim_attesi: Path):
        self.url, self.dest, self.sim, self.sim_attesi = url, dest, sim, sim_attesi
        self.parti, self.frasi = [], []

    def valore(self, titolo, mio, atteso, uguale):
        self.parti.append(parte_valore(titolo, mio, atteso, uguale))
        self.frasi.append(None if uguale else frase_valori(mio, atteso))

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
                figure[chi] = {"url": f"{self.url}/{chi}-{n}.png", "larghezza": int(voce["w"]),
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


def frase_valori(mio, atteso, dove="Il risultato", prof=0) -> str:
    if mio is None:
        return "Non c'è un risultato da confrontare."
    if atteso is None:
        return f"{dove} non è quello atteso."
    if mio["t"] != atteso["t"]:
        if mio["t"] == "NoneType":
            return f"{dove} è None invece di {_un(atteso['t'])}."
        return f"{dove} è {_un(mio['t'])} invece di {_un(atteso['t'])}."
    k, tipo = mio.get("k"), NOMI.get(mio["t"], ("", mio["t"]))[1]
    if k == "m":
        miei, suoi = {compatto(x): y for x, y in mio["c"]}, {compatto(x): y for x, y in atteso["c"]}
        if manca := [c for c in suoi if c not in miei]:
            return f"Manca la chiave {manca[0][:60]}." if len(manca) == 1 else f"Mancano {len(manca)} chiavi, fra cui {manca[0][:60]}."
        if piu := [c for c in miei if c not in suoi]:
            return f"C'è una chiave di troppo: {piu[0][:60]}."
        for c in suoi:
            if canonico(miei[c]) != canonico(suoi[c]):
                return f"Alla chiave {c[:60]} c'è un valore diverso da quello atteso."
    elif k in ("s", "i"):
        if mio["n"] != atteso["n"]:
            elementi = "elemento" if mio["n"] == 1 else "elementi"
            return f"{ARTICOLO.get(tipo, 'La struttura ')}{tipo} ha {mio['n']} {elementi} invece di {atteso['n']}."
        if k == "i":
            return "L'insieme ha elementi diversi da quelli attesi."
        for i, (x, y) in enumerate(zip(mio["c"], atteso["c"])):
            if canonico(x) != canonico(y):
                if x["t"] != y["t"] and prof < 3:
                    return f"L'elemento in posizione {i} è {_un(x['t'])} invece di {_un(y['t'])}."
                return f"La {tipo} è diversa dall'elemento in posizione {i}." if mio["t"] in ("list", "tuple") \
                    else f"Cambia l'elemento in posizione {i}."
    elif k == "a":
        miei, suoi = nodi_diversi(mio["albero"], atteso["albero"])
        n = max(len(miei), len(suoi))
        if n:
            return f"L'albero è diverso in {n} nod{'o' if n == 1 else 'i'}."
    elif mio["r"] != atteso["r"]:
        return f"{dove} è {_corto(mio)} invece di {_corto(atteso)}."
    return f"{dove} non è quello atteso."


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


def _parti(p: _Parti, stato, s, e, chiamate):
    ok = stato == "ok"
    miei, suoi = s.get("controlli", []), e.get("controlli", [])
    for c in miei:
        uguale = ok or c["ok"]
        if c["tipo"] == "valore":
            if not (uguale and _solo_vero(c["atteso"], chiamate)):
                p.valore(_titolo(c["mio"], c["atteso"], chiamate), c["mio"], c["atteso"], uguale)
        else:
            p.file({**c, "da_grader": True}, c["mio"], c["atteso"], uguale, p.sim)
    for i, c in enumerate(suoi):
        if i < len(miei) or ok:
            continue
        if c["tipo"] == "valore":
            if _solo_vero(c["atteso"], chiamate):
                continue
            mio = _valore_mio(c["atteso"], chiamate)  # il grader si è fermato prima di guardarlo
            p.valore(_titolo(None, c["atteso"], chiamate), mio, c["atteso"], canonico(mio) == canonico(c["atteso"]))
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
        if c["atteso"] is not None and (c["atteso"]["t"] != "NoneType" or c["risultato"] and c["risultato"]["t"] != "NoneType"):
            uguale = ok or canonico(c["risultato"]) == canonico(c["atteso"])
            if aggiungi(uguale):
                p.valore(f"Risultato di {c['funzione']}", c["risultato"], c["atteso"], uguale)
        for m in c["modificati"]:
            uguale = ok or canonico(m["mio"]) == canonico(m["atteso"])
            if m["atteso"] is not None and aggiungi(uguale):
                p.valore(f"Argomento {m['nome']} dopo la chiamata", m["mio"], m["atteso"], uguale)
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


def _frase(stato, errore, parti: _Parti, chiamate) -> str:
    if stato == "ok":
        return "Il test passa."
    if stato == "timeout":
        return f"Il codice non termina: il test è stato fermato dopo {runner.ATTESA_TEST_SINGOLO} secondi."
    if stato == "non_ricorsivo":
        return "La funzione deve essere ricorsiva e la tua non richiama se stessa."
    if stato == "non_eseguito":
        return "Il test non è arrivato in fondo: il programma si chiude da solo (sys.exit o exit)."
    if stato == "errore" and errore:
        riga = f" alla riga {errore['riga']}" if errore["riga"] else ""
        if errore["tipo"] == "RecursionError":
            return f"La ricorsione non si ferma mai (RecursionError{riga})."
        return f"Il codice solleva {errore['tipo']}{riga}."
    if errore and errore["tipo"] == "NotImplemented" and chiamate:
        return "La funzione ritorna None."
    for parte, frase in zip(parti.parti, parti.frasi):
        if not parte["uguale"] and frase:
            return frase
    return (errore or {}).get("messaggio", "").strip().split("\n")[0][:300] or "Il grader non accetta il risultato."


def componi(test, s, e, scaduto, punti, url, dest, sim, sim_attesi, errore=None) -> dict:
    stato = "errore" if errore else _stato(s, scaduto, punti)
    errore = errore or (None if stato in ("ok", "timeout", "non_ricorsivo") else s.get("errore"))
    chiamate = _chiamate(s, e)
    parti = _Parti(url, dest, sim, sim_attesi)
    _parti(parti, stato, s, e, chiamate)
    frase = _frase(stato, errore, parti, chiamate)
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


def calcola(prova, codice: str, test: str, dest: Path, url: str) -> dict:
    """Confronto del test; le immagini finiscono in `dest`, che deve esistere."""
    sintassi = errore_di_sintassi(codice)
    with ThreadPoolExecutor(1) as pool:
        futuro = pool.submit(attesi, prova, test)
        if sintassi:
            e, sim_attesi = futuro.result()
            return componi(test, {}, e, False, None, url, dest, dest / "nessuna", sim_attesi, sintassi)
        e, sim_attesi = futuro.result()
    richiesta = {"modo": "confronto", "test": test,
                 "attesi": [{k: c.get(k) for k in ("tipo", "a", "b")} for c in e.get("controlli", [])]}
    with runner.strumento(prova, codice, richiesta, runner.ATTESA_TEST_SINGOLO) as (cartella, scaduto, punti):
        sim = cartella / ".sim"
        s = leggi_dati(sim / "dati.json")
        try:
            return componi(test, s, e, scaduto, punti, url, dest, sim, sim_attesi)
        except (KeyError, TypeError, ValueError, IndexError, AttributeError, RecursionError):
            # i dati scritti dalla sandbox non hanno la forma attesa
            return componi(test, {}, e, scaduto, punti, url, dest, sim, sim_attesi)
