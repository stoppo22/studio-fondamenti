"""L'app installata come la installa un collega: primo avvio, pagina, un esercizio dall'inizio alla fine.
Uso: python tests/prova_installata.py <comando simulatore>. Solo libreria standard."""

import http.cookiejar
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

PORTA = 8899
BASE = f"http://127.0.0.1:{PORTA}"
rete = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def chiedi(percorso, metodo="GET", corpo=None):
    r = urllib.request.Request(BASE + percorso, method=metodo, data=None if corpo is None else json.dumps(corpo).encode())
    with rete.open(r, timeout=120) as risposta:
        return risposta.headers.get_content_type(), risposta.read().decode()


def api(*a):
    return json.loads(chiedi(*a)[1])


inizio = time.monotonic()
app = subprocess.Popen([sys.argv[1], "--porta", str(PORTA), "--no-browser"])
try:
    while True:
        try:
            pagina = chiedi("/")[1]
            break
        except (urllib.error.URLError, ConnectionError):
            assert app.poll() is None, "l'app si è chiusa"
            assert time.monotonic() - inizio < 400, "l'app non risponde"
            time.sleep(1)
    print(f"pronta in {time.monotonic() - inizio:.0f} s")
    script = re.search(r'src="(/assets/[^"]+\.js)"', pagina)[1]
    assert chiedi(script)[0] == "text/javascript"

    prove = api("/api/prove")
    stati = [p["stato"] for p in prove if p["tipo"] != "generata"]
    generate = sum(p["tipo"] == "generata" for p in prove)
    print({s: stati.count(s) for s in set(stati)}, "generate:", generate)
    assert stati.count("verificata") == 47 and generate == 24
    assert api("/api/oggi") and "nuova" in api("/api/versione")

    prova = "2025-2026__2026-02-16-ALMZ"
    base = f"/api/sessioni/{api('/api/sessioni', 'POST', {'prova_id': prova, 'esercizio': 'func1'})['id']}"
    s = api(base)
    codice = s["codice"] + "\n\ndef func1(moves):\n    totale = 0\n    for m in moves:\n        totale += 1\n    return totale, 0\n"
    api(base + "/codice", "PUT", {"codice": codice, "versione": s["versione"]})
    esito = api(base + "/esegui", "POST", {})
    falliti = [t["nome"] for t in esito["test"] if t["stato"] == "fallito"]
    print("esito:", esito["tipo"], esito["totale"], "falliti:", falliti)
    assert esito["tipo"] == "ok" and falliti
    passi = api(f"{base}/passi/{falliti[0]}")
    confronto = api(f"{base}/confronti/{falliti[0]}")
    print("passo passo:", len(passi.get("passi") or passi.get("traccia", {}).get("passi", [])), "confronto:", str(confronto)[:80].encode("ascii", "replace").decode())
    assert api(base + "/consegna", "POST", {})["stato"] == "consegnata"
    print("TUTTO BENE")
finally:
    app.terminate()
    app.wait(20)
