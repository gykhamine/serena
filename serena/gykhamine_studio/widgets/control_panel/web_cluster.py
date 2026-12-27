"""web_cluster — DNS + DHCP et cluster pilotés depuis la page web (route /ops, actions « cl_ »).

La logique est celle du dialogue du Control Panel : cluster_reseau, cluster_roles, cluster_ssh, cluster_reglages et les méthodes _cd_*."""
import ipaddress
import shutil
import signal
import threading

from gi.repository import GLib

from ... import cluster_reglages as cg, cluster_reseau as cr, cluster_roles as cro, cluster_ssh as cs
from ...database import save_config
from ...i18n import t, tf
from .cluster_dns_dhcp import _interfaces, _ip_interface

_K = "cluster_dns_dhcp.py:"
CHAMPS = (("interface", "l_interface"), ("domaine", "l_domaine"), ("amont", "l_amont"), ("dns_actif", "l_dns"), ("dhcp_actif", "l_dhcp"),
          ("plage_debut", "l_debut"), ("plage_fin", "l_fin"), ("bail", "l_bail"), ("passerelle", "l_passerelle"), ("autoritaire", "l_autoritaire"),
          ("pxe_actif", "l_pxe"), ("pxe_dossier", "l_pxe_dossier"), ("pxe_bios", "l_pxe_bios"), ("pxe_efi", "l_pxe_efi"),
          ("ssh_utilisateur", "l_user_ssh"), ("ssh_port", "l_port_ssh"))


def _signature(r):
    return "|".join(str(r.get(k)) for k in ("interface", "plage_debut", "plage_fin"))


class WebClusterMixin:
    """Méthodes de ControlPanel : cluster depuis la page web (appelées dans le fil GTK par web_ops)."""

    def _web_secrets_cluster(self):
        return [str(v) for v in (self.get_config().get("cluster_secrets") or {}).values() if v]

    def _web_cluster_etat(self):
        reglages, noeuds = self._cd_lire()
        roles = self.get_config().get("cluster_reglages_roles") or {}
        f = self._cd_dossier() / "dnsmasq.leases"
        baux = cr.lire_baux(f.read_text(encoding="utf-8", errors="replace") if f.is_file() else "")
        return {"erreur": "", "journal": "\n".join(self._web_journal()), "actif": bool(self._cd_pid()), "installe": bool(shutil.which("dnsmasq")),
                "interfaces": _interfaces(), "roles": list(cr.ROLES), "noeuds": noeuds,
                "champs": [{"cle": c, "libelle": t(_K + lib), "valeur": reglages.get(c, cr.DEFAUTS.get(c, ""))} for c, lib in CHAMPS],
                "baux": [{**b, "inconnu": b in cr.inconnus(baux, noeuds), "propose": cr.proposition(b, noeuds)} for b in baux],
                "services": [{"section": s, "libelle": t(cg.P + "s_" + s),
                              "champs": [{"cle": c, "libelle": t(cg.P + f"l_{s}_{c}"), "type": typ, "choix": list(contr) if typ == "choix" else [],
                                          "valeur": cg.lire(roles, s)[c]} for c, typ, _d, contr in cg.SCHEMA[s]]} for s in cg.SECTIONS],
                "installables": list(cro.PORTS), "sante": getattr(self, "_web_sante", [])}

    def _web_fond(self, travail):
        """Travail long (réseau, SSH) hors du fil GTK ; ses messages vont au terminal, donc au journal de la page."""
        def faire():
            try:
                travail(lambda m: GLib.idle_add(self.terminal._log, m))
            except Exception as exc:
                GLib.idle_add(self.terminal._log, tf(_K + "echec", exc))
        threading.Thread(target=faire, daemon=True).start()

    def _web_cluster(self, action, d):
        journal = self._web_journal()
        reglages, noeuds = self._cd_lire()
        if action == "cl_etat":
            return self._web_cluster_etat()
        journal.clear()
        if action == "cl_enregistrer":
            for c, v in dict(d.get("reglages") or {}).items():
                if c not in dict(CHAMPS):
                    continue
                defaut = cr.DEFAUTS.get(c, "")
                if isinstance(defaut, bool):
                    reglages[c] = bool(v)
                elif c == "ssh_port":
                    reglages[c] = int(v) if str(v).isdigit() else 22
                else:
                    reglages[c] = str(v).strip()
            noeuds = [{"nom": str(n.get("nom", "")).strip().lower(), "ip": str(n.get("ip", "")).strip(),
                       "mac": cr.mac(str(n.get("mac", ""))) or str(n.get("mac", "")).strip(),
                       "role": n.get("role") if n.get("role") in cr.ROLES else cr.ROLES[-1]} for n in (d.get("noeuds") or [])]
            # DHCP en marche sur une nouvelle plage : la page confirme, sinon le Control Panel ouvrirait sa fenêtre sur la machine
            if self._cd_pid() and reglages.get("dhcp_actif") and reglages.get("dhcp_confirme") != _signature(reglages):
                if not d.get("confirme"):
                    return {"erreur": "dhcp"}
                reglages["dhcp_confirme"] = _signature(reglages)
            erreurs = self._cd_appliquer(reglages, noeuds)
            if erreurs:
                return {"erreur": "invalide", "champ": " / ".join(erreurs)}
        elif action == "cl_demarrer":
            if reglages.get("dhcp_actif") and reglages.get("dhcp_confirme") != _signature(reglages):
                if not d.get("confirme"):
                    return {"erreur": "dhcp"}
                reglages["dhcp_confirme"] = _signature(reglages)
                self._cd_enregistrer(reglages, noeuds)
            self._cd_demarrer()
        elif action == "cl_arreter":
            self._run_cluster_dns_stop()
        elif action == "cl_services":
            valeurs = dict(d.get("services") or {})
            erreurs = cg.valider(valeurs)
            if erreurs:
                return {"erreur": "invalide", "champ": " / ".join(tf(c, *a) for c, a in erreurs)}
            cfg = self.get_config()
            cfg["cluster_reglages_roles"] = valeurs
            save_config(cfg)
            journal.append(t(_K + "services_ok"))
        elif action == "cl_cle":
            self._web_fond(lambda log: log(tf(_K + "cle_prete", str(cs.generer_cle(self._cd_ssh_dossier())))))
        else:
            return self._web_cluster_noeuds(action, d, reglages, noeuds)
        return self._web_cluster_etat()

    def _web_cluster_noeuds(self, action, d, reglages, noeuds):
        utilisateur, port, dossier = reglages.get("ssh_utilisateur") or "root", int(reglages.get("ssh_port") or 22), self._cd_ssh_dossier()
        sudo = [] if utilisateur == "root" else ["sudo", "-n"]
        noeud = next((n for n in noeuds if n["nom"] == d.get("noeud")), None)

        def ssh(n, commande, delai=30, entree=None):
            return cs.executer(dossier, n["ip"], utilisateur, commande, port, delai, entree)

        if action == "cl_sonder":
            def travail(log):
                self._web_sante = cr.sonder(noeuds)
                log("OK")
        elif action == "cl_retirer":
            reglages["exclus"] = cr.a_retirer(noeuds, getattr(self, "_web_sante", []))
            erreurs = self._cd_appliquer(reglages, noeuds)
            if erreurs:
                return {"erreur": "invalide", "champ": " / ".join(erreurs)}
            self._web_journal().append(tf(_K + "retires", len(reglages["exclus"])))
            return self._web_cluster_etat()
        elif action == "cl_replication":
            def travail(log):
                for x in cro.sonde_replication(noeuds, lambda n, cmd: ssh(n, sudo + cmd, 20)):
                    log(tf(_K + ("repl_ok" if x["ok"] else "repl_ko"), x["nom"], x["detail"]))
        elif action == "cl_distribuer":
            mot_de_passe = str(d.get("mdp") or "")

            def travail(log):
                cs.generer_cle(dossier)
                for n in noeuds:
                    code, m = cs.distribuer_mdp(dossier, n["ip"], utilisateur, mot_de_passe, port)
                    log(tf(_K + ("cle_ok" if code == 0 else "cle_ko"), n["nom"], m[-200:]))
                    if code:
                        log(cs.ligne_publique(dossier))
        elif noeud is None:
            return {"erreur": "noeud"}
        elif action == "cl_tester":
            def travail(log):
                ok, m = cs.tester(dossier, noeud["ip"], utilisateur, port)
                log(tf(_K + ("acces_ok" if ok else "acces_ko"), noeud["nom"], m[-200:]))
        elif action == "cl_installer":
            cfg = self.get_config()
            secrets = cro.secrets(cfg.get("cluster_secrets"))
            if secrets != cfg.get("cluster_secrets"):
                cfg["cluster_secrets"] = secrets
                save_config(cfg)
            ip = _ip_interface((reglages.get("interface") or "").strip()) if reglages.get("interface") else None
            etapes, erreurs = cro.plan_role(noeud, noeuds, str(ipaddress.ip_interface(ip).network) if ip else "", secrets, cfg,
                                            cfg.get("cluster_reglages_roles") or {})
            if erreurs:
                return {"erreur": "invalide", "champ": " / ".join(tf(c, *a) for c, a in erreurs)}

            def travail(log):
                suivi = lambda e, code, m: log(f"{tf(e['titre'][0], *e['titre'][1])} : " + (t(_K + "ok") if code == 0 else m[-300:]))
                ok = cro.appliquer(etapes, lambda cmd, ent: ssh(noeud, cmd, 900, ent), suivi, utilisateur != "root")
                log(tf(_K + ("install_ok" if ok else "install_ko"), noeud["nom"], noeud["role"]))
        elif action == "cl_promouvoir" and noeud.get("role") == "db-lecture":
            cfg = self.get_config()
            mdp_repl = cro.secrets(cfg.get("cluster_secrets")).get("pg_repl", "")
            roles = cfg.get("cluster_reglages_roles")

            def travail(log):
                code, m = ssh(noeud, sudo + cro.etape_promotion()["cmd"], 120)
                if code or "t" not in m.split():
                    return log(tf(_K + "promo_ko", noeud["nom"], m[-200:]))
                for ancien in (x for x in noeuds if x.get("role") == "db-ecriture" and x["nom"] != noeud["nom"]):
                    e = cro.etape_rattacher(noeud["ip"], mdp_repl, roles)
                    c2, m2 = ssh(ancien, sudo + e["cmd"], 600, e["entree"])
                    log(tf(_K + ("cle_ok" if c2 == 0 else "cle_ko"), ancien["nom"], m2[-200:]))

                def fin():
                    erreurs = self._cd_appliquer(self._cd_lire()[0], cro.apres_promotion(noeuds, noeud["nom"]))
                    self.terminal._log(" / ".join(erreurs) if erreurs else tf(_K + "promo_ok", noeud["nom"]))
                    return False
                GLib.idle_add(fin)
        else:
            return {"erreur": "invalide", "champ": action}
        self._web_fond(travail)
        return self._web_cluster_etat()
