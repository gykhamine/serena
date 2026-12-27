"""actions_fichier — les deux boutons « fichier entier » du gestionnaire de blocs (widgets/block_editor_view.py) : logique pure, sans GTK.

  1. No-code : le fichier ouvert en entier dans un éditeur no-code. `famille_nocode(ext)` dit lequel : « md » (constructeur README, déjà existant),
     « modele » (Constructeur de Templates : html, jinja, css), « code » (le registre widgets/nocode : un bloc « other » = tout le fichier, comme
     les blocs mais sur le fichier complet), ou None (pas d'éditeur no-code pour ce type : le bouton reste caché).
  2. Notebook : seulement pour un fichier Python. Chaque bloc de premier niveau devient UNE cellule de code d'un .ipynb (celui de l'interface Notebook
     native, notebook_core.py), écrit à côté du fichier sous un nom libre (rien n'est jamais écrasé) ; le fichier .py n'est pas modifié.
"""
from __future__ import annotations

from pathlib import Path

from . import notebook_core
from .docstrings_cellules import decouper_notebook

_PY = ("py", "pyw")
_MD = ("md", "markdown")
_MODELE = ("html", "htm", "jinja", "jinja2", "xhtml", "css")
_CODE = _PY + ("js", "mjs", "cjs", "jsx", "c", "cpp", "cc", "cxx", "h", "hpp", "hxx", "sh", "bash")   # = familles du registre no-code (widgets/nocode/registry.py)


def _ext(ext_ou_chemin) -> str:
    s = str(ext_ou_chemin or "")
    return (Path(s).suffix if "." in s and not s.startswith(".") else s).lower().lstrip(".")


def famille_nocode(ext_ou_chemin) -> str | None:
    e = _ext(ext_ou_chemin)
    return "md" if e in _MD else "modele" if e in _MODELE else "code" if e in _CODE else None


def est_python(ext_ou_chemin) -> bool:
    return _ext(ext_ou_chemin) in _PY


# ── blocs -> cellules ───────────────────────────────────────────────────────────────────────────────────────────────────
def cellules(blocs) -> list[str]:
    """Une source de cellule par bloc de premier niveau, dans l'ordre. Un bloc vide (séparateur, lignes blanches) ne fait pas de cellule ;
    les lignes vides de fin sont retirées (convention nbformat), l'indentation et le reste du texte sont gardés tels quels."""
    out = []
    for b in blocs or []:
        code = (b.get("code") or "").rstrip("\n")
        if code.strip():
            out.append(code)
    return out


def notebook_depuis_blocs(blocs) -> dict:
    nb = notebook_core.new_notebook()
    nb["cells"] = [notebook_core.new_cell("code", src) for src in cellules(blocs)]
    decouper_notebook(nb)
    return nb


def chemin_notebook_libre(fichier) -> Path:
    """<nom>.ipynb à côté du fichier ; s'il existe déjà : <nom>-2.ipynb, <nom>-3.ipynb… (jamais d'écrasement)."""
    f = Path(fichier)
    cible, n = f.with_suffix(".ipynb"), 2
    while cible.exists():
        cible, n = f.with_name(f"{f.stem}-{n}.ipynb"), n + 1
    return cible


def ecrire_notebook(blocs, fichier) -> tuple[Path, int]:
    """Écrit le notebook des blocs de `fichier` ; renvoie (chemin du .ipynb, nombre de cellules). ValueError si aucun bloc n'a de contenu."""
    nb = notebook_depuis_blocs(blocs)
    if not nb["cells"]:
        raise ValueError("aucun bloc")
    cible = chemin_notebook_libre(fichier)
    notebook_core.save_notebook(nb, cible)
    return cible, len(nb["cells"])
