nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

r'''ex1: 6 punti
Progetta la funzione ex1(root), ricorsiva o che usa funzioni ricorsive, che riceve la radice di un
albero binario (classe BinaryTree del modulo tree) con valori interi.
La somma di un sottoalbero è la somma dei valori di tutti i suoi nodi, calcolata sull'albero di partenza.
La funzione modifica l'albero staccando ogni sottoalbero la cui somma è negativa (minore di zero): il
collegamento dal padre diventa None. La radice non si stacca mai, anche se la somma dell'intero albero è
negativa. La funzione ritorna il numero totale di nodi eliminati. Se root è None ritorna 0.
La somma di un nodo si calcola contando anche i discendenti che verranno staccati.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
          5                        5
        /   \                    /
      -4     -7        diventa  -4
     /  \     \                  \
   -1    6     2                  6
Il nodo -1 forma un sottoalbero di somma -1 e si stacca. Il sottoalbero di -7 ha somma -5 e si stacca
(2 nodi). Il sottoalbero di -4 ha somma 1 e resta. La funzione ritorna 3.
'''
def ex1(root):
    pass
