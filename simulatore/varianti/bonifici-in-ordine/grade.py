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
    res = program.func2(*args)
    if res is None:
        raise testlib.NotImplemented()
    testlib.check_val(res, expected)
    for i, atteso in after.items():
        testlib.check_val(args[i], atteso)
    for uscita, atteso in files:
        testlib.check_text_file(uscita, atteso)
    return 4/8


def test_func2_1(run=True):
    return do_test([{'ada': 50, 'bo': 0}, [('ada', 'bo', 30), ('bo', 'cy', 40), ('bo', 'cy', 30)]],
                   [1],
                   {0: {'ada': 20, 'bo': 0, 'cy': 30}},
                   [])

def test_func2_2(run=True):
    return do_test([{}, []],
                   [],
                   {0: {}},
                   [])

def test_func2_3(run=True):
    return do_test([{'x': 10}, [('x', 'y', 10)]],
                   [],
                   {0: {'x': 0, 'y': 10}},
                   [])

def test_func2_4(run=True):
    return do_test([{'x': 10}, [('z', 'x', 1), ('x', 'x', 5)]],
                   [0],
                   {0: {'x': 10}},
                   [])

def test_func2_5(run=True):
    return do_test([{'a': 100, 'b': 5, 'c': 0}, [('c', 'a', 1), ('a', 'c', 60), ('c', 'b', 60), ('b', 'a', 66), ('b', 'a', 65), ('a', 'd', 200)]],
                   [0, 3, 5],
                   {0: {'a': 105, 'b': 0, 'c': 0}},
                   [])

def test_func2_6(run=True):
    return do_test([{'a': 3}, [('a', 'b', 2), ('a', 'b', 2), ('b', 'a', 2), ('a', 'b', 3), ('b', 'c', 3), ('c', 'a', 4)]],
                   [1, 5],
                   {0: {'a': 0, 'b': 0, 'c': 3}},
                   [])

def test_func2_7(run=True):
    return do_test([{'m': 0, 'n': 7}, [('n', 'm', 7), ('m', 'n', 7), ('m', 'n', 1), ('n', 'p', 7), ('p', 'm', 7)]],
                   [2],
                   {0: {'m': 7, 'n': 0, 'p': 0}},
                   [])

def test_func2_8(run=True):
    return do_test([{'k': 1}, [('q', 'k', 1), ('k', 'q', 2), ('k', 'q', 1), ('q', 'k', 1), ('q', 'k', 1)]],
                   [0, 1, 4],
                   {0: {'k': 1, 'q': 0}},
                   [])


tests = [
    test_func2_1, test_func2_2, test_func2_3, test_func2_4, test_func2_5, test_func2_6, test_func2_7, test_func2_8,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
