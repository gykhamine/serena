"""maj_auto.py — Mise à jour automatique (forcée) de Serena : autorisation portée par le dépôt et conditions de réussite (module pur, sans GTK).

Le dépôt de Serena porte `.use/maj_auto` (à côté de app/core.py et config.py) : « true » = cette version est bonne, les installations qui la
suivent peuvent l'installer seules ; « false » (valeur à la création) ou absent = la mise à jour est seulement proposée.
Le dossier est créé dès qu'un projet Serena est ouvert dans la fenêtre Git ou commité ; la valeur se règle avec l'interrupteur de cette fenêtre."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

DRAPEAU = Path(".use") / "maj_auto"
DELAI = 600.0   # secondes entre le signalement et l'installation forcée


def paquet(racine) -> "Path | None":
    """Dossier du paquet Serena d'un projet (la racine ou un sous-dossier direct), None si ce n'est pas un projet Serena."""
    try:
        racine = Path(racine)
        for d in [racine, *sorted(x for x in racine.iterdir() if x.is_dir() and not x.name.startswith("."))]:
            if all((d / f).is_file() for f in ("app/core.py", "config.py", "serena_update.py", "__init__.py")):
                return d
    except OSError:
        pass
    return None


def autorisee(dossier) -> bool:
    try:
        return (Path(dossier) / DRAPEAU).read_text(encoding="utf-8").strip().lower() == "true"
    except (OSError, UnicodeError):
        return False


def regler(dossier: Path, oui: bool) -> None:
    """Écrit le drapeau ; les éléments créés gardent le propriétaire du projet (Serena peut tourner en root)."""
    dossier = Path(dossier)
    fichier = dossier / DRAPEAU
    fichier.parent.mkdir(exist_ok=True)
    fichier.write_text("true\n" if oui else "false\n", encoding="utf-8")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        s = dossier.stat()
        for p in (fichier.parent, fichier):
            os.chown(p, s.st_uid, s.st_gid)


def preparer(racine) -> "Path | None":
    """Projet Serena : crée `.use/maj_auto` à « false » s'il n'existe pas. Renvoie le dossier du paquet, sinon None."""
    d = paquet(racine)
    if d is not None and not (d / DRAPEAU).exists():
        try:
            regler(d, False)
        except OSError:
            pass   # projet en lecture seule : l'absence vaut « false »
    return d


def obstacle(plan, deja_ecrits: dict) -> str:
    """Raison qui empêche d'installer `plan` sans personne ("" : rien). Jamais de demande de mot de passe, jamais de travail local écrasé.
    `deja_ecrits` : {chemin: sha256} posés par les précédentes installations automatiques (ils ne comptent pas comme travail local)."""
    from . import serena_update as maj
    cible = Path(plan.cible)
    touches = [*plan.nouveaux, *plan.modifies, *plan.supprimes]
    if not all(maj._inscriptible((cible / r).parent) for r in touches):
        sudo = shutil.which("sudo")
        if not sudo or subprocess.run([sudo, "-n", "true"], capture_output=True, timeout=5).returncode != 0:
            return "droits"
    if any((d / ".git").exists() for d in (cible, *cible.parents)):
        r = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(cible), "diff", "--name-only", "-z", "--relative", "HEAD"],
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return "git"
        for rel in set(r.stdout.split("\0")) & {*plan.modifies, *plan.supprimes}:
            f = cible / rel
            if f.is_file() and maj._sha(f) != deja_ecrits.get(rel):
                return "travail_local"
    return ""
