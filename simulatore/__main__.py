import argparse
import sys
from pathlib import Path

from . import catalogo, percorsi, runner


def _importa(_):
    catalogo.scarica()
    cat = catalogo.importa()
    stati = [p["stato"] for p in cat.values()]
    print(", ".join(f"{stati.count(s)} {s}" for s in ("verificata", "parziale", "esclusa", "doppione")))
    print(f"Report: {percorsi.DATI / 'REPORT.md'}")


def _varianti(_):
    esiti = catalogo.verifica_varianti()
    for slug, motivo in esiti.items():
        print(f"{slug}: {motivo or 'verificata'}")
    print(f"{sum(m is None for m in esiti.values())} verificate su {len(esiti)}")
    if any(esiti.values()):
        sys.exit(1)


def _prove(_):
    for p in catalogo.carica().values():
        if p["stato"] == "verificata":
            print(f"{p['id']:45} {p['tipo']:12} {p['massimo']:4g} punti{'  formato attuale' if p['formato_attuale'] else ''}")


def _trova(prova_id):
    prova = catalogo.carica().get(prova_id)
    if not prova:
        sys.exit(f"Prova sconosciuta: {prova_id}. L'elenco: simulatore prove")
    return prova


def _apri(args):
    prova = _trova(args.id)
    if not prova["file_testo"]:
        sys.exit(f"Questa prova non si può aprire: {prova['motivo']}")
    cartella = percorsi.DATI / "palestra" / prova["id"]
    if cartella.exists():
        print("La cartella c'è già, il tuo lavoro non è stato toccato.")
    else:
        runner.copia_pulita(prova, cartella, None)
    print(f"Cartella: {cartella}\nAprila in VS Code, scrivi in program.py, poi:\n  simulatore vota '{cartella}'")


def _vota(args):
    cartella = Path(args.cartella).resolve()
    programma = cartella / "program.py"
    if not programma.is_file():
        sys.exit(f"In {cartella} non c'è program.py")
    prova = _trova(cartella.name)
    e = runner.valuta(prova, programma.read_text(encoding="utf-8-sig", errors="replace"))
    for t in e["test"]:
        if t["stato"] != "ok":
            primo = (t["messaggio"] or "").strip()
            print(f"- {t['nome']}: {t['stato']} {t['errore_tipo'] or ''}\n    " + primo[:600].replace("\n", "\n    "))
    print()
    for es in e["esercizi"]:
        print(f"{es['id']:8} {es['punti']:g} / {es['massimo']:g}")
    if e["errore"]:
        riga = f" (riga {e['errore']['riga']})" if e["errore"]["riga"] else ""
        print(f"\n{e['errore']['tipo']}{riga}: {e['errore']['messaggio']}")
    print(f"\nTotale: {e['totale']:g} / {e['massimo']:g}  {'SUPERATO' if e['superato'] else 'non superato'}"
          f"{'  (ricostruito: un test non terminava)' if e['ricostruito'] else ''}")
    if e["non_ricorsivi"]:
        print(f"Attenzione: {', '.join(e['non_ricorsivi'])} non è ricorsivo. All'esame: {e['totale_severo']:g}, non {e['totale']:g}.")


def _avvia(args):
    from . import server
    server.avvia(args.porta, args.no_browser)


def main():
    p = argparse.ArgumentParser(prog="simulatore", description="Simulatore d'esame di Fondamenti di Programmazione")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")
    p.set_defaults(fai=_avvia)
    sub = p.add_subparsers()
    sub.add_parser("importa", help="rifà catalogo e report").set_defaults(fai=_importa)
    sub.add_parser("varianti", help="controlla le varianti generate").set_defaults(fai=_varianti)
    sub.add_parser("prove", help="elenca le prove verificate").set_defaults(fai=_prove)
    a = sub.add_parser("apri", help="crea una cartella pronta per VS Code")
    a.add_argument("id")
    a.set_defaults(fai=_apri)
    v = sub.add_parser("vota", help="valuta il program.py di una palestra")
    v.add_argument("cartella")
    v.set_defaults(fai=_vota)
    args = p.parse_args()
    try:
        if args.fai is not _importa:
            catalogo.prepara()
        args.fai(args)
    except (FileNotFoundError, runner.SandboxAssente) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
