nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

import os

def raccogli(cartella, livello, migliori):
    for nome in os.listdir(cartella):
        percorso = cartella + '/' + nome
        if os.path.isdir(percorso):
            raccogli(percorso, livello + 1, migliori)
        elif '.' in nome:
            est = nome.split('.')[-1]
            candidato = (-livello, percorso)
            if est not in migliori or candidato[0] < migliori[est][0] or candidato[0] == migliori[est][0] and candidato[1] > migliori[est][1]:
                migliori[est] = candidato

def ex1(cartella):
    migliori = {}
    raccogli(cartella, 0, migliori)
    return {est: c[1] for est, c in migliori.items()}
