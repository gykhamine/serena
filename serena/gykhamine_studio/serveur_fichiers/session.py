"""Comptes locaux et clé de session."""
from __future__ import annotations

import os
import secrets
import socket
import sys
from pathlib import Path


def _uids_serveur() -> set[int]:
    """Comptes qui sont « Serena sur cette machine » : le sien ; sous root, aussi ceux de la session graphique."""
    uids = {os.getuid()}
    if os.geteuid() == 0:
        try:
            uids |= {int(p.name) for p in Path("/run/user").iterdir() if p.name.isdigit() and int(p.name) >= 1000}
        except OSError:
            pass
    return uids


def _uid_client(client: tuple, serveur: tuple) -> int | None:
    """Compte propriétaire de l'autre bout d'une connexion IPv4, s'il est sur cette machine (/proc/net) ; None sinon.
    Un appareil distant n'a aucune prise à ce bout : ni l'adresse ni les en-têtes ne sont crus."""
    def formes(adresse):
        ip, port = socket.inet_aton(adresse[0]), adresse[1]
        for brut in (ip, bytes(10) + b"\xff\xff" + ip):     # prise IPv4, ou IPv6 portant une adresse IPv4
            mots = (int.from_bytes(brut[i:i + 4], sys.byteorder) for i in range(0, len(brut), 4))
            yield "".join(f"{m:08X}" for m in mots) + f":{port:04X}"

    for table, local, distant in zip(("/proc/net/tcp", "/proc/net/tcp6"), formes(client), formes(serveur)):
        try:
            with open(table, encoding="ascii") as f:
                for ligne in f:
                    champs = ligne.split()
                    if len(champs) > 7 and champs[1] == local and champs[2] == distant:
                        return int(champs[7])
        except OSError:
            pass
    return None


def _cle_durable(memoire) -> bytes:
    """Clé des sessions de connexion, gardée sur disque (0600) : un redémarrage ne ramène pas à la page de connexion."""
    fichier = Path(memoire).with_name("serveur_fichiers_session.key")
    try:
        cle = fichier.read_bytes()
        if len(cle) == 32:
            return cle
    except OSError:
        pass
    cle = secrets.token_bytes(32)
    try:
        fichier.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(fichier, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as sortie:
            sortie.write(cle)
    except OSError:
        pass      # dossier en lecture seule : la session dure jusqu'à l'arrêt du serveur
    return cle
