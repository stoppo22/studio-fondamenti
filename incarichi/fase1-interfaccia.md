# Incarico: interfaccia della fase 1

## Obiettivo
Costruire in `web/` le tre schermate Prove, Esame e Report. Lo studente deve poter fare una simulazione
di 3 ore dall'inizio alla consegna, chiudere e riprendere, senza perdere una riga di codice.

## Leggi prima
`DESIGN.md` (vincolante), `INTERFACCE.md` (API), `bozze/a-regolo.html` e `bozze/scatti/a-regolo-*.png`
(aspetto da raggiungere). Il motore in `simulatore/` funziona già: non toccarlo, segnala i difetti.

## File che puoi toccare
Solo `web/**`. Niente commit.

## Stack
Vite, React 19, TypeScript in modalità strict, `monaco-editor`, `@xterm/xterm`, `@xterm/addon-fit`,
`@fontsource-variable/archivo` (asse larghezza), `@fontsource-variable/jetbrains-mono`; sviluppo: `vitest`.
Nessun'altra dipendenza: niente router, librerie di componenti, CSS-in-JS, librerie di stato o di icone.
CSS in file normali, con i token di `DESIGN.md` come variabili. Tutto servito in locale, nessuna richiesta a rete.
Di Monaco includi solo editor e Python, con il worker impacchettato da Vite. `npm run build` scrive `web/dist/`.
In sviluppo il proxy di Vite deve far passare `/api` e WebSocket rispettando i controlli di Host e Origin del server.

## Comportamento

**Salvataggio.** 800 ms dopo l'ultimo tasto, su `⌘S`, quando la finestra perde il fuoco e prima di ogni
esecuzione o consegna. Una sola richiesta PUT alla volta, sempre con l'ultimo testo. Ogni modifica finisce
subito anche in `localStorage`, con la versione di partenza. Se il server non risponde: avviso, tentativi
ogni 3 s, nessuna perdita. Alla riapertura, se il testo locale è più nuovo di quello del server ed è partito
dalla stessa versione, si usa quello locale e si salva. Con un 409 si ferma il salvataggio e si chiede quale
testo tenere, mostrando entrambi gli orari; non si sovrascrive mai in silenzio.

**Tempo.** Battito ogni 5 s con l'esercizio del cursore. Tra un battito e l'altro l'orologio scorre in locale;
il server ha sempre ragione. Quando la risposta dice `consegnata` si passa al report. Prima della consegna
automatica l'ultimo testo deve essere già salvato: negli ultimi 10 s salva a ogni modifica.

**Esercizio aperto.** È la funzione in cui si trova il cursore: il segmento di file che va dal testo che precede
la `def` dell'esercizio fino a quello del successivo, funzioni di aiuto comprese. Se il file è cambiato molto,
conta la `def` esatta più vicina sopra il cursore. Logica pura in un modulo a parte, con test.

**Editor.** Tema Monaco dai token, chiaro e scuro. Python, 4 spazi, parentesi abbinate, trova e sostituisci,
commento con `⌘/`, niente minimappa, legature spente, suggerimenti solo dalle parole del file. Le scorciatoie
dell'app funzionano anche con il fuoco nell'editor. Il corpo del codice si regola da 12 a 20 e si ricorda.

**Testo.** Arriva come testo semplice con disegni ASCII. Mostralo con a capo e spazi conservati: le righe di
prosa vanno a capo nel pannello, quelle allineate a colonne (alberi, tabelle, esempi) restano in JetBrains Mono
e scorrono in orizzontale. Nel dubbio, monospaziato: un albero storto è peggio di una riga lunga.

**Lancio di grade.py.** `⌘↵` salva, chiama `/esegui`, apre la linguetta Test: per ogni esercizio i quadrati, i
test falliti con il messaggio, sotto l'output grezzo richiudibile. Il regolo si aggiorna con l'ultimo esito.
Un esercizio con tutti i test falliti e la funzione ancora con solo `pass` conta come non svolto, non come sbagliato.

**Terminale.** xterm collegato al WebSocket, ridimensionato col pannello, `⌃C` funzionante, copia e incolla,
riconnessione con un avviso se cade. Prima di ogni invio di `Invio` nel terminale il codice in attesa va salvato,
così `python grade.py` vede l'ultima versione.

**File.** Linguette per `program.py`, `grade.py` e i file dati dell'esercizio aperto, da `/file`; un elenco
"Altri file" per il resto. Testo in sola lettura, immagini ingrandibili con pixel netti.

**Consegna.** Finestra con punti dell'ultima esecuzione, esercizi non svolti, dati anagrafici mancanti, tempo
rimasto. "Consegna" e "Torna alla prova". Poi report.

**Esame già aperto altrove.** Un 409 alla creazione propone "Riprendi" o "Abbandona e ricomincia".

**Report.** Come in `DESIGN.md`. "Rifai la prova" e "Torna alle prove". Mostra `totale_severo` solo se diverso.
Voto ricostruito, tempo scaduto e interruzioni sono scritti in chiaro.

**Prove.** Come in `DESIGN.md`. Le prove con `simili` già affrontate riportano "ricalca <prova>, già fatta".

**Accessibilità.** Tutto da tastiera, focus visibile, ruoli e nomi corretti, `Esc` esce dall'editor per il Tab
(`⌃M` di Monaco indicato in `?`). Rispetta `prefers-reduced-motion`. Finestra minima utile 1100 x 700.

## Finito quando
1. `npm run build` e controllo dei tipi puliti; `npx vitest run` verde sui moduli puri: esercizio dal cursore,
   coda dei salvataggi (server spento, 409, risposta lenta, testo locale più nuovo), numeri e tempi, tipo di riga del testo.
2. Hai provato nel browser integrato, con il server vero su una porta tua e `SIMULATORE_DATI` in una cartella
   temporanea: comincia, scrivi, salva, lancia, ricarica a metà, spegni e riaccendi il server, consegna, report.
3. Screenshot in `web/scatti/` (ignorata da git) di Prove, Esame e Report in chiaro e scuro a 1440x900, più:
   timeout, errore di sintassi, server spento, meno di 5 minuti, output enorme.
4. Nessun codice delle soluzioni visto, copiato o mostrato. Per i test scrivi tu codice sbagliato apposta.

Rispondi con al massimo 15 righe: cosa funziona e come l'hai verificato, difetti noti, dubbi. Niente codice.
