# -*- coding: utf-8 -*-
import isrecursive
import tree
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


def costruisci(l):
    return None if l is None else tree.BinaryTree.fromList(l)

def prepara(args):
    args[0] = costruisci(args[0])
    return args


def do_test(args, expected, after=(), files=()):
    after = dict(after)
    if not DEBUG:
        try:
            isrecursive.decorate_module(program)
            res = program.ex1(*prepara([[5, [-4, [-1, None, None], [6, None, None]], [-7, None, [2, None, None]]]]))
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
        testlib.check_val(None if args[i] is None else args[i].toList(), atteso)
    for uscita, atteso in files:
        testlib.check_text_file(uscita, atteso)
    return 6/8


def test_ex1_1(run=True):
    return do_test([[5, [-4, [-1, None, None], [6, None, None]], [-7, None, [2, None, None]]]],
                   3,
                   {0: [5, [-4, None, [6, None, None]], None]},
                   [])

def test_ex1_2(run=True):
    return do_test([None],
                   0,
                   {},
                   [])

def test_ex1_3(run=True):
    return do_test([[-9, None, None]],
                   0,
                   {0: [-9, None, None]},
                   [])

def test_ex1_4(run=True):
    return do_test([[-3, [2, None, None], [-2, None, [1, None, None]]]],
                   2,
                   {0: [-3, [2, None, None], None]},
                   [])

def test_ex1_5(run=True):
    return do_test([[0, [0, None, None], [3, [-3, None, None], None]]],
                   1,
                   {0: [0, [0, None, None], [3, None, None]]},
                   [])

def test_ex1_6(run=True):
    return do_test([[1, [4, [-9, [8, None, None], None], [2, None, None]], [3, [-1, None, None], [-2, [5, None, None], None]]]],
                   3,
                   {0: [1, [4, None, [2, None, None]], [3, None, [-2, [5, None, None], None]]]},
                   [])

def test_ex1_7(run=True):
    return do_test([[2, [-6, [7, None, [-10, None, None]], [1, None, None]], [4, [-5, [3, None, None], None], None]]],
                   6,
                   {0: [2, None, [4, None, None]]},
                   [])

def test_ex1_8(run=True):
    return do_test([[-1, [-1, [-1, [-1, None, None], None], None], [10, None, None]]],
                   3,
                   {0: [-1, None, [10, None, None]]},
                   [])


tests = [
    test_ex1_1, test_ex1_2, test_ex1_3, test_ex1_4, test_ex1_5, test_ex1_6, test_ex1_7, test_ex1_8,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
