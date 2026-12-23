nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def func4(libretti):
    materie = {}
    for nome, voti in libretti.items():
        for materia, voto in voti.items():
            materie.setdefault(materia, [])
            if voto >= 18:
                materie[materia].append((-voto, nome))
    return {m: [nome for _, nome in sorted(c)] for m, c in materie.items()}
