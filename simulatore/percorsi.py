import os
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
MATERIALE = RADICE / "materiale"
ESAMI = MATERIALE / "PythonExercises" / "Esami"
DATI = Path(os.environ.get("SIMULATORE_DATI") or RADICE / "dati").resolve()
COMPAT = RADICE / "simulatore" / "compat"
ETICHETTE = RADICE / "simulatore" / "etichette.json"
VARIANTI = RADICE / "simulatore" / "varianti"
GENERATA = "generata__"


def progetto() -> list[Path]:
    """La cartella del progetto e, se è una copia di lavoro di git, anche quella principale con la storia."""
    git = RADICE / ".git"
    if not git.is_file():
        return [RADICE]
    dove = Path(git.read_text(encoding="utf-8").removeprefix("gitdir:").strip())  # <principale>/.git/worktrees/<nome>
    return [RADICE, dove.parents[2]]


def sorgente(prova_id: str) -> Path:
    if prova_id.startswith(GENERATA):
        return VARIANTI / prova_id.removeprefix(GENERATA)
    return ESAMI / prova_id.replace("__", "/")
