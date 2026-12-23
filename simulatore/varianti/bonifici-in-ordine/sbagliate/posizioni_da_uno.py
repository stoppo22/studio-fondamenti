nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def func2(saldi, bonifici):
    rifiutati = []
    for i, (da, a, importo) in enumerate(bonifici, 1):
        if da in saldi and saldi[da] >= importo:
            saldi[da] -= importo
            saldi[a] = saldi.get(a, 0) + importo
        else:
            rifiutati.append(i)
    return rifiutati
