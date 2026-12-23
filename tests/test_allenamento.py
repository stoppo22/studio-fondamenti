"""Errori, ripasso, oggi, previsione, sigillate e varianti."""

import json
import random
import shutil
import sqlite3
import time
from datetime import date, datetime, timedelta, timezone

import pytest
from starlette.testclient import TestClient

from conftest import FINTA, programma
from simulatore import allenamento as al
from simulatore import catalogo, percorsi, runner
from simulatore.server import crea_app
from simulatore.sessioni import Sessioni

FUSO = timezone(timedelta(hours=1))
INIZIO = datetime(2026, 12, 23, 18, tzinfo=FUSO)


def quando(giorni=0, ora=18):
    return INIZIO.replace(hour=ora) + timedelta(giorni)


def sessione(cat, pid, t, esercizio=None, riusciti=(), livello=0, vista=False, ripasso=None, n=[0]):
    """Una sessione consegnata; `riusciti` sono gli esercizi a punti pieni (True = tutti)."""
    n[0] += 1
    es = [e for e in cat[pid]["esercizi"] if esercizio in (None, e["id"])]
    voci = [{"id": e["id"], "massimo": e["massimo"], "punti_severi": None,
             "punti": e["massimo"] if riusciti is True or e["id"] in riusciti else 0} for e in es]
    iso = t.astimezone(timezone.utc).isoformat()
    aiuti = {e["id"]: {"livello": livello, "soluzione_vista": iso if vista else None} for e in es}
    return {"id": f"s{n[0]}", "prova_id": pid, "esercizio": esercizio, "ripasso": ripasso, "stato": "consegnata",
            "iniziata": iso, "consegnata": iso, "tempi": {e["id"]: 600 for e in es}, "trascorso_s": 600 * len(es),
            "aiuti": aiuti,
            "esito": {"tipo": "ok", "esercizi": voci}}


def mini(pid="P", massimo=4.0, ids=("func1", "func2")):
    return {pid: {"id": pid, "stato": "verificata", "formato_attuale": False, "anno": "2025-2026", "simili": [],
                  "esercizi": [{"id": i, "massimo": massimo, "verificato": True} for i in ids]}}


def catena(*passi, k=("P", "func1")):
    """passi: (giorni, riuscito, altro) sullo stesso esercizio."""
    cat = mini()
    s = [sessione(cat, "P", quando(g), "func1", ("func1",) if ok else (), **altro) for g, ok, altro in passi]
    return al.catene(al.tentativi(s, quando(30))).get(k)


def il(g):
    return date(2026, 12, 23) + timedelta(g)


def test_catena_passi():
    assert catena((0, True, {})) is None  # riuscito al primo colpo: nessuna catena
    no, si = (0, False, {}), lambda g, **a: (g, True, a)
    assert catena(no)["scadenza"] == il(1)
    assert catena(no, si(1))["scadenza"] == il(4)
    assert catena(no, si(1), si(4))["scadenza"] == il(11)
    assert catena(no, si(1), si(4), si(11))["scadenza"] is None
    assert catena(no, si(0))["passo"] == 0  # prima della scadenza non avanza
    for sporco in ({"livello": 2}, {"vista": True}):
        c = catena(no, si(1, **sporco))
        assert (c["passo"], c["scadenza"]) == (0, il(2))
    assert catena(no, si(1, livello=1))["passo"] == 1
    c = catena(no, si(1), si(4), (5, False, {}))
    assert (c["passo"], c["scadenza"]) == (0, il(6))


def test_catena_oltre_il_nove():
    assert catena((16, False, {}))["scadenza"] == al.ULTIMO_RIPASSO
    assert catena((14, False, {}), (15, True, {}))["scadenza"] == al.ULTIMO_RIPASSO
    assert catena((16, False, {}), (17, True, {}))["scadenza"] is None


def test_ripasso_di_e_giorno_di_notte():
    cat = mini()
    s = [sessione(cat, "P", quando(1, ora=1), "func2", ripasso=("P", "func1"))]  # l'una di notte del 24
    c = al.catene(al.tentativi(s, quando(1)))
    assert list(c) == [("P", "func1")] and c[("P", "func1")]["scadenza"] == il(2)


@pytest.mark.parametrize("args, attesa", [
    (({"tipo": "SyntaxError", "riga": 3}, "errore_import", ["non_eseguito"], True, False, []), ("sintassi", True)),
    ((None, "timeout", ["ok", "timeout"], True, False, []), ("tempo", True)),
    ((None, "ok", ["fallito"], False, False, []), ("tempo", False)),
    ((None, "ok", ["fallito"], True, True, []), ("lettura", False)),
    ((None, "ok", ["fallito"], True, False, ["Il risultato è una stringa invece di un dizionario."]), ("lettura", False)),
    ((None, "ok", ["fallito"], True, False, ["La funzione stampa il risultato ma non lo ritorna: serve return."]),
     ("lettura", False)),
    ((None, "ok", ["fallito"], True, False, ["Il file a.txt non è stato creato."]), ("lettura", False)),
    ((None, "ok", ["ok", "ok", "fallito"], True, False, ["Il risultato è 3 invece di 4."]), ("caso_limite", False)),
    ((None, "ok", ["ok", "fallito", "fallito"], True, False, ["Il risultato è 'x' invece di 'una y'."]),
     ("logica", False)),
])
def test_classifica(args, attesa):
    errore, tipo, stati, scritta, non_ric, frasi = args
    confronti = [{"stato": "fallito", "frase": f, "parti": [], "chiamate": []} for f in frasi]
    classe, certa, perche = al.classifica(errore, tipo, [{"stato": s} for s in stati], scritta, non_ric,
                                          lambda: confronti)
    assert (classe, certa) == attesa and perche.endswith((".", "?"))


def test_ricorsione_interna_spiegata():
    visti = [{"stato": "fallito", "frase": "Il risultato è 1 invece di 2.", "parti": [], "chiamate": []},
             {"stato": "non_ricorsivo", "frase": "La funzione ricorsiva è definita dentro un'altra.", "parti": [], "chiamate": []}]
    perche = al.classifica(None, "ok", [{"stato": "fallito"}] * 2, True, True, lambda: visti)[2]
    assert "dentro un'altra" in perche  # la ricorsione c'è: dire che manca sarebbe falso


def test_classifica_argomenti_vuoti():
    c = {"stato": "fallito", "frase": "Il risultato è 1 invece di 0.", "parti": [],
         "chiamate": [{"argomenti": [{"valore": {"testo": "[]"}}]}]}
    r = al.classifica(None, "ok", [{"stato": s} for s in ("ok", "fallito")], True, False, lambda: [c])
    assert r == ("caso_limite", False, "Passano 1 test su 2: falliscono quelli con la lista vuota.")


def test_previsione():
    cat = {p: v for i in range(12) for p, v in mini(f"P{i}", 16.0).items()}
    stime = {}
    for n in (0, 1, 2, 3, 10):
        s = [sessione(cat, f"P{i}", quando(i), riusciti=("func1",)) for i in range(n)]
        stime[n] = al.previsione(s, cat, quando(n))
    assert stime[0]["stato"] == "nessun_dato" and stime[0]["voto"] is None
    assert [stime[n]["stato"] for n in (1, 2, 3, 10)] == ["pochi_dati", "pochi_dati", "ok", "ok"]
    ampiezze = [stime[n]["alto"] - stime[n]["basso"] for n in (1, 2, 3, 10)]
    assert ampiezze == sorted(ampiezze, reverse=True) and ampiezze[-1] >= 10  # tutti uguali: mai finto-preciso
    assert stime[10]["voto"] == 16 and "mancano 2" in stime[1]["frase"] and "%" not in stime[10]["frase"]
    assert 0 <= stime[1]["basso"] and stime[1]["alto"] <= 32
    alterni = [sessione(cat, f"P{i}", quando(i), riusciti=("func1", "func2") if i % 2 else ()) for i in range(4)]
    largo = al.previsione(alterni, cat, quando(4))
    assert largo["stato"] == "pochi_dati" and "troppo diversi" in largo["frase"]


def test_previsione_non_conta_le_prove_quasi_tutte_viste():
    cat = mini("A", 4.0, ("func1", "func2", "func3"))
    s = [sessione(cat, "A", quando(0), "func1", True), sessione(cat, "A", quando(0), "func2", True),
         sessione(cat, "A", quando(1), riusciti=True)]
    assert al.previsione(s, cat, quando(2))["stato"] == "nessun_dato"


def test_previsione_solo_esercizi_mai_visti():
    cat = {**mini("A"), **mini("B")}
    cat["B"]["simili"] = [{"prova_id": "A", "esercizi": [["func1", "func1"]]}]
    s = [sessione(cat, "A", quando(0), "func1", True), sessione(cat, "A", quando(1), riusciti=True),
         sessione(cat, "B", quando(2), riusciti=("func1",)), sessione(cat, "B", quando(3), riusciti=True)]
    # A: conta solo func2; B: func1 è riciclato, func2 sbagliato; il secondo giro di B non conta
    assert [p["voto"] for p in al.previsione(s, cat, quando(4))["punti"]] == [32, 0]


def test_studente_finto_19_giorni(cat):
    etichette, caso = catalogo.etichette(), random.Random(3)
    storia, saltati, esempi = [], {4, 5, 6, 12}, []
    for g in range(19):
        adesso, giorno = quando(g, 9), il(g)
        o = al.oggi(storia, cat, etichette, {}, adesso)
        voci = o["da_fare"]
        chiavi = [(v["prova_id"], v["esercizio"]) for v in voci]
        assert 1 <= len(voci) <= 6 and len(set(chiavi)) == len(chiavi), (giorno, voci)
        assert o["minuti_oggi"] == 0 and o["anticipare"] == []
        assert len(voci) == 1 or sum(v["minuti"] for v in voci) <= al.TOLLERANZA
        fatte = {s["prova_id"] for s in storia}
        assert not [k for k in chiavi if k[0] in al.SIGILLATE and k[0] not in fatte], giorno
        prossima = o["prossima_simulazione"]
        if prossima:
            assert giorno >= al.APERTURA_SIGILLATE or not prossima["sigillata"] or prossima["quando"] != "oggi"
            if prossima["quando"] == "oggi":
                assert prossima["prova_id"] not in {k[0] for k in chiavi}
        assert all(c["scadenza"] is None or c["scadenza"] <= al.ULTIMO_RIPASSO
                   for c in al.catene(al.tentativi(storia, adesso)).values())
        esempi.append((giorno.isoformat(), o["simulazioni"],
                       [(v["motivo"], v["tipo"], v["minuti"], v["frase"]) for v in voci]))
        if g in saltati:
            continue
        if prossima and prossima["quando"] == "oggi":
            ok = [e["id"] for e in cat[prossima["prova_id"]]["esercizi"] if caso.random() < 0.5]
            storia.append(sessione(cat, prossima["prova_id"], quando(g, 10), riusciti=ok))
        nuovi = []
        for v in voci:
            r = v["ripasso_di"]
            nuovi.append(sessione(cat, v["prova_id"], quando(g, 15), v["esercizio"],
                                  (v["esercizio"],) if caso.random() < 0.65 else (),
                                  livello=2 if caso.random() < 0.15 else 0,
                                  ripasso=r and (r["prova_id"], r["esercizio"])))
        storia += nuovi
        sera = al.oggi(storia, cat, etichette, {}, quando(g, 23))
        if sera["da_fare"]:
            assert sera["anticipare"] == []
        else:
            assert sera["minuti_oggi"] >= 120 and len(sera["anticipare"]) <= 3, (giorno, sera["minuti_oggi"])
        dopo = al.catene(al.tentativi(storia, quando(g, 23)))
        ultimi = {t["catena"]: t for t in al.tentativi(storia, quando(g, 23))}
        for k, t in ultimi.items():
            if t["giorno"] == giorno and not t["riuscito"]:
                assert dopo[k]["scadenza"] == min(giorno + timedelta(1), al.ULTIMO_RIPASSO), k
    assert any(v[0] == "variante" for _, _, voci in esempi for v in voci)
    assert sum(s["prova_id"] in al.SIGILLATE and not s["esercizio"] for s in storia) == 3
    assert all(s["consegnata"][:10] <= "2027-01-09" for s in storia
               if s["prova_id"] in al.SIGILLATE and not s["esercizio"])
    print("\nESEMPI", json.dumps([esempi[0], esempi[2], esempi[11]], ensure_ascii=False))
    print("SERA", sera["minuti_oggi"], [(v["motivo"], v["frase"]) for v in sera["da_fare"]],
          [(v["motivo"], v["frase"]) for v in sera["anticipare"]])
    print("PREVISIONE", al.previsione(storia, cat, quando(18))["frase"])


def test_giornata_finita_e_numeri_italiani():
    cat, etichette = mini(ids=("func1", "func2", "func3", "func4"), massimo=19 / 6), {}
    fatte = [sessione(cat, "P", quando(0, 10), "func1", True), sessione(cat, "P", quando(0, 11), "func2", True)]
    o = al.oggi(fatte, cat, etichette, {}, quando(0, 20))
    assert o["minuti_oggi"] == 20 and o["da_fare"] and o["anticipare"] == []  # meno di 120 minuti
    for s in fatte:
        s["trascorso_s"] = 3600
    o = al.oggi(fatte, cat, etichette, {}, quando(0, 20))
    assert o["minuti_oggi"] == 120 and o["da_fare"] == [] and 1 <= len(o["anticipare"]) <= 3
    # con qualcosa di scaduto la giornata non è finita
    scadute = [sessione(cat, "P", quando(-1), "func3"), *fatte]
    o = al.oggi(scadute, cat, etichette, {}, quando(0, 20))
    assert [v["motivo"] for v in o["da_fare"]][:1] == ["ripasso"] and o["anticipare"] == []
    zoppe = [sessione(cat, "P", quando(0), "func1"), sessione(cat, "P", quando(0), "func2", True)]
    zoppe[0]["esito"]["esercizi"][0]["punti"] = 19 / 6 / 2
    frasi = [v["frase"] for v in al.oggi(zoppe, cat, etichette, {}, quando(0, 20))["da_fare"]]
    assert "Altro: 4,8 punti su 6,3" in frasi, frasi


def test_oggi_veloce_con_60_sessioni(cat):
    pid = [p for p, v in cat.items() if v["stato"] == "verificata"]
    storia = [sessione(cat, pid[i % len(pid)], quando(i // 4), riusciti=("func1",)) for i in range(60)]
    etichette = catalogo.etichette()
    inizio = time.monotonic()
    al.oggi(storia, cat, etichette, {}, quando(16))
    assert time.monotonic() - inizio < 0.2


# ---------------------------------------------------------------- API

@pytest.fixture
def api(finta):
    adesso = [INIZIO]
    with TestClient(crea_app(8765, Sessioni(lambda: adesso[0])), base_url="http://127.0.0.1:8765") as c:
        c.get("/")
        c.adesso = adesso
        yield c


def consegna(c, codice=None, prova=FINTA, **corpo):
    r = c.post("/api/sessioni", json={"prova_id": prova, **corpo})
    assert r.status_code == 201, r.json()
    s = r.json()
    if codice:
        assert c.put(f"/api/sessioni/{s['id']}/codice", json={"codice": codice, "versione": 0}).status_code == 200
    c.post(f"/api/sessioni/{s['id']}/consegna")
    return s


def test_errori_e_oggi(api):
    c = api
    s = consegna(c, programma(func1="def func1(lista):\n    pass", func2="def func2(s):\n    return str(s)"))
    base = f"/api/sessioni/{s['id']}/errori"
    errori = c.get(base).json()
    assert set(errori) == {"func1", "func2"}
    assert (errori["func1"]["proposta"], errori["func2"]["proposta"]) == ("tempo", "lettura"), errori
    assert errori["func1"]["torna"] == "2026-12-24" and errori["func1"]["confermata"] is None
    r = c.put(f"{base}/func1", json={"classe": "logica"}).json()
    assert (r["confermata"], r["proposta"]) == ("logica", "tempo")
    assert c.put(f"{base}/func1", json={"classe": "boh"}).status_code == 400
    assert c.put(f"{base}/func3", json={"classe": "logica"}).status_code == 404

    o = c.get("/api/oggi").json()
    assert c.get(f"/api/sessioni/{s['id']}/ripasso").json()["func1"] == {"torna": "2026-12-24", "finito": False}
    assert set(c.get(f"/api/sessioni/{s['id']}/ripasso").json()) == {"func1", "func2"} and s["ripasso_di"] is None
    assert o["simulazioni"] == 1 and o["giorni"] == 19 and o["data"] == "2026-12-23"
    assert {e["classe"] for e in o["errori"]} == {"logica", "lettura"}
    assert [(d["esercizio"], d["proposta"]) for d in o["da_classificare"]] == [("func2", "lettura")]
    assert o["calendario"][1] == {"data": "2026-12-24", "ripassi": 2} and o["previsione"]["stato"] == "pochi_dati"

    c.adesso[0] = INIZIO + timedelta(1)
    voce = next(v for v in c.get("/api/oggi").json()["da_fare"] if v["esercizio"] == "func1")
    assert voce["motivo"] == "ripasso" and voce["frase"] == "Sbagliato ieri"
    assert voce["ripasso_di"] == {"prova_id": FINTA, "esercizio": "func1"} and voce["sessione_id"] is None
    aperta = c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": "func1",
                                           "ripasso_di": voce["ripasso_di"]}).json()
    assert aperta["ripasso_di"] == voce["ripasso_di"]
    assert c.get(f"/api/sessioni/{aperta['id']}/ripasso").json() == {"func1": {"torna": "2026-12-24", "finito": False}}
    voci = c.get("/api/oggi").json()["da_fare"]
    assert next(v for v in voci if v["esercizio"] == "func1")["sessione_id"] == aperta["id"]

    aperta = c.post("/api/sessioni", json={"prova_id": FINTA})
    assert c.get(base.replace(s["id"], aperta.json()["id"])).json()["codice"] == "non_consegnata"
    o = c.get("/api/oggi").json()  # prova intera in corso: niente di quella prova
    assert o["da_fare"] == [] and o["prossima_simulazione"] is None


def test_breve_tipo_e_sigillata(api, finta, monkeypatch, tmp_path):
    c = api
    (tmp_path / "e.json").write_text(json.dumps({FINTA: {"func1": {"tipo": "liste", "breve": "Doppi"}}}))
    monkeypatch.setattr(percorsi, "ETICHETTE", tmp_path / "e.json")
    for p in (c.get("/api/prove").json()[0], c.get(f"/api/prove/{FINTA}").json()):
        assert p["sigillata"] is False and [(e["breve"], e["tipo"]) for e in p["esercizi"][:2]] == [
            ("Doppi", "liste"), (None, None)]
    monkeypatch.setattr(al, "SIGILLATE", (FINTA,))
    for corpo in ({}, {"esercizio": "func1"}):
        r = c.post("/api/sessioni", json={"prova_id": FINTA, **corpo})
        assert r.status_code == 409 and r.json()["codice"] == "sigillata", r.json()
    assert c.post("/api/sessioni", json={"prova_id": FINTA, "apri_sigillata": True}).status_code == 201
    c.adesso[0] = datetime(2027, 1, 2, 9, tzinfo=FUSO)
    r = c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": "func2"})
    assert r.json()["codice"] == "prova_in_corso"  # aperta non è più "sigillata"


def test_migrazione_da_fase_2(finta):
    Sessioni().db.close()
    db = sqlite3.connect(percorsi.DATI / "simulatore.db")
    db.execute("ALTER TABLE sessione DROP COLUMN ripasso")
    db.execute("DROP TABLE errore")
    db.commit()
    db.close()
    s = Sessioni()
    assert s.oggi()["simulazioni"] == 0 and s.crea(FINTA, "func1", ripasso_di={"prova_id": FINTA, "esercizio": "func2"})


def test_varianti(finta, monkeypatch, tmp_path):
    monkeypatch.setattr(percorsi, "VARIANTI", tmp_path / "varianti")
    assert catalogo.varianti() == {} and catalogo.verifica_varianti() == {}  # senza la cartella
    d = percorsi.VARIANTI / "somma"
    (d / "sbagliate").mkdir(parents=True)
    shutil.copy(percorsi.sorgente(FINTA) / "testlib.py", d)
    testa = 'nome = "NOME"\ncognome = "COGNOME"\nmatricola = "MATRICOLA"\n\n\ndef func1(a, b):\n'
    (d / "program.vuoto.py").write_text(testa + "    pass\n")
    (d / "program.soluzione.py").write_text(testa + "    return a + b\n")
    (d / "sbagliate" / "uno.py").write_text(testa + "    return a\n")
    (d / "sbagliate" / "due.py").write_text(testa + "    return a * b\n")
    (d / "grade.py").write_text('''import testlib
import program


def test_func1_1(run=None):
    testlib.check_val(program.func1(2, 2), 4)
    return 2


def test_func1_2(run=None):
    testlib.check_val(program.func1(1, 5), 6)
    return 2


tests = [test_func1_1, test_func1_2]

if __name__ == "__main__":
    testlib.runtests(tests, verbose=True, logfile="grade.csv")
''')
    (d / "variante.json").write_text(json.dumps({"esercizio": "func1", "tipo": "liste", "concetti": ["conteggi"],
                                                 "difficolta": 1, "minuti": 10, "breve": "Somma"}))
    pid = "generata__somma"
    assert pid not in catalogo.carica()  # non ancora controllata
    assert catalogo.verifica_varianti() == {"somma": None}
    p = catalogo.carica()[pid]
    assert (p["tipo"], p["massimo"], p["formato_attuale"]) == ("generata", 4, False)
    assert catalogo.etichette()[pid]["func1"]["breve"] == "Somma"
    s = Sessioni()
    with pytest.raises(Exception) as e:
        s.crea(pid)
    assert e.value.codice == "prova_non_usabile"
    sess = s.crea(pid, "func1")
    lavoro = s.lavoro(sess["id"])
    assert not [f for f in ("program.soluzione.py", "sbagliate", "variante.json") if (lavoro / f).exists()]
    assert s.consegna(sess["id"])["esito"]["totale"] == 0
    (d / "sbagliate" / "due.py").write_text(testa + "    return a + b\n")
    assert pid not in catalogo.carica()  # cambiata: va ricontrollata
    assert "supera" in catalogo.verifica_varianti()["somma"]


def test_varianti_del_progetto():
    """Ogni variante presente è verificata con i file di adesso e ha un'etichetta completa."""
    presenti, etichette = catalogo.varianti(), catalogo.etichette()
    assert len(presenti) == len(list(percorsi.VARIANTI.glob("*/variante.json"))) > 0, "uv run simulatore varianti"
    for pid, p in presenti.items():
        e = etichette[pid][p["esercizi"][0]["id"]]
        assert e["breve"] and e["tipo"] and e["minuti"] and p["esercizi"][0]["testo"] and p["esercizi"][0]["firma"], pid
