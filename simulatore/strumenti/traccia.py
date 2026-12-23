"""Gira dentro la sandbox, copiato nella cartella della prova: esegue un test registrando chiamate,
controlli e file (confronto) oppure ogni riga di program.py (passi). Non cambia l'esito del test."""

import ast
import contextlib
import functools
import io
import json
import os
import re
import signal
import sys
import time
import types

QUI = os.getcwd()
SIM = os.path.join(QUI, ".sim")
ALBERI = {"tree": "value", "nary_tree": "value", "albero": "id"}
MAX_CHIAMATE, MAX_PASSI, MAX_SECONDI, MAX_STAMPATO = 20, 5000, 8.0, 20_000
MAX_NODI = 500
PIGRI = ("map", "filter", "zip", "generator", "reversed", "enumerate")
oggetti = []  # (nome | None, albero) passati alle chiamate o ritornati: per riconoscerne la stampa

richiesta = {}
stato = {"chiamate": [], "controlli": [], "rimasti": {}, "file": [], "errore": None}
stampato = []
lunghezza = [0]


def sveglia(secondi, azione=None):
    if hasattr(signal, "SIGALRM"):  # su Windows non c'è: lì il tempo lo controlla solo Traccia.passo
        if azione:
            signal.signal(signal.SIGALRM, azione)
        signal.setitimer(signal.ITIMER_REAL, secondi)


def scrivi(nome, dati):
    tmp = os.path.join(SIM, nome + ".tmp")
    with io.open(tmp, "w", encoding="utf-8", errors="replace") as f:
        json.dump(dati, f)
    os.replace(tmp, os.path.join(SIM, nome))


def salva_stato():
    with contextlib.suppress(Exception):
        scrivi("dati.json", {**stato, "stampato": "".join(stampato)})


# ---------------------------------------------------------------- valori e alberi

def sicuro(f, v):
    try:
        return f(v)
    except BaseException as e:
        return f"<repr fallito: {type(e).__name__}>"


def modulo_albero(v):
    for c in type(v).__mro__:
        if c.__module__ in ALBERI and c.__module__ != "builtins" and isinstance(getattr(v, "__dict__", None), dict):
            return c.__module__


def senza_indirizzo(r):
    """L'indirizzo cambia a ogni esecuzione: non è una differenza."""
    return re.sub(r" at 0x[0-9a-fA-F]+", "", r)


def _scrivi_breve(v, pezzi, resto, prof):
    """repr che si ferma al budget di caratteri: con strutture grandi costa quanto ciò che mostra."""
    if resto[0] <= 0:
        return

    def metti(t):
        pezzi.append(t)
        resto[0] -= len(t)

    if isinstance(v, (str, bytes)):
        metti(repr(v[:resto[0]]) + ("..." if len(v) > resto[0] else ""))
    elif m := modulo_albero(v):
        metti("nodo ")
        _scrivi_breve(v.__dict__.get(ALBERI[m]), pezzi, resto, prof + 1) if prof < 3 else metti("...")
    elif type(v) in (list, tuple, dict, set, frozenset) and (v or type(v) in (list, tuple, dict)):
        da, a = {list: ("[", "]"), tuple: ("(", ")"), dict: ("{", "}"), set: ("{", "}"),
                 frozenset: ("frozenset({", "})")}[type(v)]
        metti(da)
        for i, x in enumerate(v.items() if type(v) is dict else v):
            if i:
                metti(", ")
            if resto[0] <= 0 or prof >= 4:
                metti("...")
                break
            if type(v) is dict:
                _scrivi_breve(x[0], pezzi, resto, prof + 1)
                metti(": ")
                x = x[1]
            _scrivi_breve(x, pezzi, resto, prof + 1)
        metti(",)" if type(v) is tuple and len(v) == 1 else a)
    else:
        metti(senza_indirizzo(sicuro(repr, v))[:resto[0]])


def breve(v):
    pezzi = []
    try:
        _scrivi_breve(v, pezzi, [300], 0)
    except BaseException as e:
        return f"<repr fallito: {type(e).__name__}>"
    return "".join(pezzi)[:300]


def albero(radice, numero, limite=MAX_NODI):
    """Forma Albero dell'interfaccia. Cicli e nodi condivisi si tagliano: ciò che esce è sempre un albero."""
    mod = modulo_albero(radice)
    nodi, presi, pila, troncato = [], {id(radice)}, [radice], False
    while pila:
        if len(nodi) >= limite:
            troncato = True
            break
        n = pila.pop()
        d = n.__dict__
        if mod == "tree":
            figli = [d.get("left"), d.get("right")]
        else:
            f = d.get("sons" if mod == "nary_tree" else "f")
            figli = list(f[:limite]) if isinstance(f, list) else []
        buoni = []
        for x in figli:
            if x is not None and modulo_albero(x) == mod and id(x) not in presi:
                presi.add(id(x))
                buoni.append(x)
            else:
                troncato = troncato or x is not None
                buoni.append(None)
        nodi.append({"id": numero(n), "valore": breve(d.get(ALBERI[mod]))[:60],
                     "figli": [None if x is None else numero(x) for x in buoni]})
        pila.extend(x for x in reversed(buoni) if x is not None)
    messi = {n["id"] for n in nodi}
    for n in nodi:
        n["figli"] = [f if f in messi else None for f in n["figli"]]
    return {"radice": nodi[0]["id"] if nodi else None, "nodi": nodi, "binario": mod == "tree", "troncato": troncato}


def numeratore():
    ids, vivi = {}, []  # vivi: un id() non si riusa finché l'oggetto esiste

    def numero(o):
        if id(o) not in ids:
            vivi.append(o)
            ids[id(o)] = len(ids)
        return ids[id(o)]
    return numero


def valore(v, prof=0, aperti=None, resto=None):
    """Struttura leggibile fuori dalla sandbox, con limiti di profondità e dimensione."""
    aperti = set() if aperti is None else aperti
    resto = [20_000] if resto is None else resto
    resto[0] -= 1
    t = type(v).__name__[:60]
    if resto[0] < 0 or prof > 40:
        return {"t": t, "r": "...", "tronco": True}
    if isinstance(v, str):
        r = sicuro(str.__repr__, v[:4000])
        return {"t": t, "r": r, "tronco": len(v) > 4000}
    if modulo_albero(v):
        a = albero(v, numeratore())
        return {"t": t, "k": "a", "albero": a, "tronco": a["troncato"]}
    for basi, k in (((list, tuple), "s"), (dict, "m"), ((set, frozenset), "i")):
        if not isinstance(v, basi):
            continue
        if id(v) in aperti:
            return {"t": t, "r": "<struttura che contiene se stessa>"}
        aperti.add(id(v))
        try:
            figli, n = [], 0
            for x in (dict.items(v) if k == "m" else v):
                n += 1
                if n > 5000 or resto[0] < 0:
                    break
                figli.append([valore(x[0], prof + 1, aperti, resto), valore(x[1], prof + 1, aperti, resto)]
                             if k == "m" else valore(x, prof + 1, aperti, resto))
            return {"t": t, "k": k, "c": figli, "n": len(v), "tronco": len(figli) < len(v)}
        except BaseException as e:
            return {"t": t, "r": f"<non leggibile: {type(e).__name__}>"}
        finally:
            aperti.discard(id(v))
    if t in PIGRI:
        return {"t": t, "r": f"<oggetto {t}>"}
    r = senza_indirizzo(sicuro(repr, v))
    return {"t": t, "r": r[:2000], "tronco": len(r) > 2000}


def errore_di(e):
    riga, tb = None, e.__traceback__
    while tb:
        if os.path.basename(tb.tb_frame.f_code.co_filename) == "program.py":
            riga = tb.tb_lineno
        tb = tb.tb_next
    if isinstance(e, SyntaxError) and e.filename and e.filename.endswith("program.py"):
        riga = e.lineno
    return {"tipo": type(e).__name__[:80], "messaggio": str(sicuro(str, e))[:4000], "riga": riga}


# ---------------------------------------------------------------- stampe dello studente

class Raccolta(io.RawIOBase):
    def writable(self):
        return True

    def fileno(self):
        return 1

    def write(self, b):
        n = len(b)
        if lunghezza[0] < MAX_STAMPATO:
            testo = bytes(b[:4 * MAX_STAMPATO]).decode("utf-8", "replace")[:MAX_STAMPATO - lunghezza[0]]
            stampato.append(testo)
            lunghezza[0] += len(testo)
        return n


raccolta = io.TextIOWrapper(Raccolta(), encoding="utf-8", errors="replace", newline="", write_through=True)


@contextlib.contextmanager
def cattura():
    prima = sys.stdout
    sys.stdout = raccolta
    try:
        yield
    finally:
        sys.stdout = prima


# ---------------------------------------------------------------- file

def regolare(p):
    return isinstance(p, str) and os.path.isfile(p)


def copia_file(p):
    with open(p, "rb") as f:
        dati = f.read(5_000_000)
    copia_file.n += 1
    nome = f"f{copia_file.n}"
    with open(os.path.join(SIM, nome), "wb") as f:
        f.write(dati)
    return nome


copia_file.n = 0


def testo_di(p):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read(500_000)


def immagine(p):
    """(voce, pixel) oppure (None | voce illeggibile, None)."""
    if not regolare(p):
        return None, None
    try:
        px = load_immagine(p)
        h, w = len(px), len(px[0]) if px else 0
        return {"file": copia_file(p), "w": w, "h": h}, px
    except BaseException:
        return {"rotta": True}, None


load_immagine = None


def stessa_immagine(a, b):
    """Il grader l'ha accettata: basta l'intestazione, senza decodificare di nuovo i pixel."""
    voci = []
    for p in (a, b):
        with open(p, "rb") as f:
            testa = f.read(24)
        w, h = int.from_bytes(testa[16:20], "big"), int.from_bytes(testa[20:24], "big")
        voci.append({"file": copia_file(p), "w": w, "h": h})
    return {"mio": voci[0], "atteso": voci[1], "diversi": 0, "primo": None}


def confronta_file(tipo, a, b, accettato=False):
    voce = {"tipo": tipo, "a": a, "b": b, "nome": os.path.basename(str(a))[:200], "mio": None, "atteso": None}
    if tipo == "immagine" and accettato:
        return {**voce, **stessa_immagine(a, b)}
    if tipo == "immagine":
        voce["mio"], x = immagine(a)
        voce["atteso"], y = immagine(b)
        if x is not None and y is not None and voce["mio"]["w"] == voce["atteso"]["w"] and len(x) == len(y):
            diversi, primo = 0, None
            for j, (r, s) in enumerate(zip(x, y)):
                if r != s:
                    for i, (p, q) in enumerate(zip(r, s)):
                        if p != q:
                            diversi += 1
                            primo = primo or [i, j]
            voce["diversi"], voce["primo"] = diversi, primo
        return voce
    for chiave, p in (("mio", a), ("atteso", b)):
        if not regolare(p):
            continue
        if tipo == "json":
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    voce[chiave] = valore(json.load(f))
                continue
            except BaseException:
                voce["non_json"] = True
                voce[chiave] = valore(testo_di(p))
        else:
            voce[chiave] = testo_di(p)
    return voce


def elenco_file():
    res = {}
    for cartella, sotto, nomi in os.walk(QUI):
        sotto[:] = [s for s in sotto if s not in (".sim", "__pycache__")]
        for n in nomi:
            p = os.path.join(cartella, n)
            rel = os.path.relpath(p, QUI).replace(os.sep, "/")
            if rel in ("program.py", "grade.csv", "_sim_strumento.py", ".sim-righe") or n.endswith(".pyc"):
                continue
            with contextlib.suppress(OSError):
                if not os.path.islink(p):
                    s = os.stat(p)
                    res[rel] = (s.st_mtime_ns, s.st_size)
    return res


# ---------------------------------------------------------------- controlli di testlib

FILE_CHECK = {"check_img_file": "immagine", "check_text_file": "testo", "check_json_file": "json"}
dentro_check = [False]


def albero_stampato(v):
    """Il grader confronta la stampa di un albero: si annota l'albero da cui viene."""
    if isinstance(v, str):
        for nome, o in oggetti:
            if v in (sicuro(str, o), sicuro(repr, o)):
                return {"albero": valore(o), "di": nome}
    return {}


def avvolgi_check(nome, f):
    @functools.wraps(f)
    def w(*args, **kwargs):
        if dentro_check[0]:
            return f(*args, **kwargs)
        dentro_check[0] = True
        voce, esito = None, False
        due = [*args, *kwargs.values()][:2]
        try:
            if nome not in FILE_CHECK:  # i valori si fotografano prima del controllo
                with contextlib.suppress(BaseException):
                    voce = {"tipo": "valore", "mio": valore(due[0]), "atteso": valore(due[1])}
                    voce.update(albero_stampato(due[0]))
            r = f(*args, **kwargs)
            esito = True
            return r
        finally:
            if nome in FILE_CHECK:
                with contextlib.suppress(BaseException):
                    voce = confronta_file(FILE_CHECK[nome], *due, accettato=esito)
            if voce is not None and len(stato["controlli"]) < 40:
                stato["controlli"].append({**voce, "ok": esito})
                salva_stato()
            dentro_check[0] = False
    return w


# ---------------------------------------------------------------- passo passo

class Traccia:
    def __init__(self, limite=1000):
        self.limite, self.livelli = limite, []  # profondità vera di ogni frame di program.py
        self.passi, self.valori, self.frame, self.alberi = [], [], [], []
        self.indice, self.vivi, self.in_uscita = {}, {}, set()
        self.numero = numeratore()
        self.radice, self.ultimo_albero, self.peso = None, None, 0
        self.inizio = time.monotonic()
        self.fine = None
        self.controllo = False

    def dati(self, fine):
        for f in self.frame:
            f.pop("_", None)
        return {"passi": self.passi, "valori": self.valori, "frame": self.frame, "alberi": self.alberi,
                "stampato": "".join(stampato), "fine": fine}

    def stop(self, fine):
        sys.settrace(None)
        sveglia(0)
        with contextlib.suppress(Exception):
            scrivi("passi.json", self.dati(fine))
        os._exit(0)

    def _valore(self, v):
        nodo = None
        if modulo_albero(v):
            nodo = self.numero(v)
            if self.radice is None:
                self.radice = v
        voce = (type(v).__name__[:60], breve(v), nodo)
        i = self.indice.get(voce)
        if i is None:
            i = self.indice[voce] = len(self.valori)
            self.valori.append({"tipo": voce[0], "testo": voce[1], "nodo": nodo})
            self.peso += len(voce[1]) + 60
        return i

    def passo(self, f, evento, fid):
        var = {n: self._valore(v) for n, v in list(f.f_locals.items())[:20] if not n.startswith(".")}
        indice_albero = None
        if self.radice is not None:
            a = albero(self.radice, self.numero, 200)
            if a != self.ultimo_albero:
                self.ultimo_albero = a
                self.alberi.append(a)
                self.peso += 70 * len(a["nodi"])
            indice_albero = len(self.alberi) - 1
        self.passi.append({"riga": f.f_lineno, "evento": evento, "frame": fid, "var": var,
                           "albero": indice_albero, "stampato": lunghezza[0]})
        self.peso += 90 + 20 * len(var)
        if len(self.passi) >= MAX_PASSI or self.peso > 4_000_000:
            self.stop("passi")
        if time.monotonic() - self.inizio > MAX_SECONDI:
            self.stop("tempo")

    def globale(self, f, evento, arg):
        codice = f.f_code
        if evento != "call" or codice.co_filename != PROGRAMMA or codice.co_name.startswith("<"):
            return None
        if f in self.vivi:  # un generatore che riprende
            return self.locale
        su, livello = f.f_back, 1
        while su is not None and su not in self.vivi:
            su, livello = su.f_back, livello + 1
        self.livelli.append(livello if su is None else livello + self.livelli[self.vivi[su]])
        fid = self.vivi[f] = len(self.frame)
        args = codice.co_varnames[:codice.co_argcount + codice.co_kwonlyargcount]
        testo = ", ".join(f"{n}={breve(f.f_locals.get(n))}" for n in args)[:300]
        self.frame.append({"id": fid, "genitore": None if su is None else self.vivi[su], "funzione": codice.co_name,
                           "argomenti": testo, "ritorno": None, "eccezione": None, "da": len(self.passi), "a": None})
        self.peso += len(testo) + 150
        self.passo(f, "chiamata", fid)
        if self.livelli[fid] >= self.limite:  # qui senza strumento Python si ferma: lo si dice e si chiude
            self.frame[fid].update(eccezione="RecursionError: maximum recursion depth exceeded", a=len(self.passi))
            self.passo(f, "eccezione", fid)
            self.stop("eccezione")
        return self.locale

    def locale(self, f, evento, arg):
        fid = self.vivi.get(f)
        if fid is None:
            return None
        voce = self.frame[fid]
        if evento == "line":
            self.in_uscita.discard(fid)
            self.passo(f, "riga", fid)
        elif evento == "exception":
            voce["_"] = f"{arg[0].__name__}: {sicuro(str, arg[1])}"[:300]
            self.in_uscita.add(fid)
            self.passo(f, "eccezione", fid)
        elif evento == "return":
            if fid in self.in_uscita and arg is None:
                voce["eccezione"] = voce.get("_")
                voce["a"] = len(self.passi) - 1
            else:
                voce["ritorno"] = self._valore(arg)
                voce["a"] = len(self.passi)
                self.passo(f, "ritorno", fid)
        return self.locale


PROGRAMMA = None
traccia = [None]


# ---------------------------------------------------------------- funzioni dello studente

dentro = [False]


def avvolgi(programma, nome, originale):
    @functools.wraps(originale)
    def w(*args, **kwargs):
        if dentro[0]:
            return originale(*args, **kwargs)
        # la chiamata con cui il grader controlla la ricorsione
        decorata = programma.__dict__.get(nome) is not w
        controllo = decorata or bool(getattr(sys.modules.get("isrecursive2"), "DETECT", False))
        dentro[0] = True
        try:
            if not decorata:  # le chiamate ricorsive vanno dritte all'originale: stesso stack di senza strumento
                programma.__dict__[nome] = originale
            if richiesta["modo"] == "passi":
                return _segui(nome, controllo, originale, args, kwargs)
            return _registra(nome, controllo, originale, args, kwargs)
        finally:
            dentro[0] = False
            if not decorata and programma.__dict__.get(nome) is originale:
                programma.__dict__[nome] = w
    return w


def _segui(nome, controllo, f, args, kwargs):
    if controllo and traccia[0] and not traccia[0].controllo:
        with cattura():
            return f(*args, **kwargs)
    stampato.clear()
    lunghezza[0] = 0
    limite = sys.getrecursionlimit()
    t = traccia[0] = Traccia(limite)
    t.controllo = controllo
    for a in [*args, *kwargs.values()]:
        if modulo_albero(a):
            t.radice = a
            break
    sys.setrecursionlimit(limite + 200)  # spazio per le funzioni del tracciamento
    sveglia(MAX_SECONDI, lambda *_: t.stop("tempo"))
    try:
        with cattura():
            sys.settrace(t.globale)
            try:
                r = f(*args, **kwargs)
            finally:
                sys.settrace(None)
        t.fine = "ritorno"
        return r
    except BaseException:
        t.fine = "eccezione"
        raise
    finally:
        sveglia(0)
        sys.setrecursionlimit(limite)
        with contextlib.suppress(Exception):
            scrivi("passi.json", t.dati(t.fine or "eccezione"))


@contextlib.contextmanager
def rientri(voce):
    """Annota in `voce` se una funzione di program.py è stata richiamata mentre era già in corso."""
    if voce is None:
        yield
        return
    voce["rientro"] = False

    def profilo(f, evento, _):
        codice = f.f_code
        if evento != "call" or codice.co_filename != PROGRAMMA or codice.co_name.startswith("<"):
            return
        su = f.f_back
        while su is not None:
            if su.f_code is codice:
                voce["rientro"] = True
                sys.setprofile(None)
                return
            su = su.f_back

    sys.setprofile(profilo)
    try:
        yield
    finally:
        sys.setprofile(None)


def _registra(nome, controllo, f, args, kwargs):
    if len(stato["chiamate"]) >= MAX_CHIAMATE:
        with cattura():
            return f(*args, **kwargs)
    codice = getattr(f, "__code__", None)
    if codice and codice.co_filename != PROGRAMMA:  # decorata (isrecursive2): si scende alla funzione vera
        for c in f.__closure__ or ():
            if isinstance(c.cell_contents, types.FunctionType):
                codice = c.cell_contents.__code__
    nomi = codice.co_varnames[:codice.co_argcount] if codice else ()
    tutti = [(nomi[i] if i < len(nomi) else f"argomento {i + 1}", a) for i, a in enumerate(args)]
    tutti += list(kwargs.items())
    voce = {"funzione": nome, "controllo": controllo, "finita": False, "risultato": None, "dopo": None,
            "argomenti": [{"nome": n, "valore": valore(a)} for n, a in tutti]}
    stato["chiamate"].append(voce)
    salva_stato()
    oggetti[:] = [(n, a) for n, a in tutti if modulo_albero(a)]
    file_prima = elenco_file() if not controllo and richiesta["modo"] == "confronto" else None
    try:
        with cattura(), rientri(voce if controllo else None):
            r = f(*args, **kwargs)
        voce["risultato"], voce["finita"] = valore(r), True
        if modulo_albero(r):
            oggetti.append((None, r))
        return r
    finally:
        if file_prima is not None:  # certi grader cancellano il file prima della fine del test
            with contextlib.suppress(BaseException):
                annota_file(file_prima)
        voce["dopo"] = [valore(a) for _, a in tutti]
        salva_stato()


# ---------------------------------------------------------------- esecuzione

def importa_decorato(nome, _):
    """Al posto di isrecursive2: stesso decoratore, ma le righe restano quelle di program.py."""
    with open(f"{nome}.py", encoding="utf-8") as f:
        sorgente = f.read()
    albero_ast = ast.parse(sorgente)
    for n in ast.walk(albero_ast):
        if isinstance(n, ast.FunctionDef):
            n.decorator_list.append(ast.copy_location(ast.Name(id="norecurse", ctx=ast.Load()), n))
    importo = ast.ImportFrom(module="isrecursive2", names=[ast.alias(name="norecurse")], level=0)
    importo.lineno = importo.end_lineno = 1
    importo.col_offset = importo.end_col_offset = 0
    dopo = sum(isinstance(n, ast.ImportFrom) and n.module == "__future__" for n in albero_ast.body)
    albero_ast.body.insert(dopo, importo)
    ast.fix_missing_locations(albero_ast)
    modulo = types.ModuleType(nome)
    modulo.__file__ = os.path.join(QUI, f"{nome}.py")
    exec(compile(albero_ast, modulo.__file__, "exec", dont_inherit=True), modulo.__dict__)
    sys.modules[nome] = modulo
    return modulo


def annota_file(prima):
    """I file creati o cambiati da `prima`, con il contenuto di adesso."""
    dopo = elenco_file()
    for rel in sorted(k for k in dopo if prima.get(k) != dopo[k])[:10]:
        png = rel.lower().endswith(".png")
        voce = confronta_file("immagine" if png else "testo", rel, "")
        stato["file"][:] = [x for x in stato["file"] if x["nome"] != rel]
        stato["file"].append({"nome": rel, "tipo": voce["tipo"], "mio": voce["mio"]})


def chiudi(prima):
    if richiesta["modo"] == "confronto":
        with contextlib.suppress(BaseException):
            annota_file(prima)
        # controlli a file che il grader non ha raggiunto
        for i, c in enumerate(richiesta.get("attesi", [])):
            if i >= len(stato["controlli"]) and c["tipo"] != "valore":
                with contextlib.suppress(BaseException):
                    stato["rimasti"][str(i)] = confronta_file(c["tipo"], c["a"], c["b"])
        salva_stato()
    os._exit(0)


def principale():
    global PROGRAMMA, load_immagine
    os.makedirs(SIM, exist_ok=True)
    with open(os.path.join(SIM, "richiesta.json"), encoding="utf-8") as f:
        richiesta.update(json.load(f))
    nome_test = richiesta["test"]
    PROGRAMMA = os.path.join(QUI, "program.py")
    sys.setrecursionlimit(sys.getrecursionlimit() + 3)  # i livelli aggiunti da questo file
    prima = elenco_file()
    try:
        with cattura():
            import testlib  # i più vecchi importano da sé grade, e quindi program
    except BaseException as e:
        stato["errore"] = errore_di(e)
        chiudi(prima)
    load_immagine = getattr(testlib, "image_load", None)
    for n in dir(testlib):
        if n.startswith("check") and n not in ("check_expected", "check_exam_constraints") \
                and isinstance(getattr(testlib, n), types.FunctionType):
            setattr(testlib, n, avvolgi_check(n, getattr(testlib, n)))
    try:
        with cattura():
            if os.path.isfile("isrecursive2.py"):
                import isrecursive2
                isrecursive2.decorate_file = lambda nome: nome
                isrecursive2.import_from_string = importa_decorato
            import grade
    except BaseException as e:
        stato["errore"] = errore_di(e)
        chiudi(prima)
    prima = elenco_file()  # ciò che il programma crea appena importato non è opera del test
    programma = getattr(grade, "program", None) or sys.modules["program"]
    PROGRAMMA = getattr(programma, "__file__", PROGRAMMA)
    # le funzioni che il grader chiama: nelle prove vecchie non sempre hanno il nome dell'esercizio
    with open("grade.py", encoding="utf-8", errors="replace") as f:
        chiamate = set(re.findall(r"\bprogram\.(\w+)", f.read()))
    for n in chiamate:
        if isinstance(f := programma.__dict__.get(n), types.FunctionType):
            programma.__dict__[n] = avvolgi(programma, n, f)
    test = getattr(grade, nome_test)

    def prova(*args, **kwargs):
        stato["chiamate"], stato["controlli"], stato["errore"], stato["file"] = [], [], None, []
        oggetti.clear()
        stampato.clear()
        lunghezza[0] = 0
        try:
            return test(*args, **kwargs)
        except BaseException as e:
            stato["errore"] = errore_di(e)
            raise

    prova.__name__, prova.__doc__ = nome_test, test.__doc__
    try:
        testlib.runOne(prova, True, "grade.csv")
    except BaseException as e:
        stato["errore"] = stato["errore"] or errore_di(e)
    chiudi(prima)


if __name__ == "__main__":
    principale()
