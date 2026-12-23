# Incarico: schermata Oggi ed errori (fase 3)

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2`, sempre percorsi assoluti qui dentro. La cartella principale e la porta 8765 sono
dello studente: non toccarle.

**Obiettivo**: apro l'app e in cinque secondi so cosa fare adesso e perché; dopo una prova dico con un tasto perché ho perso i punti.

**Puoi toccare**: solo `web/**`. Un altro agente lavora adesso su `simulatore/**`: comincia con dati finti nella forma esatta del contratto, poi prova col motore vero.
**Contratto**: `INTERFACCE.md`, "Fase 3". **Design**: `DESIGN.md`, "Schermate della fase 3", "Colore", "Componenti" e la parte "Vietato": vincolanti. Nessuna dipendenza nuova.

## Cosa costruire
1. `Oggi.tsx` su `/`; Prove passa a `/prove`. Navigazione fra le due. Controlla ogni `vai('/')`: "Torna alle prove" va a `/prove`; chi abbandona o finisce un esercizio di ripasso torna a Oggi.
2. Voto previsto sul regolo, "Dove perdi punti", errori per classe, 7 giorni. Riusa il Regolo se si può senza complicarlo, altrimenti un componente piccolo a parte.
3. "Comincia" su una voce apre la sessione con `ripasso_di` se c'è; se `sessione_id` c'è già, "Riprendi".
4. Nel report: "Perché hai perso i punti", con proposta, tasti `1`-`5` e `Invio`, e quando torna. Se la proposta è in calcolo, la riga c'è già e non salta.
   Vale anche per il report di un singolo esercizio, che dice "Torna il 26 dicembre" oppure "Ripasso finito".
5. Da Oggi, "Da classificare: 3 errori" porta al report giusto con l'esercizio già scelto.
6. Prove sigillate con conferma (`apri_sigillata`), varianti generate in fondo, `breve` negli elenchi.
7. In un esercizio generato la parola "Generata" si vede anche in Esame e Report.

## Stati da provare davvero
Primo giorno senza dati; una sola simulazione; molti dati; tutto fatto; server spento; prova intera in corso (Oggi la mette in cima con "Riprendi" e il resto passa in secondo piano);
nomi e frasi lunghissimi; un tipo mai provato; tempo molto sopra l'atteso.

## Finito quando
- `npx tsc --noEmit` pulito, `npx vitest run` verde con test per la logica nuova, `npm run build` ok.
- Provato nel browser integrato, in una scheda tua, con un server su una porta libera fra 8810 e 8819 e `SIMULATORE_DATI` in una tua cartella temporanea: tutti gli stati sopra, a 1280x720 e
  1440x900, tema chiaro e scuro, più un giro da sola tastiera.
- Screenshot in `web/scatti/fase3-*.png`, guardati uno per uno. Mai codice di soluzioni ufficiali leggibile.
- Resoconto breve: cosa hai provato davvero, limiti. Ferma solo i tuoi server. Niente commit.
