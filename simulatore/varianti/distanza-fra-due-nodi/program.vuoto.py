nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

r'''ex1: 6 punti
Progetta la funzione ex1(root, a, b), ricorsiva o che usa funzioni ricorsive, che riceve la radice di un
albero binario (classe BinaryTree del modulo tree), i cui nodi hanno valori interi tutti diversi fra
loro, e due interi a e b.
La funzione ritorna il numero di rami (collegamenti padre figlio) del cammino che unisce il nodo di
valore a al nodo di valore b. Il cammino può salire e poi scendere.
Se a è uguale a b e il nodo esiste, ritorna 0. Se uno dei due valori non è nell'albero, o se root è
None, ritorna -1.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
          8
        /   \
       3     10
      / \      \
     1   6      14
        /
       4
ex1(root, 4, 1) ritorna 3: si sale da 4 a 6 e a 3, poi si scende a 1.
ex1(root, 4, 14) ritorna 5 ed ex1(root, 3, 4) ritorna 2.
'''
def ex1(root, a, b):
    pass
