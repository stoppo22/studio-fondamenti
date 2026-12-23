import io

import pytest

from simulatore import percorsi, versione


@pytest.mark.parametrize("pubblicata, attesa", [("0.10.0", True), ("0.2.0", False), ("0.1.9", False), (None, False), ("boh", False)])
def test_versione_nuova(monkeypatch, pubblicata, attesa):
    def scarica(url, timeout):
        if pubblicata is None:
            raise OSError("senza rete")
        return io.BytesIO(f'[project]\nname = "simulatore"\nversion = "{pubblicata}"\n'.encode())

    monkeypatch.setattr(percorsi, "DA_GIT", False)
    monkeypatch.setattr(versione, "version", lambda _: "0.2.0")
    monkeypatch.setattr(versione.urllib.request, "urlopen", scarica)
    versione.ce_n_e_una_nuova.cache_clear()
    assert versione.ce_n_e_una_nuova() is attesa
    versione.ce_n_e_una_nuova.cache_clear()


def test_dal_progetto_non_si_controlla(monkeypatch):
    monkeypatch.setattr(versione.urllib.request, "urlopen", lambda *a, **k: pytest.fail("ha chiamato la rete"))
    versione.ce_n_e_una_nuova.cache_clear()
    assert versione.ce_n_e_una_nuova() is False
