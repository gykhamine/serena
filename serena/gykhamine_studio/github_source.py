"""github_source — récupérer un dépôt GitHub (ou GitLab) pour y installer un plugin ou une extension Serena (module pur, sans GTK).

Adresses acceptées : https://github.com/<qui>/<dépôt>, …/tree/<branche>/<sous/dossier>, …/blob/<branche>/<fichier>, <adresse>.git,
git@github.com:<qui>/<dépôt>.git, github.com/<qui>/<dépôt> et le raccourci <qui>/<dépôt>.

Deux façons de récupérer, toujours tentées dans cet ordre (avec ET sans git) :
  1. git présent  -> `git clone --depth 1` (dépôts privés compris : mêmes identifiants que le dialogue « Cloner ») ;
  2. git absent ou en échec -> archive ZIP du dépôt (GitHub : codeload, GitLab : /-/archive/), sans aucune dépendance système.
Avec Tor : git passe par le SOCKS Tor système s'il répond, sinon l'archive est téléchargée par curl (remote_fetch.py).
Tous les dossiers manquants (dossier de destination, parents, dossier temporaire) sont créés automatiquement.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from . import remote_fetch
from .i18n import t, tf

K = "github_source.py:"
_ZIP_HOSTS = ("github.com", "gitlab.com")


@dataclass
class Spec:
    host: str
    owner: str
    repo: str
    ref: str = ""            # branche, étiquette ou commit ; vide = branche par défaut du dépôt
    subdir: str = ""         # dossier (ou fichier) à l'intérieur du dépôt
    is_file: bool = False    # adresse « blob » : subdir est un fichier
    clone_url: str = ""
    zip_url: str | None = None


def ensure_dir(path) -> Path:
    """Crée le dossier (et ses parents) s'il manque ; le renvoie."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def parse(text: str) -> Spec:
    """Adresse ou raccourci -> Spec. ValueError (message i18n) si ce n'est pas une adresse de dépôt."""
    s = (text or "").strip()
    if not s:
        raise ValueError(t(K + "vide"))
    original, host, path = s, "", ""
    m = re.fullmatch(r"git@([^:/\s]+):(.+)", s)
    if m:
        host, path = m.group(1).lower(), m.group(2)
        original = ""
    elif "://" in s:
        u = urlsplit(s)
        host, path = (u.hostname or "").lower(), u.path
    elif re.fullmatch(r"[\w.-]+/[\w.-]+", s) and "." not in s.split("/")[0]:
        host, path, original = "github.com", s, ""
    else:
        first, _, rest = s.partition("/")
        if "." in first and rest:
            host, path, original = first.lower(), rest, ""
    host = host[4:] if host.startswith("www.") else host
    parts = [p for p in path.strip("/").split("/") if p]
    if len(parts) == 1 and original.rstrip("/").endswith(".git"):   # serveur Git simple : dépôt à la racine (https://serveur/outil.git)
        return Spec(host, "", parts[0][:-4], clone_url=original.rstrip("/"))
    if not host or len(parts) < 2:
        raise ValueError(tf(K + "adresse", s))
    marker = next((i for i, p in enumerate(parts) if p in ("tree", "blob", "-")), None) if host != "github.com" else (2 if len(parts) > 2 and parts[2] in ("tree", "blob") else None)
    base, rest = (parts[:marker], parts[marker:]) if marker is not None else (parts, [])
    if len(base) < 2:
        raise ValueError(tf(K + "adresse", s))
    owner, repo = "/".join(base[:-1]), re.sub(r"\.git$", "", base[-1])
    if rest and rest[0] == "-":
        rest = rest[1:]
    ref = subdir = ""
    is_file = False
    if len(rest) >= 2 and rest[0] in ("tree", "blob"):
        is_file, ref, subdir = rest[0] == "blob", rest[1], "/".join(rest[2:])
    clone_url = original.rstrip("/") if original and not rest else f"https://{host}/{owner}/{repo}.git"
    zip_url = None
    if host == "github.com":
        zip_url = f"https://codeload.github.com/{owner}/{repo}/zip/{ref or 'HEAD'}"
    elif host == "gitlab.com":
        zip_url = f"https://gitlab.com/{owner}/{repo}/-/archive/{ref or 'HEAD'}/{repo}.zip"
    return Spec(host, owner, repo, ref, subdir, is_file, clone_url, zip_url)


def looks_like_repo(text: str) -> bool:
    try:
        parse(text)
        return True
    except ValueError:
        return False


@dataclass
class Fetched:
    stage: Path     # dossier temporaire à supprimer quand l'installation est finie (cleanup)
    path: Path      # dépôt (ou sous-dossier / fichier demandé) prêt à installer
    spec: Spec

    def cleanup(self) -> None:
        shutil.rmtree(self.stage, ignore_errors=True)


def _git_env(git: str, ask: bool) -> dict:
    try:
        from . import git_support
        return git_support.clone_env(git, ask)
    except Exception:
        env = dict(os.environ)
        if not ask:
            env["GIT_TERMINAL_PROMPT"] = "0"
        return env


def _git_clone(spec: Spec, dest: Path, via_tor: bool, ask: bool, timeout: int = 300) -> None:
    """git clone --depth 1. RuntimeError (message de git ou explication) en cas d'échec."""
    git = shutil.which("git")
    if not git:
        raise RuntimeError(t(K + "sans_git"))
    cmd = [git]
    env = _git_env(git, ask)
    if via_tor:
        args, env = remote_fetch.git_tor(git, spec.clone_url, env)   # RuntimeError claire, jamais de repli hors Tor
        cmd += args
    cmd += ["clone", "--depth", "1"] + (["--branch", spec.ref] if spec.ref else []) + [spec.clone_url, str(dest)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(t(K + "delai")) from e
    if r.returncode != 0:
        shutil.rmtree(dest, ignore_errors=True)
        raise RuntimeError((r.stderr or r.stdout or "").strip() or t(K + "git_echec"))


def _zip_fetch(spec: Spec, stage: Path, via_tor: bool) -> Path:
    """Archive ZIP du dépôt -> stage/<dépôt>/ (le dossier racine unique « <dépôt>-<branche> » est renommé)."""
    if not spec.zip_url:
        raise RuntimeError(tf(K + "zip_non_gere", spec.host))
    zp = stage / f".__{spec.repo}.zip"
    (remote_fetch.download_file_via_torpy if via_tor else remote_fetch.download_file_plain)(spec.zip_url, zp)
    tmp = remote_fetch.extract_zip_to_temp(zp, stage, "repo")
    zp.unlink(missing_ok=True)
    kids = [p for p in tmp.iterdir()]
    root = kids[0] if len(kids) == 1 and kids[0].is_dir() else tmp
    dest = stage / spec.repo
    shutil.move(str(root), str(dest))
    shutil.rmtree(tmp, ignore_errors=True)
    return dest


def fetch(text_or_spec, dest_parent, via_tor: bool = False, ask_credentials: bool = True) -> Fetched:
    """Récupère le dépôt sous dest_parent (créé s'il manque). L'appelant installe depuis Fetched.path puis appelle cleanup().
    Lève ValueError (adresse), FileNotFoundError (sous-dossier absent) ou RuntimeError (téléchargement impossible)."""
    spec = text_or_spec if isinstance(text_or_spec, Spec) else parse(text_or_spec)
    stage = ensure_dir(Path(dest_parent)) / f".__github_{int(time.time() * 1000)}"
    ensure_dir(stage)
    try:
        root, git_err = None, ""
        clone_dir = stage / spec.repo
        try:
            _git_clone(spec, clone_dir, via_tor, ask_credentials)
            root = clone_dir
        except RuntimeError as e:
            git_err = str(e)
        if root is None:
            try:
                root = _zip_fetch(spec, stage, via_tor)
            except Exception as e:   # noqa: BLE001 — message remonté tel quel
                raise RuntimeError(tf(K + "deux_echecs", git_err, e) if git_err else str(e)) from e
        shutil.rmtree(root / ".git", ignore_errors=True)
        path = root
        if spec.subdir:
            path = (root / spec.subdir).resolve()
            if not path.is_relative_to(root.resolve()) or not path.exists():
                raise FileNotFoundError(tf(K + "sous_dossier", spec.subdir))
        return Fetched(stage, path, spec)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
