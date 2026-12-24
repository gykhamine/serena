"""annonce — avec le double facteur activé, envoie l'adresse du serveur de fichiers par SMS ou e-mail : à chaque lancement,
puis dès que l'IP, le port ou l'adresse .onion change. Jamais le code. Un envoi raté est retenté. Tests : tests/test_annonce.py"""
from __future__ import annotations

import time

from . import double_facteur

PERIODE = 30            # secondes entre deux lectures de l'adresse
ATTENTE_TOR = 6         # périodes laissées à Tor pour donner l'adresse .onion avant le premier envoi


def suivre(config, adresses, actif, envoye=lambda: None, erreur=lambda e: None, attendre_tor=lambda: False,
           envoi=double_facteur.envoyer, pause=time.sleep):
    """Boucle (à lancer dans un fil) tant que actif(). config() : réglages du double facteur ; adresses() : (url, onion)."""
    dernier, echec, tours = None, "", 0
    while actif():
        cfg = config()
        url, onion = adresses()
        if "//127." in url:          # pas encore de réseau
            url = ""
        texte = "\n".join(x for x in (url, onion) if x)
        patienter = dernier is None and attendre_tor() and not onion and tours < ATTENTE_TOR
        if cfg.get("actif") and texte and texte != dernier and not patienter:
            try:
                envoi({**cfg, "ussd": ""}, "Serena\n" + texte, "")     # USSD ne porte qu'un code : toujours en SMS
            except Exception as exc:
                if str(exc) != echec:
                    echec = str(exc)
                    erreur(exc)
            else:
                dernier, echec = texte, ""
                envoye()
        tours += 1
        pause(PERIODE)
