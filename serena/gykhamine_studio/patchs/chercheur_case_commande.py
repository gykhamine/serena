#!/usr/bin/env python3
"""Chercheur de module / commande : une case à cocher choisit ce que l'IA cherche. Décochée (défaut) = module Python ; cochée = commande Linux.
Une seule demande à l'IA (le prompt du genre choisi) au lieu de deux, et seul ce genre est affiché ; le bouton Deeper suit la même case.
Modifie widgets/module_finder_dialog.py et i18n_defaults/{fr,en}.json. Idempotent. Usage : python3 patchs/chercheur_case_commande.py [--simuler]"""
import ast, json, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER = "widgets/module_finder_dialog.py"
K = "widgets/module_finder_dialog.py:"

# (ancre, remplacement, marque d'idempotence)
EDITS = [
    ("        bar.append(self.entry)\n",
     "        bar.append(self.entry)\n"
     "        self.chk = Gtk.CheckButton(label=t(\"widgets/module_finder_dialog.py:cmd_mode\"), tooltip_text=t(\"widgets/module_finder_dialog.py:cmd_mode_tip\"),\n"
     "                                   valign=Gtk.Align.CENTER)   # coché = commande Linux ; décoché (défaut) = module Python\n"
     "        bar.append(self.chk)\n", "self.chk = Gtk.CheckButton"),
    ("for g, r in _PROMPTS],", "for g, r in _PROMPTS if g == self._genre()],", "if g == self._genre()]"),
    ("        run_async(lambda: self._propose(action), self._show, lambda e: self.status.set_label(str(e)))\n",
     "        genre = self._genre()   # lu ici : jamais un widget depuis le thread d'arrière-plan\n"
     "        run_async(lambda: self._propose(action, genre), self._show, lambda e: self.status.set_label(str(e)))\n", "self._propose(action, genre)"),
    ("    def _propose(self, action):\n        reps = []\n        for genre, role in _PROMPTS:   # une demande par prompt : modules Python, puis commandes Linux\n",
     "    def _genre(self):\n        \"\"\"La case à cocher : coché = commande Linux, décoché (défaut) = module Python.\"\"\"\n        return \"cmd\" if self.chk.get_active() else \"py\"\n\n"
     "    def _propose(self, action, genre_choisi):\n        reps = []\n        for genre, role in _PROMPTS:   # une seule demande : le prompt du genre choisi par la case\n"
     "            if genre != genre_choisi:\n                continue\n", "def _propose(self, action, genre_choisi)"),
    ("run_async(lambda: self._verifier(text), self._show,", "run_async(lambda g=self._genre(): self._verifier(text, g), self._show,", "self._verifier(text, g)"),
]
CLES = {
    "cmd_mode": ("Commande", "Command"),
    "cmd_mode_tip": ("Coché : cherche une commande Linux. Décoché (par défaut) : cherche un module Python.",
                     "Checked: search for a Linux command. Unchecked (default): search for a Python module."),
}


def main():
    simuler, n = "--simuler" in sys.argv, 0
    p = RACINE / FICHIER
    src = p.read_text(encoding="utf-8")
    for ancre, nouveau, marque in EDITS:
        if marque in src:
            continue  # déjà appliqué
        assert src.count(ancre) == 1, f"ancre introuvable ou ambiguë : {ancre[:60]!r}"
        src, n = src.replace(ancre, nouveau), n + 1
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
