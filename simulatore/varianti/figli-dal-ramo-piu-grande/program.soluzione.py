nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def ex1(root):
    pesati = [(ex1(s), s) for s in root.sons]
    pesati.sort(key=lambda c: (-c[0], c[1].value))
    root.sons = [s for _, s in pesati]
    return 1 + sum(n for n, _ in pesati)
