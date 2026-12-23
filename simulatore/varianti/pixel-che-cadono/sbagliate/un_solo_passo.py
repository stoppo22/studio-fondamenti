nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

import images

def func5(ingresso, uscita):
    img = images.load(ingresso)
    alto, largo = len(img), len(img[0])
    nero = (0, 0, 0)
    nuova = [[nero] * largo for _ in range(alto)]
    spostati = 0
    for x in range(largo):
        arrivo = alto - 1
        for y in range(alto - 1, -1, -1):
            if img[y][x] != nero:
                giu = y + 1 if y + 1 < alto and img[y + 1][x] == nero else y
                nuova[giu][x] = img[y][x]
                if giu != y:
                    spostati += 1
    images.save(nuova, uscita)
    return spostati
