import json
import time

import pytest

from conftest import programma
from simulatore import confronto, percorsi


@pytest.fixture
def confronta(finta, tmp_path):
    def f(test, codice):
        dest = tmp_path / f"c{time.monotonic_ns()}"
        dest.mkdir()
        c = confronto.calcola(finta, codice, f"test_{test}_1", dest, "/u")
        json.dumps(c)
        c["_dest"] = dest
        return c
    return f


def diverse(c):
    return [p for p in c["parti"] if not p["uguale"]]


def test_soluzione_tutto_uguale(confronta):
    for es in ("func1", "func2", "func3", "func4", "func5", "func6", "func7", "ex1", "ex2"):
        c = confronta(es, programma())
        assert (c["stato"], c["frase"]) == ("ok", "Il test passa."), (es, c["frase"])
        assert c["parti"] and not diverse(c), es
        assert all(r["stato"] == "uguale" for p in c["parti"] for r in p.get("righe", [])), es
        assert c["chiamate"], es


@pytest.mark.parametrize("es, corpo, frase", [
    ("func1", "def func1(lista):\n    return [2, 4, 7]", "posizione 2"),
    ("func1", "def func1(lista):\n    return (2, 4, 6)", "una tupla invece di una lista"),
    ("func1", "def func1(lista):\n    return [2, '4', 6]", "una stringa invece di un numero intero"),
    ("func1", "def func1(lista):\n    return [2, 4]", "La lista ha 2 elementi invece di 3"),
    ("func1", "def func1(lista):\n    return [2, 4, 6, 8]", "ha 4 elementi invece di 3"),
    ("func1", "def func1(lista):\n    pass", "None"),
    ("func2", "def func2(s):\n    return {'a': 2, 'b': 1}", "Manca la chiave 'c'"),
    ("func7", "def func7(n):\n    return n, n", "posizione 1"),
])
def test_valore_sbagliato(confronta, es, corpo, frase):
    c = confronta(es, programma(**{es: corpo}))
    assert c["stato"] == "fallito" and frase in c["frase"], c["frase"]
    (parte, *_) = diverse(c)
    assert parte["tipo"] == "righe"
    assert parte["mio_tipo"] != parte["atteso_tipo"] or any(r["stato"] != "uguale" for r in parte["righe"])
    assert c["chiamate"][0]["atteso"]


def test_tre_e_stringa_si_distinguono(confronta):
    c = confronta("func1", programma(func1="def func1(lista):\n    return [2, '4', 6]"))
    riga = diverse(c)[0]["righe"][1]
    assert (riga["mio"], riga["atteso"], riga["stato"]) == ("'4'", "4", "diversa") and riga["segni_mio"]


def test_testo_solo_spazi(confronta):
    scrivi = "def func3(righe, out):\n    open(out, 'w').write({!r})"
    c = confronta("func3", programma(func3=scrivi.format("  uno \ndue   \n")))
    assert c["stato"] == "ok" and all(r["stato"] == "uguale" for r in c["parti"][0]["righe"])  # come grade.py
    c = confronta("func3", programma(func3=scrivi.format("u no\ndue\n")))
    assert c["stato"] == "fallito" and c["parti"][0]["di"] == "file" and "spazi" in c["frase"]
    assert [r["stato"] for r in c["parti"][0]["righe"]] == ["diversa", "uguale"]


def test_file_non_creato(confronta):
    c = confronta("func3", programma(func3="def func3(righe, out):\n    pass"))
    assert "non è stato creato" in c["frase"] and c["parti"][0]["mio_tipo"] is None
    assert [r["atteso"] for r in c["parti"][0]["righe"]] == ["uno", "due"]
    c = confronta("func5", programma(func5="def func5(out, w, h):\n    pass"))
    assert c["parti"][0]["tipo"] == "immagine" and c["parti"][0]["mio"] is None and c["parti"][0]["atteso"]


def test_json(confronta):
    c = confronta("func6", programma(func6="def func6(out):\n    json.dump({'x': 2, 'y': [1, 2]}, open(out, 'w'))"))
    assert c["stato"] == "fallito" and "chiave 'x'" in c["frase"]


def test_immagine(confronta):
    base = "def func5(out, w, h):\n    salva(out, [[(x * 40, y * 40, {}) for x in range({})] for y in range(h)])"
    c = confronta("func5", programma(func5=base.format("9 if x == 1 else 0", "w")))
    (p,) = c["parti"]
    assert (p["diversi"], p["primo"]) == (2, [1, 0]) and "2 pixel diversi" in c["frase"]
    assert (c["_dest"] / p["mio"]["url"].rsplit("/", 1)[1]).read_bytes()[:4] == b"\x89PNG"
    c = confronta("func5", programma(func5=base.format("0", "5")))
    assert "5x2 invece di 3x2" in c["frase"]
    c = confronta("func5", programma(func5="def func5(out, w, h):\n    open(out, 'wb').write(b'rotto')"))
    assert c["parti"][0]["mio"] is None and "non è un PNG valido" in c["frase"]


def test_albero_diverso(confronta):
    c = confronta("ex2", programma(ex2="def ex2(n):\n    if n is None:\n        return None\n"
                                       "    return tree.BinaryTree(n.value, ex2(n.left), ex2(n.right))"))
    (p,) = c["parti"]
    assert p["tipo"] == "albero" and p["diversi_mio"] and len(p["diversi_atteso"]) == 3
    assert p["mio"]["binario"] and len(p["mio"]["nodi"]) == 3 and c["chiamate"][0]["argomenti"][0]["valore"]["albero"]


def test_argomento_modificato(confronta):
    c = confronta("func4", programma(func4="def func4(lista):\n    lista.append(0)"))
    (m,) = c["chiamate"][0]["modificati"]
    assert m["mio"]["testo"] == "[5, 1, 4, 0]" and m["atteso"]["testo"] == "[1, 4, 5]"
    assert c["chiamate"][0]["argomenti"][0]["valore"]["testo"] == "[5, 1, 4]"  # com'era prima
    assert "Argomento lista" in diverse(c)[0]["titolo"]


def test_eccezione(confronta):
    codice = programma(func1="def func1(lista):\n    print('prima')\n    return lista[10]")
    c = confronta("func1", codice)
    riga = codice.split("\n").index("    return lista[10]") + 1
    assert c["stato"] == "errore" and c["errore"] == {**c["errore"], "tipo": "IndexError", "riga": riga}
    assert c["stampato"] == "prima\n" and c["chiamate"][0]["atteso"] and c["chiamate"][0]["risultato"] is None


def test_ciclo_infinito(confronta):
    c = confronta("func1", programma(func1="def func1(lista):\n    while True:\n        try:\n            pass\n"
                                           "        except:\n            pass"))
    assert c["stato"] == "timeout" and "non termina" in c["frase"]
    assert c["chiamate"][0]["argomenti"] and c["chiamate"][0]["atteso"]["testo"] == "[2, 4, 6]"


def test_ricorsione_infinita(confronta):
    c = confronta("ex1", programma(ex1="def ex1(n):\n    return ex1(n)"))
    assert c["stato"] == "errore" and c["errore"]["tipo"] == "RecursionError" and c["chiamate"]


def test_ex_non_ricorsivo(confronta):
    c = confronta("ex1", programma(ex1="def ex1(n):\n    return sum(range(n + 1))"))
    assert c["stato"] == "non_ricorsivo" and c["chiamate"][0]["risultato"]["testo"] == "15"


def test_ostili(confronta):
    c = confronta("func1", programma(func1="def func1(lista):\n    print('x' * 10**7)\n    a = [1]\n    a.append(a)\n    return a"))
    assert c["stato"] == "fallito" and len(c["stampato"]) == 20_000
    assert "se stessa" in c["chiamate"][0]["risultato"]["testo"]
    c = confronta("func1", programma(func1="def func1(lista):\n    return list(range(10**6))"))
    assert len(json.dumps(c, default=str)) < 2_000_000 and c["chiamate"][0]["risultato"]["troncato"]
    assert c["parti"][0]["tagliate"] >= 0 and len(c["parti"][0]["righe"]) <= confronto.MAX_RIGHE
    c = confronta("func1", programma(func1="class C:\n    def __repr__(self):\n        raise KeyError\n\n\n"
                                           "def func1(lista):\n    return C()"))
    assert c["stato"] == "errore" and "repr fallito" in c["chiamate"][0]["risultato"]["testo"]
    c = confronta("ex2", programma(ex2="def ex2(n):\n    a = tree.BinaryTree(1)\n    a.left = a\n    return a"))
    assert c["stato"] in ("fallito", "errore", "non_ricorsivo")
    c = confronta("func1", programma(func1="import sys\ndef func1(lista):\n    sys.exit()"))
    assert c["stato"] == "non_eseguito"
    c = confronta("func1", programma(func1="def func1(:\n    pass"))
    assert c["stato"] == "errore" and c["errore"]["tipo"] == "SyntaxError" and c["chiamate"][0]["atteso"]


def test_dati_scritti_dallo_studente_non_rompono(confronta):
    """Il codice dello studente può scrivere in .sim quello che vuole ed uscire."""
    for scritto in ("""'{"chiamate": 3, "controlli": "x"}'""", "'[1]'", "'[' * 100000"):
        c = confronta("func1", programma(func1="def func1(lista):\n    import os\n"
                                               f"    open('.sim/dati.json', 'w').write({scritto})\n"
                                               "    os._exit(0)"))
        assert c["stato"] in ("fallito", "non_eseguito", "errore")


def test_atteso_una_volta_sola(confronta, finta):
    confronta("func1", programma())
    file = percorsi.DATI / "attesi" / finta["id"] / "test_func1_1" / "dati.json"
    prima = file.stat().st_mtime_ns
    inizio = time.monotonic()
    confronta("func1", programma())
    assert file.stat().st_mtime_ns == prima and time.monotonic() - inizio < 3
