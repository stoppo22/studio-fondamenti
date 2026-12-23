nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def func2(intervalli):
    uniti = []
    for inizio, fine in sorted(intervalli):
        if uniti and inizio <= uniti[-1][1]:
            uniti[-1] = (uniti[-1][0], max(uniti[-1][1], fine))
        else:
            uniti.append((inizio, fine))
    return uniti
