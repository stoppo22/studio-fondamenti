nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

'''func4: 6 punti
Progetta la funzione func4(tabella, uscita, colonne, chiave, valore) dove tabella e uscita sono percorsi
di file di testo, colonne è una lista di nomi di colonne, chiave è il nome di una colonna e valore è una
stringa.
La prima riga del file tabella è l'intestazione: i nomi delle colonne separati da ';'. Ogni riga
successiva contiene i valori di un record, nello stesso ordine, separati da ';'. Nessun valore contiene
il carattere ';'.
La funzione scrive nel file uscita una nuova tabella con le sole colonne elencate in colonne, nell'ordine
in cui sono elencate (un nome ripetuto produce una colonna ripetuta), e con i soli record che nella
colonna chiave hanno esattamente il valore dato. La prima riga è la nuova intestazione, i record restano
nel loro ordine, i valori sono separati da ';' e ogni riga termina con un'andata a capo.
La funzione ritorna il numero di record scritti, intestazione esclusa. Tutti i nomi in colonne e chiave
esistono nell'intestazione.

Esempio: con la tabella
  nome;citta;eta;voto
  Ada;Roma;20;28
  Bo;Pisa;22;30
  Cia;Roma;19;18
func4(tabella, uscita, ['voto', 'nome'], 'citta', 'Roma') scrive
  voto;nome
  28;Ada
  18;Cia
e ritorna 2.
'''
def func4(tabella, uscita, colonne, chiave, valore):
    pass
