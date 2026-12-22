"""Mise à jour allégée : seuls les fichiers au hash différent sont envoyés (zip) ou téléchargés (git).

    python3 -m unittest tests.test_serveur_fichiers_hash        (depuis le dossier PARENT du paquet)"""
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import zipfile
import zlib
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
sf = importlib.import_module(PKG.name + ".serveur_fichiers")


def zip_de(fichiers):
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for nom, contenu in fichiers.items():
            z.writestr(nom, contenu)
    return tampon.getvalue()


class Hash(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.h = Path(tmp.name).resolve()
        self.p = self.h / "projet"
        (self.p / "app").mkdir(parents=True)
        (self.p / "app" / "a.py").write_bytes(b"a = 1\n")
        (self.p / "b.txt").write_bytes(b"ancien")

    def test_comparer_puis_appliquer(self):
        recu = []
        depot = sf.ServeurDepot(self.h, 0, appliquer=lambda r, d: recu.append(d) or {})
        depot.cibles = lambda: {"projet": self.p}
        depot.demarrer()
        self.addCleanup(depot.arreter)

        def poster(chemin, data):
            req = urllib.request.Request(f"http://127.0.0.1:{depot.port}{chemin}", data=data, headers={"X-Code": depot.code})
            return json.load(urllib.request.urlopen(req))

        neuf = {"x/app/a.py": b"a = 1\n", "x/b.txt": b"nouveau"}
        r = poster("/comparer?projet=projet", json.dumps([[n, zlib.crc32(c), len(c)] for n, c in neuf.items()]).encode())
        self.assertEqual(r["identiques"], ["x/app/a.py"])
        poster(f"/maj?projet=projet&jeton={r['jeton']}", zip_de({"x/b.txt": b"nouveau"}))
        with zipfile.ZipFile(io.BytesIO(recu[0])) as z:
            self.assertEqual({n: z.read(n) for n in z.namelist()}, neuf)

    def test_zip_vide_complete(self):
        ident = sf.fichiers_identiques(self.p, [("b.txt", zlib.crc32(b"ancien"), 6)])
        with zipfile.ZipFile(io.BytesIO(sf.completer_zip(zip_de({}), ident))) as z:
            self.assertEqual(z.read("b.txt"), b"ancien")

    @unittest.skipUnless(shutil.which("git"), "git absent")
    def test_git_copie_gardee(self):
        depot, copie = self.h / "depot", self.h / "copie"

        def git(*a):
            subprocess.run(["git", "-C", str(depot), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)

        depot.mkdir()
        git("init", "-q")
        for contenu in ("un", "deux"):
            (depot / "f.txt").write_text(contenu)
            git("add", "-A")
            git("commit", "-qm", contenu)
            sf.synchroniser_git(depot.as_uri(), "", copie)
            self.assertEqual((copie / "f.txt").read_text(), contenu)
            (copie / "temoin").touch() if contenu == "un" else self.assertFalse((copie / "temoin").exists())


if __name__ == "__main__":
    unittest.main()
