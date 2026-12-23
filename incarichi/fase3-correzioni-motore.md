# Incarico: correzioni del motore dopo il critico (fase 3)

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`, percorsi assoluti qui dentro. Mai la cartella principale, mai la porta 8765. Puoi toccare `simulatore/*.py` e `tests/`.
Non toccare `web/`, `simulatore/varianti/`, `simulatore/etichette.json`, `simulatore/aiuti/`.

**Cosa**: la sezione "Correzioni dopo il critico" di `INTERFACCE.md`, tutta. Prima i campi dell'API (un altro agente ci lavora sopra dall'interfaccia): `dati_mancanti`, `totale_con_dati`, `sigillata`.

**I difetti trovati, da riprodurre in un test prima di correggere**
1. Consegna senza nome, soluzioni aperte, prova rifatta: contava come mai vista. Lo stesso con una prova abbandonata dopo aver lanciato il grader, o esercizi abbandonati dopo gli aiuti.
2. Consegna senza nome con codice buono: 0 ripassi, 0 errori, "Non hai ancora provato immagini".
3. Studente bravo: 7 alberi binari in un giorno. Studente medio: zero dizionari, matrici, cartelle in 20 giorni.
4. Variante sbagliata il 26: il 27 torna l'originale con "Sbagliato ieri", la variante mai più.
5. Il 9 gennaio la prova sigillata risulta ancora sigillata; l'11 propone 3 ore di simulazione.
6. `2026-01-29-mattina` func2 che ignora la punteggiatura: "falliscono quelli con un solo elemento", ma passano anche test con un solo elemento.
7. Lista da 110 minuti, finito un esercizio da 15: diventava 125.
8. Un esercizio aperto e chiuso subito toglieva l'intera prova dalle simulazioni.

**Prova finale**: in un test, 3 studenti finti (30%, 60%, 90% di riuscita, seme fisso) che seguono Oggi per 19 giorni sul catalogo vero, due ore al giorno. Condizioni: tutti i tipi con `peso` > 0.03 provati entro 8
giorni; mai più di 2 nuovi dello stesso tipo al giorno; ogni catena aperta prima del 5 gennaio riproposta almeno una volta; mai una frase falsa ("Sbagliato ieri" solo se quell'esercizio è stato sbagliato
ieri); nessun esercizio nuovo già visto; nessuna sigillata prima del 2 gennaio; le tre sigillate proposte entro il 9. Se una condizione è impossibile, dillo invece di allentarla.

**Finito quando**: test tuoi verdi, `test_allenamento`, `test_sessioni`, `test_server`, `test_runner`, `test_catalogo` verdi (in parallelo, al massimo 3 gruppi). Resoconto breve: che cosa hai fatto, scelte, limiti,
la tabella dei 3 studenti (esercizi per tipo). Niente codice, niente commit.
