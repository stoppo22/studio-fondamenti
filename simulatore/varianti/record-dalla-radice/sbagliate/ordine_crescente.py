nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def cerca(nodo, tetto, trovati):
    if nodo is None:
        return
    if tetto is None or nodo.value > tetto:
        trovati.append(nodo.value)
        tetto = nodo.value
    cerca(nodo.left, tetto, trovati)
    cerca(nodo.right, tetto, trovati)

def ex1(root):
    trovati = []
    cerca(root, None, trovati)
    return sorted(trovati)
