import shutil
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest

from conftest import PROVA
from simulatore import percorsi
from simulatore.sessioni import Errore, Sessioni


class Orologio:
    def __init__(self):
        self.t = datetime(2027, 1, 1, 9, tzinfo=timezone.utc)

    def __call__(self):
        return self.t

    def avanti(self, s):
        self.t += timedelta(seconds=s)


@pytest.fixture
def dati(cat, tmp_path, monkeypatch):
    for nome in ("catalogo.json", "punti.json"):
        shutil.copy(percorsi.DATI / nome, tmp_path / nome)
    monkeypatch.setattr(percorsi, "DATI", tmp_path.resolve())
    return tmp_path


def test_ripresa_e_tempo_fermo(dati):
    ora = Orologio()
    s = Sessioni(ora)
    sid = s.crea(PROVA)["id"]
    ora.avanti(5)
    s.battito(sid, "func1")
    s.salva(sid, "x = 1\n", 0)
    ora.avanti(3600)  # app chiusa
    s = Sessioni(ora)  # riavvio
    assert s.ottieni(sid)["codice"] == "x = 1\n"
    assert s.battito(sid, "func2")["trascorso_s"] == 5
    ora.avanti(90)
    assert s.battito(sid, "boh")["trascorso_s"] == 95
    v = s.ottieni(sid)
    assert v["tempi"]["func1"] == 5 and v["tempi"]["altro"] == 90 and v["tempi"]["func2"] == 0
    assert len(v["interruzioni"]) == 1 and v["stato"] == "in_corso"
    with pytest.raises(Errore) as e:
        s.crea(PROVA)
    assert e.value.stato_http == 409 and e.value.extra["sessione_id"] == sid


def test_conflitto_di_versione(dati):
    s = Sessioni(Orologio())
    sid = s.crea(PROVA)["id"]
    assert s.salva(sid, "a = 1\n", 0)["versione"] == 1
    assert s.salva(sid, "a = 1\n", 1)["versione"] == 1  # identico: nessuna versione nuova
    with pytest.raises(Errore) as e:
        s.salva(sid, "a = 2\n", 0)
    assert e.value.stato_http == 409
    assert (s.lavoro(sid) / "program.py").read_text() == "a = 1\n"


def test_consegna_a_tempo_scaduto(dati, soluzione):
    ora = Orologio()
    s = Sessioni(ora, durata_s=30)
    sid = s.crea(PROVA)["id"]
    s.salva(sid, soluzione(), 0)
    ora.avanti(60)
    assert s.battito(sid, "ex1") == {"trascorso_s": 30, "durata_s": 30, "stato": "consegnata", "versione": 1}
    v = s.ottieni(sid)
    assert v["scaduta"] and v["esito"]["totale"] == 32
    with pytest.raises(Errore):
        s.salva(sid, "altro", 1)


def test_doppia_consegna(dati, soluzione):
    ora = Orologio()
    s = Sessioni(ora)
    sid = s.crea(PROVA)["id"]
    s.salva(sid, soluzione(), 0)
    assert s.esegui(sid)["totale"] == 32 and s.ottieni(sid)["stato"] == "in_corso"
    prima = s.consegna(sid)
    ora.avanti(10)
    assert s.consegna(sid) == prima and prima["esito"]["totale"] == 32 and not prima["scaduta"]
    assert (s.cartella(sid) / "consegna" / "grade.csv").is_file()
    with pytest.raises(Errore):
        s.abbandona(sid)
    assert "output" not in s.elenco()[0]["esito"]


def test_voto_interrotto_si_recupera(dati):
    s = Sessioni(Orologio())
    sid = s.crea(PROVA)["id"]
    s._chiudi(sid)  # server morto tra consegna e voto
    assert Sessioni(Orologio()).ottieni(sid)["esito"]["dati_mancanti"] is True


def test_modifica_dal_terminale_non_si_perde(dati):
    s = Sessioni(Orologio())
    sid = s.crea(PROVA)["id"]
    v = s.salva(sid, "x = 1\n", 0)["versione"]
    file = s.lavoro(sid) / "program.py"
    file.write_bytes(b"x = 2\n")
    with pytest.raises(Errore) as e:  # la pagina non sa ancora nulla
        s.salva(sid, "x = 3\n", v)
    assert e.value.codice == "versione_vecchia" and s.ottieni(sid)["codice"] == "x = 2\n"
    assert file.read_text() == "x = 2\n"
    file.write_bytes(b"x = 4\n")
    assert s.battito(sid, None)["versione"] == v + 2 and s.codice(sid) == "x = 4\n"
    file.write_text("")  # svuotato per sbaglio
    assert s.battito(sid, None)["versione"] == v + 2
    assert s.salva(sid, "x = 4\n", 0)["versione"] == v + 2  # stesso testo: niente conflitto
    file.write_bytes(b"x = 5\n")
    s.consegna(sid)
    assert s.codice(sid) == "x = 5\n"


def test_interrompi(dati):
    s = Sessioni(Orologio())
    sid = s.crea(PROVA)["id"]
    s.salva(sid, "while True:\n    pass\n", 0)
    assert s.interrompi(sid) == {"interrotto": False}
    threading.Timer(1, s.interrompi, [sid]).start()
    inizio = time.monotonic()
    with pytest.raises(Errore) as e:
        s.esegui(sid)
    assert e.value.codice == "interrotto" and time.monotonic() - inizio < 5
