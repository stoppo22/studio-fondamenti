nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def ex1(root):
    tolti = 0
    while len(root.sons) == 1:
        figlio = root.sons[0]
        root.value += figlio.value
        root.sons = figlio.sons
        tolti += 1
    for s in root.sons:
        tolti += ex1(s)
    return tolti
