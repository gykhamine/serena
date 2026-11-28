"""Tests hors réseau de cluster_ssh.py : seules les lignes de commande sont vérifiées, jamais de connexion."""
import unittest

from gscode_v34 import cluster_ssh as ss


class Commandes(unittest.TestCase):
    def test_commande_sans_question(self):
        c = ss.commande("/k", "192.168.10.21", "root", ["pg_isready", "-h", "x y"], 2222)
        self.assertEqual(c[:3], ["ssh", "-i", "/k/id_ed25519"])
        self.assertIn("BatchMode=yes", c)
        self.assertIn("UserKnownHostsFile=/k/known_hosts", c)
        self.assertEqual(c[-2:], ["root@192.168.10.21", "pg_isready -h 'x y'"])
        self.assertEqual(c[c.index("-p") + 1], "2222")

    def test_cible_refusee(self):
        for ip, user, port in (("-oProxyCommand=x", "root", 22), ("192.168.10.1", "-x", 22), ("192.168.10.1", "a b", 22), ("192.168.10.1", "root", 0)):
            with self.assertRaises(ValueError):
                ss.commande("/k", ip, user, ["ls"], port)

    def test_distribution(self):
        c = ss.distribuer("/k", "192.168.10.21", "admin")
        self.assertEqual((c[0], c[2], c[-1]), ("ssh-copy-id", "/k/id_ed25519.pub", "admin@192.168.10.21"))

    def test_executer_sans_ssh(self):
        import unittest.mock as m
        with m.patch("subprocess.run", side_effect=FileNotFoundError("ssh")):
            self.assertEqual(ss.executer("/k", "192.168.10.21", "root", ["ls"]), (255, "ssh"))


    def test_entree_et_mot_de_passe(self):
        import unittest.mock as m
        with m.patch("subprocess.run") as run:
            run.return_value.returncode, run.return_value.stdout, run.return_value.stderr = 0, "ok", ""
            ss.executer("/k", "192.168.10.21", "root", ["cat"], entree="secret\n")
            self.assertEqual(run.call_args.kwargs["input"], "secret\n")
            ss.distribuer_mdp("/k", "192.168.10.21", "root", "mon mdp")
            env = run.call_args.kwargs["env"]
            self.assertEqual((env["SSH_ASKPASS_REQUIRE"], env["GSC_SSH_PW"]), ("force", "mon mdp"))
            self.assertNotIn("mon mdp", " ".join(run.call_args.args[0]))      # jamais dans la ligne de commande


if __name__ == "__main__":
    unittest.main()
