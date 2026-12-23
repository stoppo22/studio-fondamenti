nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

'''ex1: 6 punti
Progetta la funzione ex1(n), ricorsiva o che usa funzioni ricorsive, che riceve un intero n maggiore
o uguale a 1.
Da un numero si può passare a un altro con una di queste mosse:
  - togliere 1;
  - dividere per 2, solo se il numero è pari;
  - dividere per 3, solo se il numero è multiplo di 3.
La funzione ritorna la lista di tutte le sequenze di mosse che portano da n a 1. Ogni sequenza è la
lista dei numeri attraversati, che comincia con n e finisce con 1. Due mosse diverse che portano allo
stesso numero (per esempio da 2 si può togliere 1 o dividere per 2) danno la stessa sequenza, che va
riportata una volta sola.
Le sequenze sono ordinate dalla più corta alla più lunga; a parità di lunghezza in ordine crescente di
lista (si confronta il primo numero diverso). Se n vale 1 il risultato è [[1]].
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
  ex1(4) ritorna [[4, 2, 1], [4, 3, 1], [4, 3, 2, 1]]
'''
def ex1(n):
    pass
