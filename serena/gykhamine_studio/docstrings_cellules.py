"""Docstrings <-> cellules Markdown (notebook).

Découpage : chaque docstring devient une cellule Markdown qui retient son origine (racine, classe, fonction,
méthode). Une fonction ou une classe reste entière dans sa cellule : ses Markdown sont placés juste avant.
Reconstruction : chaque Markdown retourne à son origine, à la bonne indentation ; sans origine connue (ou si
la fonction a disparu), il devient une docstring à la racine, à sa place parmi les cellules."""
import ast
import inspect
import re
import textwrap

from . import notebook_core

CLE = "serena_docstring"      # métadonnée de la cellule Markdown
APRES = "serena_apres"        # métadonnée : espacement qui suit le bloc dans le script d'origine
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _arbre(code: str):
    if code.lstrip().startswith("%%"):
        return None
    try:
        return ast.parse(re.sub(r"(?m)^([ \t]*)[%!].*$", r"\1pass", code))
    except (SyntaxError, ValueError):
        return None


def _definitions(noeud, prefixe=""):
    """(nom qualifié, nœud) de toutes les classes et fonctions, dans l'ordre du code."""
    for fils in ast.iter_child_nodes(noeud):
        if isinstance(fils, _DEFS):
            nom = prefixe + fils.name
            yield nom, fils
            yield from _definitions(fils, nom + ".")
        elif not isinstance(fils, ast.expr):
            yield from _definitions(fils, prefixe)


def _est_texte(n) -> bool:
    return isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)


def _seul_sur_ses_lignes(n, lignes) -> bool:
    avant = lignes[n.lineno - 1].encode()[:n.col_offset]
    apres = lignes[n.end_lineno - 1].encode()[n.end_col_offset:]
    return not avant.strip() and not apres.strip()


def extraire(code: str) -> list[tuple]:
    """[("code", source, espacement) ou ("markdown", texte, métadonnée)] ; [] s'il n'y a aucune docstring."""
    arbre = _arbre(code)
    if arbre is None:
        return []
    lignes = code.split("\n")
    trouves = []                                   # (début, fin, origine, rang, nœud, seule)
    for n in arbre.body:                           # racine : tout texte posé seul est une docstring
        if _est_texte(n) and _seul_sur_ses_lignes(n, lignes):
            trouves.append((n.lineno - 1, n.end_lineno, "", 0, n, False))
    rangs = {}
    for nom, d in _definitions(arbre):
        rang = rangs[nom] = rangs.get(nom, -1) + 1
        n = d.body[0]
        if _est_texte(n) and n.value.value.strip() and _seul_sur_ses_lignes(n, lignes):
            trouves.append((n.lineno - 1, n.end_lineno, nom, rang, n, len(d.body) == 1))
    trouves = [t for t in trouves if t[4].value.value.strip()]
    if not trouves:
        return []

    notes, remplace = [], {}
    for debut, fin, nom, rang, n, seule in trouves:
        retrait = lignes[debut][:len(lignes[debut]) - len(lignes[debut].lstrip())]
        brut = "\n".join(lignes[debut:fin])
        texte = inspect.cleandoc(n.value.value).strip("\n")
        meta = {"dans": nom, "rang": rang, "seule": seule, "brut": brut, "retrait": retrait, "texte": texte}
        notes.append((debut, texte, meta))
        retrait = lignes[debut][:len(lignes[debut]) - len(lignes[debut].lstrip())]
        remplace[debut] = (fin, [retrait + "pass"] if seule else [], nom)

    # le code est coupé aux docstrings de la racine seulement ; celles d'une définition passent avant son bloc
    morceaux, en_cours, attente, i = [], [], [], 0

    def vider():
        source = "\n".join(en_cours)
        utile = source.strip("\n")
        morceaux.extend(attente)
        if utile.strip():
            apres = source[len(source.rstrip()):] + "\n"
            morceaux.append(("code", utile.rstrip(), apres))
        en_cours.clear()
        attente.clear()

    par_debut = {d: (texte, meta) for d, texte, meta in notes}
    while i < len(lignes):
        if i not in remplace:
            en_cours.append(lignes[i])
            i += 1
            continue
        fin, pose, nom = remplace[i]
        texte, meta = par_debut[i]
        if nom:
            attente.append(("markdown", texte, meta))
            en_cours.extend(pose)
            i = fin
            continue
        vider()
        i = fin
        vides = 0
        while i < len(lignes) and not lignes[i].strip():
            vides, i = vides + 1, i + 1
        meta["apres"] = "\n" * (vides + (1 if i < len(lignes) else 0))
        morceaux.append(("markdown", texte, meta))
    vider()
    return morceaux


def _litteral(texte: str, meta: dict, retrait: str = "") -> str:
    """Docstring prête à être posée à l'indentation `retrait`."""
    brut, ancien = meta.get("brut"), meta.get("retrait", "")
    if brut and texte == meta.get("texte"):        # non modifié : mêmes guillemets qu'à l'origine
        if ancien == retrait:
            return brut                            # même place : au caractère près
        bloc = textwrap.dedent(brut)
    else:
        bloc = notebook_core.docstring_markdown([texte])
    return "\n".join(retrait + l if l.strip() else "" for l in bloc.split("\n"))


def _inserer(code: str, texte: str, meta: dict):
    """Code avec la docstring remise dans sa définition, ou None si elle n'y est plus."""
    arbre = _arbre(code)
    if arbre is None:
        return None
    memes = [d for nom, d in _definitions(arbre) if nom == meta.get("dans")]
    if not memes:
        return None
    rang = meta.get("rang", 0)
    d = memes[rang] if rang < len(memes) else memes[-1]
    premier = d.body[0]
    if _est_texte(premier):
        return None                                # elle a déjà sa docstring
    lignes = code.split("\n")
    debut = min([premier.lineno, *(x.lineno for x in getattr(premier, "decorator_list", []))]) - 1
    if lignes[debut].encode()[:premier.col_offset].strip():
        return None                                # corps sur la ligne du « def »
    retrait = lignes[debut][:len(lignes[debut]) - len(lignes[debut].lstrip())]
    bloc = _litteral(texte, meta, retrait).split("\n")
    if meta.get("seule") and len(d.body) == 1 and lignes[debut].strip() == "pass":
        lignes[debut:debut + 1] = bloc
    else:
        while debut > 0 and (not lignes[debut - 1].strip() or lignes[debut - 1].lstrip().startswith("#")):
            debut -= 1
        lignes[debut:debut] = bloc
    return "\n".join(lignes)


def replacer(elements: list) -> list:
    """elements : [[genre, texte, métadonnée]] avec genre « code » ou « markdown ». Les Markdown qui ont une
    définition pour origine y retournent ; les autres restent, à leur place."""
    elements = [list(e) for e in elements]
    pris = set()
    for i, (genre, texte, meta) in enumerate(elements):
        origine = meta.get(CLE) or {}
        if genre != "markdown" or not origine.get("dans") or not texte.strip():
            continue
        codes = [j for j, e in enumerate(elements) if e[0] == "code"]
        for j in [j for j in codes if j > i] + [j for j in codes if j < i][::-1]:   # d'abord la cellule suivante
            nouveau = _inserer(elements[j][1], texte, origine)
            if nouveau is not None:
                elements[j][1] = nouveau
                pris.add(i)
                break
    return [e for i, e in enumerate(elements) if i not in pris]


def script(cellules: list) -> str:
    """cellules : [(genre, texte, métadonnée)] -> script, sans marqueur ajouté, espacement d'origine gardé."""
    elements = replacer([c for c in cellules if str(c[1]).strip()])
    if not any(g == "code" or (m.get(CLE) and not m[CLE].get("dans")) for g, _, m in elements):
        return ""                                  # sans Python ni docstring d'origine : un script n'est jamais vidé
    pieces, notes = [], []                         # [genre, texte, espacement d'origine ou None]

    def vider_notes():
        if notes:
            pieces.append(["note", notebook_core.docstring_markdown(notes), None])
            notes.clear()

    for genre, texte, meta in elements:
        origine = meta.get(CLE) or {}
        if genre == "code":
            vider_notes()
            pieces.append(["code", texte.rstrip(), meta.get(APRES)])
        elif origine and not origine.get("dans"):
            vider_notes()
            pieces.append(["doc", _litteral(texte, origine), origine.get("apres")])
        else:
            notes.append(texte)
    vider_notes()
    # « #! » et encodage restent en première ligne
    if len(pieces) > 1 and pieces[0][0] == "note" and pieces[1][0] == "code":
        entete = re.match(r"(?:#!.*\n)?(?:#.*coding[:=].*\n)?", pieces[1][1] + "\n")[0]
        if entete:
            pieces[1][1] = pieces[1][1][len(entete):]
            pieces.insert(0, ["entete", entete.rstrip("\n"), "\n"])
    sortie = ""
    for i, (genre, texte, apres) in enumerate(pieces):
        suivant = pieces[i + 1] if i + 1 < len(pieces) else None
        if suivant is None:
            fin = apres if apres else "\n"
        elif genre == "note":
            fin = "\n\n"
        elif genre == "entete":
            fin = apres
        elif apres is None or "\n" not in apres or suivant[0] == "note" or (suivant[0] == "code" and suivant[2] is None):
            fin = "\n\n\n"                         # cellule ajoutée : deux lignes vides autour
        else:
            fin = apres
        sortie += texte + fin
    return sortie.rstrip("\n") + "\n"


def decouper_notebook(nb: dict) -> dict:
    """Découpe sur place les cellules de code qui contiennent une docstring (aussi pour un notebook créé ici)."""
    cellules = []
    for c in nb.get("cells", []):
        parts = extraire(c.get("source", "")) if c.get("cell_type") == "code" else []
        if not parts:
            cellules.append(c)
            continue
        dernier = max((i for i, p in enumerate(parts) if p[0] == "code"), default=-1)
        for i, (genre, texte, extra) in enumerate(parts):
            if genre == "markdown":
                neuve = notebook_core.new_cell("markdown", texte)
                neuve.setdefault("metadata", {})[CLE] = extra
            elif i == dernier:                     # la cellule d'origine : sorties et numéro gardés
                neuve = dict(c, source=texte)
            else:
                neuve = notebook_core.new_cell("code", texte)
            cellules.append(neuve)
    nb["cells"] = cellules
    return nb
