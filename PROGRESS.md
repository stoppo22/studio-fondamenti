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

## In corso (notte del 23/12/2026)
- **Fase 2 attiva nella cartella principale** (`main` = tag `fase-2`), su richiesta dello studente: "l'app non lasciarla alla fase 1".
- **Fase 3**, ramo `fase-3`, worktree `.claude/worktrees/fase2`. Motore, interfaccia, etichette, 24 varianti: fatti. Critico passato: 25 difetti, regole nuove in
  `INTERFACCE.md` "Correzioni dopo il critico".
- Correzioni in mano a due agenti, forse interrotte dal limite di utilizzo: `incarichi/fase3-correzioni-motore.md` (`simulatore/*.py`, `tests/`) e
  `incarichi/fase3-correzioni-interfaccia.md` (`web/`). Guardare `git status` e `git diff`, poi farle finire.

## Prossimo passo
1. Finite le due correzioni: rilanciare tutti i test, `tsc`, `vitest`, build; guardare gli screenshot `web/scatti/fase3b-*`; commit.
2. Aiuti per le 24 varianti (`simulatore/aiuti/generata__<slug>.json`, regole in `incarichi/fase2-aiuti.md`); allargare `tests/test_aiuti.py`.
3. Giro nel browser chiaro e scuro, 1280x720 e 1440x900; database delle fasi 1 e 2 che si aprono; tag `fase-3`.
4. Attivare la fase 3 nella cartella principale: controllare che sia pulita e l'app spenta, `git merge --ff-only`, `npm run build` in `web/`, avvio di prova con `SIMULATORE_DATI` altrove.
5. Notifica sul telefono e resoconto. Nessun tetto di token.

## Note
- Avvio: `uv run simulatore`. Dopo modifiche a `web/src`: `cd web && npm run build`.
- Test in tre gruppi paralleli: `test_fedelta`+`test_sessioni`, `test_catalogo`+`test_server`, `test_runner`. `cd web && npx vitest run`.
- Prove da tenere per le ultime simulazioni: `2026-07-22`, `2026-06-23`, `2026-04-08-ALMZ` (`SIGILLATE` in `simulatore/allenamento.py`).
- `dati/` è dello studente: per provare usare `SIMULATORE_DATI` in una cartella temporanea.
- Limiti noti: un processo che chiama `setsid()` sfugge alla chiusura del gruppo; un ciclo infinito costa circa 25 s alla consegna;
  in 3 testi (`2025-09-15`, `2025-04-02`, `2026-07-22`, func4) alcune righe di file dati appaiono come prosa.
- Alcuni test ufficiali sono deboli: in `2026-02-16-ALMZ` func1 passa anche chi ignora la combo.
- Non provati: VoiceOver, `⌘1-7` in Chrome normale (alternativa sempre attiva: `⌃1-7`).
