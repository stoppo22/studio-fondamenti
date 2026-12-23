nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

'''func4: 6 punti
Progetta la funzione func4(registro, riepilogo) che riceve i percorsi di due file di testo.
Il file registro contiene una riga per ogni timbratura, nel formato orario,nome,verso
dove l'orario è HH:MM e il verso è IN (entrata) oppure OUT (uscita). Le righe di una stessa persona sono
in ordine di tempo e riguardano lo stesso giorno, salvo quanto segue.
La presenza di una persona si ottiene accoppiando ogni uscita con la sua ultima entrata non ancora
accoppiata:
  - un OUT senza un IN in attesa si ignora;
  - un IN seguito da un altro IN, senza OUT in mezzo, viene sostituito dal secondo;
  - un IN rimasto senza OUT non conta.
La funzione scrive nel file riepilogo una riga per ogni persona con almeno un minuto di presenza, nel
formato nome: minuti, ordinate per minuti decrescenti e, a parità, per nome in ordine alfabetico. Ogni
riga termina con un'andata a capo. La funzione ritorna il numero di righe scritte.

Esempio: con il registro
  08:00,anna,IN
  08:30,luca,IN
  12:00,anna,OUT
  12:00,luca,OUT
  13:00,anna,IN
  17:15,anna,OUT
il riepilogo contiene le righe 'anna: 495' e 'luca: 210' e la funzione ritorna 2.
'''
def func4(registro, riepilogo):
    pass
