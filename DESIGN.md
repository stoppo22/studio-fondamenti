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

## Schermate della fase 2

**Analisi** (`/analisi/<sessione>/<test>`). Regolo in alto, come nel report: clic sull'esercizio porta al suo primo test fallito.
Sotto, una riga sola con i test dell'esercizio (quadrato e numero) e le linguette Confronto, Passo passo, Soluzione.
Il resto dello schermo è del contenuto. "Torna al report" a sinistra. Dal report ci si arriva da ogni test fallito.

**Confronto.** In cima la `frase`, 20/26. Poi la chiamata come si scriverebbe: `func2([2, 2, 9])`. Poi le parti.
Righe: due colonne "Tuo" e "Atteso", codice 14/21, numeri di riga `--tenue`. Fondo `--kof` e `--okf` solo sulle righe diverse,
col tratteggio nel margine; i caratteri diversi hanno il segno `--ko` e `--ok` sotto. Le uguali sono neutre. Se i tipi sono diversi
lo dice la testata: "Tuo, tupla" e "Atteso, lista". `N` e `⇧N` vanno alla differenza successiva e precedente.
Immagini: Tuo, Atteso, Differenze in fila, alla stessa scala intera, pixel netti. In Differenze l'attesa è schiarita e i pixel
diversi sono `--ko` pieno. Il puntatore mostra nello stesso punto delle tre immagini coordinate e colori: `x 12, y 4: (255, 0, 0) invece di (0, 0, 0)`.

**Passo passo.** Codice a sinistra, riga corrente con fondo `--sel` e barra `--ink` di 4 px. A destra, dall'alto: variabili (tabella
densa, quelle appena cambiate in peso 600), albero delle chiamate, albero dei dati se c'è, testo stampato.
Sotto, un cursore a tutta larghezza con "Passo 41 di 230" e i pulsanti Inizio, Indietro, Avanti, Fine. `←` `→` un passo,
`⇧←` `⇧→` stesso livello senza entrare nelle chiamate, `Home` `End`.
Albero delle chiamate: elenco rientrato, una riga per chiamata, `ex1(nodo 5) = 13`; quella attiva ha la barra `--ink`, le future
non si vedono ancora, quella che ha sollevato l'eccezione è `--ko` col tratteggio. Clic su una chiamata porta al suo primo passo.
Oltre 200 chiamate i rami già finiti si chiudono da soli.
Albero dei dati: SVG, nodi con bordo e archi `--tenue` di 1 px, angoli vivi. Nodo corrente: fondo `--ink`, testo `--alto`. Un figlio solo
resta a sinistra o a destra come nel dato. Nel confronto i nodi diversi hanno fondo `--kof` o `--okf`.

**Soluzione.** Due colonne: "La tua" e "Ufficiale", stesso codice 14/21, scorrono da sole. Sopra, se ci sono, "Altra soluzione 1, 2".
La prima volta che si apre la linguetta c'è una riga e un pulsante: "Dopo averla vista, rifare l'esercizio vale meno. Prima puoi
riprovare da solo." con "Riprova l'esercizio" e "Mostra la soluzione".

**Esercizio** (`/esame/<sessione>` con `esercizio`). La schermata d'esame con un solo segmento nel regolo, tempo trascorso al posto di
quello rimasto, neutro. "Ho finito" al posto di "Consegna", senza finestra. Sotto il testo, la sezione Aiuti. Nella linguetta Test ogni
test fallito mostra il Confronto lì sotto, e "Passo passo" apre l'Analisi.

**Aiuti.** Tre righe, una per livello: domanda, idea, schema. Si apre una alla volta: "Mostra la domanda", poi "Mostra l'idea", poi
"Mostra lo schema". Il testo resta aperto. Nessun colore: sono testo.

## Schermate della fase 3

**Navigazione.** In cima a Oggi e Prove due voci di testo, "Oggi" e "Prove"; quella aperta ha peso 560 e la barra `--ink` di 4 px. Oggi è `/`, Prove è `/prove`.

**Oggi.** Risponde a una domanda: cosa faccio adesso. Due colonne, come il report.
A sinistra, larga: "Da fare oggi" con minuti totali e una tabella densa (cosa, tipo, minuti, perché). La prima riga ha l'unico pulsante primario, "Comincia"; le altre
lo hanno secondario. Una voce generata porta la parola "Generata" in `--tenue` accanto al nome. Sotto, la prossima simulazione, una riga.
A destra: il voto previsto sul **regolo** di 32 punti: tacca alla soglia, fascia `--ink` da `basso` ad `alto`, tacca spessa sul voto, le simulazioni come tacche sottili. Il numero
non compare mai da solo: "Fra 14 e 23, al centro 18,5". Con pochi dati la fascia è tratteggiata `--tenue` e la frase dice cosa manca. Poi "Dove perdi punti":
una riga per tipo, con una barra larga quanto il peso all'esame, piena `--ok` per i punti presi e tratteggiata `--ko` per quelli persi, vuota se mai provato; tempo medio e
atteso a destra, `--tempo` solo se supera l'atteso di oltre metà. Poi gli errori per classe, e i prossimi 7 giorni come una riga di numeri.
In alto a destra, piccolo: "19 giorni all'esame". Mai conti alla rovescia vistosi, serie di giorni, obiettivi, complimenti.

**Perché hai perso i punti** (nel report, nel dettaglio di un esercizio non riuscito). Una riga: la frase della proposta, poi cinque scelte di testo in fila: Logica, Caso limite,
Lettura del testo, Tempo, Sintassi. La proposta è già scelta; `1`-`5` cambia, `Invio` conferma. Sotto: "Torna domani" o la data. Nessun colore.

**Prove.** Una prova sigillata lo dice nello stato: "sigillata fino al 2 gennaio, serve per il voto previsto". Cominciarla chiede conferma. Le varianti generate stanno in fondo,
chiuse, sotto "Esercizi generati". Negli elenchi degli esercizi si usa `breve`.

## Stati

| Stato | Cosa si vede |
|---|---|
| Caricamento | la struttura vera con righe vuote; testo solo dopo 400 ms |
| Nessuna sessione | "Non hai ancora fatto prove. Comincia dalla prima della lista." |
| Oggi, primo giorno | cos’è l’app in due righe, il regolo dell’esame, poi due scelte: "Se hai 3 ore, fai una prova intera" (unico primario) e "Se hai meno tempo, fai un esercizio solo" con tre esercizi di tipo diverso. Nessuna sigla |
| Versione nuova | in cima a Oggi, un riquadro con bordo `--linea`: cosa fare e il comando con "Copia". Solo per chi ha installato l’app |
| Oggi, tutto fatto | "Per oggi hai finito. Domani tornano 3 esercizi." e, tenue, cosa anticipare |
| Salvataggio | "Salvato alle 10:24", "Salvataggio…", "Non salvato: riprovo tra 3 s" in `--ko` |
| Server spento | avviso sotto il regolo; il codice resta nel browser e si salva al ritorno |
| Esecuzione | "In esecuzione, 4 s"; si continua a scrivere, l'esito arriva nella linguetta Test |
| Timeout | "test_func3_2 non finisce entro 10 s. Gli altri test sono stati rieseguiti uno alla volta." |
| Errore di sintassi | tipo, riga e collegamento che porta il cursore lì; tutti i test non eseguiti |
| Dati mancanti | "Compila nome, cognome e matricola: senza, il voto è zero", anche prima di consegnare |
| Ricorsione spenta | "ex1 non è ricorsivo. All'esame prenderesti 26, non 32." |
| Tempo scaduto | consegna automatica, poi report con "Tempo scaduto alle 13:02" |
| Testo o output lunghissimo | scorre nel suo pannello; oltre 2.000 caratteri "Mostra tutto" |

| Confronto in preparazione | "Rieseguo test_func3_2, 2 s" con la struttura vuota |
| File non creato | colonna "Tuo" vuota: "Il tuo codice non ha creato func5/out_1.png" |
| Troppi passi | "Vedi i primi 5.000 passi: il codice ne fa molti di più" |
| Aiuti non pronti | "Per questo esercizio non ci sono ancora aiuti" |
| Soluzione chiusa | la frase del server, senza pulsante |

## Scorciatoie

`⌘S` salva, `⌘↵` lancia `grade.py`, `⌘1-7` esercizio, `` ⌃` `` terminale, `⌘B` testo, `⌘⇧↵` consegna, `?` elenco.
Chrome si riserva `⌘1-7`: alternativa sempre attiva `⌃1-7`. Nei suggerimenti si mostra quella che funziona.

## Vietato

Gradienti decorativi, glow, vetro, card arrotondate, badge a pillola, emoji come icone, griglie di card uguali,
testi motivazionali, slogan, maiuscole spaziate, punti centrali come separatori, animazioni d'ingresso.
