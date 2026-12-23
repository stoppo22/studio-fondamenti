# Incarico: etichette degli esercizi (fase 3)

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`, sempre percorsi assoluti qui dentro. La cartella
principale e la porta 8765 sono dello studente: non toccarle.

**Obiettivo**: dire per ogni esercizio che cosa allena, quanto è difficile e dove si sbaglia. Da qui l'app sceglie cosa far ripassare, trova un
esercizio simile e propone la causa di un errore.

**Puoi toccare**: `simulatore/etichette.json`, `tests/test_etichette.py`. Nient'altro.

**Quali**: tutti gli esercizi con `verificato: true` delle prove `verificata` o `parziale` in `dati/catalogo.json` (291).

## Forma
```
{ "<prova_id>": { "<es>": {
    "tipo": str,            // uno solo, dalla lista
    "concetti": [str],      // da 1 a 4, dalla lista, il più importante per primo
    "difficolta": 1|2|3,    // 1 = pochi minuti, un'idea sola; 2 = due o tre passaggi; 3 = serve un'idea non ovvia o molti dettagli
    "minuti": int,          // tempo ragionevole all'esame per uno studente preparato, multipli di 5
    "breve": str            // cosa chiede, massimo 60 caratteri, senza svelare come si fa: "Parole raggruppate per ultima lettera, su file"
} } }
```
**tipo**: `stringhe`, `liste`, `dizionari`, `file di testo`, `json`, `immagini`, `matrici`, `alberi binari`, `alberi n-ari`, `cartelle`, `ricorsione su
sequenze`, `combinazioni e giochi`. Per una func che legge un file e costruisce un dizionario conta dove sta la difficoltà.

**concetti**: `ordinamento con più criteri`, `conteggi`, `raggruppare`, `modifica sul posto`, `insiemi`, `slicing e indici`, `conversioni di tipo`,
`maiuscole e punteggiatura`, `parsing di righe`, `scrittura su file`, `formato dell'output`, `coordinate e bordi`, `disegno di figure`, `ricerca di figure`,
`rotazioni e copie`, `caso base`, `valore dai figli al padre`, `valore dal padre ai figli`, `accumulo nella ricorsione`, `profondità e livelli`, `percorsi`,
`costruzione di alberi`, `modifica di alberi`, `esplorazione di cartelle`, `generare tutte le combinazioni`, `evitare doppioni`, `simulazione a passi`,
`massimo e minimo`, `aritmetica`, `unione di dati da più fonti`.
Se per almeno 4 esercizi manca una voce importante puoi aggiungerla: dillo nel resoconto.

## Come
Leggi ogni testo (`esercizi[].testo`) e, solo per giudicare difficoltà e concetti, la soluzione in `materiale/`. Leggi davvero tutti i 291, prova per prova: niente
regole automatiche sulle parole chiave. Tieni un metro solo per la difficoltà, confrontando fra loro esercizi dello stesso tipo. Gli esercizi riciclati (`simili`) quasi
identici hanno le stesse etichette, salvo differenze vere.

## Finito quando
`tests/test_etichette.py` passa: copertura esatta dei 291, valori ammessi, `breve` entro 60 caratteri, senza nomi di funzione né codice, e nessun `breve` identico fra
esercizi non riciclati. Resoconto: quanti per tipo e per difficoltà, minuti totali medi per prova del 2025-26 (devono stare fra 90 e 180), dubbi. Niente codice di soluzioni.
Niente commit.
