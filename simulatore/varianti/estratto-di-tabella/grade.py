# -*- coding: utf-8 -*-
import testlib
import os
import sys
from testlib import my_print, COL, check_expected

if not os.path.isfile('program.py'):
    print('WARNING: You have to rename the program.empty.py!!!')
    sys.exit(0)

import program

#### Mettete DEBUG=True per disattivare il test di ricorsione e vedere lo stack trace
DEBUG = False


def test_personal_data_entry(run=True):
    assert program.nome      != 'NOME', "ERRORE: Indica il tuo NOME in program.py"
    assert program.cognome   != 'COGNOME', "ERRORE: Indica il tuo COGNOME in program.py"
    assert program.matricola != 'MATRICOLA', "ERRORE: Indica il tuo NUMERO DI MATRICOLA in program.py"
    return 1e-9


def prepara(args):
    return args


def do_test(args, expected, after=(), files=()):
    after = dict(after)
    args = prepara(args)
    res = program.func4(*args)
    if res is None:
        raise testlib.NotImplemented()
    testlib.check_val(res, expected)
    for i, atteso in after.items():
        testlib.check_val(args[i], atteso)
    for uscita, atteso in files:
        testlib.check_text_file(uscita, atteso)
    return 6/6


def test_func4_1(run=True):
    return do_test(['dati/t1.csv', 'out1.csv', ['voto', 'nome'], 'citta', 'Roma'],
                   2,
                   {},
                   [('out1.csv', 'attesi/exp1.csv')])

def test_func4_2(run=True):
    return do_test(['dati/t2.csv', 'out2.csv', ['c', 'a'], 'b', 'x'],
                   0,
                   {},
                   [('out2.csv', 'attesi/exp2.csv')])

def test_func4_3(run=True):
    return do_test(['dati/t3.csv', 'out3.csv', ['id'], 'tipo', 'mela'],
                   2,
                   {},
                   [('out3.csv', 'attesi/exp3.csv')])

def test_func4_4(run=True):
    return do_test(['dati/t4.csv', 'out4.csv', ['z', 'y', 'x'], 'x', '9'],
                   0,
                   {},
                   [('out4.csv', 'attesi/exp4.csv')])

def test_func4_5(run=True):
    return do_test(['dati/t5.csv', 'out5.csv', ['v', 'k', 'v'], 'k', 'b'],
                   20,
                   {},
                   [('out5.csv', 'attesi/exp5.csv')])

def test_func4_6(run=True):
    return do_test(['dati/t6.csv', 'out6.csv', ['coda'], 'coda', 'si'],
                   2,
                   {},
                   [('out6.csv', 'attesi/exp6.csv')])


tests = [
    test_func4_1, test_func4_2, test_func4_3, test_func4_4, test_func4_5, test_func4_6,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
