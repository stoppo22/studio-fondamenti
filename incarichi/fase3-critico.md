# Incarico: critico della fase 3

Sola lettura sul progetto: non modificare niente in `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`. Mai nella cartella principale, mai la porta 8765.
Script e dati temporanei solo in `/private/tmp/claude-501/s/249168395916/scratchpad/critico3`. Server: `SIMULATORE_DATI=/private/tmp/claude-501/s/249168395916/scratchpad/critico3/dati uv run --no-sync simulatore --porta 8806 --no-browser`,
dopo `uv run --no-sync simulatore importa` con la stessa variabile (o copiando `catalogo.json` e `REPORT.md` da `scratchpad/dati_f2`). Alla fine ferma solo ciò che hai avviato tu.

**Chi sei**: uno studente che dà l'esame l'11 gennaio 2027 e ha 19 giorni. Vuoi sapere che cosa fare adesso, e vuoi poterti fidare di ciò che l'app dice.
Leggi `INTERFACCE.md` ("Fase 3"), `DESIGN.md` ("Schermate della fase 3" e gli stati). Il resto scoprilo usando l'app.

## Da provare, in ordine d'importanza
1. **I consigli sono giusti?** Simula almeno tre studenti diversi (principiante che lascia mezza prova vuota, medio, bravo che sbaglia solo i casi limite) su più giorni, spostando le date nel database della tua copia.
   Ogni giorno chiediti se da_fare è ciò che un buon tutor direbbe. Cerca: ripetizioni inutili, tipi importanti mai proposti, troppi minuti, motivi falsi, ripassi persi, dopo il 9 gennaio, il giorno dell'esame.
2. **Il voto previsto è onesto?** Ricalcolalo a mano su due casi. Cerca modi di gonfiarlo: rifare la stessa prova, prove con esercizi riciclati, soluzione aperta prima, consegna vuota, prova scaduta.
3. **La causa dell'errore è giusta?** Scrivi 25 programmi sbagliati credibili di cui conosci la causa e confronta la proposta. Una causa proposta con sicurezza ma falsa è grave.
4. **Varianti generate** (`simulatore/varianti/`): scegline 8, leggi solo il testo e risolvile, poi confronta coi test. Testo ambiguo, esempio falso, test che non controlla ciò che il testo chiede, variante troppo simile a una
   prova vera: tutto grave. Sono sempre segnate come generate, ovunque compaiano? Non finiscono mai nel voto previsto?
5. **Soluzioni**: durante un esercizio o una prova in corso esiste un modo di leggere soluzione ufficiale, soluzione della variante o soluzioni sbagliate, dal terminale, dall'API o dai file della cartella di lavoro?
6. **Percorso intero nel browser** (Chrome headless o il browser integrato in una scheda tua): primo giorno, prova intera, report, classifica con la tastiera, Oggi, ripasso, variante, sigillata con conferma, ricarica
   a metà, due schede, server spento. Chiaro e scuro, 1280x720 e 1440x900. Database della fase 1 e della fase 2: si aprono?
7. **Design**: quello che DESIGN.md vieta, testo tagliato, gergo, numeri che non tornano fra una schermata e l'altra, testi motivazionali.

## Resoconto
Al massimo 25 problemi, ognuno: gravità (blocca / grave / medio / piccolo), come riprodurlo, che cosa ti aspettavi, file e riga se lo sai. Prima i più gravi. Poi tre righe su ciò che funziona bene e ciò che non hai provato.
Verifica ogni problema due volte: niente ipotesi. Mai codice delle soluzioni ufficiali nel resoconto.
