import ast
import json
import re

from simulatore import catalogo, percorsi

AIUTI = percorsi.RADICE / "simulatore" / "aiuti"
VARIANTI = catalogo.varianti()
CATALOGO = {**json.loads((percorsi.RADICE / "dati" / "catalogo.json").read_text(encoding="utf-8")), **VARIANTI}
ESAMI = percorsi.RADICE / "materiale" / "PythonExercises" / "Esami"

SEGNI = re.compile(
    r"[=<>\[\]{}`#%\u2013\u2014!]|\w\(|\w\[|\.\w+\(|\w\.(append|sort|items|values|keys)\b|//|\*\*|\+="
    r"|\b(def|return|lambda|elif|range|enumerate|len)\b|\bfor \w+ in\b")
VALORI = re.compile(r"\[(?:[\d, \-\[\]]|'\w*')*\]")
LIBRERIA = re.compile(r"\b(sorted|strip|split|zip|join|abs|bin|ord)\b")
# nomi usati nelle soluzioni che sono anche normali parole italiane
ITALIANO = set("""altezza area chiave colonne colonna colore colori conta conteggio costo coppia coppie dizionario figura
figure insieme lista lunghezza larghezza livello massimo matrice minimo nero nome numeri numero parola parole pixel
posizione profondita punti punteggio resto riga righe risultato segno somma sinistra destra termine testo tipo totale
valore valori valide visti giuste foglie scambi stringa operatore destro file errore albero vocali percorso percorsi
segmenti comando carta carte stack risposta aperte col prima quanto quanti tutti elemento nuova iniziali consonanti
raccogli lunghezze cifre lettere iniziale criterio terna posizioni presenti arrivo figlio voti oltre mosse tetto""".split())


def carica():
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(AIUTI.glob("*.json"))}


def parole(testo):
    return set(re.findall(r"[^\W\d]\w*", testo))


def identificatori(prova_id):
    nomi = set()
    cartella = percorsi.VARIANTI / prova_id.removeprefix(percorsi.GENERATA) if prova_id in VARIANTI else ESAMI / prova_id.replace("__", "/")
    for f in [*cartella.glob("program*.py"), *cartella.glob("sbagliate/*.py")]:
        try:
            albero = ast.parse(f.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for n in ast.walk(albero):
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                nomi.add(n.name)
            elif isinstance(n, ast.arg):
                nomi.add(n.arg)
            elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                nomi.add(n.id)
    return {n for n in nomi if len(n) > 1}


def test_prove_formato_attuale_presenti():
    attese = {p for p, v in CATALOGO.items() if (v["formato_attuale"] or v["anno"] == "2025-2026") and v["stato"] == "verificata"}
    assert len(attese) == 29
    assert not attese - set(carica())


def test_varianti_verificate_presenti():
    assert VARIANTI
    assert not set(VARIANTI) - set(carica())


def test_livelli_e_lunghezze():
    errori = []
    for prova, aiuti in carica().items():
        attesi = {e["id"] for e in CATALOGO[prova]["esercizi"] if e["verificato"]}
        if set(aiuti) != attesi:
            errori.append(f"{prova}: esercizi diversi da quelli verificati")
        for es, a in aiuti.items():
            ok = (set(a) == {"domanda", "idea", "schema"}
                  and 0 < len(a["domanda"]) < 400 and 0 < len(a["idea"]) < 400
                  and 3 <= len(a["schema"]) <= 7 and all(0 < len(r) < 200 for r in a["schema"]))
            if not ok:
                errori.append(f"{prova} {es}: livelli o lunghezze")
    assert not errori, errori


def test_niente_codice_ne_nomi_della_soluzione():
    errori = []
    for prova, aiuti in carica().items():
        testi = {e["id"]: e["testo"] + " " + e["firma"] for e in CATALOGO[prova]["esercizi"]}
        nomi = identificatori(prova)
        for es, a in aiuti.items():
            testo = testi.get(es, "")
            noti = parole(testo)
            tutto = " ".join([a["domanda"], a["idea"], *a["schema"]])
            # valori d'esempio e tag citati non sono codice
            pulito = VALORI.sub("", tutto)
            for citato in re.findall(r"\[[^\]]*\]|'[^' ]+'", pulito):
                if citato.strip("'") in testo:
                    pulito = pulito.replace(citato, "")
            if SEGNI.search(pulito) or any("_" in p and p not in noti for p in parole(tutto)):
                errori.append(f"{prova} {es}: segno di codice")
            if LIBRERIA.search(a["domanda"]) and not LIBRERIA.search(testo):
                errori.append(f"{prova} {es}: funzione di libreria nella domanda")
            if (parole(tutto) & nomi) - noti - ITALIANO:
                errori.append(f"{prova} {es}: nome preso dalla soluzione")
    assert not errori, errori


def test_nessuna_frase_ripetuta():
    viste, errori = {}, []
    for prova, aiuti in carica().items():
        for es, a in aiuti.items():
            for blocco in [a["domanda"], a["idea"], *a["schema"]]:
                for frase in re.split(r"(?<=[.?])\s+", blocco):
                    chiave = frase.strip().lower()
                    dove = f"{prova} {es}"
                    if chiave in viste:
                        errori.append(f"{viste[chiave]} e {dove}")
                    viste[chiave] = dove
    assert not errori, errori
