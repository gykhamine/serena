"""Adresse locale et certificats TLS."""
from __future__ import annotations

import os
import socket
import ssl
import tempfile


def adresse_locale() -> str:
    """Adresse de ce PC sur le réseau local (aucun paquet envoyé)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


# mêmes fichiers que « Générer SSL » (Gunicorn, Uvicorn, Nginx)
CERTIFICAT_SERENA, CLE_SERENA = "/etc/pki/nginx/server.crt", "/etc/pki/nginx/private/server.key"


def chemins_certificat(cfg: dict) -> tuple[str, str] | None:
    """Certificat et clé déjà utilisés par les serveurs Django ; None s'ils n'ont pas été générés."""
    crt = cfg.get("gunicorn_ssl_cert_path") or CERTIFICAT_SERENA
    cle = cfg.get("gunicorn_ssl_key_path") or CLE_SERENA
    for chemin in (crt, cle):
        try:
            os.stat(chemin)
        except PermissionError:
            pass              # dossier réservé à root : le fichier sera lu avec les droits
        except OSError:
            return None
    return crt, cle


def contexte_tls(crt: str, cle: str, lire_protege) -> ssl.SSLContext:
    """Charge la paire telle quelle. Si elle est réservée à root, `lire_protege(chemin) -> bytes` la lit, et la copie
    privée (0600) est effacée dès le chargement : aucune clé n'est créée ni conservée."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    try:
        ctx.load_cert_chain(crt, cle, password=lambda: "")
        return ctx
    except PermissionError:
        pass
    with tempfile.TemporaryDirectory(prefix="serena-tls-") as d:
        copies = []
        for nom, chemin in (("c.crt", crt), ("c.key", cle)):
            copie = os.path.join(d, nom)
            with os.fdopen(os.open(copie, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
                f.write(lire_protege(chemin))
            copies.append(copie)
        ctx.load_cert_chain(*copies, password=lambda: "")
    return ctx
