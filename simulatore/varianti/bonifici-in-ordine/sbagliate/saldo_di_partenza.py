nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def func2(saldi, bonifici):
    rifiutati = []
    iniziali = dict(saldi)
    for i, (da, a, importo) in enumerate(bonifici):
        if da in saldi and iniziali.get(da, 0) >= importo:
            saldi[da] -= importo
            saldi[a] = saldi.get(a, 0) + importo
        else:
            rifiutati.append(i)
    return rifiutati
