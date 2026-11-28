"""Édition de ligne façon readline/bash pour le champ de saisie du terminal (aucune dépendance GTK : tests/test_terminal_readline.py).
edit() -> (a, b, nouveau, curseur, tué, sens) : remplace text[a:b] par `nouveau`, curseur final ; `tué` = texte coupé (Ctrl+K/U/W...) ;
complete() -> (début, remplacement, candidats) ; isearch() -> indice de l'historique ; last_arg() -> dernier mot d'une commande."""
from .erreurs import signaler_erreur
import os, re, time

_WORD = re.compile(r"\w")
_SEP = ";|&(<>"
_PREFIXES = {"sudo", "doas", "time", "nohup", "nice", "env", "exec", "xargs", "watch", "command", "builtin"}
_BUILTINS = "alias bg bind break builtin cd command continue declare dirs disown echo eval exec exit export false fg for function getopts hash help history if jobs kill let local logout popd printf pushd pwd read readonly return set shift shopt source test times trap true type typeset ulimit umask unalias unset until wait while".split()
_ESC = set(" \t\n\"'\\$&;|<>()*?[]{}!#`")
_path_cache = {"key": None, "t": 0, "set": set()}


def _line_bounds(text, pos):
    a = text.rfind("\n", 0, pos) + 1; b = text.find("\n", pos); return a, len(text) if b < 0 else b


def _word_back(text, pos, alnum):
    """Début du mot qui précède pos : mot = lettres/chiffres (Alt+Retour) ou suite de non-blancs (Ctrl+W)."""
    ok = (lambda c: bool(_WORD.match(c))) if alnum else (lambda c: not c.isspace())
    i = pos
    while i > 0 and not ok(text[i - 1]): i -= 1
    while i > 0 and ok(text[i - 1]): i -= 1
    return i


def _word_fwd(text, pos):
    i, n = pos, len(text)
    while i < n and not _WORD.match(text[i]): i += 1
    while i < n and _WORD.match(text[i]): i += 1
    return i


def edit(name, text, pos):
    """Commande readline `name` appliquée à (text, pos). None si sans effet."""
    ls, le = _line_bounds(text, pos); n = len(text)
    def mv(p): return (p, p, "", p, None, None)
    def cut(a, b, d): return (a, b, "", a, text[a:b], d) if b > a else None
    if name == "home": return mv(ls)
    if name == "end": return mv(le)
    if name == "left": return mv(max(pos - 1, 0))
    if name == "right": return mv(min(pos + 1, n))
    if name == "word_left": return mv(_word_back(text, pos, True))
    if name == "word_right": return mv(_word_fwd(text, pos))
    if name == "kill_bol": return cut(ls, pos, "b")
    if name == "kill_eol": return cut(pos, le, "f") if pos < le else cut(pos, min(pos + 1, n), "f")   # fin de ligne : avale le saut de ligne
    if name == "kill_word_back": return cut(_word_back(text, pos, False), pos, "b")
    if name == "kill_word_back_alt": return cut(_word_back(text, pos, True), pos, "b")
    if name == "kill_word_fwd": return cut(pos, _word_fwd(text, pos), "f")
    if name == "delete_char": return cut(pos, pos + 1, None) if pos < n else None
    if name == "backspace": return cut(pos - 1, pos, None) if pos > 0 else None
    if name == "transpose":
        if n < 2 or pos == ls: return None
        p = pos if pos < le else pos - 1    # en fin de ligne : échange les deux derniers caractères
        return (p - 1, p + 1, text[p] + text[p - 1], p + 1, None, None)
    return None


def isearch(hist, q, start, step):
    """Indice (≥0) du premier élément de `hist` contenant q, en partant de `start` dans le sens `step` (-1 vers l'ancien) ; None si aucun."""
    i = min(start, len(hist) - 1) if step < 0 else max(start, 0)
    while q and 0 <= i < len(hist):
        if q in hist[i]: return i
        i += step
    return None


def last_arg(hist, k):
    """Dernier mot de la k-ième commande avant la dernière (Alt+.) ; None s'il n'y en a pas."""
    if k >= len(hist): return None
    w = re.findall(r"""(?:\\.|'[^']*'|"(?:\\.|[^"\\])*"|[^\s])+""", hist[-1 - k])
    return w[-1] if w else None


def _path_commands(env):
    key = env.get("PATH", os.defpath); c = _path_cache
    if c["key"] != key or time.time() - c["t"] > 30:
        found = set()
        for d in key.split(os.pathsep):
            try:
                with os.scandir(d or ".") as it:
                    for e in it:
                        try:
                            if e.is_file() and os.access(e.path, os.X_OK): found.add(e.name)
                        except OSError: signaler_erreur()
            except OSError: signaler_erreur()
        c.update(key=key, t=time.time(), set=found)
    return c["set"]


def _scan(prefix):
    """Mots du début de ligne jusqu'à `prefix` : -> (début du mot courant, mot courant brut, guillemet ouvert ou '', position de commande ?)."""
    start, q, esc, first, cur_first = 0, "", False, True, True
    word, wstart = "", 0
    for i, ch in enumerate(prefix):
        if esc: esc = False; word += ch; continue
        if ch == "\\" and q != "'": esc = True; word += ch; continue
        if q:
            word += ch
            if ch == q: q = ""
            continue
        if ch in "'\"": q = ch; word += ch; continue
        if ch.isspace() or ch in _SEP:
            if word:   # fin d'un mot : la commande suivante n'est attendue qu'après sudo/time/VAR=x...
                first = (word in _PREFIXES) or ("=" in word and first and not word.startswith("="))
            if ch in _SEP or ch == "\n": first = True
            word, wstart = "", i + 1
            continue
        if not word: wstart = i
        word += ch
    return wstart, word, q, first


def _unescape(w, q):
    w = w[1:] if q and w[:1] == q else w
    return re.sub(r"\\(.)", r"\1", w) if q != "'" else w


def _esc(name, q):
    if q == "'": return name
    if q == '"': return re.sub(r'(["\\$`])', r"\\\1", name)
    return "".join("\\" + c if c in _ESC else c for c in name)


def complete(text, pos, cwd, env, aliases=()):
    """Complétion Tab. -> (début, remplacement pour text[début:pos] ou None, candidats à lister si ambigu)."""
    wstart, raw, q, first = _scan(text[:pos])
    plain = _unescape(raw, q); dirs, typed = set(), ""
    if plain.startswith("$") and "/" not in plain and not plain.startswith("${"):
        cands, typed, plain = sorted(k for k in env if k.startswith(plain[1:])), "$", plain[1:]
    elif first and "/" not in plain and not plain.startswith(("~", ".")):
        cands = sorted(c for c in set(_BUILTINS) | _path_commands(env) | set(aliases) if c.startswith(plain))
    else:
        d, sep, base = plain.rpartition("/")
        folder = os.path.expanduser(d + sep)
        full = folder if os.path.isabs(folder) else os.path.join(cwd or ".", folder)
        try: ents = sorted(os.listdir(full or "."))
        except OSError: return wstart, None, []
        cands = []
        for nm in ents:
            if not nm.startswith(base) or (nm.startswith(".") and not base.startswith(".")): continue
            isd = os.path.isdir(os.path.join(full, nm))
            if first and not isd and not os.access(os.path.join(full, nm), os.X_OK): continue
            cands.append(nm); isd and dirs.add(nm)
        typed, plain = raw[: raw.rfind("/") + 1] if sep else "", base   # dossier tel que tapé (~, échappements, guillemet ouvert)
    cands = [c for c in cands if not (q == "'" and "'" in c)]
    if not cands: return wstart, None, []
    lead = q if q and not typed else ""            # guillemet ouvert : gardé devant le mot
    common = os.path.commonprefix(cands)
    if len(cands) == 1:
        c = cands[0]; return wstart, lead + typed + _esc(c, q) + ("/" if c in dirs else (q or " ")), []
    return wstart, (lead + typed + _esc(common, q) if len(common) > len(plain) else None), [c + "/" if c in dirs else c for c in cands]
