"""Sessioni d'esame: tempo, salvataggi, ripresa, consegna."""

import json
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import uuid
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from . import allenamento, catalogo, confronto, passi, percorsi, runner, soluzioni

SOGLIA_INTERRUZIONE_S = 90
CODICE_MASSIMO = 1_000_000
SCHEMA = """
CREATE TABLE IF NOT EXISTS sessione(
  id TEXT PRIMARY KEY, prova_id TEXT NOT NULL, stato TEXT NOT NULL, iniziata TEXT NOT NULL,
  consegnata TEXT, durata_s REAL NOT NULL, trascorso_s REAL NOT NULL DEFAULT 0, ultimo TEXT NOT NULL,
  tempi TEXT NOT NULL, interruzioni TEXT NOT NULL DEFAULT '[]', versione INTEGER NOT NULL DEFAULT 0,
  salvato_il TEXT, scaduta INTEGER NOT NULL DEFAULT 0, esito TEXT,
  esercizio TEXT, aiuti TEXT NOT NULL DEFAULT '{}', da TEXT, ripasso TEXT);
CREATE TABLE IF NOT EXISTS versione(
  sessione_id TEXT, n INTEGER, codice TEXT, istante TEXT, esercizio TEXT, PRIMARY KEY(sessione_id, n));
CREATE TABLE IF NOT EXISTS errore(
  sessione_id TEXT, esercizio TEXT, proposta TEXT NOT NULL, certa INTEGER NOT NULL, perche TEXT NOT NULL,
  confermata TEXT, istante TEXT NOT NULL, PRIMARY KEY(sessione_id, esercizio));
"""
# al massimo una prova intera in corso, e una sessione per coppia prova+esercizio
INDICI = (
    "DROP INDEX IF EXISTS una_in_corso",
    "CREATE UNIQUE INDEX IF NOT EXISTS una_prova_in_corso ON sessione(stato) "
    "WHERE stato = 'in_corso' AND esercizio IS NULL",
    "CREATE UNIQUE INDEX IF NOT EXISTS un_esercizio_in_corso ON sessione(prova_id, esercizio) "
    "WHERE stato = 'in_corso' AND esercizio IS NOT NULL",
)


class Errore(Exception):
    def __init__(self, stato_http: int, codice: str, messaggio: str, **extra):
        super().__init__(messaggio)
        self.stato_http, self.codice, self.messaggio, self.extra = stato_http, codice, messaggio, extra


def _adesso():
    return datetime.now(timezone.utc)


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _da_iso(s: str) -> datetime:
    return datetime.fromisoformat(s)


class Sessioni:
    def __init__(self, orologio=_adesso, durata_s: float | None = None):
        self.orologio, self.durata_s = orologio, durata_s
        percorsi.DATI.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(percorsi.DATI / "simulatore.db", check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self._migra()
        self._lock_viste = defaultdict(threading.Lock)  # per file: due richieste uguali, un solo calcolo
        self._posti = threading.Semaphore(3)  # confronti e tracce insieme, al massimo
        self._db_lock = threading.RLock()
        self._voto_lock = threading.Lock()  # un voto di consegna alla volta
        self._ferme = {}  # sessione: evento che interrompe l'esecuzione in corso

    def _migra(self):
        """Database della fase 1: prima una copia, poi le colonne nuove."""
        if "esercizio" not in [c["name"] for c in self.db.execute("PRAGMA table_info(sessione)")]:
            file = percorsi.DATI / "simulatore.db"
            shutil.copy2(file, file.with_name(file.name + ".prima-fase-2"))
            self.db.execute("BEGIN")
            self.db.execute("ALTER TABLE sessione ADD COLUMN esercizio TEXT")
            self.db.execute("ALTER TABLE sessione ADD COLUMN aiuti TEXT NOT NULL DEFAULT '{}'")
            self.db.execute("COMMIT")
        colonne = [c["name"] for c in self.db.execute("PRAGMA table_info(sessione)")]
        for nuova in ("da", "ripasso"):
            if nuova not in colonne:
                self.db.execute(f"ALTER TABLE sessione ADD COLUMN {nuova} TEXT")
        for sql in INDICI:
            self.db.execute(sql)

    def _q(self, sql, *arg):
        with self._db_lock:
            return self.db.execute(sql, arg).fetchall()

    def _riga(self, sid):
        righe = self._q("SELECT * FROM sessione WHERE id = ?", sid)
        if not righe:
            raise Errore(404, "sessione_sconosciuta", "Questa sessione non esiste.")
        return righe[0]

    def _in_corso(self, sid):
        r = self._riga(sid)
        if r["stato"] != "in_corso":
            raise Errore(409, "sessione_chiusa", f"La sessione è già {r['stato']}.")
        return r

    def cartella(self, sid):
        self._riga(sid)  # l'id arriva dall'esterno: diventa un percorso solo se esiste
        return percorsi.DATI / "sessioni" / sid

    def _prova(self, prova_id):
        prova = catalogo.carica().get(prova_id)
        if not prova:
            raise Errore(404, "prova_sconosciuta", "Questa prova non esiste.")
        return prova

    def _vista(self, r) -> dict:
        return {
            "id": r["id"], "prova_id": r["prova_id"], "stato": r["stato"], "iniziata": r["iniziata"],
            "consegnata": r["consegnata"], "durata_s": self._durata(r), "trascorso_s": round(r["trascorso_s"]),
            "tempi": {k: round(v) for k, v in json.loads(r["tempi"]).items()},
            "interruzioni": json.loads(r["interruzioni"]), "versione": r["versione"], "salvato_il": r["salvato_il"],
            "scaduta": bool(r["scaduta"]), "esito": self._esito(r),
            "esercizio": r["esercizio"], "aiuti": json.loads(r["aiuti"]), "da": r["da"],
            "ripasso_di": r["ripasso"] and dict(zip(("prova_id", "esercizio"), json.loads(r["ripasso"]))),
        }

    @staticmethod
    def _esito(r):
        if not r["esito"]:
            return None
        esito = json.loads(r["esito"])  # quelli della fase 1 non hanno i campi nuovi
        return {"versione": r["versione"], "vincoli": [],
                "dati_mancanti": esito.get("tipo") == "dati_mancanti", **esito}

    @staticmethod
    def _durata(r):
        return None if r["esercizio"] else round(r["durata_s"])

    def codice(self, sid, versione: int | None = None) -> str:
        if versione is None:
            versione = self._riga(sid)["versione"]
        v = self._q("SELECT codice FROM versione WHERE sessione_id = ? AND n = ?", sid, versione)
        if not v:
            raise Errore(404, "versione_sconosciuta", "Questa versione del codice non esiste.")
        return v[0]["codice"]

    def _assorbi(self, sid):
        """Se program.py è stato cambiato dal terminale, quella modifica diventa una versione salvata."""
        with self._db_lock:
            r = self._riga(sid)
            file = self.cartella(sid) / "lavoro" / "program.py"
            if r["stato"] != "in_corso" or file.is_symlink() or not file.is_file() or file.stat().st_size > CODICE_MASSIMO:
                return r
            try:
                with open(file, encoding="utf-8", newline="") as f:
                    codice = f.read()
            except (OSError, UnicodeDecodeError):
                return r
            # un file svuotato per sbaglio (> program.py) non cancella il lavoro
            if codice.strip() and codice != self.codice(sid):
                self._nuova_versione(sid, r["versione"] + 1, codice, _iso(self.orologio()))
            return self._riga(sid)

    def _nuova_versione(self, sid, n, codice, istante):
        self.db.execute("BEGIN")
        try:
            self.db.execute("INSERT INTO versione VALUES (?, ?, ?, ?, NULL)", (sid, n, codice, istante))
            self.db.execute("UPDATE sessione SET versione = ?, salvato_il = ? WHERE id = ?", (n, istante, sid))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def ottieni(self, sid) -> dict:
        r = self._assorbi(sid)
        if r["stato"] == "consegnata" and not r["esito"]:  # voto interrotto da un riavvio
            self._vota(sid)
            r = self._riga(sid)
        return {**self._vista(r), "codice": self.codice(sid)}

    def elenco(self) -> list[dict]:
        res = [self._vista(r) for r in self._q("SELECT * FROM sessione ORDER BY iniziata DESC")]
        for s in res:
            if s["esito"]:
                s["esito"] = {k: v for k, v in s["esito"].items() if k not in ("output", "test")}
        return res

    def crea(self, prova_id: str, esercizio: str | None = None, da: str | None = None,
             origine: str | None = None, ripasso_di: dict | None = None, apri_sigillata: bool = False) -> dict:
        prova = self._prova(prova_id)
        if not apri_sigillata and allenamento.sigillata(prova_id, self.orologio().astimezone().date()):
            raise Errore(409, "sigillata", "Questa prova è messa da parte per le ultime simulazioni: si apre il "
                         "2 gennaio. Aprirla ora la toglie dalle prove mai viste.")
        if ripasso_di is not None:
            if not esercizio:
                raise Errore(400, "richiesta_non_valida", "Un ripasso riguarda un solo esercizio.")
            self._esercizio({"prova_id": ripasso_di["prova_id"]}, ripasso_di["esercizio"])
        if esercizio is None:
            if prova["stato"] != "verificata" or prova.get("tipo") == "generata":
                raise Errore(422, "prova_non_usabile", prova["motivo"] or "Questo esercizio si fa da solo.")
        elif prova["stato"] not in ("verificata", "parziale") or \
                not any(e["id"] == esercizio and e["verificato"] for e in prova["esercizi"]):
            raise Errore(422, "esercizio_non_usabile", "Questo esercizio non si può usare: non è stato verificato.")
        sid = uuid.uuid4().hex[:12]
        adesso = _iso(self.orologio())
        origine = da or (origine if esercizio else None)
        if origine:
            r = self._riga(origine)
            if r["stato"] != "consegnata" or r["prova_id"] != prova_id:
                raise Errore(422, "da_non_usabile", "Si riparte solo da una sessione consegnata della stessa prova.")
        codice = self.codice(da) if da else runner.testo_vuoto(prova)
        tempi = {**{e["id"]: 0 for e in prova["esercizi"]}, "altro": 0}
        durata = 0 if esercizio else self.durata_s or prova["durata_min"] * 60
        with self._db_lock:
            if esercizio:
                if aperta := self._intera_in_corso(prova_id):
                    raise Errore(409, "prova_in_corso", "Stai facendo una prova intera con questo esercizio: finiscila prima.",
                                 sessione_id=aperta[0]["id"])
                aperta = self._q("SELECT id FROM sessione WHERE stato = 'in_corso' AND prova_id = ? "
                                 "AND esercizio = ?", prova_id, esercizio)
            else:
                aperta = self._q("SELECT id FROM sessione WHERE stato = 'in_corso' AND esercizio IS NULL")
            if aperta:
                raise Errore(409, "sessione_in_corso", "C'è già una sessione in corso: consegnala o abbandonala.",
                             sessione_id=aperta[0]["id"])
            runner.copia_pulita(prova, percorsi.DATI / "sessioni" / sid / "lavoro", codice)
            self._q("INSERT INTO versione VALUES (?, 0, ?, ?, NULL)", sid, codice, adesso)
            self._q("INSERT INTO sessione(id, prova_id, stato, iniziata, durata_s, ultimo, tempi, esercizio, da, "
                    "ripasso) VALUES (?, ?, 'in_corso', ?, ?, ?, ?, ?, ?, ?)", sid, prova_id, adesso, durata, adesso,
                    json.dumps(tempi), esercizio, origine if esercizio else None,
                    ripasso_di and json.dumps([ripasso_di["prova_id"], ripasso_di["esercizio"]]))
        return self._vista(self._riga(sid))

    def _intera_in_corso(self, prova_id):
        """La prova intera in corso, se è questa o una con esercizi riciclati da questa; altrimenti []."""
        simili = lambda p: {s["prova_id"] for s in catalogo.carica().get(p, {}).get("simili", [])}
        return [r for r in self._q("SELECT id, prova_id FROM sessione WHERE stato = 'in_corso' AND esercizio IS NULL")
                if prova_id == r["prova_id"] or prova_id in simili(r["prova_id"]) or r["prova_id"] in simili(prova_id)]

    def battito(self, sid: str, esercizio: str | None) -> dict:
        with self._db_lock:
            r = self._assorbi(sid)
            if r["stato"] == "in_corso":
                adesso = self.orologio()
                delta = max(0.0, (adesso - _da_iso(r["ultimo"])).total_seconds())
                trascorso, tempi = r["trascorso_s"], json.loads(r["tempi"])
                interruzioni = json.loads(r["interruzioni"])
                if delta > SOGLIA_INTERRUZIONE_S:
                    interruzioni.append({"da": r["ultimo"], "a": _iso(adesso)})
                else:
                    if not r["esercizio"]:
                        delta = min(delta, r["durata_s"] - trascorso)
                    trascorso += delta
                    chiave = esercizio if esercizio in tempi else "altro"
                    tempi[chiave] += delta
                self._q("UPDATE sessione SET trascorso_s = ?, tempi = ?, interruzioni = ?, ultimo = ? WHERE id = ?",
                        trascorso, json.dumps(tempi), json.dumps(interruzioni), _iso(adesso), sid)
                if not r["esercizio"] and trascorso >= r["durata_s"] - 1e-6:
                    self._chiudi(sid, scaduta=True)
            r = self._riga(sid)
        if r["stato"] == "consegnata" and not r["esito"]:
            self._vota(sid)
            r = self._riga(sid)
        return {"trascorso_s": round(r["trascorso_s"]), "durata_s": self._durata(r), "stato": r["stato"],
                "versione": r["versione"]}

    def salva(self, sid: str, codice: str, versione: int) -> dict:
        if len(codice) > CODICE_MASSIMO:
            raise Errore(413, "codice_troppo_lungo", "Il file supera 1 MB: non lo salvo.")
        codice = codice.encode("utf-8", errors="replace").decode("utf-8")
        with self._db_lock:
            self._in_corso(sid)
            r = self._assorbi(sid)
            if codice == self.codice(sid):
                return {"versione": r["versione"], "salvato_il": r["salvato_il"] or r["iniziata"]}
            if versione != r["versione"]:
                raise Errore(409, "versione_vecchia", "Il codice è stato salvato altrove: ricarica la pagina.",
                             versione=r["versione"])
            n, adesso = r["versione"] + 1, _iso(self.orologio())
            self._scrivi_lavoro(sid, codice)
            self._nuova_versione(sid, n, codice, adesso)
        return {"versione": n, "salvato_il": adesso}

    def lavoro(self, sid: str):
        """La cartella dello studente. Rifiuta se è stata sostituita con un link."""
        lavoro = self.cartella(sid) / "lavoro"
        if lavoro.is_symlink() or not lavoro.is_dir():
            raise Errore(409, "cartella_mancante", "La cartella di lavoro non c'è più.")
        return lavoro

    def _scrivi_lavoro(self, sid, codice):
        lavoro = self.cartella(sid) / "lavoro"
        if lavoro.is_symlink() or (lavoro.exists() and not lavoro.is_dir()):
            lavoro.unlink()
        lavoro.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=lavoro, prefix=".salva-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
                f.write(codice)
            destinazione = lavoro / "program.py"
            if destinazione.is_dir() and not destinazione.is_symlink():
                raise Errore(409, "program_e_cartella", "program.py è diventato una cartella: rimuovila.")
            os.replace(tmp, destinazione)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def esegui(self, sid: str) -> dict:
        self._in_corso(sid)
        with self._db_lock:  # versione e codice della stessa istantanea
            r = self._assorbi(sid)
            codice = self.codice(sid)
        ferma = threading.Event()
        self.interrompi(sid)
        self._ferme[sid] = ferma
        try:
            esito = runner.valuta(self._prova(r["prova_id"]), codice, ferma=ferma, solo=r["esercizio"])
            return {**esito, "versione": r["versione"]}
        except runner.Interrotto:
            raise Errore(409, "interrotto", "Esecuzione interrotta.")
        finally:
            if self._ferme.get(sid) is ferma:
                del self._ferme[sid]

    def interrompi(self, sid: str) -> dict:
        ferma = self._ferme.get(sid)
        if ferma:
            ferma.set()
        return {"interrotto": bool(ferma)}

    def _chiudi(self, sid, scaduta=False):
        self._q("UPDATE sessione SET stato = 'consegnata', consegnata = ?, scaduta = ? "
                "WHERE id = ? AND stato = 'in_corso'", _iso(self.orologio()), int(scaduta), sid)

    def _vota(self, sid):
        with self._voto_lock:
            r = self._riga(sid)
            if r["esito"]:
                return
            copia = self.cartella(sid) / "consegna"
            if copia.exists():  # resto di un voto interrotto
                shutil.rmtree(copia)
            prova, codice = self._prova(r["prova_id"]), self.codice(sid)
            senza_dati = not r["esercizio"] and not runner.dati_compilati(codice)
            if senza_dati:  # grade.py darebbe zero: si valuta con dati fittizi, per non perdere il lavoro
                codice += '\nnome = name = "Mario"\ncognome = surname = "Rossi"\nmatricola = student_id = "1234567"\n'
            esito = runner.valuta(prova, codice, cartella=copia, solo=r["esercizio"])
            if senza_dati:
                esito.update(dati_mancanti=True, totale_con_dati=esito["totale"], totale=0, superato=False)
            self._q("UPDATE sessione SET esito = ? WHERE id = ?",
                    json.dumps({**esito, "versione": r["versione"]}), sid)

    def consegna(self, sid: str) -> dict:
        """Idempotente: la seconda consegna restituisce la prima."""
        with self._db_lock:
            r = self._riga(sid)
            if r["stato"] == "abbandonata":
                raise Errore(409, "sessione_chiusa", "La sessione è stata abbandonata.")
            self._assorbi(sid)
            self._chiudi(sid)  # da qui il codice è congelato
        self._vota(sid)
        return self._vista(self._riga(sid))

    def abbandona(self, sid: str) -> dict:
        with self._db_lock:
            self._in_corso(sid)
            self._q("UPDATE sessione SET stato = 'abbandonata' WHERE id = ?", sid)
        return self._vista(self._riga(sid))

    # ------------------------------------------------------------ confronto, passi, soluzione, aiuti

    def _vista_test(self, sid, test, versione: str | None = None):
        """(prova, codice, versione, cartella dei risultati) dopo aver controllato che il test si possa guardare."""
        r = self._riga(sid)
        intera_aperta = not r["esercizio"] and r["stato"] != "consegnata"
        if intera_aperta or self._intera_in_corso(r["prova_id"]):
            raise Errore(403, "prova_in_corso", "Durante una prova intera non puoi vedere confronti e passi.")
        r = self._assorbi(sid)
        prova = self._prova(r["prova_id"])
        if not any(test in e["test"] and r["esercizio"] in (None, e["id"]) for e in prova["esercizi"]):
            raise Errore(404, "test_sconosciuto", "Questo test non esiste.")
        if versione is None:
            n = r["versione"]
        elif re.fullmatch(r"\d{1,9}", versione):
            n = int(versione)
        else:
            raise Errore(404, "versione_sconosciuta", "Questa versione del codice non esiste.")
        codice = self.codice(sid, n)
        return prova, codice, n, self.cartella(sid) / "confronti" / str(n) / test

    def _calcolata(self, file, calcola):
        """Il risultato salvato, oppure calcolato ora e scritto in modo atomico."""
        if not file.is_file():
            with self._lock_viste[file], self._posti:
                if not file.is_file():
                    file.parent.mkdir(parents=True, exist_ok=True)
                    dati = calcola()
                    tmp = file.with_suffix(".tmp")
                    tmp.write_text(json.dumps(dati), encoding="utf-8")
                    tmp.replace(file)
        return json.loads(file.read_text(encoding="utf-8"))

    def confronto(self, sid: str, test: str, versione: str | None = None) -> dict:
        prova, codice, n, dest = self._vista_test(sid, test, versione)
        url = f"/api/sessioni/{sid}/confronti/{test}"
        c = self._calcolata(dest / "confronto.json",
                            lambda: confronto.calcola(prova, codice, test, dest, url, f"?versione={n}"))
        return self._come_nel_voto(self._riga(sid), c, n)

    def _come_nel_voto(self, r, c, n):
        """Un test che grade.py non ha eseguito (sys.exit in uno precedente) non può risultare superato."""
        esito = self._esito(r)
        if not esito or esito["versione"] != n or r["esercizio"] or \
                not any(t["nome"] == c["test"] and t["stato"] == "non_eseguito" for t in esito["test"]):
            return c
        return confronto.non_eseguito(c, esito["errore"])

    def immagine(self, sid: str, test: str, nome: str, versione: str | None = None):
        file = self._vista_test(sid, test, versione)[3] / nome
        if not re.fullmatch(r"(mio|atteso)-\d+\.png", nome) or not file.is_file():
            raise Errore(404, "file_non_trovato", "Immagine non trovata.")
        return file

    def passi(self, sid: str, test: str, versione: str | None = None) -> dict:
        prova, codice, _, dest = self._vista_test(sid, test, versione)
        return self._calcolata(dest / "passi.json", lambda: passi.calcola(prova, codice, test))

    # ------------------------------------------------------------ allenamento

    def _storia(self) -> list[dict]:
        return [{**self._vista(r), "ripasso": tuple(json.loads(r["ripasso"])) if r["ripasso"] else None}
                for r in self._q("SELECT * FROM sessione ORDER BY iniziata")]

    def oggi(self) -> dict:
        errori = {(r["sessione_id"], r["esercizio"]): dict(r) for r in self._q("SELECT * FROM errore")}
        return allenamento.oggi(self._storia(), catalogo.carica(), catalogo.etichette(), errori,
                                self.orologio().astimezone())

    def ripasso(self, sid: str) -> dict:
        r = self._riga(sid)
        storia = self._storia()
        esercizi = [r["esercizio"]] if r["esercizio"] else [e["id"] for e in self._prova(r["prova_id"])["esercizi"]]
        return allenamento.stato_catene(storia, next(s for s in storia if s["id"] == sid), esercizi,
                                        self.orologio().astimezone())

    def _sbagliati(self, sid) -> tuple[dict, dict]:
        """(sessione, {esercizio: voce dell'esito}) degli esercizi non riusciti di una sessione consegnata."""
        if self._riga(sid)["stato"] != "consegnata":
            raise Errore(409, "non_consegnata", "Gli errori si guardano dopo la consegna.")
        s = self.ottieni(sid)  # completa un voto interrotto
        return s, {e["id"]: e for e in s["esito"]["esercizi"]
                   if not allenamento.pieno(e) and s["esercizio"] in (None, e["id"])}

    def _proponi(self, s, es) -> None:
        if self._q("SELECT 1 FROM errore WHERE sessione_id = ? AND esercizio = ?", s["id"], es):
            return
        prova, esito = self._prova(s["prova_id"]), s["esito"]
        voce = next(e for e in prova["esercizi"] if e["id"] == es)
        test = [t for t in esito["test"] if t["esercizio"] == es]
        nome = re.search(r"def\s+(\w+)", voce.get("firma") or "")
        funzione = confronto._definizione(s["codice"], nome[1] if nome else es)[0]
        primi = lambda ok: [self.confronto(s["id"], t["nome"]) for t in
                            [t for t in test if (t["stato"] == "ok") == ok and t["nome"] in voce["test"]][:3]]
        tempo = 0 if s["esercizio"] else 1 if s["scaduta"] else s["trascorso_s"] / (s["durata_s"] or 1)
        classe, certa, perche = allenamento.classifica(
            esito["errore"], esito["tipo"], test, not (funzione and confronto._vuota(funzione)),
            es in esito["non_ricorsivi"], lambda: primi(False), lambda: primi(True),
            bool(funzione) and allenamento.solo_costante(funzione), tempo)
        self._q("INSERT OR IGNORE INTO errore VALUES (?, ?, ?, ?, ?, NULL, ?)",
                s["id"], es, classe, int(certa), perche, _iso(self.orologio()))

    def _errori(self, s, esercizi) -> dict:
        stati = self.ripasso(s["id"])
        res = {}
        for r in self._q("SELECT * FROM errore WHERE sessione_id = ?", s["id"]):
            if r["esercizio"] in esercizi:
                res[r["esercizio"]] = {"proposta": r["proposta"], "certa": bool(r["certa"]), "perche": r["perche"],
                                       "confermata": r["confermata"],
                                       "torna": stati.get(r["esercizio"], {}).get("torna")}
        return res

    def errori(self, sid: str) -> dict:
        s, sbagliati = self._sbagliati(sid)
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda es: self._proponi(s, es), sbagliati))
        return self._errori(s, sbagliati)

    def classifica_errore(self, sid: str, esercizio: str, classe: str) -> dict:
        if classe not in allenamento.CLASSI:
            raise Errore(400, "richiesta_non_valida", "Classe di errore sconosciuta.")
        s, sbagliati = self._sbagliati(sid)
        if esercizio not in sbagliati:
            raise Errore(404, "errore_assente", "Su questo esercizio non c'è un errore da classificare.")
        self._proponi(s, esercizio)
        self._q("UPDATE errore SET confermata = ? WHERE sessione_id = ? AND esercizio = ?", classe, sid, esercizio)
        return self._errori(s, [esercizio])[esercizio]

    def _esercizio(self, r, esercizio):
        prova = self._prova(r["prova_id"])
        voce = next((e for e in prova["esercizi"] if e["id"] == esercizio), None)
        if not voce:
            raise Errore(404, "esercizio_sconosciuto", "Questo esercizio non esiste.")
        return prova, voce

    def _segna(self, sid, esercizio, **campi) -> None:
        with self._db_lock:
            aiuti = json.loads(self._riga(sid)["aiuti"])
            voce = aiuti.setdefault(esercizio, {"livello": 0, "soluzione_vista": None})
            voce.update(campi)
            self._q("UPDATE sessione SET aiuti = ? WHERE id = ?", json.dumps(aiuti), sid)

    def _esercizio_aperto(self, prova_id, esercizio) -> bool:
        """C'è una sessione in corso su questo esercizio, o sul suo corrispondente riciclato in un'altra prova."""
        cat = catalogo.carica()
        coppie = lambda a, b: [c for s in cat.get(a, {}).get("simili", []) if s["prova_id"] == b for c in s["esercizi"]]
        return any((r["prova_id"], r["esercizio"]) == (prova_id, esercizio)
                   or [esercizio, r["esercizio"]] in coppie(prova_id, r["prova_id"])
                   or [r["esercizio"], esercizio] in coppie(r["prova_id"], prova_id)
                   for r in self._q("SELECT prova_id, esercizio FROM sessione "
                                    "WHERE stato = 'in_corso' AND esercizio IS NOT NULL"))

    def soluzione(self, sid: str, esercizio: str) -> dict:
        r = self._riga(sid)
        prova, voce = self._esercizio(r, esercizio)
        if self._intera_in_corso(r["prova_id"]) or self._esercizio_aperto(r["prova_id"], esercizio):
            raise Errore(403, "soluzione_chiusa", "Hai una sessione in corso su questo esercizio: "
                         "la soluzione si apre quando la consegni o la abbandoni.")
        if r["stato"] != "consegnata":
            raise Errore(403, "soluzione_chiusa", "La soluzione si vede dopo la consegna.")
        trovata = soluzioni.soluzione(prova, esercizio) if voce["verificato"] else None
        if not trovata:
            raise Errore(404, "soluzione_assente", "Per questo esercizio non c'è una soluzione verificata.")
        vista = json.loads(r["aiuti"]).get(esercizio, {}).get("soluzione_vista")
        self._segna(sid, esercizio, soluzione_vista=vista or _iso(self.orologio()))
        return trovata

    def _testi_aiuto(self, sid, esercizio):
        r = self._riga(sid)
        self._esercizio(r, esercizio)
        if (not r["esercizio"] and r["stato"] == "in_corso") or self._intera_in_corso(r["prova_id"]):
            raise Errore(403, "prova_in_corso", "Durante una prova intera non ci sono aiuti.")
        livello = json.loads(r["aiuti"]).get(esercizio, {}).get("livello", 0)
        return soluzioni.aiuti(r["prova_id"], esercizio), livello

    def aiuti(self, sid: str, esercizio: str) -> dict:
        testi, livello = self._testi_aiuto(sid, esercizio)
        return {"disponibili": bool(testi), "aperti": testi[:livello]}

    def apri_aiuto(self, sid: str, esercizio: str, livello: int) -> dict:
        testi, aperto = self._testi_aiuto(sid, esercizio)
        if not testi:
            raise Errore(404, "aiuti_assenti", "Per questo esercizio non ci sono aiuti.")
        if not 1 <= livello <= len(testi):
            raise Errore(400, "richiesta_non_valida", "Il livello va da 1 a 3.")
        if livello > aperto + 1:
            raise Errore(409, "aiuto_prima", "Apri prima l'aiuto precedente.")
        self._segna(sid, esercizio, livello=max(livello, aperto))
        return {"livello": livello, "testo": testi[livello - 1]}
