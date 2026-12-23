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
        return valori[0] - valori[1] if len(valori) > 1 else valori[0]
    totale = 1
    for v in valori:
        totale *= v
    return totale
