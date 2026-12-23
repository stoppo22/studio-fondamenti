nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def sequenze(n):
    if n == 1:
        return [[1]]
    prossimi = {n - 1} if n % 2 and n % 3 else set()
    if n % 2 == 0:
        prossimi.add(n // 2)
    if n % 3 == 0:
        prossimi.add(n // 3)
    return [[n] + s for p in prossimi for s in sequenze(p)]

def ex1(n):
    return sorted(sequenze(n), key=lambda s: (len(s), s))
