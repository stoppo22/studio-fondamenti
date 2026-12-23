nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

import os

def raccogli(cartella, gruppi):
    for nome in os.listdir(cartella):
        percorso = cartella + '/' + nome
        if os.path.isdir(percorso):
            raccogli(percorso, gruppi)
        else:
            with open(percorso, encoding='utf8') as f:
                gruppi.setdefault((nome, f.read()), []).append(percorso)

def ex1(cartella):
    gruppi = {}
    raccogli(cartella, gruppi)
    copie = [sorted(g) for g in gruppi.values() if len(g) > 1]
    return sorted(copie, key=lambda g: (-len(g), g[0]))
