"""Suggestions de la page : celles de l'autocomplétion de Serena, prêtes à insérer."""
from __future__ import annotations

from pathlib import Path

from .edition import _serena


def completer(nom: str, racine: str, d: dict) -> dict:
    ac = _serena("autocomplete")
    lg = ac._lang(None, Path(nom).suffix)
    avant, texte = str(d["avant"]), str(d["texte"])
    ligne = avant.rsplit("\n", 1)[-1]
    if not lg:
        return {"pre": "", "items": []}
    if d.get("modules"):      # toute la liste, une fois : la page la garde et filtre sans attendre le serveur
        return {"pre": "", "items": [list(i) for i in ac._racines_py(racine)] if lg == "python" else []}
    pre, items = ac.propose(lg, ligne[-500:], texte[-300000:], racine, avant[-3000:])
    if not (pre or ligne.rstrip()[-1:] in (".", "<", "/", ":", "(", ",", " ")) or not ligne.strip():
        return {"pre": "", "items": []}
    retrait = ligne[:len(ligne) - len(ligne.lstrip(" \t"))]
    unite = ac._detecter_unite(texte) or "    "
    res = []
    for libelle, ins, cur, sel, detail in ac.filtrer(pre, items):
        if any(c in ins for c in "‹\n\t"):
            ins, cur, sel = ac._expand(ins, retrait, unite)
        res.append([libelle, ins, cur, sel, detail])
    return {"pre": pre, "items": res}
