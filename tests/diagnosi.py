"""Perché una prova non è verificata: solo nomi dei test e messaggi, mai codice."""
import json, sys, time
sys.path.insert(0, ".")
from simulatore import catalogo, percorsi, runner
for p in json.loads((percorsi.DATI / "catalogo.json").read_text(encoding="utf-8")).values():
    if p["stato"] not in ("parziale", "esclusa") or "librerie" in p["motivo"] or "nessuna soluzione con cui" in p["motivo"]:
        continue
    print("==", p["id"], p["motivo"].encode("ascii", "replace").decode())
    for f in catalogo.soluzioni(percorsi.sorgente(p["id"])):
        a = time.monotonic()
        e = runner.valuta({**p, "debug_acceso": False}, catalogo.con_dati_fittizi(catalogo._leggi(f)))
        print("  soluzione:", e["tipo"], e["totale"], f"{time.monotonic() - a:.1f}s", str((e["errore"] or {}).get("messaggio"))[:200].encode("ascii", "replace").decode())
        for t in e["test"]:
            if t["stato"] != "ok":
                print("     ", t["nome"], t["stato"], str(t.get("messaggio"))[:300].encode("ascii", "replace").decode())
