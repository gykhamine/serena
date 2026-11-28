"""Extraction automatique des f-strings de l'interface — complète
i18n_extract.py (qui, par conception, ignore les f-strings : voir sa
docstring). Même principe : on ne modifie AUCUN fichier .py ici, on repère
juste par regex les f-strings affichées à l'utilisateur (label=f"...",
title=f"...", .set_text(f"...") etc.) et on les ajoute au MÊME fichier
fr.json que i18n_extract.py — un seul catalogue pour tout le texte UI,
littéraux et f-strings confondus.

Différence avec les littéraux simples : une f-string mélange du texte
traduisible et du code Python (les expressions entre accolades) qu'on ne
peut évidemment pas déplacer dans le JSON. La valeur stockée n'est donc pas
le texte affiché mais un GABARIT compatible str.format(), où chaque
expression devient un emplacement positionnel :

    f"Bonjour {nom}, vous avez {age} ans"
        -> gabarit stocké : "Bonjour {0}, vous avez {1} ans"
        -> code patché     : tf("cle", nom, age)

Le traducteur peut réordonner les {0}/{1}/... dans le gabarit selon la
grammaire de sa langue ; les expressions elles-mêmes ne bougent jamais du
code source. La reconstruction finale (tf() dans i18n.py) fait simplement
gabarit_traduit.format(*expressions) — c'est la "reconstruction dynamique"
depuis le même catalogue JSON que les textes littéraux.

Limites assumées (repérage par regex + balayage de caractères, pas un vrai
parseur Python) :
  - une seule ligne par f-string (pas de f-string multiligne/triple-quotée)
  - les guillemets à l'intérieur d'une expression doivent différer du
    guillemet englobant la f-string (convention déjà suivie dans tout le
    code : f"... {d['clé']} ...")
  - format-spec dynamique imbriqué (f"{x:{largeur}}") : supporté au mieux,
    non garanti dans les cas très tordus

Usage :
    python3 -m gykhamine_studio.i18n_extract_fstrings [dossier_source] [--out sortie.json]
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from i18n_extract import (
    _KWARGS, _METHODS, _CALL_FUNCS, _RE_HAS_LETTER, _is_translatable, _is_implicit_concat,
    _valid_match_context, EXCLUDED_FILES,
)
import re

# Préfixe f-string : f, F, fr, fR, Fr, FR, rf, rF, Rf, RF
_FPREFIX = r"(?:[fF][rR]?|[rR][fF])"

_RE_KWARG_F = re.compile(
    r'\b(?P<kw>' + "|".join(_KWARGS) + r')\s*=\s*'
    r'(?P<prefix>' + _FPREFIX + r')'
    r'(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)'
)

_RE_METHOD_F = re.compile(
    r'\.(?P<m>' + "|".join(_METHODS) + r')\(\s*'
    r'(?P<prefix>' + _FPREFIX + r')'
    r'(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)'
)

_RE_CALL_F = re.compile(
    r'\b(?P<fn>' + "|".join(_CALL_FUNCS) + r')\(\s*'
    r'(?P<prefix>' + _FPREFIX + r')'
    r'(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)'
)


def split_fstring(text: str) -> list[tuple]:
    """Découpe le CONTENU d'une f-string (sans préfixe f/rf ni guillemets)
    en segments ('lit', texte) pour le texte fixe et ('expr', code,
    conversion, spec) pour chaque {expression}. `conversion` vaut
    'r'/'s'/'a' ou None ; `spec` est le format-spec brut (après le ':') ou
    None. Les accolades doublées {{ }} redeviennent du texte littéral simple.

    Balayage caractère par caractère (une regex seule ne peut pas apparier
    des accolades imbriquées sans risquer de couper une expression au
    mauvais endroit) : on suit la profondeur des parenthèses/crochets/
    accolades ouvertes par l'expression elle-même pour savoir quand un ':'
    ou un '!' est bien le séparateur de la f-string et pas un ':' de
    slicing/dict ou un '!=' de comparaison."""
    segments: list[tuple] = []
    buf: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '{' and i + 1 < n and text[i + 1] == '{':
            buf.append('{'); i += 2; continue
        if ch == '}' and i + 1 < n and text[i + 1] == '}':
            buf.append('}'); i += 2; continue
        if ch == '{':
            if buf:
                segments.append(('lit', ''.join(buf))); buf = []
            i += 1
            code_start = i
            depth = 0
            quote = None
            conversion = None
            spec = None
            code_end = None
            while i < n:
                c = text[i]
                if quote:
                    if c == '\\':
                        if spec is not None:
                            spec += text[i:i + 2]
                        i += 2
                        continue
                    if c == quote:
                        quote = None
                    if spec is not None:
                        spec += c
                    i += 1
                    continue
                if c in ('"', "'"):
                    quote = c
                    if spec is not None:
                        spec += c
                    i += 1
                    continue
                if c in '([{':
                    depth += 1
                    if spec is not None:
                        spec += c
                    i += 1
                    continue
                if c in ')]}':
                    if c == '}' and depth == 0:
                        if code_end is None:
                            code_end = i
                        break
                    depth -= 1
                    if spec is not None:
                        spec += c
                    i += 1
                    continue
                if depth == 0 and spec is None and conversion is None and c == '!' \
                        and i + 1 < n and text[i + 1] in 'rsa' \
                        and (i + 2 >= n or text[i + 2] in ':}'):
                    code_end = i
                    conversion = text[i + 1]
                    i += 2
                    continue
                if depth == 0 and spec is None and c == ':':
                    if code_end is None:
                        code_end = i
                    spec = ''
                    i += 1
                    continue
                if spec is not None:
                    spec += c
                i += 1
            if code_end is None:
                code_end = i
            code = text[code_start:code_end].strip()
            segments.append(('expr', code, conversion, spec))
            i += 1  # saute l'accolade fermante de l'expression
            continue
        buf.append(ch)
        i += 1
    if buf:
        segments.append(('lit', ''.join(buf)))
    return segments


def template_and_args(text: str) -> tuple[str, list[str], bool]:
    """À partir du contenu brut d'une f-string, construit (gabarit
    str.format, liste des expressions dans l'ordre, traduisible ?).
    `traduisible` est déterminé sur le texte littéral SEUL (comme
    i18n_extract._is_translatable) : une f-string sans aucun mot fixe
    (ex. f"{a}{b}") n'a rien à traduire, on la laisse intacte."""
    segments = split_fstring(text)
    parts: list[str] = []
    args: list[str] = []
    literal_concat = []
    for seg in segments:
        if seg[0] == 'lit':
            lit = seg[1]
            literal_concat.append(lit)
            parts.append(lit.replace('{', '{{').replace('}', '}}'))
        else:
            _, code, conversion, spec = seg
            idx = len(args)
            args.append(code)
            piece = '{' + str(idx)
            if conversion:
                piece += '!' + conversion
            if spec is not None:
                piece += ':' + spec
            piece += '}'
            parts.append(piece)
    template = ''.join(parts)
    translatable = _is_translatable(''.join(literal_concat))
    return template, args, translatable


def extract_file(path: Path, root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return found
    rel = path.relative_to(root).as_posix()
    lines = content.splitlines()

    for lineno, line in enumerate(lines, start=1):
        for rx in (_RE_KWARG_F, _RE_METHOD_F, _RE_CALL_F):
            for m in rx.finditer(line):
                raw = m.group("text")
                if not _valid_match_context(line, m.start()):
                    continue
                if _is_implicit_concat(lines, lineno - 1, m.end()):
                    continue
                template, args, translatable = template_and_args(raw)
                if not translatable:
                    continue
                key = f"{rel}:{lineno}:{m.start('text')}"
                found[key] = template
    return found


def extract_dir(source_dir: Path) -> dict[str, str]:
    catalog: dict[str, str] = {}
    for py_file in sorted(source_dir.rglob("*.py")):
        if "__pycache__" in py_file.parts or "base_projects" in py_file.parts or "patchs" in py_file.parts or py_file.name in EXCLUDED_FILES:
            continue
        catalog.update(extract_file(py_file, source_dir))
    return catalog


def main():
    parser = argparse.ArgumentParser(description="Extrait les gabarits de f-strings UI dans le même JSON de langue de référence.")
    parser.add_argument("source_dir", nargs="?", default=".", help="Dossier source à scanner (par défaut: .)")
    parser.add_argument("--out", default="fr.json", help="Fichier JSON de sortie (défaut: fr.json — le même que i18n_extract.py)")
    args = parser.parse_args()

    source_dir = Path(args.source_dir).resolve()
    out_path = Path(args.out)

    catalog = extract_dir(source_dir)

    # Fusion : on ne touche jamais aux clés déjà présentes (littéraux extraits
    # par i18n_extract.py, ou gabarits déjà ajustés à la main), on ajoute
    # seulement les nouvelles.
    if out_path.is_file():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
        for key, template in catalog.items():
            existing.setdefault(key, template)
        catalog = existing

    out_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    print(f"{len(catalog)} entrées dans le catalogue (littéraux + f-strings) → {out_path}")


if __name__ == "__main__":
    main()
