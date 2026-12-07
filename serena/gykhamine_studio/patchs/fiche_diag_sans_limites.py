#!/usr/bin/env python3
"""Fiche fichier, onglet Diagnostic : lève les limites de patchs/fiche_diag_qualite.py et du diagnostic d'origine.
  1. Plus aucun plafond de résultats (50 / 200 / 5 lignes par constat) : tout ce qui est trouvé est montré.
  2. Complexité et imbrication d'une fonction : ses propres instructions seulement (les fonctions, classes et lambdas imbriquées sont comptées à part).
  3. JavaScript : mêmes constats que Python (complexité, imbrication, paramètres, imports inutilisés, chaînes répétées, fonctions identiques,
     catch vides, code inatteignable), par regex sur le texte débarrassé de ses chaînes et commentaires — estimation, numéros de ligne exacts.
  4. Python : le texte d'un script généré dans une chaîne multi-ligne (hors docstring) compte comme usage d'un import (plus de faux « inutilisé »).
Modifie fiche_fichier.py seulement (fiche_dialog.py lit déjà ces clés avec g.get). Idempotent. Usage : python3 patchs/fiche_diag_sans_limites.py [--simuler]"""
import ast, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

JS = r'''_JS_NU = re.compile(r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`""", re.S)   # commentaires et chaînes JS
_JS_BR = re.compile(r"\b(?:if|for|while|case|catch)\b|&&|\|\||\?(?![.?])")
_JS_IMP = re.compile(r"""import\s+([\w$]+)?\s*,?\s*(?:\{([^}]*)\}|\*\s*as\s+([\w$]+))?\s*from\s*['"]|(?:const|let|var)\s+(?:([\w$]+)|\{([^}]*)\})\s*=\s*require\(""")
_JS_FIN = re.compile(r"^\s*(?:return\b|throw\b|break\s*;|continue\s*;)[^\n]*;\s*$")
_JS_CATCH = re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*\}|\.catch\(\s*(?:\([^)]*\)|[\w$]+)?\s*=>\s*\{\s*\}\s*\)")


def _own(f):
    """Nœuds du corps de `f` sans ceux des fonctions, classes ou lambdas imbriquées (elles sont comptées à part)."""
    pile = [f]
    while pile:
        n = pile.pop()
        yield n
        pile += [c for c in ast.iter_child_nodes(n) if not isinstance(c, (*_FN, ast.ClassDef, ast.Lambda))]


def _js_qualite(fi: FileInfo, ls: list) -> dict:
    """Mêmes constats que Python pour un fichier JavaScript : estimation par regex sur le texte sans chaînes ni commentaires (lignes conservées)."""
    sub = lambda m: (" ".join(x.replace("\n", " ") for x in re.findall(r"\$\{([^}]*)\}", m.group(0))) if m.group(0)[0] == "`" else "") + "\n" * m.group(0).count("\n")
    nu = _JS_NU.sub(sub, fi.text)
    nl, out, seen = nu.split("\n"), {}, {}
    rows, out["dupfn"] = {"cx": [], "deep": [], "params": []}, []
    for d in (d for d in _js_defs(fi) if d["kind"] == "function" and d["end"] > d["line"]):
        body = "\n".join(nl[d["line"] - 1:d["end"]])
        head = body[:body.find("{")] if "{" in body else body
        args = head[head.find("(") + 1:head.rfind(")")] if "(" in head else ""
        prof = cur = 0
        for c in body:
            cur += (c == "{") - (c == "}")
            prof = max(prof, cur)
        rows["cx"].append((d, 1 + len(_JS_BR.findall(body))))
        rows["deep"].append((d, prof - 1))
        rows["params"].append((d, len([a for a in re.split(r",(?![^(\[{]*[)\]}])", args) if a.strip()])))
        k = re.sub(r"\s+", "", body[body.find("{"):])
        if d["end"] - d["line"] >= 2 and k in seen:
            out["dupfn"].append({"name": d["name"], "line": d["line"], "other": seen[k]})
        seen.setdefault(k, d["name"])
    for k, r in rows.items():
        out[k] = sorted(({"name": d["name"], "line": d["line"], "n": n} for d, n in r if n > _SEUIL[k]), key=lambda x: -x["n"])
    imp = []
    for m in _JS_IMP.finditer(fi.text):
        noms = [m.group(g) for g in (1, 3, 4) if m.group(g)] + [x.split(" as ")[-1].strip() for g in (2, 5) if m.group(g) for x in m.group(g).split(",")]
        imp += [{"name": n, "line": _line_of(fi.text, m.start())} for n in noms if n and len(re.findall(r"(?<![\w$])" + re.escape(n) + r"(?![\w$])", nu)) <= 1]
    out["unused"], cnt = imp, {}
    for m in _JS_NU.finditer(fi.text):
        if m.group(0)[0] in "\"'" and len(m.group(0)) >= 17:
            cnt.setdefault(m.group(0)[1:-1], []).append(_line_of(fi.text, m.start()))
    out["dupstr"] = sorted(({"name": s[:80], "line": min(l), "n": len(l)} for s, l in cnt.items() if len(l) >= 3), key=lambda x: -x["n"])
    out["swallow"] = [{"name": "catch", "line": _line_of(nu, m.start()), "tag": "pass"} for m in _JS_CATCH.finditer(nu)]
    out["unreach"] = []
    for i, l in enumerate(nl[:-1]):
        if _JS_FIN.match(l):
            j = next((j for j in range(i + 1, len(nl)) if nl[j].strip()), None)
            if j is not None and not nl[j].strip().startswith(("}", ")", "]", "case ", "case\t", "default", "else", "function", "async function", "class ")):
                out["unreach"].append({"name": ls[j].strip()[:160], "tag": l.split()[0].rstrip(";"), "line": j + 1})
    return out


'''

# (ancre unique, remplacement, marqueur d'idempotence)
EDITS = [
    ("def _qualite(fi: FileInfo) -> dict:", JS + "def _qualite(fi: FileInfo) -> dict:", "def _js_qualite("),
    ("    if fi.py is None:\n        return out\n    tree = ast.parse(fi.text)",
     "    if fi.lang == \"javascript\":\n        out.update(_js_qualite(fi, ls))\n    if fi.py is None:\n        return out\n    tree = ast.parse(fi.text)", "out.update(_js_qualite("),
    ("for c in ast.iter_child_nodes(n)] + [d])", "for c in ast.iter_child_nodes(n) if not isinstance(c, (*_FN, ast.ClassDef, ast.Lambda))] + [d])", "ast.ClassDef, ast.Lambda))] + [d])"),
    ("for x in ast.walk(f))) for q, f in fns]", "for x in _own(f))) for q, f in fns]", "for x in _own(f)))"),
    ("    out[\"unused\"] = [{\"name\": n, \"line\": i.lineno}",
     "    docs = {id(s.value) for s in ast.walk(tree) if isinstance(s, ast.Expr)}\n"
     "    used |= {w for x in ast.walk(tree) if isinstance(x, ast.Constant) and isinstance(x.value, str) and \"\\n\" in x.value and len(x.value) > 40 and id(x) not in docs\n"
     "             for w in re.findall(r\"\\w+\", x.value)}   # script généré dans une chaîne : ses noms comptent comme usage\n"
     "    out[\"unused\"] = [{\"name\": n, \"line\": i.lineno}", "script généré dans une chaîne"),
    # plafonds levés
    ("for q, f, n in r if n > _SEUIL[k]), key=lambda x: -x[\"n\"])[:50]", "for q, f, n in r if n > _SEUIL[k]), key=lambda x: -x[\"n\"])", None),
    ("for d in f.args.defaults + [x for x in f.args.kw_defaults if x])][:50]", "for d in f.args.defaults + [x for x in f.args.kw_defaults if x])]", None),
    ("not in used][:50]", "not in used]", None),
    ("if len(l) >= 3), key=lambda x: -x[\"n\"])[:50]\n    seen, out[\"dupfn\"]", "if len(l) >= 3), key=lambda x: -x[\"n\"])\n    seen, out[\"dupfn\"]", None),
    ("out[\"swallow\"] = sw[:50]", "out[\"swallow\"] = sw", None),
    ("ast.Continue, ast.Break))][:50]", "ast.Continue, ast.Break))]", None),
    ("\"dyn\": dyn[:200],", "\"dyn\": dyn,", None),
    ("key=lambda x: -x[\"n\"])[:5],", "key=lambda x: -x[\"n\"]),", None),
    ("\"marks\": marks[:200], \"risky\": risky[:200],", "\"marks\": marks, \"risky\": risky,", None),
    ("(len(stem) > 3 and stem in f.text))][:50],", "(len(stem) > 3 and stem in f.text))],", None),
]


def main():
    simuler = "--simuler" in sys.argv
    p = RACINE / "fiche_fichier.py"
    src, n = p.read_text(encoding="utf-8"), 0
    for ancre, neuf, marque in EDITS:
        if (marque or neuf) in src and (marque or ancre not in src):
            continue  # déjà appliqué
        assert src.count(ancre) == 1, f"ancre introuvable ou ambiguë : {ancre[:70]!r}"
        src, n = src.replace(ancre, neuf), n + 1
    ast.parse(src)  # jamais écrire un fichier devenu invalide
    if not simuler:
        p.write_text(src, encoding="utf-8")
    print(f"{n} modification(s) de fiche_fichier.py" + (" (simulation, rien écrit)" if simuler else ""))


if __name__ == "__main__":
    sys.exit(main())
