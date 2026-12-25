"""Module généré automatiquement - Classe BlockCard"""
from ..erreurs import signaler_erreur
import ast
import re
import gi
from ..i18n import t, tf, t_const
from ..async_utils import run_async
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango, GtkSource
from pathlib import Path

# Imports relatifs vers les modules racines
from ..config import global_log, set_margins, bind_window_close_controls, _install_failsafe_close_bar
from ..ai_engine import AIModificationDialog, AIExplainDialog
from ..ui_icons import icon_button, EMOJI_ICON_MAP
from ..parser import get_gtksource_lang_id
from ..block_expand import can_expand
from ..autoclose import installer as _installer_autoclose
from ..autocomplete import installer as _installer_autocomplete  # popup de suggestions (avant autoclose : Entrée)
from ..ts_core import parse as _ts_parse
from .nocode import NoCodeBlockContext, nocode_registry
from .param_list_widget import ParamListEditor
from .signature_form_widget import split_declaration
from .nocode.syntax_palette import colorier_tampon
from .nocode.signaleur_longueur import nb_lignes, pastille, signaler

# Constantes locales nécessaires à l'affichage des icônes
TYPE_ICONS = {
    "import": "📦", "class": "🏛", "class_part": "🏛", "function": "⚡", "separator": "─",
    "comment": "💬", "other": "▪", "template": "🌐", "template_part": "🌐",
    "django_block": "🧩", "style": "🎨", "style_rule": "🎨",
    "script": "⚙️", "script_block": "⚡", "c_block": "⚙️",
    "logic_block": "🔁", "css_file": "🎨", "html_file": "🌐",
    "css_selector": "🎨", "css_at_media": "🎨", "css_at_keyframes": "🎨",
    "css_variable": "🎨", "css_property": "🎨",
    "html_tag": "🏷️", "html_tag_open": "🏷️", "html_tag_close": "🏷️", "text": "📝",
    "django_tag": "🔖", "django_variable": "🔤",
}

class BlockCard(Gtk.Box):
    def __init__(self, block: dict, on_save_cb, on_delete_cb, on_copy_cb, file_ext, ai_engine=None, parent_window=None, on_compile_cb=None, on_select_cb=None, on_multi_toggle_cb=None, on_use_ctx_cb=None, on_expand_cb=None, on_collapse_cb=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.block = block
        self.on_save_cb = on_save_cb
        self.on_delete_cb = on_delete_cb
        self.on_copy_cb = on_copy_cb
        self.file_ext = file_ext
        self.ai_engine = ai_engine
        self.parent_window = parent_window
        self.on_compile_cb = on_compile_cb
        self.on_select_cb = on_select_cb  # callback(card) appelé lors du clic de sélection
        self.on_multi_toggle_cb = on_multi_toggle_cb  # callback(card) sur Ctrl+clic (mode multi-bloc, Deeper)
        self.on_use_ctx_cb = on_use_ctx_cb  # callback(label, code) — mode Deeper : carte réduite à « Utiliser comme contexte » + « Voir »
        self.on_expand_cb = on_expand_cb      # callback(block) : étendre un bloc long en sous-blocs (présentation seule)
        self.on_collapse_cb = on_collapse_cb  # callback(block) : recompresser le groupe de sous-blocs dont ce bloc est le premier
        self.selected = False
        self.multi_selected = False
        self._actions_hover = False
        self._actions_focus = False
        self.action_group = None
        self.expanded = False

        self.add_css_class("block-card")
        
        # Determine language for syntax highlighting
        self.lang = self._detect_lang()
        
        self._build_header()
        self._build_editor()

    # ── Animation flottante (désactivée) ────────────────────────────────────
    # Conservées comme no-op pour ne pas casser les appels existants
    # (block_editor_view.py appelle start_float_animation()/stop_float_animation()).

    def start_float_animation(self):
        """Animation flottante désactivée — ne fait rien."""
        pass

    def stop_float_animation(self):
        """Animation flottante désactivée — s'assure que les marges sont à zéro."""
        self.set_margin_top(0)
        self.set_margin_bottom(4)   # margin-bottom original du CSS

    def _detect_lang(self) -> str:
        """
        Détecte le langage à utiliser pour la coloration syntaxique.
        Priorité : contexte hôte explicite (bloc extrait d'un <style>/<script>)
        → type de bloc (style/script/template) → extension de fichier.
        Retourne l'extension courte (ex: 'js', 'py', 'ts') qui sera traduite
        par get_gtksource_lang_id() en ID de langage GtkSource.
        """
        # 0) Sous-bloc explicitement marqué comme provenant d'un <style>/<script>
        #    (ex: un "comment" ou "function" extrait d'un <script> ne doit pas
        #    hériter de l'extension du fichier HTML parent)
        host_lang = self.block.get("host_lang")
        if host_lang:
            return host_lang
        btype = self.block.get("type", "")
        # 1) CSS (bloc <style> ou blocs CSS_)
        if btype == "style" or btype.startswith("css_"):
            return "css"
        # 2) JavaScript (bloc <script> inline HTML)
        elif btype in ("script", "script_block"):
            return "js"
        # 3) HTML / templates Django-Jinja
        elif btype in ("django_block", "template_part", "html_file", "template"):
            return "html"
        # 4) Python détecté via extension (incluant pygments)
        elif btype in ("function", "class", "class_part", "import", "logic_block", "comment"):
            return self.file_ext or "py"
        # 5) Par défaut, l'extension du fichier
        return self.file_ext or "text"

    def _project_root_cb(self):
        cb = getattr(self.parent_window, "get_project_root_cb", None)
        return cb() if cb else None

    def _get_lang_id(self) -> str:
        """Retourne l'ID GtkSource pour la coloration syntaxique."""
        return get_gtksource_lang_id(self.lang)

    # ── Éditeur no-code (projection du bloc) ──────────────────────────────

    def _nocode_context(self) -> NoCodeBlockContext:
        """Construit le NoCodeBlockContext (§24) à partir de ce que
        BlockCard sait déjà — aucun nouvel accès disque.

        CORRECTIF : un sous-bloc extrait d'un <script>/<style> intégré à un
        template (parser.py lui attache "host_lang": "js"/"css", voir
        _parse_html_blocks) doit être résolu selon CE langage réel, pas
        selon l'extension du fichier hôte (.html/.jinja2/...). Sans cela,
        aucune fonction/classe/import JS d'un <script> imbriqué ne
        remontait jamais éligible au bouton 🧬 — elle héritait de
        file_ext="html", qui n'appartient à aucune des familles py/js/c."""
        # CORRECTIF « aucun projet ouvert » alors qu'un projet EST ouvert :
        # project_root ne vit jamais sur la fenêtre GTK (self.get_root()) —
        # GykhamineStudioApp est une Adw.Application, pas un Gtk.Window, et
        # c'est elle seule qui porte self.project_root. C'est pour ça que
        # BlockEditorView reçoit un get_project_root_cb() (même mécanisme
        # que ControlPanel/TerminalPanel) au lieu qu'on tente de lire un
        # attribut project_root inexistant sur la fenêtre — self.get_root()
        # ne l'a jamais eu, d'où project_root=None à chaque fois.
        get_root_cb = getattr(self.parent_window, "get_project_root_cb", None)
        project_root = get_root_cb() if get_root_cb else None
        return NoCodeBlockContext(
            block_type=self.block.get("type", ""),
            file_ext=(self.block.get("host_lang") or self.file_ext or ""),
            code=self.block.get("code", ""),
            block_name=self.block.get("name", ""),
            has_current_file=bool(getattr(self.parent_window, "current_file", None)),
            project_root=project_root,
        )

    def _nocode_eligible(self) -> bool:
        """Un bloc est éligible à la projection no-code si le registre
        universel (widgets/nocode, §4) lui résout un éditeur — fonction
        autonome en Python/JavaScript/C/C++, ou bloc template ({% block %}
        / balise HTML racine) dans un fichier réellement ouvert sur
        disque (résolution extends/include, donc pas éligible hors
        fichier réel)."""
        return nocode_registry.resolve(self._nocode_context()) is not None

    def _open_template_nocode_dialog(self):
        """§exception ciblée template : contrairement aux autres familles,
        ce noeud n'a de sens qu'au sein du fichier réel (résolution
        extends/include, §3 de l'échange du 13/09/2026), donc pas de
        « self.block["code"] » isolé ni de on_save_cb ici — on rouvre le
        Constructeur de Templates déjà existant et testé
        (django_templates_dialog.DjangoTemplateBuilderDialog), simplement
        ciblé sur le fichier courant et la plage de lignes de CE bloc :
        mêmes fonctions d'écriture réelles (write_element_attrs,
        write_insert_element, ...), même backup .bak, même garde-fou
        anti-conflit, écriture immédiate à chaque action (pas de bouton
        Enregistrer séparé, contrairement aux autres familles)."""
        current_file = getattr(self.parent_window, "current_file", None)
        if not current_file:
            global_log(t("widgets/block_card.py:nocode:not_eligible"))
            return
        # Même correctif que _nocode_context : project_root vient du
        # callback de BlockEditorView, jamais d'un attribut sur la fenêtre.
        get_root_cb = getattr(self.parent_window, "get_project_root_cb", None)
        project_root = get_root_cb() if get_root_cb else None
        from .django_templates_dialog import DjangoTemplateBuilderDialog
        lo = self.block.get("start", 0) + 1  # Node.line est 1-indexé, block["start"] est 0-indexé
        hi = self.block.get("end", self.block.get("start", 0)) + 1
        dlg = DjangoTemplateBuilderDialog(
            self.parent_window, project_root, log_callback=global_log,
            on_open_in_editor=(getattr(self.parent_window, "load_file", None)),
            ai_engine=self.ai_engine,
            focus_path=current_file, focus_line_range=(lo, hi),
        )
        dlg.present()

    def _open_nocode_dialog(self, *_a):
        """Ouvre la projection no-code du bloc : template (fichier réel via
        le Constructeur de Templates, voir _open_template_nocode_dialog),
        ou corps de fonction (Python, JS ou C/C++ selon le fichier). Pour
        ces derniers, ne lit et n'écrit QUE self.block["code"] (jamais le
        fichier sur disque) — l'écriture réelle reste entièrement déléguée
        à on_save_cb, comme pour l'édition inline (✏)."""
        descriptor = nocode_registry.resolve(self._nocode_context())
        if descriptor is None:
            global_log(t("widgets/block_card.py:nocode:not_eligible"))
            return
        if descriptor.is_template:
            self._open_template_nocode_dialog()
            return
        if descriptor.kind == "whole":
            self._open_nocode_whole_dialog(descriptor)
            return
        family = descriptor.family
        code = self.block.get("code", "")

        # §asynchrone (24/10/2026, ordre explicite) : l'ouverture ne gèle plus l'interface. La
        # fenêtre apparaît TOUT DE SUITE (indicateur de chargement) ; l'analyse du bloc
        # (split + décorateurs : calcul pur) tourne sur un thread, puis l'éditeur est construit
        # sur le thread GTK — et ses niveaux se remplissent par lots (voir tree_ops).
        win = Gtk.Window()
        win._gy_self_managed_window_state = True  # §correctif Popover : géré localement
        win.set_title(tf("widgets/block_card.py:nocode:title", t_const(self.block.get("name", ""), "parser.py")))
        root = self.get_root()
        if isinstance(root, Gtk.Window):
            win.set_transient_for(root)
        win.set_default_size(900, 700)
        win.maximize()
        win.set_decorated(False)
        win.set_modal(True)
        win.add_css_class("rounded-dialog")

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        win.set_child(root_box)
        bind_window_close_controls(win)
        _install_failsafe_close_bar(win)

        spin = SpinnerPct()
        spin.set_size_request(32, 32)
        spin.set_halign(Gtk.Align.CENTER)
        spin.set_valign(Gtk.Align.CENTER)
        spin.set_hexpand(True)
        spin.set_vexpand(True)  # « expansif » : le correctif de mise en page ne recentre pas ce contenu
        spin.start()
        root_box.append(spin)
        closed = [False]

        def _on_close_request(*_a):
            closed[0] = True  # un résultat tardif ne doit rien construire dans une fenêtre fermée
            return False
        win.connect("close-request", _on_close_request)
        win.present()

        def _build(split, deco):
            header_src, nodes, trailer_src, indent = split
            func_ast_node, ts_decorators_raw, deco_prefix_lines = deco
            ir_module, EditorWidgetCls = descriptor.loader()
            root_box.remove(spin)
            spin.stop()

            # §correctif (22/09/2026) « signature figée + corps du no-code
            # presque invisible » : la structure précédente plaçait TOUT
            # (signature, décorateurs, nom, paramètres, ET l'éditeur du corps
            # lui-même) dans un unique Gtk.Box englobé par CE ScrolledWindow —
            # or l'éditeur du corps (LogicEditorWidget/JsEditorWidget/
            # NativeEditorWidget) contient déjà SON PROPRE ScrolledWindow
            # interne. Un ScrolledWindow imbriqué dans un autre se voit imposer
            # sa taille NATURELLE (minimale, à peine une ligne visible) par le
            # parent, quel que soit vexpand=True dessus — d'où le bug signalé
            # (zone statique en haut, zone de défilement du corps ridiculement
            # petite en dessous). Correctif : `content` ne porte plus QUE la
            # partie statique (signature/décorateurs/nom/paramètres, rarement
            # assez grande pour nécessiter son propre défilement) et n'est plus
            # dans un ScrolledWindow ; l'éditeur du corps est ajouté plus bas
            # directement à root_box avec vexpand=True, ce qui fait de SON
            # ScrolledWindow interne le SEUL défilement de la boîte de dialogue
            # — toute la hauteur disponible lui revient, comme une page unique
            # d'éditeur de code classique.
            # §correctif (25/09/2026) « éditeur de blocs divisé en deux » :
            # `content` (signature/décorateurs/nom/paramètres) n'est plus
            # ajouté ici comme zone statique séparée de root_box — l'utilisateur
            # la voyait prendre toute la place et étouffer le corps en dessous,
            # une vraie division visuelle. `content` est maintenant transmis à
            # l'éditeur (header_widget, voir plus bas) qui l'insère en tête de
            # SA propre zone défilable : une seule interface continue, comme
            # l'édition inline, plus de division.
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            set_margins(content, 16)
            content.set_margin_bottom(0)

            # La signature reste affichée à part (elle n'est pas un noeud de
            # logique éditable comme les instructions du corps), mais ce n'est
            # PAS un mode "lecture seule" global : tout le corps en dessous est
            # un éditeur complet — ajout, suppression, réorganisation,
            # imbrication libre, exactement comme l'édition inline (✏), en plus
            # de pouvoir ajouter une ligne sans taper de code via 🧩 (Python
            # seulement pour l'instant — voir note ci-dessous).
            lbl_sig = Gtk.Label(label=header_src.rstrip("\n"))
            lbl_sig.set_xalign(0)
            lbl_sig.set_wrap(True)
            lbl_sig.add_css_class("dim-label")
            lbl_sig.add_css_class("nocode-signature")
            content.append(lbl_sig)

            # §correctif « décorateurs d'une fonction Python autonome absents
            # du no-code » (19/09/2026) : les décorateurs (@login_required,
            # @api_view, ...) d'une fonction/vue de module — pas seulement
            # d'une méthode de classe, déjà couverte par DecoratorListEditor
            # dans py_class_widget.py — restaient de la ligne brute non
            # éditable via catalogue dans _open_nocode_dialog. header_src
            # les contient déjà tels quels (lines[:body_start-1] les inclut,
            # voir registry._split_function_block_py) : on les sépare
            # simplement de la ligne "def"/"async def" via decorator_list de
            # l'AST (mêmes lignes que dans `code`, header_src n'en est qu'un
            # préfixe exact) pour les proposer dans DecoratorListEditor
            # (catalogue Django/DRF/stdlib), le reste (nom+paramètres) restant
            # géré comme avant par split_declaration/ParamListEditor.
            header_lines = header_src.splitlines(keepends=True)
            deco_prefix_text = "".join(header_lines[:deco_prefix_lines])
            def_header_src = "".join(header_lines[deco_prefix_lines:])

            # Déclaration de la fonction ÉDITÉE elle-même (nom + paramètres) :
            # modifiable pour py/js/c, seul l'en-tête réel est retouché (split_declaration).
            hdr = [header_src]
            deco_prefix_holder = [deco_prefix_text]
            block_name = self.block.get("name", "")
            decl = (split_declaration(def_header_src, block_name, family)
                    if self.block.get("type") == "function" else None)
            if decl:
                pre, mid, params_raw, post = decl

                def _on_decl_edited(*_a):
                    new_name = name_e.get_text().strip()
                    ok = re.fullmatch(r"[\w.:-]+" if family == "sh" else r"[A-Za-z_$~][\w$:~]*", new_name) is not None
                    (name_e.remove_css_class if ok else name_e.add_css_class)("logic-node-error")
                    if ok:
                        hdr[0] = deco_prefix_holder[0] + pre + new_name + mid + (params_ed.get_raw() if params_ed else "") + post
                        lbl_sig.set_label(hdr[0].rstrip("\n"))

                name_e = Gtk.Entry(text=block_name, placeholder_text=t("widgets/block_card.py:329:66"))
                name_e.set_tooltip_text(t("widgets/block_card.py:330:37"))
                name_e.connect("changed", _on_decl_edited)
                # Bash : une fonction n'a pas de paramètres déclarés ($1, $2…), seul le nom s'édite.
                params_ed = None if family == "sh" else ParamListEditor(
                    params_raw, {"py": "python"}.get(family, family), _on_decl_edited)

                if func_ast_node is not None:
                    from .decorator_list_widget import DecoratorListEditor
                    decorators_raw = [
                        f"@{ast.get_source_segment(code, d) or ast.unparse(d)}"
                        for d in func_ast_node.decorator_list
                    ]
                    deco_label = Gtk.Label(label=t("widgets/block_card.py:340:46"), xalign=0)
                    deco_label.add_css_class("heading")
                    content.append(deco_label)

                    def _on_decorators_edited():
                        new_lines = decorator_editor.get_raw()
                        deco_prefix_holder[0] = "".join(f"{line}\n" for line in new_lines)
                        _on_decl_edited()

                    decorator_editor = DecoratorListEditor(decorators_raw, _on_decorators_edited)
                    content.append(decorator_editor)
                elif ts_decorators_raw:
                    # Repli Tree-sitter (voir ci-dessus) : ast a échoué mais des
                    # décorateurs ont été retrouvés avant l'erreur.
                    from .decorator_list_widget import DecoratorListEditor
                    decorators_raw = ts_decorators_raw
                    deco_label = Gtk.Label(label=t("widgets/block_card.py:356:46"), xalign=0)
                    deco_label.add_css_class("heading")
                    content.append(deco_label)

                    def _on_decorators_edited():
                        new_lines = decorator_editor.get_raw()
                        deco_prefix_holder[0] = "".join(f"{line}\n" for line in new_lines)
                        _on_decl_edited()

                    decorator_editor = DecoratorListEditor(decorators_raw, _on_decorators_edited)
                    content.append(decorator_editor)

                content.append(name_e)
                if params_ed:
                    content.append(params_ed)

            # CORRECTIF (même bug que _nocode_context/_open_template_nocode_
            # dialog) : project_root vient du get_project_root_cb transmis à
            # BlockEditorView, jamais d'un attribut sur la fenêtre GTK.
            get_root_cb = getattr(self.parent_window, "get_project_root_cb", None)
            project_root = get_root_cb() if get_root_cb else None

            if family in ("py", "c", "js", "sh"):
                def _on_open_dependency(receive):
                    from .universal_builder_dialog import open_dependency_picker
                    if family == "c":
                        target_language = "c"
                    elif family == "js":
                        target_language = "js"
                    elif family == "sh":
                        target_language = "sh"
                    else:
                        target_language = "python"
                    open_dependency_picker(
                        win, project_root,
                        log_callback=global_log, ai_engine=self.ai_engine,
                        include_project_sources=True,
                        on_insert_code=receive,
                        # §correctif « dépendance dans le contexte du code C »,
                        # étendu à JS : restreint les sources proposées
                        # (open_dependency_picker::target_language) et, pour C,
                        # le backend de génération d'une commande système —
                        # comportement Python historique inchangé (family=="py").
                        target_language=target_language,
                    )
                # Ajout de lignes SANS coder : le menu "➕" de chaque niveau
                # propose "🧩 Appel d'une dépendance", qui ouvre le même
                # explorateur Expliquer/Utiliser que partout ailleurs dans
                # l'app — pour "c", restreint aux en-têtes/fichiers C/C++ du
                # projet et aux commandes système (§correctif ci-dessus), avec
                # le VRAI corps de fonction lu sur disque (native_module_analyzer
                # parcourt le dossier et réanalyse le fichier réel — jamais une
                # signature devinée). Reste possible en plus : taper une
                # instruction Python/C simple à la main, comme n'importe quel
                # éditeur normal.
                # JS/C reçoivent, comme Python les déduit de l'AST, les paramètres de la fonction
                # (détection des variables) — et JS son ai_engine/log (catalogue Expliquer/Utiliser).
                extra = {} if family in ("py", "sh") else {"params_raw": decl[2] if decl else ""}
                if family == "js":
                    extra.update(ai_engine=self.ai_engine, log=global_log)
                editor = EditorWidgetCls(nodes=nodes, on_open_dependency=_on_open_dependency,
                                          header_widget=content, **extra)
            else:
                editor = EditorWidgetCls(nodes=nodes, header_widget=content)
            # §correctif ci-dessus : `content` n'est plus un enfant direct de
            # root_box à côté de l'éditeur (deux zones visuellement divisées) —
            # il est passé en header_widget et vit DANS l'unique zone défilable
            # de l'éditeur, avec le corps. root_box ne reçoit que `editor`,
            # vexpand=True lui donne toute la hauteur de la fenêtre.
            editor.set_vexpand(True)
            editor.set_margin_start(16)
            editor.set_margin_end(16)
            root_box.append(editor)

            bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            bar.set_halign(Gtk.Align.END)
            btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
            btn_cancel.set_tooltip_text(t("widgets/block_card.py:nocode:cancel"))
            btn_cancel.connect("clicked", lambda *_: win.close())
            btn_save = Gtk.Button(icon_name="document-save-symbolic")
            btn_save.set_tooltip_text(t("widgets/block_card.py:nocode:save"))
            btn_save.add_css_class("suggested-action")

            def _on_save(*_b):
                new_body_src = ir_module.render_indented_body(editor.get_nodes(), indent)
                new_code = hdr[0] + new_body_src + trailer_src
                try:
                    if family == "py":
                        ast.parse(new_code)
                    elif family == "sh":
                        from .. import shell_ir
                        err = shell_ir.syntax_error(new_code)  # bash -n : jamais un script cassé sur disque
                        if err:
                            raise SyntaxError(err)
                except SyntaxError as exc:
                    global_log(tf("widgets/block_card.py:nocode:rewrite_error", str(exc)))
                    return
                self.block["code"] = new_code
                self._refresh_lines()
                self.on_save_cb(self.block, new_code)

                # Imports/en-têtes requis par les appels de dépendance insérés
                # via 🧩 — niveau fichier par nature (jamais dans le bloc
                # lui-même), donc seule exception à "aucun accès disque" : on
                # réutilise tel quel graph_compiler.ensure_imports_in_file
                # (Python) ou ensure_includes_in_file (§correctif « dépendance
                # dans le contexte du code C » — syntaxe #include, jamais
                # `import`, qui casserait un fichier .c/.h), comme les autres
                # constructeurs canevas le font déjà à l'enregistrement.
                current_file = getattr(self.parent_window, "current_file", None)
                pending_imports = getattr(editor, "pending_imports", None)
                # §unification JS : pas d'écriture automatique pour "js" — la
                # syntaxe d'import JS dépend du système de modules du projet
                # (CommonJS/ESM, jamais deviné) ; JsEditorWidget affiche déjà
                # ces dépendances en attente dans son propre bandeau (voir
                # js_editor_widget.py::_refresh_imports_banner), à importer
                # soi-même — écrire une ligne `import x` (syntaxe Python) dans
                # un fichier .js serait invalide.
                if pending_imports and current_file and family != "js":
                    try:
                        if family == "c":
                            from ..graph_compiler import ensure_includes_in_file
                            ensure_includes_in_file(current_file, editor.pending_imports)
                        else:
                            from ..graph_compiler import ensure_imports_in_file
                            ensure_imports_in_file(current_file, editor.pending_imports)
                    except Exception as exc:
                        global_log(tf("widgets/block_card.py:nocode:imports_error", str(exc)))

                win.close()

            btn_save.connect("clicked", _on_save)
            bar.append(btn_cancel)
            bar.append(btn_save)
            # §correctif ci-dessus : bar n'est plus dans `content` non plus —
            # ajoutée directement à root_box, sous l'éditeur, toujours visible
            # sans avoir à défiler jusqu'en bas.
            set_margins(bar, 16)
            bar.set_margin_top(8)
            root_box.append(bar)

        def _prepare():
            try:
                split = descriptor.split(code)
            except SyntaxError as exc:
                return ("syntax", str(exc))
            if split is None:
                return ("none", None)
            return ("ok", split, self._nocode_decorators(family, code))

        def _on_prepared(prep):
            if closed[0]:
                return
            if prep[0] == "syntax":
                global_log(tf("widgets/block_card.py:nocode:parse_error", prep[1]))
                win.close()
            elif prep[0] == "none":
                global_log(t("widgets/block_card.py:nocode:not_eligible"))
                win.close()
            else:
                try:
                    _build(prep[1], prep[2])
                except Exception as exc:  # jamais une fenêtre figée sur le spinner
                    _on_prepare_error(exc)

        def _on_prepare_error(exc):
            global_log(tf("widgets/block_card.py:log:524:23", type(exc).__name__, exc))
            win.close()

        run_async(_prepare, on_done=_on_prepared, on_error=_on_prepare_error)

    def _nocode_decorators(self, family, code):
        """Décorateurs d'une fonction Python autonome (calcul pur, sans widget : appelé sur le
        thread d'arrière-plan par _open_nocode_dialog). Retourne (nœud ast, décorateurs
        Tree-sitter de repli, nombre de lignes du préfixe décorateurs)."""
        deco_prefix_lines = 0
        func_ast_node = None
        ts_decorators_raw = []
        if family == "py" and self.block.get("type") == "function":
            try:
                _tree = ast.parse(code)
                func_ast_node = next(
                    (n for n in _tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
            except SyntaxError:
                func_ast_node = None
            if func_ast_node is not None and func_ast_node.decorator_list:
                deco_prefix_lines = func_ast_node.decorator_list[-1].end_lineno
            elif func_ast_node is None:
                # §correctif (20/09/2026) « décorateurs perdus sur bloc à
                # syntaxe cassée » : pendant l'édition, ast.parse échoue sur
                # tout le bloc dès la moindre erreur (même après les
                # décorateurs), qui redevenaient alors du texte brut non
                # éditable. Tree-sitter (tolérant aux erreurs) les retrouve
                # quand même quand ils précèdent l'erreur — simple repli
                # d'AFFICHAGE ; ast reste seul utilisé pour tout le reste
                # (déclaration, filet de sécurité à l'enregistrement, etc.),
                # rien n'est remplacé. Silencieux si Tree-sitter/la grammaire
                # Python sont indisponibles : on retombe alors sur le
                # comportement d'avant (aucun décorateur affiché).
                try:
                    with _ts_parse("python", code.encode("utf-8")) as root:
                        top = next((k for k in (root.kids if root else [])
                                    if k.type == "decorated_definition"), None)
                        deco_nodes = [k for k in top.kids if k.type == "decorator"] if top else []
                        if deco_nodes:
                            raw = code.encode("utf-8")
                            ts_decorators_raw = [
                                raw[d.start_byte:d.end_byte].decode("utf-8", "replace").strip()
                                for d in deco_nodes
                            ]
                            deco_prefix_lines = deco_nodes[-1].end_point.row + 1
                except Exception:
                    signaler_erreur()
        return func_ast_node, ts_decorators_raw, deco_prefix_lines

    def _open_nocode_whole_dialog(self, descriptor):
        """kind="whole" (struct/class/enum/union/namespace C/C++, §21) :
        pas de header/corps/trailer à fendre — le bloc entier est reparsé
        en UN noeud (native_ir.parse_struct_or_class) puis régénéré entier
        (native_ir.render_struct_class), avec le même widget déjà éprouvé
        que native_cpp_builder_dialog.py (NativeStructClassWidget) — même
        garde-fou §30 : si le texte ne correspond pas au patron reconnu,
        parse_fn renvoie None et on refuse plutôt que d'inventer."""
        parse_fn, render_fn, EditorWidgetCls = descriptor.loader()
        code = self.block.get("code", "")
        node = parse_fn(code)
        if node is None:
            global_log(t("widgets/block_card.py:nocode:not_eligible"))
            return

        win = Gtk.Window()
        win._gy_self_managed_window_state = True  # §correctif Popover : géré localement
        win.set_title(tf("widgets/block_card.py:nocode:title", t_const(self.block.get("name", ""), "parser.py")))
        root = self.get_root()
        if isinstance(root, Gtk.Window):
            win.set_transient_for(root)
        win.set_default_size(900, 700)
        win.maximize()
        win.set_decorated(False)
        win.set_modal(True)
        win.add_css_class("rounded-dialog")

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        win.set_child(root_box)
        bind_window_close_controls(win)
        _install_failsafe_close_bar(win)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(content, 16)
        scroller.set_child(content)
        root_box.append(scroller)

        if descriptor.family == "import" and node.lang == "python":
            # Même schéma que le corps de fonction Python (family == "py"
            # dans _open_nocode_dialog) : le bouton "🧩 Parcourir un
            # module" a besoin de project_root/ai_engine pour ouvrir
            # l'explorateur universel — seul cas "whole" qui en a besoin,
            # d'où ce branchement ciblé plutôt qu'un paramètre générique
            # imposé à tous les autres widgets "whole" (classes, etc.).
            get_root_cb = getattr(self.parent_window, "get_project_root_cb", None)
            project_root = get_root_cb() if get_root_cb else None

            def _on_open_dependency(receive):
                from .universal_builder_dialog import open_dependency_picker
                open_dependency_picker(
                    win, project_root,
                    log_callback=global_log, ai_engine=self.ai_engine,
                    include_project_sources=False,
                    on_insert_code=receive,
                )
            editor = EditorWidgetCls(node, on_open_dependency=_on_open_dependency)
        else:
            editor = EditorWidgetCls(node)
        editor.set_vexpand(True)
        content.append(editor)

        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/block_card.py:nocode:cancel"))
        btn_cancel.connect("clicked", lambda *_: win.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/block_card.py:nocode:save"))
        btn_save.add_css_class("suggested-action")

        def _on_save(*_b):
            new_code = render_fn(editor.get_node())
            self.block["code"] = new_code
            self._refresh_lines()
            self.on_save_cb(self.block, new_code)
            win.close()

        btn_save.connect("clicked", _on_save)
        bar.append(btn_cancel)
        bar.append(btn_save)
        content.append(bar)

        win.present()

    def _refresh_lines(self):
        """Met à jour le badge « N l. » (nombre de lignes du code du bloc)."""
        lbl = getattr(self, "lbl_lines", None)
        if lbl is None:
            return
        n = nb_lignes(self.block.get("code"))
        lbl.set_text(f"{n} l.")
        lbl.set_tooltip_text(f"{n} ligne(s)")
        signaler(self.dot_longueur, n, "bloc")   # point rouge au-delà de 200 lignes (signal seulement)

    def _build_header(self):
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.add_css_class("block-card-header")
        set_margins(header, 8); header.set_margin_start(12)
        
        # Icône
        _type_glyph = TYPE_ICONS.get(self.block["type"], "▪").replace("\ufe0f", "")
        _type_icon_name = EMOJI_ICON_MAP.get(_type_glyph)
        if _type_icon_name:
            header.append(Gtk.Image.new_from_icon_name(_type_icon_name))
        else:
            header.append(Gtk.Label(label=_type_glyph, css_classes=["block-icon"]))
        
        # Badge Type — simple libellé (FUNCTION/CLASS/...), non cliquable.
        # §correctif (19/09/2026) : le badge avait été transformé en bouton
        # no-code en remplacement du bouton 🧬 — interprétation erronée,
        # annulée : le bouton d'ouverture no-code est de nouveau un bouton
        # dédié dans le groupe d'actions (voir plus bas, btn_nocode).
        badge = Gtk.Label(label=self.block["type"].upper())
        badge.add_css_class("block-badge")
        badge.add_css_class(f"badge-{self.block['type']}")
        header.append(badge)

        # Nombre de lignes du bloc (mis à jour à chaque sauvegarde de code).
        # Créé ici mais ajouté au header APRÈS le groupe de boutons d'action
        # (voir plus bas) : les statistiques du bloc se lisent après les boutons.
        self.lbl_lines = Gtk.Label()
        self.lbl_lines.add_css_class("block-lines-badge")
        self.dot_longueur = pastille()
        self._refresh_lines()
        
        # Nom du bloc
        name_text = self.block.get("hierarchical_id", "")
        block_name = t_const(self.block.get("name", ""), "parser.py")  # noms de blocs français du parseur : traduits à l'affichage
        if block_name and block_name != name_text:
            display = f"{name_text}  {block_name}" if name_text else block_name
        else:
            display = name_text or block_name or t("widgets/block_card.py:tip:bloc")
        
        lbl_name = Gtk.Label(label=display)
        lbl_name.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        lbl_name.set_hexpand(True)
        lbl_name.set_xalign(0)
        lbl_name.add_css_class("block-name")
        lbl_name.set_tooltip_text(block_name)
        header.append(lbl_name)
        self.lbl_name = lbl_name
        self._name_display_text = display

        # §correctif « boutons collés directement au bloc » (19/09/2026) :
        # tous les boutons d'action (IA/Expliquer/Compiler/⬆⬇/Voir-Éditer/
        # Édition inline/Copier/Supprimer) vivaient chacun comme enfant
        # direct de `header`, donc espacés de 8px (spacing du header) les
        # uns des autres comme n'importe quel autre élément — demande de
        # les « coller » directement après le dernier élément du bloc,
        # sans écart, pour former une liste horizontale continue. Solution :
        # une sous-boîte dédiée (spacing=0, classe CSS "linked" — fusion
        # visuelle des bordures façon barre d'outils Adwaita) qui reçoit
        # tous ces boutons ; seul CET ensemble est ajouté à `header` (qui,
        # lui, garde son espacement normal avant le groupe).
        action_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        action_btns.add_css_class("linked")
        action_btns.add_css_class("block-action-group")

        # Mode Deeper (refonte) : seulement « Utiliser comme contexte » (1er) puis « Voir » (plus bas).
        _dm = self.on_use_ctx_cb is not None
        if _dm:
            btn_use = icon_button("deeper_use_context")
            btn_use.add_css_class("block-action-btn")
            btn_use.connect("clicked", lambda *_: self.on_use_ctx_cb(f"Bloc {self.block.get('name', '')} ({self.block['type']})", self.block["code"]))
            action_btns.append(btn_use)

        # Bouton IA
        if self.ai_engine and not _dm:
            btn_ai = Gtk.Button(icon_name="applications-science-symbolic")
            btn_ai.set_tooltip_text(t("widgets/block_card.py:157:37"))
            btn_ai.add_css_class("block-action-btn")
            btn_ai.add_css_class("btn-ai")
            btn_ai.connect("clicked", self._open_ai_dialog)
            action_btns.append(btn_ai)

            # Bouton "Expliquer" : demande à l'IA de traduire ce bloc en
            # langage courant, sans le modifier ni inventer quoi que ce soit —
            # utile pour comprendre le code avant de savoir comment le changer.
            btn_explain = Gtk.Button(icon_name="help-about-symbolic")
            btn_explain.set_tooltip_text(t("widgets/block_card.py:169:42"))
            btn_explain.add_css_class("block-action-btn")
            btn_explain.add_css_class("btn-ai")
            btn_explain.connect("clicked", self._open_explain_dialog)
            action_btns.append(btn_explain)

        # Bouton Compiler (uniquement sur les blocs C/C++, directement dans l'éditeur —
        # plus besoin de copier-coller le code dans un dialogue séparé).
        # Couvre les blocs explicitement typés "c_block", ET les blocs de code
        # réels (function/class/other) issus d'un fichier .c/.cpp/.h/.cc/.cxx/.hpp/.hxx,
        # puisque le parseur C ne produit jamais de type "c_block" lui-même.
        _c_exts = ("c", "cpp", "cc", "cxx", "h", "hpp", "hxx")
        _is_c_code_block = self.block.get("type") in ("c_block", "function", "class", "other") and (self.file_ext or "").lower() in _c_exts
        if (self.block.get("type") == "c_block" or _is_c_code_block) and self.on_compile_cb and not _dm:
            btn_compile = Gtk.Button(icon_name="applications-engineering-symbolic")
            btn_compile.set_tooltip_text(t("widgets/block_card.py:172:42"))
            btn_compile.add_css_class("block-action-btn")
            btn_compile.connect("clicked", lambda *_: self.on_compile_cb(self.block))
            action_btns.append(btn_compile)

        # Bouton No Code (🧬) : ouvre la projection no-code du bloc
        # (_open_nocode_dialog). Restauré (19/09/2026) après avoir été
        # supprimé par erreur au profit du badge. Affiché uniquement si le
        # bloc est éligible (même règle qu'à l'origine : le registre no-code
        # lui résout un éditeur). Icône seule + tooltip, comme les autres
        # boutons d'action du groupe.
        if self._nocode_eligible() and not _dm:
            btn_nocode = Gtk.Button(icon_name="applications-development-symbolic")
            _tip = t("widgets/block_card.py:nocode:tooltip")
            if _tip == "widgets/block_card.py:nocode:tooltip":  # clé absente du catalogue
                _tip = t("widgets/block_card.py:tip:nocode")
            btn_nocode.set_tooltip_text(_tip)
            btn_nocode.add_css_class("block-action-btn")
            btn_nocode.add_css_class("btn-nocode")
            btn_nocode.connect("clicked", self._open_nocode_dialog)
            action_btns.append(btn_nocode)

        # Bouton Fiche (ℹ) : informations de CE bloc uniquement (identité, position, signature, paramètres, appels, complexité, utilisation).
        if not _dm:
            btn_fiche = Gtk.Button(icon_name="dialog-information-symbolic")
            btn_fiche.set_tooltip_text(t("widgets/block_card.py:tip:fiche"))
            btn_fiche.add_css_class("block-action-btn")
            btn_fiche.connect("clicked", self._open_fiche)
            action_btns.append(btn_fiche)

        # Bouton Étendre / Compresser : découpe VISUELLE d'un bloc long en sous-blocs (le code du fichier n'est jamais
        # modifié, voir block_expand.py). Premier sous-bloc d'un groupe étendu -> « Compresser » ; sinon « Étendre » si le
        # bloc dépasse la limite et peut être découpé (jamais pour HTML/CSS).
        if not _dm:
            if self.on_collapse_cb is not None:
                btn_expand = icon_button("block_collapse")
                btn_expand.add_css_class("block-action-btn")
                btn_expand.connect("clicked", lambda *_: self.on_collapse_cb(self.block))
                action_btns.append(btn_expand)
            elif self.on_expand_cb is not None and can_expand(self.block, self.file_ext):
                btn_expand = icon_button("block_expand")
                btn_expand.add_css_class("block-action-btn")
                btn_expand.connect("clicked", lambda *_: self.on_expand_cb(self.block))
                action_btns.append(btn_expand)

        # Boutons Déplacement
        btn_up = Gtk.Button(icon_name="go-up-symbolic")
        btn_up.set_tooltip_text(t("widgets/block_card.py:179:33"))
        btn_up.add_css_class("block-action-btn")
        btn_up.connect("clicked", lambda *_: self._move_block(-1))
        
        btn_down = Gtk.Button(icon_name="go-down-symbolic")
        btn_down.set_tooltip_text(t("widgets/block_card.py:184:35"))
        btn_down.add_css_class("block-action-btn")
        btn_down.connect("clicked", lambda *_: self._move_block(1))
        
        if not _dm:
            action_btns.append(btn_up)
            action_btns.append(btn_down)

        # Boutons Actions
        for icon_name, tooltip, cb, css in [
            ("document-open-symbolic", t("widgets/block_card.py:tip:view"), self._view_code,   "btn-view"),
            ("document-edit-symbolic", t("widgets/block_card.py:tip:inline"), self._toggle_edit, "btn-edit"),
            ("edit-copy-symbolic",     t("widgets/block_card.py:tip:copy"),self._do_copy,     "btn-copy"),
            ("edit-delete-symbolic",   t("widgets/block_card.py:tip:delete"),self._do_delete,   "btn-delete"),
        ]:
            if _dm and css != "btn-view":
                continue
            btn = Gtk.Button(icon_name=icon_name)
            btn.set_tooltip_text(t("widgets/block_card.py:709:34") if _dm else tooltip)
            btn.add_css_class("block-action-btn")
            btn.add_css_class(css)
            btn.connect("clicked", cb)
            action_btns.append(btn)

        header.append(action_btns)
        header.append(self.lbl_lines)   # statistiques du bloc : toujours visibles, après les boutons
        header.append(self.dot_longueur)

        # §zone d'action masquée par défaut : le groupe de boutons n'apparaît
        # qu'au survol de la carte, quand le bloc est sélectionné (clic sur
        # le header — seul déclencheur sur écran tactile) ou quand le focus
        # clavier est dans la carte (Tab / flèches sur le header).
        self.action_group = action_btns
        action_btns.set_visible(False)
        _motion = Gtk.EventControllerMotion.new()
        _motion.connect("enter", lambda *_: self._set_actions_hover(True))
        _motion.connect("leave", lambda *_: self._set_actions_hover(False))
        self.add_controller(_motion)
        self.connect("notify::contains-focus", self._on_contains_focus_changed)
            
        # Clic sur le header = sélectionner le bloc (bouton principal = 1)
        gesture = Gtk.GestureClick.new()
        gesture.set_button(1)
        gesture.connect("released", self._on_header_click)
        header.add_controller(gesture)

        # ── Navigation clavier entre blocs ────────────────────────────────
        # Le header devient focusable (Tab l'atteint comme n'importe quel
        # bouton) et gère lui-même haut/bas/Origine/Fin pour sauter au
        # header du bloc précédent/suivant/premier/dernier dans blocks_box,
        # Entrée/Espace pour ouvrir l'édition inline (équivalent du bouton
        # ✏), et Suppr pour supprimer le bloc (équivalent du bouton ✕) —
        # sans jamais toucher aux boutons ⬆/⬇ existants, qui réordonnent
        # réellement le bloc et restent des actions distinctes au clic.
        header.set_can_focus(True)
        header.set_focusable(True)
        self.header = header
        header_key_ctrl = Gtk.EventControllerKey()
        header_key_ctrl.connect("key-pressed", self._on_header_key_pressed)
        header.add_controller(header_key_ctrl)

        self.append(header)
        
        # Barre accentuée
        bar = Gtk.Box()
        bar.set_size_request(-1, 2)
        bar.add_css_class("block-accent-bar")
        bar.add_css_class(f"accent-{self.block['type']}")
        self.append(bar)

    def _set_actions_hover(self, hover: bool):
        self._actions_hover = hover
        self._refresh_actions_visibility()

    def _on_contains_focus_changed(self, *_):
        self._actions_focus = self.get_property("contains-focus")
        self._refresh_actions_visibility()

    def _refresh_actions_visibility(self):
        """Zone d'action visible seulement si survol, sélection (simple ou
        multiple) ou focus dans la carte ; masquée sinon."""
        grp = getattr(self, "action_group", None)
        if grp is None:
            return
        grp.set_visible(bool(
            getattr(self, "_actions_hover", False)
            or getattr(self, "_actions_focus", False)
            or self.selected
            or self.multi_selected
        ))

    def _on_header_click(self, gesture, n_press, x, y):
        """Sélectionne ce bloc au clic sur le header (toggle) ; Ctrl+clic bascule
        ce bloc dans la sélection multiple (mode multi-bloc, voir Deeper) sans
        toucher à la sélection de navigation habituelle."""
        self.header.grab_focus()
        if self.on_multi_toggle_cb and (gesture.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK):
            self.on_multi_toggle_cb(self)
            return
        if self.on_select_cb:
            self.on_select_cb(self)

    def set_multi_selected(self, selected: bool):
        self.multi_selected = selected
        (self.add_css_class if selected else self.remove_css_class)("block-multi-selected")
        self._refresh_actions_visibility()

    def _on_header_key_pressed(self, controller, keyval, keycode, state):
        """Navigation clavier entre blocs, depuis le header du bloc focus :
        Haut/Bas → header du bloc précédent/suivant ; Origine/Fin → premier/
        dernier bloc ; Entrée/Espace → édition inline (bouton ✏) ; Suppr →
        supprimer ce bloc (bouton ✕) ; Ctrl+Haut/Ctrl+Bas → réordonner
        réellement le bloc (équivalent des boutons ⬆/⬇, plutôt que de leur
        faire perdre leur sens de "déplacement" au profit de la navigation).
        Dans tous les cas de navigation (Haut/Bas/Origine/Fin), le bloc ciblé
        est aussi sélectionné (via on_select_cb) — sans ça, seul le focus
        clavier se déplaçait (peu ou pas visible selon le thème) alors que
        le surlignage "block-selected" restait sur l'ancien bloc : la
        navigation semblait ne rien faire à l'écran."""
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        if keyval == Gdk.KEY_Down:
            if ctrl and self.on_use_ctx_cb is None:
                self._move_block(1)
            else:
                nxt = self.get_next_sibling()
                while nxt is not None and (not hasattr(nxt, "header") or not nxt.get_visible()):
                    nxt = nxt.get_next_sibling()
                if nxt is not None:
                    if self.on_select_cb:
                        self.on_select_cb(nxt)
                    nxt.header.grab_focus()
            return True
        if keyval == Gdk.KEY_Up:
            if ctrl and self.on_use_ctx_cb is None:
                self._move_block(-1)
            else:
                prv = self.get_prev_sibling()
                while prv is not None and (not hasattr(prv, "header") or not prv.get_visible()):
                    prv = prv.get_prev_sibling()
                if prv is not None:
                    if self.on_select_cb:
                        self.on_select_cb(prv)
                    prv.header.grab_focus()
            return True
        if keyval == Gdk.KEY_Home:
            parent = self.get_parent()
            first = parent.get_first_child() if parent is not None else None
            while first is not None and (not hasattr(first, "header") or not first.get_visible()):
                first = first.get_next_sibling()
            if first is not None:
                if self.on_select_cb:
                    self.on_select_cb(first)
                first.header.grab_focus()
            return True
        if keyval == Gdk.KEY_End:
            parent = self.get_parent()
            child = parent.get_first_child() if parent is not None else None
            last = None
            while child is not None:
                if hasattr(child, "header") and child.get_visible():
                    last = child
                child = child.get_next_sibling()
            if last is not None:
                if self.on_select_cb:
                    self.on_select_cb(last)
                last.header.grab_focus()
            return True
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            if self.on_select_cb:
                self.on_select_cb(self)
            (self._view_code if self.on_use_ctx_cb else self._toggle_edit)()
            return True
        if keyval in (Gdk.KEY_Delete, Gdk.KEY_KP_Delete):
            if self.on_use_ctx_cb is None:
                self._do_delete()
            return True
        return False

    def set_selected(self, selected: bool):
        """Active ou désactive l'état de sélection visuelle."""
        self.selected = selected
        if selected:
            self.add_css_class("block-selected")
        else:
            self.remove_css_class("block-selected")
        self._refresh_actions_visibility()

    def _setup_source_buffer(self, buffer: GtkSource.Buffer, text: str):
        """
        Configure un GtkSource.Buffer avec le bon langage et thème.
        Robuste : essaie plusieurs variantes de nom de langage (lang-js,
        javascript, JavaScript, js) + alias par extension, et plusieurs
        thèmes sombres en fallback pour garantir la coloration.
        """
        # ── LANGAGE ─────────────────────────────────────────────
        lang_mgr = GtkSource.LanguageManager.get_default()
        lang_id = self._get_lang_id()

        # Liste d'alias à essayer si le premier ID ne donne rien
        aliases = self._lang_aliases(lang_id)
        language = None
        for candidate in aliases:
            language = lang_mgr.get_language(candidate)
            if language is not None:
                break

        # Tentative ultime : recherche par pattern (par exemple 'js' → 'javascript')
        if language is None and lang_id:
            # Certains managers exposent get_language() insensible à la casse
            for name in ("javascript", "jscript", "java", "typescript", "python3", "python"):
                language = lang_mgr.get_language(name)
                if language is not None:
                    break

        if language is not None:
            buffer.set_language(language)
        colorier_tampon(buffer, lang_id)   # éléments : module, point, méthode, variable...
        # Sinon : pas de coloration spécifique, mais le buffer reste fonctionnel

        # ── THÈME / SCHÉMA DE COULEURS ──────────────────────────
        from ..styles_unifie import enregistrer_schema_gtksource, nom_schema
        enregistrer_schema_gtksource()
        scheme_mgr = GtkSource.StyleSchemeManager.get_default()
        scheme = (
            scheme_mgr.get_scheme(nom_schema())
            or scheme_mgr.get_scheme('gy-dark')
            or scheme_mgr.get_scheme('Adwaita-dark')
            or scheme_mgr.get_scheme('classic-dark')
            or scheme_mgr.get_scheme('cobalt')
            or scheme_mgr.get_scheme('oblivion')
            or scheme_mgr.get_scheme('kate')
            or scheme_mgr.get_scheme('solarized-dark')
            or scheme_mgr.get_scheme('tango')
        )
        if scheme is not None:
            buffer.set_style_scheme(scheme)

        buffer.set_text(text)

    @staticmethod
    def _lang_aliases(lang_id: str) -> list[str]:
        """
        Retourne une liste d'alias à essayer pour récupérer un langage GtkSource.
        Garantit que JS, TS, HTML, CSS, Python, etc. sont correctement résolus
        même sur des installations minimales.
        """
        aliases_map = {
            # JS & dérivés
            "javascript": ["javascript", "js", "JavaScript", "jscript"],
            "js":         ["javascript", "js", "JavaScript", "jscript"],
            "jsx":        ["jsx", "javascript", "js", "JavaScript"],
            "typescript": ["typescript", "ts", "TypeScript", "javascript", "js"],
            "ts":         ["typescript", "ts", "TypeScript", "javascript", "js"],
            "tsx":        ["tsx", "typescript", "javascript", "js"],
            # Web
            "html":       ["html", "HTML", "html5"],
            "css":        ["css", "CSS"],
            "scss":       ["scss", "SCSS", "css"],
            "sass":       ["sass", "SASS"],
            "less":       ["less", "LESS", "css"],
            # Scripts
            "python":     ["python3", "python", "Python", "py"],
            "py":         ["python3", "python", "Python", "py"],
            "ruby":       ["ruby", "Ruby", "rb"],
            "rb":         ["ruby", "Ruby"],
            "php":        ["php", "PHP"],
            "perl":       ["perl", "Perl", "pl"],
            "lua":        ["lua", "Lua"],
            "sh":         ["sh", "bash", "shell", "Bash", "Shell-script"],
            "bash":       ["sh", "bash", "shell", "Bash", "Shell-script"],
            "fish":       ["fish", "Fish"],
            # C-family
            "c":          ["c", "C"],
            "cpp":        ["cpp", "C++", "c++", "c"],
            "objc":       ["objc", "objective-c", "objective_c"],
            "cs":         ["cs", "c-sharp", "C#"],
            # JVM
            "java":       ["java", "Java"],
            "kotlin":     ["kotlin", "Kotlin"],
            "scala":      ["scala", "Scala"],
            "groovy":     ["groovy", "Groovy"],
            # Systèmes
            "go":         ["go", "Go"],
            "rust":       ["rust", "Rust"],
            "swift":      ["swift", "Swift"],
            # Données
            "sql":        ["sql", "SQL"],
            "json":       ["json", "JSON"],
            "xml":        ["xml", "XML"],
            "yaml":       ["yaml", "YAML", "yml"],
            "toml":       ["toml", "TOML"],
            # Divers
            "markdown":   ["markdown", "Markdown", "md"],
            "ini":        ["ini", "INI"],
            "dockerfile": ["dockerfile", "Dockerfile"],
            "rst":        ["rst", "RST", "rest"],
            "diff":       ["diff", "Diff"],
            "makefile":   ["makefile", "Makefile", "make"],
        }
        return aliases_map.get(lang_id, [lang_id, lang_id.capitalize(), lang_id.upper()])

    def _build_editor(self):
        """Ne construit ICI que le conteneur (léger, toujours caché) —
        PAS le GtkSource.View/Buffer réel. §correctif perf (17/09/2026) :
        avant, chaque BlockCard instanciait immédiatement une vue+buffer
        GtkSource complète (résolution de langage + set_text, qui lance la
        coloration syntaxique) dès __init__, MÊME pour les blocs jamais
        dépliés — donc à l'ouverture d'un fichier de centaines de blocs,
        tout ce travail était fait pour rien avant même que l'utilisateur
        ne regarde un seul bloc. C'est d'ailleurs exactement ce que le
        commentaire de _on_block_search_changed (block_editor_view.py,
        _SEARCH_AUTO_EXPAND_LIMIT) supposait déjà être vrai (« chaque
        dépliage instancie un GtkSource.View ») sans que ce soit
        réellement le cas — ce correctif aligne le code sur cette
        hypothèse. Le GtkSource.View/Buffer réel n'est désormais construit
        qu'à la demande, via _ensure_editor_ui(), la première fois qu'on
        en a réellement besoin (dépliage, recherche dans le code,
        synchronisation depuis un dialogue IA/popup déjà ouvert)."""
        self.editor_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(self.editor_box, 0)
        self.editor_box.set_margin_start(12)
        self.editor_box.set_margin_end(12)
        self.editor_box.set_margin_bottom(8)
        self.editor_box.set_visible(False)
        self.append(self.editor_box)
        self._editor_ui_built = False
        self.textview = None
        self._search_settings = None
        self._search_context = None

    def _ensure_editor_ui(self):
        """Construit paresseusement le GtkSource.View/Buffer réel (et la
        barre Annuler) dans self.editor_box — idempotent, sans effet si
        déjà construit. Lit self.block["code"] au moment de l'appel, donc
        toujours à jour même si le code a été modifié pendant que le bloc
        était replié (aucune resynchronisation séparée nécessaire)."""
        if self._editor_ui_built:
            return
        self._editor_ui_built = True

        # Vue Source avec coloration syntaxique par langage
        self.textview = GtkSource.View()
        self.textview.set_monospace(True)
        self.textview.set_editable(True)          # §correctif : défaut GTK = False → code figé
        self.textview.set_wrap_mode(Gtk.WrapMode.NONE)
        self.textview.set_show_line_numbers(True)
        self.textview.set_highlight_current_line(True)
        self.textview.set_auto_indent(True)
        self.textview.set_insert_spaces_instead_of_tabs(True)
        self.textview.set_tab_width(4)
        self.textview.set_indent_width(4)
        self.textview.set_smart_home_end(True)
        self.textview.add_css_class("code-editor")

        buffer = GtkSource.Buffer()
        self._setup_source_buffer(buffer, self.block["code"])
        self.textview.set_buffer(buffer)
        _installer_autocomplete(self.textview, self._get_lang_id(), self.lang, self._project_root_cb)
        _installer_autoclose(self.textview, self._get_lang_id(), self.lang)  # paires (), "", <div></div>…

        scroll = Gtk.ScrolledWindow()
        # NEVER : en mode non-overlay, AUTOMATIC alloue des gouttières avant
        # l'application du CSS → espace mort. Le défilement (molette, trackpad)
        # continue via le ScrolledWindow lui-même. Hauteur fixe → NEVER suffit.
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)
        scroll.set_size_request(-1, 200)
        scroll.set_child(self.textview)
        # Taille fixe : le code passe à la ligne et défile dans sa zone, il ne déborde jamais.
        self.textview.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_propagate_natural_width(False)
        scroll.set_propagate_natural_height(False)

        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/block_card.py:439:39"))
        btn_cancel.add_css_class("cancel-btn")
        btn_cancel.connect("clicked", self._toggle_edit)
        bar.append(btn_cancel)

        self.editor_box.append(scroll)
        self.editor_box.append(bar)

    def highlight_search(self, query: str):
        """Surligne toutes les occurrences de `query` et scrolle jusqu'à la
        première. Utilise le signal notify::occurrences-count pour attendre
        que GtkSource ait fini de scanner le buffer (fonctionne sur n'importe
        quelle taille). Token de génération pour annuler les callbacks périmés.
        """
        if not query:
            return self.clear_search_highlight()

        self._ensure_editor_ui()
        buf = self.textview.get_buffer()
        if buf.get_char_count() == 0 and self.block.get("code", ""):
            buf.set_text(self.block["code"])

        if not hasattr(self, "_search_gen"):
            self._search_gen = 0
        self._search_gen += 1
        gen = self._search_gen

        def _setup_context():
            if self._search_context is None:
                self._search_settings = GtkSource.SearchSettings()
                self._search_settings.set_case_sensitive(False)
                self._search_settings.set_at_word_boundaries(False)
                self._search_settings.set_regex_enabled(False)
                self._search_settings.set_wrap_around(True)
                self._search_context = GtkSource.SearchContext.new(buf, self._search_settings)
                self._search_context.set_highlight(True)
            self._search_settings.set_search_text(query)

        def _scroll_to_first():
            """Scroll vers la 1ère occurrence — appelé seulement quand le scan est fini."""
            if self._search_gen != gen:
                return
            found, match_start, match_end, _ = self._search_context.forward(buf.get_start_iter())
            if found:
                buf.place_cursor(match_start)
                self.textview.scroll_to_iter(match_start, 0.1, True, 0.0, 0.3)

        def _wait_for_scan_then_scroll():
            """Attend que occurrences-count soit >= 0 (scan terminé) puis scrolle."""
            if self._search_gen != gen:
                return
            handler_id = [None]
            def _on_occurrences_changed(ctx, _param):
                if self._search_gen != gen:
                    if handler_id[0] is not None:
                        ctx.disconnect(handler_id[0])
                        handler_id[0] = None
                    return
                count = ctx.get_occurrences_count()
                if count < 0:
                    return  # encore en cours de scan, on attend
                # Scan terminé
                if handler_id[0] is not None:
                    ctx.disconnect(handler_id[0])
                    handler_id[0] = None
                GLib.idle_add(_scroll_to_first)
            handler_id[0] = self._search_context.connect(
                "notify::occurrences-count", _on_occurrences_changed
            )
            # Cas où le scan est déjà terminé avant qu'on connecte le signal
            if self._search_context.get_occurrences_count() >= 0:
                self._search_context.disconnect(handler_id[0])
                handler_id[0] = None
                GLib.idle_add(_scroll_to_first)

        def _apply():
            if self._search_gen != gen:
                return False
            _setup_context()
            _wait_for_scan_then_scroll()
            return False

        if self.textview.get_mapped():
            GLib.idle_add(_apply)
        else:
            handler_id = [None]
            def _on_map(*_):
                if handler_id[0] is not None:
                    self.textview.disconnect(handler_id[0])
                    handler_id[0] = None
                GLib.idle_add(_apply)
            handler_id[0] = self.textview.connect("map", _on_map)

    def clear_search_highlight(self):
        if not hasattr(self, "_search_gen"):
            self._search_gen = 0
        self._search_gen += 1  # annule tout callback highlight en vol
        if self._search_settings is not None:
            self._search_settings.set_search_text(None)

    def highlight_name_match(self, query: str):
        """Surligne en couleur, directement dans le titre de la carte (sans avoir
        besoin de l'ouvrir), la portion du nom qui correspond à `query` — comme
        highlight_search() le fait déjà pour le code."""
        text = self._name_display_text
        if not query:
            self.lbl_name.set_text(text)
            return
        lower_text = text.lower()
        lower_query = query.lower()
        idx = lower_text.find(lower_query)
        if idx == -1:
            self.lbl_name.set_text(text)
            return
        before = GLib.markup_escape_text(text[:idx])
        match = GLib.markup_escape_text(text[idx: idx + len(query)])
        after = GLib.markup_escape_text(text[idx + len(query):])
        self.lbl_name.set_markup(
            f'{before}<span background="#4aa3df" foreground="#0b1b26">{match}</span>{after}'
        )
        
    def _toggle_edit(self, *_):
        self._ensure_editor_ui()
        if self.expanded:
            self.block["code"] = self.textview.get_buffer().get_text(
                self.textview.get_buffer().get_start_iter(), 
                self.textview.get_buffer().get_end_iter(), 
                True
            )
            self._refresh_lines()
            self.on_save_cb(self.block, self.block["code"])
            
        self.expanded = not self.expanded
        self.editor_box.set_visible(self.expanded)

    def _view_code(self, *_):
        dialog = Gtk.Dialog(title=tf("widgets/block_card.py:576:36", t_const(self.block['name'], "parser.py")), transient_for=self.get_root())
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(800, 500)
        dialog.set_decorated(False)
        dialog.set_resizable(True)
        bind_window_close_controls(dialog)
        _install_failsafe_close_bar(dialog)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(content, 12)
        dialog.get_content_area().append(content)

        # ── BARRE DE RECHERCHE ────────────────────────────────────────
        search_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        search_entry = Gtk.SearchEntry()
        search_entry.set_placeholder_text(t("widgets/block_card.py:587:43"))
        search_entry.set_hexpand(True)
        search_bar.append(search_entry)
        btn_prev = Gtk.Button(icon_name="go-up-symbolic")
        btn_prev.set_tooltip_text(t("widgets/block_card.py:591:35"))
        btn_prev.add_css_class("flat")
        search_bar.append(btn_prev)
        match_label = Gtk.Label(label="")
        match_label.add_css_class("dim-label")
        search_bar.append(match_label)
        content.append(search_bar)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        scroll.set_hexpand(True)

        textview = GtkSource.View()
        textview.set_monospace(True)
        textview.set_editable(True)
        textview.set_wrap_mode(Gtk.WrapMode.WORD)
        textview.set_show_line_numbers(True)
        textview.set_highlight_current_line(True)
        textview.set_auto_indent(True)
        textview.set_insert_spaces_instead_of_tabs(True)
        textview.set_smart_home_end(True)
        textview.add_css_class("code-editor")

        buffer = GtkSource.Buffer()
        self._setup_source_buffer(buffer, self.block["code"])
        textview.set_buffer(buffer)
        _installer_autocomplete(textview, self._get_lang_id(), self.lang, self._project_root_cb)
        _installer_autoclose(textview, self._get_lang_id(), self.lang)

        scroll.set_child(textview)
        content.append(scroll)

        # ── LOGIQUE DE RECHERCHE ──────────────────────────────────────
        popup_search_settings = GtkSource.SearchSettings()
        popup_search_settings.set_case_sensitive(False)
        popup_search_settings.set_at_word_boundaries(False)
        popup_search_settings.set_regex_enabled(False)
        popup_search_settings.set_wrap_around(True)
        popup_search_ctx = GtkSource.SearchContext.new(buffer, popup_search_settings)
        popup_search_ctx.set_highlight(True)
        popup_search_gen = [0]  # token d'annulation pour les callbacks en vol

        def _update_match_label(*_):
            n = popup_search_ctx.get_occurrences_count()
            if n < 0:
                match_label.set_text(t("widgets/block_card.py:638:38"))
            elif n == 0:
                match_label.set_text(t("widgets/block_card.py:640:38"))
            else:
                match_label.set_text(tf("widgets/block_card.py:643:39", n))

        # Connecter le signal une fois pour toujours pour mettre à jour le label
        popup_search_ctx.connect("notify::occurrences-count", _update_match_label)

        def _navigate(forward: bool):
            """Navigue seulement quand le scan est terminé (occurrences-count >= 0)."""
            def _do_nav():
                insert = buffer.get_iter_at_mark(buffer.get_insert())
                if forward:
                    found, start, end, _ = popup_search_ctx.forward(insert)
                else:
                    found, start, end, _ = popup_search_ctx.backward(insert)
                if found:
                    buffer.select_range(start, end)
                    textview.scroll_to_mark(buffer.get_insert(), 0.1, True, 0.5, 0.5)

            if popup_search_ctx.get_occurrences_count() >= 0:
                _do_nav()
            else:
                # Scan encore en cours : attendre la fin
                handler_id = [None]
                def _on_ready(ctx, _param):
                    if ctx.get_occurrences_count() < 0:
                        return
                    if handler_id[0] is not None:
                        ctx.disconnect(handler_id[0])
                        handler_id[0] = None
                    GLib.idle_add(_do_nav)
                handler_id[0] = popup_search_ctx.connect("notify::occurrences-count", _on_ready)

        def _on_search_changed(entry):
            popup_search_gen[0] += 1
            gen = popup_search_gen[0]
            q = entry.get_text()
            popup_search_settings.set_search_text(q if q else None)
            if not q:
                match_label.set_text("")
                return
            # Attendre fin du scan puis scroller vers la 1ère occurrence
            def _auto_scroll():
                if popup_search_gen[0] != gen:
                    return
                if popup_search_ctx.get_occurrences_count() < 0:
                    return  # pas encore fini, le signal notify s'en chargera
                found, start, end, _ = popup_search_ctx.forward(buffer.get_start_iter())
                if found:
                    buffer.select_range(start, end)
                    textview.scroll_to_mark(buffer.get_insert(), 0.1, True, 0.5, 0.5)

            handler_id = [None]
            def _on_scan_done(ctx, _param):
                if popup_search_gen[0] != gen:
                    if handler_id[0] is not None:
                        ctx.disconnect(handler_id[0])
                        handler_id[0] = None
                    return
                if ctx.get_occurrences_count() < 0:
                    return
                if handler_id[0] is not None:
                    ctx.disconnect(handler_id[0])
                    handler_id[0] = None
                GLib.idle_add(_auto_scroll)
            handler_id[0] = popup_search_ctx.connect("notify::occurrences-count", _on_scan_done)
            # Cas où déjà terminé
            if popup_search_ctx.get_occurrences_count() >= 0:
                if handler_id[0] is not None:
                    popup_search_ctx.disconnect(handler_id[0])
                    handler_id[0] = None
                GLib.idle_add(_auto_scroll)

        def _go_next(*_): _navigate(True)
        def _go_prev(*_): _navigate(False)

        search_entry.connect("search-changed", _on_search_changed)
        btn_prev.connect("clicked", _go_prev)
        search_entry.connect("activate", _go_next)
        search_entry.connect("next-match", _go_next)
        search_entry.connect("previous-match", _go_prev)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_box.set_halign(Gtk.Align.END)

        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.set_tooltip_text(t("widgets/block_card.py:726:37"))
        btn_copy.connect("clicked", lambda *_: self._do_copy())
        btn_box.append(btn_copy)

        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/block_card.py:1317:35"))
        btn_save.add_css_class("suggested-action")
        def _on_save_clicked(*_):
            self._save_from_popup(textview, dialog)
        btn_save.connect("clicked", _on_save_clicked)
        btn_box.append(btn_save)

        content.append(btn_box)

        dialog.present()
        
    def _save_from_popup(self, textview, dialog):
        buf = textview.get_buffer()
        new_code = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        # Rétractation D'ABORD (même règle que file_operations) : une exception dans on_save_cb
        # ne doit jamais laisser l'aperçu ouvert après « Enregistrer ».
        dialog.destroy()
        self.block["code"] = new_code
        self._refresh_lines()
        self.on_save_cb(self.block, self.block["code"])
        # Ne force pas la construction de l'éditeur inline s'il n'existe pas
        # encore (bloc jamais déplié) — _ensure_editor_ui() relira de toute
        # façon self.block["code"] (déjà à jour ci-dessus) à la demande.
        if self._editor_ui_built:
            self.textview.get_buffer().set_text(self.block["code"])

    def _open_fiche(self, *_):
        """Fiche du bloc : analyse pure du bloc (block_fiche), fichier et projet courants pour la recherche d'utilisations."""
        try:
            from .block_fiche_dialog import BlockFicheDialog
            BlockFicheDialog(self.get_root(), self.block, self.file_ext, self._project_root_cb(), getattr(self.parent_window, "current_file", None),
                            open_file=getattr(self.parent_window, "load_file", None)).present()
        except Exception:
            signaler_erreur()

    def _do_save(self, *_):
        self._ensure_editor_ui()
        self.block["code"] = self.textview.get_buffer().get_text(
            self.textview.get_buffer().get_start_iter(), 
            self.textview.get_buffer().get_end_iter(), 
            True
        )
        self._refresh_lines()
        self.on_save_cb(self.block, self.block["code"])
        self._toggle_edit()

    def _do_copy(self, *_): 
        Gdk.Display.get_default().get_clipboard().set(self.block["code"])
        
    def _do_delete(self, *_): 
        self.on_delete_cb(self.block)

    def _open_ai_dialog(self, *_):
        if not self.ai_engine or not self.parent_window: return
        
        root = self.get_root()
        if not root: return

        # CORRECTIF (même bug qu'ailleurs dans ce fichier) : project_root
        # ne vit jamais sur la fenêtre GTK — seul get_project_root_cb,
        # transmis par BlockEditorView, sait le retrouver.
        get_root_cb = getattr(self.parent_window, "get_project_root_cb", None)
        project_root = get_root_cb() if get_root_cb else None
            
        def on_confirm(block, new_code):
            self.block["code"] = new_code
            self._refresh_lines()
            self.on_save_cb(self.block, new_code)
            # Même principe que _save_from_popup : pas de construction
            # forcée si le bloc n'a jamais été déplié.
            if self._editor_ui_built:
                self.textview.get_buffer().set_text(new_code)
            if hasattr(root, '_show_toast'):
                root._show_toast(t("widgets/block_card.py:1384:34"))

        # Récupère le contenu complet du fichier pour le mode fichier entier
        whole_file_content = ""
        whole_file_cb = None
        if hasattr(self.parent_window, 'blocks'):
            whole_file_content = "".join(b["code"] for b in self.parent_window.blocks)
        if hasattr(self.parent_window, '_render_blocks'):
            def on_confirm_whole(block, new_full_content):
                """Reparse le fichier entier et met à jour l'éditeur."""
                from ..parser import parse_blocks
                import threading as _threading
                file_str = str(self.parent_window.current_file) if hasattr(self.parent_window, 'current_file') and self.parent_window.current_file else ""
                def _bg():
                    new_blocks = parse_blocks(new_full_content, file_str)
                    def _apply():
                        self.parent_window.blocks = new_blocks
                        self.parent_window._push_state()
                        self.parent_window._modified = True
                        self.parent_window._render_blocks()
                        if hasattr(root, '_show_toast'):
                            root._show_toast(t("widgets/block_card.py:1405:46"))
                    GLib.idle_add(_apply)
                _threading.Thread(target=_bg, daemon=True).start()
            whole_file_cb = on_confirm_whole

        dialog = AIModificationDialog(
            root, self.block, self.ai_engine, on_confirm,
            project_root=project_root,
            whole_file_content=whole_file_content,
            on_confirm_whole_cb=whole_file_cb,
        )
        dialog.present()
        return dialog

    def _open_explain_dialog(self, *_):
        if not self.ai_engine or not self.parent_window: return

        root = self.get_root()
        if not root: return

        dialog = AIExplainDialog(root, self.block, self.ai_engine)
        dialog.present()

    def _move_block(self, direction):
        """Déplace le bloc et sauvegarde."""
        def find_and_swap(blocks_list, target_block, dir):
            for i, b in enumerate(blocks_list):
                if b is target_block:
                    def _same_group(other):  # sous-blocs d'un groupe étendu : on ne les sort pas de leur groupe
                        return tuple(other.get("_xpath") or ()) == tuple(b.get("_xpath") or ())
                    if dir == -1 and i > 0 and _same_group(blocks_list[i-1]):
                        blocks_list[i], blocks_list[i-1] = blocks_list[i-1], blocks_list[i]
                        return True
                    elif dir == 1 and i < len(blocks_list) - 1 and _same_group(blocks_list[i+1]):
                        blocks_list[i], blocks_list[i+1] = blocks_list[i+1], blocks_list[i]
                        return True
                if "children" in b and b["children"]:
                    if find_and_swap(b["children"], target_block, dir):
                        return True
            return False

        editor_view = self.parent_window
        
        if hasattr(editor_view, 'blocks') and find_and_swap(editor_view.blocks, self.block, direction):
            editor_view._push_state()
            editor_view._modified = True
            editor_view._render_blocks()
            
            if hasattr(editor_view, 'toast_cb'):
                editor_view.toast_cb(t("widgets/block_card.py:1459:38"))
        else:
            if hasattr(editor_view, 'toast_cb'):
                editor_view.toast_cb(t("widgets/block_card.py:1462:38"))