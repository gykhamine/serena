#!/usr/bin/env python3
"""i18n_catalogues_gtk.py — extrait les textes français des catalogues no-code (widgets/css_catalog.py,
js_catalog.py, html_catalog.py, django_tag_catalog.py) vers i18n_defaults/fr.json et en.json, SANS modifier une seule ligne de code.

Ce que le script sort (par lecture AST, aucune exécution du code des catalogues) :
  - `explain` de chaque entrée (le texte du bouton « Expliquer »)      -> clé  widgets/<fichier>:explain:<nom>
  - `usage_hint` des entrées JS qui en ont un                          -> clé  widgets/js_catalog.py:hint:<nom>
  - chaque nom de catégorie (liste CATEGORIES de chaque fichier)       -> clé  widgets/<fichier>:categorie:<nom>

Ce qui reste volontairement en dehors : noms de propriétés/balises/méthodes, valeurs prédéfinies, modèles d'instruction,
URLs MDN (ce sont des identifiants ou du code, pas des textes d'interface).

Anglais : si --traductions fichier.json est donné ({clé: texte anglais}), les clés nouvelles reçoivent cette valeur ;
sinon en.json reçoit "" et la liste des clés restant à traduire est écrite dans docs/i18n_catalogues_a_traduire.json
(clé -> texte français). Une clé déjà présente n'est jamais écrasée (le script peut être relancé sans risque), sauf une
valeur anglaise vide que --traductions peut remplir.

Contrôles à la fin : catalogues JSON valides, mêmes clés dans fr et en, aucune valeur existante modifiée, aucun fichier
de code touché (empreintes avant/après), catégories des entrées toutes déclarées dans CATEGORIES.

NB : en.json est ensuite complété par patchs/i18n_completer_en.py (copie du français, liste des clés à traduire dans docs/) ;
ce script ne fait que préparer les catalogues. L'affichage traduit est branché par patchs/i18n_catalogues_brancher.py
(i18n.t_ou, categories_affichees(), explain_t, usage_hint_t) ; les données des catalogues restent en français.

Usage (racine du projet gscode) :  python3 patchs/i18n_catalogues_gtk.py [--racine .] [--traductions fichier.json] [--simuler]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
from pathlib import Path

FICHIERS = {
    "css_catalog.py": {"explain": 2, "hint": None},
    "js_catalog.py": {"explain": 2, "hint": 5},
    "html_catalog.py": {"explain": 2, "hint": None},
    "django_tag_catalog.py": {"explain": 2, "hint": None},
}
DOSSIER = "widgets"
CATALOGUE = "i18n_defaults"
A_TRADUIRE = "docs/i18n_catalogues_a_traduire.json"


def _assign(arbre: ast.Module, nom: str):
    for n in arbre.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == nom for t in n.targets):
            return n.value
    return None


def _chaine(n):
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None


def extraire(fichier: Path, idx: dict, rel: str):
    """Retourne (textes {clé: français}, anomalies [str], nb_entrées)."""
    arbre = ast.parse(fichier.read_text(encoding="utf-8"))
    textes, anomalies = {}, []
    cats = _assign(arbre, "CATEGORIES")
    declarees = []
    if cats is None or not isinstance(cats, (ast.List, ast.Tuple)):
        anomalies.append(f"{rel}: CATEGORIES introuvable")
    else:
        for e in cats.elts:
            s = _chaine(e)
            if s:
                declarees.append(s)
                textes[f"{rel}:categorie:{s}"] = s
    brut = _assign(arbre, "_RAW")
    if brut is None or not isinstance(brut, ast.List):
        anomalies.append(f"{rel}: _RAW introuvable")
        return textes, anomalies, 0
    nb = 0
    for ligne in brut.elts:
        if not isinstance(ligne, ast.Tuple) or len(ligne.elts) <= idx["explain"]:
            anomalies.append(f"{rel}:{getattr(ligne, 'lineno', '?')}: entrée non reconnue")
            continue
        nb += 1
        nom, cat = _chaine(ligne.elts[0]), _chaine(ligne.elts[1])
        if nom is None:
            anomalies.append(f"{rel}:{ligne.lineno}: nom non littéral")
            continue
        if cat not in declarees:
            anomalies.append(f"{rel}:{ligne.lineno}: catégorie « {cat} » absente de CATEGORIES ({nom})")
        ex = _chaine(ligne.elts[idx["explain"]])
        if not ex:
            anomalies.append(f"{rel}:{ligne.lineno}: explication non littérale ou vide ({nom})")
        else:
            cle = f"{rel}:explain:{nom}"
            if cle in textes and textes[cle] != ex:
                anomalies.append(f"{rel}:{ligne.lineno}: nom en double avec texte différent ({nom})")
            textes[cle] = ex
        if idx["hint"] is not None and len(ligne.elts) > idx["hint"]:
            h = _chaine(ligne.elts[idx["hint"]])
            if h:
                textes[f"{rel}:hint:{nom}"] = h
    return textes, anomalies, nb


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--traductions", help="JSON {clé: texte anglais} pour remplir en.json")
    ap.add_argument("--simuler", action="store_true", help="ne rien écrire, afficher seulement le décompte")
    a = ap.parse_args()
    racine = Path(a.racine).resolve()
    fr_p, en_p = racine / CATALOGUE / "fr.json", racine / CATALOGUE / "en.json"
    for p in (fr_p, en_p):
        if not p.is_file():
            sys.exit(f"{p} introuvable")
    code = {f: racine / DOSSIER / f for f in FICHIERS}
    for f, p in code.items():
        if not p.is_file():
            sys.exit(f"{p} introuvable")
    avant = {f: sha(p) for f, p in code.items()}

    tous, anomalies, bilan = {}, [], {}
    for f, idx in FICHIERS.items():
        rel = f"{DOSSIER}/{f}"
        t, an, nb = extraire(code[f], idx, rel)
        tous.update(t)
        anomalies += an
        bilan[f] = (nb, sum(1 for k in t if ":explain:" in k), sum(1 for k in t if ":hint:" in k),
                    sum(1 for k in t if ":categorie:" in k))

    fr = json.loads(fr_p.read_text(encoding="utf-8"))
    en = json.loads(en_p.read_text(encoding="utf-8"))
    trad = json.loads(Path(a.traductions).read_text(encoding="utf-8")) if a.traductions else {}
    fr0, en0 = dict(fr), dict(en)

    nouvelles, remplies = 0, 0
    for k, v in tous.items():
        if k not in fr:
            fr[k] = v
            en[k] = trad.get(k, "")
            nouvelles += 1
        elif not en.get(k) and trad.get(k):
            en[k] = trad[k]
            remplies += 1
        if k not in en:
            en[k] = trad.get(k, "")

    print("Catalogue        entrées  explain  hint  catégories")
    for f, (nb, ne, nh, nc) in bilan.items():
        print(f"  {f:<16} {nb:>6}  {ne:>7}  {nh:>4}  {nc:>10}")
    print(f"Textes distincts à sortir : {len(tous)} ; clés nouvelles : {nouvelles} ; "
          f"valeurs anglaises remplies sur clés existantes : {remplies}")
    for m in anomalies:
        print("  anomalie :", m)

    a_traduire = {k: tous[k] for k in tous if not en.get(k)}
    if not a.simuler:
        fr_p.write_text(json.dumps(fr, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        en_p.write_text(json.dumps(en, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cible = racine / A_TRADUIRE
        if a_traduire:
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_text(json.dumps(a_traduire, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        elif cible.is_file():
            cible.unlink()
        print(f"Restent à traduire en anglais : {len(a_traduire)}"
              + (f" (liste : {A_TRADUIRE})" if a_traduire else ""))
    else:
        print(f"[simulation] resteraient à traduire en anglais : {len(a_traduire)} ; rien n'a été écrit")

    # contrôles
    ok = True
    fr2 = json.loads(fr_p.read_text(encoding="utf-8")) if not a.simuler else fr
    en2 = json.loads(en_p.read_text(encoding="utf-8")) if not a.simuler else en
    if set(fr2) != set(en2):
        print("ERREUR : fr et en n'ont pas les mêmes clés"); ok = False
    if any(fr2.get(k) != v for k, v in fr0.items()) or any(en2.get(k) != v for k, v in en0.items() if v):
        print("ERREUR : une valeur existante a été modifiée"); ok = False
    if any(sha(p) != avant[f] for f, p in code.items()):
        print("ERREUR : un fichier de code a été modifié"); ok = False
    if anomalies:
        print(f"Attention : {len(anomalies)} anomalie(s) à regarder (voir ci-dessus)")
    print("Résultat :", "OK, code intact, catalogues cohérents" if ok else "ÉCHEC")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
