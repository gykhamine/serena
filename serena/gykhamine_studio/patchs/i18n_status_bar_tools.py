"""i18n du tooltip du bouton « Outils » de la barre du bas (clé ui_icons.py:status_bar_tools). Idempotent."""
from pathlib import Path
R = Path(__file__).resolve().parent.parent
K = "ui_icons.py:status_bar_tools"
TXT = {"fr": "Outils : maintenance et système (cliquer pour ouvrir/fermer la liste)",
       "en": "Tools: maintenance and system (click to open/close the list)"}

p = R / "ui_icons.py"
s = p.read_text(encoding="utf-8")
old = '"Outils : maintenance et système (cliquer pour ouvrir/fermer la liste)"),'
if old in s:
    p.write_text(s.replace(old, '"%s"),  # tooltip traduit par resolve()' % K, 1), encoding="utf-8")

import json
for f in sorted((R / "i18n_defaults").glob("*.json")):
    txt = f.read_text(encoding="utf-8")
    if '"%s"' % K in txt:
        continue
    d = json.loads(txt)
    d[K] = TXT.get(f.stem, TXT["en"])  # langue sans traduction dédiée : anglais (filet)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
