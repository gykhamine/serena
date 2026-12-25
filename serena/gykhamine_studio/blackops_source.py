"""Black Ops depuis un projet : son code est copié dans <dossier de travail>/blackops puis suit le projet.

Les données de l'installation (base, médias, journaux, venv, .env) ne sont jamais écrasées. Un fichier remplacé à
l'installation est d'abord sauvegardé. Seuls les fichiers copiés depuis le projet sont retirés quand il les perd.
"""
from __future__ import annotations

import json
import os
import shutil
import threading
import time
from pathlib import Path

_IGNORES = {".git", "__pycache__", "venv", ".venv", "env", "node_modules", "media", "logs"}
_DONNEES = (".sqlite3", ".sqlite", ".db", ".pyc", ".log", ".sqlite3-wal", ".sqlite3-shm", ".sqlite3-journal")
_verrou = threading.Lock()
_fil = None
erreur = ""          # dernière raison d'une synchronisation refusée, affichée par la page


def _etat(dest: Path) -> Path:
    return dest.parent / "blackops_source.json"


def lire(dest: Path) -> dict:
    try:
        return json.loads(_etat(dest).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _racine(projet: Path, manage) -> Path:
    m = manage(projet)
    if m is None:
        raise ValueError(f"manage.py introuvable dans {projet}")
    return m.parent


def _fichiers(source: Path) -> dict:
    res = {}
    for dossier, sous, noms in os.walk(source):
        sous[:] = [s for s in sous if s not in _IGNORES]
        for nom in noms:
            f = Path(dossier) / nom
            if not f.is_symlink() and not nom.endswith(_DONNEES):
                s = f.stat()
                res[f.relative_to(source).as_posix()] = [s.st_size, s.st_mtime_ns]
    return res


def synchroniser(dest: Path, manage, projet: Path | None = None) -> int:
    """Copie ce qui a changé ; `projet` : (ré)installation depuis ce dossier. Renvoie le nombre de fichiers touchés."""
    global erreur
    with _verrou:
        etat = lire(dest)
        nouveau = projet is not None
        projet = Path(projet or etat.get("projet") or "").resolve()
        if not nouveau and not etat.get("projet"):
            return 0
        d = dest.resolve()
        if projet == d or d in projet.parents or projet in d.parents:
            raise ValueError("Ce dossier contient l'installation de Black Ops ou s'y trouve.")
        source = _racine(projet, manage)
        avant, maintenant = etat.get("fichiers", {}), _fichiers(source)
        changes = [n for n, v in maintenant.items() if nouveau or avant.get(n) != v or not (d / n).is_file()]
        retires = [n for n in avant if n not in maintenant]
        if not changes and not retires:
            erreur = ""
            return 0
        for n in changes:      # une faute de syntaxe ne remplace jamais le code qui tourne
            if n.endswith(".py"):
                try:
                    compile((source / n).read_bytes(), n, "exec")
                except (SyntaxError, ValueError) as e:
                    raise ValueError(f"{n} : {e}") from None
        sauvegarde = d.parent / "blackops_sauvegardes" / time.strftime("%Y%m%d-%H%M%S")
        touches = 0
        for n in changes:
            src, cible = source / n, d / n
            if cible.is_symlink() or d not in cible.parent.resolve().parents and cible.parent.resolve() != d:
                raise ValueError(f"Chemin refusé : {n}")
            if cible.is_file():
                if Path(n).name == ".env" or cible.read_bytes() == src.read_bytes():
                    continue
                if nouveau:
                    (sauvegarde / n).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(cible, sauvegarde / n)
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, cible)
            touches += 1
        for n in retires:
            if Path(n).name != ".env" and (d / n).is_file():
                (d / n).unlink()
                touches += 1
        _etat(d).write_text(json.dumps({"projet": str(projet), "fichiers": maintenant}), encoding="utf-8")
        erreur = ""
        return touches


def detacher(dest: Path) -> None:
    with _verrou:
        _etat(dest).unlink(missing_ok=True)


def surveiller(dossier, manage, apres, signaler, periode: float = 3.0) -> None:
    """Un seul fil : suit le projet lié ; `apres()` est appelé quand l'installation a changé."""
    global _fil
    if _fil is not None:
        return

    def boucle():
        global erreur
        precedent = None
        while True:
            time.sleep(periode)
            try:
                dest = dossier()
                etat = lire(dest)
                if not etat.get("projet"):
                    continue
                vu = _fichiers(_racine(Path(etat["projet"]), manage))
                stable, precedent = vu == precedent, vu     # attendre la fin d'un enregistrement ou d'un dépôt de fichiers
                if stable and synchroniser(dest, manage):
                    apres()
            except Exception as e:  # noqa: BLE001 : projet déplacé, fichier illisible… le suivi continue
                if str(e) != erreur:
                    erreur = str(e)
                    signaler(erreur)

    _fil = threading.Thread(target=boucle, daemon=True)
    _fil.start()
