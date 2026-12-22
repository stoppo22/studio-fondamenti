"""Sessioni d'esame: tempo, salvataggi, ripresa, consegna."""

import json
import os
import shutil
import sqlite3
import tempfile
import threading
import uuid
from datetime import datetime, timezone

from . import catalogo, percorsi, runner

SOGLIA_INTERRUZIONE_S = 90
CODICE_MASSIMO = 1_000_000
SCHEMA = """
CREATE TABLE IF NOT EXISTS sessione(
  id TEXT PRIMARY KEY, prova_id TEXT NOT NULL, stato TEXT NOT NULL, iniziata TEXT NOT NULL,
  consegnata TEXT, durata_s REAL NOT NULL, trascorso_s REAL NOT NULL DEFAULT 0, ultimo TEXT NOT NULL,
  tempi TEXT NOT NULL, interruzioni TEXT NOT NULL DEFAULT '[]', versione INTEGER NOT NULL DEFAULT 0,
  salvato_il TEXT, scaduta INTEGER NOT NULL DEFAULT 0, esito TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS una_in_corso ON sessione(stato) WHERE stato = 'in_corso';
CREATE TABLE IF NOT EXISTS versione(
  sessione_id TEXT, n INTEGER, codice TEXT, istante TEXT, esercizio TEXT, PRIMARY KEY(sessione_id, n));
"""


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
        self._db_lock = threading.RLock()
        self._voto_lock = threading.Lock()  # un voto di consegna alla volta
        self._ferme = {}  # sessione: evento che interrompe l'esecuzione in corso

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
            "consegnata": r["consegnata"], "durata_s": round(r["durata_s"]), "trascorso_s": round(r["trascorso_s"]),
            "tempi": {k: round(v) for k, v in json.loads(r["tempi"]).items()},
            "interruzioni": json.loads(r["interruzioni"]), "versione": r["versione"], "salvato_il": r["salvato_il"],
            "scaduta": bool(r["scaduta"]), "esito": json.loads(r["esito"]) if r["esito"] else None,
        }

    def codice(self, sid) -> str:
        r = self._riga(sid)
        v = self._q("SELECT codice FROM versione WHERE sessione_id = ? AND n = ?", sid, r["versione"])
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

    def crea(self, prova_id: str) -> dict:
        prova = self._prova(prova_id)
        if prova["stato"] != "verificata":
            raise Errore(422, "prova_non_usabile", prova["motivo"])
        sid = uuid.uuid4().hex[:12]
        adesso = _iso(self.orologio())
        codice = runner.testo_vuoto(prova)
        tempi = {**{e["id"]: 0 for e in prova["esercizi"]}, "altro": 0}
        with self._db_lock:
            aperta = self._q("SELECT id FROM sessione WHERE stato = 'in_corso'")
            if aperta:
                raise Errore(409, "sessione_in_corso", "C'è già una sessione in corso: consegnala o abbandonala.",
                             sessione_id=aperta[0]["id"])
            runner.copia_pulita(prova, percorsi.DATI / "sessioni" / sid / "lavoro", codice)
            self._q("INSERT INTO versione VALUES (?, 0, ?, ?, NULL)", sid, codice, adesso)
            self._q("INSERT INTO sessione(id, prova_id, stato, iniziata, durata_s, ultimo, tempi) "
                    "VALUES (?, ?, 'in_corso', ?, ?, ?, ?)",
                    sid, prova_id, adesso, self.durata_s or prova["durata_min"] * 60, adesso, json.dumps(tempi))
        return self._vista(self._riga(sid))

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
                    delta = min(delta, r["durata_s"] - trascorso)
                    trascorso += delta
                    chiave = esercizio if esercizio in tempi else "altro"
                    tempi[chiave] += delta
                self._q("UPDATE sessione SET trascorso_s = ?, tempi = ?, interruzioni = ?, ultimo = ? WHERE id = ?",
                        trascorso, json.dumps(tempi), json.dumps(interruzioni), _iso(adesso), sid)
                if trascorso >= r["durata_s"] - 1e-6:
                    self._chiudi(sid, scaduta=True)
            r = self._riga(sid)
        if r["stato"] == "consegnata" and not r["esito"]:
            self._vota(sid)
            r = self._riga(sid)
        return {"trascorso_s": round(r["trascorso_s"]), "durata_s": round(r["durata_s"]), "stato": r["stato"],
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
        r, ferma = self._assorbi(sid), threading.Event()
        self.interrompi(sid)
        self._ferme[sid] = ferma
        try:
            return runner.valuta(self._prova(r["prova_id"]), self.codice(sid), ferma=ferma)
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
            esito = runner.valuta(self._prova(r["prova_id"]), self.codice(sid), cartella=copia)
            self._q("UPDATE sessione SET esito = ? WHERE id = ?", json.dumps(esito), sid)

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
