"""Tests de rpm_support.py (lecture d'en-tête, extraction, spec reconstruit, ouverture en projet). python -m unittest tests.test_rpm_support
Aucun GTK, ni rpm ni cpio : de vrais paquets RPM minimaux sont fabriqués ici octet par octet (même format que rpmbuild)."""
import bz2, gzip, importlib, lzma, struct, sys, tempfile, unittest
from pathlib import Path

_RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_RACINE.parent))
rs = importlib.import_module(_RACINE.name + ".rpm_support")


def _bloc(tags):
    """tags : {tag: (type, valeur)} -> en-tête RPM (index + données)."""
    index, data = b"", b""
    for tag, (typ, val) in sorted(tags.items()):
        if typ in (6, 9):
            cnt, brut = 1, val.encode() + b"\0"
        elif typ == 8:
            cnt, brut = len(val), b"".join(v.encode() + b"\0" for v in val)
        else:
            cnt, brut = len(val), b"".join(struct.pack(">" + {3: "H", 4: "I"}[typ], v) for v in val)
            data += b"\0" * (-len(data) % {3: 2, 4: 4}[typ])
        index += struct.pack(">IIII", tag, typ, len(data), cnt); data += brut
    return b"\x8e\xad\xe8\x01" + b"\0" * 4 + struct.pack(">II", len(tags), len(data)) + index + data


def _cpio(membres):
    """membres : [(nom, mode, données, ino, nlink)] -> cpio newc."""
    out = b""
    for nom, mode, d, ino, nlink in membres + [("TRAILER!!!", 0, b"", 0, 1)]:
        n = nom.encode() + b"\0"
        out += b"070701" + b"".join(b"%08X" % v for v in (ino, mode, 0, 0, nlink, 0, len(d), 0, 0, 0, 0, len(n), 0))
        out += n + b"\0" * (-(110 + len(n)) % 4) + d + b"\0" * (-len(d) % 4)
    return out


def _rpm(chemin, tags, membres, algo="gzip", source=False):
    comp = {"gzip": gzip.compress, "xz": lzma.compress, "bzip2": bz2.compress}[algo]
    lead = b"\xed\xab\xee\xdb\x03\x00" + struct.pack(">HH", 1 if source else 0, 1) + b"x" * 66 + b"\0" * 20
    sig = _bloc({1000: (4, [0])}); sig += b"\0" * (-len(sig) % 8)
    tags = {**tags, 1125: (6, algo)}
    Path(chemin).write_bytes(lead + sig + _bloc(tags) + comp(_cpio(membres)))
    return Path(chemin)


_F, _D, _L = 0o100644, 0o040755, 0o120777
_BIN = {1000: (6, "outil"), 1001: (6, "1.2"), 1002: (6, "3.fc44"), 1004: (6, "Un outil"), 1005: (6, "Description 100%"), 1014: (6, "MIT"),
        1022: (6, "x86_64"), 1049: (8, ["bash", "libc.so.6()(64bit)", "rpmlib(PayloadIsZstd)", "outil-data"]), 1048: (4, [0, 0, 0, 0x0C]),
        1050: (8, ["", "", "", "1.2"]), 1117: (8, ["outil", ".cache", "lien", "dur", "bin", "share"]), 1118: (8, ["/usr/bin/", "/usr/share/outil/", "/usr/"]),
        1116: (4, [0, 1, 0, 0, 2, 2]), 1030: (3, [0o100755, 0o100644, 0o120777, 0o100644, 0o040755, 0o040755]),
        1037: (4, [0, 0, 0, 1, 0, 0]), 1024: (6, "echo apres"), 1086: (6, "/bin/sh"), 1080: (4, [1700000000]), 1081: (8, ["Moi <m@x>"]), 1082: (8, ["- premier"])}
_MEMBRES = [("./usr", _D, b"", 1, 1), ("./usr/bin", _D, b"", 2, 1), ("./usr/bin/outil", 0o100755, b"#!/bin/sh\necho hop\n", 3, 1),
            ("./usr/share/outil/.cache", _F, b"cache", 4, 1), ("./usr/bin/lien", _L, b"outil", 5, 1),
            ("./usr/bin/dur", _F, b"", 6, 2), ("./usr/bin/dur2", _F, b"partage", 6, 2),
            ("../evade", _F, b"mal", 7, 1), ("./usr/bin/../../evade2", _F, b"mal", 8, 1)]


class Paquets(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory(); self.d = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_entete_binaire(self):
        i = rs.lire_entete(_rpm(self.d / "o.rpm", _BIN, _MEMBRES))
        self.assertEqual((i["nom"], i["version"], i["release"], i["arch"], i["est_source"]), ("outil", "1.2", "3.fc44", "x86_64", False))
        self.assertIn(("outil-data", ">=", "1.2"), i["requires"])
        self.assertEqual(i["fichiers"][0]["chemin"], "/usr/bin/outil")
        self.assertEqual(i["fichiers"][1]["chemin"], "/usr/share/outil/.cache")
        self.assertEqual(i["scripts"]["post"], ("echo apres", "/bin/sh"))

    def test_extraction_toutes_compressions(self):
        for algo in ("gzip", "xz", "bzip2"):
            dest = self.d / ("e_" + algo)
            nb = rs.extraire(_rpm(self.d / f"{algo}.rpm", _BIN, _MEMBRES, algo), dest)
            self.assertEqual((dest / "usr/bin/outil").read_text(), "#!/bin/sh\necho hop\n", algo)
            self.assertEqual((dest / "usr/share/outil/.cache").read_text(), "cache")      # fichier caché : nom intact
            self.assertTrue((dest / "usr/bin/lien").is_symlink())
            self.assertEqual((dest / "usr/bin/dur").read_text(), "partage")               # lien physique : données du dernier lien
            self.assertEqual(nb, 4)

    def test_aucune_evasion(self):
        dest = self.d / "sous" / "e"
        rs.extraire(_rpm(self.d / "o.rpm", _BIN, _MEMBRES), dest)
        self.assertFalse((self.d / "sous" / "evade").exists() or (self.d / "evade").exists() or (self.d / "sous" / "evade2").exists())

    def test_spec_reconstruit(self):
        s = rs.spec_reconstruit(rs.lire_entete(_rpm(self.d / "o.rpm", _BIN, _MEMBRES)))
        for attendu in ("Name:           outil", "Requires:       outil-data >= 1.2", "Description 100%%", "%post", '%config(noreplace) %attr(0644,root,root) "/usr/bin/dur"',
                        '%dir %attr(0755,root,root) "/usr/bin"', "* Tue Nov 14 2023 Moi <m@x>", "%{_sourcedir}/payload"):
            self.assertIn(attendu, s)
        self.assertNotIn("libc.so", s); self.assertNotIn("rpmlib(", s)

    def test_ouvrir_binaire_et_rouvrir(self):
        rpm = _rpm(self.d / "o.rpm", _BIN, _MEMBRES)
        p = rs.ouvrir(rpm, self.d / "projets")
        self.assertEqual(p.name, "outil-1.2-3.fc44.x86_64")
        self.assertTrue((p / "SOURCES/payload/usr/bin/outil").exists() and (p / "SPECS/outil.spec").exists())
        (p / "SPECS/outil.spec").write_text("modifié par l'utilisateur")
        self.assertEqual(rs.ouvrir(rpm, self.d / "projets"), p)                           # rouvert : le travail n'est pas écrasé
        self.assertEqual((p / "SPECS/outil.spec").read_text(), "modifié par l'utilisateur")
        self.assertEqual(rs.marqueur(p)["nom"], "outil")
        self.assertIn("source", rs.commandes(p)); self.assertNotIn("builddep", rs.commandes(p))

    def test_ouvrir_source_enfants_et_release(self):
        spec = b"Name: outil\nVersion: 1.2\nRelease: 3%{?dist}\n\n%changelog\n* Tue Nov 14 2023 Moi - 1.2-3\n- premier\n"
        src = _rpm(self.d / "outil.src.rpm", {**_BIN, 1049: (8, ["gcc"]), 1048: (4, [0])}, [("outil.spec", _F, spec, 1, 1), ("outil-1.2.tar.gz", _F, b"tar", 2, 1)], source=True)
        racine = self.d / "projets"; p = rs.ouvrir(src, racine)
        self.assertEqual(p.name, "outil-1.2-3.fc44.src")
        self.assertTrue((p / "SPECS/outil.spec").exists() and (p / "SOURCES/outil-1.2.tar.gz").exists() and not (p / "SOURCES/outil.spec").exists())
        self.assertEqual(rs.commandes(p)["builddep"], (["dnf", "builddep", "-y", str(p / "SPECS/outil.spec")], True))
        enf = rs.ouvrir(_rpm(self.d / "autre.rpm", {**_BIN, 1000: (6, "autre")}, _MEMBRES), racine, parent=p)
        self.assertEqual(rs.enfants(p, racine), [enf])
        self.assertEqual(rs.nouvelle_release(p / "SPECS/outil.spec", "correctif", "Moi"), "4")
        t = (p / "SPECS/outil.spec").read_text()
        self.assertIn("Release: 4%{?dist}", t); self.assertIn("- correctif", t); self.assertLess(t.index("- correctif"), t.index("- premier"))

    def test_refus_non_rpm_et_nettoyage(self):
        (self.d / "x.rpm").write_bytes(b"pas un rpm" * 20)
        with self.assertRaises(ValueError): rs.lire_entete(self.d / "x.rpm")
        tronque = self.d / "t.rpm"; tronque.write_bytes(_rpm(self.d / "o.rpm", _BIN, _MEMBRES).read_bytes()[:-30])
        with self.assertRaises(Exception): rs.ouvrir(tronque, self.d / "projets")
        self.assertEqual(list((self.d / "projets").glob("*")), [])                        # dossier à moitié rempli supprimé

    def test_trouver_rpm(self):
        for n in ("outil-1.0-1.x86_64.rpm", "outil-data-1.0-1.noarch.rpm", "outil-1.0-1.src.rpm"): (self.d / n).write_bytes(b"")
        self.assertEqual(rs.trouver_rpm("outil", self.d).name, "outil-1.0-1.x86_64.rpm")
        self.assertIsNone(rs.trouver_rpm("absent", self.d))


if __name__ == "__main__":
    unittest.main()
