"""Extraction automatique des textes de l'interface — génère le fichier de
langue de référence (fr.json) à partir du code source, par regex.

Principe : on ne modifie AUCUN fichier .py. On repère juste, par regex, tous
les textes affichés à l'utilisateur (label=, title=, set_text("..."), etc.)
et on les copie dans un JSON clé → texte. La clé encode l'endroit exact où le
texte a été trouvé (fichier:ligne) : au runtime, i18n.py peut donc réafficher
la bonne traduction sans qu'on ait touché une seule ligne des widgets.

Limites assumées (voir README ci-dessous) : seuls les littéraux de chaîne
"..."/'...' sont capturés — pas les f-strings, pas les chaînes construites
par concaténation ou variable. C'est voulu ici : traduire une f-string
demande de comprendre sa structure, ce qu'une simple regex de repérage ne
peut pas garantir sans risquer de casser du code — voir le module compagnon
i18n_extract_fstrings.py, qui fait ce travail séparément (balayage de
caractères pour découper l'expression) et écrit dans le MÊME fr.json.

Usage :
    python3 -m gykhamine_studio.i18n_extract [dossier_source] [--out sortie.json]
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

# Attributs/appels GTK dont la chaîne est un texte visible par l'utilisateur.
# (nom_kwarg=  OU  .methode("..."))
# Liste élargie (passe complète) : heading/body/tooltip/message/welcome
# ajoutés après audit du projet (Adw.MessageDialog heading=/body=,
# tooltip= des builders no-code, message= des toasts/dialogues de
# confirmation, welcome= des messages d'accueil IA).
_KWARGS = ("label", "title", "text", "tooltip_text", "placeholder_text", "subtitle",
           "heading", "body", "tooltip", "message", "welcome")
_METHODS = ("set_label", "set_title", "set_text", "set_tooltip_text",
            "set_placeholder_text", "set_subtitle", "set_markup",
            "set_heading", "set_body", "set_message")

# Fonctions dont le PREMIER argument positionnel est un texte affiché à
# l'utilisateur (toasts) — pas un kwarg ni une méthode, donc un 3e motif de
# repérage séparé de _RE_KWARG/_RE_METHOD.
_CALL_FUNCS = ("show_toast", "_show_toast", "_toast", "toast_cb")

# kwarg="texte"  (ex. label="Enregistrer", title="Réglages")
_RE_KWARG = re.compile(
    r'\b(?P<kw>' + "|".join(_KWARGS) + r')\s*=\s*'
    r'(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)'
)

# .methode("texte")  (ex. .set_label("Enregistrer"))
_RE_METHOD = re.compile(
    r'\.(?P<m>' + "|".join(_METHODS) + r')\(\s*'
    r'(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)'
)

# fonction("texte")  (ex. show_toast("Projet enregistré"))
_RE_CALL = re.compile(
    r'\b(?P<fn>' + "|".join(_CALL_FUNCS) + r')\(\s*'
    r'(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)'
)

# Fichiers exclus car ils contiennent des ÉCHANTILLONS de code Python/Django
# comme TEXTE LITTÉRAL (générateurs de documentation/cours) — leurs chaînes
# ressemblent syntaxiquement à du vrai code (kwarg=, virgules, indentation)
# mais ne sont que des exemples pédagogiques, jamais exécutés tels quels ;
# les y toucher casserait le texte affiché dans les fiches de cours.
#
# native_ir.py / js_ir.py (correctif 23/09) : MÊME catégorie de faux
# positif, cause différente — ces deux modules définissent des IR de code
# (NativeNode/JsNode/ClassMember) dont un champ dataclass s'appelle aussi
# `text=` (coïncidence de nom avec un vrai texte de widget GTK). Les
# fonctions squelette (new_if/new_for/new_while/new_try/new_class, etc.)
# posent ce `text=` avec du VRAI CODE C/C++/JS à insérer tel quel dans le
# fichier de l'utilisateur (`// TODO`, `public:`, `private:`,
# `console.error(e);`, `int m_valeur = 0;`, le préfixe `case ` d'un
# switch...) — jamais un texte lu par l'utilisateur. Ce n'est PAS
# multilingue par nature : `public:`/`private:` sont des mots-clés du
# langage, pas une étiquette d'interface — une traduction ici casserait
# silencieusement le code généré (C++ invalide). Ne jamais repatcher ces
# deux fichiers ; le texte y reste et doit rester en dur dans le code.
EXCLUDED_FILES = {"generer_cours_django.py", "native_ir.py", "js_ir.py", "shell_ir.py"}
_RE_HAS_LETTER = re.compile(r"[A-Za-zÀ-ÿ]")
_RE_LOOKS_LIKE_CODE = re.compile(r"^[a-z_][a-z0-9_]*$")  # ex. "default", "dark" : clés internes, pas du texte UI

# Textes explicitement exclus de la traduction — le titre affiché juste à
# côté du logo dans le header (app/core.py), qui doit rester tel quel dans
# toutes les langues (nom de la plateforme, pas un texte d'interface).
EXCLUDED_TEXTS = {"GYKHAMINE PLATFORME"}


def _valid_match_context(line: str, start: int) -> bool:
    """Rejette un match dont le caractère non blanc juste avant est un
    guillemet — signe que "kwarg=" / ".methode(" / "fonction(" repéré par
    la regex n'est pas du VRAI code Python mais du texte HTML/JS généré à
    l'intérieur d'une autre chaîne (ex. un f-string qui construit
    `title=\"...\"` comme attribut HTML : la regex, purement textuelle, ne
    peut pas distinguer ce cas d'un vrai kwarg sans un vrai parseur). En
    Python valide, un kwarg/appel est toujours précédé de '(', ',', ';',
    un opérateur, ou un début de ligne/statement — jamais directement d'un
    guillemet."""
    j = start - 1
    while j >= 0 and line[j] in " \t":
        j -= 1
    return not (j >= 0 and line[j] in "\"'")


def _is_translatable(text: str) -> bool:
    if not text or not text.strip():
        return False
    if text in EXCLUDED_TEXTS:
        return False
    if not _RE_HAS_LETTER.search(text):
        return False
    if _RE_LOOKS_LIKE_CODE.match(text):
        return False
    return True


def extract_file(path: Path, root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return found
    rel = path.relative_to(root).as_posix()
    lines = content.splitlines()

    for lineno, line in enumerate(lines, start=1):
        for rx in (_RE_KWARG, _RE_METHOD, _RE_CALL):
            for m in rx.finditer(line):
                text = m.group("text")
                if not _is_translatable(text):
                    continue
                if not _valid_match_context(line, m.start()):
                    continue
                if _is_implicit_concat(lines, lineno - 1, m.end()):
                    continue  # "a" "b" adjacents = un seul littéral Python, on ne coupe pas dedans
                key = f"{rel}:{lineno}:{m.start('text')}"
                found[key] = text
    return found


_RE_CONCAT_NEXT = re.compile(r'^[a-zA-Z]{0,2}["\']')  # ex. "b, 'texte, f"texte, rf'texte


def _is_implicit_concat(lines: list[str], line_idx: int, end_col: int) -> bool:
    """True si, juste après la fin du littéral trouvé (end_col sur la ligne
    lines[line_idx]), le prochain caractère non blanc — sur cette ligne ou
    une des suivantes si la ligne est épuisée — ouvre un autre littéral
    (guillemet nu OU préfixé f/F/r/R/b/B/u/U, ex. f"..."). C'est le signe
    d'une concaténation adjacente Python ("a" "b" == "ab", ou "a" f"b{x}"),
    qu'on ne doit jamais couper au milieu (extraction ou patch). Le préfixe
    doit aussi être reconnu, sinon une f-string adjacente (f"...") sur la
    ligne suivante n'est pas détectée comme continuation — seul son "f" est
    vu, pas le guillemet qui suit — et on coupe au mauvais endroit."""
    rest = lines[line_idx][end_col:].lstrip()
    while not rest:
        line_idx += 1
        if line_idx >= len(lines):
            return False
        rest = lines[line_idx].lstrip()
    return bool(_RE_CONCAT_NEXT.match(rest))


def extract_dir(source_dir: Path) -> dict[str, str]:
    catalog: dict[str, str] = {}
    for py_file in sorted(source_dir.rglob("*.py")):
        if "__pycache__" in py_file.parts or "base_projects" in py_file.parts or "patchs" in py_file.parts or py_file.name in EXCLUDED_FILES:
            continue
        catalog.update(extract_file(py_file, source_dir))
    return catalog


def main():
    parser = argparse.ArgumentParser(description="Extrait les textes UI en un JSON de langue de référence.")
    parser.add_argument("source_dir", nargs="?", default=".", help="Dossier source à scanner (par défaut: .)")
    parser.add_argument("--out", default="fr.json", help="Fichier JSON de sortie (défaut: fr.json)")
    args = parser.parse_args()

    source_dir = Path(args.source_dir).resolve()
    out_path = Path(args.out)

    catalog = extract_dir(source_dir)

    # Fusion avec un fr.json existant : on garde les traductions déjà
    # ajustées à la main pour les clés qui existent encore, on ajoute les
    # nouvelles, on n'écrase jamais une valeur déjà présente.
    if out_path.is_file():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
        for key, text in catalog.items():
            existing.setdefault(key, text)
        catalog = existing

    out_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    print(f"{len(catalog)} textes extraits → {out_path}")


if __name__ == "__main__":
    main()
