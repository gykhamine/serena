"""launchers — ouverture des constructeurs et dialogues (Django, logique, natif, JS, CSS, README, outils systeme).

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...ai_engine import BusinessProcessDialog, ProjectGeneratorDialog
from ..django_settings_dialog import DjangoSettingsEditorDialog
from ..django_urls_dialog import DjangoUrlsEditorDialog
from ..django_views_builder_dialog import DjangoViewsBuilderDialog
from ..django_models_dialog import DjangoModelsDialog
from ..django_forms_dialog import DjangoFormsDialog
from ..django_templates_dialog import DjangoTemplateBuilderDialog
from ..django_admin_builder_dialog import DjangoAdminBuilderDialog
from ..django_signals_dialog import DjangoSignalsBuilderDialog
from ..django_templatetags_dialog import DjangoTemplateTagsBuilderDialog
from ..logic_module_dialog import LogicModuleBuilderDialog
from ..native_cpp_builder_dialog import NativeCppBuilderDialog
from ..js_builder_dialog import JsBuilderDialog
from ..css_builder_dialog import CssBuilderDialog
from ..readme_builder_dialog import ReadmeBuilderDialog
from ..django_migrations_dialog import DjangoMigrationsDialog
from ..ia_model_builder_dialog import IAModelBuilderDialog
from ..django_middleware_celery_dialog import DjangoMiddlewareCeleryDialog
from ..prompt_manager_dialog import PromptManagerDialog
from ..cache_manager_dialog import CacheManagerDialog
from ..db_manager_dialog import DbManagerDialog
from ..disasm_dialog import DisasmDialog
from ..selinux_dialog import SELinuxDialog
from ..wireshark_dialog import WiresharkDialog
from ..system_explorer_dialog import SystemExplorerDialog
from ..tor_hidden_service_dialog import TorHiddenServiceDialog
from ..tor_relay_dialog import TorRelayDialog
from ..tor_dir_auth_dialog import TorDirAuthDialog


class LaunchersMixin:
    """Méthodes de ControlPanel : ouverture des constructeurs et dialogues (Django, logique, natif, JS, CSS, README, outils systeme)."""

    def open_models_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("models", str(root)), lambda: DjangoModelsDialog(
            self.get_root(), root, log_callback=self.terminal._log,
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_forms_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("forms", str(root)), lambda: DjangoFormsDialog(
            self.get_root(), root, log_callback=self.terminal._log,
            project_graph=self.get_project_graph(force_refresh=True),
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_views_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("views", str(root)), lambda: DjangoViewsBuilderDialog(
            self.get_root(), root,
            log_callback=self.terminal._log,
            project_graph=self.get_project_graph(force_refresh=True),
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_logic_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("logic", str(root)), lambda: LogicModuleBuilderDialog(
            self.get_root(), root,
            log_callback=self.terminal._log,
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_templates_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("templates", str(root)), lambda: DjangoTemplateBuilderDialog(
            self.get_root(), root,
            log_callback=self.terminal._log, on_open_in_editor=self.on_open_in_editor,
            project_graph=self.get_project_graph(force_refresh=True),
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_urls_editor(self, *_):
        root = self._require_project()
        if not root: return
        DjangoUrlsEditorDialog(self.get_root(), root, log_callback=self.terminal._log).present()

    def open_admin_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("admin", str(root)), lambda: DjangoAdminBuilderDialog(
            self.get_root(), root, log_callback=self.terminal._log,
            project_graph=self.get_project_graph(force_refresh=True),
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_signals_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("signals", str(root)), lambda: DjangoSignalsBuilderDialog(
            self.get_root(), root, log_callback=self.terminal._log,
            on_open_in_editor=self.on_open_in_editor,
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_templatetags_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("templatetags", str(root)), lambda: DjangoTemplateTagsBuilderDialog(
            self.get_root(), root, log_callback=self.terminal._log,
            on_open_in_editor=self.on_open_in_editor,
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_migrations(self, *_):
        root = self._require_project()
        if not root: return
        dlg = DjangoMigrationsDialog(self.get_root(), root,
                                     log_callback=self.terminal._log, on_open_in_editor=self.on_open_in_editor)
        self._arm_dialog(dlg); dlg.present()

    def open_ia_model_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("ia_models", str(root)), lambda: IAModelBuilderDialog(
            self.get_root(), root, log_callback=self.terminal._log))
        dlg.present()

    def open_settings_editor(self, *_):
        root = self._require_project()
        if not root: return
        DjangoSettingsEditorDialog(self.get_root(), root, self.get_config,
                                    log_callback=self.terminal._log).present()

    def open_middleware_celery(self, *_):
        root = self._require_project()
        if not root: return
        DjangoMiddlewareCeleryDialog(self.get_root(), root, log_callback=self.terminal._log,
                                      ai_engine=self.terminal.ai_engine).present()

    def open_native_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("native", str(root)), lambda: NativeCppBuilderDialog(
            self.get_root(), root, get_config=self.get_config,
            log_callback=self.terminal._log, on_open_in_editor=self.on_open_in_editor,
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_js_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("js", str(root)), lambda: JsBuilderDialog(
            self.get_root(), root,
            log_callback=self.terminal._log, on_open_in_editor=self.on_open_in_editor,
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_css_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("css", str(root)), lambda: CssBuilderDialog(
            self.get_root(), root,
            log_callback=self.terminal._log, on_open_in_editor=self.on_open_in_editor,
            ai_engine=self.terminal.ai_engine))
        dlg.present()

    def open_readme_builder(self, *_):
        root = self._require_project()
        if not root: return
        from ...nav_router import reuse
        dlg, _fresh = reuse(("readme", str(root)), lambda: ReadmeBuilderDialog(
            self.get_root(), root,
            log_callback=self.terminal._log, on_open_in_editor=self.on_open_in_editor,
            ai_engine=self.terminal.ai_engine))
        dlg.present()

# Dans la classe ControlPanel, remplacez la méthode _open_business_process par :

    def _open_business_process(self, *_):
        dialog = BusinessProcessDialog(self.get_root(), self.terminal.ai_engine, self.terminal._log, config_getter=self.get_config)
        self._arm_dialog(dialog)
        dialog.present()

    def _open_project_generator(self, *_):
        """Ouvre directement l'interface du Mode Projet (3 onglets : Interface IA / Fichiers détectés / Aperçu)."""
        dlg = ProjectGeneratorDialog(self.get_root(), self.terminal.ai_engine, self.terminal._log,
                                     project_root=self.get_project_root())
        self._arm_dialog(dlg); dlg.present()

    def _open_prompt_manager(self, *_):
        dlg = PromptManagerDialog(self.get_root(), show_toast=self.show_toast)
        dlg.present()

    def _open_cache_manager(self, *_):
        dlg = CacheManagerDialog(self.get_root(), show_toast=self.show_toast)
        dlg.present()

    # NOTE : _open_nmap / _open_dconf / _open_polkit / _open_sudoers restent
    # retirés — ce sont toujours des extensions (extensions_disponibles/) à
    # installer via la section Plugins. _open_wireshark / _open_selinux
    # ci-dessous, eux, ont été réintégrés (voir config_groups ci-dessus).

    def _open_disasm(self, *_):
        dlg = DisasmDialog(
            self.get_root(),
            ai_engine=self.ai_engine,
            log_callback=self.terminal._log,
            on_open_in_editor=self.on_open_in_editor,
        )
        dlg.present()

    def _open_selinux(self, *_):
        dlg = SELinuxDialog(
            parent=self.get_root(),
            log_callback=self.terminal._log,
            on_open_in_editor=self.on_open_in_editor,
        )
        self._arm_dialog(dlg)
        dlg.present()

    def _open_system_explorer(self, *_):
        dlg = SystemExplorerDialog(self.get_root(), ai_engine=self.ai_engine, log_callback=self.terminal._log)
        self._arm_dialog(dlg); dlg.present()

    def _open_wireshark(self, *_):
        dlg = WiresharkDialog(
            parent=self.get_root(),
            log_callback=self.terminal._log,
            on_open_in_editor=self.on_open_in_editor,
        )
        self._arm_dialog(dlg)
        dlg.present()

    # NOTE : _open_plymouth / _open_dracut ont été retirés — extensions
    # (extensions_disponibles/), à installer via la section Plugins.

    def _open_tor_hidden_service(self, *_):
        dlg = TorHiddenServiceDialog(
            parent=self.get_root(),
            log_callback=self.terminal._log,
            get_config=self.get_config,
            get_session=lambda: getattr(self, "current_session", None),
            show_toast=self.show_toast,
        )
        self._arm_dialog(dlg)
        dlg.present()

    def _open_tor_dir_auth(self, *_):
        dlg = TorDirAuthDialog(
            parent=self.get_root(),
            log_callback=self.terminal._log,
            show_toast=self.show_toast,
        )
        self._arm_dialog(dlg)
        dlg.present()

    def _open_tor_relay(self, *_):
        dlg = TorRelayDialog(
            parent=self.get_root(),
            log_callback=self.terminal._log,
            show_toast=self.show_toast,
        )
        self._arm_dialog(dlg)
        dlg.present()

    # NOTE : _open_sys_explorer / _open_python_modules / _open_dnf_packages /
    # _open_user_password / _open_iptables / _open_dd / _open_mount_manager /
    # _open_desktop_apps ont été retirés — extensions (extensions_disponibles/),
    # à installer via la section Plugins.

    def _open_db_manager(self, *_):
        dlg = DbManagerDialog(self.get_root(), get_config=self.get_config, show_toast=self.show_toast, on_recent_changed=self.on_recent_changed)
        dlg.present()
        dlg.present()
