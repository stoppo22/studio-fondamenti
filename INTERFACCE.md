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

# Fase 2

## Sessioni di esercizio
Una sessione può riguardare un solo esercizio: niente limite di tempo, aiuti permessi, si valutano solo i suoi test.

- `Sessione` ha in più `esercizio: str | null` (null = prova intera) e `aiuti: { "func3": { livello: 0-3, soluzione_vista: iso | null } }`.
  Con `esercizio` valorizzato `durata_s` è `null`: il tempo si conta ma non scade.
- `POST /api/sessioni` accetta `{prova_id, esercizio?, da?}`. `da` è l'id di una sessione consegnata della stessa prova da cui
  copiare il codice (altrimenti 422 `da_non_usabile`); senza, si parte dal testo vuoto. Esercizio inesistente o non verificato → 422 `esercizio_non_usabile`.
  Per un esercizio basta che la prova sia `verificata` o `parziale`.
- In corso: al massimo una prova intera, e al massimo una sessione per coppia prova+esercizio. Se c'è già, 409
  `sessione_in_corso` con `sessione_id`. Se la prova intera è in corso, i suoi esercizi rispondono 409 `prova_in_corso`.
- `runner.valuta(..., solo="func3")` esegue solo quei test, uno per processo, sempre con `DEBUG = False`. Stesso `Esito`, con
  `esercizi` e `test` di quell'esercizio, `massimo` = il suo, `superato` = punti pieni, mai `dati_mancanti`.
- Database: colonne aggiunte con `ALTER TABLE`, dopo aver copiato il file in `simulatore.db.prima-fase-2`. Un database della
  fase 1 con sessioni consegnate e in corso si apre senza perdere nulla.

## Confronto
`GET /api/sessioni/{id}/confronti/{test}` → `Confronto`. Ammesso se la sessione è consegnata o è di esercizio; durante una
prova intera 403 `prova_in_corso`. Test sconosciuto, o di un altro esercizio in una sessione di esercizio → 404. Il risultato resta in `dati/sessioni/<id>/confronti/<versione>/<test>/`.

```
Confronto = {
  test, esercizio,
  stato: "ok" | "fallito" | "errore" | "timeout" | "non_ricorsivo" | "non_eseguito",
  errore: { tipo, messaggio, riga: int | null } | null,
  frase: str,                       # una frase: cosa non torna. "La lista ha 3 elementi invece di 4."
  chiamate: [{                      # chiamate del test alle funzioni dell'esercizio
    funzione, argomenti: [{ nome, valore: Valore }],   # com'erano PRIMA della chiamata
    risultato: Valore | null, atteso: Valore | null,   # atteso = soluzione ufficiale sugli stessi argomenti
    modificati: [{ nome, mio: Valore, atteso: Valore }] # argomenti mutabili che la soluzione o il codice hanno cambiato
  }],
  parti: [Parte],                   # ciò che il grader ha controllato, nell'ordine; la prima diversa è quella che conta
  stampato: str                     # quanto ha stampato il codice dello studente, massimo 20.000 caratteri
}
Valore = { tipo: str, testo: str, troncato: bool, albero: Albero | null }   # testo = repr su più righe se è lungo
Parte =
  { tipo: "righe", di: "valore" | "file", titolo: str, uguale: bool, mio_tipo, atteso_tipo: str | null, righe: [Riga], tagliate: int }
  { tipo: "immagine", titolo: str, uguale: bool, mio: Immagine | null, atteso: Immagine, diversi: int | null, primo: [x, y] | null }
  { tipo: "albero", titolo: str, uguale: bool, mio: Albero | null, atteso: Albero, diversi_mio: [id], diversi_atteso: [id] }
Riga = { mio: str | null, atteso: str | null, stato: "uguale" | "diversa" | "manca" | "in_piu", segni_mio: [[da, a]], segni_atteso: [[da, a]] }
Immagine = { url: str, larghezza: int, altezza: int }
Albero = { radice: int | null, nodi: [{ id: int, valore: str, figli: [int | null] }], binario: bool, troncato: bool }
```

- `uguale` lo decide il controllo del grader, non il confronto nostro: `check_text_file` ignora gli spazi ai bordi delle righe,
  i dizionari ignorano l'ordine. Se il grader accetta, ogni riga è "uguale".
- Una lista ha una riga per elemento, allineata con `difflib`; un dizionario una riga per chiave; un insieme una riga per elemento,
  ordinate. Un elemento annidato lungo va su più righe. `segni_*` sono intervalli di caratteri dentro la riga.
- Gli elementi si scrivono con `repr`: `3` e `'3'` si devono distinguere. Se cambia solo il tipo (tupla e lista) lo dice la `frase`.
- Massimo 2.000 righe: si tengono quelle diverse con 3 righe di contesto; `tagliate` conta le altre.
- `mio: null` = file non creato o nessun risultato. Un'immagine illeggibile ha `mio: null` e la `frase` lo spiega.
- Immagini: `GET /api/sessioni/{id}/confronti/{test}/{mio|atteso}-{n}.png`.
- Se il test si blocca o solleva un'eccezione, `chiamate` contiene comunque gli argomenti e l'`atteso`.

## Passo passo
`GET /api/sessioni/{id}/passi/{test}` → `Traccia`, con gli stessi permessi e la stessa cartella del confronto.

```
Traccia = {
  test, esercizio, funzione,
  passi: [{ riga: int, evento: "chiamata" | "riga" | "ritorno" | "eccezione", frame: int,
            var: { nome: indice in valori }, albero: indice in alberi | null, stampato: int }],
  valori: [{ tipo, testo, nodo: int | null }],      # testo al massimo 300 caratteri; nodo = id nell'albero disegnato
  frame: [{ id, genitore: int | null, funzione, argomenti: str, ritorno: indice | null, eccezione: str | null, da: int, a: int | null }],
  alberi: [Albero],                                  # uno nuovo solo quando l'albero cambia; gli id dei nodi restano gli stessi
  stampato: str,                                     # passi[i].stampato = quanti caratteri erano usciti a quel passo
  fine: "ritorno" | "eccezione" | "passi" | "tempo"
}
```

- `var` sono le variabili locali del frame **prima** di eseguire `riga`; nel passo "ritorno" il frame ha `ritorno`.
- Si segue l'ultima chiamata del test alla funzione dell'esercizio, non quella con cui il grader controlla la ricorsione. Se la
  ricorsione manca e il test si ferma lì, si segue quella.
- Solo i frame di `program.py`. Quelli con nome `<genexpr>`, `<lambda>` e simili non si mostrano: chi chiamano resta figlio
  della funzione che li contiene.
- Massimo 5.000 passi e 8 s. Un ciclo infinito dà i primi 5.000 passi con `fine: "passi"`. La risposta resta sotto 5 MB.
- Limite noto: un errore oltre il passo 5.000 non si vede.

## Soluzione e aiuti
- Ovunque si dice "la stessa prova è in corso" valgono anche le prove con esercizi riciclati (`simili` nel catalogo).
- `GET /api/sessioni/{id}/soluzione/{esercizio}` → `{ codice: str, altre: [str] }`: la funzione dell'esercizio più le funzioni di aiuto
  e gli import che usa, con la formattazione originale. `altre` = altre soluzioni complete davvero diverse, al massimo 2.
  Solo a sessione consegnata; altrimenti 403 `soluzione_chiusa`. Se la stessa prova è in corso, o lo è una sessione di quell'esercizio,
  403 `soluzione_chiusa` con la spiegazione. Segna `soluzione_vista`.
- `GET /api/sessioni/{id}/aiuti/{esercizio}` → `{ disponibili: bool, aperti: [str] }`.
  `POST` stesso percorso `{livello}` → `{ livello, testo }`. Un livello si apre solo dopo il precedente (409 `aiuto_prima`).
  Vietati durante una prova intera e se la stessa prova è in corso (403 `prova_in_corso`).
- I testi stanno in `simulatore/aiuti/<prova_id>.json`: `{ "func1": { "domanda": str, "idea": str, "schema": [str] }, ... }`.
  L'API restituisce `schema` come righe unite da `\n`.
- Nessuna soluzione finisce nei log, negli errori, in `lavoro/` o in file leggibili dalla sandbox.

## Aggiunte dopo il critico
- `Sessione.da: str | null`: la sessione consegnata da cui nasce un esercizio. `POST /api/sessioni` con `esercizio` accetta anche
  `origine` (id di una sessione consegnata della stessa prova): si parte dal testo vuoto ma si ricorda da dove si viene. `da` implica `origine`.
- `Esito.versione: int` = versione del codice valutato (da `esegui` e dalla consegna).
- `GET .../confronti/{test}?versione=n` e `GET .../passi/{test}?versione=n`: su quella versione del codice, non sull'ultima. Senza
  parametro, l'ultima. Versione inesistente → 404 `versione_sconosciuta`. Le immagini stanno sotto la stessa versione: l'`url` in `Immagine` la contiene già.
- `Esito.vincoli: [{ tipo: "func" | "ex", richiesti: int, risolti: int }]`: solo i vincoli scritti nel testo della prova ("risolvere almeno
  3 esercizi di tipo func"); lista vuota se non ce ne sono e nelle sessioni di esercizio. Risolto = punti pieni (`punti_severi`). Un vincolo non rispettato → `superato: false`.
- `Esito.dati_mancanti: bool` = nome, cognome o matricola non compilati. `superato: false` da solo non basta più a dedurlo.
- `Confronto.stato` "ok" solo se il test è stato eseguito davvero; con `sys.exit` all'import tutti i test sono "non_eseguito" con la riga in `errore`.
- `Confronto.parti`: la prima parte con `uguale: false` è quella che ha fatto fallire il test; `frase` parla di quella. Le differenze che
  il grader ignora non sono `uguale: false`.
- Parte "albero" anche quando il grader confronta la stampa di un albero modificato sul posto.

# Fase 3

Tutto si ricava dalle sessioni consegnate, dal catalogo e da `simulatore/etichette.json` (tipo, concetti, difficoltà, minuti, breve): si salva solo ciò che
lo studente conferma. Le funzioni di `simulatore/allenamento.py` sono pure: ricevono sessioni, catalogo, etichette e adesso; niente database, niente orologio.
Costanti lì: `DATA_ESAME = 2027-01-11`, `ULTIMO_RIPASSO = 2027-01-09`, `SIGILLATE = (2025-2026__2026-04-08-ALMZ, 2025-2026__2026-06-23, 2025-2026__2026-07-22)`,
`APERTURA_SIGILLATE = 2027-01-02`. Le date sono giorni locali. "Riuscito" = punti pieni con `punti_severi`. Le sessioni abbandonate non contano.

## Errori
Classi: `logica`, `caso_limite`, `lettura`, `tempo`, `sintassi`.
- `GET /api/sessioni/{id}/errori` → `{ "<es>": Errore }`, solo per sessioni consegnate (altrimenti 409 `non_consegnata`) e solo per esercizi non riusciti.
  `Errore = { proposta: classe, certa: bool, perche: str, confermata: classe | null, torna: "2026-12-24" | null }`.
  `perche` è una frase: "Passano 3 test su 5: falliscono quelli con la lista vuota."
- `PUT /api/sessioni/{id}/errori/{es}` `{classe}` → `Errore`. Cambiabile sempre.
- Regole, nell'ordine: errore di sintassi o all'import → `sintassi`, certa. Test bloccato → `tempo`, certa. Funzione non scritta → `tempo` ("Non l'hai scritta: ti è
  mancato il tempo?"). Tipo sbagliato, `print` al posto di `return`, file non creato, differenza solo di spazi o formato, argomento non modificato, ricorsione non usata →
  `lettura`. Passa almeno un test e quelli falliti sono una minoranza, o hanno argomenti vuoti, `None`, di un solo elemento → `caso_limite`. Il resto → `logica`.
- La proposta usa i confronti della fase 2 (al massimo 3 test falliti per esercizio) e si salva in tabella `errore(sessione_id, esercizio, proposta, certa, perche, confermata, istante)`.

## Ripasso
- `POST /api/sessioni` accetta anche `ripasso_di: {prova_id, esercizio}` (colonna `ripasso`): il tentativo vale per la catena di quell'esercizio, non ne apre una sua.
- Una catena nasce al primo tentativo non riuscito di un esercizio e torna il giorno dopo. Tentativo **pulito** = riuscito, senza idea né schema (aiuti fino al
  livello 1), e soluzione non vista nello stesso giorno. Pulito alla scadenza o dopo → passo successivo: torna dopo 3 giorni, poi dopo 7, poi la catena è chiusa.
  Pulito prima della scadenza: non avanza. Riuscito ma non pulito: torna il giorno dopo, stesso passo. Non riuscito: si ricomincia dal giorno dopo, passo 0.
- Nessuna scadenza oltre `ULTIMO_RIPASSO`: quelle successive si anticipano a quel giorno.
- Al passo 0 torna lo stesso esercizio. Dal passo 1 torna una **variante**, mai provata: prima una generata con lo stesso tipo e il primo concetto in comune; poi un
  esercizio vero dello stesso tipo con più concetti in comune, difficoltà vicina, non sigillato e non `simili` a uno già visto; altrimenti lo stesso.

## Oggi
`GET /api/oggi` →
```
Oggi = {
  data, giorni: int,                         # giorni all'esame
  simulazioni: int,                          # prove intere consegnate
  da_fare: [Voce],                           # da 1 a 6 voci, circa 120 minuti in tutto, la più utile per prima
  calendario: [{ data, ripassi: int }],      # oggi e i 6 giorni dopo; gli arretrati stanno in oggi
  prossima_simulazione: { prova_id, quando: "oggi" | data, sigillata: bool, frase } | null,
  previsione: Previsione,
  tipi: [{ tipo, peso, punti, massimo, tentati, minuti: int | null, minuti_attesi: int | null }],   # peso = quota dei punti nelle prove 2025-26
  errori: [{ classe, numero, punti_persi }],                                      # confermate, o proposte se non confermate
  da_classificare: [{ sessione_id, prova_id, esercizio, breve, proposta: classe | null }]
}
Voce = { prova_id, esercizio, breve, tipo, difficolta, minuti, motivo: "ripasso" | "variante" | "debole" | "nuovo", frase: str, generata: bool,
         sessione_id: str | null, ripasso_di: { prova_id, esercizio } | null }
Previsione = { stato: "nessun_dato" | "pochi_dati" | "ok", voto, basso, alto: float | null, massimo: 32, soglia: 18, frase: str,
               punti: [{ data, prova_id, voto }] }
```
- `frase` dice perché: "Sbagliato ieri", "Riuscito il 24: ora una variante", "Alberi binari: 4 punti su 18", "Non hai ancora provato immagini".
- **da_fare**: prima i ripassi scaduti (più punti e più ritardo prima), poi un esercizio mai visto del tipo in cui si perdono più punti pesati per `peso` (almeno 2
  tentativi), poi un tipo mai provato con `peso` alto. Difficoltà 1-2 se in quel tipo si prende meno del 40%. Mai esercizi di prove sigillate, mai quelli di una prova intera
  consigliata a breve. Se c'è una sessione di esercizio già aperta su quella voce, `sessione_id` la indica.
- **prossima_simulazione**: subito se non ce n'è nessuna; poi ogni 3 giorni. Formato attuale, mai vista, non `simili` a prove viste, le più recenti prima. Dal 2 gennaio le sigillate:
  una ogni 3 giorni circa, l'ultima entro il 9.
- **Sigillate**: prima del 2 gennaio `POST /api/sessioni` risponde 409 `sigillata` con la spiegazione, salvo `apri_sigillata: true`. Vale anche per i loro singoli esercizi.
  `Prova.sigillata: bool` in `/api/prove`.
- **Previsione**: solo prove intere alla prima volta, contando i punti degli esercizi mai visti (esclusi i `simili` a esercizi già tentati), riportati a 32. Intervallo all'80%
  per la prossima prova: `media ± t * s * sqrt(1 + 1/n)`, con `s` almeno 4. Sotto 3 simulazioni `pochi_dati`, `s` = 7, e la frase dice quante ne mancano. Pesano di più
  le recenti (metà ogni 7 giorni). Limiti dentro 0-32, arrotondati a 0,5. Mai una probabilità di superamento.
- `minuti`: media sui riusciti; `minuti_attesi`: media delle etichette degli stessi esercizi.

- `Sessione.ripasso_di: { prova_id, esercizio } | null`.
- `GET /api/sessioni/{id}/ripasso` → `{ "<es>": { torna: data | null, finito: bool } }` per gli esercizi della sessione che hanno una catena, riusciti compresi.
  In una sessione con `ripasso_di` la voce è quella della catena d'origine, sotto l'id dell'esercizio svolto.
- `da_fare` è vuoto solo se oggi non c'è più niente di scaduto e lo studente ha già lavorato almeno 120 minuti (`Oggi.minuti_oggi: int`, tutte le sessioni di oggi).
  Allora `Oggi.anticipare: [Voce]` (al massimo 3) propone cosa anticipare; altrimenti è `[]`.
- Nelle frasi i numeri hanno la virgola e al massimo un decimale: "Liste: 3,2 punti su 16".

- Previsione: conta una simulazione solo se almeno metà dei suoi punti è su esercizi mai visti.
- `simulatore/varianti/punti.json` (slug → punti massimi) lo scrive `uv run simulatore varianti` insieme a `verificate.json`.

## Correzioni dopo il critico (dove contraddicono quanto sopra, vale questo)
- **Dati anagrafici mancanti**: `grade.py` dà zero, ma il lavoro non si perde. Alla consegna, se mancano, si rivaluta il codice con dati fittizi: `esito.dati_mancanti: true`, `esito.totale: 0`,
  `esito.superato: false`, `esito.totale_con_dati: float`, e `esercizi`, `test`, `errore`, voto severo presi dalla valutazione vera. `esito.tipo` diventa quello vero (`ok`, `timeout`...).
  L'allenamento la tratta come una prova normale. Le sessioni vecchie con `tipo: "dati_mancanti"` non contano come tentativi, ma i loro esercizi sono visti.
- **Visto**: un esercizio è visto se una sessione che lo contiene è consegnata; oppure è abbandonata o in corso e `trascorso_s` ≥ 300 (prova intera) o ≥ 120 (esercizio singolo), o ha
  aiuti o soluzione aperti su quell'esercizio. Chi apre e chiude subito non brucia niente. La stessa regola vale per `da_fare`, varianti, previsione e prossima simulazione.
- **Prossima simulazione**: è adatta una prova mai consegnata intera con almeno 3/4 dei punti su esercizi mai visti (i `simili` contano come visti). Ultimo giorno utile: il 9.
- `Prova.sigillata` e `prossima_simulazione.sigillata` sono vere solo prima del 2 gennaio.
- **Esame**: il giorno 11 `da_fare: []`, `anticipare: []`, `prossima_simulazione: null`, `giorni: 0`. Dal 12 lo stesso, con `giorni` negativo. Il 10 solo ripassi, al massimo 60 minuti.
- **Minuti di oggi**: ogni sessione iniziata oggi vale il maggiore fra il tempo impiegato e, se è un esercizio consegnato, i minuti attesi dell'etichetta. `da_fare` riempie ciò che resta di 120
  minuti. Arrivati a 120 la giornata è finita anche con ripassi arretrati: `da_fare: []`, e `anticipare` mette per primi gli arretrati.
- **Scelta degli esercizi nuovi**: per ogni tipo `bisogno = peso * perdita / (1 + volte)`, con `perdita = (persi + 3) / (massimo + 6)` sul primo tentativo di ogni esercizio visto di quel tipo, e
  `volte` = esercizi di quel tipo già fatti o già in lista oggi + metà di quelli dei 3 giorni prima. Si sceglie il bisogno più alto, si aggiorna, si ripete; uno su due è un tipo mai provato, finché ce
  ne sono. Al massimo 2 esercizi dello stesso tipo al giorno, ripassi esclusi. Con meno del 15% di punti persi la frase non parla di punti persi: "Mantieni alberi binari".
- **Ripassi**: al massimo 4 al giorno e 80 minuti, così resta spazio per il nuovo. Ordine: punti dell'esercizio * (1 + giorni di ritardo, al massimo 3) / minuti.
  Una catena mai riproposta e in ritardo di 3 giorni passa davanti a tutte.
  Se si sbaglia la variante, il giorno dopo torna la variante sbagliata, non l'originale; la catena resta una. Dopo 2 errori di fila sullo stesso esercizio torna dopo 2 giorni con la frase
  "Sbagliato 2 volte: riguarda la soluzione, poi rifallo". Sbagliato il 9: torna il 10. Sbagliato dal 10 in poi: la catena si chiude.
- **Causa dell'errore**, nell'ordine:
  sintassi o import → `sintassi`, certa. Non scritta, in una prova intera con almeno l'80% del tempo usato → `tempo`, "Non l'hai scritta: ti è mancato il tempo?"; altrimenti → `logica`, "Non l'hai scritta."
  Il corpo ritorna solo una costante → `logica`, "Non è finita: ritorna sempre lo stesso valore." Test bloccato → `logica`, non certa, "Il codice non termina: controlla il ciclo o il caso base."
  `lettura` come prima, più: stessi valori ma numeri scritti come stringhe o viceversa; numeri che differiscono solo per l'arrotondamento. Tipo numerico diverso con valore diverso **non** è lettura.
  `caso_limite` solo con la prova: tutti i test falliti hanno un argomento vuoto, `None` o di un solo elemento **e nessun test passato ha la stessa proprietà nello stesso argomento**. Per saperlo
  si guardano anche i confronti dei test passati (al massimo 3). Tutto il resto → `logica`, con "Passano 3 test su 4." e la frase del confronto. Mai "la logica regge".
- **tipi** (`punti`, `massimo`, `tentati`): solo il primo tentativo di ogni esercizio, così rifare lo stesso non fa sembrare imparato il tipo.
- "Un ripasso in più" solo per esercizi già visti; altrimenti "Uno mai visto: stringhe".
- La sandbox nega anche la lettura di `~/.claude`.

## Varianti generate
`simulatore/varianti/<slug>/`: `variante.json` (`{ esercizio, tipo, concetti, difficolta, minuti, breve }`), `program.vuoto.py`, `program.soluzione.py`, `sbagliate/*.py` (almeno
2), `grade.py`, `testlib.py` e i file dei test. Stessa forma di una prova con un solo esercizio. Id: `generata__<slug>`; `percorsi.sorgente` la trova.
`catalogo.carica()` le aggiunge come prove `tipo: "generata"`, `stato: "verificata"`, `formato_attuale: false`; non entrano in REPORT.md, nella previsione, né nelle prove
intere (422 `prova_non_usabile` senza `esercizio`). Una variante entra nel catalogo solo se è nell'elenco `simulatore/varianti/verificate.json` (slug → impronta dei file), scritto da
`uv run simulatore varianti`, che esegue davvero i controlli: la soluzione prende tutto, il file vuoto zero, ogni soluzione sbagliata fallisce almeno un test.
