#!/usr/bin/env python3
"""i18n_sortir_json.py — sort TOUS les textes français restés en dur vers les catalogues JSON existants,
SANS modifier une seule ligne de code et SANS rien traduire.

Principe : les scripts de détection déjà présents dans patchs/ (agentgy_i18n_global --tout, agentgy_i18n_attributs,
gtk_i18n_affiches) savent trouver les textes, mais ils réécrivent aussi le code. Ici on les lance sur une COPIE jetable
du projet ; on ne reporte dans les vrais catalogues que les clés NOUVELLES (jamais d'écrasement) :
  fr.json = texte français d'origine ; en.json = "" (à traduire : t() retombe sur le français d'ici là).
Le projet d'origine n'est jamais écrit hors des fichiers i18n_defaults/*.json (et un rapport).

Contrôles à la fin (sans lancer l'application) :
  - empreinte de chaque fichier de code avant/après : aucun .py/.html/.js/.css/... modifié ;
  - chaque .py compile (py_compile, en mémoire) ;
  - catalogues : JSON valides, fr et en ont exactement les mêmes clés, aucune valeur existante modifiée.

Usage (depuis la racine du projet gscode) :  python3 patchs/i18n_sortir_json.py [--racine .]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CATALOGUES = {
    "django": "base_projects/agentgy/engine/i18n_defaults",
    "gtk": "i18n_defaults",
}
# (nom, commande relative à la copie, cwd relatif à la copie)
ETAPES = [
    ("django : HTML + JS + Python (--tout)",
     ["patchs/agentgy_i18n_global.py", "--racine", "base_projects/agentgy", "--tout", "--no-backup"], "."),
    ("django : attributs (title, placeholder, alt, data-guide...)",
     ["patchs/agentgy_i18n_attributs.py"], "base_projects/agentgy"),
    ("gtk : textes affichés",
     ["patchs/gtk_i18n_affiches.py"], "."),
]
EXT_CODE = {".py", ".html", ".js", ".css", ".txt", ".md", ".sh", ".service", ".ts", ".yml", ".yaml", ".toml", ".cfg", ".ini"}


def empreintes(racine: Path, ignorer: set[str]) -> dict[str, str]:
    res = {}
    for p in sorted(racine.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(racine).as_posix()
        if rel in ignorer:
            continue
        res[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return res


def charger(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


_MOT = re.compile(r"[A-Za-zÀ-ÿŒœ]{4,}")


def lexique_francais(cats: dict[str, Path]) -> list[str]:
    """Mots français « sûrs » tirés des catalogues eux-mêmes : mots des valeurs fr.json qui n'apparaissent dans AUCUNE
    valeur anglaise non vide (donc pas de mot commun aux deux langues : message, table, date...). Sert à reconnaître le
    français SANS accent (« Fichier trop volumineux », « Aucun tracé. ») que le test d'origine laissait passer."""
    fr_mots, en_mots = set(), set()
    for v in cats.values():
        for t in charger(v / "fr.json").values():
            fr_mots.update(m.lower() for m in _MOT.findall(t))
        for t in charger(v / "en.json").values():
            if t:
                en_mots.update(m.lower() for m in _MOT.findall(t))
    return sorted(fr_mots - en_mots)


def elargir_detection(copie: Path, lexique: list[str]) -> None:
    """Dans la COPIE jetable seulement : les deux tests « est-ce du français ? » acceptent aussi un mot du lexique."""
    lex_path = copie / "_lexique_fr.json"
    lex_path.write_text(json.dumps(lexique, ensure_ascii=False), encoding="utf-8")
    greffe = (
        "\n\n# --- greffe i18n_sortir_json (copie jetable) ---\n"
        "import json as _j, re as _r\n"
        f"_LEX = set(_j.load(open({str(lex_path)!r}, encoding='utf-8')))\n"
        "def _a_lex(s):\n"
        "    return any(m.lower() in _LEX for m in _r.findall(r'[A-Za-zÀ-ÿŒœ]{4,}', s))\n"
    )
    f = copie / "base_projects/agentgy/i18n_patch_js_html.py"
    src = f.read_text(encoding="utf-8")
    assert "def is_french(s: str) -> bool:" in src
    src = src.replace("def is_french(s: str) -> bool:", "def _is_french_base(s: str) -> bool:", 1)
    ajout = greffe + ("def is_french(s: str) -> bool:\n"
                      "    return _is_french_base(s) or (bool(_r.search(r'[A-Za-zÀ-ÿ]{2}', visible_text(s))) and _a_lex(visible_text(s)))\n\n")
    marque = 'if __name__ == "__main__":'
    i = src.rfind(marque)
    assert i > 0
    f.write_text(src[:i] + ajout + src[i:], encoding="utf-8")
    g = copie / "scripts/verifier_i18n_affiche.py"
    if g.is_file():
        src = g.read_text(encoding="utf-8")
        src += greffe + ("class _FR:\n"
                         "    def __init__(self, base): self.base = base\n"
                         "    def search(self, s): return self.base.search(s) or (_a_lex(s) and _r.search('x', 'x'))\n"
                         "FR = _FR(FR)\n")
        g.write_text(src, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", default=str(Path(__file__).resolve().parent.parent))
    a = ap.parse_args()
    racine = Path(a.racine).resolve()
    cats = {k: racine / v for k, v in CATALOGUES.items()}
    for k, v in cats.items():
        if not (v / "fr.json").is_file():
            sys.exit(f"{v}/fr.json introuvable")

    ignorer = {f"{v}/{n}.json" for v in CATALOGUES.values() for n in ("fr", "en")}
    avant = empreintes(racine, ignorer)
    json_avant = {k: {n: charger(v / f"{n}.json") for n in ("fr", "en")} for k, v in cats.items()}

    with tempfile.TemporaryDirectory(prefix="i18n_copie_") as tmp:
        copie = Path(tmp) / "projet"
        shutil.copytree(racine, copie, ignore=shutil.ignore_patterns("__pycache__", "*.bak"))
        lex = lexique_francais(cats)
        elargir_detection(copie, lex)
        print(f"Détection élargie au français sans accent : {len(lex)} mot(s) de lexique")
        for nom, cmd, cwd in ETAPES:
            print(f"== {nom} ==")
            script = copie / cmd[0]
            if not script.is_file():
                print(f"  ignoré : {cmd[0]} absent")
                continue
            r = subprocess.run([sys.executable, str(script)] + cmd[1:], cwd=copie / cwd,
                               capture_output=True, text=True)
            fin = (r.stdout or "").strip().splitlines()[-3:]
            print("  " + "\n  ".join(fin) if fin else "  (pas de sortie)")
            if r.returncode:
                print(f"  ! code retour {r.returncode} : {(r.stderr or '').strip()[-400:]}")
        # récupération des clés nouvelles
        bilan = {}
        for k, v in cats.items():
            fr0, en0 = json_avant[k]["fr"], json_avant[k]["en"]
            fr1 = charger(copie / CATALOGUES[k] / "fr.json")
            en1 = charger(copie / CATALOGUES[k] / "en.json")
            nouvelles = {c: t for c, t in fr1.items() if c not in fr0}
            fr_out, en_out = dict(fr0), dict(en0)
            for c, t in nouvelles.items():
                fr_out[c] = t
                en_out.setdefault(c, "")          # jamais de texte deviné : vide = à traduire
            for c in fr_out:                       # fr et en gardent les mêmes clés
                en_out.setdefault(c, "")
            for n, d in (("fr", fr_out), ("en", en_out)):
                (v / f"{n}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
            bilan[k] = (len(fr0), len(fr_out), len(nouvelles))
            print(f"{k} : {len(nouvelles)} clé(s) ajoutée(s) ({len(fr0)} -> {len(fr_out)})")

    # ───────── contrôles ─────────
    ok = True
    apres = empreintes(racine, ignorer)
    modifies = [f for f in set(avant) | set(apres) if avant.get(f) != apres.get(f)]
    print(f"\nCode : {len(avant)} fichier(s) comparés, {len(modifies)} modifié(s)/ajouté(s)/supprimé(s)")
    for f in modifies[:20]:
        print("  !", f)
    ok &= not modifies
    erreurs = 0
    for p in racine.rglob("*.py"):
        if "__pycache__" in p.parts:
            continue
        try:
            compile(p.read_bytes(), str(p), "exec")
        except (SyntaxError, ValueError) as e:
            erreurs += 1
            print("  ! compilation :", p.relative_to(racine), e)
    print(f"Python : {erreurs} fichier(s) qui ne compile(nt) pas")
    ok &= erreurs == 0
    for k, v in cats.items():
        fr, en = charger(v / "fr.json"), charger(v / "en.json")
        diff_cles = set(fr) ^ set(en)
        changes = [c for c, t in json_avant[k]["fr"].items() if fr.get(c) != t] + \
                  [c for c, t in json_avant[k]["en"].items() if en.get(c) != t]
        vides = sum(1 for t in en.values() if not t)
        print(f"{k} : fr {len(fr)} / en {len(en)} clés, écart {len(diff_cles)}, valeurs existantes modifiées {len(changes)}, "
              f"en vides {vides}")
        ok &= not diff_cles and not changes
    rapport = ["i18n_sortir_json — rapport", ""] + [f"{k} : {a} -> {b} clés (+{c})" for k, (a, b, c) in bilan.items()]
    rapport += ["", f"Code modifié : {len(modifies)}", f"Fichiers Python non compilables : {erreurs}",
                "Résultat : " + ("OK, rien n'est cassé" if ok else "À VÉRIFIER")]
    (racine / "i18n_sortie_rapport.txt").write_text("\n".join(rapport) + "\n", encoding="utf-8")
    print("\nRésultat :", "OK, rien n'est cassé" if ok else "À VÉRIFIER")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
