nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

import images

def func5(ingresso, uscita):
    img = images.load(ingresso)
    nero = (0, 0, 0)
    cambiati = 0
    for riga in img:
        posti = [x for x, p in enumerate(riga) if p != nero]
        colori = sorted((riga[x] for x in posti), key=lambda p: (sum(p), p))
        for x, colore in zip(posti, colori):
            if riga[x] != colore:
                cambiati += 1
                riga[x] = colore
    images.save(img, uscita)
    return cambiati
