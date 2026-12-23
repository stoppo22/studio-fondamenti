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
    return 6/8


def test_func4_1(run=True):
    return do_test([[[1, 2, 3], [4, 5, 6]], 1],
                   1,
                   {0: [[4, 1, 2], [5, 6, 3]]},
                   [])

def test_func4_2(run=True):
    return do_test([[[1, 2], [3, 4]], 0],
                   1,
                   {0: [[1, 2], [3, 4]]},
                   [])

def test_func4_3(run=True):
    return do_test([[[1, 2], [3, 4]], 5],
                   1,
                   {0: [[3, 1], [4, 2]]},
                   [])

def test_func4_4(run=True):
    return do_test([[[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11], [12, 13, 14, 15]], 1],
                   2,
                   {0: [[4, 0, 1, 2], [8, 9, 5, 3], [12, 10, 6, 7], [13, 14, 15, 11]]},
                   [])

def test_func4_5(run=True):
    return do_test([[[0, 1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12, 13], [14, 15, 16, 17, 18, 19, 20], [21, 22, 23, 24, 25, 26, 27]], 3],
                   2,
                   {0: [[21, 14, 7, 0, 1, 2, 3], [22, 17, 16, 15, 8, 9, 4], [23, 18, 19, 12, 11, 10, 5], [24, 25, 26, 27, 20, 13, 6]]},
                   [])

def test_func4_6(run=True):
    return do_test([[[0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11], [12, 13, 14, 15, 16, 17], [18, 19, 20, 21, 22, 23], [24, 25, 26, 27, 28, 29], [30, 31, 32, 33, 34, 35], [36, 37, 38, 39, 40, 41], [42, 43, 44, 45, 46, 47], [48, 49, 50, 51, 52, 53]], 100],
                   3,
                   {0: [[4, 5, 11, 17, 23, 29], [3, 40, 46, 45, 44, 35], [2, 34, 14, 15, 43, 41], [1, 28, 20, 21, 37, 47], [0, 22, 26, 27, 31, 53], [6, 16, 32, 33, 25, 52], [12, 10, 38, 39, 19, 51], [18, 9, 8, 7, 13, 50], [24, 30, 36, 42, 48, 49]]},
                   [])

def test_func4_7(run=True):
    return do_test([[[0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11], [12, 13, 14, 15, 16, 17], [18, 19, 20, 21, 22, 23], [24, 25, 26, 27, 28, 29], [30, 31, 32, 33, 34, 35]], 20],
                   3,
                   {0: [[0, 1, 2, 3, 4, 5], [6, 16, 22, 28, 27, 11], [12, 10, 14, 15, 26, 17], [18, 9, 20, 21, 25, 23], [24, 8, 7, 13, 19, 29], [30, 31, 32, 33, 34, 35]]},
                   [])

def test_func4_8(run=True):
    return do_test([[[0, 1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11, 12, 13, 14, 15]], 2],
                   1,
                   {0: [[9, 8, 0, 1, 2, 3, 4, 5], [10, 11, 12, 13, 14, 15, 7, 6]]},
                   [])


tests = [
    test_func4_1, test_func4_2, test_func4_3, test_func4_4, test_func4_5, test_func4_6, test_func4_7, test_func4_8,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
