# Design: Regolo

Direzione A, scelta il 22/12/2026. Riferimento visivo: `bozze/a-regolo.html`.
Chi scrive UI usa solo ciò che è qui. Se manca qualcosa, lo chiede.

**Idea.** La prova è un righello di 32 punti. Dice sempre quanti ne hai, quanti ne mancano alla soglia e
quali esercizi valgono di più. È l'unico elemento vistoso: tutto il resto sta zitto.

## Colore

Il colore ha tre significati: **giusto, sbagliato, tempo**. Selezione, focus, pulsanti e gerarchia usano solo neutri.

| Token | Chiaro | Scuro | Uso |
|---|---|---|---|
| `--fondo` | `#DDE1E1` | `#121516` | dietro i pannelli |
| `--piano` | `#F6F7F7` | `#1D2122` | pannelli |
| `--alto` | `#FFFFFF` | `#262B2C` | editor, terminale, campi |
| `--ink` | `#15191A` | `#E3E7E6` | testo, focus, selezione forte |
| `--tenue` | `#566062` | `#99A4A4` | testo secondario |
| `--linea` | `#C3CACA` | `#363D3E` | separatori |
| `--sel` | `#E6EAEA` | `#303738` | riga corrente, riga scelta |
| `--ok` / `--okf` | `#1C7A48` / `#BFE0CB` | `#63C08C` / `#1F4A33` | giusto: segno / fondo |
| `--ko` / `--kof` | `#B92D22` / `#F3CFCA` | `#F0857A` / `#55251F` | sbagliato: segno / fondo |
| `--tempo` | `#985A00` | `#E2A54A` | tempo |
| `--kw`, `--str` | `#33566B`, `#6B5A3C` | `#9DBFD2`, `#CDBB97` | sintassi, solo nel codice |

- Il colore non è mai l'unico segnale: lo sbagliato è **tratteggiato** a 135°, il giusto è pieno, e c'è sempre un testo.
- Errori dell'app (salvataggio fallito, server spento) usano `--ko`. Le conferme non usano verde: il verde è dei test.
- Il terminale usa gli stessi token per i colori ANSI. Contrasto minimo 4,5:1.
- Tema: segue il sistema, con scelta manuale ricordata.

## Caratteri

- **Archivo** variabile per l'interfaccia. **JetBrains Mono** variabile per codice, terminale, dati.
- Font serviti dall'app, mai da rete. Cifre tabulari ovunque. **Legature sempre disattivate** nel codice.

| Ruolo | Corpo/interlinea | Peso |
|---|---|---|
| Voto | 64/60, larghezza 80% | 600 |
| Orologio | 30/32, larghezza 88% | 560 |
| Titolo di schermata | 20/26 | 620 |
| Testo dell'esercizio | 16/25 | 400 |
| Interfaccia | 15/22 | 400, 560 se attivo |
| Secondario | 14/20, minimo 13 | 400 |
| Codice | 14/21, regolabile 12-20 | 400, parole chiave 600 |

Frasi normali, mai tutto maiuscolo. Virgola decimale: `4,5`.

## Spazi e forma

- Passo 4 px: 4, 8, 12, 16, 24, 32. Lato pannello 24.
- Angoli **vivi** ovunque. Nessuna ombra, sfumatura, trasparenza sfocata.
- I pannelli si dividono con 1 px di `--linea`, non con card. Righe di tabella 44 px, dense 32 px.
- Movimento: solo cambi di stato, massimo 120 ms, nullo con `prefers-reduced-motion`.

## Componenti

**Regolo.** Alto 76 px, fisso in cima a Esame e Report. Ogni segmento è largo quanto i punti dell'esercizio,
con una tacca per punto. Barra piena = punti presi, tratteggiata = punti persi all'ultima esecuzione,
vuota = mai eseguito. Tacca spessa ed etichetta alla soglia. L'esercizio aperto ha una barra `--ink` di 4 px
sopra. Clic o `⌘1-7` porta all'esercizio. Sotto i 60 px di larghezza restano solo nome e barra. Vale per
qualunque numero di esercizi e massimo diverso da 32.

**Orologio.** A destra del regolo, tempo rimasto. Neutro fino a 15 minuti. Sotto i 15: colore `--tempo`.
Sotto i 5: fondo `--tempo` con testo di contrasto. Mai lampeggi, suoni o finestre che coprono il codice.

**Linguette.** 36 px, separate da linee; quella attiva ha fondo `--alto` e peso 560.

**Pulsanti.** Primario: pieno `--ink`. Secondario: bordo `--ink`. Alti 36 px, uno solo primario per schermata.
Il verbo dice cosa succede: "Consegna", "Riprendi", "Lancia grade.py".

**Tabelle.** Testata `--tenue` senza maiuscole, linea `--ink` sotto. Numeri a destra. Riga scelta: `--sel` e
barra `--ink` di 4 px a sinistra. Frecce su e giù per scorrere, Invio per aprire.

**Test.** Quadrati di 12 px: pieno passato, tratteggiato fallito, vuoto con bordo non eseguito, con barra
`--tempo` se bloccato. Ogni quadrato ha un'etichetta accessibile.

**Confronto.** Righe "Tuo" su `--kof` e "Atteso" su `--okf`, in JetBrains Mono.

**Avvisi.** Una riga nella schermata, sotto il regolo, con cosa è successo e cosa fare. Niente toast per gli errori.
**Finestre.** Solo per ciò che interrompe davvero: inizio, consegna, abbandono, testi messi da parte, scorciatoie. Focus intrappolato, Esc annulla.

**Focus.** Contorno `--ink` di 2 px, distanza 2 px, sempre visibile da tastiera.

## Schermate della fase 1

**Prove** (`/`). In alto la sessione in corso, se c'è, con "Riprendi". Poi una tabella densa: prova, tipo, punti,
esercizi, miglior voto, stato. Prima le 2025-26. Filtri testuali: formato attuale, tutte. Le escluse stanno in
fondo, chiuse, col motivo. Il testo degli esercizi **non si vede** prima di cominciare: brucerebbe la prova.

**Esame** (`/esame/<sessione>`). Regolo; testo a sinistra (468 px, ridimensionabile, nascondibile); editor e
terminale a destra, divisi e ridimensionabili. Linguette file: `program.py` modificabile, le altre in sola lettura.
Sotto: Terminale e Test. L'esercizio aperto segue il cursore; cambiare esercizio porta il cursore alla funzione.

**Report** (`/report/<sessione>`). Regolo; a sinistra voto e tabella esercizi; a destra il dettaglio dell'esercizio
scelto. All'apertura è scelto quello con più punti persi. In fase 1 il dettaglio mostra i test falliti e il
messaggio del grader; i pulsanti delle fasi successive non compaiono finché non funzionano.

## Stati

| Stato | Cosa si vede |
|---|---|
| Caricamento | la struttura vera con righe vuote; testo solo dopo 400 ms |
| Nessuna sessione | "Non hai ancora fatto prove. Comincia dalla prima della lista." |
| Salvataggio | "Salvato alle 10:24", "Salvataggio…", "Non salvato: riprovo tra 3 s" in `--ko` |
| Server spento | avviso sotto il regolo; il codice resta nel browser e si salva al ritorno |
| Esecuzione | "In esecuzione, 4 s"; si continua a scrivere, l'esito arriva nella linguetta Test |
| Timeout | "test_func3_2 non finisce entro 10 s. Gli altri test sono stati rieseguiti uno alla volta." |
| Errore di sintassi | tipo, riga e collegamento che porta il cursore lì; tutti i test non eseguiti |
| Dati mancanti | "Compila nome, cognome e matricola: senza, il voto è zero", anche prima di consegnare |
| Ricorsione spenta | "ex1 non è ricorsivo. All'esame prenderesti 26, non 32." |
| Tempo scaduto | consegna automatica, poi report con "Tempo scaduto alle 13:02" |
| Testo o output lunghissimo | scorre nel suo pannello; oltre 2.000 caratteri "Mostra tutto" |

## Scorciatoie

`⌘S` salva, `⌘↵` lancia `grade.py`, `⌘1-7` esercizio, `` ⌃` `` terminale, `⌘B` testo, `⌘⇧↵` consegna, `?` elenco.
Chrome si riserva `⌘1-7`: alternativa sempre attiva `⌃1-7`. Nei suggerimenti si mostra quella che funziona.

## Vietato

Gradienti decorativi, glow, vetro, card arrotondate, badge a pillola, emoji come icone, griglie di card uguali,
testi motivazionali, slogan, maiuscole spaziate, punti centrali come separatori, animazioni d'ingresso.
