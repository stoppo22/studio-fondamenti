nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def intrecci(a, b):
    if not a or not b:
        return {a + b}
    return {a + b, b + a} | {a[0] + s for s in intrecci(a[1:], b)}

def ex1(a, b):
    return sorted(intrecci(a, b))
