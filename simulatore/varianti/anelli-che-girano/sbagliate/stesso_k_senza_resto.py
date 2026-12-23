nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def cornice(alto, largo, d):
    basso, destra = alto - 1 - d, largo - 1 - d
    posti = [(d, c) for c in range(d, destra)]
    posti += [(r, destra) for r in range(d, basso)]
    posti += [(basso, c) for c in range(destra, d, -1)]
    posti += [(r, d) for r in range(basso, d, -1)]
    return posti

def func4(m, k):
    alto, largo = len(m), len(m[0])
    anelli = min(alto, largo) // 2
    for d in range(anelli):
        posti = cornice(alto, largo, d)
        valori = [m[r][c] for r, c in posti]
        for i, (r, c) in enumerate(posti):
            m[r][c] = valori[i - k] if k < len(valori) else valori[i]
    return anelli
