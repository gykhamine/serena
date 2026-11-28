"""cluster_ssh.py — accès SSH de Studio aux nœuds du cluster : une clé ed25519 dédiée, sans mot de passe, et des
commandes ssh sans aucune question (BatchMode). Rien que la bibliothèque standard et le client `ssh` du système.

* `generer_cle` crée la clé une fois (jamais écrasée) ; `distribuer` rend la commande `ssh-copy-id` à lancer dans un
  terminal : le mot de passe du nœud n'est demandé qu'à cette première connexion, jamais stocké.
* La première connexion mémorise l'empreinte du nœud (`accept-new`, fichier `known_hosts` dédié) ; une empreinte qui
  change ensuite fait échouer la connexion au lieu d'être acceptée en silence.
* `executer` prend la commande distante en liste d'arguments (aucune chaîne à échapper à la main)."""
from __future__ import annotations

import ipaddress
import os
import re
import shlex
import subprocess
import tempfile
from pathlib import Path

_RE_UTILISATEUR = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")


def cle(dossier) -> Path:
    return Path(dossier) / "id_ed25519"


def generer_cle(dossier) -> Path:
    c = cle(dossier)
    c.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not c.is_file():
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "gykhamine-cluster", "-f", str(c)],
                       check=True, timeout=30)
    return c


def _cible(ip: str, utilisateur: str, port: int) -> str:
    ipaddress.ip_address(ip)      # ValueError si ce n'est pas une adresse : jamais de nom ni d'option glissé dans la commande
    if not _RE_UTILISATEUR.match(utilisateur or "") or not 0 < int(port) < 65536:
        from .i18n import t   # import tardif : module pur, la langue n'est chargée qu'à l'erreur
        raise ValueError(t("cluster_ssh.py:err_utilisateur_port"))
    return f"{utilisateur}@{ip}"


def _options(dossier, delai: int) -> list:
    return ["-o", f"UserKnownHostsFile={Path(dossier) / 'known_hosts'}", "-o", "StrictHostKeyChecking=accept-new",
            "-o", f"ConnectTimeout={int(delai)}"]


def commande(dossier, ip: str, utilisateur: str, distante: list, port: int = 22, delai: int = 5) -> list:
    """Ligne `ssh` complète (liste d'arguments) qui exécute `distante` (liste d'arguments) sur le nœud, sans question."""
    return (["ssh", "-i", str(cle(dossier)), "-p", str(int(port)), "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes"]
            + _options(dossier, delai) + [_cible(ip, utilisateur, port), shlex.join(distante)])


def distribuer(dossier, ip: str, utilisateur: str, port: int = 22) -> list:
    """`ssh-copy-id` à lancer dans un terminal : installe la clé publique sur le nœud (mot de passe demandé une fois)."""
    return (["ssh-copy-id", "-i", str(cle(dossier)) + ".pub", "-p", str(int(port))]
            + _options(dossier, 10) + [_cible(ip, utilisateur, port)])


def executer(dossier, ip: str, utilisateur: str, distante: list, port: int = 22, delai: int = 30, entree: str | None = None) -> tuple:
    """(code de sortie, sortie + erreurs) ; 255 si ssh n'a pas pu se lancer ou a dépassé `delai` secondes.
    `entree` : texte envoyé sur l'entrée standard de la commande distante (là où passent les mots de passe)."""
    try:
        r = subprocess.run(commande(dossier, ip, utilisateur, distante, port), capture_output=True, text=True, timeout=delai, input=entree)
    except (OSError, subprocess.SubprocessError) as e:
        return 255, str(e)
    return r.returncode, (r.stdout + r.stderr).strip()


def tester(dossier, ip: str, utilisateur: str, port: int = 22) -> tuple:
    """(accès ok ?, message) : une commande vide par la clé, sans aucune question."""
    code, sortie = executer(dossier, ip, utilisateur, ["true"], port, 15)
    return code == 0, sortie


def distribuer_mdp(dossier, ip: str, utilisateur: str, mot_de_passe: str, port: int = 22, delai: int = 60) -> tuple:
    """Installe la clé publique sur le nœud avec le mot de passe donné, sans terminal : ssh le demande à un petit
    script (SSH_ASKPASS) qui le lit dans l'environnement du processus. Rien n'est écrit sur le disque, le script
    disparaît ensuite. Le nœud doit accepter le mot de passe en SSH pour cette première fois. -> (code, sortie)."""
    with tempfile.TemporaryDirectory() as d:
        script = Path(d) / "askpass.sh"
        script.write_text('#!/bin/sh\nprintf "%s\\n" "$GSC_SSH_PW"\n', encoding="utf-8")
        script.chmod(0o700)
        env = {**os.environ, "SSH_ASKPASS": str(script), "SSH_ASKPASS_REQUIRE": "force", "GSC_SSH_PW": mot_de_passe}
        try:
            r = subprocess.run(distribuer(dossier, ip, utilisateur, port), capture_output=True, text=True, timeout=delai,
                               stdin=subprocess.DEVNULL, env=env)
        except (OSError, subprocess.SubprocessError) as e:
            return 255, str(e)
    return r.returncode, (r.stdout + r.stderr).strip()


def ligne_publique(dossier) -> str:
    """Commande à coller dans la console du nœud (ou cloud-init) quand ni mot de passe ni clé déjà autorisée ne passent en SSH."""
    return "mkdir -p ~/.ssh && echo '" + (cle(dossier).with_name(cle(dossier).name + ".pub")).read_text(encoding="utf-8").strip() + "' >> ~/.ssh/authorized_keys"
