"""env_file.py — Fichier .env : configurations lues au démarrage, par-dessus les défauts du code.

Emplacement : <paquet>/env/.env, dans un dossier frère de legal/ (même chemin d'acheminement que legal/).
Lecture au démarrage : toujours ce fichier. Écriture (page de configuration, éditeur) : <dossier de travail>/env/.env (config.env_write_path).
Absent  -> le logiciel démarre avec ses configurations par défaut (DEFAULT_CONFIG + .conf + base), rien n'est créé d'office.
Présent -> chaque ligne ACTIVE (`GSC_<RÉGLAGE>=valeur`) l'emporte sur les défauts ET sur la base : l'automatisation reste
           reproductible, même si la base garde une ancienne valeur.

Format : une ligne par réglage, commentaires `#` en début de ligne seulement.
  • texte  : tel quel (entre guillemets "..." si espaces de bord, retour à la ligne ou guillemet initial) ;
  • autres : JSON (true / false / 8000 / ["a","b"] / {"k":1}) ;
  • `${GS_ROOT_DIR}` (dossier racine de l'appli) et `${HOME}` sont remplacés à la lecture.
Une variable d'environnement du processus de même nom (`GSC_...`) passe avant le fichier (systemd, Docker…).
Une ligne commentée (`# GSC_...`) est ignorée : chemins dérivés du dossier de travail, valeurs vides, secrets/jetons, état courant.

Ce module n'importe ni GTK ni config.py (config.py l'importe) : il reçoit les défauts en paramètre.
"""
from __future__ import annotations
from .erreurs import signaler_erreur
import json
import os
import re
from pathlib import Path

ENV_DIR = Path(__file__).resolve().parent / "env"
ENV_PATH = ENV_DIR / ".env"
PREFIX = "GSC_"

# Réglages qui découlent du dossier de travail (config.derive_work_dir_paths) : écrits en commentaire dans le .env livré,
# pour ne pas figer un chemin qui doit suivre le dossier de travail choisi. À décommenter pour les forcer.
# (Voir aussi _commented : valeurs vides, secrets/jetons et état courant sont aussi livrés en commentaire.)
DERIVED_KEYS = (
    "work_dir", "db_path", "log_file_path", "plugins_dir", "docker_files_dir", "docker_data_root",
    "llama_model_path", "whisper_model_path", "crispasr_model_path",
    "redis_data_dir", "redis_env_path", "nfs_export_dir", "nfs_client_mount_point", "nginx_static_path", "nginx_media_path",
    "coturn_dir", "pg_backup_dir",
)

_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
_TRUE, _FALSE = ("true", "1", "yes", "on", "oui"), ("false", "0", "no", "off", "non")


def env_name(key: str) -> str:
    return PREFIX + key.upper()


def _expand(s: str, root) -> str:
    return s.replace("${GS_ROOT_DIR}", str(root)).replace("${HOME}", str(Path.home()))


def _compact(s: str, root) -> str:
    r = str(root)
    return "${GS_ROOT_DIR}" + s[len(r):] if r and (s == r or s.startswith(r + "/")) else s


def parse_text(text: str) -> dict[str, str]:
    """{NOM: valeur brute} des lignes actives ; la dernière occurrence d'un nom l'emporte."""
    out = {}
    for line in text.splitlines():
        m = _LINE.match(line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def typed(default, raw: str, root):
    """Valeur brute -> valeur typée d'après le défaut du code. ValueError si illisible."""
    raw = _expand(raw, root)
    if isinstance(default, str):
        if len(raw) >= 2 and raw[0] == raw[-1] == '"':
            try:
                return json.loads(raw)
            except ValueError:
                return raw[1:-1]
        if len(raw) >= 2 and raw[0] == raw[-1] == "'":
            return raw[1:-1]
        return raw
    if isinstance(default, bool):
        low = raw.lower()
        if low in _TRUE:
            return True
        if low in _FALSE:
            return False
        raise ValueError(raw)
    return json.loads(raw)


def format_value(default, value, root) -> str:
    """Valeur -> texte d'une ligne .env (inverse de typed)."""
    if isinstance(default, str):
        v = _compact(value if isinstance(value, str) else str(value), root)
        if v != v.strip() or "\n" in v or "\r" in v or (v and v[0] in "\"'"):
            return json.dumps(v, ensure_ascii=False)
        return v
    return json.dumps(value, ensure_ascii=False)


def read_overrides(defaults: dict, root, path: Path = ENV_PATH, environ=None) -> dict:
    """{réglage: valeur typée} pour chaque réglage défini dans le .env (ou dans l'environnement du processus).
    Fichier absent ou illisible, valeur invalide : ignorés, jamais d'exception."""
    environ = os.environ if environ is None else environ
    try:
        file_vals = parse_text(path.read_text(encoding="utf-8"))
    except OSError:
        file_vals = {}
    out = {}
    for key, default in defaults.items():
        name = env_name(key)
        raw = environ.get(name, file_vals.get(name))
        if raw is None:
            continue
        try:
            out[key] = typed(default, raw, root)
        except ValueError:
            signaler_erreur()
    return out


def validate_text(text: str, defaults: dict, root) -> list[str]:
    """Problèmes d'un texte .env : noms inconnus et valeurs illisibles (liste vide = tout est bon)."""
    names = {env_name(k): k for k in defaults}
    problems = []
    for name, raw in parse_text(text).items():
        key = names.get(name)
        if key is None:
            if name.startswith(PREFIX):
                problems.append(f"{name}: ?")
            continue
        try:
            typed(defaults[key], raw, root)
        except ValueError:
            problems.append(f"{name}={raw[:40]}")
    return problems


def _commented(key: str, default) -> bool:
    """Réglages écrits en commentaire dans le .env par défaut : chemins dérivés du dossier de travail, valeurs vides
    (= « automatique », la base garde la main), secrets/jetons (générés et gardés en base) et état courant (last_*)."""
    return (key in DERIVED_KEYS or default in ("", None, [], {}) or key.startswith(("last_", "qr_last_"))
            or any(w in key for w in ("password", "token", "secret")))


def default_text(defaults: dict, root, header: str = "") -> str:
    """Contenu complet d'un .env : tous les réglages avec leur valeur par défaut (chemins dérivés en commentaire)."""
    lines = [header.rstrip(), ""] if header else []
    for key, default in defaults.items():
        try:
            line = f"{env_name(key)}={format_value(default, default, root)}"
        except (TypeError, ValueError):
            continue
        if "\n" in line:
            continue
        lines.append(("# " if _commented(key, default) else "") + line)
    return "\n".join(lines) + "\n"


def write_text(path: Path, text: str) -> None:
    """Écriture atomique, lisible par le seul propriétaire (le fichier peut contenir mots de passe et jetons)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        signaler_erreur()
    os.replace(tmp, path)


def write_updates(path: Path, new_cfg: dict, defaults: dict, root, only=None) -> bool:
    """Met à jour, dans le .env existant, les lignes ACTIVES dont la valeur a changé (commentaires et ordre conservés).
    `only` : ensemble des réglages réellement modifiés par l'utilisateur (les autres lignes ne sont pas touchées).
    Fichier absent : ne fait rien. True si le fichier a été réécrit. Lève OSError si l'écriture échoue."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return False
    names = {env_name(k): k for k in defaults}
    lines, changed = text.splitlines(), False
    for i, line in enumerate(lines):
        m = _LINE.match(line)
        key = names.get(m.group(1)) if m else None
        if key is None or key not in new_cfg or (only is not None and key not in only):
            continue
        try:
            current = typed(defaults[key], m.group(2).strip(), root)
        except ValueError:
            current = object()
        if format_value(defaults[key], current, root) != format_value(defaults[key], new_cfg[key], root):
            lines[i] = line[:line.index("=") + 1] + format_value(defaults[key], new_cfg[key], root)
            changed = True
    if changed:
        write_text(path, "\n".join(lines) + "\n")
    return changed


def set_lines(text: str, values: dict) -> str:
    """Texte .env avec les réglages `{NOM: valeur brute}` posés : ligne ACTIVE remplacée, sinon ligne commentée (`# NOM=`) activée,
    sinon ajoutée en fin ; valeur None = ligne active mise en commentaire (désactivée). Le reste (commentaires, ordre) est conservé."""
    lines = text.splitlines()
    for name, raw in values.items():
        act = [i for i, l in enumerate(lines) if (m := _LINE.match(l)) and m.group(1) == name]
        com = [i for i, l in enumerate(lines) if re.match(r"^\s*#\s*" + re.escape(name) + r"\s*=", l)]
        if raw is None:
            for i in act:
                lines[i] = "# " + lines[i].lstrip()
        elif act or com:
            lines[(act or com)[-1 if act else 0]] = f"{name}={raw}"
        else:
            lines.append(f"{name}={raw}")
    return "\n".join(lines) + "\n"
