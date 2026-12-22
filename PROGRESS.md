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

## In corso
- Interfaccia in `web/`, incarico in `incarichi/fase1-interfaccia.md`, affidata a un builder.

## Prossimo passo
- Verificare l'interfaccia: build, test, simulazione completa nel browser con chiusura e ripresa.
- Poi critico, correzioni, tag `fase-1`.

## Note
- Test in due gruppi paralleli, circa 55 s: `tests/test_fedelta.py tests/test_catalogo.py` e gli altri tre.
- Da tenere sigillate per gennaio: `2026-07-22`, `2026-06-23`, `2026-04-08-ALMZ`. L'app non le blocca ancora.
- Limite noto: un processo che chiama `setsid()` sfugge alla chiusura del gruppo.
