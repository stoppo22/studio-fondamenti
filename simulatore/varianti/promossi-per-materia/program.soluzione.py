nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def func4(libretti):
    materie = {}
    for nome, voti in libretti.items():
        for materia, voto in voti.items():
            if voto >= 18:
                materie.setdefault(materia, []).append((-voto, nome))
    return {m: [nome for _, nome in sorted(c)] for m, c in materie.items()}
