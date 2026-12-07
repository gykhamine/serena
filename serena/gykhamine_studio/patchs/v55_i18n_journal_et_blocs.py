#!/usr/bin/env python3
"""v55_i18n_journal_et_blocs.py — i18n de deux familles de textes qui restaient en français quand l'interface est en anglais :

  1. JOURNAL / TERMINAL : tout message passé à global_log("...") ou global_log(f"...") — et aux assistants de journal self._log / log_cb / log quand
     il est en français — (c'est ce qu'affiche le terminal :
     « 🌐 API web activées… », « 📂 Ouverture de … en mode Django », etc.) devient t("<fichier>:log:<ligne>:<col>") ou
     tf("<fichier>:log:<ligne>:<col>", expr…) ; fr.json = texte d'origine (gabarit « {0} » pour une f-string), en.json = TRAD_EN
     ci-dessous (un gabarit absent de TRAD_EN reçoit "" puis patchs/i18n_completer_en.py le comble avec le français).
     Exclus : i18n.py et config.py (circulaires : global_log y est défini / t y est chargé), tout ce qui est hors fonction
     (évalué avant le choix de la langue), les messages sans mot (traceback, {exc} seul), les fonctions où `t`/`tf` est
     masqué par une variable locale (listées : à traiter à la main).
  2. NOMS DE BLOCS : parser.py produit des noms de blocs français (« Docstring / Commentaire multiligne », « Commentaire »,
     « Séparateur »…) mémorisés dans block["name"] (comparés et réutilisés ailleurs : la donnée ne change pas). Ils sont
     traduits à l'AFFICHAGE par t_const(nom, "parser.py") (clés « parser.py:const:<nom français> » de fr.json/en.json) ;
     un nom de fonction/classe n'a pas de clé : il reste tel quel.

Idempotent (2e passage = 0). .bak par fichier modifié (supprimés avant la livraison du ZIP).
Usage (racine du projet) :  python3 patchs/v55_i18n_journal_et_blocs.py [--liste | --dry-run]
  --liste : affiche les gabarits à traduire (utile pour compléter TRAD_EN), ne modifie rien.
"""
import ast, importlib.util, json, os, re, shutil, sys

RACINE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
_spec = importlib.util.spec_from_file_location("gtk_i18n", os.path.join(RACINE, "patchs", "gtk_i18n_affiches.py"))
g = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(g)  # modele(), interieurs(), ajoute_imports()

EXCL = ("base_projects", "migrations", "tests", "patchs", "scripts", "experience", "etape", "docs", "documentation_officielle",
        "log_de_maintenace", "i18n_defaults", "__pycache__", "legal", "architecture")
FICHIERS_EXCLUS = ("i18n.py", "config.py")
# global_log : tout message ; assistants de journal du projet (self._log, log_cb, log) : seulement s'il est en français
APPELS_LOG = ("global_log", "_log", "log_cb", "log")
FR = re.compile(r"[àâçéèêëîïôûùüÿœÀÉ]|\b(le|la|les|des|une|pour|avec|dans|erreur|impossible|ce|cette|ne|pas|est|sont|sur|sans|aux|vous|nous|échec|lancement|ouverture|fichier|dossier|serveur|démarr\w+|arrêt\w*|activ\w+|trouv\w+|introuvable|terminé|annulé)\b", re.I)

# Noms de blocs français produits par parser.py / block_editor_view.py -> anglais
NOMS_BLOCS = {
    "Docstring / Commentaire multiligne": "Docstring / Multiline comment",
    "Commentaire": "Comment",
    "Commentaire bloc": "Block comment",
    "Commentaire HTML": "HTML comment",
    "Séparateur": "Separator",
    "Code module": "Module code",
}

# gabarit français (f-string : {0}, {1}…) -> anglais, dans patchs/v55_trad_journal_en.json (rempli à partir de --liste)
try:
    TRAD_EN = json.load(open(os.path.join(RACINE, "patchs", "v55_trad_journal_en.json"), encoding="utf-8"))
except OSError:
    TRAD_EN = {}


def lie_t(fonctions, tree):
    """Vrai si `t` ou `tf` est lié localement (argument, affectation, for, with, import, def) dans une des fonctions."""
    for f in fonctions:
        for x in ast.walk(f):
            if isinstance(x, ast.arg) and x.arg in ("t", "tf"): return True
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store) and x.id in ("t", "tf"): return True
            if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x is not f and x.name in ("t", "tf"): return True
    for nd in tree.body:  # module : `t = ...`, `def t`
        for x in ast.walk(nd) if not isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else [nd]:
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store) and x.id in ("t", "tf"): return True
            if isinstance(x, (ast.FunctionDef, ast.ClassDef)) and x.name in ("t", "tf"): return True
    return False


def candidats():
    """[(chemin, arbre, source, nœud-message, [fonctions englobantes])] pour chaque global_log("...") traduisible."""
    res = []
    for r, _, fs in os.walk(RACINE):
        if any(x in os.path.relpath(r, RACINE) for x in EXCL): continue
        for fn in fs:
            if not fn.endswith(".py") or fn in FICHIERS_EXCLUS and r == RACINE: continue
            p = os.path.join(r, fn)
            src = open(p, encoding="utf-8").read()
            try: tree = ast.parse(src)
            except Exception: continue
            par = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
            for n in ast.walk(tree):
                nom = getattr(n.func, "id", getattr(n.func, "attr", "")) if isinstance(n, ast.Call) else ""
                if not (nom in APPELS_LOG and n.args): continue
                a = n.args[0]
                if isinstance(a, ast.Constant) and isinstance(a.value, str): txt = a.value
                elif isinstance(a, ast.JoinedStr): txt = "".join(v.value for v in a.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
                else: continue
                if not re.search(r"[A-Za-zÀ-ÿ]{3,}", re.sub(r"\[[^\]]*\]", "", txt)): continue  # « [UpdateAPI] » + {exc} : rien à traduire
                if nom != "global_log" and not FR.search(txt): continue
                fonctions, q = [], par.get(a)
                while q is not None:
                    if isinstance(q, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)): fonctions.append(q)
                    q = par.get(q)
                res.append((p, tree, src, a, fonctions))
    return res


def main():
    dry, liste = "--dry-run" in sys.argv, "--liste" in sys.argv
    fr_p, en_p = (os.path.join(RACINE, "i18n_defaults", n) for n in ("fr.json", "en.json"))
    fr = json.load(open(fr_p, encoding="utf-8")); en = json.load(open(en_p, encoding="utf-8"))
    par_fichier, hors_fonction, masques, non_trad = {}, [], [], []
    for p, tree, src, a, fonctions in candidats():
        rel = os.path.relpath(p, RACINE).replace(os.sep, "/")
        if not fonctions: hors_fonction.append(f"{rel}:{a.lineno}"); continue
        if lie_t(fonctions, tree): masques.append(f"{rel}:{a.lineno}"); continue
        par_fichier.setdefault((p, rel), []).append(a)
    total, fichiers, gabarits, ajout_imp = 0, 0, {}, []
    for (p, rel), noeuds in par_fichier.items():
        src = open(p, encoding="utf-8").read()
        noeuds, _ = g.interieurs(noeuds)
        b = [l.encode("utf-8") for l in src.split("\n")]; besoin = set(); fait = 0
        for n in sorted(noeuds, key=lambda x: (x.lineno, x.col_offset), reverse=True):
            cle = f"{rel}:log:{n.lineno}:{n.col_offset}"
            if isinstance(n, ast.JoinedStr):
                m = g.modele(n, src)
                if m is None: non_trad.append(f"{rel}:{n.lineno}"); continue
                gabarit, args = m
                ref = ("tf(\"%s\", %s)" % (cle, ", ".join(args)) if args else "t(\"%s\")" % cle).encode("utf-8")
                besoin.add("tf" if args else "t")
            else:
                gabarit = n.value; ref = f't("{cle}")'.encode("utf-8"); besoin.add("t")
            gabarits.setdefault(gabarit, []).append(cle)
            fr[cle] = gabarit; en[cle] = TRAD_EN.get(gabarit, en.get(cle, ""))
            if n.lineno == n.end_lineno:
                l = b[n.lineno - 1]; b[n.lineno - 1] = l[:n.col_offset] + ref + l[n.end_col_offset:]
            else:
                debut = b[n.lineno - 1][:n.col_offset]; fin = b[n.end_lineno - 1][n.end_col_offset:]
                b[n.lineno - 1:n.end_lineno] = [debut + ref + fin]
            fait += 1
        if not fait: continue
        nouveau = "\n".join(x.decode("utf-8") for x in b)
        nouveau, ajoute = g.ajoute_imports(nouveau, rel, sorted(besoin))
        if ajoute: ajout_imp.append(rel)
        compile(nouveau, p, "exec")
        total += fait; fichiers += 1
        if not dry and not liste:
            shutil.copy(p, p + ".bak"); open(p, "w", encoding="utf-8").write(nouveau)
    for nom, anglais in NOMS_BLOCS.items():
        fr.setdefault(f"parser.py:const:{nom}", nom); en.setdefault(f"parser.py:const:{nom}", anglais)
    if liste:
        for gab in sorted(gabarits): print(json.dumps(gab, ensure_ascii=False))
        print(f"\n{len(gabarits)} gabarit(s) distinct(s), {total} message(s)")
    elif not dry:
        json.dump(fr, open(fr_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(en, open(en_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{total} message(s) de journal dans {fichiers} fichier(s) {'à passer' if dry or liste else 'passés'} ; import ajouté dans {len(ajout_imp)} fichier(s)")
    sans_en = [k for gab, ks in gabarits.items() if gab not in TRAD_EN for k in ks]
    if sans_en: print(f"{len(sans_en)} message(s) sans traduction anglaise dans TRAD_EN")
    if masques: print("`t`/`tf` masqué localement (à traiter à la main) :", ", ".join(masques))
    if hors_fonction: print("Hors fonction (non modifié) :", ", ".join(hors_fonction))
    if non_trad: print("f-string non traduisible (format imbriqué) :", ", ".join(non_trad))


if __name__ == "__main__":
    main()
