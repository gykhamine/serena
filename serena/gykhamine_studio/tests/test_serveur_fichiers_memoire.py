"""L'état de la page est gardé par le serveur et survit à son redémarrage."""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from serveur_fichiers import ServeurDepot


def poster(s, corps=b"", code=None):
    r = urllib.request.Request(f"http://127.0.0.1:{s.port}/memoire", data=corps, method="POST",
                               headers={"X-Code": code or s.code})
    with urllib.request.urlopen(r, timeout=5) as rep:
        return rep.read()


@pytest.mark.parametrize("avec_fichier", [True, False])
def test_memoire(tmp_path, avec_fichier):
    fichier = tmp_path / "memoire.json" if avec_fichier else None
    s = ServeurDepot(tmp_path, port=0, memoire=fichier)
    s.demarrer()
    try:
        assert json.loads(poster(s)) == {}
        poster(s, json.dumps({"onglet": "Git"}).encode())
        assert json.loads(poster(s)) == {"onglet": "Git"}
        with pytest.raises(urllib.error.HTTPError):
            poster(s, code="faux")
    finally:
        s.arreter()
    if avec_fichier:
        autre = ServeurDepot(tmp_path, port=0, memoire=fichier)
        assert autre.lire_memoire("serveur") == {"onglet": "Git"}
        autre.fermer()
