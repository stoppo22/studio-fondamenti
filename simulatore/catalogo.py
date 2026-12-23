"""Importa le prove da materiale/, le verifica con le soluzioni e scrive catalogo e report."""

import ast
import hashlib
import inspect
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import percorsi, runner

# Cartelle vuote che git non conserva e che il grader si aspetta. Eccezioni note, non euristiche.
CARTELLE_DA_CREARE = {
    "2024-2025__2025-07-21": ["ex2_test_data/output_images"],
    "2021-2022__Esame-6__examPY": ["test"],
}
PARALLELI = min(6, os.cpu_count() or 1)
ATTESA_SOLUZIONE = 300  # le soluzioni ufficiali finiscono sempre: qui conta solo non perdere prove su un computer lento
FORMATO_ATTUALE = ["func1", "func2", "func3", "func4", "func5", "ex1", "ex2"]
DEF_ESERCIZIO = re.compile(r"^def[ \t]+((?:func|ex|es)\d+)\b", re.M)
VARIABILI = re.compile(r"(?m)^(nome|cognome|matricola|name|surname|student_id)[ \t]*=[^\r\n]*")
FITTIZI = {"nome": "Mario", "name": "Mario", "cognome": "Rossi", "surname": "Rossi",
           "matricola": "1234567", "student_id": "1234567"}


def con_dati_fittizi(codice: str) -> str:
    return VARIABILI.sub(lambda m: f'{m[1]} = "{FITTIZI[m[1]]}"', codice)


def _leggi(file) -> str:
    return file.read_text(encoding="utf-8-sig", errors="replace")


def _albero(sorgente: str):
    try:
        return ast.parse(sorgente)
    except (SyntaxError, ValueError):
        return None


def _corpo_svolto(funzione) -> bool:
    corpo = [n for n in funzione.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    return not all(isinstance(n, ast.Pass) or (isinstance(n, ast.Return) and
                   (n.value is None or isinstance(n.value, ast.Constant))) for n in corpo)


def _svolto(sorgente: str) -> bool:
    albero = _albero(sorgente)
    if albero is None:
        return True
    return any(isinstance(n, ast.FunctionDef) and re.match(r"(func|ex|es)\d", n.name) and _corpo_svolto(n)
               for n in albero.body)


def soluzioni(cartella) -> list:
    return [f for f in sorted(cartella.glob("program*.py"))
            if not any(s in f.name.lower() for s in ("vuoto", "empty")) and _svolto(_leggi(f))]


def _file_testo(cartella) -> str | None:
    for nome in ("program.vuoto.py", "program.empty.py"):
        if (cartella / nome).is_file():
            return nome
    f = cartella / "program.py"
    if f.is_file() and DEF_ESERCIZIO.search(_leggi(f)) and not _svolto(_leggi(f)):
        return f.name
    return None


def _firma(righe, nodo) -> str:
    testa = []
    for riga in righe[nodo.lineno - 1:]:
        testa.append(riga.split("#")[0].rstrip())
        if testa[-1].endswith(":") or re.search(r"\)[^()]*:[ \t]*(pass)?$", testa[-1]):
            break
    return "\n".join(testa)


def _grezza(sorgente, nodo) -> str:
    """La stringa com'è scritta: interpretare \\n e \\ a fine riga rovina esempi e alberi disegnati."""
    segmento = ast.get_source_segment(sorgente, nodo) or ""
    m = re.fullmatch(r"[rRuU]?(\"\"\"|'''|\"|')(.*)\1", segmento, re.S)
    return m[2] if m and m[1] not in m[2] else nodo.value


def _e_codice(testo: str) -> bool:
    """Codice di prova dell'esercizio precedente, disattivato mettendolo fra virgolette."""
    albero = _albero(testo.strip("\n"))
    return albero is not None and any(not isinstance(n, ast.Expr) or isinstance(n.value, ast.Call) for n in albero.body)


def _funzioni(sorgente):
    """Per ogni esercizio: (id, nodo | None, stringhe di modulo che lo precedono, segmento di sorgente)."""
    righe = sorgente.splitlines()
    albero = _albero(sorgente)
    if albero is not None:
        confine, stringhe = 0, []
        for n in albero.body:
            if isinstance(n, ast.Assign) and any(getattr(t, "id", "") in FITTIZI for t in n.targets):
                confine, stringhe = n.end_lineno, []
            elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
                stringhe.append(_grezza(sorgente, n.value))
            elif isinstance(n, ast.FunctionDef) and re.fullmatch(r"(func|ex|es)\d+", n.name):
                inizio = min([n.lineno, *(d.lineno for d in n.decorator_list)])
                yield n.name, n, stringhe, "\n".join(righe[confine:inizio - 1])
                confine, stringhe = n.end_lineno, []
    else:  # il file vuoto ha un errore di sintassi: si va a righe
        confine = 0
        for i, riga in enumerate(righe):
            if m := DEF_ESERCIZIO.match(riga):
                seg = "\n".join(righe[confine:i])
                yield m[1], None, [s[1] for s in re.findall(r'("""|\'\'\')(.*?)\1', seg, re.S)], seg
                confine = i + 1
                while confine < len(righe) and (not righe[confine].strip() or righe[confine][0] in " \t"):
                    confine += 1


def estrai_testi(sorgente: str) -> dict[str, dict]:
    righe = sorgente.splitlines()
    res = {}
    for nome, nodo, stringhe, segmento in _funzioni(sorgente):
        testo = "\n\n".join(s.strip("\n").rstrip() for s in stringhe if len(s.strip()) > 20 and not _e_codice(s))
        if not testo and nodo is not None:
            testo = inspect.cleandoc(_grezza(sorgente, nodo.body[0].value)) if ast.get_docstring(nodo) else ""
        if nodo is not None:
            firma = _firma(righe, nodo)
        else:
            m = re.search(rf"^def[ \t]+{nome}\b.*", sorgente, re.M)
            firma = m[0].strip() if m else None
        res[nome] = {"testo": testo or segmento.strip("\n"), "firma": firma}
    return res


def ricostruisci(sorgente: str) -> str:
    """Testo vuoto ricavato da una soluzione: intestazione, testi e firme. Nessuna riga di codice svolto."""
    righe = sorgente.splitlines()
    parti = ['nome = "NOME"\ncognome = "COGNOME"\nmatricola = "MATRICOLA"']
    for _, nodo, stringhe, _ in _funzioni(sorgente):
        if nodo is None:
            continue
        parti += [f'"""{s}"""' if '"""' not in s else f"'''{s}'''" for s in stringhe]
        firma = re.sub(r":[ \t]*pass$", ":", _firma(righe, nodo))
        parti.append(f"{firma}\n    pass")
    return "\n\n\n".join(parti) + "\n"


def _debug_acceso(grade: str) -> bool:
    albero = _albero(grade)
    valore = False
    for n in albero.body if albero else []:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "DEBUG" for t in n.targets) \
                and isinstance(n.value, ast.Constant):
            valore = bool(n.value.value)
    return valore


def _ricorsivi(grade: str) -> set[str]:
    """Esercizi i cui test (o helper) usano isrecursive."""
    albero = _albero(grade)
    funzioni = {n.name: n for n in (albero.body if albero else []) if isinstance(n, ast.FunctionDef)}
    res = set()
    for nome, f in funzioni.items():
        if not nome.startswith("test"):
            continue
        da_vedere = [f] + [funzioni[n.id] for n in ast.walk(f) if isinstance(n, ast.Name) and n.id in funzioni]
        if any(isinstance(n, ast.Name) and n.id == "isrecursive" for g in da_vedere for n in ast.walk(g)):
            res.add(runner.esercizio_di(nome))
    return res


def _librerie_mancanti(cartella, codice: str) -> list[str]:
    """Librerie esterne importate da grade.py, dai suoi moduli o da `codice`."""
    res = set()
    sorgenti = [codice, *(_leggi(cartella / m) for m in runner.moduli_ammessi(cartella, codice, librerie=[]))]
    for sorgente in sorgenti:
        albero = _albero(sorgente)
        nodi = albero.body if albero else []  # solo gli import di modulo: quelli in try/funzioni sono facoltativi
        nomi = []
        for n in nodi:
            if isinstance(n, ast.Import):
                nomi += [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.module:
                nomi.append(n.module)
        for m in (x.split(".")[0] for x in nomi):
            if m and m != "program" and m not in sys.stdlib_module_names \
                    and not (cartella / f"{m}.py").exists() and not (cartella / m).is_dir():
                res.add(m)
    return sorted(res)


def _ordine(esercizio: str):
    m = re.match(r"([a-z]+)(\d+)", esercizio)
    return ({"func": 0, "es": 1, "ex": 2}.get(m[1], 3), int(m[2])) if m else (4, 0)


def _base(cartella) -> dict:
    rel = cartella.relative_to(percorsi.ESAMI)
    pid = "__".join(rel.parts)
    grade = _leggi(cartella / "grade.py")
    nome = "/".join(rel.parts[1:])
    return {
        "id": pid, "anno": rel.parts[0], "nome": nome,
        "tipo": "simulazione" if nome.upper().startswith("SYM") else "appello",
        "stato": "esclusa", "motivo": None, "formato_attuale": False,
        "durata_min": 180, "soglia": 18, "massimo": 0.0,
        "debug_acceso": _debug_acceso(grade), "file_testo": _file_testo(cartella), "testo_ricostruito": False,
        "cartelle_da_creare": CARTELLE_DA_CREARE.get(pid, []), "secondi_soluzione": 0.0,
        "simili": [], "esercizi": [],
    }


def _prova_soluzione(prova, file):
    try:
        return runner.valuta({**prova, "debug_acceso": False}, con_dati_fittizi(_leggi(file)), attesa=ATTESA_SOLUZIONE)
    except runner.SandboxAssente:
        raise
    except Exception as e:  # mai il messaggio: può contenere codice della soluzione
        print(f"  {prova['id']}: una soluzione non è stata eseguita ({type(e).__name__})", file=sys.stderr)
        return None


def _completa(prova, cartella, file_sol, esiti) -> dict:
    """Stato, punti ed esercizi a partire dalle corse delle soluzioni. Restituisce i massimi per test."""
    buone = [(f, e) for f, e in zip(file_sol, esiti) if e]
    nomi = runner.nomi_test(cartella / "grade.py")
    punti = {n: 0.0 for n in nomi}
    per_esercizio = {}
    for n in nomi:
        per_esercizio.setdefault(runner.esercizio_di(n), []).append(n)
    massimo_es = dict.fromkeys(per_esercizio, 0.0)
    verificati, complete = set(), []
    for f, e in buone:
        p = {t["nome"]: t["punti"] for t in e["test"]}
        for n in nomi:
            punti[n] = max(punti[n], p.get(n, 0))
        for es, test in per_esercizio.items():
            massimo_es[es] = max(massimo_es[es], round(sum(p.get(n, 0) for n in test), 6))
            if all(p.get(n, 0) > 0 for n in test):
                verificati.add(es)
        if nomi and all(p.get(n, 0) > 0 for n in nomi) and e["totale"] >= 30 - 1e-6:
            complete.append((e["durata_ms"], f, e))

    migliore = min(complete, key=lambda c: c[0], default=None)
    if not migliore and buone:
        f, e = max(buone, key=lambda b: b[1]["totale"])
        migliore = (e["durata_ms"], f, e)
    if migliore:
        prova["secondi_soluzione"] = round(migliore[0] / 1000, 2)

    if prova["file_testo"]:
        sorgente = _leggi(cartella / prova["file_testo"])
    elif migliore:
        sorgente = ricostruisci(_leggi(migliore[1]))
        (percorsi.DATI / "testi").mkdir(parents=True, exist_ok=True)
        (percorsi.DATI / "testi" / f"{prova['id']}.py").write_text(sorgente, encoding="utf-8")
        prova["file_testo"], prova["testo_ricostruito"] = "program.vuoto.py", True
    else:
        sorgente = ""
    testi = estrai_testi(sorgente)
    ricorsivi = _ricorsivi(_leggi(cartella / "grade.py"))
    for es in sorted({*per_esercizio, *testi}, key=_ordine):
        t = testi.get(es, {"testo": "", "firma": None})
        prova["esercizi"].append({
            "id": es, "massimo": massimo_es.get(es, 0.0), "ricorsivo": es in ricorsivi,
            "verificato": es in verificati, "firma": t["firma"], "testo": t["testo"],
            "test": per_esercizio.get(es, []),
        })
    prova["massimo"] = round(sum(punti.values()), 6)
    ids = [e["id"] for e in prova["esercizi"]]
    prova["formato_attuale"] = ids == FORMATO_ATTUALE and abs(prova["massimo"] - 32) < 1e-6

    mancanti = _librerie_mancanti(cartella, "\n".join(_leggi(f) for f in [*file_sol, *cartella.glob("program.vuoto.py")]))
    senza_test = [e for e in ids if e not in per_esercizio]
    if complete:
        prova["stato"], prova["motivo"] = "verificata", None
    elif verificati:
        prova["stato"] = "parziale"
        elenco = ", ".join(sorted(verificati, key=_ordine))
        perche = f"grade.py non controlla {', '.join(senza_test)}" if senza_test else \
            "nessuna soluzione disponibile arriva a superare tutta la prova"
        prova["motivo"] = f"Prova non completa: {perche}. Esercizi verificati: {elenco}."
    elif mancanti:
        prova["motivo"] = f"Richiede librerie non installate: {', '.join(mancanti)}."
    elif not file_sol:
        prova["motivo"] = "Nel materiale non c'è nessuna soluzione con cui verificarla."
    else:
        prova["motivo"] = "Nessuna soluzione disponibile supera per intero almeno un esercizio."
    return punti


def _trova_simili(prove, soglia=0.28):  # calibrata sulle coppie riciclate note
    def pezzi(testo):
        parole = re.findall(r"\w+", testo.lower())
        return {tuple(parole[i:i + 2]) for i in range(len(parole) - 1)}

    attive = [p for p in prove if p["stato"] != "doppione"]
    insiemi = {p["id"]: [(e["id"], s) for e in p["esercizi"] if len(s := pezzi(e["testo"])) >= 15] for p in attive}
    for p in attive:
        for q in attive:
            if p is q:
                continue
            coppie, valori = [], []
            for mio, a in insiemi[p["id"]]:
                v, suo = max(((len(a & b) / len(a | b), s) for s, b in insiemi[q["id"]]), default=(0, None))
                if v >= soglia:
                    coppie.append([mio, suo])
                    valori.append(v)
            if coppie:
                p["simili"].append({"prova_id": q["id"], "esercizi": coppie,
                                    "somiglianza": round(sum(valori) / len(valori), 2)})
        p["simili"].sort(key=lambda s: (-len(s["esercizi"]), -s["somiglianza"]))


def scrivi_report(prove) -> str:
    conta = {s: sum(p["stato"] == s for p in prove) for s in ("verificata", "parziale", "esclusa", "doppione")}
    attuali = sum(p["stato"] == "verificata" and p["formato_attuale"] for p in prove)
    nome = lambda pid: pid.replace("__", "/")
    r = ["# Prove d'esame disponibili", "", "## Riepilogo", "",
         f"- Cartelle d'esame trovate: {len(prove)}",
         f"- **Verificate** (una soluzione supera tutti i test): **{conta['verificata']}**",
         f"- di cui nel formato attuale (func1-func5, ex1, ex2, 32 punti): **{attuali}**",
         f"- Parziali (solo alcuni esercizi verificati): {conta['parziale']}",
         f"- Escluse: {conta['esclusa']}",
         f"- Doppioni: {conta['doppione']}", "",
         "Si supera con 18 punti, in 180 minuti.", "",
         "## Per anno", "", "| Anno | Verificate | Formato attuale | Parziali | Escluse | Doppioni |", "|---|---|---|---|---|---|"]
    for anno in sorted({p["anno"] for p in prove}):
        a = [p for p in prove if p["anno"] == anno]
        n = lambda s: sum(p["stato"] == s for p in a)
        r.append(f"| {anno} | {n('verificata')} | {sum(p['stato'] == 'verificata' and p['formato_attuale'] for p in a)} "
                 f"| {n('parziale')} | {n('esclusa')} | {n('doppione')} |")
    r += ["", "## Elenco delle prove verificate", "", "| Prova | Tipo | Punti massimi | Formato attuale | Nota |", "|---|---|---|---|---|"]
    for p in prove:
        if p["stato"] == "verificata":
            note = []
            if p["debug_acceso"]:
                note.append("grade.py ha il controllo della ricorsione spento: l'app mostra anche il voto severo")
            if p["testo_ricostruito"]:
                note.append("testo ricostruito")
            r.append(f"| `{p['id']}` | {p['tipo']} | {p['massimo']:g} | {'sì' if p['formato_attuale'] else 'no'} | {'; '.join(note)} |")
    r += ["", "## Prove non usabili (o usabili solo in parte)", ""]
    r += [f"- **{nome(p['id'])}** ({p['stato']}): {p['motivo']}" for p in prove if p["stato"] != "verificata"]
    r += ["", "## Prove riciclate", "",
          "Queste prove hanno almeno 3 esercizi con un testo quasi uguale a un'altra. "
          "Se ne hai già fatta una, l'altra non è più \"nuova\".", ""]
    viste = set()
    for p in prove:
        for s in p["simili"]:
            chiave = frozenset((p["id"], s["prova_id"]))
            if len(s["esercizi"]) >= 3 and chiave not in viste:
                viste.add(chiave)
                uguali = ", ".join(a if a == b else f"{a}→{b}" for a, b in s["esercizi"])
                r.append(f"- {nome(p['id'])} ≈ {nome(s['prova_id'])}: {uguali}")
    return "\n".join(r) + "\n"


# versione fissa: le etichette, gli aiuti e i controlli sono stati fatti su queste prove
PROVE = "https://github.com/struggling-student/PythonExercises/archive/477f523dd002ab231977dffd51724290e982e73b.zip"


def scarica():
    """Le prove d'esame, se mancano."""
    if percorsi.ESAMI.is_dir():
        return
    print("Scarico le prove d'esame (circa 30 MB, solo la prima volta)...", flush=True)
    percorsi.MATERIALE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=percorsi.MATERIALE, ignore_cleanup_errors=True) as tmp:
        try:
            with urllib.request.urlopen(PROVE, timeout=60) as r, open(Path(tmp) / "prove.zip", "wb") as f:
                shutil.copyfileobj(r, f)
        except OSError as e:
            raise FileNotFoundError(f"Non riesco a scaricare le prove: controlla la connessione e riprova. ({e})")
        with zipfile.ZipFile(Path(tmp) / "prove.zip") as z:
            z.extractall(tmp, [n for n in z.namelist() if n.split("/")[1] == "Esami"])
        percorsi.ESAMI.parent.mkdir(exist_ok=True)
        next(Path(tmp).glob("*/Esami")).replace(percorsi.ESAMI)


def prepara():
    """Tutto ciò che serve prima di aprire l'app."""
    if not (percorsi.DATI / "catalogo.json").is_file():
        scarica()
        print("Controllo le prove (uno o due minuti, solo la prima volta)...", flush=True)
        importa()


def importa() -> dict:
    cartelle = sorted((g.parent for g in percorsi.ESAMI.rglob("grade.py")),
                      key=lambda c: (len(c.relative_to(percorsi.ESAMI).parts), c))
    if not cartelle:
        raise FileNotFoundError(f"Nessuna prova in {percorsi.ESAMI}")
    percorsi.DATI.mkdir(parents=True, exist_ok=True)
    prove, visti, lavori = {}, {}, []
    for c in cartelle:
        p = prove[c] = _base(c)
        impronta = hashlib.md5((c / "grade.py").read_bytes()).hexdigest()
        if impronta in visti:
            p["stato"] = "doppione"
            p["motivo"] = f"È la copia di {visti[impronta].replace('__', '/')}: usa quella."
        else:
            visti[impronta] = p["id"]
            lavori.append((c, soluzioni(c)))
    with ThreadPoolExecutor(PARALLELI) as pool:
        corse = [(c, sol, [pool.submit(_prova_soluzione, prove[c], f) for f in sol]) for c, sol in lavori]
        punti = {prove[c]["id"]: _completa(prove[c], c, sol, [f.result() for f in fut]) for c, sol, fut in corse}
    elenco = sorted(prove.values(), key=lambda p: p["id"])
    _trova_simili(elenco)
    catalogo = {p["id"]: p for p in elenco}
    (percorsi.DATI / "punti.json").write_text(json.dumps(punti), encoding="utf-8")
    (percorsi.DATI / "REPORT.md").write_text(scrivi_report(elenco), encoding="utf-8")
    tmp = percorsi.DATI / "catalogo.json.tmp"
    tmp.write_text(json.dumps(catalogo, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(percorsi.DATI / "catalogo.json")
    return catalogo


def carica() -> dict[str, dict]:
    file = percorsi.DATI / "catalogo.json"
    if not file.is_file():
        raise FileNotFoundError("Il catalogo non c'è ancora: esegui `simulatore importa`.")
    return {**json.loads(file.read_text(encoding="utf-8")), **varianti()}


# ---------------------------------------------------------------- etichette e varianti

def _json(file) -> dict:
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _schede():
    """(slug, cartella, variante.json) di ogni variante presente."""
    for file in sorted(percorsi.VARIANTI.glob("*/variante.json")):
        if scheda := _json(file):
            yield file.parent.name, file.parent, scheda


def etichette() -> dict:
    res = _json(percorsi.ETICHETTE)
    for slug, _, s in _schede():
        res[percorsi.GENERATA + slug] = {s.get("esercizio"): {
            k: s.get(k) for k in ("tipo", "concetti", "difficolta", "minuti", "breve")}}
    return res


def impronta(cartella) -> str:
    h = hashlib.sha256()
    for f in sorted(cartella.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts and f.name not in (".DS_Store", "grade.csv"):
            h.update(f"{f.relative_to(cartella).as_posix()}\0".encode() + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def _prova_variante(slug, cartella, scheda, massimo) -> dict:
    es, vuoto = scheda["esercizio"], _leggi(cartella / "program.vuoto.py")
    grade = _leggi(cartella / "grade.py")
    testo = estrai_testi(vuoto).get(es, {"testo": "", "firma": None})
    return {
        "id": percorsi.GENERATA + slug, "anno": "generate", "nome": slug, "tipo": "generata",
        "stato": "verificata", "motivo": None, "formato_attuale": False, "durata_min": scheda["minuti"],
        "soglia": massimo, "massimo": massimo, "debug_acceso": _debug_acceso(grade),
        "file_testo": "program.vuoto.py", "testo_ricostruito": False, "cartelle_da_creare": [],
        "secondi_soluzione": 0.0, "simili": [],
        "esercizi": [{"id": es, "massimo": massimo, "ricorsivo": es in _ricorsivi(grade), "verificato": True,
                      "firma": testo["firma"], "testo": testo["testo"],
                      "test": runner.nomi_test(cartella / "grade.py")}],
    }


_analizzate = {}


def varianti() -> dict:
    """Solo quelle in verificate.json con la stessa impronta: cambiata una riga, si ricontrolla."""
    verificate, massimi = (_json(percorsi.VARIANTI / f) for f in ("verificate.json", "punti.json"))
    res = {}
    for slug, cartella, scheda in _schede():
        if slug in massimi and verificate.get(slug) == (ora := impronta(cartella)):
            chiave = str(cartella), ora, massimi[slug]  # carica() si chiama spesso: l'analisi si fa una volta
            if chiave not in _analizzate:
                _analizzate[chiave] = _prova_variante(slug, cartella, scheda, massimi[slug])
            res[percorsi.GENERATA + slug] = _analizzate[chiave]
    return res


def controlla_variante(cartella, scheda) -> tuple[str | None, float]:
    """(motivo per cui non va, punti della soluzione). La soluzione prende tutto, il vuoto zero,
    ogni soluzione sbagliata perde almeno un test."""
    sbagliate = sorted((cartella / "sbagliate").glob("*.py"))
    if len(sbagliate) < 2:
        return "servono almeno 2 soluzioni in sbagliate/", 0
    prova = _prova_variante(cartella.name, cartella, scheda, 0)
    test = prova["esercizi"][0]["test"]
    if not test:
        return "grade.py non ha test", 0

    def corsa(file):
        e = runner.valuta(prova, con_dati_fittizi(_leggi(file)))
        tutti = len(e["test"]) == len(test) and all(t["stato"] == "ok" for t in e["test"])
        severo = e["totale"] if e["totale_severo"] is None else e["totale_severo"]
        return severo, tutti and not e["non_ricorsivi"]

    massimo, piena = corsa(cartella / "program.soluzione.py")
    if not piena or massimo <= 0:
        return "la soluzione non supera tutti i test", 0
    if corsa(cartella / "program.vuoto.py")[0] > 0:
        return "il file vuoto prende punti", 0
    for f in sbagliate:
        if corsa(f)[1]:
            return f"sbagliate/{f.name} supera tutti i test", 0
    return None, massimo


def verifica_varianti() -> dict[str, str | None]:
    """Esegue i controlli e scrive verificate.json (slug -> impronta) e punti.json. {slug: motivo | None}."""
    esiti, verificate, massimi = {}, {}, {}
    for slug, cartella, scheda in _schede():
        try:
            prima = impronta(cartella)
            motivo, massimo = controlla_variante(cartella, scheda)
        except runner.SandboxAssente:
            raise
        except Exception as e:  # mai il messaggio: può contenere codice
            motivo, massimo = f"non si è potuta controllare ({type(e).__name__})", 0
        esiti[slug] = motivo
        if motivo is None:
            verificate[slug], massimi[slug] = prima, massimo
    for nome, dati in (("verificate.json", verificate), ("punti.json", massimi)):
        if percorsi.VARIANTI.is_dir():
            (percorsi.VARIANTI / nome).write_text(json.dumps(dati, indent=1), encoding="utf-8")
    return esiti
