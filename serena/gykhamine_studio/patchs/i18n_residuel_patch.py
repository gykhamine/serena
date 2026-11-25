#!/usr/bin/env python3
"""i18n_residuel_patch.py — passe en catalogue les textes français affichés que scripts/verifier_i18n_regex.py détecte encore.

Entrée : les résultats de classe A du détecteur regex (chaîne/f-string affichée, DANS une fonction, fichier du paquet).
Remplacement (même moteur que patchs/gtk_i18n_affiches.py : modele / interieurs / ajoute_imports) :
  chaîne     "Texte"              ->  t("<fichier>:r:<ligne>:<colonne>")
  f-string   f"{n} fichier(s)"    ->  tf("<fichier>:r:<ligne>:<colonne>", n)      (gabarit « {0} fichier(s) » dans fr.json)
fr.json = texte d'origine ; en.json = traduction de --traductions {clé: anglais} si fournie, sinon le texte français
(convention de patchs/i18n_completer_en.py). Chaque fichier modifié : .bak, recompilé avant écriture, import i18n ajouté.
Garde-fous : un nom `t`/`tf` lié localement (paramètre, boucle, affectation…) dans la fonction ou le module empêche le
remplacement (appel impossible) -> signalé, jamais forcé ; f-string à format imbriqué -> signalée.
Idempotent (2e passage = 0 : le détecteur ne voit plus rien). Usage (racine) : python3 patchs/i18n_residuel_patch.py [--dry-run]
[--traductions fichier.json] [--cles-sortie fichier.json]"""
import ast, importlib.util, json, os, shutil, sys

RACINE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def charge(nom, chemin):
    spec = importlib.util.spec_from_file_location(nom, chemin)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


det = charge("verif_regex", os.path.join(RACINE, "scripts", "verifier_i18n_regex.py"))
gtk = charge("gtk_aff", os.path.join(RACINE, "patchs", "gtk_i18n_affiches.py"))
FONCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
PORTEES = FONCTIONS + (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def noms_lies(n):
    """Noms liés LOCALEMENT par une portée (paramètres, affectations, boucles, with/except/import as, def/class)."""
    out = set()
    if isinstance(n, FONCTIONS):
        a = n.args
        for x in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg]:
            if x is not None:
                out.add(x.arg)
    stack = list(ast.iter_child_nodes(n))
    while stack:
        c = stack.pop()
        if isinstance(c, ast.Name) and isinstance(c.ctx, (ast.Store, ast.Del)):
            out.add(c.id)
        elif isinstance(c, ast.ExceptHandler) and c.name:
            out.add(c.name)
        elif isinstance(c, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in c.names)
        elif isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(c.name)  # son corps est une autre portée
            continue
        elif isinstance(c, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            continue
        stack.extend(ast.iter_child_nodes(c))
    return out


def dans_corps(n, parents):
    """True si n est évalué À L'APPEL (corps d'un def / lambda), pas à l'import (défaut d'argument, décorateur, niveau module/classe)."""
    ch, q = n, parents.get(n)
    while q is not None:
        if isinstance(q, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return any(ch is b for b in q.body)
        if isinstance(q, ast.Lambda):
            return True
        if isinstance(q, (ast.ClassDef, ast.Module)):
            return False
        ch, q = q, parents.get(q)
    return False


def masque(tree, noeud, parents, besoin):
    """Premier nom de `besoin` lié localement dans une portée qui englobe `noeud` (ou au niveau module), sinon None."""
    q = parents.get(noeud)
    while q is not None:
        if isinstance(q, PORTEES):
            m = noms_lies(q) & besoin
            if m:
                return sorted(m)[0]
        q = parents.get(q)
    mod = set()
    for c in tree.body:
        if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            mod.add(c.name)
        elif isinstance(c, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.For, ast.With, ast.Try, ast.If)):
            mod |= {x.id for x in ast.walk(c) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)}
        elif isinstance(c, (ast.Import, ast.ImportFrom)) and not (isinstance(c, ast.ImportFrom) and (c.module or "").split(".")[-1] == "i18n"):
            mod.update((a.asname or a.name).split(".")[0] for a in c.names)
    m = mod & besoin
    return sorted(m)[0] if m else None


def main():
    dry = "--dry-run" in sys.argv
    arg = lambda n: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None
    trad = json.load(open(arg("--traductions"), encoding="utf-8")) if arg("--traductions") else {}
    fr_p, en_p = (os.path.join(RACINE, "i18n_defaults", n) for n in ("fr.json", "en.json"))
    fr = json.load(open(fr_p, encoding="utf-8")); en = json.load(open(en_p, encoding="utf-8"))
    par_fichier = {}
    for h in det.detecter(RACINE):
        if h["classe"] == "A":
            par_fichier.setdefault(h["fichier"], []).append(h)
    total = fichiers = 0
    ajout_imp, non_trouve, non_trad, masques, nouvelles = [], [], [], [], {}
    for rel, hits in sorted(par_fichier.items()):
        p = os.path.join(RACINE, rel)
        src = open(p, encoding="utf-8").read()
        tree = ast.parse(src)
        parents = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
        noeuds = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.JoinedStr) or (isinstance(n, ast.Constant) and isinstance(n.value, str)):
                noeuds.setdefault((n.lineno, n.col_offset), n)
        lignes = src.split("\n")
        choisis = []
        for h in hits:
            bcol = len(lignes[h["ligne"] - 1][:h["col"]].encode("utf-8"))
            n = noeuds.get((h["ligne"], bcol))
            if n is None:
                non_trouve.append(f"{rel}:{h['ligne']}"); continue
            if isinstance(parents.get(n), (ast.JoinedStr, ast.FormattedValue)) or not dans_corps(n, parents):
                continue
            choisis.append(n)
        choisis, _ = gtk.interieurs(choisis)
        b = [l.encode("utf-8") for l in lignes]; besoin = set(); fait = 0
        for n in sorted(choisis, key=lambda x: (x.lineno, x.col_offset), reverse=True):
            cle = f"{rel}:{os.environ.get('I18N_TAG', 'r')}:{n.lineno}:{n.col_offset}"  # I18N_TAG : évite toute collision avec des clés d'une passe antérieure
            if isinstance(n, ast.JoinedStr):
                m = gtk.modele(n, src)
                if m is None:
                    non_trad.append(f"{rel}:{n.lineno}"); continue
                gabarit, args = m
                nom = "tf" if args else "t"
                if not args:  # t() ne formate pas : accolades non échappées
                    gabarit = gabarit.replace("{{", "{").replace("}}", "}")
            else:
                gabarit, args, nom = n.value, [], "t"
            mq = masque(tree, n, parents, {nom})
            if mq:
                masques.append(f"{rel}:{n.lineno} ({mq})"); continue
            if cle in fr and fr[cle] != gabarit:
                raise SystemExit(f"collision de clé {cle}")
            fr[cle] = gabarit; en[cle] = trad.get(cle) or en.get(cle) or gabarit; nouvelles[cle] = gabarit
            ref = ("tf(\"%s\", %s)" % (cle, ", ".join(args)) if args else "t(\"%s\")" % cle).encode("utf-8")
            besoin.add(nom)
            if n.lineno == n.end_lineno:
                l = b[n.lineno - 1]; b[n.lineno - 1] = l[:n.col_offset] + ref + l[n.end_col_offset:]
            else:
                debut = b[n.lineno - 1][:n.col_offset]; fin = b[n.end_lineno - 1][n.end_col_offset:]
                b[n.lineno - 1:n.end_lineno] = [debut + ref + fin]
            fait += 1
        if not fait:
            continue
        nouveau = "\n".join(x.decode("utf-8") for x in b)
        nouveau, ajoute = gtk.ajoute_imports(nouveau, rel, sorted(besoin))
        if ajoute:
            ajout_imp.append(rel)
        compile(nouveau, p, "exec")
        total += fait; fichiers += 1
        if not dry:
            shutil.copy(p, p + ".bak"); open(p, "w", encoding="utf-8").write(nouveau)
    if not dry:
        json.dump(fr, open(fr_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(en, open(en_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    if arg("--cles-sortie"):
        json.dump(nouvelles, open(arg("--cles-sortie"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{total} texte(s) dans {fichiers} fichier(s) {'à passer' if dry else 'passés'} ; import ajouté dans {len(ajout_imp)} fichier(s)")
    if non_trouve: print("nœud AST introuvable :", ", ".join(non_trouve))
    if non_trad: print("f-string(s) non traduisible(s) (format imbriqué) :", ", ".join(non_trad))
    if masques: print("nom t/tf masqué localement (non modifié) :", ", ".join(masques))


if __name__ == "__main__":
    main()
