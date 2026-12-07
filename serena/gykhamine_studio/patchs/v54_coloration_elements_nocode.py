"""Coloration des éléments (module, point, méthode, variable, donnée...) dans les éditeurs de code ET no-code.

Branche widgets/nocode/syntax_palette.py (source unique des couleurs) dans les éditeurs existants, sans rien réécrire :
  1. colorier_tampon(buf, lang)  : une ligne après la création de chaque tampon GtkSource des éditeurs de code ;
  2. colorier_element(champ, genre) : une ligne après chaque champ no-code qui représente un élément précis
     (nom de fonction, variable, module, type...) + les étiquettes de mots-clés littéraux (def, class, function...).
Idempotent (relançable sans effet) et bruyant en cas de décalage : toute ligne qui ne correspond plus au champ attendu
fait échouer le script au lieu de colorier le mauvais champ. Usage : python3 patchs/v54_coloration_elements_nocode.py
"""
import ast
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
W = RACINE / "widgets"

# (fichier, ligne de l'affectation, cible, genre)
CHAMPS = [
    ("logic_editor_widget.py", 257, "target_e", "variable"), ("logic_editor_widget.py", 280, "name_e", "function"),
    ("logic_editor_widget.py", 295, "name_e", "type"), ("logic_editor_widget.py", 311, "var_e", "variable"),
    ("logic_editor_widget.py", 451, "name_e", "variable"), ("logic_editor_widget.py", 707, "name_e", "decorator"),
    ("logic_editor_widget.py", 750, "kname_e", "variable"), ("logic_editor_widget.py", 868, "name_e", "variable"),
    ("js_editor_widget.py", 374, "var_e", "variable"), ("js_editor_widget.py", 394, "name_e", "function"),
    ("js_editor_widget.py", 410, "err_e", "variable"), ("js_editor_widget.py", 418, "name_e", "type"),
    ("js_editor_widget.py", 423, "bases_e", "type"),
    ("native_editor_widget.py", 242, "err_e", "variable"), ("native_editor_widget.py", 252, "name_e", "type"),
    ("py_class_widget.py", 113, "name_e", "type"), ("py_class_widget.py", 284, "name_entry", "type"),
    ("js_class_widget.py", 208, "name_entry", "type"), ("js_class_widget.py", 216, "bases_entry", "type"),
    ("native_struct_class_widget.py", 210, "name_entry", "type"),
    ("native_struct_class_widget.py", 218, "tpl_entry", "type"),
    ("import_list_widget.py", 101, "mod_e", "module"), ("import_list_widget.py", 104, "alias_e", "variable"),
    ("import_list_widget.py", 115, "mod_e", "module"), ("import_list_widget.py", 137, "ns_e", "module"),
    ("import_list_widget.py", 141, "name_e", "variable"), ("import_list_widget.py", 145, "default_e", "variable"),
    ("import_list_widget.py", 155, "mod_e", "module"), ("import_list_widget.py", 167, "header_e", "module"),
    ("import_list_widget.py", 192, "name_e", "attribute"), ("import_list_widget.py", 193, "alias_e", "variable"),
    ("param_list_widget.py", 148, "ty", "type"), ("param_list_widget.py", 159, "name", "variable"),
    ("param_list_widget.py", 165, "ty", "type"), ("param_list_widget.py", 171, "default", "constant"),
    ("decorator_list_widget.py", 134, "custom_entry", "decorator"),
    ("var_panel.py", 171, "name_e", "variable"),
    ("signature_form_widget.py", 122, "self.name_e", "function"), ("signature_form_widget.py", 126, "self.ret_e", "type"),
    ("signature_form_widget.py", 143, "self.name_e", "function"), ("signature_form_widget.py", 150, "self.ret_e", "type"),
    ("signature_form_widget.py", 154, "self.name_e", "function"), ("signature_form_widget.py", 158, "self.qual_e", "keyword"),
]
# Étiquettes littérales de mots-clés : Gtk.Label(label="def") -> colorier_element(Gtk.Label(label="def"), genre)
MOTS = {"def": "keyword", "class": "keyword", "function": "keyword", "extends": "keyword", "as": "keyword",
        "async": "keyword", "@": "decorator"}
FICHIERS_MOTS = ["logic_editor_widget.py", "js_editor_widget.py", "native_editor_widget.py", "py_class_widget.py",
                 "js_class_widget.py", "native_struct_class_widget.py", "signature_form_widget.py",
                 "import_list_widget.py"]
# (fichier, ancre, ajout, nom importé) : colorier_tampon juste après la création/réaffectation du tampon
TAMPONS = [
    ("block_card.py", "            buffer.set_language(language)\n        # Sinon",
     "            buffer.set_language(language)\n        colorier_tampon(buffer, lang_id)   # éléments : module, point, méthode, variable...\n        # Sinon"),
    ("block_editor_view.py", "            self._mono_buf.set_style_scheme(scheme)\n            self._mono_buf.set_highlight_syntax(True)\n",
     "            self._mono_buf.set_style_scheme(scheme)\n            self._mono_buf.set_highlight_syntax(True)\n"
     "            colorier_tampon(self._mono_buf, get_gtksource_lang_id(self.file_ext))\n"),
    ("block_editor_view.py", "            self._mono_buf.set_language(lang)\n        self._mono_buf.set_highlight_syntax(True)\n",
     "            self._mono_buf.set_language(lang)\n        self._mono_buf.set_highlight_syntax(True)\n"
     "        colorier_tampon(self._mono_buf, get_gtksource_lang_id(self.file_ext))\n"),
    ("block_editor_view.py", "                    self._mono_buf.set_language(lang)\n                self._mono_buf.set_text(content)\n",
     "                    self._mono_buf.set_language(lang)\n"
     "                colorier_tampon(self._mono_buf, get_gtksource_lang_id(self.file_ext))\n"
     "                self._mono_buf.set_text(content)\n"),
    ("block_list_shell.py", "        apply_dark_source_scheme(buf)\n        buf.set_text(self.block.get(\"code\", \"\"))\n",
     "        apply_dark_source_scheme(buf)\n        colorier_tampon(buf, self.code_lang)\n        buf.set_text(self.block.get(\"code\", \"\"))\n"),
    ("expression_builder.py", "            buf.set_style_scheme(scheme)\n        self._view.set_buffer(buf)\n",
     "            buf.set_style_scheme(scheme)\n        colorier_tampon(buf, lang)\n        self._view.set_buffer(buf)\n"),
    ("extra_stmts_editor.py", "    apply_dark_source_scheme(buf)\n    buf.set_text(src)\n",
     "    apply_dark_source_scheme(buf)\n    colorier_tampon(buf, language)\n    buf.set_text(src)\n"),
    ("c_compiler_dialog.py", "        apply_dark_source_scheme(self.buf_c)\n",
     "        apply_dark_source_scheme(self.buf_c)\n        colorier_tampon(self.buf_c, \"c\")\n"),
]
# Aperçu « valeur » d'une expression trop complexe pour le constructeur : même coloration d'éléments que le code
CHIP = ("            self._preview_slot.append(_chip(self._text, \"value\"))\n",
        "            pastille = _chip(self._text, \"value\")\n"
        "            balisage = markup(vers_affichage(self._text, self._language), self._language)\n"
        "            if balisage is not None:\n                pastille.set_markup(balisage)\n"
        "            self._preview_slot.append(pastille)\n")


def _ajouter_import(src: str, nom: str) -> str:
    ligne = f"from .nocode.syntax_palette import {nom}"
    if ligne in src:
        return src
    fin = max(n.end_lineno for n in ast.parse(src).body if isinstance(n, (ast.Import, ast.ImportFrom)))
    lignes = src.split("\n")
    lignes.insert(fin, ligne)
    return "\n".join(lignes)


def _champs(src: str, fichier: str) -> str:
    if "syntax_palette import colorier_element" in src:   # déjà patché : les numéros de ligne ne sont plus ceux d'origine
        return src
    lignes, arbre, ajouts = src.split("\n"), ast.parse(src), []
    for f, no, cible, genre in (c for c in CHAMPS if c[0] == fichier):
        n = next((x for x in ast.walk(arbre) if isinstance(x, ast.Assign) and x.lineno == no), None)
        if n is None or ast.unparse(n.targets[0]) != cible or "Entry" not in ast.unparse(n.value):
            raise SystemExit(f"{fichier}:{no} ne correspond plus à {cible} = ...Entry(...) — patch à réajuster")
        appel = f"colorier_element({cible}, \"{genre}\")"
        if appel not in lignes[n.end_lineno]:
            ajouts.append((n.end_lineno, " " * n.col_offset + appel))
    for fin, texte in sorted(ajouts, reverse=True):
        lignes.insert(fin, texte)
    return "\n".join(lignes)


def _mots(src: str) -> str:
    lignes, remplacements = src.split("\n"), []
    for n in ast.walk(ast.parse(src)):
        if (isinstance(n, ast.Call) and ast.unparse(n.func) == "Gtk.Label" and n.lineno == n.end_lineno
                and len(n.keywords) == 1 and n.keywords[0].arg == "label" and not n.args
                and isinstance(n.keywords[0].value, ast.Constant) and n.keywords[0].value.value in MOTS):
            remplacements.append((n, MOTS[n.keywords[0].value.value]))
    for n, genre in sorted(remplacements, key=lambda r: (r[0].lineno, r[0].col_offset), reverse=True):
        b = lignes[n.lineno - 1].encode("utf-8")
        seg = b[n.col_offset:n.end_col_offset].decode("utf-8")
        if b[:n.col_offset].decode("utf-8").endswith("colorier_element("):
            continue
        lignes[n.lineno - 1] = (b[:n.col_offset].decode("utf-8") + f"colorier_element({seg}, \"{genre}\")"
                                + b[n.end_col_offset:].decode("utf-8"))
    return "\n".join(lignes)


def main() -> None:
    par_fichier: dict[str, str] = {}
    for f in {c[0] for c in CHAMPS}:
        src = (W / f).read_text(encoding="utf-8")
        src = _champs(src, f)
        if f in FICHIERS_MOTS:
            src = _mots(src)
        par_fichier[f] = _ajouter_import(src, "colorier_element")
    for f in FICHIERS_MOTS:
        if f not in par_fichier:
            par_fichier[f] = _ajouter_import(_mots((W / f).read_text(encoding="utf-8")), "colorier_element")
    for f, ancre, ajout in TAMPONS:
        src = par_fichier.get(f) or (W / f).read_text(encoding="utf-8")
        if "colorier_tampon(" not in ajout or ajout in src:
            par_fichier[f] = src
            continue
        if src.count(ancre) != 1:
            raise SystemExit(f"{f} : ancre introuvable ou ambiguë pour colorier_tampon — patch à réajuster")
        par_fichier[f] = _ajouter_import(src.replace(ancre, ajout), "colorier_tampon")
    src = par_fichier.get("expression_builder.py") or (W / "expression_builder.py").read_text(encoding="utf-8")
    if "balisage = markup(" not in src:
        if src.count(CHIP[0]) != 1:
            raise SystemExit("expression_builder.py : pastille « valeur » introuvable — patch à réajuster")
        src = _ajouter_import(src.replace(CHIP[0], CHIP[1]), "markup")
    par_fichier["expression_builder.py"] = src
    for f, src in par_fichier.items():
        ast.parse(src)
        (W / f).write_text(src, encoding="utf-8")
        print("patché :", f)


if __name__ == "__main__":
    main()
