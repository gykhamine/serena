"""Package widgets - Export automatique des classes"""

from .block_card import BlockCard
from .file_panel import FilePanel
from .terminal_panel import TerminalPanel
from .control_panel import ControlPanel
from .activity_bar import ActivityBar, PluginActivityBar
from .c_compiler_dialog import CCompilerDialog
from .native_cpp_builder_dialog import NativeCppBuilderDialog
from .native_struct_class_widget import NativeStructClassWidget
from .js_builder_dialog import JsBuilderDialog
from .js_editor_widget import JsEditorWidget
from .css_builder_dialog import CssBuilderDialog
from .readme_builder_dialog import ReadmeBuilderDialog
from .tab_button import TabButton
from .block_editor_view import BlockEditorView
from .directory_picker_row import DirectoryPickerRow
from .partition_picker_row import PartitionPickerRow
from .settings_dialog import SettingsDialog
from .language_dialog import LanguageDialog
from .project_dashboard import ProjectDashboardDialog
from .prompt_manager_dialog import PromptManagerDialog
from .cache_manager_dialog import CacheManagerDialog
from .db_manager_dialog import DbManagerDialog
from .responsive import ResponsiveRoot, RigidPane, free_paned, classify_width
# NOTE (séparation app/extensions) : ESP32ManagerPage/ESP32ManagerDialog et
# MountManagerDialog sont désormais des extensions — voir
# extensions_disponibles/ à la racine de la distribution.
from .wifi_connect_dialog import WifiConnectDialog
from .console_log_dialog import ConsoleLogDialog
from .wallpaper_dialog import WallpaperSlideshowDialog
from .token_counter import TokenCounterWidget

from .update_dialog import UpdateDialog
from .tor_dir_auth_dialog import TorDirAuthDialog
from .universal_builder_dialog import UniversalBuilderDialog

from .embedded_browser import EmbeddedBrowser
