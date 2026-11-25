"""Retire des cartes de bloc les 2 boutons « Compiler en .so / binaire » (compiler un FICHIER n'a pas de sens par bloc) :
seul le bouton de la barre de l'éditeur (visible pour un .py) reste. Idempotent ; recompile avant d'écrire."""
import sys
from pathlib import Path
R = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
p = R / "widgets/block_card.py"; s = p.read_text(encoding="utf-8")
a = s.find("        # Bouton Compiler pour un bloc .py")
if a == -1:
    print("inchangé (déjà retiré)"); raise SystemExit
b = s.index("        # Bouton No Code", a)
n = s[:a] + s[b:]
compile(n, str(p), "exec"); p.write_text(n, encoding="utf-8"); print("modifié widgets/block_card.py")
