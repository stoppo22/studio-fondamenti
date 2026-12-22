# Incarico: aiuti in tre livelli

Cartella di lavoro: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`. Non uscire da qui.

## Obiettivo
Per ogni esercizio, tre aiuti che fanno ragionare uno studente bloccato, senza mai dargli codice. Sono scritti adesso e letti
durante lo studio: nessuno li correggerà dal vivo, quindi devono essere giusti.

## File che puoi toccare
`simulatore/aiuti/<prova_id>.json`, `tests/test_aiuti.py`. Nient'altro.

## Fonti
`dati/catalogo.json`: testo, firma, test di ogni esercizio. `materiale/PythonExercises/Esami/<prova_id con "/" al posto di "__">/`: grader, file
dei test, soluzioni (`program*.py`). La soluzione serve a te per controllare che l'aiuto porti davvero a un risultato che passa i
test. Se la soluzione ufficiale è contorta e ce n'è una più semplice, porta alla più semplice, dopo averla provata su una copia
nella cartella temporanea.

## Ordine
1. Le 14 prove `2025-2026`. 2. Le altre con `formato_attuale`. 3. Le rimanenti `verificata`.
Un file per prova, completo prima di passare alla successiva.

## Formato
`{ "func1": { "domanda": str, "idea": str, "schema": [str, ...] }, ... }`

- **domanda** (una o due frasi). Una domanda che fa notare ciò che di solito sfugge: un caso limite, una parola del testo, cosa serve
  sapere prima di cominciare. Si risponde con carta e penna. Non è "hai pensato a usare un dizionario?".
- **idea** (due o tre frasi). Il ragionamento che sblocca: cosa conviene tenere a mente mentre si scorre, in che ordine fare le cose,
  per la ricorsione cosa restituisce la chiamata su un pezzo più piccolo e come si ricompone. Può nominare una struttura dati.
- **schema** (da 3 a 7 righe). I passi in italiano, nell'ordine, casi base compresi. Chi lo segue sa cosa scrivere ma
  deve ancora scriverlo. L'ultima riga può segnalare la trappola del grader (ricorsione controllata, ordine, a capo finale).

Regole:
- Mai codice, nemmeno in mezzo alla frase: niente espressioni Python, `def`, `for x in`, `.append(`, `[::-1]`, operatori come `==` o `%`.
  Si possono nominare i nomi che sono già nel testo dell'esercizio e, solo in idea e schema, una funzione della libreria standard
  per nome ("sorted", "strip").
- Mai nomi di variabili o funzioni della soluzione che non siano nel testo.
- Ogni livello dice qualcosa di nuovo e il primo non svela l'idea.
- Specifici di quell'esercizio: se la frase andrebbe bene per un altro, riscrivila.
- Italiano piano, seconda persona, frasi brevi. Niente incoraggiamenti, niente lineette, niente esclamativi.
- Controlla il testo contro il grader: se si contraddicono, l'aiuto segue il grader e lo dice.

Esempio di tono, su un esercizio inventato ("restituisci la parola più lunga; a parità la prima in ordine alfabetico"):
domanda: "Se due parole hanno la stessa lunghezza, quale delle due deve uscire? Prova con 'sole' e 'mare' prima di scrivere."
idea: "Cercare il massimo non basta, perché a parità di lunghezza conta un secondo criterio che va nel verso opposto. Conviene decidere
prima come si confrontano due parole, poi scorrere una volta sola tenendo la migliore vista finora."
schema: "Dividi il testo in parole e togli la punteggiatura." / "Tieni da parte la migliore vista finora, all'inizio nessuna." / ...

## Finito quando
- `tests/test_aiuti.py` controlla su tutti i file: ogni esercizio verificato ha i tre livelli, lunghezze (domanda e idea sotto i 400
  caratteri, ogni riga di schema sotto i 200), nessun segno di codice, nessun identificatore della soluzione assente dal testo,
  nessuna frase ripetuta fra esercizi. Il messaggio di errore del test indica prova ed esercizio, mai codice della soluzione.
- Hai riletto ogni aiuto accanto al testo e al grader, non solo fatto passare il test.

Non mostrare codice di soluzioni nel riassunto o nell'output dei comandi. Niente commit.
Riporta: quante prove complete, quali restano, dove testo e grader si contraddicono.
