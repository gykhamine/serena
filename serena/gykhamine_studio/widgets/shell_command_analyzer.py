"""Analyseur de commandes système — §Sources prises en charge : Commandes
système (mécanisme d'analyse des OPTIONS : --help, repli -h). Même patron
que les autres analyseurs (§4/§68) : lecture seule, jamais sur-interprété —
les « paramètres » sont les options telles qu'affichées par la commande
elle-même, sans supposer leur type ni leur obligation. La détection des
options (analyze_command) reste basée sur --help/-h uniquement (pas de
parsing `man`, qui varie trop d'un système à l'autre pour rester fiable).

Pour le bouton « 💡 Documenter » (use_dialog.py), en revanche, l'utilisateur
a le choix de la source envoyée à l'IA : --help/-h (get_command_help_text)
OU la page man réelle (get_command_man_text, has_man_page) quand elle
existe — les deux sont du texte brut réellement produit par le système,
jamais reconstruit."""
from __future__ import annotations
import os
import re
import shutil
import subprocess

from ..async_utils import run_async
from ..i18n import tf

_OPT_RE = re.compile(
    r'(?<!\S)(-{1,2}[A-Za-z][\w-]*)(?:(?:[,= ]|\s+)([A-Z][A-Z0-9_]*|<[^>]+>|\[[^\]]+\]))?'
)


def find_command(name: str) -> str | None:
    """Résout le chemin réel d'une commande — jamais deviné."""
    return shutil.which(name)


def analyze_command(name: str) -> tuple[str, list[tuple[str, str]]]:
    """Exécute --help (repli -h) sur la commande réellement présente sur le
    système et extrait les options qui y apparaissent. Retourne
    (nom, [(option, valeur_attendue_ou_vide), ...]) — jamais de catalogue
    figé, uniquement ce que la commande a réellement affiché."""
    path = find_command(name)
    if not path:
        raise FileNotFoundError(tf("widgets/shell_command_analyzer.py:r:39:32", name))

    text = get_command_help_text(path)

    seen, params = set(), []
    for m in _OPT_RE.finditer(text):
        opt, val = m.group(1), m.group(2) or ""
        if opt not in seen:
            seen.add(opt)
            params.append((opt, val))
    return name, params


def get_command_help_text(path: str) -> str:
    """Sortie BRUTE de --help (repli -h) pour une commande déjà résolue —
    une des deux sources possibles pour le bouton « 💡 Documenter »
    (use_dialog.py) : l'IA ne reçoit rien d'autre que ce texte réellement
    affiché par la commande elle-même, jamais une doc reconstruite/devinée
    (même règle que external_module_inspector.get_explain_source pour les
    modules Python). Chaîne vide si la commande n'a produit aucune sortie
    exploitable sur --help NI -h."""
    for flag in ("--help", "-h"):
        try:
            proc = subprocess.run([path, flag], capture_output=True, text=True, timeout=3)
            text = proc.stdout or proc.stderr
            if text:
                return text
        except Exception:
            continue
    return ""


def has_man_page(name: str) -> bool:
    """Vérifie qu'une page man existe RÉELLEMENT (man -w, jamais un essai à
    l'aveugle) — sert à n'activer le bouton « Documenter (man) » que quand
    une page est effectivement disponible sur ce système."""
    if not shutil.which("man"):
        return False
    try:
        proc = subprocess.run(["man", "-w", name], capture_output=True, text=True, timeout=3)
        return proc.returncode == 0 and bool(proc.stdout.strip())
    except Exception:
        return False


def get_command_man_text(name: str) -> str:
    """Texte BRUT de la vraie page man (`man <name>`) — deuxième source
    possible pour le bouton « 💡 Documenter », au choix de l'utilisateur en
    plus de --help/-h (§ commande système). MANPAGER/PAGER forcés à `cat`
    pour récupérer le texte complet sans pager interactif ; les séquences
    de surimpression gras/souligné que `man` produit hors tty (caractère +
    retour arrière) sont retirées, aucune autre transformation. Chaîne vide
    si aucune page man trouvée (voir has_man_page) ou en cas d'échec."""
    if not has_man_page(name):
        return ""
    try:
        env = os.environ.copy()
        env["MANPAGER"] = "cat"
        env["PAGER"] = "cat"
        proc = subprocess.run(["man", name], capture_output=True, text=True, timeout=5, env=env)
        text = proc.stdout or ""
    except Exception:
        return ""
    return re.sub(r'.\x08', '', text).strip()


def get_command_builtin_help(name: str) -> str:
    """Texte BRUT de `help <commande>` (aide intégrée de bash : cd, echo, type, read…). Chaîne vide si bash n'a
    aucune aide pour ce nom (commande externe : voir man)."""
    if not shutil.which("bash"):
        return ""
    try:
        proc = subprocess.run(["bash", "-c", 'help "$1"', "_", name], capture_output=True, text=True, timeout=3)
        return proc.stdout if proc.returncode == 0 and proc.stdout.strip() else ""
    except Exception:
        return ""


def get_command_doc_text(name: str) -> str:
    """Documentation d'une commande pour l'explication IA : sa page `man <cmd>` si elle existe, sinon `help <cmd>`
    (commande intégrée) — jamais --help. Chaîne vide si aucune des deux n'existe."""
    return get_command_man_text(name) or get_command_builtin_help(name)


def analyze_command_async(name: str, on_done=None, on_error=None):
    """Variante asynchrone de `analyze_command` — appelle subprocess (--help
    puis repli -h, timeout 3 s chacun) : jamais sur le thread GTK."""
    return run_async(lambda: analyze_command(name), on_done=on_done, on_error=on_error)


def get_command_help_text_async(path: str, on_done=None, on_error=None):
    """Variante asynchrone de `get_command_help_text` (subprocess, timeout
    3 s par tentative)."""
    return run_async(lambda: get_command_help_text(path), on_done=on_done, on_error=on_error)


def has_man_page_async(name: str, on_done=None, on_error=None):
    """Variante asynchrone de `has_man_page` (subprocess `man -w`, timeout
    3 s)."""
    return run_async(lambda: has_man_page(name), on_done=on_done, on_error=on_error)


def get_command_man_text_async(name: str, on_done=None, on_error=None):
    """Variante asynchrone de `get_command_man_text` (enchaîne `man -w` puis
    `man`, jusqu'à 5 s)."""
    return run_async(lambda: get_command_man_text(name), on_done=on_done, on_error=on_error)
