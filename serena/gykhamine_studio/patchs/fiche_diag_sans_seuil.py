#!/usr/bin/env python3
"""Fiche fichier, onglet Diagnostic : supprime les derniers seuils de signalement de patchs/fiche_diag_qualite.py et fiche_diag_sans_limites.py.
Plus aucun seuil : chaque fonction est listée avec sa complexité, son imbrication et son nombre de paramètres (triées de la plus haute à la plus basse) ;
toute chaîne non vide répétée 2 fois ou plus est montrée ; toute fonction au corps identique à une autre (même d'une seule instruction) aussi ; plus aucun
texte coupé (lignes entières). Les listes de plus de 100 lignes s'ouvrent à la demande (fiche_dialog._lazy_expander) pour que l'écran reste instantané.
Modifie fiche_fichier.py et widgets/file_panel/fiche_dialog.py. Idempotent. Usage : python3 patchs/fiche_diag_sans_seuil.py [--simuler]"""
import ast, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
RENDU_ANCRE = "            shown = True\n            page.append(self._heading(tf(key, len(items))))\n"
RENDU = ("            shown = True\n            if len(items) > 100:   # des centaines de lignes : construites à l'ouverture seulement\n"
         "                page.append(self._lazy_expander(tf(key, len(items)), lambda box, i=items, l=lined: box.append(self._line_rows(i) if l else self._list([self._file_row(f) for f in i]))))\n"
         "                continue\n            page.append(self._heading(tf(key, len(items))))\n")
# fichier -> [(ancien, nouveau, occurrences attendues)]
EDITS = {
    "fiche_fichier.py": [
        ('_SEUIL = {"cx": 10, "deep": 4, "params": 6}   # au-delà : signalé (complexité, niveaux d\'imbrication, paramètres hors self/cls)',
         '_SEUIL = {"cx": 0, "deep": 0, "params": 0}   # aucun seuil : toute fonction est listée (complexité, niveaux d\'imbrication, paramètres hors self/cls)', 1),
        ("len(m.group(0)) >= 17", "len(m.group(0)) >= 3", 1),
        ("len(x.value) >= 15", "len(x.value) >= 1", 1),
        ("if len(l) >= 3)", "if len(l) >= 2)", 2),
        ("        if len(body) >= 3:", "        if len(body) >= 1:", 1),
        ('d["end"] - d["line"] >= 2 and k in seen', 'd["end"] - d["line"] >= 1 and k in seen', 1),
        ('"name": s[:80],', '"name": s,', 2),
        ("[:160]", "", 5),
    ],
    "widgets/file_panel/fiche_dialog.py": [(RENDU_ANCRE, RENDU, 1)],
}


def main():
    simuler, n = "--simuler" in sys.argv, 0
    for nom, edits in EDITS.items():
        p = RACINE / nom
        src = p.read_text(encoding="utf-8")
        for ancien, nouveau, fois in edits:
            if ancien not in src:
                continue  # déjà appliqué
            assert src.count(ancien) == fois, f"{nom} : {ancien[:60]!r} trouvé {src.count(ancien)} fois, {fois} attendu(es)"
            src, n = src.replace(ancien, nouveau), n + 1
        ast.parse(src)  # jamais écrire un fichier devenu invalide
        if not simuler:
            p.write_text(src, encoding="utf-8")
    print(f"{n} modification(s)" + (" (simulation, rien écrit)" if simuler else ""))


if __name__ == "__main__":
    sys.exit(main())
