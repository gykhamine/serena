"""Tests de automation.py : Wi-Fi lu dans le .env (jamais dans le script), mode absence. python -m unittest tests.test_automation_absence
Aucun vrai réseau, aucun GTK : le module Wi-Fi est remplacé par un faux."""
import importlib.util, os, subprocess, sys, tempfile, threading, time, types, unittest
from pathlib import Path
from unittest import mock

os.environ["XDG_RUNTIME_DIR"] = tempfile.mkdtemp()   # les fichiers de battement/chaîne des tests ne touchent jamais ceux d'un vrai service
_RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_RACINE.parent))
import importlib
auto = importlib.import_module(_RACINE.name + ".automation")


def _faux_wifi(actif="", ok=True, msg=""):
    m = types.ModuleType("wifi")
    m.appels = []
    m.get_active_ssid = lambda: actif
    m.connect_to_network = lambda s, p="", h=False: (m.appels.append((s, p, h)), (ok, msg))[1]
    sys.modules[auto.PKG + ".widgets.wifi_connect_dialog"] = m
    return m


def _env(**kw):
    return mock.patch.object(auto, "read_env_overrides", lambda: dict(kw))


class WifiTests(unittest.TestCase):
    def test_ssid_absent_leve(self):
        _faux_wifi()
        with _env(), self.assertRaises(RuntimeError):
            auto.connecter_wifi()

    def test_deja_connecte_ne_fait_rien(self):
        w = _faux_wifi(actif="Box")
        with _env(auto_wifi_ssid="Box", auto_wifi_password="x"):
            self.assertEqual(auto.connecter_wifi(), "Box")
        self.assertEqual(w.appels, [])

    def test_identifiants_viennent_du_env_a_chaque_passage(self):
        w = _faux_wifi()
        with _env(auto_wifi_ssid="Box", auto_wifi_password="12345678", auto_wifi_hidden=True):
            auto.connecter_wifi()
        with _env(auto_wifi_ssid="Autre", auto_wifi_password="zzz"):
            auto.connecter_wifi()
        self.assertEqual(w.appels, [("Box", "12345678", True), ("Autre", "zzz", False)])

    def test_echec_leve_sans_mot_de_passe(self):
        _faux_wifi(ok=False, msg="Secrets were required : s3cret")
        with _env(auto_wifi_ssid="Box", auto_wifi_password="s3cret"), self.assertRaises(RuntimeError) as c:
            auto.connecter_wifi()
        self.assertNotIn("s3cret", str(c.exception))

    def test_env_protege(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / ".env"
            f.write_text("x", encoding="utf-8"); os.chmod(f, 0o644)
            with mock.patch.object(auto, "ENV_PATH", f), mock.patch.object(auto, "env_write_path", lambda: f):
                auto._proteger_env()
            self.assertEqual(f.stat().st_mode & 0o777, 0o600)


class RobustesseTests(unittest.TestCase):
    def test_wifi_de_secours(self):
        w = _faux_wifi()
        w.connect_to_network = lambda s, p="", h=False: (w.appels.append((s, p, h)), (s == "Secours", "refus " + p))[1]
        with _env(auto_wifi_ssid="Box", auto_wifi_password="a", auto_wifi_secours_ssid="Secours", auto_wifi_secours_password="b"):
            self.assertEqual(auto.connecter_wifi(), "Secours")
        self.assertEqual([x[0] for x in w.appels], ["Box", "Secours"])

    def test_wifi_tous_en_echec(self):
        _faux_wifi(ok=False, msg="refus")
        with _env(auto_wifi_ssid="Box", auto_wifi_password="a", auto_wifi_secours_ssid="S2", auto_wifi_secours_password="b"), \
                self.assertRaises(RuntimeError) as c:
            auto.connecter_wifi()
        self.assertIn("Box", str(c.exception)); self.assertIn("S2", str(c.exception))

    def test_secours_seul_suffit_a_la_chaine(self):
        with _env(auto_wifi_secours_ssid="S2"):
            self.assertEqual([x["name"] for x in auto.plan_absence()[0]][0], "connecter_wifi")

    def test_ancienne_etape_arguments_ignores(self):
        w = _faux_wifi()
        with _env(auto_wifi_ssid="Box"), mock.patch.object(auto, "_log") as lg:
            self.assertEqual(auto.call_function("automation", "connecter_wifi", {"ssid": "vieux", "mot_de_passe": "x"}), "Box")
        self.assertEqual(w.appels[0][0], "Box")
        lg.assert_called_once()

    def test_delai_max_suit_l_attente(self):
        st = {"mod": "automation", "cls": None, "name": "demarrer_tor", "args": {"attente": "300"}}
        self.assertIn(", 330)", auto.generate([st]))
        st["args"] = {}
        self.assertIn(", 120)", auto.generate([st]))
        st.update(args={"attente": "10"}, timeout=0)
        self.assertIn(", 0)", auto.generate([st]))

    def test_tor_absence_sans_sudo_echoue_vite(self):
        rc = lambda code, out="": types.SimpleNamespace(returncode=code, stdout=out, stderr="")
        def run(cmd, *a, **k):
            return rc(0, "inactive") if cmd[0] == "systemctl" else rc(1)
        with _env(auto_absence=True), mock.patch.object(auto.subprocess, "run", run), self.assertRaises(RuntimeError):
            auto.demarrer_tor(5)

    def test_battement(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": d}):
            self.assertTrue(auto._battre())
            self.assertLess(abs(int(auto.battement_path().read_text()) - int(__import__("time").time())), 5)


class LimitesRestantesTests(unittest.TestCase):
    def setUp(self):
        auto._RETOUR[:] = [0.0, 900]
        auto._ETAT[:] = [0.0, 0]

    def _wifi(self, actif, visibles, principal_ok=True):
        w = _faux_wifi(actif=actif)
        w.scan_networks = lambda: [{"ssid": v} for v in visibles]
        w.connect_to_network = lambda s, p="", h=False: (w.appels.append((s, p, h)), (s != "Box" or principal_ok, ""))[1]
        return w

    _ENV = dict(auto_wifi_ssid="Box", auto_wifi_password="a", auto_wifi_secours_ssid="S2", auto_wifi_secours_password="b")

    def test_retour_au_principal_quand_il_reapparait(self):
        w = self._wifi("S2", ["Box", "S2"])
        with _env(**self._ENV):
            self.assertEqual(auto.connecter_wifi(), "Box")
        self.assertEqual([x[0] for x in w.appels], ["Box"])

    def test_pas_de_coupure_si_principal_invisible(self):
        w = self._wifi("S2", ["S2"])
        with _env(**self._ENV):
            self.assertEqual(auto.connecter_wifi(), "S2")
        self.assertEqual(w.appels, [])

    def test_principal_refuse_secours_retabli(self):
        w = self._wifi("S2", ["Box"], principal_ok=False)
        with _env(**self._ENV):
            self.assertEqual(auto.connecter_wifi(), "S2")
        self.assertEqual([x[0] for x in w.appels], ["Box", "S2"])

    def test_retour_au_plus_une_fois_par_quart_d_heure(self):
        w = self._wifi("S2", ["Box"], principal_ok=False)
        with _env(**self._ENV):
            auto.connecter_wifi(); n = len(w.appels); auto.connecter_wifi()
        self.assertEqual(len(w.appels), n)

    def test_intervalle_suit_le_env_pour_la_chaine_absence(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(auto, "automation_dir", lambda: Path(d)):
            with _env(auto_intervalle=5):
                auto.appliquer_mode_absence()
                self.assertEqual(auto.load()["interval"], 5)
            with _env(auto_intervalle=12):
                self.assertEqual(auto.load()["interval"], 12)
            steps = auto.load()["steps"]
            auto.save(True, steps, 7)                        # réglage manuel depuis l'éditeur : le .env n'y touche plus
            with _env(auto_intervalle=12):
                self.assertEqual(auto.load()["interval"], 7)


    def test_scan_vide_ne_bloque_pas_le_retour(self):
        w = self._wifi("S2", [])                         # scan peu fiable (vide) : tentative directe
        with _env(**self._ENV):
            self.assertEqual(auto.connecter_wifi(), "Box")
        self.assertEqual([x[0] for x in w.appels], ["Box"])

    def test_refus_espace_les_essais(self):
        self._wifi("S2", ["Box"], principal_ok=False)
        with _env(**self._ENV):
            auto.connecter_wifi()
            self.assertEqual(auto._RETOUR[1], 1800)
            for _ in range(4):
                auto._RETOUR[0] = 0.0; auto.connecter_wifi()
            self.assertEqual(auto._RETOUR[1], 3600)          # plafonné à 1 h

    def test_step_donne_signe_de_vie(self):
        auto.step(lambda m: None, [], "x", lambda: 1, (), 1, 5, 120)
        self.assertEqual(auto._ETAT[1], 185)
        with _env(auto_etape_max=0):
            auto.step(lambda m: None, [], "x", lambda: 1, (), 1, 5, 0)
        self.assertEqual(auto._ETAT[1], 0)                    # vraiment sans limite (plafond 0) : rien d'attendu
        auto.step(lambda m: None, [], "x", lambda: 1, (), 1, 5, 0)
        self.assertEqual(auto._ETAT[1], 21600 + 5 + 60)       # sinon le plafond de sécurité s'applique

    def test_etape_sans_delai_propre_plafonnee(self):
        logs = []
        with _env(auto_etape_max=1):
            t0 = time.time()
            r = auto.step(logs.append, [], "x", lambda: time.sleep(5), (), 1, 0, 0)
        self.assertIsNone(r)
        self.assertLess(time.time() - t0, 3)                  # la chaîne n'attend pas à vie
        self.assertEqual(len(logs), 1)

    def test_surveillance_chaine(self):
        vivant = types.SimpleNamespace(is_alive=lambda: True)
        mort = types.SimpleNamespace(is_alive=lambda: False)
        cas = [(vivant, [time.time(), 100], False), (vivant, [time.time() - 500, 100], True),
               (mort, [time.time(), 100], True), (mort, [time.time(), 0], False), (None, [time.time() - 999, 100], True)]
        for thread, etat, relance in cas:
            auto._ETAT[:] = etat
            with mock.patch.object(auto, "_thread", thread), mock.patch.object(auto, "_APP", object()), \
                    mock.patch.object(auto, "_log"), mock.patch.object(auto, "start", return_value=True) as st:
                auto._surveiller_chaine()
            self.assertEqual(st.called, relance, (etat, relance))

    def test_ancien_thread_sort(self):
        auto._GEN[0] = 5
        with mock.patch.object(auto, "_run_once") as r:
            auto._loop(object(), print, gen=4)                # remplacé : ne fait rien
        r.assert_not_called()

    def test_garde_chaine_bloquee(self):
        with tempfile.TemporaryDirectory() as d:
            bin_ = Path(d) / "bin"; bin_.mkdir()
            (bin_ / "systemctl").write_text("#!/bin/bash\ncase \"$*\" in *is-active*) echo active;; *ActiveEnterTimestamp*) date -d \"-3600 sec\" '+%a %Y-%m-%d %H:%M:%S UTC';; *restart*) echo R >> \"$LOG\";; esac\n")
            os.chmod(bin_ / "systemctl", 0o755)
            garde = _RACINE / "scripts" / "garde_gscode.sh"
            def lance(chaine, battement_age=5):
                (Path(d) / "log").write_text("")
                (Path(d) / "gscode.battement").write_text(str(int(time.time()) - battement_age))
                (Path(d) / "gscode.chaine").write_text(chaine)
                env = dict(os.environ, XDG_RUNTIME_DIR=d, LOG=str(Path(d) / "log"), PATH=f"{bin_}:{os.environ['PATH']}")
                subprocess.run([str(garde)], env=env, check=True)
                return (Path(d) / "log").read_text().strip()
            now = int(time.time())
            self.assertEqual(lance(f"{now - 10} 300"), "")                  # chaîne vivante
            self.assertEqual(lance(f"{now - 1000} 300"), "")                # en retard : le logiciel se relance d'abord seul
            self.assertEqual(lance(f"{now - 2000} 300"), "R")               # silence > 3 écarts + 10 min : dernier recours
            self.assertEqual(lance(f"{now - 99999} 0"), "")                 # rien d'attendu (limite 0)
            self.assertEqual(lance(f"{now - 7200} 300"), "")                # état d'un run précédent (avant ce démarrage)


class SansLimiteTests(unittest.TestCase):
    def setUp(self):
        auto._GEN[0] = 2
        auto._ETAT[:] = [0.0, 0]

    def test_thread_remplace_ne_lance_plus_d_etape(self):
        res = {}
        def corps():
            try:
                auto.step(lambda m: None, [], "x", lambda: res.setdefault("lance", True), (), 1, 0, 5)
            except auto._Remplace:
                res["stop"] = True
        th = threading.Thread(target=corps); th._gen = 1; th.start(); th.join(3)
        self.assertEqual(res, {"stop": True})

    def test_thread_courant_continue(self):
        res = {}
        th = threading.Thread(target=lambda: res.setdefault("r", auto.step(lambda m: None, [], "x", lambda: 7, (), 1, 0, 5)))
        th._gen = 2; th.start(); th.join(3)
        self.assertEqual(res, {"r": 7})

    def test_interruption_d_un_thread_bloque(self):
        fin = threading.Event()
        def corps():
            try:
                while True:
                    time.sleep(0.01)
            except auto._Remplace:
                fin.set()
        th = threading.Thread(target=corps, daemon=True); th.start()
        self.assertTrue(auto._interrompre(th))
        self.assertTrue(fin.wait(3))

    def test_surveillance_interrompt_l_ancien(self):
        ancien = types.SimpleNamespace(is_alive=lambda: True)
        auto._ETAT[:] = [time.time() - 999, 100]
        with mock.patch.object(auto, "_thread", ancien), mock.patch.object(auto, "_APP", object()), mock.patch.object(auto, "_log"), \
                mock.patch.object(auto, "start", return_value=True), mock.patch.object(auto, "_interrompre") as it:
            auto._surveiller_chaine()
        it.assert_called_once_with(ancien)

    def _env_fichier(self, d):
        f = Path(d) / ".env"
        f.write_text("# GSC_AUTO_WIFI_SSID=Box\nGSC_AUTO_WIFI_PASSWORD=secret\nGSC_AUTO_WIFI_SECOURS_PASSWORD=autre\n", encoding="utf-8")
        return f

    def _connexion(self, f, profil=True, cache=False, option=True):
        _faux_wifi()
        with mock.patch.object(auto, "ENV_PATH", f), mock.patch.object(auto, "env_write_path", lambda: f), \
                mock.patch.object(auto, "_profil_nm", lambda ssid: profil), mock.patch.object(auto, "_log"), \
                _env(auto_wifi_ssid="Box", auto_wifi_password="secret", auto_wifi_hidden=cache, auto_wifi_oublier_mdp=option):
            auto.connecter_wifi()
        return f.read_text(encoding="utf-8")

    def test_oubli_du_mot_de_passe(self):
        with tempfile.TemporaryDirectory() as d:
            t = self._connexion(self._env_fichier(d))
        self.assertIn("GSC_AUTO_WIFI_PASSWORD=\n", t)
        self.assertNotIn("secret", t)
        self.assertIn("GSC_AUTO_WIFI_SECOURS_PASSWORD=autre", t)     # le secours n'est pas touché
        self.assertIn("# GSC_AUTO_WIFI_SSID=Box", t)                 # commentaires intacts

    def test_mot_de_passe_garde_si_pas_demande_pas_de_profil_ou_cache(self):
        for kw in ({"option": False}, {"profil": False}, {"cache": True}):
            with tempfile.TemporaryDirectory() as d:
                self.assertIn("secret", self._connexion(self._env_fichier(d), **kw), kw)

    def test_profil_nm(self):
        sortie = types.SimpleNamespace(stdout="Wired\nMa\\:Box\nBox\n")
        with mock.patch.object(auto.subprocess, "run", lambda *a, **k: sortie):
            self.assertTrue(auto._profil_nm("Box")); self.assertTrue(auto._profil_nm("Ma:Box")); self.assertFalse(auto._profil_nm("Autre"))
        with mock.patch.object(auto.subprocess, "run", side_effect=OSError):
            self.assertFalse(auto._profil_nm("Box"))

    def test_session_auto_gdm(self):
        spec = importlib.util.spec_from_file_location("sa", _RACINE / "scripts" / "activer_session_auto.py")
        sa = importlib.util.module_from_spec(spec); spec.loader.exec_module(sa)
        base = "[daemon]\n#AutomaticLoginEnable=false\nWaylandEnable=true\nAutomaticLogin=autre\n\n[security]\nx=1\n"
        on = sa.appliquer(base, "gy")
        self.assertIn("[daemon]\nAutomaticLoginEnable=True\nAutomaticLogin=gy\n#AutomaticLoginEnable=false\nWaylandEnable=true\n\n[security]\nx=1\n", on)
        self.assertEqual(sa.appliquer(on, "gy"), on)                     # idempotent
        self.assertEqual(sa.appliquer(on, retirer=True), "[daemon]\n#AutomaticLoginEnable=false\nWaylandEnable=true\n\n[security]\nx=1\n")
        self.assertIn("[daemon]\nAutomaticLoginEnable=True", sa.appliquer("", "gy"))   # fichier vide : section créée
        self.assertEqual(sa.main(["--fichier", "/nonexistent/x", "--utilisateur", "root"]), 2)   # jamais root
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "custom.conf"; f.write_text(base)
            self.assertEqual(sa.main(["--fichier", str(f), "--utilisateur", "gy"]), 0)
            self.assertEqual(f.read_text(), on)
            self.assertEqual((Path(d) / "custom.conf.gscode.bak").read_text(), base)


class AbsenceTests(unittest.TestCase):
    def _noms(self, **kw):
        with _env(**kw):
            steps, minutes = auto.plan_absence()
        return [s["name"] for s in steps], minutes

    def test_chaine_selon_le_env(self):
        self.assertEqual(self._noms(), (["attendre_reseau"], 5))
        self.assertEqual(self._noms(auto_wifi_ssid="Box", auto_tor=True, auto_dev_server=True, auto_intervalle=10),
                         (["connecter_wifi", "attendre_reseau", "demarrer_tor", "redemarrer_dev_server"], 10))
        self.assertEqual(self._noms(auto_intervalle=0)[1], 1)
        self.assertEqual(self._noms(auto_intervalle="x")[1], 5)

    def test_aucun_identifiant_dans_le_script(self):
        with _env(auto_wifi_ssid="Box", auto_wifi_password="s3cret"):
            steps, _ = auto.plan_absence()
        script = auto.generate(steps)
        self.assertNotIn("s3cret", script)
        self.assertNotIn("Box", script)
        compile(script, "x", "exec")

    def test_ecriture_sans_ecraser(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(auto, "automation_dir", lambda: Path(d)), _env(auto_absence=True):
            self.assertTrue(auto.appliquer_mode_absence())
            self.assertEqual(auto.load()["interval"], 5)
            self.assertTrue(auto.load()["enabled"])
            self.assertFalse(auto.appliquer_mode_absence())          # déjà une chaîne : intacte
            self.assertTrue(auto.appliquer_mode_absence(forcer=True))

    def test_startup(self):
        for absence, lance in ((True, 1), (False, 0)):
            with tempfile.TemporaryDirectory() as d, mock.patch.object(auto, "automation_dir", lambda: Path(d)), \
                    _env(auto_absence=absence), mock.patch.object(auto, "start") as st:
                auto.startup(object())
                self.assertEqual(st.call_count, lance)

    def test_demarrage_dns_dhcp_cluster(self):
        panneau = mock.Mock()
        app = mock.Mock(control_panel=panneau)
        self.assertTrue(auto.demarrer_cluster_dns_dhcp(app))
        panneau.demarrer_dns_dhcp_cluster.assert_called_once_with()
        self.assertFalse(auto.demarrer_cluster_dns_dhcp(object()))          # pas de panneau : rien, sans erreur
        panneau.demarrer_dns_dhcp_cluster.side_effect = RuntimeError("x")
        with mock.patch.object(auto, "_log"):
            self.assertFalse(auto.demarrer_cluster_dns_dhcp(app))           # une erreur ne casse pas le démarrage
        with tempfile.TemporaryDirectory() as d, mock.patch.object(auto, "automation_dir", lambda: Path(d)), \
                _env(auto_absence=False), mock.patch.object(auto, "demarrer_cluster_dns_dhcp") as dd:
            auto.startup(app)
            dd.assert_called_once_with(app)


if __name__ == "__main__":
    unittest.main()
