nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

r'''ex1: 6 punti
Progetta la funzione ex1(root), ricorsiva o che usa funzioni ricorsive, che riceve la radice di un
albero n-ario (classe NaryTree del modulo nary_tree: ogni nodo ha value e la lista di figli sons).
La funzione modifica l'albero in modo che nessun nodo abbia esattamente un figlio. Un nodo con un solo
figlio lo assorbe: al proprio valore somma il valore del figlio e come figli prende quelli del figlio
assorbito, nello stesso ordine. Se dopo l'assorbimento ha ancora un solo figlio, continua.
Questo vale per tutti i nodi, radice compresa.
La funzione ritorna il numero di nodi eliminati.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
        1                      6
        |                    / | \
        5        diventa    4  2  9
      / | \                       / \
     4  2  3                     7   8
           |
           6
          / \
         7   8
La radice 1 assorbe il 5 e vale 6. Il nodo 3 assorbe il 6 e vale 9, con figli 7 e 8.
La funzione ritorna 2.
'''
def ex1(root):
    pass
