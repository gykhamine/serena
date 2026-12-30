"""Synchronisation Git."""
from __future__ import annotations
try:
    from ..i18n import tf
except ImportError:
    from i18n import tf

import os
import re
import shutil
import subprocess
from pathlib import Path

try:
    from .. import arret
except ImportError:
    import arret


HORS_LIGNE = -2        # code rendu par depot.git : opération en ligne impossible, réponse 202, simplement notée au log
_SANS_RESEAU = re.compile(r"could not resolve host|timed out|operation too slow|failed to connect|network is unreachable|connection (refused|reset)", re.I)


def hors_ligne(message) -> bool:
    return bool(_SANS_RESEAU.search(str(message)))


def synchroniser_git(url: str, branche: str, dossier: Path, env=None) -> Path:
    """Copie locale du dépôt gardée d'une fois à l'autre : git ne télécharge que les objets dont le hash est nouveau.
    Copie absente, d'un autre dépôt ou abîmée : nouveau clonage."""
    git = shutil.which("git")
    if not git:
        raise RuntimeError(tf("serveur_fichiers:page_srv_git"))

    def lancer(*args):
        try:
            r = arret.run([git, *args], capture_output=True, text=True, errors="replace", timeout=600, env=env)
        except subprocess.TimeoutExpired:     # son message contiendrait l'adresse du dépôt (jeton possible)
            raise RuntimeError("timed out") from None
        if r.returncode:
            raise RuntimeError((r.stderr or r.stdout).strip()[-400:])

    dossier = Path(dossier)
    repere, source = dossier / ".git" / "serena_source", f"{url}\n{branche}"
    try:
        if repere.read_text(encoding="utf-8") == source:
            d = str(dossier)
            lancer("-C", d, "fetch", "--depth", "1", "--", "origin", branche or "HEAD")
            lancer("-C", d, "reset", "--hard", "-q", "FETCH_HEAD")
            lancer("-C", d, "clean", "-ffdxq")
            return dossier
    except (OSError, RuntimeError) as exc:
        if hors_ligne(exc):      # la copie est saine : on la garde pour la prochaine fois
            raise
    shutil.rmtree(dossier, ignore_errors=True)
    dossier.parent.mkdir(parents=True, exist_ok=True)
    lancer("clone", "--depth", "1", *(["--branch", branche] if branche else []), "--", url, str(dossier))
    os.chmod(dossier, 0o700)          # l'adresse du dépôt peut contenir un jeton
    repere.write_text(source, encoding="utf-8")
    return dossier
