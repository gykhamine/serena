"""Tests hors GTK et hors dnsmasq de la configuration DNS/DHCP du cluster (cluster_reseau.py)."""
import json
import re
import unittest
from pathlib import Path

from gscode_v34 import cluster_reseau as cr

IP = "192.168.10.1/24"


def cfg(**kw):
    return {**cr.DEFAUTS, "interface": "enp3s0", "dhcp_actif": True, "plage_debut": "192.168.10.100",
            "plage_fin": "192.168.10.200", **kw}


NOEUDS = [
    {"nom": "web1", "ip": "192.168.10.11", "mac": "AA-BB-CC-DD-EE-01", "role": "web"},
    {"nom": "web2", "ip": "192.168.10.12", "mac": "aabbccddee02", "role": "web"},
    {"nom": "bdd1", "ip": "192.168.10.21", "mac": "aa:bb:cc:dd:ee:21", "role": "db-ecriture"},
    {"nom": "bdd2", "ip": "192.168.10.22", "mac": "", "role": "db-lecture"},
]


def cles(err):
    return [c.split(":")[-1] for c, _ in err]


class Validation(unittest.TestCase):
    def test_configuration_correcte(self):
        self.assertEqual(cr.valider(cfg(), NOEUDS, IP), [])

    def test_mac_normalisee(self):
        self.assertEqual(cr.mac("AA-BB-CC-DD-EE-01"), "aa:bb:cc:dd:ee:01")
        self.assertEqual(cr.mac("aabbccddee0"), "")
        self.assertEqual(cr.mac(""), "")

    def test_interface_obligatoire_et_avec_adresse(self):
        self.assertIn("iface", cles(cr.valider(cfg(interface=""), [], IP)))
        self.assertIn("iface_sans_ip", cles(cr.valider(cfg(), [], None)))

    def test_domaine_et_amont(self):
        self.assertIn("domaine", cles(cr.valider(cfg(domaine="cluster_local"), [], IP)))
        self.assertIn("domaine", cles(cr.valider(cfg(domaine=""), [], IP)))
        self.assertIn("amont", cles(cr.valider(cfg(amont="1.1.1.1, nimporte"), [], IP)))

    def test_il_faut_un_service(self):
        self.assertIn("rien", cles(cr.valider(cfg(dns_actif=False, dhcp_actif=False), [], IP)))

    def test_plage_dhcp(self):
        self.assertIn("plage", cles(cr.valider(cfg(plage_debut="192.168.10.200", plage_fin="192.168.10.100"), [], IP)))
        self.assertIn("plage", cles(cr.valider(cfg(plage_debut=""), [], IP)))
        self.assertIn("plage_hors", cles(cr.valider(cfg(plage_fin="192.168.11.20"), [], IP)))
        self.assertIn("plage_serveur", cles(cr.valider(cfg(plage_debut="192.168.10.1"), [], IP)))
        self.assertIn("bail", cles(cr.valider(cfg(bail="longtemps"), [], IP)))
        self.assertEqual(cr.valider(cfg(bail="infinite", plage_debut="x", dhcp_actif=False), [], IP), [])

    def test_noeuds(self):
        mauvais = [{"nom": "Web 1", "ip": "10.0.0.1", "mac": "zz", "role": "?"}]
        c = cles(cr.valider(cfg(), mauvais, IP))
        for attendu in ("nom", "noeud_hors", "mac", "role"):
            self.assertIn(attendu, c)
        self.assertIn("noeud_ip", cles(cr.valider(cfg(), [{"nom": "a", "ip": "abc"}], IP)))
        self.assertIn("noeud_serveur", cles(cr.valider(cfg(), [{"nom": "a", "ip": "192.168.10.1"}], IP)))

    def test_doublons(self):
        d = NOEUDS + [{"nom": "WEB1", "ip": "192.168.10.12", "mac": "aa:bb:cc:dd:ee:01", "role": "autre"}]
        c = cles(cr.valider(cfg(), d, IP))
        for attendu in ("doublon_nom", "doublon_ip", "doublon_mac"):
            self.assertIn(attendu, c)
        # deux nœuds sans MAC ne sont pas des doublons
        sans = [{"nom": "a", "ip": "192.168.10.5"}, {"nom": "b", "ip": "192.168.10.6"}]
        self.assertEqual(cr.valider(cfg(), sans, IP), [])


class Fichiers(unittest.TestCase):
    def setUp(self):
        self.f = cr.fichiers(cfg(passerelle="192.168.10.254"), NOEUDS, "/w/dns", "gy", "gy")

    def test_conf(self):
        c = self.f["conf"].splitlines()
        for ligne in ("interface=enp3s0", "bind-interfaces", "domain=cluster.local", "local=/cluster.local/",
                      "addn-hosts=/w/dns/hosts", "server=1.1.1.1", "server=8.8.8.8", "no-resolv",
                      "dhcp-range=192.168.10.100,192.168.10.200,12h", "dhcp-hostsfile=/w/dns/dhcp-hosts",
                      "dhcp-leasefile=/w/dns/dnsmasq.leases", "dhcp-option=option:router,192.168.10.254",
                      "pid-file=/w/dns/dnsmasq.pid", "user=gy", "group=gy"):
            self.assertIn(ligne, c)
        self.assertNotIn("port=0", c)
        self.assertNotIn("dhcp-authoritative", c)

    def test_dns_seul_et_dhcp_seul(self):
        dns = cr.fichiers(cfg(dhcp_actif=False), NOEUDS, "/w")["conf"]
        self.assertNotIn("dhcp-range", dns)
        self.assertNotIn("user=", dns)
        dhcp = cr.fichiers(cfg(dns_actif=False, autoritaire=True), NOEUDS, "/w")["conf"].splitlines()
        self.assertIn("port=0", dhcp)
        self.assertIn("dhcp-authoritative", dhcp)
        self.assertFalse(any(x.startswith("dhcp-option=option:domain-search") for x in dhcp))

    def test_hosts_noeuds_et_roles(self):
        h = self.f["hosts"].splitlines()
        self.assertIn("192.168.10.11 web1.cluster.local web1", h)
        # nom de rôle : une ligne par nœud (plusieurs réponses A pour web)
        self.assertIn("192.168.10.11 web.cluster.local", h)
        self.assertIn("192.168.10.12 web.cluster.local", h)
        self.assertIn("192.168.10.21 db-ecriture.cluster.local", h)
        self.assertIn("192.168.10.22 db-lecture.cluster.local", h)
        self.assertFalse(any("autre." in x for x in h))

    def test_promotion_d_un_replica(self):
        n = [dict(x) for x in NOEUDS]
        n[2]["role"], n[3]["role"] = "db-lecture", "db-ecriture"
        h = cr.fichiers(cfg(), n, "/w")["hosts"].splitlines()
        self.assertIn("192.168.10.22 db-ecriture.cluster.local", h)
        self.assertNotIn("192.168.10.21 db-ecriture.cluster.local", h)

    def test_adresses_fixes_seulement_avec_mac(self):
        d = self.f["dhcp_hosts"].splitlines()
        self.assertIn("aa:bb:cc:dd:ee:01,192.168.10.11,web1", d)
        self.assertIn("aa:bb:cc:dd:ee:02,192.168.10.12,web2", d)
        self.assertEqual(len([x for x in d if not x.startswith("#")]), 3)   # bdd2 n'a pas de MAC

    def test_ordre_par_adresse(self):
        h = [x for x in self.f["hosts"].splitlines() if x.endswith(("web1", "web2", "bdd1", "bdd2"))]
        self.assertEqual([x.split()[-1] for x in h], ["web1", "web2", "bdd1", "bdd2"])


class Baux(unittest.TestCase):
    def test_lecture(self):
        t = ("1767225600 aa:bb:cc:dd:ee:03 192.168.10.103 poste3 01:aa:bb\n"
             "0 AA:BB:CC:DD:EE:02 192.168.10.12 * *\n"
             "ligne cassée\n"
             "duid 00:01\n")
        b = cr.lire_baux(t)
        self.assertEqual([x["ip"] for x in b], ["192.168.10.12", "192.168.10.103"])
        self.assertEqual(b[0], {"mac": "aa:bb:cc:dd:ee:02", "ip": "192.168.10.12", "nom": "", "fin": 0})
        self.assertEqual(cr.lire_baux(""), [])


class PlageParDefaut(unittest.TestCase):
    def test_24(self):
        self.assertEqual(cr.reseau_par_defaut(IP), {"plage_debut": "192.168.10.100", "plage_fin": "192.168.10.200"})

    def test_petit_ou_invalide(self):
        self.assertEqual(cr.reseau_par_defaut("10.0.0.1/30"), {})
        self.assertEqual(cr.reseau_par_defaut("n'importe"), {})
        self.assertEqual(cr.reseau_par_defaut("10.0.0.1/8"), {})


class I18n(unittest.TestCase):
    """Toute clé utilisée par le panneau existe en fr et en en, avec les mêmes emplacements {n}."""
    RACINE = Path(__file__).resolve().parent.parent

    def test_cles_presentes_et_gabarits_identiques(self):
        cat = {l: json.loads((self.RACINE / f"i18n_defaults/{l}.json").read_text(encoding="utf-8")) for l in ("fr", "en")}
        utilisees = set()
        for f, prefixe in (("widgets/control_panel/cluster_dns_dhcp.py", "cluster_dns_dhcp.py:"),
                           ("cluster_reseau.py", "cluster_reseau.py:")):
            src = (self.RACINE / f).read_text(encoding="utf-8")
            utilisees |= {prefixe + k for k in re.findall(r'(?:_K|_P) \+ "(\w+)"', src)}
            utilisees |= {prefixe + k for k in re.findall(r'_K \+ \("(\w+)" if', src) + re.findall(r'else "(\w+)"\)\)', src)}
        utilisees |= {k for k in re.findall(r'"(cluster_dns_dhcp\.py:\w+)"', (self.RACINE / "widgets/control_panel/panel.py").read_text(encoding="utf-8"))}
        # clés passées par une variable (libellés de la grille) : toute clé du catalogue doit apparaître entre guillemets dans la source
        sources = {pre: (self.RACINE / f).read_text(encoding="utf-8") for f, pre in (
            ("widgets/control_panel/cluster_dns_dhcp.py", "cluster_dns_dhcp.py:"), ("cluster_reseau.py", "cluster_reseau.py:"))}
        panel = (self.RACINE / "widgets/control_panel/panel.py").read_text(encoding="utf-8")
        for k in cat["fr"]:
            for pre, src in sources.items():
                if k.startswith(pre):
                    suffixe = k[len(pre):]
                    self.assertTrue(f'"{suffixe}"' in src or f'"{k}"' in panel or (suffixe.startswith("doublon_") and '"doublon_"' in src),
                                    f"clé orpheline : {k}")
                    utilisees.add(k)
        utilisees -= {"cluster_reseau.py:doublon_"}    # préfixe de doublon_nom / _ip / _mac, vérifiés ci-dessous via le catalogue
        for k in sorted(utilisees):
            for l in ("fr", "en"):
                self.assertTrue(cat[l].get(k), f"{k} manque en {l}")
            self.assertEqual(sorted(re.findall(r"\{\d+\}", cat["fr"][k])), sorted(re.findall(r"\{\d+\}", cat["en"][k])), k)

    def test_arguments_des_messages_de_validation(self):
        mauvais = [{"nom": "Web 1", "ip": "10.0.0.1", "mac": "zz", "role": "?"}, {"nom": "web 1", "ip": "x"}]
        tout = cr.valider(cfg(domaine="a_b", amont="zz", plage_debut="1", bail="?", passerelle="?"), mauvais, IP)
        tout += cr.valider(cfg(interface="", dns_actif=False, dhcp_actif=False), NOEUDS + NOEUDS, None)
        for cle, args in tout:
            n = max([int(i) + 1 for i in re.findall(r"\{(\d+)\}", json.loads((self.RACINE / "i18n_defaults/fr.json").read_text(encoding="utf-8"))[cle])] or [0])
            self.assertEqual(len(args), n, cle)



class Pousse(unittest.TestCase):
    def test_reglages_django(self):
        r = cr.reglages_django(cfg(), NOEUDS)
        self.assertEqual((r["pg_host"], r["pg_split"], r["pg_replica_hosts"]), ("db-ecriture.cluster.local", True, "db-lecture.cluster.local"))
        self.assertNotIn("redis_host", r)
        self.assertEqual(cr.reglages_django(cfg(), [NOEUDS[0]]), {})
        r = cr.reglages_django(cfg(domaine="x.lan"), NOEUDS[2:3] + [{"nom": "r", "ip": "192.168.10.30", "role": "redis"}])
        self.assertEqual((r["pg_split"], r["redis_host"]), (False, "redis.x.lan"))
        self.assertIs(r["redis_tls"], True)                       # le rôle redis n'écoute qu'en TLS
        self.assertNotIn("redis_tls", cr.reglages_django(cfg(), NOEUDS))

    def test_inconnus_et_proposition(self):
        baux = cr.lire_baux("0 aa:bb:cc:dd:ee:01 192.168.10.150 * x\n0 11:22:33:44:55:66 192.168.10.151 Mon_PC x\n0 11:22:33:44:55:77 192.168.10.152 * x\n")
        inc = cr.inconnus(baux, NOEUDS)
        self.assertEqual([b["mac"] for b in inc], ["11:22:33:44:55:66", "11:22:33:44:55:77"])
        self.assertEqual(cr.proposition(inc[0], NOEUDS)["nom"], "mon-pc")
        self.assertEqual(cr.proposition(inc[1], NOEUDS), {"nom": "noeud-152", "ip": "192.168.10.152", "mac": "11:22:33:44:55:77", "role": "autre"})
        self.assertEqual(cr.proposition(inc[1], NOEUDS + [{"nom": "noeud-152"}])["nom"], "noeud-152-2")

    def test_sonder_et_retrait(self):
        import socket
        ecoute = socket.socket(); ecoute.bind(("127.0.0.1", 0)); ecoute.listen()
        port = ecoute.getsockname()[1]
        try:
            old = cr.PORTS["redis"]; cr.PORTS["redis"] = (port,)
            noeuds = [{"nom": "r1", "ip": "127.0.0.1", "role": "redis"}, {"nom": "a1", "ip": "127.0.0.1", "role": "autre"}]
            s = cr.sonder(noeuds, 0.5)
            self.assertEqual([x["ok"] for x in s], [True, None])
            cr.PORTS["redis"] = (1,)
            self.assertFalse(cr.sonder(noeuds[:1], 0.5)[0]["ok"])
        finally:
            cr.PORTS["redis"] = old; ecoute.close()
        deux = [{"nom": "w1", "role": "web"}, {"nom": "w2", "role": "web"}, {"nom": "d", "role": "db-ecriture"}]
        sante = lambda *tombes: [{"nom": n["nom"], "ok": n["nom"] not in tombes} for n in deux]
        self.assertEqual(cr.a_retirer(deux, sante("w1")), ["w1"])
        self.assertEqual(cr.a_retirer(deux, sante("w1", "w2")), [])      # le dernier d'un rôle reste... mais ici les deux sont tombés
        self.assertEqual(cr.a_retirer(deux, sante("d")), [])

    def test_exclus_hors_noms_de_role(self):
        t = cr.fichiers(cfg(), NOEUDS, "/d", exclus=("web1",))["hosts"]
        self.assertIn("192.168.10.11 web1.cluster.local web1", t)
        self.assertNotIn("192.168.10.11 web.cluster.local", t)
        self.assertIn("192.168.10.12 web.cluster.local", t)


class Pxe(unittest.TestCase):
    def test_conf_pxe(self):
        c = cfg(pxe_actif=True, pxe_dossier="/srv/tftp", pxe_bios="pxelinux.0", pxe_efi="EFI/grubx64.efi")
        self.assertEqual(cr.valider(c, NOEUDS, IP), [])
        t = cr.fichiers(c, NOEUDS, "/d")["conf"]
        for ligne in ("enable-tftp", "tftp-root=/srv/tftp", "dhcp-boot=tag:efi64,EFI/grubx64.efi", "dhcp-boot=tag:!efi64,pxelinux.0"):
            self.assertIn(ligne, t)
        self.assertIn("dhcp-boot=pxelinux.0", cr.fichiers(cfg(pxe_actif=True, pxe_dossier="/s", pxe_bios="pxelinux.0"), NOEUDS, "/d")["conf"])
        self.assertNotIn("tftp", cr.fichiers(cfg(), NOEUDS, "/d")["conf"])

    def test_validation_pxe(self):
        c = cr.valider(cfg(pxe_actif=True, dhcp_actif=False, pxe_dossier="rel", pxe_bios="../x"), NOEUDS, IP)
        self.assertEqual(sorted(cles(c)), ["pxe_dhcp", "pxe_dossier", "pxe_fichier"])
        self.assertEqual(cles(cr.valider(cfg(pxe_actif=True, pxe_dossier="/s"), NOEUDS, IP)), ["pxe_aucun"])

    def test_base_dans_les_champs_django(self):
        base = {"pg_db_name": "agentgy", "pg_db_user": "gy", "pg_db_password": "pw", "redis_port": 6380}
        r = cr.reglages_django(cfg(), NOEUDS + [{"nom": "r", "ip": "192.168.10.30", "role": "redis"}], base)
        self.assertEqual((r["pg_name"], r["pg_user"], r["pg_password"], r["redis_port"]), ("agentgy", "gy", "pw", "6380"))
        self.assertNotIn("pg_name", cr.reglages_django(cfg(), NOEUDS))

    def test_ipv6(self):
        n6 = [{"nom": "v6a", "ip": "fd00:10::21", "mac": "aa:bb:cc:dd:ee:61", "role": "db-ecriture"}]
        self.assertEqual(cr.valider(cfg(), NOEUDS + n6, IP), [])                        # nœud IPv6 sur une interface IPv4 : accepté
        self.assertEqual(cr.valider(cfg(dhcp_actif=False), n6, "fd00:10::1/64"), [])         # interface et nœud IPv6 : DNS seul
        t = cr.fichiers(cfg(), NOEUDS + n6, "/d", "u", "g")
        self.assertIn("fd00:10::21 v6a.cluster.local v6a", t["hosts"])
        self.assertIn("fd00:10::21 db-ecriture.cluster.local", t["hosts"])
        self.assertNotIn("fd00:10::21", t["dhcp_hosts"])                                  # DHCP : IPv4 seulement
        self.assertEqual(cr.reseau_par_defaut("fd00:10::1/64"), {})
        self.assertTrue(cr.valider(cfg(plage_debut="fd00:10::100", plage_fin="fd00:10::200"), [], IP))   # plage DHCP IPv6 refusée

if __name__ == "__main__":
    unittest.main()
