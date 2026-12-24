"""Le bon code ne suffit plus quand la double authentification est active."""
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from double_facteur import DoubleFacteur, modele_ussd
from serveur_fichiers import ServeurDepot


def test_double_facteur(tmp_path):
    envois = []
    facteur = DoubleFacteur(lambda: {"actif": True}, lambda cfg, texte, code: envois.append(code))
    s = ServeurDepot(tmp_path, port=0, facteur=facteur, session_unique=True)
    s.demarrer()

    def poster(route, corps=b"", cookie=""):
        r = urllib.request.Request(f"http://127.0.0.1:{s.port}{route}", data=corps, method="POST",
                                   headers={"X-Code": s.code, "Cookie": cookie})
        try:
            with urllib.request.urlopen(r, timeout=5) as rep:
                return rep.status, rep.headers.get("Set-Cookie", "")
        except urllib.error.HTTPError as exc:
            return exc.code, ""
    try:
        assert poster("/liste")[0] == 428 and poster("/memoire")[0] == 428 and len(envois) == 1
        assert not s.sessions
        assert poster("/otp", b"abc")[0] == 401
        statut, cookie = poster("/otp", envois[0].encode())
        assert statut == 200
        assert poster("/liste", cookie=cookie.split(";")[0])[0] == 200
        assert not facteur.verifier(envois[0])      # usage unique
    finally:
        s.arreter()
    assert modele_ussd("MTN=*1*{numero}*{code}#", "MTN Congo") and not modele_ussd("MTN=*1*{code}#", "Airtel")
