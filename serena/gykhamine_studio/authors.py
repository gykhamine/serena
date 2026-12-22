"""authors — profil FACULTATIF de l'utilisateur et dossier `Authors/` des projets (module pur, sans GTK ni réseau).

Profil : <dossier de travail>/conf/profils/<compte système>/{profil.json, photo.<ext>} — un par utilisateur de la machine.
Projet : <projet>/Authors/<compte système>/{profil.json, README.md, photo.<ext>} — posé à la création d'un projet ; rien d'existant n'est écrasé.
Tout ce qui est dans Authors/ part avec le projet au commit : les deux cases « publier » et « IA » permettent de s'y opposer.
Tests : tests/test_authors.py
"""
from __future__ import annotations

import getpass
import json
import os
import re
import shutil
from pathlib import Path

from .i18n import t

K = "authors.py:"
CHAMPS = ("prenom", "nom", "profession", "raison", "biographie")
OPTIONS = ("publier", "ia")          # ajouter aux nouveaux projets ; faire connaître le profil à Serena (IA)
EXTENSIONS_PHOTO = (".png", ".jpg", ".jpeg", ".webp")
TAILLE_PHOTO_MAX = 5 * 1024 * 1024
DOSSIER = "Authors"


def identifiant() -> str:
    """Compte système de la session (celui d'origine sous sudo), réduit à un nom de dossier sûr."""
    nom = os.environ.get("SUDO_USER") or ""
    if not nom:
        try:
            nom = getpass.getuser()
        except (OSError, KeyError, ImportError):
            nom = ""
    return re.sub(r"[^\w.-]", "_", nom).strip(".") or "utilisateur"


def dossier_profil(racine=None) -> Path:
    if racine is None:
        from .config import work_subdir
        racine = work_subdir("conf", "profils", create=False)
    return Path(racine) / identifiant()


def charger(racine=None) -> dict:
    """Profil enregistré, toujours complet (champs vides par défaut). « photo » : chemin de l'image ou ""."""
    d = dossier_profil(racine)
    try:
        brut = json.loads((d / "profil.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        brut = {}
    brut = brut if isinstance(brut, dict) else {}
    p = {c: str(brut.get(c) or "") for c in CHAMPS}
    p.update({o: bool(brut.get(o, True)) for o in OPTIONS})
    photo = str(brut.get("photo") or "")
    p["photo"] = str(d / Path(photo).name) if photo and (d / Path(photo).name).is_file() else ""
    return p


def vide(p: dict) -> bool:
    return not (any(p.get(c, "").strip() for c in CHAMPS) or p.get("photo"))


def nom_complet(p: dict) -> str:
    return " ".join(x for x in (p.get("prenom", "").strip(), p.get("nom", "").strip()) if x)


def enregistrer(p: dict, racine=None) -> Path:
    """Enregistre le profil ; la photo choisie est COPIÉE à côté (l'original peut disparaître). ValueError si la photo n'est pas acceptable."""
    d = dossier_profil(racine)
    d.mkdir(parents=True, exist_ok=True)
    photo, garde = str(p.get("photo") or ""), ""
    if photo:
        src = Path(photo)
        ext = src.suffix.lower()
        if ext not in EXTENSIONS_PHOTO or not src.is_file() or src.stat().st_size > TAILLE_PHOTO_MAX:
            raise ValueError(t(K + "photo_refusee"))
        garde = "photo" + ext
        if src.resolve() != (d / garde).resolve():
            shutil.copyfile(src, d / garde)
    for vieux in EXTENSIONS_PHOTO:
        if "photo" + vieux != garde:
            (d / ("photo" + vieux)).unlink(missing_ok=True)
    donnees = {c: str(p.get(c) or "").strip() for c in CHAMPS}
    donnees.update({o: bool(p.get(o, True)) for o in OPTIONS})
    donnees["photo"] = garde
    f = d / "profil.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(donnees, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, f)
    return f


def _fiche_lisible(p: dict, photo: str) -> str:
    lignes = [f"# {nom_complet(p) or identifiant()}", ""]
    if photo:
        lignes += [f"![{t(K + 'photo')}]({photo})", ""]
    for c in ("profession", "raison", "biographie"):
        if p.get(c, "").strip():
            lignes += [f"## {t(K + c)}", "", p[c].strip(), ""]
    return "\n".join(lignes)


def ajouter_au_projet(projet, p: dict | None = None) -> Path | None:
    """Crée <projet>/Authors/<compte>/ d'après le profil. None si rien à faire (profil vide, publication refusée, fiche déjà là,
    projet illisible). Jamais d'exception : la fiche d'auteur ne doit pas faire échouer la création d'un projet."""
    p = charger() if p is None else p
    if vide(p) or not p.get("publier", True) or not Path(projet).is_dir():
        return None
    d = Path(projet) / DOSSIER / identifiant()
    if (d / "profil.json").exists():
        return None
    try:
        d.mkdir(parents=True, exist_ok=True)
        photo = ""
        if p.get("photo"):
            photo = "photo" + Path(p["photo"]).suffix.lower()
            if not (d / photo).exists():
                shutil.copyfile(p["photo"], d / photo)
        donnees = {c: p.get(c, "").strip() for c in CHAMPS} | {"photo": photo}
        (d / "profil.json").write_text(json.dumps(donnees, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not (d / "README.md").exists():
            (d / "README.md").write_text(_fiche_lisible(p, photo), encoding="utf-8")
    except OSError:
        return None
    return d


def contexte_ia(p: dict | None = None) -> str:
    """Paragraphe à ajouter au message système des IA ; "" si le profil est vide ou si l'utilisateur refuse de le partager."""
    try:
        p = charger() if p is None else p
        if vide(p) or not p.get("ia", True):
            return ""
        lignes = [f"- {t(K + 'nom_complet')} : {nom_complet(p)}"] if nom_complet(p) else []
        lignes += [f"- {t(K + c)} : {p[c].strip()[:1500]}" for c in ("profession", "raison", "biographie") if p.get(c, "").strip()]
        return "\n\n" + t(K + "contexte") + "\n" + "\n".join(lignes) if lignes else ""
    except Exception:   # noqa: BLE001 — l'IA répond sans profil plutôt que pas du tout
        return ""
