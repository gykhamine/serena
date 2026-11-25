#!/usr/bin/env python3
"""i18n_constantes_patch.py — traduit les TABLES CONSTANTES de libellés (listes, dicts, tuples de niveau module/classe).

Pourquoi un script à part : ces tables sont évaluées à l'import, AVANT le choix de la langue — on ne peut donc pas y mettre
t(). Le français reste dans la table (c'est une donnée, et elle sert parfois de repère), et c'est le SITE D'AFFICHAGE qui
traduit : t_const(texte, "fichier.py") (i18n.py) cherche la clé « fichier.py:const:<texte français> » dans le catalogue
actif et retombe sur le texte lui-même si elle est absente (comme t_ou). Le changement de langue à chaud fonctionne
donc, et aucune comparaison / indexation de table existante n'est touchée.

Ce que fait le script (idempotent) :
  1. ajoute les clés « fichier:const:<texte> » à i18n_defaults/fr.json et en.json (en.json = copie du français, comme
     patchs/i18n_completer_en.py ; une valeur existante n'est jamais écrasée) ;
  2. remplace chaque site d'affichage par t_const(…) (liste EDITS ci-dessous : texte exact avant/après, comptage vérifié) ;
  3. ajoute t_const à l'import i18n du fichier (ou crée l'import) ;
  4. compile chaque fichier modifié AVANT de l'écrire.
Laissés en français VOLONTAIREMENT (identifiants, pas du texte d'interface) : statuts stockés en base
(embedded_browser_downloads), regex, CSS/JS/gabarits de code généré, mots-clés de détection (_ICON_KEYWORDS, _PW_MARKERS,
_TESTS), noms de langues (autonymes), prompts IA (database.DEFAULT_AI_PROMPTS), corps par défaut d'un README généré.

Usage (racine du projet) :  python3 patchs/i18n_constantes_patch.py [--simuler]
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
CAT = R / "i18n_defaults"
SIMULER = "--simuler" in sys.argv


def S(rel):  # littéral de portée, entre guillemets doubles
    return f'"{rel}"'


def Sq(rel):  # idem, entre apostrophes (pour l'intérieur d'une f-string à guillemets doubles)
    return f"'{rel}'"


# ── 1. Catalogue : quelles constantes, quels éléments ────────────────────────────────────────────────────────────────
# (fichier, nom de la constante, mode) — modes : vals (valeurs str d'un dict) | keys (clés) | tup:i,j (éléments i,j de chaque
# tuple d'une liste ou d'un dict) | all (toute chaîne) | gnode (clé "label" des dicts internes) | rules (appels _r(...) : 0,1,3)
CONSTANTES = [
    ("app/servers.py", "_PLUGIN_API_MODE_TOAST", "vals"),
    ("app/servers.py", "_PROJECT_UPDATE_MODE_TOAST", "vals"),
    ("app/servers.py", "_PLUGIN_API_MODE_LABELS", "tup:1,2"),
    ("widgets/html_content_editor_widget.py", "_BRANCH_ADD_LABEL", "vals"),
    ("widgets/html_content_editor_widget.py", "_INSERTABLE", "tup:1"),
    ("widgets/native_editor_widget.py", "_INSERTABLE", "tup:1"),
    ("widgets/logic_editor_widget.py", "_INSERTABLE", "tup:1"),
    ("widgets/logic_editor_widget.py", "_LEAF_LABELS", "vals"),
    ("widgets/js_editor_widget.py", "_INSERTABLE", "tup:1"),
    ("widgets/py_class_widget.py", "_INSERTABLE_MEMBERS", "tup:1"),
    ("widgets/js_class_widget.py", "_INSERTABLE_MEMBERS", "tup:1"),
    ("widgets/native_struct_class_widget.py", "_INSERTABLE_MEMBERS", "tup:1"),
    ("widgets/expression_builder.py", "_LITERAL_HINT", "vals"),
    ("widgets/expression_builder.py", "_NO_OP", "all"),
    ("widgets/expression_builder.py", "_OP_WORDS", "vals"),
    ("widgets/project_dashboard.py", "GRAPH_NODE_STYLE", "gnode"),
    ("widgets/project_dashboard.py", "_DASHBOARD_TABS", "tup:1"),
    ("widgets/django_forms_dialog.py", "SOURCE_LABEL", "vals"),
    ("widgets/activity_bar.py", "_API_MODE_LABEL", "vals"),
    ("widgets/system_explorer_dialog.py", "BASES", "keys"),
    ("widgets/django_migrations_dialog.py", "_OP_LABELS_FR", "vals"),
    ("widgets/django_migrations_dialog.py", "_STATUS_LABEL_FR", "vals"),
    ("widgets/django_urls_dialog.py", "_CUSTOM", "all"),
    ("widgets/universal_builder_dialog.py", "_SOURCES", "tup:0"),
    ("widgets/universal_builder_dialog.py", "_SOURCE_GROUPS", "tup:1"),
    ("widgets/import_list_widget.py", "_LANG_LABEL", "vals"),
    ("widgets/nocode/leaf_form.py", "_LABEL", "vals"),
    ("widgets/c_danger_scanner.py", "_RULES", "rules"),
    ("widgets/block_editor_view.py", "_PY_BLOCK_SPECS", "tup:0,2"),
    ("widgets/block_editor_view.py", "_JS_BLOCK_SPECS", "tup:0,2"),
    ("widgets/block_editor_view.py", "_C_BLOCK_SPECS", "tup:0,2"),
    ("widgets/block_editor_view.py", "_HTML_BLOCK_SPECS", "tup:0,2"),
    ("widgets/block_editor_view.py", "_CSS_BLOCK_SPECS", "tup:0,2"),
    ("widgets/block_editor_view.py", "_SHELL_BLOCK_SPECS", "tup:0,2"),
    ("widgets/block_editor_view.py", "_DEFAULT_BLOCK_SPECS", "tup:0,2"),
    ("ui_icons.py", "ACTION_ICONS", "tup:1"),
    ("database.py", "TOKEN_RESET_PERIOD_LABELS", "vals"),
    ("database.py", "AI_CACHE_TABLES", "gnode"),
]
# textes isolés (pas dans une table) ajoutés à la main
EXTRAS = [
    ("widgets/decorator_list_widget.py", "Personnalisé…"),
    ("widgets/django_migrations_dialog.py", "Opération personnalisée : {0}"),
    ("widgets/django_migrations_dialog.py", "Statut : {0} {1}"),
]


def _chaine(n):
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None


def _valeur(arbre, nom):
    """Valeur de la PREMIÈRE affectation `nom = …` à n'importe quel niveau de module/classe."""
    cibles = [arbre]
    out = None
    stack = list(arbre.body)
    while stack:
        n = stack.pop(0)
        if isinstance(n, (ast.Assign, ast.AnnAssign)):
            tg = n.targets if isinstance(n, ast.Assign) else [n.target]
            if any(isinstance(t, ast.Name) and t.id == nom for t in tg):
                return n.value
        elif isinstance(n, ast.ClassDef):
            stack = list(n.body) + stack
    return out


def _elements(v, mode):
    res = []
    if mode == "all":
        res = [c.value for c in ast.walk(v) if _chaine(c) is not None]
    elif mode == "vals":
        res = [_chaine(x) for x in v.values] if isinstance(v, ast.Dict) else []
    elif mode == "keys":
        res = [_chaine(k) for k in v.keys] if isinstance(v, ast.Dict) else []
    elif mode == "gnode":
        for x in v.values:
            if isinstance(x, ast.Dict):
                for k, val in zip(x.keys, x.values):
                    if _chaine(k) == "label":
                        res.append(_chaine(val))
    elif mode == "rules":
        for c in ast.walk(v):
            if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "_r" and len(c.args) >= 4:
                res += [_chaine(c.args[i]) for i in (0, 1, 3)]
    elif mode.startswith("tup:"):
        idx = [int(i) for i in mode[4:].split(",")]
        items = v.elts if isinstance(v, (ast.List, ast.Tuple)) else (v.values if isinstance(v, ast.Dict) else [])
        for it in items:
            if isinstance(it, ast.Tuple):
                res += [_chaine(it.elts[i]) for i in idx if i < len(it.elts)]
            elif isinstance(it, ast.Constant):
                res.append(_chaine(it))
    return [s for s in res if s and s.strip() and not s.startswith("ui_icons.py:") and re.search(r"[A-Za-zÀ-ÿ]{2}", s)]


def collecter():
    """{(fichier, texte)} des textes à cataloguer."""
    out = set(EXTRAS)
    for rel, nom, mode in CONSTANTES:
        arbre = ast.parse((R / rel).read_text(encoding="utf-8"))
        v = _valeur(arbre, nom)
        if v is None:
            raise SystemExit(f"constante introuvable : {rel}::{nom}")
        for s in _elements(v, mode):
            out.add((rel, s))
    return out


# ── 2. Sites d'affichage : (fichier, avant, après, nombre attendu) ───────────────────────────────────────────────────
def _loop(rel, ligne, apres):
    """Insère `apres` (une ou plusieurs lignes) juste sous `ligne` (un `for …:` ou une affectation d'une ligne)."""
    return (rel, ligne, "@AFTER@" + apres, 1)


EDITS = []


def E(rel, avant, apres, n=1):
    EDITS.append((rel, avant, apres, n))


sv = "app/servers.py"
E(sv, "self._show_toast(self._PLUGIN_API_MODE_TOAST.get(mode, mode))",
  f"self._show_toast(t_const(self._PLUGIN_API_MODE_TOAST.get(mode, mode), {S(sv)}))")
E(sv, "self._show_toast(self._PROJECT_UPDATE_MODE_TOAST.get(mode, mode))",
  f"self._show_toast(t_const(self._PROJECT_UPDATE_MODE_TOAST.get(mode, mode), {S(sv)}))")
E(sv, "icon, label, desc = self._PLUGIN_API_MODE_LABELS[mode]",
  f"@AFTER@label = t_const(label, {S(sv)})\n@AFTER@desc = t_const(desc, {S(sv)})", 2)

h = "widgets/html_content_editor_widget.py"
E(h, 'set_icon_label(add_btn, "＋", _BRANCH_ADD_LABEL.get(allowed, allowed))',
  f'set_icon_label(add_btn, "＋", t_const(_BRANCH_ADD_LABEL.get(allowed, allowed), {S(h)}))')
E(h, "for kind, text in _INSERTABLE:", f"@AFTER@text = t_const(text, {S(h)})")

for rel in ("widgets/native_editor_widget.py", "widgets/logic_editor_widget.py", "widgets/js_editor_widget.py"):
    E(rel, "for kind, text in _INSERTABLE:", f"@AFTER@text = t_const(text, {S(rel)})")
for rel in ("widgets/py_class_widget.py", "widgets/js_class_widget.py", "widgets/native_struct_class_widget.py"):
    E(rel, "for kind, text in _INSERTABLE_MEMBERS:", f"@AFTER@text = t_const(text, {S(rel)})")

lg = "widgets/logic_editor_widget.py"
E(lg, "header.append(Gtk.Label(label=_LEAF_LABELS[kind]))",
  f"header.append(Gtk.Label(label=t_const(_LEAF_LABELS[kind], {S(lg)})))")

eb = "widgets/expression_builder.py"
E(eb, "_MultilineLiteral(language, _LITERAL_HINT[language])",
  f"_MultilineLiteral(language, t_const(_LITERAL_HINT[language], {S(eb)}))")
E(eb, "return [_NO_OP] + _COMPARISON_OPS", f"return [t_const(_NO_OP, {S(eb)})] + _COMPARISON_OPS")
E(eb, 'chips.append((_OP_WORDS.get(op, op), "operator"))',
  f'chips.append((t_const(_OP_WORDS.get(op, op), {S(eb)}), "operator"))')

pd = "widgets/project_dashboard.py"
E(pd, "for _tab_icon, tab_label in _DASHBOARD_TABS:", f"@AFTER@tab_label = t_const(tab_label, {S(pd)})")
E(pd, "label=f\"{style['label']} ({len(nodelist)})\"",
  f"label=f\"{{t_const(style['label'], {Sq(pd)})}} ({{len(nodelist)}})\"")
E(pd, "{style.get('label', ntype)}", f"{{t_const(style.get('label', ntype), {Sq(pd)})}}", 2)

E("widgets/django_forms_dialog.py", 'src_lbl.set_tooltip_text(SOURCE_LABEL.get(ff.source, ""))',
  f'src_lbl.set_tooltip_text(t_const(SOURCE_LABEL.get(ff.source, ""), {S("widgets/django_forms_dialog.py")}))')
ab = "widgets/activity_bar.py"
E(ab, "mode_label = self._API_MODE_LABEL.get(mode, mode)",
  f"mode_label = t_const(self._API_MODE_LABEL.get(mode, mode), {S(ab)})", 2)
se = "widgets/system_explorer_dialog.py"
E(se, "Gtk.DropDown.new_from_strings(list(BASES))", f"Gtk.DropDown.new_from_strings([t_const(k, {S(se)}) for k in BASES])")

mg = "widgets/django_migrations_dialog.py"
E(mg, "tmpl = _OP_LABELS_FR.get(op.op_type)", f'tmpl = t_const(_OP_LABELS_FR.get(op.op_type) or "", {S(mg)}) or None')
E(mg, 'return f"Opération personnalisée : {op.op_type}"', f'return t_const("Opération personnalisée : {{0}}", {S(mg)}).format(op.op_type)')
E(mg, "self._detail_row(f\"Statut : {_STATUS_ICON.get(status,'')} {_STATUS_LABEL_FR.get(status, status)}\")",
  f"self._detail_row(t_const(\"Statut : {{0}} {{1}}\", {S(mg)}).format(_STATUS_ICON.get(status, ''), "
  f"t_const(_STATUS_LABEL_FR.get(status, status), {S(mg)})))")

ur = "widgets/django_urls_dialog.py"
E(ur, "dd = Gtk.DropDown.new_from_strings(options)", f"dd = Gtk.DropDown.new_from_strings(options[:-1] + [t_const(_CUSTOM, {S(ur)})])")
dl = "widgets/decorator_list_widget.py"
E(dl, "dropdown = Gtk.DropDown.new_from_strings(_CATALOG)",
  f'dropdown = Gtk.DropDown.new_from_strings([t_const(c, {S(dl)}) if c == "Personnalisé…" else c for c in _CATALOG])')

ub = "widgets/universal_builder_dialog.py"
E(ub, "                          if sources is not None else _SOURCES)",
  f"                          if sources is not None else _SOURCES)\n        self._sources = [(t_const(_l, {S(ub)}), _k) for _l, _k in self._sources]")
E(ub, "for _sg_icon, tab_label, group_keys in _SOURCE_GROUPS:", f"@AFTER@tab_label = t_const(tab_label, {S(ub)})")

il = "widgets/import_list_widget.py"
E(il, "Gtk.Label(label=_LANG_LABEL.get(node.lang, node.lang), xalign=0)",
  f"Gtk.Label(label=t_const(_LANG_LABEL.get(node.lang, node.lang), {S(il)}), xalign=0)")
lf = "widgets/nocode/leaf_form.py"
E(lf, "Gtk.Label(label=_LABEL[txt[:-1]])", f"Gtk.Label(label=t_const(_LABEL[txt[:-1]], {S(lf)}))")
E(lf, "Gtk.Label(label=_LABEL[kind])", f"Gtk.Label(label=t_const(_LABEL[kind], {S(lf)}))")

cd = "widgets/c_danger_scanner.py"
E(cd, "category=rule.category,", f"category=t_const(rule.category, {S(cd)}),")
E(cd, "pattern_name=rule.name,", f"pattern_name=t_const(rule.name, {S(cd)}),")
E(cd, "explanation=rule.explanation,", f"explanation=t_const(rule.explanation, {S(cd)}),")

be = "widgets/block_editor_view.py"
E(be, "type_combo.append_text(label)", f"type_combo.append_text(t_const(label, {S(be)}))")
E(be, "name_entry.set_placeholder_text(specs[0][2] or t(", f"name_entry.set_placeholder_text(t_const(specs[0][2], {S(be)}) or t(")
E(be, "name_entry.set_placeholder_text(specs[idx][2] or t(", f"name_entry.set_placeholder_text(t_const(specs[idx][2], {S(be)}) or t(")

ui = "ui_icons.py"
E(ui, 'return icon, (t(tip) if tip.startswith("ui_icons.py:") else tip)',
  f'return icon, (t(tip) if tip.startswith("ui_icons.py:") else t_const(tip, {S(ui)}))')

E("widgets/token_counter.py", "self.combo_period.append(key, TOKEN_RESET_PERIOD_LABELS[key])",
  f"self.combo_period.append(key, t_const(TOKEN_RESET_PERIOD_LABELS[key], {S('database.py')}))")
E("widgets/cache_manager_dialog.py", "CacheTableSection(table, meta, on_cleared",
  f"CacheTableSection(table, dict(meta, label=t_const(meta['label'], {Sq('database.py')})), on_cleared")


# ── 3. Application ───────────────────────────────────────────────────────────────────────────────────────────────────
IMPORT = re.compile(r"^(?P<ind>[ \t]*)from (?P<pt>\.+)i18n import (?P<noms>[^\n#]+?)[ \t]*$", re.M)


def ajouter_import(src, rel):
    if re.search(r"^[ \t]*from \.+i18n import[^\n]*\bt_const\b", src, re.M):
        return src
    m = IMPORT.search(src)
    if m:
        return src[:m.end()] + ", t_const" + src[m.end():]
    prof = rel.count("/")
    ligne = f"from {'.' * (prof + 1)}i18n import t_const\n"
    # après le dernier import de tête de fichier (avant le premier def/class/assignation de niveau module)
    arbre = ast.parse(src)
    dernier = 0
    for n in arbre.body:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            dernier = n.end_lineno
        elif not (isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant)):
            break
    lignes = src.splitlines(keepends=True)
    lignes.insert(dernier, ligne)
    return "".join(lignes)


def appliquer(src, rel, edits):
    for avant, apres, n in edits:
        if "@AFTER@" in apres:
            reste = apres.split("@AFTER@")
            corps = [x.rstrip("\n") for x in reste[1:]]
            pat = re.compile(r"^([ \t]*)" + re.escape(avant) + r"[ \t]*\n", re.M)
            ms = list(pat.finditer(src))
            deja = all(c in src for c in corps)
            if deja and not ms:
                continue
            if len(ms) != n:
                raise SystemExit(f"{rel}: « {avant[:60]} » trouvé {len(ms)}× au lieu de {n}")
            # la ligne suivante est-elle déjà le correctif ? (idempotence)
            nouveau, dec = src, 0
            for m in ms:
                ind = m.group(1) + ("    " if avant.rstrip().endswith(":") else "")
                if avant.rstrip().endswith(")") or not avant.rstrip().endswith(":"):
                    # affectation d'une ligne : même indentation que la ligne
                    ind = m.group(1)
                bloc = "".join(f"{ind}{c}\n" for c in corps)
                pos = m.end() + dec
                if nouveau[pos:pos + len(bloc)] == bloc:
                    continue
                nouveau = nouveau[:pos] + bloc + nouveau[pos:]
                dec += len(bloc)
            src = nouveau
            continue
        if src.count(apres) >= n:  # déjà appliqué (apres peut contenir avant : tester en premier)
            continue
        c = src.count(avant)
        if c != n:
            raise SystemExit(f"{rel}: « {avant[:70]} » trouvé {c}× au lieu de {n}")
        src = src.replace(avant, apres)
    return src


def main():
    # i18n.py : t_const
    i18n = R / "i18n.py"
    s = i18n.read_text(encoding="utf-8")
    if "def t_const(" not in s:
        ajout = '''

def t_const(texte: str, portee: str) -> str:
    """Texte d'une TABLE CONSTANTE (liste/dict/tuple de niveau module ou classe, évaluée avant le choix de la langue — donc
    sans t() possible). Le français reste dans la table ; le SITE D'AFFICHAGE appelle t_const(texte, "fichier.py").
    Clé du catalogue : « fichier.py:const:<texte français> ». Clé absente (texte dynamique, nom de variable…) -> `texte`
    inchangé, jamais de repère « ⚠ » : c'est une donnée, pas un libellé manquant."""
    if not texte:
        return texte
    return t_ou(f"{portee}:const:{texte}", texte)
'''
        marker = "\n\ndef _fallback_label("
        assert marker in s
        s = s.replace(marker, ajout + marker, 1)
        if not SIMULER:
            i18n.write_text(s, encoding="utf-8")
        print("i18n.py : t_const ajouté")

    # catalogues
    textes = collecter()
    fr = json.loads((CAT / "fr.json").read_text(encoding="utf-8"))
    en = json.loads((CAT / "en.json").read_text(encoding="utf-8"))
    nouv = 0
    for rel, txt in sorted(textes):
        k = f"{rel}:const:{txt}"
        if k not in fr:
            fr[k] = txt
            nouv += 1
        if not en.get(k):
            en[k] = txt
    print(f"catalogues : {len(textes)} textes de tables, {nouv} clés nouvelles")

    # fichiers
    par_fichier = {}
    for rel, avant, apres, n in EDITS:
        par_fichier.setdefault(rel, []).append((avant, apres, n))
    ecrits = {}
    for rel, edits in par_fichier.items():
        p = R / rel
        src = p.read_text(encoding="utf-8")
        nouveau = ajouter_import(appliquer(src, rel, edits), rel)
        compile(nouveau, rel, "exec")  # SyntaxError -> arrêt avant toute écriture
        if nouveau != src:
            ecrits[rel] = nouveau
    if SIMULER:
        print(f"[simulation] {len(ecrits)} fichier(s) modifiés, rien d'écrit")
        return
    for rel, txt in ecrits.items():
        (R / rel).write_text(txt, encoding="utf-8")
    dump = lambda d: json.dumps(d, ensure_ascii=False, indent=2)
    (CAT / "fr.json").write_text(dump(fr), encoding="utf-8")
    (CAT / "en.json").write_text(dump(en), encoding="utf-8")
    print(f"{len(ecrits)} fichier(s) modifiés : " + ", ".join(sorted(ecrits)))


if __name__ == "__main__":
    main()
