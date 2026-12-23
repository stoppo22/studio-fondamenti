nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def func4(tabella, uscita, colonne, chiave, valore):
    with open(tabella, encoding='utf8') as f:
        dati = [riga.split(';') for riga in f.read().splitlines()]
    nomi = dati[0]
    posizioni = [nomi.index(c) for c in colonne]
    filtro = nomi.index(chiave)
    scelti = [r for r in dati[1:] if r[filtro].strip().lower() == valore.lower()]
    with open(uscita, 'w', encoding='utf8') as f:
        for r in [nomi] + scelti:
            f.write(';'.join(r[i] for i in posizioni) + '\n')
    return len(scelti)
