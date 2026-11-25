#!/usr/bin/env python3
"""gtk_i18n_affiches.py — passe en catalogue les textes français affichés en dur dans l'interface GTK
(app/, widgets/, plugins/, ai_engine/, racine du paquet) que i18n_patch.py (regex, ligne par ligne) n'avait pas vus.

Détection : scripts/verifier_i18n_affiche.py::candidats_gtk (AST) — chaîne OU f-string (y compris sur plusieurs lignes)
passée à un constructeur/méthode d'affichage ou à un argument nommé d'affichage (title=, label=, ...), DANS une fonction
(le niveau module/classe est évalué avant le choix de la langue : signalé, jamais modifié).
  chaîne     "Texte"                 ->  t("<fichier>:g:<ligne>:<colonne>")
  f-string   f"{n} fichier(s) {x!r}" ->  tf("<fichier>:g:<ligne>:<colonne>", n, x)   (gabarit « {0} fichier(s) {1!r} » dans fr.json)
fr.json = texte d'origine ; en.json = "" (puis patchs/i18n_completer_en.py). Ajoute t / tf à l'import i18n du fichier.
.bak par fichier. Idempotent (2e passage = 0). Une f-string à format imbriqué ({x:{w}}) n'est pas traduisible : signalée.
Usage (racine du paquet) :  python3 patchs/gtk_i18n_affiches.py [--dry-run]
"""
import ast, json, os, shutil, sys, importlib.util

RACINE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
spec = importlib.util.spec_from_file_location("verif", os.path.join(RACINE, "scripts", "verifier_i18n_affiche.py"))
verif = importlib.util.module_from_spec(spec); spec.loader.exec_module(verif)
CONV = {115: "!s", 114: "!r", 97: "!a"}
PAREN = (ast.Tuple, ast.NamedExpr, ast.Yield, ast.YieldFrom, ast.Starred, ast.Lambda)


def modele(n, src):
    """(gabarit « {0}… », [expressions source]) d'une f-string, ou None si non traduisible."""
    parts, args = [], []
    for v in n.values:
        if isinstance(v, ast.Constant):
            parts.append(v.value.replace("{", "{{").replace("}", "}}")); continue
        fs = v.format_spec.values if v.format_spec else []
        e = ast.get_source_segment(src, v.value)
        if any(not isinstance(x, ast.Constant) for x in fs) or e is None: return None
        if isinstance(v.value, PAREN): e = f"({e})"
        if e not in args: args.append(e)
        parts.append("{%d%s%s}" % (args.index(e), CONV.get(v.conversion, ""), (":" + "".join(x.value for x in fs)) if fs else ""))
    return "".join(parts), args


def interieurs(noeuds):
    """Écarte les nœuds contenus dans un autre nœud retenu (deux remplacements ne doivent jamais se chevaucher)."""
    pos = lambda x: (x.lineno, x.col_offset, -x.end_lineno, -x.end_col_offset)
    garde = []
    for n in sorted(noeuds, key=pos):
        if not any((g.lineno, g.col_offset) <= (n.lineno, n.col_offset) and (n.end_lineno, n.end_col_offset) <= (g.end_lineno, g.end_col_offset) for g in garde):
            garde.append(n)
    return garde, len(noeuds) - len(garde)


def ajoute_imports(nouveau, rel, besoin):
    tree = ast.parse(nouveau)
    deja = {a.name for n in tree.body if isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[-1] == "i18n"
            or isinstance(n, ast.ImportFrom) and n.module is None and any(a.name == "i18n" for a in n.names) for a in n.names}
    manque = [x for x in besoin if x not in deja]
    if not manque: return nouveau, False
    imp = "from " + "." * (rel.count("/") + 1) + "i18n import " + ", ".join(manque)  # app/x.py -> '..' ; x.py racine -> '.'
    dernier = 0
    for nd in tree.body:
        if isinstance(nd, (ast.Import, ast.ImportFrom)): dernier = nd.end_lineno
        elif dernier: break
        elif not (isinstance(nd, ast.Expr) and isinstance(nd.value, ast.Constant)): break
        else: dernier = nd.end_lineno
    L = nouveau.split("\n"); L.insert(dernier, imp)
    return "\n".join(L), True


def main():
    dry = "--dry-run" in sys.argv
    fr_p, en_p = (os.path.join(RACINE, "i18n_defaults", n) for n in ("fr.json", "en.json"))
    fr = json.load(open(fr_p, encoding="utf-8")); en = json.load(open(en_p, encoding="utf-8"))
    par_fichier = {}
    for p, n in verif.candidats_gtk(RACINE):
        par_fichier.setdefault(p, []).append(n)
    total = fichiers = imbriques = 0; ajout_imp = []; non_trad = []
    for p, noeuds in par_fichier.items():
        rel = os.path.relpath(p, RACINE).replace(os.sep, "/")
        src = open(p, encoding="utf-8").read()
        noeuds, ign = interieurs(noeuds); imbriques += ign
        lignes = src.split("\n"); b = [l.encode("utf-8") for l in lignes]; besoin = set(); fait = 0
        for n in sorted(noeuds, key=lambda x: (x.lineno, x.col_offset), reverse=True):
            cle = f"{rel}:g:{n.lineno}:{n.col_offset}"
            if isinstance(n, ast.JoinedStr):
                m = modele(n, src)
                if m is None: non_trad.append(f"{rel}:{n.lineno}"); continue
                gabarit, args = m; fr[cle] = gabarit
                ref = ("tf(\"%s\", %s)" % (cle, ", ".join(args)) if args else "t(\"%s\")" % cle).encode("utf-8")
                besoin.add("tf" if args else "t")
            else:
                fr[cle] = n.value; ref = f't("{cle}")'.encode("utf-8"); besoin.add("t")
            en.setdefault(cle, "")
            if n.lineno == n.end_lineno:
                l = b[n.lineno - 1]; b[n.lineno - 1] = l[:n.col_offset] + ref + l[n.end_col_offset:]
            else:
                debut = b[n.lineno - 1][:n.col_offset]; fin = b[n.end_lineno - 1][n.end_col_offset:]
                b[n.lineno - 1:n.end_lineno] = [debut + ref + fin]
            fait += 1
        if not fait: continue
        nouveau = "\n".join(x.decode("utf-8") for x in b)
        # config.py : i18n.py l'importe -> import de t LOCAL dans la fonction (jamais au niveau module : circulaire)
        nouveau, ajoute = (nouveau, False) if rel == "config.py" else ajoute_imports(nouveau, rel, sorted(besoin))
        if ajoute: ajout_imp.append(rel)
        compile(nouveau, p, "exec")
        total += fait; fichiers += 1
        if not dry:
            shutil.copy(p, p + ".bak"); open(p, "w", encoding="utf-8").write(nouveau)
    if not dry:
        json.dump(fr, open(fr_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(en, open(en_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{total} texte(s) dans {fichiers} fichier(s) {'à passer' if dry else 'passés'} ; import ajouté dans {len(ajout_imp)} fichier(s)")
    if imbriques: print(f"{imbriques} texte(s) interne(s) à une f-string retenue : à relire (le détecteur les reverra au passage suivant)")
    if non_trad: print("f-string(s) non traduisible(s) (format imbriqué) :", ", ".join(non_trad))
    niv = verif.candidats_gtk(RACINE, niveau_module=True)
    print(f"Signalé, non modifié : {len(niv)} texte(s) affiché(s) au niveau module/classe (évalués avant le choix de la langue)")
    for p, n in niv[:40]: print("  ", os.path.relpath(p, RACINE), n.lineno)


if __name__ == "__main__":
    main()
