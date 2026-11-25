"""Tests hors réseau et hors machine de cluster_roles.py : plans d'installation, jeu des étapes, réplication, promotion."""
import json
import re
import unittest
from pathlib import Path

from gscode_v34 import cluster_roles as cro

RESEAU = "192.168.10.0/24"
BASE = {"pg_db_name": "agentgy", "pg_db_user": "gy_app", "pg_db_password": "p'w d"}
SEC = {"pg_repl": "REPL-secret"}
NOEUDS = [{"nom": "bdd1", "ip": "192.168.10.21", "role": "db-ecriture"}, {"nom": "bdd2", "ip": "192.168.10.22", "role": "db-lecture"},
          {"nom": "r1", "ip": "192.168.10.30", "role": "redis"}, {"nom": "w1", "ip": "192.168.10.11", "role": "web"}, {"nom": "n1", "ip": "192.168.10.40", "role": "nfs"}]


def plan(i, base=BASE, noeuds=NOEUDS):
    return cro.plan_role(noeuds[i], noeuds, RESEAU, SEC, base)


def tout(etapes):
    return " ".join(" ".join(e["cmd"]) + " " + (e["entree"] or "") for e in etapes)


class Plans(unittest.TestCase):
    def test_roles_simples(self):
        for i, paquet in ((2, "redis"), (3, "nginx"), (4, "nfs-utils")):
            etapes, err = plan(i)
            self.assertEqual(err, [])
            self.assertIn(paquet, etapes[0]["cmd"])
            self.assertIn(RESEAU, tout(etapes))      # le pare-feu n'ouvre qu'au réseau du cluster
        self.assertIn("bind 127.0.0.1 192.168.10.30", tout(plan(2)[0]))

    def test_ecrivain(self):
        etapes, err = plan(0)
        self.assertEqual(err, [])
        t = tout(etapes)
        self.assertIn("host all gy_app 192.168.10.0/24 scram-sha-256", t)
        self.assertIn("host replication gy_repl", t)
        self.assertIn("p''w d", t)                    # apostrophe doublée dans le SQL
        self.assertIn("REPL-secret", [e["entree"] for e in etapes if "gy_repl" in (e["entree"] or "")][0])
        self.assertEqual(sum("postgresql" in " ".join(e["cmd"]) and "restart" in " ".join(e["cmd"]) for e in etapes), 1)

    def test_mots_de_passe_jamais_en_ligne_de_commande(self):
        for i in (0, 1):
            for e in plan(i)[0]:
                self.assertNotIn("REPL-secret", " ".join(e["cmd"]))
                self.assertNotIn("p''w", " ".join(e["cmd"]))

    def test_replica(self):
        etapes, err = plan(1)
        self.assertEqual(err, [])
        copie = next(e for e in etapes if "pg_basebackup" in " ".join(e["cmd"]))
        self.assertIn("-h 192.168.10.21", copie["cmd"][2])
        self.assertEqual(copie["entree"], "REPL-secret\n")
        self.assertIn("standby.signal", copie["cmd"][2])
        self.assertIn("data directory not empty", copie["cmd"][2])        # jamais d'écrasement d'un dossier de données

    def test_erreurs(self):
        cle = lambda r: [c.split(":")[-1] for c, _ in r[1]]
        self.assertEqual(cle(plan(0, {})), ["pas_de_base"])
        self.assertEqual(cle(plan(0, {**BASE, "pg_db_user": "Bad;user"})), ["nom_base"])
        self.assertEqual(cle(plan(0, {**BASE, "pg_db_password": "a$gy$b"})), ["mdp_base"])
        self.assertEqual(cle(cro.plan_role(NOEUDS[1], NOEUDS[1:], RESEAU, SEC, BASE)), ["pas_de_primaire"])
        self.assertEqual(cle(cro.plan_role({"role": "autre", "ip": "1.1.1.1"}, [], RESEAU, SEC, BASE)), ["pas_de_role"])
        self.assertEqual(cle(cro.plan_role(NOEUDS[3], NOEUDS, "pas un reseau", SEC, BASE)), ["reseau"])

    def test_secrets_conserves(self):
        s = cro.secrets({})
        self.assertGreaterEqual(len(s["pg_repl"]), 24)
        self.assertEqual(cro.secrets(s), s)


class Jeu(unittest.TestCase):
    def test_arret_a_la_premiere_erreur_et_sudo(self):
        vus = []
        def ex(cmd, entree):
            vus.append(cmd)
            return (1, "x") if len(vus) == 2 else (0, "")
        etapes = plan(3)[0]
        self.assertFalse(cro.appliquer(etapes, ex, lambda *a: None, sudo=True))
        self.assertEqual(len(vus), 2)
        self.assertEqual(vus[0][:3], ["sudo", "-n", "dnf"])
        self.assertTrue(cro.appliquer(etapes, lambda c, e: (0, ""), lambda *a: None))

    def test_replication(self):
        rep = {"bdd1": (0, "1\n"), "bdd2": (0, "t\n")}
        res = cro.sonde_replication(NOEUDS, lambda n, cmd: rep[n["nom"]])
        self.assertEqual([(r["nom"], r["ok"]) for r in res], [("bdd1", True), ("bdd2", True)])
        rep = {"bdd1": (0, "0\n"), "bdd2": (0, "f\n")}
        self.assertEqual([r["ok"] for r in cro.sonde_replication(NOEUDS, lambda n, cmd: rep[n["nom"]])], [False, False])

    def test_promotion(self):
        n = cro.apres_promotion(NOEUDS, "bdd2")
        self.assertEqual({x["nom"]: x["role"] for x in n}, {"bdd1": "autre", "bdd2": "db-ecriture", "r1": "redis", "w1": "web", "n1": "nfs"})
        self.assertIn("pg_promote", cro.etape_promotion()["cmd"][-1])

    def test_cles_i18n(self):
        racine = Path(__file__).resolve().parents[1]
        src = (racine / "cluster_roles.py").read_text(encoding="utf-8")
        cat = {l: json.loads((racine / f"i18n_defaults/{l}.json").read_text(encoding="utf-8")) for l in ("fr", "en")}
        for k in set(re.findall(r'_P \+ "([a-z_]+)"', src)):
            for l in cat:
                self.assertTrue(cat[l].get("cluster_roles.py:" + k), f"{k} manque en {l}")
            self.assertEqual(sorted(re.findall(r"\{\d+\}", cat["fr"]["cluster_roles.py:" + k])), sorted(re.findall(r"\{\d+\}", cat["en"]["cluster_roles.py:" + k])), k)


if __name__ == "__main__":
    unittest.main()
