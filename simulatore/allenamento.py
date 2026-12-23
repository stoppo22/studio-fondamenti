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
MINUTI, TOLLERANZA, VOCI, ANTICIPI = 120, 130, 6, 3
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


def minuti_oggi(sessioni: list, adesso: datetime) -> int:
    return round(sum(s["trascorso_s"] for s in sessioni if _giorno(s["iniziata"], adesso) == adesso.date()) / 60)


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
    """{esercizio di partenza: {passo, scadenza | None se chiusa, ultimo, riuscito}}."""
    res = {}
    for t in tent:
        c, giorno = res.get(t["catena"]), t["giorno"]
        if not t["riuscito"]:
            res[t["catena"]] = c = {"passo": 0, "scadenza": giorno + timedelta(1)}
        elif not c or not c["scadenza"]:
            continue
        elif not t["pulito"]:
            c["scadenza"] = giorno + timedelta(1)
        elif giorno >= c["scadenza"]:
            c["passo"] += 1
            c["scadenza"] = giorno + timedelta(PASSI[c["passo"] - 1]) if c["passo"] <= len(PASSI) else None
            if giorno >= ULTIMO_RIPASSO:
                c["scadenza"] = None  # non c'è più un giorno in cui rimetterlo
        if c["scadenza"]:
            c["scadenza"] = min(c["scadenza"], ULTIMO_RIPASSO)
        c.update(ultimo=giorno, riuscito=t["riuscito"])
    return res


# ---------------------------------------------------------------- errori

LETTURA = re.compile(
    r"(è|Hai) (None|un[ao]? [^'\"\[\{:]+?) invece di (None|un[ao]? )|serve return|manca un return|ritorna un oggetto"
    r"|ritorna None|non è stat[oa] creat|solo negli spazi|negli a capo|non è stat[oa] modificat"
    r"|non è un JSON|non è un PNG")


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


def _solo_spazi(c: dict) -> bool:
    for p in c.get("parti", []):
        if not p["uguale"]:
            if p["tipo"] != "righe":
                return False
            lati = ["".join("".join(r[x] or "" for r in p["righe"]).split()) for x in ("mio", "atteso")]
            return bool(lati[0]) and lati[0] == lati[1] and p["mio_tipo"] == p["atteso_tipo"]
    return False


def classifica(errore: dict | None, tipo_esito: str, test: list, scritta: bool, non_ricorsivo: bool,
               confronti) -> tuple[str, bool, str]:
    """(classe, certa, perché). `confronti()` dà i Confronto dei primi test falliti: si chiama solo se serve."""
    passati, falliti = sum(t["stato"] == "ok" for t in test), [t for t in test if t["stato"] != "ok"]
    conta = f"Passano {passati} test su {len(test)}"
    if tipo_esito == "errore_import" and errore:
        riga = f" alla riga {errore['riga']}" if errore.get("riga") else ""
        return "sintassi", True, f"Il programma non parte: {errore['tipo']}{riga}."
    if any(t["stato"] == "timeout" for t in test):
        return "tempo", True, "Il codice non termina: un test è stato fermato."
    if not scritta:
        return "tempo", False, "Non l'hai scritta: ti è mancato il tempo?"
    visti = confronti()
    primo = next((c for c in visti if c["stato"] != "ok"), None)
    frase = primo["frase"] if primo else "Il grader non accetta il risultato."
    if non_ricorsivo or any(c["stato"] == "non_ricorsivo" or LETTURA.search(c["frase"]) or _solo_spazi(c)
                            for c in visti if c["stato"] != "ok"):
        if non_ricorsivo:
            frase = next((c["frase"] for c in visti if c["stato"] == "non_ricorsivo"),
                         "Il grader non vede la ricorsione richiesta: all'esame vale zero.")
        return "lettura", False, f"{conta}. {frase}"
    if passati and falliti:
        nomi = []
        for c in visti:
            trovati = [n for ch in c["chiamate"] for a in ch["argomenti"] if (n := _banale(a["valore"]["testo"]))]
            nomi.append(trovati[0] if trovati else None)
        if nomi and all(nomi) and len(visti) == len(falliti):
            quali = " o ".join(dict.fromkeys(nomi))
            return "caso_limite", False, f"{conta}: falliscono quelli con {quali}."
        if len(falliti) < passati:
            return "caso_limite", False, f"{conta}: la logica regge, sbaglia un caso particolare. {frase}"
    return "logica", False, f"{conta}. {frase}"


# ---------------------------------------------------------------- previsione

def previsione(sessioni: list, cat: dict, adesso: datetime) -> dict:
    grafo, provati, prove, voti = grafo_simili(cat), set(), set(), []
    for s in _consegnate(sessioni):
        pid = s["prova_id"]
        fatti = [(pid, e["id"]) for e in s["esito"]["esercizi"] if not s["esercizio"] or e["id"] == s["esercizio"]]
        if not s["esercizio"] and pid not in prove and cat.get(pid, {}).get("tipo") != "generata":
            gia = allarga(provati, grafo)
            nuovi = [e for e in s["esito"]["esercizi"] if (pid, e["id"]) not in gia]
            # con meno di metà dei punti su esercizi nuovi il voto direbbe quanto ricorda, non quanto sa
            if (tot := sum(e["massimo"] for e in nuovi)) >= sum(e["massimo"] for e in s["esito"]["esercizi"]) / 2 > 0:
                voti.append((_giorno(s["consegnata"], adesso), pid, sum(map(punti, nuovi)) / tot * MASSIMO))
        if not s["esercizio"]:
            prove.add(pid)
        provati.update(fatti)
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
    if any(s["stato"] == "in_corso" and not s["esercizio"] for s in sessioni):
        return None
    oggi = adesso.date()
    viste = {s["prova_id"] for s in sessioni}
    intere = [_giorno(s["consegnata"], adesso) for s in sessioni if s["stato"] == "consegnata" and not s["esercizio"]]
    quando = max(oggi, max(intere) + timedelta(OGNI_GIORNI)) if intere else oggi

    def comuni(p):
        return max((len(x["esercizi"]) for x in p.get("simili", []) if x["prova_id"] in viste), default=0)

    nuove = sorted((p for pid, p in cat.items() if p["stato"] == "verificata" and p.get("formato_attuale")
                    and pid not in viste and comuni(p) < 3), key=lambda p: p["id"], reverse=True)
    nuove.sort(key=comuni)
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
    if quando > max(oggi, ULTIMO_RIPASSO):
        return None
    return {"prova_id": scelta["id"], "quando": "oggi" if quando == oggi else quando.isoformat(),
            "sigillata": scelta["id"] in SIGILLATE, "frase": frase}


# ---------------------------------------------------------------- oggi

def _usabili(cat: dict) -> list[tuple]:
    return [(pid, e["id"]) for pid, p in cat.items() if p["stato"] in ("verificata", "parziale")
            for e in p["esercizi"] if e["verificato"]]


def da_fare(sessioni: list, cat: dict, etichette: dict, adesso: datetime) -> tuple[list[dict], list[dict]]:
    """(cosa fare oggi, cosa anticipare). La prima è vuota solo a giornata finita: niente di scaduto e 120 minuti fatti."""
    oggi, grafo = adesso.date(), grafo_simili(cat)
    tent = tentativi(sessioni, adesso)
    tutti = _usabili(cat)
    et = lambda k: etichetta(etichette, k)
    generata = lambda k: cat[k[0]].get("tipo") == "generata"
    attuale = lambda k: bool(cat[k[0]].get("formato_attuale"))
    di = lambda s: [(s["prova_id"], s["esercizio"])] if s["esercizio"] else esercizi_di(cat, s["prova_id"])

    aperte = {(s["prova_id"], s["esercizio"]): s for s in sessioni if s["stato"] == "in_corso" and s["esercizio"]}
    viste = allarga({k for s in sessioni if s["stato"] != "in_corso" for k in di(s)}, grafo)
    # mai: le sigillate non ancora affrontate, la prova intera in corso, quella consigliata a breve
    bloccate = {p for p in SIGILLATE if not any(s["prova_id"] == p for s in sessioni)}
    bloccate |= {s["prova_id"] for s in sessioni if s["stato"] == "in_corso" and not s["esercizio"]}
    if prossima := prossima_simulazione(sessioni, cat, adesso):
        bloccate.add(prossima["prova_id"])
    vietati = allarga({k for p in bloccate for k in esercizi_di(cat, p)}, grafo)

    voci, usati, totale, quante = [], set(), 0, VOCI

    def aggiungi(k, motivo, frase, catena=None) -> None:
        nonlocal totale
        e = et(k)
        if len(voci) >= quante or k in usati or (voci and totale + e["minuti"] > TOLLERANZA):
            return
        usati.update(allarga({k}, grafo))
        totale += e["minuti"]
        s = aperte.get(k)
        voci.append({"prova_id": k[0], "esercizio": k[1], "breve": e["breve"], "tipo": e["tipo"],
                     "difficolta": e["difficolta"], "minuti": e["minuti"], "motivo": motivo, "frase": frase,
                     "generata": generata(k), "sessione_id": s and s["id"],
                     "ripasso_di": catena and {"prova_id": catena[0], "esercizio": catena[1]}})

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

    # 1. ripassi scaduti: prima quelli con più punti e più ritardo
    valore = lambda x: next((e["massimo"] for e in cat[x[0][0]]["esercizi"] if e["id"] == x[0][1]), 0) \
        * (1 + (oggi - x[1]["scadenza"]).days)
    tutte = catene(tent)
    scadute = [(k, c) for k, c in tutte.items() if k in tutti and c["scadenza"] and c["scadenza"] <= oggi]
    def ripasso(radice, c):
        k = radice if not c["passo"] else variante(radice)
        if k in vietati:
            return
        quando = _il(c["ultimo"], oggi)
        if c["riuscito"]:
            motivo, frase = "variante", f"Riuscito {quando}: ora una variante"
            if k == radice:
                motivo, frase = "ripasso", f"Riuscito {quando}: rifallo da solo"
        else:
            motivo, frase = "ripasso", f"Sbagliato {quando}"
        aggiungi(k, motivo, frase, radice)

    for radice, c in sorted(scadute, key=valore, reverse=True):
        ripasso(radice, c)
    finita = not voci and minuti_oggi(sessioni, adesso) >= MINUTI
    if finita:
        quante = ANTICIPI  # prima il nuovo: un ripasso fatto in anticipo non avanza

    # 2. esercizi mai visti: il tipo in cui perdi di più, poi uno mai provato, e così via finché c'è tempo
    peso = pesi(cat, etichette)
    conto = {}
    for t in tent:
        x = conto.setdefault(et(t["esercizio"])["tipo"], [0, 0, 0])
        x[0], x[1], x[2] = x[0] + 1, x[1] + t["punti"], x[2] + t["massimo"]
    deboli = sorted((t for t, (n, p, m) in conto.items() if n >= 2 and m and p < m),
                    key=lambda t: (1 - conto[t][1] / conto[t][2]) * peso.get(t, 0), reverse=True)
    mai = sorted({et(k)["tipo"] for k in tutti} - set(conto), key=lambda t: (-peso.get(t, 0), t))

    def nuovo(tipo, escludi=viste):
        facile = tipo in conto and conto[tipo][2] and conto[tipo][1] / conto[tipo][2] < 0.4
        liberi = [k for k in tutti if et(k)["tipo"] == tipo and not generata(k) and k not in escludi
                  and k not in vietati and k not in usati]
        if facile and (semplici := [k for k in liberi if et(k)["difficolta"] <= 2]):
            liberi = semplici
        # le prove nel formato attuale si tengono per le simulazioni; poi le più recenti
        return min(sorted(liberi, reverse=True), key=attuale, default=None)

    def debole(tipo):
        if k := nuovo(tipo):
            _, p, m = conto[tipo]
            aggiungi(k, "debole", f"{tipo.capitalize()}: {_n(p)} punti su {_n(m)}")

    def mai_provato(tipo):
        if k := nuovo(tipo):
            aggiungi(k, "nuovo", f"Non hai ancora provato {tipo}")

    for i in range(max(len(deboli), len(mai))):
        if i < len(deboli):
            debole(deboli[i])
        if i < len(mai):
            mai_provato(mai[i])

    if finita:
        for radice, c in sorted(((k, c) for k, c in tutte.items() if k in tutti and c["scadenza"]
                                 and c["scadenza"] > oggi), key=lambda x: x[1]["scadenza"]):
            ripasso(radice, c)
        for k in sorted((k for k in tutti if k not in viste and k not in vietati), key=lambda k: (attuale(k), k)):
            aggiungi(k, "nuovo", f"Uno mai visto: {et(k)['tipo']}")
        return [], voci

    # 3. se non c'è altro, non si resta a mani vuote
    if not voci and oggi < DATA_ESAME:
        liberi = [k for k in tutti if k not in vietati]
        for k in sorted(liberi, key=lambda k: (k in viste, attuale(k), k)):
            aggiungi(k, "nuovo" if k not in viste else "ripasso", f"Un ripasso in più: {et(k)['tipo']}")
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
    for t in tentativi(sessioni, adesso):
        e = etichetta(etichette, t["esercizio"])
        x = res.setdefault(e["tipo"], {"punti": 0, "massimo": 0, "tentati": 0, "m": [], "attesi": []})
        x["punti"], x["massimo"], x["tentati"] = x["punti"] + t["punti"], x["massimo"] + t["massimo"], x["tentati"] + 1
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
        "minuti_oggi": minuti_oggi(sessioni, adesso), "da_fare": voci, "anticipare": anticipare,
        "calendario": calendario,
        "prossima_simulazione": prossima_simulazione(sessioni, cat, adesso),
        "previsione": previsione(sessioni, cat, adesso), "tipi": tipi(sessioni, cat, etichette, adesso),
        "errori": sorted(classi.values(), key=lambda c: -c["punti_persi"]), "da_classificare": da_classificare,
    }
