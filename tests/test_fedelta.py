"""Il voto del runner è quello di grade.py lanciato a mano. Il lancio a mano non usa il runner."""

import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from simulatore import catalogo, percorsi, runner

PY313 = os.path.realpath(sys._base_executable)
PY39 = "/usr/bin/python3"  # solo sul Mac: altrove i testlib vecchi si aiutano con compat
AMBIENTE = {"PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8"} if runner.MAC else {
    **os.environ, "PYTHONUTF8": "1", "PYTHONPATH": str(percorsi.COMPAT)}


def a_mano(prova_id, soluzione, dove):
    sorg = percorsi.ESAMI / prova_id.replace("__", "/")
    shutil.copytree(sorg, dove)
    for f in [dove, *dove.rglob("*")]:
        f.chmod(f.stat().st_mode | 0o700)
    (dove / "grade.csv").unlink(missing_ok=True)
    if prova_id == "2024-2025__2025-07-21":
        (dove / "ex2_test_data" / "output_images").mkdir(parents=True, exist_ok=True)
    if prova_id == "2021-2022__Esame-6__examPY":
        (dove / "test").mkdir(exist_ok=True)
    codice = (sorg / soluzione).read_text(encoding="utf-8", errors="replace")
    for nomi, valore in ((("nome", "name"), "Mario"), (("cognome", "surname"), "Rossi"),
                         (("matricola", "student_id"), "1234567")):
        for n in nomi:
            codice = re.sub(rf"(?m)^{n}\s*=.*$", f'{n} = "{valore}"', codice)
    (dove / "program.py").write_text(codice, encoding="utf-8")
    python = PY313
    testlib = dove / "testlib.py"
    if runner.MAC and testlib.is_file() and "'rU'" in testlib.read_text(encoding="utf-8", errors="replace"):
        legge = subprocess.run([PY39, "-c", "import sys;compile(open(sys.argv[1],'rb').read(),'p','exec')",
                                str(dove / "program.py")], capture_output=True)
        python = PY39 if legge.returncode == 0 else PY313
    fatto = subprocess.run([python, "-B", "grade.py"], cwd=dove, capture_output=True, timeout=180,
                           stdin=subprocess.DEVNULL, env={**AMBIENTE, "HOME": str(dove)})
    csv = dove / "grade.csv"
    if csv.is_file():
        righe = [r.split(",") for r in csv.read_text().splitlines() if r]
        return sum(float(r[1]) for r in righe if r[1]), python
    trovato = re.findall(rb"TOTAL SCORE: ([\d.]+)", fatto.stdout)
    return float(trovato[-1]) if trovato else 0.0, python


def test_stesso_voto_di_grade(cat, tmp_path):
    casi = [(pid, f.name) for pid, p in cat.items() if p["stato"] == "verificata"
            for f in catalogo.soluzioni(percorsi.sorgente(pid))]

    def uno(i_caso):
        i, (pid, nome) = i_caso
        manuale, python = a_mano(pid, nome, tmp_path / str(i))
        codice = catalogo.con_dati_fittizi((percorsi.sorgente(pid) / nome).read_text(encoding="utf-8", errors="replace"))
        app = runner.valuta(cat[pid], codice)
        return (pid, nome, manuale, app["totale"], app["tipo"]) if abs(manuale - app["totale"]) > 1e-6 else None, python

    inizio = time.monotonic()
    with ThreadPoolExecutor(catalogo.PARALLELI) as pool:
        esiti = list(pool.map(uno, enumerate(casi)))
    diversi = [d for d, _ in esiti if d]
    con_39 = sum(p == PY39 for _, p in esiti)
    print(f"\nfedeltà: {len(casi)} coppie prova/soluzione, {con_39} a mano con 3.9, {time.monotonic() - inizio:.1f} s")
    assert not diversi, diversi
    assert con_39 > 0 or not runner.MAC
