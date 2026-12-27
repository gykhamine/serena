#!/usr/bin/env python3
"""git_server — serveur Git local qui se comporte comme GitHub (module autonome : bibliothèque standard + git, ni GTK ni import du projet).

Ce que fait le serveur (un seul processus, lancé par le Control Panel ou à la main : `python3 git_server.py serve --root DOSSIER`) :
  • Git « smart HTTP » réel (clone, fetch, pull, push) en déléguant à `git http-backend` : n'importe quel client git du réseau s'en sert.
  • Comptes (mot de passe PBKDF2), jetons d'accès personnels (stockés hachés), dépôts publics ou privés, collaborateurs (read / write / admin).
  • SSH : le sshd du système sert le transport ; chaque clé publique d'un compte est inscrite dans ~/.ssh/authorized_keys avec une commande forcée
    (`ssh-shell`) qui ne lance que git-upload-pack / git-receive-pack après contrôle des droits. Clone : ssh://<utilisateur système>@hôte/<proprio>/<dépôt>.git
  • Pull requests minimales : ouvrir, lister, voir commits et diff, fusionner (sans copie de travail) ou fermer, entre deux branches du même dépôt.
  • API REST compatible GitHub (/api/v3) et Gitea (/api/v1) : créer / lire / modifier / supprimer un dépôt, branches, commits, contenus,
    collaborateurs, jetons. Le dialogue « Créer le dépôt distant » du Control Panel fonctionne donc tel quel avec ce serveur.
  • Interface web : liste des dépôts, navigation dans les fichiers, README, historique, commits, réglages du dépôt, jetons du compte.

Tous les textes de l'interface web viennent des JSON de langue (i18n_defaults/<langue>.json, clés « git_server.py:… »), langue choisie par le
navigateur (Accept-Language) puis par --lang. Les données vivent dans <root>/data.json (comptes, métadonnées) et <root>/repos/<proprio>/<nom>.git.
Le serveur relit data.json à chaque requête : le Control Panel peut créer comptes et dépôts pendant qu'il tourne."""
from __future__ import annotations

if not __package__:
    import importlib, os, sys
    _ici = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.dirname(_ici))
    __package__ = os.path.basename(_ici)
    importlib.import_module(__package__)
from .i18n import t, tf
import argparse
import base64
import contextlib
import hashlib
import hmac
import html
import json
import os
import re
import getpass
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import fcntl
except ImportError:  # pas de verrou inter-processus hors Unix
    fcntl = None

NAME_RE = re.compile(r"[A-Za-z0-9_.-]{1,39}")
REPO_RE = re.compile(r"[A-Za-z0-9_.-]{1,100}")
REF_RE = re.compile(r"[A-Za-z0-9._/@+~^-]{1,200}")
RESERVED = {"api", "login", "logout", "new", "settings", "static", "assets", "explore", "raw", "favicon.ico"}
LEVELS = {"read": 1, "write": 2, "admin": 3}
DEFAULT_PORT = 3000
KEY_RE = re.compile(r"(ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp(?:256|384|521)|sk-ssh-ed25519@openssh\.com|sk-ecdsa-sha2-nistp256@openssh\.com) ([A-Za-z0-9+/=]{20,2000})(?: .*)?")
AK_BEGIN, AK_END = "# BEGIN gscode-git", "# END gscode-git"
PBKDF2_ROUNDS = 120_000
MAX_BLOB_VIEW = 1_000_000
_TLOCK = threading.RLock()
_I18N_DIR = Path(__file__).resolve().parent / "i18n_defaults"
_PFX = "git_server.py:"


# ───────────────────────────── i18n ─────────────────────────────
_cats: dict = {}


def _catalog(lang):
    if lang not in _cats:
        try:
            _cats[lang] = json.loads((_I18N_DIR / f"{lang}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _cats[lang] = {}
    return _cats[lang]


def languages():
    return sorted(p.stem for p in _I18N_DIR.glob("*.json")) if _I18N_DIR.is_dir() else []


# copie aussi en HTTP (pas de navigator.clipboard hors HTTPS), puis active « Coller »
_COPIER_NOM = ("function copierNom(b){const z=document.createElement('textarea');z.value=b.dataset.nom;document.body.append(z);"
               "z.select();document.execCommand('copy');z.remove();b.nextElementSibling.disabled=false}")


def tr(lang, key, *args):
    """Texte de `key` dans `lang`, sinon en français, sinon la clé elle-même (jamais d'exception)."""
    s = _catalog(lang).get(_PFX + key) or _catalog("fr").get(_PFX + key) or key
    if args:
        try:
            return s.format(*args)
        except (IndexError, KeyError, ValueError):
            return s
    return s


def pick_language(accept, default="fr"):
    """Première langue de l'en-tête Accept-Language qui existe dans i18n_defaults/, sinon `default`."""
    have = set(languages())
    for part in (accept or "").split(","):
        code = part.split(";")[0].strip().lower()
        for c in (code, code.split("-")[0]):
            if c in have:
                return c
    return default if default in have or not have else "fr"


# ───────────────────────────── données ─────────────────────────────
def _hash_pw(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ROUNDS).hex()


def _hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _genv():
    env = dict(os.environ)
    env.update({"GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1"})
    env.setdefault("HOME", str(Path.home()))
    return env


def git(path, *args, timeout=30, stdin=None):
    """(code, sortie en octets) d'une commande git dans le dépôt nu `path`."""
    try:
        r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, timeout=timeout, env=_genv(), input=stdin)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 127, b""


def _self_command():
    """Commande qui relance ce module (script .py, ou module compilé importé par le paquet)."""
    f = Path(__file__).resolve()
    if f.suffix == ".py":
        return [sys.executable, str(f)]
    code = f"import sys; sys.path.insert(0, {str(f.parent.parent)!r}); import importlib; sys.exit(importlib.import_module({f.parent.name + '.git_server'!r}).main(sys.argv[1:]))"
    return [sys.executable, "-c", code]


def ssh_shell(store, user):
    """Commande forcée de SSH : n'accepte que git-upload-pack / git-receive-pack sur un dépôt du serveur, après contrôle des droits du compte."""
    def refuse(msg):
        print("gscode-git: " + msg, file=sys.stderr)
        return 1
    try:
        argv = shlex.split(os.environ.get("SSH_ORIGINAL_COMMAND", ""))
    except ValueError:
        return refuse("commande invalide")
    if len(argv) == 3 and argv[0] == "git":
        argv = ["git-" + argv[1], argv[2]]
    if len(argv) != 2 or argv[0] not in ("git-upload-pack", "git-receive-pack"):
        return refuse("seules les commandes git sont autorisées")
    parts = argv[1].strip().lstrip("~").strip("/").removesuffix(".git").split("/")
    if len(parts) != 2 or not NAME_RE.fullmatch(parts[0]) or not REPO_RE.fullmatch(parts[1]):
        return refuse("dépôt invalide")
    key = "/".join(parts)
    if not store.repo(key) or not store.can(user, key, "write" if argv[0] == "git-receive-pack" else "read"):
        return refuse("dépôt introuvable ou accès refusé")
    env = _genv()
    env.update({"GIT_COMMITTER_NAME": user, "GIT_COMMITTER_EMAIL": f"{user}@localhost", "REMOTE_USER": user})
    os.execvpe("git", ["git", argv[0][4:], str(store.path(key))], env)


def pr_merge_git(path, base, head, user, title, squash=False):
    """(erreur ou \"\") : fusionne `head` dans `base` sans copie de travail (avance rapide si possible, sinon commit de fusion via merge-tree)."""
    b, h = resolve(path, base), resolve(path, head)
    if not b or not h:
        return "branch"
    if git(path, "merge-base", "--is-ancestor", h, b)[0] == 0:
        return ""
    if not squash and git(path, "merge-base", "--is-ancestor", b, h)[0] == 0:
        new = h
    else:
        code, out = git(path, "merge-tree", "--write-tree", b, h, timeout=60)
        if code != 0 or not out.split():
            return "conflict"
        env = {**_genv(), "GIT_AUTHOR_NAME": user, "GIT_AUTHOR_EMAIL": f"{user}@localhost", "GIT_COMMITTER_NAME": user, "GIT_COMMITTER_EMAIL": f"{user}@localhost"}
        try:
            r = subprocess.run(["git", "-C", str(path), "commit-tree", out.split()[0].decode(), "-p", b, *([] if squash else ["-p", h]), "-m", title], capture_output=True, env=env, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            return "conflict"
        if r.returncode != 0:
            return "conflict"
        new = r.stdout.decode().strip()
    return "" if git(path, "update-ref", f"refs/heads/{base}", new, b)[0] == 0 else "conflict"


def pr_compare(path, base, head):
    """(commits « sha sujet », diff) de base...head."""
    c, out = git(path, "log", "--format=%h %s", f"{resolve(path, base)}..{resolve(path, head)}", timeout=30)
    d, df = git(path, "diff", "--no-color", "--stat", "--patch", f"{resolve(path, base)}...{resolve(path, head)}", timeout=60)
    return (out.decode("utf-8", "replace").splitlines() if c == 0 else []), (df[:500_000].decode("utf-8", "replace") if d == 0 else "")


class Store:
    """Comptes, jetons, dépôts et droits. Chaque lecture relit data.json ; chaque écriture est atomique et verrouillée (fil + processus)."""

    def __init__(self, root):
        self.root = Path(root)
        self.repos_dir = self.root / "repos"
        self.file = self.root / "data.json"
        self.repos_dir.mkdir(parents=True, exist_ok=True)

    @contextlib.contextmanager
    def _lock(self):
        with _TLOCK:
            fh = None
            if fcntl:
                fh = open(self.root / ".lock", "a")
                fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                if fh:
                    fcntl.flock(fh, fcntl.LOCK_UN)
                    fh.close()

    def load(self):
        try:
            d = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        if not isinstance(d, dict):
            d = {}
        d.setdefault("users", {})
        d.setdefault("repos", {})
        return d

    def _save(self, d):
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.file)

    def _mutate(self, fn):
        with self._lock():
            d = self.load()
            r = fn(d)
            self._save(d)
            return r

    # ── comptes ──
    def add_user(self, name, password, admin=False):
        """ValueError("name" | "password" | "exists")."""
        name = (name or "").strip()
        if not NAME_RE.fullmatch(name) or name.lower() in RESERVED or name in (".", "..") or name.endswith(".git"):
            raise ValueError("name")
        if len(password or "") < 8:
            raise ValueError("password")

        def go(d):
            if any(u.lower() == name.lower() for u in d["users"]):
                raise ValueError("exists")
            salt = secrets.token_hex(16)
            d["users"][name] = {"salt": salt, "hash": _hash_pw(password, salt), "admin": bool(admin), "tokens": [], "created": int(time.time())}
        self._mutate(go)
        (self.repos_dir / name).mkdir(parents=True, exist_ok=True)

    def set_password(self, name, password):
        if len(password or "") < 8:
            raise ValueError("password")

        def go(d):
            u = d["users"].get(name)
            if not u:
                raise ValueError("name")
            u["salt"] = secrets.token_hex(16)
            u["hash"] = _hash_pw(password, u["salt"])
        self._mutate(go)

    def delete_user(self, name):
        """ValueError("name" | "has_repos" | "last_admin")."""
        def go(d):
            if name not in d["users"]:
                raise ValueError("name")
            if any(k.split("/")[0] == name for k in d["repos"]):
                raise ValueError("has_repos")
            if d["users"][name]["admin"] and sum(1 for u in d["users"].values() if u["admin"]) == 1:
                raise ValueError("last_admin")
            del d["users"][name]
            for r in d["repos"].values():
                r["collaborators"].pop(name, None)
        self._mutate(go)

    def users(self):
        return [(n, bool(u["admin"])) for n, u in sorted(self.load()["users"].items())]

    def is_admin(self, name):
        u = self.load()["users"].get(name or "")
        return bool(u and u["admin"])

    def check(self, name, secret):
        """Nom du compte si (nom, mot de passe ou jeton) est valide, sinon None."""
        u = self.load()["users"].get(name or "")
        if not u or not secret:
            return None
        if hmac.compare_digest(_hash_pw(secret, u["salt"]), u["hash"]):
            return name
        h = _hash_token(secret)
        return name if any(hmac.compare_digest(h, t["hash"]) for t in u["tokens"]) else None

    def user_by_token(self, token):
        h = _hash_token(token or "")
        for n, u in self.load()["users"].items():
            if any(hmac.compare_digest(h, t["hash"]) for t in u["tokens"]):
                return n
        return None

    def new_token(self, user, label=""):
        """Jeton en clair (montré UNE fois ; seul son haché est gardé) et son identifiant."""
        token = "gsc_" + secrets.token_urlsafe(27)
        tid = secrets.token_hex(4)

        def go(d):
            u = d["users"].get(user)
            if not u:
                raise ValueError("name")
            u["tokens"].append({"id": tid, "label": (label or "").strip()[:60], "hash": _hash_token(token), "created": int(time.time())})
        self._mutate(go)
        return token, tid

    def tokens(self, user):
        return [{k: t[k] for k in ("id", "label", "created")} for t in self.load()["users"].get(user, {}).get("tokens", [])]

    def revoke_token(self, user, tid):
        def go(d):
            u = d["users"].get(user)
            if u:
                u["tokens"] = [t for t in u["tokens"] if t["id"] != tid]
        self._mutate(go)


    # ── clés SSH (le SSH du système sert le transport ; chaque clé est liée à un compte par une commande forcée) ──
    def add_key(self, user, pubkey, label=""):
        """Identifiant de la clé. ValueError(\"key\" | \"exists\" | \"name\")."""
        m = KEY_RE.fullmatch((pubkey or "").strip())
        if not m or "\n" in pubkey.strip():
            raise ValueError("key")
        kid, blob = secrets.token_hex(4), f"{m.group(1)} {m.group(2)}"

        def go(d):
            u = d["users"].get(user)
            if not u:
                raise ValueError("name")
            if any(k["key"] == blob for x in d["users"].values() for k in x.get("ssh_keys", [])):
                raise ValueError("exists")
            u.setdefault("ssh_keys", []).append({"id": kid, "label": (label or "").strip()[:60] or (pubkey.split(" ", 2) + ["", ""])[2][:60], "key": blob, "created": int(time.time())})
        self._mutate(go)
        self.sync_authorized_keys()
        return kid

    def keys(self, user):
        return [{k: x[k] for k in ("id", "label", "created")} for x in self.load()["users"].get(user, {}).get("ssh_keys", [])]

    def del_key(self, user, kid):
        def go(d):
            u = d["users"].get(user)
            if u:
                u["ssh_keys"] = [x for x in u.get("ssh_keys", []) if x["id"] != kid]
        self._mutate(go)
        self.sync_authorized_keys()

    def sync_authorized_keys(self, target=None):
        """Réécrit le bloc géré de ~/.ssh/authorized_keys (le reste du fichier est conservé tel quel). Chaque clé ne peut lancer QUE `ssh-shell <compte>`."""
        target = Path(target or os.environ.get("GSCODE_AUTHORIZED_KEYS") or Path.home() / ".ssh" / "authorized_keys")
        lines = []
        for name, u in sorted(self.load()["users"].items()):
            cmd = " ".join(shlex.quote(c) for c in _self_command() + ["ssh-shell", "--root", str(self.root), name]).replace("\\", "\\\\").replace('"', '\\"')
            lines += [f'command="{cmd}",no-port-forwarding,no-X11-forwarding,no-agent-forwarding,no-pty {k["key"]} gscode-{name}-{k["id"]}' for k in u.get("ssh_keys", [])]
        with self._lock():
            try:
                old = target.read_text(encoding="utf-8").splitlines()
            except OSError:
                old = []
            keep, skip = [], False
            for ln in old:
                if ln.strip() == AK_BEGIN:
                    skip = True
                elif ln.strip() == AK_END:
                    skip = False
                elif not skip:
                    keep.append(ln)
            if not lines and not any(ln.strip() == AK_BEGIN for ln in old):
                return
            new = keep + ([AK_BEGIN] + lines + [AK_END] if lines else [])
            target.parent.mkdir(parents=True, exist_ok=True)
            os.chmod(target.parent, 0o700) if target.parent.name == ".ssh" else None
            tmp = target.with_name(target.name + ".gscode.tmp")
            tmp.write_text("\n".join(new) + "\n", encoding="utf-8")
            os.chmod(tmp, 0o600)
            os.replace(tmp, target)

    # ── pull requests (fusion d'une branche dans une autre du même dépôt) ──
    def pulls(self, key):
        return list((self.repo(key) or {}).get("pulls", []))

    def pull(self, key, n):
        return next((x for x in self.pulls(key) if x["number"] == n), None)

    def pr_new(self, key, user, title, head, base, body=""):
        """Numéro. ValueError(\"title\" | \"branch\" | \"same\" | \"exists\")."""
        title = (title or "").strip()[:200]
        if not title:
            raise ValueError("title")
        br = branches(self.path(key))
        if head not in br or base not in br:
            raise ValueError("branch")
        if head == base:
            raise ValueError("same")

        def go(d):
            ps = d["repos"][key].setdefault("pulls", [])
            if any(x["state"] == "open" and x["head"] == head and x["base"] == base for x in ps):
                raise ValueError("exists")
            n = max([x["number"] for x in ps] + [0]) + 1
            ps.append({"number": n, "title": title, "body": (body or "")[:5000], "head": head, "base": base, "author": user, "state": "open", "created": int(time.time())})
            return n
        return self._mutate(go)

    def pr_set(self, key, n, state, by=""):
        def go(d):
            for x in d["repos"][key].get("pulls", []):
                if x["number"] == n and x["state"] == "open":
                    x["state"] = state
                    if by:
                        x["closed_by"] = by
        self._mutate(go)

    def pr_merge(self, key, n, user, squash=False):
        """ValueError(\"missing\" | \"closed\" | \"branch\" | \"conflict\")."""
        pr = self.pull(key, n)
        if not pr:
            raise ValueError("missing")
        if pr["state"] != "open":
            raise ValueError("closed")
        e = pr_merge_git(self.path(key), pr["base"], pr["head"], user, f"{pr['title']} (#{n})" if squash else f"Merge #{n}: {pr['title']}", squash)
        if e:
            raise ValueError(e)
        self.pr_set(key, n, "merged", user)

    # ── dépôts ──
    def path(self, key):
        o, n = key.split("/", 1)
        return self.repos_dir / o / (n + ".git")

    def repo(self, key):
        return self.load()["repos"].get(key)

    def create_repo(self, owner, name, private=True, description=""):
        """ValueError("owner" | "name" | "exists" | "git")."""
        name = (name or "").strip()
        if not REPO_RE.fullmatch(name) or name in (".", "..") or name.endswith(".git"):
            raise ValueError("name")
        key = f"{owner}/{name}"

        def go(d):
            if owner not in d["users"]:
                raise ValueError("owner")
            if any(k.lower() == key.lower() for k in d["repos"]):
                raise ValueError("exists")
            p = self.path(key)
            p.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(p)], capture_output=True, env=_genv())
            if r.returncode:
                raise ValueError("git")
            for k, v in (("http.receivepack", "true"), ("receive.denyDeleteCurrent", "ignore"), ("gc.auto", "256")):
                git(p, "config", k, v)
            d["repos"][key] = {"private": bool(private), "description": (description or "").strip()[:300], "default_branch": "main",
                               "collaborators": {}, "created": int(time.time())}
        self._mutate(go)
        return key

    def delete_repo(self, key):
        def go(d):
            if key not in d["repos"]:
                raise ValueError("name")
            del d["repos"][key]
        self._mutate(go)
        shutil.rmtree(self.path(key), ignore_errors=True)

    def update_repo(self, key, **fields):
        def go(d):
            r = d["repos"].get(key)
            if not r:
                raise ValueError("name")
            if "private" in fields and fields["private"] is not None:
                r["private"] = bool(fields["private"])
            if "description" in fields and fields["description"] is not None:
                r["description"] = str(fields["description"]).strip()[:300]
            if fields.get("default_branch"):
                b = str(fields["default_branch"])
                if not REF_RE.fullmatch(b) or b.startswith("-"):
                    raise ValueError("branch")
                r["default_branch"] = b
                git(self.path(key), "symbolic-ref", "HEAD", "refs/heads/" + b)
        self._mutate(go)

    def set_collab(self, key, user, level):
        """level None = retirer. ValueError("name" | "level" | "is_owner")."""
        def go(d):
            r = d["repos"].get(key)
            if not r or user not in d["users"]:
                raise ValueError("name")
            if user == key.split("/")[0]:
                raise ValueError("is_owner")
            if level is None:
                r["collaborators"].pop(user, None)
            elif level in LEVELS:
                r["collaborators"][user] = level
            else:
                raise ValueError("level")
        self._mutate(go)

    def level(self, viewer, key):
        """0 aucun droit, 1 lecture, 2 écriture, 3 administration."""
        d = self.load()
        r = d["repos"].get(key)
        if not r:
            return 0
        if viewer and (key.split("/")[0] == viewer or (d["users"].get(viewer) or {}).get("admin")):
            return 3
        lv = LEVELS.get(r["collaborators"].get(viewer or "", ""), 0)
        return max(lv, 1 if not r["private"] else 0)

    def can(self, viewer, key, need):
        return self.level(viewer, key) >= LEVELS[need]

    def visible_repos(self, viewer, owner=None):
        d = self.load()
        return [(k, r) for k, r in sorted(d["repos"].items()) if (owner is None or k.split("/")[0] == owner) and self.level(viewer, k) >= 1]


def bootstrap(store):
    """Premier démarrage : sans aucun compte, crée « admin » (mot de passe aléatoire) et un jeton. (nom, mot de passe, jeton) ou None."""
    if store.users():
        return None
    password = secrets.token_urlsafe(12)
    store.add_user("admin", password, admin=True)
    token, _ = store.new_token("admin", "bootstrap")
    return "admin", password, token


# ───────────────────────────── lecture des dépôts (git) ─────────────────────────────
def branches(path):
    code, out = git(path, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    return out.decode("utf-8", "replace").split() if code == 0 else []


def tags(path):
    code, out = git(path, "for-each-ref", "--format=%(refname:short)", "refs/tags")
    return out.decode("utf-8", "replace").split() if code == 0 else []


def resolve(path, ref):
    """Empreinte du commit de `ref` (branche, étiquette, empreinte) ou None. Refuse tout ce qui ressemble à une option."""
    if not ref or ref.startswith("-") or not REF_RE.fullmatch(ref):
        return None
    code, out = git(path, "rev-parse", "--verify", "-q", ref + "^{commit}")
    return out.decode().strip() if code == 0 and out.strip() else None


def clean_path(p):
    parts = [s for s in (p or "").split("/") if s]
    return None if any(s in (".", "..") for s in parts) else "/".join(parts)


def ls_tree(path, sha, sub=""):
    """[(type, nom, taille, empreinte)] dossiers d'abord ; None si `sub` n'est pas un dossier."""
    code, out = git(path, "ls-tree", "-z", "-l", f"{sha}:{sub}" if sub else sha)
    if code:
        return None
    rows = []
    for ent in out.split(b"\0"):
        if not ent:
            continue
        meta, _, name = ent.partition(b"\t")
        mode, typ, obj, size = meta.decode().split(None, 3)
        rows.append(("dir" if typ == "tree" else "sub" if typ == "commit" else "file", name.decode("utf-8", "replace"),
                     0 if size.strip() == "-" else int(size), obj))
    rows.sort(key=lambda r: (r[0] != "dir", r[1].lower()))
    return rows


def read_blob(path, sha, file):
    """(octets, taille) ; octets tronqués à MAX_BLOB_VIEW ; None si absent."""
    code, size = git(path, "cat-file", "-s", f"{sha}:{file}")
    if code:
        return None
    n = int(size.strip() or 0)
    code, out = git(path, "cat-file", "blob", f"{sha}:{file}", timeout=60)
    return (out[:MAX_BLOB_VIEW], n) if code == 0 else None


def log(path, sha, limit=30, skip=0):
    code, out = git(path, "log", f"-n{int(limit)}", f"--skip={int(skip)}", "--format=%H%x1f%an%x1f%ae%x1f%at%x1f%s%x1e", sha)
    rows = []
    if code == 0:
        for rec in out.decode("utf-8", "replace").split("\x1e"):
            f = rec.strip("\n").split("\x1f")
            if len(f) == 5:
                rows.append({"sha": f[0], "author": f[1], "email": f[2], "time": int(f[3] or 0), "subject": f[4]})
    return rows


def show_commit(path, sha):
    code, out = git(path, "show", "--stat", "--patch", "--format=fuller", "--no-color", sha, timeout=60)
    return out[:500_000].decode("utf-8", "replace") if code == 0 else None


def is_empty(path):
    return not branches(path)


def when(ts):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else ""


# ───────────────────────────── Markdown minimal (README) ─────────────────────────────
def _inline(s):
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener nofollow">\1</a>', s)
    return s


def markdown(text):
    out, para, in_code, in_list = [], [], False, False

    def flush():
        nonlocal para, in_list
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para = []
        if in_list:
            out.append("</ul>")
            in_list = False
    for line in text.splitlines():
        if line.startswith("```"):
            flush()
            out.append("</pre>" if in_code else "<pre>")
            in_code = not in_code
            continue
        if in_code:
            out.append(html.escape(line))
            continue
        m = re.match(r"(#{1,6})\s+(.*)", line)
        if m:
            flush()
            out.append(f"<h{len(m.group(1))}>{_inline(m.group(2))}</h{len(m.group(1))}>")
        elif re.match(r"\s*[-*]\s+", line):
            if para:
                flush()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>" + _inline(re.sub(r"\s*[-*]\s+", "", line, 1)) + "</li>")
        elif not line.strip():
            flush()
        else:
            if in_list:
                flush()
            para.append(line.strip())
    flush()
    if in_code:
        out.append("</pre>")
    return "\n".join(out)


# ───────────────────────────── serveur HTTP ─────────────────────────────
GIT_RE = re.compile(r"^/([^/]+)/([^/]+?)(?:\.git)?/(info/refs|git-upload-pack|git-receive-pack)$")
CSS = """:root{color-scheme:light dark;--bg:#fff;--fg:#1f2328;--mut:#656d76;--bd:#d0d7de;--lk:#0969da;--ok:#1a7f37;--bt:#f6f8fa}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--fg:#e6edf3;--mut:#8b949e;--bd:#30363d;--lk:#4493f8;--ok:#3fb950;--bt:#161b22}}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,sans-serif}a{color:var(--lk);text-decoration:none}a:hover{text-decoration:underline}
header{background:var(--bt);border-bottom:1px solid var(--bd);padding:10px 24px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header .brand{font-weight:700;color:var(--fg)}header .sp{flex:1}main{max-width:980px;margin:24px auto;padding:0 16px}
table{width:100%;border-collapse:collapse;border:1px solid var(--bd)}td,th{padding:8px 12px;border-top:1px solid var(--bd);text-align:left}
.badge{border:1px solid var(--bd);border-radius:12px;padding:0 8px;font-size:12px;color:var(--mut)}.mut{color:var(--mut)}
pre{background:var(--bt);border:1px solid var(--bd);border-radius:6px;padding:12px;overflow:auto;white-space:pre}code{background:var(--bt);padding:1px 4px;border-radius:4px}
input,select,textarea{background:var(--bg);color:var(--fg);border:1px solid var(--bd);border-radius:6px;padding:6px 8px;font:inherit}
button{background:var(--ok);color:#fff;border:0;border-radius:6px;padding:6px 14px;font:inherit;cursor:pointer}button.danger{background:#cf222e}button.plain{background:var(--bt);color:var(--fg);border:1px solid var(--bd)}
form.stack{display:grid;gap:10px;max-width:420px}.err{color:#cf222e}.ok{color:var(--ok)}.box{border:1px solid var(--bd);border-radius:6px;padding:12px 16px;margin:12px 0}
.clone{display:flex;gap:8px;align-items:center}.clone input{flex:1;font-family:monospace}h1,h2{font-weight:600}.diff{white-space:pre-wrap}"""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "GSCodeGit/1"
    store: Store = None
    default_lang = "fr"
    sessions: dict = {}
    ssh_user = ""
    ssh_port = 22

    # ── plomberie ──
    def log_message(self, fmt, *a):
        sys.stdout.write("%s %s\n" % (self.address_string(), fmt % a))
        sys.stdout.flush()

    def T(self, key, *a):
        return tr(self.lang, key, *a)

    def do_GET(self): self.route("GET")
    def do_POST(self): self.route("POST")
    def do_PUT(self): self.route("PUT")
    def do_PATCH(self): self.route("PATCH")
    def do_DELETE(self): self.route("DELETE")
    def do_HEAD(self): self.route("GET")

    def route(self, method):
        self.close_connection = True
        self.lang = pick_language(self.headers.get("Accept-Language"), self.default_lang)
        try:
            u = urllib.parse.urlsplit(self.path)
            path = urllib.parse.unquote(u.path)
            self.query = urllib.parse.parse_qs(u.query)
            self.base = "http://" + (self.headers.get("Host") or f"localhost:{self.server.server_address[1]}")
            self.user, self.bad_creds = self.authenticate()
            m = GIT_RE.match(path)
            if m:
                return self.git_http(method, *m.groups())
            if path.startswith(("/api/v3", "/api/v1")):
                return self.api(method, path.split("/", 3)[3] if path.count("/") >= 3 else "")
            return self.web(method, path)
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as e:  # jamais de plantage du serveur pour une requête
            sys.stdout.write(f"ERREUR {type(e).__name__}: {e}\n")
            sys.stdout.flush()
            with contextlib.suppress(Exception):
                self.reply(500, "Internal error", "text/plain; charset=utf-8")

    def authenticate(self):
        """(compte ou None, identifiants fournis mais faux)."""
        h = self.headers.get("Authorization", "")
        low = h.lower()
        if low.startswith("basic "):
            try:
                name, _, secret = base64.b64decode(h[6:]).decode("utf-8").partition(":")
            except (ValueError, UnicodeDecodeError):
                return None, True
            user = self.store.check(name, secret) if name else self.store.user_by_token(secret)
            return user, user is None
        if low.startswith(("token ", "bearer ")):
            user = self.store.user_by_token(h.split(None, 1)[1].strip())
            return user, user is None
        sid = self.cookie("gs_session")
        s = self.sessions.get(sid)
        if s and s[1] > time.time():
            return s[0], False
        return None, False

    def cookie(self, name):
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == name:
                return v
        return ""

    def reply(self, code, body, ctype="text/html; charset=utf-8", headers=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def json(self, code, obj, headers=None):
        self.reply(code, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8", headers)

    def need_auth(self):
        self.reply(401, "Authentication required", "text/plain; charset=utf-8", {"WWW-Authenticate": 'Basic realm="GSCode Git"'})

    def body(self, limit=1_000_000):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(min(n, limit)) if n > 0 else b""

    def same_origin(self):
        o = self.headers.get("Origin")
        return not o or urllib.parse.urlsplit(o).netloc == self.headers.get("Host")

    # ── Git smart HTTP ──
    def iter_request_body(self):
        if "chunked" in self.headers.get("Transfer-Encoding", "").lower():
            while True:
                size = int(self.rfile.readline().split(b";")[0].strip() or b"0", 16)
                if size == 0:
                    while self.rfile.readline().strip():
                        pass
                    return
                yield self.rfile.read(size)
                self.rfile.readline()
        else:
            left = int(self.headers.get("Content-Length") or 0)
            while left > 0:
                chunk = self.rfile.read(min(65536, left))
                if not chunk:
                    return
                left -= len(chunk)
                yield chunk

    def git_http(self, method, owner, name, rest):
        key = f"{owner}/{name}"
        meta = self.store.repo(key)
        if not meta:
            return self.reply(404, "Not found", "text/plain; charset=utf-8")
        write = rest == "git-receive-pack" or (rest == "info/refs" and self.query.get("service") == ["git-receive-pack"])
        if self.bad_creds or not self.store.can(self.user, key, "write" if write else "read"):
            return self.need_auth() if self.user is None else self.reply(403, "Forbidden", "text/plain; charset=utf-8")
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp"), "GIT_PROJECT_ROOT": str(self.store.repos_dir),
               "GIT_HTTP_EXPORT_ALL": "1", "REQUEST_METHOD": method, "PATH_INFO": f"/{owner}/{name}.git/{rest}",
               "QUERY_STRING": urllib.parse.urlsplit(self.path).query, "REMOTE_USER": self.user or "", "REMOTE_ADDR": self.client_address[0],
               "CONTENT_TYPE": self.headers.get("Content-Type", ""), "GIT_COMMITTER_NAME": self.user or "anonymous",
               "GIT_COMMITTER_EMAIL": f"{self.user or 'anonymous'}@localhost"}
        if self.headers.get("Content-Encoding"):
            env["HTTP_CONTENT_ENCODING"] = self.headers["Content-Encoding"]
        if self.headers.get("Git-Protocol"):
            env["GIT_PROTOCOL"] = self.headers["Git-Protocol"]
        if self.headers.get("Content-Length") and "chunked" not in self.headers.get("Transfer-Encoding", "").lower():
            env["CONTENT_LENGTH"] = self.headers["Content-Length"]
        proc = subprocess.Popen(["git", "http-backend"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)

        def feed():
            try:
                if method == "POST":
                    for chunk in self.iter_request_body():
                        proc.stdin.write(chunk)
            except (OSError, ValueError):
                pass
            finally:
                with contextlib.suppress(OSError):
                    proc.stdin.close()
        threading.Thread(target=feed, daemon=True).start()
        status, headers = 200, []
        while True:
            line = proc.stdout.readline()
            if not line or not line.strip():
                break
            k, _, v = line.decode("utf-8", "replace").partition(":")
            if k.lower() == "status":
                status = int(v.strip().split()[0])
            else:
                headers.append((k.strip(), v.strip()))
        self.send_response(status)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        while True:
            chunk = proc.stdout.read1(65536)
            if not chunk:
                break
            self.wfile.write(chunk)
        proc.wait()

    def ssh_url(self, key):
        host = urllib.parse.urlsplit(self.base).hostname or "localhost"
        host = f"[{host}]" if ":" in host else host
        port = f":{self.ssh_port}" if self.ssh_port != 22 else ""
        return f"ssh://{self.ssh_user}@{host}{port}/{key}.git"

    # ── API REST (GitHub /api/v3, Gitea /api/v1) ──
    def repo_json(self, key, meta):
        o, n = key.split("/", 1)
        lv = self.store.level(self.user, key)
        return {"name": n, "full_name": key, "private": meta["private"], "description": meta["description"], "default_branch": meta["default_branch"],
                "owner": {"login": o}, "clone_url": f"{self.base}/{key}.git", "html_url": f"{self.base}/{key}", "ssh_url": self.ssh_url(key), "empty": is_empty(self.store.path(key)),
                "permissions": {"admin": lv >= 3, "push": lv >= 2, "pull": lv >= 1}}

    def api(self, method, rest):
        S = self.store
        seg = [s for s in rest.split("/") if s]
        data = {}
        if method in ("POST", "PUT", "PATCH", "DELETE"):
            raw = self.body()
            try:
                data = json.loads(raw) if raw.strip() else {}
            except ValueError:
                return self.json(400, {"message": "bad json"})
        if self.bad_creds:
            return self.need_auth()

        def err(code, msg):
            self.json(code, {"message": msg})
        if seg == ["user"]:
            return self.json(200, {"login": self.user, "admin": S.is_admin(self.user)}) if self.user else self.need_auth()
        if seg == ["user", "repos"] or (len(seg) == 3 and seg[0] == "users" and seg[2] == "repos"):
            if method == "POST" and seg[0] == "user":
                if not self.user:
                    return self.need_auth()
                try:
                    key = S.create_repo(self.user, data.get("name", ""), data.get("private", True), data.get("description", ""))
                except ValueError as e:
                    return err(422 if str(e) in ("name", "exists") else 400, f"already exists" if str(e) == "exists" else str(e))
                return self.json(201, self.repo_json(key, S.repo(key)))
            owner = self.user if seg[0] == "user" else seg[1]
            if owner is None:
                return self.need_auth()
            return self.json(200, [self.repo_json(k, r) for k, r in S.visible_repos(self.user, owner)])
        if seg == ["admin", "users"] and method == "POST":
            if not S.is_admin(self.user):
                return err(403, "admin only")
            try:
                S.add_user(data.get("username", ""), data.get("password", ""), data.get("admin", False))
            except ValueError as e:
                return err(422, str(e))
            return self.json(201, {"login": data["username"]})
        if seg == ["user", "tokens"] and method == "POST":
            if not self.user:
                return self.need_auth()
            token, tid = S.new_token(self.user, data.get("name", ""))
            return self.json(201, {"id": tid, "token": token, "sha1": token})
        if seg[:2] == ["user", "keys"]:
            if not self.user:
                return self.need_auth()
            if method == "GET" and len(seg) == 2:
                return self.json(200, [{"id": k["id"], "title": k["label"], "created": k["created"]} for k in S.keys(self.user)])
            if method == "POST" and len(seg) == 2:
                try:
                    kid = S.add_key(self.user, data.get("key", ""), data.get("title", ""))
                except ValueError as e:
                    return err(422, str(e))
                return self.json(201, {"id": kid})
            if method == "DELETE" and len(seg) == 3:
                S.del_key(self.user, seg[2])
                return self.reply(204, b"", "application/json")
        if len(seg) >= 3 and seg[0] == "repos":
            key = f"{seg[1]}/{seg[2]}"
            meta = S.repo(key)
            if not meta or not S.can(self.user, key, "read"):
                return self.need_auth() if (meta and self.user is None) else err(404, "Not Found")
            path, sub = S.path(key), seg[3:]
            if not sub:
                if method == "GET":
                    return self.json(200, self.repo_json(key, meta))
                if not S.can(self.user, key, "admin"):
                    return err(403, "forbidden")
                if method == "DELETE":
                    S.delete_repo(key)
                    return self.reply(204, b"", "application/json")
                if method == "PATCH":
                    try:
                        S.update_repo(key, private=data.get("private"), description=data.get("description"), default_branch=data.get("default_branch"))
                    except ValueError as e:
                        return err(422, str(e))
                    return self.json(200, self.repo_json(key, S.repo(key)))
            if sub == ["branches"]:
                return self.json(200, [{"name": b, "commit": {"sha": resolve(path, b)}} for b in branches(path)])
            if sub == ["commits"]:
                sha = resolve(path, (self.query.get("sha") or [meta["default_branch"]])[0])
                rows = log(path, sha, 100) if sha else []
                return self.json(200, [{"sha": r["sha"], "commit": {"message": r["subject"], "author": {"name": r["author"], "email": r["email"], "date": r["time"]}}} for r in rows])
            if sub[:1] == ["contents"]:
                sha = resolve(path, (self.query.get("ref") or [meta["default_branch"]])[0])
                p = clean_path("/".join(sub[1:]))
                if not sha or p is None:
                    return err(404, "Not Found")
                tree = ls_tree(path, sha, p)
                if tree is not None:
                    return self.json(200, [{"name": n, "path": (p + "/" + n).lstrip("/"), "type": t, "size": s, "sha": o} for t, n, s, o in tree])
                blob = read_blob(path, sha, p)
                if not blob:
                    return err(404, "Not Found")
                return self.json(200, {"name": p.split("/")[-1], "path": p, "type": "file", "size": blob[1], "encoding": "base64", "content": base64.b64encode(blob[0]).decode()})
            if sub[:1] == ["pulls"]:
                def pj(x):
                    return {"number": x["number"], "title": x["title"], "body": x["body"], "state": "closed" if x["state"] != "open" else "open", "merged": x["state"] == "merged",
                            "user": {"login": x["author"]}, "head": {"ref": x["head"]}, "base": {"ref": x["base"]}, "html_url": f"{self.base}/{key}/pulls/{x['number']}"}
                if len(sub) == 1 and method == "GET":
                    st = (self.query.get("state") or ["open"])[0]
                    return self.json(200, [pj(x) for x in S.pulls(key) if st == "all" or (x["state"] == "open") == (st == "open")])
                if len(sub) == 1 and method == "POST":
                    if not S.can(self.user, key, "write"):
                        return err(403, "forbidden")
                    try:
                        n = S.pr_new(key, self.user, data.get("title", ""), data.get("head", ""), data.get("base", meta["default_branch"]), data.get("body", ""))
                    except ValueError as e:
                        return err(422, str(e))
                    return self.json(201, pj(S.pull(key, n)))
                try:
                    n = int(sub[1])
                except (IndexError, ValueError):
                    return err(404, "Not Found")
                pr = S.pull(key, n)
                if not pr:
                    return err(404, "Not Found")
                if len(sub) == 2 and method == "GET":
                    return self.json(200, pj(pr))
                if not S.can(self.user, key, "write"):
                    return err(403, "forbidden")
                if len(sub) == 3 and sub[2] == "merge" and method == "PUT":
                    try:
                        S.pr_merge(key, n, self.user, data.get("merge_method") == "squash")
                    except ValueError as e:
                        return err(409 if str(e) == "conflict" else 405, str(e))
                    return self.json(200, {"merged": True})
                if len(sub) == 2 and method == "PATCH" and data.get("state") == "closed":
                    S.pr_set(key, n, "closed", self.user)
                    return self.json(200, pj(S.pull(key, n)))
            if sub == ["collaborators"] and method == "GET":
                return self.json(200, [{"login": u, "permission": lv} for u, lv in meta["collaborators"].items()])
            if len(sub) == 2 and sub[0] == "collaborators":
                if not S.can(self.user, key, "admin"):
                    return err(403, "forbidden")
                try:
                    S.set_collab(key, sub[1], None if method == "DELETE" else data.get("permission", "write"))
                except ValueError as e:
                    return err(422, str(e))
                return self.reply(204, b"", "application/json")
        err(404, "Not Found")

    # ── interface web ──
    def page(self, title, body, code=200, headers=None):
        T = self.T
        nav = f'<a href="/new">{esc(T("nav_new"))}</a> <a href="/settings">{esc(self.user)}</a> <a href="/logout">{esc(T("nav_logout"))}</a>' if self.user \
            else f'<a href="/login">{esc(T("nav_login"))}</a>'
        doc = (f'<!doctype html><html lang="{self.lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               f'<title>{esc(title)}</title><style>{CSS}</style></head><body><header><a class="brand" href="/">{esc(T("brand"))}</a>'
               f'<a href="/">{esc(T("nav_repos"))}</a><span class="sp"></span>{nav}</header><main>{body}</main></body></html>')
        self.reply(code, doc, headers=headers)

    def redirect(self, loc, headers=None):
        self.reply(303, b"", "text/plain", {"Location": loc, **(headers or {})})

    def form(self):
        return {k: v[0] for k, v in urllib.parse.parse_qs(self.body(65536).decode("utf-8", "replace")).items()}

    def not_found(self):
        self.page(self.T("nf_title"), f"<h1>{esc(self.T('nf_title'))}</h1><p class='mut'>{esc(self.T('nf_text'))}</p>", 404)

    def web(self, method, path):
        T = self.T
        if method == "POST" and not self.same_origin():
            return self.reply(403, "Forbidden", "text/plain")
        if path == "/":
            return self.w_home()
        if path == "/login":
            return self.w_login(method)
        if path == "/logout":
            self.sessions.pop(self.cookie("gs_session"), None)
            return self.redirect("/", {"Set-Cookie": "gs_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict"})
        if path == "/new":
            return self.w_new(method)
        if path == "/settings":
            return self.w_account(method)
        seg = [s for s in path.split("/") if s]
        if not seg or seg[0] in RESERVED:
            return self.not_found()
        if len(seg) == 1:
            return self.w_owner(seg[0])
        key = f"{seg[0]}/{seg[1]}"
        meta = self.store.repo(key)
        if not meta or not self.store.can(self.user, key, "read"):
            return self.not_found() if self.user or not meta else self.redirect("/login?next=" + urllib.parse.quote(path))
        rp, tail = self.store.path(key), seg[2:]
        if not tail:
            return self.w_tree(key, meta, rp, meta["default_branch"], "")
        kind, rest = tail[0], tail[1:]
        if kind == "settings":
            return self.w_repo_settings(method, key, meta, rp)
        if kind == "pulls":
            return self.w_pulls(method, key, meta, rp, rest)
        if kind == "commit" and len(rest) == 1:
            return self.w_commit(key, rp, rest[0])
        if kind in ("tree", "blob", "raw", "commits") and rest:
            ref, p = self.split_ref(rp, rest)
            if ref is None:
                return self.not_found()
            return {"tree": self.w_tree, "blob": self.w_blob, "raw": self.w_raw, "commits": self.w_commits}[kind](key, meta, rp, ref, p)
        self.not_found()

    @staticmethod
    def split_ref(rp, segs):
        """Découpe « branche/avec/slash/chemin » : la plus longue tête qui est une référence existante."""
        for i in range(len(segs), 0, -1):
            ref = "/".join(segs[:i])
            if resolve(rp, ref):
                p = clean_path("/".join(segs[i:]))
                return (ref, p) if p is not None else (None, None)
        return None, None

    def repo_table(self, rows):
        T = self.T
        if not rows:
            return f"<p class='mut'>{esc(T('no_repos'))}</p>"
        body = "".join(f"<tr><td><a href='/{esc(k)}'>{esc(k)}</a> {'<span class=badge>' + esc(T('private')) + '</span>' if r['private'] else ''}"
                       f"<div class='mut'>{esc(r['description'])}</div></td></tr>" for k, r in rows)
        return f"<table>{body}</table>"

    def w_home(self):
        T = self.T
        self.page(T("brand"), f"<h1>{esc(T('home_title'))}</h1>" + self.repo_table(self.store.visible_repos(self.user)))

    def w_owner(self, owner):
        if owner not in self.store.load()["users"]:
            return self.not_found()
        self.page(owner, f"<h1>{esc(owner)}</h1>" + self.repo_table(self.store.visible_repos(self.user, owner)))

    def w_login(self, method):
        T = self.T
        msg = ""
        if method == "POST":
            f = self.form()
            u = self.store.check(f.get("username", ""), f.get("password", ""))
            if u:
                sid = secrets.token_urlsafe(24)
                self.sessions[sid] = (u, time.time() + 7 * 86400)
                nxt = f.get("next", "/")
                return self.redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else "/",
                                     {"Set-Cookie": f"gs_session={sid}; Path=/; Max-Age=604800; HttpOnly; SameSite=Strict"})
            msg = f"<p class='err'>{esc(T('login_bad'))}</p>"
        nxt = (self.query.get("next") or ["/"])[0]
        self.page(T("nav_login"), f"<h1>{esc(T('nav_login'))}</h1>{msg}<form class='stack' method='post' action='/login'>"
                  f"<input type='hidden' name='next' value='{esc(nxt)}'><input name='username' placeholder='{esc(T('f_user'))}' autofocus required>"
                  f"<input name='password' type='password' placeholder='{esc(T('f_password'))}' required><button>{esc(T('nav_login'))}</button></form>")

    def w_new(self, method):
        T = self.T
        if not self.user:
            return self.redirect("/login?next=/new")
        msg = ""
        if method == "POST":
            f = self.form()
            try:
                key = self.store.create_repo(self.user, f.get("name", ""), f.get("visibility") != "public", f.get("description", ""))
                return self.redirect("/" + key)
            except ValueError as e:
                msg = f"<p class='err'>{esc(T('err_' + str(e)))}</p>"
        self.page(T("nav_new"), f"<h1>{esc(T('new_title'))}</h1>{msg}<form class='stack' method='post' action='/new'>"
                  f"<input name='name' placeholder='{esc(T('f_repo'))}' required autofocus><input name='description' placeholder='{esc(T('f_description'))}'>"
                  f"<label><input type='radio' name='visibility' value='private' checked> {esc(T('private'))}</label>"
                  f"<label><input type='radio' name='visibility' value='public'> {esc(T('public'))}</label><button>{esc(T('create'))}</button></form>")

    def head(self, key, meta, ref, active):
        T = self.T
        o, n = key.split("/", 1)
        tabs = [("", T("tab_code")), ("/commits/" + urllib.parse.quote(ref), T("tab_commits")), ("/pulls", T("tab_pulls"))]
        if self.store.can(self.user, key, "admin"):
            tabs.append(("/settings", T("tab_settings")))
        links = " · ".join(f"<a href='/{esc(key)}{h}'>{esc(l)}</a>" for h, l in tabs)
        badge = f" <span class='badge'>{esc(T('private') if meta['private'] else T('public'))}</span>"
        return f"<h2><a href='/{esc(o)}'>{esc(o)}</a> / <a href='/{esc(key)}'>{esc(n)}</a>{badge}</h2><p class='mut'>{esc(meta['description'])}</p><p>{links}</p>"

    def clone_box(self, key):
        url = f"{self.base}/{key}.git"
        ssh = f"<div class='clone'><span class='mut'>SSH</span><input readonly value='{esc(self.ssh_url(key))}' onclick='this.select()'></div>" if self.ssh_user else ""
        return f"<div class='clone'><span class='mut'>{esc(self.T('clone'))}</span><input readonly value='{esc(url)}' onclick='this.select()'></div>" + ssh

    def w_tree(self, key, meta, rp, ref, sub):
        T = self.T
        head = self.head(key, meta, ref, "code")
        sha = resolve(rp, ref)
        if not sha:
            url = f"{self.base}/{key}.git"
            cmds = f"git remote add origin {url}\ngit push -u origin main"
            return self.page(key, head + self.clone_box(key) + f"<div class='box'><h3>{esc(T('empty_title'))}</h3><p>{esc(T('empty_text'))}</p><pre>{esc(cmds)}</pre></div>")
        rows = ls_tree(rp, sha, sub)
        if rows is None:
            return self.w_blob(key, meta, rp, ref, sub)
        qref = urllib.parse.quote(ref)
        crumbs = f"<a href='/{esc(key)}/tree/{qref}'>{esc(key.split('/')[1])}</a>"
        acc = ""
        for part in [s for s in sub.split("/") if s]:
            acc += ("/" if acc else "") + part
            crumbs += f" / <a href='/{esc(key)}/tree/{qref}/{urllib.parse.quote(acc)}'>{esc(part)}</a>"
        opts = "".join(f"<option value='{esc(b)}'{' selected' if b == ref else ''}>{esc(b)}</option>" for b in branches(rp) + tags(rp))
        picker = f"<form method='get' onchange=\"location='/{esc(key)}/tree/'+encodeURIComponent(this.ref.value).replace(/%2F/g,'/')\"><select name='ref'>{opts}</select></form>"
        trs = ""
        for typ, name, size, _o in rows:
            full = (sub + "/" + name).lstrip("/")
            icon = "📁" if typ == "dir" else "🔗" if typ == "sub" else "📄"
            href = f"/{esc(key)}/{'tree' if typ == 'dir' else 'blob'}/{qref}/{urllib.parse.quote(full)}"
            trs += f"<tr><td>{icon} <a href='{href}'>{esc(name)}</a></td><td class='mut'>{'' if typ != 'file' else size}</td></tr>"
        up = ""
        readme = ""
        for _t, name, _s, _o in rows:
            if name.lower() in ("readme.md", "readme", "readme.txt"):
                blob = read_blob(rp, sha, (sub + "/" + name).lstrip("/"))
                if blob and b"\0" not in blob[0][:8000]:
                    txt = blob[0].decode("utf-8", "replace")
                    readme = f"<div class='box'><h3>{esc(name)}</h3>" + (markdown(txt) if name.lower().endswith(".md") else f"<pre>{esc(txt)}</pre>") + "</div>"
                break
        self.page(key, head + self.clone_box(key) + f"<p>{picker}</p><p>{crumbs}</p><table>{trs}</table>{up}{readme}")

    def w_blob(self, key, meta, rp, ref, p):
        T = self.T
        sha = resolve(rp, ref)
        blob = read_blob(rp, sha, p) if sha and p else None
        if not blob:
            return self.not_found()
        data, size = blob
        qref, qp = urllib.parse.quote(ref), urllib.parse.quote(p)
        raw = f"<a href='/{esc(key)}/raw/{qref}/{qp}'>{esc(T('raw'))}</a>"
        if b"\0" in data[:8000]:
            content = f"<p class='mut'>{esc(T('binary'))} ({size})</p>"
        else:
            content = f"<pre>{esc(data.decode('utf-8', 'replace'))}</pre>" + (f"<p class='mut'>{esc(T('truncated'))}</p>" if size > len(data) else "")
        self.page(p, self.head(key, meta, ref, "code") + f"<p><a href='/{esc(key)}/tree/{qref}'>{esc(key.split('/')[1])}</a> / {esc(p)} · {raw}</p>{content}")

    def w_raw(self, key, meta, rp, ref, p):
        sha = resolve(rp, ref)
        blob = read_blob(rp, sha, p) if sha and p else None
        if not blob:
            return self.not_found()
        text = b"\0" not in blob[0][:8000]
        self.reply(200, blob[0], "text/plain; charset=utf-8" if text else "application/octet-stream",
                   {} if text else {"Content-Disposition": "attachment; filename=" + json.dumps(p.split("/")[-1])})

    def w_commits(self, key, meta, rp, ref, _p):
        T = self.T
        sha = resolve(rp, ref)
        page = max(0, int((self.query.get("page") or ["0"])[0] or 0)) if (self.query.get("page") or ["0"])[0].isdigit() else 0
        rows = log(rp, sha, 31, page * 30) if sha else []
        trs = "".join(f"<tr><td><a href='/{esc(key)}/commit/{r['sha']}'>{esc(r['subject'])}</a><div class='mut'>{esc(r['author'])} · {esc(when(r['time']))}</div></td>"
                      f"<td><code>{r['sha'][:8]}</code></td></tr>" for r in rows[:30])
        nav = (f"<a href='?page={page - 1}'>{esc(T('newer'))}</a> " if page else "") + (f"<a href='?page={page + 1}'>{esc(T('older'))}</a>" if len(rows) > 30 else "")
        self.page(T("tab_commits"), self.head(key, meta, ref, "commits") + f"<table>{trs}</table><p>{nav}</p>")

    def w_pulls(self, method, key, meta, rp, rest):
        T, S = self.T, self.store
        head = self.head(key, meta, meta["default_branch"], "pulls")
        can_w = S.can(self.user, key, "write")
        badge = lambda st: f"<span class='badge'>{esc(T('pr_' + st))}</span>"
        if rest == ["new"]:
            if not can_w:
                return self.redirect(f"/login?next=/{key}/pulls/new") if not self.user else self.not_found()
            msg, f = "", {}
            if method == "POST":
                f = self.form()
                try:
                    n = S.pr_new(key, self.user, f.get("title", ""), f.get("head", ""), f.get("base", ""), f.get("body", ""))
                    return self.redirect(f"/{key}/pulls/{n}")
                except ValueError as e:
                    msg = f"<p class='err'>{esc(T('pr_err_' + str(e)))}</p>"
            br = branches(rp)
            opt = lambda sel: "".join(f"<option{' selected' if b == sel else ''}>{esc(b)}</option>" for b in br)
            return self.page(T("pr_new"), head + f"{msg}<form class='stack' method='post'><input name='title' value='{esc(f.get('title', ''))}' placeholder='{esc(T('pr_title'))}' required>"
                             f"<label>{esc(T('pr_base'))} <select name='base'>{opt(f.get('base') or meta['default_branch'])}</select></label>"
                             f"<label>{esc(T('pr_head'))} <select name='head'>{opt(f.get('head'))}</select></label>"
                             f"<textarea name='body' rows='4'>{esc(f.get('body', ''))}</textarea><button>{esc(T('pr_create'))}</button></form>")
        if not rest:
            rows = "".join(f"<tr><td>#{x['number']}</td><td><a href='/{esc(key)}/pulls/{x['number']}'>{esc(x['title'])}</a></td><td class='mut'>{esc(x['head'])} → {esc(x['base'])}</td><td>{badge(x['state'])}</td><td class='mut'>{esc(x['author'])}</td></tr>"
                           for x in reversed(S.pulls(key)))
            new = f"<p><a href='/{esc(key)}/pulls/new'>{esc(T('pr_new'))}</a></p>" if can_w else ""
            return self.page(T("tab_pulls"), head + new + (f"<table>{rows}</table>" if rows else f"<p class='mut'>{esc(T('pr_none'))}</p>"))
        try:
            n = int(rest[0])
        except ValueError:
            return self.not_found()
        pr = S.pull(key, n)
        if not pr or len(rest) != 1:
            return self.not_found()
        msg = ""
        if method == "POST" and can_w:
            act = self.form().get("action")
            if act in ("merge", "squash"):
                try:
                    S.pr_merge(key, n, self.user, act == "squash")
                except ValueError as e:
                    msg = f"<p class='err'>{esc(T('pr_err_' + str(e)))}</p>"
            elif act == "close":
                S.pr_set(key, n, "closed", self.user)
            pr = S.pull(key, n)
        commits, diff = pr_compare(rp, pr["base"], pr["head"]) if resolve(rp, pr["head"]) and resolve(rp, pr["base"]) else ([], "")
        btn = lambda a, l: f"<form method='post' style='display:inline'><input type='hidden' name='action' value='{a}'><button>{esc(T(l))}</button></form> "
        acts = (btn("merge", "pr_merge") + btn("squash", "pr_squash") + btn("close", "pr_close")) if can_w and pr["state"] == "open" else ""
        self.page(f"#{n} {pr['title']}", head + f"{msg}<h3>#{n} {esc(pr['title'])} {badge(pr['state'])}</h3><p class='mut'>{esc(pr['author'])} · {esc(pr['head'])} → {esc(pr['base'])} · {esc(when(pr['created']))}</p>"
                  f"<p>{esc(pr['body'])}</p><p>{acts}</p><h3>{esc(T('pr_commits'))} ({len(commits)})</h3><pre>{esc(chr(10).join(commits))}</pre><pre class='diff'>{esc(diff)}</pre>")

    def w_commit(self, key, rp, sha):
        meta = self.store.repo(key)
        full = resolve(rp, sha)
        text = show_commit(rp, full) if full else None
        if text is None:
            return self.not_found()
        self.page(sha[:8], self.head(key, meta, meta["default_branch"], "commits") + f"<pre class='diff'>{esc(text)}</pre>")

    def w_repo_settings(self, method, key, meta, rp):
        T = self.T
        if not self.store.can(self.user, key, "admin"):
            return self.not_found()
        msg = ""
        if method == "POST":
            f = self.form()
            act = f.get("action", "")
            try:
                if act == "general":
                    self.store.update_repo(key, private=f.get("visibility") != "public", description=f.get("description", ""), default_branch=f.get("default_branch") or None)
                elif act == "collab_add":
                    self.store.set_collab(key, f.get("user", "").strip(), f.get("level", "write"))
                elif act == "collab_del":
                    self.store.set_collab(key, f.get("user", ""), None)
                elif act == "delete" and f.get("confirm") == key.split("/")[1]:
                    self.store.delete_repo(key)
                    return self.redirect("/")
                msg = f"<p class='ok'>{esc(T('saved'))}</p>"
            except ValueError as e:
                msg = f"<p class='err'>{esc(T('err_' + str(e)))}</p>"
            meta = self.store.repo(key)
        pub = not meta["private"]
        bopts = "".join(f"<option{' selected' if b == meta['default_branch'] else ''}>{esc(b)}</option>" for b in branches(rp)) or f"<option>{esc(meta['default_branch'])}</option>"
        collabs = "".join(f"<tr><td>{esc(u)}</td><td>{esc(lv)}</td><td><form method='post'><input type='hidden' name='action' value='collab_del'><input type='hidden' name='user' value='{esc(u)}'>"
                          f"<button class='plain'>{esc(T('remove'))}</button></form></td></tr>" for u, lv in meta["collaborators"].items())
        lv_opts = "".join(f"<option value='{k}'>{esc(T('lv_' + k))}</option>" for k in LEVELS)
        body = (self.head(key, meta, meta["default_branch"], "settings") + msg +
                f"<h3>{esc(T('set_general'))}</h3><form class='stack' method='post'><input type='hidden' name='action' value='general'>"
                f"<input name='description' value='{esc(meta['description'])}' placeholder='{esc(T('f_description'))}'>"
                f"<label><input type='radio' name='visibility' value='private'{'' if pub else ' checked'}> {esc(T('private'))}</label>"
                f"<label><input type='radio' name='visibility' value='public'{' checked' if pub else ''}> {esc(T('public'))}</label>"
                f"<label>{esc(T('default_branch'))} <select name='default_branch'>{bopts}</select></label><button>{esc(T('save'))}</button></form>"
                f"<h3>{esc(T('set_collab'))}</h3><table>{collabs}</table><form class='stack' method='post' style='margin-top:10px'><input type='hidden' name='action' value='collab_add'>"
                f"<input name='user' placeholder='{esc(T('f_user'))}' required><select name='level'>{lv_opts}</select><button>{esc(T('add'))}</button></form>"
                f"<h3>{esc(T('set_danger'))}</h3><form class='stack' method='post'><input type='hidden' name='action' value='delete'>"
                f"<p class='mut'>{esc(T('delete_help', key.split('/')[1]))}</p><input name='confirm' placeholder='{esc(key.split('/')[1])}' autocomplete='off'>"
                f"<button type='button' data-nom='{esc(key.split('/')[1])}' onclick='copierNom(this)'>{esc(T('copy_name'))}</button>"
                f"<button type='button' disabled onclick='this.form.confirm.value=this.previousElementSibling.dataset.nom'>{esc(T('paste_name'))}</button>"
                f"<script>{_COPIER_NOM}</script><button class='danger'>{esc(T('delete'))}</button></form>")
        self.page(T("tab_settings"), body)

    def w_account(self, method):
        T = self.T
        if not self.user:
            return self.redirect("/login?next=/settings")
        msg = ""
        if method == "POST":
            f = self.form()
            act = f.get("action")
            if act == "token_new":
                token, _ = self.store.new_token(self.user, f.get("label", ""))
                msg = f"<div class='box'><p class='ok'>{esc(T('token_created'))}</p><pre>{esc(token)}</pre></div>"
            elif act == "key_new":
                try:
                    self.store.add_key(self.user, f.get("key", ""), f.get("label", ""))
                    msg = f"<p class='ok'>{esc(T('saved'))}</p>"
                except ValueError as e:
                    msg = f"<p class='err'>{esc(T('err_ssh_' + str(e) if str(e) in ('key', 'exists') else 'err_name'))}</p>"
            elif act == "key_del":
                self.store.del_key(self.user, f.get("id", ""))
            elif act == "token_del":
                self.store.revoke_token(self.user, f.get("id", ""))
            elif act == "password":
                if self.store.check(self.user, f.get("old", "")) is None:
                    msg = f"<p class='err'>{esc(T('login_bad'))}</p>"
                else:
                    try:
                        self.store.set_password(self.user, f.get("new", ""))
                        msg = f"<p class='ok'>{esc(T('saved'))}</p>"
                    except ValueError as e:
                        msg = f"<p class='err'>{esc(T('err_' + str(e)))}</p>"
        toks = "".join(f"<tr><td>{esc(t['label'] or t['id'])}</td><td class='mut'>{esc(when(t['created']))}</td><td><form method='post'><input type='hidden' name='action' value='token_del'>"
                       f"<input type='hidden' name='id' value='{esc(t['id'])}'><button class='plain'>{esc(T('revoke'))}</button></form></td></tr>" for t in self.store.tokens(self.user))
        keys = "".join(f"<tr><td>{esc(k['label'] or k['id'])}</td><td class='mut'>{esc(when(k['created']))}</td><td><form method='post'><input type='hidden' name='action' value='key_del'>"
                       f"<input type='hidden' name='id' value='{esc(k['id'])}'><button class='plain'>{esc(T('revoke'))}</button></form></td></tr>" for k in self.store.keys(self.user))
        keys_html = (f"<h3>{esc(T('ssh_keys'))}</h3><p class='mut'>{esc(T('ssh_keys_help'))}</p><table>{keys}</table>"
                     f"<form class='stack' method='post' style='margin-top:10px'><input type='hidden' name='action' value='key_new'><input name='label' placeholder='{esc(T('token_label'))}'>"
                     f"<textarea name='key' rows='3' placeholder='ssh-ed25519 AAAA…' required></textarea><button>{esc(T('ssh_key_add'))}</button></form>") if self.ssh_user else ""
        self.page(T("account"), f"<h1>{esc(self.user)}</h1>{msg}<h3>{esc(T('tokens'))}</h3><p class='mut'>{esc(T('tokens_help'))}</p><table>{toks}</table>"
                  f"<form class='stack' method='post' style='margin-top:10px'><input type='hidden' name='action' value='token_new'><input name='label' placeholder='{esc(T('token_label'))}'>"
                  f"<button>{esc(T('token_new'))}</button></form>{keys_html}<h3>{esc(T('password'))}</h3><form class='stack' method='post'><input type='hidden' name='action' value='password'>"
                  f"<input type='password' name='old' placeholder='{esc(T('pw_old'))}' required><input type='password' name='new' placeholder='{esc(T('pw_new'))}' required>"
                  f"<button>{esc(T('save'))}</button></form>")


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


# ───────────────────────────── lancement ─────────────────────────────
class _DualStackServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def server_bind(self):
        if self.address_family == socket.AF_INET6:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def make_server(root, host="0.0.0.0", port=DEFAULT_PORT, lang="fr", ssh=True, ssh_port=22):
    """Serveur prêt à `serve_forever()`. « 0.0.0.0 » = tout le réseau (IPv4 + IPv6 si disponible) ; « 127.0.0.1 » = cette machine seulement."""
    handler = type("GitHandler", (Handler,), {"store": Store(root), "default_lang": lang, "sessions": {}, "ssh_user": getpass.getuser() if ssh else "", "ssh_port": ssh_port})
    cls = _DualStackServer
    if host in ("0.0.0.0", "", "*") and socket.has_ipv6:
        try:
            cls = type("DS6", (_DualStackServer,), {"address_family": socket.AF_INET6})
            return cls(("::", port), handler)
        except OSError:
            cls = _DualStackServer
    return cls((host or "0.0.0.0", port), handler)


def lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def _ready_url(host, port):
    """URL cliquable du serveur (module autonome, lancé comme script : aucun import du paquet) :
    « toutes interfaces » → adresse LAN, IPv6 entre crochets."""
    h = str(host or "").strip()
    if h in ("", "0.0.0.0", "::", "[::]", "*"):
        h = lan_ip()
    h = h.strip("[]")
    if ":" in h:
        h = "[" + h.replace("%25", "%").replace("%", "%25") + "]"
    return f"http://{h}:{port}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=t("ui.000"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--root", required=True)
    s.add_argument("--host", default="0.0.0.0")
    s.add_argument("--port", type=int, default=DEFAULT_PORT)
    s.add_argument("--lang", default="fr")
    s.add_argument("--no-ssh", action="store_true", help="n'expose pas l'accès SSH (clés et authorized_keys)")
    s.add_argument("--ssh-port", type=int, default=22)
    for name, extra in (("user-add", ["name", "password"]), ("token-new", ["user"]), ("repo-new", ["owner", "name"])):
        p = sub.add_parser(name)
        p.add_argument("--root", required=True)
        for e in extra:
            p.add_argument(e)
    for name, extra in (("ssh-shell", ["user"]), ("keys-sync", [])):
        p = sub.add_parser(name)
        p.add_argument("--root", required=True)
        for e in extra:
            p.add_argument(e)
    a = ap.parse_args(argv)
    if not shutil.which("git"):
        print("git introuvable", file=sys.stderr)
        return 2
    if a.cmd == "serve":
        store = Store(a.root)
        first = bootstrap(store)
        if not a.no_ssh and shutil.which("ssh"):
            with contextlib.suppress(OSError):
                store.sync_authorized_keys()
        srv = make_server(a.root, a.host, a.port, a.lang, not a.no_ssh, a.ssh_port)
        if first:
            print(f"COMPTE: {first[0]} / {first[1]}\nJETON: {first[2]}", flush=True)
        print(f"=== READY : {_ready_url(a.host, a.port)} ===", flush=True)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        return 0
    store = Store(a.root)
    if a.cmd == "ssh-shell":
        return ssh_shell(store, a.user)
    if a.cmd == "keys-sync":
        store.sync_authorized_keys()
        return 0
    if a.cmd == "user-add":
        store.add_user(a.name, a.password)
    elif a.cmd == "token-new":
        print(store.new_token(a.user)[0])
    else:
        print(store.create_repo(a.owner, a.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
