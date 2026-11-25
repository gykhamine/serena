#!/usr/bin/env python3
"""Fiche fichier, onglet Diagnostic : 10 constats d'analyse de code en plus (fiche_fichier._qualite, une seule analyse `ast` du fichier ouvert,
aucun second parcours du projet, aucune exécution) : 1 complexité cyclomatique, 2 imbrication maximale, 3 trop de paramètres, 4 valeurs par défaut
mutables, 5 imports inutilisés, 6 chaînes littérales répétées, 7 fonctions au corps identique, 8 gestionnaires d'exception trop larges ou muets
(rappel de la règle « jamais de pass seul »), 9 code inatteignable, 10 métriques (code / commentaires / lignes vides, tous langages).
Modifie fiche_fichier.py, widgets/file_panel/fiche_dialog.py et les catalogues i18n_defaults/{fr,en}.json. Idempotent.
Usage : python3 patchs/fiche_diag_qualite.py [--simuler]"""
import ast, json, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
K = "widgets/file_panel/fiche_dialog.py:diag_"

QUALITE = '''# ── Qualité du code : 10 constats d'analyse statique du fichier (ast pour Python, métriques pour tous) — codes seulement ──────────
_FN, _NEST = (ast.FunctionDef, ast.AsyncFunctionDef), (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_BRANCH = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp, ast.Assert, ast.comprehension)
_CMT = {"python": "#", "shell": "#", "javascript": "//", "css": "/*", "html": "<!--"}
_SEUIL = {"cx": 10, "deep": 4, "params": 6}   # au-delà : signalé (complexité, niveaux d'imbrication, paramètres hors self/cls)


def _funcs(n, pre=""):
    for c in ast.iter_child_nodes(n):
        if isinstance(c, _FN):
            yield pre + c.name, c
        yield from _funcs(c, pre + c.name + "." if isinstance(c, (*_FN, ast.ClassDef)) else pre)


def _depth(n, d=0):
    return max([_depth(c, d + isinstance(c, _NEST)) for c in ast.iter_child_nodes(n)] + [d])


def _qualite(fi: FileInfo) -> dict:
    ls = fi.text.split("\\n")
    blank, com = sum(not l.strip() for l in ls), sum(bool(_CMT.get(fi.lang)) and l.strip().startswith(_CMT[fi.lang]) for l in ls)
    out = {"metrics": {"code": len(ls) - blank - com, "comment": com, "blank": blank, "ratio": round(100 * com / max(1, len(ls) - blank))}}
    if fi.py is None:
        return out
    tree = ast.parse(fi.text)
    fns = list(_funcs(tree))
    nb = lambda f: (lambda a: len(a.posonlyargs + a.args + a.kwonlyargs) + bool(a.vararg) + bool(a.kwarg) - bool(a.args and a.args[0].arg in ("self", "cls")))(f.args)
    rows = {"cx": [(q, f, 1 + sum(len(x.values) - 1 if isinstance(x, ast.BoolOp) else isinstance(x, _BRANCH) for x in ast.walk(f))) for q, f in fns],
            "deep": [(q, f, _depth(f)) for q, f in fns], "params": [(q, f, nb(f)) for q, f in fns]}
    for k, r in rows.items():
        out[k] = sorted(({"name": q, "line": f.lineno, "n": n} for q, f, n in r if n > _SEUIL[k]), key=lambda x: -x["n"])[:50]
    out["mutdef"] = [{"name": q, "line": f.lineno} for q, f in fns if any(isinstance(d, (ast.List, ast.Dict, ast.Set)) or isinstance(d, ast.Call)
                     and getattr(d.func, "id", "") in ("list", "dict", "set") for d in f.args.defaults + [x for x in f.args.kw_defaults if x])][:50]
    sonde = {i.lineno for t in ast.walk(tree) if isinstance(t, ast.Try) for b in t.body for i in ast.walk(b) if isinstance(i, (ast.Import, ast.ImportFrom))}
    used = {x.id for x in ast.walk(tree) if isinstance(x, ast.Name)} | {s.value for x in ast.walk(tree) if isinstance(x, ast.Assign)
            and any(getattr(g, "id", "") == "__all__" for g in x.targets) for s in ast.walk(x.value) if isinstance(s, ast.Constant)}
    ann = [a for x in ast.walk(tree) for a in (getattr(x, "annotation", None), getattr(x, "returns", None)) if a]   # annotation écrite en chaîne : usage réel
    used |= {w for a in ann for c in ast.walk(a) if isinstance(c, ast.Constant) and isinstance(c.value, str) for w in re.findall(r"\\w+", c.value)}
    out["unused"] = [{"name": n, "line": i.lineno} for i in ast.walk(tree) if isinstance(i, (ast.Import, ast.ImportFrom)) and i.lineno not in sonde
                     and "noqa" not in ls[i.lineno - 1] and getattr(i, "module", "") != "__future__" and not fi.rel.endswith("__init__.py")
                     for a in i.names if a.name != "*" and (n := (a.asname or a.name).split(".")[0]) not in used][:50]
    skip = {id(a) for c in ast.walk(tree) if isinstance(c, ast.Call) and getattr(c.func, "id", "") in ("t", "tf", "_") for a in c.args} \\
        | {id(s.value) for s in ast.walk(tree) if isinstance(s, ast.Expr)} | {id(v) for s in ast.walk(tree) if isinstance(s, ast.JoinedStr) for v in s.values}
    cnt = {}
    for x in ast.walk(tree):
        if isinstance(x, ast.Constant) and isinstance(x.value, str) and len(x.value) >= 15 and id(x) not in skip:
            cnt.setdefault(x.value, []).append(x.lineno)
    out["dupstr"] = sorted(({"name": s[:80], "line": min(l), "n": len(l)} for s, l in cnt.items() if len(l) >= 3), key=lambda x: -x["n"])[:50]
    seen, out["dupfn"] = {}, []
    for q, f in fns:
        body = f.body[1:] if ast.get_docstring(f) is not None else f.body
        if len(body) >= 3:
            k = ast.dump(ast.Module(body, []))
            if k in seen:
                out["dupfn"].append({"name": q, "line": f.lineno, "other": seen[k]})
            seen.setdefault(k, q)
    sw = []
    for h in (h for t in ast.walk(tree) if isinstance(t, ast.Try) and not any(isinstance(y, (ast.Import, ast.ImportFrom)) for b in t.body for y in ast.walk(b))
              for h in t.handlers):   # essai d'import facultatif : l'échec est la réponse, pas une erreur
        tn = ast.unparse(h.type) if h.type else ""
        quiet = not any(isinstance(y, (ast.Raise, ast.Call)) for b in h.body for y in ast.walk(b))
        tag = "bare" if not tn else "pass" if all(isinstance(b, ast.Pass) for b in h.body) else "wide" if quiet and tn in ("Exception", "BaseException") else ""
        if tag:
            sw.append({"name": ("except " + tn).strip(), "line": h.lineno, "tag": tag})
    out["swallow"] = sw[:50]
    out["unreach"] = [{"name": ls[l[i + 1].lineno - 1].strip()[:160], "tag": type(l[i]).__name__.lower(), "line": l[i + 1].lineno} for n in ast.walk(tree)
                      for f in ("body", "orelse", "finalbody") if isinstance(l := getattr(n, f, None), list)
                      for i in range(len(l) - 1) if isinstance(l[i], (ast.Return, ast.Raise, ast.Continue, ast.Break))][:50]
    return out


'''

SECTIONS = '''                (K + "cx", [(d["name"], tf(K + "cx_item", d["n"]), d["line"]) for d in g.get("cx", [])], True),
                (K + "deep", [(d["name"], tf(K + "deep_item", d["n"]), d["line"]) for d in g.get("deep", [])], True),
                (K + "params", [(d["name"], tf(K + "params_item", d["n"]), d["line"]) for d in g.get("params", [])], True),
                (K + "mutdef", [(d["name"], "", d["line"]) for d in g.get("mutdef", [])], True),
                (K + "unused", [(d["name"], "", d["line"]) for d in g.get("unused", [])], True),
                (K + "dupstr", [(d["name"], tf(K + "dupstr_item", d["n"]), d["line"]) for d in g.get("dupstr", [])], True),
                (K + "dupfn", [(d["name"], tf(K + "dupfn_item", d["other"]), d["line"]) for d in g.get("dupfn", [])], True),
                (K + "swallow", [(d["name"], t(K + "swallow_" + d["tag"]), d["line"]) for d in g.get("swallow", [])], True),
                (K + "unreach", [(d["name"], d["tag"], d["line"]) for d in g.get("unreach", [])], True),
'''

# (fichier, ancre exacte unique, remplacement) — l'ancre est conservée, le texte neuf s'y ajoute
FICHIER = "fiche_fichier.py"
EDITS = {
    FICHIER: [
        ("# ── Diagnostic : 10 constats tirés de l'index déjà construit", None, QUALITE, "avant", "def _qualite("),
        ('        "tests": [r for r, f in idx.files.items() if r != rel and _TESTISH.search(r)', None, '        **_qualite(fi),\n', "avant", "**_qualite(fi),"),
    ],
    "widgets/file_panel/fiche_dialog.py": [
        ('                (K + "dyn", [(d["text"], d["tag"], d["line"]) for d in g["dyn"]], True), (K + "tests", g["tests"], None)]',
         '                (K + "dyn", [(d["text"], d["tag"], d["line"]) for d in g["dyn"]], True), (K + "tests", g["tests"], None),\n' + SECTIONS.rstrip("\n") + "]",
         None, "remplacer", '(K + "cx", '),
        ('        shown = False\n        for key, items, lined in self._diag_sections(g):\n            if not items:',
         '        if g.get("metrics"):\n            page.append(self._note(tf(K + "metrics", *(g["metrics"][k] for k in ("code", "comment", "blank", "ratio")))))\n'
         '        shown = False\n        for key, items, lined in self._diag_sections(g):\n            if not items:', None, "remplacer", 'page.append(self._note(tf(K + "metrics"'),
        ('        for key, items, lined in self._diag_sections(g):\n            if items:\n                L.append("### "',
         '        if g.get("metrics"):\n            L.append(tf("widgets/file_panel/fiche_dialog.py:diag_metrics", *(g["metrics"][k] for k in ("code", "comment", "blank", "ratio"))))\n'
         '        for key, items, lined in self._diag_sections(g):\n            if items:\n                L.append("### "', None, "remplacer", 'L.append(tf("widgets/file_panel/fiche_dialog.py:diag_metrics"'),
    ],
}

CLES = {  # clé -> (fr, en)
    "cx": ("Complexité cyclomatique élevée : plus de 10 chemins d'exécution ({0})", "High cyclomatic complexity: more than 10 execution paths ({0})"),
    "cx_item": ("complexité {0}", "complexity {0}"),
    "deep": ("Imbrication profonde : plus de 4 niveaux de blocs ({0})", "Deep nesting: more than 4 block levels ({0})"),
    "deep_item": ("{0} niveaux", "{0} levels"),
    "params": ("Trop de paramètres : plus de 6 ({0})", "Too many parameters: more than 6 ({0})"),
    "params_item": ("{0} paramètres", "{0} parameters"),
    "mutdef": ("Valeur par défaut modifiable (liste, dictionnaire, ensemble) partagée entre les appels ({0})", "Mutable default value (list, dict, set) shared between calls ({0})"),
    "unused": ("Imports inutilisés ({0})", "Unused imports ({0})"),
    "dupstr": ("Chaînes répétées au moins 3 fois : candidates à une constante ({0})", "Strings repeated at least 3 times: candidates for a constant ({0})"),
    "dupstr_item": ("{0} occurrences", "{0} occurrences"),
    "dupfn": ("Fonctions au corps identique : à factoriser ({0})", "Functions with an identical body: to factor out ({0})"),
    "dupfn_item": ("identique à {0}", "identical to {0}"),
    "swallow": ("Gestionnaires d'exception à revoir : nu, « pass » seul, ou trop large et muet ({0})", "Exception handlers to review: bare, lone “pass”, or too broad and silent ({0})"),
    "swallow_bare": ("except nu : attrape aussi l'arrêt du programme", "bare except: also catches program exit"),
    "swallow_pass": ("pass seul : l'erreur disparaît sans trace (signaler_erreur / journaliser_erreur)", "lone pass: the error vanishes without a trace (signaler_erreur / journaliser_erreur)"),
    "swallow_wide": ("Exception sans appel ni relance : l'erreur est ignorée", "Exception with no call or re-raise: the error is ignored"),
    "unreach": ("Code inatteignable : instruction après return, raise, continue ou break ({0})", "Unreachable code: statement after return, raise, continue or break ({0})"),
    "metrics": ("{0} lignes de code · {1} de commentaires · {2} vides · {3} % de commentaires", "{0} lines of code · {1} of comments · {2} blank · {3}% comments"),
}


def main():
    simuler = "--simuler" in sys.argv
    for nom, edits in EDITS.items():
        p = RACINE / nom
        src = p.read_text(encoding="utf-8")
        for ancre, remplace, neuf, mode, marque in edits:
            if marque in src:
                continue  # déjà appliqué
            assert src.count(ancre) == 1, f"{nom} : ancre introuvable ou ambiguë : {ancre[:60]!r}"
            src = src.replace(ancre, (neuf + ancre) if mode == "avant" else remplace)
        ast.parse(src)  # jamais écrire un fichier devenu invalide
        if not simuler:
            p.write_text(src, encoding="utf-8")
    for lang, i in (("fr", 0), ("en", 1)):
        p = RACINE / "i18n_defaults" / f"{lang}.json"
        brut = p.read_text(encoding="utf-8")
        cat = json.loads(brut)
        assert json.dumps(cat, ensure_ascii=False, indent=2) == brut, f"{p.name} : mise en forme inattendue, aucune écriture"
        if any(K + k not in cat for k in CLES) and not simuler:
            cat.update({K + k: v[i] for k, v in CLES.items() if K + k not in cat})
            p.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
    print("10 constats de qualité ajoutés à la fiche fichier" + (" (simulation, rien écrit)" if simuler else ""))


if __name__ == "__main__":
    sys.exit(main())
