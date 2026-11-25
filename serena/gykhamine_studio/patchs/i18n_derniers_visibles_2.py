#!/usr/bin/env python3
"""i18n_derniers_visibles_2.py — complément de i18n_derniers_visibles.py : 2 infobulles longues (> 160 caractères) du panneau
de contrôle (Désassembleur, Exploration système). Clés « fichier:w:ligne:col ». Usage (racine) : python3 patchs/i18n_derniers_visibles_2.py"""
import importlib.util, json, os, sys

RACINE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
spec = importlib.util.spec_from_file_location("residuel", os.path.join(RACINE, "patchs", "i18n_residuel_patch.py"))
res = importlib.util.module_from_spec(spec); spec.loader.exec_module(res)
CIBLES = [("widgets/control_panel/panel.py", "Désassembler un binaire (objdump)"), ("widgets/control_panel/panel.py", "Explorer « / » en lecture seule")]


def hits():
    out = []
    for rel, debut in CIBLES:
        for i, l in enumerate(open(os.path.join(RACINE, rel), encoding="utf-8").read().split("\n"), 1):
            c = l.find('"' + debut)
            if c >= 0:
                out.append(dict(fichier=rel, ligne=i, col=c, classe="A"))
    return out


os.environ["I18N_TAG"] = "w"
res.det.detecter = lambda racine=RACINE, tout=False: hits()
if __name__ == "__main__":
    res.main()
