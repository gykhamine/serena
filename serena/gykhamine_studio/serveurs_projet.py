"""serveurs_projet — retrouve et arrête les serveurs d'UN projet (runserver, Gunicorn, Uvicorn, Daphne), quel que soit leur lanceur.
Lecture de /proc : un serveur appartient au projet si son dossier courant est dans celui du projet. Tests : tests/test_serveurs_projet.py
"""
from __future__ import annotations

import os
import signal
import time
from pathlib import Path

_OUTILS = ("gunicorn", "uvicorn", "daphne")


def _genre(argv: list) -> str:
    if argv and argv[0].startswith("gunicorn: master"):   # titre posé par setproctitle
        return "gunicorn"
    if "runserver" in argv and any(a.endswith("manage.py") for a in argv):
        return "runserver"
    tete = [os.path.basename(a) for a in argv[:3] if a != "-m"]
    return next((o for o in _OUTILS if o in tete[:2]), "")


def _ppid(pid: int) -> int:
    try:
        return int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
    except (OSError, ValueError, IndexError):
        return 0


def _pids():
    return (int(n) for n in os.listdir("/proc") if n.isdigit())


COMMANDES_DJANGO = ("makemigrations", "migrate", "collectstatic")


def manage_py(racine) -> Path | None:
    """manage.py du projet : à la racine, sinon un dossier plus bas ; None si ce n'est pas un projet Django."""
    racine = Path(racine)
    direct = racine / "manage.py"
    return direct if direct.is_file() else next((p for p in sorted(racine.glob("*/manage.py")) if p.is_file()), None)


def detecter(racine) -> list[dict]:
    """[{pid, genre, argv, cwd, env}] : un par serveur (le processus de tête, pas ses enfants)."""
    racine, trouves = Path(racine).resolve(), {}
    for pid in _pids():
        try:
            argv = [a for a in Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="surrogateescape").split("\0") if a]
            genre = _genre(argv)
            if not genre or pid == os.getpid():
                continue
            cwd = Path(os.readlink(f"/proc/{pid}/cwd"))
            if not cwd.is_relative_to(racine):
                continue
            brut = Path(f"/proc/{pid}/environ").read_bytes().decode(errors="surrogateescape")
        except OSError:   # processus fini ou d'un autre utilisateur
            continue
        trouves[pid] = {"pid": pid, "genre": genre, "argv": argv, "cwd": str(cwd),
                        "env": dict(v.split("=", 1) for v in brut.split("\0") if "=" in v)}
    return [s for pid, s in trouves.items() if _ppid(pid) not in trouves]


def _vivant(pid: int) -> bool:
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, IndexError):
        return False


def arreter(pid: int, attente: float = 5) -> None:
    """Arrête ce processus et ses descendants seulement (jamais le groupe entier), SIGKILL s'ils résistent."""
    arbre = [pid]
    parents = {p: _ppid(p) for p in _pids()}
    for p in arbre:
        arbre += [e for e, parent in parents.items() if parent == p]
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for p in arbre:
            if _vivant(p):
                os.kill(p, sig)
        fin = time.time() + attente
        while time.time() < fin and any(map(_vivant, arbre)):
            time.sleep(0.1)
