# Avanzamento

Una sessione nuova riparte da qui, poi legge `PLAN.md`.

## Regole che non cambiano
- Mai modificare i file in `materiale/`. Mai mostrare le soluzioni allo studente.
- Opus orchestra e integra; il codice lungo va ai subagent. Fase 1: un solo builder.
- Test lanciati dall'orchestratore prima di integrare. A fine fase: critico, correzioni, tag.
- Nessuna UI prima che lo studente abbia scelto una delle 3 direzioni grafiche.

## Fatto
- 22/12/2026: materiale esplorato, grader provati su 63 cartelle, `PLAN.md` scritto e approvato.
- Risposte: niente materiale di Melonio (formato 2026, 3 ore, soglia 18), niente riferimenti estetici,
  aiuti preparati in anticipo. Lo studente vuole l'app prima possibile: deve studiarci.
- Subagent in `.claude/agents/`, contratto tra moduli in `INTERFACCE.md`.
- Tre direzioni grafiche in `bozze/` (`scatta.sh` rifà gli screenshot in `bozze/scatti/`).

- Scelta la direzione **A Regolo**, così com'è: regole in `DESIGN.md`.
- Motore integrato: 31 test verdi, stesso voto di `grade.py` su 117 coppie prova/soluzione.
  47 prove verificate, 23 nel formato attuale. Si può già studiare con `apri` e `vota`.

- **Fase 1 chiusa (tag `fase-1`).** Interfaccia Prove, Esame, Report; critico passato, 19 difetti trovati e corretti.
  Verificato: 36 test del motore, 38 dell'interfaccia; 35 file risolti del 2025-26 con lo stesso voto di `grade.py`
  a mano; due simulazioni complete nel browser (ripresa, server spento, due schede, terminale, ciclo infinito).

- **Fase 2 chiusa (tag `fase-2`)**: confronto, passo passo, aiuti in tre livelli, soluzione dopo la consegna. Critico passato, 25 correzioni.
- **Fase 3 chiusa (tag `fase-3`)** la mattina del 23/12/2026: schermata Oggi, ripasso distanziato, causa degli errori, voto previsto con intervallo, 24 varianti generate con aiuti.
  Critico passato, 25 difetti corretti (regole in `INTERFACCE.md`, "Correzioni dopo il critico"). Varianti risolte da un secondo agente partendo solo dal testo.
- **Attiva nella cartella principale** (`main`), su richiesta dello studente. Si aggiorna con `git merge --ff-only`.

- **Windows e Linux (23/12/2026)**: si installa con `uv tool install <zip di main>` e si apre con `simulatore`. Fuori dal Mac niente sandbox (scelta voluta, scritta nel README);
  terminale in `terminale_posix.py` e `terminale_windows.py`; `catalogo.scarica()` prende le prove a una versione fissa. Prove automatiche sui tre sistemi in `.github/workflows/prove.yml`.
  Installata, tiene tutto in `~/SimulatoreFondamenti`; da git, in `dati/` e `materiale/` come prima.
- **A ogni pubblicazione alzare `version` in `pyproject.toml`** (e `uv lock`): è così che l'app installata mostra "C'è una versione nuova" (`simulatore/versione.py`).

## Prossimo passo
Niente di obbligatorio: lo studente usa l'app. Le modifiche si fanno in un worktree, mai nella cartella principale mentre studia.
Se serve: i 5 esercizi dell'eserciziario che falliscono (60, 63, 67, 71, 80); pulizia del worktree `fase2` e dei rami già uniti.

## Note
- Avvio: `uv run simulatore`. Dopo modifiche a `web/src`: `cd web && npm run build`, e il risultato in `simulatore/pagina/` va nel commit: chi installa non ha Node.
- Test: al massimo due gruppi insieme (ogni gruppo importa il catalogo, limite 60 s) e Mac sveglio. `cd web && npx vitest run`.
- Prove da tenere per le ultime simulazioni: `2026-07-22`, `2026-06-23`, `2026-04-08-ALMZ` (`SIGILLATE` in `simulatore/allenamento.py`).
- `dati/` è dello studente: per provare usare `SIMULATORE_DATI` in una cartella temporanea.
- Limiti noti: un processo che chiama `setsid()` sfugge alla chiusura del gruppo; un ciclo infinito costa circa 25 s alla consegna;
  in 3 testi (`2025-09-15`, `2025-04-02`, `2026-07-22`, func4) alcune righe di file dati appaiono come prosa.
- Alcuni test ufficiali sono deboli: in `2026-02-16-ALMZ` func1 passa anche chi ignora la combo.
- Non provati: VoiceOver, `⌘1-7` in Chrome normale (alternativa sempre attiva: `⌃1-7`).
