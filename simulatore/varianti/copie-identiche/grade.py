# -*- coding: utf-8 -*-
import isrecursive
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
    if not DEBUG:
        try:
            isrecursive.decorate_module(program)
            res = program.ex1(*prepara(['dati/g1']))
        except isrecursive.RecursionDetectedError:
            pass
        else:
            if res is None:
                raise testlib.NotImplemented()
            raise Exception("[ERROR] Il programma non adotta un approccio ricorsivo")
        finally:
            isrecursive.undecorate_module(program)
    args = prepara(args)
    res = program.ex1(*args)
    if res is None:
        raise testlib.NotImplemented()
    testlib.check_val(res, expected)
    for i, atteso in after.items():
        testlib.check_val(args[i], atteso)
    for uscita, atteso in files:
        testlib.check_text_file(uscita, atteso)
    return 6/7


def test_ex1_1(run=True):
    return do_test(['dati/g1'],
                   [['dati/g1/a.txt', 'dati/g1/uno/c.txt'], ['dati/g1/b.txt', 'dati/g1/uno/due/d.md']],
                   {},
                   [])

def test_ex1_2(run=True):
    return do_test(['dati/g2'],
                   [],
                   {},
                   [])

def test_ex1_3(run=True):
    return do_test(['dati/g3'],
                   [],
                   {},
                   [])

def test_ex1_4(run=True):
    return do_test(['dati/g4'],
                   [['dati/g4/k/a.txt', 'dati/g4/z.txt']],
                   {},
                   [])

def test_ex1_5(run=True):
    return do_test(['dati/g5'],
                   [['dati/g5/a/o.txt', 'dati/g5/b.txt', 'dati/g5/m/n/o.txt']],
                   {},
                   [])

def test_ex1_6(run=True):
    return do_test(['dati/g6'],
                   [['dati/g6/0.txt', 'dati/g6/f/5.txt'], ['dati/g6/d/1.txt', 'dati/g6/e/3.txt'], ['dati/g6/d/2.txt', 'dati/g6/e/4.txt']],
                   {},
                   [])

def test_ex1_7(run=True):
    return do_test(['dati/g7'],
                   [['dati/g7/m.txt', 'dati/g7/n/o.txt', 'dati/g7/z.txt'], ['dati/g7/a.txt', 'dati/g7/b/c.txt']],
                   {},
                   [])


tests = [
    test_ex1_1, test_ex1_2, test_ex1_3, test_ex1_4, test_ex1_5, test_ex1_6, test_ex1_7,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
