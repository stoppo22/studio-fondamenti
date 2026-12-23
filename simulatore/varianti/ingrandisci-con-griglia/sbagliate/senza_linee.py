nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

import images

def func5(ingresso, uscita, k, colore):
    img = images.load(ingresso)
    alto, largo = len(img), len(img[0])
    w = largo * k
    h = alto * k
    nuova = [[colore] * w for _ in range(h)]
    for y in range(alto):
        for x in range(largo):
            for dy in range(k):
                for dx in range(k):
                    nuova[y * k + dy][x * k + dx] = img[y][x]
    images.save(nuova, uscita)
    return w, h
