# Incarico: correzioni dell'interfaccia dopo il critico (fase 3)

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`, percorsi assoluti qui dentro. Mai la cartella principale, mai la porta 8765 (né la 8802). Puoi toccare solo `web/**`.
Leggi in `INTERFACCE.md` "Correzioni dopo il critico": il motore la sta realizzando adesso un altro agente. Regole grafiche in `DESIGN.md`.

1. **Dati anagrafici mancanti** (grave). Se `esito.dati_mancanti`: il titolo dice "0: mancano nome, cognome o matricola", sotto "Con i dati avresti preso 21 punti." (`totale_con_dati`), e per il resto il report è
   quello normale (test veri, cause, analisi). Mai "sys.exit", mai "I test valevano 0 punti". Regge anche le sessioni vecchie con `tipo: "dati_mancanti"`: "I test non sono stati eseguiti".
   Prima di consegnare, se mancano, la finestra lo dice per prima cosa e offre "Compila i dati" (porta alla riga nell'editor) come azione principale; si può consegnare lo stesso.
2. **Giorno della simulazione** (medio). Se `prossima_simulazione.quando === "oggi"` la simulazione va **sopra** la lista con il pulsante primario; la lista sotto diventa "Se oggi non hai 3 ore" con pulsanti secondari.
3. **Sigillate** (grave). La finestra di conferma e la scritta in Prove compaiono solo se `sigillata` è vero: dal 2 gennaio il motore lo mette a falso. Nessuna data confrontata nell'interfaccia.
4. **Giorno dell'esame**. `giorni === 0`: "Oggi c'è l'esame." senza lista né simulazione, con il voto previsto e i tipi sotto. `giorni < 0`: "L'esame è passato." e lo stesso. In alto niente "0 giorni" né numeri negativi.
5. **Minuti**. "Da fare oggi: 95 minuti" e, se `minuti_oggi` > 0, "già fatti 25".
6. **Classificare in fila**. Dopo la conferma l'app passa al prossimo esercizio da confermare dello stesso report (scorrendo l'elenco, fuoco sulla causa proposta); finiti quelli, compare "Prossimo report da
   classificare" se `GET /api/oggi` ne ha altri, altrimenti "Hai classificato tutto". Da Oggi si apre il primo e poi si va avanti solo con `1-5` e `Invio`.
7. **Oggi si aggiorna** quando la finestra torna in primo piano (`visibilitychange`, `focus`) e quando cambia il giorno. Senza lampeggi né perdita del fuoco.
8. **Dove perdi punti**: la colonna del tempo ha un'intestazione ("Minuti, attesi"), non va a capo a 1280 e 1440; sotto, in piccolo, "Conta il primo tentativo di ogni esercizio."
9. **Tempi** scritti in un modo solo: "meno di 1 min", ovunque (report intero, report di esercizio, Oggi).
10. **Conferma** non cade da sola su una seconda riga: le cinque cause e Conferma stanno in una riga a 1440; a 1280, se non ci stanno, va a capo il gruppo in modo ordinato con Conferma allineata a sinistra sotto le cause.
11. `giorni`, frasi e motivi arrivano dal motore: non riscriverli.

**Finito quando**: `npx tsc --noEmit`, `npx vitest run`, `npm run build` puliti; test nuovi per la logica nuova; screenshot in `web/scatti/fase3b-*.png` dei punti 1, 2, 4, 6, 8, 10 a 1280x720 e 1440x900, chiaro e scuro
(vanno bene risposte finte nella forma del contratto), guardati da te uno per uno. Resoconto breve: fatto, non provato, dubbi. Niente codice, niente commit.
