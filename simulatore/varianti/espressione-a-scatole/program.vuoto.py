nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

'''ex1: 6 punti
Progetta la funzione ex1(espr), ricorsiva o che usa funzioni ricorsive, che riceve un'espressione.
Un'espressione è un intero oppure una lista che ha come primo elemento il nome di un'operazione e come
elementi successivi altre espressioni (gli argomenti, almeno uno). Le operazioni sono:
  - 'somma': la somma degli argomenti;
  - 'prodotto': il prodotto degli argomenti;
  - 'meno': il primo argomento meno tutti i successivi (con un solo argomento dà l'argomento stesso);
  - 'massimo': il più grande degli argomenti.
La funzione ritorna il valore intero dell'espressione. La lista ricevuta non va modificata.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
  ex1(['somma', 2, ['prodotto', 3, 4], ['meno', 10, 1, 2]]) ritorna 21
  perché 2 + 12 + 7 = 21.  ex1(5) ritorna 5.
'''
def ex1(espr):
    pass
