nome = "NOME"
cognome = "COGNOME"
matricola = "MATRICOLA"

import os

'''ex1: 6 punti
Progetta la funzione ex1(cartella), ricorsiva o che usa funzioni ricorsive, che riceve il percorso di
una cartella che contiene, anche in sottocartelle di ogni livello, dei file di testo.
Due file sono copie se hanno esattamente lo stesso contenuto (contano anche spazi, maiuscole e andate a
capo), qualunque sia il loro nome.
La funzione ritorna una lista di gruppi: ogni gruppo è la lista, in ordine alfabetico, dei percorsi di
almeno due file che sono copie fra loro. I file senza copie non compaiono. I gruppi sono ordinati per
numero di file decrescente e, a parità, secondo il primo percorso di ciascun gruppo.
Ogni percorso si scrive come il parametro cartella seguito dai nomi delle sottocartelle e del file,
separati da '/'. Se non ci sono copie ritorna la lista vuota.
È vietato usare os.walk. Le funzioni ricorsive vanno definite a livello esterno del modulo.

Esempio: se 'dati/g1' contiene a.txt e uno/c.txt con scritto ciao, b.txt e uno/due/d.md con scritto
altro, e uno/e.txt con scritto unico (ognuno seguito da un'andata a capo), allora ex1('dati/g1') ritorna
  [['dati/g1/a.txt', 'dati/g1/uno/c.txt'], ['dati/g1/b.txt', 'dati/g1/uno/due/d.md']]
'''
def ex1(cartella):
    pass
