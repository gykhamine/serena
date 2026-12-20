"""venv_projet.py — environnement virtuel du projet (module pur, sans GTK).

Principe : le venv n'est PAS un environnement isolé qui remplace celui du système, il l'ÉTEND (`--system-site-packages`) : tout ce que le
système fournit déjà reste visible, et on n'installe dans le venv que ce qui n'existe pas encore (pip saute ce qui est déjà satisfait).
Le venv vit dans le projet : <projet>/<venv_name> (réglage « venv_name », « venv » par défaut).

Un venv COMPLET (pyvenv.cfg + interpréteur) est l'interpréteur de tout ce que Serena lance pour le projet (commandes Django, gunicorn, uvicorn,
exécution d'un fichier Python) ; sinon on retombe sur l'interpréteur de Serena, comme avant. Un venv créé jadis sans l'extension du système
(include-system-site-packages = false) est réparé à l'usage : la ligne de pyvenv.cfg est simplement passée à true."""
from __future__ import annotations

import importlib.util
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

NOM_DEFAUT = "venv"


def dossier_venv(root, cfg) -> Path:
    """<projet>/<venv_name> (un nom vide, « . », « .. » ou contenant un séparateur retombe sur « venv » : jamais le projet lui-même ni un dossier extérieur)."""
    nom = ((cfg or {}).get("venv_name") or "").strip()
    if not nom or nom in (".", "..") or re.search(r"[/\\\x00]", nom):   # un seul composant : ni « . », ni « .. », ni chemin (sinon suppression/création hors venv ou dans le projet lui-même)
        nom = NOM_DEFAUT
    return Path(root) / nom


def python_venv(venv: Path):
    """Interpréteur du venv (Linux/macOS ou Windows), ou None."""
    for rel in ("bin/python", "Scripts/python.exe"):
        p = Path(venv) / rel
        if p.exists():
            return p
    return None


def est_complet(venv: Path) -> bool:
    """Vrai si le dossier contient un environnement virtuel utilisable (pyvenv.cfg + interpréteur)."""
    return (Path(venv) / "pyvenv.cfg").is_file() and python_venv(venv) is not None


def pip_venv(venv: Path):
    for rel in ("bin/pip", "Scripts/pip.exe"):
        p = Path(venv) / rel
        if p.exists():
            return p
    return None


def python_base() -> str:
    """Interpréteur qui crée les venv : celui de Serena, sauf gscode compilé (Nuitka) où sys.executable relancerait gscode lui-même."""
    return sys.executable if "__compiled__" not in globals() else (shutil.which("python3") or sys.executable)


def etendre_systeme(venv: Path) -> bool:
    """Passe include-system-site-packages à true dans pyvenv.cfg. Vrai si le fichier a été modifié ; jamais d'exception."""
    cfg = Path(venv) / "pyvenv.cfg"
    try:
        texte = cfg.read_text(encoding="utf-8")
        nouveau, n = re.subn(r"(?im)^(include-system-site-packages\s*=\s*)false\s*$", r"\1true", texte)
        if n == 0 and not re.search(r"(?im)^include-system-site-packages\s*=", texte):
            nouveau = texte.rstrip("\n") + "\ninclude-system-site-packages = true\n"
        elif n == 0:
            return False
        cfg.write_text(nouveau, encoding="utf-8")
        return True
    except OSError:
        return False


def venv_pret(root, cfg):
    """Dossier du venv du projet s'il est complet (et étendu au système), sinon None."""
    if not root:
        return None
    v = dossier_venv(root, cfg)
    if not est_complet(v):
        return None
    etendre_systeme(v)
    return v


def python_projet(root, cfg) -> str:
    """Interpréteur du projet : celui du venv s'il est complet, sinon celui de Serena."""
    v = venv_pret(root, cfg)
    return str(python_venv(v)) if v else python_base()


def outil_projet(root, cfg, nom: str) -> list:
    """Commande d'un outil Python (gunicorn, uvicorn…) : son exécutable dans le venv s'il y est, sinon `python -m <nom>` du venv (l'outil du système
    y reste importable), sinon le nom seul (PATH, comme avant l'existence du venv)."""
    v = venv_pret(root, cfg)
    if not v:
        return [nom]
    for rel in (f"bin/{nom}", f"Scripts/{nom}.exe"):
        if (v / rel).exists():
            return [str(v / rel)]
    return [str(python_venv(v)), "-m", nom]


def outil_disponible(root, cfg, nom: str) -> bool:
    """L'outil est-il utilisable pour ce projet ? (dans le venv, importable par lui, ou sur le PATH)"""
    v = venv_pret(root, cfg)
    if not v:
        return shutil.which(nom) is not None
    if any((v / rel).exists() for rel in (f"bin/{nom}", f"Scripts/{nom}.exe")):
        return True
    try:
        r = subprocess.run([str(python_venv(v)), "-c", "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec(sys.argv[1]) else 1)", nom],
                           capture_output=True, timeout=30)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return shutil.which(nom) is not None


def commande_creation(py: str, venv: Path, *extra: str) -> list:
    """python -m venv --system-site-packages [extra…] <venv> : le venv étend l'environnement du système."""
    return [py, "-m", "venv", "--system-site-packages", *extra, str(venv)]


def commande_installation(venv: Path, paquets: str) -> str:
    """Ligne de shell `<python du venv> -m pip install <paquets>` : chemins et arguments protégés (espaces, `>=`, `;`, `<`…)."""
    py = python_venv(venv)
    try:
        args = shlex.split(paquets)
    except ValueError:
        args = paquets.split()
    return " ".join(shlex.quote(x) for x in [str(py), "-m", "pip", "install", *args])


def commande_activation(venv: Path) -> str:
    """Shell interactif où le venv est activé. Le .bashrc de l'utilisateur est lu d'abord (--init-file l'aurait remplacé), puis `activate` ;
    le fichier d'amorçage temporaire se supprime lui-même."""
    fd, rc = tempfile.mkstemp(prefix="gs_venv_", suffix=".sh")
    with open(fd, "w", encoding="utf-8") as f:
        f.write(f'[ -f ~/.bashrc ] && . ~/.bashrc\n. {shlex.quote(str(Path(venv) / "bin" / "activate"))}\nrm -f -- {shlex.quote(rc)}\n')
    return f"bash --rcfile {shlex.quote(rc)}"
