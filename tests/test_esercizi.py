"""Sessioni di esercizio, migrazione, soluzione, aiuti e permessi."""

import json
import logging
import shutil
import sqlite3
import time

import pytest
from starlette.testclient import TestClient

from conftest import FINTA, programma, solo_mac
from simulatore import percorsi, runner, soluzioni
from simulatore.server import crea_app
from simulatore.sessioni import Errore, Sessioni

BASE = "http://127.0.0.1:8765"
# lo schema com'era nella fase 1
SCHEMA_1 = """
CREATE TABLE sessione(id TEXT PRIMARY KEY, prova_id TEXT NOT NULL, stato TEXT NOT NULL, iniziata TEXT NOT NULL,
  consegnata TEXT, durata_s REAL NOT NULL, trascorso_s REAL NOT NULL DEFAULT 0, ultimo TEXT NOT NULL,
  tempi TEXT NOT NULL, interruzioni TEXT NOT NULL DEFAULT '[]', versione INTEGER NOT NULL DEFAULT 0,
  salvato_il TEXT, scaduta INTEGER NOT NULL DEFAULT 0, esito TEXT);
CREATE UNIQUE INDEX una_in_corso ON sessione(stato) WHERE stato = 'in_corso';
CREATE TABLE versione(sessione_id TEXT, n INTEGER, codice TEXT, istante TEXT, esercizio TEXT, PRIMARY KEY(sessione_id, n));
"""


@pytest.fixture
def api(finta):
    with TestClient(crea_app(8765), base_url=BASE) as client:
        client.get("/")
        yield client


def nuova(c, **corpo):
    r = c.post("/api/sessioni", json={"prova_id": FINTA, **corpo})
    assert r.status_code == 201, r.json()
    return r.json()


def scrivi(c, s, codice):
    r = c.put(f"/api/sessioni/{s['id']}/codice", json={"codice": codice, "versione": s["versione"]})
    assert r.status_code == 200


def codici(*risposte):
    return [(r.status_code, r.json().get("codice")) for r in risposte]


def test_migrazione(finta):
    db = sqlite3.connect(percorsi.DATI / "simulatore.db")
    db.executescript(SCHEMA_1)
    for sid, stato in (("vecchia", "consegnata"), ("aperta", "in_corso")):
        db.execute("INSERT INTO sessione(id, prova_id, stato, iniziata, durata_s, ultimo, tempi, esito) VALUES "
                   "(?, ?, ?, '2026-12-22T10:00:00.000Z', 10800, '2026-12-22T10:00:00.000Z', '{\"altro\": 7}', ?)",
                   (sid, FINTA, stato, '{"totale": 3}' if stato == "consegnata" else None))
        db.execute("INSERT INTO versione VALUES (?, 0, ?, '2026-12-22T10:00:00.000Z', NULL)", (sid, f"# {sid}"))
    db.commit()
    db.close()
    s = Sessioni()
    copia = sqlite3.connect(percorsi.DATI / "simulatore.db.prima-fase-2")
    assert "esercizio" not in [r[1] for r in copia.execute("PRAGMA table_info(sessione)")]
    assert copia.execute("SELECT count(*) FROM sessione").fetchone() == (2,)
    viste = {x["id"]: x for x in s.elenco()}
    assert viste["vecchia"]["esito"] == {"totale": 3, "versione": 0, "vincoli": [], "dati_mancanti": False} and viste["aperta"]["stato"] == "in_corso"
    assert viste["aperta"]["esercizio"] is None and viste["aperta"]["aiuti"] == {}
    assert viste["aperta"]["durata_s"] == 10800 and viste["aperta"]["tempi"] == {"altro": 7}
    assert s.codice("vecchia") == "# vecchia" and s.codice("aperta") == "# aperta"
    copia.close()
    Sessioni()  # riaprire non rifà la copia e non rompe nulla


def test_sessione_di_esercizio(api, finta):
    c = api
    e = nuova(c, esercizio="func1")
    assert (e["esercizio"], e["durata_s"], e["aiuti"]) == ("func1", None, {})
    assert c.post(f"/api/sessioni/{e['id']}/battito", json={"esercizio": "func1"}).json()["stato"] == "in_corso"
    doppia = c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": "func1"})
    assert codici(doppia) == [(409, "sessione_in_corso")] and doppia.json()["sessione_id"] == e["id"]
    altra = nuova(c, esercizio="ex1")  # un'altra coppia si può
    intera = nuova(c)
    assert codici(c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": "func2"}),
                  c.post("/api/sessioni", json={"prova_id": FINTA}),
                  c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": "func9"}),
                  c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": 3}),
                  ) == [(409, "prova_in_corso"), (409, "sessione_in_corso"), (422, "esercizio_non_usabile"),
                        (400, "richiesta_non_valida")]
    for s in (altra, intera):
        c.post(f"/api/sessioni/{s['id']}/abbandona")
    assert codici(c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": "func9"})) == [(422, "esercizio_non_usabile")]

    # si valuta solo il suo esercizio; dati anagrafici non richiesti
    scrivi(c, e, programma().replace('"Mario"', '"NOME"'))
    esito = c.post(f"/api/sessioni/{e['id']}/esegui").json()
    assert (esito["tipo"], esito["totale"], esito["massimo"], esito["superato"]) == ("ok", 1, 1, True)
    assert [x["id"] for x in esito["esercizi"]] == ["func1"] and [x["nome"] for x in esito["test"]] == ["test_func1_1"]
    consegnata = c.post(f"/api/sessioni/{e['id']}/consegna").json()
    assert consegnata["stato"] == "consegnata" and consegnata["esito"]["totale"] == 1

    ripresa = nuova(c, esercizio="func1", da=e["id"])
    assert "doppio" in c.get(f"/api/sessioni/{ripresa['id']}").json()["codice"]
    assert codici(c.post("/api/sessioni", json={"prova_id": FINTA, "da": ripresa["id"]})) == [(422, "da_non_usabile")]


def test_solo_con_errori(finta):
    e = runner.valuta(finta, "def func1(:\n", solo="func1")
    assert (e["tipo"], e["totale"], e["superato"]) == ("errore_import", 0, False)
    e = runner.valuta(finta, programma(func1="x = 1 / 0"), solo="ex1")
    assert e["tipo"] == "errore_import" and e["errore"]["tipo"] == "ZeroDivisionError"
    e = runner.valuta(finta, programma(func1="def func1(a):\n    while True:\n        pass"), solo="func1")
    assert e["tipo"] == "timeout" and e["test"][0]["stato"] == "timeout"


def test_permessi_durante_la_prova(api, finta, tmp_path, monkeypatch, caplog):
    c = api
    monkeypatch.setattr(soluzioni, "AIUTI", tmp_path / "aiuti")
    (tmp_path / "aiuti").mkdir()
    (tmp_path / "aiuti" / f"{FINTA}.json").write_text(json.dumps(
        {"func1": {"domanda": "D?", "idea": "I.", "schema": ["uno", "due"]}}))
    # una consegna precedente, poi la prova intera di nuovo aperta
    prima = nuova(c)
    c.post(f"/api/sessioni/{prima['id']}/consegna")
    esercizio = nuova(c, esercizio="func1")
    base, b_es = f"/api/sessioni/{prima['id']}", f"/api/sessioni/{esercizio['id']}"
    assert codici(c.get(f"{b_es}/soluzione/func1"), c.get(f"{base}/soluzione/func1")) == [(403, "soluzione_chiusa")] * 2
    assert c.get(f"{base}/soluzione/func2").status_code == 200  # nessuna sessione aperta su func2
    intera = nuova(c)
    b = f"/api/sessioni/{intera['id']}"
    for dove in (b, base, b_es):
        assert codici(c.get(f"{dove}/confronti/test_func1_1"), c.get(f"{dove}/passi/test_func1_1"),
                      c.get(f"{dove}/confronti/test_func1_1/atteso-0.png"), c.get(f"{dove}/aiuti/func1"),
                      c.post(f"{dove}/aiuti/func1", json={"livello": 1})) == [(403, "prova_in_corso")] * 5
        assert codici(c.get(f"{dove}/soluzione/func1")) == [(403, "soluzione_chiusa")]
    c.post(f"{b}/abbandona")
    assert codici(c.get(f"{b}/confronti/test_func1_1")) == [(403, "prova_in_corso")]  # abbandonata, non consegnata

    # aiuti a livelli
    assert c.get(f"{b_es}/aiuti/func1").json() == {"disponibili": True, "aperti": []}
    assert c.get(f"{b_es}/aiuti/func2").json() == {"disponibili": False, "aperti": []}
    assert codici(c.post(f"{b_es}/aiuti/func1", json={"livello": 2}), c.post(f"{b_es}/aiuti/func1", json={"livello": 9}),
                  c.post(f"{b_es}/aiuti/func2", json={"livello": 1}), c.get(f"{b_es}/aiuti/nulla"),
                  ) == [(409, "aiuto_prima"), (400, "richiesta_non_valida"), (404, "aiuti_assenti"),
                        (404, "esercizio_sconosciuto")]
    for n, testo in enumerate(("D?", "I.", "uno\ndue"), 1):
        assert c.post(f"{b_es}/aiuti/func1", json={"livello": n}).json() == {"livello": n, "testo": testo}
    assert c.get(f"{b_es}/aiuti/func1").json()["aperti"] == ["D?", "I.", "uno\ndue"]
    assert c.get(b_es).json()["aiuti"]["func1"] == {"livello": 3, "soluzione_vista": None}

    # confronti: ammessi sulla sessione di esercizio in corso, solo per i suoi test
    r = c.get(f"{b_es}/confronti/test_func1_1")
    assert r.status_code == 200 and r.json()["stato"] == "fallito"
    inizio = time.monotonic()
    assert c.get(f"{b_es}/confronti/test_func1_1").json() == r.json() and time.monotonic() - inizio < 0.1
    assert c.get(f"{b_es}/passi/test_func1_1").json()["fine"] == "ritorno"
    assert codici(c.get(f"{b_es}/confronti/test_func2_1"), c.get(f"{b_es}/passi/nulla"),
                  c.get(f"{b_es}/confronti/..%2F..")) [:2] == [(404, "test_sconosciuto")] * 2

    # la soluzione, dopo la consegna
    scrivi(c, esercizio, programma(func1="def func1(lista):\n    return []"))
    assert codici(c.get(f"{b_es}/soluzione/func1")) == [(403, "soluzione_chiusa")]
    c.post(f"{b_es}/consegna")
    with caplog.at_level(logging.DEBUG):
        r = c.get(f"{b_es}/soluzione/func1").json()
    # la funzione, ciò che usa, com'è scritta; nient'altro
    assert r["codice"].startswith("def func1(lista):") and "def doppio(x):" in r["codice"]
    assert "def func2" not in r["codice"] and "Mario" not in r["codice"] and r["altre"] == []
    assert "doppio(x) for" not in caplog.text
    assert c.get(b_es).json()["aiuti"]["func1"]["soluzione_vista"]
    for f in (percorsi.DATI / "sessioni").rglob("*"):
        if f.is_file():
            assert b"doppio" not in f.read_bytes(), f
    assert b"doppio" not in (percorsi.DATI / "catalogo.json").read_bytes()


def test_immagine_via_api(api, finta):
    c = api
    e = nuova(c, esercizio="func5")
    scrivi(c, e, programma(func5="def func5(out, w, h):\n    salva(out, [[(1, 2, 3)] * w] * h)"))
    base = f"/api/sessioni/{e['id']}/confronti/test_func5_1"
    r = c.get(base).json()
    png = c.get(r["parti"][0]["mio"]["url"])
    assert png.status_code == 200 and png.headers["content-type"] == "image/png"
    assert codici(c.get(f"{base}/confronto.json"), c.get(f"{base}/atteso-7.png")) == [(404, "file_non_trovato")] * 2


@solo_mac
def test_la_sandbox_non_legge_attesi_ne_aiuti(finta):
    codice = programma(func1="def func1(lista):\n    for p in ({!r}, {!r}):\n        try:\n            open(p).read()\n"
                             "            return 'letto'\n        except OSError:\n            pass\n    return [2, 4, 6]")
    (percorsi.DATI / "segreto").write_text("x")
    vero = percorsi.RADICE / "simulatore" / "aiuti"
    vero = next(iter(sorted(vero.glob("*.json"))), percorsi.DATI / "segreto")
    codice = codice.replace("{!r}, {!r}", f"{str(percorsi.DATI / 'segreto')!r}, {str(vero)!r}")
    assert runner.valuta(finta, codice, solo="func1")["totale"] == 1


def test_prova_gemella_chiusa_durante_la_prova(finta, monkeypatch):
    s = Sessioni()
    prima = s.crea(FINTA)["id"]
    s.consegna(prima)
    s.crea(FINTA)
    catalogo_vero = s._prova(FINTA)
    # la stessa prova in corso, ma con un altro nome e la somiglianza scritta solo da una parte
    s.db.execute("UPDATE sessione SET prova_id = 'gemella' WHERE stato = 'in_corso'")
    e = catalogo_vero["esercizi"][0]
    for simili, chiusa in ([], False), ([{"prova_id": FINTA}], True):
        finto = {FINTA: catalogo_vero, "gemella": {**catalogo_vero, "simili": simili}}
        monkeypatch.setattr("simulatore.catalogo.carica", lambda finto=finto: finto)
        assert bool(s._intera_in_corso(FINTA)) == chiusa
    for vietato in (lambda: s.soluzione(prima, e["id"]), lambda: s.aiuti(prima, e["id"]),
                    lambda: s.confronto(prima, e["test"][0]), lambda: s.crea(FINTA, e["id"])):
        with pytest.raises(Errore) as x:
            vietato()
        assert x.value.stato_http in (403, 409)


# ---------------------------------------------------------------- dopo il critico

def test_vincoli_e_dati_mancanti(finta):
    vuoto = percorsi.sorgente(FINTA) / "program.vuoto.py"
    vuoto.write_text('"""\n- risolvere almeno 7 esercizi di tipo func AND;\n- risolvere almeno 1 esercizio di tipo ex AND;\n"""\n'
                     + vuoto.read_text())
    e = runner.valuta(finta, programma())
    assert e["vincoli"] == [{"tipo": "func", "richiesti": 7, "risolti": 7}, {"tipo": "ex", "richiesti": 1, "risolti": 2}]
    assert e["superato"] and e["dati_mancanti"] is False
    e = runner.valuta(finta, programma(func1="def func1(lista):\n    return []"))
    assert e["vincoli"][0]["risolti"] == 6 and e["totale"] >= finta["soglia"] and not e["superato"]
    e = runner.valuta(finta, programma().replace('"Mario"', '"NOME"'))
    assert e["dati_mancanti"] and not e["superato"]
    e = runner.valuta(finta, programma(), solo="func1")
    assert (e["vincoli"], e["dati_mancanti"], e["superato"]) == ([], False, True)


def test_versioni_e_origine(api):
    c = api
    prima = nuova(c)
    scrivi(c, prima, programma(func1="def func1(lista):\n    return []",
                               func5="def func5(out, w, h):\n    salva(out, [[(1, 2, 3)] * w] * h)"))
    assert c.post(f"/api/sessioni/{prima['id']}/esegui").json()["versione"] == 1
    assert c.post(f"/api/sessioni/{prima['id']}/consegna").json()["esito"]["versione"] == 1
    base = f"/api/sessioni/{prima['id']}"

    e = nuova(c, esercizio="func1", origine=prima["id"])
    assert e["da"] == prima["id"] and "pass" in c.get(f"/api/sessioni/{e['id']}").json()["codice"]
    assert nuova(c, esercizio="func2", da=prima["id"])["da"] == prima["id"]
    assert codici(c.post("/api/sessioni", json={"prova_id": FINTA, "esercizio": "func3", "origine": e["id"]}),
                  ) == [(422, "da_non_usabile")]

    assert c.get(f"{base}/confronti/test_func1_1").json()["stato"] == "fallito"
    assert c.get(f"{base}/confronti/test_func1_1?versione=0").json()["frase"].startswith("La funzione non è ancora")
    assert c.get(f"{base}/passi/test_func1_1?versione=1").status_code == 200
    assert codici(c.get(f"{base}/confronti/test_func1_1?versione=9"), c.get(f"{base}/confronti/test_func1_1?versione=x"),
                  c.get(f"{base}/passi/test_func1_1?versione=9")) == [(404, "versione_sconosciuta")] * 3
    url = c.get(f"{base}/confronti/test_func5_1").json()["parti"][0]["mio"]["url"]
    assert url.endswith("?versione=1") and c.get(url).status_code == 200


def test_sys_exit_in_un_test(api):
    c = api
    s = nuova(c)
    scrivi(c, s, programma(func2="import sys\ndef func2(s):\n    sys.exit()"))
    esito = c.post(f"/api/sessioni/{s['id']}/consegna").json()["esito"]
    riga = esito["errore"]["riga"]
    assert riga and {t["stato"] for t in esito["test"][1:]} == {"non_eseguito"}
    for test in ("test_func2_1", "test_func3_1", "test_ex2_1"):
        r = c.get(f"/api/sessioni/{s['id']}/confronti/{test}").json()
        assert r["stato"] == "non_eseguito" and r["errore"]["riga"] == riga and "passa" not in r["frase"], r


def test_soluzione_della_prova_gemella(api, finta):
    c = api
    gemella = {**finta, "id": "9999__GEMELLA"}
    shutil.copytree(percorsi.ESAMI / "9999" / "FINTA", percorsi.ESAMI / "9999" / "GEMELLA")
    finta["simili"] = [{"prova_id": gemella["id"], "esercizi": [["func2", "func1"]]}]
    (percorsi.DATI / "catalogo.json").write_text(json.dumps({FINTA: finta, gemella["id"]: gemella}))
    prima = nuova(c)
    c.post(f"/api/sessioni/{prima['id']}/consegna")
    r = c.post("/api/sessioni", json={"prova_id": gemella["id"], "esercizio": "func1"})
    assert r.status_code == 201
    base = f"/api/sessioni/{prima['id']}/soluzione"
    assert codici(c.get(f"{base}/func2")) == [(403, "soluzione_chiusa")]
    assert c.get(f"{base}/func4").status_code == 200  # gli altri esercizi restano aperti


def test_sys_exit_all_import_ha_la_riga(finta):
    codice = programma() + "\nimport sys\nsys.exit()\n"
    riga = codice.rstrip().count("\n") + 1
    for solo in (None, "func1"):
        e = runner.valuta(finta, codice, solo=solo)
        assert e["errore"]["tipo"] == "SystemExit" and e["errore"]["riga"] == riga, (solo, e["errore"])
        assert all("uscita" not in t for t in e["test"])
