nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

'''ex1: 6 punti
Progetta la funzione ex1(stagno), ricorsiva o che usa funzioni ricorsive, che riceve una stringa fatta
di caratteri 'R' (rana), 'T' (rospo) e '.' (foglia libera).
Le rane si muovono solo verso destra, i rospi solo verso sinistra. In ogni mossa un solo animale:
  - avanza di un posto, se nella sua direzione c'è subito una foglia libera; oppure
  - salta di due posti, se subito davanti c'è un animale dell'altra specie e dopo di lui una foglia
    libera. Non si salta un animale della propria specie.
Il gioco prosegue finché qualche animale può muoversi.
La funzione ritorna la lista, senza ripetizioni e in ordine alfabetico, di tutte le posizioni finali
(le stringhe in cui nessun animale può più muoversi) raggiungibili da stagno. Se nessun animale può
muoversi all'inizio, la lista contiene solo stagno.
Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio:
  ex1('RR.T') ritorna ['.RRT', 'T.RR']
  Se avanza la seconda rana e poi la prima si arriva a '.RRT', dove nessuno può muoversi. Se invece
  comincia il rospo si ottiene 'RRT.' e, proseguendo, si arriva a 'T.RR'.
'''
def ex1(stagno):
    pass
