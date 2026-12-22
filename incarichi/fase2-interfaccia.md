# Incarico: interfaccia della fase 2

Cartella di lavoro: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`. Non uscire da qui: la cartella
principale è in uso dallo studente.

## Obiettivo
Dal report lo studente apre un test fallito, capisce in pochi secondi cosa non torna, segue l'esecuzione passo passo, vede la
soluzione ufficiale accanto alla sua, e rifà un solo esercizio con gli aiuti.

## Leggi prima
`DESIGN.md` (vincolante: "Schermate della fase 2", "Colore", "Vietato"), `INTERFACCE.md` (sezione "Fase 2"), poi `web/src/` per intero:
`Esame.tsx`, `Report.tsx`, `Test.tsx`, `Codice.tsx`, `Testo.tsx`, `ui.tsx`, `api.ts`, `logica/`, `stile.css`. Riusa ciò che c'è.

## File che puoi toccare
Solo `web/**`. Il motore (`simulatore/`) lo sta finendo un altro agente adesso: non toccarlo, segnala i difetti. Nessuna dipendenza nuova.

## Come lavorare finché il motore cambia
Comincia dalla logica pura e dai componenti, con dati finti nella forma esatta di `INTERFACCE.md` dentro i test. Poi prova col motore vero:
`SIMULATORE_DATI=<cartella temporanea con copia di dati/catalogo.json, punti.json e testi/> uv run simulatore` su una porta libera da
8810 a 8819 (guarda le opzioni in `simulatore/__main__.py`). Mai la 8765, mai `dati/` del progetto. Se il motore dà un errore
interno, riprova dopo qualche minuto prima di segnalarlo.

## Cosa costruire
1. **Analisi** (`/analisi/<sessione>/<test>`) con le linguette Confronto, Passo passo, Soluzione; l'indirizzo ricorda la linguetta.
2. **Confronto**: un componente per le parti "righe", uno per le immagini, uno per gli alberi. Lo stesso componente si usa nella linguetta
   Test della modalità esercizio, dove lo spazio è basso e largo.
   Immagini: differenze calcolate nel browser con canvas; `diversi` e `primo` arrivano dal server.
3. **Passo passo**: 5.000 passi e 2.000 chiamate senza scatti; si disegna solo ciò che si vede. "Stesso livello" salta alla prossima riga
   dello stesso frame, o al suo ritorno. All'apertura si parte dal passo in cui nasce l'errore se `fine` è "eccezione", altrimenti dal primo.
4. **Alberi**: disegno SVG proprio, senza sovrapposizioni fino a 200 nodi, scorrevole se è largo. Un figlio solo resta dal suo lato.
   La disposizione è logica pura con test.
5. **Soluzione**: due colonne, con l'avviso la prima volta (`aiuti[es].soluzione_vista` è null). Non chiamare l'API prima del clic:
   è la chiamata che segna la soluzione come vista. Se tutti i test passano, niente avviso.
6. **Modalità esercizio**: dal report "Rifai func3", con due scelte: "Da capo" e "Dal mio codice". Riusa `Esame.tsx`, non copiarlo: regolo con
   un segmento, tempo trascorso, "Ho finito", aiuti sotto il testo, confronto sotto ogni test fallito. Non chiede i dati anagrafici.
   Tutte le protezioni sul salvataggio valgono anche qui.
   In Prove, le sessioni di esercizio aperte stanno sotto la prova in corso con "Riprendi"; non contano come "miglior voto".
7. **Report** di una sessione di esercizio: stesso schermo, niente voto su 32 e niente soglia: "func3: 4 su 4 punti".
8. Durante una prova intera non cambia nulla: niente collegamenti ad analisi, aiuti o soluzioni.
9. Tastiera per tutto, scorciatoie nuove nell'elenco `?`, etichette accessibili, tema chiaro e scuro, 1280x720 e 1440x900.

## Stati da provare davvero
Confronto in preparazione, file non creato, immagine di altre dimensioni, valore di 2.000 righe, riga lunghissima, albero di 200 nodi, albero
vuoto, 5.000 passi, ricorsione infinita, test bloccato, ex non ricorsivo, `None`, aiuti non pronti, soluzione chiusa, server spento.

## Finito quando
- `npx tsc --noEmit` pulito, `npx vitest run` verde, `npm run build` ok.
- Hai provato nel browser, con programmi sbagliati scritti da te, almeno un caso per ogni tipo: valore, testo, immagine, albero, eccezione,
  ciclo infinito; più un giro completo report, "Rifai", aiuti, "Ho finito", soluzione.
- Screenshot in `web/scatti/fase2-*.png`: Confronto (righe, immagine, albero), Passo passo di un ex, Soluzione, Esercizio con aiuti; chiaro e scuro.
  Hai guardato ogni screenshot e corretto ciò che non rispetta `DESIGN.md`. Nella Soluzione, sfoca o ritaglia il codice ufficiale.
- Avvii e fermi solo i server tuoi, per identificativo del processo.

Mai codice di soluzioni ufficiali nel riassunto, nei test o nell'output dei comandi. Niente commit.
