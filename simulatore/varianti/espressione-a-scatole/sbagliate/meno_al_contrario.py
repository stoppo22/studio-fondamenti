nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def ex1(espr):
    if isinstance(espr, int):
        return espr
    operazione = espr[0]
    valori = [ex1(e) for e in espr[1:]]
    if operazione == 'somma':
        return sum(valori)
    if operazione == 'massimo':
        return max(valori)
    if operazione == 'meno':
        return valori[-1] - sum(valori[:-1])
    totale = 1
    for v in valori:
        totale *= v
    return totale
