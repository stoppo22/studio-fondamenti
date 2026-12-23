nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

r'''ex1: 6 punti
Progetta la funzione ex1(root), ricorsiva o che usa funzioni ricorsive, che riceve la radice di un
albero binario (classe BinaryTree del modulo tree) con valori interi.
Un nodo è un record se il suo valore è strettamente maggiore dei valori di tutti i suoi antenati
(il padre, il padre del padre e così via fino alla radice). La radice è sempre un record.
La funzione ritorna la lista dei valori dei nodi record, nell'ordine di visita in pre-ordine
(prima il nodo, poi il sottoalbero sinistro, poi il destro). Lo stesso valore può comparire più volte.
Se root è None ritorna la lista vuota. L'albero non va modificato.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
          4
        /   \
       6     3
      / \     \
     5   9     8
Sono record 4 (radice), 6, 9 e 8. Il 5 non lo è perché ha un antenato 6. Il 3 non supera 4.
La funzione ritorna [4, 6, 9, 8].
'''
def ex1(root):
    pass
