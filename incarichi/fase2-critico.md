# Incarico: critica della fase 2

Cartella: `/Users/emanuele/Documents/Projects/studio_fondamenti/.claude/worktrees/fase2` (sola lettura per te). La cartella principale e la porta
8765 sono dello studente: non toccarle.

Usa l'app come uno studente che ha sbagliato una prova e ha 20 giorni per l'esame. La domanda non è "funziona?" ma: **capisco in dieci
secondi cosa ho sbagliato, e dopo so rifarlo da solo?**

## Come
- Server tuo, dati tuoi: copia `dati/catalogo.json`, `dati/punti.json` e `dati/testi/` in una cartella nella tua cartella temporanea, poi
  `SIMULATORE_DATI=<quella> uv run --no-sync simulatore --porta 8803 --no-browser`. Fermalo alla fine per identificativo del processo.
- Leggi `DESIGN.md` e `INTERFACCE.md` ("Fase 2"), poi prova nel browser integrato, in una scheda tua. Almeno 3 prove diverse, di cui una 2022-23 e una
  con alberi n-ari, con programmi sbagliati scritti da te. Tema chiaro e scuro, 1280x720 e 1440x900, solo tastiera per almeno un giro.
- Gli esami `2026-07-22`, `2026-06-23`, `2026-04-08-ALMZ` puoi usarli, ma non descriverne il contenuto nel resoconto.

## Dove guardare
1. **Confronto**: la frase dice la cosa giusta? È mai fuorviante? Casi: più differenze insieme, dizionari annidati, stringhe lunghe, file con solo
   spazi diversi, immagine di altre dimensioni, risultato giusto ma argomento modificato, `print` al posto di `return`.
2. **Passo passo**: si capisce la ricorsione? Funzioni di aiuto, eccezioni catturate, albero modificato durante la visita, dizionari grandi, 5.000 passi.
3. **Modalità esercizio**: salvataggi, chiusura e ripresa, due schede, terminale, sessione d'esame in corso insieme a un esercizio di un'altra prova.
4. **Spoiler**: prova ad arrivare a soluzioni, attesi o aiuti quando non si dovrebbe: interfaccia, indirizzi scritti a mano, API, terminale
   (`cat`, `find`, `python`), messaggi di errore.
5. **Regressioni** della modalità esame: tempo, consegna, terminale, ripresa.
6. **Design**: ciò che viola `DESIGN.md`, testo che non aiuta, rumore, gerarchia confusa, stati non curati.

## Resoconto
Massimo 25 voci, dalla più grave. Ognuna: gravità (grave, media, minore), dove, passi esatti per rifarlo, cosa succede, cosa dovrebbe succedere.
Solo cose viste davvero; segna a parte i sospetti. Alla fine, tre righe: cosa cambieresti per primo se l'obiettivo è alzare il voto.
Mai codice di soluzioni ufficiali nel resoconto. Non modificare file, niente commit.
