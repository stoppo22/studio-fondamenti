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
    return do_test([{'ugo': {'analisi': 18, 'reti': 15}, 'eva': {'analisi': 30}, 'ada': {'analisi': 18}}],
                   {'analisi': ['eva', 'ada', 'ugo']},
                   {0: {'ugo': {'analisi': 18, 'reti': 15}, 'eva': {'analisi': 30}, 'ada': {'analisi': 18}}},
                   [])

def test_func4_2(run=True):
    return do_test([{}],
                   {},
                   {},
                   [])

def test_func4_3(run=True):
    return do_test([{'a': {}}],
                   {},
                   {},
                   [])

def test_func4_4(run=True):
    return do_test([{'a': {'x': 17}, 'b': {'x': 0}}],
                   {},
                   {},
                   [])

def test_func4_5(run=True):
    return do_test([{'zoe': {'x': 25, 'y': 25}, 'al': {'x': 25, 'y': 24}, 'mo': {'y': 31, 'z': 18}}],
                   {'x': ['al', 'zoe'], 'y': ['mo', 'zoe', 'al'], 'z': ['mo']},
                   {0: {'zoe': {'x': 25, 'y': 25}, 'al': {'x': 25, 'y': 24}, 'mo': {'y': 31, 'z': 18}}},
                   [])

def test_func4_6(run=True):
    return do_test([{'s00': {'b': 19, 'c': 24}, 's01': {'a': 21, 'b': 26, 'd': 19}, 's02': {'a': 28, 'c': 21, 'd': 26}, 's03': {'b': 23, 'c': 28}, 's04': {'a': 25, 'b': 30, 'd': 23}, 's05': {'a': 15, 'c': 25, 'd': 30}, 's06': {'b': 27, 'c': 15}, 's07': {'a': 29, 'b': 17, 'd': 27}, 's08': {'a': 19, 'c': 29, 'd': 17}, 's09': {'b': 14, 'c': 19}, 's10': {'a': 16, 'b': 21, 'd': 14}, 's11': {'a': 23, 'c': 16, 'd': 21}, 's12': {'b': 18, 'c': 23}, 's13': {'a': 20, 'b': 25, 'd': 18}, 's14': {'a': 27, 'c': 20, 'd': 25}, 's15': {'b': 22, 'c': 27}, 's16': {'a': 24, 'b': 29, 'd': 22}, 's17': {'a': 14, 'c': 24, 'd': 29}, 's18': {'b': 26, 'c': 14}, 's19': {'a': 28, 'b': 16, 'd': 26}, 's20': {'a': 18, 'c': 28, 'd': 16}, 's21': {'b': 30, 'c': 18}, 's22': {'a': 15, 'b': 20, 'd': 30}, 's23': {'a': 22, 'c': 15, 'd': 20}, 's24': {'b': 17, 'c': 22}}],
                   {'b': ['s04', 's21', 's16', 's06', 's01', 's18', 's13', 's03', 's15', 's10', 's22', 's00', 's12'], 'c': ['s08', 's03', 's20', 's15', 's05', 's00', 's17', 's12', 's24', 's02', 's14', 's09', 's21'], 'a': ['s07', 's02', 's19', 's14', 's04', 's16', 's11', 's23', 's01', 's13', 's08', 's20'], 'd': ['s05', 's22', 's17', 's07', 's02', 's19', 's14', 's04', 's16', 's11', 's23', 's01', 's13']},
                   {0: {'s00': {'b': 19, 'c': 24}, 's01': {'a': 21, 'b': 26, 'd': 19}, 's02': {'a': 28, 'c': 21, 'd': 26}, 's03': {'b': 23, 'c': 28}, 's04': {'a': 25, 'b': 30, 'd': 23}, 's05': {'a': 15, 'c': 25, 'd': 30}, 's06': {'b': 27, 'c': 15}, 's07': {'a': 29, 'b': 17, 'd': 27}, 's08': {'a': 19, 'c': 29, 'd': 17}, 's09': {'b': 14, 'c': 19}, 's10': {'a': 16, 'b': 21, 'd': 14}, 's11': {'a': 23, 'c': 16, 'd': 21}, 's12': {'b': 18, 'c': 23}, 's13': {'a': 20, 'b': 25, 'd': 18}, 's14': {'a': 27, 'c': 20, 'd': 25}, 's15': {'b': 22, 'c': 27}, 's16': {'a': 24, 'b': 29, 'd': 22}, 's17': {'a': 14, 'c': 24, 'd': 29}, 's18': {'b': 26, 'c': 14}, 's19': {'a': 28, 'b': 16, 'd': 26}, 's20': {'a': 18, 'c': 28, 'd': 16}, 's21': {'b': 30, 'c': 18}, 's22': {'a': 15, 'b': 20, 'd': 30}, 's23': {'a': 22, 'c': 15, 'd': 20}, 's24': {'b': 17, 'c': 22}}},
                   [])

def test_func4_7(run=True):
    return do_test([{'Bo': {'reti': 20}, 'bea': {'reti': 20}, 'Zed': {'reti': 20}}],
                   {'reti': ['Bo', 'Zed', 'bea']},
                   {0: {'Bo': {'reti': 20}, 'bea': {'reti': 20}, 'Zed': {'reti': 20}}},
                   [])

def test_func4_8(run=True):
    return do_test([{'u': {'a': 18, 'b': 17, 'c': 19}, 'v': {'b': 18, 'c': 19}}],
                   {'a': ['u'], 'c': ['u', 'v'], 'b': ['v']},
                   {0: {'u': {'a': 18, 'b': 17, 'c': 19}, 'v': {'b': 18, 'c': 19}}},
                   [])


tests = [
    test_func4_1, test_func4_2, test_func4_3, test_func4_4, test_func4_5, test_func4_6, test_func4_7, test_func4_8,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
