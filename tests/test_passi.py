import json

from conftest import programma
from simulatore import passi


def traccia(finta, es, corpo=None):
    return passi.calcola(finta, programma(**({es: corpo} if corpo else {})), f"test_{es}_1")


def test_ricorsione(finta):
    t = traccia(finta, "ex1")
    assert t["fine"] == "ritorno" and t["funzione"] == "ex1"
    # la chiamata vera, non quella con cui il grader controlla la ricorsione
    assert [f["argomenti"] for f in t["frame"]] == [f"n={n}" for n in (5, 4, 3, 2, 1, 0)]
    assert [f["genitore"] for f in t["frame"]] == [None, 0, 1, 2, 3, 4]
    primo = t["frame"][0]
    assert t["valori"][primo["ritorno"]]["testo"] == "15" and t["passi"][primo["a"]]["evento"] == "ritorno"
    p = t["passi"][0]
    assert p["evento"] == "chiamata" and t["valori"][p["var"]["n"]]["testo"] == "5"


def test_ricorsione_mancante_si_segue_il_controllo(finta):
    t = traccia(finta, "ex1", "def ex1(n):\n    return sum(range(n + 1))")
    assert t["fine"] == "ritorno" and len(t["frame"]) == 1 and t["passi"]


def test_albero_e_genexpr(finta):
    t = traccia(finta, "ex2")
    assert t["alberi"] and len(t["alberi"]) == 1 and len(t["alberi"][0]["nodi"]) == 3
    nodi = {v["nodo"] for v in t["valori"] if v["nodo"] is not None}
    assert {0, 1, 2} <= nodi  # gli stessi id dell'albero disegnato; i nodi nuovi ne hanno altri
    t = traccia(finta, "func1", "def func1(lista):\n    f = lambda x: doppio(x)\n    return list(f(x) for x in lista)\n\n\n"
                                "def doppio(x):\n    return x * 2")
    assert {f["funzione"] for f in t["frame"]} == {"func1", "doppio"}
    assert [f["genitore"] for f in t["frame"]] == [None, 0, 0, 0]


def test_stampe_ed_eccezione(finta):
    t = traccia(finta, "func1", "def func1(lista):\n    print('ab')\n    return lista[9]")
    assert t["fine"] == "eccezione" and t["stampato"] == "ab\n"
    assert t["passi"][-1]["evento"] == "eccezione" and t["passi"][-1]["stampato"] == 3
    assert t["frame"][0]["eccezione"].startswith("IndexError") and t["frame"][0]["ritorno"] is None


def test_limiti(finta):
    t = traccia(finta, "func1", "def func1(lista):\n    n = 0\n    while True:\n        n += 1")
    assert t["fine"] == "passi" and len(t["passi"]) == 5000
    t = traccia(finta, "func1", "def func1(lista):\n    while True:\n        try:\n            x = [lista * 10**5] * 100\n"
                                "        except:\n            pass")
    assert t["fine"] in ("passi", "tempo") and len(json.dumps(t)) < 5_000_000
    t = traccia(finta, "func1", "def func1(lista):\n    import itertools\n    return sum(itertools.count())")
    assert t["fine"] == "tempo"
    t = traccia(finta, "ex1", "def ex1(n):\n    return ex1(n)")
    assert t["fine"] == "eccezione" and len(t["frame"]) > 100
    assert traccia(finta, "func1", "def func1(:\n    pass")["fine"] == "eccezione"
    assert traccia(finta, "func1", "x = 1 / 0\ndef func1(a):\n    pass")["passi"] == []


def test_ricorsione_infinita_finisce_con_l_eccezione(finta):
    t = traccia(finta, "ex1", "def ex1(n):\n    return n + ex1(n)")
    ultimo, frame = t["passi"][-1], t["frame"][-1]
    assert t["fine"] == "eccezione" and ultimo["evento"] == "eccezione" and ultimo["frame"] == frame["id"]
    assert frame["eccezione"].startswith("RecursionError")
    assert 900 < len(t["frame"]) <= 1000
    assert not any("repr fallito" in v["testo"] for v in t["valori"])
