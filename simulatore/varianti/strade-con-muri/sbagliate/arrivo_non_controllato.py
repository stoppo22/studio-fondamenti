nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def strade(g, r, c):
    if r >= len(g) or c >= len(g[0]):
        return []
    if r == len(g) - 1 and c == len(g[0]) - 1:
        return ['']
    if g[r][c] == '#':
        return []
    giu = ['B' + s for s in strade(g, r + 1, c)]
    destra = ['D' + s for s in strade(g, r, c + 1)]
    return giu + destra

def ex1(griglia):
    return sorted(strade(griglia, 0, 0))
