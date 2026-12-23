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
    return do_test(['dati/t1.txt', 'out1.txt', 12],
                   7,
                   {},
                   [('out1.txt', 'attesi/exp1.txt')])

def test_func4_2(run=True):
    return do_test(['dati/t2.txt', 'out2.txt', 10],
                   0,
                   {},
                   [('out2.txt', 'attesi/exp2.txt')])

def test_func4_3(run=True):
    return do_test(['dati/t3.txt', 'out3.txt', 8],
                   3,
                   {},
                   [('out3.txt', 'attesi/exp3.txt')])

def test_func4_4(run=True):
    return do_test(['dati/t4.txt', 'out4.txt', 5],
                   3,
                   {},
                   [('out4.txt', 'attesi/exp4.txt')])

def test_func4_5(run=True):
    return do_test(['dati/t5.txt', 'out5.txt', 100],
                   1,
                   {},
                   [('out5.txt', 'attesi/exp5.txt')])

def test_func4_6(run=True):
    return do_test(['dati/t6.txt', 'out6.txt', 15],
                   34,
                   {},
                   [('out6.txt', 'attesi/exp6.txt')])


tests = [
    test_func4_1, test_func4_2, test_func4_3, test_func4_4, test_func4_5, test_func4_6,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
