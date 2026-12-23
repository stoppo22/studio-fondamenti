# Incarico: lettura indipendente delle varianti generate

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`, **sola lettura**. Lavora solo in `/private/tmp/claude-501/s/249168395916/scratchpad/lettura`. Mai la cartella principale, mai la porta 8765.

**Obiettivo**: scoprire se un testo in `simulatore/varianti/<slug>/program.vuoto.py` è ambiguo, falso o diverso da ciò che il grader controlla. Le 24 varianti le ha scritte un altro.

1. Per ogni variante leggi **solo** `program.vuoto.py`, come uno studente all'esame. Non aprire `program.soluzione.py`, `sbagliate/`, `grade.py`, i file attesi né `variante.json`. Scrivi tutte e 24 le soluzioni prima di lanciare qualsiasi test.
   Annota ogni punto in cui hai dovuto indovinare.
2. Valuta con `runner.valuta` (vedi `catalogo.controlla_variante`). Per ogni test fallito decidi di chi è la colpa: tua (svista reale, il testo lo dice: cita la frase) o del testo o del test.
3. Solo ora apri i grader: che cosa chiede il testo che nessun test controlla? Un errore comune passerebbe? Scrivi per ogni variante la soluzione sbagliata più credibile che ti viene in mente e guarda se passa.
4. Confronta la tua soluzione con quella ufficiale su qualche centinaio di input casuali legali secondo il testo: dove differiscono?
5. Gli esercizi `ex`: una soluzione ricorsiva normale passa il controllo della ricorsione anche sui casi piccoli, oppure il grader la rifiuta e il testo non avvisa?

**Resoconto** (niente codice): una riga per variante con esito (a posto / da correggere) e, per quelle da correggere, frase esatta del testo, che cosa non va, correzione proposta. In fondo i test da aggiungere. Niente commit.
