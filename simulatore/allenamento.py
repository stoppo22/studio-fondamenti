"""Allenamento: errori, catene di ripasso, cosa fare oggi, previsione.

Funzioni pure: ricevono sessioni, catalogo, etichette e adesso. Niente database, niente orologio.
Una sessione è la vista di sessioni.py più `ripasso` ((prova_id, esercizio) o None); le date sono giorni locali
nel fuso di `adesso`. Un esercizio è la coppia (prova_id, esercizio).
"""

import ast
import math
import re
from datetime import date, datetime, timedelta

DATA_ESAME = date(2027, 1, 11)
ULTIMO_RIPASSO = date(2027, 1, 9)
APERTURA_SIGILLATE = date(2027, 1, 2)
SIGILLATE = ("2025-2026__2026-04-08-ALMZ", "2025-2026__2026-06-23", "2025-2026__2026-07-22")
CLASSI = ("logica", "caso_limite", "lettura", "tempo", "sintassi")
PASSI = (3, 7)          # giorni dopo il primo e il secondo tentativo pulito; dopo il terzo la catena è chiusa
MINUTI, VOCI, ANTICIPI = 120, 6, 3
RIPASSI, MINUTI_RIPASSI = 4, 80     # al giorno: resta spazio per il nuovo
MINUTI_VIGILIA = 60                 # il 10 solo ripassi
VISTO_INTERA_S, VISTO_ESERCIZIO_S = 300, 120
MASSIMO, SOGLIA = 32, 18
OGNI_GIORNI = 3         # fra una simulazione e l'altra
T80 = (3.078, 1.886, 1.638, 1.533, 1.476, 1.440, 1.415, 1.397, 1.383, 1.372, 1.363, 1.356, 1.350, 1.345, 1.341)
SENZA_ETICHETTA = {"tipo": "altro", "concetti": [], "difficolta": 2, "minuti": 15}


def pieno(e: dict) -> bool:
    """Riuscito: punti pieni anche con il voto severo."""
    return e["massimo"] > 0 and punti(e) >= e["massimo"] - 1e-6


def punti(e: dict) -> float:
    return e["punti"] if e.get("punti_severi") is None else e["punti_severi"]


def etichetta(etichette: dict, k: tuple) -> dict:
    return etichette.get(k[0], {}).get(k[1]) or {**SENZA_ETICHETTA, "breve": k[1]}


def _giorno(iso: str, adesso: datetime) -> date:
    return datetime.fromisoformat(iso).astimezone(adesso.tzinfo).date()


def _il(d: date, oggi: date) -> str:
    if d == oggi:
        return "oggi"
    if d == oggi - timedelta(1):
        return "ieri"
    return f"l'{d.day}" if d.day in (8, 11) else f"il {d.day}"


def _n(x: float) -> str:
    """Un numero come si scrive in italiano, al massimo un decimale."""
    return f"{round(x, 1):g}".replace(".", ",")


def sigillata(prova_id: str, giorno: date) -> bool:
    return prova_id in SIGILLATE and giorno < APERTURA_SIGILLATE


def minuti_oggi(sessioni: list, etichette: dict, adesso: datetime) -> int:
    """Di ogni sessione iniziata oggi il tempo impiegato; un esercizio consegnato vale almeno i minuti attesi."""
    totale = 0
    for s in sessioni:
        if _giorno(s["iniziata"], adesso) == adesso.date():
            attesi = etichetta(etichette, (s["prova_id"], s["esercizio"]))["minuti"] \
                if s["esercizio"] and s["stato"] == "consegnata" else 0
            totale += max(s["trascorso_s"] / 60, attesi)
    return round(totale)


def visti(sessioni: list, cat: dict) -> set:
    """Gli esercizi che lo studente ha davvero avuto davanti: aprire e chiudere subito non brucia niente."""
    res = set()
    for s in sessioni:
        soglia = VISTO_ESERCIZIO_S if s["esercizio"] else VISTO_INTERA_S
        tutti = s["stato"] == "consegnata" or s["trascorso_s"] >= soglia
        for k in ([(s["prova_id"], s["esercizio"])] if s["esercizio"] else esercizi_di(cat, s["prova_id"])):
            a = s["aiuti"].get(k[1], {})
            if tutti or a.get("livello", 0) > 0 or a.get("soluzione_vista"):
                res.add(k)
    return res


def stato_catene(sessioni: list, sessione: dict, esercizi: list, adesso: datetime) -> dict:
    """{esercizio: {torna, finito}} per quelli della sessione che hanno una catena."""
    tutte, res = catene(tentativi(sessioni, adesso)), {}
    for es in esercizi:
        if c := tutte.get(sessione.get("ripasso") or (sessione["prova_id"], es)):
            res[es] = {"torna": c["scadenza"] and c["scadenza"].isoformat(), "finito": not c["scadenza"]}
    return res


def esercizi_di(cat: dict, prova_id: str) -> list[tuple]:
    return [(prova_id, e["id"]) for e in cat.get(prova_id, {}).get("esercizi", [])]


def grafo_simili(cat: dict) -> dict:
    g = {}
    for pid, p in cat.items():
        for s in p.get("simili", []):
            for mio, suo in s["esercizi"]:
                g.setdefault((pid, mio), set()).add((s["prova_id"], suo))
                g.setdefault((s["prova_id"], suo), set()).add((pid, mio))
    return g


def allarga(insieme, grafo: dict) -> set:
    return set(insieme).union(*(grafo.get(k, ()) for k in insieme))


def _consegnate(sessioni: list) -> list:
    """Quelle che contano, dalla più vecchia. Senza dati anagrafici gli esercizi non sono stati valutati."""
    return sorted((s for s in sessioni if s["stato"] == "consegnata" and s["esito"]
                   and s["esito"].get("tipo") != "dati_mancanti"), key=lambda s: s["consegnata"])


# ---------------------------------------------------------------- tentativi e catene

def tentativi(sessioni: list, adesso: datetime) -> list[dict]:
    viste = {}  # (esercizio, giorno) -> primo istante in cui è stata aperta la soluzione
    for s in sessioni:
        for es, a in s["aiuti"].items():
            if quando := a.get("soluzione_vista"):
                chiave = (s["prova_id"], es), _giorno(quando, adesso)
                viste[chiave] = min(quando, viste.get(chiave, quando))
    res = []
    for s in _consegnate(sessioni):
        giorno = _giorno(s["consegnata"], adesso)
        for e in s["esito"]["esercizi"]:
            if s["esercizio"] and e["id"] != s["esercizio"]:
                continue
            k = (s["prova_id"], e["id"])
            vista = viste.get((k, giorno))
            # shortcut: il livello non ha l'ora, quindi conta anche un aiuto aperto dopo la consegna
            aiutato = bool(s["esercizio"]) and s["aiuti"].get(e["id"], {}).get("livello", 0) > 1
            res.append({"esercizio": k, "catena": s.get("ripasso") or k, "giorno": giorno, "sessione_id": s["id"],
                        "riuscito": pieno(e), "punti": punti(e), "massimo": e["massimo"],
                        "pulito": pieno(e) and not aiutato and not (vista and vista <= s["consegnata"])})
    return res


def catene(tent: list) -> dict:
    """{esercizio di partenza: {passo, scadenza | None se chiusa, ultimo, riuscito, esercizio, errori, ripresa}}.
    `esercizio` è l'ultimo provato (la variante sbagliata torna lei), `errori` quanti di fila su quello."""
    res, tornate = {}, set()
    for t in tent:
        c, giorno = res.get(t["catena"]), t["giorno"]
        domani = giorno + timedelta(1)
        if not t["riuscito"]:
            di_fila = c["errori"] + 1 if c and not c["riuscito"] and c["esercizio"] == t["esercizio"] else 1
            res[t["catena"]] = c = {"passo": 0, "errori": di_fila,
                                    "scadenza": giorno + timedelta(2 if di_fila >= 2 else 1)}
        elif not c or not c["scadenza"]:
            continue
        else:
            c["errori"] = 0
            if not t["pulito"]:
                c["scadenza"] = domani
            elif giorno >= c["scadenza"]:
                c["passo"] += 1
                c["scadenza"] = giorno + timedelta(PASSI[c["passo"] - 1]) if c["passo"] <= len(PASSI) else None
                if giorno >= ULTIMO_RIPASSO:
                    c["scadenza"] = None  # non c'è più un giorno in cui rimetterlo
        if c["scadenza"]:  # niente oltre il 9; solo ciò che è andato storto il 9 torna il 10
            c["scadenza"] = None if giorno > ULTIMO_RIPASSO else \
                min(c["scadenza"], domani if giorno == ULTIMO_RIPASSO else ULTIMO_RIPASSO)
        c.update(ultimo=giorno, riuscito=t["riuscito"], esercizio=t["esercizio"],
                 ripresa=t["catena"] in tornate)  # già tornata almeno una volta dopo il primo errore
        tornate.add(t["catena"])
    return res


# ---------------------------------------------------------------- errori

NUMERICO = r"(un numero intero|un numero con la virgola)"
LETTURA = re.compile(
    rf"(?!.*{NUMERICO} invece di {NUMERICO})"  # fra numeri conta il valore: vedi _solo_scrittura
    r".*?((è|Hai) (None|un[ao]? [^'\"\[\{:]+?) invece di (None|un[ao]? )|serve return|manca un return|ritorna un oggetto"
    r"|ritorna None|non è stat[oa] creat|solo negli spazi|negli a capo|non è stat[oa] modificat"
    r"|non è un JSON|non è un PNG)", re.S)
NUMERO = re.compile(r"-?\d+(?:\.\d+)?")


def _banale(testo: str) -> str | None:
    """Come si chiama un argomento vuoto, None o di un solo elemento."""
    try:
        v = ast.literal_eval(testo)
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return "l'insieme vuoto" if testo == "set()" else None
    if v is None:
        return "None"
    if isinstance(v, (list, tuple, str, dict, set)) and len(v) <= 1:
        nome = {list: "la lista", tuple: "la tupla", str: "la stringa", dict: "il dizionario", set: "l'insieme"}[type(v)]
        if not v:
            return f"{nome} vuot{'o' if type(v) in (dict, set) else 'a'}"
        return "un solo elemento"
    return None


def _banali(c: dict) -> set:
    return {(a.get("nome"), n) for ch in c["chiamate"] for a in ch["argomenti"] if (n := _banale(a["valore"]["testo"]))}


def _arrotondati(a: str, b: str) -> bool:
    x, y = float(a), float(b)
    if x == y:
        return True
    if "." not in a or "." not in b:  # intero contro virgola con valore diverso: è un errore di calcolo
        return False
    cifre = min(len(a.split(".")[1]), len(b.split(".")[1]))
    return abs(x - y) < 1e-6 or round(x, cifre) == round(y, cifre)


def _solo_scrittura(c: dict) -> bool:
    """La prima differenza è di spazi, di virgolette intorno ai numeri o di arrotondamento: i valori ci sono."""
    p = next((p for p in c.get("parti", []) if not p["uguale"]), None)
    if not p or p["tipo"] != "righe":
        return False
    righe = [r for r in p["righe"] if r.get("stato") != "uguale"]
    mio, atteso = ("".join("".join(r[x] or "" for r in righe).split()) for x in ("mio", "atteso"))
    if not mio or not atteso:
        return False
    if mio == atteso:
        return p["mio_tipo"] == p["atteso_tipo"]
    senza = lambda t: t.replace("'", "").replace('"', "")
    if senza(mio) == senza(atteso):
        return bool(NUMERO.search(mio))
    a, b = NUMERO.findall(mio), NUMERO.findall(atteso)
    return bool(a) and len(a) == len(b) and NUMERO.sub("#", mio) == NUMERO.sub("#", atteso) \
        and all(map(_arrotondati, a, b))


def solo_costante(funzione) -> bool:
    """Il corpo ritorna un valore scritto a mano e nient'altro."""
    corpo = [n for n in funzione.body
             if not (isinstance(n, ast.Pass) or isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    if len(corpo) != 1 or not isinstance(corpo[0], ast.Return) or corpo[0].value is None:
        return False
    try:
        return ast.literal_eval(corpo[0].value) is not None
    except (ValueError, TypeError, SyntaxError):
        return False


def classifica(errore: dict | None, tipo_esito: str, test: list, scritta: bool, non_ricorsivo: bool, confronti,
               passati=lambda: [], costante: bool = False, tempo_usato: float = 0) -> tuple[str, bool, str]:
    """(classe, certa, perché). `confronti()` e `passati()` danno i Confronto dei primi test falliti e superati:
    si chiamano solo se servono. `tempo_usato` è la quota di tempo di una prova intera, 0 per un esercizio."""
    ok = sum(t["stato"] == "ok" for t in test)
    conta = f"Passano {ok} test su {len(test)}"
    if tipo_esito == "errore_import" and errore:
        riga = f" alla riga {errore['riga']}" if errore.get("riga") else ""
        return "sintassi", True, f"Il programma non parte: {errore['tipo']}{riga}."
    if not scritta:
        if tempo_usato >= 0.8:
            return "tempo", False, "Non l'hai scritta: ti è mancato il tempo?"
        return "logica", False, "Non l'hai scritta."
    if costante:
        return "logica", False, "Non è finita: ritorna sempre lo stesso valore."
    if any(t["stato"] == "timeout" for t in test):
        return "logica", False, "Il codice non termina: controlla il ciclo o il caso base."
    visti_ = confronti()
    sbagliati = [c for c in visti_ if c["stato"] != "ok"]
    frase = sbagliati[0]["frase"] if sbagliati else "Il grader non accetta il risultato."
    if non_ricorsivo or any(c["stato"] == "non_ricorsivo" or LETTURA.match(c["frase"]) or _solo_scrittura(c)
                            for c in sbagliati):
        if non_ricorsivo:
            frase = next((c["frase"] for c in visti_ if c["stato"] == "non_ricorsivo"),
                         "Il grader non vede la ricorsione richiesta: all'esame vale zero.")
        return "lettura", False, f"{conta}. {frase}"
    # caso limite solo con la prova: ce l'hanno tutti i falliti e nessuno dei superati, nello stesso argomento
    if ok and sbagliati and len(sbagliati) == len(test) - ok and all(map(_banali, sbagliati)):
        anche = set().union(*map(_banali, passati()))
        propri = [_banali(c) - anche for c in sbagliati]
        if all(propri):
            quali = " o ".join(dict.fromkeys(sorted(p, key=str)[0][1] for p in propri))
            return "caso_limite", False, f"{conta}: falliscono quelli con {quali}."
    return "logica", False, f"{conta}. {frase}"


# ---------------------------------------------------------------- previsione

def previsione(sessioni: list, cat: dict, adesso: datetime) -> dict:
    grafo, voti = grafo_simili(cat), []
    for s in _consegnate(sessioni):
        pid = s["prova_id"]
        if s["esercizio"] or cat.get(pid, {}).get("tipo") == "generata":
            continue
        gia = allarga(visti([x for x in sessioni if x["iniziata"] < s["iniziata"]], cat), grafo)
        nuovi = [e for e in s["esito"]["esercizi"] if (pid, e["id"]) not in gia]
        # con meno di metà dei punti su esercizi nuovi il voto direbbe quanto ricorda, non quanto sa
        if (tot := sum(e["massimo"] for e in nuovi)) >= sum(e["massimo"] for e in s["esito"]["esercizi"]) / 2 > 0:
            voti.append((_giorno(s["consegnata"], adesso), pid, sum(map(punti, nuovi)) / tot * MASSIMO))
    base = {"massimo": MASSIMO, "soglia": SOGLIA,
            "punti": [{"data": d.isoformat(), "prova_id": p, "voto": _mezzi(v)} for d, p, v in voti]}
    if not voti:
        return {**base, "stato": "nessun_dato", "voto": None, "basso": None, "alto": None,
                "frase": "Fai una simulazione intera per avere una stima."}
    n, oggi = len(voti), adesso.date()
    pesi = [0.5 ** (max(0, (oggi - d).days) / 7) for d, _, _ in voti]
    media = sum(w * v for w, (_, _, v) in zip(pesi, voti)) / sum(pesi)
    if n < 3:  # la dispersione è un'ipotesi, non misurata: quantile normale
        s, t, stato = 7, 1.282, "pochi_dati"
    else:
        var = sum(w * (v - media) ** 2 for w, (_, _, v) in zip(pesi, voti)) / sum(pesi) * n / (n - 1)
        s, t, stato = max(4, math.sqrt(var)), T80[n - 2] if n - 2 < len(T80) else 1.282, "ok"
    mezzo = t * s * math.sqrt(1 + 1 / n)
    basso, alto = (_mezzi(min(MASSIMO, max(0, x))) for x in (media - mezzo, media + mezzo))
    if stato == "ok" and alto - basso >= 24:
        stato, frase = "pochi_dati", "Risultati troppo diversi fra loro: la stima dice ancora poco."
    elif stato == "ok":
        frase = f"Su {n} simulazioni: la prossima dovrebbe stare fra {_n(basso)} e {_n(alto)} punti su {MASSIMO}."
    else:
        frase = f"Stima molto incerta: {'manca 1 simulazione' if n == 2 else f'mancano {3 - n} simulazioni'}."
    return {**base, "stato": stato, "voto": _mezzi(media), "basso": basso, "alto": alto, "frase": frase}


def _mezzi(x: float) -> float:
    return round(x * 2) / 2


# ---------------------------------------------------------------- prossima simulazione

def prossima_simulazione(sessioni: list, cat: dict, adesso: datetime) -> dict | None:
    oggi = adesso.date()
    if oggi >= DATA_ESAME or any(s["stato"] == "in_corso" and not s["esercizio"] for s in sessioni):
        return None
    fatte = [s for s in sessioni if s["stato"] == "consegnata" and not s["esercizio"]]
    intere = [_giorno(s["consegnata"], adesso) for s in fatte]
    quando = max(oggi, max(intere) + timedelta(OGNI_GIORNI)) if intere else oggi
    gia = allarga(visti(sessioni, cat), grafo_simili(cat))

    def nuovi(p):  # quota dei punti su esercizi mai visti
        tot = sum(e["massimo"] for e in p["esercizi"])
        return sum(e["massimo"] for e in p["esercizi"] if (p["id"], e["id"]) not in gia) / tot if tot else 0

    consegnate = {s["prova_id"] for s in fatte}
    nuove = sorted((p for pid, p in cat.items() if p["stato"] == "verificata" and p.get("formato_attuale")
                    and pid not in consegnate and nuovi(p) >= 0.75), key=lambda p: p["id"], reverse=True)
    nuove.sort(key=nuovi, reverse=True)
    normali = [p for p in nuove if p["id"] not in SIGILLATE]
    chiuse = [p for p in nuove if p["id"] in SIGILLATE]
    if chiuse and (quando >= APERTURA_SIGILLATE or not normali):
        limite = ULTIMO_RIPASSO - timedelta(OGNI_GIORNI * (len(chiuse) - 1))  # l'ultima entro il 9
        quando = max(oggi, APERTURA_SIGILLATE, min(quando, limite))
        scelta, frase = chiuse[0], "Una prova messa da parte per la fine, nel formato attuale."
    elif normali:
        scelta = normali[0]
        frase = "Una simulazione ogni 3 giorni." if intere else "La prima simulazione: serve a sapere da dove parti."
    else:
        return None
    if quando > ULTIMO_RIPASSO:
        return None
    return {"prova_id": scelta["id"], "quando": "oggi" if quando == oggi else quando.isoformat(),
            "sigillata": sigillata(scelta["id"], oggi), "frase": frase}


# ---------------------------------------------------------------- oggi

def _usabili(cat: dict) -> list[tuple]:
    return [(pid, e["id"]) for pid, p in cat.items() if p["stato"] in ("verificata", "parziale")
            for e in p["esercizi"] if e["verificato"]]


def _primi(tent: list) -> list:
    """Il primo tentativo di ogni esercizio: rifare lo stesso non fa sembrare imparato il tipo."""
    res = {}
    for t in tent:
        res.setdefault(t["esercizio"], t)
    return list(res.values())


def da_fare(sessioni: list, cat: dict, etichette: dict, adesso: datetime) -> tuple[list[dict], list[dict]]:
    """(cosa fare oggi, cosa anticipare). La prima riempie ciò che resta di 120 minuti; arrivati a 120 è vuota."""
    oggi, grafo = adesso.date(), grafo_simili(cat)
    if oggi >= DATA_ESAME:
        return [], []
    vigilia = oggi > ULTIMO_RIPASSO
    fatti = minuti_oggi(sessioni, etichette, adesso)
    resto = (MINUTI_VIGILIA if vigilia else MINUTI) - fatti
    finita = resto <= 0
    tent = tentativi(sessioni, adesso)
    tutti = _usabili(cat)
    et = lambda k: etichetta(etichette, k)
    generata = lambda k: cat[k[0]].get("tipo") == "generata"
    attuale = lambda k: bool(cat[k[0]].get("formato_attuale"))

    aperte = {(s["prova_id"], s["esercizio"]): s for s in sessioni if s["stato"] == "in_corso" and s["esercizio"]}
    davanti = visti(sessioni, cat)
    viste = allarga(davanti - set(aperte), grafo)  # ciò che è aperto si può ancora proporre
    # mai: le sigillate non ancora affrontate, la prova intera in corso, quella consigliata a breve
    bloccate = {p for p in SIGILLATE if not any(k[0] == p for k in davanti)}
    bloccate |= {s["prova_id"] for s in sessioni if s["stato"] == "in_corso" and not s["esercizio"]}
    if prossima := prossima_simulazione(sessioni, cat, adesso):
        bloccate.add(prossima["prova_id"])
    vietati = allarga({k for p in bloccate for k in esercizi_di(cat, p)}, grafo)

    voci, usati, totale = [], set(), 0
    quante, spazio = (ANTICIPI, float("inf")) if finita else (VOCI, resto)

    def entra(minuti) -> bool:  # almeno una voce, poi solo ciò che ci sta
        return len(voci) < quante and (not voci or totale + minuti <= spazio)

    def aggiungi(k, motivo, frase, catena=None) -> bool:
        nonlocal totale
        e = et(k)
        if k in usati or k in vietati or not entra(e["minuti"]):
            return False
        usati.update(allarga({k}, grafo))
        totale += e["minuti"]
        s = aperte.get(k)
        voci.append({"prova_id": k[0], "esercizio": k[1], "breve": e["breve"], "tipo": e["tipo"],
                     "difficolta": e["difficolta"], "minuti": e["minuti"], "motivo": motivo, "frase": frase,
                     "generata": generata(k), "sessione_id": s and s["id"],
                     "ripasso_di": catena and {"prova_id": catena[0], "esercizio": catena[1]}})
        return True

    def variante(radice):
        e = et(radice)
        aperta = next((k for k, s in aperte.items() if s.get("ripasso") == radice and k not in vietati), None)
        if aperta:
            return aperta
        liberi = [k for k in tutti if k not in viste and k not in vietati and k not in usati
                  and et(k)["tipo"] == e["tipo"]]
        comuni = lambda k: len(set(et(k)["concetti"]) & set(e["concetti"]))
        vicina = lambda k: (-comuni(k), abs(et(k)["difficolta"] - e["difficolta"]), attuale(k))
        create = [k for k in liberi if generata(k) and e["concetti"][:1] and e["concetti"][0] in et(k)["concetti"]]
        veri = [k for k in liberi if not generata(k)]
        for gruppo in (create, veri):
            if gruppo:
                return min(sorted(gruppo, reverse=True), key=vicina)
        return radice

    # 1. ripassi: quelli che rendono di più al minuto, al massimo 4 e 80 minuti contando i già fatti oggi
    prima = catene([t for t in tent if t["giorno"] < oggi])
    ripetuti = [t for t in tent if t["giorno"] == oggi and t["catena"] in prima]
    n_ripassi, min_ripassi = len(ripetuti), sum(et(t["esercizio"])["minuti"] for t in ripetuti)
    punti_di = lambda k: next((e["massimo"] for e in cat[k[0]]["esercizi"] if e["id"] == k[1]), 0)

    def ripasso(radice, c) -> None:
        nonlocal n_ripassi, min_ripassi
        k = c["esercizio"] if not c["passo"] and c["esercizio"] in tutti else \
            radice if not c["passo"] else variante(radice)
        minuti = et(k)["minuti"]
        if not finita and (n_ripassi >= RIPASSI or n_ripassi and min_ripassi + minuti > MINUTI_RIPASSI):
            return
        quando = _il(c["ultimo"], oggi)
        if not c["riuscito"]:
            motivo, frase = "ripasso", f"Sbagliato {quando}"
            if c["errori"] >= 2:
                frase = f"Sbagliato {c['errori']} volte: riguarda la soluzione, poi rifallo"
        elif k == radice or k == c["esercizio"]:
            motivo, frase = "ripasso", f"Riuscito {quando}: rifallo da solo"
        else:
            motivo, frase = "variante", f"Riuscito {quando}: ora una variante"
        if aggiungi(k, motivo, frase, radice):
            n_ripassi, min_ripassi = n_ripassi + 1, min_ripassi + minuti

    tutte = {k: c for k, c in catene(tent).items() if k in tutti and c["scadenza"]}
    # chi aspetta da 3 giorni senza essere mai tornata passa avanti: per solo valore non tornerebbe più
    ordine = lambda x: (not x[1]["ripresa"] and (oggi - x[1]["scadenza"]).days >= 3, punti_di(x[0]) * (1 + min((oggi - x[1]["scadenza"]).days, 3)) / et(x[0])["minuti"],
                        oggi - x[1]["scadenza"])
    for radice, c in sorted(((k, c) for k, c in tutte.items() if c["scadenza"] <= oggi), key=ordine, reverse=True):
        ripasso(radice, c)
    if vigilia:
        return ([], []) if finita else (voci, [])

    # 2. esercizi mai visti, per bisogno: quanto pesa il tipo, quanto ci perdi, quanto l'hai appena fatto
    peso = pesi(cat, etichette)
    conto = {}
    for t in _primi(tent):
        x = conto.setdefault(et(t["esercizio"])["tipo"], [0, 0])
        x[0], x[1] = x[0] + t["punti"], x[1] + t["massimo"]
    volte, di_oggi = {}, {}
    for t in tent:
        eta, tipo = (oggi - t["giorno"]).days, et(t["esercizio"])["tipo"]
        if 0 <= eta <= 3:
            volte[tipo] = volte.get(tipo, 0) + (1 if eta == 0 else 0.5)
        if eta == 0 and t["catena"] not in prima:
            di_oggi[tipo] = di_oggi.get(tipo, 0) + 1
    for v in voci:
        volte[v["tipo"]] = volte.get(v["tipo"], 0) + 1

    def bisogno(tipo):
        p, m = conto.get(tipo, (0, 0))
        return peso.get(tipo, 0) * (m - p + 3) / (m + 6) / (1 + volte.get(tipo, 0))

    def nuovo(tipo):
        if di_oggi.get(tipo, 0) >= 2:
            return None
        liberi = [k for k in tutti if et(k)["tipo"] == tipo and not generata(k) and k not in viste
                  and k not in vietati and k not in usati and entra(et(k)["minuti"])]
        p, m = conto.get(tipo, (0, 0))
        if m and p / m < 0.4 and (semplici := [k for k in liberi if et(k)["difficolta"] <= 2]):
            liberi = semplici
        # prima ciò che è già aperto, poi fuori dal formato attuale (tenuto per le simulazioni), poi i più recenti
        return min(sorted(liberi, reverse=True), key=lambda k: (k not in aperte, attuale(k)), default=None)

    scelti = 0
    while len(voci) < quante:
        candidati = {t: k for t in sorted({et(k)["tipo"] for k in tutti}) if (k := nuovo(t))}
        if not candidati:
            break
        provati = set(conto) | {v["tipo"] for v in voci}
        mai = [t for t in candidati if t not in provati]
        gruppo = mai if mai and (scelti % 2 == 0 or len(mai) == len(candidati)) else \
            [t for t in candidati if t in provati]
        tipo = max(gruppo, key=bisogno)
        p, m = conto.get(tipo, (0, 0))
        if tipo not in provati:
            motivo, frase = "nuovo", f"Non hai ancora provato {tipo}"
        elif m and (m - p) / m >= 0.15:
            motivo, frase = "debole", f"{tipo.capitalize()}: {_n(p)} punti su {_n(m)}"
        else:
            motivo, frase = "nuovo", f"Mantieni {tipo}"
        aggiungi(candidati[tipo], motivo, frase)
        scelti += 1
        volte[tipo], di_oggi[tipo] = volte.get(tipo, 0) + 1, di_oggi.get(tipo, 0) + 1

    if finita:
        for radice, c in sorted(((k, c) for k, c in tutte.items() if c["scadenza"] > oggi),
                                key=lambda x: x[1]["scadenza"]):
            ripasso(radice, c)
        return [], voci

    # 3. se non c'è altro, non si resta a mani vuote
    if not voci:
        liberi = [k for k in tutti if k not in vietati
                  and (k in viste or di_oggi.get(et(k)["tipo"], 0) < 2)]
        for k in sorted(liberi, key=lambda k: (k in viste, attuale(k), k)):
            tipo = et(k)["tipo"]
            aggiungi(k, *(("ripasso", f"Un ripasso in più: {tipo}") if k in viste else
                          ("nuovo", f"Uno mai visto: {tipo}")))
    return voci, []


def pesi(cat: dict, etichette: dict) -> dict:
    """Quota dei punti di ogni tipo nelle prove 2025-26."""
    res = {}
    for pid, p in cat.items():
        if p.get("anno") == "2025-2026" and p["stato"] in ("verificata", "parziale"):
            for e in p["esercizi"]:
                tipo = etichetta(etichette, (pid, e["id"]))["tipo"]
                res[tipo] = res.get(tipo, 0) + e["massimo"]
    totale = sum(res.values())
    return {t: v / totale for t, v in res.items()} if totale else {}


def tipi(sessioni: list, cat: dict, etichette: dict, adesso: datetime) -> list[dict]:
    peso = pesi(cat, etichette)
    res = {etichetta(etichette, k)["tipo"]: {"punti": 0, "massimo": 0, "tentati": 0, "m": [], "attesi": []}
           for k in _usabili(cat)}
    per_id = {s["id"]: s for s in sessioni}
    tent = tentativi(sessioni, adesso)
    primi = {id(t) for t in _primi(tent)}
    for t in tent:
        e = etichetta(etichette, t["esercizio"])
        x = res.setdefault(e["tipo"], {"punti": 0, "massimo": 0, "tentati": 0, "m": [], "attesi": []})
        if id(t) in primi:
            x["punti"], x["massimo"] = x["punti"] + t["punti"], x["massimo"] + t["massimo"]
            x["tentati"] += 1
        s = per_id[t["sessione_id"]]
        secondi = sum(s["tempi"].values()) if s["esercizio"] else s["tempi"].get(t["esercizio"][1], 0)
        if t["riuscito"] and secondi:
            x["m"].append(secondi / 60)
            x["attesi"].append(e["minuti"])
    media = lambda v: round(sum(v) / len(v)) if v else None
    return [{"tipo": t, "peso": round(peso.get(t, 0), 3), "punti": round(x["punti"], 2),
             "massimo": round(x["massimo"], 2), "tentati": x["tentati"], "minuti": media(x["m"]),
             "minuti_attesi": media(x["attesi"])}
            for t, x in sorted(res.items(), key=lambda v: (-peso.get(v[0], 0), v[0]))]


def oggi(sessioni: list, cat: dict, etichette: dict, errori: dict, adesso: datetime) -> dict:
    """`errori`: {(sessione_id, esercizio): {proposta, confermata}}."""
    giorno, tent = adesso.date(), tentativi(sessioni, adesso)
    aperte = [c["scadenza"] for c in catene(tent).values() if c["scadenza"]]
    calendario = [{"data": (giorno + timedelta(i)).isoformat(),
                   "ripassi": sum(max(s, giorno) == giorno + timedelta(i) for s in aperte)} for i in range(7)]
    classi, da_classificare = {}, []
    for t in reversed(tent):
        if t["riuscito"]:
            continue
        pid, es = t["esercizio"]
        riga = errori.get((t["sessione_id"], es), {})
        if classe := riga.get("confermata") or riga.get("proposta"):
            c = classi.setdefault(classe, {"classe": classe, "numero": 0, "punti_persi": 0})
            c["numero"], c["punti_persi"] = c["numero"] + 1, round(c["punti_persi"] + t["massimo"] - t["punti"], 2)
        if not riga.get("confermata"):
            da_classificare.append({"sessione_id": t["sessione_id"], "prova_id": pid, "esercizio": es,
                                    "breve": etichetta(etichette, t["esercizio"])["breve"],
                                    "proposta": riga.get("proposta")})
    voci, anticipare = da_fare(sessioni, cat, etichette, adesso)
    return {
        "data": giorno.isoformat(), "giorni": (DATA_ESAME - giorno).days,
        "simulazioni": sum(s["stato"] == "consegnata" and not s["esercizio"] for s in sessioni),
        "minuti_oggi": minuti_oggi(sessioni, etichette, adesso), "da_fare": voci, "anticipare": anticipare,
        "calendario": calendario,
        "prossima_simulazione": prossima_simulazione(sessioni, cat, adesso),
        "previsione": previsione(sessioni, cat, adesso), "tipi": tipi(sessioni, cat, etichette, adesso),
        "errori": sorted(classi.values(), key=lambda c: -c["punti_persi"]), "da_classificare": da_classificare,
    }
