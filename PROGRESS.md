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

## In corso
- **Fase 2, controlli finali.** Non attivarla nella cartella principale finché lo studente non lo chiede. Tutto è sul ramo `fase-2`, worktree `.claude/worktrees/fase2`; `main` è ancora alla fase 1.
  Fatto e provato: motore (71 test), aiuti per 29 prove (192 schemi provati col grader), interfaccia (52 test), un giro intero nel browser.

## Prossimo passo
1. Critico della fase 2: fatto, 25 voci. Interfaccia corretta e salvata (`d940ba4`). Motore: `incarichi/fase2-correzioni-motore.md`, in
   corso, le modifiche a `simulatore/` e `tests/` non sono ancora in un commit.
2. Tutti i test (al massimo 4 gruppi insieme), giro completo nel browser, tag `fase-2` sul ramo `fase-2`.
3. Fase 3, autorizzata dallo studente il 23/12: contratto in `INTERFACCE.md`, poi due incarichi in `incarichi/`, vedi `PLAN.md`. Stesso worktree, ramo `fase-3`.
4. **Non attivare niente nella cartella principale** (merge, build) finché lo studente non lo chiede. Notifica quando si finisce o ci si blocca.
   Nessun tetto di token: lo studente ha detto di andare avanti fino in fondo (ha un reset settimanale da usare).

## Note
- Avvio: `uv run simulatore`. Dopo modifiche a `web/src`: `cd web && npm run build`.
- Test in tre gruppi paralleli: `test_fedelta`+`test_sessioni`, `test_catalogo`+`test_server`, `test_runner`. `cd web && npx vitest run`.
- Prove da tenere per le ultime simulazioni: `2026-07-22`, `2026-06-23`, `2026-04-08-ALMZ` (`DA_TENERE` in `web/src/Avvio.tsx`).
- `dati/` è dello studente: per provare usare `SIMULATORE_DATI` in una cartella temporanea.
- Limiti noti: un processo che chiama `setsid()` sfugge alla chiusura del gruppo; un ciclo infinito costa circa 25 s alla consegna;
  in 3 testi (`2025-09-15`, `2025-04-02`, `2026-07-22`, func4) alcune righe di file dati appaiono come prosa.
- Non provati: VoiceOver, `⌘1-7` in Chrome normale (alternativa sempre attiva: `⌃1-7`).
