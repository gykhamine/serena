#!/usr/bin/env python3
"""Cloisonne base_projects/agentgy/engine/static/engine/css/app.css par page (idempotent).

app.css est la concaténation des <style> de chaque gabarit (sections « /* == page.html == */ »), sans
portée : les règles d'une page s'appliquaient à toutes (ex. `input[type=text]{letter-spacing:.35em;
text-transform:uppercase}` de la page d'accès client sur tous les champs du logiciel ; `body{display:flex;
align-items:center}` centrant toutes les pages). Ce script préfixe chaque sélecteur de chaque section par
`body.page-<nom>` et pose cette classe sur la balise <body> des gabarits correspondants.

Usage : python3 patchs/agentgy_cloisonner_css.py [racine_agentgy]
"""
import re
import sys
from pathlib import Path

RACINE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "base_projects" / "agentgy"
CSS = RACINE / "engine" / "static" / "engine" / "css" / "app.css"
TPL = RACINE / "engine" / "templates"
MARQUEUR = "/* CLOISONNÉ PAR PAGE (patchs/agentgy_cloisonner_css.py) */"
# Gabarits sans section propre : ils héritaient en pratique des règles des autres pages ; on leur donne
# explicitement les styles génériques de la page « notifications » (en-tête, .layout, .carte, #toast).
DONNEUR = "notifications"


def _decouper_selecteurs(sel):
    parts, prof, cur = [], 0, ""
    for ch in sel:
        if ch in "([":
            prof += 1
        elif ch in ")]":
            prof -= 1
        if ch == "," and prof == 0:
            parts.append(cur); cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def _prefixer(sel, cls):
    out = []
    for p in _decouper_selecteurs(sel):
        if p in (":root", "html", "body", "html body"):
            out.append(f"body.{cls}")
        elif re.match(r"^(html|body)(?=[.:#\[])", p):  # body.plein-ecran …, body:has(...)
            out.append(f"body.{cls}" + p[4:])
        elif re.match(r"^(html|body)\s", p):
            out.append(f"body.{cls} " + p.split(None, 1)[1])
        elif p.startswith("*"):
            out.extend([f"body.{cls}", f"body.{cls} {p}"] if p == "*" else [f"body.{cls} {p}"])
        else:
            out.append(f"body.{cls} {p}")
    return ", ".join(dict.fromkeys(out))


def _cloisonner(bloc, cls):
    """Parcourt un texte CSS (règles et @-règles imbriquées) et préfixe les sélecteurs."""
    i, n, out = 0, len(bloc), []
    while i < n:
        if bloc.startswith("/*", i):
            j = bloc.find("*/", i + 2); j = n if j == -1 else j + 2
            out.append(bloc[i:j]); i = j; continue
        if bloc[i].isspace():
            out.append(bloc[i]); i += 1; continue
        j = bloc.find("{", i)
        if j == -1:
            out.append(bloc[i:]); break
        entete = bloc[i:j]
        # fin du bloc correspondant (accolades équilibrées, en ignorant les chaînes)
        prof, k, chaine = 0, j, None
        while k < n:
            c = bloc[k]
            if chaine:
                if c == chaine and bloc[k - 1] != "\\":
                    chaine = None
            elif c in "\"'":
                chaine = c
            elif c == "{":
                prof += 1
            elif c == "}":
                prof -= 1
                if prof == 0:
                    break
            k += 1
        corps = bloc[j + 1:k]
        e = entete.strip()
        if e.startswith("@media") or e.startswith("@supports") or e.startswith("@container"):
            out.append(entete + "{" + _cloisonner(corps, cls) + "}")
        elif e.startswith("@"):
            out.append(entete + "{" + corps + "}")  # @keyframes, @font-face, @page : inchangés
        else:
            out.append(_prefixer(e, cls) + "{" + corps + "}")
        i = k + 1
    return "".join(out)


def cloisonner_css():
    s = CSS.read_text(encoding="utf-8")
    if MARQUEUR in s:
        print("app.css déjà cloisonné")
        return set()
    morceaux = re.split(r"(/\* == [\w.\-]+ == \*/)", s)
    sortie, pages = [morceaux[0]], set()
    for k in range(1, len(morceaux), 2):
        nom = re.search(r"== ([\w.\-]+) ==", morceaux[k]).group(1).replace(".html", "")
        cls = "page-" + nom
        pages.add(nom)
        sortie.append(morceaux[k] + _cloisonner(morceaux[k + 1], cls))
    CSS.write_text(MARQUEUR + "\n" + "".join(sortie), encoding="utf-8")
    print("sections cloisonnées :", sorted(pages))
    return pages


def poser_classes(pages):
    for tpl in sorted(TPL.rglob("*.html")):
        texte = tpl.read_text(encoding="utf-8")
        if not re.search(r"<body[\s>]", texte) or 'class="page-' in texte:
            continue
        nom = tpl.stem
        if tpl.parent.name == "index" and tpl.parent.parent.name == "engine_pages":
            classes = ["page-index"]
        elif tpl.parent.name == "configuration_documents":
            classes = ["page-configuration_documents"]
        elif nom in pages:
            classes = [f"page-{nom}"]
        else:
            classes = [f"page-{nom}", f"page-{DONNEUR}"]
        texte = re.sub(r"<body(\s[^>]*)?>", lambda m: _ajouter_classes(m.group(0), classes), texte, count=1)
        tpl.write_text(texte, encoding="utf-8")
        print(tpl.relative_to(TPL), "→", " ".join(classes))


def _ajouter_classes(balise, classes):
    m = re.search(r'class="([^"]*)"', balise)
    if m:
        return balise.replace(m.group(0), f'class="{" ".join(classes)} {m.group(1)}"')
    return balise[:-1] + f' class="{" ".join(classes)}">'


def poser_commun():
    """Section commune NON cloisonnée (base sombre des formulaires à spécificité nulle, icônes, responsive),
    tenue dans patchs/agentgy_commun.css : remplacée à chaque exécution (idempotent)."""
    s = CSS.read_text(encoding="utf-8")
    i = s.find("/* == commun")
    commun = (Path(__file__).resolve().parent / "agentgy_commun.css").read_text(encoding="utf-8")
    CSS.write_text((s[:i] if i != -1 else s).rstrip() + "\n\n" + commun, encoding="utf-8")
    print("section commune posée")


if __name__ == "__main__":
    poser_classes(cloisonner_css() or {re.search(r"== ([\w.\-]+) ==", m).group(1).replace(".html", "")
                                        for m in re.findall(r"/\* == [\w.\-]+ == \*/", CSS.read_text())})
    poser_commun()
