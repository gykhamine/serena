#!/usr/bin/env python3
"""i18n_ontologie_libelles.py — rend traduisibles les NOMS des relations et des types de l'ontologie.

Problème : « possede », « contient »... sont des identifiants stockés et filtrés ; ils s'affichaient tels quels
(légende, liens, listes) quelle que soit la langue. On ne les change pas : on ajoute une COUCHE D'AFFICHAGE.

Ce que fait le script (automatiquement, idempotent, --dry-run, .bak) :
  1. Relève par ast tous les identifiants de relations et de types dans engine/ontologie*.py
     (_COULEURS_ARETES, DESCRIPTIONS_RELATIONS, RELATIONS_*, _NOUVELLES_RELATIONS ; _COULEURS, DESCRIPTIONS_TYPES,
     TYPES_NOEUDS_*, _NOUVEAUX_TYPES).
  2. Ajoute au catalogue des clés « ontologie.relation.<id> » / « ontologie.type.<id> » :
     fr.json = identifiant lisible (« _ » → espace), en.json = vide (rempli ensuite par i18n_traduire_auto.py).
  3. Ajoute libelle_slug() à engine/i18n.py : traduction si le catalogue la connaît, sinon l'identifiant lisible
     (relations/types personnalisés créés par l'utilisateur : affichés tels quels).
  4. Serveur (ontologie/_part_003.py) : chaque arête reçoit « libelle », chaque nœud « type_libelle »,
     les listes types/relations « libelle ».
  5. Page (ontologie.html) : l'affichage passe par libRel() / libType() ; les valeurs envoyées au serveur
     (filtres, couleurs, création) restent les identifiants.
Usage (racine gscode) :  python3 patchs/i18n_ontologie_libelles.py [--dry-run] [--racine base_projects/agentgy]
puis :                   python3 patchs/i18n_traduire_auto.py --filtre ontologie.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import sys
from pathlib import Path

RACINE_DEFAUT = Path(__file__).resolve().parent.parent / "base_projects" / "agentgy"
NOMS_RELATIONS = re.compile(r"(COULEURS_ARETES|DESCRIPTIONS_RELATIONS|^RELATIONS_|NOUVELLES_RELATIONS)")
NOMS_TYPES = re.compile(r"(^_COULEURS$|DESCRIPTIONS_TYPES|^TYPES_NOEUDS_|NOUVEAUX_TYPES)")

HELPER = '''

def libelle_slug(prefixe, slug):
    """Libellé d'AFFICHAGE d'un identifiant d'ontologie (relation ou type), traduit dans la langue courante.
    L'identifiant lui-même (stocké, filtré, comparé) n'est jamais modifié. Inconnu du catalogue (relation ou type
    créé par l'utilisateur) : identifiant lisible (« _ » → espace)."""
    if not slug:
        return slug
    cle = f"{prefixe}.{slug}"
    if _charger_catalogues().get(LANGUE_SOURCE, {}).get(cle):
        return t(cle)
    return str(slug).replace("_", " ")
'''

JS_HELPERS = '''// Libellés d'affichage (traduits côté serveur) des identifiants de relations et de types.
const _libRel = {}, _libType = {};
for (const a of aretes) if (a.relation) _libRel[a.relation] = a.libelle || a.relation;
for (const n of noeuds) if (n.type) _libType[n.type] = n.type_libelle || n.type;
const libRel = r => _libRel[r] || (r ? String(r).replace(/_/g, " ") : "");
const libType = ty => _libType[ty] || (ty ? String(ty).replace(/_/g, " ") : "");
'''


def relever(racine: Path):
    rel, typ = set(), set()
    fichiers = list((racine / "engine").glob("ontologie*.py")) + list((racine / "engine" / "ontologie").glob("*.py"))
    for f in fichiers:
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if not isinstance(n, (ast.Assign, ast.AnnAssign)) or not isinstance(n.value, ast.Dict):
                continue
            tg = n.targets[0] if isinstance(n, ast.Assign) else n.target
            if not isinstance(tg, ast.Name):
                continue
            cles = {k.value for k in n.value.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}
            if NOMS_RELATIONS.search(tg.id):
                rel |= cles
            elif NOMS_TYPES.search(tg.id):
                typ |= cles
    return sorted(rel), sorted(typ)


def sauve(p: Path, txt: str, args):
    if args.dry_run:
        return
    if not args.no_backup and not p.with_suffix(p.suffix + ".bak").exists():
        shutil.copy2(p, p.with_suffix(p.suffix + ".bak"))
    p.write_text(txt, encoding="utf-8")


def remplace(txt: str, ancien: str, nouveau: str, nom: str, compte=None):
    if nouveau in txt:
        return txt, 0
    n = txt.count(ancien)
    if n == 0 or (compte is not None and n != compte):
        print(f"  ! {nom} : motif trouvé {n} fois (attendu {compte or '≥1'}) — non modifié", file=sys.stderr)
        return txt, 0
    return txt.replace(ancien, nouveau), n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--racine", type=Path, default=RACINE_DEFAUT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-backup", action="store_true")
    args = ap.parse_args()
    r = args.racine

    rel, typ = relever(r)
    print(f"{len(rel)} relations, {len(typ)} types relevés")

    # 2. catalogues
    cat = r / "engine" / "i18n_defaults"
    fr = json.loads((cat / "fr.json").read_text(encoding="utf-8"))
    en = json.loads((cat / "en.json").read_text(encoding="utf-8"))
    ajout = 0
    for prefixe, slugs in (("ontologie.relation", rel), ("ontologie.type", typ)):
        for s in slugs:
            k = f"{prefixe}.{s}"
            if k not in fr:
                fr[k] = s.replace("_", " ")
                ajout += 1
            en.setdefault(k, "")
    print(f"{ajout} clés ajoutées au catalogue")
    if not args.dry_run and ajout:
        for nom, d in (("fr", fr), ("en", en)):
            sauve(cat / f"{nom}.json", json.dumps(d, ensure_ascii=False, indent=2) + "\n", args)

    # 3. helper i18n
    p = r / "engine" / "i18n.py"
    txt = p.read_text(encoding="utf-8")
    if "def libelle_slug" not in txt:
        sauve(p, txt.rstrip("\n") + "\n" + HELPER, args)
        print("libelle_slug() ajouté à engine/i18n.py")

    # 4. serveur
    p = r / "engine" / "ontologie" / "_part_003.py"
    txt = p.read_text(encoding="utf-8")
    t0 = txt
    if "libelle_slug" not in txt:
        if "from __future__ import annotations\n" in txt:
            txt = txt.replace("from __future__ import annotations\n",
                              "from __future__ import annotations\nfrom engine.i18n import libelle_slug\n", 1)
        else:
            txt = "from engine.i18n import libelle_slug\n" + txt
    txt, _ = remplace(txt, '"id": n, "type": t, "label": attrs.get("label", n),',
                      '"id": n, "type": t, "type_libelle": libelle_slug("ontologie.type", t), "label": attrs.get("label", n),',
                      "noeuds", 1)
    txt, _ = remplace(txt, '"source": u, "cible": v, "relation": rel,',
                      '"source": u, "cible": v, "relation": rel, "libelle": libelle_slug("ontologie.relation", rel),',
                      "aretes", 1)
    txt, _ = remplace(txt, 'types = [{"type": t, "description"',
                      'types = [{"type": t, "libelle": libelle_slug("ontologie.type", t), "description"', "types", 1)
    txt, _ = remplace(txt, 'relations = [{"relation": r, "description"',
                      'relations = [{"relation": r, "libelle": libelle_slug("ontologie.relation", r), "description"',
                      "relations", 1)
    if txt != t0:
        sauve(p, txt, args)
        print("ontologie/_part_003.py : libellés ajoutés aux arêtes, nœuds, types, relations")

    # 5. page
    p = r / "engine" / "templates" / "engine" / "ontologie.html"
    txt = p.read_text(encoding="utf-8")
    t0 = txt
    if "const libRel" not in txt:
        ancre = "// Config arêtes : couleur et visibilité par type de relation"
        if ancre in txt:
            txt = txt.replace(ancre, JS_HELPERS + ancre, 1)
        else:
            print("  ! ancre des helpers JS introuvable", file=sys.stderr)
    rempl = [
        ('const lbl = document.createElement("span"); lbl.textContent = rel;',
         'const lbl = document.createElement("span"); lbl.textContent = libRel(rel);', "légende relations"),
        ('span.append(picker, document.createTextNode(type));',
         'span.append(picker, document.createTextNode(libType(type)));', "légende types"),
        ('opt.value = type; opt.textContent = type;', 'opt.value = type; opt.textContent = libType(type);', "filtre types"),
        ('${autre.label} · ${a.relation || ""}`', '${autre.label} · ${libRel(a.relation)}`', "liste du focus"),
        ('new Option(`${r || tj("engine/templates/engine/ontologie.html:js:746:78")} (${nb})`, r)',
         'new Option(`${libRel(r) || tj("engine/templates/engine/ontologie.html:js:746:78")} (${nb})`, r)', "select du focus"),
        ('ctx.fillText(a.source === focusId ? rel + " →" : a.cible === focusId ? "← " + rel : rel,',
         'ctx.fillText(a.source === focusId ? libRel(rel) + " →" : a.cible === focusId ? "← " + libRel(rel) : libRel(rel),',
         "texte sur les liens"),
        ('<span style="color:${a.couleur||"#888"}">${a.relation}</span>',
         '<span style="color:${a.couleur||"#888"}">${libRel(a.relation)}</span>', "explorateur"),
        ('o.value = t; o.textContent = t; selT.appendChild(o);', 'o.value = t; o.textContent = libType(t); selT.appendChild(o);',
         "explorateur types"),
        ('o.value = r; o.textContent = r; selR.appendChild(o);', 'o.value = r; o.textContent = libRel(r); selR.appendChild(o);',
         "explorateur relations"),
        ('`${a.source} → ${a.cible} (${a.relation})`', '`${a.source} → ${a.cible} (${libRel(a.relation)})`', "titre description"),
    ]
    for ancien, nouveau, nom in rempl:
        txt, n = remplace(txt, ancien, nouveau, nom)
        print(f"  {'ok' if n else '--'} {nom}")
    if txt != t0:
        sauve(p, txt, args)
    print("Terminé." + (" (dry-run : rien écrit)" if args.dry_run else ""))
    print("Étape suivante : python3 patchs/i18n_traduire_auto.py --filtre ontologie.")


if __name__ == "__main__":
    main()
