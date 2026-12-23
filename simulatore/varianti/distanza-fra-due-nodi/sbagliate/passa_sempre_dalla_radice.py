nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def cammino(nodo, v):
    if nodo is None:
        return None
    if nodo.value == v:
        return [v]
    for figlio in (nodo.left, nodo.right):
        resto = cammino(figlio, v)
        if resto is not None:
            return [nodo.value] + resto
    return None

def ex1(root, a, b):
    pa = cammino(root, a)
    pb = cammino(root, b)
    if pa is None or pb is None:
        return -1
    if a == b:
        return 0
    return len(pa) + len(pb) - 2
