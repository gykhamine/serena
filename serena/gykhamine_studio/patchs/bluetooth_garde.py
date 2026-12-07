"""Clé i18n du journal de bluetooth_garde.py (fr + en) — idempotent."""
import json
from pathlib import Path
R = Path(__file__).resolve().parent.parent
TXT = {"fr": "Système live : Bluetooth désactivé au démarrage (sécurité)",
       "en": "Live system: Bluetooth turned off at startup (security)"}
for lang, txt in TXT.items():
    p = R / "i18n_defaults" / f"{lang}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("bluetooth_garde.py:desactive") != txt:
        d["bluetooth_garde.py:desactive"] = txt
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        print("modifié", p.name)
