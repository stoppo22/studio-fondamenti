# Incarico: correzioni all'interfaccia della fase 1

Hai a che fare con un'app già funzionante in `web/`. Un critico l'ha usata come studente e ha trovato i difetti
qui sotto. Correggili tutti. Leggi `DESIGN.md` (vincolante), `INTERFACCE.md` (in fondo le aggiunte appena fatte al
motore), `bozze/a-regolo.html`.

**Puoi toccare solo `web/**`.** Il motore (`simulatore/`, `tests/`) lo sta modificando qualcun altro proprio ora.
Niente commit, niente nuove dipendenze, niente altri agenti. Alcune modifiche recenti in `web/src` sono già
volute: `pass` selezionato saltando a un esercizio, esercizio aperto per primo nel pannello Test, nome della prova
nel report, `DA_TENERE`, frasi ricomposte in `logica/testo.ts`. Tienile.

## Gravi
1. **Codice perso con due schede.** Tutte le schede scrivono la stessa chiave `codice.<sid>`: la copia non salvata di
   una scheda viene cancellata dall'altra. Ogni scheda deve avere la sua copia (id di scheda in `sessionStorage`;
   attenzione: duplicando una scheda, `sessionStorage` viene copiato). All'apertura si guardano tutte le copie
   sporche della sessione: quelle diverse dal testo del server non si perdono e non si applicano di nascosto se
   sono di un'altra scheda. Riprodurre: A salva, B scrive e va in conflitto, A scrive ancora, si chiude B: il testo
   di B deve restare recuperabile.
2. **Testi messi da parte irrecuperabili.** L'avviso promette che il testo scartato resta nel browser, ma nessuna
   schermata lo mostra. Aggiungi un punto solo, raggiungibile dall'esame e dal report, con data e ora, "Leggi",
   "Copia" e, nell'esame, "Rimetti nell'editor" (annullabile con ⌘Z). Vale anche per le copie orfane del punto 1.
3. **Modifiche dal terminale.** Quando il battito riporta una `versione` più alta della pagina: se la pagina non ha
   modifiche in sospeso, rileggi e aggiorna l'editor conservando cursore e annullamento; se ne ha, si va nel conflitto
   già esistente. Attenzione alla corsa con una PUT appena partita: la versione alta può essere la propria.
   L'avviso di conflitto deve citare anche il terminale come possibile causa.
4. **Prova bruciata con un tasto.** "Comincia" e Invio sulla riga aprono una finestra di conferma: nome, durata,
   punti, esercizi, "Il tempo parte subito". Per le prove `DA_TENERE` aggiungi: "È tra le più recenti: vale come
   simulazione finale solo se non l'hai mai vista." e il fuoco iniziale va su "Annulla". Vale anche per "Rifai la
   prova". `Prove`: metti le tre `DA_TENERE` in fondo all'elenco delle prove attuali.

## Medi
5. **Frasi spezzate fra prosa e riquadri.** Rifai la classificazione in `logica/testo.ts` ragionando per paragrafo e non
   per riga, con tre tipi: *prosa* (va a capo), *codice* (monospaziato che va a capo, con rientro delle righe
   continuate) e *disegno* (alberi, tabelle, matrici: monospaziato che scorre, mai riflesso). Una frase non deve mai
   dividersi fra due tipi; un elenco puntato è tutto dello stesso tipo; due parametri su righe diverse non si
   fondono. Un albero storto resta il danno peggiore: nel dubbio fra prosa e disegno vince il disegno.
   Verifica guardando i testi di TUTTE le prove con `formato_attuale` (script tuo che li rende in una pagina con lo
   stesso componente, più screenshot). Le peggiori erano 2026-06-23, 2025-01-20, 2025-09-15, 2025-06-23, 2025-04-02,
   2022-2023 Esame-2, 3, 4, 5, 6, 7. Aggiungi ai test casi inventati da te con la stessa forma.
6. **Riga dell'errore.** Ogni test ora può avere `riga`. Mostrala come collegamento "riga 42" accanto al tipo di errore;
   nel report porta alla riga nel codice consegnato. Raggruppa test dello stesso esercizio con lo stesso messaggio:
   "test_a, test_b, test_c" una volta sola, senza nascondere quanti sono.
7. **Interrompi.** Durante `/esegui`, accanto ai secondi, un pulsante "Interrompi" che chiama `/interrompi`. Il 409
   `interrotto` non è un errore: "Esecuzione interrotta." Resta visibile l'esito precedente.
8. **`totale_severo` diverso da `totale`.** Voto grande, elenco Prove, finestra di consegna e regolo usano lo stesso
   numero: quello severo, che è il voto d'esame. Accanto, in chiaro: "grade.py dice 8 perché ha DEBUG = True, ma ex2
   non è ricorsivo". L'esercizio non ricorsivo compare come perso, anche in "Hai perso".
9. **Fuoco dopo le finestre.** Chiusa una finestra, il fuoco torna dov'era; se quell'elemento non c'è, all'editor.
   Anche dopo gli avvisi con pulsante. Inoltre `Esc` dentro l'editor NON deve più togliere il fuoco: chi scrive preme
   Esc di continuo e perderebbe i tasti successivi. Per uscire col Tab resta `⌃⇧M`; aggiorna l'elenco in `?`.
10. **Report senza codice né testo.** Nel dettaglio dell'esercizio scelto aggiungi "Il tuo codice" (solo le sue righe,
    numerate come nel file, sola lettura, colorato come nell'editor) e "Testo dell'esercizio", richiudibili.
    Il codice è aperto per gli esercizi con punti persi. Nessuna soluzione ufficiale: arriva in fase 2.
11. **1280x720: solo 14 righe di codice.** `⌘J` apre e chiude il pannello in basso; la scelta si ricorda; lanciare
    grade.py o `⌃\`` lo riapre. Sotto gli 800 px di altezza il pannello parte più basso.

## Minori
12. Alla ricarica cursore e scorrimento tornano dov'erano.
13. Linguette dati: prima gli input, poi gli `expected`; al massimo 4, scelte fra i file citati nel testo dell'esercizio
    se ce ne sono. "Altri file" raggruppato per cartella con `optgroup`.
14. Con un errore di sintassi la linguetta dice "Test: non eseguiti". Un corpo rimasto uguale a quello del testo
    iniziale (es. `return []`) conta come non svolto: confronta con la funzione iniziale; se dal lato web non puoi
    ottenerla, usa la regola: solo `pass`, `...` o un `return` di una costante vuota, con tutti i test falliti.
15. "Ingrandisci" sceglie il fattore intero che riempie il pannello (un'immagine 10x10 non resta 80 px).
16. "Func 1: 2 punti" come prima riga del testo ripete il titolo: toglila se dice solo nome e punti, tieni l'eventuale resto.
17. Regolo: i punti seguono il nome dell'esercizio, come nella bozza, non stanno attaccati a quello dopo.
18. Contrasto del testo `--tempo` su `--sel` in chiaro: almeno 4,5:1, senza introdurre colori fuori da `DESIGN.md`
    (se serve ritoccare il token, dimmi il valore nel riassunto).

## Finito quando
1. `npx tsc --noEmit`, `npx vitest run` e `npm run build` puliti, con test sulle parti pure cambiate.
2. Provato in Chrome headless con un tuo profilo temporaneo e un tuo server su una porta fra 8820 e 8829, con
   `SIMULATORE_DATI` in una tua cartella temporanea nuova (`uv run --no-sync simulatore importa`, circa 15 s).
   Il motore potrebbe cambiare mentre lavori: se `versione`, `riga` o `/interrompi` non ci sono ancora, riprova più tardi.
   Non usare la porta 8765, la 8801, né `dati/`. Ferma solo i tuoi processi, per pid.
   Prova almeno: i punti 1, 2, 3, 4, 7, 9 per intero, a 1440x900 e 1280x720, chiaro e scuro.
3. Screenshot aggiornati in `web/scatti/`.
4. Mai codice delle soluzioni a schermo, nei log o nel riassunto. I codici di prova scrivili tu, sbagliati.

Niente comandi oltre un minuto circa. Riassunto finale di massimo 20 righe: per ogni numero fatto / non fatto e come
l'hai verificato; poi i dubbi. Niente codice.
