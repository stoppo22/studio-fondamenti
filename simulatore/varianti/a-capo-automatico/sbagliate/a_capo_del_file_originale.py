nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def func4(ingresso, uscita, larghezza):
    with open(ingresso, encoding='utf8') as f:
        linee = f.read().split('\n')
    righe = []
    for linea in linee:
     for n, parola in enumerate(linea.split()):
        if righe and n and len(righe[-1]) + 1 + len(parola) <= larghezza:
            righe[-1] += ' ' + parola
        else:
            righe.append(parola)
    with open(uscita, 'w', encoding='utf8') as f:
        for riga in righe:
            f.write(riga + '\n')
    return len(righe)
