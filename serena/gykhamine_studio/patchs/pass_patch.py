#!/usr/bin/env python3
"""Remplace chaque `except ...: pass` (voir patchs/pass_inventaire.py, même détection) par `signaler_erreur()` (erreurs.py : notification,
traceback au terminal et à la Console applicative, ligne dans logs/studio.log) ou, pour les cas conservés silencieux, par `journaliser_erreur()`
(journal seul, en arrière-plan). Seul le mot `pass` change ; une ligne `from .erreurs import ...` est ajoutée ou complétée en tête de chaque fichier. Ajoute aussi le texte de la notification aux catalogues.
Idempotent. Usage : python3 patchs/pass_patch.py [--simuler]"""
import ast, json, sys
import re
from pass_inventaire import RACINE, action, fichiers, gestionnaires

CLES = {"erreurs.py:notif": ("Erreur ignorée jusqu'ici dans {0} : {1} — {2}. Détail dans la Console applicative.",
                             "Error previously ignored in {0}: {1} — {2}. Details in the Application console.")}


def point_import(arbre):
    """Index (0-based) de la ligne avant laquelle insérer l'import : avant le premier import hors __future__, sinon après les __future__/la docstring."""
    imports = [n for n in arbre.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    libres = [n for n in imports if not (isinstance(n, ast.ImportFrom) and n.module == "__future__")]
    if libres:
        return libres[0].lineno - 1
    tete = [n for n in arbre.body[:1] if isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant)] + imports
    return max((n.end_lineno for n in tete), default=0)


def patcher(p, simuler):
    src = p.read_text(encoding="utf-8")
    cibles = [(ps, a) for h, ps, tr in gestionnaires(p) if (a := action(p, h, tr))]
    if not cibles:
        return 0
    lignes = src.splitlines(keepends=True)
    for ps, a in cibles:  # col_offset est en octets UTF-8
        b = lignes[ps.lineno - 1].encode("utf-8")
        lignes[ps.lineno - 1] = (b[:ps.col_offset] + f"{a}()".encode() + b[ps.end_col_offset:]).decode("utf-8")
    noms = {a for _, a in cibles}
    deja = next((i for i, l in enumerate(lignes) if re.match(r"from \.+erreurs import ", l)), None)
    if deja is not None:  # import posé par un passage précédent : on le complète
        noms |= set(re.sub(r"^from \.+erreurs import ", "", lignes[deja]).replace(" ", "").strip().split(","))
        lignes[deja] = re.match(r"from \.+erreurs import ", lignes[deja]).group() + ", ".join(sorted(noms)) + "\n"
    else:
        lignes.insert(point_import(ast.parse(src)), f"from {'.' * len(p.relative_to(RACINE).parts)}erreurs import {', '.join(sorted(noms))}\n")
    ast.parse("".join(lignes))  # jamais écrire un fichier devenu invalide
    if not simuler:
        p.write_text("".join(lignes), encoding="utf-8")
    return len(cibles)


def catalogues(simuler):
    for lang, i in (("fr", 0), ("en", 1)):
        chemin = RACINE / "i18n_defaults" / f"{lang}.json"
        cat = json.loads(chemin.read_text(encoding="utf-8"))
        if any(k not in cat for k in CLES) and not simuler:
            cat.update({k: v[i] for k, v in CLES.items()})
            chemin.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    simuler = "--simuler" in sys.argv
    n = {p.relative_to(RACINE): patcher(p, simuler) for p in fichiers()}
    n = {k: v for k, v in n.items() if v}
    catalogues(simuler)
    print(f"{sum(n.values())} `pass` remplacés dans {len(n)} fichiers" + (" (simulation, rien écrit)" if simuler else ""))
