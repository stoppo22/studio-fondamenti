# Piano: simulatore d'esame, Fondamenti di Programmazione

Scritto il 22/12/2026. Esame l'11/01/2027: 20 giorni.
Stato: **in attesa di ok**. Nessun codice dell'app scritto finora.

## 1. Cosa c'è nel materiale

Repo in `materiale/PythonExercises` (commit `477f523`), in sola lettura.
`melonio/` e `ref/` non esistono. Il nome Melonio non compare in nessun file del repo.

Ho lanciato ogni `grade.py` su ogni file `program*.py`, in copie isolate, con 4 versioni di Python.

| Cartelle con `grade.py` | Numero |
|---|---|
| Voto pieno con almeno una soluzione | **47** |
| Parziali: almeno un esercizio verificato | 7 |
| Escluse: nessun esercizio verificato o dipendenza mancante | 7 |
| Doppioni esatti (`2021-2022/Esame-6/2022-2023/*`) | 2 |
| Totale | 63 |

- **2025-2026: 14 su 14 a voto pieno** (8 appelli e 6 simulazioni).
- **23 prove verificate hanno il formato attuale**: 5 `func` + 2 `ex` ricorsivi, 32 punti, soglia 18.
- Dettaglio aggiornato in `dati/REPORT.md`. Alla prima esplorazione erano 46: anche a `2021-2022/Esame-6` mancava una cartella vuota.
- Senza soluzione completa: 2024-25 `02-17-AL-TEL`, `02-17-MZ-ACSAI`, `SYM2`, `SYM3`, `SYM4`, `SYM5`;
  `2024-11-06`; `2019-2020/Esame-5`. `2020-2021/Esame-3` richiede IPython.
- Parziali: 2021-22 `Esame-1`, `2`, `7`; `2019-2020/Esame-2`; `2018-2019/Esame-2`.
- Eserciziario: 80 esercizi già etichettati per argomento e difficoltà. 75 passano su Python 3.11,
  5 falliscono (60, 63, 67, 71, 80) e vanno esaminati nell'import.

### Scoperte che cambiano il progetto

1. **La versione di Python cambia il voto.** I `testlib.py` più vecchi usano `open(..., 'rU')`,
   rimosso in Python 3.11: una soluzione da 32 prende 26. Python 3.13 più un piccolo shim esterno
   dà gli stessi voti di Python 3.9 su tutte le prove, senza toccare i file.
2. **5 grader del 2025-26 su 14 hanno `DEBUG = True`**, che spegne il controllo della ricorsione.
   Un `ex` iterativo lì prende punti che all'esame non prenderebbe.
3. **`2026-06-23` non scrive `grade.csv`**: stampa solo il totale. Serve leggere anche l'output.
4. **`2025-07-21` sembra rotta ma non lo è**: manca una cartella vuota che git non conserva.
   Creandola nella copia, le soluzioni passano da 26 a 32.
5. **Gli appelli si riciclano.** `2025-04-02` ricalca `2022-23/Esame-2`, `2025-11-05` ricalca
   `2022-23/Esame-1`, `2025-09-15` somiglia a `2025-06-23`. Chi ne ha fatta una non è "nuovo" all'altra.
6. `SYM1-TEL` non ha il testo vuoto: va ricavato togliendo i corpi delle funzioni, ed è segnato come ricostruito.

## 2. Stack

**Server: Python 3.13, Starlette, uvicorn, SQLite.** Grader, analisi del codice ed esecuzione passo
passo sono Python: un secondo linguaggio lato server sarebbe solo un ponte in più. Starlette serve per
il WebSocket del terminale, che la libreria standard non offre. SQLite è già incluso.

**Interfaccia: TypeScript, React, Vite, Monaco, xterm.js.** Monaco è l'editor di VS Code, quindi
scorciatoie e comportamento sono quelli veri. xterm.js è il terminale di VS Code.

**Avvio:** un solo comando, `uv run simulatore`, su `127.0.0.1`. Niente Docker, account o cloud.
Scartati Electron e Tauri: aggiungono build e firma dell'app senza migliorare lo studio.

## 3. Architettura

```
materiale/ (sola lettura) ─> catalogo ─> catalogo.json + REPORT.md
                                │
browser <── HTTP/WebSocket ──> server ──> sessioni (SQLite + file)
                                │
                                └─> runner ─> sandbox-exec ─> copia pulita ─> grade.py originale
```

| Modulo | Fa | Non fa |
|---|---|---|
| `catalogo` | importa, verifica, trova doppioni, estrae testi e punti | non modifica i sorgenti |
| `runner` | copia pulita, sandbox, timeout, lettura del voto | non interpreta gli errori |
| `sessioni` | tempo, salvataggi, ripresa, consegna | non esegue codice |
| `terminale` | shell nella copia della sessione, stessa sandbox | |
| `confronto`, `tracer` (fase 2) | differenze, passo passo, albero chiamate | non toccano il voto |
| `allenamento` (fase 3) | errori, ripasso, previsione | |

### Esecuzione e voto

- La copia contiene la prova **senza** i file `program.*.py` delle soluzioni.
- Sandbox di macOS: niente rete, scrittura solo nella copia, vietato leggere `materiale/` e il database.
  I grader hanno già girato tutti con rete e scritture bloccate.
- **Voto ufficiale** = `grade.py` originale, intatto, sulla copia pulita. Si legge da `grade.csv`
  o, se manca, dal totale stampato.
- Se il grader ha `DEBUG = True`, una seconda esecuzione su copia lo spegne. Il report avvisa solo se
  i due voti differiscono: "ex1 non è ricorsivo: all'esame 26, non 32".
- **Codice che non termina**: `grade.py` si blocca, come all'esame. L'app lo ferma, indica il test
  bloccato e riesegue gli altri uno alla volta. Il voto è segnato come ricostruito.
- Il massimo di ogni esercizio viene dai punti che prende la soluzione ufficiale, non dal testo.

### Capire l'atteso (fase 2)

I grader confrontano in modi diversi, quindi leggere i messaggi non basta. Una seconda esecuzione
strumentata registra argomenti e risultato delle mie funzioni, poi ricava l'atteso da:
1. le chiamate a `testlib.check*`;
2. la soluzione ufficiale eseguita sugli stessi argomenti;
3. il messaggio del grader, se il resto manca.

### Dati

- `sessione`: prova, scadenza, stato, interruzioni.
- `versione`: codice, istante, esercizio in cui si trova il cursore. Da qui il tempo per esercizio.
- `esito`: sessione, test, punti, errore, durata.
- `errore`: esercizio, classe proposta, classe confermata.
- `ripasso`: esercizio, prossima data, passo.

## 4. Schermate

| Schermata | Contenuto | Stati da curare |
|---|---|---|
| **Oggi** | cosa allenare, voto previsto, ripassi in scadenza | nessun dato, dati insufficienti |
| **Prove** | elenco denso: data, formato, stato, miglior voto, sigillate | prova esclusa e motivo |
| **Esame** | testo, editor, terminale; in alto tempo ed esercizi | salvataggio fallito, 15 e 5 minuti, tempo scaduto |
| **Report** | voto, esito e tempo per esercizio, test falliti | timeout, errore di sintassi, dati anagrafici mancanti |
| **Confronto** | mio e atteso affiancati: testo, strutture, immagini | output lunghissimo, file non creato |
| **Passo passo** | codice, variabili, albero delle chiamate, albero binario | troppi passi, ricorsione infinita |
| **Esercizio** | come Esame, per un solo esercizio, con aiuti | aiuti finiti, variante generata |

Scorciatoie: `⌘S` salva, `⌘↵` lancia `grade.py`, `⌘1-7` va all'esercizio, `` ⌃` `` terminale,
`⌘B` testo, `⌘⇧↵` consegna con conferma. Quelle che Chrome si riserva avranno un'alternativa.

## 5. Scelte già prese

- **Durata 3 ore, soglia 18.** I testi citano 15 con DSA: se vale per te, dimmelo.
- **`grade.py` è disponibile durante la prova.** I testi stessi spiegano come usarlo con `DEBUG`.
- **Se chiudi l'app il tempo si ferma.** Ogni interruzione resta scritta nel report.
- **3 prove sigillate** per le simulazioni finali, scelte tra le più recenti. Servono a un voto previsto onesto.
- **Voto previsto** solo da esercizi mai visti, riciclati esclusi. Sotto 3 simulazioni l'app scrive
  "dati insufficienti" e mostra un intervallo largo.
- **Errori**: sintassi e tempo si riconoscono con certezza. Logica, caso limite e lettura del testo sono
  una proposta che confermi con un tasto.
- **Ripasso** a 1, 3 e 7 giorni, compresso verso l'11 gennaio: prima lo stesso esercizio, poi una variante.
  Un algoritmo più raffinato non ha tempo di rendere in 20 giorni.
- **Aiuti** scritti in anticipo e controllati: nessun codice, nessun nome di variabile della soluzione.
- **Varianti** ammesse solo se la soluzione passa, il file vuoto fallisce e almeno due soluzioni
  sbagliate vengono bocciate. Sempre marcate "Generata".
- **Le 7 prove escluse** restano fuori dalla modalità esame. I singoli esercizi verificati
  delle 7 parziali vanno nell'allenamento.

## 6. Rischi

| Rischio | Contromisura |
|---|---|
| **Costruire l'app mangia lo studio** | fase 1 usabile subito; dal 2 gennaio solo correzioni |
| Formato di Melonio diverso dal 2026 | formato, durata e punteggi sono dati della prova, non codice |
| Voto dell'app diverso da `grade.py` | test automatico su tutte le 47 prove, a ogni modifica del runner |
| Perdita del codice durante la prova | salvataggio a ogni pausa di battitura, su disco, con versioni |
| Un sito aperto nel browser usa il terminale locale | solo `127.0.0.1`, controllo di Origin e Host, token di sessione |
| `sandbox-exec` è deprecato da Apple | oggi funziona su questo Mac; se sparisce, l'app rifiuta di eseguire e lo dice |
| Spoiler | le soluzioni non escono dal server prima della consegna |
| Aiuti o varianti sbagliati | controlli automatici, poi revisione del critico |

## 7. Ordine

**0. Preparazione.** `git init`, subagent in `.claude/agents/`, tre direzioni grafiche con schermata
d'esame e report. **Mi fermo: scegli tu.** Poi `DESIGN.md`.

**1. Esame.** Un solo builder, in quest'ordine: catalogo e report, runner, sessioni e terminale, interfaccia.
Finita quando:
- ogni soluzione ufficiale prende nell'app il voto di `grade.py` lanciato a mano. Per le prove con `'rU'`
  il confronto a mano usa il Python 3.9 già sul Mac;
- una simulazione va dall'inizio alla consegna nel browser, con una chiusura e una ripresa in mezzo.

**2. Errori.** In parallelo: confronti e immagini; tracer e alberi. Poi gli aiuti, partendo dal 2025-26.
Finita quando ogni tipo di errore del 2025-26 ha una vista leggibile, provata con soluzioni sbagliate apposta.

**3. Allenamento.** In parallelo: etichette, errori e ripasso; dashboard. Poi le varianti.
Finita quando un errore fatto oggi torna domani e la dashboard dichiara i dati che le mancano.

A fine fase: test lanciati da me, critico, correzioni, tag, istruzioni per provarla.

| Obiettivo | Entro |
|---|---|
| Fase 1 usabile, prima simulazione vera | 24 dicembre |
| Fase 2 | 28 dicembre |
| Fase 3 | 1 gennaio |
| Solo correzioni, simulazioni sigillate | 2-10 gennaio |

Le date dipendono soprattutto da quando arrivano il tuo ok e la scelta grafica. Se qualcosa slitta taglio
in quest'ordine: varianti, dashboard ricca, passo passo. La modalità esame non si tocca.
