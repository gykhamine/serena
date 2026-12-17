"""Formulaire d'instruction simple JS / C-C++ — miroir de logic_editor_widget._build_leaf_form
===========================================================================================
Python affiche une instruction simple (return, affectation, break...) comme un FORMULAIRE
(libellé + NoCodeExpressionField), jamais comme du code brut. Ce module donne le même rendu
à JS et C/C++ (un seul code pour les deux, §4) : reconnaissance par motif du texte de la
feuille, réécriture du texte à chaque édition. Toute feuille non reconnue (appel, etc.)
renvoie False : l'appelant garde son champ actuel.

Ce module porte aussi les autres éléments visuels communs aux éditeurs JS et C/C++ (jumeaux de
celui de Python) : libellés d'en-tête sans ponctuation de code, champ « instruction » en pastilles
(+ « ; » rétabli à l'édition) et menu unique de branches (Sinon si / Sinon, Cas / Défaut).
"""
from __future__ import annotations
from ...i18n import tf
from ...i18n import t, t_const
from ...popover_borne import borner_popover

import re

from gi.repository import Gtk, GObject

from .. import expression_builder
from .syntax_palette import colorier_element

HEADER_LABEL = {"if": "SI", "while": "TANT QUE", "dowhile": "FAIRE, TANT QUE"}

_ASSIGN = re.compile(r"^([A-Za-z_$][\w$.\[\]:\s]*?)\s*=\s*([^=].*?);$", re.S)
_RETURN = re.compile(r"^(return|throw)\b\s*(.*?);$", re.S)
_LABEL = {"return": "Retourner", "throw": "Lever", "break": "Sortir de la boucle",
          "continue": t("ui3.088"), "assign": "Affecter"}

# §correctif « pointeurs/structs C tapés en texte brut » (19/09/2026) :
# une déclaration comme `int *ptr = malloc(...);` ou `struct Point p;`
# tombait jusqu'ici tout entière dans `_ASSIGN` (qui échoue — l'astérisque
# n'est pas dans sa classe de caractères) puis dans le pastille-valeur-
# unique générique de `build_leaf_field` : toute la ligne, type/étoiles
# de pointeur/nom compris, devait être retapée en C brut. Reconnaît
# désormais TYPE (un ou plusieurs mots — couvre `unsigned long`,
# `struct Point`, `const char`...) + ÉTOILES de pointeur (0 à N) + NOM,
# avec valeur d'initialisation optionnelle — un formulaire à 3 champs
# (type, nombre d'étoiles via un spinner, nom) plutôt qu'un texte à
# retaper. Un simple identifiant seul avant `=` (réaffectation d'une
# variable déjà déclarée, sans type) continue de retomber sur `_ASSIGN`
# ci-dessus (aucun mot de type devant), donc aucune ambiguïté entre les
# deux formes. C/C++ uniquement (lang == "c") : JS n'a pas de type statique.
_C_DECLARE = re.compile(
    r"^((?:[A-Za-z_]\w*\s+)+)(\**)\s*([A-Za-z_]\w*)\s*(?:=\s*(.*?))?;$", re.S)


def build_leaf_form(node, header, lang: str, get_vars, on_change) -> bool:
    txt = node.text.strip()
    if txt in ("break;", "continue;"):
        header.append(colorier_element(Gtk.Label(label=t_const(_LABEL[txt[:-1]], "widgets/nocode/leaf_form.py")), "keyword"))
        return True

    if lang == "c":
        dm = _C_DECLARE.match(txt)
        if dm and "\n" not in dm.group(1):
            return _build_declare_form(node, header, lang, get_vars, on_change, dm)

    m = _RETURN.match(txt)
    kind = m.group(1) if m else "assign"
    m = m or _ASSIGN.match(txt)
    if not m or ";" in m.group(2) or "\n" in m.group(1):  # multi-instructions : champ brut conservé
        return False
    _lbl = Gtk.Label(label=t_const(_LABEL[kind], "widgets/nocode/leaf_form.py"))
    header.append(_lbl if kind == "assign" else colorier_element(_lbl, "keyword"))
    tgt = None
    if kind == "assign":
        tgt = Gtk.Entry(text=m.group(1).strip(), width_chars=12, placeholder_text=t("widgets/nocode/leaf_form.py:g:66:82"))
        header.append(tgt)
        header.append(Gtk.Label(label="="))
    val, await_chk = _value_field(m.group(2).strip(), lang, get_vars)
    header.append(val)
    if await_chk is not None:
        header.append(await_chk)

    def _apply(*_a):
        v = _value_with_await(val, await_chk)
        node.text = (f"{tgt.get_text().strip()} = {v};" if tgt else f"{kind} {v};" if v else f"{kind};")
        on_change()
    for w in (tgt, val, await_chk):
        if w is not None:
            w.connect("changed" if w is not await_chk else "toggled", _apply)
    return True


def _build_declare_form(node, header, lang, get_vars, on_change, dm) -> bool:
    """Formulaire structuré §pointeurs/structs C : type + étoiles + nom
    (+ valeur d'initialisation optionnelle, via NoCodeExpressionField —
    ex. `malloc(sizeof(Type))` reste une valeur, jamais une ligne de
    code à retaper)."""
    header.append(Gtk.Label(label=t("widgets/nocode/leaf_form.py:88:35")))
    type_e = Gtk.Entry(text=dm.group(1).strip(), width_chars=10,
                        placeholder_text=t("widgets/nocode/leaf_form.py:90:42"))
    header.append(type_e)

    star_lbl = Gtk.Label(label=t("widgets/nocode/leaf_form.py:93:32"))
    header.append(star_lbl)
    star_spin = Gtk.SpinButton.new_with_range(0, 4, 1)
    star_spin.set_value(len(dm.group(2) or ""))
    star_spin.set_tooltip_text(t("widgets/nocode/leaf_form.py:97:32"))
    header.append(star_spin)

    name_e = Gtk.Entry(text=dm.group(3).strip(), width_chars=10, placeholder_text=t("widgets/nocode/leaf_form.py:g:101:82"))
    header.append(name_e)

    header.append(Gtk.Label(label="="))
    val, _await_chk = _value_field((dm.group(4) or "").strip(), lang, get_vars)
    header.append(val)

    def _apply(*_a):
        stars = "*" * star_spin.get_value_as_int()
        v = val.get_text().strip()
        base = f"{type_e.get_text().strip()} {stars}{name_e.get_text().strip()}".replace("  ", " ")
        node.text = f"{base} = {v};" if v else f"{base};"
        on_change()

    type_e.connect("changed", _apply)
    star_spin.connect("value-changed", _apply)
    name_e.connect("changed", _apply)
    val.connect("changed", _apply)
    return True


def _value_field(text: str, lang: str, get_vars, placeholder_text=None):
    """Champ de valeur no-code + case ⏳ Attendre (await) pour JS — un
    appel asynchrone (`await fetch(...)`) ne doit pas obliger l'utilisateur
    à taper le mot-clé `await` : c'est une case à cocher, comme la case
    « async » déjà posée sur une déclaration de fonction JS. Le préfixe
    `await ` déjà présent dans le texte existant est retiré du champ de
    valeur et reflété par la case dès l'ouverture (round-trip transparent).
    Renvoie (widget_valeur, case_await_ou_None — None pour un langage qui
    n'a pas ce concept, ex. C)."""
    await_chk = None
    if lang == "js":
        await_chk = Gtk.CheckButton(label=t("widgets/nocode/leaf_form.py:132:43"))
        if text.startswith("await ") or text == "await":
            await_chk.set_active(True)
            text = text[len("await"):].lstrip()
    val = expression_builder.NoCodeExpressionField(
        text=text, language=lang, hexpand=True, get_declared_vars=get_vars,
        placeholder_text=placeholder_text)
    return val, await_chk


def _value_with_await(val, await_chk) -> str:
    text = val.get_text().strip()
    if await_chk is not None and await_chk.get_active() and text:
        return f"await {text}"
    return text



def build_leaf_field(node, lang: str, get_vars):
    text = node.text.strip().removesuffix(";")
    if lang != "js":
        return expression_builder.NoCodeExpressionField(
            text=text, language=lang, hexpand=True,
            placeholder_text="instruction", get_declared_vars=get_vars,
            tooltip=t("widgets/nocode/leaf_form.py:156:21"))
    return _AwaitableField(text, lang, get_vars, placeholder_text="instruction",
                            tooltip=t("widgets/nocode/leaf_form.py:158:37"))


class _AwaitableField(Gtk.Box):
    """Enrobe un champ de valeur no-code d'une case ⏳ Attendre (await) —
    même API publique que NoCodeExpressionField/Gtk.Entry (get_text/
    set_text/set_tooltip_text/signal "changed") pour rester un
    remplacement direct partout où un simple champ JS était posé."""

    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_LAST, None, ())}

    def __init__(self, text: str, lang: str, get_vars, placeholder_text=None, tooltip=None):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.set_hexpand(True)
        self._val, self._await_chk = _value_field(text, lang, get_vars, placeholder_text)
        self.append(self._val)
        if tooltip:
            self._val.set_tooltip_text(tooltip)
        self._val.connect("changed", lambda *_a: self.emit("changed"))
        if self._await_chk is not None:
            self.append(self._await_chk)
            self._await_chk.connect("toggled", lambda *_a: self.emit("changed"))

    def get_text(self) -> str:
        return _value_with_await(self._val, self._await_chk)

    def set_text(self, text: str):
        if self._await_chk is not None:
            if text.startswith("await ") or text == "await":
                self._await_chk.set_active(True)
                text = text[len("await"):].lstrip()
            else:
                self._await_chk.set_active(False)
        self._val.set_text(text)

    def set_tooltip_text(self, text):
        self._val.set_tooltip_text(text)


def with_terminator(txt: str) -> str:
    s = txt.strip()  # le constructeur produit une expression : le « ; » d'instruction est rétabli
    if s and not s.startswith(("//", "/*", "#")) and not s.endswith((";", "}", ":")):
        return s + ";"
    return txt


def build_branch_button(options: list) -> Gtk.MenuButton:
    """Menu unique « ＋ Ajouter une branche » — options = [(libellé, callback)], comme _branch_button de Python."""
    btn = Gtk.MenuButton(icon_name="list-add-symbolic", tooltip_text=t("widgets/nocode/leaf_form.py:206:70"))
    btn.add_css_class("flat")
    btn.set_halign(Gtk.Align.START)
    popover = Gtk.Popover()
    borner_popover(popover)   # ne dépasse jamais la fenêtre
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    for text, action in options:
        b = Gtk.Button(label=text)
        b.add_css_class("flat")
        b.connect("clicked", lambda w, a=action: (popover.popdown(), a()))
        box.append(b)
    popover.set_child(box)
    btn.set_popover(popover)
    return btn
