nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def minuti(orario):
    ore, m = orario.split(':')
    return 60 * int(ore) + int(m)

def func4(registro, riepilogo):
    entrata = {}
    totale = {}
    with open(registro, encoding='utf8') as f:
        for riga in f:
            orario, nome, verso = riga.strip().split(',')
            if verso == 'IN':
                entrata.setdefault(nome, minuti(orario))
            elif nome in entrata:
                totale[nome] = totale.get(nome, 0) + minuti(orario) - entrata.pop(nome)
    presenti = [(nome, t) for nome, t in totale.items() if t > 0]
    presenti.sort(key=lambda p: (-p[1], p[0]))
    with open(riepilogo, 'w', encoding='utf8') as f:
        for nome, t in presenti:
            f.write(f'{nome}: {t}\n')
    return len(presenti)
