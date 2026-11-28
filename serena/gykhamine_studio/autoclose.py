"""autoclose.py — fermeture automatique des paires dans les éditeurs de code.

Une seule logique, partagée par l'éditeur de bloc (ligne et fenêtre d'édition)
et par le mode mono. Elle gère, pour tous les langages du projet :

* `(` `[` `{` `"` `'` `` ` `` : la paire est écrite d'un coup, le curseur reste
  entre les deux ; sélection présente = elle est entourée (et reste sélectionnée) ;
* taper le signe fermant alors qu'il est déjà là : on l'enjambe (pas de doublon) ;
  même chose pour une seconde touche guillemet ;
* Retour arrière / Suppr au milieu d'une paire vide : les deux signes partent ;
* HTML / XML (et JSX / TSX / Vue / Svelte) : `>` ferme la balise ouvrante
  (`<div>` → `<div>|</div>`), sauf balise orpheline (`<br>`), auto-fermante ou
  déjà fermée ; Retour arrière entre `<div>|</div>` supprime les deux balises ;
* Entrée entre deux signes d'une paire (`{|}`, `(|)`, `[|]`, `<div>|</div>`) :
  le contenu passe sur sa propre ligne, indenté ;
  Le JSX est reconnu dans les fichiers `.js` comme dans `.jsx` / `.tsx` ; en TSX les
  paramètres de type d'une fonction fléchée (`<T,>(x) =>`, `<T extends X>(x) =>`) et les
  arguments de type d'un composant (`<Liste<string> …/>`) ne sont pas des balises ;
* guillemets triples (Python, TOML…), préfixes de chaîne (`f"…"`, `r'…'`),
  apostrophe d'un mot (`l'idée`, `don't`) et antislash : jamais de paire inutile ;
* `<>` seulement là où il sert (`#include <…>`, génériques `List<…>`).

La logique (`on_char`, `on_backspace`, `on_delete`, `on_enter`) ne dépend pas de
GTK : elle reçoit le texte avant/après le curseur sur la ligne et rend une
`Edit`. Seule `installer()` touche GTK (un contrôleur clavier en phase CAPTURE,
qui ne consomme la touche que lorsqu'il agit — sinon GTK fait comme avant).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

OUVRANTS = {"(": ")", "[": "]", "{": "}"}
FERMANTS = set(OUVRANTS.values())
# Caractères devant lesquels on a le droit de fermer automatiquement (comme
# VS Code) : fin de ligne, blanc, ou signe qui ferme / sépare.
_AVANT_OK = set(";:.,=}])>")
_BALISES_ORPHELINES = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
    "param", "source", "track", "wbr", "command", "keygen",
}
_RE_BALISE_OUVRANTE = re.compile(r"<([A-Za-z][\w:.-]*)(?:\s[^<>]*)?$")
_RE_BALISE_COMPLETE = re.compile(r"<([A-Za-z][\w:.-]*)(?:\s[^<>]*)?>$")
_RE_INCLUDE = re.compile(r"^\s*#\s*(include|import|include_next)\s*$")


@dataclass
class Edit:
    """Résultat d'une règle. Les décalages sont comptés en caractères, à partir
    du curseur (ou du début de la sélection quand il y en a une)."""
    text: str = ""
    cursor: int = 0        # où le curseur se place, dans `text`
    sel: int = 0           # longueur sélectionnée à partir du curseur (entourage)
    del_before: int = 0    # caractères à supprimer avant le curseur
    del_after: int = 0     # caractères à supprimer après le curseur
    move: int = 0          # simple déplacement à droite (enjambement), sans écriture


@dataclass(frozen=True)
class Cfg:
    brackets: bool = True
    quotes: frozenset = frozenset("\"'`")
    triple: frozenset = frozenset()
    prefixes: frozenset = frozenset()
    html: bool = False
    void: frozenset = frozenset()
    strict_prev: bool = False     # JSX/TSX : `useState<string>` n'est pas une balise
    angle: str = ""               # "", "include" ou "generic"
    comment_line: str = ""        # début d'un commentaire de ligne ("#", "//", "--")
    comment_block: tuple = ()     # ("/*", "*/")
    regex: bool = False           # littéraux /…/ (JavaScript, TypeScript)
    gabarit: tuple = ()           # (guillemet, ouvreur d'expression) : `…${ }…`, "…${ }…", "…\\( )…"
    prudent: bool = False         # JavaScript (.js) : JSX possible, balise fermée seulement là où une expression peut commencer


_BACKTICK = {"javascript", "typescript", "sh", "fish", "markdown", "go", "perl", "ruby",
             "sql", "php", "rst", "dockerfile"}
_SANS_APOSTROPHE = {"rust", "vhdl", "verilog", "tex", "vim"}
_PY_PREF = frozenset({"r", "u", "f", "b", "rb", "br", "fr", "rf", "ur"})
_TRIPLE_TOUS = {"python": "\"'", "toml": "\"'"}
_TRIPLE_DOUBLE = {"kotlin", "scala", "swift", "java", "groovy", "cs"}
_PREFIXES = {
    "python": _PY_PREF,
    "rust": frozenset({"b", "r", "br", "c", "cr"}),
    "c": frozenset({"l", "u", "u8", "r", "lr", "ur", "u8r"}),
    "cpp": frozenset({"l", "u", "u8", "r", "lr", "ur", "u8r"}),
    "scala": frozenset({"s", "f", "raw"}),
}
_ANGLE = {"c": "include", "cpp": "include", "objc": "include",
          "java": "generic", "kotlin": "generic", "cs": "generic", "swift": "generic",
          "typescript": "generic", "rust": "generic"}
_JSX = {"jsx", "tsx", "vue", "svelte"}
_JS = {"javascript", "typescript"}
_GABARIT = {**dict.fromkeys(_JS, ("`", "${")), **dict.fromkeys(("kotlin", "scala"), ('"', "${")),
            "swift": ('"', "\\(")}
_COM_LIGNE = {
    **dict.fromkeys(("python", "sh", "fish", "ruby", "perl", "yaml", "toml", "ini", "dockerfile",
                     "tcl", "graphql", "proto", "cmake", "php"), "#"),
    **dict.fromkeys(("c", "cpp", "objc", "java", "cs", "javascript", "typescript", "go", "rust",
                     "swift", "kotlin", "scala", "groovy", "sass", "less", "scss", "verilog"), "//"),
    **dict.fromkeys(("sql", "lua", "vhdl"), "--"),
}
_COM_BLOC = {
    **dict.fromkeys(("c", "cpp", "objc", "java", "cs", "javascript", "typescript", "go", "rust",
                     "swift", "kotlin", "scala", "groovy", "css", "less", "scss", "sass", "sql",
                     "php", "verilog", "proto"), ("/*", "*/")),
    **dict.fromkeys(("html", "xml", "markdown"), ("<!--", "-->")),
}


_ALIAS = {"js": "javascript", "jsx": "javascript", "mjs": "javascript", "cjs": "javascript", "ts": "typescript",
          "tsx": "typescript", "py": "python", "python3": "python", "rb": "ruby", "rs": "rust",
          "md": "markdown", "bash": "sh", "zsh": "sh", "shell": "sh", "yml": "yaml",
          "htm": "html", "xhtml": "html", "h": "c", "hpp": "cpp", "cc": "cpp", "c++": "cpp",
          "csharp": "cs", "c#": "cs", "kt": "kotlin"}


def config(lang: str | None, ext: str | None = None) -> Cfg | None:
    """Réglages d'un langage (identifiant GtkSource ou extension) ; None = ne rien faire."""
    lang = (lang or "").strip().lower().lstrip(".")
    if ext is None and lang in _JSX:
        ext = lang
    lang = _ALIAS.get(lang, lang)
    ext = (ext or "").strip().lower().lstrip(".")
    if lang == "diff":
        return None
    quotes = {'"', "'"}
    if lang in _BACKTICK:
        quotes.add("`")
    if lang in _SANS_APOSTROPHE:
        quotes.discard("'")
    if lang == "vim":
        quotes.discard('"')
    if lang == "tex":
        quotes.clear()
    triple = set()
    if lang in _TRIPLE_TOUS:
        triple = set(_TRIPLE_TOUS[lang])
    elif lang in _TRIPLE_DOUBLE:
        triple = {'"'}
    elif lang == "markdown":
        triple = {"`"}
    js = lang == "javascript"      # un fichier .js peut contenir du JSX (React, Vite…)
    html = lang in ("html", "xml", "php") or ext in _JSX or js
    return Cfg(
        quotes=frozenset(quotes), triple=frozenset(triple),
        prefixes=_PREFIXES.get(lang, frozenset()),
        html=html, void=frozenset() if lang == "xml" else frozenset(_BALISES_ORPHELINES),
        strict_prev=js or ext in ("jsx", "tsx"), prudent=js and ext != "jsx",
        angle=_ANGLE.get(lang, ""),
        comment_line=_COM_LIGNE.get(lang, ""), comment_block=_COM_BLOC.get(lang, ()),
        regex=lang in _JS, gabarit=_GABARIT.get(lang, ()),
    )


# ── Aides ─────────────────────────────────────────────────────────────────
def _mot(c: str) -> bool:
    return c.isalnum() or c == "_"


def _antislashs_finaux(s: str) -> int:
    return len(s) - len(s.rstrip("\\"))


def _parite(avant: str, q: str) -> int:
    """Nombre de `q` non échappés avant le curseur sur la ligne."""
    n, i = 0, 0
    while i < len(avant):
        c = avant[i]
        if c == "\\":
            i += 2
            continue
        if c == q:
            n += 1
        i += 1
    return n


def _avant_ok(c: str) -> bool:
    return c == "" or c.isspace() or c in _AVANT_OK


def _prefixe_valide(avant: str, cfg: Cfg) -> bool:
    """`f"`, `r'`… : le mot collé au guillemet est un préfixe de chaîne isolé."""
    i = len(avant)
    while i > 0 and _mot(avant[i - 1]):
        i -= 1
    mot = avant[i:]
    return bool(mot) and mot.lower() in cfg.prefixes and (i == 0 or not _mot(avant[i - 1]))


def _balise_ouvrante(avant: str, cfg: Cfg):
    """Nom de la balise en cours de frappe juste avant le curseur, sinon None."""
    i = avant.rfind("<")
    if i < 0 or ">" in avant[i:]:
        return None
    m = _RE_BALISE_OUVRANTE.match(avant[i:])
    if not m:
        return None
    reste = avant[i + 1 + len(m.group(1)):]
    if reste.rstrip().endswith("/") or reste.count('"') % 2 or reste.count("'") % 2:
        return None  # auto-fermante, ou on est dans la valeur d'un attribut
    if cfg.strict_prev and i > 0 and _mot(avant[i - 1]):
        return None  # générique TypeScript : useState<string>
    if cfg.strict_prev and _RE_GENERIQUE.match(avant, i):
        return None  # paramètres de type d'une fonction fléchée : <T,>(x) => … ; <T extends X>(x) => …
    p = avant[:i].rstrip()
    if cfg.prudent and p and p[-1] != ">" and not _expr_permise(avant, i):
        return None  # .js : `a <b` est une comparaison, pas une balise
    return m.group(1)


# ── Règles ────────────────────────────────────────────────────────────────
# Une expression (regex, élément JSX) peut commencer après un opérateur, une ouverture, un
# séparateur, « => » ou un de ces mots ; après un mot, un nombre, `)` `]` `}` c'est une
# division ou une comparaison, sauf après `if (…)` & co et après `}` en fin de ligne.
_AVANT_EXPR = frozenset("(,=:[!&|?{};+-*%~^")
_MOTS_EXPR = frozenset("return typeof instanceof in of new delete void throw case do else yield await".split())
_MOTS_CTRL = frozenset(("if", "while", "for", "with"))
_RE_DERNIER_MOT = re.compile(r"[A-Za-z_$][\w$]*$")
_RE_TEXTE_JSX = re.compile(r"[<{]")
# `<T,>(x) =>`, `<T extends X>(x) =>`, `<T = X>(x) =>` : liste de paramètres de type, pas une balise
_RE_GENERIQUE = re.compile(r"<\s*[A-Za-z_$][\w$]*\s*(?:,|=|extends\b)")


def _fin_generique(doc: str, i: int) -> int:
    """Position après les chevrons `<…>` ouverts en `doc[i]` (chevrons imbriqués et `=>` compris) ;
    0 si ils ne sont pas refermés (texte en cours de frappe)."""
    d, j, fin = 0, i, min(len(doc), i + 2000)
    while j < fin:
        c = doc[j]
        if c == "<":
            d += 1
        elif c == ">" and doc[j - 1] != "=":
            d -= 1
            if d == 0:
                return j + 1
        j += 1
    return 0


def _mot_avant(doc: str, k: int) -> str:
    m = _RE_DERNIER_MOT.search(doc, max(0, k - 15), k)
    return m.group() if m else ""


def _expr_permise(doc: str, i: int) -> bool:
    k = i
    while k and doc[k - 1].isspace():
        k -= 1
    if not k:
        return True
    c = doc[k - 1]
    if c in _AVANT_EXPR or doc.startswith("=>", k - 2):
        return True
    if c == "}":
        return "\n" in doc[k:i]
    if c == ")":      # `if (x) /re/` : on remonte jusqu'au « ( » qui l'ouvre
        d = 0
        for j in range(k - 1, max(-1, k - 2000), -1):
            d += (doc[j] == ")") - (doc[j] == "(")
            if d == 0:
                return _mot_avant(doc, len(doc[:j].rstrip())) in _MOTS_CTRL
        return False
    return _mot_avant(doc, k) in _MOTS_EXPR


def _fin_regex(doc: str, i: int) -> int:
    """Position après le littéral regex JS qui commence au « / » `doc[i]` (drapeaux compris) ;
    0 si ce n'en est pas un — division, ou regex pas encore fermé sur sa ligne."""
    if not _expr_permise(doc, i):
        return 0
    j, classe = i + 1, False       # dans [...] un « / » ne ferme pas
    while j < len(doc) and doc[j] != "\n":
        c = doc[j]
        if c == "\\":
            j += 1
        elif c == "[" or c == "]":
            classe = c == "["
        elif c == "/" and not classe:
            j += 1
            while j < len(doc) and doc[j].isalpha():
                j += 1
            return j
        j += 1
    return 0


def _gabarit(doc: str, i: int, delim: str, ouvreur: str):
    """Lit le texte d'une chaîne à interpolation depuis `doc[i]` : (position de reprise, True si
    c'est l'ouvreur d'une expression) ; (None, False) si la chaîne n'est pas terminée (une
    chaîne à guillemets s'arrête en fin de ligne, un backtick non)."""
    while i < len(doc):
        c = doc[i]
        if doc.startswith(ouvreur, i):
            return i + len(ouvreur), True
        if c == "\\":
            i += 1
        elif c == delim:
            return i + 1, False
        elif c == "\n" and delim != "`":
            break
        i += 1
    return None, False


def _profondeur(doc: str, ferme: str, cfg: Cfg) -> int:
    """Ouvrants moins fermants de la paire `ferme` dans `doc`, sans compter ce qui est dans
    une chaîne, un commentaire, un regex ou un texte JSX terminés. Le code d'une interpolation
    (`${…}`, `\\(…)`) ou d'un `{…}` JSX compte comme du code. Le texte en cours de frappe (non
    terminé à la fin de `doc`) compte, puisque le curseur y est.

    `pile` : un cadre par expression ouverte, [ouvrant interne, compte, genre, profondeur JSX
    sauvée] ; genre g = interpolation, x = `{…}` enfant JSX, t = balise JSX en cours (attributs)."""
    ouvre = next(o for o, f in OUVRANTS.items() if f == ferme)
    n, i, fin, jsx, txt, pile = 0, 0, len(doc), 0, False, []
    ligne, (b0, b1) = cfg.comment_line, (cfg.comment_block or ("", ""))
    gd, go = cfg.gabarit or ("", "")

    def gabarit(i):   # position de reprise du code après le texte de la chaîne lue depuis i
        nonlocal n
        j, expr = _gabarit(doc, i, gd, go)
        if expr:
            n += ouvre == go[-1]
            pile.append([go[-1], 0, "g", 0])
        return j

    while i < fin:
        if txt:    # texte JSX : rien ne compte jusqu'au prochain « < » ou « { »
            m = _RE_TEXTE_JSX.search(doc, i)
            if not m:
                txt = False   # texte en cours de frappe : lu comme du code
                continue
            i = m.start()
            if doc[i] == "{":
                n += ouvre == "{"
                pile.append(["{", 0, "x", jsx])
                jsx, txt, i = 0, False, i + 1
            elif doc.startswith("</", i):
                j = doc.find(">", i)
                if j < 0:
                    txt = False
                else:
                    jsx, txt, i = jsx - 1, jsx > 1, j + 1
            else:
                pile.append(["{", 0, "t", 0])
                i += 1
            continue
        c = doc[i]
        en_balise = bool(pile) and pile[-1][2] == "t" and not pile[-1][1]
        if ligne and doc.startswith(ligne, i) and (ligne != "#" or i == 0 or doc[i - 1].isspace()):
            j = doc.find("\n", i)
            if j >= 0:
                i = j
                continue
        elif b0 and doc.startswith(b0, i):
            j = doc.find(b1, i + len(b0))
            if j >= 0:
                i = j + len(b1)
                continue
        elif c == "/" and cfg.regex and not en_balise:
            j = _fin_regex(doc, i)
            if j:
                i = j
                continue
        elif c == "<" and cfg.strict_prev and (doc[i + 1:i + 2].isalpha() or doc[i + 1:i + 2] == ">") \
                and _expr_permise(doc, i):
            j = _fin_generique(doc, i) if _RE_GENERIQUE.match(doc, i) else 0
            if j:
                i = j                        # `<T,>(x) =>` : paramètres de type, le code reprend après
                continue
            pile.append(["{", 0, "t", 0])    # ouverture d'une balise JSX
            i += 1
            continue
        elif en_balise and c == "<":         # `<Liste<string> a={b} />` : arguments de type du composant
            j = _fin_generique(doc, i)
            if j:
                i = j
                continue
        elif en_balise and c == ">":
            pile.pop()
            jsx += doc[i - 1] != "/"        # `/>` : élément auto-fermant
            txt, i = jsx > 0, i + 1
            continue
        elif gd and c == gd and not (c in cfg.triple and doc.startswith(c * 3, i)):
            j = gabarit(i + 1)
            if j is not None:
                i = j
                continue
        elif c in cfg.quotes:
            if c in cfg.triple and doc.startswith(c * 3, i):
                j = doc.find(c * 3, i + 3)
                if j >= 0:
                    i = j + 3
                    continue
            else:
                j = i + 1
                while j < fin and doc[j] != c and not (doc[j] == "\n" and c != "`"):
                    j += 2 if doc[j] == "\\" else 1
                if j < fin and doc[j] == c:
                    i = j + 1
                    continue
        elif pile and c == pile[-1][0]:
            pile[-1][1] += 1
        elif pile and c == OUVRANTS[pile[-1][0]]:
            f = pile[-1]
            if f[1]:
                f[1] -= 1
            elif f[2] != "t":   # fin de l'expression : on reprend le texte (chaîne ou JSX)
                pile.pop()
                n -= ferme == c
                if f[2] == "x":
                    jsx, txt, i = f[3], True, i + 1
                else:
                    j = gabarit(i + 1)
                    i = i + 1 if j is None else j
                continue
        if c == ouvre:
            n += 1
        elif c == ferme:
            n -= 1
        i += 1
    return n


def _texte_complet(doc, tronque):
    """Texte avant le curseur, entier : `tronque` peut être une fonction qui le lit."""
    return tronque() if callable(tronque) else doc


def on_char(ch: str, avant: str, apres: str, sel: str, cfg: Cfg,
            doc: str | None = None, tronque: bool = False) -> Edit | None:
    """Touche de caractère. None = laisser GTK faire.

    `doc` = texte avant le curseur (plusieurs lignes, fenêtre bornée) ; `tronque` = False
    si `doc` remonte au début du fichier, sinon une fonction qui rend le texte entier
    (lue seulement si la règle en a besoin). Sans `doc`, seule la ligne courante est connue."""
    nxt, prv = apres[:1], avant[-1:]
    if sel:  # entourer la sélection
        if cfg.brackets and ch in OUVRANTS:
            return Edit(ch + sel + OUVRANTS[ch], 1, len(sel))
        if ch in cfg.quotes:
            return Edit(ch + sel + ch, 1, len(sel))
        return None
    if cfg.brackets and ch in FERMANTS:
        if nxt != ch:
            return None
        # on n'enjambe que si une paire est vraiment ouverte (sinon c'est un signe à écrire)
        if doc is None or (tronque is True):
            return Edit(move=1)   # contexte inconnu : comportement simple
        return Edit(move=1) if _profondeur(_texte_complet(doc, tronque), ch, cfg) > 0 else None
    if ch == ">":
        nom = _balise_ouvrante(avant, cfg) if cfg.html else None
        if nom is not None:
            if nxt == ">":
                return Edit(move=1)
            if nom.lower() in cfg.void or apres.lower().startswith("</" + nom.lower()):
                return None
            return Edit(">" + "</" + nom + ">", 1)
        if cfg.angle and nxt == ">" and avant.count("<") > avant.count(">"):
            return Edit(move=1)
        return None
    if ch == "<":
        if not cfg.angle or not (_avant_ok(nxt) or nxt == "("):
            return None
        if cfg.angle == "include":
            return Edit("<>", 1) if _RE_INCLUDE.match(avant) else None
        mot = re.search(r"(\w+)$", avant)
        return Edit("<>", 1) if mot and mot.group(1)[0].isupper() else None
    if cfg.brackets and ch in OUVRANTS:
        # devant un guillemet FERMANT (on tape dans une chaîne) on ferme aussi
        ferme_chaine = nxt in cfg.quotes and _parite(avant, nxt) % 2 == 1
        return Edit(ch + OUVRANTS[ch], 1) if (_avant_ok(nxt) or ferme_chaine) else None
    if ch in cfg.quotes:
        if _antislashs_finaux(avant) % 2:
            return None  # guillemet échappé
        if ch in cfg.triple and nxt == ch and avant.count(ch * 3) % 2 == 1:
            return Edit(move=1)  # fermeture d'un """…""" : on enjambe chaque guillemet
        if (ch in cfg.triple and doc is not None and tronque is not True
                and _texte_complet(doc, tronque).count(ch * 3) % 2 == 1):
            return None  # dans un docstring sur plusieurs lignes : aucun guillemet automatique
        if (ch in cfg.triple and avant.endswith(ch * 2) and not avant.endswith(ch * 3)
                and (len(avant) == 2 or avant[-3] != ch) and nxt != ch):
            return Edit(ch * 4, 1)  # """|"""
        dedans = _parite(avant, ch) % 2 == 1
        if dedans:
            return Edit(move=1) if nxt == ch else None
        if prv and _mot(prv) and not _prefixe_valide(avant, cfg):
            return None  # apostrophe d'un mot, ou guillemet fermant
        if prv == ch or _mot(nxt) or not (_avant_ok(nxt)):
            return None
        return Edit(ch * 2, 1)
    return None


def _paire_vide(avant: str, apres: str, cfg: Cfg) -> tuple[int, int] | None:
    """(à supprimer avant, après) si le curseur est au milieu d'une paire vide."""
    p, n = avant[-1:], apres[:1]
    if not p or not n:
        return None
    if cfg.brackets and OUVRANTS.get(p) == n:
        return 1, 1
    if p == n and p in cfg.quotes:
        if _parite(avant, p) % 2 == 1:
            return 1, 1
        if p in cfg.triple and len(avant) - len(avant.rstrip(p)) == 2 == len(apres) - len(apres.lstrip(p)):
            return 1, 1  # ""|"" (reste d'un """|""") : on continue à défaire par paires
    if cfg.angle and p == "<" and n == ">":
        return 1, 1
    if cfg.html and p == ">":
        m = _RE_BALISE_COMPLETE.search(avant)
        if m and apres.lower().startswith("</" + m.group(1).lower() + ">"):
            return len(m.group(0)), len(m.group(1)) + 3
    return None


def on_backspace(avant: str, apres: str, cfg: Cfg) -> Edit | None:
    r = _paire_vide(avant, apres, cfg)
    return Edit(del_before=r[0], del_after=r[1]) if r else None


def on_delete(avant: str, apres: str, cfg: Cfg) -> Edit | None:
    return on_backspace(avant, apres, cfg)


def on_enter(avant: str, apres: str, indent: str, unite: str, cfg: Cfg) -> Edit | None:
    """Entrée entre les deux signes d'une paire : contenu sur sa ligne, indenté."""
    p, n = avant[-1:], apres[:1]
    entre = bool(cfg.brackets and OUVRANTS.get(p) == n and p)
    if not entre and cfg.html and p == ">":
        m = _RE_BALISE_COMPLETE.search(avant)
        entre = bool(m and m.group(1).lower() not in cfg.void
                     and apres.lower().startswith("</" + m.group(1).lower() + ">"))
    if not entre:
        return None
    milieu = "\n" + indent + unite
    return Edit(milieu + "\n" + indent, len(milieu))


# ── Colle GTK (seule partie qui touche à l'interface) ────────────────────
_FENETRE = 2000       # caractères lus de chaque côté sur la ligne : une ligne minifiée ne ralentit rien
_DOC_CARS = 20000     # fenêtre multi-lignes (docstrings, parenthèses ouvertes sur plusieurs lignes)


def installer(view, lang: str | None = None, ext: str | None = None, entree: bool = True):
    """Branche la fermeture automatique sur un Gtk.TextView / GtkSource.View.

    `entree=False` laisse la touche Entrée à l'appelant (champ mono-ligne)."""
    cfg = config(lang, ext)
    if cfg is None:
        return None
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gdk, GLib

    interdits = (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK
                 | Gdk.ModifierType.SUPER_MASK | Gdk.ModifierType.META_MASK)
    declencheurs = set("([{)]}\"'`<>")
    etat = {"touche": False, "nous": False}
    ctrl = Gtk.EventControllerKey()
    ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)

    def _fenetre_doc(buf, it):
        """Texte (multi-lignes, borné) qui précède `it` ; tronqué = début du fichier non atteint."""
        st = it.copy()
        st.backward_chars(_DOC_CARS)
        if st.is_start():
            return buf.get_text(st, it, False), False
        fin = it.copy()   # fenêtre trop courte : le texte entier n'est lu que si une règle le demande
        return buf.get_text(st, it, False), lambda: buf.get_text(buf.get_start_iter(), fin, False)

    def _contexte(buf, doc=False):
        b = buf.get_selection_bounds()
        if b:
            debut, fin = b[0], b[1]
            sel = buf.get_text(debut, fin, False)
        else:
            debut = fin = buf.get_iter_at_mark(buf.get_insert())
            sel = ""
        ld = debut.copy()
        ld.set_line_offset(0)
        lf = fin.copy()
        if not lf.ends_line():
            lf.forward_to_line_end()
        avant = buf.get_text(ld, debut, False)[-_FENETRE:]
        apres = buf.get_text(fin, lf, False)[:_FENETRE]
        ligne = buf.get_text(ld, lf, False)
        indent = ligne[:len(ligne) - len(ligne.lstrip(" \t"))]
        texte_doc, tronque = _fenetre_doc(buf, debut) if doc else (None, False)
        return debut, fin, sel, avant, apres, indent, texte_doc, tronque

    def _appliquer(buf, debut, fin, sel, e: Edit):
        pos = debut.get_offset()
        etat["nous"] = True
        buf.begin_user_action()
        try:
            if e.move:
                buf.place_cursor(buf.get_iter_at_offset(pos + e.move))
            else:
                if sel:
                    buf.delete(debut, fin)
                if e.del_before or e.del_after:
                    a = buf.get_iter_at_offset(pos - e.del_before)
                    z = buf.get_iter_at_offset(pos + e.del_after)
                    buf.delete(a, z)
                    pos -= e.del_before
                if e.text:
                    buf.insert(buf.get_iter_at_offset(pos), e.text)
                c = buf.get_iter_at_offset(pos + e.cursor)
                if e.sel:
                    buf.select_range(c, buf.get_iter_at_offset(pos + e.cursor + e.sel))
                else:
                    buf.place_cursor(c)
        finally:
            buf.end_user_action()
            etat["nous"] = False
        view.scroll_mark_onscreen(buf.get_insert())

    def _regle_caractere(buf, ch):
        debut, fin, sel, avant, apres, _i, doc, tronque = _contexte(buf, doc=True)
        e = on_char(ch, avant, apres, sel, cfg, doc, tronque)
        return (debut, fin, sel, e)

    def _fin_de_touche():
        etat["touche"] = False
        return False

    def _touche(_c, keyval, _kc, state, *_):
        if not view.get_editable() or state & interdits:
            return False
        etat["touche"] = True          # une vraie frappe est en cours (voir _insere)
        GLib.idle_add(_fin_de_touche)
        buf = view.get_buffer()
        if keyval in (Gdk.KEY_BackSpace, Gdk.KEY_Delete, Gdk.KEY_KP_Delete,
                      Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            if buf.get_has_selection():
                return False
            if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not entree:
                return False
            debut, fin, sel, avant, apres, indent, _d, _t = _contexte(buf)
            if keyval == Gdk.KEY_BackSpace:
                e = on_backspace(avant, apres, cfg)
            elif keyval in (Gdk.KEY_Delete, Gdk.KEY_KP_Delete):
                e = on_delete(avant, apres, cfg)
            else:
                if getattr(view, "get_insert_spaces_instead_of_tabs", lambda: True)():
                    larg = getattr(view, "get_indent_width", lambda: -1)()
                    unite = " " * (larg if larg > 0 else getattr(view, "get_tab_width", lambda: 4)())
                else:
                    unite = "\t"
                e = on_enter(avant, apres, indent, unite, cfg)
            if e is None:
                return False
            _appliquer(buf, debut, fin, sel, e)
            return True
        code = Gdk.keyval_to_unicode(keyval)
        if code <= 0 or chr(code) not in declencheurs:
            return False
        debut, fin, sel, e = _regle_caractere(buf, chr(code))
        if e is None:
            if sel:
                etat["touche"] = False   # sélection remplacée par GTK : pas de rattrapage
            return False
        _appliquer(buf, debut, fin, sel, e)
        return True

    def _insere(buf, loc, texte, _n):
        """Signe validé par une touche morte ou une méthode de saisie : GTK l'écrit
        sans passer par `_touche`. On rattrape ce cas seulement pendant une vraie
        frappe (jamais pour un collage, un chargement ou nos propres écritures)."""
        if etat["nous"] or not etat["touche"] or len(texte) != 1 or texte not in declencheurs:
            return
        if not view.get_editable() or buf.get_has_selection():
            return
        pos = loc.get_offset()
        ld = loc.copy()
        ld.set_line_offset(0)
        lf = loc.copy()
        if not lf.ends_line():
            lf.forward_to_line_end()
        doc, tronque = _fenetre_doc(buf, loc)
        e = on_char(texte, buf.get_text(ld, loc, False)[-_FENETRE:],
                    buf.get_text(loc, lf, False)[:_FENETRE], "", cfg, doc, tronque)
        if e is None:
            return
        buf.stop_emission_by_name("insert-text")   # on remplace l'écriture de GTK par la nôtre

        def _plus_tard():
            if buf is view.get_buffer():
                _appliquer(buf, buf.get_iter_at_offset(pos), buf.get_iter_at_offset(pos), "", e)
            return False
        GLib.idle_add(_plus_tard, priority=GLib.PRIORITY_HIGH)

    ctrl.connect("key-pressed", _touche)
    view.add_controller(ctrl)
    view.get_buffer().connect("insert-text", _insere)
    return ctrl
