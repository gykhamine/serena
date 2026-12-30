"""Onglet « Formation » de la page : barre latérale des cours de legal/formation/, contenu à droite. Lecture seule."""
from __future__ import annotations
from .charger_js import js as _js

import html

from ..erreurs import signaler_erreur
from .carnet import _html_md
from .edition import _serena
from .rendu import decoder


def formation(chemin: str) -> dict:
    """Sans chemin : la liste des fichiers. Avec un chemin : le texte du fichier."""
    base = _serena("legal").FORMATION_DIR.resolve()

    def permis(f):      # fichier visible, resté dans le dossier des cours (liens symboliques compris)
        r = f.resolve()
        return r.is_file() and r.is_relative_to(base) and not any(x.startswith(".") for x in f.relative_to(base).parts)
    if not chemin:
        return {"fichiers": sorted(f.relative_to(base).as_posix() for f in base.rglob("*") if permis(f))}
    cible = base / chemin
    if ".." in cible.parts or not permis(cible):
        raise ValueError(chemin)
    texte = decoder(cible.read_bytes())[0]
    if cible.suffix.lower() == ".md":
        try:
            return {"texte": texte, "html": _html_md(texte)}     # rendu puis nettoyé (html_sure)
        except Exception:
            signaler_erreur()     # pas de convertisseur : le texte brut reste lisible
    return {"texte": texte}


def onglet(textes: dict) -> str:
    titre, vide = (html.escape(textes[k]) for k in ("fp_formation", "fp_formation_vide"))
    return (f'<details class="carte" open id="cours" data-onglet="{titre}" data-vide="{vide}"><summary>{titre}</summary>'
            '<div id="cours-zone"><nav id="cours-cote"></nav></div></details>' + _SCRIPT)


_SCRIPT = ('<style>\n#cours-zone,#cours-cote{min-width:0;max-width:100%}#cours-cote{overflow-wrap:anywhere}\n#cours-cote button{display:block;box-sizing:border-box;width:100%;max-width:100%;min-width:0;text-align:left;margin:.25em 0;overflow-wrap:anywhere;white-space:normal}\n#cours-cote details{min-width:0;margin:.25em 0}#cours-cote details>:not(summary){margin-left:.8em;width:calc(100% - .8em)}\n#cours-cote summary{--t:88,128,184;display:flex;gap:.5em;align-items:baseline;list-style:none;cursor:pointer;box-sizing:border-box;margin:.25em 0;font-size:.82em;padding:.45em .7em;border:1px solid rgba(var(--t),.45);border-radius:.55em;background:linear-gradient(135deg,rgba(var(--t),.16),rgba(var(--t),.07));font-weight:600;overflow-wrap:anywhere}\n#cours-cote summary::-webkit-details-marker{display:none}#cours-cote summary::before{content:"▸";flex:none}#cours-cote details[open]>summary::before{content:"▾"}\n.cours-fenetre{width:min(46em,96vw)!important;max-height:90vh!important;overflow-x:hidden!important}\n.cours-rch{display:flex;gap:.3em;align-items:center;flex-basis:100%}.cours-rch input{flex:1;min-width:0;margin:0}.cours-rch button{margin:0}\nmark.rch-m{background:#fd0a;color:inherit}mark.rch-m.ici{background:#f80;color:#000}\n.cours-tete{flex-wrap:wrap;position:sticky;top:-1em;z-index:1;background:Canvas;display:flex;gap:.3em;align-items:center;padding:.5em 0}\n.cours-tete b{flex:1;min-width:0;overflow-wrap:anywhere}.cours-tete button{flex:none;width:auto}\n.cours-corps{font-size:var(--z,14px);overflow-wrap:anywhere;min-width:0}\n.cours-corps pre{white-space:pre;overflow:auto;max-width:100%;border:1px solid #8886;border-radius:.4em;padding:.5em;font-size:1em}\n.cours-corps>pre.brut{white-space:pre-wrap}\n.cours-corps table{display:block;overflow:auto;max-width:100%;border-collapse:collapse}.cours-corps td,.cours-corps th{border:1px solid #8886;padding:.2em .4em}\n.cours-corps img{max-width:100%;height:auto}\n</style><script>' + _js("page_formation.SCRIPT.1.js") + '</script>')
