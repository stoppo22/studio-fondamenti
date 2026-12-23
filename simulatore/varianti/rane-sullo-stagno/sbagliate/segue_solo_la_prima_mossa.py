nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def mosse(s):
    esiti = []
    for i, c in enumerate(s):
        passo = 1 if c == 'R' else -1 if c == 'T' else 0
        if not passo:
            continue
        vicino = i + passo
        oltre = i + 2 * passo
        if 0 <= vicino < len(s) and s[vicino] == '.':
            esiti.append(scambia(s, i, vicino))
        elif 0 <= oltre < len(s) and s[vicino] not in ('.', c) and s[oltre] == '.':
            esiti.append(scambia(s, i, oltre))
    return esiti

def scambia(s, i, j):
    lettere = list(s)
    lettere[i], lettere[j] = lettere[j], lettere[i]
    return ''.join(lettere)

def finali(s):
    prossime = mosse(s)
    if not prossime:
        return {s}
    trovate = set()
    for p in prossime[:1]:
        trovate |= finali(p)
    return trovate

def ex1(stagno):
    return sorted(finali(stagno))
