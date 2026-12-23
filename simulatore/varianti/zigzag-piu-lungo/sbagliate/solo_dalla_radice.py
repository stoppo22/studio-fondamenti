nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

def visita(nodo):
    if nodo is None:
        return -1, -1, 0
    sin_s, sin_d, migliore_s = visita(nodo.left)
    des_s, des_d, migliore_d = visita(nodo.right)
    va_sin = 1 + sin_d
    va_des = 1 + des_s
    return va_sin, va_des, max(va_sin, va_des, migliore_s, migliore_d)

def ex1(root):
    return max(0, *visita(root)[:2]) if root else 0
