"""Module généré automatiquement depuis widgets.py - Classe BlockEditorView"""
from ..erreurs import signaler_erreur
import os, sys, re, subprocess, threading, shutil, json, zipfile, csv, tempfile, itertools
from pathlib import Path
from datetime import datetime
import gi
from ..i18n import t, tf, t_const
from ..ui_icons import icon_toggle_button, icon_button
from .responsive import h_scroll
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango, GtkSource
from gi.repository import GObject
from ..config import global_log, DEFAULT_CONFIG, VERSION, set_margins, enable_window_controls
from ..async_utils import run_async
from ..parser import (
    parse_blocks, get_gtksource_lang_id,
    resolve_gtksource_language, pick_gtksource_dark_scheme,
)
from ..ai_engine import BlockAIEngine, AIModificationDialog, LlamaSetupDialog, LogAnalyzerDialog, AICmdGeneratorDialog, BusinessProcessDialog, FileAIGeneratorDialog
from ..terminal_tty import NativeTtyTerminal
from ..database import load_config, save_config, memory_record, add_recent_project, get_recent_projects, is_port_in_use, find_free_port, kill_process_on_port, _get_db_path, log_to_file
from .tab_button import TabButton
from ..autoclose import installer as _installer_autoclose
from ..autocomplete import installer as _installer_autocomplete  # popup de suggestions (avant autoclose : Entrée)
from .block_card import BlockCard
from .. import block_expand
from .. import code_guard
from .. import actions_fichier as af
from .c_compiler_dialog import CCompilerDialog
from .file_panel import show_open_with_dialog
from .directory_picker_row import DirectoryPickerRow
from .markdown_preview import MarkdownPreviewView
from .pdf_viewer import PdfViewer, try_import_poppler
from .media_viewer import MediaViewer, MEDIA_EXTS
from .c_danger_scanner import CDangerScanner, CDangerHit
from .nocode.syntax_palette import colorier_tampon
from .nocode.signaleur_longueur import nb_lignes, pastille, signaler

# Image / vidéo / son : widgets/media_viewer.py (OpenCV, MoviePy + FFmpeg, PyDub + sounddevice), ni WebKit ni GStreamer.
# Le PDF passe par Poppler (widgets/pdf_viewer.py).

#  WIDGETS
# ═══════════════════════════════════════════════════════════════════════
TYPE_ICONS = {"import": "📦", "class": "🏛", "class_part": "🏛", "function": "⚡", "separator": "─", "comment": "💬", "other": "▪", "template": "🌐", "template_part": "🌐", "django_block": "🧩", "style": "🎨", "style_rule": "🎨", "script": "⚙️", "script_block": "⚡", "c_block": "⚙️", "logic_block": "🔁", "css_file": "🎨", "html_file": "🌐", "html_tag": "🏷️", "html_tag_open": "🏷️", "html_tag_close": "🏷️", "text": "📝", "django_tag": "🔖", "django_variable": "🔤", "css_selector": "🎨", "css_at_media": "🎨", "css_at_keyframes": "🎨", "css_variable": "🎨", "css_property": "🎨"}

# ── Spécifications du dialogue « Ajouter un bloc » ──────────────────────
# Une entrée = (libellé affiché dans le menu déroulant, clé de type interne,
# texte d'exemple affiché dans le champ « Nom »). La clé de type interne est
# volontairement alignée sur les valeurs "type" produites par
# parser.parse_blocks() pour CHAQUE langage (voir parser.py) : un bloc ajouté
# à la main est ainsi indiscernable d'un bloc détecté dans du code réel —
# mêmes icônes (TYPE_ICONS/block_card.TYPE_ICONS), même résolution no-code
# (widgets/nocode/registry.py), même sous-découpage à la relecture du
# fichier. Ces listes sont volontairement exhaustives par TYPE DE FICHIER
# (et non plus un unique jeu générique Fonction/Classe/Commentaire/Vide) :
# un projet Django mélange Python, HTML/DTL, CSS, JS et parfois du C, et
# chaque langage a ses propres briques de base.
_PY_BLOCK_SPECS = [
    ("Fonction (def)", "function", "nouvelle_fonction"),
    ("Classe (class)", "class", "NouvelleClasse"),
    ("Import", "import", "nom_du_module (ex: os, sys)"),
    ("Boucle / condition (if, for, while, try)", "logic_block", "condition (ex: x > 0)"),
    (t("ui3.096"), "separator", "titre de section"),
    ("Commentaire (#)", "comment", "texte du commentaire"),
    ("Vide", "other", "texte libre"),
]
_JS_BLOCK_SPECS = [
    ("Fonction (function)", "function", "nomFonction"),
    ("Classe (class)", "class", "NouvelleClasse"),
    ("Import", "import", "nom_du_module"),
    ("Export", "export", t("ui3.097")),
    ("Commentaire (//)", "comment", "texte du commentaire"),
    ("Vide", "other", "texte libre"),
]
_C_BLOCK_SPECS = [
    ("Fonction", "function", "nom_fonction"),
    ("Struct / Classe / Enum / Union", "class", "NomStruct"),
    ("Include (#include)", "include", "fichier.h"),
    ("Macro (#define)", "define", "NOM_MACRO valeur"),
    ("Commentaire (//)", "comment", "texte du commentaire"),
    ("Vide", "other", "texte libre"),
]
_HTML_BLOCK_SPECS = [
    ("Balise HTML (div, section, p, img...)", "html_tag", "div"),
    ("Bloc Django/Jinja ({% block %})", "django_block", "content"),
    ("Balise <style> (CSS)", "style", ""),
    ("Balise <script> (JS)", "script", ""),
    (t("ui3.098"), "django_tag", "if condition"),
    ("Variable Django ({{ variable }})", "django_variable", "variable"),
    ("Commentaire (<!-- -->)", "comment", "texte du commentaire"),
    ("Vide", "other", "texte libre"),
]
_CSS_BLOCK_SPECS = [
    (t("ui3.099"), "css_selector", ".ma-classe"),
    (t("ui3.100"), "css_at", "media (max-width: 768px)"),
    ("Variable CSS (--nom)", "css_variable", "--ma-variable"),
    (t("ui3.101"), "css_property", "color"),
    ("Commentaire (/* */)", "comment", "texte du commentaire"),
    ("Vide", "other", "texte libre"),
]
_SHELL_BLOCK_SPECS = [
    ("Fonction", "function", "nom_fonction"),
    ("Condition (if/for/while/case)", "logic_block", "condition"),
    ("Commentaire (#)", "comment", "texte du commentaire"),
    ("Vide", "other", "texte libre"),
]
_DEFAULT_BLOCK_SPECS = [
    ("Fonction (def)", "function", "nouvelle_fonction"),
    ("Classe (class)", "class", "NouvelleClasse"),
    ("Commentaire", "comment", "texte du commentaire"),
    ("Vide", "other", "texte libre"),
]


def _block_specs_for_ext(ext: str) -> list:
    """Choisit la liste de blocs disponibles selon l'extension du fichier
    ouvert — c'est CE choix qui manquait : avant, le menu « Ajouter un
    bloc » proposait toujours le même jeu réduit (Fonction/Classe/
    Commentaire/Vide) quel que soit le type de fichier, alors qu'un projet
    Django complet mélange .py, .html/.jinja, .css et .js (et parfois du
    C)."""
    if ext in ('py', 'pyw', 'pyi', 'rb', 'lua'):
        return _PY_BLOCK_SPECS
    if ext in ('js', 'jsx', 'ts', 'tsx', 'mjs', 'cjs'):
        return _JS_BLOCK_SPECS
    if ext in ('c', 'cpp', 'cc', 'cxx', 'h', 'hpp', 'hxx', 'm', 'mm', 'rs', 'go', 'java', 'kt'):
        return _C_BLOCK_SPECS
    if ext in ('html', 'htm', 'jinja', 'jinja2', 'xhtml', 'django', 'twig'):
        return _HTML_BLOCK_SPECS
    if ext in ('css', 'scss', 'sass', 'less'):
        return _CSS_BLOCK_SPECS
    if ext in ('sh', 'bash', 'zsh', 'fish'):
        return _SHELL_BLOCK_SPECS
    return _DEFAULT_BLOCK_SPECS


class BlockEditorView(Gtk.Box):
    def __init__(self, toast_cb, run_file_cb, get_config_cb=None, ai_engine=None, status_update_cb=None, refresh_explorer_cb=None, get_project_root_cb=None,
                 event_cb=None, deeper_ctx_cb=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.toast_cb, self.run_file_cb, self._get_config_cb = toast_cb, run_file_cb, get_config_cb
        self.status_update_cb = status_update_cb
        self.refresh_explorer_cb = refresh_explorer_cb
        self.get_project_root_cb = get_project_root_cb
        # Callback optionnel event_cb(type, data) — vers app.event_bus.emit,
        # pour notifier les plugins abonnés (poll/webhook) des sauvegardes
        # et changements d'onglet. None => comportement inchangé.
        self.event_cb = event_cb
        # Mode Deeper (éditeur intégré) : callback(label, code) « Utiliser comme contexte » ; None = éditeur normal.
        self._deeper_ctx_cb = deeper_ctx_cb
        _dm = deeper_ctx_cb is not None
        self.ai_engine = ai_engine
        self.current_file, self.blocks, self._cards, self.css_file, self.file_ext = None, [], [], None, "py"
        self.undo_stack, self.redo_stack, self.max_history = [], [], 20
        # Extension de blocs longs en sous-blocs (présentation seule, voir block_expand.py) :
        # origines des groupes étendus {gid: bloc d'origine}, compteur de gid, ids des premiers sous-blocs de chaque groupe.
        self._xorigins, self._xcount, self._xfirst_ids = {}, itertools.count(1), set()
        self._modified = False
        self._multi_selected = []  # blocs en sélection multiple (Ctrl+clic header, mode multi-bloc Deeper)
        self._mono_mode = False  # mode vue fichier entier (un seul éditeur)
        self._compact_mode = False  # mode Compact : blocs stricts (balises pour HTML, sans fusion/regroupement)
        self._selected_card = None  # bloc actuellement sélectionné
        # Affichage des blocs PAR LOTS (comme les clés d'un éditeur JSON) : on montre ce que la zone peut contenir, sans barre de défilement.
        self._page_start, self._page_end = 0, 0   # lot courant : indices [début, fin[ dans la liste à plat des blocs
        self._page_stack = []                    # débuts des lots déjà parcourus (retour exact avec « précédent »)
        self._search_all = False                 # recherche active : tous les blocs sont rendus (filtrés), sans lots
        self._pager_needed = False
        self._fit_h = -1                         # hauteur de zone utilisée au dernier ajustement des lots
        self._refit_id = None

        # Tab bar
        self.tab_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        self.tab_bar.add_css_class("tab-bar")
        self.tab_bar.set_margin_start(8)
        self.tab_bar.set_margin_top(4)
        self.open_tabs = {}
        self.active_tab_path = None
        self._left_tab = None  # onglet quitté par une ouverture de fichier en cours (rétabli si le fichier ne s'ouvre pas ici)
        self._tab_contexts = {}  # {file_path: contexte d'exécution complet de l'onglet} — jamais pour un viewer PDF/média
        tab_key_ctrl = Gtk.EventControllerKey()
        tab_key_ctrl.connect("key-pressed", self._on_tab_key_pressed)
        self.tab_bar.add_controller(tab_key_ctrl)
        self.tab_bar.set_focusable(True)
        self.append(self.tab_bar)
        
        # File label with breadcrumb + bouton masquer/réafficher la barre de
        # recherche et les boutons d'action (25/09/2026, demande explicite :
        # trop encombrant, donner plus d'espace aux blocs eux-mêmes) — le
        # bouton reste dans cette rangée-ci, jamais masquée, pour toujours
        # pouvoir réafficher le reste (voir _on_toggle_toolbar_rows).
        file_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.file_label = Gtk.Label(label=t("widgets/block_editor_view.py:58:43"))
        self.file_label.add_css_class("editor-file-label")
        self.file_label.set_xalign(0)
        self.file_label.set_hexpand(True)
        set_margins(self.file_label, 12)
        file_header.append(self.file_label)
        self.btn_toggle_toolbar_rows = Gtk.ToggleButton(icon_name="pan-up-symbolic")
        self.btn_toggle_toolbar_rows.set_tooltip_text(
            t("widgets/block_editor_view.py:g:182:12"))
        self.btn_toggle_toolbar_rows.add_css_class("toolbar-btn")
        self.btn_toggle_toolbar_rows.connect("toggled", self._on_toggle_toolbar_rows)
        set_margins(self.btn_toggle_toolbar_rows, 8)
        file_header.append(self.btn_toggle_toolbar_rows)
        self.append(file_header)
        self.append(Gtk.Separator())
        
        # Toolbar
        self._build_toolbar()

        # §zone d'action principale (barre de recherche + boutons d'action)
        # masquée par défaut : on active le bouton masquer/réafficher après
        # construction de la barre (le handler _on_toggle_toolbar_rows a
        # besoin de self._toolbar_rows). Le bouton reste visible pour la
        # réafficher.
        self.btn_toggle_toolbar_rows.set_active(True)
        
        # Blocks area
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_vexpand(True)
        self.scroll.set_hexpand(True)
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.blocks_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(self.blocks_box, 16)
        self.scroll.set_child(self.blocks_box)
        blocks_key_ctrl = Gtk.EventControllerKey()
        blocks_key_ctrl.connect("key-pressed", self._on_blocks_key_pressed)
        self.scroll.add_controller(blocks_key_ctrl)
        self.scroll.set_focusable(True)
        self.append(self.scroll)

        # ── Barre des lots de blocs : ‹ précédent · « 9–16 sur 40 » · suivant › (visible seulement s'il y a plusieurs lots) ──
        self._pager = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.CENTER, visible=False)
        set_margins(self._pager, 4)
        self.btn_page_prev = Gtk.Button(icon_name="go-previous-symbolic", css_classes=["flat"])
        self.btn_page_prev.set_tooltip_text(t("widgets/block_editor_view.py:lots:precedent"))
        self.btn_page_prev.connect("clicked", lambda *_: self._page_prev())
        self.lbl_page = Gtk.Label(label="")
        self.lbl_page.add_css_class("dim-label")
        self.btn_page_next = Gtk.Button(icon_name="go-next-symbolic", css_classes=["flat"])
        self.btn_page_next.set_tooltip_text(t("widgets/block_editor_view.py:lots:suivant"))
        self.btn_page_next.connect("clicked", lambda *_: self._page_next())
        for _w in (self.btn_page_prev, self.lbl_page, self.btn_page_next):
            self._pager.append(_w)
        self.insert_child_after(self._pager, self.scroll)
        # La barre suit la visibilité de la zone des blocs (mono, aperçu, viewers la masquent déjà).
        self.scroll.connect("notify::visible", lambda *_: self._pager.set_visible(self._pager_needed and self.scroll.get_visible()))
        # Taille de la zone changée (fenêtre, rangées masquées) : on réajuste le nombre de blocs par lot.
        self.scroll.get_vadjustment().connect("notify::page-size", self._on_blocks_viewport_resized)

        # ── Bandeau avertissement C/C++ (patterns dangereux) ─────────────────
        # Adw.Banner : visible seulement quand des patterns sont détectés à
        # l'ouverture d'un fichier C/C++. Ne bloque pas l'édition.
        self._c_danger_scanner = CDangerScanner()
        self._c_danger_banner = Adw.Banner(title="", button_label=t("widgets/block_editor_view.py:r:219:66"), revealed=False)
        self._c_danger_banner.connect("button-clicked", self._on_c_danger_details)
        self._c_danger_hits: list[CDangerHit] = []
        self.append(self._c_danger_banner)

    def _build_toolbar(self):
        _dm = self._deeper_ctx_cb is not None  # mode Deeper : variable locale, recalculée ici (celle de __init__ n'existe pas dans cette méthode)
        # Conteneur des deux rangées (recherche + actions) : seul ce qui est
        # ajouté ICI (self._toolbar_rows.append) est masqué/réaffiché par
        # self.btn_toggle_toolbar_rows — _mono_search_bar reste géré à part
        # (déjà masquée par défaut, visible seulement en mode mono).
        self._toolbar_rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        # ── Rangée recherche : à part, en haut, pleine largeur ────────────
        # (avant : Gtk.Entry noyé au milieu de tous les boutons icône de la
        # rangée d'actions ci-dessous — trop petite, on la prenait pour un
        # bouton. Sa propre rangée, décalée au-dessus, lui rend sa taille
        # naturelle (hexpand du début à la fin de la largeur disponible).)
        search_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(search_row, 8)
        search_row.append(Gtk.Label(label=t("widgets/block_editor_view.py:85:36"), css_classes=["toolbar-label"]))
        # Statistiques des blocs (nombre total + répartition par type, ex. « function 12 · class 3 · other 5 ») :
        # créées ici mais placées dans leur propre ligne, APRÈS la rangée de boutons et HORS de _toolbar_rows
        # (voir plus bas) — dans la rangée de recherche, masquée par défaut, elles restaient invisibles.
        self.lbl_count = Gtk.Label(label="0")
        self.lbl_count.add_css_class("block-count-badge")
        self.dot_fichier = pastille()   # point rouge : fichier de plus de 1000 lignes (signal seulement)
        self.lbl_lignes = Gtk.Label(label="")   # nombre de lignes du fichier entier, à côté du nombre de blocs
        self.lbl_lignes.add_css_class("block-types-label")
        self.lbl_lignes.set_tooltip_text(t("widgets/block_editor_view.py:stats:lignes_tip"))
        self.lbl_types = Gtk.Label(label="")
        self.lbl_types.add_css_class("block-types-label")
        self.lbl_types.set_ellipsize(Pango.EllipsizeMode.END)
        self.lbl_types.set_xalign(0)
        self.lbl_types.set_hexpand(True)
        self.block_search_entry = Gtk.Entry()
        self.block_search_entry.set_placeholder_text(t("widgets/block_editor_view.py:90:54"))
        self.block_search_entry.set_hexpand(True)
        self.block_search_entry.connect("changed", self._on_block_search_changed_debounced)
        self._block_search_debounce_id = None
        search_row.append(self.block_search_entry)
        self._toolbar_rows.append(search_row)
        self._toolbar_rows.append(Gtk.Separator())

        # ── Rangée actions : tous les boutons icône ────────────────────
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(bar, 8)
        btn_compiler = Gtk.Button(icon_name="list-add-symbolic")
        btn_compiler.set_tooltip_text(t("widgets/block_editor_view.py:96:39"))
        btn_compiler.add_css_class("ctrl-btn-warn")
        btn_compiler.connect("clicked", self._open_c_compiler)
        bar.append(btn_compiler)
        self.btn_compiler = btn_compiler
        # Compiler le .py ouvert (.so / binaire) : bouton icône + texte, visible tant qu'un fichier .py est ouvert
        _cb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        _cb.append(Gtk.Image.new_from_icon_name("applications-engineering-symbolic"))
        self._lbl_compile_py = Gtk.Label(label=t("widgets/block_compile_options.py:opt:bouton"))
        _cb.append(self._lbl_compile_py)
        self.btn_compile_py = Gtk.Button(child=_cb)
        self.btn_compile_py.set_tooltip_text(t("widgets/block_compile_options.py:opt:bouton_tip"))
        self.btn_compile_py.add_css_class("ctrl-btn-warn")
        self.btn_compile_py.connect("clicked", self._on_compile_py_clicked)
        self.btn_compile_py.set_visible(False)
        bar.append(self.btn_compile_py)
        # Bouton "Compacté" : bascule le fichier ouvert en découpage strict
        # (une balise = un bloc pour le HTML/template ; pour les autres
        # langages, classes/structures sont déjà des blocs plats, donc le
        # rendu ne change pas). Ignore les règles de regroupement/fusion
        # du parseur "intelligent" habituel.
        self.btn_compact = Gtk.ToggleButton(icon_name="view-restore-symbolic")
        self.btn_compact.set_tooltip_text(
            t("widgets/block_editor_view.py:230:12")
        )
        self.btn_compact.add_css_class("toolbar-btn")
        self.btn_compact.connect("toggled", self._toggle_compact_mode)
        bar.append(self.btn_compact)
        btn_add = Gtk.Button(icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/block_editor_view.py:115:34"))
        btn_add.add_css_class("ctrl-btn-start")
        btn_add.connect("clicked", self._add_block_dialog)
        bar.append(btn_add)
        # Bouton Deeper : reprend les blocs Ctrl+cliqués comme contexte s'il y
        # en a (mode remplacement, comme avant) ; sans sélection, s'ouvre sans
        # contexte (conversation vierge) et « ramener » crée alors un ou
        # plusieurs NOUVEAUX blocs au point d'insertion courant au lieu
        # d'écraser quoi que ce soit — voir _on_deeper_multi_back.
        if not _dm:
            btn_deeper = icon_button("deeper")
            btn_deeper.set_tooltip_text(t("widgets/block_editor_view.py:deeper_new"))
            btn_deeper.connect("clicked", self._open_deeper_multi)
            bar.append(btn_deeper)
        for icon_name, tooltip, cb in [
            ("edit-undo-symbolic",  "Annuler (Ctrl+Z)",        self._undo),
            ("edit-redo-symbolic",  t("ui2.056"), self._redo),
            ("pan-down-symbolic",   t("ui2.057"),         self._expand_all),
            ("pan-up-symbolic",     t("ui2.058"),            self._collapse_all),
        ][:2 if _dm else 4]:
            btn = Gtk.Button(icon_name=icon_name)
            btn.set_tooltip_text(tooltip)
            btn.add_css_class("toolbar-btn")
            btn.connect("clicked", cb)
            bar.append(btn)
        btn_run = Gtk.Button(icon_name="media-playback-start-symbolic")
        btn_run.set_tooltip_text(t("widgets/block_editor_view.py:131:34"))
        btn_run.add_css_class("ctrl-btn-start")
        btn_run.connect("clicked", lambda *_: self._run_current_file())
        if not _dm:
            bar.append(btn_run)
        self.btn_css = Gtk.Button(icon_name="insert-link-symbolic")
        self.btn_css.set_tooltip_text(t("widgets/block_editor_view.py:136:39"))
        self.btn_css.add_css_class("toolbar-btn")
        self.btn_css.set_visible(False)
        self.btn_css.connect("clicked", self._open_linked_css)
        bar.append(self.btn_css)
        # Bouton aperçu Markdown façon GitHub (visible uniquement pour les .md)
        self.btn_md_preview = icon_toggle_button(
            "preview_toggle", css_classes=["toolbar-btn"],
            tooltip_override=t("widgets/block_editor_view.py:g:319:29"))
        self.btn_md_preview.set_visible(False)
        self.btn_md_preview.connect("toggled", self._toggle_md_preview)
        bar.append(self.btn_md_preview)
        # Bouton No Code Markdown : ouvre TOUT le .md courant dans le constructeur
        # README (sections éditables, aperçu, enregistrement) — absent du mode Deeper.
        self.btn_md_nocode = icon_button("md_open_nocode", css_classes=["toolbar-btn"])
        self.btn_md_nocode.set_visible(False)
        self.btn_md_nocode.connect("clicked", self._open_md_nocode)
        if not _dm:
            bar.append(self.btn_md_nocode)
        # Deux boutons « fichier entier » (actions_fichier.py) : tout le fichier dans l'éditeur no-code (modèles, code) ; fichier Python -> notebook,
        # un bloc = une cellule. Visibles selon le type du fichier ouvert (_maj_boutons_fichier).
        self.btn_file_nocode = icon_button("fichier_nocode", css_classes=["toolbar-btn"])
        self.btn_file_nocode.set_visible(False)
        self.btn_file_nocode.connect("clicked", self._open_file_nocode)
        self.btn_py_notebook = icon_button("py_notebook", css_classes=["toolbar-btn"])
        self.btn_py_notebook.set_visible(False)
        self.btn_py_notebook.connect("clicked", self._open_py_notebook)
        if not _dm:
            bar.append(self.btn_file_nocode)
            bar.append(self.btn_py_notebook)
        # Bouton fichier indépendant : ouvre n'importe quel fichier du système
        # (hors du projet courant) directement dans l'éditeur de blocs, sans
        # passer par l'explorateur de projet (qui ne liste que project_root).
        btn_open_external = Gtk.Button(icon_name="folder-open-symbolic")
        btn_open_external.set_tooltip_text(t("widgets/block_editor_view.py:275:44"))
        btn_open_external.add_css_class("toolbar-btn")
        btn_open_external.connect("clicked", self._open_external_file)
        if not _dm:
            bar.append(btn_open_external)
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/block_editor_view.py:142:35"))
        btn_save.add_css_class("save-file-btn")
        btn_save.connect("clicked", self._save_file)
        if not _dm:
            bar.append(btn_save)
        btn_save_as = Gtk.Button(icon_name="document-save-as-symbolic")
        btn_save_as.set_tooltip_text(t("widgets/block_editor_view.py:287:38"))
        btn_save_as.add_css_class("toolbar-btn")
        btn_save_as.connect("clicked", self._save_file_as)
        if not _dm:
            bar.append(btn_save_as)
        # Bouton génération IA fichier entier
        btn_file_ai = Gtk.Button(icon_name="list-add-symbolic")
        btn_file_ai.set_tooltip_text(t("widgets/block_editor_view.py:148:38"))
        btn_file_ai.add_css_class("ctrl-btn-warn")
        btn_file_ai.connect("clicked", self._open_file_ai_generator)
        bar.append(btn_file_ai)
        # Bouton mode mono (fichier entier dans un seul éditeur)
        self.btn_mono = Gtk.ToggleButton(icon_name="text-x-generic-symbolic")
        self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:154:40"))
        self.btn_mono.add_css_class("toolbar-btn")
        self.btn_mono.connect("toggled", self._toggle_mono_mode)
        bar.append(self.btn_mono)
        # Toggle recherche mono (visible seulement en mode mono)
        self.btn_mono_search = Gtk.ToggleButton(icon_name="edit-find-symbolic")
        self.btn_mono_search.set_tooltip_text(t("widgets/block_editor_view.py:160:47"))
        self.btn_mono_search.add_css_class("toolbar-btn")
        self.btn_mono_search.set_visible(False)
        self.btn_mono_search.connect("toggled", self._on_mono_search_toggle)
        bar.append(self.btn_mono_search)
        from ..config import fix_stuck_hover
        fix_stuck_hover(bar)
        self._actions_bar = bar  # point d'accroche pour add_toolbar_button (ex. aperçu de l'édition en direct)
        self._toolbar_rows.append(h_scroll(bar))  # défile au lieu d'imposer sa largeur (portrait)
        self._toolbar_rows.append(Gtk.Separator())
        self.append(self._toolbar_rows)

        # ── Ligne de statistiques : toujours visible, juste après les boutons ──
        stats_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(stats_row, 6)
        stats_row.append(self.lbl_count)
        stats_row.append(self.dot_fichier)
        stats_row.append(self.lbl_lignes)
        stats_row.append(self.lbl_types)
        self._stats_row = stats_row
        self.append(stats_row)
        self.append(Gtk.Separator())

        # ── Barre de recherche mode mono (masquée par défaut) ───────────
        self._mono_search_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(self._mono_search_bar, 4)

        self._mono_search_entry = Gtk.SearchEntry()
        self._mono_search_entry.set_placeholder_text(t("widgets/block_editor_view.py:173:54"))
        self._mono_search_entry.set_hexpand(True)
        self._mono_search_entry.connect("search-changed", self._mono_search_changed)
        self._mono_search_entry.connect("activate", self._mono_search_next)
        self._mono_search_bar.append(self._mono_search_entry)

        self._mono_search_lbl = Gtk.Label(label="")
        self._mono_search_lbl.add_css_class("dim-label")
        self._mono_search_bar.append(self._mono_search_lbl)

        for icon_name, tip, cb in [
            ("go-up-symbolic",   t("widgets/block_editor_view.py:v:414:33"), self._mono_search_prev),
            ("go-down-symbolic", "Occurrence suivante",   self._mono_search_next),
        ]:
            b = Gtk.Button(icon_name=icon_name)
            b.set_tooltip_text(tip)
            b.add_css_class("toolbar-btn")
            b.connect("clicked", cb)
            self._mono_search_bar.append(b)

        btn_cs = Gtk.ToggleButton(icon_name="font-x-generic-symbolic")
        btn_cs.set_tooltip_text(t("widgets/block_editor_view.py:194:33"))
        btn_cs.add_css_class("toolbar-btn")
        btn_cs.connect("toggled", self._mono_search_toggle_case)
        self._mono_btn_case = btn_cs
        self._mono_search_bar.append(btn_cs)

        btn_rx = Gtk.ToggleButton(icon_name="edit-find-replace-symbolic")
        btn_rx.set_tooltip_text(t("widgets/block_editor_view.py:201:33"))
        btn_rx.add_css_class("toolbar-btn")
        btn_rx.connect("toggled", self._mono_search_toggle_regex)
        self._mono_btn_regex = btn_rx
        self._mono_search_bar.append(btn_rx)

        btn_close = Gtk.Button(icon_name="window-close-symbolic")
        btn_close.set_tooltip_text(t("widgets/block_editor_view.py:208:36"))
        btn_close.add_css_class("toolbar-btn")
        btn_close.connect("clicked", self._on_mono_search_close)
        self._mono_search_bar.append(btn_close)

        self._mono_search_bar.set_visible(False)
        self.append(self._mono_search_bar)

    def add_toolbar_button(self, btn):
        """Ajoute un bouton à la fin de la rangée d'actions (avec les autres, donc
        masqué/réaffiché avec elle) — évite à un hôte de payer une rangée à part."""
        self._actions_bar.append(btn)

    def deplacer_barre_vers(self, panneau):
        """Place la recherche et les boutons en haut de la sidebar ; les boutons passent à la ligne selon la largeur."""
        bar = self._actions_bar
        flux = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=False, min_children_per_line=1,
                           max_children_per_line=30, row_spacing=4, column_spacing=4)
        set_margins(flux, 8)
        while (b := bar.get_first_child()) is not None:
            bar.remove(b)
            flux.append(b)
            # un bouton masqué ne laisse pas de case vide
            b.bind_property("visible", b.get_parent(), "visible", GObject.BindingFlags.SYNC_CREATE)
        ancien = bar.get_ancestor(Gtk.ScrolledWindow)   # la rangée défilante d'origine, désormais vide
        self._toolbar_rows.insert_child_after(flux, ancien)
        self._toolbar_rows.remove(ancien)
        self._actions_bar = flux
        ligne = self._toolbar_rows.get_first_child()     # rangée recherche : libellé au-dessus du champ
        ligne.set_orientation(Gtk.Orientation.VERTICAL)
        self.remove(self._toolbar_rows)
        panneau.prepend(self._toolbar_rows)
        panneau.prepend(self._rangee_repli_et_stats())   # rangée jamais masquée : elle permet de tout réafficher
        self.btn_toggle_toolbar_rows.set_active(False)   # boutons visibles dès l'ouverture

    def _rangee_repli_et_stats(self):
        """Sidebar : le bouton masquer/afficher et le bouton des statistiques (bulle). L'éditeur garde toute la place."""
        rangee = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        set_margins(rangee, 8)
        repli = self.btn_toggle_toolbar_rows
        repli.get_parent().remove(repli)
        set_margins(repli, 0)
        rangee.append(repli)

        stats = self._stats_row
        separateur = stats.get_next_sibling()
        if isinstance(separateur, Gtk.Separator):
            self.remove(separateur)
        self.remove(stats)
        stats.set_orientation(Gtk.Orientation.VERTICAL)
        for enfant in (self.lbl_count, self.dot_fichier):
            enfant.set_halign(Gtk.Align.START)
        self.lbl_types.set_ellipsize(Pango.EllipsizeMode.NONE)
        bulle = Gtk.Popover(child=stats)
        self.btn_stats = Gtk.MenuButton(icon_name="x-office-spreadsheet-symbolic", popover=bulle)
        self.btn_stats.set_tooltip_text(t("widgets/block_editor_view.py:stats:titre"))
        self.btn_stats.add_css_class("toolbar-btn")
        rangee.append(self.btn_stats)
        self._stats_en_bulle = True
        self._refresh_type_breakdown()
        return rangee

    def _on_toggle_toolbar_rows(self, btn):
        """Masque/réaffiche la rangée recherche + la rangée boutons d'un
        coup (25/09/2026, demande explicite) — donne tout l'espace libéré
        aux blocs eux-mêmes ; le bouton lui-même reste toujours visible
        (rangée file_header jamais masquée) pour pouvoir tout réafficher."""
        hidden = btn.get_active()
        self._toolbar_rows.set_visible(not hidden)
        btn.set_icon_name("pan-down-symbolic" if hidden else "pan-up-symbolic")
        btn.set_tooltip_text(
            t("widgets/block_editor_view.py:g:442:12") if hidden
            else t("widgets/block_editor_view.py:g:443:17"))

    # ── GÉNÉRATION FICHIER ENTIER VIA IA ─────────────────────────────
    def _open_file_ai_generator(self, *_):
        """Ouvre le dialogue de génération IA pour le fichier entier.
        L'IA reçoit le contenu actuel, génère le fichier complet, et
        le callback on_apply reparse + remplace les blocs existants."""
        if not self.ai_engine:
            self.toast_cb(t("widgets/block_editor_view.py:370:27"))
            return

        # Assemble le contenu actuel depuis les blocs (comme _enter_mono_mode)
        current_content = "".join(b["code"] for b in self.blocks)
        file_path = str(self.current_file) if self.current_file else None

        def _on_apply(new_content: str):
            """Reparse le fichier généré et remplace les blocs dans l'éditeur.

            parse_blocks() (regex sur tout le contenu) déporté sur un thread
            d'arrière-plan via async_utils.run_async plutôt qu'un
            threading.Thread + GLib.idle_add manuel — même mécanisme que
            load_file() plus bas dans ce fichier (§4 : ne jamais dupliquer
            un mécanisme déjà généralisé)."""
            self.toast_cb(t("widgets/block_editor_view.py:385:27"))
            current_file_str = str(self.current_file) if self.current_file else ""

            def _work():
                return parse_blocks(new_content, current_file_str)

            def _on_done(new_blocks):
                self.blocks = new_blocks
                self._push_state()
                self._modified = True
                self._render_blocks()
                # Si le mode mono est actif, on met aussi à jour son buffer
                if self._mono_mode and hasattr(self, '_mono_buf'):
                    self._mono_set_text(new_content)
                self.toast_cb(tf("widgets/block_editor_view.py:400:32", len(new_blocks)))

            def _on_error(exc):
                global_log(tf("widgets/block_editor_view.py:log:506:27", exc))
                self.toast_cb(tf("widgets/block_editor_view.py:404:32", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        root = self.get_root()
        log_cb = (lambda msg: self.toast_cb(msg))
        dialog = FileAIGeneratorDialog(
            root,
            self.ai_engine,
            log_cb,
            current_file_path=file_path,
            current_content=current_content,
            on_apply=_on_apply,
        )
        dialog.present()

    # ── MODE MULTI-BLOC (Deeper, plusieurs blocs sélectionnés d'un coup) ──
    def _on_block_multi_toggle(self, card):
        """Ctrl+clic sur un header : ajoute/retire ce bloc de la sélection multiple."""
        if card.block in self._multi_selected:
            self._multi_selected.remove(card.block)
            card.set_multi_selected(False)
        else:
            self._multi_selected.append(card.block)
            card.set_multi_selected(True)
        n = len(self._multi_selected)
        # btn_deeper_multi supprimé — sélection multiple encore trackée pour _open_deeper_multi

    def _open_deeper_multi(self, *_):
        """Ouvre UN Deeper pour tous les blocs Ctrl+cliqués (mode multi de Deeper)."""
        from .deeper import open_deeper
        blocks = list(self._multi_selected)
        context = [(f"Bloc {b['name']} ({b['type']})", b["code"]) for b in blocks]
        open_deeper(self.get_root(), context, lambda texts: self._on_deeper_multi_back(blocks, texts),
                    self.ai_engine, multi=True)

    def _on_deeper_multi_back(self, blocks, texts):
        """Réception Deeper : les premiers textes capturés, dans l'ordre, remplacent le
        code des blocs Ctrl+cliqués à la même position (même nettoyage qu'une réponse
        IA locale) — comportement historique inchangé quand il y avait une sélection.
        S'il y a PLUS de textes que de blocs sélectionnés (notamment le cas « sans
        contexte » : aucun bloc sélectionné, donc `blocks` est vide et tous les textes
        sont dans ce cas) — au lieu de les perdre silencieusement (ancien bug), chacun
        est reparsé et inséré comme un NOUVEAU bloc au point d'insertion courant si un
        fichier est ouvert, ou sert à créer un NOUVEAU fichier (Enregistrer sous) sinon."""
        n = 0
        for block, new_code in zip(blocks, texts):
            code = self.ai_engine._clean_code_output(new_code, "") if self.ai_engine else ""
            block["code"] = new_code if not code or code.startswith(t("ui3.fmt")) else code
            n += 1
        if n:
            self._push_state()
            self._modified = True
            self._render_blocks()
            self.toast_cb(tf("widgets/block_editor_view.py:463:28", n))

        leftover = texts[len(blocks):]
        if leftover:
            self._route_leftover_deeper_texts(leftover)
        self._multi_selected = []

    # ── Destination du texte ramené « sans bloc cible précis » ────────────
    # §correctif (demande dictée) : avant, un texte ramené sans Ctrl+clic
    # préalable finissait TOUJOURS soit dans un nouveau fichier (aucun
    # fichier ouvert), soit en nouveaux blocs ajoutés au fichier ouvert —
    # aucun moyen de viser un fichier du projet déjà existant (autre que
    # celui ouvert) ni un bloc déjà existant (sans passer par un Ctrl+clic
    # fait AVANT d'ouvrir Deeper). Un choix explicite de destination est
    # maintenant proposé à chaque fois, sans rien décider à la place de
    # l'utilisateur ni deviner un nom de fichier/bloc.
    def _route_leftover_deeper_texts(self, leftover):
        """leftover : texte(s) ramené(s) de Deeper sans bloc cible (pas de
        Ctrl+clic, ou plus de textes que de blocs sélectionnés). Demande la
        destination réelle avant toute écriture."""
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/block_editor_view.py:g:561:20"),
            body=tf("widgets/block_editor_view.py:g:562:17", len(leftover)),
        )
        if self.current_file is not None:
            if self.blocks:
                dlg.add_response("existing_block", t("widgets/block_editor_view.py:g:566:51"))
            dlg.add_response("insert_open", t("widgets/block_editor_view.py:g:567:44"))
        dlg.add_response("existing_file", t("widgets/block_editor_view.py:g:568:42"))
        dlg.add_response("new_file", t("widgets/block_editor_view.py:g:569:37"))
        dlg.add_response("__cancel__", t("widgets/block_editor_view.py:g:570:39"))
        dlg.set_close_response("__cancel__")
        dlg.set_default_response("insert_open" if self.current_file is not None else "new_file")

        def _on_resp(d, response):
            d.close()
            if response == "existing_block":
                self._leftover_to_existing_block(leftover)
            elif response == "insert_open":
                self._leftover_insert_in_open_file(leftover)
            elif response == "existing_file":
                self._leftover_to_existing_file(leftover)
            elif response == "new_file":
                self._leftover_to_new_file(leftover)

        dlg.connect("response", _on_resp)
        dlg.present()

    def _leftover_to_new_file(self, leftover):
        """Aucun fichier ouvert (ou choisi explicitement) : le contenu ramené
        devient un fichier tout neuf, l'utilisateur choisit où l'enregistrer
        (jamais de nom inventé) — comportement historique inchangé."""
        new_blocks = []
        for txt in leftover:
            new_blocks.extend(parse_blocks(txt, f"nouveau.{self.file_ext}", strict=self._compact_mode))
        self.blocks = new_blocks
        self._push_state()
        self._modified = True
        self._render_blocks()
        self.toast_cb(t("widgets/block_editor_view.py:deeper_new_file"))
        self._save_file_as()

    def _leftover_insert_in_open_file(self, leftover):
        """Insère chaque texte ramené comme nouveau(x) bloc(s) au point
        d'insertion courant du fichier déjà ouvert — comportement historique
        inchangé, désormais un choix explicite plutôt qu'un repli automatique."""
        if self.current_file is None:
            return
        container, pos = self._find_selected_container_and_index()
        added = 0
        for txt in leftover:
            for nb in parse_blocks(txt, str(self.current_file), strict=self._compact_mode):
                container.insert(pos, nb)
                pos += 1
                added += 1
        if added:
            self._push_state()
            self._modified = True
            self._render_blocks()
            self.toast_cb(tf("widgets/block_editor_view.py:deeper_new_blocks", added))

    def _flatten_blocks_with_labels(self, blocks, depth=0):
        """Aplatit récursivement self.blocks (avec enfants imbriqués) en une
        liste [(libellé affiché, bloc réel)], jamais une copie — le bloc
        retourné EST celui de self.blocks, sa mutation modifie directement
        le fichier ouvert."""
        out = []
        for b in blocks:
            indent = "　" * depth
            out.append((f"{indent}{t_const(b.get('name') or '', "parser.py") or t("widgets/block_editor_view.py:v:647:52")} ({b.get('type', '?')})", b))
            children = b.get("children")
            if children:
                out.extend(self._flatten_blocks_with_labels(children, depth + 1))
        return out

    def _leftover_to_existing_block(self, leftover):
        """Remplace un bloc déjà existant du fichier ouvert (choisi dans la
        liste réelle de self.blocks, jamais deviné) par le PREMIER texte
        ramené. Les captures restantes (rare, mode multi) suivent la règle
        habituelle : nouveaux blocs insérés au point d'insertion courant,
        jamais perdues silencieusement."""
        flat = self._flatten_blocks_with_labels(self.blocks)
        if not flat:
            self.toast_cb(t("widgets/block_editor_view.py:g:643:26"))
            return
        dialog = Gtk.Dialog(title=t("widgets/block_editor_view.py:g:645:34"), transient_for=self.get_root())
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(420, 480)
        enable_window_controls(dialog, t("widgets/block_editor_view.py:r:666:39"))
        content = dialog.get_content_area()
        set_margins(content, 12)
        content.set_spacing(4)
        scroll = Gtk.ScrolledWindow(vexpand=True)
        listbox = Gtk.ListBox(css_classes=["boxed-list"])
        for label, block in flat:
            row = Gtk.ListBoxRow()
            row.set_child(Gtk.Label(label=label, xalign=0, ellipsize=Pango.EllipsizeMode.END,
                                    margin_top=6, margin_bottom=6, margin_start=8, margin_end=8))
            row._deeper_target_block = block
            listbox.append(row)
        scroll.set_child(listbox)
        content.append(scroll)

        def _on_row(_lb, row):
            target = getattr(row, "_deeper_target_block", None)
            dialog.destroy()
            if target is None:
                return
            first, rest = leftover[0], leftover[1:]
            code = self.ai_engine._clean_code_output(first, "") if self.ai_engine else ""
            target["code"] = first if not code or code.startswith(t("ui3.fmt")) else code
            self._push_state()
            self._modified = True
            self._render_blocks()
            self.toast_cb(tf("widgets/block_editor_view.py:g:674:26", target.get('name', '')))
            if rest:
                self._leftover_insert_in_open_file(rest)

        listbox.connect("row-activated", _on_row)
        dialog.present()

    def _leftover_to_existing_file(self, leftover):
        """Ajoute le(s) texte(s) ramené(s) à la fin d'un fichier DÉJÀ
        existant sur le disque, choisi par l'utilisateur (jamais un chemin
        deviné) — y compris un fichier différent de celui ouvert ici."""
        dialog = Gtk.FileDialog(title=t("widgets/block_editor_view.py:g:685:38"))
        project_root = self.get_project_root_cb() if self.get_project_root_cb else None
        if project_root:
            try:
                dialog.set_initial_folder(Gio.File.new_for_path(str(project_root)))
            except Exception:
                signaler_erreur()
        dialog.open(self.get_root(), None, lambda d, res: self._on_existing_file_chosen_for_leftover(d, res, leftover))

    def _on_existing_file_chosen_for_leftover(self, dialog, result, leftover):
        try:
            file = dialog.open_finish(result)
            if not file:
                return
            dest = Path(file.get_path())
        except Exception as e:
            global_log(tf("widgets/block_editor_view.py:log:723:23", type(e).__name__, e))
            return
        try:
            existing_text = dest.read_text(encoding="utf-8", errors="replace") if dest.exists() else ""
        except Exception as e:
            self.toast_cb(tf("widgets/block_editor_view.py:g:706:26", e))
            return
        existing_blocks = parse_blocks(existing_text, str(dest), strict=self._compact_mode) if existing_text else []
        added = 0
        for txt in leftover:
            for nb in parse_blocks(txt, str(dest), strict=self._compact_mode):
                existing_blocks.append(nb)
                added += 1
        if not added:
            return
        safe = []
        for b in existing_blocks:
            code = b["code"]
            if not code.endswith('\n'):
                code += '\n'
            safe.append(code)
        new_content = "".join(safe)
        if not self._garde_ecriture(new_content, dest):
            return
        try:
            project_root = self.get_project_root_cb() if self.get_project_root_cb else None
            in_project = (
                project_root is not None
                and dest.resolve().is_relative_to(Path(project_root).resolve())
            )
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            if in_project and dest.exists():
                backup_path = dest.with_suffix(f".{timestamp}{dest.suffix}.bak")
                shutil.copy2(dest, backup_path)
            temp_path = dest.with_suffix(f".{timestamp}.tmp")
            self._ecrire_verifie(temp_path, new_content)
            shutil.move(str(temp_path), str(dest))
            self.toast_cb(tf("widgets/block_editor_view.py:g:736:26", added, dest.name))
            if self.refresh_explorer_cb:
                self.refresh_explorer_cb()
        except Exception as e:
            self.toast_cb(tf("widgets/block_editor_view.py:g:740:26", e))
            global_log(tf("widgets/block_editor_view.py:log:763:23", e))

    # ── MODE MONO (fichier entier dans un seul éditeur) ──────────────
    def _toggle_compact_mode(self, btn):
        """Bascule le mode Compact : re-parse le fichier ouvert en blocs stricts
        (une balise = un bloc pour le HTML/template, sans les règles de
        regroupement/fusion du parseur habituel). Les autres langages restent
        inchangés puisque leurs classes/structures sont déjà des blocs plats."""
        self._compact_mode = btn.get_active()
        btn.set_tooltip_text(t("widgets/block_editor_view.py:271:23") if not self._compact_mode else t("widgets/block_editor_view.py:g:750:101"))
        if not self.current_file:
            if self._compact_mode:
                self.toast_cb(t("widgets/block_editor_view.py:476:31"))
            return
        # Reconstruit depuis les blocs actuellement en mémoire (pas depuis le
        # disque) pour ne jamais perdre une modification non sauvegardée.
        if self._mono_mode and hasattr(self, '_mono_buf'):
            s, e = self._mono_buf.get_start_iter(), self._mono_buf.get_end_iter()
            content = self._mono_buf.get_text(s, e, True)
        elif self.blocks:
            content = "".join(b["code"] for b in self.blocks)
        else:
            try:
                content = self.current_file.read_text(encoding="utf-8") if self.current_file.exists() else ""
            except Exception:
                content = ""
        self.blocks = parse_blocks(content, str(self.current_file), strict=self._compact_mode)
        self._push_state()
        self._render_blocks()
        if self._mono_mode and hasattr(self, '_mono_buf'):
            self._mono_set_text(content)
        self.toast_cb(t("widgets/block_editor_view.py:495:23") if self._compact_mode else t("widgets/block_editor_view.py:g:772:90"))

    def _toggle_mono_mode(self, btn):
        self._garde_apercu_markdown()   # garde-fou : l'aperçu Markdown part AVANT le changement de mode (sinon il reste sur la nouvelle vue)
        self._mono_mode = btn.get_active()
        if self._mono_mode:
            self._enter_mono_mode()
        else:
            self._exit_mono_mode()
        self._garde_modes_vue()

    def _garde_modes_vue(self):
        """Garde-fou « un seul mode à l'écran » : blocs, mono OU aperçu Markdown, jamais deux en même temps, aucun résidu de l'autre.
        Appelé après chaque changement de mode (bascule mono/blocs, fin du re-parsing, restauration d'onglet). Sans effet si un viewer média/PDF est ouvert."""
        if self._viewer_open() or self._media_is_open():
            return
        apercu = hasattr(self, '_md_preview_view') and self.btn_md_preview.get_active()
        mono = self._mono_mode and hasattr(self, '_mono_scroll')
        if hasattr(self, '_md_preview_view'):
            self._md_preview_view.set_visible(apercu)
        self.scroll.set_visible(not mono and not apercu)
        self.block_search_entry.set_visible(not mono and not apercu)
        if hasattr(self, '_mono_scroll'):
            self._mono_scroll.set_visible(mono and not apercu)
            self._mono_search_bar.set_visible(mono and not apercu)
            self.btn_mono_search.set_visible(mono and not apercu)

    # ── APERÇU MARKDOWN (rendu façon GitHub) ────────────────────────
    def _get_current_full_text(self) -> str:
        """Reconstitue le texte complet du fichier actuellement affiché,
        que l'on soit en mode blocs ou en mode mono (fichier entier).
        Viewer média/PDF ouvert : pas de texte (les blocs en mémoire sont ceux du fichier précédent)."""
        if self._media_is_open():
            return ""
        if self._mono_mode and hasattr(self, '_mono_buf'):
            start = self._mono_buf.get_start_iter()
            end = self._mono_buf.get_end_iter()
            return self._mono_buf.get_text(start, end, True)
        self._sync_open_cards()
        return "".join(b.get("code", "") for b in self.blocks)

    def _open_md_nocode(self, *_):
        """Ouvre le .md courant en entier dans le constructeur README (No Code).
        Le texte non enregistré est écrit d'abord (le constructeur lit le disque) ;
        après « Enregistrer » du constructeur, le fichier est rechargé ici."""
        path = self.current_file
        if not path or path.suffix.lower() not in (".md", ".markdown"):
            return
        if self._modified or (self._mono_mode and hasattr(self, "_mono_buf")
                              and self._mono_buf.get_modified()):
            self._save_file()
        from .readme_builder_dialog import ReadmeBuilderDialog
        from ..nav_router import reuse
        root = (self.get_project_root_cb() if self.get_project_root_cb else None) or path.parent
        dlg, fresh = reuse(("readme", str(path)), lambda: ReadmeBuilderDialog(
            self.get_root(), root, ai_engine=self.ai_engine, readme_path=path,
            on_saved=lambda p: self.load_file(p) if self.current_file == p else None))
        if not fresh:
            dlg._rescan(then=dlg._on_initial_scan_done)
        dlg.present()

    # ── boutons « fichier entier » : no-code, et Python -> notebook (logique pure : actions_fichier.py) ────────────────────────
    def _maj_boutons_fichier(self):
        """No-code fichier entier : types pris en charge sauf Markdown (son bouton existe déjà) ; notebook : fichiers Python seulement."""
        fam = af.famille_nocode(self.file_ext)
        self.btn_file_nocode.set_visible(fam in ("modele", "code"))
        self.btn_py_notebook.set_visible(af.est_python(self.file_ext))

    def _enregistrer_avant_ouverture(self):
        if self._modified or (self._mono_mode and hasattr(self, "_mono_buf") and self._mono_buf.get_modified()):
            self._save_file()

    def _open_file_nocode(self, *_):
        """Ouvre le fichier courant EN ENTIER dans un éditeur no-code. Modèles (html/jinja/css) : le Constructeur de Templates, ciblé sur le fichier.
        Code (py/js/c/sh) : la projection no-code du registre (widgets/nocode) appliquée à un bloc « other » = tout le fichier, comme pour un bloc mais
        sur le fichier complet ; au « Enregistrer » du no-code, le texte est reparsé en blocs (annulable) — le fichier sur disque change avec ton Enregistrer habituel."""
        path = self.current_file
        fam = af.famille_nocode(path) if path else None
        if fam is None:
            return self.toast_cb(t("widgets/block_editor_view.py:nocode_fichier:sans"))
        if fam == "md":
            return self._open_md_nocode()
        self._enregistrer_avant_ouverture()
        if fam == "modele":
            from .django_templates_dialog import DjangoTemplateBuilderDialog
            root = (self.get_project_root_cb() if self.get_project_root_cb else None) or path.parent
            DjangoTemplateBuilderDialog(self, root, log_callback=global_log, on_open_in_editor=self.load_file, ai_engine=self.ai_engine,
                                        focus_path=path, focus_line_range=None).present()
            return
        texte = self._get_current_full_text()
        bloc = {"type": "other", "name": path.name, "code": texte, "start": 0, "end": texte.count("\n")}
        BlockCard(bloc, self._nocode_fichier_enregistre, lambda b: None, lambda *a: None, self.file_ext,
                  ai_engine=self.ai_engine, parent_window=self)._open_nocode_dialog()

    def _nocode_fichier_enregistre(self, bloc, new_code):
        """Le no-code du fichier entier a produit `new_code` : il remplace tout le contenu du fichier ouvert (en mémoire, pas encore sur disque)."""
        if not new_code.endswith("\n"):
            new_code += "\n"
        if self._mono_mode and hasattr(self, "_mono_buf"):
            self._mono_set_text(new_code, modified=True)
            self._modified = True
            return self.toast_cb(t("widgets/block_editor_view.py:nocode_fichier:ok"))
        chemin = str(self.current_file or "")

        def fini(blocs):
            self.blocks = blocs
            self._push_state()
            self._modified = True
            self._render_blocks()
            self._garde_modes_vue()
            self.toast_cb(t("widgets/block_editor_view.py:nocode_fichier:ok"))
            return False
        run_async(lambda: parse_blocks(new_code, chemin), on_done=fini,
                  on_error=lambda e: self.toast_cb(tf("widgets/block_editor_view.py:nocode_fichier:erreur", e)))

    def _open_py_notebook(self, *_):
        """Fichier Python -> notebook : chaque bloc devient une cellule de code d'un .ipynb créé à côté (jamais écrasé), ouvert dans le Notebook natif.
        Le .py n'est pas modifié ; le texte non enregistré est pris tel qu'il est à l'écran."""
        path = self.current_file
        if not path or not af.est_python(path):
            return self.toast_cb(t("widgets/block_editor_view.py:notebook:sans"))
        texte, chemin = self._get_current_full_text(), str(path)

        def fini(blocs):
            try:
                cible, n = af.ecrire_notebook(blocs, path)
            except ValueError:
                return self.toast_cb(t("widgets/block_editor_view.py:notebook:vide"))
            except OSError as e:
                return self.toast_cb(tf("widgets/block_editor_view.py:notebook:erreur", e))
            from .notebook_view import NotebookDialog
            NotebookDialog(self.get_root(), cible, self.toast_cb, lambda: path.parent).present()
            self.toast_cb(tf("widgets/block_editor_view.py:notebook:ok", cible.name, n))
        run_async(lambda: parse_blocks(texte, chemin), on_done=fini,
                  on_error=lambda e: self.toast_cb(tf("widgets/block_editor_view.py:notebook:erreur", e)))

    def _toggle_md_preview(self, btn):
        if btn.get_active():
            self._enter_md_preview()
        else:
            self._exit_md_preview()

    def _enter_md_preview(self):
        """Cache l'éditeur (blocs ou mono) et affiche le rendu Markdown."""
        self._preview_prev_scroll_visible = self.scroll.get_visible()
        self._preview_prev_mono_visible = (
            self._mono_scroll.get_visible() if hasattr(self, '_mono_scroll') else False
        )
        self.scroll.set_visible(False)
        self.block_search_entry.set_visible(False)
        if hasattr(self, '_mono_scroll'):
            self._mono_scroll.set_visible(False)
            self._mono_search_bar.set_visible(False)
            self.btn_mono_search.set_visible(False)

        if not hasattr(self, '_md_preview_view'):
            self._md_preview_view = MarkdownPreviewView()
            self.append(self._md_preview_view)

        self._md_preview_view.set_visible(True)
        self._refresh_md_preview()

    def _exit_md_preview(self):
        """Repasse à la vue d'édition précédente (blocs ou mono)."""
        if hasattr(self, '_md_preview_view'):
            self._md_preview_view.set_visible(False)
        if self._mono_mode and hasattr(self, '_mono_scroll'):
            self._mono_scroll.set_visible(True)
            self._mono_search_bar.set_visible(True)
            self.btn_mono_search.set_visible(True)
        else:
            self.scroll.set_visible(True)
            self.block_search_entry.set_visible(True)

    def _garde_apercu_markdown(self):
        """Garde-fou : à chaque changement d'onglet/fichier/contexte, l'aperçu Markdown
        doit s'envoler (vue masquée + bouton désactivé), sinon il reste empilé sous/sur
        la zone de blocs réaffichée par la restauration d'onglet."""
        if hasattr(self, '_md_preview_view') and self._md_preview_view.get_visible():
            self._exit_md_preview()
        if self.btn_md_preview.get_active():
            self.btn_md_preview.handler_block_by_func(self._toggle_md_preview)
            self.btn_md_preview.set_active(False)
            self.btn_md_preview.handler_unblock_by_func(self._toggle_md_preview)

    def _refresh_md_preview(self):
        """Recalcule le rendu HTML à partir du contenu actuel du fichier."""
        if not hasattr(self, '_md_preview_view'):
            return
        base_uri = None
        if self.current_file:
            base_uri = self.current_file.parent.as_uri() + "/"
        self._md_preview_view.set_markdown(self._get_current_full_text(), base_uri)

    def _enter_mono_mode(self):
        """Remplace la vue blocs par un GtkSource.View unique contenant tout le fichier."""
        # Synchroniser le code des blocs depuis les cartes ouvertes
        self._suppress_save_toast = True
        for card in self._cards:
            if card.expanded:
                card._toggle_edit()
        self._suppress_save_toast = False

        # Cacher la zone blocs et la barre de recherche de blocs
        self.scroll.set_visible(False)
        self.block_search_entry.set_visible(False)
        self.block_search_entry.set_text("")  # réinitialise la recherche

        # Construire le widget mono si absent
        if not hasattr(self, '_mono_scroll'):
            self._mono_scroll = Gtk.ScrolledWindow()
            self._mono_scroll.set_vexpand(True)
            self._mono_scroll.set_hexpand(True)
            self._mono_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)

            lang = resolve_gtksource_language(get_gtksource_lang_id(self.file_ext))
            self._mono_buf = GtkSource.Buffer()
            if lang:
                self._mono_buf.set_language(lang)
            scheme = pick_gtksource_dark_scheme()
            if scheme:
                self._mono_buf.set_style_scheme(scheme)
            self._mono_buf.set_highlight_syntax(True)
            colorier_tampon(self._mono_buf, get_gtksource_lang_id(self.file_ext))
            self._mono_buf.connect("changed", lambda b: self._signaler_fichier(
                b.get_line_count() - (1 if b.get_char_count() and b.get_end_iter().starts_line() else 0)))

            self._mono_view = GtkSource.View.new_with_buffer(self._mono_buf)
            self._mono_view.set_monospace(True)
            self._mono_view.set_show_line_numbers(True)
            self._mono_view.set_highlight_current_line(True)
            self._mono_view.set_auto_indent(True)
            self._mono_view.set_tab_width(4)
            self._mono_view.set_insert_spaces_instead_of_tabs(True)
            self._mono_view.set_wrap_mode(Gtk.WrapMode.NONE)
            self._mono_view.set_vexpand(True)
            self._mono_view.set_hexpand(True)
            self._mono_view.set_left_margin(8)
            self._mono_view.set_right_margin(8)
            self._mono_view.set_top_margin(8)
            self._mono_view.set_bottom_margin(8)

            self._mono_scroll.set_child(self._mono_view)
            # Même règle pour la vue « fichier entier » : retour à la ligne, jamais de débordement.
            self._mono_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
            self._mono_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            self._mono_scroll.set_propagate_natural_width(False)
            self._mono_scroll.set_propagate_natural_height(False)
            self.append(self._mono_scroll)

            # GtkSource SearchContext pour surlignage et navigation
            self._mono_search_settings = GtkSource.SearchSettings()
            self._mono_search_settings.set_wrap_around(True)
            self._mono_search_ctx = GtkSource.SearchContext.new(self._mono_buf, self._mono_search_settings)

            # Ctrl+F → ouvrir la barre de recherche mono
            ctrl = Gtk.EventControllerKey()
            ctrl.connect("key-pressed", self._mono_key_pressed)
            self._mono_view.add_controller(ctrl)
            _installer_autocomplete(self._mono_view, get_gtksource_lang_id(self.file_ext), self.file_ext, self.get_project_root_cb)
            _installer_autoclose(self._mono_view, get_gtksource_lang_id(self.file_ext), self.file_ext)

        # ── Chargement du contenu en arrière-plan ────────────────────────
        # Le travail CPU (assemblage du texte) part dans un vrai thread ; le
        # texte est ensuite injecté dans le buffer par petits lots via
        # GLib.idle_add. GtkSourceView ne peut être manipulé QUE depuis le
        # thread principal GTK (contrainte de GTK, pas un choix), donc c'est
        # ce découpage en lots qui laisse la fenêtre respirer entre chaque
        # paquet au lieu d'un unique set_text() bloquant tout d'un coup.
        self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:367:33"))
        self.btn_mono.set_sensitive(False)
        self._mono_load_gen = getattr(self, "_mono_load_gen", 0) + 1
        gen = self._mono_load_gen
        self._mono_buf.set_text("")
        self._mono_scroll.set_visible(True)
        self._mono_search_bar.set_visible(True)
        self.btn_mono_search.set_visible(True)
        self.btn_mono_search.handler_block_by_func(self._on_mono_search_toggle)
        self.btn_mono_search.set_active(True)
        self.btn_mono_search.handler_unblock_by_func(self._on_mono_search_toggle)

        def _bg_prepare():
            full = "".join(b["code"] for b in self.blocks)
            GLib.idle_add(self._mono_start_chunked_load, full, gen)
        threading.Thread(target=_bg_prepare, daemon=True).start()

    def _mono_set_text(self, text: str, modified: bool = False):
        """SEUL point d'entrée pour remplacer le contenu du buffer mono depuis
        l'extérieur du chargement progressif. Invalide tout chargement par lots
        encore en cours (sinon ses lots, insérés en fin de buffer, s'ajoutent au
        texte posé ici : contenu doublé en changeant de fichier/d'onglet)."""
        self._mono_load_gen = getattr(self, "_mono_load_gen", 0) + 1
        self._mono_buf.set_text(text)
        self._mono_buf.set_modified(modified)
        self.btn_mono.set_sensitive(True)

    _MONO_CHUNK_LINES = 300  # taille d'un lot d'insertion (laisse la main à GTK entre deux)

    def _mono_start_chunked_load(self, full: str, gen: int = None):
        """Prépare la langue puis lance l'insertion progressive du texte."""
        if gen is not None and gen != getattr(self, "_mono_load_gen", 0):
            return False  # obsolète : le buffer a été remplacé entre-temps
        lang = resolve_gtksource_language(get_gtksource_lang_id(self.file_ext))
        if lang:
            self._mono_buf.set_language(lang)
        self._mono_buf.set_highlight_syntax(True)
        colorier_tampon(self._mono_buf, get_gtksource_lang_id(self.file_ext))

        lines = full.splitlines(keepends=True)
        state = {"i": 0}

        def _step():
            if gen is not None and gen != getattr(self, "_mono_load_gen", 0):
                return False  # obsolète : ne plus rien insérer dans le buffer
            i = state["i"]
            if i >= len(lines):
                self._mono_buf.set_modified(False)
                self.btn_mono.set_sensitive(True)
                self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:399:41"))
                return False  # terminé, ne plus rappeler
            chunk = "".join(lines[i:i + self._MONO_CHUNK_LINES])
            end_iter = self._mono_buf.get_end_iter()
            self._mono_buf.insert(end_iter, chunk)
            state["i"] = i + self._MONO_CHUNK_LINES
            return True  # rappeler au prochain cycle d'inactivité GTK

        if not lines:
            self._mono_buf.set_modified(False)
            self.btn_mono.set_sensitive(True)
            self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:410:37"))
        else:
            GLib.idle_add(_step)
        return False  # ne pas rappeler _mono_start_chunked_load lui-même

    def _exit_mono_mode(self):
        """Repasse en vue blocs, en synchronisant d'abord les modifications du mono."""
        if hasattr(self, '_mono_scroll'):
            # Stoppe un éventuel chargement par lots encore en cours
            self._mono_load_gen = getattr(self, "_mono_load_gen", 0) + 1
            self.btn_mono.set_sensitive(True)
            # Récupérer le texte édité dans le mono et re-parser
            start = self._mono_buf.get_start_iter()
            end   = self._mono_buf.get_end_iter()
            new_content = self._mono_buf.get_text(start, end, True)
            modified = self._mono_buf.get_modified()
            self._mono_scroll.set_visible(False)
            self._mono_search_bar.set_visible(False)
            self._mono_search_entry.set_text("")
            self.btn_mono_search.set_visible(False)
            self.scroll.set_visible(True)
            self.block_search_entry.set_visible(True)

            if modified:
                # parse_blocks() est un travail CPU pur (regex) qui ne touche
                # aucun widget GTK — on peut donc réellement le déporter dans
                # un thread sans violer la règle "GTK depuis le thread
                # principal uniquement", contrairement à l'insertion de texte.
                # Passe par async_utils.run_async (même mécanisme que
                # load_file() et _open_file_ai_generator ci-dessus) plutôt
                # qu'un threading.Thread + GLib.idle_add manuel.
                self.btn_mono.set_sensitive(False)
                self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:436:41"))
                current_file = str(self.current_file) if self.current_file else ""

                def _work():
                    return parse_blocks(new_content, current_file)

                def _on_error(exc):
                    # Ne pas appeler _finish_exit_mono : il écrase
                    # inconditionnellement self.blocks, et un [] écraserait
                    # les blocs existants avec un résultat vide. On garde
                    # les blocs actuels et on redonne juste la main au bouton.
                    global_log(tf("widgets/block_editor_view.py:log:1046:31", exc))
                    self.btn_mono.set_sensitive(True)
                    self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:444:41"))
                    self.toast_cb(tf("widgets/block_editor_view.py:712:36", exc))

                run_async(_work, on_done=self._finish_exit_mono, on_error=_on_error)
            else:
                self._render_blocks()
                self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:444:41"))
        else:
            self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:446:37"))

    def _finish_exit_mono(self, new_blocks):
        """Appelé depuis idle_add (thread principal) une fois le re-parsing terminé."""
        self.blocks = new_blocks
        self._push_state()
        self._modified = True
        self._render_blocks()
        self._garde_modes_vue()
        self.btn_mono.set_sensitive(True)
        self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:455:33"))
        return False

    def _on_mono_search_toggle(self, btn):
        """Toggle 🔍 dans la toolbar : affiche ou masque la barre de recherche mono."""
        visible = btn.get_active()
        self._mono_search_bar.set_visible(visible)
        if visible:
            self._mono_search_entry.grab_focus()

    def _on_mono_search_close(self, *_):
        """Bouton ✕ dans la barre : masque la barre et désactive le toggle."""
        self._mono_search_bar.set_visible(False)
        self.btn_mono_search.handler_block_by_func(self._on_mono_search_toggle)
        self.btn_mono_search.set_active(False)
        self.btn_mono_search.handler_unblock_by_func(self._on_mono_search_toggle)
        self._mono_view.grab_focus()

    # ── RECHERCHE MODE MONO ───────────────────────────────────────────
    def _mono_key_pressed(self, ctrl, keyval, keycode, state):
        """Ctrl+F → ouvre la barre, Échap → ferme."""
        from gi.repository import Gdk
        if keyval == Gdk.KEY_f and (state & Gdk.ModifierType.CONTROL_MASK):
            self._mono_search_bar.set_visible(True)
            self.btn_mono_search.handler_block_by_func(self._on_mono_search_toggle)
            self.btn_mono_search.set_active(True)
            self.btn_mono_search.handler_unblock_by_func(self._on_mono_search_toggle)
            self._mono_search_entry.grab_focus()
            return True
        if keyval == Gdk.KEY_Escape:
            self._on_mono_search_close()
            return True
        return False

    def _mono_search_changed(self, entry):
        """Met à jour le texte de recherche, surligne les occurrences et scrolle
        automatiquement vers la correspondance la plus proche du curseur."""
        query = entry.get_text()
        self._mono_search_settings.set_search_text(query if query else None)
        self._mono_update_count()
        if query:
            self._mono_search_goto_nearest()

    def _mono_search_goto_nearest(self):
        """Cherche l'occurrence la plus proche du curseur (avant ou après) et y
        scrolle, sans attendre une action explicite (▲/▼/Entrée)."""
        if not hasattr(self, '_mono_search_ctx'):
            return
        insert = self._mono_buf.get_iter_at_mark(self._mono_buf.get_insert())
        found_f, start_f, end_f, _ = self._mono_search_ctx.forward(insert)
        found_b, start_b, end_b, _ = self._mono_search_ctx.backward(insert)
        if not found_f and not found_b:
            return
        if found_f and found_b:
            dist_f = abs(start_f.get_offset() - insert.get_offset())
            dist_b = abs(insert.get_offset() - end_b.get_offset())
            use_forward = dist_f <= dist_b
        else:
            use_forward = found_f
        if use_forward:
            self._mono_buf.select_range(start_f, end_f)
        else:
            self._mono_buf.select_range(end_b, start_b)
        self._mono_view.scroll_to_mark(self._mono_buf.get_insert(), 0.1, True, 0.5, 0.5)

    def _mono_update_count(self):
        """Affiche 'N occurrences' dans le label à côté de l'entrée."""
        if not hasattr(self, '_mono_search_ctx'):
            return
        n = self._mono_search_ctx.get_occurrences_count()
        if n < 0:
            self._mono_search_lbl.set_text("")
        elif n == 0:
            self._mono_search_lbl.set_text(t("widgets/block_editor_view.py:528:44"))
            self._mono_search_lbl.add_css_class("error")
        else:
            self._mono_search_lbl.set_text(tf("widgets/block_editor_view.py:532:45", n, 's' if n > 1 else ''))
            self._mono_search_lbl.remove_css_class("error")

    def _mono_search_next(self, *_):
        if not hasattr(self, '_mono_search_ctx'):
            return
        insert = self._mono_buf.get_iter_at_mark(self._mono_buf.get_insert())
        found, start, end, wrapped = self._mono_search_ctx.forward(insert)
        if found:
            self._mono_buf.select_range(start, end)
            self._mono_view.scroll_to_mark(self._mono_buf.get_insert(), 0.1, True, 0.5, 0.5)
        self._mono_update_count()

    def _mono_search_prev(self, *_):
        if not hasattr(self, '_mono_search_ctx'):
            return
        insert = self._mono_buf.get_iter_at_mark(self._mono_buf.get_insert())
        found, start, end, wrapped = self._mono_search_ctx.backward(insert)
        if found:
            self._mono_buf.select_range(end, start)
            self._mono_view.scroll_to_mark(self._mono_buf.get_insert(), 0.1, True, 0.5, 0.5)
        self._mono_update_count()

    def _mono_search_toggle_case(self, btn):
        self._mono_search_settings.set_case_sensitive(btn.get_active())
        self._mono_update_count()

    def _mono_search_toggle_regex(self, btn):
        self._mono_search_settings.set_regex_enabled(btn.get_active())
        self._mono_update_count()

    def _get_full_file_for_compiler(self):
        """Renvoie (code, nom_par_défaut) pour le fichier ENTIER actuellement
        ouvert dans l'éditeur de blocs — utilisé par le bouton "📂 Ouvrir" du
        Compilateur C, qui charge tout le fichier, jamais un bloc isolé."""
        if not self.current_file:
            return None
        if self._mono_mode and hasattr(self, '_mono_buf'):
            s, e = self._mono_buf.get_start_iter(), self._mono_buf.get_end_iter()
            code = self._mono_buf.get_text(s, e, True)
        elif self.blocks:
            code = "".join(b["code"] for b in self.blocks)
        else:
            return None
        name = re.sub(r"[^a-zA-Z0-9_\-]", "_", self.current_file.stem) or "gy_c"
        return code, name

    def _open_c_compiler(self, *_):
        # Bouton global de la barre d'outils : charge directement le fichier
        # ENTIER actuellement ouvert dans l'éditeur (et non un modèle vide),
        # pour compiler tout le fichier en un clic sans passer par "Ouvrir".
        initial_code = None
        default_name = None
        if self.current_file:
            if self._mono_mode and hasattr(self, '_mono_buf'):
                s, e = self._mono_buf.get_start_iter(), self._mono_buf.get_end_iter()
                initial_code = self._mono_buf.get_text(s, e, True)
            elif self.blocks:
                initial_code = "".join(b["code"] for b in self.blocks)
            default_name = re.sub(r"[^a-zA-Z0-9_\-]", "_", self.current_file.stem) or "gy_c"
        dialog = CCompilerDialog(
            self.get_root(), self._get_config_cb, self.toast_cb,
            get_project_root_cb=self.get_project_root_cb,
            initial_code=initial_code,
            default_filename=default_name,
            get_c_blocks_cb=lambda: self.blocks,
            get_full_file_cb=self._get_full_file_for_compiler,
        )
        dialog.present()

    def _maj_btn_compile_py(self):
        b = getattr(self, "btn_compile_py", None)
        if b is not None:
            b.set_visible(bool(self.current_file) and (self.file_ext or "").lower() == "py")

    def _on_compile_py_clicked(self, btn):
        """Barre d'outils : options (cible .so/binaire + Nuitka) puis compilation du fichier .py ouvert."""
        from .block_compile_options import demander_options
        demander_options(btn, False, lambda o: self._compiler_py(bool(o.get("exe")), o), choisir_cible=True)

    def _compiler_py(self, exe, o):
        import importlib.util as iu
        from pathlib import Path
        from .block_compile_options import args_nuitka
        if not self.current_file:
            return
        sp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "compiler_vers_so.py")
        m = iu.module_from_spec(iu.spec_from_file_location("compiler_vers_so", sp)); m.__spec__.loader.exec_module(m)
        chemin = Path(self.current_file)
        if o.get("saute") and not exe and m.so_a_jour(chemin):
            return self.toast_cb(t("widgets/block_compile_options.py:opt:deja_a_jour"))
        strip = m.strip_disponible() if o.get("strip") else None
        self.toast_cb(t("widgets/block_compile_options.py:opt:en_cours"))
        run_async(lambda: m.compiler_un_fichier(chemin, sys.executable, 1, args_nuitka(o), True, strip, exe),
                  on_done=lambda r: self.toast_cb(r[2] if r[1] else r[2][-200:]), on_error=lambda e: self.toast_cb(str(e)))

    def _open_c_compiler_for_block(self, block, exe=None, anchor=None):
        if exe is not None and self.current_file:  # bloc .py : options puis compilation du fichier (.so / binaire), source intacte
            import importlib.util as iu
            from pathlib import Path
            from .block_compile_options import demander_options, args_nuitka
            sp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "compiler_vers_so.py")
            m = iu.module_from_spec(iu.spec_from_file_location("compiler_vers_so", sp)); m.__spec__.loader.exec_module(m)
            chemin = Path(self.current_file)

            def _lancer(o):
                if o.get("saute") and not exe and m.so_a_jour(chemin):   # déjà compilé et inchangé : rien à refaire
                    return self.toast_cb(t("widgets/block_compile_options.py:opt:deja_a_jour"))
                strip = m.strip_disponible() if o.get("strip") else None
                run_async(lambda: m.compiler_un_fichier(chemin, sys.executable, 1, args_nuitka(o), True, strip, exe),
                          on_done=lambda r: self.toast_cb(r[2] if r[1] else r[2][-200:]), on_error=lambda e: self.toast_cb(str(e)))
            if anchor is not None:
                return demander_options(anchor, exe, _lancer)
            return _lancer({"saute": False, "strip": False})   # sans bouton d'ancrage : comportement d'avant
        default_name = re.sub(r"[^a-zA-Z0-9_\-]", "_", block.get("name", "") or "gy_c") or "gy_c"
        dialog = CCompilerDialog(
            self.get_root(), self._get_config_cb, self.toast_cb,
            get_project_root_cb=self.get_project_root_cb,
            initial_code=block.get("code", ""),
            default_filename=default_name,
            get_c_blocks_cb=lambda: self.blocks,
            get_full_file_cb=self._get_full_file_for_compiler,
        )
        dialog.present()

    # Nombre maximum de blocs auto-dépliés + surlignés simultanément lors d'une
    # recherche. Au-delà, les blocs matchent toujours (restent visibles/filtrés)
    # mais ne sont plus dépliés/scannés un par un, pour éviter de geler l'UI sur
    # les gros fichiers (2000+ lignes → potentiellement des centaines de blocs).
    _SEARCH_AUTO_EXPAND_LIMIT = 40

    def _on_block_search_changed_debounced(self, entry):
        """Anti-rebond : ne relance la recherche (coûteuse sur les gros fichiers)
        que 250ms après la dernière frappe, pour ne pas geler l'UI pendant la
        saisie sur un fichier de 2000+ lignes / centaines de blocs."""
        if self._block_search_debounce_id is not None:
            GLib.source_remove(self._block_search_debounce_id)
        def _fire():
            self._block_search_debounce_id = None
            self._on_block_search_changed(entry)
            return False
        self._block_search_debounce_id = GLib.timeout_add(250, _fire)

    def _on_block_search_changed(self, entry):
        """Filtre les cartes de blocs selon le nom ou le contenu du code, ouvre
        automatiquement tout bloc correspondant (nom et/ou code) pour que le texte
        trouvé soit visible en couleur directement, referme systématiquement tous
        les blocs non concernés, et surligne le mot recherché à l'intérieur du
        code (comme un Ctrl+F)."""
        query = entry.get_text().strip().lower()
        match_count = 0
        expanded_count = 0
        if query and not self._search_all:
            # Recherche : tous les blocs doivent être présents (pas seulement le lot courant) pour être filtrés.
            self._save_cards_quiet()
            self._search_all = True
            self._render_blocks()
        self._suppress_save_toast = True
        try:
            for card in self._cards:
                block = card.block
                if not query:
                    card.set_visible(True)
                    card.clear_search_highlight()
                    card.highlight_name_match(None)
                    if getattr(card, "_auto_expanded_by_search", False):
                        if card.expanded:
                            card._toggle_edit()
                        card._auto_expanded_by_search = False
                    continue
                name = (block.get("name", "") + " " + t_const(block.get("name", ""), "parser.py")).lower()  # nom d'origine et nom affiché
                code = block.get("code", "").lower()
                hid = block.get("hierarchical_id", "")
                # Recherche par numéro : "3" ou "1.2" → match exact sur l'id hiérarchique
                _is_num_query = bool(re.fullmatch(r'[\d.]+', query))
                if _is_num_query:
                    match = hid == query
                else:
                    match = query in name or query in code
                card.set_visible(match)
                if match:
                    match_count += 1
                    card.add_css_class("block-search-match")
                    card.highlight_name_match(query if query in name else None)
                    # Au-delà de la limite, on garde le bloc visible/filtré mais on
                    # n'ouvre plus ni ne scanne son contenu — trop coûteux à grande
                    # échelle (chaque dépliage instancie un GtkSource.View).
                    if expanded_count < self._SEARCH_AUTO_EXPAND_LIMIT:
                        if not card.expanded:
                            card._auto_expanded_by_search = True
                            card._toggle_edit()
                        if query in code:
                            card.highlight_search(query)
                        else:
                            card.clear_search_highlight()
                        expanded_count += 1
                    else:
                        if card.expanded and getattr(card, "_auto_expanded_by_search", False):
                            card._toggle_edit()
                            card._auto_expanded_by_search = False
                        card.clear_search_highlight()
                else:
                    card.remove_css_class("block-search-match")
                    card.clear_search_highlight()
                    card.highlight_name_match(None)
                    # Tout bloc non concerné est refermé, qu'il ait été ouvert par la
                    # recherche ou manuellement par l'utilisateur avant de chercher.
                    if card.expanded:
                        card._toggle_edit()
                    card._auto_expanded_by_search = False
        finally:
            self._suppress_save_toast = False
        if not query and self._search_all:
            self._search_all = False                 # recherche effacée : retour à l'affichage par lots
            self._render_blocks()
        if query and match_count > self._SEARCH_AUTO_EXPAND_LIMIT:
            self.toast_cb(tf("widgets/block_editor_view.py:969:28", match_count))

    # ── TAB MANAGEMENT ───────────────────────────────────────────────
    def _on_tab_key_pressed(self, ctrl, keyval, keycode, state):
        """← / → pour naviguer entre les onglets ouverts."""
        if keyval not in (Gdk.KEY_Left, Gdk.KEY_Right):
            return False
        tabs = list(self.open_tabs.keys())
        if not tabs or self.active_tab_path not in tabs:
            return False
        idx = tabs.index(self.active_tab_path)
        if keyval == Gdk.KEY_Right:
            idx = (idx + 1) % len(tabs)
        else:
            idx = (idx - 1) % len(tabs)
        self._activate_tab(tabs[idx])
        return True

    def _on_blocks_key_pressed(self, ctrl, keyval, keycode, state):
        """↑ / ↓ : si aucun bloc n'a le focus, donne le focus au premier/dernier
        bloc visible pour amorcer la navigation clavier native des headers.
        Page↓ / Page↑ : lot de blocs suivant / précédent."""
        if keyval in (Gdk.KEY_Page_Down, Gdk.KEY_Page_Up) and self._pager_needed:
            (self._page_next if keyval == Gdk.KEY_Page_Down else self._page_prev)()
            return True
        if keyval not in (Gdk.KEY_Up, Gdk.KEY_Down):
            return False
        visible = [c for c in self._cards if c.get_visible()]
        if not visible:
            return False
        # Si un header de bloc a déjà le focus, laisser _on_header_key_pressed gérer.
        root = self.get_root()
        focused = root.get_focus() if root else None
        for card in visible:
            if focused is not None and focused is card.header:
                return False  # déjà géré par le header
        # Aucun bloc focusé : amorcer sur le premier ou dernier selon la direction.
        target = visible[0] if keyval == Gdk.KEY_Down else visible[-1]
        self._on_block_selected(target)
        target.header.grab_focus()
        return True

    def _add_tab(self, file_path):
        if file_path in self.open_tabs:
            self._activate_tab(file_path)
            return
        tab_btn = TabButton(file_path, self._close_tab, self._activate_tab)
        self.open_tabs[file_path] = tab_btn
        self.tab_bar.append(tab_btn)
        self._activate_tab(file_path)

    def _snapshot_tab_context(self) -> dict:
        """Capture le contexte d'exécution complet de l'onglet actif pour
        pouvoir le restaurer à l'identique lors d'un retour sur cet onglet.
        Même principe que dialog_manager.minimize() — préserve l'état en
        mémoire sans toucher au disque ni reparser le fichier."""
        ctx = {
            "blocks": list(self.blocks),
            "undo_stack": list(self.undo_stack),
            "redo_stack": list(self.redo_stack),
            "modified": self._modified,
            "mono_mode": self._mono_mode,
            "compact_mode": self._compact_mode,
            "file_ext": self.file_ext,
            "css_file": self.css_file,
            "page_start": self._page_start,
        }
        if self._mono_mode and hasattr(self, "_mono_buf"):
            s, e = self._mono_buf.get_start_iter(), self._mono_buf.get_end_iter()
            ctx["mono_text"] = self._mono_buf.get_text(s, e, True)
            ctx["mono_modified"] = self._mono_buf.get_modified()
        return ctx

    def _restore_tab_context(self, ctx: dict):
        """Restaure le contexte d'exécution d'un onglet sans reparsage disque."""
        # Sortir des modes spéciaux sans déclencher les callbacks
        if self._mono_mode and hasattr(self, "_mono_scroll"):
            self._mono_scroll.set_visible(False)
            self._mono_search_bar.set_visible(False)
            self.btn_mono_search.set_visible(False)
        self.scroll.set_visible(True)
        self.block_search_entry.set_visible(True)

        self.blocks = ctx["blocks"]
        self.undo_stack = ctx["undo_stack"]
        self.redo_stack = ctx["redo_stack"]
        self._modified = ctx["modified"]
        self.file_ext = ctx["file_ext"]
        self._maj_btn_compile_py()
        self.css_file = ctx["css_file"]

        self._compact_mode = ctx["compact_mode"]
        self.btn_compact.handler_block_by_func(self._toggle_compact_mode)
        self.btn_compact.set_active(self._compact_mode)
        self.btn_compact.handler_unblock_by_func(self._toggle_compact_mode)

        self._mono_mode = ctx["mono_mode"]
        self.btn_mono.handler_block_by_func(self._toggle_mono_mode)
        self.btn_mono.set_active(self._mono_mode)
        self.btn_mono.handler_unblock_by_func(self._toggle_mono_mode)

        is_markdown = self.file_ext in ("md", "markdown")
        self.btn_md_preview.set_visible(is_markdown)
        self.btn_md_nocode.set_visible(is_markdown)
        self._maj_boutons_fichier()
        self.btn_css.set_visible(self.css_file is not None)
        if self.css_file:
            self.btn_css.set_tooltip_text(self.css_file.name)

        self._page_start, self._page_stack = ctx.get("page_start", 0), []
        self._render_blocks()

        if self._mono_mode:
            self._enter_mono_mode()
            if "mono_text" in ctx and hasattr(self, "_mono_buf"):
                self._mono_set_text(ctx["mono_text"], ctx.get("mono_modified", False))
        self._garde_modes_vue()

    def _leave_active_tab(self, key: str):
        """Quitte l'onglet actif AVANT que current_file, l'extension ou les blocs ne changent : modifications écrites,
        contexte sauvegardé tel quel. Un viewer PDF/média n'a rien d'éditable : pas de contexte. Sans effet si
        l'onglet est déjà quitté (active_tab_path None) ou si c'est le même fichier (rechargement)."""
        cur = self.active_tab_path
        if not cur or cur == key:
            return
        self._garde_apercu_markdown()
        if self._media_is_open():
            self._tab_contexts.pop(cur, None)
        elif self.current_file:
            self._save_current_editor_state()
            if self._modified:
                self._save_file()
            self._tab_contexts[cur] = self._snapshot_tab_context()
        self._left_tab = cur
        self.active_tab_path = None

    def _activate_tab(self, file_path):
        if self.active_tab_path == file_path: return
        self._garde_apercu_markdown()  # l'aperçu Markdown ne doit pas survivre au changement d'onglet
        # Contexte complet de l'onglet courant (blocs, mode mono, undo/redo, état modifié) sauvegardé avant de
        # switcher — déjà fait par load_file() quand le changement vient d'une ouverture de fichier.
        self._leave_active_tab(file_path)
        self._left_tab = None
        self.active_tab_path = file_path
        for path, btn in self.open_tabs.items():
            btn.set_active(path == file_path)

        # Restaurer le contexte existant sans reparsage — ou charger depuis disque si c'est la première
        # ouverture de cet onglet ; rien à recharger si ce fichier est déjà celui qui est affiché.
        if file_path in self._tab_contexts:
            self._hide_media_viewer()  # un viewer ne survit jamais au passage sur un onglet texte
            self.current_file = Path(file_path)
            self.file_label.set_text(f"📄  {self.current_file.name}")
            self._restore_tab_context(self._tab_contexts[file_path])
        elif self.current_file != Path(file_path):
            self.load_file(Path(file_path))

    def _close_tab(self, file_path):
        if file_path in self.open_tabs:
            # Même logique que _leave_active_tab : modifications non sauvegardées écrites avant de jeter les
            # blocs (jamais sur un viewer : rien d'éditable).
            if self.active_tab_path == file_path and self.current_file and not self._media_is_open():
                self._save_current_editor_state()
                if self._modified:
                    self._save_file()
            btn = self.open_tabs.pop(file_path)
            self.tab_bar.remove(btn)
            self._tab_contexts.pop(file_path, None)
            if self.active_tab_path == file_path:
                self.active_tab_path = None
                self._garde_apercu_markdown()
                self._hide_media_viewer()  # PDF libéré, son/vidéo coupés, vue d'édition rendue
                self._clear_editor_content()
                self.current_file = None
                self.file_label.set_text(t("widgets/block_editor_view.py:778:42"))
                if self.open_tabs:
                    next_path = list(self.open_tabs.keys())[0]
                    self._activate_tab(next_path)
            if not any(self._media_viewable(Path(p)) for p in self.open_tabs):
                self._drop_media_view()  # plus aucun média ouvert : décodeurs libérés

    def close_all_tabs(self, root: Path | None = None):
        """Ferme tous les onglets ouverts (ou seulement ceux situés sous
        `root` si fourni) — utilisé par « Oublier le projet » (bouton ⏏️
        du panneau fichiers) avant de décharger project_root : sans ça, un
        onglet pouvait rester ouvert sur un fichier d'un projet qui n'est
        plus chargé, voire sur un fichier sur le point d'être supprimé du
        disque (copie de travail). Réutilise _close_tab telle quelle
        (même sauvegarde des modifications non enregistrées avant
        fermeture, §22 : pas de second chemin de fermeture)."""
        for file_path in list(self.open_tabs.keys()):
            if root is not None:
                try:
                    p = Path(file_path).resolve()
                    r = root.resolve()
                    if p != r and r not in p.parents:
                        continue
                except Exception:
                    signaler_erreur()
            self._close_tab(file_path)

    def _sync_open_cards(self) -> bool:
        """Recopie dans `block["code"]` le texte des cartes encore ouvertes en édition, SANS les refermer.
        Sans cela, Ctrl+S / Enregistrer / Enregistrer sous / Exécuter écrivaient l'ancienne version du bloc :
        une carte ne reporte son texte (commentaires compris) qu'à sa fermeture. Renvoie True si un bloc a changé."""
        changed = False
        for card in self._cards:
            tv = getattr(card, "textview", None)
            if not card.expanded or tv is None:
                continue
            buf = tv.get_buffer()
            texte = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
            if texte != card.block.get("code", ""):
                card.block["code"] = texte
                changed = True
        if changed:
            self._push_state()
            self._modified = True
        return changed

    def _save_current_editor_state(self):
        """Sauvegarde l'état de l'éditeur courant avant de changer d'onglet."""
        for card in self._cards:
            if card.expanded:
                card._toggle_edit()  # This saves the block code

    # ── BLOCK OPERATIONS ─────────────────────────────────────────────
    def _generate_new_block(self, ext: str, type_key: str, name: str) -> tuple:
        """Génère (code, block_type, display_name) pour le type de bloc
        choisi dans le dialogue « Ajouter un bloc », selon l'extension du
        fichier ouvert. Les valeurs de block_type retournées correspondent
        exactement à celles que produirait parser.parse_blocks() pour ce
        même langage (voir _PY/_JS/_C/_HTML/_CSS/_SHELL_BLOCK_SPECS
        ci-dessus) : le bloc ajouté à la main se comporte donc ensuite
        comme n'importe quel bloc détecté dans du code réel (icône,
        coloration, bouton no-code 🧩 le cas échéant)."""
        name = name.strip()

        # ── HTML / Templates Django / Jinja ─────────────────────────
        if ext in ('html', 'htm', 'jinja', 'jinja2', 'xhtml', 'django', 'twig'):
            if type_key == "html_tag":
                tag = name or "div"
                # Éléments vides (auto-fermants) : <img>, <br>, <input>... —
                # même liste que le parseur (_VOID_ELEMENTS).
                void_elements = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img',
                                  'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
                if tag.lower() in void_elements:
                    return f"<{tag}>\n", "html_tag", f"<{tag}>"
                return f"<{tag}>\n    \n</{tag}>\n", "html_tag", f"<{tag}>"
            if type_key == "django_block":
                block_name = name or "content"
                return f"{{% block {block_name} %}}\n\n{{% endblock %}}\n", "django_block", f"block: {block_name}"
            if type_key == "style":
                return "<style>\n\n</style>\n", "style", "<style>"
            if type_key == "script":
                return "<script>\n\n</script>\n", "script", "<script>"
            if type_key == "django_tag":
                tag_body = name or "csrf_token"
                first_word = tag_body.split()[0].lower() if tag_body.split() else ""
                paired = {"if", "for", "with", "block", "spaceless", "autoescape",
                          "filter", "comment", "verbatim", "blocktrans", "blocktranslate"}
                if first_word in paired:
                    return f"{{% {tag_body} %}}\n\n{{% end{first_word} %}}\n", "django_tag", f"{{% {tag_body} %}}"
                return f"{{% {tag_body} %}}\n", "django_tag", f"{{% {tag_body} %}}"
            if type_key == "django_variable":
                var_name = name or "variable"
                return f"{{{{ {var_name} }}}}\n", "django_variable", f"{{{{ {var_name} }}}}"
            if type_key == "comment":
                return f"<!-- {name} -->\n", "comment", "Commentaire HTML"
            return f"<!-- {name} -->\n", "other", name or "Vide"

        # ── CSS / SCSS / SASS / LESS ─────────────────────────────────
        if ext in ('css', 'scss', 'sass', 'less'):
            if type_key == "css_selector":
                sel = name or ".ma-classe"
                return f"{sel} {{\n    \n}}\n", "css_selector", sel
            if type_key == "css_at":
                at_body = name or "media (max-width: 768px)"
                rule_type = at_body.split()[0].lstrip('@') if at_body.split() else "media"
                return f"@{at_body} {{\n    \n}}\n", f"css_at_{rule_type}", f"@{at_body}"
            if type_key == "css_variable":
                var_name = name or "--ma-variable"
                if not var_name.startswith("--"):
                    var_name = f"--{var_name}"
                return f"{var_name}: valeur;\n", "css_variable", var_name
            if type_key == "css_property":
                prop = name or "property"
                return f"{prop}: valeur;\n", "css_property", prop
            if type_key == "comment":
                return f"/* {name} */\n", "comment", "Commentaire"
            return f"/* {name} */\n", "other", name or "Vide"

        # ── JavaScript / TypeScript ───────────────────────────────────
        if ext in ('js', 'jsx', 'ts', 'tsx', 'mjs', 'cjs'):
            if type_key == "function":
                fn = name or "nouvelleFonction"
                return f"function {fn}() {{\n    \n}}\n", "function", fn
            if type_key == "class":
                cl = name or "NouvelleClasse"
                return f"class {cl} {{\n    \n}}\n", "class", cl
            if type_key == "import":
                mod = name or "module"
                return f"import {mod} from '{mod}';\n", "import", "Imports"
            if type_key == "export":
                exp = name or "nouvelleExport"
                return f"export default {exp};\n", "import", "Imports"
            if type_key == "comment":
                return f"// {name}\n", "comment", "Commentaire"
            return f"// {name}\n", "other", name or "Vide"

        # ── C / C++ / Rust / Go / Java / Kotlin ───────────────────────
        if ext in ('c', 'cpp', 'cc', 'cxx', 'h', 'hpp', 'hxx', 'm', 'mm', 'rs', 'go', 'java', 'kt'):
            if type_key == "function":
                fn = name or "nouvelle_fonction"
                return f"void {fn}(void) {{\n    \n}}\n", "function", fn
            if type_key == "class":
                st = name or "NomStruct"
                return f"struct {st} {{\n    \n}};\n", "class", st
            if type_key == "include":
                header = name or "stdio.h"
                return f'#include "{header}"\n', "import", "Preprocessor / Includes"
            if type_key == "define":
                macro = name or "NOM_MACRO"
                return f"#define {macro}\n", "import", "Preprocessor / Includes"
            if type_key == "comment":
                return f"// {name}\n", "comment", "Commentaire"
            return f"// {name}\n", "other", name or "Vide"

        # ── Shell / Bash ───────────────────────────────────────────────
        if ext in ('sh', 'bash', 'zsh', 'fish'):
            if type_key == "function":
                fn = name or "nouvelle_fonction"
                return f"{fn}() {{\n    \n}}\n", "function", fn
            if type_key == "logic_block":
                cond = name or "condition"
                return f"if [ {cond} ]; then\n    \nfi\n", "logic_block", f"Condition ({cond})"
            if type_key == "comment":
                return f"# {name}\n", "comment", "Commentaire"
            return f"# {name}\n", "other", name or "Vide"

        # ── Python / Ruby / Lua (et défaut générique) ─────────────────
        if type_key == "function":
            fn = name or "nouvelle_fonction"
            return f"def {fn}():\n    pass\n", "function", fn
        if type_key == "class":
            cl = name or "NouvelleClasse"
            return f"class {cl}:\n    pass\n", "class", cl
        if type_key == "import":
            mod = name or "module"
            return f"import {mod}\n", "import", "Imports"
        if type_key == "logic_block":
            cond = name or "condition"
            return f"if {cond}:\n    pass\n", "logic_block", f"Condition ({cond})"
        if type_key == "separator":
            title = name or "Section"
            return f"{'#' * 40}\n# {title}\n{'#' * 40}\n", "separator", t("ui3.010")
        if type_key == "comment":
            return f"# {name}\n", "comment", "Commentaire"
        return f"# {name}\n", "other", name or "Vide"

    def _find_selected_container_and_index(self):
        """§correctif « ajout bloqué au milieu du fichier » : détermine
        EXACTEMENT où insérer le nouveau bloc, comme le ferait un appui
        naturel sur Entrée à l'endroit où on se trouve — au lieu de
        toujours empiler à la toute fin du fichier (ancien comportement,
        obligeant à tout remonter à la main sur un fichier de 1000
        lignes). Se base sur le bloc actuellement sélectionné
        (self._selected_card, posé par _on_block_selected) : cherche son
        identité dans self.blocks, en descendant aussi dans les enfants
        (blocs imbriqués), et renvoie (liste_conteneur, index_juste_après)
        pour insérer juste après lui, créant l'espace nécessaire au bon
        endroit plutôt que de refuser l'ajout. Sans sélection (ou si le
        bloc sélectionné a disparu depuis), retombe sur la fin du niveau
        racine — comportement historique inchangé dans ce cas précis."""
        card = getattr(self, "_selected_card", None)
        target = card.block if card is not None else None
        if target is not None:
            def _search(blocks):
                for i, b in enumerate(blocks):
                    if b is target:
                        return blocks, i + 1
                    children = b.get("children")
                    if children:
                        found = _search(children)
                        if found is not None:
                            return found
                return None
            found = _search(self.blocks)
            if found is not None:
                return found
        return self.blocks, len(self.blocks)

    def _add_block_dialog(self, *_):
        if not self.current_file:
            return self.toast_cb(t("widgets/block_editor_view.py:1326:34"))
        dialog = Gtk.Dialog(title=t("widgets/block_editor_view.py:797:35"), transient_for=self.get_root())
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(420, 300)
        enable_window_controls(dialog, t("widgets/block_editor_view.py:r:1713:39"))
        content = dialog.get_content_area()
        set_margins(content, 12)
        content.set_spacing(8)
        content.append(Gtk.Label(label=t("widgets/block_editor_view.py:804:40"), xalign=0))
        type_combo = Gtk.ComboBoxText()
        ext = self.file_ext
        # Liste exhaustive et spécifique au type de fichier (extension) —
        # un projet Django mélange .py, .html/.jinja, .css, .js et parfois
        # du C, chacun avec ses propres briques de base (voir
        # _block_specs_for_ext / *_BLOCK_SPECS ci-dessus).
        specs = _block_specs_for_ext(ext)
        for label, _type_key, _placeholder in specs:
            type_combo.append_text(t_const(label, "widgets/block_editor_view.py"))
        type_combo.set_active(0)
        content.append(type_combo)
        content.append(Gtk.Label(label=t("widgets/block_editor_view.py:821:40"), xalign=0, margin_top=8))
        name_entry = Gtk.Entry()
        name_entry.set_placeholder_text(t_const(specs[0][2], "widgets/block_editor_view.py") or t("widgets/block_editor_view.py:823:41"))
        content.append(name_entry)

        def on_type_changed(*_):
            idx = type_combo.get_active()
            if 0 <= idx < len(specs):
                name_entry.set_placeholder_text(t_const(specs[idx][2], "widgets/block_editor_view.py") or t("widgets/block_editor_view.py:823:41"))
        type_combo.connect("changed", on_type_changed)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/block_editor_view.py:826:39"))
        btn_add = Gtk.Button(icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/block_editor_view.py:827:36"))
        btn_add.add_css_class("suggested-action")
        btn_box.append(btn_cancel)
        btn_box.append(btn_add)
        content.append(btn_box)

        def on_add(*_):
            idx = type_combo.get_active()
            if not (0 <= idx < len(specs)):
                idx = 0
            _label, type_key, _placeholder = specs[idx]
            raw_name = name_entry.get_text().strip()
            code, btype, display_name = self._generate_new_block(ext, type_key, raw_name)

            container, pos = self._find_selected_container_and_index()
            nouveau = {
                "type": btype, "name": display_name, "code": code,
                "start": pos, "end": pos,
                "children": []
            }
            container.insert(pos, nouveau)
            self._push_state()
            self._render_blocks()
            self._reveal_block(nouveau)
            self._modified = True
            self.toast_cb(tf("widgets/block_editor_view.py:1384:28", display_name))
            dialog.destroy()

        btn_add.connect("clicked", on_add)
        btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        dialog.present()

    # ── UNDO / REDO ──────────────────────────────────────────────────
    def _push_state(self):
        self.undo_stack.append("".join(b["code"] for b in self.blocks))
        if len(self.undo_stack) > self.max_history:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def _undo(self, *_):
        if len(self.undo_stack) > 1:
            self.redo_stack.append(self.undo_stack.pop())
            self._restore_state(self.undo_stack[-1])
            self._modified = True
            self.toast_cb(t("widgets/block_editor_view.py:1403:27"))

    def _redo(self, *_):
        if self.redo_stack:
            state = self.redo_stack.pop()
            self.undo_stack.append(state)
            self._restore_state(state)
            self._modified = True
            self.toast_cb(t("widgets/block_editor_view.py:1411:27"))

    def _restore_state(self, state: str):
        self.blocks = parse_blocks(state, str(self.current_file) if self.current_file else "", strict=self._compact_mode)
        self._render_blocks()

    # ── FILE LOADING ─────────────────────────────────────────────────
    def _media_viewable(self, path: Path) -> bool:
        """Image/audio/vidéo affichés par MediaViewer, où qu'ils soient sur le disque (pas seulement dans le projet).
        Une bibliothèque absente n'écarte pas le fichier : le viewer dit quel paquet installer."""
        return path.suffix.lower().lstrip(".") in MEDIA_EXTS

    def _pdf_viewable(self, path: Path) -> bool:
        """PDF affichable nativement (Poppler installé)."""
        return path.suffix.lower() == ".pdf" and try_import_poppler() is not None

    def _viewer_kind(self):
        """"pdf" / "media" si le fichier courant est affiché dans un viewer (Poppler / MediaViewer), sinon None."""
        if self.current_file is None:
            return None
        for name, kind in (('_pdf_view', 'pdf'), ('_media_view', 'media')):
            if hasattr(self, name) and getattr(self, name).get_visible():
                return kind
        return None

    def _media_is_open(self) -> bool:
        """Vrai si le fichier courant est affiché dans un viewer média/PDF (pas de blocs à écrire : ne jamais sauvegarder dessus)."""
        return self._viewer_kind() is not None

    def _hide_editor_widgets(self):
        """Masque la zone blocs / l'éditeur mono / l'aperçu Markdown (le viewer média ou PDF prend leur place)."""
        self.scroll.set_visible(False)
        self.block_search_entry.set_visible(False)
        if hasattr(self, '_mono_scroll'):
            self._mono_scroll.set_visible(False)
            self._mono_search_bar.set_visible(False)
            self.btn_mono_search.set_visible(False)
        if hasattr(self, '_md_preview_view'):
            self._md_preview_view.set_visible(False)

    def _viewer_open(self) -> bool:
        """Un viewer PDF/média est affiché (indépendant de current_file)."""
        return any(hasattr(self, n) and getattr(self, n).get_visible() for n in ('_pdf_view', '_media_view'))

    def _restore_editor_widgets(self):
        """Réaffiche la vue d'édition du mode courant (blocs ou mono) quand un viewer s'en va."""
        mono = self._mono_mode and hasattr(self, '_mono_scroll')
        self.scroll.set_visible(not mono)
        self.block_search_entry.set_visible(not mono)
        if hasattr(self, '_mono_scroll'):
            for w in (self._mono_scroll, self._mono_search_bar, self.btn_mono_search):
                w.set_visible(mono)

    def _set_viewer_chrome(self, on: bool):
        """Viewer ouvert : cache ce qui parle des blocs du fichier précédent (boutons, compteurs, bandeau C/C++) ;
        à la sortie, le réaffiche (les boutons css / aperçu Markdown sont reposés par le fichier qui s'ouvre)."""
        if on:
            self._toolbar_rows.set_visible(False)
            self._c_danger_banner.set_revealed(False)
            self._c_danger_hits = []
            for w in (self._stats_row, self.btn_css, self.btn_md_preview, self.btn_md_nocode, self.btn_file_nocode, self.btn_py_notebook):
                w.set_visible(False)
        else:
            self._toolbar_rows.set_visible(not self.btn_toggle_toolbar_rows.get_active())
            self._stats_row.set_visible(True)
        self.btn_toggle_toolbar_rows.set_sensitive(not on)
        if getattr(self, "btn_stats", None):
            self.btn_stats.set_sensitive(not on)

    def _clear_editor_content(self):
        """Vide blocs, cartes (animations arrêtées), tampon mono et historique : plus aucun reste du fichier précédent."""
        self.blocks = []
        self._render_blocks()
        if hasattr(self, '_mono_buf'):
            self._mono_set_text("")
        self.undo_stack, self.redo_stack = [], []
        self._modified = False

    def _enter_viewer_state(self, path: Path):
        """Un viewer prend la place de l'éditeur. Le texte en mémoire est déjà dans le contexte de l'onglet quitté
        (load_file → _leave_active_tab) : on le vide, il ne doit jamais pouvoir être écrit sur le média."""
        self._hide_editor_widgets()
        self._set_viewer_chrome(True)
        self._clear_editor_content()
        if self.status_update_cb:
            self.status_update_cb(str(path))

    def _show_pdf_viewer(self, path: Path) -> bool:
        """Affiche le PDF avec Poppler. False (interface inchangée) si le fichier est illisible ou chiffré."""
        Poppler = try_import_poppler()
        if Poppler is None:
            return False
        if not hasattr(self, '_pdf_view'):
            self._pdf_view = PdfViewer(Poppler)
            self.append(self._pdf_view)
        if not self._pdf_view.load(path):
            return False
        self._enter_viewer_state(path)
        self._stop_media_view()
        self._pdf_view.set_visible(True)
        GLib.idle_add(self._pdf_view.focus_pages)  # focus clavier : flèches/PgUp/PgDn défilent le PDF
        return True

    def _hide_pdf_viewer(self):
        if hasattr(self, '_pdf_view') and self._pdf_view.get_visible():
            self._pdf_view.set_visible(False)
            self._pdf_view.clear()

    def _show_media_viewer(self, path: Path):
        """Affiche image, vidéo ou son dans MediaViewer (OpenCV / MoviePy / PyDub) à la place de la zone blocs."""
        self._enter_viewer_state(path)
        self._hide_pdf_viewer()
        if not hasattr(self, '_media_view'):
            self._media_view = MediaViewer()
            self.append(self._media_view)
        self._media_view.set_visible(True)
        self._media_view.open(path)

    def _hide_media_viewer(self):
        """Sortie propre de tout viewer (fermeture, changement de fichier) : PDF libéré, média coupé, puis la vue
        d'édition et les boutons reviennent. Sans effet si aucun viewer n'est affiché."""
        was_open = self._viewer_open()
        self._hide_pdf_viewer()
        self._stop_media_view()
        if was_open:
            self._set_viewer_chrome(False)
            self._restore_editor_widgets()

    def _stop_media_view(self):
        if hasattr(self, '_media_view') and self._media_view.get_visible():
            self._media_view.set_visible(False)
            self._media_view.stop()  # coupe son, vidéo et animation en cours

    def _drop_media_view(self):
        """Plus aucun média ouvert : retire le viewer et libère ses décodeurs (FFmpeg, flux audio) au lieu de le garder caché."""
        view = getattr(self, '_media_view', None)
        if view is not None and not view.get_visible():
            view.close()
            self.remove(view)
            del self._media_view

    @staticmethod
    def _looks_binary(path: Path, sample_size: int = 8192) -> bool:
        """Heuristique standard (même principe que `grep -I`/git) : un fichier
        texte ne contient normalement aucun octet nul dans ses premiers
        kilo-octets. Évite de charger en mémoire un gros binaire juste pour
        détecter l'échec de décodage UTF-8 en aval."""
        try:
            with open(path, "rb") as f:
                chunk = f.read(sample_size)
            return b"\x00" in chunk
        except Exception:
            return False

    def _propose_open_with(self, path: Path):
        """Fichier non éditable ici (binaire ou non-UTF-8) : au lieu d'un simple
        message d'erreur, on propose de l'ouvrir avec une application externe —
        le même dialogue « Ouvrir avec… » que dans l'explorateur de fichiers,
        déjà root-safe (relance dans la session graphique de l'utilisateur réel
        via as_session_user, jamais l'appli externe en root)."""
        if self._left_tab:
            self._activate_tab(self._left_tab)  # l'onglet quitté pour ce fichier est rétabli : l'écran ne change pas
        elif not self.active_tab_path:
            self.current_file = None
            self.file_label.set_text(tf("widgets/block_editor_view.py:953:35", path.name))
        self.toast_cb(tf("widgets/block_editor_view.py:1638:24", path.name))
        show_open_with_dialog(self.get_root(), str(path), show_toast=self.toast_cb)

    def _open_external_file(self, *_):
        """Sélecteur de fichier libre (aucun filtre de dossier) : contrairement à
        FilePanel qui ne montre que project_root, on peut ici pointer n'importe
        quel chemin du système. load_file() ne dépend déjà pas du projet."""
        Gtk.FileDialog(title=t("widgets/block_editor_view.py:1645:30")).open(self.get_root(), None, self._on_external_file_selected)

    def _on_external_file_selected(self, dialog, result):
        try:
            file = dialog.open_finish(result)
            if not file:
                return
            path = Path(file.get_path())
        except Exception as e:
            global_log(tf("widgets/block_editor_view.py:log:1997:23", type(e).__name__, e))
            return
        self.load_file(path)

    # ── Scanner C/C++ dangereux ───────────────────────────────────────────────

    def _run_c_danger_scan(self, content: str, path: "Path"):
        """Scanne `content` et met à jour le bandeau si des patterns dangereux
        sont trouvés. Appelé depuis load_file._on_done (thread GTK).
        Ne bloque pas l'édition — signal uniquement."""
        if not CDangerScanner.is_c_file(self.file_ext):
            # Fichier non C/C++ : masquer le bandeau si visible
            self._c_danger_hits = []
            self._c_danger_banner.set_revealed(False)
            return
        hits = self._c_danger_scanner.scan(content, str(path))
        self._c_danger_hits = hits
        if not hits:
            self._c_danger_banner.set_revealed(False)
            return
        # Résumé : compte par catégorie (ex. "Buffer overflow (3), Memory leak (2)")
        from collections import Counter
        cats = Counter(h.category for h in hits)
        summary_parts = [f"{cat} ({n})" for cat, n in cats.most_common(4)]
        summary = ", ".join(summary_parts)
        if len(cats) > 4:
            summary += f" +{len(cats) - 4} autres"
        n = len(hits)
        self._c_danger_banner.set_title(
            tf("widgets/block_editor_view.py:g:1956:12", n, 's' if n > 1 else '', summary)
        )
        self._c_danger_banner.set_revealed(True)

    def _on_c_danger_details(self, *_):
        """Ouvre un dialogue listant tous les patterns détectés avec leur ligne,
        leur nom et l'explication du risque — aucune action, lecture seule."""
        hits = self._c_danger_hits
        if not hits:
            return
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=tf("ui.020", len(hits), 's' if len(hits) > 1 else ''),
            body=t("widgets/block_editor_view.py:g:1969:17"),
        )
        # Liste scrollable dans un TextView (plus lisible qu'une longue body)
        tv = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                          monospace=True, top_margin=8, bottom_margin=8,
                          left_margin=12, right_margin=12)
        buf = tv.get_buffer()
        lines = []
        current_cat = None
        for h in sorted(hits, key=lambda x: (x.category, x.line)):
            if h.category != current_cat:
                if current_cat is not None:
                    lines.append("")
                lines.append(f"▶ {h.category}")
                current_cat = h.category
            lines.append(tf("ui3.040", format(h.line, '4d'), h.pattern_name))
            lines.append(f"            {h.excerpt}")
            lines.append(f"            → {h.explanation}")
        buf.set_text("\n".join(lines))
        sw = Gtk.ScrolledWindow(child=tv, min_content_height=320, min_content_width=580,
                                hscrollbar_policy=Gtk.PolicyType.NEVER,
                                overlay_scrolling=False)
        dlg.set_extra_child(sw)
        dlg.add_response("ok", t("widgets/block_editor_view.py:g:1993:31"))
        dlg.set_close_response("ok")
        dlg.connect("response", lambda d, _r: d.close())
        dlg.present()

    def goto_line(self, line: int):
        """Amène la ligne `line` (1-based) à l'écran : mode fichier entier = curseur ; sinon bloc le plus précis qui la contient, sélectionné."""
        if line < 1:
            return
        if self._mono_mode and hasattr(self, '_mono_buf'):
            self._mono_buf.place_cursor(self._mono_buf.get_iter_at_line(line - 1)[1])
            return self._mono_view.scroll_to_mark(self._mono_buf.get_insert(), 0.1, True, 0.5, 0.3)
        hit = [c for c in self._cards if c.block.get("start", 1) <= line - 1 <= c.block.get("end", -1)]
        if not hit and not self._search_all:   # la ligne est dans un autre lot : on affiche ce lot
            cible = [b for b, _l in self._flat_items() if b.get("start", 1) <= line - 1 <= b.get("end", -1)]
            if cible and self._reveal_block(cible[-1]):
                hit = [c for c in self._cards if c.block.get("start", 1) <= line - 1 <= c.block.get("end", -1)]
        if hit and hit[-1] is not self._selected_card:
            self._on_block_selected(hit[-1])
        if hit:   # après l'allocation des cartes : position de la carte dans la zone défilante
            GLib.idle_add(lambda c=hit[-1]: (p := c.translate_coordinates(self.blocks_box, 0, 0)) and self.scroll.get_vadjustment().set_value(p[1]) and False)
            GLib.idle_add(self._focus_card, hit[-1])   # comme un clic sur le bloc : le focus clavier est sur son en-tête (flèches, Entrée, Suppr)

    def _focus_card(self, card):
        """Donne le focus au bloc comme le fait un clic (BlockCard._on_header_click) ; la fenêtre de l'éditeur est ramenée devant
        si l'ouverture vient d'un dialogue (livre des docstrings, fiche), sinon le focus resterait dans ce dialogue."""
        try:
            root = card.get_root()
            if root is not None and hasattr(root, "present") and not root.is_active(): root.present()
            card.header.grab_focus()
        except Exception:
            signaler_erreur()
        return False

    def load_file(self, path: Path, line: int = 0):
        self._goto_pending = line
        if not path.exists():
            self.toast_cb(tf("widgets/block_editor_view.py:1660:28", path.name))
            return

        # L'onglet actif est quitté (contexte sauvegardé) AVANT tout changement d'état, sauf si le fichier part vers
        # « Ouvrir avec... » : dans ce cas rien ne bouge à l'écran.
        binary = not (self._pdf_viewable(path) or self._media_viewable(path)) and self._looks_binary(path)
        if not binary:
            self._leave_active_tab(str(path))
            from .. import etat_session
            etat_session.noter_fichier(path)   # « dernier fichier ouvert », repris au démarrage

        # PDF : Poppler natif ; illisible/chiffré -> « Ouvrir avec... »
        if self._pdf_viewable(path):
            self._exit_md_preview()  # avant l'affichage : il réaffiche la zone d'édition
            if self._show_pdf_viewer(path):
                self.current_file = path
                self.file_label.set_text(f"📄  {path.name}")
                self._add_tab(str(path))
            else:
                self._propose_open_with(path)
            return

        # Image/audio/vidéo : MediaViewer intégré
        if self._media_viewable(path):
            self.current_file = path
            self.file_label.set_text(f"📄  {path.name}")
            self._exit_md_preview()
            self._show_media_viewer(path)
            self._add_tab(str(path))
            return

        if binary:
            self._propose_open_with(path)
            return

        # Cacher le viewer media si on revient vers un fichier texte
        self._hide_media_viewer()

        self.current_file = path
        self.file_label.set_text(f"📄  {path.name}")
        self.file_ext = path.suffix.lower().replace('.', '')
        self._maj_btn_compile_py()
        self.css_file = None
        self._modified = False
        
        if path.suffix == '.py':
            linked_css = path.with_suffix('.css')
            if linked_css.exists():
                self.css_file = linked_css
                self.btn_css.set_tooltip_text(linked_css.name)
                self.btn_css.set_visible(True)
            else:
                self.btn_css.set_visible(False)
        else:
            self.btn_css.set_visible(False)

        is_markdown = self.file_ext in ("md", "markdown")
        self.btn_md_preview.set_visible(is_markdown)
        self.btn_md_nocode.set_visible(is_markdown)
        self._maj_boutons_fichier()
        if not is_markdown and self.btn_md_preview.get_active():
            # Fichier changé pour un type non-Markdown : on sort de l'aperçu
            # sans redéclencher inutilement le rendu.
            self.btn_md_preview.handler_block_by_func(self._toggle_md_preview)
            self.btn_md_preview.set_active(False)
            self.btn_md_preview.handler_unblock_by_func(self._toggle_md_preview)
            self._exit_md_preview()

        # Lecture disque + parsing en blocs (regex sur tout le contenu) —
        # coûteux sur un gros fichier : lancé sur un thread d'arrière-plan
        # (async_utils.run_async) pour ne jamais geler l'interface pendant
        # l'ouverture, avec la même stratégie que _bg_parse plus haut dans
        # ce fichier (§4 : ne jamais dupliquer un mécanisme — juste
        # réutilisé ici via le helper commun). Jeton de fraîcheur simple
        # (_load_token) : si l'utilisateur ouvre un autre fichier avant que
        # celui-ci ait fini de charger, le résultat obsolète est ignoré au
        # lieu d'écraser l'éditeur avec le mauvais contenu.
        self._load_token = getattr(self, "_load_token", 0) + 1
        token = self._load_token
        compact_mode = self._compact_mode

        def _work():
            content = path.read_text(encoding="utf-8")
            blocks = parse_blocks(content, str(path), strict=compact_mode)
            return content, blocks

        def _on_done(result):
            if token != self._load_token:
                return  # un autre fichier a été ouvert entre-temps
            content, blocks = result
            self.blocks = blocks
            self._page_start, self._page_stack = 0, []   # nouveau fichier : on repart du premier lot
            self._push_state()
            self._render_blocks()

            # ── Scan C/C++ dangereux ────────────────────────────────────────
            # Lancé après le rendu des blocs pour ne pas ralentir l'affichage.
            # Résultat affiché dans le bandeau Adw.Banner (lecture seule).
            self._run_c_danger_scan(content, path)

            if is_markdown and self.btn_md_preview.get_active():
                self._refresh_md_preview()

            # Rafraîchir le mode mono si actif
            if self._mono_mode and hasattr(self, '_mono_buf'):
                lang = resolve_gtksource_language(get_gtksource_lang_id(self.file_ext))
                if lang:
                    self._mono_buf.set_language(lang)
                colorier_tampon(self._mono_buf, get_gtksource_lang_id(self.file_ext))
                self._mono_set_text(content)

            # Count lines
            line_count = content.count('\n') + 1
            self._signaler_fichier(nb_lignes(content))

            # Update status bar
            if self.status_update_cb:
                self.status_update_cb(str(path), f"{line_count} lignes")

            if self._get_config_cb:
                memory_record(self._get_config_cb(), str(path.parent), str(path), action="open")

            self._add_tab(str(path))
            self.goto_line(self._goto_pending)

        def _on_error(exc):
            if token != self._load_token:
                return
            if isinstance(exc, UnicodeDecodeError):
                # Extension "texte" mais contenu non décodable (ou faux positif
                # de l'heuristique ci-dessus) : même traitement, on propose
                # l'ouverture externe plutôt qu'une erreur bloquante inexploitable.
                self._propose_open_with(path)
                return
            self.file_label.set_text(tf("widgets/block_editor_view.py:1013:39", exc))
            global_log(tf("widgets/block_editor_view.py:log:2200:23", exc))
            # Comportement identique à l'ancienne version synchrone : une
            # erreur autre que UnicodeDecodeError n'empêchait pas l'ajout
            # de l'onglet (juste le label d'erreur affiché à la place).
            self._add_tab(str(path))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _open_linked_css(self, *_):
        if self.css_file and self.css_file.exists():
            self._save_file()
            self.load_file(self.css_file)
            self.toast_cb(f"🎨 {self.css_file.name}")

    # ── BLOCK RENDERING ──────────────────────────────────────────────
    # Marge intérieure de la zone des blocs (set_margins(self.blocks_box, 16)) et espacement entre cartes.
    _BOX_MARGIN, _BOX_SPACING, _PAGE_FALLBACK = 16, 8, 6

    def _flat_items(self):
        """Liste à plat [(bloc, niveau)] dans l'ordre d'affichage (parent puis enfants), blocs vides ignorés ;
        attribue aussi `hierarchical_id` (1, 1.1, 1.2, 2…) à TOUS les blocs, affichés ou non."""
        out = []
        # Sous-blocs d'un bloc étendu (block_expand.py) : ils restent dans self.blocks comme blocs contigus, mais portent
        # `_xpath` (chemin des groupes). Ils s'affichent donc indentés, numérotés comme des enfants (3 -> 3.1, 3.2 ...) sans
        # décaler la numérotation des blocs suivants ; le premier de chaque groupe reçoit le bouton « Compresser ».
        self._xfirst_ids = set()
        labels, counters, seen_first = {}, {}, set()

        def label_of(path):
            if path not in labels:
                parent = path[:-1]
                prefix = label_of(parent) if parent else ""
                counters[parent] = counters.get(parent, 0) + 1
                labels[path] = f"{prefix}.{counters[parent]}" if prefix else str(counters[parent])
            return labels[path]

        def block_id(path):
            prefix = label_of(path) if path else ""
            counters[path] = counters.get(path, 0) + 1
            return f"{prefix}.{counters[path]}" if prefix else str(counters[path])

        def walk(blocks, level, prefix):
            index = 0
            for block in blocks:
                if not block.get("code", "").strip():
                    continue
                index += 1
                block["hierarchical_id"] = f"{prefix}.{index}" if prefix else str(index)
                out.append((block, level))
                if block.get("children"):
                    walk(block["children"], level + 1, block["hierarchical_id"])

        for block in self.blocks:
            if not block.get("code", "").strip():
                continue
            path = tuple(block.get("_xpath") or ())
            block["hierarchical_id"] = block_id(path)
            # L'en-tête d'un bloc étendu (la classe / fonction elle-même, avec « Compresser ») reste au niveau de la racine ; seuls ses
            # sous-blocs sont décalés : on reconnaît d'un coup d'œil ce qui appartient à quelle classe / fonction (présentation seule).
            level = len(path) - (1 if path and block.get("_xhead") else 0)
            out.append((block, level))
            if path and path[-1] not in seen_first:
                seen_first.add(path[-1])
                self._xfirst_ids.add(id(block))
            if block.get("children"):
                walk(block["children"], level + 1, block["hierarchical_id"])
        return out

    def _make_card(self, block, level):
        card = BlockCard(
            block,
            self._on_block_save,
            self._on_block_delete,
            self._on_block_copy,
            self.file_ext,
            ai_engine=self.ai_engine,
            parent_window=self,
            on_compile_cb=self._open_c_compiler_for_block,
            on_select_cb=self._on_block_selected,
            on_multi_toggle_cb=None if self._deeper_ctx_cb else self._on_block_multi_toggle,
            on_use_ctx_cb=self._deeper_ctx_cb,
            on_expand_cb=None if self._deeper_ctx_cb else self._on_block_expand,
            on_collapse_cb=self._on_block_collapse if (id(block) in self._xfirst_ids and not self._deeper_ctx_cb) else None
        )
        if level > 0:
            card.set_margin_start(level * 20)
            card.add_css_class("child-block")
        return card

    def _viewport(self):
        """(hauteur, largeur) utilisables pour les cartes ; (0, 0) tant que la zone n'a pas été allouée."""
        h, w = self.scroll.get_height(), self.scroll.get_width()
        if h <= 0 or w <= 0:
            return 0, 0
        return h - 2 * self._BOX_MARGIN, w - 2 * self._BOX_MARGIN

    @staticmethod
    def _card_height(card, width):
        try:
            return card.measure(Gtk.Orientation.VERTICAL, max(width - card.get_margin_start(), 120))[1]
        except Exception:
            return 0

    def _render_page(self, items, start):
        """Ajoute les cartes de items[start:] tant qu'elles tiennent dans la zone (au moins une) ; renvoie l'indice de fin."""
        avail_h, avail_w = self._viewport()
        used, i = 0, start
        while i < len(items):
            block, level = items[i]
            card = self._make_card(block, level)
            self.blocks_box.append(card)
            if avail_h > 0:
                height = self._card_height(card, avail_w) + (self._BOX_SPACING if i > start else 0)
                if i > start and used + height > avail_h:
                    self.blocks_box.remove(card)          # ne tient plus : fait partie du lot suivant
                    break
                used += height
            self._cards.append(card)
            i += 1
            if avail_h <= 0 and i - start >= self._PAGE_FALLBACK:
                break                                      # zone pas encore allouée : lot provisoire, réajusté à l'allocation
        self._fit_h = avail_h
        return i

    def _count_fit_before(self, items, end):
        """Nombre de blocs (au moins 1) qui tiennent dans la zone en reculant depuis items[end-1] : début du lot précédent."""
        avail_h, avail_w = self._viewport()
        if avail_h <= 0:
            return min(end, self._PAGE_FALLBACK)
        used, k = 0, 0
        while end - k - 1 >= 0:
            block, level = items[end - k - 1]
            card = self._make_card(block, level)
            self.blocks_box.append(card)
            height = self._card_height(card, avail_w) + (self._BOX_SPACING if k else 0)
            self.blocks_box.remove(card)
            if k >= 1 and used + height > avail_h:
                break
            used += height
            k += 1
        return k

    def _render_blocks(self):
        for _b in self.blocks:  # instantané « code connu valide » pour la garde d'édition (_garde_edition)
            _b["_garde_code"] = _b.get("code", "")
        while child := self.blocks_box.get_first_child():
            self.blocks_box.remove(child)

        self._selected_card = None  # reset sélection au re-render
        items = self._flat_items()
        total = len(items)
        self.lbl_count.set_text(str(total))
        self._refresh_type_breakdown()
        # Arrêter les animations des cards précédentes avant de les détruire
        for _c in self._cards:
            _c.stop_float_animation()
        self._cards = []
        if self._search_all or total == 0:
            # Recherche en cours : tous les blocs sont rendus puis filtrés (un résultat peut être dans n'importe quel lot).
            for block, level in items:
                card = self._make_card(block, level)
                self.blocks_box.append(card)
                self._cards.append(card)
            self._page_start, self._page_end = 0, total
        else:
            self._page_start = max(0, min(self._page_start, total - 1))
            self._page_end = self._render_page(items, self._page_start)
        for card in self._cards:
            card.start_float_animation()
        self._items_total = total
        self._update_pager(total)

    # ── LOTS DE BLOCS ────────────────────────────────────────────────
    def _update_pager(self, total):
        paged = (not self._search_all) and total > 0 and (self._page_start > 0 or self._page_end < total)
        self._pager_needed = paged
        self._pager.set_visible(paged and self.scroll.get_visible())
        self.btn_page_prev.set_sensitive(self._page_start > 0)
        self.btn_page_next.set_sensitive(self._page_end < total)
        self.lbl_page.set_text(tf("widgets/block_editor_view.py:lots:position", self._page_start + 1, self._page_end, total))

    def _save_cards_quiet(self):
        """Referme (et donc enregistre) les blocs ouverts en édition, sans toast « enregistré »."""
        self._suppress_save_toast = True
        try:
            self._save_current_editor_state()
        finally:
            self._suppress_save_toast = False

    def _page_next(self):
        if self._search_all or self._page_end >= getattr(self, "_items_total", 0):
            return
        self._save_cards_quiet()                        # écrit les blocs ouverts en édition avant de changer de lot
        self._page_stack.append(self._page_start)
        self._page_start = self._page_end
        self._render_blocks()
        self.scroll.get_vadjustment().set_value(0)

    def _page_prev(self):
        if self._search_all or self._page_start <= 0:
            return
        self._save_cards_quiet()
        if self._page_stack:
            self._page_start = self._page_stack.pop()
        else:   # lot atteint par un saut (ligne, nouveau bloc…) : on recule du nombre de blocs qui tiennent
            items = self._flat_items()
            self._page_start = max(0, self._page_start - self._count_fit_before(items, self._page_start))
        self._render_blocks()
        self.scroll.get_vadjustment().set_value(0)

    def _reveal_block(self, block):
        """Affiche le lot qui contient `block` (nouveau bloc, résultat de recherche de ligne…). Renvoie True si re-rendu."""
        if self._search_all:
            return False
        items = self._flat_items()
        for idx, (b, _lvl) in enumerate(items):
            if b is block:
                if self._page_start <= idx < self._page_end:
                    return False
                self._page_stack = []
                self._page_start = idx
                self._render_blocks()
                return True
        return False

    def _on_blocks_viewport_resized(self, *_a):
        """Fenêtre redimensionnée / rangées masquées : réajuste (anti-rebond) le nombre de blocs du lot courant."""
        if self._refit_id is not None:
            GLib.source_remove(self._refit_id)

        def _fire():
            self._refit_id = None
            if self._search_all or not self.scroll.get_visible() or not self.blocks:
                return False
            avail_h = self._viewport()[0]
            if avail_h <= 0 or abs(avail_h - self._fit_h) < 24:
                return False
            if any(c.expanded for c in self._cards):    # jamais détruire un bloc en cours d'édition
                return False
            # ANTI-BOUCLE : la zone revient à la hauteur d'avant, juste après un ré-ajustement (va-et-vient provoqué par
            # le ré-affichage lui-même) : on garde l'affichage actuel au lieu de recommencer indéfiniment.
            avant, instant = getattr(self, "_fit_avant", (-1, 0))
            maintenant = GLib.get_monotonic_time()
            if abs(avail_h - avant) < 24 and maintenant - instant < 1_500_000:
                return False
            self._fit_avant = (self._fit_h, maintenant)
            self._render_blocks()
            return False
        self._refit_id = GLib.timeout_add(200, _fire)

    def _signaler_fichier(self, n: int):
        """Point rouge si le fichier dépasse la norme (1000 lignes). Signal seulement : rien n'est bloqué."""
        signaler(self.dot_fichier, n, "fichier")
        if getattr(self, "btn_stats", None):      # le point rouge est dans la bulle : le bouton le signale aussi
            (self.btn_stats.add_css_class if self.dot_fichier.get_visible() else self.btn_stats.remove_css_class)("error")
        self.lbl_lignes.set_text(tf("widgets/block_editor_view.py:stats:lignes", n))

    def _refresh_type_breakdown(self):
        """Nombre de blocs par type + total de lignes, du plus fréquent au plus rare."""
        from collections import Counter
        par_type = Counter(); lignes = Counter()
        for b in self._count_blocks(self.blocks):
            par_type[b.get("type", "?")] += 1
            lignes[b.get("type", "?")] += len((b.get("code") or "").splitlines())
        ordre = par_type.most_common()
        self.lbl_types.set_text(" · ".join(f"{t_} {n}" for t_, n in ordre))
        detail = "\n".join(f"{t_} : {n} bloc(s), {lignes[t_]} ligne(s)" for t_, n in ordre)
        if getattr(self, "_stats_en_bulle", False):
            self.lbl_types.set_text(detail)        # une ligne par type, avec ses lignes de code
        self.lbl_types.set_tooltip_text(detail)
        self.lbl_count.set_tooltip_text(detail)
        self._signaler_fichier(sum(nb_lignes(b.get("code")) for b in self.blocks))

    def _count_blocks(self, blocks):
        """Compte tous les blocs non-vides y compris les enfants."""
        for b in blocks:
            if not b.get("code", "").strip():
                continue
            yield b
            if b.get("children"):
                yield from self._count_blocks(b["children"])

    # ── BLOCK CALLBACKS ──────────────────────────────────────────────
    def _on_block_selected(self, card):
        """Toggle la sélection d'un bloc ; désélectionne le précédent."""
        if self._selected_card is card:
            # Clic sur le bloc déjà sélectionné → désélectionner
            card.set_selected(False)
            self._selected_card = None
        else:
            if self._selected_card:
                self._selected_card.set_selected(False)
            card.set_selected(True)
            self._selected_card = card

    def _garde_edition(self, block, new_code):
        """Garde-fou d'une édition de bloc : réaligne l'indentation si cela répare le fichier, sinon signale l'erreur.
        Renvoie (code_final, message_a_afficher_ou_None). Le fichier n'est jamais réécrit ici, seulement vérifié."""
        ancien = block.get("_garde_code")
        idx = next((i for i, b in enumerate(self.blocks) if b is block), None)
        if ancien is None or idx is None or not self.current_file or new_code == ancien:
            return new_code, None
        chemin = str(self.current_file)
        avant = "".join(b["code"] for b in self.blocks[:idx])
        apres = "".join(b["code"] for b in self.blocks[idx + 1:])
        corrige = code_guard.corriger_indentation_python(chemin, avant, ancien, new_code, apres)
        if corrige is not None:
            global_log(tf("code_garde:log_realigne", Path(chemin).name, block.get("name", "")))
            return corrige, t("code_garde:toast_realigne")
        pb = code_guard.diagnostiquer(avant + new_code + apres, chemin)
        if pb is None:
            return new_code, None
        if pb.fiable or code_guard.diagnostiquer(avant + ancien + apres, chemin) is None:
            detail = pb.detail or t("code_garde:detail_generique")
            global_log(tf("code_garde:log_erreur", Path(chemin).name, pb.ligne, detail))
            return new_code, tf("code_garde:toast_erreur", pb.ligne, detail)
        return new_code, None

    def _on_block_save(self, block, new_code):
        if not new_code.endswith('\n'):
            new_code += '\n'
        message_garde = None
        try:
            code_final, message_garde = self._garde_edition(block, new_code)
        except Exception:
            signaler_erreur()
            code_final = new_code
        block["code"] = code_final
        block["_garde_code"] = code_final
        if code_final != new_code:  # réalignement automatique : la carte relit le code corrigé
            GLib.idle_add(lambda: (self._render_blocks(), False)[1])
        self._push_state()
        self._refresh_type_breakdown()
        self._modified = True
        if message_garde:
            self.toast_cb(message_garde)
        elif not getattr(self, "_suppress_save_toast", False):
            self.toast_cb(t("widgets/block_editor_view.py:1862:27"))
        
        if self.current_file and self._get_config_cb:
            memory_record(self._get_config_cb(), str(self.current_file.parent), str(self.current_file), block.get("name"), "edit")

    def _on_block_delete(self, block):
        self.blocks.remove(block)
        self._push_state()
        self._render_blocks()
        self._modified = True
        self.toast_cb(t("widgets/block_editor_view.py:1872:23"))

    def _on_block_copy(self, code):
        Gdk.Display.get_default().get_clipboard().set(code)
        self.toast_cb(t("widgets/block_editor_view.py:1876:23"))

    def _on_block_expand(self, block):
        """Étend un bloc long en sous-blocs contigus. Présentation seule : le texte du fichier reste strictement identique
        (ni _push_state ni _modified), seule la façon de regrouper les lignes à l'écran change."""
        self._save_cards_quiet()                     # le code d'un bloc en édition inline est écrit avant la découpe
        idx = next((i for i, b in enumerate(self.blocks) if b is block), None)
        if idx is None:
            return
        gid = next(self._xcount)
        pieces = block_expand.split_block(block, self.file_ext, gid)
        if not pieces:
            return
        if not code_guard.concatenation_exacte((p["code"] for p in pieces), block["code"]):
            global_log(tf("code_garde:log_extension", block.get("name", "")))
            self.toast_cb(t("code_garde:toast_extension"))
            return
        self._xorigins[gid] = block
        self.blocks[idx:idx + 1] = pieces
        self._render_blocks()
        self._reveal_block(pieces[0])

    def _on_block_collapse(self, block):
        """Recompresse le groupe de sous-blocs dont `block` est le premier en un seul bloc (code = concaténation actuelle)."""
        path = block.get("_xpath") or []
        origin = self._xorigins.get(path[-1]) if path else None
        if origin is None:
            return
        self._save_cards_quiet()                     # les sous-blocs modifiés en ligne sont repris tels quels
        avant_liste = list(self.blocks)
        texte_avant = "".join(b["code"] for b in avant_liste)
        res = block_expand.collapse_group(self.blocks, path[-1], origin)
        if res is None:
            return
        if "".join(b["code"] for b in self.blocks) != texte_avant:  # ne devrait jamais arriver : on annule, rien n'est perdu
            self.blocks[:] = avant_liste
            global_log(tf("code_garde:log_extension", origin.get("name", "")))
            self.toast_cb(t("code_garde:toast_extension"))
            return
        merged, inner = res
        for g in (inner | {path[-1]}):
            self._xorigins.pop(g, None)
        self._render_blocks()
        self._reveal_block(merged)

    def _expand_all(self, *_):
        self._suppress_save_toast = True
        try:
            for card in self._cards:
                if not card.expanded:
                    card._toggle_edit()
        finally:
            self._suppress_save_toast = False

    def _collapse_all(self, *_):
        self._suppress_save_toast = True
        try:
            for card in self._cards:
                if card.expanded:
                    card._toggle_edit()
        finally:
            self._suppress_save_toast = False

    # ── SAVE ─────────────────────────────────────────────────────────
    def _save_file_as(self, *_):
        """Enregistrer une copie indépendante vers un chemin choisi par l'utilisateur."""
        if self._media_is_open():
            return
        dialog = Gtk.FileDialog(title=t("widgets/block_editor_view.py:1899:39"))
        if self.current_file:
            dialog.set_initial_name(self.current_file.name)
        dialog.save(self.get_root(), None, self._on_save_as_selected)

    def _on_save_as_selected(self, dialog, result):
        try:
            file = dialog.save_finish(result)
            if not file:
                return
            dest = Path(file.get_path())
        except Exception as e:
            global_log(tf("widgets/block_editor_view.py:log:2367:23", type(e).__name__, e))
            return
        # Récupérer le contenu courant (même logique que _save_file)
        if self._mono_mode and hasattr(self, '_mono_buf'):
            s = self._mono_buf.get_start_iter()
            e = self._mono_buf.get_end_iter()
            content = self._mono_buf.get_text(s, e, True)
        else:
            self._sync_open_cards()
            safe = []
            for b in self.blocks:
                code = b["code"]
                if not code.endswith('\n'):
                    code += '\n'
                safe.append(code)
            content = "".join(safe)
        if not self._garde_ecriture(content, dest):
            return
        from ..gy_machine import assurer_ecriture
        _ok, _msg = assurer_ecriture(dest)
        if not _ok:
            return self.toast_cb(_msg)
        try:
            dest.write_text(content, encoding="utf-8")
            self.toast_cb(tf("widgets/block_editor_view.py:1928:28", dest.name))
            if self.refresh_explorer_cb:
                self.refresh_explorer_cb()
        except Exception as e:
            self.toast_cb(tf("widgets/block_editor_view.py:1932:28", e))
            global_log(tf("widgets/block_editor_view.py:log:2389:23", e))

    def _garde_ecriture(self, nouveau, chemin):
        """True si l'écriture peut avoir lieu. Une RÉGRESSION (fichier valide sur disque, invalide après) est refusée avec le
        numéro de ligne ; un deuxième enregistrement identique force l'écriture (la sauvegarde .bak du projet reste faite)."""
        try:
            ancien = chemin.read_text(encoding="utf-8") if chemin.exists() else ""
        except Exception:
            signaler_erreur()
            ancien = None
        pb = code_guard.verifier_ecriture(str(chemin), nouveau, ancien)
        if pb is None:
            self._garde_refus = None
            return True
        detail = pb.detail or t("code_garde:detail_generique")
        if not pb.regression:  # déjà invalide avant l'édition : on signale, on n'empêche pas
            global_log(tf("code_garde:log_erreur", chemin.name, pb.ligne, detail))
            self.toast_cb(tf("code_garde:toast_erreur", pb.ligne, detail))
            return True
        empreinte = hash(nouveau)
        if getattr(self, "_garde_refus", None) == empreinte:
            self._garde_refus = None
            global_log(tf("code_garde:log_force", chemin.name, pb.ligne, detail))
            return True
        self._garde_refus = empreinte
        global_log(tf("code_garde:log_refus", chemin.name, pb.ligne, detail))
        self.toast_cb(tf("code_garde:toast_refus", pb.ligne, detail))
        return False

    @staticmethod
    def _ecrire_verifie(temp_path, contenu):
        """Écrit puis relit le fichier temporaire : le déplacement final n'a lieu que si le disque contient exactement `contenu`."""
        temp_path.write_text(contenu, encoding="utf-8")
        if temp_path.read_text(encoding="utf-8") != contenu:
            temp_path.unlink()
            raise IOError(t("code_garde:erreur_relecture"))

    def _save_file(self, *_):
        if not self.current_file:
            return self.toast_cb(t("widgets/block_editor_view.py:1937:34"))
        if self._media_is_open():
            return  # image/audio/vidéo/PDF : les blocs en mémoire sont ceux du fichier précédent, les écrire détruirait le média
        try:
            if not (self._mono_mode and hasattr(self, '_mono_buf')):
                self._sync_open_cards()   # blocs encore ouverts en édition : leur texte actuel est celui à écrire
            # En mode mono, récupérer le texte directement depuis l'éditeur unique
            if self._mono_mode and hasattr(self, '_mono_buf'):
                s = self._mono_buf.get_start_iter()
                e = self._mono_buf.get_end_iter()
                new_content = self._mono_buf.get_text(s, e, True)
                # Re-synchroniser les blocs pour que undo/redo reste cohérent
                self.blocks = parse_blocks(new_content, str(self.current_file), strict=self._compact_mode)
                self._mono_buf.set_modified(False)
            else:
                new_content = None
            if new_content is None:
                safe_blocks = []
                for b in self.blocks:
                    code = b["code"]
                    if not code.endswith('\n'):
                        code += '\n'
                    safe_blocks.append(code)
                new_content = "".join(safe_blocks)
            # Garde-fou AVANT toute écriture (et avant la sauvegarde .bak : un refus ne laisse aucun fichier résiduel)
            if not self._garde_ecriture(new_content, self.current_file):
                return
            from ..gy_machine import assurer_ecriture   # dossier en lecture seule (live) : remonté automatiquement avant d'écrire
            _ok, _msg = assurer_ecriture(self.current_file)
            if not _ok:
                return self.toast_cb(_msg)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            # Backup uniquement pour les fichiers du projet, pas les fichiers indépendants
            project_root = self.get_project_root_cb() if self.get_project_root_cb else None
            in_project = (
                project_root is not None
                and self.current_file.resolve().is_relative_to(Path(project_root).resolve())
            )
            if in_project and self.current_file.exists():
                backup_path = self.current_file.with_suffix(f".{timestamp}{self.current_file.suffix}.bak")
                shutil.copy2(self.current_file, backup_path)
            
            temp_path = self.current_file.with_suffix(f".{timestamp}.tmp")

            self._ecrire_verifie(temp_path, new_content)
            shutil.move(str(temp_path), str(self.current_file))
            self._signaler_fichier(nb_lignes(new_content))
            
            self._push_state()
            self._modified = False
            self.toast_cb(tf("widgets/block_editor_view.py:1975:28", self.current_file.name))
            if self.event_cb:
                try:
                    self.event_cb("file.saved", {"path": str(self.current_file)})
                except Exception:
                    signaler_erreur()
            if self.refresh_explorer_cb:
                self.refresh_explorer_cb()
                
        except Exception as e:
            self.toast_cb(tf("widgets/block_editor_view.py:1985:28", e))
            global_log(tf("widgets/block_editor_view.py:log:2445:23", e))

    def _run_current_file(self, *_):
        if not self.current_file:
            return self.toast_cb(t("widgets/block_editor_view.py:1990:34"))
        if self._media_is_open():
            return
        # Auto-save before running
        self._sync_open_cards()
        if self._modified:
            self._save_file()
            if self._modified:  # enregistrement refusé par le garde-fou ou échoué : on ne lance pas une ancienne version
                return
        if self.run_file_cb:
            self.run_file_cb(self.current_file)