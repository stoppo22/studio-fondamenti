import os
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
MATERIALE = RADICE / "materiale"
ESAMI = MATERIALE / "PythonExercises" / "Esami"
DATI = Path(os.environ.get("SIMULATORE_DATI") or RADICE / "dati").resolve()
COMPAT = RADICE / "simulatore" / "compat"


def sorgente(prova_id: str) -> Path:
    return ESAMI / prova_id.replace("__", "/")
