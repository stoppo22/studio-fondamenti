nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

r'''ex1: 6 punti
Progetta la funzione ex1(root), ricorsiva o che usa funzioni ricorsive, che riceve la radice di un
albero n-ario (classe NaryTree del modulo nary_tree: ogni nodo ha value e la lista di figli sons).
La grandezza di un sottoalbero è il numero dei suoi nodi.
La funzione riordina, in ogni nodo dell'albero, la lista dei figli: per grandezza del loro sottoalbero
decrescente; a parità di grandezza per valore del figlio crescente; a parità anche di valore i figli
restano nell'ordine in cui erano.
La funzione ritorna il numero di nodi dell'intero albero.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
        1                        1
      / | \                    / | \
     7  3  2       diventa     2  3  7
        |  |                   |  |
        4  5                   5  4
I figli 3 e 2 hanno grandezza 2 e vengono prima di 7, che ha grandezza 1. Tra 3 e 2 viene prima il 2.
La funzione ritorna 6.
'''
def ex1(root):
    pass
