#!/usr/bin/env python3
"""Fiche fichier : onglet « Modules » = cartographie des modules du projet autour du fichier ouvert.
Un module = le dossier d'un fichier. L'onglet montre : le module du fichier (fichiers, lignes, couplage, cohésion), les modules que CE fichier
utilise et qui l'utilisent, les fichiers du module avec leurs liens hors module, les modules que le module utilise / qui l'utilisent (avec les
fichiers concernés, boutons fiche / ouvrir), les imports circulaires entre modules, l'impact et les dépendances transitives entre modules, et la
carte de tous les modules du projet. Aucun texte affiché ne vit dans le code : tout passe par t()/tf() (clés i18n_defaults/{fr,en}.json).
Modifie fiche_fichier.py (analyse pure : _mod_graph, _mod_summary, _modules, clé « modules » de fiche()), widgets/file_panel/fiche_dialog.py (onglet,
« Copier la fiche ») et les catalogues i18n_defaults/{fr,en}.json. Idempotent. Usage : python3 patchs/fiche_modules.py [--simuler]"""
import ast, json, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
K = "widgets/file_panel/fiche_dialog.py:"

MODULES_PY = '''# ── Cartographie des modules : un module = le dossier d'un fichier (paquet Python, gabarits, assets…) ────────────────────────
def _mod_of(rel: str) -> str:
    return rel.rsplit("/", 1)[0] if "/" in rel else ""


def _mod_graph(idx: ProjectIndex) -> dict:
    """Graphe des modules du projet, construit une seule fois par index (le cache de l'index le renouvelle) : files (module -> fichiers),
    out / inn (module -> {module lié: {(src, dst)}}), hard (module -> modules importés par import de module), internal (liens dans le module)."""
    g = getattr(idx, "_modg", None)
    if g is not None:
        return g
    files: dict = {}
    for rel in idx.files:
        files.setdefault(_mod_of(rel), []).append(rel)
    out, inn = {m: {} for m in files}, {m: {} for m in files}
    hard, internal = {m: set() for m in files}, {m: set() for m in files}
    for e in idx.edges:
        s, d = e["src"], e["dst"]
        if not d or s == d or e["kind"] not in _LINK_KINDS:
            continue
        ms, md = _mod_of(s), _mod_of(d)
        if ms == md:
            internal[ms].add((s, d))
            continue
        out[ms].setdefault(md, set()).add((s, d))
        inn[md].setdefault(ms, set()).add((s, d))
        if e["kind"] == "import":
            hard[ms].add(md)
    g = idx._modg = {"files": files, "out": out, "inn": inn, "hard": hard, "internal": internal}
    g["all"] = sorted((_mod_summary(idx, g, m) for m in files), key=lambda x: (-(x["ca"] + x["ce"]), x["mod"]))
    return g


def _mod_summary(idx: ProjectIndex, g: dict, m: str) -> dict:
    """Chiffres d'un module : fichiers, lignes, modules utilisés (ce) / utilisateurs (ca), instabilité, liens internes / externes, cohésion."""
    ca, ce = len(g["inn"][m]), len(g["out"][m])
    n_int = len(g["internal"][m])
    n_ext = sum(len(p) for p in g["out"][m].values()) + sum(len(p) for p in g["inn"][m].values())
    return {"mod": m, "n_files": len(g["files"][m]), "n_lines": sum(idx.files[f].lines for f in g["files"][m]), "ca": ca, "ce": ce,
            "instab": round(100 * ce / (ca + ce)) if ca + ce else 0, "internal": n_int, "external": n_ext,
            "cohesion": round(100 * n_int / (n_int + n_ext)) if n_int + n_ext else 0}


def _modules(idx: ProjectIndex, fi: FileInfo) -> dict:
    """Cartographie des modules autour de `fi` (chemins et codes seulement ; l'interface traduit) : self, files, uses, used_by, file_uses,
    file_used_by (modules liés, avec les fichiers concernés), cycles, needs / impact (niveaux de modules), all (tous les modules)."""
    g = _mod_graph(idx)
    rel, mod = fi.rel, _mod_of(fi.rel)

    def view(links, theirs, mine, only=None):
        """links : {module lié: {(src, dst)}} ; theirs / mine : rang (0 = src, 1 = dst) du fichier du module lié / du module affiché ; only : un seul fichier."""
        res = []
        for m, ps in links.items():
            ps = [p for p in ps if only is None or p[mine] == only]
            if ps:
                res.append({"mod": m, "n": len(ps), "files": [{"rel": f, "by": [] if only else sorted({p[mine] for p in ps if p[theirs] == f})}
                                                             for f in sorted({p[theirs] for p in ps})]})
        return sorted(res, key=lambda x: (-x["n"], x["mod"]))
    eo, ei, io, ii = {}, {}, {}, {}
    for ps in g["out"][mod].values():
        for s, d in ps:
            eo.setdefault(s, set()).add(d)
    for ps in g["inn"][mod].values():
        for s, d in ps:
            ei.setdefault(d, set()).add(s)
    for s, d in g["internal"][mod]:
        io.setdefault(s, set()).add(d)
        ii.setdefault(d, set()).add(s)
    hard_out = _bfs(mod, lambda m: sorted(g["hard"].get(m, ())))
    hard_in = _bfs(mod, lambda m: sorted(x for x, s in g["hard"].items() if m in s))
    return {
        "self": _mod_summary(idx, g, mod),
        "files": [{"rel": f, "lines": idx.files[f].lines, "ext_in": len(ei.get(f, ())), "ext_out": len(eo.get(f, ())),
                   "int_in": len(ii.get(f, ())), "int_out": len(io.get(f, ()))} for f in sorted(g["files"][mod])],
        "uses": view(g["out"][mod], 1, 0), "used_by": view(g["inn"][mod], 0, 1),
        "file_uses": view(g["out"][mod], 1, 0, rel), "file_used_by": view(g["inn"][mod], 0, 1, rel),
        "cycles": sorted({m for lv in hard_out for m in lv} & {m for lv in hard_in for m in lv}),
        "needs": _bfs(mod, lambda m: sorted(g["out"].get(m, {}))), "impact": _bfs(mod, lambda m: sorted(g["inn"].get(m, {}))),
        "all": g["all"],
    }


'''

DIALOG_PY = '''    # ── onglet Modules : cartographie du dossier du fichier et de ses liens avec les autres dossiers du projet ─────────────────
    @staticmethod
    def _mod_name(m):
        return m or t("widgets/file_panel/fiche_dialog.py:mod_root")

    def _mod_stats(self, s):
        K = "widgets/file_panel/fiche_dialog.py:mod_"
        txt = tf(K + "stats", s["n_files"], s["n_lines"], s["ce"], s["ca"], s["instab"])
        return txt + (" · " + tf(K + "cohesion", s["cohesion"], s["internal"]) if s["internal"] + s["external"] else "")

    def _mod_block(self, page, head_key, items, by_key):
        """Un déroulant par module lié : ses fichiers (boutons fiche / ouvrir) et, en grisé, les fichiers du côté opposé concernés."""
        if not items:
            return
        page.append(self._heading(tf(head_key, len(items))))
        for i in items:
            page.append(self._lazy_expander(tf("widgets/file_panel/fiche_dialog.py:mod_link_label", self._mod_name(i["mod"]), i["n"]),
                                            lambda inner, fs=i["files"]: inner.append(self._list([self._file_row(f["rel"], tf(by_key, ", ".join(f["by"])) if f["by"] else "") for f in fs]))))

    def _mod_levels(self, page, levels, head_key):
        """Modules touchés (ou nécessaires) par niveaux : direct d'abord, puis indirects."""
        if not levels:
            return
        K = "widgets/file_panel/fiche_dialog.py:mod_"
        page.append(self._heading(tf(head_key, sum(len(lv) for lv in levels))))
        for i, lv in enumerate(levels, 1):
            label = tf(K + "level_1", len(lv)) if i == 1 else tf(K + "level_n", i, len(lv))
            page.append(self._lazy_expander(label, lambda inner, ms=lv: inner.append(self._list([self._file_row(self._mod_name(m), nav=False) for m in ms])), expanded=(i == 1)))

    def _render_modules(self, mp):
        page, K, s = self.pages["modules"], "widgets/file_panel/fiche_dialog.py:mod_", mp["self"]
        page.append(self._heading(tf(K + "head", self._mod_name(s["mod"]))))
        page.append(self._note(self._mod_stats(s)))
        page.append(self._note(t(K + "hint")))
        if mp["cycles"]:
            page.append(self._heading(tf(K + "cycles", len(mp["cycles"]))))
            page.append(self._note(", ".join(self._mod_name(m) for m in mp["cycles"])))
        if not (mp["file_uses"] or mp["file_used_by"]):
            page.append(self._note(t(K + "file_none")))
        self._mod_block(page, K + "file_uses", mp["file_uses"], K + "by_fmt")
        self._mod_block(page, K + "file_used_by", mp["file_used_by"], K + "uses_fmt")
        page.append(Gtk.Separator())
        fs = mp["files"]
        page.append(self._lazy_expander(tf(K + "files_head", len(fs)), lambda inner: inner.append(self._list([self._file_row(
            f["rel"], (t(K + "this_file") + " · " if f["rel"] == self._cur else "") + tf(K + "file_fmt", f["lines"], f["ext_in"], f["ext_out"], f["int_in"], f["int_out"])) for f in fs])),
            expanded=len(fs) <= 30))
        for items, head, none, by in ((mp["uses"], "uses_head", "uses_none", "by_fmt"), (mp["used_by"], "used_by_head", "used_by_none", "uses_fmt")):
            if items:
                self._mod_block(page, K + head, items, K + by)
            else:
                page.append(self._note(t(K + none)))
        self._mod_levels(page, mp["needs"], K + "needs_head")
        self._mod_levels(page, mp["impact"], K + "impact_head")
        page.append(Gtk.Separator())
        page.append(self._lazy_expander(tf(K + "all_head", len(mp["all"])), lambda inner: inner.append(self._list([self._file_row(
            self._mod_name(m["mod"]), (t(K + "this_module") + " · " if m["mod"] == s["mod"] else "") + self._mod_stats(m), nav=False) for m in mp["all"]]))))

'''

COPY_PY = '''        mp, K = d["modules"], "widgets/file_panel/fiche_dialog.py:mod_"
        L += ["", "## " + tf("widgets/file_panel/fiche_dialog.py:tab_modules", len({i["mod"] for i in mp["uses"] + mp["used_by"]})),
              tf(K + "head", self._mod_name(mp["self"]["mod"])), self._mod_stats(mp["self"])]
        if mp["cycles"]:
            L.append("### " + tf(K + "cycles", len(mp["cycles"])))
            L.extend(f"- {self._mod_name(m)}" for m in mp["cycles"])
        for key, items in ((K + "file_uses", mp["file_uses"]), (K + "file_used_by", mp["file_used_by"]), (K + "uses_head", mp["uses"]), (K + "used_by_head", mp["used_by"])):
            if items:
                L.append("### " + tf(key, len(items)))
                L.extend("- " + tf(K + "link_label", self._mod_name(i["mod"]), i["n"]) + " : " + ", ".join(f["rel"] for f in i["files"]) for i in items)
'''

# fichier -> [(ancre, remplacement|None, neuf, mode, marque d'idempotence)]
EDITS = {
    "fiche_fichier.py": [
        ("def fiche(root, target, refresh: bool = False) -> dict:", None, MODULES_PY, "avant", "def _mod_graph("),
        ('        "diag": _diagnostic(idx, fi, defs, importers, link_in, link_out),\n',
         '        "diag": _diagnostic(idx, fi, defs, importers, link_in, link_out),\n        "modules": _modules(idx, fi),   # cartographie des modules (dossiers) autour du fichier\n', None, "remplacer", '"modules": _modules(idx, fi)'),
        ("(impact transitif).", "(impact transitif), et dans quel module (dossier) il vit : modules utilisés / utilisateurs, cycles, carte du projet.", None, "remplacer", "carte du projet."),
    ],
    "widgets/file_panel/fiche_dialog.py": [
        ('        for name in ("impact", "out", "inn", "defs", "mentions", "diag"):', '        for name in ("impact", "out", "inn", "defs", "mentions", "diag", "modules"):', None, "remplacer", '"diag", "modules"):'),
        ('        self._set_title("diag", t("widgets/file_panel/fiche_dialog.py:tab_diag"))\n',
         '        self._set_title("diag", t("widgets/file_panel/fiche_dialog.py:tab_diag"))\n'
         '        self._set_title("modules", tf("widgets/file_panel/fiche_dialog.py:tab_modules", len({i["mod"] for i in data["modules"]["uses"] + data["modules"]["used_by"]})))\n',
         None, "remplacer", '_set_title("modules"'),
        ('        self._render_diag(data["diag"])\n', '        self._render_diag(data["diag"])\n        self._render_modules(data["modules"])\n', None, "remplacer", "self._render_modules(data"),
        ("    def _render_mentions(self, data):", None, DIALOG_PY, "avant", "def _render_modules("),
        ('        g = d["diag"]\n        L += ["", "## " + t("widgets/file_panel/fiche_dialog.py:tab_diag")', None, COPY_PY, "avant", 'mp, K = d["modules"]'),
    ],
}

CLES = {  # clé -> (fr, en)
    "tab_modules": ("Modules ({0})", "Modules ({0})"),
    "mod_root": ("(racine du projet)", "(project root)"),
    "mod_head": ("Module : {0}", "Module: {0}"),
    "mod_hint": ("Un module est le dossier d'un fichier. Un lien est un import, une inclusion ou une ressource entre deux fichiers de dossiers différents.",
                 "A module is a file's folder. A link is an import, include or asset between two files in different folders."),
    "mod_stats": ("{0} fichier(s) · {1} ligne(s) · utilise {2} module(s) · utilisé par {3} module(s) · instabilité {4} %",
                  "{0} file(s) · {1} line(s) · uses {2} module(s) · used by {3} module(s) · instability {4}%"),
    "mod_cohesion": ("{0} % des liens restent dans le module ({1} lien(s) internes)", "{0}% of the links stay inside the module ({1} internal link(s))"),
    "mod_cycles": ("Imports circulaires avec {0} autre(s) module(s) (imports de module, hors imports différés) :",
                   "Circular imports with {0} other module(s) (module imports, not deferred imports):"),
    "mod_file_none": ("Ce fichier n'a aucun lien avec un autre module.", "This file has no link with another module."),
    "mod_file_uses": ("Ce fichier utilise {0} autre(s) module(s)", "This file uses {0} other module(s)"),
    "mod_file_used_by": ("Ce fichier est utilisé par {0} autre(s) module(s)", "This file is used by {0} other module(s)"),
    "mod_by_fmt": ("utilisé par : {0}", "used by: {0}"),
    "mod_uses_fmt": ("utilise : {0}", "uses: {0}"),
    "mod_link_label": ("{0} — {1} lien(s) entre fichiers", "{0} — {1} link(s) between files"),
    "mod_files_head": ("Fichiers du module ({0})", "Files of the module ({0})"),
    "mod_file_fmt": ("{0} ligne(s) · hors module : utilisé par {1}, utilise {2} · dans le module : utilisé par {3}, utilise {4}",
                     "{0} line(s) · outside the module: used by {1}, uses {2} · inside the module: used by {3}, uses {4}"),
    "mod_this_file": ("Fichier ouvert", "Open file"),
    "mod_this_module": ("Module affiché", "Displayed module"),
    "mod_uses_head": ("Modules que ce module utilise ({0})", "Modules this module uses ({0})"),
    "mod_used_by_head": ("Modules qui utilisent ce module ({0})", "Modules that use this module ({0})"),
    "mod_uses_none": ("Ce module n'utilise aucun autre module.", "This module uses no other module."),
    "mod_used_by_none": ("Aucun autre module n'utilise ce module.", "No other module uses this module."),
    "mod_needs_head": ("Ce module dépend, directement ou non, de {0} module(s) :", "This module depends, directly or not, on {0} module(s):"),
    "mod_impact_head": ("Modifier ce module peut toucher {0} module(s) :", "Changing this module can affect {0} module(s):"),
    "mod_level_1": ("Niveau 1, direct — {0} module(s)", "Level 1, direct — {0} module(s)"),
    "mod_level_n": ("Niveau {0}, indirect — {1} module(s)", "Level {0}, indirect — {1} module(s)"),
    "mod_all_head": ("Carte de tous les modules du projet ({0})", "Map of all project modules ({0})"),
}


def main():
    simuler, n = "--simuler" in sys.argv, 0
    for nom, edits in EDITS.items():
        p = RACINE / nom
        src = p.read_text(encoding="utf-8")
        for ancre, remplace, neuf, mode, marque in edits:
            if marque in src:
                continue  # déjà appliqué
            assert src.count(ancre) == 1, f"{nom} : ancre introuvable ou ambiguë : {ancre[:60]!r}"
            src, n = src.replace(ancre, (neuf + ancre) if mode == "avant" else remplace), n + 1
        ast.parse(src)  # jamais écrire un fichier devenu invalide
        if not simuler:
            p.write_text(src, encoding="utf-8")
    for lang, i in (("fr", 0), ("en", 1)):
        p = RACINE / "i18n_defaults" / f"{lang}.json"
        brut = p.read_text(encoding="utf-8")
        cat = json.loads(brut)
        assert json.dumps(cat, ensure_ascii=False, indent=2) == brut, f"{p.name} : mise en forme inattendue, aucune écriture"
        manque = {K + k: v[i] for k, v in CLES.items() if K + k not in cat}
        if manque and not simuler:
            cat.update(manque)
            p.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
        n += len(manque)
    print(f"{n} modification(s)" + (" (simulation, rien écrit)" if simuler else ""))


if __name__ == "__main__":
    sys.exit(main())
