"""doc_blocs — découpe un texte de documentation (page `man`, aide `help`, docstring `__doc__`) en BLOCS lisibles (analyse pure, sans GTK).

Un bloc = une section ou une option/un paramètre : on n'envoie ainsi à l'IA (explication dans l'explorateur de dépendances,
traduction dans le manuel système — widgets/manuel_systeme.py) que le morceau voulu, jamais la page entière (lent et fastidieux).

Mise en forme : `nettoyer` seulement (ANSI, surimpression man, tabulations, espaces de fin, lignes vides en trop). Les retours à la ligne
du texte source sont CONSERVÉS tels quels : ce sont ceux de l'auteur de la docstring (les « \\n » de `__doc__`), jamais déduits d'une
longueur de ligne ; aucune ligne n'est recollée ni coupée.
"""
from __future__ import annotations
import inspect
import re
import textwrap

from ..i18n import t

_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]|.\x08")   # séquences ANSI et surimpression man (caractère + retour arrière)
_TITRE = re.compile(r"^(?:[A-Z][A-Z0-9 _/&.-]{1,40}|[A-Za-zÀ-ÿ][\w ()/-]{0,40}:)$")   # « DESCRIPTION », « SEE ALSO », « Options: »
_OPT = re.compile(r"-{1,2}[\w?@+]")   # début d'une option : -a, --all, -@
_ENTETE = re.compile(r"[\w.+-]+\(\d\w*\)\s.*\S")   # première ligne d'une page man : « LS(1)    User Commands    LS(1) »
_PIED = re.compile(r".*\(\d\w*\)")   # dernière ligne : « GNU coreutils 9.4    March 2024    LS(1) »
_GOOGLE = re.compile(r"(?:Args|Arguments|Parameters|Returns?|Yields?|Raises|Examples?|Notes?|Attributes|See Also|Usage|Warning|References)\s*:", re.I)
_SOULIGNE = re.compile(r"[-=~^]{3,}")   # soulignement d'un titre de section numpydoc
COURT = 15   # une docstring d'au plus COURT lignes reste d'un seul bloc


def _indent(ligne: str) -> int:
    return len(ligne) - len(ligne.lstrip())


def nettoyer(texte: str) -> str:
    """Texte brut -> texte propre : ANSI et surimpression retirés, fins de ligne normalisées, tabulations en espaces,
    espaces de fin retirés, jamais plus d'une ligne vide d'affilée."""
    brut = _ANSI.sub("", (texte or "").replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n")).expandtabs(8)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(l.rstrip() for l in brut.split("\n"))).strip("\n")


def _court(corps: str, n: int = 60) -> str:
    ligne = re.sub(r"\s+", " ", corps.split("\n", 1)[0]).strip()
    return ligne if len(ligne) <= n else ligne[:n - 1] + "…"


def _entrees(titre: str, lignes: list[str]) -> list[tuple[str, str]]:
    """Une section -> un bloc par entrée : option (-a, --all), paramètre, sous-commande ou paragraphe. Une entrée commence à
    l'indentation de base après une ligne vide ou après une description plus indentée, ou sur une option. Une ligne seule
    terminée par « : » (« Options: ») n'est pas un bloc : elle préfixe le titre des entrées suivantes."""
    ne = [l for l in lignes if l.strip()]
    if not ne:
        return []
    debuts = [_indent(l) for i, l in enumerate(lignes) if l.strip() and i and not lignes[i - 1].strip()]   # début de paragraphe : la 1re ligne (« cd: cd [-L] ») n'en fixe pas l'indentation
    base, blocs, cur, sous, prec_ind, prec_vide = min(debuts or map(_indent, ne)), [], [], "", 0, True

    def clore():
        nonlocal cur, sous
        corps = textwrap.dedent("\n".join(cur)).strip("\n")
        cur = []
        if not corps:
            return
        prem, _, reste = corps.partition("\n")
        if prem.endswith(":") and (not reste.strip() or (_indent(reste.lstrip("\n")) <= _indent(prem) and not _OPT.match(reste.strip()))):
            sous, corps = prem.rstrip(":"), reste.strip("\n")   # « Options: » / « Exit Status: » : sous-titre, le texte qui suit reste un bloc
            if not corps:
                return
        blocs.append((" › ".join(x for x in (titre, sous, _court(corps)) if x), corps))

    for l in lignes:
        s = l.strip()
        if s:
            i = _indent(l)
            opt = bool(_OPT.match(s))
            if any(x.strip() for x in cur) and ((i == base and (prec_vide or prec_ind > base or opt)) or (opt and i <= base + 4)):
                clore()
            prec_ind, prec_vide = i, False
        else:
            prec_vide = True
        cur.append(l)
    clore()
    return blocs


def blocs_commande(texte: str) -> list[tuple[str, str]]:
    """Page `man` ou aide `help` -> [(titre, texte)] : sections (NAME, SYNOPSIS, DESCRIPTION, OPTIONS…) puis, dans chacune,
    une entrée par option / paragraphe."""
    lignes, blocs, titre, cur = nettoyer(texte).split("\n"), [], t("widgets/doc_blocs.py:intro"), []
    if lignes and _ENTETE.fullmatch(lignes[0]):   # en-tête et pied de page man : du décor, pas du contenu
        lignes = lignes[1:]
    if lignes and _PIED.fullmatch(lignes[-1].strip()):
        lignes = lignes[:-1]
    for i, l in enumerate(lignes):
        if l and not l[0].isspace() and (i == 0 or not lignes[i - 1]) and _TITRE.match(l):
            blocs += _entrees(titre, cur)
            titre, cur = l.strip().rstrip(":"), []
        else:
            cur.append(l)
    return blocs + _entrees(titre, cur)


def blocs_docstring(texte: str) -> list[tuple[str, str]]:
    """Docstring (`__doc__`) -> [(titre, texte)] : indentation commune retirée (inspect.cleandoc), sections numpydoc
    (titre souligné) ou Google (« Args: »…), un bloc par paramètre/paragraphe. Une docstring courte reste d'un seul bloc."""
    lignes = nettoyer(inspect.cleandoc(texte or "")).split("\n")
    if len(lignes) <= COURT:
        return [(t("widgets/doc_blocs.py:doc"), "\n".join(lignes))] if "".join(lignes).strip() else []
    blocs, titre, cur, i = [], t("widgets/doc_blocs.py:intro"), [], 0
    while i < len(lignes):
        l, suiv = lignes[i], (lignes[i + 1].strip() if i + 1 < len(lignes) else "")
        if l.strip() and not _indent(l) and _SOULIGNE.fullmatch(suiv):   # titre numpydoc : « Parameters » + « ---------- »
            blocs, titre, cur, i = blocs + _entrees(titre, cur), l.strip(), [], i + 2
        elif l.strip() and not _indent(l) and _GOOGLE.fullmatch(l.strip()):
            blocs, titre, cur, i = blocs + _entrees(titre, cur), l.strip().rstrip(":"), [], i + 1
        else:
            cur.append(l)
            i += 1
    return blocs + _entrees(titre, cur)
