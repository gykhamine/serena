"""comptes_mail — comptes mail de l'utilisateur, chacun rattaché à un profil de connexion du navigateur (sans GTK).

Aucun mot de passe n'est lu ni gardé ici : la connexion se fait dans la page du fournisseur, et la session reste dans le profil du navigateur
(profils_navigateur.py). Fichier : <profil de l'utilisateur>/comptes.json, jamais copié dans les projets.
Tests : tests/test_comptes_mail.py
"""
from __future__ import annotations

import json
import os
import re
import uuid
from pathlib import Path

# clé -> (nom affiché, adresse de la boîte, adresse de gestion du compte)
FOURNISSEURS = {
    "google": ("Google", "https://mail.google.com", "https://myaccount.google.com"),
    "microsoft": ("Microsoft", "https://outlook.live.com/mail/", "https://account.microsoft.com"),
    "icloud": ("iCloud", "https://www.icloud.com/mail", "https://account.apple.com"),
    "yahoo": ("Yahoo", "https://mail.yahoo.com", "https://login.yahoo.com/account/security"),
    "proton": ("Proton", "https://mail.proton.me", "https://account.proton.me"),
    "zoho": ("Zoho", "https://mail.zoho.com", "https://accounts.zoho.com"),
    "autre": ("Autre", "", ""),
}
_ADRESSE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def lister(dossier) -> list[dict]:
    try:
        brut = json.loads((Path(dossier) / "comptes.json").read_text(encoding="utf-8"))
        return [c for c in brut if isinstance(c, dict) and c.get("fournisseur") in FOURNISSEURS
                and all(isinstance(c.get(k), str) for k in ("id", "adresse", "session", "url", "gestion"))]
    except (OSError, ValueError, TypeError):
        return []


def _ecrire(dossier, comptes) -> None:
    d = Path(dossier)
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "comptes.json.tmp"
    tmp.write_text(json.dumps(comptes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, d / "comptes.json")


def verifier(fournisseur: str, adresse: str, url: str = "") -> tuple[str, str]:
    """(adresse, adresse de la boîte) nettoyées ; ValueError si la saisie est refusée."""
    adresse, url = adresse.strip(), url.strip()
    if fournisseur not in FOURNISSEURS or not _ADRESSE.fullmatch(adresse):
        raise ValueError("adresse")
    if fournisseur != "autre":
        return adresse, FOURNISSEURS[fournisseur][1]
    if url and "://" not in url:
        url = "https://" + url
    if not url.startswith("https://") or len(url) < 12:
        raise ValueError("url")
    return adresse, url


def ajouter(dossier, fournisseur: str, adresse: str, session: str, url: str = "") -> dict:
    adresse, boite = verifier(fournisseur, adresse, url)
    comptes = lister(dossier)
    if any(c["adresse"].lower() == adresse.lower() and c["fournisseur"] == fournisseur for c in comptes):
        raise ValueError("existe")
    compte = {"id": uuid.uuid4().hex, "fournisseur": fournisseur, "adresse": adresse, "session": session,
              "url": boite, "gestion": FOURNISSEURS[fournisseur][2] or boite}
    _ecrire(dossier, comptes + [compte])
    return compte


def retirer(dossier, ident: str) -> None:
    """Retire le compte de la liste ; la session du navigateur n'est pas effacée."""
    _ecrire(dossier, [c for c in lister(dossier) if c["id"] != ident])
