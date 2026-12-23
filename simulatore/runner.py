"""Copia pulita di una prova, sandbox e lettura del voto di grade.py."""

import ast
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import cache
from pathlib import Path

from . import allenamento, percorsi

# Gli avvisi su codice compilato qui potrebbero stampare a video righe di una soluzione.
warnings.filterwarnings("ignore", category=SyntaxWarning)

MAC, WINDOWS = sys.platform == "darwin", os.name == "nt"
SANDBOX = "/usr/bin/sandbox-exec"
PYTHON = os.path.realpath(sys._base_executable)  # il 3.13 di base, non il venv
LIMITE_OUTPUT = 200_000
ATTESA_TEST_SINGOLO = 10
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
# nome, variabili italiane/inglesi, valore del testo vuoto
ANAGRAFICA = (("nome", "name"), ("cognome", "surname"), ("matricola", "student_id"))
# testlib prima di grade: i più vecchi importano grade a loro volta, e al contrario l'import è circolare
DRIVER = """import sys, testlib, grade
testlib.runOne(getattr(grade, sys.argv[1]), True, 'grade.csv')
"""


class SandboxAssente(RuntimeError):
    pass


class Interrotto(RuntimeError):
    pass


@cache
def _sandbox_funziona() -> bool:
    try:
        return subprocess.run([SANDBOX, "-p", "(version 1)(allow default)", "/usr/bin/true"],
                              capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def comando_sandbox(cartella, argomenti, terminale=False) -> list[str]:
    if not MAC:
        # shortcut: fuori dal Mac nessun isolamento, il codice gira come lanciato a mano; per averlo, bubblewrap su Linux
        return list(argomenti)
    if not _sandbox_funziona():
        raise SandboxAssente("La sandbox di macOS (sandbox-exec) non è disponibile: non eseguo il codice.")
    q = lambda p: json.dumps(os.path.realpath(p), ensure_ascii=False)
    c = q(cartella)
    profilo = [
        "(version 1)", "(allow default)",
        "(deny network*)", "(deny appleevent-send)", "(deny lsopen)",
        "(deny signal)", "(allow signal (target same-sandbox))",
        "(deny file-write*)",
        f'(allow file-write* (subpath {c}) (literal "/dev/null"))',
        f"(deny file-write* (literal {c}))",  # la cartella stessa non si sostituisce con un link
        # tutto il progetto, non solo aiuti e materiale: soluzioni e aiuti stanno anche nella storia di git
        "(deny file-read* " + " ".join(f"(subpath {q(p)})" for p in (
            *percorsi.progetto(), percorsi.MATERIALE, percorsi.DATI, os.path.expanduser("~/.claude"))) + ")",
        f"(allow file-read* (subpath {c}) (subpath {q(percorsi.COMPAT)}))",
        "(allow file-read-metadata)",
    ]
    if terminale:
        profilo.append('(allow file-write* (literal "/dev/tty") (literal "/dev/ptmx") (regex #"^/dev/ttys[0-9]+$"))')
    return [SANDBOX, "-p", "".join(profilo), *argomenti]


def ambiente(cartella) -> dict:
    c = os.path.realpath(cartella)
    if WINDOWS:
        sistema = {k: v for k, v in os.environ.items()
                   if k.upper() in ("SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "PROGRAMFILES", "PSMODULEPATH")}
        s32 = os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32")
        return {
            **sistema, "PATH": ";".join([os.path.dirname(PYTHON), s32, os.path.join(s32, "WindowsPowerShell", "v1.0")]),
            "HOME": c, "USERPROFILE": c, "APPDATA": c, "LOCALAPPDATA": c, "TEMP": c, "TMP": c,
            "PYTHONPATH": str(percorsi.COMPAT), "PYTHONUTF8": "1",
            "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1",
        }
    return {
        "PATH": f"{os.path.dirname(PYTHON)}:/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": c, "TMPDIR": c, "TMPPREFIX": f"{c}/.zsh",
        "LANG": "en_US.UTF-8" if MAC else "C.UTF-8", "TERM": "xterm-256color",
        "PYTHONPATH": str(percorsi.COMPAT),
        "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1",
    }


RIGHE = ".sim-righe"  # lo scrive compat/sitecustomize.py quando il processo finisce
USCITA = "_uscita"  # la sua voce per un sys.exit del codice dello studente


# ---------------------------------------------------------------- copia pulita

# librerie fornite con le prove, che lo studente può importare anche se il testo vuoto non lo fa
LIBRERIE = ["png", "images", "immagini", "tree", "nary_tree", "albero", "isrecursive", "isrecursive2", "rtrace", "testlib"]


def moduli_ammessi(sorg: Path, codice: str = "", librerie=LIBRERIE) -> set[str]:
    """I .py di primo livello da copiare: grade.py, i suoi import, quelli del testo e le librerie note.
    Gli altri (generatori di dati, bozze) possono contenere soluzioni."""
    visti, coda = set(), ["grade", *librerie, *re.findall(r"(?m)^[ \t]*(?:from|import)[ \t]+(\w+)", codice)]
    while coda:
        nome = coda.pop()
        file = sorg / f"{nome}.py"
        if nome in visti or nome == "program" or not file.is_file():
            continue
        visti.add(nome)
        try:
            albero = ast.parse(file.read_bytes())
        except SyntaxError:
            continue
        for n in ast.walk(albero):
            if isinstance(n, ast.Import):
                coda += [a.name.split(".")[0] for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.module:
                coda.append(n.module.split(".")[0])
    return {f"{n}.py" for n in visti}


def testo_vuoto(prova: dict) -> str:
    if prova.get("testo_ricostruito"):
        file = percorsi.DATI / "testi" / f"{prova['id']}.py"
    elif prova.get("file_testo"):
        file = percorsi.sorgente(prova["id"]) / prova["file_testo"]
    else:
        return ""
    return file.read_text(encoding="utf-8-sig", errors="replace")


def copia_pulita(prova: dict, destinazione, codice: str | None):
    sorg = percorsi.sorgente(prova["id"])
    vuoto = testo_vuoto(prova)
    moduli = moduli_ammessi(sorg, vuoto)

    def ignora(cartella, nomi):
        primo = Path(cartella) == sorg
        # di una variante lo studente non vede soluzione, soluzioni sbagliate né scheda
        via = {"sbagliate", "variante.json"} & set(nomi) if primo and prova.get("tipo") == "generata" else set()
        for n in nomi:
            basso = n.lower()
            if basso == "__pycache__" or basso.endswith((".pyc", ".ipynb")) or basso == "grade.csv" \
                    or (basso.startswith("program") and basso.endswith(".py")) \
                    or (primo and basso.endswith(".py") and n not in moduli and not (sorg / "backup" / n).exists()):
                via.add(n)
        return via

    destinazione = Path(destinazione)
    shutil.copytree(sorg, destinazione, ignore=ignora)
    for p in [destinazione, *destinazione.rglob("*")]:
        p.chmod(p.stat().st_mode | (0o700 if p.is_dir() else 0o200))
    for extra in prova.get("cartelle_da_creare", []):
        (destinazione / extra).mkdir(parents=True, exist_ok=True)
    (destinazione / "program.py").write_text(vuoto if codice is None else codice,
                                             encoding="utf-8", errors="replace", newline="")


# ---------------------------------------------------------------- esecuzione

def uccidi_albero(pid):
    """Windows: il processo e i suoi figli."""
    # shortcut: i figli di un processo già finito restano vivi; servirebbe un Job Object
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


def _uccidi_gruppo(p):
    if WINDOWS:
        if p.poll() is None:
            uccidi_albero(p.pid)
        return
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def esegui(cartella, argomenti, attesa, ferma=None) -> tuple[int, str, bool]:
    """(codice di uscita, output, scaduto). Alla fine non resta vivo nessun processo del gruppo."""
    p = subprocess.Popen(comando_sandbox(cartella, argomenti), cwd=cartella,
                         env={**ambiente(cartella), "SIM_RIGHE": os.path.join(os.path.realpath(cartella), RIGHE)},
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         start_new_session=True)
    testa, coda = bytearray(), bytearray()

    def leggi():  # memoria limitata anche con output infinito
        while blocco := p.stdout.read1(65536):
            spazio = 4_000_000 - len(testa)
            testa.extend(blocco[:spazio])
            coda.extend(blocco[spazio:] if spazio < len(blocco) else b"")
            del coda[:-1_000_000]

    lettore = threading.Thread(target=leggi, daemon=True)
    lettore.start()
    scaduto = False
    fine = time.monotonic() + attesa
    try:
        while not (ferma and ferma.is_set()):
            try:
                p.wait(timeout=max(0, min(0.2, fine - time.monotonic())))
                break
            except subprocess.TimeoutExpired:
                if scaduto := time.monotonic() >= fine:
                    break
    finally:
        # shortcut: un processo che fa setsid() sfugge al gruppo; servirebbe scorrere tutto l'albero
        _uccidi_gruppo(p)
        p.wait()
    lettore.join(timeout=5)
    if ferma and ferma.is_set():
        raise Interrotto
    testo = bytes(testa + coda).decode("utf-8", errors="replace")
    if WINDOWS:
        testo = testo.replace("\r\n", "\n")
    return p.returncode, ANSI.sub("", testo), scaduto


def tronca(testo: str) -> tuple[str, bool]:
    if len(testo) <= LIMITE_OUTPUT:
        return testo, False
    return testo[:150_000] + "\n[... output troncato ...]\n" + testo[-49_000:], True


# ---------------------------------------------------------------- lettura dei risultati

def e_anagrafico(nome: str) -> bool:
    return any(s in nome.lower() for s in ("personal", "matricola", "cognome"))


def esercizio_di(nome_test: str) -> str:
    m = re.search(r"(func|ex|es)_?(\d+)", nome_test.lower())
    return m[1] + m[2] if m else nome_test.lower().removeprefix("test_")


def nomi_test(grade: Path, anagrafico=False) -> list[str]:
    """I test elencati in `tests = [...]`, di norma senza quello dei dati anagrafici."""
    try:
        albero = ast.parse(grade.read_bytes())
    except SyntaxError:
        return []
    nomi = []
    for n in albero.body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "tests" for t in n.targets) \
                and isinstance(n.value, ast.List):
            nomi = [e.id for e in n.value.elts if isinstance(e, ast.Name)]
    return [n for n in nomi if anagrafico or not e_anagrafico(n)]


def _numero(s: str) -> float:
    if s.strip() == "True":
        return 1.0
    try:
        v = float(s)
    except ValueError:
        return 0.0
    return v if v == v and abs(v) < 1000 else 0.0


def _leggi_csv(cartella) -> dict[str, float] | None:
    file = Path(cartella) / "grade.csv"
    if file.is_symlink() or not file.is_file():
        return None
    righe = {}
    with open(file, encoding="utf-8", errors="replace") as f:
        for riga in f.read(1_000_000).splitlines():
            nome, _, punti = riga.partition(",")
            if nome.startswith("test"):
                righe[nome] = _numero(punti)
    return righe


# testlib vecchi: ogni riga di risultato comincia col nome del test
FORMATO_VECCHIO = re.compile(r"^test\w*[ \t]+(?:ok\b|\[OK\]|\[NOK\])|^[ \t]+error ->", re.M)
EVENTO = re.compile(
    r"^(?:Running (?P<run>test\w*).*|(?:\[OK\]:|ok:)(?P<ok>.*)|(?:error|\[ERROR\]): (?P<zero>[\d.]+) points.*"
    r"|(?:error|\[ERROR\]): (?P<err>\w+)[ \t]*$|Not implemented: \(None returned\)[ \t]+(?P<ni>test\w+))", re.M)


def _leggi_righe(cartella) -> dict[str, tuple[str, int]]:
    """{test: (tipo dell'eccezione, riga di program.py)}"""
    file = Path(cartella) / RIGHE
    if file.is_symlink() or not file.is_file():
        return {}
    campi = (r.split("\t") for r in file.read_text(encoding="utf-8", errors="replace")[:100_000].splitlines())
    return {c[0]: (c[1], int(c[2])) for c in campi if len(c) == 3 and c[2].isdecimal()}


def _messaggio(testo: str) -> str | None:
    testo = re.split(r"\*+\[BEGIN STACK|^Traceback |^={20,}", testo, flags=re.M)[0]
    return testo.strip()[:4000] or None


def _voce(**campi) -> dict:
    return {"punti": None, "errore_tipo": None, "messaggio": None, "durata_ms": 0, **campi}


def _analizza(output: str, nomi: list[str]) -> dict[str, dict]:
    """Per ogni test presente nell'output: punti (se stampati), errore, durata."""
    res = {}
    if FORMATO_VECCHIO.search(output):
        inizi = [(m.start(), m[1]) for m in re.finditer(r"^(test\w*)", output, re.M)]
        for i, (da, nome) in enumerate(inizi):
            seg = output[da:inizi[i + 1][0] if i + 1 < len(inizi) else len(output)]
            d = _voce()
            if durata := re.search(r"([\d.]+) ms", seg):
                d["durata_ms"] = round(_numero(durata[1]))
            if errore := re.search(r"^[ \t]+error ->[ \t]*(\w*)(.*)", seg, re.M | re.S):
                d.update(punti=0.0, errore_tipo=errore[1] or None, messaggio=_messaggio(errore[2]))
            elif ok := re.search(r"Punti ([\d.]+)", seg):
                d["punti"] = _numero(ok[1])
            res[nome] = d
        return res
    # Nei testlib nuovi un test che fallisce può non stampare il proprio nome (runOne lo chiama
    # prima di "Running"): ogni risultato è del test successivo nell'ordine di `tests`.
    eventi = list(EVENTO.finditer(output))
    i = 0
    for k, m in enumerate(eventi):
        if m["run"]:
            if m["run"] in nomi:
                i = nomi.index(m["run"])
                res[m["run"]] = _voce()
            continue
        nome = m["ni"] or (nomi[i] if i < len(nomi) else None)
        if nome not in nomi:
            continue
        i = nomi.index(nome) + 1
        d = res[nome] = _voce(punti=0.0)
        if m["ok"] is not None:
            if punti := re.search(r"([\d.e+-]+) point\(s\)", m["ok"]):
                d["punti"] = _numero(punti[1])
            if durata := re.search(r"([\d.]+) ms", m["ok"]):
                d["durata_ms"] = round(_numero(durata[1]))
        elif m["err"]:
            fine = eventi[k + 1].start() if k + 1 < len(eventi) else len(output)
            d.update(errore_tipo=m["err"], messaggio=_messaggio(output[m.end():fine]))
        elif m["ni"]:
            d.update(errore_tipo="NotImplemented", messaggio="La funzione ritorna None.")
    return res


def _risultato(nome, stato, punti=0.0, info=None, righe=None):
    info = info or {}
    tipo, riga = (righe or {}).get(nome, (None, None))
    return {"nome": nome, "esercizio": esercizio_di(nome), "punti": punti, "stato": stato,
            "errore_tipo": info.get("errore_tipo"), "messaggio": info.get("messaggio"),
            "durata_ms": info.get("durata_ms", 0),
            "riga": riga if stato == "fallito" and tipo == info.get("errore_tipo") else None}


def _prepara(prova, codice, cartella, severo):
    copia_pulita(prova, cartella, codice)
    if severo:
        grade = Path(cartella) / "grade.py"
        sorg = grade.read_bytes()
        grade.write_bytes(re.sub(rb"(?m)^DEBUG[ \t]*=[^\r\n]*", b"DEBUG = False", sorg))


def _test_singolo(prova, codice, severo, nome, ferma=None, temp=None):
    # su un computer lento anche una soluzione giusta ci mette di più
    attesa = max(ATTESA_TEST_SINGOLO, round(5 * prova.get("secondi_soluzione", 0)))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, dir=temp) as tmp:
        cartella = Path(tmp) / "t"
        _prepara(prova, codice, cartella, severo)
        (cartella / "_sim_uno.py").write_text(DRIVER)
        inizio = time.monotonic()
        _, output, scaduto = esegui(cartella, [PYTHON, "-B", "_sim_uno.py", nome], attesa, ferma)
        durata = round((time.monotonic() - inizio) * 1000)
        if scaduto:
            return _risultato(nome, "timeout", info={"durata_ms": durata, "errore_tipo": "Timeout",
                                                     "messaggio": f"Il test non termina entro {attesa} secondi."}), output
        info = _analizza(output, [nome]).get(nome, {})
        righe = _leggi_csv(cartella) or {}
        punti = righe.get(nome, info.get("punti"))
        if punti is None:
            uscita = _leggi_righe(cartella).get(USCITA, (None, None))[1]
            return {**_risultato(nome, "non_eseguito", info=info), "uscita": uscita}, output
        return _risultato(nome, "ok" if punti > 0 else "fallito", punti, info,
                          _leggi_righe(cartella)), output


def _uscita(test: list[dict]) -> int | None:
    """La riga del sys.exit vista dai test eseguiti uno a uno; la chiave di servizio non esce nell'Esito."""
    righe = [t.pop("uscita") for t in test if "uscita" in t]
    return next((r for r in righe if r), None)


def _singoli(prova, codice, severo, nomi, ferma) -> list[dict]:
    with ThreadPoolExecutor(4) as pool:
        return [t for t, _ in pool.map(lambda n: _test_singolo(prova, codice, severo, n, ferma), nomi)]


def _severa(prova, codice, cartella, attesa, ferma, r) -> dict:
    """La stessa corsa con DEBUG = False. I test già bloccati non si aspettano una seconda volta."""
    if all(t["stato"] == "non_eseguito" for t in r["test"]):
        return r
    if not r["ricostruito"]:
        return _corsa(prova, codice, cartella, True, attesa, ferma)
    fermi = [t for t in r["test"] if t["stato"] == "timeout"]
    test = fermi + _singoli(prova, codice, True, [t["nome"] for t in r["test"] if t["stato"] != "timeout"], ferma)
    return {"test": test, "totale": round(sum(t["punti"] for t in test), 6)}


def _corsa(prova, codice, cartella, severo, attesa, ferma=None) -> dict:
    _prepara(prova, codice, cartella, severo)
    nomi = nomi_test(Path(cartella) / "grade.py")
    rc, output, scaduto = esegui(cartella, [PYTHON, "-B", "grade.py"], attesa, ferma)
    righe = _leggi_csv(cartella)
    info = _analizza(output, nomi_test(Path(cartella) / "grade.py", anagrafico=True))
    info = {n: d for n, d in info.items() if not e_anagrafico(n)}
    ricostruito = import_bloccato = False
    test = []
    if scaduto:
        with_prove = bool(info or righe)
        if not with_prove:  # nessun test avviato: può essere il modulo stesso a non terminare
            import_bloccato = esegui(cartella, [PYTHON, "-B", "-c", "import program"], ATTESA_TEST_SINGOLO, ferma)[2]
        if import_bloccato:
            test = [_risultato(n, "non_eseguito") for n in nomi]
        else:
            ricostruito = True
            test = _singoli(prova, codice, severo, nomi, ferma)
        totale = sum(t["punti"] for t in test)
    else:
        dove = _leggi_righe(cartella)
        for n in nomi:
            i = info.get(n, {})
            punti = (righe or {}).get(n, i.get("punti"))
            if punti is None:
                test.append(_risultato(n, "non_eseguito", info=i))
            else:
                test.append(_risultato(n, "ok" if punti > 0 else "fallito", punti, i, dove))
        stampato = re.findall(r"^TOTAL SCORE: *([\d.]+) */", output, re.M)
        if righe is not None:
            totale = sum(p for n, p in righe.items() if not e_anagrafico(n))
        elif stampato:
            totale = _numero(stampato[-1])
        else:
            totale = sum(t["punti"] for t in test)
    return {"test": test, "totale": round(totale, 6), "rc": rc, "output": output,
            "uscita": _leggi_righe(cartella).get(USCITA, (None, None))[1] or _uscita(test),
            "scaduto": scaduto, "ricostruito": ricostruito, "import_bloccato": import_bloccato}


@contextmanager
def strumento(prova, codice, richiesta: dict, attesa, temp=None):
    """Un test eseguito con strumenti/traccia.py su una copia pulita con DEBUG = False.
    Dà (cartella, scaduto, punti | None); i file in cartella/.sim sono dati non fidati."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, dir=temp) as tmp:
        cartella = Path(tmp) / "t"
        _prepara(prova, codice, cartella, True)
        shutil.copy(percorsi.RADICE / "simulatore" / "strumenti" / "traccia.py", cartella / "_sim_strumento.py")
        (cartella / ".sim").mkdir()
        (cartella / ".sim" / "richiesta.json").write_text(json.dumps(richiesta), encoding="utf-8")
        scaduto = esegui(cartella, [PYTHON, "-B", "_sim_strumento.py"], attesa)[2]
        yield cartella, scaduto, (_leggi_csv(cartella) or {}).get(richiesta["test"])


def _solo(prova, codice, esercizio, cartella, ferma, temp) -> dict:
    """Solo i test di un esercizio, uno per processo. Stessa forma di _corsa."""
    nomi = [n for n in nomi_test(percorsi.sorgente(prova["id"]) / "grade.py") if esercizio_di(n) == esercizio]
    if cartella:
        copia_pulita(prova, cartella, codice)
    with ThreadPoolExecutor(4) as pool:
        corse = list(pool.map(lambda n: _test_singolo(prova, codice, True, n, ferma, temp), nomi))
    test = [t for t, _ in corse]
    bloccato = False
    if test and all(t["stato"] == "timeout" for t in test):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, dir=temp) as tmp:
            _prepara(prova, codice, Path(tmp) / "t", True)
            bloccato = esegui(Path(tmp) / "t", [PYTHON, "-B", "-c", "import program"], ATTESA_TEST_SINGOLO, ferma)[2]
    return {"test": test, "totale": round(sum(t["punti"] for t in test), 6), "ricostruito": False,
            "uscita": _uscita(test),
            "output": "".join(o for _, o in corse), "scaduto": any(t["stato"] == "timeout" for t in test),
            "import_bloccato": bloccato}


def dati_compilati(codice: str) -> bool:
    valori = dict(re.findall(r"(?m)^(nome|cognome|matricola|name|surname|student_id)[ \t]*=[ \t]*(.+?)[ \t]*(?:#.*)?$", codice))
    for alias in ANAGRAFICA:
        v = next((valori[a].strip("\"' \t") for a in alias if a in valori), "")
        if v.strip().upper() in {"", *(a.upper() for a in alias)}:
            return False
    return True


VINCOLO = re.compile(r"risolvere almeno (\d+) esercizi\w* di tipo (func|ex)\b")


def vincoli(prova: dict, esercizi: list[dict]) -> list[dict]:
    """Ciò che il testo della prova chiede oltre al punteggio. Risolto = punti pieni anche con il voto severo."""
    richiesti = {t: int(n) for n, t in VINCOLO.findall(testo_vuoto(prova))}
    return [{"tipo": t, "richiesti": n,
             "risolti": sum(bool(re.fullmatch(t + r"\d+", e["id"])) and allenamento.pieno(e) for e in esercizi)}
            for t, n in richiesti.items()]


def _errore(codice, r, anagrafici=True) -> tuple[str, dict | None]:
    """Tipo di esito e spiegazione."""
    try:
        compile(codice.removeprefix("\ufeff"), "program.py", "exec", dont_inherit=True)
    except SyntaxError as e:
        return "errore_import", {"tipo": type(e).__name__, "messaggio": e.msg, "riga": e.lineno}
    except ValueError as e:
        return "errore_import", {"tipo": "ValueError", "messaggio": str(e), "riga": None}
    compilati = not anagrafici or dati_compilati(codice)
    out = r["output"]
    ultima = re.findall(r"^(\w+(?:Error|Exception|Exit|Interrupt|Warning))\b:?[ \t]*(.*)", out, re.M)
    righe = re.findall(r'File "[^"]*program\.py", line (\d+)', out)
    nessuno = all(t["stato"] == "non_eseguito" for t in r["test"])
    mancanti = {"tipo": "dati_mancanti", "messaggio": "Compila nome, cognome e matricola in program.py.", "riga": None}

    if r["import_bloccato"]:
        return "timeout", {"tipo": "Timeout", "messaggio": "program.py non termina già quando viene importato.", "riga": None}
    uscita = r.get("uscita")
    if nessuno and not r["scaduto"]:
        if uscita:
            return "errore_import", {"tipo": "SystemExit", "riga": uscita,
                                     "messaggio": "Il programma si chiude da solo (sys.exit o exit) prima dei test."}
        if righe:
            tipo, msg = ultima[-1] if ultima else ("Errore", "")
            return "errore_import", {"tipo": tipo, "messaggio": msg[:2000], "riga": int(righe[-1])}
        if not compilati:
            return "dati_mancanti", mancanti
        if "Traceback (most recent call last)" not in out:
            return "errore_import", {"tipo": "SystemExit", "riga": None,
                                     "messaggio": "Il programma si chiude da solo (sys.exit o exit) prima dei test."}
        tipo, msg = ultima[-1] if ultima else ("Errore", "")
        return "errore_grader", {"tipo": tipo, "messaggio": msg[:2000], "riga": None}
    if not compilati:
        return "dati_mancanti", mancanti
    if r["scaduto"]:
        bloccati = [t["nome"] for t in r["test"] if t["stato"] == "timeout"]
        return "timeout", {"tipo": "Timeout", "riga": None,
                           "messaggio": f"Non terminano: {', '.join(bloccati)}." if bloccati else "Tempo massimo superato."}
    if any(t["stato"] == "non_eseguito" for t in r["test"]):
        return "errore_grader", {"tipo": "Interrotto", "riga": uscita,
                                 "messaggio": "grade.py si è fermato prima della fine: controlla che il codice "
                                              "non usi sys.exit() o exit()."}
    return "ok", None


def _punti_massimi(prova_id) -> dict:
    try:
        return json.loads((percorsi.DATI / "punti.json").read_text())[prova_id]
    except (OSError, ValueError, KeyError):
        return {}


def valuta(prova: dict, codice: str | None, cartella=None, attesa: float | None = None, ferma=None,
           solo: str | None = None, temp=None) -> dict:
    """Lancia grade.py originale su una copia pulita. `cartella` (non esistente) conserva la copia.
    Con `solo` esegue i test di quell'esercizio; `temp` è dove creare le copie."""
    inizio = time.monotonic()
    if codice is None:
        codice = testo_vuoto(prova)
    attesa = attesa or max(15, 5 * prova.get("secondi_soluzione", 0))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        r = _solo(prova, codice, solo, cartella, ferma, temp) if solo else \
            _corsa(prova, codice, Path(cartella or Path(tmp) / "prova"), False, attesa, ferma)
        severo, severi, non_ricorsivi = None, {}, []
        tipo, errore = _errore(codice, r, anagrafici=not solo)
        if prova.get("debug_acceso") and not solo:
            s = _severa(prova, codice, Path(tmp) / "severo", attesa, ferma, r)
            severo = s["totale"]
            punti = lambda corsa, e: sum(t["punti"] for t in corsa["test"] if t["esercizio"] == e)
            severi = {t["esercizio"]: round(punti(s, t["esercizio"]), 6) for t in r["test"]}
            non_ricorsivi = [e for e in severi if severi[e] < punti(r, e) - 1e-6]

    massimi = _punti_massimi(prova["id"])
    esercizi_max = {e["id"]: e["massimo"] for e in prova.get("esercizi", [])}
    quanti = {}
    for t in r["test"]:
        quanti[t["esercizio"]] = quanti.get(t["esercizio"], 0) + 1
    for t in r["test"]:
        t["massimo"] = massimi.get(t["nome"], esercizi_max.get(t["esercizio"], 0) / quanti[t["esercizio"]])
    ids = list(esercizi_max) or list(quanti)
    esercizi = [{"id": i, "punti": round(sum(t["punti"] for t in r["test"] if t["esercizio"] == i), 6),
                 "massimo": esercizi_max.get(i, 0), "punti_severi": severi.get(i)} for i in ids]
    output, troncato = tronca(r["output"])
    massimo = prova.get("massimo", 0)
    richiesti = [] if solo else vincoli(prova, esercizi)
    superato = r["totale"] >= prova.get("soglia", 18) - 1e-6 and dati_compilati(codice) \
        and all(v["risolti"] >= v["richiesti"] for v in richiesti)
    if solo:
        massimo = esercizi_max.get(solo, 0)
        superato = r["totale"] >= massimo - 1e-6
        esercizi = [e for e in esercizi if e["id"] == solo]
    return {
        "tipo": tipo, "totale": r["totale"], "massimo": massimo, "superato": superato,
        "vincoli": richiesti, "dati_mancanti": not solo and not dati_compilati(codice),
        "ricostruito": r["ricostruito"], "totale_severo": severo, "non_ricorsivi": non_ricorsivi,
        "durata_ms": round((time.monotonic() - inizio) * 1000), "errore": errore,
        "esercizi": esercizi, "test": r["test"], "output": output, "output_troncato": troncato,
    }
