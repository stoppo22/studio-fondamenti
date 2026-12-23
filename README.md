# Simulatore d'esame, Fondamenti di Programmazione

Fai le prove d'esame di Fondamenti di Programmazione (Python, Informatica, Sapienza) come all'esame vero, vedi dove il codice sbaglia e ogni giorno trovi già scelti gli esercizi che ti servono.

Funziona su **Windows, Mac e Linux**. Niente account: quello che scrivi resta sul tuo computer. L'app usa internet solo per scaricare le prove e per vedere se c'è una versione nuova.

![La schermata Oggi: esercizi del giorno, voto previsto e punti persi per argomento](docs/oggi.png)

## Come si apre

Servono tre comandi, una volta sola. Python non serve averlo già.

**1. Installa uv**, il programma che pensa a tutto il resto. Apri il terminale (su Windows cerca **PowerShell** nel menu Start) e incolla:

Windows
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
Mac e Linux
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**2. Chiudi il terminale, riaprilo** e installa il simulatore:

```bash
uv tool install https://github.com/stoppo22/studio-fondamenti/archive/main.zip
```

**3. Aprilo:**

```bash
simulatore
```

La prima volta scarica le prove d'esame e le controlla: aspetta un minuto o due (di più se il computer è lento), poi si apre da solo nel browser. **Le volte dopo basta il comando `simulatore`.** Per chiuderlo premi `Ctrl+C` nel terminale.

<details>
<summary>Qualcosa non va?</summary>

- **"uv" o "simulatore" non viene riconosciuto**: chiudi il terminale e riaprilo. Se non basta, lancia `uv tool update-shell` e riaprilo ancora.
- **Non scarica le prove**: controlla la connessione e rilancia `simulatore`. 
- **La pagina non si apre da sola**: vai su http://127.0.0.1:8765.
- **La porta è occupata**: probabilmente è già aperto in un altro terminale. Altrimenti usa `simulatore --porta 8766`.
- **Per aggiornarlo** (l'app ti avvisa quando serve): `uv tool install --reinstall https://github.com/stoppo22/studio-fondamenti/archive/main.zip`. I tuoi progressi restano.
- **Per toglierlo**: `uv tool uninstall simulatore`, poi cancella la cartella `SimulatoreFondamenti`.

</details>

## Come si usa

1. **Comincia da una simulazione intera**: dice da dove parti. Se non hai 3 ore, da **Prove** puoi fare un esercizio singolo.
2. **Compila nome, cognome e matricola** in cima a `program.py`. Senza, il voto è zero.
3. **Dopo la consegna conferma la causa di ogni errore** (tasti `1`-`5`, poi `Invio`): serve a scegliere i ripassi.
4. **Ogni giorno apri Oggi** e segui l'elenco.

Premi `?` nell'app per vedere tutte le scorciatoie.

## Cosa fa

**Simula l'esame.** 47 prove vere, 23 nel formato attuale: 7 esercizi, 32 punti, soglia 18, 3 ore. Hai editor, terminale e salvataggio automatico; se chiudi, riprendi da dove eri. Il voto lo dà il `grade.py` originale della prova.

**Ti fa capire gli errori.** Il tuo risultato sta accanto a quello atteso, con le differenze evidenziate anche su immagini e alberi. Puoi rivedere l'esecuzione un passo alla volta, con le variabili e l'albero delle chiamate ricorsive.

**Ti aiuta senza darti la risposta.** Negli esercizi singoli hai tre aiuti: una domanda, un'idea, uno schema. Mai codice. La soluzione si apre solo dopo la consegna.

![Un esercizio con gli aiuti a sinistra e il confronto fra due alberi a destra](docs/aiuti-e-confronto.png)

**Ti dice cosa ripassare.** Quello che sbagli torna il giorno dopo, poi in una variante. Il voto previsto è sempre un intervallo, e con pochi dati te lo dice.

![L'esecuzione passo passo di una funzione ricorsiva su un albero](docs/passo-passo.png)

## Da sapere

- **La data d'esame è l'11 gennaio 2027.** Serve a contare i giorni e distribuire i ripassi: con un'altra data le prove funzionano lo stesso. Per cambiarla scarica il progetto (vedi sotto) e modifica le tre date all'inizio di [`simulatore/allenamento.py`](simulatore/allenamento.py).
- **I tuoi progressi** sono nella cartella `SimulatoreFondamenti`, nella tua cartella utente. Se la cancelli li perdi.
- **Passare tutti i test non vuol dire che sia giusto.** Alcuni test ufficiali sono deboli: in una prova di febbraio 2026 si prende il punteggio pieno anche ignorando una regola del testo.
- **Il formato può cambiare** da un professore o da un anno all'altro: controlla quello del tuo corso.
- **24 esercizi sono varianti generate**, sempre segnate come tali, con soluzione e test verificati. Difficoltà e minuti sono stime.
- **Su Windows e Linux il codice gira come se lo lanciassi tu**, con gli stessi permessi. Sul Mac è chiuso in un ambiente isolato, che gli impedisce di toccare il resto del computer. Incolla solo codice di cui ti fidi.
- **Spoiler:** in questo repository, `simulatore/varianti/` contiene le soluzioni delle varianti.

## Per chi vuole metterci le mani

Python 3.13 con Starlette e SQLite; interfaccia in React e TypeScript con l'editor Monaco. Serve anche [Node.js](https://nodejs.org/) 22 o successivo, ma solo per modificare l'interfaccia.

```bash
git clone https://github.com/stoppo22/studio-fondamenti.git
cd studio-fondamenti
uv run simulatore importa
uv run pytest
```

Avviato da qui con `uv run simulatore`, tiene i progressi nella cartella `dati/` del progetto. Se modifichi `web/src`, lancia `npm ci && npm run build` dentro `web/`: il risultato va in `simulatore/pagina/`.

L'architettura è in [`PLAN.md`](PLAN.md), i moduli in [`INTERFACCE.md`](INTERFACCE.md), le regole grafiche in [`DESIGN.md`](DESIGN.md).

## Crediti

Testi, `grade.py` e soluzioni delle prove vengono da [struggling-student/PythonExercises](https://github.com/struggling-student/PythonExercises) e appartengono ai rispettivi autori. Progetto di uno studente, non collegato all'università.
