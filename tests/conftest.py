import atexit
import importlib.util
import json
import os
import shutil
import tempfile

# I test non toccano dati/ dello studente.
_DATI = tempfile.mkdtemp(prefix="simulatore-test-")
os.environ["SIMULATORE_DATI"] = _DATI
atexit.register(shutil.rmtree, _DATI, ignore_errors=True)

import time  # noqa: E402

import pytest  # noqa: E402

from simulatore import catalogo, percorsi, runner  # noqa: E402

solo_mac = pytest.mark.skipif(not runner.MAC, reason="l'isolamento c'è solo sul Mac")
non_windows = pytest.mark.skipif(runner.WINDOWS, reason="gruppi di processi e link simbolici")

PROVA = "2025-2026__2026-02-16-ALMZ"


@pytest.fixture(scope="session")
def cat():
    catalogo.scarica()
    inizio = time.monotonic()
    c = catalogo.importa()
    durata = time.monotonic() - inizio
    assert durata < (60 if runner.MAC else 240), f"import in {durata:.0f} s"
    print(f"\nimport: {durata:.1f} s")
    return c


@pytest.fixture(scope="session")
def soluzione(cat):
    """Codice di una soluzione che prende il voto pieno, con dati fittizi. Mai stamparlo."""
    def di(prova_id=PROVA, nome=None):
        cartella = percorsi.sorgente(prova_id)
        files = [cartella / nome] if nome else catalogo.soluzioni(cartella)
        for f in files:
            codice = catalogo.con_dati_fittizi(f.read_text(encoding="utf-8", errors="replace"))
            if nome or runner.valuta(cat[prova_id], codice)["totale"] >= cat[prova_id]["massimo"] - 1e-6:
                return codice
        raise AssertionError("nessuna soluzione piena")
    return di


# ---------------------------------------------------------------- una prova finta, tutta scritta qui

FINTA = "9999__FINTA"
GRADE_FINTO = '''
import testlib, isrecursive, tree
from testlib import check_expected
import program

DEBUG = False


def test_func1_1(run=None):
    testlib.check_val(program.func1([1, 2, 3]), [2, 4, 6])
    return 1


def test_func2_1(run=None):
    testlib.check_val(program.func2("abca"), {"a": 2, "b": 1, "c": 1})
    return 1


def test_func3_1(run=None):
    program.func3(["uno", "due"], "out.txt")
    testlib.check_text_file("out.txt", "atteso.txt")
    return 1


def test_func4_1(run=None):
    lista = [5, 1, 4]
    program.func4(lista)
    testlib.check_val(lista, [1, 4, 5])
    return 1


def test_func5_1(run=None):
    program.func5("out.png", 3, 2)
    testlib.check_img_file("out.png", "atteso.png")
    return 1


def test_func6_1(run=None):
    program.func6("out.json")
    testlib.check_json_file("out.json", "atteso.json")
    return 1


def test_func7_1(run=None):
    if program.func7(4) != (4, "4"):
        raise Exception("valore sbagliato")
    return 1


def test_ex1_1(run=None):
    isrecursive.decorate_module(program)
    try:
        program.ex1(5)
    except isrecursive.RecursionDetectedError:
        pass
    else:
        raise Exception("Ricorsione non usata!")
    finally:
        isrecursive.undecorate_module(program)
    testlib.check_val(program.ex1(5), 15)
    return 1


def test_ex2_1(run=None):
    lista = [1, [2, None, None], [3, None, None]]
    radice = tree.BinaryTree.fromList(lista)
    testlib.check_val(program.ex2(radice), tree.BinaryTree.fromList([2, [4, None, None], [6, None, None]]))
    return 1


tests = [test_func1_1, test_func2_1, test_func3_1, test_func4_1, test_func5_1, test_func6_1, test_func7_1,
         test_ex1_1, test_ex2_1]

if __name__ == "__main__":
    testlib.runtests(tests, verbose=True, logfile="grade.csv")
'''
# Soluzione inventata per la prova finta: non ha nulla a che fare con il materiale.
MIE = {
    "func1": "def func1(lista):\n    return [doppio(x) for x in lista]\n\n\ndef doppio(x):\n    return x * 2",
    "func2": "def func2(s):\n    return {c: s.count(c) for c in s}",
    "func3": "def func3(righe, out):\n    with open(out, 'w') as f:\n        f.write('\\n'.join(righe) + '\\n')",
    "func4": "def func4(lista):\n    lista.sort()",
    "func5": "def func5(out, w, h):\n    righe = [[(x * 40, y * 40, 0) for x in range(w)] for y in range(h)]\n    salva(out, righe)",
    "func6": "def func6(out):\n    with open(out, 'w') as f:\n        json.dump({'x': 1, 'y': [1, 2]}, f)",
    "func7": "def func7(n):\n    return n, str(n)",
    "ex1": "def ex1(n):\n    if n == 0:\n        return 0\n    return n + ex1(n - 1)",
    "ex2": "def ex2(nodo):\n    if nodo is None:\n        return None\n"
           "    return tree.BinaryTree(nodo.value * 2, ex2(nodo.left), ex2(nodo.right))",
}
TESTA = ('nome = "Mario"\ncognome = "Rossi"\nmatricola = "1234567"\nimport json\nimport png\nimport tree\n\n\n'
         "def salva(out, righe):\n    png.from_array([sum(r, ()) for r in righe], 'RGB').save(out)\n\n\n")


def programma(**cambi) -> str:
    """La soluzione finta, con qualche funzione sostituita."""
    return TESTA + "\n\n\n".join({**MIE, **cambi}.values()) + "\n"


@pytest.fixture
def finta(tmp_path, monkeypatch):
    """Prova finta con catalogo proprio in una DATI temporanea."""
    libreria = percorsi.sorgente(PROVA)
    esami, dati = tmp_path / "esami", tmp_path / "dati"
    cartella = esami / "9999" / "FINTA"
    cartella.mkdir(parents=True)
    dati.mkdir()
    for n in ("testlib.py", "isrecursive.py", "tree.py", "png.py"):
        shutil.copyfile(libreria / n, cartella / n)
    testlib = cartella / "testlib.py"
    testlib.chmod(0o644)
    testlib.write_text(testlib.read_text().replace("' rU'", "'r'"))  # svista nel check_json_file originale
    (cartella / "grade.py").write_text(GRADE_FINTO)
    vuoto = TESTA + "\n\n\n".join(c.split("\n")[0] + "\n    pass" for c in MIE.values()) + "\n"
    (cartella / "program.vuoto.py").write_text(vuoto)
    (cartella / "program.mio.py").write_text(programma())
    (cartella / "atteso.txt").write_text("uno\ndue\n")
    (cartella / "atteso.json").write_text('{"x": 1, "y": [1, 2]}')
    spec = importlib.util.spec_from_file_location("png_di_prova", cartella / "png.py")
    png = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(png)
    png.from_array([sum(((x * 40, y * 40, 0) for x in range(3)), ()) for y in range(2)], "RGB").save(
        cartella / "atteso.png")
    prova = {
        "id": FINTA, "stato": "verificata", "motivo": None, "massimo": 9.0, "soglia": 5, "durata_min": 180,
        "debug_acceso": False, "file_testo": "program.vuoto.py", "testo_ricostruito": False,
        "cartelle_da_creare": [], "secondi_soluzione": 1.0,
        "esercizi": [{"id": i, "massimo": 1.0, "verificato": True, "test": [f"test_{i}_1"]} for i in MIE],
    }
    monkeypatch.setattr(percorsi, "ESAMI", esami)
    monkeypatch.setattr(percorsi, "DATI", dati.resolve())
    monkeypatch.setattr(percorsi, "VARIANTI", tmp_path / "varianti")
    (dati / "catalogo.json").write_text(json.dumps({FINTA: prova}))
    return prova
