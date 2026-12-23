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
            res = program.ex1(*prepara([4]))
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
    return 6/8


def test_ex1_1(run=True):
    return do_test([4],
                   [[4, 2, 1], [4, 3, 1], [4, 3, 2, 1]],
                   {},
                   [])

def test_ex1_2(run=True):
    return do_test([1],
                   [[1]],
                   {},
                   [])

def test_ex1_3(run=True):
    return do_test([2],
                   [[2, 1]],
                   {},
                   [])

def test_ex1_4(run=True):
    return do_test([3],
                   [[3, 1], [3, 2, 1]],
                   {},
                   [])

def test_ex1_5(run=True):
    return do_test([6],
                   [[6, 2, 1], [6, 3, 1], [6, 3, 2, 1], [6, 5, 4, 2, 1], [6, 5, 4, 3, 1], [6, 5, 4, 3, 2, 1]],
                   {},
                   [])

def test_ex1_6(run=True):
    return do_test([7],
                   [[7, 6, 2, 1], [7, 6, 3, 1], [7, 6, 3, 2, 1], [7, 6, 5, 4, 2, 1], [7, 6, 5, 4, 3, 1], [7, 6, 5, 4, 3, 2, 1]],
                   {},
                   [])

def test_ex1_7(run=True):
    return do_test([9],
                   [[9, 3, 1], [9, 3, 2, 1], [9, 8, 4, 2, 1], [9, 8, 4, 3, 1], [9, 8, 4, 3, 2, 1], [9, 8, 7, 6, 2, 1], [9, 8, 7, 6, 3, 1], [9, 8, 7, 6, 3, 2, 1], [9, 8, 7, 6, 5, 4, 2, 1], [9, 8, 7, 6, 5, 4, 3, 1], [9, 8, 7, 6, 5, 4, 3, 2, 1]],
                   {},
                   [])

def test_ex1_8(run=True):
    return do_test([12],
                   [[12, 4, 2, 1], [12, 4, 3, 1], [12, 6, 2, 1], [12, 6, 3, 1], [12, 4, 3, 2, 1], [12, 6, 3, 2, 1], [12, 6, 5, 4, 2, 1], [12, 6, 5, 4, 3, 1], [12, 11, 10, 9, 3, 1], [12, 6, 5, 4, 3, 2, 1], [12, 11, 10, 5, 4, 2, 1], [12, 11, 10, 5, 4, 3, 1], [12, 11, 10, 9, 3, 2, 1], [12, 11, 10, 5, 4, 3, 2, 1], [12, 11, 10, 9, 8, 4, 2, 1], [12, 11, 10, 9, 8, 4, 3, 1], [12, 11, 10, 9, 8, 4, 3, 2, 1], [12, 11, 10, 9, 8, 7, 6, 2, 1], [12, 11, 10, 9, 8, 7, 6, 3, 1], [12, 11, 10, 9, 8, 7, 6, 3, 2, 1], [12, 11, 10, 9, 8, 7, 6, 5, 4, 2, 1], [12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 1], [12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]],
                   {},
                   [])


tests = [
    test_ex1_1, test_ex1_2, test_ex1_3, test_ex1_4, test_ex1_5, test_ex1_6, test_ex1_7, test_ex1_8,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
