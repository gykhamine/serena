"""web_ops — réplication (PostgreSQL, Redis, NFS) et venv pilotés depuis la page web (route /ops).

Rien n'est réécrit : ce sont les méthodes du Control Panel, sans leurs fenêtres de confirmation (la page confirme elle-même).
Ce qu'elles écrivent dans le terminal est recopié dans un journal que la page relit."""
import collections
import re
import shutil
import threading
from pathlib import Path

from gi.repository import GLib, Gtk

from ... import block_devices, venv_projet
from ...config import DEFAULT_CONFIG, work_subdir
from ...database import save_config

# réglages modifiables depuis la page : (défaut, forme acceptée). Utilisateur et slot partent dans du SQL : identifiants stricts.
_HOTE, _NOMBRE, _NOM, _SECRET = r"[A-Za-z0-9_.:-]{0,253}", r"[0-9]{1,5}", r"[a-z_][a-z0-9_]{0,62}", r"[^\s'\"\\]{0,128}"
REGLAGES = {"pg_primary_host": ("", _HOTE), "pg_primary_port": ("5432", _NOMBRE), "pg_repl_user": ("replicator", _NOM),
            "pg_repl_slot": ("gscode_slot", _NOM), "pg_repl_password": ("", _SECRET),
            "redis_primary_host": ("", _HOTE), "redis_primary_port": ("6379", _NOMBRE), "redis_repl_password": ("", _SECRET),
            "nfs_primary_host": ("", _HOTE), "nfs_repl_port": ("9099", _NOMBRE), "nfs_repl_password": ("", _SECRET)}
ACTIONS = {"pg_primaire": "_run_pg_setup_primary", "pg_secours": "_do_pg_setup_standby", "pg_promouvoir": "_do_pg_promote",
           "pg_statut": "_run_pg_repl_status", "redis_primaire": "_run_redis_setup_primary", "redis_secours": "_do_redis_setup_replica",
           "redis_promouvoir": "_do_redis_promote", "redis_statut": "_run_redis_repl_status", "nfs_primaire": "_run_nfs_setup_primary",
           "nfs_secours": "_do_nfs_setup_replica", "nfs_promouvoir": "_do_nfs_promote", "nfs_statut": "_run_nfs_repl_status"}

# tous les services du Control Panel : réglages et actions (mêmes méthodes que ses boutons)
_CHEMIN, _DOSSIER = r"(/[A-Za-z0-9_./-]*)?", r"((/[A-Za-z0-9_.-]+){2,})?"   # _DOSSIER : jamais « / » ni « /etc » seuls (chown)
REGLAGES.update({"pg_device": ("", _CHEMIN), "pg_mount_point": ("/var/lib/pgsql/data", _DOSSIER), "pg_bind_ip": ("", _HOTE),
                 "pg_db_name": ("ma_base", _NOM), "pg_db_user": ("mon_user", _NOM), "pg_db_password": ("", _SECRET),
                 "pg_backup_dir": ("", _DOSSIER), "pg_auto_backup_interval_min": ("60", _NOMBRE),
                 "redis_ip": ("127.0.0.1", _HOTE), "redis_port": ("6379", _NOMBRE), "redis_data_dir": ("", _DOSSIER),
                 "redis_env_path": ("", _CHEMIN), "nfs_export_dir": ("", _DOSSIER), "nfs_server_mode": ("auto", r"[a-z]{0,12}"),
                 "nfs_lan_network": ("", r"[0-9a-fA-F.:/]{0,60}"), "nfs_client_server_ip": ("", _HOTE),
                 "nfs_client_export_dir": ("/srv/nfs", _CHEMIN), "nfs_client_mount_point": ("", _DOSSIER)})
SERVICES = {"pg_initialiser": "_run_pg_initdb", "pg_creer_base": "_run_pg_creatdb", "pg_demarrer": "_run_pg_rundb",
            "pg_arreter": "_run_pg_stopdb", "pg_sauvegarder": "_run_pg_backup", "redis_demarrer": "_run_redis_start",
            "redis_arreter": "_run_redis_stop", "nfs_demarrer": "_run_nfs_server_start", "nfs_arreter": "_run_nfs_server_stop",
            "nfs_monter": "_run_nfs_client_mount", "nfs_demonter": "_run_nfs_client_umount",
            "nfs_integrite": "_run_nfs_verify_integrity", "pg_infos": "_show_pg_connection_info",
            "redis_infos": "_show_redis_connection_info", "nfs_infos": "_show_nfs_connection_info"}
_BOOLS = {"redis_use_persistence": "1", "redis_update_env": "0"}
REGLAGES.update({k: (v, r"[01]") for k, v in _BOOLS.items()})
REGLAGES.update({"redis_mode": ("", r"[A-Za-z_-]{0,20}"), "nfs_repl_interval_sec": ("", _NOMBRE),
                 "nfs_checksum_interval_sec": ("", _NOMBRE)})

UFW = ['start', 'stop', 'reload']


def _m(nom, *cles):
    """Bouton du Control Panel ; `cles` : réglages passés en paramètres à la méthode."""
    return lambda p, c: getattr(p, nom)(*[c.get(k, DEFAULT_CONFIG.get(k, "")) for k in cles])


# les autres services : préfixes des réglages montrés, puis les boutons (mêmes méthodes que le Control Panel)
AUTRES = {
    "Nginx": (("nginx_",), {"nginx_demarrer": _m("_run_nginx_start"), "nginx_arreter": _m("_run_nginx_stop"),
                            "nginx_redemarrer": _m("_run_nginx_restart")}),
    "SSL": ((), {"ssl_generer": _m("_generate_ssl"), "ssl_desactiver": _m("_disable_ssl"), "ssl_reactiver": _m("_reenable_ssl")}),
    "DNS / DHCP": (("dns_", "dhcp_", "cluster_dns_", "cluster_dhcp_"), {
        "dns_demarrer": _m("demarrer_dns_dhcp_cluster"), "dns_arreter": _m("_run_cluster_dns_stop"),
        "dns_restaurer_dhcp": _m("_restore_dns_dhcp")}),
    "Coturn (TURN)": (("coturn_", "turn_"), {"coturn_demarrer": _m("_run_coturn_start"), "coturn_arreter": _m("_run_coturn_stop")}),
    "SSH": (("ssh_",), {"ssh_demarrer": _m("_run_ssh_server_start"), "ssh_connecter": _m("_run_ssh_client_connect")}),
    "Tor": (("tor_",), {"tor_cacher_arreter": _m("_stop_hidden_service"), "tor_cacher_uvicorn_arreter": _m("_stop_hidden_service_uvicorn"),
                        "tor_relais_demarrer": _m("_start_tor_relay_default"), "tor_relais_arreter": _m("_stop_tor_relay_default")}),
    "Llama": (("llama_",), {"llama_demarrer": _m("_start_llama_sudo", "llama_server_path", "llama_model_path", "llama_port"),
                            "llama_arreter": _m("_stop_llama")}),
    "Whisper": (("whisper_",), {"whisper_demarrer": _m("_start_whisper_sudo", "whisper_server_path", "whisper_model_path",
                                "whisper_host", "whisper_port"), "whisper_arreter": _m("_stop_whisper")}),
    "CrispASR": (("crispasr_",), {"crispasr_demarrer": _m("_start_crispasr_sudo", "crispasr_server_path", "crispasr_model_path",
                                  "crispasr_codec_model_path", "crispasr_voice_dir", "crispasr_backend", "crispasr_voice",
                                  "crispasr_host", "crispasr_port"), "crispasr_arreter": _m("_stop_crispasr")}),
    "Firewalld": ((), {"firewalld_" + x: (lambda p, c, x=x: p._run_ufw_command(x)) for x in UFW}),
}


IA = ("Llama", "Whisper", "CrispASR")


def _cles(prefixes, cfg):
    return sorted(k for k in {*DEFAULT_CONFIG, *cfg} if k.startswith(prefixes)
                  and isinstance(cfg.get(k, DEFAULT_CONFIG.get(k)), (str, int))) if prefixes else []


class WebOpsMixin:
    """Méthodes de ControlPanel appelées par le fil du serveur web."""

    def _web_journal(self):
        if getattr(self, "_journal_web", None) is None:
            self._journal_web = collections.deque(maxlen=200)
            ecrire = self.terminal._log

            def log(message, *a, **k):
                self._journal_web.append(str(message))
                return ecrire(message, *a, **k)
            self.terminal._log = log
        return self._journal_web

    def _web_dans_gtk(self, fonction):
        """Exécute dans le fil GTK et attend le retour (les longs travaux partent ensuite dans leurs propres fils)."""
        fini, retour = threading.Event(), {}

        def faire():
            try:
                retour["r"] = fonction()
            except Exception as exc:
                retour["r"] = {"erreur": f"{type(exc).__name__}: {exc}"}
            finally:
                fini.set()
            return False
        GLib.idle_add(faire)
        return retour.get("r") if fini.wait(30) else {"erreur": "timeout"}

    def _web_etat(self):
        cfg, journal = self.get_config(), self._web_journal()
        secrets = [str(cfg.get(c)) for c in REGLAGES if c.endswith("password") and cfg.get(c)]
        lignes = "\n".join(list(journal))
        for s in secrets:
            lignes = lignes.replace(s, "***")
        racine = self.get_project_root()
        venv = venv_projet.dossier_venv(racine, cfg) if racine else None
        dossier = Path(str(cfg.get("pg_backup_dir") or "").strip() or work_subdir("backups", "postgres"))
        secret = lambda k: "password" in k or "secret" in k
        for k, v in cfg.items():
            if secret(k) and isinstance(v, str) and len(v) > 3:
                lignes = lignes.replace(v, "***")
        autres = [{"titre": titre, "actions": list(actions), "reglages": {k: "" if secret(k) else str(cfg.get(k, DEFAULT_CONFIG.get(k)))
                   for k in _cles(prefixes, cfg)}} for titre, (prefixes, actions) in AUTRES.items() if titre not in IA]   # les IA se pilotent dans « IA Serena »
        return {"erreur": "", "disques": block_devices._list_block_devices(), "autres": autres, "journal": lignes, "auto": bool(cfg.get("pg_auto_backup_enabled")),
                "sauvegardes": sorted((p.name for p in dossier.glob("*.zip")), reverse=True) if dossier.is_dir() else [],
                "reglages": {c: ("" if c.endswith("password") else str(int(cfg.get(c, d == "1"))) if c in _BOOLS and not isinstance(cfg.get(c), str)
                             else str(cfg.get(c) or d)) for c, (d, _f) in REGLAGES.items()},
                "definis": [c for c in REGLAGES if c.endswith("password") and cfg.get(c)],
                "projet": Path(racine).name if racine else "", "venv": venv.name if venv else "",
                "venv_pret": bool(venv) and venv_projet.est_complet(venv), "venv_present": bool(venv) and venv.exists()}

    def _depot_ops(self, action, d):
        return self._web_dans_gtk(lambda: self._web_agir(action, d))

    def _web_agir(self, action, d):
        journal = self._web_journal()
        cfg = self.get_config()
        if action.startswith("cl_"):
            reponse = self._web_cluster(action, d)
            for secret in [*self._web_secrets_cluster(), str(d.get("mdp") or "")]:
                if secret and reponse.get("journal"):
                    reponse["journal"] = reponse["journal"].replace(secret, "***")
            return reponse
        if action == "etat":
            return self._web_etat()
        if action == "regler":
            nouveaux = {}
            for cle, valeur in dict(d.get("reglages") or {}).items():
                if cle not in REGLAGES or not re.fullmatch(REGLAGES[cle][1], str(valeur)):
                    return {"erreur": "invalide", "champ": cle}
                if not (cle.endswith("password") and not valeur):      # mot de passe laissé vide : l'ancien est gardé
                    nouveaux[cle] = str(valeur)
            for cle, valeur in nouveaux.items():
                if valeur:
                    cfg[cle] = valeur == "1" if cle in _BOOLS else valeur
                else:
                    cfg.pop(cle, None)      # champ vidé : retour au défaut
            if "pg_backup_dir" in nouveaux:
                self.entry_pg_backup_dir.set_text(nouveaux["pg_backup_dir"])
            if "pg_auto_backup_interval_min" in nouveaux:
                self.spin_pg_auto_interval.set_value(int(nouveaux["pg_auto_backup_interval_min"] or 60))
            save_config(cfg)
        elif action == "tor_onglet":
            methodes = {"gunicorn": "_start_gunicorn_and_expose_tor", "uvicorn": "_start_uvicorn_and_expose_tor"}
            if d.get("serveur") not in methodes or not d.get("racine"):
                return {"erreur": "invalide", "champ": "serveur"}
            cible = Path(d["racine"]).resolve()
            if not (r := self.get_project_root()) or Path(r).resolve() != cible:
                self.app_principale._open_project_path(cible, silent=True)      # le Control Panel lance le projet ouvert
            journal.clear()
            getattr(self, methodes[d["serveur"]])()
        elif action == "ufw_port":      # ouvrir / fermer un port : mêmes méthodes que les boutons du bureau
            port, proto = str(d.get("port") or ""), str(d.get("proto") or "")
            if not re.fullmatch(r"[0-9]{1,5}", port) or not 0 < int(port) < 65536 or proto not in ("tcp", "udp"):
                return {"erreur": "invalide", "champ": "port"}
            journal.clear()
            (self._ufw_allow_port if d.get("ouvrir") else self._ufw_deny_port)(port, proto)
        elif action == "autre":
            prefixes, actions = AUTRES.get(str(d.get("titre")), ((), {}))
            if d.get("nom") not in actions:
                return {"erreur": "invalide", "champ": "action"}
            permis = _cles(prefixes, cfg)
            for k, v in dict(d.get("reglages") or {}).items():
                v, ancien = str(v), cfg.get(k, DEFAULT_CONFIG.get(k))
                if k not in permis or not re.fullmatch(r"[^'\"`;$\\\r\n]{0,400}", v):
                    return {"erreur": "invalide", "champ": k}
                if not v:
                    continue      # champ vide : l'ancien réglage est gardé
                if isinstance(ancien, bool):
                    cfg[k] = v.lower() in ("true", "1")
                elif isinstance(ancien, int):
                    cfg[k] = int(v)
                else:
                    cfg[k] = v
            save_config(cfg)
            journal.clear()
            actions[d["nom"]](self, cfg)
        elif action in SERVICES:
            journal.clear()
            getattr(self, SERVICES[action])()
        elif action == "pg_auto":
            self.sw_pg_auto_backup.set_active(bool(d.get("actif")))      # le gestionnaire du Control Panel fait le reste
        elif action in ("pg_reinitialiser", "pg_restaurer"):
            base = str(cfg.get("pg_db_name") or "ma_base")
            journal.clear()
            if action == "pg_reinitialiser":
                self._do_pg_reset(base)
            else:
                dossier = Path(str(cfg.get("pg_backup_dir") or "").strip() or work_subdir("backups", "postgres"))
                archive = dossier / Path(str(d.get("archive") or "")).name
                if not archive.is_file() or archive.suffix != ".zip":
                    return {"erreur": "invalide", "champ": "archive"}
                self._do_pg_restore(archive, base)
        elif action in ("disques", "disque"):
            disques = block_devices._list_block_devices()
            if action == "disque":
                dev = next((x for x in disques if x["path"] == d.get("chemin")), None)      # seulement un disque listé
                if not dev:
                    return {"erreur": "invalide", "champ": "disque"}

                def monter():
                    ok, info = block_devices.toggle_mount(dev)
                    GLib.idle_add(self.terminal._log, f"{'✅' if ok else '❌'} {dev['path']} {info}")
                threading.Thread(target=monter, daemon=True).start()
            return {**self._web_etat(), "disques": disques}
        elif action in ACTIONS:
            service = action.split("_")[0]
            if action.endswith("_secours") and not str(cfg.get(service + "_primary_host") or "").strip():
                return {"erreur": "hote"}
            journal.clear()
            methode = getattr(self, ACTIONS[action])
            if action.startswith("pg_"):
                pgdata = Path(cfg.get("pg_mount_point") or "/var/lib/pgsql/data")
                # le mode secours EFFACE ce dossier : seulement un dossier de données PostgreSQL (ou vide / absent)
                if action == "pg_secours" and pgdata.is_dir() and not (pgdata / "PG_VERSION").is_file() and any(pgdata.iterdir()):
                    return {"erreur": "dossier", "champ": str(pgdata)}
                methode(str(pgdata)) if action == "pg_promouvoir" else methode()
            else:
                methode()
        elif action.startswith("venv_"):
            racine = self.get_project_root()
            if not racine:
                return {"erreur": "projet"}
            venv = venv_projet.dossier_venv(racine, cfg)
            journal.clear()
            if action == "venv_creer":
                if venv_projet.est_complet(venv):
                    return {"erreur": "existe"}      # recréer = supprimer puis créer
                self._run_venv_create_impl()
            elif action == "venv_supprimer":
                if venv.is_symlink():
                    venv.unlink()
                elif venv.is_dir() and (venv / "pyvenv.cfg").is_file():      # jamais un dossier qui n'est pas un venv
                    shutil.rmtree(venv)
                else:
                    return {"erreur": "venv"}
                self._pip_env_refresh()
            else:
                if not venv_projet.est_complet(venv):
                    return {"erreur": "venv"}
                paquets = str(d.get("paquets") or "").strip()
                if action == "venv_exigences":
                    fichier = Path(racine) / "requirements.txt"
                    if not fichier.is_file():
                        return {"erreur": "exigences"}
                    paquets = "-r requirements.txt"
                elif action == "venv_liste":
                    self._run_cmd([str(venv_projet.python_venv(venv)), "-m", "pip", "list"], cwd=str(racine))
                    return self._web_etat()
                elif action == "venv_dossier":
                    if not paquets or not Path(paquets).is_dir():
                        return {"erreur": "invalide", "champ": "dossier"}
                    self._run_pip_install_from_folder(Path(paquets))
                    return self._web_etat()
                elif action != "venv_installer" or not paquets:
                    return {"erreur": "invalide", "champ": "paquets"}
                self._run_cmd(venv_projet.commande_installation(venv, paquets), cwd=str(racine), shell=True)
        else:
            return {"erreur": "invalide", "champ": action}
        return self._web_etat()
