nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def ex1(root):
    for s in root.sons:
        ex1(s)
    pesati = [(1 + len(s.sons), s) for s in root.sons]
    pesati.sort(key=lambda c: (-c[0], c[1].value))
    root.sons = [s for _, s in pesati]
    return 1 + sum(ex1(s) for s in root.sons)
