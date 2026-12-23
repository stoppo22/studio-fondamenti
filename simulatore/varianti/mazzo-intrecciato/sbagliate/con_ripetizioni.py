nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def intrecci(a, b):
    if not a or not b:
        return [a + b]
    con_a = [a[0] + s for s in intrecci(a[1:], b)]
    con_b = [b[0] + s for s in intrecci(a, b[1:])]
    return con_a + con_b

def ex1(a, b):
    return sorted(intrecci(a, b))
