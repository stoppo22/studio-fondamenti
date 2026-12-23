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
    res = program.func5(*args)
    if res is None:
        raise testlib.NotImplemented()
    testlib.check_val(res, expected)
    for i, atteso in after.items():
        testlib.check_val(args[i], atteso)
    for uscita, atteso in files:
        testlib.check_img_file(uscita, atteso)
    return 6/6


def test_func5_1(run=True):
    return do_test(['dati/i1.png', 'out1.png', 2, (255, 255, 255)],
                   (5, 5),
                   {},
                   [('out1.png', 'attesi/exp1.png')])

def test_func5_2(run=True):
    return do_test(['dati/i2.png', 'out2.png', 3, (255, 255, 255)],
                   (3, 3),
                   {},
                   [('out2.png', 'attesi/exp2.png')])

def test_func5_3(run=True):
    return do_test(['dati/i3.png', 'out3.png', 1, (9, 9, 9)],
                   (5, 3),
                   {},
                   [('out3.png', 'attesi/exp3.png')])

def test_func5_4(run=True):
    return do_test(['dati/i4.png', 'out4.png', 4, (255, 0, 255)],
                   (24, 4),
                   {},
                   [('out4.png', 'attesi/exp4.png')])

def test_func5_5(run=True):
    return do_test(['dati/i5.png', 'out5.png', 2, (0, 255, 255)],
                   (2, 17),
                   {},
                   [('out5.png', 'attesi/exp5.png')])

def test_func5_6(run=True):
    return do_test(['dati/i6.png', 'out6.png', 5, (128, 128, 128)],
                   (71, 53),
                   {},
                   [('out6.png', 'attesi/exp6.png')])


tests = [
    test_func5_1, test_func5_2, test_func5_3, test_func5_4, test_func5_5, test_func5_6,
]


if __name__ == '__main__':
    if not test_personal_data_entry():
        sys.exit()
    check_expected()
    testlib.runtests(tests, verbose=True, logfile='grade.csv', stack_trace=DEBUG)
