import json
import os
import re
import shutil
import subprocess
import time

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from conftest import PROVA, non_windows
from simulatore import catalogo, percorsi, runner
from simulatore.server import crea_app
from test_catalogo import _righe, _stringhe, frammenti_soluzione

PORTA = 8765
BASE = f"http://127.0.0.1:{PORTA}"


@pytest.fixture
def ambiente(cat, tmp_path, monkeypatch):
    for nome in ("catalogo.json", "punti.json"):
        shutil.copy(percorsi.DATI / nome, tmp_path / nome)
    monkeypatch.setattr(percorsi, "DATI", tmp_path.resolve())
    with TestClient(crea_app(PORTA), base_url=BASE) as client:
        client.get("/")  # prende il cookie
        yield client


def test_guardia(ambiente):
    c = ambiente
    assert c.get("/api/prove").status_code == 200
    assert c.get("/api/prove", headers={"host": "evil.example"}).status_code == 403
    assert c.get("/", headers={"host": "evil.example"}).status_code == 403
    assert c.get("/api/prove", headers={"origin": "http://evil.example"}).status_code == 403
    assert c.get("/api/prove", headers={"origin": "http://127.0.0.1:9999"}).status_code == 403
    assert c.get("/api/prove", headers={"origin": f"http://localhost:{PORTA}"}).status_code == 200
    cookie = c.get("/").headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    c.cookies.clear()
    assert c.get("/api/prove").json()["codice"] == "cookie_mancante"
    with pytest.raises(WebSocketDisconnect):
        with c.websocket_connect(f"ws://127.0.0.1:{PORTA}/api/sessioni/x/terminale") as ws:
            ws.receive_bytes()


def test_api_e_nessuno_spoiler(ambiente, cat):
    c = ambiente
    risposte = [c.get("/api/prove").json()]
    assert "testo" not in risposte[0][0]["esercizi"][0]
    risposte += [c.get(f"/api/prove/{p}").json() for p in cat]
    r = c.post("/api/sessioni", json={"prova_id": PROVA})
    assert r.status_code == 201
    sid = r.json()["id"]
    base = f"/api/sessioni/{sid}"
    assert c.post("/api/sessioni", json={"prova_id": PROVA}).json()["sessione_id"] == sid
    codice = c.get(base).json()["codice"]
    assert c.put(base + "/codice", json={"codice": codice + "\n", "versione": 0}).json()["versione"] == 1
    assert c.put(base + "/codice", json={"codice": "y", "versione": 0}).status_code == 409
    assert c.put(base + "/codice", json={"codice": 3, "versione": 1}).status_code == 400
    assert c.post(base + "/battito", content=b"non json").status_code == 400
    assert c.post(base + "/battito", json={"esercizio": "func1"}).json()["stato"] == "in_corso"
    risposte += [c.get(base).json(), c.post(base + "/esegui").json(), c.get(base + "/file").json(),
                 c.post(base + "/consegna").json(), c.get("/api/sessioni").json()]
    assert c.get("/api/sessioni/nonesiste").status_code == 404
    assert c.get("/api/prove/nonesiste").json()["codice"] == "prova_sconosciuta"
    tutte = set().union(*frammenti_soluzione().values())
    assert not len(tutte & _righe(_stringhe(risposte))), "righe di soluzione nelle risposte API"


@non_windows
def test_file_non_esce_da_lavoro(ambiente):
    c = ambiente
    sid = c.post("/api/sessioni", json={"prova_id": PROVA}).json()["id"]
    lavoro = percorsi.DATI / "sessioni" / sid / "lavoro"
    soluzione = catalogo.soluzioni(percorsi.sorgente(PROVA))[0]
    (lavoro / "link.py").symlink_to(soluzione)
    (lavoro / "cartella").symlink_to(percorsi.DATI)
    base = f"/api/sessioni/{sid}/file"
    assert c.get(base + "/program.py").status_code == 200
    for p in ("link.py", "cartella/catalogo.json", "..%2F..%2F..%2Ftoken", "%2Fetc%2Fhosts", "%00"):
        assert c.get(f"{base}/{p}").status_code == 404, p
    elenco = [f["percorso"] for f in c.get(base).json()]
    assert "program.py" in elenco and not any(p.startswith(("link", "cartella")) for p in elenco)
    shutil.rmtree(lavoro)
    lavoro.symlink_to(soluzione.parent)
    assert c.get(f"{base}/{soluzione.name}").status_code == 409


def leggi_fino(ws, segno, limite=60):
    testo, inizio = "", time.monotonic()
    while not re.search(segno, testo):
        assert time.monotonic() - inizio < limite, testo[-1000:]
        testo += ws.receive_bytes().decode("utf-8", errors="replace")
    return testo


def vivo(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


@non_windows
def test_terminale(ambiente, soluzione):
    c = ambiente
    sid = c.post("/api/sessioni", json={"prova_id": PROVA}).json()["id"]
    c.put(f"/api/sessioni/{sid}/codice", json={"codice": soluzione(), "versione": 0})
    cookie = f"sim_token={c.cookies['sim_token']}"
    segreto = catalogo.soluzioni(percorsi.sorgente(PROVA))[0]
    with c.websocket_connect(f"ws://127.0.0.1:{PORTA}/api/sessioni/{sid}/terminale",
                             headers={"cookie": cookie, "origin": BASE}) as ws:
        invia = lambda d: ws.send_text(json.dumps({"t": "i", "d": d}))
        ws.send_text(json.dumps({"t": "r", "c": 123, "r": 30}))
        ws.send_text("spazzatura")
        invia("python grade.py; python3 -V; echo FINE-$((1+1))\n")
        out = leggi_fino(ws, r"FINE-2")
        assert "Python 3.13" in out and re.search(r"Total score:.*32", out), out[-1500:]
        invia("stty size; echo DIM-$((1+1))\n")
        assert "30 123" in leggi_fino(ws, r"DIM-2")
        invia(f"cat '{segreto}' >/dev/null && echo LETTO-$((1+1)) || echo NEGATO-$((1+1))\n")
        assert ("NEGATO-2" if runner.MAC else "LETTO-2") in leggi_fino(ws, r"(NEGATO|LETTO)-2")
        invia("sleep 472 & echo PID $$ $! FINE\n")
        pids = [int(x) for x in re.search(r"PID (\d+) (\d+) FINE", leggi_fino(ws, r"PID \d+ \d+ FINE")).groups()]
        assert all(map(vivo, pids))
    for _ in range(50):
        if not any(map(vivo, pids)):
            break
        time.sleep(0.1)
    assert not any(map(vivo, pids))


@pytest.mark.skipif(not runner.WINDOWS, reason="PowerShell")
def test_terminale_windows(ambiente, soluzione):
    c = ambiente
    sid = c.post("/api/sessioni", json={"prova_id": PROVA}).json()["id"]
    c.put(f"/api/sessioni/{sid}/codice", json={"codice": soluzione(), "versione": 0})
    with c.websocket_connect(f"ws://127.0.0.1:{PORTA}/api/sessioni/{sid}/terminale",
                             headers={"cookie": f"sim_token={c.cookies['sim_token']}", "origin": BASE}) as ws:
        invia = lambda d: ws.send_text(json.dumps({"t": "i", "d": d}))
        ws.send_text(json.dumps({"t": "r", "c": 123, "r": 30}))
        invia('python grade.py; python -V; echo "FINE-$(1+1)"\r')
        out = leggi_fino(ws, r"FINE-2")
        assert "Python 3.13" in out and re.search(r"Total score:.*32", out), out[-1500:]
        invia('echo "DIM-$($Host.UI.RawUI.WindowSize.Width)-FINE"\r')
        assert "DIM-123-FINE" in leggi_fino(ws, r"DIM-\d+-FINE")
        invia('echo "PID $PID FINE"\r')
        pid = re.search(r"PID (\d+) FINE", leggi_fino(ws, r"PID \d+ FINE"))[1]
    time.sleep(1)
    assert pid not in subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
