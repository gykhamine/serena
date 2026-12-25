"""Recherche par nom et par contenu, partagée par l'explorateur GTK et la page web (sans GTK)."""
import os, select, shutil, subprocess, unicodedata
from .erreurs import journaliser_erreur

IGNORED_DIRS = {"__pycache__", "node_modules", ".git", ".venv", "venv", ".mypy_cache", ".pytest_cache", ".tox", "dist", "build", ".eggs", "*.egg-info"}


def normaliser(text):
    d = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in d if not unicodedata.combining(c)).lower()


def rang(nom, requete, rel):
    """Nom exact d'abord, puis début de nom, puis contient ; à rang égal le plus court."""
    n = normaliser(nom)
    return (0 if n == requete or os.path.splitext(n)[0] == requete else 1 if n.startswith(requete) else 2, len(n), rel.lower())


CONTENT_MAX = 200   # résultats de contenu affichés au plus ; le dépassement est dit à l'écran


SCAN_MAX = 5000   # résultats collectés avant tri (les CONTENT_MAX plus courts sont affichés)


_VARIANTES = {}   # lettre de base -> toutes ses formes accentuées (minuscules et majuscules)
for _c in list(range(0xC0, 0x250)) + list(range(0x1E00, 0x1F00)):
    _ch = chr(_c)
    _base = "".join(x for x in unicodedata.normalize("NFKD", _ch) if not unicodedata.combining(x))
    if len(_base) == 1 and _base.isalpha() and _base.isascii():
        _VARIANTES.setdefault(_base.lower(), set()).update({_ch, _ch.lower(), _ch.upper()})


def _motif_accents(text):
    """Motif grep -E : chaque lettre tapée correspond à elle-même ET à toutes ses formes accentuées (e = e é è ê ë…, é = e é è…),
    majuscules comprises ; les autres caractères sont cherchés tels quels."""
    out = []
    for ch in text:
        base = "".join(x for x in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(x))
        base = base.lower() if len(base) == 1 else ch.lower()
        if len(base) == 1 and base.isascii() and base.isalpha():
            out.append("[" + base + base.upper() + "".join(sorted(_VARIANTES.get(base, ()))) + "]")
        else:
            out.append("\\" + ch if ch in "\\.[]{}()*+?^$|" else ch)
    return "".join(out)


def _grep_contents(root, raw, show_hidden, cancelled):
    """Vraie commande `grep -rIn` (texte seulement, sans casse, accents et lettres de base trouvés ensemble). Renvoie None si grep est absent ou en échec
    (l'appelant retombe alors sur le parcours Python), sinon [(chemin, n° de ligne, extrait)]."""
    exe = shutil.which("grep")
    if not exe:
        return None
    cmd = [exe, "-rInHZ", "-i", "-E"] + [f"--exclude-dir={d}" for d in IGNORED_DIRS if "*" not in d] + ["-e", _motif_accents(raw), "--", root]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C.UTF-8"})   # UTF-8 : les classes d'accents comptent comme des caractères
    except OSError:
        journaliser_erreur()
        return None
    out, buf = [], b""
    try:
        while True:
            if cancelled():
                return out
            if not select.select([proc.stdout], [], [], 0.2)[0]:
                if proc.poll() is not None:
                    break
                continue
            chunk = os.read(proc.stdout.fileno(), 65536)
            if not chunk:
                break
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for ln in lines:
                path, sep, rest = ln.partition(b"\0")
                num, _, txt = rest.partition(b":")
                if not sep or not num.isdigit():
                    continue
                p = path.decode("utf-8", "replace")
                if not show_hidden and any(c.startswith(".") for c in os.path.relpath(p, root).split(os.sep)):
                    continue
                out.append((p, int(num), txt.decode("utf-8", "replace").strip()[:160]))
            if len(out) >= SCAN_MAX:
                break
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
    if proc.returncode not in (0, 1, -9) and not out:
        return None   # grep a échoué : repli sur le parcours Python
    return out


def scan_contents(root, query, show_hidden, cancelled, norm, raw=None):
    """[(chemin, n° de ligne, extrait)] des lignes de texte du projet contenant la recherche, les plus courtes d'abord.
    Avec grep si présent (rapide) ; sans grep : parcours Python (sans casse ni accents)."""
    res = _grep_contents(root, raw, show_hidden, cancelled) if raw else None
    if res is None:
        res = _scan_python(root, query, show_hidden, cancelled, norm)
    res.sort(key=lambda r: (len(r[2]), r[0], r[1]))
    return res


def _scan_python(root, query, show_hidden, cancelled, norm):
    """Repli sans grep : [(chemin, n° de ligne, extrait)] des lignes des fichiers texte contenant `query` (sans casse ni accents)."""
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in IGNORED_DIRS and (show_hidden or not x.startswith("."))]
        for f in files:
            if cancelled() or (f.startswith(".") and not show_hidden):
                continue
            p = os.path.join(d, f)
            try:
                with open(p, "rb") as fh:
                    if b"\0" in fh.read(4096):
                        continue   # binaire : pas de contenu texte
                with open(p, encoding="utf-8", errors="replace") as fh:
                    for n, line in enumerate(fh, 1):
                        if query in norm(line):
                            out.append((p, n, line.strip()[:160]))
                            if len(out) >= SCAN_MAX:
                                return out
            except OSError:
                journaliser_erreur()
    return out
