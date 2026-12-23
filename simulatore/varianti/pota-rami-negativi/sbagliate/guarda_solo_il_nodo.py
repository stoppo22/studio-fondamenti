nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def visita(nodo):
    if nodo is None:
        return 0, 0, 0
    somma = nodo.value
    nodi = 1
    tolti = 0
    for lato in ('left', 'right'):
        figlio = getattr(nodo, lato)
        s, n, t = visita(figlio)
        somma += s
        nodi += n
        if figlio is not None and figlio is not None and figlio.value < 0:
            setattr(nodo, lato, None)
            tolti += n
        else:
            tolti += t
    return somma, nodi, tolti

def ex1(root):
    return visita(root)[2]
