nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

r'''ex1: 6 punti
Progetta la funzione ex1(root), ricorsiva o che usa funzioni ricorsive, che riceve la radice di un
albero binario (classe BinaryTree del modulo tree).
Uno zigzag è una discesa da un nodo verso i suoi discendenti in cui le mosse si alternano: dopo una mossa
a sinistra ne viene una a destra, e viceversa. Può cominciare da un nodo qualsiasi, con una mossa in una
qualsiasi delle due direzioni, e può fermarsi in qualsiasi nodo. La sua lunghezza è il numero di mosse.
La funzione ritorna la lunghezza dello zigzag più lungo. Un albero vuoto o di un solo nodo dà 0.
I valori dei nodi non contano.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
        1
       / \
      2   3
       \
        4
       / \
      5   6
         /
        7
La discesa 1, 2, 4, 5 alterna sinistra, destra, sinistra ed è lunga 3. La discesa 1, 2, 4, 6, 7 va a
sinistra, destra, destra, sinistra: la seconda e la terza mossa non si alternano. La funzione ritorna 3.
'''
def ex1(root):
    pass
