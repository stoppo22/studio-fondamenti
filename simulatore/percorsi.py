import os
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
DA_GIT = (RADICE / "pyproject.toml").is_file()  # il progetto da git; altrimenti è installato con uv
DATI = Path(os.environ.get("SIMULATORE_DATI") or (RADICE / "dati" if DA_GIT else Path.home() / "SimulatoreFondamenti")).resolve()
MATERIALE = RADICE / "materiale" if DA_GIT else DATI / "materiale"
ESAMI = MATERIALE / "PythonExercises" / "Esami"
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
