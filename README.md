# Simulatore d'esame, Fondamenti di Programmazione

Un'app per il Mac con cui preparare l'esame di Fondamenti di Programmazione (Python) di Informatica, Sapienza. Fai le prove degli anni passati nelle condizioni dell'esame, vedi dove il tuo codice sbaglia e ogni giorno trovi già scelti gli esercizi che ti servono.

Gira tutta sul tuo computer: niente account, e il codice che scrivi resta lì.

![La schermata Oggi: esercizi del giorno, voto previsto e punti persi per argomento](docs/oggi.png)

*Schermata con dati di prova.*

## Cosa fa

**Simula l'esame.** 47 prove vere, 23 nel formato attuale: 7 esercizi, 32 punti, soglia 18, 3 ore. Hai editor, terminale e salvataggio automatico; se chiudi, riprendi da dove eri. Il voto lo dà il `grade.py` originale della prova.

**Ti fa capire gli errori.** Il tuo risultato sta accanto a quello atteso, con le differenze evidenziate anche su immagini e alberi. Puoi rivedere l'esecuzione un passo alla volta, con le variabili e l'albero delle chiamate ricorsive.

**Ti aiuta senza darti la risposta.** Negli esercizi singoli hai tre aiuti: una domanda, un'idea, uno schema. Mai codice. La soluzione si apre solo dopo la consegna.

![Un esercizio con gli aiuti a sinistra e il confronto fra due alberi a destra](docs/aiuti-e-confronto.png)

**Ti dice cosa ripassare.** Quello che sbagli torna il giorno dopo, poi in una variante. Il voto previsto è sempre un intervallo, e con pochi dati te lo dice.

![L'esecuzione passo passo di una funzione ricorsiva su un albero](docs/passo-passo.png)

## Installazione

Serve un **Mac**: il tuo codice viene eseguito in un ambiente isolato che usa una funzione di macOS. Su Windows e Linux non funziona.

Servono anche [uv](https://docs.astral.sh/uv/) e [Node.js](https://nodejs.org/) 22 o successivo. Con [Homebrew](https://brew.sh/):

```bash
brew install uv node
```

Scarica l'app e, al suo interno, le prove d'esame:

```bash
git clone https://github.com/stoppo22/studio-fondamenti.git
cd studio-fondamenti
git clone --depth 1 https://github.com/struggling-student/PythonExercises.git materiale/PythonExercises
```

Prepara l'interfaccia e controlla le prove (si fa una volta sola):

```bash
(cd web && npm ci && npm run build)
uv run simulatore importa
```

Alla fine devi leggere `47 verificata, 7 parziale, 7 esclusa, 2 doppione`.

## Uso

```bash
uv run simulatore
```

Si apre nel browser. Per chiuderla premi `Ctrl+C` nel terminale.

1. **Comincia da una simulazione intera**: dice da dove parti. Se non hai 3 ore, da **Prove** puoi fare un esercizio singolo.
2. **Compila nome, cognome e matricola** in cima a `program.py`. Senza, il voto è zero.
3. **Dopo la consegna conferma la causa di ogni errore** (tasti `1`-`5`, poi `Invio`): serve a scegliere i ripassi.
4. **Ogni giorno apri Oggi** e segui l'elenco.

| Tasti | Cosa fanno |
|---|---|
| `⌘↵` | lancia `grade.py` |
| `⌘⇧↵` | consegna |
| `⌃1`-`⌃7` | va all'esercizio |
| `⌃⇧H` | apre il prossimo aiuto (esercizi singoli) |
| `?` | mostra tutte le scorciatoie |

### Se il tuo esame è in un'altra data

L'app è impostata sull'appello dell'11 gennaio 2027. Per cambiarlo modifica `DATA_ESAME`, `ULTIMO_RIPASSO` e `APERTURA_SIGILLATE` all'inizio di [`simulatore/allenamento.py`](simulatore/allenamento.py). L'ultima è la data da cui propone tre prove recenti, tenute da parte per le simulazioni finali.

### I tuoi dati

Sono nella cartella `dati/`, che non finisce su GitHub. Copiala ogni tanto altrove: se la cancelli perdi i progressi.

## Da sapere

- **Passare tutti i test non vuol dire che sia giusto.** Alcuni test ufficiali sono deboli: in una prova di febbraio 2026 si prende il punteggio pieno anche ignorando una regola del testo.
- **Il formato può cambiare** da un professore o da un anno all'altro: controlla quello del tuo corso.
- **24 esercizi sono varianti generate**, sempre segnate come tali. Soluzione e test sono stati verificati.
- **Difficoltà e minuti degli esercizi sono stime.**
- **Spoiler:** le soluzioni delle varianti sono in `simulatore/varianti/`. Non aprirle prima di aver provato.

## Per chi vuole metterci le mani

Python 3.13 con Starlette e SQLite, interfaccia in React e TypeScript con l'editor Monaco.

```bash
uv run pytest
(cd web && npx vitest run)
```

L'architettura è in [`PLAN.md`](PLAN.md), i moduli in [`INTERFACCE.md`](INTERFACCE.md), le regole grafiche in [`DESIGN.md`](DESIGN.md). Se modifichi `web/src`, rilancia `npm run build` dentro `web/`.

## Crediti

Testi, `grade.py` e soluzioni delle prove vengono da [struggling-student/PythonExercises](https://github.com/struggling-student/PythonExercises) e appartengono ai rispettivi autori. Progetto di uno studente, non collegato all'università.
