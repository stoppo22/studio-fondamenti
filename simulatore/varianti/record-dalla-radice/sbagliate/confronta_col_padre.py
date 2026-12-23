nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def cerca(nodo, tetto, trovati):
    if nodo is None:
        return
    if tetto is None or nodo.value > tetto:
        trovati.append(nodo.value)
    cerca(nodo.left, nodo.value, trovati)
    cerca(nodo.right, nodo.value, trovati)

def ex1(root):
    trovati = []
    cerca(root, None, trovati)
    return trovati
