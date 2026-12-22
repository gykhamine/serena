"""Palette unique + analyse des ÉLÉMENTS d'un langage (Python, JavaScript, C/C++).
=================================================================================
Demande du 02/11/2026 : dans tous les éditeurs no-code, colorier les ÉLÉMENTS (pas le texte) comme le ferait un
éditeur de code — module, point, méthode, attribut, fonction, variable, donnée, type... chacun d'une couleur
différente, et la MÊME couleur dans le code et dans le no-code.

Source unique des couleurs : PALETTE (legal/gtksource_schemes/gy-dark.xml en reprend les teintes pour les styles
GtkSource de base). Trois usages, aucune logique dupliquée :
  - markup(texte, lang)        -> Pango markup (indicateurs des champs no-code : NoCodeSyntaxEntry) ;
  - colorier_tampon(buf, lang) -> tags posés par-dessus un GtkSource.Buffer (module/point/méthode/variable que les
                                  définitions de langage GtkSourceView ne distinguent pas) ;
  - colorier_element(w, genre) -> classe CSS « gy-el-<genre> » sur un champ/étiquette no-code (css() la définit).
Langages sans analyseur (CSS, HTML, shell...) : tokenize() rend None et l'appelant garde l'affichage d'origine.
"""
from __future__ import annotations

import colorsys
import html
import re
import weakref

PALETTE = {
    "keyword": "#c678dd", "module": "#4ec9b0", "dot": "#ff79c6", "function": "#61afef", "builtin": "#29b6f6",
    "method": "#e5c07b", "attribute": "#9cdcfe", "variable": "#e06c75", "constant": "#fd971f", "number": "#d19a66",
    "string": "#98c379", "type": "#66d9ef", "decorator": "#b392f0", "operator": "#abb2bf", "punct": "#7f848e",
    "comment": "#5c6370",
}
_ITALIQUE = ("comment", "builtin")
_FAM = {"python": "python", "python3": "python", "py": "python", "js": "js", "javascript": "js", "jsx": "js",
        "typescript": "js", "ts": "js", "c": "c", "cpp": "c", "c++": "c", "chdr": "c", "cpphdr": "c", "objc": "c"}
_KW = {
    "python": "and as assert async await break class continue def del elif else except finally for from global if "
              "import in is lambda nonlocal not or pass raise return try while with yield match case",
    "js": "async await break case catch class const continue debugger default delete do else export extends finally "
          "for from function if import in instanceof let new of return static super switch this throw try typeof "
          "var void while with yield",
    "c": "break case const continue default do else enum extern for goto if inline register return sizeof static "
         "struct switch typedef union volatile while class namespace template typename public private protected "
         "virtual using new delete try catch throw this operator constexpr override final auto",
}
_CONST = {"python": "True False None", "js": "true false null undefined NaN Infinity", "c": "true false NULL nullptr"}
_BUILTIN = {
    "python": "print len range int str float bool list dict set tuple open type isinstance enumerate zip map filter "
              "sorted sum min max abs round input super getattr setattr hasattr repr iter next any all id hash format",
    "js": "parseInt parseFloat setTimeout setInterval clearTimeout alert require isNaN fetch",
    "c": "printf scanf malloc free calloc realloc strlen strcpy strcmp memcpy memset puts fopen fclose exit",
}
_MODULES = {
    "python": "os sys re json math time datetime random pathlib subprocess collections itertools functools typing "
              "shutil logging threading asyncio socket hashlib base64 csv sqlite3 uuid string io copy glob struct "
              "gi Gtk Gdk GLib Gio Adw GtkSource Pango django np pd",
    "js": "console Math JSON Object Array Promise document window Date Number String Intl Reflect localStorage "
          "navigator location process module exports",
    "c": "std",
}
_TYPES = {
    "python": set("int str float bool list dict set tuple bytes object".split()), "js": set(),
    "c": set("int char void float double long short unsigned signed bool size_t uint8_t uint16_t uint32_t uint64_t "
             "int8_t int16_t int32_t int64_t string vector".split()),
}

_STR = (r"(?P<s>[rRbBfFuU]{0,2}(?:\"\"\"[\s\S]*?(?:\"\"\"|\Z)|'''[\s\S]*?(?:'''|\Z)|`[^`]*`?"
        r"|\"(?:\\.|[^\"\\\n])*\"?|'(?:\\.|[^'\\\n])*'?))")
_COMMUN = (r"(?P<n>\b0[xX][0-9a-fA-F]+\b|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)|(?P<i>[A-Za-z_$][\w$]*)|(?P<t>__DOT__)"
           r"|(?P<o>[-+*/%=<>!&|^~?:]+)|(?P<u>[()\[\]{},;])|(?P<w>\s+)|(?P<x>.)")
_POINT = {"python": r"\.", "js": r"\?\.|\.", "c": r"->|::|\."}   # le « point » de chaque langage (-> et :: en C/C++)
_RX = {
    "python": re.compile(r"(?P<c>#[^\n]*)|" + _STR + r"|(?P<d>@[A-Za-z_][\w.]*)|" + _COMMUN.replace("__DOT__", _POINT["python"])),
    "js": re.compile(r"(?P<c>//[^\n]*|/\*[\s\S]*?(?:\*/|\Z))|" + _STR + "|" + _COMMUN.replace("__DOT__", _POINT["js"])),
    "c": re.compile(r"(?P<c>//[^\n]*|/\*[\s\S]*?(?:\*/|\Z))|(?P<d>#[ \t]*\w+)|" + _STR + "|"
                    + _COMMUN.replace("__DOT__", _POINT["c"])),
}
_GROUPES = {"c": "comment", "s": "string", "d": "decorator", "n": "number", "t": "dot", "o": "operator",
            "u": "punct", "w": "plain", "x": "operator"}
_SUIVANT = re.compile(r"[ \t]*(.)", re.S)


def famille(lang) -> str | None:
    """'python' | 'js' | 'c' | None (langage sans analyseur) à partir d'un identifiant de langage de l'app."""
    return _FAM.get((lang or "").lower())


def tokenize(text: str, lang):
    """Liste de (genre, texte) couvrant tout le texte — ou None si le langage n'a pas d'analyseur."""
    fam = famille(lang)
    if fam is None or not text:
        return None if fam is None else []
    kw, cst, bi, mods = (set(_KW[fam].split()), set(_CONST[fam].split()), set(_BUILTIN[fam].split()),
                         set(_MODULES[fam].split()))
    if fam == "python":
        mods |= set(re.findall(r"^[ \t]*(?:import|from)[ \t]+(\w+)", text, re.M))
    out, prev, chaine_module, imp = [], ("plain", ""), False, None
    for m in _RX[fam].finditer(text):
        g = m.lastgroup
        s = m.group()
        if g != "i":
            genre = _GROUPES[g]
            if genre == "plain":
                if "\n" in s:
                    imp = None
            elif genre != "dot":
                chaine_module = False
            out.append((genre, s))
            if genre != "plain":
                prev = (genre, s)
            continue
        nxt = _SUIVANT.match(text, m.end())
        nxt = nxt.group(1) if nxt else ""
        if s in kw:
            genre = "keyword"
            if fam == "python" and s in ("from", "import"):
                imp = "mod" if s == "from" else ("noms" if imp == "mod" else "mod")
        elif s in cst:
            genre = "constant"
        elif imp and prev == ("keyword", "as"):
            genre = "variable"
        elif imp and prev[0] != "dot" or imp and chaine_module:
            genre = "attribute" if imp == "noms" else "module"
        elif prev[0] == "keyword" and prev[1] in ("def", "function"):
            genre = "function"
        elif prev[0] == "keyword" and prev[1] in ("class", "struct", "enum", "union", "interface"):
            genre = "type"
        elif prev[0] == "dot":
            genre = "module" if chaine_module and nxt in (".", ":") else ("method" if nxt == "(" else "attribute")
        elif s in _TYPES[fam] and nxt != "(":
            genre = "type"
        elif s in mods:
            genre = "module"
        elif nxt == "(":
            genre = "builtin" if s in bi else ("type" if s[0].isupper() else "function")
        elif s[0].isupper() and not s.isupper():
            genre = "type"
        elif s.isupper() and len(s) > 1:
            genre = "constant"
        else:
            genre = "variable"
        chaine_module = genre == "module"
        out.append((genre, s))
        prev = (genre, s)
    return out


FOND = {True: "#ffffff", False: "#1a1c1f"}   # fond des champs et pastilles no-code : blanc / sombre, jamais un aplat de couleur
CONTRASTE_MIN = 7.0                          # rapport WCAG AAA : lisible même sur un écran médiocre ou vu de biais


def contraste(a: str, b: str) -> float:
    """Rapport de contraste WCAG entre deux couleurs « #rrggbb » (1 = invisible, 21 = noir sur blanc)."""
    def lum(h):
        r, g, v = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        return 0.2126 * r + 0.7152 * g + 0.0722 * v
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def lisible(c: str, clair: bool) -> str:
    """La même teinte, foncée (thème clair) ou éclaircie (thème sombre) jusqu'au contraste voulu avec le fond."""
    teinte, lum, sat = colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    while contraste(c, FOND[clair]) < CONTRASTE_MIN and 0.0 < lum < 1.0:
        lum = max(0.0, lum - 0.02) if clair else min(1.0, lum + 0.02)
        c = "#%02x%02x%02x" % tuple(round(v * 255) for v in colorsys.hls_to_rgb(teinte, lum, sat))
    return c


def couleur(genre: str):
    """Couleur d'un élément selon le thème du système : teinte de PALETTE ajustée pour rester lisible sur le fond.
    Thème illisible (tests hors GTK) : thème sombre."""
    c = PALETTE.get(genre)
    try:
        from ...styles_unifie import est_clair
        clair = est_clair()
    except Exception:  # noqa: BLE001
        clair = False
    return lisible(c, clair) if c else c


_TAGS = weakref.WeakKeyDictionary()   # tag -> genre : permet de recolorier les tampons déjà ouverts au changement de thème


_ETIQUETTES = weakref.WeakSet()   # étiquettes Pango colorées : leurs couleurs sont écrites dans le balisage, il faut le refaire


def poser_markup(etiquette, fabrique) -> None:
    """Balisage coloré qui SUIT le thème : `fabrique()` le reconstruit à chaque bascule clair / sombre."""
    etiquette._gy_markup = fabrique
    _ETIQUETTES.add(etiquette)
    etiquette.set_markup(fabrique())


def appliquer_theme() -> None:
    """Thème du système changé : recolore les tags d'éléments et les étiquettes déjà affichées."""
    for etiquette in list(_ETIQUETTES):
        if etiquette._gy_markup:
            etiquette.set_markup(etiquette._gy_markup())
    for tag, genre in list(_TAGS.items()):
        tag.set_property("foreground", couleur(genre))


def markup(text: str, lang):
    """Pango markup d'un fragment de code (un <span> par élément) — None si le langage n'a pas d'analyseur."""
    toks = tokenize(text, lang)
    if toks is None:
        return None
    res = []
    for genre, s in toks:
        e = html.escape(s, quote=False)
        c = couleur(genre)
        style = ' style="italic"' if genre in _ITALIQUE else ""
        res.append(e if not c else f'<span foreground="{c}"{style}>{e}</span>')
    return "".join(res)


def colorier_element(widget, genre: str):
    """Colorie un champ/une étiquette no-code selon l'élément qu'il représente (classe CSS définie par css())."""
    widget.add_css_class(f"gy-el-{genre}")
    return widget


def mot_cle(texte: str, **kw):
    """Étiquette de MOT-CLÉ no-code (SI, POUR, TANT QUE, def...) à la couleur « keyword ». kw = options de Gtk.Label."""
    from gi.repository import Gtk
    return colorier_element(Gtk.Label(label=texte, **kw), "keyword")


def bloc_mot_cle(bloc):
    """Colore le BLOC no-code qui porte un mot-clé : le mot-clé vit dans l'espace du bloc, c'est donc le bloc
    (filet à gauche, couleur « keyword ») qui signale la structure."""
    bloc.add_css_class("gy-bloc-kw")
    return bloc


def _tag(buf, genre):
    """Tag « gy-<genre> » du tampon (créé une fois) : couleur de PALETTE, italique pour commentaires et natives."""
    tag = buf.get_tag_table().lookup(f"gy-{genre}")
    if tag is None:
        tag = buf.create_tag(f"gy-{genre}", foreground=couleur(genre))
        _TAGS[tag] = genre
        if genre in _ITALIQUE:
            from gi.repository import Pango
            tag.set_property("style", Pango.Style.ITALIC)
    return tag


def colorier_carte(buf) -> None:
    """Carte structurelle (nom, lignes « ├── » d'entrées, ligne « └── » de sortie) : le nom, chaque paramètre et le type
    de sortie prennent la couleur de leur élément — jamais le texte entier d'une seule couleur."""
    debut, fin = buf.get_bounds()
    pos, spans = 0, []
    for i, ligne in enumerate(buf.get_text(debut, fin, True).split("\n")):
        if i == 0:
            mot, _, reste = ligne.partition(" ")
            if reste and mot in ("class", "struct", "union", "enum", "interface"):
                spans += [(pos, len(mot), "keyword"), (pos + len(mot) + 1, len(reste), "type")]
            elif ligne:
                spans.append((pos, len(ligne), "function"))
        elif ligne.startswith(("  ├── ", "  └── ")):
            reste, ici = ligne[6:], pos + 6
            for genre, s in tokenize(reste, "python") or []:
                spans.append((ici, len(s), genre))
                ici += len(s)
        pos += len(ligne) + 1
    for p0, n, genre in spans:
        if genre in PALETTE:
            buf.apply_tag(_tag(buf, genre), buf.get_iter_at_offset(p0), buf.get_iter_at_offset(p0 + n))


def colorier_tampon(buf, lang) -> None:
    """Pose, par-dessus la coloration GtkSource, les tags d'éléments (module, point, méthode, variable...) sur un
    GtkSource.Buffer. Idempotent : un nouvel appel ne fait que changer le langage (le tampon est réutilisé)."""
    buf._gy_lang = lang
    if getattr(buf, "_gy_cable", False):
        return
    buf._gy_cable = True
    from gi.repository import GLib
    tags = {genre: _tag(buf, genre) for genre in PALETTE}
    etat = {"id": 0}

    def appliquer():
        etat["id"] = 0
        debut, fin = buf.get_bounds()
        for tag in tags.values():
            buf.remove_tag(tag, debut, fin)
        texte = buf.get_text(debut, fin, True)
        toks = tokenize(texte, buf._gy_lang) if len(texte) < 120000 else None
        pos = 0
        for genre, s in toks or []:
            if genre in tags:
                buf.apply_tag(tags[genre], buf.get_iter_at_offset(pos), buf.get_iter_at_offset(pos + len(s)))
            pos += len(s)
        return False

    def planifier(*_a):
        if not etat["id"]:
            etat["id"] = GLib.timeout_add(120, appliquer)

    buf.connect("changed", planifier)
    planifier()


def css(clair: bool = False) -> str:
    """CSS des classes « gy-el-<genre> » + pastilles d'expression (priorité utilisateur). Les pastilles ont TOUTES le fond neutre
    du thème : la couleur ne porte que sur le texte et le filet, jamais sur un aplat qui avalerait le texte."""
    pal = {k: lisible(c, clair) for k, c in PALETTE.items()}
    fond, texte, discret = FOND[clair], ("#000000" if clair else "#ffffff"), ("#3f4348" if clair else "#c3c8cf")
    r = "".join(f".gy-el-{k}, .gy-el-{k} text {{ color: {c}; }}\n" for k, c in pal.items())
    for pastille, c in (("variable", pal["variable"]), ("value", texte), ("operator", texte),
                        ("connector", pal["keyword"]), ("modifier", pal["keyword"])):
        r += f".nocode-chip-{pastille} {{ background-color: {fond}; color: {c}; border: 1px solid {c}; }}\n"
    r += f".nocode-chip-row {{ background-color: {fond}; }}\n"
    r += f".nocode-chip-empty, .nocode-field-empty {{ background-color: {fond}; color: {discret}; border-color: {discret}; }}\n"
    r += f".gy-bloc-kw {{ border-left: 3px solid {pal['keyword']}; }}\n"
    return r
