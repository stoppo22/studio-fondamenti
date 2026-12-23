# -*- coding: utf-8 -*-
import isrecursive
import nary_tree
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
    return nary_tree.NaryTree.fromList(l)

def prepara(args):
    args[0] = costruisci(args[0])
    return args


def do_test(args, expected, after=(), files=()):
    after = dict(after)
    if not DEBUG:
        try:
            isrecursive.decorate_module(program)
            res = program.ex1(*prepara([[1, [5, [4], [2], [3, [6, [7], [8]]]]]]))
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
    return do_test([[1, [5, [4], [2], [3, [6, [7], [8]]]]]],
                   2,
                   {0: [6, [4], [2], [9, [7], [8]]]},
                   [])

def test_ex1_2(run=True):
    return do_test([[3]],
                   0,
                   {0: [3]},
                   [])

def test_ex1_3(run=True):
    return do_test([[1, [2, [3, [4]]]]],
                   3,
                   {0: [10]},
                   [])

def test_ex1_4(run=True):
    return do_test([[5, [1], [2]]],
                   0,
                   {0: [5, [1], [2]]},
                   [])

def test_ex1_5(run=True):
    return do_test([[2, [1, [1, [1, [5], [6]]]], [9]]],
                   2,
                   {0: [2, [3, [5], [6]], [9]]},
                   [])

def test_ex1_6(run=True):
    return do_test([[0, [7, [-7]], [4, [1, [2]]], [3, [3], [3, [3]]]]],
                   4,
                   {0: [0, [0], [7], [3, [3], [6]]]},
                   [])

def test_ex1_7(run=True):
    return do_test([[1, [2, [3], [4, [5, [6], [7, [8]]]]]]],
                   3,
                   {0: [3, [3], [9, [6], [15]]]},
                   [])

def test_ex1_8(run=True):
    return do_test([[-1, [-2], [10, [10, [10], [1, [1]]]]]],
                   2,
                   {0: [-1, [-2], [20, [10], [2]]]},
                   [])


tests = [
    test_ex1_1, test_ex1_2, test_ex1_3, test_ex1_4, test_ex1_5, test_ex1_6, test_ex1_7, test_ex1_8,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
