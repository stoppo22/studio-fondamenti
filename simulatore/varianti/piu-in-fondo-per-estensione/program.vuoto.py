nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

import os

'''ex1: 6 punti
Progetta la funzione ex1(cartella), ricorsiva o che usa funzioni ricorsive, che riceve il percorso di
una cartella. La funzione esplora la cartella e tutte le sue sottocartelle e ritorna un dizionario.
L'estensione di un file è la parte del nome che segue l'ultimo punto; i file il cui nome non contiene
punti vanno ignorati.
Le chiavi del dizionario sono le estensioni incontrate. Il valore di ogni chiave è il percorso del file
con quell'estensione che si trova più in profondità (dentro il maggior numero di sottocartelle). A parità
di profondità si sceglie il percorso che viene prima in ordine alfabetico.
Ogni percorso si scrive come il parametro cartella seguito dai nomi delle sottocartelle e del file,
separati da '/'. Se non ci sono file con estensione ritorna un dizionario vuoto.
È vietato usare os.walk. Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio: se 'dati/t1' contiene a.txt, b.py, uno/c.txt, uno/due/d.txt, uno/due/e.md e tre/f.py, allora
  ex1('dati/t1') ritorna
  {'txt': 'dati/t1/uno/due/d.txt', 'py': 'dati/t1/tre/f.py', 'md': 'dati/t1/uno/due/e.md'}
'''
def ex1(cartella):
    pass
