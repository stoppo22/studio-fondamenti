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
    return do_test([[(8, 10), (1, 3), (2, 6), (15, 18), (10, 11)]],
                   [(1, 6), (8, 11), (15, 18)],
                   {0: [(8, 10), (1, 3), (2, 6), (15, 18), (10, 11)]},
                   [])

def test_func2_2(run=True):
    return do_test([[]],
                   [],
                   {},
                   [])

def test_func2_3(run=True):
    return do_test([[(4, 4)]],
                   [(4, 4)],
                   {},
                   [])

def test_func2_4(run=True):
    return do_test([[(1, 3), (4, 5)]],
                   [(1, 3), (4, 5)],
                   {},
                   [])

def test_func2_5(run=True):
    return do_test([[(1, 3), (3, 5)]],
                   [(1, 5)],
                   {},
                   [])

def test_func2_6(run=True):
    return do_test([[(1, 20), (2, 3), (5, 6), (19, 21)]],
                   [(1, 21)],
                   {},
                   [])

def test_func2_7(run=True):
    return do_test([[(5, 5), (5, 5), (-3, -1), (-1, 0), (7, 9), (6, 6)]],
                   [(-3, 0), (5, 5), (6, 6), (7, 9)],
                   {},
                   [])

def test_func2_8(run=True):
    return do_test([[(0, 0), (13, 14), (26, 28), (39, 42), (52, 52), (65, 66), (78, 80), (91, 94), (7, 7), (20, 21), (33, 35), (46, 49), (59, 59), (72, 73), (85, 87), (1, 4), (14, 14), (27, 28), (40, 42), (53, 56), (66, 66), (79, 80), (92, 94), (8, 11), (21, 21), (34, 35), (47, 49), (60, 63), (73, 73), (86, 87), (2, 4), (15, 18), (28, 28), (41, 42), (54, 56), (67, 70), (80, 80), (93, 94), (9, 11), (22, 25), (35, 35), (48, 49), (61, 63), (74, 77), (87, 87), (3, 4), (16, 18), (29, 32), (42, 42), (55, 56), (68, 70), (81, 84), (94, 94), (10, 11), (23, 25), (36, 39), (49, 49), (62, 63), (75, 77), (88, 91)]],
                   [(0, 0), (1, 4), (7, 7), (8, 11), (13, 14), (15, 18), (20, 21), (22, 25), (26, 28), (29, 32), (33, 35), (36, 42), (46, 49), (52, 52), (53, 56), (59, 59), (60, 63), (65, 66), (67, 70), (72, 73), (74, 77), (78, 80), (81, 84), (85, 87), (88, 94)],
                   {},
                   [])


tests = [
    test_func2_1, test_func2_2, test_func2_3, test_func2_4, test_func2_5, test_func2_6, test_func2_7, test_func2_8,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
