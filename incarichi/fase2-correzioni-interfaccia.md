# Incarico: correzioni dell'interfaccia dopo il critico (fase 2)

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`. Usa sempre percorsi assoluti qui dentro. La cartella
principale e la porta 8765 sono dello studente: non toccarle.

**Puoi toccare**: solo `web/**`. Un altro agente lavora adesso su `simulatore/**` e `tests/**`: non toccarli.
**Contratto**: `INTERFACCE.md`, "Fase 2" e "Aggiunte dopo il critico" (campi nuovi in arrivo dal motore: scrivi l'interfaccia su quella forma,
prova con dati finti finché non ci sono, poi col motore vero). **Design**: `DESIGN.md` è vincolante. Nessuna dipendenza nuova.

## Da correggere
1. **Passo passo**: Chiamate ha un'altezza massima e segue sempre la chiamata attiva; l'albero dei dati è sempre visibile, a 1280x720 e a 1440x900, e
   si centra sul nodo corrente. Non deve saltare a ogni passo: si sposta solo se il nodo esce dalla vista. Caso: 2025-01-20-AL-TEL, test_ex1_3, passo 126.
   Nelle righe delle chiamate si accorciano prima gli argomenti: il valore di ritorno si vede sempre intero, o quasi.
2. **Confronto della versione giusta** in modalità esercizio: si chiede con `?versione=<esito.versione>`. Se il codice è cambiato dopo l'ultima
   esecuzione, una riga lo dice: "Il codice è cambiato dopo questi test. Rilancia con ⌘↵." e i risultati restano quelli vecchi.
3. **"Ho finito"** (⌘⇧↵): se non tutti i test passano, o il codice è cambiato dopo l'ultima esecuzione, chiede conferma nel dialogo già usato per
   la consegna. Se passano tutti, chiude subito.
4. **Andata e ritorno da Passo passo** in un esercizio: l'annulla (⌘Z), la posizione, la linguetta Test e i risultati restano. Le protezioni sul
   salvataggio e il caso "modificato in un'altra scheda" devono continuare a valere: è la parte più delicata, scrivi un test.
5. **Aiuti** a 1280x720: raggiungibili senza scorrere tutto il testo; quando se ne apre uno, viene portato in vista e il fuoco da tastiera resta lì.
   Scorciatoie, solo in modalità esercizio e nell'elenco `?`: una per aprire il prossimo aiuto, una per il passo passo del primo test fallito.
   Non devono scontrarsi con quelle di Monaco o del browser.
6. **Prove**: gli esercizi in corso sono righe dense (una linea ciascuno), con "Riprendi" e "Abbandona" (con conferma); oltre 3 si raccolgono.
   Dentro un esercizio c'è il ritorno a Prove, senza chiuderlo.
7. **Avviare un esercizio da Prove**: ogni prova si apre in un elenco dei suoi esercizi verificati (nome, titolo, punti, ricorsivo), ognuno con
   "Fai solo questo". Se è in corso una prova intera che lo contiene, il messaggio del server (409 `prova_in_corso`) si legge lì. La scelta principale di
   Prove resta cominciare una prova intera.
8. **Report di un esercizio**: aiuti usati e soluzione vista, se è così; collegamento al report di partenza (`da`) e al prossimo esercizio non
   risolto di quella prova, da rifare con un clic. Niente "Interruzione... il tempo è rimasto fermo": qui il tempo non ha limite.
   "Rifai" dal report manda `da` oppure `origine`.
9. **Vincoli**: se `esito.vincoli` ha voci non rispettate, il report lo dice accanto al voto: "19 punti, ma non superato: 2 func risolte su 3
   richieste." `senzaDati` usa `esito.dati_mancanti`, non più una deduzione.
10. **Pannello Test**: tipo di errore e riga detti una volta sola; a 1280x720 si vedono frase, valore tuo e atteso senza scorrere.
11. **Alberi larghi**: si vede che continuano oltre il bordo, si scorrono anche da tastiera, e si parte dal primo nodo diverso.
12. **"Messi da parte"** compare solo se c'è davvero testo dello studente che andrebbe perso, e non taglia mai le linguette dei file.

## Finito quando
- `npx tsc --noEmit` pulito, `npx vitest run` verde con test per la logica nuova, `npm run build` ok.
- Provato nel browser integrato, in una scheda tua, server su una porta libera fra 8810 e 8819 con `SIMULATORE_DATI` in una tua cartella temporanea
  (copia `catalogo.json`, `punti.json` e `testi/` da `dati/` del worktree): voci 1-12, a 1280x720 e 1440x900, tema chiaro e scuro.
- Screenshot in `web/scatti/fase2b-*.png`, guardati uno per uno. Mai codice di soluzioni ufficiali leggibile.
- Una prova intera durante l'esame non mostra niente di nuovo: né aiuti, né confronti, né scorciatoie.
- Resoconto breve: per ogni voce fatto o no, cosa hai provato davvero, limiti rimasti. Ferma solo i tuoi server. Niente commit.
