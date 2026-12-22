# Incarico: motore della fase 2

Cartella di lavoro: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`. Non uscire da qui: la cartella
principale è in uso dallo studente. `materiale/` è un link in sola lettura. `dati/` di questa copia è tua per le prove.

## Obiettivo
Lo studente vede perché un test è fallito: confronto fra il suo risultato e l'atteso, esecuzione passo passo, soluzione
ufficiale dopo la consegna, aiuti a livelli, e può rifare un solo esercizio.

## Leggi prima
`PLAN.md` (sezioni 3 e 5), `INTERFACCE.md` (vincolante, soprattutto "Fase 2"), `simulatore/runner.py`, `simulatore/sessioni.py`,
`simulatore/server.py`, `simulatore/compat/sitecustomize.py`.

## File che puoi toccare
Nuovi: `simulatore/confronto.py`, `simulatore/passi.py`, `simulatore/soluzioni.py`, `simulatore/strumenti/*.py` (codice che gira dentro la
sandbox), `tests/test_confronto.py`, `tests/test_passi.py`, `tests/test_esercizi.py`.
Da estendere: `simulatore/runner.py`, `simulatore/sessioni.py`, `simulatore/server.py`, `tests/conftest.py`.
Non toccare `web/`, `materiale/`, `simulatore/aiuti/` (lo scrive un altro), i documenti. Se un'interfaccia è sbagliata, dillo.

## Come sono fatti i grader
- Fanno tutti `import program` e chiamano `program.funcN(...)` / `program.exN(...)`.
- I controlli passano da `testlib.check*` (31 varianti di `testlib.py`, firme simili: primo argomento mio, secondo atteso), oppure da
  `raise Exception` e `assert` scritti nel test. Confrontano valori, file di testo, json, immagini PNG (`testlib.image_load`).
- Negli `ex` prima chiamano la funzione decorata da `isrecursive` per vedere se è ricorsiva, poi quella vera.
- Alberi: classi in `tree.py`, `nary_tree.py`, `albero.py`. Nomi degli attributi diversi: `value|valore|id`; `left/right` o `sx/dx`;
  `sons|children|f`. Non leggere gli attributi a caso: riconosci la classe dal modulo da cui viene.

## Come farlo
- Il test si esegue in un processo in sandbox (`runner.esegui`, copia pulita, `DEBUG = False`) con uno strumento che avvolge
  `testlib.check*` e le funzioni di `program`, e scrive i dati man mano, così restano anche con un blocco o un'eccezione.
  Lo strumento non cambia l'esito: lo stesso test, con e senza, dà lo stesso stato.
- L'atteso di ogni chiamata viene dallo stesso test eseguito con la soluzione ufficiale, in un altro processo e in un'altra cartella.
  Si calcola una volta sola e si tiene in `dati/attesi/`. Il file dell'atteso prodotto dalla soluzione serve solo se il grader non ne indica uno.
- Gli argomenti si copiano prima della chiamata: molte funzioni li modificano.
- Il codice dello studente è ostile per natura: cicli infiniti, output enorme, `__repr__` che esplode, strutture cicliche,
  ricorsione infinita, `sys.exit()`, un `except:` che ingoia tutto. Niente di questo deve rompere confronto e passi.
- Il tracciamento usa `sys.settrace` o `sys.monitoring`; per fermarsi scrive il file ed esce con `os._exit`.
- Ciò che esce dalla sandbox si legge come dato: forma controllata, dimensioni limitate, file che sono link rifiutati.

## Finito quando
1. Per ogni prova verificata e ogni test, con la soluzione ufficiale: `stato: "ok"`, parti tutte `uguale`, passi con `fine` diverso da
   "eccezione". Con il testo vuoto: nessun errore interno e l'atteso presente quando la soluzione dà un risultato.
   È uno script tuo nella cartella temporanea, non un test della suite; dimmi i numeri.
2. I test della suite coprono con programmi sbagliati apposta (scritti da te, mai copie di soluzioni): valore sbagliato, tipo
   sbagliato (tupla/lista, `3`/`'3'`), lista corta e lunga, chiave mancante, file di testo diverso solo negli spazi, file non creato,
   immagine con pixel diversi, dimensioni diverse e PNG rotto, albero diverso, argomento modificato, eccezione, ciclo infinito,
   ricorsione infinita, ex non ricorsivo, `None`, output enorme, struttura ciclica.
3. Migrazione provata su un database creato con lo schema della fase 1, con una sessione consegnata e una in corso.
4. Permessi provati: durante una prova intera non escono confronti, soluzioni né aiuti; niente codice di soluzioni in `catalogo.json`,
   nei log o in cartelle leggibili dal terminale.
5. Un confronto già calcolato risponde in meno di 100 ms, uno nuovo in meno di 3 s se il codice termina.
6. Tutti i test vecchi passano. Lanciali in gruppi paralleli: `test_fedelta`+`test_sessioni`, `test_catalogo`+`test_server`,
   `test_runner`, i tuoi. Nessun comando oltre un minuto circa.

Non mostrare mai codice di soluzioni nel riassunto, nei messaggi o nell'output dei comandi: conta, non stampare.
Niente commit.
