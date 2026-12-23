nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

'''func2: 4 punti
Progetta la funzione func2(saldi, bonifici) che riceve un dizionario saldi, da nome di una persona a
intero non negativo, e una lista di bonifici, ognuno una tupla (da, a, importo) con importo intero
positivo.
I bonifici si eseguono nell'ordine della lista. Un bonifico va a buon fine se il mittente è nel
dizionario e il suo saldo, in quel momento, è almeno pari all'importo: l'importo si toglie al mittente e
si aggiunge al destinatario; se il destinatario non è nel dizionario viene aggiunto con quell'importo.
Altrimenti il bonifico è rifiutato e non cambia nulla.
La funzione modifica il dizionario saldi e ritorna la lista delle posizioni (a partire da 0) dei bonifici
rifiutati, in ordine crescente.

Esempio: con saldi = {'ada': 50, 'bo': 0} e bonifici = [('ada', 'bo', 30), ('bo', 'cy', 40),
('bo', 'cy', 30)] la funzione ritorna [1] e saldi diventa {'ada': 20, 'bo': 0, 'cy': 30}.
'''
def func2(saldi, bonifici):
    pass
