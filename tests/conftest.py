import atexit
import os
import shutil
import tempfile

# I test non toccano dati/ dello studente.
_DATI = tempfile.mkdtemp(prefix="simulatore-test-")
os.environ["SIMULATORE_DATI"] = _DATI
atexit.register(shutil.rmtree, _DATI, ignore_errors=True)

import time  # noqa: E402

import pytest  # noqa: E402

from simulatore import catalogo, percorsi  # noqa: E402

PROVA = "2025-2026__2026-02-16-ALMZ"


@pytest.fixture(scope="session")
def cat():
    inizio = time.monotonic()
    c = catalogo.importa()
    durata = time.monotonic() - inizio
    assert durata < 60, f"import in {durata:.0f} s"
    print(f"\nimport: {durata:.1f} s")
    return c


@pytest.fixture(scope="session")
def soluzione(cat):
    """Codice di una soluzione che prende il voto pieno, con dati fittizi. Mai stamparlo."""
    def di(prova_id=PROVA, nome=None):
        cartella = percorsi.sorgente(prova_id)
        files = [cartella / nome] if nome else catalogo.soluzioni(cartella)
        from simulatore import runner
        for f in files:
            codice = catalogo.con_dati_fittizi(f.read_text(encoding="utf-8", errors="replace"))
            if nome or runner.valuta(cat[prova_id], codice)["totale"] >= cat[prova_id]["massimo"] - 1e-6:
                return codice
        raise AssertionError("nessuna soluzione piena")
    return di
