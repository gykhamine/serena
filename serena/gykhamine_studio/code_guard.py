# -*- coding: utf-8 -*-
"""Garde-fous d'intégrité du FICHIER RÉEL face à l'édition par blocs.

Principe : les blocs, les extensions (sous-blocs) et les cartes sont une présentation. Le fichier écrit sur le disque est
toujours la concaténation exacte des blocs, et ce module vérifie qu'une édition n'a pas cassé sa structure :

1. `corriger_indentation_python` : si l'édition d'un bloc Python a décalé son indentation et que le fichier ne compile plus,
   le bloc est réaligné sur son indentation d'origine, mais seulement si cela rend le fichier valide (sinon rien n'est touché).
2. `diagnostiquer` : erreur de syntaxe certaine (Python via compile, JSON via json, JS/C/C++ via Tree-sitter s'il est installé).
   Jamais de fausse alerte : si l'analyse est impossible, la réponse est « aucun problème connu ».
3. `verifier_ecriture` : compare le contenu à écrire avec celui du disque. Une RÉGRESSION (fichier valide devenu invalide)
   est signalée comme telle ; un fichier déjà invalide avant l'édition n'est jamais bloqué.
4. `concatenation_exacte` : un découpage (blocs, extension) doit redonner exactement le texte d'origine.

Pas de GTK ici : fonctions pures, utilisables par parser.py et widgets/block_editor_view.py.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import NamedTuple, Optional

from .erreurs import journaliser_erreur

_PY_EXT = {".py", ".pyw", ".pyi"}
_JSON_EXT = {".json"}
_TS_LANG = {
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".c": "c", ".h": "c", ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".hpp": "cpp", ".hxx": "cpp",
}


class Probleme(NamedTuple):
    ligne: int          # 1-indexée
    detail: str         # message de l'analyseur (peut être vide : l'interface affiche alors un texte générique)
    fiable: bool        # True : erreur certaine (Python, JSON) ; False : analyseur approximatif (Tree-sitter, macros C...)
    regression: bool = False  # True : le contenu du disque était valide, le nouveau ne l'est plus
    colonne: int = 0    # 1-indexée ; 0 = inconnue


def concatenation_exacte(morceaux, original: str) -> bool:
    """Les morceaux (chaînes) mis bout à bout redonnent-ils EXACTEMENT `original` ?"""
    return "".join(morceaux) == original


def _ext(chemin) -> str:
    return Path(str(chemin or "")).suffix.lower()


def montrer(numero: int, texte: str, colonne: int = 0, largeur: int = 26) -> str:
    """« 116 | contenu » puis « ^ » sous la faute. La ligne est recadrée pour tenir sur un téléphone."""
    texte = (texte or "").rstrip("\r\n")
    pos = len(texte[:max(colonne - 1, 0)].expandtabs(4))
    texte, debut = texte.expandtabs(4), max(0, pos - largeur + 6)
    coupe = "…" if debut else ""
    marge = f"{numero} | "
    vue = marge + coupe + texte[debut:debut + largeur] + ("…" if len(texte) > debut + largeur else "")
    return vue + ("\n" + " " * (len(marge) + len(coupe) + pos - debut) + "^" if colonne > 0 else "")


def montrer_exception(e: BaseException, source: str = "") -> str:
    """Message, ligne, contenu et position d'une SyntaxError ("" si l'exception ne désigne aucune ligne)."""
    numero = getattr(e, "lineno", None)
    if not numero:
        return ""
    lignes = source.splitlines()
    texte = getattr(e, "text", None) or (lignes[numero - 1] if numero <= len(lignes) else "")
    return f"\n{type(e).__name__} : {e.msg}\n" + montrer(numero, texte, e.offset or 0)


def _premiere_erreur_ts(root) -> tuple:
    """(ligne 1-indexée, colonne en octets depuis 0) de la première erreur Tree-sitter ; (1, -1) si introuvable."""
    pile, vus = [root], 0
    while pile and vus < 200000:
        n = pile.pop()
        vus += 1
        if n.type == "ERROR" or n.is_missing:
            return n.start_point.row + 1, n.start_point.column
        if n.has_error:
            pile.extend(reversed(n.children))
    return 1, -1


def diagnostiquer(contenu: str, chemin) -> Optional[Probleme]:
    """Première erreur de syntaxe certaine du contenu, ou None (valide OU impossible à analyser)."""
    ext = _ext(chemin)
    if ext in _PY_EXT:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                compile(contenu, str(chemin or "<bloc>"), "exec", dont_inherit=True)
        except SyntaxError as e:  # IndentationError et TabError en héritent
            return Probleme(e.lineno or 1, f"{type(e).__name__} : {e.msg}", True, colonne=e.offset or 0)
        except (ValueError, RecursionError, MemoryError):
            return None
        return None
    if ext in _JSON_EXT:
        if not contenu.strip():
            return None
        try:
            json.loads(contenu)
        except json.JSONDecodeError as e:
            return Probleme(e.lineno, e.msg, True, colonne=e.colno)
        except (RecursionError, MemoryError):
            return None
        return None
    lang = _TS_LANG.get(ext)
    if lang:
        try:
            from . import ts_core
            with ts_core.parse(lang, contenu.encode("utf-8")) as root:
                if root is not None and root.has_error:
                    ligne, octet = _premiere_erreur_ts(root)
                    brut = contenu.encode("utf-8").split(b"\n")[ligne - 1]
                    colonne = len(brut[:octet].decode("utf-8", "ignore")) + 1 if octet >= 0 else 0
                    return Probleme(ligne, "", False, colonne=colonne)
        except Exception:  # API Tree-sitter inattendue : pas de verdict, jamais de fausse alerte
            journaliser_erreur()
    return None


def verifier_ecriture(chemin, nouveau: str, ancien: Optional[str]) -> Optional[Probleme]:
    """Problème à signaler avant d'écrire `nouveau` à la place de `ancien` (contenu actuel du disque, None si inconnu).
    None = rien à signaler. `regression=True` : `ancien` était valide et `nouveau` ne l'est plus (écriture à refuser).
    Un analyseur approximatif (fiable=False) ne parle QUE en cas de régression."""
    pb = diagnostiquer(nouveau, chemin)
    if pb is None:
        return None
    avant = diagnostiquer(ancien, chemin) if ancien else None
    if ancien and avant is None:
        return pb._replace(regression=True)
    return pb if pb.fiable else None


def _marge(ligne: str) -> str:
    return ligne[:len(ligne) - len(ligne.lstrip(" \t"))]


def _premiere_ligne_code(code: str) -> Optional[str]:
    return next((l for l in code.splitlines() if l.strip()), None)


def corriger_indentation_python(chemin, avant: str, ancien_bloc: str, nouveau_bloc: str, apres: str) -> Optional[str]:
    """Bloc réaligné sur l'indentation de `ancien_bloc`, ou None (rien à corriger / correction impossible ou non sûre).
    Appliquée seulement si le fichier avec le bloc tel quel est invalide ET devient valide avec le bloc réaligné.
    Prudence : un bloc contenant une chaîne multiligne ou une ligne terminée par « \\ » n'est jamais réindenté
    (ajouter/retirer de la marge changerait le contenu de la chaîne)."""
    if _ext(chemin) not in _PY_EXT:
        return None
    l_ancienne, l_nouvelle = _premiere_ligne_code(ancien_bloc), _premiere_ligne_code(nouveau_bloc)
    if l_ancienne is None or l_nouvelle is None:
        return None
    m_ancienne, m_nouvelle = _marge(l_ancienne), _marge(l_nouvelle)
    if m_ancienne == m_nouvelle:
        return None
    if '"""' in nouveau_bloc or "'''" in nouveau_bloc or any(l.rstrip("\r\n").endswith("\\") for l in nouveau_bloc.splitlines()):
        return None
    if diagnostiquer(avant + nouveau_bloc + apres, chemin) is None:
        return None  # déjà valide tel quel : ne rien toucher
    lignes = nouveau_bloc.splitlines(keepends=True)
    sortie = []
    if m_nouvelle.startswith(m_ancienne):  # indenté en trop : on retire l'excédent
        exces = m_nouvelle[len(m_ancienne):]
        for l in lignes:
            if not l.strip():
                sortie.append(l)
            elif l.startswith(exces):
                sortie.append(l[len(exces):])
            else:
                return None
    elif m_ancienne.startswith(m_nouvelle):  # pas assez indenté : on ajoute ce qui manque
        manque = m_ancienne[len(m_nouvelle):]
        sortie = [l if not l.strip() else manque + l for l in lignes]
    else:
        return None
    candidat = "".join(sortie)
    if diagnostiquer(avant + candidat + apres, chemin) is not None:
        return None
    return candidat
