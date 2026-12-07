#!/usr/bin/env python3
"""i18n_traduire_auto.py — remplit AUTOMATIQUEMENT les valeurs vides de en.json à partir de fr.json.

Aucune traduction à la main : le script lit le texte français existant (fr.json), le fait traduire par un moteur,
et l'écrit dans en.json. Il ne touche qu'aux valeurs VIDES (les traductions déjà faites sont conservées).

Moteurs (choisis avec --moteur) :
  anthropic  (défaut) API Claude, variable d'environnement ANTHROPIC_API_KEY ; lots de --lot textes par appel.
  argos      Argos Translate, hors ligne : pip install argostranslate (le paquet fr->en est téléchargé au 1er lancement).
  test       moteur factice (préfixe « EN: ») pour vérifier la mécanique sans réseau.

Protection du texte technique (jamais traduit, restitué à l'identique) :
  - placeholders {nom}, {0}, %s, %(x)s, {{ }} et balises {% ... %} / {{ ... }} ;
  - balises HTML <...> et entités &nbsp; ;
  - identifiants entre accents graves `modele_ia` et mots en snake_case (bloc, modele_ia, lien_effectif...).
Si le moteur casse un placeholder ou un identifiant, la valeur est REFUSÉE (reste vide, listée dans le rapport) plutôt
qu'écrite fausse.

Reprise : l'écriture se fait par lots, de façon atomique (fichier temporaire + remplacement) ; en cas d'arrêt,
relancer la même commande reprend là où elle s'est arrêtée.

Usage (depuis la racine du projet gscode) :
    python3 patchs/i18n_traduire_auto.py --dry-run
    ANTHROPIC_API_KEY=... python3 patchs/i18n_traduire_auto.py
    python3 patchs/i18n_traduire_auto.py --moteur argos
    python3 patchs/i18n_traduire_auto.py --catalogues base_projects/agentgy/engine/i18n_defaults --cible en
Options : --lot 40  --limite N (n'en faire que N)  --filtre SOUS_CHAINE_DE_CLE  --modele NOM  --langue-cible en
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

CATALOGUES_DEFAUT = Path(__file__).resolve().parent.parent / "base_projects" / "agentgy" / "engine" / "i18n_defaults"

# Fragments à ne jamais traduire. Ordre = priorité d'extraction.
MOTIFS_PROTEGES = re.compile(
    r"""(\{%.*?%\}|\{\{.*?\}\}|\{[A-Za-z0-9_\.]*(?::[^{}]*)?\}|%\([A-Za-z0-9_]+\)[sdif]|%[sdif]|<[^<>]+>|&[a-z]+;|`[^`]+`"""
    r"""|\b[a-z]+(?:_[a-z0-9]+)+\b)""",
    re.S,
)
JETON = "⟦{}⟧"
RE_JETON = re.compile(r"⟦(\d+)⟧")


def proteger(texte: str):
    """Remplace les fragments techniques par des jetons ⟦n⟧ ; retourne (texte_protégé, [fragments])."""
    fragments: list[str] = []

    def rempl(m):
        fragments.append(m.group(0))
        return JETON.format(len(fragments) - 1)

    return MOTIFS_PROTEGES.sub(rempl, texte), fragments


def restaurer(texte: str, fragments: list[str]):
    """Remet les fragments ; retourne None si un jeton manque, est en trop, ou si le moteur en a inventé."""
    trouves = [int(n) for n in RE_JETON.findall(texte)]
    if sorted(trouves) != list(range(len(fragments))):
        return None
    return RE_JETON.sub(lambda m: fragments[int(m.group(1))], texte)


# ───────────────────────────── moteurs ─────────────────────────────

class MoteurTest:
    def traduire_lot(self, textes):
        return ["EN: " + t for t in textes]


class MoteurArgos:
    def __init__(self, source="fr", cible="en"):
        import argostranslate.package as pkg
        import argostranslate.translate as tr
        installes = {(l.code, ) for l in tr.get_installed_languages()}
        if (source,) not in installes or (cible,) not in installes:
            pkg.update_package_index()
            dispo = pkg.get_available_packages()
            p = next(p for p in dispo if p.from_code == source and p.to_code == cible)
            pkg.install_from_path(p.download())
        self._tr = tr
        self.source, self.cible = source, cible

    def traduire_lot(self, textes):
        return [self._tr.translate(t, self.source, self.cible) for t in textes]


class MoteurAnthropic:
    URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, modele, cible):
        self.cle = os.environ.get("ANTHROPIC_API_KEY")
        if not self.cle:
            sys.exit("ANTHROPIC_API_KEY non définie (ou utilise --moteur argos).")
        self.modele, self.cible = modele, cible

    def traduire_lot(self, textes):
        consigne = (
            f"Traduis chaque texte de l'interface d'une application web du français vers la langue « {self.cible} ». "
            "Les jetons de la forme ⟦n⟧ sont du code : recopie-les à l'identique, au même endroit logique, sans les "
            "traduire ni en ajouter. Garde la ponctuation, les majuscules, les émojis et les sauts de ligne. "
            "Réponds UNIQUEMENT par un tableau JSON de chaînes, dans le même ordre et de même longueur que l'entrée."
        )
        corps = json.dumps({
            "model": self.modele, "max_tokens": 8000,
            "messages": [{"role": "user", "content": consigne + "\n\n" + json.dumps(textes, ensure_ascii=False)}],
        }).encode()
        req = urllib.request.Request(self.URL, corps, {
            "content-type": "application/json", "x-api-key": self.cle, "anthropic-version": "2023-06-01"})
        for essai in range(5):
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    rep = json.load(r)
                brut = "".join(b.get("text", "") for b in rep["content"]).strip()
                brut = re.sub(r"^```(?:json)?|```$", "", brut, flags=re.M).strip()
                res = json.loads(brut)
                if isinstance(res, list) and len(res) == len(textes):
                    return [str(x) for x in res]
                raise ValueError("longueur différente")
            except Exception as e:  # réseau, quota, JSON invalide : on réessaie avec une attente croissante
                print(f"  essai {essai + 1}/5 : {e}", file=sys.stderr)
                time.sleep(2 ** essai)
        return [None] * len(textes)


# ───────────────────────────── principal ─────────────────────────────

def ecrire_atomique(chemin: Path, data: dict):
    tmp = chemin.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, chemin)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalogues", type=Path, default=CATALOGUES_DEFAUT)
    ap.add_argument("--langue-cible", "--cible", dest="cible", default="en")
    ap.add_argument("--moteur", choices=("anthropic", "argos", "test"), default="anthropic")
    ap.add_argument("--modele", default="claude-sonnet-4-6")
    ap.add_argument("--lot", type=int, default=40)
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--filtre", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    fr_p, cible_p = a.catalogues / "fr.json", a.catalogues / f"{a.cible}.json"
    fr = json.loads(fr_p.read_text(encoding="utf-8"))
    cible = json.loads(cible_p.read_text(encoding="utf-8"))

    a_faire = [k for k, v in cible.items()
               if (v is None or v == "") and fr.get(k, "").strip() and a.filtre in k]
    if a.limite:
        a_faire = a_faire[:a.limite]
    print(f"{len(a_faire)} textes vides à traduire sur {len(cible)} ({cible_p})")
    if a.dry_run or not a_faire:
        return

    moteur = (MoteurTest() if a.moteur == "test" else
              MoteurArgos("fr", a.cible) if a.moteur == "argos" else
              MoteurAnthropic(a.modele, a.cible))

    refuses, faits = [], 0
    for i in range(0, len(a_faire), a.lot):
        cles = a_faire[i:i + a.lot]
        prot = [proteger(fr[k]) for k in cles]
        sorties = moteur.traduire_lot([p[0] for p in prot])
        for k, (_, frags), sortie in zip(cles, prot, sorties):
            final = restaurer(sortie, frags) if sortie else None
            if final is None or not final.strip():
                refuses.append(k)
            else:
                cible[k] = final
                faits += 1
        ecrire_atomique(cible_p, cible)  # reprise possible après chaque lot
        print(f"  {min(i + a.lot, len(a_faire))}/{len(a_faire)}  (écrits : {faits}, refusés : {len(refuses)})")

    if refuses:
        rap = a.catalogues / f"i18n_traduction_refuses_{a.cible}.txt"
        rap.write_text("\n".join(refuses) + "\n", encoding="utf-8")
        print(f"{len(refuses)} refusés (jeton/placeholder abîmé ou réponse vide) → {rap} ; relancer la commande les retente.")
    restants = sum(1 for v in cible.values() if not v)
    print(f"Terminé : {faits} traduits, {restants} valeurs encore vides.")


if __name__ == "__main__":
    main()
