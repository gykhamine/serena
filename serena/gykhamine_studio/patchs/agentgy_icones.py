#!/usr/bin/env python3
"""Remplace les emojis d'agentgy par les VRAIES icônes symboliques Adwaita (celles de GSCode) — idempotent.

1. Carte emoji → nom d'icône : ui_icons.EMOJI_ICON_MAP de GSCode (source unique), complétée ici par les
   emojis propres à agentgy (COMPLEMENTS) ; icône absente du thème installé → REPLIS.
2. Sprite SVG : base_projects/agentgy/engine/static/engine/icons/icones.svg (un <symbol> par icône, couleurs
   remplacées par currentColor : l'icône prend la couleur du texte, thème sombre ou clair).
3. Script engine/static/engine/js/icones.js (carte générée + remplacement dans le DOM, y compris le contenu
   ajouté ensuite par le JavaScript, via MutationObserver) et balise <script> dans chaque gabarit.
Les flèches typographiques (→ ← ↔ ↑ ↓) restent du texte.

Usage : python3 patchs/agentgy_icones.py [racine_agentgy] [dossier_icones_adwaita]
"""
import ast
import json
import re
import sys
from pathlib import Path

GSCODE = Path(__file__).resolve().parent.parent
RACINE = Path(sys.argv[1]) if len(sys.argv) > 1 else GSCODE / "base_projects" / "agentgy"
ADWAITA = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/usr/share/icons/Adwaita")
ENGINE = RACINE / "engine"

COMPLEMENTS = {
    "⏳": "content-loading-symbolic", "⏺": "media-record-symbolic", "⏻": "system-shutdown-symbolic",
    "▸": "pan-end-symbolic", "▾": "pan-down-symbolic", "◈": "view-app-grid-symbolic", "☰": "open-menu-symbolic",
    "⛓": "insert-link-symbolic", "⛶": "view-fullscreen-symbolic", "✎": "document-edit-symbolic",
    "✓": "object-select-symbolic", "✗": "window-close-symbolic", "✨": "starred-symbolic",
    "🎙": "audio-input-microphone-symbolic", "🎬": "camera-video-symbolic", "🎵": "audio-x-generic-symbolic",
    "🏢": "network-workgroup-symbolic", "🏦": "auth-smartcard-symbolic", "👥": "system-users-symbolic",
    "💳": "auth-smartcard-symbolic", "💼": "x-office-address-book-symbolic", "📈": "x-office-spreadsheet-symbolic",
    "📌": "view-pin-symbolic", "📎": "mail-attachment-symbolic", "📩": "mail-unread-symbolic",
    "📸": "camera-photo-symbolic", "🔌": "network-wired-symbolic", "🔮": "weather-clear-night-symbolic",
    "🕸": "emblem-shared-symbolic", "🖐": "list-drag-handle-symbolic", "🖱": "input-mouse-symbolic",
    "🛍": "emoji-objects-symbolic", "🤝": "emblem-shared-symbolic", "🧊": "weather-snow-symbolic",
    "🪄": "starred-symbolic", "🪪": "auth-smartcard-symbolic", "✕": "window-close-symbolic",
    "▲": "go-up-symbolic", "▼": "go-down-symbolic", "▶": "media-playback-start-symbolic",
}
REPLIS = {"text-x-script-symbolic": "utilities-terminal-symbolic"}
DEFAUT = "emblem-default-symbolic"
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⬀-⯿⌀-⏿■-◿]️?")


def carte_gscode():
    s = (GSCODE / "ui_icons.py").read_text(encoding="utf-8")
    i = s.index("EMOJI_ICON_MAP: dict[str, str] = {")
    j = s.index("\n}\n", i)
    return ast.literal_eval(s[s.index("{", i):j + 2])


def fichiers_icones():
    index = {}
    for p in sorted(ADWAITA.rglob("*-symbolic.svg")):
        index.setdefault(p.stem, p)  # premier trouvé (symbolic/ avant symbolic-up-to-32/)
    return index


def symbole(nom, chemin):
    svg = chemin.read_text(encoding="utf-8")
    vb = re.search(r'viewBox="([^"]+)"', svg)
    vb = vb.group(1) if vb else "0 0 16 16"
    corps = re.sub(r"(?s)^.*?<svg[^>]*>", "", svg, count=1)
    corps = re.sub(r"(?s)</svg>\s*$", "", corps)
    corps = re.sub(r"(?s)<metadata.*?</metadata>|<title.*?</title>|<!--.*?-->", "", corps)
    corps = re.sub(r'fill="#[0-9a-fA-F]{3,8}"', 'fill="currentColor"', corps)
    corps = re.sub(r"fill:\s*#[0-9a-fA-F]{3,8}", "fill:currentColor", corps)
    corps = re.sub(r'\s(?:class|id)="[^"]*"', "", corps)
    return f'<symbol id="{nom}" viewBox="{vb}">{corps.strip()}</symbol>'


def principal():
    carte = {k.replace("️", ""): v for k, v in carte_gscode().items()}
    carte.update(COMPLEMENTS)
    vus = set()
    for p in list(ENGINE.rglob("*.html")) + list(ENGINE.rglob("*.js")) + list(ENGINE.glob("*.py")):
        if p.name != "icones.js":
            vus |= {e.replace("️", "") for e in EMOJI.findall(p.read_text(errors="ignore"))}
    icones = fichiers_icones()
    utilise, absents = {}, []
    for e in sorted(vus):
        nom = carte.get(e)
        if nom is None:
            absents.append(e)
            continue
        nom = REPLIS.get(nom, nom)
        if nom not in icones:
            nom = DEFAUT
        utilise[e] = nom
    noms = sorted(set(utilise.values()) | {DEFAUT})
    sprite = ('<svg xmlns="http://www.w3.org/2000/svg">\n'
              + "\n".join(symbole(n, icones[n]) for n in noms if n in icones) + "\n</svg>\n")
    (ENGINE / "static" / "engine" / "icons").mkdir(parents=True, exist_ok=True)
    (ENGINE / "static" / "engine" / "icons" / "icones.svg").write_text(sprite, encoding="utf-8")
    modele = (GSCODE / "patchs" / "agentgy_icones_modele.js").read_text(encoding="utf-8")
    js = modele.replace("/*CARTE*/{}", json.dumps(utilise, ensure_ascii=False, sort_keys=True))
    (ENGINE / "static" / "engine" / "js" / "icones.js").write_text(js, encoding="utf-8")
    poses = 0
    for tpl in sorted((ENGINE / "templates").rglob("*.html")):
        t = tpl.read_text(encoding="utf-8")
        if "engine/js/icones.js" in t or "</body>" not in t:
            continue
        if "{% load static %}" not in t:
            t = "{% load static %}" + t
        t = t.replace("</body>", "<script src=\"{% static 'engine/js/icones.js' %}\"></script>\n</body>", 1)
        tpl.write_text(t, encoding="utf-8")
        poses += 1
    print(f"{len(utilise)} emojis → {len(noms)} icônes ; sprite {len(sprite) // 1024} Ko ; script posé dans {poses} gabarit(s)")
    if absents:
        print("emojis sans icône (laissés tels quels) :", " ".join(absents))


if __name__ == "__main__":
    principal()
