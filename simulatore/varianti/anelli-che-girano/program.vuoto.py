nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

'''func4: 6 punti
Progetta la funzione func4(m, k) che riceve una matrice di interi m (lista di liste, con almeno due righe
e due colonne; il lato più corto, fra numero di righe e numero di colonne, è pari) e un intero k maggiore
o uguale a zero.
La matrice è formata da anelli concentrici: il primo è fatto dalla prima riga, dall'ultima colonna,
dall'ultima riga e dalla prima colonna; il secondo è l'anello analogo della matrice che resta togliendo
il primo, e così via. Poiché il lato più corto è pari, ogni anello ha almeno due righe e due colonne.
La funzione modifica m facendo scorrere gli elementi di ogni anello di k posizioni in senso orario (lungo
il lato in alto verso destra, lungo il lato destro verso il basso, e così via) e ritorna il numero di
anelli.

Esempio: con m = [[1, 2, 3],
                  [4, 5, 6]]  e k = 1, m diventa [[4, 1, 2],
                                                  [5, 6, 3]] e la funzione ritorna 1.
'''
def func4(m, k):
    pass
