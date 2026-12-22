# Incarico: correzioni del motore dopo il critico (fase 2)

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`. Usa sempre percorsi assoluti qui dentro. La cartella
principale e la porta 8765 sono dello studente: non toccarle.

**Puoi toccare**: `simulatore/**` tranne `simulatore/aiuti/`, `tests/**`. Un altro agente lavora adesso su `web/**`: non toccarlo.
`percorsi.progetto()` e la sandbox in `runner.comando_sandbox` li ho appena cambiati io: non allentarli.

**Contratto**: `INTERFACCE.md`, "Fase 2" e "Aggiunte dopo il critico". Se qualcosa non torna, segnalalo, non cambiarlo.

## Principio
La frase del confronto nomina l'errore che toglie punti, in parole che uno studente capisce al volo, e non afferma mai una cosa falsa
sul suo codice. Se non si può sapere la causa, dire solo ciò che si sa.

## Da correggere
1. **Ricorsione non usata.** Oggi: "la tua non richiama se stessa", falso se la ricorsione c'è. Distingui guardando il codice (`ast`) e la traccia:
   - la funzione dell'esercizio (o una sua funzione di aiuto) è ricorsiva ma su questo input non avviene nessuna chiamata ricorsiva:
     dillo, e che il grader vuole almeno una chiamata anche su un albero di un solo nodo (di solito si ottiene togliendo il controllo
     prima della chiamata e gestendo `None` nel caso base);
   - la ricorsiva è definita dentro un'altra funzione: va spostata fuori, al livello del file;
   - nessuna ricorsione: la frase attuale;
   - esercizio non svolto (corpo vuoto o `pass`): "La funzione non è ancora scritta: ritorna None."
   Verifica col grader vero ciò che la frase afferma. La parte del valore non deve dire "non ha dato un risultato" se il risultato c'è.
   Prove: 2025-06-23 ex1 (test_ex1_1), 2026-02-16-ALMZ ex1, 2022-2023 Esame-5 ex2.
2. **Albero modificato sul posto** e confrontato come stringa dal grader (2025-06-23 ex1, test_ex1_2): parte "albero" con i due alberi e i nodi
   diversi, frase sull'albero, niente muro di `| | None`. Se è sbagliato anche il ritorno, entrambe le parti hanno il lato "mio".
3. **Errore che non toglie punti** (2022-23 Esame-3 func2: `list_all` riassegnata e ritornata): se il grader ignora il ritorno e controlla
   l'argomento, frase e prima parte parlano dell'argomento ("La lista list_all non è stata modificata: assegnare list_all = ... crea una lista nuova"
   solo se è davvero così).
4. **Vincoli per superare**: `Esito.vincoli`, `Esito.dati_mancanti`, `superato` corretto. Leggi la regola dal testo della prova. Controlla su
   tutte le prove usabili quali l'hanno e quali no: almeno 2022-23 (Esame-1..7), 2023-24, 2025-06-23, 2025-09-15; nessuna del 2025-26.
5. **Versione**: `Esito.versione`, `?versione=` per confronti e passi, immagini comprese.
6. **`da` e `origine`** nelle sessioni di esercizio. La migrazione della fase 2 non è ancora uscita: aggiungi la colonna lì.
7. **Soluzione della prova gemella**: con un esercizio in corso, la soluzione dello stesso esercizio riciclato in un'altra prova risponde 403. Vale
   per l'esercizio corrispondente secondo `simili`, non per tutta la prova. Caso: func1 di 2025-04-02 in corso, soluzione da 2022-23 Esame-2.
8. **Frasi e righe**:
   - "La lista è diversa dall'elemento in posizione 5" → "Il primo elemento diverso è quello di indice 5: hai X invece di Y." (accorcia i valori lunghi).
   - Liste e tuple della stessa lunghezza: confronto indice per indice; `difflib` solo se le lunghezze sono diverse.
   - Insiemi e chiavi in ordine naturale: numeri e tuple di numeri come numeri; stringhe come stringhe; misti, ordine stabile per tipo.
   - `None` con testo stampato che contiene il valore atteso → "La funzione stampa il risultato ma non lo ritorna: serve return."
     Se ha stampato altro → "La funzione ritorna None: manca un return?" solo se nel codice non c'è un `return` con valore; altrimenti la frase attuale.
   - Dizionari annidati: scendi fino alla prima differenza vera e dilla col percorso ("Alla chiave 'ex2/A', chiave '.txt'...").
   - Oggetti senza un valore leggibile (`map`, `filter`, generatori): niente differenza per l'indirizzo; "La funzione ritorna un oggetto map: trasformalo in lista con list(...)."
9. **`sys.exit`**: `Esito.errore` con la riga se si conosce; confronto degli altri test "non_eseguito", mai "Il test passa".
10. **Doppioni**: se "Risultato" e "Argomento X dopo la chiamata" sono lo stesso albero o la stessa struttura con le stesse differenze, una parte sola.

## Finito quando
- Un test per ogni voce, con programmi inventati da te (mai pezzi di soluzioni ufficiali). Tutti i test passano: lanciali a gruppi, al massimo 3 insieme.
- Su almeno 200 combinazioni prova-test con programmi sbagliati (parti da `/private/tmp/claude-501/s/249168395916/scratchpad/mutanti.py`, copiandolo
  nella tua cartella temporanea): stato del confronto sempre coerente col voto, nessun fallimento senza una parte diversa o una frase che lo spiega.
- Resoconto breve: per ogni voce fatto o no, frasi nuove testuali, limiti rimasti, tempi. Niente codice di soluzioni. Niente commit.
