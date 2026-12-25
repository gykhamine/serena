"""widgets/expression_builder.py — Constructeur no-code d'expressions
================================================================================
Implémente `prompt_iteration_expressions_variables.md` §2.2 : un bouton
compact « 🧮 Construire » à poser À CÔTÉ de n'importe quel `Gtk.Entry` en
texte libre déjà existant (condition de si/tant que, itérable d'un
pour/for...of/for...in, valeur d'une variable, argument d'un appel de
dépendance) — ouvre un popover permettant de composer une comparaison,
un calcul ou une condition combinée SANS taper de code :

  1. Opérande gauche : variable détectée (``logic_ir``/``native_ir``/
     ``js_ir``.``collect_declared_variables``, scindée 🌐 Globales /
     📍 Locales) ou valeur littérale tapée à la main.
  2. Opérateur choisi dans une liste FERMÉE (jamais de texte libre) —
     comparaison, arithmétique ou logique, adaptée au langage réel.
  3. Opérande droit, même mécanisme que 1.
  4. « ➕ Combiner » : ajoute un opérateur logique (and/or, &&/||) et un
     nouveau terme, sans limite de profondeur mais sans parenthésage
     explicite dans cette v1 (§3 — « Instruction simple » reste
     l'échappatoire pour tout ce qui dépasse ce constructeur).
  5. Aperçu EN PASTILLES (§correctif « même en aperçu, je ne veux pas
     voir le code ») : chaque opérande/opérateur/liaison s'affiche comme
     une pastille séparée, en mots lisibles (« supérieur à », « ET »...),
     jamais comme une ligne "x > 5 and y == 2" qui se lit comme du code.
     Le texte réel (celui qu'attend logic_ir/native_ir/js_ir) continue
     d'être calculé en interne exactement comme avant — seule sa
     PRÉSENTATION change, ici et dans `NoCodeExpressionField` — puis
     « ✅ Utiliser » écrit ce texte dans le `Gtk.Entry` cible — jamais
     d'écriture directe dans l'IR depuis ce widget (simple générateur de
     texte, comme le fait déjà `CallableOperation.generate_call`).

Ne remplace ni ne modifie l'échappatoire « Instruction Python/JS/C
simple » : ce widget vient uniquement en complément, sur les champs qui
étaient jusqu'ici du texte libre pur.
"""
from __future__ import annotations
from collections.abc import Mapping
from ..i18n import tf
from ..i18n import t, t_const
from ..popover_borne import borner_popover
from .nocode.text_escape import vers_affichage, vers_source
from .autosize_text import bind_autosize

import ast as _ast

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, GObject, Pango, Gdk, GtkSource
from ..parser import resolve_gtksource_language, pick_gtksource_dark_scheme
from .nocode.syntax_palette import colorier_tampon
from .nocode.syntax_palette import markup, poser_markup

# ── Opérateurs — listes FERMÉES, adaptées par langage (§2.2.2) : jamais
# un opérateur inventé qui n'existe pas réellement dans le langage choisi
# (pas de `//`/`**` en C/JS, pas d'équivalent inventé à la place). ─────────
_COMPARISON_OPS = ["==", "!=", "<", ">", "<=", ">="]

_ARITH_OPS = {
    "python": ["+", "-", "*", "/", "//", "%", "**"],
    "c":      ["+", "-", "*", "/", "%"],
    "js":     ["+", "-", "*", "/", "%"],
}

_LOGIC_AND = {"python": "and", "c": "&&", "js": "&&"}
_LOGIC_OR = {"python": "or", "c": "||", "js": "||"}

_LITERAL_HINT = {
    "python": t("ui3.074"),
    "c":      t("ui3.075"),
    "js":     t("ui3.076"),
}

_NO_OP = t("ui3.073")

# ── Mots lisibles pour l'aperçu en pastilles (§correctif ci-dessus) —
# jamais le symbole brut affiché seul : "supérieur à" plutôt que ">",
# "ET"/"OU" plutôt que "and"/"or"/"&&"/"||". Mêmes opérateurs pour les
# 3 langages (seule la liste FERMÉE proposée dans le dropdown varie,
# voir _ARITH_OPS), donc un seul dictionnaire de mots suffit. ─────────
class _MotsOperateurs(Mapping):
    """Mots traduits À LA LECTURE : un t() évalué à l'import garde la langue du démarrage et mélange les langues
    après un changement (« equal to » à côté de « fois »)."""
    _CLES = {"==": "ui3.077", "!=": "ui3.078", "<": "ui3.079", ">": "ui3.080",
             "<=": "ui3.081", ">=": "ui3.082", "/": "ui3.083", "//": "ui3.084"}
    _FR = {"+": "plus", "-": "moins", "*": "fois", "%": "modulo (reste de)", "**": "puissance"}

    def __getitem__(self, op):
        if op in self._CLES:
            return t(self._CLES[op])
        return t_const(self._FR[op], "widgets/expression_builder.py")

    def __iter__(self):
        return iter([*self._CLES, *self._FR])

    def __len__(self):
        return len(self._CLES) + len(self._FR)


_OP_WORDS = _MotsOperateurs()


def _operator_choices(language: str) -> list[str]:
    return [t_const(_NO_OP, "widgets/expression_builder.py")] + _COMPARISON_OPS + _ARITH_OPS.get(language, _ARITH_OPS["python"])


# ── Correctif 19/09/2026 : un champ de valeur littérale (ex. le texte
# d'une chaîne) est une Gtk.Entry MONO-LIGNE — elle ne peut techniquement
# contenir aucun vrai retour à la ligne ni tabulation, donc GTK avale ces
# touches sans rien afficher (Entrée déclenche ::activate, Tabulation
# déplace le focus). Un utilisateur qui appuie sur Entrée dans un champ de
# texte cherche à aller à la ligne, pas à ce que ça ne se passe rien : on
# traduit donc la touche en la séquence d'échappement correspondante
# (\n / \t), directement dans le texte affiché — Python, C et JS
# partagent tous les trois la même syntaxe d'échappement, donc un seul
# mécanisme couvre les 3 langages sans distinction. Le collage d'un texte
# multi-lignes (Ctrl+V) est couvert de la même façon via le signal
# "inserted-text" du buffer (GTK4 : le buffer notifie APRÈS coup, donc on
# défait l'insertion brute puis on réinsère la version échappée — cf.
# _install_control_char_escaping ci-dessous). ─────────────────────────────
_CONTROL_CHAR_ESCAPES = {"\n": "\\n", "\t": "\\t", "\r": "\\r"}

_ESCAPE_KEYVALS = {
    Gdk.KEY_Return: "\n", Gdk.KEY_KP_Enter: "\n",
    Gdk.KEY_Tab: "\t", Gdk.KEY_KP_Tab: "\t", Gdk.KEY_ISO_Left_Tab: "\t",
}


def _install_control_char_escaping(entry: Gtk.Entry) -> None:
    """À poser sur toute Gtk.Entry servant à saisir une VALEUR littérale
    (jamais sur un champ d'identifiant/nom) : Entrée/Tabulation insèrent
    \\n/\\t au lieu d'être ignorées, et un collage contenant de vrais
    retours à la ligne/tabulations/retours chariot est réécrit de la
    même façon plutôt que silencieusement tronqué par le widget."""
    key_ctrl = Gtk.EventControllerKey()
    key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)

    def _on_key(_ctrl, keyval, _keycode, _state):
        seq = _ESCAPE_KEYVALS.get(keyval)
        if seq is None:
            return False
        text = _CONTROL_CHAR_ESCAPES[seq]
        pos = entry.get_position()
        entry.get_buffer().insert_text(pos, text, len(text))
        entry.set_position(pos + len(text))
        return True  # empêche l'action par défaut (activate / changement de focus)

    key_ctrl.connect("key-pressed", _on_key)
    entry.add_controller(key_ctrl)

    buf = entry.get_buffer()
    _guard = {"active": False}

    # GTK4 : GtkEntryBuffer n'expose pas le signal "insert-text" (ça, c'est
    # Gtk.Editable) mais "inserted-text", émis APRÈS coup et sans possibilité
    # d'annuler l'émission (stop_emission_by_name). On défait donc l'insertion
    # brute puis on réinsère la version échappée, sous garde pour ne pas
    # boucler sur notre propre réécriture.
    def _on_inserted_text(buffer, position, chars, n_chars):
        if _guard["active"] or not chars or not any(c in _CONTROL_CHAR_ESCAPES for c in chars):
            return
        escaped = "".join(_CONTROL_CHAR_ESCAPES.get(c, c) for c in chars)
        _guard["active"] = True
        try:
            buffer.delete_text(position, n_chars)
            buffer.insert_text(position, escaped, len(escaped))
        finally:
            _guard["active"] = False
        entry.set_position(position + len(escaped))

    buf.connect("inserted-text", _on_inserted_text)


def _chip(text: str, variant: str = "value") -> Gtk.Label:
    shown = vers_affichage(text) if variant == "value" else text
    lbl = Gtk.Label(label=shown, xalign=0)
    if "\n" in shown:  # texte multi-lignes : même aspect que l'indicateur des champs de code
        lbl.add_css_class("nocode-field-indicator")
    else:
        lbl.add_css_class("nocode-chip")
        lbl.add_css_class(f"nocode-chip-{variant}")
    # Texte long / multi-lignes : retour à la ligne réel, toutes les lignes affichées.
    lbl.set_wrap(True)
    lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    lbl.set_max_width_chars(80)
    return lbl


def _term_chip_words(term_tuple, var_labels: dict) -> list[tuple[str, str]]:
    """(negate, left, op, right) -> liste de (texte pastille, variante).
    ``left``/``right`` sont des tuples (kind, value) — kind "var" ->
    libellé lisible (🌐/📍 + nom réel) via ``var_labels``, kind "lit" ->
    la valeur telle quelle (une valeur littérale reste une valeur, pas
    du code — §2.2.1 du docstring de module)."""
    negate, left, op, right = term_tuple
    chips: list[tuple[str, str]] = []
    if negate:
        chips.append(("NON", "modifier"))

    def _operand_chip(kv):
        kind, value = kv
        if kind == "var":
            return (var_labels.get(value, value), "variable")
        return (value or "0", "value")

    if left is not None:
        chips.append(_operand_chip(left))
    if op:
        chips.append((t_const(_OP_WORDS.get(op, op), "widgets/expression_builder.py"), "operator"))
        if right is not None:
            chips.append(_operand_chip(right))
    return chips


def _build_chip_row(terms: list, joins: list, var_labels: dict) -> Gtk.Widget:
    """Reconstruit l'aperçu ENTIER (tous les termes + liaisons ET/OU)
    sous forme de pastilles — jamais une chaîne unique concaténée façon
    code. ``terms`` : liste de tuples (negate, left, op, right) ou
    ``None`` pour un terme pas encore assez rempli."""
    wrap = Gtk.FlowBox()
    wrap.set_selection_mode(Gtk.SelectionMode.NONE)
    wrap.set_max_children_per_line(200)
    wrap.set_min_children_per_line(1)
    wrap.set_row_spacing(4)
    wrap.set_column_spacing(4)
    wrap.set_homogeneous(False)
    wrap.add_css_class("nocode-chip-row")

    def _add(widget: Gtk.Widget):
        fb_child = Gtk.FlowBoxChild()
        fb_child.set_child(widget)
        fb_child.set_focusable(False)
        wrap.append(fb_child)
        n = getattr(wrap, "_nb_pastilles", 0) + 1
        wrap._nb_pastilles = n
        wrap.set_max_children_per_line(n)

    if not terms:
        _add(_chip(t_const("— vide —", "widgets/expression_builder.py"), "empty"))
        return wrap

    for i, term in enumerate(terms):
        if i > 0:
            join = joins[i - 1] if i - 1 < len(joins) else "and"
            _add(_chip(t_const("ET" if join == "and" else "OU", "widgets/expression_builder.py"), "connector"))
        if term is None:
            _add(_chip("…", "empty"))
            continue
        for text, variant in _term_chip_words(term, var_labels):
            _add(_chip(text, variant))
    return wrap


def _grouped_var_choices(declared_vars: list | None):
    """Reprend le même regroupement/dédoublonnage que
    `var_panel.build_inline_var_section` (🌐 Globales puis 📍 Locales,
    une variable réassignée plusieurs fois n'apparaît qu'une fois) —
    retourne une liste de paires (libellé affiché, nom brut à utiliser
    dans l'expression générée)."""
    if not declared_vars:
        return []
    globals_ = [v for v in declared_vars if v.scope == "global"]
    locals_ = [v for v in declared_vars if v.scope == "local"]
    out: list[tuple[str, str]] = []

    def _add_group(suffixe: str, refs: list):   # du texte, pas d'icône
        seen = set()
        for ref in refs:
            if ref.name in seen:
                continue
            seen.add(ref.name)
            out.append((ref.name + suffixe, ref.name))

    _add_group(" (" + t("widgets/expression_builder.py:globale") + ")", globals_)
    _add_group("", locals_)
    return out


class _MultilineLiteral(Gtk.ScrolledWindow):
    """Valeur littérale multi-lignes (comme l'aperçu d'un bloc carte) : les ``\\n`` de la
    source s'affichent en vrais retours, Entrée en insère un ; get_text() rend la source."""

    def __init__(self, lang: str, placeholder_text: str = ""):
        super().__init__(hexpand=True)
        self._lang = lang
        # Même vue que les blocs carte (block_card) : GtkSource coloré, classe code-editor.
        self._view = GtkSource.View(wrap_mode=Gtk.WrapMode.WORD_CHAR, monospace=True,
                                    auto_indent=True, insert_spaces_instead_of_tabs=True,
                                    tab_width=4, highlight_current_line=True)
        self._view.add_css_class("code-editor")
        buf = GtkSource.Buffer()
        language = resolve_gtksource_language(lang)
        if language is not None:
            buf.set_language(language)
        scheme = pick_gtksource_dark_scheme()
        if scheme is not None:
            buf.set_style_scheme(scheme)
        colorier_tampon(buf, lang)
        self._view.set_buffer(buf)
        self._view.set_tooltip_text(placeholder_text)
        self.set_child(self._view)
        bind_autosize(self, self._view, min_lines=3)   # hauteur = contenu, sans plafond ni barre qui mange la place

    def connect_changed(self, callback) -> None:
        self._view.get_buffer().connect("changed", lambda *_: callback())

    def get_text(self) -> str:
        buf = self._view.get_buffer()
        return vers_source(buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False), self._lang)

    def set_text(self, text: str) -> None:
        self._view.get_buffer().set_text(vers_affichage(text, self._lang))


class _OperandRow:
    """Un opérande (gauche ou droit) : bascule Variable / Valeur
    littérale — §2.2.1 : une valeur littérale « reste un champ texte
    simple, ce n'est pas une variable donc rien à détecter »."""

    def __init__(self, language: str, var_choices: list[tuple[str, str]], on_change):
        self.language = language
        self.var_choices = var_choices
        self.on_change = on_change

        self.widget = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        self._kind = "lit" if not var_choices else "var"
        self._literal_entry = _MultilineLiteral(language, t_const(_LITERAL_HINT[language], "widgets/expression_builder.py"))
        self._literal_entry.connect_changed(self.on_change)

        self._var_dropdown = None
        if var_choices:
            labels = [lbl for lbl, _name in var_choices]
            self._var_dropdown = Gtk.DropDown(model=Gtk.StringList.new(labels))
            self._var_dropdown.connect("notify::selected", lambda *_: self.on_change())

            self._kind_dropdown = Gtk.DropDown(
                model=Gtk.StringList.new([t("widgets/expression_builder.py:g:270:42"), t("widgets/expression_builder.py:g:270:54")]))
            self._kind_dropdown.set_selected(0)
            self._kind_dropdown.connect("notify::selected", self._on_kind_changed)
            self.widget.append(self._kind_dropdown)

        self._operand_slot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, hexpand=True)
        self.widget.append(self._operand_slot)
        self._refresh_slot()

    def _on_kind_changed(self, *_a):
        self._kind = "var" if self._kind_dropdown.get_selected() == 0 else "lit"
        self._refresh_slot()
        self.on_change()

    def _refresh_slot(self):
        child = self._operand_slot.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._operand_slot.remove(child)
            child = nxt
        if self._kind == "var" and self._var_dropdown is not None:
            self._operand_slot.append(self._var_dropdown)
        else:
            self._operand_slot.append(self._literal_entry)

    def text(self) -> str:
        if self._kind == "var" and self._var_dropdown is not None:
            idx = self._var_dropdown.get_selected()
            if 0 <= idx < len(self.var_choices):
                return self.var_choices[idx][1]
            return "var"
        return self._literal_entry.get_text().strip() or "0"

    def set_state(self, kind: str, value: str):
        """Préremplit cet opérande (kind: 'var'|'lit') — utilisé pour
        redécomposer une expression EXISTANTE en formulaire à
        l'ouverture (voir _decompose_expression), jamais pour afficher
        du texte brut à côté."""
        if kind == "var" and self._var_dropdown is not None:
            for i, (_lbl, name) in enumerate(self.var_choices):
                if name == value:
                    self._kind = "var"
                    self._kind_dropdown.set_selected(0)
                    self._var_dropdown.set_selected(i)
                    self._refresh_slot()
                    return
        self._kind = "lit"
        if self._var_dropdown is not None:
            self._kind_dropdown.set_selected(1)
        self._literal_entry.set_text(value)
        self._refresh_slot()


class _TermRow:
    """Un terme de l'expression : opérande gauche, opérateur (liste
    fermée, éventuellement « aucun »), opérande droit — plus une case
    « non/! » pour le négativer (§ le "not"/"!" du langage, sans faire
    de parenthésage plus complexe que ``not (...)``/``!(...)``)."""

    def __init__(self, language: str, var_choices: list[tuple[str, str]], on_change,
                 on_remove, removable: bool):
        self.language = language
        self.on_change = on_change
        self.widget = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        self.widget.add_css_class("logic-node-box")

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        neg_label = "non (not)" if language == "python" else "non (!)"
        self._negate_chk = Gtk.CheckButton(label=t_const(neg_label, "widgets/expression_builder.py"))
        self._negate_chk.connect("toggled", lambda *_: self.on_change())
        top_row.append(self._negate_chk)
        if removable:
            rm = Gtk.Button(icon_name="user-trash-symbolic")
            rm.add_css_class("flat")
            rm.set_tooltip_text(t("widgets/expression_builder.py:343:33"))
            rm.connect("clicked", lambda *_: on_remove())
            top_row.append(Gtk.Box(hexpand=True))
            top_row.append(rm)
        self.widget.append(top_row)

        self.left = _OperandRow(language, var_choices, on_change)
        self.widget.append(self.left.widget)

        op_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self._op_dropdown = Gtk.DropDown(model=Gtk.StringList.new(_operator_choices(language)))
        self._op_dropdown.connect("notify::selected", lambda *_: (self._refresh_right(), on_change()))
        op_row.append(self._op_dropdown)
        self.widget.append(op_row)

        self._right_slot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.widget.append(self._right_slot)
        self.right = _OperandRow(language, var_choices, on_change)
        self._refresh_right()

    def _refresh_right(self):
        child = self._right_slot.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._right_slot.remove(child)
            child = nxt
        if self._selected_operator() is not None:
            self._right_slot.append(self.right.widget)

    def _selected_operator(self) -> str | None:
        choices = _operator_choices(self.language)
        idx = self._op_dropdown.get_selected()
        if idx <= 0 or idx >= len(choices):
            return None
        return choices[idx]

    def text(self) -> str:
        op = self._selected_operator()
        expr = self.left.text() if op is None else f"{self.left.text()} {op} {self.right.text()}"
        if self._negate_chk.get_active():
            expr = f"not ({expr})" if self.language == "python" else f"!({expr})"
        return expr

    def as_tuple(self):
        """(negate, left, op, right) — même format que _decompose_expression
        — utilisé UNIQUEMENT pour l'aperçu en pastilles (_build_chip_row),
        jamais pour la génération du texte réel (voir ``text()``)."""
        op = self._selected_operator()
        left = (self.left._kind, self.left.text())
        right = (self.right._kind, self.right.text()) if op is not None else None
        return (self._negate_chk.get_active(), left, op, right)

    def set_state(self, negate: bool, left, op: str | None, right):
        """Préremplit ce terme entier (négation, opérande gauche,
        opérateur, opérande droit) — voir _OperandRow.set_state."""
        self._negate_chk.set_active(negate)
        self.left.set_state(*left)
        if op is not None:
            choices = _operator_choices(self.language)
            if op in choices:
                self._op_dropdown.set_selected(choices.index(op))
            self._refresh_right()
            if right is not None:
                self.right.set_state(*right)


_CMP_MAP = {
    _ast.Eq: "==", _ast.NotEq: "!=", _ast.Lt: "<", _ast.Gt: ">",
    _ast.LtE: "<=", _ast.GtE: ">=",
}
_BINOP_MAP = {
    _ast.Add: "+", _ast.Sub: "-", _ast.Mult: "*", _ast.Div: "/",
    _ast.FloorDiv: "//", _ast.Mod: "%", _ast.Pow: "**",
}


def _decompose_expression(language: str, text: str, var_names: set) -> dict | None:
    """Tente de redécomposer une expression PYTHON existante en état de
    formulaire (mêmes termes/opérateurs que ceux que ce constructeur
    sait lui-même produire) — pour qu'ouvrir le constructeur sur un
    bloc déjà existant montre directement des champs remplis, jamais le
    texte de l'expression. ``None`` si la forme est trop complexe pour
    ce constructeur v1 (imbrication, appel de fonction...) — dans ce
    cas l'appelant retombe sur un unique terme "valeur littérale"
    contenant le texte tel quel (§2.2.5 : reste un champ, jamais une
    zone de code). Non supporté pour JS/C (pas de parseur ``ast`` pour
    ces langages ici) : renvoie toujours ``None``."""
    if language != "python" or not text or not text.strip():
        return None
    try:
        tree = _ast.parse(text.strip(), mode="eval").body
    except SyntaxError:
        return None

    def _operand(node):
        if isinstance(node, _ast.Name) and node.id in var_names:
            return ("var", node.id)
        try:
            return ("lit", _ast.unparse(node))
        except Exception:
            return None

    def _term(node):
        negate = False
        if isinstance(node, _ast.UnaryOp) and isinstance(node.op, _ast.Not):
            negate, node = True, node.operand
        if isinstance(node, _ast.BoolOp):
            return None  # groupe imbriqué — hors portée de ce constructeur v1
        if isinstance(node, _ast.Compare) and len(node.ops) == 1 and len(node.comparators) == 1:
            op = _CMP_MAP.get(type(node.ops[0]))
            left, right = _operand(node.left), _operand(node.comparators[0])
            return (negate, left, op, right) if (op and left and right) else None
        if isinstance(node, _ast.BinOp):
            op = _BINOP_MAP.get(type(node.op))
            left, right = _operand(node.left), _operand(node.right)
            return (negate, left, op, right) if (op and left and right) else None
        operand = _operand(node)
        return (negate, operand, None, None) if operand else None

    if isinstance(tree, _ast.BoolOp):
        join = "and" if isinstance(tree.op, _ast.And) else "or"
        terms = [_term(v) for v in tree.values]
        if len(terms) < 2 or any(t is None for t in terms):
            return None
        return {"terms": terms, "joins": [join] * (len(terms) - 1)}

    single = _term(tree)
    return {"terms": [single], "joins": []} if single else None


def _initial_state_for(language: str, text: str, var_names: set) -> dict | None:
    """Calcule l'état initial du popover pour ``text`` : redécomposition
    ast pour Python (voir ``_decompose_expression``) : quand elle
    échoue — toujours le cas pour JS/C (§3, pas de parseur ``ast`` pour
    ces langages ici), ou pour une expression Python trop complexe pour
    ce constructeur v1 — repli sur un UNIQUE terme "valeur littérale"
    contenant le texte tel quel, pour ne JAMAIS perdre une expression
    déjà existante en ouvrant le constructeur (§2.2.5 : reste un champ,
    jamais une zone de code redémarrée à vide)."""
    decomposed = _decompose_expression(language, text, var_names)
    if decomposed is not None:
        return decomposed
    stripped = (text or "").strip()
    if stripped:
        return {"terms": [(False, ("lit", stripped), None, None)], "joins": []}
    return None


def _scroller_for_popover(content: Gtk.Widget) -> Gtk.ScrolledWindow:
    """Enveloppe un contenu de Gtk.Popover dans un ScrolledWindow borné —
    même pattern que logic_editor_widget._add_button : évite le collapse
    100×100 quand le contenu dépasse la hauteur disponible à l'écran."""
    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroller.set_propagate_natural_width(True)
    scroller.set_propagate_natural_height(True)
    scroller.set_min_content_width(340)
    scroller.set_min_content_height(200)
    scroller.set_max_content_height(480)
    scroller.set_child(content)
    return scroller



def _build_popover_content(language: str, declared_vars: list | None,
                            on_use, on_cancel, initial_state: dict | None = None) -> Gtk.Widget:
    var_choices = _grouped_var_choices(declared_vars)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    box.set_margin_top(10)
    box.set_margin_bottom(10)
    box.set_margin_start(10)
    box.set_margin_end(10)
    box.set_size_request(340, -1)

    box.append(Gtk.Label(
        label=t("widgets/expression_builder.py:519:15"), xalign=0, css_classes=["heading"]))
    if not var_choices:
        box.append(Gtk.Label(
            label=t("widgets/expression_builder.py:523:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

    terms_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    box.append(terms_box)

    # ``_grouped_var_choices`` renvoie (libellé, nom) ; on veut l'inverse
    # (nom -> libellé) pour habiller chaque pastille "variable" avec son
    # icône 🌐/📍, jamais afficher le nom brut seul façon identifiant de
    # code. Une variable ne s'y trouvant pas (valeur littérale) garde
    # simplement sa valeur telle quelle.
    var_labels = {name: lbl for lbl, name in _grouped_var_choices(declared_vars)}

    preview_slot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    preview_slot.set_hexpand(True)

    # joins[i] relie terms[i] à terms[i+1] : "and"/"or" — préremplis d'après
    # initial_state si une expression existante a pu être redécomposée.
    state = {"terms": [], "joins": list(initial_state["joins"]) if initial_state else []}

    def _compose_text() -> str:
        """Texte RÉEL (celui qu'écrit « ✅ Utiliser ») — jamais affiché
        tel quel à l'utilisateur, voir _build_chip_row pour l'aperçu."""
        parts = []
        for i, term in enumerate(state["terms"]):
            if i > 0:
                lang_op = _LOGIC_AND[language] if state["joins"][i - 1] == "and" else _LOGIC_OR[language]
                parts.append(lang_op)
            parts.append(term.text())
        return " ".join(parts)

    def _refresh_preview(*_a):
        child = preview_slot.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            preview_slot.remove(child)
            child = nxt
        tuples = [term.as_tuple() for term in state["terms"]]
        preview_slot.append(_build_chip_row(tuples, state["joins"], var_labels))

    def _rebuild_terms():
        child = terms_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            terms_box.remove(child)
            child = nxt
        for i, term in enumerate(state["terms"]):
            if i > 0:
                join_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                join_row.append(Gtk.Label(label=t("widgets/expression_builder.py:572:49")))
                join_dd = Gtk.DropDown(model=Gtk.StringList.new(
                    [_LOGIC_AND[language], _LOGIC_OR[language]]))
                join_dd.set_selected(0 if state["joins"][i - 1] == "and" else 1)

                def _on_join(dd, _p, idx=i - 1):
                    state["joins"][idx] = "and" if dd.get_selected() == 0 else "or"
                    _refresh_preview()

                join_dd.connect("notify::selected", _on_join)
                join_row.append(join_dd)
                terms_box.append(join_row)
            terms_box.append(term.widget)
        _refresh_preview()

    def _remove_term(term):
        if len(state["terms"]) <= 1:
            return
        idx = state["terms"].index(term)
        del state["terms"][idx]
        del state["joins"][idx - 1 if idx > 0 else 0]
        _rebuild_terms()

    def _add_term(prefill=None, is_prefill: bool = False):
        placeholder = {}

        def _on_remove():
            # Toujours affiché (§ simplicité) — sans effet tant qu'il ne
            # reste qu'un seul terme, cf. garde en tête de `_remove_term`.
            _remove_term(placeholder["term"])

        term = _TermRow(language, var_choices, _refresh_preview,
                         on_remove=_on_remove, removable=True)
        placeholder["term"] = term
        state["terms"].append(term)
        if prefill is not None:
            term.set_state(*prefill)
        # Un join a déjà été repris de initial_state pour les termes
        # préremplis (voir plus haut) — n'en ajouter un nouveau QUE pour
        # les termes ajoutés interactivement via « ➕ Combiner ».
        if len(state["terms"]) > 1 and not is_prefill:
            state["joins"].append("and")
        _rebuild_terms()

    if initial_state and initial_state["terms"]:
        for prefilled_term in initial_state["terms"]:
            _add_term(prefill=prefilled_term, is_prefill=True)
    else:
        _add_term()

    combine_btn = Gtk.Button( icon_name="list-add-symbolic")
    combine_btn.set_tooltip_text(t("widgets/expression_builder.py:623:34"))
    combine_btn.add_css_class("flat")
    combine_btn.connect("clicked", lambda *_: _add_term())
    box.append(combine_btn)

    box.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
    box.append(Gtk.Label(label=t("widgets/expression_builder.py:629:32"), xalign=0, css_classes=["dim-label"]))
    box.append(preview_slot)

    btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    cancel_btn = Gtk.Button( icon_name="window-close-symbolic")
    cancel_btn.set_tooltip_text(t("widgets/expression_builder.py:634:33"))
    cancel_btn.connect("clicked", lambda *_: on_cancel())
    use_btn = Gtk.Button( icon_name="emblem-ok-symbolic")
    use_btn.set_tooltip_text(t("widgets/expression_builder.py:637:30"))
    use_btn.add_css_class("suggested-action")

    def _do_use(*_a):
        on_use(_compose_text())

    use_btn.connect("clicked", _do_use)
    btn_row.append(cancel_btn)
    btn_row.append(use_btn)
    box.append(btn_row)

    return box


def attach_expression_builder_button(entry: Gtk.Entry, language: str,
                                      get_declared_vars=None,
                                      tooltip: str | None = None) -> Gtk.MenuButton:
    """Construit le bouton « 🧮 Construire » à poser à côté de ``entry``.

    ``language`` : "python" | "c" | "js" — adapte les opérateurs
    arithmétiques/logiques réels de ce langage (§2.2.2).

    ``get_declared_vars`` : callable() -> list[VariableRef] | None,
    appelé À CHAQUE OUVERTURE du popover (jamais figé une fois pour
    toutes) pour proposer les variables réellement visibles À CET
    ENDROIT précis de l'arbre — ``None`` si pas encore disponible pour
    ce contexte (le constructeur reste utilisable en valeurs littérales
    seulement, jamais bloquant).

    Écrit le texte généré dans ``entry`` via ``set_text`` (déclenche
    normalement le signal "changed" déjà connecté par l'appelant, comme
    pour widgets/js_editor_widget.py::_js_catalog_button) — ce widget
    n'écrit jamais directement dans un LogicNode/NativeNode/JsNode."""
    btn = Gtk.MenuButton(icon_name="accessories-calculator-symbolic")
    btn.add_css_class("flat")
    btn.set_tooltip_text(tooltip or t("widgets/expression_builder.py:g:672:36"))

    popover = Gtk.Popover()

    def _rebuild(*_a):
        declared = get_declared_vars() if get_declared_vars else None
        var_names = {name for _lbl, name in _grouped_var_choices(declared)}
        initial_state = _initial_state_for(language, entry.get_text(), var_names)

        def _on_use(text: str):
            entry.set_text(text)
            popover.popdown()

        def _on_cancel():
            popover.popdown()

        popover.set_child(_scroller_for_popover(_build_popover_content(
            language, declared, _on_use, _on_cancel, initial_state=initial_state)))

    # Reconstruit à chaque ouverture : variables re-scannées (positionnel,
    # toujours à jour) et formulaire remis à zéro — jamais un état de
    # brouillon figé entre deux ouvertures du popover. "map" (pas "show",
    # retiré de GtkWidget en GTK4) est émis à chaque popup() réel du
    # Gtk.Popover, y compris les réouvertures suivantes.
    popover.connect("map", _rebuild)
    borner_popover(popover)   # APRÈS le signal map de reconstruction : le plafond s'applique au contenu fraîchement reconstruit
    btn.set_popover(popover)
    return btn


class NoCodeExpressionField(Gtk.Box):
    """Champ d'expression 100% no-code : PAS de zone de texte/code, même
    fermée par défaut (contrairement à ``NoCodeSyntaxEntry``) — l'aperçu
    est désormais une rangée de PASTILLES (mots lisibles, jamais la
    ligne de code assemblée — §correctif « même en aperçu, je ne veux
    pas voir le code »), et le SEUL moyen de le modifier est le bouton
    constructeur 🧮 (popover ci-dessus). Une expression existante y est
    automatiquement redécomposée en champs/pastilles dès l'ouverture
    (voir ``_decompose_expression``) — jamais montrée comme texte à
    retaper.

    Même API publique que Gtk.Entry pour les appelants existants —
    ``get_text()``/``set_text()``/signal "changed" — pour remplacer
    partout où NoCodeSyntaxEntry + bouton constructeur étaient posés
    côte à côte, sans toucher aux gestionnaires _on_expr_edited/
    _on_for_edited qui restent inchangés : ``self._text`` reste le
    texte réel (celui qu'attend logic_ir/native_ir/js_ir), seule sa
    PRÉSENTATION passe par des pastilles."""

    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_LAST, None, ())}

    def __init__(self, text: str = "", language: str = "python",
                 get_declared_vars=None, hexpand: bool = False,
                 placeholder_text: str | None = None, tooltip: str | None = None,
                 **_ignored):
        # valeur en haut, calculatrice juste dessous ; jamais étiré jusqu'au bord droit
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.set_hexpand(False)
        self.set_halign(Gtk.Align.START)
        self.set_valign(Gtk.Align.START)
        self._text = text or ""
        self._placeholder = placeholder_text
        self._language = language
        self._get_declared_vars = get_declared_vars

        self._preview_slot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, halign=Gtk.Align.START)
        self.append(self._preview_slot)
        self._update_preview()

        self._btn = Gtk.MenuButton(icon_name="accessories-calculator-symbolic")
        self._btn.add_css_class("flat")
        self._btn.set_halign(Gtk.Align.START)
        self._btn.set_tooltip_text(tooltip or t("widgets/expression_builder.py:g:739:46"))
        self._popover = Gtk.Popover()
        self._popover.connect("map", self._rebuild_popover)
        borner_popover(self._popover)   # APRÈS le signal map de reconstruction (voir plus haut)
        self._btn.set_popover(self._popover)
        self.append(self._btn)

    def _update_preview(self):
        child = self._preview_slot.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._preview_slot.remove(child)
            child = nxt
        if not self._text.strip():
            self._preview_slot.append(_chip(f"— {self._placeholder or t_const('vide', 'widgets/expression_builder.py')} —", "empty"))
            return
        declared = self._get_declared_vars() if self._get_declared_vars else None
        var_names = {name for _lbl, name in _grouped_var_choices(declared)}
        var_labels = {name: lbl for lbl, name in _grouped_var_choices(declared)}
        decomposed = _decompose_expression(self._language, self._text, var_names)
        if decomposed is not None:
            self._preview_slot.append(_build_chip_row(
                decomposed["terms"], decomposed["joins"], var_labels))
        else:
            # Forme trop complexe pour ce constructeur (§v1) : reste une
            # pastille "valeur" unique — jamais du texte de code affiché
            # sans pastille autour, mais on ne prétend pas la décomposer.
            pastille = _chip(self._text, "value")
            affiche, langage = vers_affichage(self._text, self._language), self._language
            if markup(affiche, langage) is not None:
                poser_markup(pastille, lambda: markup(affiche, langage))
            self._preview_slot.append(pastille)

    def get_text(self) -> str:
        return self._text

    def set_text(self, text: str):
        self._text = text or ""
        self._update_preview()
        self.emit("changed")

    def set_tooltip_text(self, text):
        self._preview_slot.set_tooltip_text(text)

    def _rebuild_popover(self, *_a):
        declared = self._get_declared_vars() if self._get_declared_vars else None
        var_names = {name for _lbl, name in _grouped_var_choices(declared)}
        initial_state = _initial_state_for(self._language, self._text, var_names)

        def _on_use(text: str):
            self._text = text
            self._update_preview()
            self.emit("changed")
            self._popover.popdown()

        def _on_cancel():
            self._popover.popdown()

        self._popover.set_child(_scroller_for_popover(_build_popover_content(
            self._language, declared, _on_use, _on_cancel, initial_state=initial_state)))
