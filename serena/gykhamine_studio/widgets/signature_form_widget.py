"""Formulaire structuré d'une signature de méthode/fonction — Serena
=================================================================
§correctif « signatures en texte brut » : remplace la ligne unique où
l'utilisateur tapait `def methode(self, x):` ou `void foo(int x) const`
par des champs séparés — nom, liste de paramètres (via
param_list_widget.ParamListEditor), type de retour, qualificatifs — plus
jamais les mots-clés `def`/les parenthèses/le `:` final tapés à la main.

`lang="python"` : [async ⇄] def [nom] ( paramètres ) [-> type retour] :
`lang="c"`       : [type retour] [nom] ( paramètres ) [qualificatifs]
"""
from __future__ import annotations
from ..i18n import t
import re

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .param_list_widget import ParamListEditor
from .nocode.syntax_palette import colorier_element

_PY_SIG_RE = re.compile(
    r"^\s*(?P<async>async\s+)?def\s+(?P<name>\w+)\s*\((?P<params>.*)\)\s*"
    r"(->\s*(?P<ret>[^:]+))?\s*:\s*$", re.DOTALL)

_C_SIG_RE = re.compile(
    r"^\s*(?P<ret>.*?)\b(?P<name>\w+)\s*\((?P<params>.*)\)\s*(?P<qual>[\w\s]*)$",
    re.DOTALL)

_JS_SIG_RE = re.compile(
    r"^\s*(?P<static>static\s+)?(?P<async>async\s+)?"
    r"(?P<accessor>get\s+|set\s+)?(?P<name>[#\w]+)\s*\((?P<params>.*)\)\s*$",
    re.DOTALL)


_DECL_NAME_PREFIX = {"py": r"\bdef\s+", "js": r"(?:\bfunction\s*\*?\s*|\b(?:const|let|var)\s+)",
                     "c": r"(?<![\w$])", "sh": r"(?:\bfunction\s+|(?<![\w.:-]))"}


def split_declaration(header: str, name: str, family: str):
    """(avant_nom, entre_nom_et_params, params_bruts, après_params) de l'en-tête
    RÉEL d'une fonction (py/js/c) — None si nom ou parenthèses introuvables.
    Sert à éditer le nom/les paramètres sans jamais réécrire le reste."""
    m = re.search(_DECL_NAME_PREFIX[family] + rf"({re.escape(name)})(?![\w$])(?=\s*[(=])", header) if name else None
    if not m:
        return None
    start, p, depth = m.start(1), header.find("(", m.end(1)), 0
    if p == -1:
        return None
    for q in range(p, len(header)):
        depth += (header[q] == "(") - (header[q] == ")")
        if depth == 0:
            return header[:start], header[m.end(1):p + 1], header[p + 1:q], header[q:]
    return None


def parse_js_signature(sig: str) -> dict:
    m = _JS_SIG_RE.match(sig or "")
    if not m:
        return {"static": False, "async": False, "accessor": "", "name": "", "params": ""}
    return {"static": bool(m.group("static")), "async": bool(m.group("async")),
            "accessor": (m.group("accessor") or "").strip(), "name": m.group("name"),
            "params": m.group("params").strip()}


def render_js_signature(name: str, params_raw: str, is_static: bool, is_async: bool,
                         accessor: str) -> str:
    prefix = ("static " if is_static else "") + ("async " if is_async else "") \
        + (f"{accessor} " if accessor else "")
    return f"{prefix}{name.strip() or 'methode'}({params_raw})"


def parse_python_signature(sig: str) -> dict:
    m = _PY_SIG_RE.match(sig or "")
    if not m:
        return {"async": False, "name": "", "params": "", "ret": ""}
    return {"async": bool(m.group("async")), "name": m.group("name"),
            "params": m.group("params").strip(), "ret": (m.group("ret") or "").strip()}


def render_python_signature(name: str, params_raw: str, ret: str, is_async: bool) -> str:
    prefix = "async def" if is_async else "def"
    out = f"{prefix} {name.strip() or 'methode'}({params_raw}):"
    if ret.strip():
        out = f"{prefix} {name.strip() or 'methode'}({params_raw}) -> {ret.strip()}:"
    return out


def parse_c_signature(sig: str) -> dict:
    m = _C_SIG_RE.match(sig or "")
    if not m:
        return {"ret": "", "name": "", "params": "", "qual": ""}
    return {"ret": m.group("ret").strip(), "name": m.group("name"),
            "params": m.group("params").strip(), "qual": m.group("qual").strip()}


def render_c_signature(ret: str, name: str, params_raw: str, qual: str) -> str:
    out = f"{(ret.strip() + ' ') if ret.strip() else ''}{name.strip() or 'methode'}({params_raw})"
    if qual.strip():
        out += f" {qual.strip()}"
    return out


class SignatureFormWidget(Gtk.Box):
    """Formulaire complet : nom + liste de paramètres structurée + type de
    retour/qualificatifs. `on_change(raw_signature)` rappelé à chaque
    modification avec la signature texte reconstruite."""

    def __init__(self, signature: str, lang: str, on_change=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.lang = lang
        self.on_change = on_change or (lambda raw: None)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        if lang == "python":
            parsed = parse_python_signature(signature)
            self.async_btn = Gtk.ToggleButton(label="async", active=parsed["async"])
            self.async_btn.connect("toggled", self._on_edit)
            top.append(self.async_btn)
            top.append(colorier_element(Gtk.Label(label="def"), "keyword"))
            self.name_e = Gtk.Entry(text=parsed["name"], placeholder_text=t("widgets/signature_form_widget.py:g:122:74"), width_chars=24)
            colorier_element(self.name_e, "function")
            self.name_e.connect("changed", self._on_edit)
            top.append(self.name_e)
            self._ret_placeholder = "type de retour — optionnel, ex. int"
            self.ret_e = Gtk.Entry(text=parsed["ret"], placeholder_text=self._ret_placeholder,
                                    width_chars=12)
            colorier_element(self.ret_e, "type")
            self.ret_e.connect("changed", self._on_edit)
            self._params_raw = parsed["params"]
        elif lang == "js":
            parsed = parse_js_signature(signature)
            self.static_btn = Gtk.ToggleButton(label="static", active=parsed["static"])
            self.static_btn.connect("toggled", self._on_edit)
            top.append(self.static_btn)
            self.async_btn = Gtk.ToggleButton(label="async", active=parsed["async"])
            self.async_btn.connect("toggled", self._on_edit)
            top.append(self.async_btn)
            self.accessor_dd = Gtk.DropDown.new_from_strings(["", "get", "set"])
            self.accessor_dd.set_selected(["", "get", "set"].index(parsed["accessor"])
                                           if parsed["accessor"] in ("", "get", "set") else 0)
            self.accessor_dd.connect("notify::selected", self._on_edit)
            top.append(self.accessor_dd)
            self.name_e = Gtk.Entry(text=parsed["name"], placeholder_text=t("widgets/signature_form_widget.py:142:75"),
                                     width_chars=24)
            colorier_element(self.name_e, "function")
            self.name_e.connect("changed", self._on_edit)
            top.append(self.name_e)
            self._params_raw = parsed["params"]
        else:
            parsed = parse_c_signature(signature)
            self.ret_e = Gtk.Entry(text=parsed["ret"], placeholder_text=t("widgets/signature_form_widget.py:149:73"),
                                    width_chars=10)
            colorier_element(self.ret_e, "type")
            self.ret_e.connect("changed", self._on_edit)
            top.append(self.ret_e)
            self.name_e = Gtk.Entry(text=parsed["name"], placeholder_text=t("widgets/signature_form_widget.py:g:154:74"), width_chars=24)
            colorier_element(self.name_e, "function")
            self.name_e.connect("changed", self._on_edit)
            top.append(self.name_e)
            self._params_raw = parsed["params"]
            self.qual_e = Gtk.Entry(text=parsed.get("qual", ""),
                                     placeholder_text=t("widgets/signature_form_widget.py:158:55"),
                                     width_chars=10)
            colorier_element(self.qual_e, "keyword")

        self.append(top)

        params_label = Gtk.Label(label=t("widgets/signature_form_widget.py:163:40"), xalign=0)
        params_label.set_margin_start(12)
        self.append(params_label)
        self.param_editor = ParamListEditor(self._params_raw, lang, self._on_edit)
        self.param_editor.set_margin_start(12)
        self.append(self.param_editor)

        if lang == "python":
            ret_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            ret_row.set_margin_start(12)
            ret_row.append(Gtk.Label(label=t("widgets/signature_form_widget.py:173:44")))
            ret_row.append(self.ret_e)
            self.append(ret_row)
        elif lang == "js":
            pass
        else:
            qual_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            qual_row.set_margin_start(12)
            qual_row.append(Gtk.Label(label=t("widgets/signature_form_widget.py:181:45")))
            self.qual_e.connect("changed", self._on_edit)
            qual_row.append(self.qual_e)
            self.append(qual_row)

    def _on_edit(self, *_a):
        params_raw = self.param_editor.get_raw()
        if self.lang == "python":
            raw = render_python_signature(self.name_e.get_text(), params_raw,
                                           self.ret_e.get_text(), self.async_btn.get_active())
        elif self.lang == "js":
            accessor = ["", "get", "set"][self.accessor_dd.get_selected()]
            raw = render_js_signature(self.name_e.get_text(), params_raw,
                                       self.static_btn.get_active(), self.async_btn.get_active(),
                                       accessor)
        else:
            raw = render_c_signature(self.ret_e.get_text(), self.name_e.get_text(),
                                      params_raw, self.qual_e.get_text())
        self.on_change(raw)
