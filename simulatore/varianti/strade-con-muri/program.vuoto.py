nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

'''ex1: 6 punti
Progetta la funzione ex1(griglia), ricorsiva o che usa funzioni ricorsive, che riceve una lista di
stringhe tutte della stessa lunghezza. Ogni carattere è una casella: '.' è libera, '#' è un muro.
Si parte dalla casella in alto a sinistra e si vuole arrivare a quella in basso a destra muovendosi solo
di una casella verso destra (mossa 'D') o verso il basso (mossa 'B'), senza uscire dalla griglia e senza
entrare in un muro.
La funzione ritorna la lista di tutte le strade possibili, ciascuna scritta come stringa di mosse,
ordinata in ordine alfabetico. Se la partenza o l'arrivo sono un muro, o non c'è nessuna strada,
ritorna la lista vuota. Se la griglia è di una sola casella libera ritorna [''].
La griglia ha almeno una riga e una colonna.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
  griglia = ['..#',
             '...']
  ex1(griglia) ritorna ['BDD', 'DBD']
'''
def ex1(griglia):
    pass
