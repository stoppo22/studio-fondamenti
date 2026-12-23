nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

import images

def func5(ingresso, uscita, k, colore):
    img = images.load(ingresso)
    alto, largo = len(img), len(img[0])
    w = largo * k + largo + 1
    h = alto * k + alto + 1
    nuova = [[colore] * w for _ in range(h)]
    for y in range(alto):
        for x in range(largo):
            for dy in range(k):
                for dx in range(k):
                    nuova[y * (k + 1) + dy + 1][x * (k + 1) + dx + 1] = img[y][x]
    images.save(nuova, uscita)
    return w, h
