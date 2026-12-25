"""Documentation du module serena : le guide (pont/SERENA.<langue>.md) et la référence de tous les modules, lue dans le
code par ast (aucun import) : elle reste donc à jour avec le projet."""
import ast
from pathlib import Path

RACINE = Path(__file__).resolve().parent
_HORS = {"tests", "pont", "pont_saisie", "legal", "scripts", "__pycache__", "conf", "icon", "i18n_defaults"}


def guide(langue: str) -> str:
    fichier = RACINE / "pont" / f"SERENA.{langue}.md"
    return (fichier if fichier.is_file() else RACINE / "pont" / "SERENA.fr.md").read_text(encoding="utf-8")


def modules() -> list[str]:
    noms = set()
    for f in RACINE.rglob("*.py"):
        parties = f.relative_to(RACINE).with_suffix("").parts
        if _HORS & set(parties) or any(p.endswith("_template") or (p.startswith("_") and p != "__init__") for p in parties):
            continue
        parties = parties[:-1] if parties[-1] == "__init__" else parties
        if parties:
            noms.add(".".join(parties))
    return sorted(noms)


def _doc(noeud, marge: str) -> list[str]:
    texte = ast.get_docstring(noeud)
    return [marge + ligne if ligne else "" for ligne in texte.splitlines()] if texte else []


def _fonction(f, prefixe: str, methode: bool = False) -> list[str]:
    args = f.args
    if methode and not any(getattr(d, "id", "") == "staticmethod" for d in f.decorator_list):
        args = ast.arguments(**{**{c: getattr(args, c) for c in args._fields}, "args": args.args[1:]}) if args.args else args
    retour = f" -> {ast.unparse(f.returns)}" if f.returns else ""
    return [f"    {prefixe}.{f.name}({ast.unparse(args)}){retour}", *_doc(f, "        ")]


def fiche(module: str) -> str:
    """Référence d'un module : docstring, fonctions, classes et méthodes (les noms « _privés » sont omis)."""
    if module not in modules():
        raise ValueError(module)
    return _fiche(module)


def _fiche(module: str) -> str:
    fichier = RACINE.joinpath(*module.split("."))
    fichier = fichier / "__init__.py" if fichier.is_dir() else fichier.with_suffix(".py")
    arbre = ast.parse(fichier.read_bytes())
    lignes = [f"## serena.{module}", *_doc(arbre, "")]
    fonctions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for n in arbre.body:
        if isinstance(n, fonctions) and not n.name.startswith("_"):
            lignes += ["", *_fonction(n, f"serena.{module}")]
        elif isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
            lignes += ["", f"### class {n.name}", *_doc(n, "    ")]
            for m in n.body:
                if isinstance(m, fonctions) and not m.name.startswith("_"):
                    lignes += _fonction(m, "", True)
    return "\n".join(lignes)


def complet(langue: str = "fr") -> str:
    return "\n\n".join([guide(langue), *(_fiche(m) for m in modules())]) + "\n"
