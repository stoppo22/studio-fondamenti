nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def sequenze(n):
    if n == 1:
        return [[1]]
    prossimi = [n - 1]
    if n % 2 == 0:
        prossimi.append(n // 2)
    if n % 3 == 0:
        prossimi.append(n // 3)
    return [[n] + s for p in prossimi for s in sequenze(p)]

def ex1(n):
    return sorted(sequenze(n), key=lambda s: (len(s), s))
