"""Explorateur universel no-code — Serena
=============================================================================
Répond aux §§ 1/4/7/51 du PROMPT MAÎTRE CONSTRUCTEUR UNIVERSEL NO-CODE :

  § 1  L'utilisateur parcourt le code existant comme une bibliothèque.
  § 4  Parcours récursif : PROJET → PACKAGE → MODULE → CLASSE → FONCTION.
  § 7  Bouton EXPLIQUER disponible pour chaque opération. Bouton UTILISER
       retiré (demande explicite) : seuls Expliquer/Explorer/Insérer
       subsistent, l'appel se construit directement via 📥 Insérer.
  §51  Navigation complète : Projet → Langage/source → Fichier/module
       → Élément → Fonction/classe → Explication → Insertion.

Intégration — réutilise sans dupliquer (§§ 49/62) :
  - callable_operation.py     : abstraction commune (§3).
  - logic_module_analyzer     : Python AST + FunctionSchema (§§ 5/30).
  - native_module_analyzer    : C/C++ (§§ 15/30).
  - js_module_analyzer        : JavaScript (§§ 19/30).
  - shell_command_analyzer    : commandes système (§§ 11/13/35).
  - use_dialog.open_explain_dialog/read_code_slice : bouton EXPLIQUER (§7).
  - ai_engine.BlockAIEngine   : moteur IA existant (§§ 6/37).
  - config.set_margins : style GTK4/Adwaita (§50).

Conforme à :
  §32 : code inconnu → lecture seule, jamais détruit.
  §42 : erreur d'analyse → affiche la raison, conserve [Voir le code].
  §43 : scan à la demande, hors thread GTK principal pour /usr/include et /bin.
  §44 : pas d'exécution automatique — action explicite requise.
  §50 : style GTK4/Adwaita, set_margins.
"""
from __future__ import annotations
from ..ui_icons import tab_label_box

import os
import shutil
import threading
from pathlib import Path
from typing import Callable

import gi
from ..i18n import tf, t_const
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..async_utils import run_async
from ..config import global_log, set_margins, enable_window_controls
from ..i18n import t
from ..ui_icons import icon_button
from ..callable_operation import (
    CallableOperation, OperationParam,
    LANG_PYTHON, LANG_C, LANG_CPP, LANG_JS, LANG_HTML, LANG_CSS, LANG_COMMAND,
    BACKEND_OS_SYSTEM, BACKEND_SUBPROCESS, BACKEND_POPEN, BACKEND_C_SYSTEM, BACKEND_SHELL,
    inspect_python_module, inspect_python_class,
    from_python_function, from_native_function, from_js_function,
    from_command,
)
from .. import python_environment_analyzer as pyenv
from .. import gjs_support
from .django_project_utils import _IGNORED_DIRS
from . import expression_builder

# §2.2 : langage attendu par expression_builder ("python"/"c"/"js") pour
# chaque LANG_* de callable_operation.py — None pour les langages sans
# constructeur d'expression dédié (HTML/CSS/commande système), auquel
# cas aucun bouton "🧮" n'est proposé pour ce paramètre (l'échappatoire
# "Instruction ... simple" reste seule disponible, inchangée).
_EXPR_BUILDER_LANGUAGE = {
    LANG_PYTHON: "python",
    LANG_C: "c",
    LANG_CPP: "c",
    LANG_JS: "js",
}


# ── Sources de navigation (§§ 1/4/51) ────────────────────────────────────

_SOURCES = [
    ("🐍 Python — Modules installés",  "py_installed"),
    ("🐍 Python — Fichiers du projet",  "py_project"),
    ("⚙️ C/C++ — Fichiers du projet",   "c_project"),
    ("⚙️ C/C++ — /usr/include",         "c_system"),
    ("📜 JavaScript — Fichiers projet",  "js_project"),
    ("🌐 HTML — Fichiers projet",        "html_project"),
    ("💻 Commandes système ($PATH)",    "commands_path"),
]

# §demandé (19/09/2026) : la liste plate des 7 Sources ci-dessus est
# répartie en 3 onglets pour l'affichage — regroupement par NATURE de la
# source plutôt que par langage, cohérent avec la case « Limiter aux …
# déjà importés » (ci-dessous) qui distingue déjà py_installed/c_system
# des autres comme des sources « exhaustives » (tout l'environnement) :
#   - Projet     : ce qui est écrit dans les fichiers du projet lui-même
#                  (py_project, c_project, js_project, html_project).
#   - Bibliothèques installées : stdlib + paquets pip disponibles
#                  (py_installed).
#   - Système    : en-têtes C système et commandes shell disponibles sur
#                  la machine, hors du projet (c_system, commands_path).
# Un onglet sans aucune Source retenue (un appelant peut restreindre via
# `sources=`, voir plus bas) n'est simplement pas créé.
_SOURCE_GROUPS: list[tuple[str, str, list[str]]] = [
    ("folder-open-symbolic",        "Projet",                    ["py_project", "c_project", "js_project", "html_project"]),
    ("package-x-generic-symbolic",   "Bibliothèques installées",  ["py_installed"]),
    ("computer-symbolic",            "Système",                   ["c_system", "commands_path"]),
]


class UniversalBuilderDialog(Adw.Dialog):
    """Panneau d'exploration universelle no-code — Volet 1 (§ unification
    constructeurs) : un `Adw.Dialog` n'est PAS une fenêtre système, contrairement
    à l'ancien `Gtk.Window` utilisé ici auparavant. `present(parent_widget)`
    l'affiche comme un panneau superposé DANS la fenêtre du constructeur
    appelant (Models/Formulaires/Vues/Logique/Middleware-Celery/Templates),
    jamais dans une deuxième fenêtre séparée — même pattern déjà en place
    pour `_DiskScanDialog` (widgets/partition_picker_row.py), réutilisé ici
    à l'identique plutôt que réinventé.

    Flux : SOURCE → FICHIER/MODULE → ÉLÉMENT → OPÉRATION → EXPLIQUER/UTILISER.

    Chaque niveau est affiché dans un ListBox scrollable.  La navigation
    est récursive (classes → méthodes) sans limite de profondeur (§48).
    """

    _gy_stack_route = True  # page du stack principal, pas un panneau superposé (config._route_adw_dialog)

    def __init__(self, parent=None, project_root: Path | None = None,
                 log_callback: Callable | None = None,
                 ai_engine=None,
                 on_insert_code: Callable[[str, list[str]], None] | None = None,
                 sources: list[str] | None = None,
                 title: str | None = None,
                 target_language: str = "python"):
        super().__init__()
        # §correctif « dépendance dans le contexte du code C » : langage de
        # l'éditeur APPELANT (celui où le code généré va réellement
        # atterrir) — "python" (comportement historique, inchangé pour tous
        # les appelants existants) ou "c". Change UNIQUEMENT la génération
        # d'une commande système (backend Python os.system/subprocess.* vs
        # C system(), voir _get_backend ci-dessous) — jamais la syntaxe
        # d'appel d'une fonction Python/C/JS elle-même, déjà correcte quel
        # que soit l'appelant (CallableOperation.generate_call décide selon
        # op.language, pas selon l'éditeur cible).
        self.target_language = target_language
        # § demandé : en plein écran comme les autres fenêtres de l'app,
        # pas une taille fixe 1100x720. Un Adw.Dialog n'a pas de méthode
        # fullscreen() (ce n'est pas une Gtk.Window système, voir docstring
        # de la classe) — il se cale automatiquement sur la taille réelle
        # disponible dans la fenêtre parente dès que la largeur/hauteur
        # demandée la dépasse, même principe que `widen_preference_clamps`
        # (config.py) pour les Adw.Clamp : demander bien plus que l'espace
        # réellement disponible pour qu'il occupe tout ce qui existe.
        self.set_content_width(100000)
        self.set_content_height(100000)
        self.set_title(title or "🔭 Explorateur universel no-code")

        # ── Barre de titre + bouton fermer, même disposition que partout
        # ailleurs dans l'app (voir _DiskScanDialog / config._install_
        # failsafe_close_bar) : titre seul dans l'Adw.HeaderBar, bouton
        # « ✕ Fermer » posé juste en dessous, dans le contenu.
        toolbar_view = Adw.ToolbarView()

        close_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        close_row.set_halign(Gtk.Align.END)
        close_row.set_margin_top(8)
        close_row.set_margin_start(12)
        close_row.set_margin_end(12)
        from ..dialog_manager import install_minimize_button
        install_minimize_button(self, close_row)  # Réduire seul : la fermeture passe par le gestionnaire de contexte
        toolbar_view.add_top_bar(close_row)

        self.log = log_callback or global_log
        self.project_root = project_root
        self.ai_engine = ai_engine
        self.on_insert_code = on_insert_code   # callback(code, imports) → insertion dans l'éditeur
        # §3/§34 : un appelant (constructeur Models/Forme/Vues/Logique/
        # Middleware) peut restreindre les sources proposées — ex. un
        # bouton « ＋ Dépendance » n'a besoin que de Python/Commande/C-C++,
        # pas de JS/HTML projet. None = toutes les sources (comportement
        # historique du Control Panel, inchangé).
        self._sources = ([s for s in _SOURCES if s[1] in sources]
                          if sources is not None else _SOURCES)
        self._sources = [(t_const(_l, "widgets/universal_builder_dialog.py"), _k) for _l, _k in self._sources]

        self._current_source: str = ""
        self._current_ops: list[CallableOperation] = []
        # §correctif navigation bilatérale : la descente récursive (module
        # → sous-module/classe → méthode, header C → fonctions, dossier
        # /usr/include → sous-dossier) remplaçait toujours la liste
        # affichée sans qu'aucun chemin de retour n'existe — seule option
        # pour "remonter" : re-choisir la Source, ce qui repartait de sa
        # racine et perdait toute la profondeur parcourue. Cette pile
        # mémorise, à chaque descente d'un niveau, la liste d'opérations
        # affichée juste avant (voir _populate_nav_pushing / _on_nav_back) ;
        # remise à zéro uniquement quand une Source est (re)choisie, jamais
        # par un simple retour en arrière.
        self._nav_history: list[list[CallableOperation]] = []
        self._selected_op: CallableOperation | None = None
        self._param_entries: dict[str, Gtk.Widget] = {}
        # §64 : registre — toute opération affichée ou sélectionnée y est
        # indexée par son id réel, sans jamais dupliquer sa donnée source.
        # §4/§64 : registre PARTAGÉ du processus, pas une instance jetable
        # propre à cette fenêtre.
        self._registry = pyenv.get_shared_registry(project_root=project_root)

        # ── Layout principal ──────────────────────────────────────────
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        toolbar_view.set_content(root)
        self.set_child(toolbar_view)

        # §demandé (19/09/2026) : l'interface entière est répartie en 3
        # onglets pleine largeur/hauteur — « Liste » (Sources + éléments,
        # toute la place à la liste), « Paramètres » (formulaire + aperçu
        # + insertion, toute la place aux paramètres) et « Options
        # d'exploration » (backend, documentation, E/S, import, mode
        # d'utilisation...) — au lieu d'un Gtk.Paned où les lignes
        # d'options rognaient la zone des paramètres et la Source celle de
        # la liste. Même patron Gtk.Notebook que la Source ci-dessous.
        main_nb = Gtk.Notebook()
        main_nb.set_vexpand(True)
        main_nb.set_hexpand(True)
        root.append(main_nb)
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        opts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        opts_scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        opts_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        opts_scroll.set_child(opts)
        for _box in (left, right, opts):
            set_margins(_box, 8)
        self._main_nb, self._right_page = main_nb, right   # pages remplaçables par un dialogue dérivé (widgets/manuel_systeme.py)
        main_nb.append_page(left, tab_label_box("view-list-symbolic", "Liste"))
        main_nb.append_page(right, tab_label_box("view-grid-symbolic", t("widgets/universal_builder_dialog.py:g:227:71")))
        main_nb.append_page(opts_scroll, tab_label_box("preferences-system-symbolic", "Options d'exploration"))
        opts.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:238:37"),
                              xalign=0, css_classes=["dim-label"]))

        # ── Onglet Liste : navigation ─────────────────────────────────

        # §demandé (22/09/2026) : l'onglet « Liste » lui-même est réparti en 2 sous-onglets —
        # « Sources » (le choix de la Source, self._src_notebook) et « Éléments » (résultat de la
        # navigation, self._nav_list) — au lieu d'empiler les deux verticalement dans `left` : la
        # liste des Sources (hauteur fixe 120px) et la barre de recherche rognaient trop la place
        # réellement utile, celle de la liste des éléments. Même patron Gtk.Notebook que main_nb/
        # _src_notebook ci-dessus. Choisir une Source bascule automatiquement sur « Éléments »
        # (voir _on_source_selected) : la liste apparaît en pleine hauteur dès la sélection.
        self._list_notebook = Gtk.Notebook()
        self._list_notebook.set_vexpand(True)
        self._list_notebook.set_hexpand(True)
        left.append(self._list_notebook)
        sources_page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        elements_page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for _box in (sources_page, elements_page):
            set_margins(_box, 8)
        self._list_notebook.append_page(sources_page, tab_label_box("folder-symbolic", "Sources"))
        self._list_notebook.append_page(elements_page, tab_label_box("view-list-symbolic", t("widgets/universal_builder_dialog.py:g:250:91")))

        src_label = Gtk.Label(label=t("widgets/universal_builder_dialog.py:243:37"), xalign=0, css_classes=["heading"])
        sources_page.append(src_label)

        # §demandé (19/09/2026) : la Source est répartie en 3 onglets
        # (Projet / Bibliothèques installées / Système, voir
        # _SOURCE_GROUPS) plutôt qu'une seule liste plate de 7 entrées —
        # même patron Gtk.Notebook que le reste de l'app (widgets/
        # crypto_dialog.py, widgets/c_compiler_dialog.py...). Chaque
        # onglet garde son propre Gtk.ListBox scrollable ; la sélection
        # se comporte exactement comme avant (_on_source_selected est
        # branché à l'identique sur chacune), juste répartie sur
        # plusieurs listes plutôt qu'une seule.
        self._src_notebook = Gtk.Notebook()
        self._src_notebook.set_vexpand(True)
        self._src_notebook.set_hexpand(True)
        self._src_notebook.connect("switch-page", self._on_source_tab_switched)
        sources_page.append(self._src_notebook)
        # Une entrée par onglet réellement créé (un groupe entièrement
        # restreint par l'appelant via `sources=` n'a pas d'onglet) —
        # sert au clear de sélection cosmétique lors d'un changement
        # d'onglet (voir _on_source_tab_switched).
        self._src_listboxes: list[Gtk.ListBox] = []

        # §correctif « recherche basée sur les fichiers importés » : les
        # sources « Python — Modules installés » et « C/C++ — /usr/include »
        # dressent par défaut une liste EXHAUSTIVE (toute la stdlib+pip, ou
        # tout /usr/include) — le système historique reste inchangé par
        # défaut (case décochée). Cette case, quand cochée, restreint cette
        # même liste aux seuls modules/en-têtes RÉELLEMENT importés/inclus
        # quelque part dans les fichiers du projet (scan réel des `import`
        # Python et `#include` C, jamais une liste codée en dur) — pour
        # naviguer dans ce qui est pertinent à CE projet plutôt que dans
        # tout l'environnement. Visible seulement pour ces deux Sources
        # (voir _on_source_selected) ; sans effet sur les sources qui
        # scannent déjà les fichiers du projet eux-mêmes (py_project,
        # c_project, js_project, html_project) puisqu'elles ne listent que
        # ce qui EST dans le projet.
        self._imported_only_check = Gtk.CheckButton(
            label=t("widgets/universal_builder_dialog.py:282:19"))
        self._imported_only_check.set_visible(False)
        self._imported_only_check.connect("toggled", self._on_imported_only_toggled)
        opts.append(self._imported_only_check)

        nav_header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        nav_label = Gtk.Label(label=t("widgets/universal_builder_dialog.py:288:37"), xalign=0, css_classes=["heading"], hexpand=True)
        nav_header_row.append(nav_label)
        # §correctif navigation bilatérale : dépile self._nav_history d'un
        # cran par clic — autant de clics que de niveaux descendus pour
        # revenir à la racine de la Source. Grisé tant qu'aucune descente
        # n'a eu lieu (pile vide).
        self._btn_nav_back = icon_button(
            "back", css_classes=["flat"],
            tooltip_override=t("widgets/universal_builder_dialog.py:g:304:29"))
        self._btn_nav_back.set_sensitive(False)
        self._btn_nav_back.connect("clicked", self._on_nav_back)
        nav_header_row.append(self._btn_nav_back)
        elements_page.append(nav_header_row)

        # Barre de recherche
        self._search_entry = Gtk.SearchEntry(placeholder_text=t("widgets/universal_builder_dialog.py:303:63"))
        self._search_entry.connect("search-changed", self._on_search_changed)
        elements_page.append(self._search_entry)

        nav_scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        nav_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._nav_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE,
                                     css_classes=["boxed-list"])
        self._nav_list.connect("row-selected", self._on_op_selected)
        self._nav_list.set_filter_func(self._filter_nav)
        self._nav_list.set_sort_func(self._sort_nav)
        nav_scroll.set_child(self._nav_list)
        elements_page.append(nav_scroll)

        # ── Onglet Paramètres : détail + construction ─────────────────

        # En-tête opération
        self._op_title = Gtk.Label(label=t("widgets/universal_builder_dialog.py:319:42"),
                                   xalign=0, css_classes=["title-2"])
        self._op_title.set_wrap(True)
        right.append(self._op_title)

        self._op_meta = Gtk.Label(label="", xalign=0, css_classes=["dim-label"])
        self._op_meta.set_wrap(True)
        right.append(self._op_meta)

        # Séparateur
        right.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))

        # Boutons EXPLIQUER / UTILISER
        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._btn_explain = icon_button("explain")
        self._btn_explain.set_sensitive(False)
        self._btn_explain.connect("clicked", self._on_explain)
        btn_row.append(self._btn_explain)

        # §correctif « choix explicite » : un module/paquet sélectionné
        # s'affiche désormais en détail (comme n'importe quelle autre
        # opération) SANS que l'app ne décide elle-même de descendre dedans.
        # Ce bouton, visible uniquement pour ce cas, est l'UNIQUE façon de
        # descendre au niveau suivant (sous-modules/fonctions/classes) —
        # jamais déclenché par le simple fait de cliquer la ligne.
        self._btn_explore = icon_button("explore")
        self._btn_explore.set_visible(False)
        self._btn_explore.connect("clicked", self._on_explore_module)
        btn_row.append(self._btn_explore)

        left.append(btn_row)

        # Construction de l'appel (onglet Paramètres)
        build_label = Gtk.Label(label=t("widgets/universal_builder_dialog.py:352:39"), xalign=0, css_classes=["heading"])
        right.append(build_label)

        # Backend (commandes uniquement)
        self._backend_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._backend_row.set_visible(False)
        set_margins(self._backend_row, 4)
        self._backend_row.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:359:50")))
        self._backend_os = Gtk.CheckButton(label=t("widgets/universal_builder_dialog.py:360:50"))
        self._backend_sub = Gtk.CheckButton(label=t("widgets/universal_builder_dialog.py:361:51"))
        self._backend_sub.set_group(self._backend_os)
        self._backend_pop = Gtk.CheckButton(label=t("widgets/universal_builder_dialog.py:363:51"))
        self._backend_pop.set_group(self._backend_os)
        self._backend_sub.set_active(True)
        for cb in (self._backend_os, self._backend_sub, self._backend_pop):
            cb.connect("toggled", self._on_backend_changed)
            self._backend_row.append(cb)
        opts.append(self._backend_row)
        # §correctif « dépendance dans le contexte du code C » : bandeau
        # séparé, affiché UNIQUEMENT quand target_language == "c" (jamais
        # les deux bandeaux en même temps) — un seul backend a un sens en
        # C (system(), <stdlib.h>), donc pas de choix à proposer, juste un
        # rappel informatif de ce qui sera généré.
        self._backend_c_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._backend_c_row.set_visible(False)
        set_margins(self._backend_c_row, 4)
        self._backend_c_row.append(Gtk.Label(
            label=t("widgets/universal_builder_dialog.py:379:19"),
            css_classes=["dim-label"]))
        opts.append(self._backend_c_row)

        # Source de documentation pour « Expliquer » (commandes uniquement,
        # §Sources prises en charge) — même logique --help/-h vs man que
        # l'ancien dialogue autonome « Utiliser une commande système »
        # (bouton retiré depuis, cf. use_dialog.py) : aucune connaissance
        # inventée, seulement le texte réellement produit par la source
        # choisie.
        self._doc_source_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._doc_source_row.set_visible(False)
        set_margins(self._doc_source_row, 4)
        self._doc_source_row.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:392:53")))
        self._doc_src_help = Gtk.CheckButton(label=t("widgets/universal_builder_dialog.py:393:52"))
        self._doc_src_man = Gtk.CheckButton(label="man")
        self._doc_src_man.set_group(self._doc_src_help)
        self._doc_src_help.set_active(True)
        for cb in (self._doc_src_help, self._doc_src_man):
            cb.connect("toggled", self._on_doc_source_changed)
            self._doc_source_row.append(cb)
        opts.append(self._doc_source_row)

        # Entrées/sorties (commandes uniquement) — §correctif « capturer
        # aussi les entrées et les sorties, séquence d'interaction jamais
        # au hasard » : une commande interactive lit son entrée standard
        # plusieurs fois, dans un ordre précis (nom, puis confirmation,
        # puis mot de passe...) — chaque ligne saisie ici est envoyée
        # EXACTEMENT dans cet ordre, jamais devinée. os.system() ne
        # pouvant structurellement ni recevoir d'entrée programmatique ni
        # capturer sa sortie (il hérite le terminal), ces contrôles sont
        # désactivés pour ce backend plutôt que de générer un appel qui
        # ferait semblant de les honorer (voir _on_backend_changed).
        self._io_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self._io_box.set_visible(False)
        set_margins(self._io_box, 4)

        self._capture_check = Gtk.CheckButton(
            label=t("widgets/universal_builder_dialog.py:417:19"))
        self._capture_check.connect("toggled", lambda *_: self._refresh_preview())
        self._io_box.append(self._capture_check)

        stdin_label = Gtk.Label(
            label=t("widgets/universal_builder_dialog.py:422:18"),
            xalign=0, wrap=True, css_classes=["dim-label"])
        self._io_box.append(stdin_label)

        stdin_scroll = Gtk.ScrolledWindow(hexpand=True)
        stdin_scroll.set_min_content_height(60)
        stdin_scroll.set_max_content_height(100)
        stdin_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._stdin_view = Gtk.TextView(wrap_mode=Gtk.WrapMode.NONE, css_classes=["monospace"])
        self._stdin_view.get_buffer().connect("changed", lambda *_: self._refresh_preview())
        stdin_scroll.set_child(self._stdin_view)
        self._io_box.append(stdin_scroll)

        self._io_unsupported_label = Gtk.Label(
            label=t("widgets/universal_builder_dialog.py:437:18"),
            xalign=0, wrap=True, css_classes=["dim-label", "warning"])
        self._io_unsupported_label.set_visible(False)
        self._io_box.append(self._io_unsupported_label)

        opts.append(self._io_box)

        # Import Python — alias (`as`) et/ou import ciblé du symbole
        # (`from module import symbole [as alias]`) — un formulaire, jamais
        # un champ de code : l'utilisateur ne tape qu'un identifiant.
        # Visible uniquement pour une opération Python réellement rattachée
        # à un module (jamais pour une commande système / C / C++ / JS).
        self._import_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._import_row.set_visible(False)
        set_margins(self._import_row, 4)
        self._import_row.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:454:49")))
        self._alias_entry = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/universal_builder_dialog.py:455:70"))
        self._alias_entry.connect("changed", self._on_import_options_changed)
        self._import_row.append(self._alias_entry)
        self._import_as_symbol_check = Gtk.CheckButton(
            label=t("widgets/universal_builder_dialog.py:459:19"))
        self._import_as_symbol_check.connect("toggled", self._on_import_options_changed)
        self._import_row.append(self._import_as_symbol_check)
        opts.append(self._import_row)

        # §nouveau — réutiliser une fonction/méthode déjà existante :
        # « la passer comme objet » (référence sans appel, pour un
        # callback) et/ou « comme méthode » (l'appeler/la référencer
        # comme si elle appartenait à un objet réel du code appelant).
        # Visible pour toute opération où une fonction est une valeur de
        # première classe (Python/JS/C/C++) — jamais pour une commande
        # système ou un extrait HTML, qui n'ont pas d'équivalent honnête
        # (voir generate_reference, callable_operation.py).
        self._usage_mode_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._usage_mode_row.set_visible(False)
        set_margins(self._usage_mode_row, 4)
        self._usage_mode_row.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:475:53")))
        # CheckButton radio (mutuellement exclusifs) : gardés en texte seul —
        # une icône ne remplace pas utilement un choix textuel binaire ici.
        self._usage_call = Gtk.CheckButton(label=t("widgets/universal_builder_dialog.py:478:50"))
        self._usage_ref = Gtk.CheckButton(label=t("widgets/universal_builder_dialog.py:479:49"))
        self._usage_ref.set_group(self._usage_call)
        self._usage_call.set_active(True)
        for cb in (self._usage_call, self._usage_ref):
            cb.connect("toggled", self._on_usage_mode_changed)
            self._usage_mode_row.append(cb)
        opts.append(self._usage_mode_row)

        self._bound_object_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._bound_object_row.set_visible(False)
        set_margins(self._bound_object_row, 4)
        self._bound_object_row.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:490:55")))
        self._bound_object_entry = Gtk.Entry(
            hexpand=True, placeholder_text=t("widgets/universal_builder_dialog.py:492:44"))
        self._bound_object_entry.set_tooltip_text(
            t("widgets/universal_builder_dialog.py:494:12"))
        self._bound_object_entry.connect("changed", self._on_bound_object_changed)
        self._bound_object_row.append(self._bound_object_entry)
        opts.append(self._bound_object_row)

        self._assign_to_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._assign_to_row.set_visible(False)
        set_margins(self._assign_to_row, 4)
        self._assign_to_row.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:505:52")))
        self._assign_to_entry = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/universal_builder_dialog.py:506:74"))
        self._assign_to_entry.set_tooltip_text(t("widgets/universal_builder_dialog.py:507:48"))
        self._assign_to_entry.connect("changed", self._on_assign_to_changed)
        self._assign_to_row.append(self._assign_to_entry)
        opts.append(self._assign_to_row)

        # Formulaire des paramètres (généré dynamiquement)
        param_scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        param_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._param_scroll = param_scroll
        self._param_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(self._param_box, 4)
        param_scroll.set_child(self._param_box)
        right.append(param_scroll)

        # Aperçu code généré
        preview_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        preview_row.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:523:44"), css_classes=["dim-label"]))
        self._preview_label = Gtk.Label(label="", xalign=0, selectable=True,
                                        css_classes=["monospace"])
        self._preview_label.set_wrap(True)
        preview_row.append(self._preview_label)
        right.append(preview_row)

        # Bouton d'insertion
        insert_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._btn_insert = icon_button("insert_in_code", suggested=True)
        self._btn_insert.set_sensitive(False)
        self._btn_insert.connect("clicked", self._on_insert)
        insert_row.append(self._btn_insert)

        # §nouveau — « réutiliser comme méthode » (transformer une fonction
        # Python libre en méthode d'une classe existante) : produit le
        # texte de la méthode adaptée (self ajouté, réindenté), à insérer
        # dans le corps d'une classe cible via le curseur/bloc courant de
        # l'éditeur (même callback on_insert_code que pour un appel — §9).
        # Visible uniquement pour une fonction Python top-level (jamais
        # déjà une méthode, jamais un module/une commande).
        self._btn_insert_method = icon_button("generate_method")
        self._btn_insert_method.set_visible(False)
        self._btn_insert_method.connect("clicked", self._on_insert_as_method)
        insert_row.append(self._btn_insert_method)
        right.append(insert_row)

        # Barre de statut
        self._status = Gtk.Label(label="", xalign=0, css_classes=["dim-label"])
        set_margins(self._status, 4)
        root.append(self._status)

        # ── Remplissage liste sources ─────────────────────────────────
        self._populate_sources()

    # ─────────────────────────────────────────────────────────────────
    # Peuplement
    # ─────────────────────────────────────────────────────────────────

    def _populate_sources(self):
        for _sg_icon, tab_label, group_keys in _SOURCE_GROUPS:
            tab_label = t_const(tab_label, "widgets/universal_builder_dialog.py")
            group_sources = [(label, key) for label, key in self._sources
                              if key in group_keys]
            if not group_sources:
                continue
            page_scroll = Gtk.ScrolledWindow(vexpand=False, hexpand=True)
            page_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            page_scroll.set_min_content_height(120)
            listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE,
                                  css_classes=["boxed-list"])
            listbox.connect("row-selected", self._on_source_selected)
            for label, key in group_sources:
                row = Gtk.ListBoxRow()
                row._source_key = key  # type: ignore[attr-defined]
                lbl = Gtk.Label(label=label, xalign=0)
                set_margins(lbl, 4)
                row.set_child(lbl)
                listbox.append(row)
            page_scroll.set_child(listbox)
            self._src_listboxes.append(listbox)
            self._src_notebook.append_page(page_scroll, tab_label_box(_sg_icon, tab_label))

    def _on_source_tab_switched(self, notebook, page, page_num):
        # Cosmétique uniquement : évite qu'une ligne reste visuellement
        # sélectionnée dans l'onglet Source qu'on vient de quitter, une
        # fois qu'un autre onglet en a sélectionné une nouvelle — sans
        # incidence fonctionnelle (_current_source ne change que sur un
        # vrai "row-selected", jamais sur un simple changement d'onglet).
        active_listbox = page.get_child() if page is not None else None
        for listbox in self._src_listboxes:
            if listbox is not active_listbox:
                listbox.unselect_all()

    def _on_source_selected(self, listbox, row):
        if row is None:
            return
        key = row._source_key  # type: ignore[attr-defined]
        self._current_source = key
        # Nouvelle Source choisie = nouvelle racine de navigation : la pile
        # de retour en arrière n'a plus de sens (elle référencerait une
        # autre Source) — remise à zéro explicite, jamais implicite dans
        # _populate_nav (qui doit rester neutre vis-à-vis de l'historique,
        # sans quoi un simple retour en arrière effacerait les niveaux
        # encore plus hauts).
        self._nav_history = []
        self._btn_nav_back.set_sensitive(False)
        # La case « Limiter aux … importés » n'a de sens que pour les
        # sources exhaustives (stdlib+pip, /usr/include) — masquée ailleurs
        # pour ne pas laisser croire qu'elle filtrerait aussi py_project/
        # c_project/js_project/html_project (déjà scannés depuis le projet).
        self._imported_only_check.set_visible(key in ("py_installed", "c_system"))
        self._set_status(t("widgets/universal_builder_dialog.py:r:617:25"))
        self._clear_nav()
        self._clear_detail()
        # §demandé (22/09/2026) : choisir une Source bascule directement sur le sous-onglet
        # « Éléments » — la liste des résultats apparaît en pleine hauteur sans clic de plus.
        self._list_notebook.set_current_page(1)
        threading.Thread(target=self._load_source, args=(key,), daemon=True).start()

    def _on_imported_only_toggled(self, *_):
        # Rejoue le chargement de la Source actuellement affichée avec le
        # nouvel état de la case — même chemin que si l'utilisateur venait
        # de re-choisir cette Source (remise à zéro de la pile de retour,
        # puisqu'on repart de sa racine).
        if not self._current_source:
            return
        self._nav_history = []
        self._btn_nav_back.set_sensitive(False)
        self._set_status(t("widgets/universal_builder_dialog.py:r:634:25"))
        self._clear_nav()
        self._clear_detail()
        threading.Thread(
            target=self._load_source, args=(self._current_source,), daemon=True,
        ).start()

    def _load_source(self, key: str):
        ops: list[CallableOperation] = []
        error = ""
        only_imported = self._imported_only_check.get_active()
        try:
            if key == "py_installed":
                ops = self._load_py_installed(only_imported)
            elif key == "py_project":
                ops = self._load_py_project()
            elif key == "c_project":
                ops = self._load_c_project()
            elif key == "c_system":
                ops = self._load_c_system(only_imported)
            elif key == "js_project":
                ops = self._load_js_project()
            elif key == "html_project":
                ops = self._load_html_project()
            elif key == "commands_path":
                ops = self._load_commands()
        except Exception as exc:
            error = str(exc)
            self.log(tf("widgets/universal_builder_dialog.py:r:662:21", key, exc))

        GLib.idle_add(self._populate_nav, ops, error)

    # ── Scan des imports réels du projet (§correctif « recherche basée sur
    # les fichiers importés ») ─────────────────────────────────────────

    def _collect_project_python_imports(self) -> set[str]:
        """Modules racine réellement importés (`import x`, `from x import
        …`) dans les fichiers .py du projet — jamais une liste supposée.
        Les imports relatifs (`from . import …`, level > 0) sont ignorés :
        ils ne désignent pas un module installé. Lecture seule, tolérante
        aux fichiers illisibles ou en erreur de syntaxe (ignorés, pas
        bloquants pour le reste du scan)."""
        import ast as _ast
        names: set[str] = set()
        if not self.project_root:
            return names
        for path in self.project_root.rglob("*.py"):
            try:
                tree = _ast.parse(path.read_text(errors="replace", encoding="utf-8"), filename=str(path))
            except (SyntaxError, OSError, UnicodeDecodeError):
                continue
            for node in _ast.walk(tree):
                if isinstance(node, _ast.Import):
                    for alias in node.names:
                        names.add(alias.name.split(".")[0])
                elif isinstance(node, _ast.ImportFrom):
                    if node.level or not node.module:
                        continue  # import relatif — pas un module installé
                    names.add(node.module.split(".")[0])
        return names

    def _collect_project_c_includes(self) -> set[str]:
        """En-têtes réellement inclus (`#include <x>` / `#include "x"`)
        dans les fichiers C/C++ du projet — chemin d'include complet ET nom
        de fichier seul mémorisés (ex. "sys/types.h" ET "types.h"), pour
        matcher aussi bien un header direct qu'un répertoire de /usr/include
        contenant un header inclus par un chemin composé."""
        import re as _re
        pattern = _re.compile(r'#\s*include\s*[<"]([^">]+)[>"]')
        includes: set[str] = set()
        if not self.project_root:
            return includes
        for pattern_glob in ("*.c", "*.h", "*.cc", "*.hh", "*.cpp", "*.hpp", "*.cxx"):
            for path in self.project_root.rglob(pattern_glob):
                rel_parts = path.relative_to(self.project_root).parts
                if any(part in _IGNORED_DIRS for part in rel_parts):
                    continue  # ex. build/CMakeFiles/CMakeCCompilerId.c — pas du code du projet
                try:
                    text = path.read_text(errors="replace", encoding="utf-8")
                except OSError:
                    continue
                for m in pattern.finditer(text):
                    inc = m.group(1)
                    includes.add(inc)
                    includes.add(inc.rsplit("/", 1)[-1])
        return includes

    # ── Chargeurs par source ──────────────────────────────────────────

    def _load_py_installed(self, only_imported: bool = False) -> list[CallableOperation]:
        """§§ 8/10/49/79/80 : découverte RÉELLE de l'environnement (stdlib +
        pip), jamais une liste de modules codée en dur. Chaque entrée n'est
        qu'un sentinel — l'expansion (sous-paquets ou membres, §12/13) se
        fait à la sélection, dans _expand_py_module.

        `only_imported=True` (case « Limiter aux … importés ») : ne garde
        que les modules dont le nom apparaît réellement dans un `import`/
        `from … import` d'un fichier .py du projet (scan
        `_collect_project_python_imports`) — comportement par défaut
        (case décochée) strictement inchangé."""
        imported = self._collect_project_python_imports() if only_imported else None
        ops: list[CallableOperation] = []

        for mod_name in pyenv.list_stdlib_module_names(private=True):
            if imported is not None and mod_name not in imported:
                continue
            ops.append(CallableOperation(
                id=f"py_mod:stdlib:{mod_name}",
                language=LANG_PYTHON,
                symbol=mod_name,
                source_file="stdlib",
                module=mod_name,
                documentation=tf("widgets/universal_builder_dialog.py:r:746:30", mod_name),
                extra={"_is_module_node": True, "_origin": "stdlib"},
            ))

        for pkg in pyenv.list_pip_packages():
            # top_level_modules vient réellement de top_level.txt (§10) —
            # si absent, on retombe sur le nom de distribution lui-même,
            # qui EST souvent le nom importable, sans jamais l'affirmer :
            # l'échec d'import sera simplement reflété à l'expansion (§77).
            import_names = pkg.top_level_modules or [pkg.distribution_name]
            for mod_name in import_names:
                if not mod_name:
                    continue
                if imported is not None and mod_name not in imported:
                    continue
                ops.append(CallableOperation(
                    id=f"py_mod:pip:{mod_name}",
                    language=LANG_PYTHON,
                    symbol=mod_name,
                    source_file=pkg.location or "pip",
                    module=mod_name,
                    documentation=(
                        f"Package pip : {pkg.distribution_name} "
                        f"{pkg.version or t("widgets/universal_builder_dialog.py:v:771:42")}"
                    ),
                    extra={
                        "_is_module_node": True, "_origin": "pip",
                        "_distribution": pkg.distribution_name,
                        "_version": pkg.version,
                    },
                ))

        # Exploration GNOME : bibliothèques GObject installées (GObject, Gio, St, Shell, Meta…), noms des objets et
        # méthodes lus par introspection à l'expansion (gjs_support) — la base des extensions GNOME Shell (GJS).
        if imported is None or "gi" in imported:
            for ns in gjs_support.noms():
                ops.append(CallableOperation(
                    id=f"py_mod:gnome:{ns}", language=LANG_PYTHON, symbol=f"gi.repository.{ns}",
                    source_file="gnome", module=f"gi.repository.{ns}",
                    documentation=tf("widgets/universal_builder_dialog.py:gnome_doc", ns, gjs_support.bibliotheques()[ns][0]),
                    extra={"_is_module_node": True, "_origin": "gnome"},
                ))
        return ops

    def _load_py_project(self) -> list[CallableOperation]:
        if not self.project_root:
            return []
        from .logic_module_analyzer import (
            find_logic_module_files, analyze_logic_module,
        )
        ops = []
        for path in find_logic_module_files(self.project_root):
            try:
                schema = analyze_logic_module(path)
                for fn in schema.functions:
                    ops.append(from_python_function(fn))
                for cls in schema.classes:
                    for meth in cls.methods:
                        ops.append(from_python_function(meth))
            except Exception as exc:
                self.log(f"[UniversalBuilder] Python parse error {path}: {exc}")
        return ops

    # Extensions C/C++ reconnues comme fichiers analysables à ce niveau.
    # Racine du projet : headers ET sources (une fonction/méthode réelle
    # peut être définie dans un .c/.cc/.cpp/.cxx, pas seulement déclarée
    # dans un header). Racine système (/usr/include) : uniquement les
    # headers, comme auparavant — un /usr/include ne contient
    # normalement pas de sources.
    _C_HEADER_EXTS = (".h", ".hpp", ".hh", ".hxx")
    _C_SOURCE_EXTS = (".c", ".cc", ".cpp", ".cxx")

    def _load_c_project(self) -> list[CallableOperation]:
        """§§ 15/28/43 (même traitement que /usr/include, jamais un
        régime à part pour le projet) : racine du projet — répertoires ET
        fichiers C/C++, explorables niveau par niveau À LA DEMANDE.
        Aucun scan automatique de tout le projet en un seul appel à
        native_module_analyzer.analyze_project() : chaque fichier n'est
        réellement analysé (native_module_analyzer.analyze_native_file)
        qu'au clic explicite sur « 🔎 Explorer », exactement comme un
        header système (_expand_c_header) — même dispatch, même thread
        séparé, aucune duplication (§4)."""
        if not self.project_root:
            return []
        return self._list_c_dir(
            self.project_root, kind="project",
            file_exts=self._C_HEADER_EXTS + self._C_SOURCE_EXTS,
        )

    def _load_c_system(self, only_imported: bool = False) -> list[CallableOperation]:
        """§§ 15/28/43 : racine de /usr/include — répertoires ET headers,
        explorables récursivement à la demande (répertoire → sous-
        répertoire → header → fonction, via _expand_c_include_dir /
        _expand_c_header).

        `only_imported=True` (case « Limiter aux … importés ») : ne garde,
        à ce niveau, que les headers réellement `#include`-és quelque part
        dans le projet, et les répertoires qui en contiennent au moins un
        (ex. "sys/types.h" inclus → le répertoire "sys/" reste visible,
        vide sinon) — comportement par défaut (case décochée) inchangé."""
        includes = self._collect_project_c_includes() if only_imported else None
        return self._list_c_dir(
            Path("/usr/include"), kind="system",
            file_exts=self._C_HEADER_EXTS, allowed_includes=includes,
        )

    def _list_c_dir(
        self, folder: Path, *, kind: str,
        file_exts: tuple[str, ...],
        allowed_includes: set[str] | None = None,
    ) -> list[CallableOperation]:
        """§28/43 : un seul niveau réel d'un répertoire C/C++ — jamais un
        scan complet et récursif d'un coup, quelle que soit la source
        (racine du projet OU /usr/include, distinguées par `kind`, qui
        détermine aussi les extensions à suivre en cas de descente dans un
        sous-répertoire — cf. `_expand_c_include_dir`). Les répertoires
        deviennent des nœuds navigables ; les fichiers restent des nœuds
        analysables via native_module_analyzer (fonctions/classes/structs
        réellement présentes dans ce fichier, §§ 28/29).

        AUCUN PLAFOND : un répertoire, si volumineux soit-il, est listé
        dans son intégralité — pas de coupure arbitraire à N entrées.

        `allowed_includes`, si fourni (case « Limiter aux … importés » —
        source système uniquement), restreint ce niveau aux fichiers dont
        le nom simple figure dans l'ensemble, et aux répertoires
        contenant au moins un include composé commençant par
        "<dossier>/" — None = comportement historique, tout est listé."""
        if not folder.is_dir():
            return []
        ops: list[CallableOperation] = []
        try:
            entries = sorted(folder.iterdir())
        except OSError:
            return []
        id_prefix = "proj" if kind == "project" else "sys"
        dir_label = t("widgets/universal_builder_dialog.py:r:871:20") if kind == "project" else t("widgets/universal_builder_dialog.py:r:871:70")
        file_label = t("widgets/universal_builder_dialog.py:r:872:21") if kind == "project" else t("widgets/universal_builder_dialog.py:r:872:73")
        for entry in entries:  # jamais de plafond : tout le niveau est listé
            try:
                if kind == "project" and entry.name in _IGNORED_DIRS:
                    continue
                if entry.is_dir():
                    if allowed_includes is not None and not any(
                        inc.startswith(f"{entry.name}/") for inc in allowed_includes
                    ):
                        continue
                    ops.append(CallableOperation(
                        id=f"{id_prefix}_dir:{entry}",
                        language=LANG_CPP,
                        symbol=f"{entry.name}/",
                        source_file=str(entry),
                        documentation=f"{dir_label} : {entry}",
                        extra={
                            "_is_include_dir_node": True, "_dir_path": str(entry),
                            "_c_kind": kind,
                        },
                    ))
                elif entry.suffix in file_exts:
                    if allowed_includes is not None and entry.name not in allowed_includes:
                        continue
                    ops.append(CallableOperation(
                        id=f"{id_prefix}_hdr:{entry}",
                        language=LANG_CPP,
                        symbol=entry.name,
                        source_file=str(entry),
                        documentation=f"{file_label} : {entry}",
                        extra={"_is_header_node": True},
                    ))
            except OSError:
                continue
        return ops

    def _load_js_project(self) -> list[CallableOperation]:
        if not self.project_root:
            return []
        from .js_module_analyzer import analyze_project
        ops = []
        try:
            file_schemas = analyze_project(self.project_root)
            for fs in file_schemas:
                for fn in fs.functions:
                    ops.append(from_js_function(fn, fs.path))
                for cls in fs.classes:
                    # Classe JS = nœud intermédiaire — on l'affiche comme opération navigable
                    ops.append(CallableOperation(
                        id=f"js_cls:{cls.name}@{fs.path.name}",
                        language=LANG_JS,
                        symbol=cls.name,
                        source_file=str(fs.path),
                        documentation=f"Classe JavaScript — {fs.path.name}",
                        source_code=cls.code,
                        line_start=cls.line_start,
                        line_end=cls.line_end,
                        extra={"_is_js_class": True, "_schema": cls},
                    ))
        except Exception as exc:
            self.log(f"[UniversalBuilder] JS error: {exc}")
        return ops

    def _load_html_project(self) -> list[CallableOperation]:
        if not self.project_root:
            return []
        from ..parser import parse_blocks
        ops = []
        for html_file in sorted(self.project_root.rglob("*.html"))[:50]:
            try:
                src = html_file.read_text(errors="replace", encoding="utf-8")
                blocks = parse_blocks(src, str(html_file))
                for b in blocks:
                    btype = b.get("type", "")
                    if btype in ("html_tag",):
                        tag = b.get("name", b.get("code", "")[:30])
                        attrs_raw = b.get("attrs", {}) or {}
                        from ..callable_operation import from_html_element
                        html_op = from_html_element(
                            tag=tag, attrs=attrs_raw,
                            source_file=str(html_file),
                            line=b.get("start", 0) + 1,  # 1-indexée (le bloc du parseur est 0-indexé)
                        )
                        html_op.source_code = b.get("code", "")  # élément réel, tel qu'écrit dans le fichier
                        ops.append(html_op)
            except Exception as exc:
                self.log(f"[UniversalBuilder] HTML error {html_file}: {exc}")
        return ops

    def _load_commands(self) -> list[CallableOperation]:
        """§§ 11/13/23/35/43/79/80 : découverte des exécutables système dans les
        dossiers FIXES demandés par l'utilisateur (/bin, /sbin, /usr/bin,
        /usr/sbin, /usr/local/bin, /usr/local/sbin), PAS via $PATH (qui varie
        selon la session, ex. pkexec). Le premier exécutable trouvé pour un
        nom donné gagne, pour éviter les doublons homonymes."""
        seen: set[str] = set()
        ops: list[CallableOperation] = []
        path_dirs = ["/bin", "/sbin", "/usr/bin", "/usr/sbin", "/usr/local/bin", "/usr/local/sbin"]
        for d in path_dirs:
            if not d:
                continue
            folder = Path(d)
            if not folder.is_dir():
                continue
            try:
                entries = sorted(folder.iterdir())
            except OSError:
                continue
            for exe in entries:
                if exe.name in seen:
                    continue
                try:
                    if not (exe.is_file() and os.access(exe, os.X_OK)):
                        continue
                except OSError:
                    continue
                seen.add(exe.name)
                ops.append(CallableOperation(
                    id=f"cmd:{exe.name}",
                    language=LANG_COMMAND,
                    symbol=exe.name,
                    source_file=str(exe),
                    documentation="",
                    extra={"_is_command_node": True, "_path": str(exe)},
                ))
        return sorted(ops, key=lambda o: o.symbol)

    # ─────────────────────────────────────────────────────────────────
    # Navigation
    # ─────────────────────────────────────────────────────────────────

    def _populate_nav(self, ops: list[CallableOperation], error: str = ""):
        self._clear_nav()
        self._current_ops = ops
        self._registry.register_many(ops)  # §64
        if error:
            self._set_status(tf("widgets/universal_builder_dialog.py:r:1007:29", error[:120]))
        else:
            self._set_status(tf("widgets/universal_builder_dialog.py:r:1009:29", len(ops)))

        for _ord, op in enumerate(ops):
            row = Gtk.ListBoxRow()
            row._op = op  # type: ignore[attr-defined]
            row._ord = _ord  # ordre d'origine : sert de départage au tri par pertinence
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            icon = self._lang_icon(op.language)
            box.append(Gtk.Label(label=icon))
            name = op.symbol
            if op.parent:
                name = f"{op.parent}.{name}"
            lbl = Gtk.Label(label=name, xalign=0, ellipsize=3)  # PANGO_ELLIPSIZE_END
            lbl.set_hexpand(True)
            box.append(lbl)
            set_margins(box, 4)
            row.set_child(box)
            self._nav_list.append(row)

    def _populate_nav_pushing(self, ops: list[CallableOperation], error: str = ""):
        """Identique à `_populate_nav`, mais pour une VRAIE descente d'un
        niveau (module → sous-module/classe, classe → méthodes, header →
        fonctions, dossier → sous-dossier) : empile d'abord la liste
        actuellement affichée, pour que « ⬅ Retour » puisse la restaurer
        exactement. À appeler à la place de `_populate_nav` (jamais en
        plus) partout où GLib.idle_add relaie le résultat d'une expansion
        (`_thread_expand_py`, `_thread_expand_py_class`,
        `_thread_expand_header`, `_thread_expand_include_dir`)."""
        self._nav_history.append(self._current_ops)
        self._btn_nav_back.set_sensitive(True)
        self._populate_nav(ops, error)

    def _on_nav_back(self, *_):
        if not self._nav_history:
            return
        previous_ops = self._nav_history.pop()
        self._btn_nav_back.set_sensitive(bool(self._nav_history))
        self._clear_detail()
        self._populate_nav(previous_ops)

    def _on_op_selected(self, listbox, row):
        if row is None:
            return
        op: CallableOperation = row._op  # type: ignore[attr-defined]
        extra = op.extra or {}

        # §correctif « choix explicite » (module Python) : sélectionner une
        # ligne de module ne descend plus automatiquement dedans — c'était
        # exactement le bug signalé (« il choisit automatiquement, ce n'est
        # pas moi qui choisis »). Le module s'affiche en détail, avec la
        # possibilité de l'IMPORTER tel quel (bouton « 📥 Insérer dans le
        # code » → `import module`) ou de l'explorer explicitement (bouton
        # « 🔎 Explorer ce module », visible seulement pour ce cas) pour
        # atteindre ses sous-modules/fonctions/classes (les méthodes).
        if extra.get("_is_module_node") or extra.get("_is_class_node"):
            self._show_operation(op)
            return
        # Header et commande restent des nœuds purement navigables/à
        # analyser (un header ou une commande brute ne s'insère jamais tel
        # quel). §correctif « exploration C automatique » : un dossier
        # /usr/include ou un header sélectionné ne se scanne plus tout
        # seul — même règle que pour un module/une classe Python
        # ci-dessus, l'utilisateur clique explicitement sur « 🔎 Explorer »
        # (voir _show_operation/_on_explore_module) pour descendre dedans
        # ou pour lancer l'analyse du fichier.
        if extra.get("_is_header_node") or extra.get("_is_include_dir_node"):
            self._show_operation(op)
            return
        if extra.get("_is_command_node"):
            threading.Thread(target=self._expand_command, args=(op,), daemon=True).start()
            return

        self._show_operation(op)

    def _on_explore_module(self, *_):
        """Déclenché UNIQUEMENT par un clic explicite sur « 🔎 Explorer » —
        jamais automatiquement à la sélection (voir _on_op_selected). Route
        vers l'expansion module/classe (Python) ou dossier/en-tête (C/C++)
        selon le type du nœud choisi."""
        op = self._selected_op
        if op is None:
            return
        extra = op.extra or {}
        if extra.get("_is_class_node"):
            self._set_status(tf("widgets/universal_builder_dialog.py:r:1092:29", op.symbol))
            threading.Thread(
                target=self._thread_expand_py_class,
                args=(extra.get("_class_module", op.module), op.symbol),
                daemon=True,
            ).start()
        elif extra.get("_is_module_node"):
            self._expand_py_module(op)
        elif extra.get("_is_header_node"):
            self._expand_c_header(op)
        elif extra.get("_is_include_dir_node"):
            self._expand_c_include_dir(op)

    def _thread_expand_py_class(self, module_name: str, class_name: str):
        ops = inspect_python_class(module_name, class_name)
        error = "" if ops else tf("widgets/universal_builder_dialog.py:r:1107:31", class_name)
        GLib.idle_add(self._populate_nav_pushing, ops, error)

    def _expand_py_module(self, op: CallableOperation):
        """§§ 12/13 : DIR() à deux niveaux (et plus) — un paquet propose
        d'abord ses SOUS-PAQUETS/sous-modules réels (recursion suivante),
        puis dir(module) pour les fonctions/classes de ce niveau."""
        self._set_status(tf("widgets/universal_builder_dialog.py:r:1114:25", op.symbol))
        origin = (op.extra or {}).get("_origin", "")
        threading.Thread(
            target=self._thread_expand_py, args=(op.symbol, origin), daemon=True,
        ).start()

    def _thread_expand_py(self, module_name: str, origin: str = ""):
        ops: list[CallableOperation] = []

        # §12 : sous-paquets/sous-modules réels, sans importer récursivement
        # tout le paquet (§11) — juste le spec + son chemin de recherche.
        for sub in pyenv.list_submodules(module_name, private=True):
            ops.append(CallableOperation(
                id=f"py_mod:{origin or 'pip'}:{sub.name}",
                language=LANG_PYTHON,
                symbol=sub.name,
                source_file=sub.origin or (t("widgets/universal_builder_dialog.py:v:1132:43") if not sub.has_source else ""),
                module=sub.name,
                documentation=(
                    "Source disponible" if sub.has_source
                    else "Source non disponible (extension native ou builtin)"
                ),
                extra={"_is_module_node": True, "_origin": origin},
            ))

        # §5.1/§9 : membres directement appelables de CE niveau (fonctions,
        # classes) — inspect_python_module gère déjà le cas extension
        # native (dir()/inspect.signature() sans inspect.getsource()).
        ops.extend(inspect_python_module(module_name))

        error = "" if (ops or self._module_is_resolvable(module_name)) else (
            tf("widgets/universal_builder_dialog.py:v:1147:12", module_name)
        )
        GLib.idle_add(self._populate_nav_pushing, ops, error)

    @staticmethod
    def _module_is_resolvable(module_name: str) -> bool:
        try:
            import importlib.util
            return importlib.util.find_spec(module_name) is not None
        except (ImportError, ValueError, AttributeError):
            return False

    def _expand_c_header(self, op: CallableOperation):
        """Analyse un header C/C++ à la demande (§§ 15/43)."""
        self._set_status(tf("widgets/universal_builder_dialog.py:r:1160:25", op.symbol))
        threading.Thread(target=self._thread_expand_header, args=(op.source_file,), daemon=True).start()

    def _thread_expand_header(self, path_str: str):
        from .native_module_analyzer import analyze_native_file  # type: ignore
        ops = []
        error = ""
        try:
            p = Path(path_str)
            schema = analyze_native_file(p)
            for fn in schema.callables:
                ops.append(from_native_function(fn, p))
        except Exception as exc:
            error = str(exc)
            self.log(f"[UniversalBuilder] Header expand error {path_str}: {exc}")
        GLib.idle_add(self._populate_nav_pushing, ops, error)

    def _expand_c_include_dir(self, op: CallableOperation):
        """§28 : descend d'un niveau réel (racine du projet OU
        /usr/include, selon `_c_kind` posé par `_list_c_dir` — jamais
        deviné), hors thread UI principal (§43). Transmet l'état actuel
        de la case « Limiter aux … importés », qui ne s'applique qu'au
        système (§ visibilité de la case) — un sous-répertoire n'a aucune
        raison de revenir à une liste exhaustive alors que le niveau
        parent était filtré."""
        extra = op.extra or {}
        dir_path = extra.get("_dir_path", op.source_file)
        kind = extra.get("_c_kind", "system")
        only_imported = kind == "system" and self._imported_only_check.get_active()
        self._set_status(f"Lecture {dir_path}…")
        threading.Thread(
            target=self._thread_expand_include_dir, args=(dir_path, kind, only_imported), daemon=True,
        ).start()

    def _thread_expand_include_dir(self, dir_path: str, kind: str = "system", only_imported: bool = False):
        includes = self._collect_project_c_includes() if only_imported else None
        file_exts = (
            self._C_HEADER_EXTS + self._C_SOURCE_EXTS if kind == "project" else self._C_HEADER_EXTS
        )
        ops = self._list_c_dir(Path(dir_path), kind=kind, file_exts=file_exts, allowed_includes=includes)
        GLib.idle_add(self._populate_nav_pushing, ops, "")

    def _expand_command(self, op: CallableOperation):
        """Récupère --help réel (§§ 13/44) — réutilise
        shell_command_analyzer (pas de deuxième implémentation ad hoc du
        même appel subprocess, §4 : ne jamais dupliquer)."""
        from .shell_command_analyzer import analyze_command, get_command_doc_text
        name = op.symbol
        try:
            _, options = analyze_command(name)  # options (paramètres du formulaire) ; la DOC vient de man / help <cmd>
            help_doc = get_command_doc_text(name) or op.documentation
            new_op = from_command(name, help_doc, options)
        except Exception as exc:
            new_op = CallableOperation(
                id=op.id, language=LANG_COMMAND, symbol=op.symbol,
                source_file=op.source_file,
                documentation=tf("widgets/universal_builder_dialog.py:r:1217:30", exc),
            )
        GLib.idle_add(self._show_operation, new_op)

    # ─────────────────────────────────────────────────────────────────
    # Détail / Construction
    # ─────────────────────────────────────────────────────────────────

    def _show_operation(self, op: CallableOperation):
        self._selected_op = op
        self._registry.register(op)  # §64 — couvre aussi les ops ré-analysées
        op_extra = op.extra or {}
        is_module = bool(op_extra.get("_is_module_node"))
        is_class = bool(op_extra.get("_is_class_node"))
        # §correctif « exploration C automatique » : un dossier /usr/include
        # ou un header, comme un module/une classe Python, n'est ni
        # « utilisable » tel quel ni exploré tout seul — seul le bouton
        # « 🔎 Explorer » (clic explicite) descend dedans / lance l'analyse.
        is_header = bool(op_extra.get("_is_header_node"))
        is_include_dir = bool(op_extra.get("_is_include_dir_node"))
        self._btn_explain.set_sensitive(True)
        self._btn_explore.set_visible(is_module or is_class or is_header or is_include_dir)

        # Titre
        title = op.symbol
        if op.parent:
            title = f"{op.parent} › {title}"
        self._op_title.set_label(title)

        # Méta
        meta_parts = [self._lang_icon(op.language) + " " + op.language.upper()]
        if op.module:
            meta_parts.append(f"module : {op.module}")
        if op.source_file and op.source_file not in ("builtin", "stdlib", ""):
            sf = Path(op.source_file).name
            if op.line_start:
                sf += f" :{op.line_start}"
            meta_parts.append(sf)
        self._op_meta.set_label("  •  ".join(meta_parts))

        # Backend (commandes seulement — §12/§correctif contexte C, voir
        # __init__ : self.target_language) — le bandeau Python (choix
        # os.system/subprocess.run/subprocess.Popen) et le bandeau C
        # (system() seul, informatif) sont mutuellement exclusifs.
        is_c_target = self.target_language == "c"
        is_sh_target = self.target_language == "sh"  # Bash : la commande s'écrit telle quelle
        self._backend_row.set_visible(op.language == LANG_COMMAND and not is_c_target and not is_sh_target)
        self._backend_c_row.set_visible(op.language == LANG_COMMAND and is_c_target)
        if op.language == LANG_COMMAND:
            if is_sh_target:
                op.execution_backend = BACKEND_SHELL
            elif is_c_target:
                op.execution_backend = BACKEND_C_SYSTEM
            else:
                self._backend_sub.set_active(True)
                op.execution_backend = BACKEND_SUBPROCESS

        # Entrées/sorties (commandes seulement) — jamais pour system() en C
        # (même limite structurelle que os.system(), voir
        # _generate_command_call) — repart toujours vide et décochée à
        # chaque nouvelle opération sélectionnée : jamais de séquence
        # d'interaction héritée d'une commande précédente.
        self._io_box.set_visible(op.language == LANG_COMMAND and not is_c_target and not is_sh_target)
        if op.language == LANG_COMMAND and not is_c_target and not is_sh_target:
            self._capture_check.set_active(False)
            self._stdin_view.get_buffer().set_text("")
            self._update_io_sensitivity()

        # Source de documentation (commandes seulement) — repart toujours
        # sur --help/-h par défaut ; « man » n'est activable que si une
        # page man existe réellement pour cette commande (has_man_page).
        self._doc_source_row.set_visible(op.language == LANG_COMMAND)
        if op.language == LANG_COMMAND:
            from .shell_command_analyzer import has_man_page, get_command_builtin_help
            self._doc_src_help.set_sensitive(False)
            self._doc_src_man.set_sensitive(False)
            self._doc_src_man.set_tooltip_text(t("widgets/universal_builder_dialog.py:1241:48"))

            # has_man_page (subprocess "man -w") sur un thread d'arrière-plan
            # (async_utils.run_async) : jamais bloquant au changement de
            # sélection d'opération. On ignore un résultat devenu obsolète
            # si une autre opération est sélectionnée entre-temps.
            symbol = op.symbol

            def _on_done(avail, _op=op):
                if self._selected_op is not _op:
                    return
                man_available, help_available = avail
                self._doc_src_man.set_sensitive(man_available)
                self._doc_src_help.set_sensitive(help_available)
                self._doc_src_man.set_tooltip_text(
                    "" if man_available else
                    t("widgets/universal_builder_dialog.py:g:1306:20"))
                self._doc_src_help.set_tooltip_text(
                    "" if help_available else
                    t("widgets/universal_builder_dialog.py:doc:help_absent"))
                # source par défaut : man s'il existe, sinon help <cmd> ; la doc de l'opération est rechargée depuis elle
                if man_available or help_available:
                    (self._doc_src_man if man_available else self._doc_src_help).set_active(True)
                    self._on_doc_source_changed()

            def _on_error(_exc, _op=op):
                if self._selected_op is not _op:
                    return
                self._doc_src_man.set_tooltip_text(t("widgets/universal_builder_dialog.py:1260:52"))

            run_async(lambda: (has_man_page(symbol), bool(get_command_builtin_help(symbol))),
                      on_done=_on_done, on_error=_on_error)

        # Import Python — alias / import ciblé (§ gestion des dépendances) :
        # repart toujours vide à chaque nouvelle opération sélectionnée,
        # jamais hérité de la précédente. Le choix « importer directement
        # cette méthode » n'a de sens que pour une fonction de module
        # (pas de self/classe) — désactivé sinon plutôt que proposé puis
        # ignoré silencieusement.
        is_plain_py_function = (
            op.language == LANG_PYTHON and bool(op.module) and not op.parent and not is_module
        )
        self._import_row.set_visible(op.language == LANG_PYTHON and bool(op.module) and not is_module)
        self._alias_entry.set_text("")
        self._import_as_symbol_check.set_active(False)
        self._import_as_symbol_check.set_sensitive(is_plain_py_function)
        self._import_as_symbol_check.set_tooltip_text(
            "" if is_plain_py_function else
            t("widgets/universal_builder_dialog.py:g:1330:12"))
        op.import_alias = ""
        op.import_as_symbol = False

        # §nouveau — réutiliser comme méthode / passer comme objet :
        # repart toujours sur « Appeler » sans objet lié à chaque nouvelle
        # opération sélectionnée, jamais hérité de la précédente (même
        # principe que l'import Python juste au-dessus). Une fonction est
        # une valeur de première classe en Python/JS/C/C++ seulement — ni
        # une commande système, ni un extrait HTML, ni un module choisi
        # directement (qui s'IMPORTE, cf. generate_call).
        supports_reference = (
            op.language in (LANG_PYTHON, LANG_C, LANG_CPP, LANG_JS) and not is_module
        )
        self._usage_mode_row.set_visible(supports_reference)
        self._bound_object_row.set_visible(supports_reference)
        self._assign_to_row.set_visible(False)
        self._usage_call.set_active(True)
        self._bound_object_entry.set_text("")
        self._assign_to_entry.set_text("")
        op.usage_mode = "call"
        op.bound_object = ""
        op.assign_to = ""

        # Transformer une fonction Python libre (jamais déjà une méthode)
        # en méthode d'une classe existante — nécessite le texte source
        # réel de la fonction (§32 : jamais généré depuis rien).
        can_become_method = (
            op.language == LANG_PYTHON and not op.parent and not is_module
            and bool(op.source_code)
        )
        self._btn_insert_method.set_visible(can_become_method)
        self._btn_insert_method.set_sensitive(can_become_method and bool(self.on_insert_code))

        # Formulaire paramètres (§§ 8/22)
        self._build_param_form(op)

        # Aperçu initial
        self._refresh_preview()

        # Bouton insertion
        self._btn_insert.set_sensitive(bool(self.on_insert_code))

    def _build_param_form(self, op: CallableOperation):
        """Construit dynamiquement le formulaire — §§ 8/22 :
        paramètres obligatoires non supprimables, optionnels ajoutables."""
        # Vider
        while True:
            child = self._param_box.get_first_child()
            if child is None:
                break
            self._param_box.remove(child)
        self._param_entries = {}

        if (op.extra or {}).get("_is_module_node"):
            lbl = Gtk.Label(
                label=tf("widgets/universal_builder_dialog.py:g:1386:22", op.symbol),
                xalign=0, wrap=True, css_classes=["dim-label"])
            self._param_box.append(lbl)
            return

        if not op.parameters:
            lbl = Gtk.Label(label=t("widgets/universal_builder_dialog.py:1345:35"), css_classes=["dim-label"])
            self._param_box.append(lbl)
            return

        for param in op.parameters:
            self._add_param_row(param)

    def _add_param_row(self, param: OperationParam):
        """Ajoute une ligne de formulaire pour un paramètre (§8)."""
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        # Libellé
        label_text = param.name
        if param.annotation:
            label_text += f" : {param.annotation}"
        lbl = Gtk.Label(label=label_text, xalign=0, width_chars=22)
        lbl.set_ellipsize(3)
        if param.required:
            lbl.add_css_class("bold")
        row.append(lbl)

        # Option de commande sans valeur (--help n'en annonce aucune) :
        # simple interrupteur → case à cocher, jamais un champ de saisie.
        if param.kind == "option" and not param.annotation:
            check = Gtk.CheckButton(hexpand=True)
            check.connect("toggled", lambda *_: self._refresh_preview())
            self._param_entries[param.name] = check
            row.append(check)
            if not param.required:
                row.append(Gtk.Label(label=t("widgets/universal_builder_dialog.py:1393:37"), css_classes=["dim-label"]))
            self._param_box.append(row)
            return

        # Champ de saisie
        entry = Gtk.Entry(hexpand=True)
        if param.default:
            entry.set_placeholder_text(param.default)
        if param.kind in ("vararg", "kwarg"):
            entry.set_placeholder_text(f"*{param.name}" if param.kind == "vararg" else f"**{param.name}")
        entry.connect("changed", lambda *_: self._refresh_preview())
        self._param_entries[param.name] = entry
        row.append(entry)

        # §2.2 : "🧮 Construire" pour composer la valeur de cet argument
        # (comparaison/calcul/référence à une variable littérale) sans la
        # taper au clavier — pas de liste de variables détectées ici (ce
        # dialogue n'est pas rattaché à un arbre logic_ir/native_ir/js_ir
        # précis : il est ouvert depuis n'importe quel niveau de
        # n'importe quel éditeur, cf. `request_dependency` dans
        # logic_editor_widget.py/native_editor_widget.py/js_editor_widget.py) —
        # opérandes en valeur littérale seulement, jamais bloquant pour
        # autant (§ point à trancher, cf. prompt §5).
        lang = _EXPR_BUILDER_LANGUAGE.get(
            self._selected_op.language if self._selected_op else None)
        if lang:
            row.append(expression_builder.attach_expression_builder_button(
                entry, lang, tooltip=t("widgets/universal_builder_dialog.py:1389:38")))

        # Badge optionnel
        if not param.required:
            badge = Gtk.Label(label=t("widgets/universal_builder_dialog.py:1393:37"), css_classes=["dim-label"])
            row.append(badge)

        self._param_box.append(row)

    def _refresh_preview(self, *_):
        op = self._selected_op
        if op is None:
            self._preview_label.set_label("")
            return
        values = {name: ("true" if w.get_active() else "") if isinstance(w, Gtk.CheckButton) else w.get_text()
                  for name, w in self._param_entries.items()}
        if op.language == LANG_COMMAND:
            op.execution_backend = self._get_backend()
            self._collect_io_extra(op)
        code = op.generate_call(values)
        self._preview_label.set_label(code)

    def _get_backend(self) -> str:
        if self.target_language == "sh":
            return BACKEND_SHELL
        if self.target_language == "c":
            return BACKEND_C_SYSTEM
        if self._backend_os.get_active():
            return BACKEND_OS_SYSTEM
        if self._backend_pop.get_active():
            return BACKEND_POPEN
        return BACKEND_SUBPROCESS

    def _on_import_options_changed(self, *_):
        """Reporte l'alias/le style d'import choisis dans le formulaire sur
        l'opération sélectionnée — jamais deviné, seulement ce que
        l'utilisateur a tapé/coché — puis rafraîchit l'aperçu (§ gestion
        des dépendances : « ajouter as et renommer directement chaque
        import de méthode, en tenant compte de son as »)."""
        op = self._selected_op
        if op is None:
            return
        op.import_alias = self._alias_entry.get_text().strip()
        op.import_as_symbol = self._import_as_symbol_check.get_active()
        self._refresh_preview()

    def _on_usage_mode_changed(self, *_):
        """§nouveau : bascule Appeler / Passer comme objet — le formulaire
        de paramètres n'a pas de sens pour une référence nue (aucun
        argument, aucun appel), donc il est masqué dans ce mode plutôt que
        laissé visible sans effet sur l'aperçu."""
        op = self._selected_op
        if op is None:
            return
        op.usage_mode = "reference" if self._usage_ref.get_active() else "call"
        self._param_scroll.set_visible(op.usage_mode != "reference")
        self._assign_to_row.set_visible(op.usage_mode == "reference")
        if op.usage_mode == "call":
            self._assign_to_entry.set_text("")
            op.assign_to = ""
        self._refresh_preview()

    def _on_bound_object_changed(self, *_):
        """§nouveau : nom réel — jamais deviné — d'un objet du code
        appelant sur lequel réutiliser ce symbole comme une méthode."""
        op = self._selected_op
        if op is None:
            return
        op.bound_object = self._bound_object_entry.get_text().strip()
        self._refresh_preview()

    def _on_assign_to_changed(self, *_):
        op = self._selected_op
        if op is None:
            return
        op.assign_to = self._assign_to_entry.get_text().strip()
        self._refresh_preview()

    def _on_backend_changed(self, *_):
        op = self._selected_op
        if op:
            op.execution_backend = self._get_backend()
        self._update_io_sensitivity()
        self._refresh_preview()

    def _update_io_sensitivity(self):
        """os.system()/system() (C) ne peuvent ni recevoir d'entrée ni
        capturer de sortie — désactive les contrôles plutôt que de laisser
        croire qu'un choix y serait honoré (voir _generate_command_call,
        callable_operation.py)."""
        supported = self._get_backend() not in (BACKEND_OS_SYSTEM, BACKEND_C_SYSTEM, BACKEND_SHELL)
        self._capture_check.set_sensitive(supported)
        self._stdin_view.set_sensitive(supported)
        self._io_unsupported_label.set_visible(not supported)

    def _collect_io_extra(self, op: CallableOperation) -> None:
        """Copie l'état des contrôles Entrée/Sortie sur `op.extra` juste
        avant generate_call — jamais lu ailleurs, jamais mémorisé au-delà
        de cet appel (chaque opération sélectionnée repart de zéro, voir
        _on_op_selected)."""
        if op.language != LANG_COMMAND or self._get_backend() in (BACKEND_OS_SYSTEM, BACKEND_C_SYSTEM, BACKEND_SHELL):
            op.extra = {k: v for k, v in (op.extra or {}).items()
                        if k not in ("stdin_lines", "capture_output")}
            return
        buf = self._stdin_view.get_buffer()
        text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
        stdin_lines = [line for line in text.split("\n") if line != ""] if text.strip() else []
        op.extra = dict(op.extra or {})
        op.extra["stdin_lines"] = stdin_lines
        op.extra["capture_output"] = self._capture_check.get_active()

    def _on_doc_source_changed(self, *_):
        """Recharge op.documentation depuis la source choisie (help <cmd> ou
        man <cmd>) — jamais les deux mélangées, jamais une doc inventée. La
        prochaine explication (bouton 💡 Expliquer) repartira de ce texte."""
        op = self._selected_op
        if op is None or op.language != LANG_COMMAND:
            return
        from .shell_command_analyzer import get_command_builtin_help, get_command_man_text
        use_man = self._doc_src_man.get_active()

        # get_command_man_text (jusqu'à 5 s) / get_command_help_text
        # (subprocess) sur un thread d'arrière-plan (async_utils.run_async).
        def _work():
            return get_command_man_text(op.symbol) if use_man else get_command_builtin_help(op.symbol)

        def _on_done(text, _op=op):
            if self._selected_op is not _op:
                return
            if text:
                _op.documentation = text  # COMPLET, sans plafond (la plage de lignes choisit ce qui part à l'IA)
            self._set_status(t("widgets/universal_builder_dialog.py:r:1567:29"))

        def _on_error(exc):
            self._set_status(tf("widgets/universal_builder_dialog.py:r:1570:29", exc))

        self._set_status(t("widgets/universal_builder_dialog.py:r:1572:25"))
        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ─────────────────────────────────────────────────────────────────
    # EXPLIQUER (§§ 6/7/37/39) — §correctif « deuxième moteur d'explication »
    # (15/09/2026) : ce dialogue avait son propre panneau d'explication
    # (TextView + thread + prompt maison via build_ai_explain_prompt), un
    # second mécanisme parallèle à AIExplainDialog que TOUS les autres
    # constructeurs utilisent déjà (via use_dialog.open_explain_dialog,
    # §4 du cahier : « ne jamais dupliquer »). Remplacé par le même appel
    # générique — le code réel de la fonction/méthode (ou, à défaut pour
    # une commande système, sa documentation --help/man) est transmis tel
    # quel à l'IA, exactement comme pour n'importe quel autre bouton
    # 💡 Expliquer du projet.
    # ─────────────────────────────────────────────────────────────────

    def _on_explain(self, *_):
        """Le code réel est lu HORS du thread GTK (un fichier de milliers de lignes gelait la fenêtre) ; s'il dépasse
        EXPLAIN_MAX_LINES, l'utilisateur choisit d'abord le morceau à expliquer (_explain_show)."""
        op = self._selected_op
        if op is None:
            return
        self._set_status(t("widgets/universal_builder_dialog.py:parts:reading"))
        run_async(lambda: self._explain_code(op), lambda r: self._explain_show(op, *r), lambda e: self._set_status(str(e)))

    def _explain_code(self, op):
        """(nature, code, morceaux) du code à expliquer ; morceaux = [] si le code est court. Aucun widget touché ici."""
        from .external_module_inspector import split_code_parts, EXPLAIN_MAX_LINES
        kind = {
            LANG_PYTHON: "function", LANG_C: "c_block", LANG_CPP: "c_block",
            LANG_JS: "javascript", LANG_HTML: "html_tag", LANG_CSS: "css_property",
            LANG_COMMAND: "shell",
        }.get(op.language, "function")
        code = op.source_code
        if not code and op.language == LANG_PYTHON and op.source_file \
                and op.source_file not in ("builtin", "stdlib") \
                and op.line_start and op.line_end and not op.module:
            # §py_project : fichier local du projet — source_code n'est jamais
            # pré-rempli par from_python_function (analyse AST statique).
            # On ouvre le VRAI fichier en arrière-plan et on lit le bloc exact
            # défini par line_start/line_end (les seuls champs fiables posés
            # par analyze_logic_module). Jamais une reconstruction : le texte
            # transmis à l'IA est le code tel qu'il existe sur le disque.
            from .use_dialog import read_code_slice
            code = read_code_slice(Path(op.source_file), op.line_start, op.line_end)
        if not code and op.language == LANG_PYTHON and op.module:
            # §correctif « le bouton Expliquer n'envoie que le nom+parenthèses » :
            # inspect_python_module/inspect_python_class (py_installed) ne
            # remplissent jamais source_code — seulement symbol/signature/
            # documentation(docstring). Avant ce correctif, le repli
            # `op.documentation or op.signature` ci-dessous finissait donc
            # souvent par n'envoyer à l'IA que "nom(paramètres)". Ce que
            # l'utilisateur veut : retrouver l'emplacement RÉEL du module
            # dans le système, explorer le code, en extraire la fonction
            # TELLE QU'ELLE EST DÉFINIE (pas sa signature) — exactement ce
            # que fait déjà external_module_inspector.get_explain_source
            # (résolution du chemin pointé réel, inspect.getsource(), avec
            # repli propre signature+docstring COMPLÈTE si le source n'est
            # pas lisible, ex. extension native) — simplement pas encore
            # branché ici. Chemin pointé reconstruit sans deviner : module
            # (+ classe si méthode) + symbole, exactement les champs déjà
            # posés par inspect_python_module/inspect_python_class.
            from .external_module_inspector import get_explain_source, get_real_source
            # Code SOURCE RÉEL (jamais docstring) : fichier déjà localisé au listing, sinon fichier du module
            # (sys.path, /usr/local, /usr/share…), réexport suivi, fonction/méthode/CLASSE exacte, décorateurs compris.
            if (op.extra or {}).get("_is_module_node"):
                # NOEUD MODULE (sous-paquet/sous-module : symbol == module == nom pointé complet, ex. « cv2.data ») : on explique le
                # fichier du module lui-même (jamais « module.symbole » : chemin doublé). Un module natif (.so) n'a pas de source.
                from .external_module_inspector import _as_py_source, _find_module_file
                mf = _as_py_source(op.source_file) or _find_module_file(op.module)
                try:
                    source = mf.read_text(encoding="utf-8", errors="replace") if mf else ""
                except OSError:
                    source = ""
                if not source:
                    # Pas de fichier .py (extension compilée) : repli prévu = signature + DOCSTRING réelle du module (chemin = le module seul,
                    # jamais module + symbole). Un résultat « erreur » n'est pas du code : ignoré.
                    try:
                        _fb, _fb_kind = get_explain_source(op.module)
                        source = _fb if _fb_kind != "error" else ""
                    except Exception:
                        source = ""
                if source:
                    code = source
            else:
                source = get_real_source(op.module, op.symbol, op.parent, op.source_file)
            if not code and not source and not (op.extra or {}).get("_is_module_node"):
                parts = [op.module]
                if op.parent:
                    parts.append(op.parent)
                if op.symbol != op.module:   # noeud module : symbol == module (nom pointé complet) -> ne jamais le répéter (« cv2.data.cv2.data »)
                    parts.append(op.symbol)
                try:
                    source, _src_kind = get_explain_source(".".join(parts))
                    if _src_kind == "error":
                        source = ""   # « # Impossible de résoudre… » n'est pas du code : jamais envoyé à l'IA comme tel
                except Exception:
                    source = ""
            if source:
                code = source
        if not code and op.language == LANG_COMMAND and not op.documentation:
            from .shell_command_analyzer import get_command_doc_text
            op.documentation = get_command_doc_text(op.symbol)  # man <cmd> ou help <cmd>, jamais --help ; texte COMPLET, sans plafond (l'utilisateur choisit lui-même les lignes à envoyer)
        if not code:
            # C/C++, JavaScript, HTML, scripts de commandes : texte réel relu dans le fichier source (jamais doc/signature).
            from .external_module_inspector import get_real_code_for_op
            code = get_real_code_for_op(op)
        code = code or op.documentation or op.signature
        if op.language == LANG_COMMAND and code and code == op.documentation:
            # man / help : un bloc par section ou par option (widgets/doc_blocs.py), pour n'envoyer à l'IA que le morceau voulu
            from .doc_blocs import blocs_commande
            blocs = blocs_commande(code)
            return kind, code, [(titre, texte, 0) for titre, texte in blocs] if len(blocs) > 1 else []
        parts = split_code_parts(code, op.language, op.source_file) if code.count("\n") + 1 > EXPLAIN_MAX_LINES else []
        return kind, code, parts

    def _explain_show(self, op, kind, code, parts):
        """Code court : fenêtre Expliquer directement. Long code : liste filtrable des morceaux (fonctions, classes, méthodes ou
        tranches de lignes) ; le clic ouvre Expliquer sur ce morceau seulement."""
        from .use_dialog import open_explain_dialog
        root = self.get_root()

        def go(name, c):
            open_explain_dialog(root, name, kind, c, self.ai_engine, log=self._set_status)
        if not parts:
            return go(op.symbol, code)
        title = tf("widgets/universal_builder_dialog.py:parts:title", op.symbol)
        dlg = Gtk.Window(title=title, transient_for=root, modal=True)
        dlg.set_default_size(560, 640)
        enable_window_controls(dlg, title)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 10)
        search = Gtk.SearchEntry(placeholder_text=t("widgets/universal_builder_dialog.py:parts:search"))
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        for name, c in [(tf("widgets/universal_builder_dialog.py:parts:whole", code.count("\n") + 1), code)] + [(p[0], p[1]) for p in parts]:
            row, rb = Gtk.ListBoxRow(), Gtk.Box(spacing=8)
            row._k = (op.symbol if c is code else name, c)
            rb.append(Gtk.Label(label=name, xalign=0, hexpand=True, ellipsize=3))
            rb.append(Gtk.Label(label=tf("widgets/universal_builder_dialog.py:parts:lines", c.count("\n") + 1), css_classes=["dim-label"]))
            set_margins(rb, 4)
            row.set_child(rb)
            lb.append(row)
        lb.set_filter_func(lambda r: search.get_text().strip().lower() in r._k[0].lower())
        search.connect("search-changed", lambda *_: lb.invalidate_filter())
        lb.connect("row-activated", lambda _l, r: (dlg.close(), go(*r._k)))
        box.append(search)
        box.append(Gtk.ScrolledWindow(child=lb, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_height=200))
        dlg.set_child(box)
        dlg.present()

    # ─────────────────────────────────────────────────────────────────
    # INSÉRER (§§ 9/13)
    # ─────────────────────────────────────────────────────────────────

    def _on_insert(self, *_):
        op = self._selected_op
        if op is None or not self.on_insert_code:
            return
        values = {name: ("true" if w.get_active() else "") if isinstance(w, Gtk.CheckButton) else w.get_text()
                  for name, w in self._param_entries.items()}
        if op.language == LANG_COMMAND:
            op.execution_backend = self._get_backend()
            self._collect_io_extra(op)
        code = op.generate_call(values)
        self.on_insert_code(code, op.required_imports)
        self._set_status(tf("widgets/universal_builder_dialog.py:r:1661:25", code[:80]))

    def _on_insert_as_method(self, *_):
        """§nouveau — « réutiliser comme méthode » : insère le texte de la
        fonction sélectionnée adapté en méthode (self ajouté, réindenté,
        voir CallableOperation.to_method_source), à placer par
        l'utilisateur dans le corps de la classe cible. Aucun import
        généré ici : une méthode ajoutée au corps d'une classe n'a pas
        besoin d'importer le module où la fonction vivait auparavant."""
        op = self._selected_op
        if op is None or not self.on_insert_code:
            return
        code = op.to_method_source()
        self.on_insert_code(code, [])
        self._set_status(t("widgets/universal_builder_dialog.py:r:1675:25"))

    # ─────────────────────────────────────────────────────────────────
    # Filtrage (§51 : navigation)
    # ─────────────────────────────────────────────────────────────────

    def _on_search_changed(self, entry):
        self._nav_list.invalidate_filter()
        self._nav_list.invalidate_sort()

    def _sort_nav(self, row_a, row_b) -> int:
        """Pertinence : nom exact (« ls »), puis nom qui commence par la recherche, puis nom qui la contient, puis le reste ;
        à rang égal, le nom le plus court d'abord. Sans recherche : ordre d'origine."""
        query = self._search_entry.get_text().lower().strip()

        def key(row):
            op = getattr(row, "_op", None)
            ordre = getattr(row, "_ord", 0)
            if op is None or not query:
                return (0, 0, ordre)
            name = op.symbol.lower()
            rang = 0 if name == query else 1 if name.startswith(query) else 2 if query in name else 3
            return (rang, len(name), ordre)
        ka, kb = key(row_a), key(row_b)
        return (ka > kb) - (ka < kb)

    def _filter_nav(self, row) -> bool:
        query = self._search_entry.get_text().lower().strip()
        if not query:
            return True
        op: CallableOperation = getattr(row, "_op", None)
        if op is None:
            return True
        dotted = ".".join(x for x in (op.module, op.parent, op.symbol) if x).lower()
        haystack = dotted + " " + op.symbol.lower() + " " + op.parent.lower()
        return query in haystack

    # ─────────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────────

    def _clear_nav(self):
        while True:
            row = self._nav_list.get_row_at_index(0)
            if row is None:
                break
            self._nav_list.remove(row)
        self._current_ops = []

    def _clear_detail(self):
        self._selected_op = None
        self._op_title.set_label(t("widgets/universal_builder_dialog.py:1658:34"))
        self._op_meta.set_label("")
        self._btn_explain.set_sensitive(False)
        self._btn_insert.set_sensitive(False)
        self._btn_explore.set_visible(False)
        self._preview_label.set_label("")
        self._backend_row.set_visible(False)
        self._io_box.set_visible(False)
        self._usage_mode_row.set_visible(False)
        self._bound_object_row.set_visible(False)
        self._btn_insert_method.set_visible(False)
        self._param_scroll.set_visible(True)
        self._capture_check.set_active(False)
        self._stdin_view.get_buffer().set_text("")
        while True:
            child = self._param_box.get_first_child()
            if child is None:
                break
            self._param_box.remove(child)
        self._param_entries = {}

    def _set_status(self, msg: str):
        GLib.idle_add(self._status.set_label, msg)

    @staticmethod
    def _lang_icon(lang: str) -> str:
        return {
            LANG_PYTHON: "🐍", LANG_C: "⚙️", LANG_CPP: "⚙️",
            LANG_JS: "📜", LANG_HTML: "🌐", LANG_CSS: "🎨",
            LANG_COMMAND: "💻",
        }.get(lang, "▪")


# ─────────────────────────────────────────────────────────────────────────
# Point d'entrée unifié « ＋ Dépendance » (§§ 3/34)
# ─────────────────────────────────────────────────────────────────────────
#
# Chaque constructeur no-code (Models, Forme, Vues, Logique, Middleware,
# Template Builder) propose un unique bouton « ＋ Dépendance » qui ouvre
# CE MÊME panneau, restreint à Python / Commande système / C-C++ (pas
# JS/HTML, hors sujet dans ces contextes), et qui insère directement le
# résultat dans l'éditeur de logique LOCAL de ce constructeur plutôt que
# dans le canevas global du Control Panel (§26, canevas retiré).
#
# Depuis Volet 1 (unification constructeurs) : UniversalBuilderDialog est
# un Adw.Dialog, pas une Gtk.Window — present(parent) l'affiche DANS la
# fenêtre du constructeur appelant, jamais dans une fenêtre séparée.
#
# Ne PAS dupliquer cette logique dans chaque dialog : appeler
# open_dependency_picker() depuis le bouton du constructeur.

DEPENDENCY_SOURCES = ["py_installed", "c_system", "commands_path"]
# §correctif « dépendance dans le contexte du code C » (native_editor_widget.py
# n'avait pas encore ce bouton, voir widgets/block_card.py) : depuis un
# éditeur C/C++, proposer d'IMPORTER un module Python installé n'a pas de
# sens (aucune syntaxe C valide ne l'appelle directement, contrairement à
# une commande système via system()/<stdlib.h> ou une fonction C/C++ du
# projet/système) — seules les sources réellement utilisables depuis du
# C/C++ brut restent proposées.
_DEPENDENCY_SOURCES_C = ["c_system", "commands_path"]


def open_dependency_picker(parent, project_root: Path | None,
                            log_callback: Callable | None = None,
                            ai_engine=None,
                            on_insert_code: Callable[[str, list[str]], None] | None = None,
                            include_project_sources: bool = False,
                            target_language: str = "python"):
    """Ouvre l'explorateur universel restreint aux dépendances externes
    (§3 : Python / Commande système / C-C++) depuis n'importe quel
    constructeur no-code Django.

    `on_insert_code(code, imports)` insère le nœud de dépendance
    directement dans l'éditeur de logique actuellement ouvert (celui de
    LA fenêtre/dialogue appelante) — plus de canevas partagé comme
    intermédiaire (§26).

    `include_project_sources=True` ajoute aussi Python/C-C++ « Fichiers
    du projet » — utile depuis la Logique, où appeler une fonction ou une
    classe déjà écrite dans le projet est aussi une forme de dépendance.

    `target_language` ("python", par défaut, "c", "js" ou "sh") : langage de
    l'éditeur APPELANT — restreint les sources proposées (voir
    _DEPENDENCY_SOURCES_C) et le backend de génération d'une commande
    système (voir UniversalBuilderDialog.target_language/_get_backend)."""
    if target_language == "sh":
        # Éditeur no-code Bash : seules les commandes système (PATH) donnent
        # un appel shell valide — un appel Python/C/JS généré serait invalide.
        sources = ["commands_path"]
    elif target_language == "js":
        # §unification JS : aucun backend commande système dédié au JS et
        # un appel Python/C généré serait invalide dans un fichier .js —
        # seule "Fichiers du projet JS" produit un appel réellement valide
        # ici, donc c'est la seule source proposée (include_project_sources
        # n'ajoute rien de plus : elle couvre déjà les fichiers du projet).
        sources = ["js_project"]
    elif target_language == "c":
        sources = list(_DEPENDENCY_SOURCES_C)
        if include_project_sources:
            sources.append("c_project")
    else:
        sources = list(DEPENDENCY_SOURCES)
        if include_project_sources:
            sources += ["py_project", "c_project"]
    dlg = UniversalBuilderDialog(
        parent, project_root,
        log_callback=log_callback, ai_engine=ai_engine,
        on_insert_code=on_insert_code,
        sources=sources, title=t("widgets/universal_builder_dialog.py:1762:32"),
        target_language=target_language,
    )
    # Volet 1 : present(parent) affiche ce panneau DANS la fenêtre du
    # constructeur appelant (Adw.Dialog n'est pas une fenêtre système),
    # plus jamais dans une deuxième Gtk.Window séparée.
    dlg.present(parent)
    return dlg
