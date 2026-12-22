import ast
import json
import re
import warnings
from collections import Counter

from simulatore import catalogo, percorsi, runner


def test_numeri_attesi(cat):
    stati = Counter(p["stato"] for p in cat.values())
    verificate = [p for p in cat.values() if p["stato"] == "verificata"]
    assert len(cat) == 63
    # 46 attese dal piano + 2021-22/Esame-6, verificata creando la cartella vuota "test" persa da git
    assert stati["verificata"] == 47 and stati["doppione"] == 2 and stati["parziale"] + stati["esclusa"] == 14
    assert cat["2021-2022__Esame-6__examPY"]["stato"] == "verificata"
    assert sum(p["anno"] == "2025-2026" for p in verificate) == 14
    assert sum(p["formato_attuale"] for p in verificate) == 23
    assert all(p["motivo"] for p in cat.values() if p["stato"] != "verificata")
    assert all(e["testo"] and e["firma"] for p in verificate for e in p["esercizi"])


def test_riciclate_note(cat):
    def simili(a, b):
        return any(s["prova_id"] == b and len(s["esercizi"]) >= 3 for s in cat[a]["simili"])
    assert simili("2024-2025__2025-04-02", "2022-2023__Esame-2")
    assert simili("2024-2025__2025-11-05", "2022-2023__Esame-1")
    assert simili("2024-2025__2025-09-15", "2024-2025__2025-06-23")


def test_testo_ricostruito_eseguibile(cat):
    p = cat["2024-2025__SYM1-TEL"]
    assert p["testo_ricostruito"]
    codice = catalogo.con_dati_fittizi(runner.testo_vuoto(p))
    e = runner.valuta(p, codice)
    assert e["tipo"] == "ok" and e["totale"] == 0 and all(t["stato"] == "fallito" for t in e["test"])


def test_testo_da_docstring_commento_o_sintassi_rotta():
    t = catalogo.estrai_testi('def func1(a):\n    """testo lungo dentro la funzione func1"""\n    pass\n\n'
                              '# commento che spiega la seconda funzione\ndef func2(a):\n    pass\n')
    assert "dentro la funzione" in t["func1"]["testo"] and "commento che spiega" in t["func2"]["testo"]
    rotto = catalogo.estrai_testi('"""testo del primo esercizio, abbastanza lungo"""\ndef func1(a):\n    x = (\n')
    assert "primo esercizio" in rotto["func1"]["testo"] and rotto["func1"]["firma"] == "def func1(a):"


def _righe(testo):
    return {r.strip() for r in testo.splitlines()}


def _prosa(sorgente):
    """Righe dentro le stringhe di modulo: testi degli esercizi, non codice."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            albero = ast.parse(sorgente)
        except SyntaxError:
            return set()
    return {r for n in albero.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
            and isinstance(n.value.value, str) for r in _righe(n.value.value)}


def frammenti_soluzione():
    """Per prova: righe che esistono solo nelle soluzioni (non nei testi, grader o librerie)."""
    pubbliche = set()
    for f in percorsi.ESAMI.rglob("*.py"):
        leggi = f.read_text(encoding="utf-8", errors="replace")
        testo_vuoto = f.name.startswith("program") and f not in catalogo.soluzioni(f.parent)
        if testo_vuoto or f.name in {"grade.py", "testlib.py"} or f.stem in runner.LIBRERIE:
            pubbliche |= _righe(leggi)
        elif f.name.startswith("program"):
            pubbliche |= _prosa(leggi)
    res = {}
    for g in percorsi.ESAMI.rglob("grade.py"):
        pid = "__".join(g.parent.relative_to(percorsi.ESAMI).parts)
        righe = set()
        for f in catalogo.soluzioni(g.parent):
            righe |= _righe(f.read_text(encoding="utf-8", errors="replace"))
        res[pid] = {r for r in righe - pubbliche
                    if len(r) >= 25 and re.search(r"[=(\[]", r) and not r.startswith(("#", "def ", '"', "'", "print("))}
    return res


def _stringhe(x):
    if isinstance(x, dict):
        return "\n".join(map(_stringhe, x.values()))
    if isinstance(x, list):
        return "\n".join(map(_stringhe, x))
    return x if isinstance(x, str) else ""


def test_nessuno_spoiler(cat, tmp_path):
    frammenti = frammenti_soluzione()
    assert sum(map(len, frammenti.values())) > 1000  # il test cerca davvero qualcosa
    report = (percorsi.DATI / "REPORT.md").read_text()
    punti = (percorsi.DATI / "punti.json").read_text()
    perdite = Counter()
    for pid, p in cat.items():
        dove = [_stringhe(p), report, punti, json.dumps(p, ensure_ascii=False)]
        if p["stato"] != "doppione" and p["file_testo"]:
            copia = tmp_path / pid
            runner.copia_pulita(p, copia, None)
            for f in copia.rglob("*"):
                if f.is_file() and f.stat().st_size < 1_000_000 and f.suffix != ".png":
                    dove.append(f.read_text(encoding="utf-8", errors="replace"))
        tutto = _righe("\n".join(dove))
        if n := len(frammenti[pid] & tutto):
            perdite[pid] = n
    assert not perdite, f"righe di soluzione trovate (conteggio per prova): {dict(perdite)}"


def test_testo_come_nel_sorgente():
    sorgente = '''"""
print(func1([1, 2]))
"""
"""
Func 2: stampa "a\\nb" con questo albero
      1
     / \\
    2   3
"""
def func2(x):
    pass
'''
    testo = catalogo.estrai_testi(sorgente)["func2"]["testo"]
    assert testo == 'Func 2: stampa "a\\nb" con questo albero\n      1\n     / \\\n    2   3'
