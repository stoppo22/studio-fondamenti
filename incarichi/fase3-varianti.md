# Incarico: varianti generate (fase 3)

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`, sempre percorsi assoluti qui dentro. La cartella principale e la porta 8765 sono
dello studente: non toccarle.

**Obiettivo**: 24 esercizi nuovi da usare nel ripasso, quando lo studente ha già rifatto bene quello vero. Devono allenare la stessa idea senza potersi risolvere a memoria.

**Puoi toccare**: `simulatore/varianti/<slug>/**`. Non `simulatore/varianti/verificate.json` (lo scrive il motore). Un altro agente lavora adesso sul resto di `simulatore/` e su `tests/`.
**Contratto**: `INTERFACCE.md`, "Varianti generate". I valori di `tipo` e `concetti` sono quelli di `incarichi/fase3-etichette.md`.

## Quali
Guarda `simulatore/etichette.json`: le prove 2025-26 dicono che cosa pesa. Indicativamente: 4 alberi binari, 2 alberi n-ari, 4 combinazioni e giochi, 2 ricorsione su sequenze, 2 cartelle,
3 file di testo, 3 immagini, 2 dizionari, 1 matrici, 1 liste. Difficoltà come gli esercizi veri dello stesso tipo, con qualche 3. Gli `ex` sono ricorsivi e il grader lo controlla.

## Come deve essere ognuna
- **Testo** nello stile delle prove 2026: cosa riceve, cosa ritorna o modifica, un esempio svolto, i casi particolari detti chiaramente. Nessuna ambiguità: chi legge solo il testo passa
  tutti i test. L'esempio nel testo è vero: controllalo eseguendo la soluzione.
- **Idea nuova**, non il testo di una prova con altri nomi. Nessun pezzo copiato dalle soluzioni ufficiali. Confronta con i 291 `breve`: se somiglia a uno, cambia.
- **Grader** con la stessa struttura di quelli del 2026 (`testlib.py`, `DEBUG`, controllo della ricorsione, `grade.csv`); prendi `testlib.py`, `tree.py`, `images.py`, `png.py` da una prova vera quando servono.
  Almeno 5 test: uno normale, uno grande, e i casi limite che contano (vuoto, un elemento, `None`, doppioni, parità). Nessun test dà nel nome la soluzione. Punti uguali per test, totale come un
  esercizio vero (2, 4, 6).
- **Soluzione** pulita, a livello di uno studente bravo del primo anno, niente trucchi. **Sbagliate**: almeno 3, errori credibili (caso limite dimenticato, padre invece di figlio, ordine
  sbagliato, stampa invece di ritorno), ognuna bocciata da almeno un test ma non da tutti quando possibile.
- `program.vuoto.py` ha nome, cognome, matricola come le prove, il testo nella docstring sopra la funzione, il corpo `pass`.
- `breve`: massimo 60 caratteri, senza svelare come si fa.

## Finito quando
- Un tuo script, in una cartella temporanea, controlla tutte e 24 eseguendole con `runner.valuta` o con `grade.py` in una copia: soluzione piena, vuoto zero, sbagliate bocciate, esempi del testo veri,
  nessun test che dipende dall'ordine di un insieme, dall'ora o dal caso. Quando il motore ha pronto `uv run simulatore varianti`, passa anche quello.
- Hai scritto per ogni variante una **seconda** soluzione partendo solo dal testo, con un'altra strategia: se non passa, il testo o i test sono sbagliati, correggi loro.
- Resoconto breve: elenco (slug, tipo, difficoltà, breve), quante correzioni ha portato la seconda soluzione, dubbi. Niente codice. Niente commit.
