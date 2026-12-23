import os
import socket
import subprocess
import time

from conftest import PROVA, non_windows, solo_mac
from simulatore import catalogo, percorsi, runner


def valuta(cat, codice, **kw):
    return runner.valuta(cat[PROVA], codice, **kw)


def per_esercizio(e):
    return {x["id"]: x["punti"] for x in e["esercizi"]}


def gruppo_vivo(pid):
    try:
        os.killpg(pid, 0)
        return True
    except ProcessLookupError:
        return False


def test_soluzione_piena(cat, soluzione):
    e = valuta(cat, soluzione())
    assert (e["tipo"], e["totale"], e["superato"]) == ("ok", 32, True)
    assert all(t["stato"] == "ok" and t["massimo"] > 0 for t in e["test"])
    assert sum(x["massimo"] for x in e["esercizi"]) == 32


def test_ciclo_infinito(cat, soluzione, monkeypatch):
    avviati, uccidi = [], runner._uccidi_gruppo  # solo i propri: altri test possono girare in parallelo
    monkeypatch.setattr(runner, "_uccidi_gruppo", lambda p: (avviati.append(p.pid), uccidi(p)))
    e = valuta(cat, soluzione() + "\ndef func1(moves):\n    while True:\n        pass\n", attesa=5)
    assert (e["tipo"], e["ricostruito"], e["totale"]) == ("timeout", True, 30)
    assert per_esercizio(e)["func1"] == 0
    assert {t["stato"] for t in e["test"] if t["esercizio"] == "func1"} == {"timeout"}
    assert len(avviati) > 1
    time.sleep(0.2)
    assert runner.WINDOWS or not any(gruppo_vivo(pid) for pid in avviati)


@non_windows
def test_figlio_non_sopravvive(cat, soluzione):
    codice = soluzione() + ("\nimport subprocess\nsubprocess.Popen(['/bin/sleep', '471'])\n")
    assert valuta(cat, codice)["tipo"] == "ok"
    assert "sleep 471" not in subprocess.run(["ps", "-axo", "command="], capture_output=True, text=True).stdout


def test_sys_exit(cat, soluzione):
    e = valuta(cat, soluzione() + "\nimport sys\ndef func2(hand):\n    sys.exit()\n")
    assert e["tipo"] == "errore_grader" and "sys.exit" in e["errore"]["messaggio"]
    assert e["totale"] == 2  # come grade.py: si ferma lì
    assert any(t["stato"] == "non_eseguito" for t in e["test"])
    e = valuta(cat, soluzione() + "\nraise SystemExit\n")
    assert e["tipo"] == "errore_import" and e["totale"] == 0


def test_errore_di_sintassi(cat, soluzione):
    codice = soluzione() + "\ndef rotto(:\n"
    e = valuta(cat, codice)
    assert e["tipo"] == "errore_import" and e["totale"] == 0
    assert e["errore"]["riga"] == codice.count("\n") and e["errore"]["tipo"] == "SyntaxError"


def test_errore_all_import(cat, soluzione):
    codice = soluzione() + "\nx = 1 / 0\n"
    e = valuta(cat, codice)
    assert e["tipo"] == "errore_import" and e["errore"]["tipo"] == "ZeroDivisionError"
    assert e["errore"]["riga"] == codice.count("\n")


def test_dati_mancanti(cat):
    e = valuta(cat, None)
    assert (e["tipo"], e["totale"], e["superato"]) == ("dati_mancanti", 0, False)


def test_output_enorme(cat, soluzione):
    codice = soluzione() + "\n_f = func1\ndef func1(moves):\n    for _ in range(100_000):\n        print('x' * 200)\n    return _f(moves)\n"
    e = valuta(cat, codice)
    assert e["output_troncato"] and len(e["output"]) <= runner.LIMITE_OUTPUT and e["totale"] == 32


def test_ricorsione_infinita(cat, soluzione):
    e = valuta(cat, soluzione() + "\ndef func1(moves):\n    return func1(moves)\n")
    assert e["totale"] == 30 and per_esercizio(e)["func1"] == 0
    assert {t["errore_tipo"] for t in e["test"] if t["esercizio"] == "func1"} == {"RecursionError"}


def prova_a(cat, istruzione):
    codice = catalogo.con_dati_fittizi(runner.testo_vuoto(cat[PROVA])) + (
        f"\ntry:\n    {istruzione}\n    print('ESITO-RIUSCITO')\nexcept Exception as e:\n    print('ESITO-BLOCCATO', type(e).__name__)\n")
    out = valuta(cat, codice)["output"]
    assert "ESITO-" in out, out[-500:]
    return "ESITO-BLOCCATO" in out


@solo_mac
def test_rete_negata(cat):
    with socket.create_server(("127.0.0.1", 0)) as s:
        porta = s.getsockname()[1]
        assert prova_a(cat, f"import socket; socket.create_connection(('127.0.0.1', {porta}), timeout=2)")


@solo_mac
def test_scrittura_fuori_cartella(cat, tmp_path):
    fuori = tmp_path / "fuori.txt"
    assert prova_a(cat, f"open({str(fuori)!r}, 'w').write('x')")
    assert not fuori.exists()
    assert not prova_a(cat, "open('dentro.txt', 'w').write('x')")


@solo_mac
def test_lettura_materiale_e_dati_negata(cat):
    soluzione = catalogo.soluzioni(percorsi.sorgente(PROVA))[0]
    assert prova_a(cat, f"open({str(soluzione)!r}).read()")
    assert prova_a(cat, f"open({str(percorsi.DATI / 'catalogo.json')!r}).read()")
    assert prova_a(cat, f"import os; os.listdir({str(percorsi.MATERIALE)!r})")


@solo_mac
def test_non_si_uccide_il_server(cat):
    assert prova_a(cat, f"import os; os.kill({os.getpid()}, 0)")


def test_voto_severo(cat, soluzione):
    pid = "2022-2023__Esame-6"
    e = runner.valuta(cat[pid], soluzione(pid, "program.aspo.py"))
    assert (e["totale"], e["totale_severo"]) == (32, 28) and e["non_ricorsivi"]
    assert sum(x["punti_severi"] for x in e["esercizi"]) == 28


@solo_mac
def test_senza_sandbox_non_esegue(cat, monkeypatch):
    monkeypatch.setattr(runner, "_sandbox_funziona", lambda: False)
    try:
        valuta(cat, None)
    except runner.SandboxAssente:
        return
    raise AssertionError("ha eseguito senza sandbox")


def test_messaggi_al_test_giusto(cat, soluzione):
    """Il testlib del 2026 non stampa il nome dei test falliti: i messaggi vanno comunque al test giusto."""
    e = valuta(cat, soluzione() + "\n_f = func3\ndef func3(expr):\n    raise KeyError('mio-errore')\n")
    for t in e["test"]:
        if t["esercizio"] == "func3":
            assert (t["stato"], t["errore_tipo"]) == ("fallito", "KeyError") and "mio-errore" in t["messaggio"]
        else:
            assert t["stato"] == "ok" and t["errore_tipo"] is None, t["nome"]


def test_riga_dell_errore(cat, soluzione):
    base = soluzione()
    codice = base + "\ndef aiuto(x):\n    return x + non_esiste\n\ndef func2(*a):\n    return aiuto(1)\n"
    riga = codice.split("\n").index("    return x + non_esiste") + 1
    e = valuta(cat, codice)
    func2 = [t for t in e["test"] if t["esercizio"] == "func2"]
    assert func2 and all(t["errore_tipo"] == "NameError" and t["riga"] == riga for t in func2)
    assert e["totale"] == 32 - sum(t["massimo"] for t in func2)
    assert all(t["riga"] is None for t in e["test"] if t["esercizio"] != "func2")
    e = valuta(cat, base + "\ndef func2(*a):\n    return -1\n")  # sbagliato ma senza eccezioni
    assert all(t["riga"] is None for t in e["test"])


def test_ciclo_e_voto_severo(cat, soluzione):
    """Con DEBUG acceso e un test bloccato il voto severo resta giusto e non raddoppia l'attesa."""
    prova = "2025-2026__2026-07-22"
    e = runner.valuta(cat[prova], soluzione(prova) + "\ndef func1(*a):\n    while True:\n        pass\n")
    perso = sum(t["massimo"] for t in e["test"] if t["esercizio"] == "func1")
    assert e["tipo"] == "timeout" and e["totale"] == e["totale_severo"] == 32 - perso
    assert e["durata_ms"] < 40_000


def test_percorsi_come_all_esame(cat, tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "b.txt").write_bytes(b"")
    prova = ("import glob, os, pathlib\nprint(os.path.join('a', 'b'), os.sep, pathlib.Path('a') / 'b', glob.glob('a/*'), [os.path.join(d, f) for d, _, n in os.walk('a') for f in n])\n"
             "open('c.txt', 'w').write('x\\n')\n"
             "def f():\n    trovati = glob.glob('a/*')\n    delim = chr(92) if os.name == 'nt' else '/'\n    print(trovati[0].split(delim))\nf()")
    _, out, _ = runner.esegui(tmp_path, [runner.PYTHON, "-c", prova], 20)
    assert out == "a/b / a/b ['a/b.txt'] ['a/b.txt']\n['a', 'b.txt']\n"
    assert (tmp_path / "c.txt").read_bytes() == b"x\n"
