#!/usr/bin/env python3
"""i18n_catalogues_brancher.py — branche l'affichage traduit (t) dans widgets/css_catalog.py, js_catalog.py,
html_catalog.py, django_tag_catalog.py et leurs points d'affichage, après patchs/i18n_catalogues_gtk.py (qui a sorti les textes).

Principe : les données des catalogues restent en français (CATEGORIES = clé interne de regroupement, `explain`,
`usage_hint` = texte source) ; on ajoute seulement des accesseurs d'AFFICHAGE qui lisent le catalogue de langue :
  - i18n.t_ou(clé, défaut)           : t(clé) si la clé existe, sinon le texte source (jamais de « ⚠ » ni de plantage)
  - <catalogue>.categories_affichees(): noms de catégories traduits (même ordre que CATEGORIES) pour les listes déroulantes
  - HtmlTagDef/CssPropertyDef/JsApiDef.explain_t, JsApiDef.usage_hint_t : textes traduits à la lecture (donc après
    le choix de la langue, pas à l'import)
Les sélections (index, by_cat.get(cat), CATEGORIES.index) continuent d'utiliser CATEGORIES : rien d'interne ne change.
Correctif voisin : les 5 libellés « (aucune … dans cette catégorie) » en dur passent en catalogue (3 clés).

Idempotent. Usage (racine du projet) :  python3 patchs/i18n_catalogues_brancher.py [racine]
"""
import json
import sys
from pathlib import Path

R = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
W = R / "widgets"
IMP = "from dataclasses import dataclass, field\n"
SL = "Gtk.StringList.new("


def prop(nom, champ, cle, src):
    return (f"\n\n    @property\n    def {nom}(self) -> str:\n"
            f"        return t_ou(\"widgets/{champ}:{cle}:\" + self.{src[0]}, self.{src[1]})")


def fin(cat):
    return (f"\n\n\ndef categories_affichees() -> list:\n"
            f"    \"\"\"Noms de catégories traduits pour l'affichage (CATEGORIES reste la clé interne de regroupement).\"\"\"\n"
            f"    return [t_ou(\"widgets/{cat}:categorie:\" + c, c) for c in CATEGORIES]")


def ph(mot):
    return f'[t("widgets/catalogues:aucune:{mot}")]'


EDITS = {
    R / "i18n.py": [(
        "def _fallback_label(key: str) -> str:",
        'def t_ou(key: str, defaut: str) -> str:\n'
        '    """t(key) si la clé existe dans un catalogue, sinon `defaut` (texte source) : pour les textes de données\n'
        '    (catalogues no-code) dont le français reste dans le code — jamais de repère « ⚠ »."""\n'
        '    if _show_keys:\n        return key\n'
        '    if not _catalog and not _default_catalog:\n        load_language(AUTO_LANGUAGE)\n'
        '    return t(key) if (_catalog.get(key) or key in _default_catalog) else defaut\n\n\n'
        "def _fallback_label(key: str) -> str:")],
    W / "css_catalog.py": [
        (IMP, IMP + "from ..i18n import t_ou\n"),
        ("self.doc_url = MDN_BASE + self.prop",
         "self.doc_url = MDN_BASE + self.prop" + prop("explain_t", "css_catalog.py", "explain", ("prop", "explain"))),
        ("def get_property(prop: str):\n    return CATALOG.get(prop)",
         "def get_property(prop: str):\n    return CATALOG.get(prop)" + fin("css_catalog.py"))],
    W / "html_catalog.py": [
        (IMP, IMP + "from ..i18n import t_ou\n"),
        ("self.void = self.tag in VOID_TAGS",
         "self.void = self.tag in VOID_TAGS" + prop("explain_t", "html_catalog.py", "explain", ("tag", "explain"))),
        ("def get_tag(tag: str):\n    return CATALOG.get(tag)",
         "def get_tag(tag: str):\n    return CATALOG.get(tag)" + fin("html_catalog.py"))],
    W / "django_tag_catalog.py": [
        (IMP, IMP + "from ..i18n import t_ou\n"),
        ('self.doc_url = DOC_BASE + "#" + self.tag',
         'self.doc_url = DOC_BASE + "#" + self.tag' + prop("explain_t", "django_tag_catalog.py", "explain", ("tag", "explain"))),
        ("def get_tag(tag: str):\n    return CATALOG.get(tag)",
         "def get_tag(tag: str):\n    return CATALOG.get(tag)" + fin("django_tag_catalog.py"))],
    W / "html_content_editor_widget.py": [
        ("explain_lbl.set_label(cat_entry.explain if cat_entry else", "explain_lbl.set_label(cat_entry.explain_t if cat_entry else")],
    W / "js_catalog.py": [
        (IMP, IMP + "from ..i18n import t_ou\n"),
        ('    usage_hint: str = ""\n',
         '    usage_hint: str = ""'
         + prop("explain_t", "js_catalog.py", "explain", ("name", "explain"))
         + '\n\n    @property\n    def usage_hint_t(self) -> str:\n'
           '        return (t_ou("widgets/js_catalog.py:hint:" + self.name, self.usage_hint)\n'
           '                if self.usage_hint else "")\n'),
        ("def get_entry(name: str):\n    return CATALOG.get(name)",
         "def get_entry(name: str):\n    return CATALOG.get(name)" + fin("js_catalog.py"))],
    W / "html_editor_widget.py": [
        (SL + "html_catalog.CATEGORIES)", SL + "html_catalog.categories_affichees())"),
        ("explain_lbl.set_label(entry.explain)", "explain_lbl.set_label(entry.explain_t)"),
        ('[e.tag for e in tags] or ["(aucune balise dans cette catégorie)"]',
         "[e.tag for e in tags] or " + ph("balise"))],
    W / "css_editor_widget.py": [
        (SL + "css_catalog.CATEGORIES)", SL + "css_catalog.categories_affichees())"),
        ('[p.prop for p in props] or ["(aucune propriété dans cette catégorie)"]',
         "[p.prop for p in props] or " + ph("propriete"))],
    W / "js_editor_widget.py": [
        (SL + "js_catalog.CATEGORIES)", SL + "js_catalog.categories_affichees())"),
        ("hint_lbl.set_label(entry_def.usage_hint)", "hint_lbl.set_label(entry_def.usage_hint_t)"),
        ('[m.name for m in methods] or ["(aucune méthode dans cette catégorie)"]',
         "[m.name for m in methods] or " + ph("methode"))],
    W / "django_templates_dialog.py": [
        (SL + "html_catalog.CATEGORIES)", SL + "html_catalog.categories_affichees())"),
        (SL + "css_catalog.CATEGORIES)", SL + "css_catalog.categories_affichees())"),
        (SL + "django_tag_catalog.CATEGORIES)", SL + "django_tag_catalog.categories_affichees())"),
        ('[t.tag for t in tags] or ["(aucune balise dans cette catégorie)"]',
         "[t.tag for t in tags] or " + ph("balise")),
        ('[p.prop for p in props] or ["(aucune propriété dans cette catégorie)"]',
         "[p.prop for p in props] or " + ph("propriete"))],
}
CLES = {"propriete": ("(aucune propriété dans cette catégorie)", "(no property in this category)"),
        "balise": ("(aucune balise dans cette catégorie)", "(no tag in this category)"),
        "methode": ("(aucune méthode dans cette catégorie)", "(no method in this category)")}

n = 0
for fichier, liste in EDITS.items():
    txt = fichier.read_text(encoding="utf-8")
    for ancien, nouveau in liste:
        if nouveau in txt and ancien != nouveau and txt.count(nouveau) >= 1 and ancien not in txt.replace(nouveau, ""):
            continue  # déjà appliqué
        if txt.count(ancien) != 1:
            sys.exit(f"{fichier.name}: motif trouvé {txt.count(ancien)} fois (attendu 1) : {ancien[:60]!r}")
        txt = txt.replace(ancien, nouveau)
        n += 1
    fichier.write_text(txt, encoding="utf-8")
for code, idx in (("fr", 0), ("en", 1)):
    p = R / "i18n_defaults" / f"{code}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for mot, vals in CLES.items():
        d.setdefault(f"widgets/catalogues:aucune:{mot}", vals[idx])
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{n} modification(s) appliquée(s) ; 3 clés « aucune » présentes en fr et en")
