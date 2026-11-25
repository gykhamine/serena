"""i18n : infobulles encore en dur des cartes de bloc (widgets/block_card.py). Idempotent ; recompile avant d'écrire."""
import json, sys
from pathlib import Path
R = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
K = "widgets/block_card.py:tip:"
TXT = {"view": ("Voir / Éditer", "View / Edit"), "inline": ("Édition inline", "Inline edit"),
       "copy": ("Copier", "Copy"), "delete": ("Supprimer", "Delete"), "nocode": ("Éditer en No Code", "Edit in No Code"),
       "bloc": ("Bloc", "Block")}
REP = [('("document-open-symbolic", "Voir / Éditer", ', f'("document-open-symbolic", t("{K}view"), '),
       ('("document-edit-symbolic", "Édition inline",', f'("document-edit-symbolic", t("{K}inline"),'),
       ('("edit-copy-symbolic",     "Copier",    ', f'("edit-copy-symbolic",     t("{K}copy"),'),
       ('("edit-delete-symbolic",   "Supprimer", ', f'("edit-delete-symbolic",   t("{K}delete"),'),
       ('_tip = "Éditer en No Code"', f'_tip = t("{K}nocode")'),
       ('display = name_text or block_name or "Bloc"', f'display = name_text or block_name or t("{K}bloc")')]
p = R / "widgets/block_card.py"; s = p.read_text(encoding="utf-8"); o = s
import re
for old, new in REP:
    if new in s: continue
    # tolère les espaces d'alignement
    pat = re.escape(old).replace(r"\ ", r"\s+")
    if len(re.findall(pat, s)) != 1: raise SystemExit("motif introuvable : " + old)
    s = re.sub(pat, lambda m: new, s)
if s != o: compile(s, str(p), "exec"); p.write_text(s, encoding="utf-8")
for lang in ("fr", "en"):
    jp = R / "i18n_defaults" / f"{lang}.json"; d = json.loads(jp.read_text(encoding="utf-8"))
    for k, (fr, en) in TXT.items(): d.setdefault(K + k, fr if lang == "fr" else en)
    jp.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
print("modifié" if s != o else "inchangé")
