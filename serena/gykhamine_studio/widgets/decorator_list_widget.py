"""Éditeur structuré de décorateurs Python — Serena
=================================================================
§correctif « décorateurs en texte brut » : remplace le champ unique où
l'utilisateur tapait `@staticmethod ; @property` par une liste de lignes
— une par décorateur — avec un menu déroulant de décorateurs connus (le
cas courant, zéro frappe) et un repli « Personnalisé » pour un nom que le
catalogue ne connaît pas (ex. un décorateur défini ailleurs dans le
projet), plus un champ d'arguments optionnel (ex. `@app.route` a besoin
d'une valeur, qui reste une valeur métier tapée par l'utilisateur, jamais
le `@` ni les parenthèses).

Même patron que param_list_widget.py : `parse_raw`/`render_raw` pour la
compatibilité avec les décorateurs déjà écrits, `DecoratorListEditor` pour
la liste éditable elle-même."""
from __future__ import annotations
from ..i18n import tf
from ..i18n import t, t_const

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .nocode.node_row import build_node_row
from . import expression_builder
from .nocode.syntax_palette import colorier_element

# Catalogue des décorateurs les plus courants — n'importe quel autre nom
# reste saisissable via "Personnalisé". §enrichissement (19/09/2026) :
# la liste ne couvrait que les décorateurs Python natifs/stdlib — aucun
# décorateur de vue Django/DRF n'y figurait, alors que c'est justement le
# cas le plus fréquent dans les projets de ce constructeur (gyplatform).
# Regroupés par origine (le dropdown reste une seule liste à plat, l'ordre
# ci-dessous sert juste à garder le fichier lisible) ; les décorateurs qui
# ont presque toujours besoin d'arguments (ex. @require_http_methods,
# @permission_required) restent quand même de simples entrées du
# catalogue — le champ "arguments" juste à côté (NoCodeExpressionField)
# reste la façon no-code de les renseigner, jamais retapés dans le nom.
_CATALOG = [
    # Python natif / stdlib — inchangés
    "staticmethod", "classmethod", "property", "abstractmethod",
    "dataclass", "cached_property", "override",
    "functools.wraps", "functools.lru_cache", "functools.total_ordering",
    "contextlib.contextmanager",
    # Django — vues fonction (django.contrib.auth.decorators /
    # django.views.decorators.*)
    "login_required", "permission_required", "user_passes_test",
    "staff_member_required",
    "require_http_methods", "require_GET", "require_POST", "require_safe",
    "csrf_exempt", "csrf_protect",
    "cache_page", "never_cache", "vary_on_headers", "vary_on_cookie",
    "gzip_page",
    # Django — méthodes de vue basée classe (utilise method_decorator pour
    # appliquer un des décorateurs "vue fonction" ci-dessus à une méthode
    # dispatch/get/post d'une classe) et signaux/transactions
    "method_decorator", "receiver", "transaction.atomic",
    # Django REST Framework — vues fonction @api_view et classes
    "api_view", "permission_classes", "authentication_classes",
    "throttle_classes", "renderer_classes", "parser_classes", "action",
    t("ui3.044"),
]


class DecoratorRow:
    def __init__(self, name: str = "", args: str = ""):
        self.name = name
        self.args = args


def parse_raw(raw_list) -> list[DecoratorRow]:
    """`raw_list` : liste de chaînes `@nom` ou `@nom(args)` (format déjà
    utilisé par logic_ir.ClassMember.decorators / PyClassNode.decorators)."""
    rows = []
    for item in (raw_list or []):
        item = (item or "").strip()
        if item.startswith("@"):
            item = item[1:]
        name, _, rest = item.partition("(")
        args = rest[:-1] if rest.endswith(")") else rest
        rows.append(DecoratorRow(name.strip(), args.strip()))
    return rows


def render_raw(rows: list[DecoratorRow]) -> list[str]:
    out = []
    for r in rows:
        if not r.name.strip():
            continue
        line = f"@{r.name.strip()}"
        if r.args.strip():
            line += f"({r.args.strip()})"
        out.append(line)
    return out


class DecoratorListEditor(Gtk.Box):
    """Widget racine : une ligne par décorateur, ➕ en bas."""

    def __init__(self, decorators: list, on_change=None, get_vars=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.on_change = on_change or (lambda: None)
        self._get_vars = get_vars
        self.rows: list[DecoratorRow] = parse_raw(decorators)
        self._rebuild()

    def get_raw(self) -> list[str]:
        return render_raw(self.rows)

    def _notify(self):
        self.on_change()

    def _rebuild(self):
        child = self.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.remove(child)
            child = nxt
        for i, row in enumerate(self.rows):
            self.append(self._row_for(row, i))
        add_btn = Gtk.Button( icon_name="list-add-symbolic")
        add_btn.set_tooltip_text(t("widgets/decorator_list_widget.py:117:34"))
        add_btn.add_css_class("flat")
        add_btn.set_halign(Gtk.Align.START)
        add_btn.connect("clicked", lambda w: self._insert())
        self.append(add_btn)

    def _row_for(self, row: DecoratorRow, index: int) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        box.append(Gtk.Label(label="@"))

        is_custom = row.name not in _CATALOG[:-1]
        dropdown = Gtk.DropDown.new_from_strings([t_const(c, "widgets/decorator_list_widget.py") if c == t("ui3.044") else c for c in _CATALOG])
        dropdown.set_selected(_CATALOG.index(row.name) if not is_custom
                               else len(_CATALOG) - 1)
        box.append(dropdown)

        custom_entry = Gtk.Entry(text=row.name if is_custom else "",
                                  placeholder_text=t("widgets/decorator_list_widget.py:134:52"),
                                  hexpand=True)
        colorier_element(custom_entry, "decorator")
        custom_entry.set_visible(is_custom)
        box.append(custom_entry)

        # §correctif « arguments de décorateur en texte brut » (19/09/2026) :
        # `@app.route("/api", methods=["GET"])` avait ses arguments dans une
        # simple Gtk.Entry (texte libre, jamais décomposé) — remplacé par le
        # même champ no-code que partout ailleurs (pastilles + bouton 🧮),
        # avec repli en pastille "valeur" unique pour les formes trop
        # complexes pour le constructeur v1 (ex. arguments nommés), jamais
        # une zone de texte de code brut.
        args_entry = expression_builder.NoCodeExpressionField(
            text=row.args, language="python", hexpand=True,
            get_declared_vars=self._get_vars,
            placeholder_text=t("widgets/decorator_list_widget.py:149:30"))
        args_entry.connect("changed", lambda w, r=row: self._set(r, "args", w.get_text()))
        box.append(args_entry)

        def on_dropdown_changed(w, _pspec, r=row, ce=custom_entry):
            sel = _CATALOG[w.get_selected()]
            if sel == t("ui3.044"):
                ce.set_visible(True)
                self._set(r, "name", ce.get_text())
            else:
                ce.set_visible(False)
                self._set(r, "name", sel)
        dropdown.connect("notify::selected", on_dropdown_changed)
        custom_entry.connect("changed", lambda w, r=row: self._set(r, "name", w.get_text()))

        # build_node_row (§uniformisation 17/09/2026) : table à colonnes,
        # alignement constant -> boutons grisés aux bords.
        return build_node_row(
            "🎀", box,
            on_move_up=lambda i=index: self._move(i, -1),
            on_move_down=lambda i=index: self._move(i, 1),
            on_delete=lambda i=index: self._delete(i),
            up_sensitive=index > 0, down_sensitive=index < len(self.rows) - 1)

    def _set(self, row: DecoratorRow, attr: str, value):
        setattr(row, attr, value)
        self._notify()

    def _insert(self):
        self.rows.append(DecoratorRow())
        self._rebuild()
        self._notify()

    def _delete(self, index: int):
        if 0 <= index < len(self.rows):
            del self.rows[index]
        self._rebuild()
        self._notify()

    def _move(self, index: int, direction: int):
        j = index + direction
        if 0 <= index < len(self.rows) and 0 <= j < len(self.rows):
            self.rows[index], self.rows[j] = self.rows[j], self.rows[index]
        self._rebuild()
        self._notify()
