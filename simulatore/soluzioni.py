"""Soluzione ufficiale (solo dopo la consegna) e aiuti. Il codice delle soluzioni non va mai in log o errori."""

import ast
import difflib
import json
import threading

from . import catalogo, percorsi, runner

AIUTI = percorsi.RADICE / "simulatore" / "aiuti"
ALTRE_MASSIMO = 2
_lock = threading.Lock()


def riservata():
    """Cartella per le copie che contengono soluzioni: la sandbox non legge dati/ fuori dalla propria copia."""
    tmp = percorsi.DATI / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    return tmp


def _codice(file) -> str:
    return catalogo.con_dati_fittizi(file.read_text(encoding="utf-8-sig", errors="replace"))


def buone(prova, esercizio, tutte=False) -> list:
    """I file di soluzione che prendono il voto pieno nell'esercizio (senza `tutte`, il primo)."""
    file = percorsi.DATI / "attesi" / prova["id"] / "soluzioni.json"
    massimo = next((e["massimo"] for e in prova["esercizi"] if e["id"] == esercizio), 0)
    with _lock:
        try:
            nota = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            nota = {}
        voce = nota.get(esercizio) or {"provate": [], "buone": []}
        cartella = percorsi.sorgente(prova["id"])
        for f in catalogo.soluzioni(cartella):
            if voce["buone"] and not tutte:
                break
            if f.name in voce["provate"]:
                continue
            esito = runner.valuta(prova, _codice(f), solo=esercizio, temp=riservata())
            voce["provate"].append(f.name)
            if esito["test"] and esito["totale"] >= massimo - 1e-6 and all(t["stato"] == "ok" for t in esito["test"]):
                voce["buone"].append(f.name)
            nota[esercizio] = voce
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps(nota), encoding="utf-8")
        return [cartella / n for n in voce["buone"]]


def codice_per(prova, esercizio) -> str | None:
    file = buone(prova, esercizio)
    return _codice(file[0]) if file else None


def estrai(sorgente: str, esercizio: str) -> tuple[str, str]:
    """(codice da mostrare, impronta della funzione): la funzione, ciò che usa e gli import, com'è scritto."""
    try:
        albero = ast.parse(sorgente)
    except (SyntaxError, ValueError):
        return "", ""
    definiti, importi = {}, []
    for n in albero.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            definiti[n.name] = n
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            for t in n.targets if isinstance(n, ast.Assign) else [n.target]:
                if isinstance(t, ast.Name) and t.id not in catalogo.FITTIZI:
                    definiti[t.id] = n
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            importi.append(n)
    if esercizio not in definiti:
        return "", ""
    presi, usati, coda = {}, set(), [esercizio]
    while coda:
        n = definiti.get(coda.pop())
        if n is None or n in presi:
            continue
        presi[n] = True
        nomi = {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
        usati |= nomi
        coda += nomi
    presi.update({i: True for i in importi
                  if any((a.asname or a.name.split(".")[0]) in usati or a.name == "*" for a in i.names)})
    righe = sorgente.splitlines()
    pezzi = []
    for n in sorted(presi, key=lambda n: n.lineno):
        da = min([n.lineno, *(d.lineno for d in getattr(n, "decorator_list", []))]) - 1
        while da and righe[da - 1].startswith("#"):
            da -= 1
        pezzi.append("\n".join(righe[da:n.end_lineno]))
    return "\n\n\n".join(pezzi) + "\n", ast.dump(definiti[esercizio])


def soluzione(prova, esercizio) -> dict | None:
    scelte = []
    for file in buone(prova, esercizio, tutte=True):
        codice, impronta = estrai(_codice(file), esercizio)
        if codice and all(difflib.SequenceMatcher(None, impronta, i, autojunk=False).ratio() < 0.85
                          for _, i in scelte):
            scelte.append((codice, impronta))
        if len(scelte) > ALTRE_MASSIMO:
            break
    if not scelte:
        return None
    return {"codice": scelte[0][0], "altre": [c for c, _ in scelte[1:]]}


def aiuti(prova_id: str, esercizio: str) -> list[str]:
    """I tre testi (domanda, idea, schema) oppure [] se non ci sono."""
    try:
        voce = json.loads((AIUTI / f"{prova_id}.json").read_text(encoding="utf-8"))[esercizio]
        testi = [voce["domanda"], voce["idea"], "\n".join(voce["schema"])]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return testi if all(isinstance(t, str) for t in testi) else []
