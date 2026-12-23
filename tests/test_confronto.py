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
    ("func1", "def func1(lista):\n    return [2, 4, 7]", "indice 2: hai 7 invece di 6"),
    ("func1", "def func1(lista):\n    return (2, 4, 6)", "una tupla invece di una lista"),
    ("func1", "def func1(lista):\n    return [2, '4', 6]", "indice 1: hai '4' invece di 4"),
    ("func1", "def func1(lista):\n    return [2, 4]", "La lista ha 2 elementi invece di 3"),
    ("func1", "def func1(lista):\n    return [2, 4, 6, 8]", "ha 4 elementi invece di 3"),
    ("func1", "def func1(lista):\n    pass", "None"),
    ("func2", "def func2(s):\n    return {'a': 2, 'b': 1}", "Manca la chiave 'c'"),
    ("func7", "def func7(n):\n    return n, n", "indice 1: hai 4 invece di '4'"),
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
    c = confronta("func3", programma(func3="def func3(righe, out):\n    len(righe)"))
    assert "non è stato creato" in c["frase"] and c["parti"][0]["mio_tipo"] is None
    assert [r["atteso"] for r in c["parti"][0]["righe"]] == ["uno", "due"]
    c = confronta("func5", programma(func5="def func5(out, w, h):\n    len(out)"))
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
    file = percorsi.DATI / "attesi" / finta["id"] / f"test_func1_1{confronto.FORMATO}" / "dati.json"
    prima = file.stat().st_mtime_ns
    inizio = time.monotonic()
    confronta("func1", programma())
    assert file.stat().st_mtime_ns == prima and time.monotonic() - inizio < 3


# ---------------------------------------------------------------- dopo il critico

def aggiungi_test(grade, sorgente):
    nome = sorgente.split("def ")[1].split("(")[0]
    testo = grade.read_text().replace("test_ex1_1, test_ex2_1]", f"test_ex1_1, test_ex2_1, {nome}]")
    grade.write_text(testo.replace("\ntests = [", sorgente + "\n\ntests = ["))

@pytest.mark.parametrize("corpo, attesa", [
    ("def ex1(n):\n    if n > 100:\n        return ex1(n - 1)\n    return sum(range(n + 1))", "nessuna chiamata ricorsiva"),
    ("def ex1(n):\n    def giu(k):\n        return k + giu(k - 1) if k else 0\n    return giu(n)", "Va spostata fuori"),
    ("def ex1(n):\n    return aiuto(n)\n\n\ndef aiuto(n):\n    return n + aiuto(n - 1) if n > 100 else 15", "nessuna chiamata"),
    ("def ex1(n):\n    return sum(range(n + 1))", "non richiama se stessa"),
    ("def ex1(n):\n    pass", "non è ancora scritta"),
])
def test_ricorsione_spiegata(confronta, corpo, attesa):
    c = confronta("ex1", programma(ex1=corpo))
    assert c["stato"] == "non_ricorsivo" and attesa in c["frase"], c["frase"]
    assert not any(p.get("mio_tipo") is None for p in c["parti"]) or "ancora" in attesa


def test_ricorsione_dentro_la_funzione_non_basta_al_grader_vero(finta):
    """Ciò che la frase dice è vero per il grader: annidata non conta, spostata fuori sì."""
    from simulatore import runner
    annidata = "def ex1(n):\n    def giu(k):\n        return k + giu(k - 1) if k else 0\n    return giu(n)"
    fuori = "def ex1(n):\n    return giu(n)\n\n\ndef giu(k):\n    return k + giu(k - 1) if k else 0"
    assert [runner.valuta(finta, programma(ex1=c), solo="ex1")["totale"] for c in (annidata, fuori)] == [0, 1]


def test_albero_stampato(confronta, finta):
    """Il grader confronta la stampa di un albero modificato sul posto."""
    grade = percorsi.sorgente(finta["id"]) / "grade.py"
    aggiungi_test(grade, '''

def test_ex3_1(run=None):
    radice = tree.BinaryTree.fromList(["", ["", None, None], None])
    testlib.check_val(program.ex3(radice), 1)
    testlib.check_val(str(radice), str(tree.BinaryTree.fromList(["", ["*", None, None], None])), "no")
    return 1
''')
    mio = "\n\ndef ex3(t):\n    if t.left:\n        t.left.value = '*'\n    return 1\n"
    (percorsi.sorgente(finta["id"]) / "program.mio.py").write_text(programma() + mio)
    finta["esercizi"].append({"id": "ex3", "massimo": 1.0, "verificato": True, "test": ["test_ex3_1"]})
    for ritorno, parti in ((1, 1), (7, 2)):
        c = confronta("ex3", programma() + mio.replace("'*'", "'x'").replace("return 1", f"return {ritorno}"))
        albero = c["parti"][-1]
        assert albero["tipo"] == "albero" and albero["mio"] and albero["diversi_mio"], c["parti"]
        assert len(diverse(c)) == parti
        assert ("Dopo la chiamata, l'albero t è diverso" in c["frase"]) == (ritorno == 1), c["frase"]
        assert not any("|   " in str(p.get("righe")) for p in c["parti"])


def test_grader_che_ignora_il_ritorno(confronta, finta):
    grade = percorsi.sorgente(finta["id"]) / "grade.py"
    aggiungi_test(grade, '''

def test_func8_1(run=None):
    lista = [3, 1, 2]
    program.func8(lista)
    return 0.5 if lista == [1, 2] else 0
''')
    (percorsi.sorgente(finta["id"]) / "program.mio.py").write_text(
        programma() + "\n\ndef func8(lista):\n    lista.remove(3)\n    lista.sort()\n")
    finta["esercizi"].append({"id": "func8", "massimo": 0.5, "verificato": True, "test": ["test_func8_1"]})
    c = confronta("func8", programma() + "\n\ndef func8(lista):\n    lista = [1, 2]\n    return lista\n")
    assert c["frase"] == ("La lista lista non è stata modificata: assegnare lista = ... crea una lista nuova "
                          "e non cambia quella ricevuta."), c["frase"]
    assert [p["titolo"] for p in c["parti"]] == ["Argomento lista dopo la chiamata"]
    c = confronta("func8", programma() + "\n\ndef func8(lista):\n    return sorted(lista)\n")
    assert c["frase"] == "La lista lista non è stata modificata.", c["frase"]


def test_none(confronta):
    c = confronta("func1", programma(func1="def func1(lista):\n    print([x * 2 for x in lista])"))
    assert c["frase"] == "La funzione stampa il risultato ma non lo ritorna: serve return.", c["frase"]
    c = confronta("func1", programma(func1="def func1(lista):\n    print('ciao')"))
    assert c["frase"] == "La funzione ritorna None: manca un return?", c["frase"]
    c = confronta("func1", programma(func1="def func1(lista):\n    print('ciao')\n    if not lista:\n        return 1"))
    assert "None invece di una lista" in c["frase"], c["frase"]


@pytest.mark.parametrize("corpo, frase", [
    ("def func1(lista):\n    return map(str, lista)",
     "La funzione ritorna un oggetto map: trasformalo in lista con list(...)."),
    ("def func1(lista):\n    return [2, 4, 'a' * 100]", "indice 2: hai 'aaa"),
])
def test_frasi(confronta, corpo, frase):
    c = confronta("func1", programma(func1=corpo))
    assert frase in c["frase"] and len(c["frase"]) < 200, c["frase"]


def test_dizionari_annidati_e_ordine():
    def v(x):
        from simulatore.strumenti import traccia
        return traccia.valore(x)
    mio, atteso = v({"ex2/A": {".txt": 3, "b": 1}, "c": 0}), v({"c": 0, "ex2/A": {"b": 1, ".txt": 4}})
    assert confronto.frase_valori(mio, atteso) == "Alla chiave 'ex2/A', chiave '.txt': hai 3 invece di 4."
    righe = confronto.righe_valori(v({10: "a", 9: "b", 2: "c"}), v({2: "c", 9: "b", 10: "a"}))
    assert [r["mio"] for r in righe] == ["2: 'c'", "9: 'b'", "10: 'a'"] and {r["stato"] for r in righe} == {"uguale"}
    assert [r["mio"] for r in confronto.righe_valori(v({(10, 1), (9, 5)}), v({(9, 5), (10, 1)}))] == ["(9, 5)", "(10, 1)"]
    righe = confronto.righe_valori(v([1, 2, 3]), v([3, 1, 2]))  # stessa lunghezza: indice per indice
    assert [(r["mio"], r["atteso"]) for r in righe] == [("1", "3"), ("2", "1"), ("3", "2")]


def test_sys_exit_non_passa_mai(confronta):
    codice = programma() + "\nimport sys\nsys.exit()\n"
    c = confronta("func1", codice)
    riga = codice.rstrip().count("\n") + 1
    assert c["stato"] == "non_eseguito" and c["errore"]["riga"] == riga and str(riga) in c["frase"], c


def test_risultato_e_argomento_uguali_una_parte_sola(confronta, finta):
    grade = percorsi.sorgente(finta["id"]) / "grade.py"
    aggiungi_test(grade, '''

def test_func9_1(run=None):
    lista = [3, 1, 2]
    testlib.check_val(program.func9(lista), [1, 2, 3])
    testlib.check_val(lista, [1, 2, 3])
    return 0.5
''')
    (percorsi.sorgente(finta["id"]) / "program.mio.py").write_text(
        programma() + "\n\ndef func9(lista):\n    lista.sort()\n    return lista\n")
    finta["esercizi"].append({"id": "func9", "massimo": 0.5, "verificato": True, "test": ["test_func9_1"]})
    c = confronta("func9", programma() + "\n\ndef func9(lista):\n    lista.reverse()\n    return lista\n")
    assert [p["titolo"] for p in c["parti"]] == ["Risultato di func9"], c["parti"]


def test_frasi_sull_argomento_modificato():
    from simulatore.strumenti import traccia
    def f(mio, atteso):
        return confronto._dopo_la_chiamata(traccia.valore(mio), traccia.valore(atteso), "x")
    assert f([1], [1, 2]) == "Dopo la chiamata, la lista x ha 1 elemento invece di 2."
    assert f([1, 3], [1, 2]) == "Dopo la chiamata, nella lista x il primo elemento diverso è quello di indice 1: hai 3 invece di 2."
    assert f({}, {"a": 1}) == "Dopo la chiamata, nel dizionario x manca la chiave 'a'."
    assert f({"a": 2}, {"a": 1}) == "Dopo la chiamata, nel dizionario x, alla chiave 'a': hai 2 invece di 1."
    assert f({1}, {2}) == "Dopo la chiamata, l'insieme x ha elementi diversi da quelli attesi."


def test_file_creati_all_import_non_sono_parti(confronta, finta):
    """La soluzione che al caricamento scrive file di altri esercizi non ne fa parti di questo."""
    (percorsi.sorgente(finta["id"]) / "program.mio.py").write_text(programma() + "\nopen('altro.txt', 'w').write('x')\n")
    c = confronta("func1", programma(func1="def func1(lista):\n    return []"))
    assert [p["titolo"] for p in c["parti"]] == ["Risultato di func1"], c["parti"]


def test_file_cancellato_dal_grader(confronta, finta):
    """Il grader cancella il file prima di lamentarsi: il contenuto si vede lo stesso."""
    aggiungi_test(percorsi.sorgente(finta["id"]) / "grade.py", '''

def test_func10_1(run=None):
    import os
    program.func10('uscita.txt')
    with open('uscita.txt') as f:
        testo = f.read()
    os.remove('uscita.txt')
    if testo != 'uno':
        raise Exception('diverso')
    return 0.5
''')
    funzione = "\n\ndef func10(out):\n    with open(out, 'w') as f:\n        f.write('{}')\n"
    (percorsi.sorgente(finta["id"]) / "program.mio.py").write_text(programma() + funzione.format("uno"))
    finta["esercizi"].append({"id": "func10", "massimo": 0.5, "verificato": True, "test": ["test_func10_1"]})
    c = confronta("func10", programma() + funzione.format("due"))
    assert "uscita.txt è diverso" in c["frase"] and len(diverse(c)) == 1, (c["frase"], c["parti"])
