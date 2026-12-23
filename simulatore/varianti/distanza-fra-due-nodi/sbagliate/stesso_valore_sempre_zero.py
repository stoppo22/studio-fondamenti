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
    if a == b and root is not None:
        return 0
    pa = cammino(root, a)
    pb = cammino(root, b)
    if pa is None or pb is None:
        return -1
    comuni = 0
    while comuni < min(len(pa), len(pb)) and pa[comuni] == pb[comuni]:
        comuni += 1
    return len(pa) + len(pb) - 2 * comuni
