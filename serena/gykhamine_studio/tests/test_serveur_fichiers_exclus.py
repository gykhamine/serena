"""Un projet retiré n'est pas réexporté d'office ; il revient dès qu'il n'est plus exclu."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from serveur_fichiers import ServeurDepot


def test_projet_exclu(tmp_path):
    (tmp_path / "projets" / "demo").mkdir(parents=True)
    (tmp_path / "projets" / "demo" / "a.txt").write_text("x")
    exclus = [str((tmp_path / "projets" / "demo").resolve())]
    s = ServeurDepot(tmp_path, port=0, projets=tmp_path / "projets", partages={"projets": tmp_path / "zips"},
                     tous_projets=True, exclus=lambda: exclus)
    (tmp_path / "zips").mkdir()
    s.exposer_projets(attente=5)
    assert list(s.cibles()) == []
    exclus.clear()
    s.exposer_projets(attente=5)
    assert list(s.cibles()) == ["demo"]
    s.fermer()
