nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def frasi(testo, parole):
    if not testo:
        return [[]]
    trovate = []
    for i in range(1, len(testo) + 1):
        if testo[:i] in parole:
            trovate += [[testo[:i]] + resto for resto in frasi(testo[i:], parole)]
            break
    return trovate

def ex1(testo, parole):
    return sorted(' '.join(f) for f in frasi(testo, parole))
