#!/usr/bin/env python3
"""i18n_completer_en.py — aucune valeur vide : toute clé de fr.json absente ou vide dans en.json reçoit le TEXTE FRANÇAIS
(le texte s'affiche en français tant qu'il n'est pas traduit, mais en.json est complet). Deux catalogues :
  gtk      i18n_defaults/{fr,en}.json                          -> liste docs/i18n_en_a_traduire_gtk.json
  agentgy  base_projects/agentgy/engine/i18n_defaults/{fr,en}.json -> liste docs/i18n_en_a_traduire_agentgy.json
La liste {clé: français} garde la trace des clés encore à traduire (en.json ne permet plus de les distinguer d'un texte
identique dans les deux langues). Rien d'existant n'est modifié : une valeur anglaise non vide n'est jamais touchée.

Traduire plus tard :  python3 patchs/i18n_completer_en.py --traductions fichier.json [--catalogue gtk|agentgy]
  fichier.json = {clé: anglais} ; seules les clés de la liste sont remplacées (puis retirées de la liste) ; une clé de la
  liste dont en.json a déjà été corrigé à la main (≠ français) en sort aussi. Idempotent.
Usage (racine du projet) :  python3 patchs/i18n_completer_en.py [--simuler]
"""
import argparse, json, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
CAT = {"gtk": R / "i18n_defaults", "agentgy": R / "base_projects/agentgy/engine/i18n_defaults"}
LISTE = lambda c: R / "docs" / f"i18n_en_a_traduire_{c}.json"
lire = lambda p: json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
ecrire = lambda p, d: p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

ap = argparse.ArgumentParser()
ap.add_argument("--traductions"); ap.add_argument("--catalogue", choices=list(CAT)); ap.add_argument("--simuler", action="store_true")
a = ap.parse_args()
trad = lire(Path(a.traductions)) if a.traductions else {}
code = 0
for nom, dossier in CAT.items():
    if a.catalogue and nom != a.catalogue: continue
    fr, en = lire(dossier / "fr.json"), lire(dossier / "en.json")
    liste = lire(LISTE(nom))
    copiees = {k: v for k, v in fr.items() if not en.get(k)}
    for k, v in copiees.items(): en[k] = v
    liste.update(copiees)
    mises = 0
    for k, v in trad.items():
        if k in liste and v: en[k] = v; mises += 1
    liste = {k: fr[k] for k in liste if k in fr and en.get(k) == fr[k] and k not in trad}
    manque = [k for k in fr if not en.get(k)] + [k for k in en if k not in fr]
    print(f"{nom:8} : {len(copiees)} clé(s) copiée(s) du français, {mises} traduite(s), {len(liste)} restent à traduire ; "
          f"clés vides : {len([k for k in fr if not en.get(k)])} ; clés de en absentes de fr : {len([k for k in en if k not in fr])}")
    if manque and not a.simuler: code = 1
    if not a.simuler:
        ecrire(dossier / "en.json", en)
        if liste: LISTE(nom).parent.mkdir(exist_ok=True); ecrire(LISTE(nom), liste)
        elif LISTE(nom).is_file(): LISTE(nom).unlink()
sys.exit(code)
