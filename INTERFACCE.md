# Interfacce tra i moduli

Chi implementa non le cambia: se una è sbagliata, lo segnala.

## Cartelle

```
simulatore/            pacchetto Python 3.13
  __main__.py          riga di comando
  percorsi.py          MATERIALE, DATI, radice del progetto (DATI sovrascrivibile con SIMULATORE_DATI)
  catalogo.py  runner.py  sessioni.py  terminale.py  server.py
  compat/sitecustomize.py   toglie 'U' dai modi di open(); unico adattatore, via PYTHONPATH
web/                   interfaccia (fase UI)
tests/
materiale/             sola lettura, mai modificata
dati/                  tutto ciò che l'app scrive (ignorata da git)
  catalogo.json  REPORT.md  simulatore.db
  sessioni/<id>/lavoro/      copia su cui lavora lo studente
  sessioni/<id>/consegna/    copia pulita usata per il voto
  palestra/<prova_id>/       copie per studiare fuori dall'app
```

Dipendenze ammesse: `starlette`, `uvicorn`, `websockets`; sviluppo: `pytest`, `httpx`.

## Catalogo

`catalogo.importa() -> dict` scrive `dati/catalogo.json` e `dati/REPORT.md`.
`catalogo.carica() -> dict[str, Prova]`.

```
Prova = {
  id: "2025-2026__2026-02-16-ALMZ",      # percorso sotto Esami/ con "/" -> "__"
  anno: "2025-2026", nome: "2026-02-16-ALMZ",
  tipo: "appello" | "simulazione",       # simulazione se il nome comincia per SYM
  stato: "verificata" | "parziale" | "esclusa" | "doppione",
  motivo: str | null,                    # frase per lo studente, sempre presente se non verificata
  formato_attuale: bool,                 # func1..func5 + ex1, ex2 e massimo 32
  durata_min: 180, soglia: 18, massimo: float,
  debug_acceso: bool,                    # grade.py ha DEBUG = True
  file_testo: "program.vuoto.py", testo_ricostruito: bool,
  cartelle_da_creare: [str],             # vuote, perse da git: servono al grader
  secondi_soluzione: float,
  simili: [{prova_id, esercizi: [[mio, suo]], somiglianza: float}],
  esercizi: [{ id: "func1", massimo: float, ricorsivo: bool, verificato: bool,
               firma: str | null, testo: str, test: [str] }]
}
```

- **verificata**: una soluzione passa tutti i test e il totale è almeno 30.
- **parziale**: almeno un esercizio verificato, ma non la prova intera.
- **esclusa**: nessun esercizio verificato. **doppione**: `grade.py` identico a una prova già importata.
- Testo: preferisci `program.vuoto.py`, poi `program.empty.py`, poi un `program.py` senza corpi svolti.
  Se manca, ricostruiscilo dalla soluzione tenendo intestazione, testi e firme e sostituendo ogni corpo con `pass`.
- `massimo` di un esercizio = punti che prende la soluzione migliore, non il testo.
- Il catalogo non contiene mai codice delle soluzioni.

## Runner

`runner.copia_pulita(prova, destinazione, codice: str | None)`
copia la prova **senza** `program*.py`, `grade.csv` e `__pycache__`, crea `cartelle_da_creare`,
scrive `program.py` (il testo vuoto se `codice` è None) e rende tutto scrivibile.

`runner.comando_sandbox(cartella, argomenti) -> list[str]` e `runner.ambiente(cartella) -> dict`
servono anche al terminale. Profilo `sandbox-exec`: rete negata; scrittura solo nella cartella e in `/dev/null`
(più i dispositivi tty per il terminale); lettura negata su `materiale/` e `dati/` tranne la cartella;
`file-read-metadata` ammessa. Interprete: il Python 3.13 di base, non il venv. Se la sandbox non è
disponibile si rifiuta di eseguire.

`runner.valuta(prova, codice) -> Esito` crea una copia pulita e lancia **`grade.py` originale, intatto**.

```
Esito = {
  tipo: "ok" | "timeout" | "errore_import" | "dati_mancanti" | "errore_grader",
  totale: float, massimo: float, superato: bool,
  ricostruito: bool,                     # true se un test bloccato ha imposto di rieseguire gli altri uno a uno
  totale_severo: float | null,           # con DEBUG = False su copia; solo se debug_acceso
  non_ricorsivi: [str],
  durata_ms: int,
  errore: null | { tipo, messaggio, riga: int | null },
  esercizi: [{ id, punti, massimo }],
  test: [{ nome, esercizio, punti, massimo, stato: "ok" | "fallito" | "timeout" | "non_eseguito",
           errore_tipo, messaggio, durata_ms }],
  output: str, output_troncato: bool     # al massimo 200 kB, senza codici ANSI
}
```

- Il totale viene da `grade.csv`; se il grader non lo scrive, dall'output ("TOTAL SCORE: x / 32").
- Tempo massimo: `max(30, 5 * secondi_soluzione)`. Alla scadenza si uccide l'intero gruppo di processi.
- Dopo un timeout ogni test gira da solo, massimo 10 s l'uno, 4 alla volta, `ricostruito = true`.
- `superato`: totale >= soglia e dati anagrafici compilati.
- `valuta` è sincrona e non lascia processi vivi.

## Sessioni

```
Sessione = {
  id, prova_id, stato: "in_corso" | "consegnata" | "abbandonata",
  iniziata, consegnata, durata_s, trascorso_s,
  tempi: { "func1": s, ... , "altro": s },
  interruzioni: [{ da, a }], versione: int, salvato_il, scaduta: bool,
  esito: Esito | null
}
```

- Il tempo lo tiene il server. Il client manda un battito ogni 5 s con l'esercizio in cui si trova il cursore.
  Distanza fino a 90 s: conta come tempo di lavoro. Oltre: è un'interruzione e il tempo resta fermo.
- A tempo finito il server consegna da solo l'ultima versione salvata (`scaduta = true`).
- Ogni salvataggio diverso dal precedente è una versione nuova nel database e aggiorna `lavoro/program.py`
  in modo atomico. Dopo la consegna il codice non si modifica più.
- Una sola sessione in corso alla volta.

## API

Date in ISO 8601 UTC. Errori: `{ errore: "frase per lo studente", codice: "slug" }` con lo stato HTTP giusto.

| Metodo | Percorso | Corpo → risposta |
|---|---|---|
| GET | `/api/prove` | → `[Prova]` senza `testo` |
| GET | `/api/prove/{id}` | → `Prova` |
| GET | `/api/sessioni` | → `[Sessione]` senza `output` e `test` |
| POST | `/api/sessioni` | `{prova_id}` → `Sessione`; 409 se ce n'è già una, con `sessione_id` |
| GET | `/api/sessioni/{id}` | → `Sessione` + `codice` |
| PUT | `/api/sessioni/{id}/codice` | `{codice, versione}` → `{versione, salvato_il}`; 409 se la versione è vecchia |
| POST | `/api/sessioni/{id}/battito` | `{esercizio}` → `{trascorso_s, durata_s, stato}` |
| POST | `/api/sessioni/{id}/esegui` | → `Esito` (non consegna) |
| POST | `/api/sessioni/{id}/consegna` | → `Sessione` con `esito` |
| POST | `/api/sessioni/{id}/abbandona` | → `Sessione` |
| GET | `/api/sessioni/{id}/file` | → `[{percorso, byte}]` di `lavoro/` |
| GET | `/api/sessioni/{id}/file/{percorso}` | → contenuto grezzo, solo dentro `lavoro/` |
| WS | `/api/sessioni/{id}/terminale` | testo `{"t":"i","d":"..."}` input, `{"t":"r","c":80,"r":24}` dimensioni; dal server byte grezzi |

Il server ascolta solo su `127.0.0.1`. Rifiuta Host diversi da `127.0.0.1:<porta>` e `localhost:<porta>`,
Origin estranei, e richieste senza il cookie di sessione (`HttpOnly`, `SameSite=Strict`) che imposta
servendo la pagina. Serve `web/dist/` se esiste.

## Riga di comando

```
uv run simulatore                 avvia il server e apre il browser
uv run simulatore importa         rifà catalogo e report
uv run simulatore prove           elenca le prove verificate
uv run simulatore apri <id>       crea dati/palestra/<id> pronta per VS Code, senza soluzioni
uv run simulatore vota <cartella> valuta il program.py di una palestra
```

## Aggiunte dopo il critico della fase 1
- `program.py` modificato su disco (terminale) è una modifica vera: `ottieni`, `codice`, `battito`, `esegui` e `consegna`
  la assorbono come nuova versione. `PUT /codice` con la versione precedente risponde quindi 409 `versione_vecchia`,
  salvo che il testo inviato sia uguale a quello del server (allora 200 con la versione corrente).
- `POST /battito` restituisce anche `versione`: se è maggiore di quella della pagina, il testo è cambiato altrove.
- `POST /api/sessioni/{id}/interrompi` → `{"interrotto": bool}`. La richiesta `/esegui` in corso risponde 409 `interrotto`.
  Una nuova `/esegui` interrompe la precedente. La consegna non si interrompe.
- Ogni voce di `esito.test` ha `riga: int | null`: la riga di program.py in cui è nata l'eccezione, se ce n'è una.
- `esercizi[].testo` è il testo com'è scritto nel sorgente (`\n` e `\` non interpretati).
- Ogni voce di `esito.esercizi` ha `punti_severi: number | null`: i punti con `DEBUG = False`, null se il grader è già severo.
