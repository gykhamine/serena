"""web_ops — réplication (PostgreSQL, Redis, NFS) et venv pilotés depuis la page web (route /ops).

Rien n'est réécrit : ce sont les méthodes du Control Panel, sans leurs fenêtres de confirmation (la page confirme elle-même).
Ce qu'elles écrivent dans le terminal est recopié dans un journal que la page relit."""
import collections
import re
import shutil
import threading
from pathlib import Path

from gi.repository import GLib

from ... import venv_projet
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
        return {"erreur": "", "journal": lignes,
                "reglages": {c: ("" if c.endswith("password") else str(cfg.get(c) or d)) for c, (d, _f) in REGLAGES.items()},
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
            cfg.update(nouveaux)
            save_config(cfg)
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
                elif action != "venv_installer" or not paquets:
                    return {"erreur": "invalide", "champ": "paquets"}
                self._run_cmd(venv_projet.commande_installation(venv, paquets), cwd=str(racine), shell=True)
        else:
            return {"erreur": "invalide", "champ": action}
        return self._web_etat()
