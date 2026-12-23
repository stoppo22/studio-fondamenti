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


def test_variante_sbagliata_torna_lei():
    cat = mini()
    s = [sessione(cat, "P", quando(0), "func1"), sessione(cat, "P", quando(1), "func2", ripasso=("P", "func1"))]
    c = al.catene(al.tentativi(s, quando(2)))[("P", "func1")]
    assert c["esercizio"] == ("P", "func2")
    voci = al.da_fare(s, cat, {}, quando(2))[0]
    assert (voci[0]["esercizio"], voci[0]["frase"]) == ("func2", "Sbagliato ieri")
    assert catena((0, False, {}), (1, False, {}))["scadenza"] == il(3)


def test_catena_oltre_il_nove():
    assert catena((17, False, {}))["scadenza"] == il(18)  # sbagliato il 9: torna il 10
    assert catena((18, False, {}))["scadenza"] is None
    assert catena((16, False, {}))["scadenza"] == al.ULTIMO_RIPASSO
    assert catena((14, False, {}), (15, True, {}))["scadenza"] == al.ULTIMO_RIPASSO
    assert catena((16, False, {}), (17, True, {}))["scadenza"] is None


def test_ripasso_di_e_giorno_di_notte():
    cat = mini()
    s = [sessione(cat, "P", quando(1, ora=1), "func2", ripasso=("P", "func1"))]  # l'una di notte del 24
    c = al.catene(al.tentativi(s, quando(1)))
    assert list(c) == [("P", "func1")] and c[("P", "func1")]["scadenza"] == il(2)


def confronto(frase="Il risultato è 1 invece di 0.", stato="fallito", argomento=None, parti=()):
    chiamate = [{"argomenti": [{"nome": "x", "valore": {"testo": argomento}}]}] if argomento else []
    return {"stato": stato, "frase": frase, "parti": list(parti), "chiamate": chiamate}


def righe(mio, atteso):
    return [{"tipo": "righe", "uguale": False, "mio_tipo": "str", "atteso_tipo": "str",
             "righe": [{"mio": mio, "atteso": atteso, "stato": "diversa"}]}]


def classe(stati, confronti=(), passati=(), tipo="ok", errore=None, scritta=True, non_ric=False, **altro):
    return al.classifica(errore, tipo, [{"stato": x} for x in stati], scritta, non_ric,
                         lambda: list(confronti), lambda: list(passati), **altro)


def test_classifica():
    r = classe(["non_eseguito"], tipo="errore_import", errore={"tipo": "SyntaxError", "riga": 3})
    assert r[:2] == ("sintassi", True)
    assert classe(["fallito"], scritta=False) == ("logica", False, "Non l'hai scritta.")
    assert classe(["fallito"], scritta=False, tempo_usato=0.9)[0] == "tempo"
    assert "stesso valore" in classe(["ok", "fallito"], costante=True)[2]
    assert classe(["ok", "timeout"], tipo="timeout")[:2] == ("logica", False)
    assert classe(["fallito"], non_ric=True)[0] == "lettura"
    for frase in ("Il risultato è una stringa invece di un dizionario.",
                  "La funzione stampa il risultato ma non lo ritorna: serve return.", "Il file a.txt non è stato creato."):
        assert classe(["fallito"], [confronto(frase)])[0] == "lettura", frase
    for mio, atteso in (("['1', '2']", "[1, 2]"), ("0.3333333", "0.333"), ("3", "3.0")):
        assert classe(["fallito"], [confronto(parti=righe(mio, atteso))])[0] == "lettura", (mio, atteso)
    diverso = confronto("Il risultato è un numero intero invece di un numero con la virgola.", parti=righe("3", "3.5"))
    assert classe(["fallito"], [diverso])[0] == "logica"
    perche = classe(["ok", "ok", "ok", "fallito"], [confronto()])[2]
    assert perche == "Passano 3 test su 4. Il risultato è 1 invece di 0." and "regge" not in perche


def test_caso_limite_solo_con_la_prova():
    corto, lungo = confronto(argomento="['a']"), confronto(stato="ok", argomento="[1, 2, 3]")
    assert classe(["ok", "fallito"], [corto], [lungo]) == (
        "caso_limite", False, "Passano 1 test su 2: falliscono quelli con un solo elemento.")
    # passa anche un test con un solo elemento: non è quello il motivo
    assert classe(["ok", "fallito"], [corto], [confronto(stato="ok", argomento="[7]")])[0] == "logica"


def test_solo_costante():
    f = lambda corpo: al.ast.parse(f"def f(x):\n    {corpo}").body[0]
    assert al.solo_costante(f("return []")) and al.solo_costante(f("return 0"))
    assert not any(al.solo_costante(f(c)) for c in ("return x", "return None", "pass"))


def test_ricorsione_interna_spiegata():
    visti = [{"stato": "fallito", "frase": "Il risultato è 1 invece di 2.", "parti": [], "chiamate": []},
             {"stato": "non_ricorsivo", "frase": "La funzione ricorsiva è definita dentro un'altra.", "parti": [], "chiamate": []}]
    perche = al.classifica(None, "ok", [{"stato": "fallito"}] * 2, True, True, lambda: visti)[2]
    assert "dentro un'altra" in perche  # la ricorsione c'è: dire che manca sarebbe falso


def test_visto_solo_se_avuto_davanti():
    cat = mini()
    s = sessione(cat, "P", quando(0))
    s.update(stato="abbandonata", trascorso_s=20)
    assert al.visti([s], cat) == set()
    s["aiuti"] = {"func2": {"livello": 1, "soluzione_vista": None}}
    assert al.visti([s], cat) == {("P", "func2")}
    s["trascorso_s"] = 300
    assert al.visti([s], cat) == {("P", "func1"), ("P", "func2")}
    senza = sessione(cat, "P", quando(0))  # vecchia consegna senza dati: non è un tentativo, ma è vista
    senza["esito"]["tipo"] = "dati_mancanti"
    assert al.tentativi([senza], quando(1)) == [] and len(al.visti([senza], cat)) == 2


def test_prossima_simulazione_dopo_un_esercizio_aperto_per_sbaglio():
    cat = mini()
    cat["P"]["formato_attuale"] = True
    s = sessione(cat, "P", quando(0), "func1")
    s.update(stato="abbandonata", trascorso_s=10)
    assert al.prossima_simulazione([s], cat, quando(1))["prova_id"] == "P"
    s["trascorso_s"] = 500
    assert al.prossima_simulazione([s], cat, quando(1)) is None  # metà dei punti già vista


def test_esame_e_vigilia():
    cat = mini(ids=("func1", "func2", "func3", "func4"))
    sbagliati = [sessione(cat, "P", quando(16, 10 + i), f"func{i + 1}") for i in range(4)]
    etichette = {"P": {f"func{i + 1}": {"tipo": "liste", "minuti": 25, "breve": "x", "difficolta": 1,
                                        "concetti": []} for i in range(4)}}
    vigilia = al.oggi(sbagliati, cat, etichette, {}, quando(18))["da_fare"]
    assert [v["motivo"] for v in vigilia] == ["ripasso", "ripasso"]  # solo ripassi, 60 minuti
    for g, giorni in ((19, 0), (20, -1)):
        o = al.oggi(sbagliati, cat, etichette, {}, quando(g))
        assert (o["da_fare"], o["anticipare"], o["prossima_simulazione"], o["giorni"]) == ([], [], None, giorni)


def test_minuti_di_oggi_e_ripassi_limitati():
    cat = mini(ids=tuple(f"func{i}" for i in range(12)))
    s = [sessione(cat, "P", quando(0), "func0")]
    assert al.minuti_oggi(s, {}, quando(0)) == 15  # 10 impiegati, 15 attesi
    s = [sessione(cat, "P", quando(0), f"func{i}") for i in range(8)]
    voci = al.da_fare(s, cat, {}, quando(1))[0]
    ripassi = [v for v in voci if v["ripasso_di"]]
    assert len(ripassi) == 4 and sum(v["minuti"] for v in voci) <= al.MINUTI


def test_tipi_contano_il_primo_tentativo():
    cat = mini()
    s = [sessione(cat, "P", quando(0), "func1"), sessione(cat, "P", quando(1), "func1", True)]
    t = al.tipi(s, cat, {}, quando(2))[0]
    assert (t["punti"], t["massimo"], t["tentati"]) == (0, 4, 1)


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


@pytest.mark.parametrize("bravura", [0.3, 0.6, 0.9])
def test_studente_finto_19_giorni(cat, bravura):
    """Segue Oggi per 19 giorni, due ore al giorno, sul catalogo vero."""
    etichette, caso, grafo = catalogo.etichette(), random.Random(7), al.grafo_simili(cat)
    pesi = al.pesi(cat, etichette)
    tipo = lambda k: al.etichetta(etichette, k)["tipo"]
    storia, provati, proposte, riproposte, per_tipo = [], {}, set(), set(), {}
    for g in range(19):
        adesso, giorno = quando(g, 9), il(g)
        sbagliati_ieri = {t["esercizio"] for t in al.tentativi(storia, adesso)
                          if t["giorno"] == giorno - timedelta(1) and not t["riuscito"]}
        gia = al.allarga(al.visti(storia, cat), grafo)
        o = al.oggi(storia, cat, etichette, {}, adesso)
        voci, prossima = o["da_fare"], o["prossima_simulazione"]
        assert voci or giorno > al.ULTIMO_RIPASSO, giorno
        nuovi_oggi = {}
        for v in voci:
            k = (v["prova_id"], v["esercizio"])
            if v["frase"] == "Sbagliato ieri":
                assert k in sbagliati_ieri, (giorno, v)
            if v["ripasso_di"]:
                riproposte.add((v["ripasso_di"]["prova_id"], v["ripasso_di"]["esercizio"]))
            elif v["motivo"] in ("nuovo", "debole"):
                assert k not in gia, (giorno, v)
                nuovi_oggi[v["tipo"]] = nuovi_oggi.get(v["tipo"], 0) + 1
            assert v["prova_id"] not in al.SIGILLATE or v["prova_id"] in {x["prova_id"] for x in storia}
        assert all(n <= 2 for n in nuovi_oggi.values()), (giorno, nuovi_oggi)
        assert len(voci) <= 1 or sum(v["minuti"] for v in voci) <= al.MINUTI, giorno
        if prossima:
            assert not prossima["sigillata"] or giorno < al.APERTURA_SIGILLATE
            assert not prossima["sigillata"] or prossima["quando"] != "oggi"
            if prossima["quando"] == "oggi" and prossima["prova_id"] in al.SIGILLATE:
                assert giorno >= al.APERTURA_SIGILLATE
                proposte.add(prossima["prova_id"])
        oggi_fatte = []
        if prossima and prossima["quando"] == "oggi":
            ok = [e["id"] for e in cat[prossima["prova_id"]]["esercizi"] if caso.random() < bravura]
            oggi_fatte.append(sessione(cat, prossima["prova_id"], quando(g, 10), riusciti=ok))
        for v in voci:
            r = v["ripasso_di"]
            oggi_fatte.append(sessione(cat, v["prova_id"], quando(g, 15), v["esercizio"],
                                       (v["esercizio"],) if caso.random() < bravura else (),
                                       ripasso=r and (r["prova_id"], r["esercizio"])))
        for x in oggi_fatte:
            for e in x["esito"]["esercizi"]:
                t = tipo((x["prova_id"], e["id"]))
                provati.setdefault(t, g)
                per_tipo[t] = per_tipo.get(t, 0) + 1
        storia += oggi_fatte
    tardi = sorted(t for t, p in pesi.items() if p > 0.03 and provati.get(t, 99) >= 8)
    catene = al.catene(al.tentativi(storia, quando(18, 23)))
    aperte_presto = {t["catena"] for t in al.tentativi(storia, quando(18, 23))
                     if not t["riuscito"] and t["giorno"] < date(2027, 1, 5)}
    mai_riproposte = sorted(aperte_presto - riproposte)
    print(f"\nSTUDENTE {bravura}: {dict(sorted(per_tipo.items()))}; catene {len(catene)}, "
          f"aperte prima del 5 {len(aperte_presto)}, mai riproposte {len(mai_riproposte)}")
    assert not tardi, tardi
    assert proposte == set(al.SIGILLATE), proposte
    assert not mai_riproposte, mai_riproposte


def test_giornata_finita_e_numeri_italiani():
    cat = mini(ids=("func1", "func2", "func3", "func4"), massimo=19 / 6)
    # func3 e func4 di un altro tipo: il limite di 2 nuovi al giorno vale anche per gli anticipi
    etichette = {"P": {i: {"tipo": "liste", "minuti": 15, "breve": i, "difficolta": 1, "concetti": []}
                       for i in ("func3", "func4")}}
    fatte = [sessione(cat, "P", quando(0, 10), "func1", True), sessione(cat, "P", quando(0, 11), "func2", True)]
    o = al.oggi(fatte, cat, etichette, {}, quando(0, 20))
    assert o["minuti_oggi"] == 30 and o["da_fare"] and o["anticipare"] == []  # meno di 120 minuti
    for s in fatte:
        s["trascorso_s"] = 3600
    o = al.oggi(fatte, cat, etichette, {}, quando(0, 20))
    assert o["minuti_oggi"] == 120 and o["da_fare"] == [] and 1 <= len(o["anticipare"]) <= 3
    # a 120 minuti è finita anche con un arretrato, che diventa il primo degli anticipi
    scadute = [sessione(cat, "P", quando(-1), "func3"), *fatte]
    o = al.oggi(scadute, cat, etichette, {}, quando(0, 20))
    assert o["da_fare"] == [] and [v["motivo"] for v in o["anticipare"]][:1] == ["ripasso"]
    zoppe = [sessione(cat, "P", quando(0), "func1"), sessione(cat, "P", quando(0), "func2", True)]
    zoppe[0]["esito"]["esercizi"][0]["punti"] = 19 / 6 / 2
    frasi = [v["frase"] for v in al.oggi(zoppe, cat, {}, {}, quando(1))["da_fare"]]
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
    assert (errori["func1"]["proposta"], errori["func2"]["proposta"]) == ("logica", "lettura"), errori
    assert errori["func1"]["torna"] == "2026-12-24" and errori["func1"]["confermata"] is None
    r = c.put(f"{base}/func1", json={"classe": "logica"}).json()
    assert (r["confermata"], r["proposta"]) == ("logica", "logica")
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
    assert c.get(f"/api/prove/{FINTA}").json()["sigillata"] is True
    for corpo in ({}, {"esercizio": "func1"}):
        r = c.post("/api/sessioni", json={"prova_id": FINTA, **corpo})
        assert r.status_code == 409 and r.json()["codice"] == "sigillata", r.json()
    assert c.post("/api/sessioni", json={"prova_id": FINTA, "apri_sigillata": True}).status_code == 201
    c.adesso[0] = datetime(2027, 1, 2, 9, tzinfo=FUSO)
    r = c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": "func2"})
    assert r.json()["codice"] == "prova_in_corso"  # aperta non è più "sigillata"
    assert c.get(f"/api/prove/{FINTA}").json()["sigillata"] is False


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
