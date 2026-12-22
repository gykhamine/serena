"""Champ « no-code » : indicateur + bouton, jamais du code visible par défaut.
================================================================================
§correctif « je ne veux pas voir de texte, je veux voir des formulaires et
des champs » : avant ce correctif, `NoCodeSyntaxEntry` affichait EN
PERMANENCE une ligne de code colorée (GtkSource.View mono-ligne) — ce qui,
vu de l'utilisateur, restait "du texte"/"des lignes de code", même avec la
coloration syntaxique. Ce module est utilisé PARTOUT où l'app affiche un
fragment de code réel (feuille d'instruction, condition SI/TANT QUE,
itérable POUR, signature def, bases de classe, décorateurs, valeur de
variable, ligne d'import...) — un seul correctif ici se propage donc à
TOUS les éditeurs no-code (Python/JS/C, y compris les éditeurs "globaux"
de code module/haut-niveau qui réutilisent les mêmes classes, voir
widgets/nocode/registry.py) sans toucher un seul de leurs appelants : l'API
publique (`text=`, `hexpand=`, `width_chars=`, `placeholder_text=`,
`lang=`, `get_text()`, `set_text()`, `set_tooltip_text()`, `grab_focus()`,
signal "changed") reste identique à l'ancienne version.

Comportement désormais :
  1. État par défaut = INDICATEUR : un bouton plat en forme de pastille de
     champ, affichant le contenu actuel (ou un texte "— vide —" en italique
     si rien n'est encore saisi) — un CHAMP/INDICATEUR, pas une ligne de
     code éditable à vif.
  2. Un bouton crayon (✎) à côté (ou un clic direct sur l'indicateur)
     déploie EN PLUS, sous l'indicateur, la vraie zone de saisie
     (GtkSource.View, coloration conservée pour qui a besoin de taper du
     code réel — instruction libre, expression complexe...) avec un bouton
     ✓ "Terminé" pour la replier.
  3. L'indicateur reste à jour EN DIRECT pendant la frappe (aucune
     différence de contenu entre les deux états, seule la présentation
     change) : aucune resynchronisation manuelle nécessaire côté appelant.

Ce widget ne remplace jamais le formulaire structuré (dropdowns/boutons de
`expression_builder.py`, `var_panel.py`) quand celui-ci existe déjà pour le
champ concerné — il reste l'échappatoire texte/code pour tout ce qui n'a
pas encore un formulaire dédié, mais SE PRÉSENTE désormais comme un champ
fermé par défaut, au même titre que les autres."""
from __future__ import annotations
from ...i18n import t
from ...autoclose import installer as _installer_autoclose

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, GObject, GtkSource, Gdk, Pango

from .text_escape import vers_affichage, vers_source
from .syntax_palette import markup, colorier_tampon, poser_markup
from ...parser import resolve_gtksource_language, pick_gtksource_dark_scheme


class NoCodeSyntaxEntry(Gtk.Box):
    """Champ no-code mono-ligne : indicateur+bouton par défaut, code
    (GtkSource.View coloré) déployable à la demande seulement.

    `lang` accepte les mêmes identifiants courts que le reste de l'app
    ("python", "js", "css", "c", "cpp", "html"...) — résolus par
    `resolve_gtksource_language`, avec les mêmes alias que block_card.py.
    """

    __gsignals__ = {
        "changed": (GObject.SignalFlags.RUN_LAST, None, ()),
    }

    def __init__(self, text: str = "", hexpand: bool = False,
                 width_chars: int | None = None,
                 placeholder_text: str | None = None,
                 lang: str = "text", **kwargs):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.add_css_class("nocode-syntax-entry")
        self.set_hexpand(hexpand)

        self._placeholder = placeholder_text
        self._updating = False
        self._editing = False
        self._width_chars = width_chars
        self._lang = lang
        self._hexpand = hexpand

        # ── Tampon + coloration : identique à avant, simplement plus
        # affiché par défaut (RÈGLE D'OR §22 : aucune nouvelle logique de
        # coloration inventée ici). ─────────────────────────────────────
        self.buffer = GtkSource.Buffer()
        language = resolve_gtksource_language(lang)
        if language is not None:
            self.buffer.set_language(language)
        scheme = pick_gtksource_dark_scheme()
        if scheme is not None:
            self.buffer.set_style_scheme(scheme)
        self.buffer.set_highlight_matching_brackets(False)
        colorier_tampon(self.buffer, lang)   # éléments (module, point, méthode, variable...) dans la zone de code déployée
        self.buffer.set_text(vers_affichage(text, lang))
        self.buffer.connect("changed", self._on_buffer_changed)

        # ── Ligne "champ" : indicateur (pastille) + crayon — TOUJOURS
        # visible, c'est elle qui donne son apparence de formulaire au
        # widget. ─────────────────────────────────────────────────────
        field_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        field_row.set_hexpand(hexpand)

        self._indicator = Gtk.Button()
        self._indicator.add_css_class("flat")
        self._indicator.add_css_class("nocode-field-indicator")
        self._indicator.set_hexpand(hexpand)
        self._indicator.set_tooltip_text(t("widgets/nocode/syntax_entry.py:98:42"))
        self._indicator_label = Gtk.Label(xalign=0)
        self._indicator_label.set_wrap(True)
        self._indicator_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        if width_chars:
            self._indicator_label.set_width_chars(min(width_chars, 40))
        self._indicator.set_child(self._indicator_label)
        self._indicator.connect("clicked", self._toggle_edit)
        field_row.append(self._indicator)

        self._edit_btn = Gtk.Button(icon_name="document-edit-symbolic")
        self._edit_btn.add_css_class("flat")
        self._edit_btn.add_css_class("nocode-field-edit-btn")
        self._edit_btn.set_tooltip_text(t("widgets/nocode/syntax_entry.py:110:41"))
        self._edit_btn.connect("clicked", self._toggle_edit)
        field_row.append(self._edit_btn)

        self.append(field_row)

        # ── Zone de code : masquée par défaut, déployée seulement en
        # mode édition. ───────────────────────────────────────────────
        self.view = GtkSource.View(buffer=self.buffer)
        self.view.set_monospace(True)
        self.view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.view.set_show_line_numbers(False)
        self.view.set_highlight_current_line(False)
        self.view.set_auto_indent(False)
        self.view.set_hexpand(hexpand)
        self.view.set_vexpand(False)
        # Hauteur fixée à une seule ligne : se comporte visuellement comme
        # un Gtk.Entry, mais reste un GtkSource.View (coloration active).
        self.view.set_size_request(-1, 30)
        self.view.set_top_margin(2)
        self.view.add_css_class("nocode-syntax-entry-view")
        self.view.add_css_class("code-editor")  # même style que les blocs carte
        if width_chars:
            # Approximation cohérente avec Gtk.Entry(width_chars=...) :
            # largeur ≈ nb caractères × largeur d'un caractère monospace.
            self.view.set_size_request(max(24, width_chars * 8), 30)

        if placeholder_text and not text:
            self.view.set_tooltip_text(placeholder_text)

        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        self.view.add_controller(key_ctrl)
        _installer_autoclose(self.view, lang, entree=False)  # Entrée reste « valider » dans ce champ

        edit_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_height(True)
        scroller.set_hexpand(hexpand)
        scroller.set_child(self.view)
        edit_row.append(scroller)
        done_btn = Gtk.Button(icon_name="object-select-symbolic")
        done_btn.add_css_class("flat")
        done_btn.set_tooltip_text(t("widgets/nocode/syntax_entry.py:150:35"))
        done_btn.connect("clicked", self._toggle_edit)
        edit_row.append(done_btn)

        self._revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN)
        self._revealer.set_reveal_child(False)
        self._revealer.set_child(edit_row)
        self.append(self._revealer)

        self._refresh_indicator()

    # ── Compat Gtk.Entry ──────────────────────────────────────────────
    def get_text(self) -> str:
        start, end = self.buffer.get_bounds()
        return vers_source(self.buffer.get_text(start, end, False), self._lang)

    def set_text(self, text: str):
        self._updating = True
        self.buffer.set_text(vers_affichage(text, self._lang))
        self._updating = False
        self._refresh_indicator()

    def set_tooltip_text(self, text):
        # S'applique à l'indicateur (ce que l'utilisateur voit et survole
        # par défaut) ; la zone de code garde son propre tooltip de
        # placeholder, posé à la construction.
        self._indicator.set_tooltip_text(text)

    def grab_focus(self):
        self._set_editing(True)
        return self.view.grab_focus()

    # ── Interne ───────────────────────────────────────────────────────
    def _on_buffer_changed(self, buf):
        self._refresh_indicator()
        if not self._updating:
            self.emit("changed")

    def _on_key_pressed(self, ctrl, keyval, keycode, state):
        """Entrée/Échap replient le champ (validation implicite) ; Tab ne
        doit jamais insérer de tabulation dans ce qui reste,
        fonctionnellement, un champ mono-ligne."""
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            # Retour à la ligne seulement DANS une chaîne ; dans du code, Entrée valide.
            if self._curseur_dans_chaine():
                return False
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_Escape):
            self._set_editing(False)
            return True
        if keyval in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab):
            return True
        return False

    def _curseur_dans_chaine(self) -> bool:
        """True si le curseur est à l'intérieur d'un littéral de chaîne ('...', "...", `...`)."""
        cur = self.buffer.get_iter_at_mark(self.buffer.get_insert())
        avant = self.buffer.get_text(self.buffer.get_start_iter(), cur, False)
        quotes = "'\"`" if self._lang == "js" else "'\""
        ouvert, i = None, 0
        while i < len(avant):
            c = avant[i]
            if c == "\\" and ouvert:
                i += 1
            elif ouvert is None and c in quotes:
                ouvert = c
            elif c == ouvert:
                ouvert = None
            i += 1
        return ouvert is not None

    def _toggle_edit(self, *_a):
        self._set_editing(not self._editing)

    def _set_editing(self, editing: bool):
        self._editing = editing
        self._revealer.set_reveal_child(editing)
        if editing:
            self.view.grab_focus()

    def _refresh_indicator(self):
        text = self.get_text()
        if text:
            affiche = vers_affichage(text, self._lang)
            balisage = markup(affiche, self._lang)   # chaque élément dans sa couleur ; None = langage sans analyseur
            if balisage is None:
                self._indicator_label._gy_markup = None
                self._indicator_label.set_use_markup(False)   # set_markup l'a peut-être activé : « < » et « & » du code resteraient lus comme du balisage
                self._indicator_label.set_label(affiche)
            else:
                poser_markup(self._indicator_label, lambda a=affiche, l=self._lang: markup(a, l))
            self._indicator.remove_css_class("nocode-field-empty")
        else:
            self._indicator_label._gy_markup = None
            self._indicator_label.set_use_markup(False)
            self._indicator_label.set_label(f"— {self._placeholder or t('widgets/nocode/syntax_entry.py:253:63')} —")
            self._indicator.add_css_class("nocode-field-empty")
