# Incarico: motore dell'allenamento (fase 3)

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`, sempre percorsi assoluti qui dentro. La cartella principale e la porta 8765 sono
dello studente: non toccarle.

**Obiettivo**: un errore fatto oggi torna domani; l'app dice cosa allenare adesso e stima il voto dichiarando quanto è incerta.

**Puoi toccare**: `simulatore/**` tranne `aiuti/`, `etichette.json` e le cartelle delle singole varianti; `tests/**`. Un altro agente lavora adesso su `web/**`.
**Contratto**: `INTERFACCE.md`, sezione "Fase 3" (vincolante), più le sezioni precedenti. Se qualcosa non torna o è ambiguo, scegli il caso più semplice e segnalalo.

## Cosa costruire
1. `simulatore/allenamento.py`: classificazione, catene di ripasso, varianti, da_fare, calendario, prossima simulazione, previsione. Funzioni pure.
2. Tabella `errore`, colonna `ripasso`, API nuove, prove sigillate, `Prova.sigillata`. La migrazione della fase 2 non è ancora uscita: estendi quella, ma un database già
   passato dalla fase 2 senza queste colonne si deve aprire comunque.
3. Varianti nel catalogo, comando `uv run simulatore varianti`, controllo con impronta. Crea **una** variante di prova finta dentro i test, non in `simulatore/varianti/`: quelle vere
   le scrive un altro agente. Senza la cartella tutto funziona. La copia pulita non contiene mai `program.soluzione.py`, `sbagliate/`, `variante.json`.
4. Aggiungi `breve` e `tipo` agli esercizi in `/api/prove` e `/api/prove/{id}`. `/api/oggi` risponde sotto 200 ms con 60 sessioni.

## Attenzione
- Durante una prova intera `/api/oggi` non deve svelare nulla di quella prova oltre a quello che si sa già.
- L'intervallo della previsione con 1, 2, 3 e 10 simulazioni ha senso? Con risultati tutti uguali non deve diventare finto-preciso.
- Giorni: una sessione consegnata all'1 di notte conta per quel giorno di calendario.
- Se lo studente salta tre giorni gli arretrati non devono seppellirlo: `da_fare` resta entro circa 120 minuti e dà prima ciò che vale di più.

## Finito quando
- Un test per ogni regola del contratto, più una simulazione di 19 giorni di uno studente finto (con errori, giorni saltati, aiuti usati) che controlla: niente scadenze dopo il 9
  gennaio, nessun esercizio sigillato proposto prima, mai lo stesso esercizio due volte in `da_fare`, ogni errore torna il giorno dopo, `da_fare` mai vuoto prima dell'11.
- Tutti i test passano, a gruppi, al massimo 3 insieme.
- Resoconto breve: scelte fatte dove il contratto era ambiguo, esempi veri di `da_fare` e di previsione (solo etichette), limiti. Niente codice di soluzioni. Niente commit.
