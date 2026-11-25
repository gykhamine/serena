#!/usr/bin/env python3
"""Chercheur de module / commande : (1) un bouton ouvre l'explorateur de dépendances (le même que les constructeurs), indépendamment des propositions :
on y explore soi-même le module ; (2) chaque proposition a un bouton « Expliquer » qui demande à l'IA d'expliquer ce module (ou cette commande) si elle
le connaît : le NOM SEUL est envoyé, sans « py: » ni « cmd: » (le préfixe embrouille un petit modèle), sans exploration ni lecture de code.
Modifie widgets/module_finder_dialog.py, app/workspace.py (projet ouvert transmis) et i18n_defaults/{fr,en}.json. Idempotent.
Usage : python3 patchs/chercheur_explorateur_expliquer.py [--simuler]"""
import ast, json, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
K = "widgets/module_finder_dialog.py:"

METHODES = '''    def _open_deps(self, *_):
        """Ouvre l'explorateur de dépendances (celui des constructeurs), sans lui transmettre de proposition : on y explore le module soi-même."""
        from .universal_builder_dialog import open_dependency_picker
        open_dependency_picker(self.get_transient_for() or self, self.project_root, log_callback=self.log, ai_engine=self.ai_engine)
        self.close()   # fenêtre modale : sinon elle resterait devant l'explorateur

    def _explain_ai(self, genre, nom):
        """Bouton « Expliquer » d'une proposition : l'IA l'explique si elle la connaît. Le nom seul est envoyé (jamais « py: » / « cmd: »)."""
        from ..ai_engine import AIExplainDialog
        AIExplainDialog(self, {"name": nom, "type": "other", "code": ""}, self.ai_engine,
                        initial_question=tf("widgets/module_finder_dialog.py:" + ("explain_q_cmd" if genre == "cmd" else "explain_q_py"), nom)).present()

'''
BOUTON_LIGNE = '''            ex = icon_button("explain", css_classes=["flat"])   # explication par l'IA, sur le nom seul
            ex.connect("clicked", lambda _b, g=genre, n=nom: self._explain_ai(g, n))
            rb.append(ex)
'''
BOUTON_BARRE = '''        dep = icon_button("pick_dependency", css_classes=["flat"], tooltip_override=t("widgets/module_finder_dialog.py:deps_tip"))
        dep.connect("clicked", self._open_deps)   # indépendant des propositions : ouvre simplement l'explorateur de dépendances
        bar.append(dep)
'''
# fichier -> [(ancre, remplacement | None, neuf (inséré avant l'ancre) | None, marque d'idempotence)]
EDITS = {
    "widgets/module_finder_dialog.py": [
        ("from ..ui_icons import resolve\n", "from ..ui_icons import resolve, icon_button\n", None, "import resolve, icon_button"),
        ("    def __init__(self, parent, ai_engine, log=None):\n", "    def __init__(self, parent, ai_engine, log=None, project_root=None):\n", None, "log=None, project_root=None"),
        ("        self.ai_engine, self.log = ai_engine, log or (lambda *_: None)\n",
         "        self.ai_engine, self.log = ai_engine, log or (lambda *_: None)\n        self.project_root = project_root   # projet ouvert : l'explorateur de dépendances s'ouvre dessus\n", None, "self.project_root = project_root"),
        ("        bar.append(go)\n", "        bar.append(go)\n" + BOUTON_BARRE, None, 'icon_button("pick_dependency"'),
        ("            set_margins(rb, 6)\n", None, BOUTON_LIGNE, 'icon_button("explain"'),
        ("    def _explain(self, _lb, row):", None, METHODES, "def _open_deps("),
    ],
    "app/workspace.py": [
        ("        ModuleFinderDialog(self.win, self.ai_engine, global_log).present()\n",
         "        ModuleFinderDialog(self.win, self.ai_engine, global_log, project_root=self.project_root).present()\n", None, "global_log, project_root=self.project_root"),
    ],
}
CLES = {
    "deps_tip": ("Ouvrir l'explorateur de dépendances", "Open the dependency explorer"),
    "explain_q_py": ("Explique-moi le module {0}, si tu le connais.", "Explain the module {0} to me, if you know it."),
    "explain_q_cmd": ("Explique-moi la commande {0}, si tu la connais.", "Explain the command {0} to me, if you know it."),
}


def main():
    simuler, n = "--simuler" in sys.argv, 0
    for nom, edits in EDITS.items():
        p = RACINE / nom
        src = p.read_text(encoding="utf-8")
        for ancre, remplace, neuf, marque in edits:
            if marque in src:
                continue  # déjà appliqué
            assert src.count(ancre) == 1, f"{nom} : ancre introuvable ou ambiguë : {ancre[:60]!r}"
            src, n = src.replace(ancre, remplace if remplace is not None else neuf + ancre), n + 1
        ast.parse(src)  # jamais écrire un fichier devenu invalide
        if not simuler:
            p.write_text(src, encoding="utf-8")
    for lang, i in (("fr", 0), ("en", 1)):
        q = RACINE / "i18n_defaults" / f"{lang}.json"
        brut = q.read_text(encoding="utf-8")
        cat = json.loads(brut)
        assert json.dumps(cat, ensure_ascii=False, indent=2) == brut, f"{q.name} : mise en forme inattendue, aucune écriture"
        manque = {K + k: v[i] for k, v in CLES.items() if K + k not in cat}
        if manque and not simuler:
            cat.update(manque)
            q.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
        n += len(manque)
    print(f"{n} modification(s)" + (" (simulation, rien écrit)" if simuler else ""))


if __name__ == "__main__":
    sys.exit(main())
