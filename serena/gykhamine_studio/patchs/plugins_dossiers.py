"""Plugins : un dossier par plugin (marqueur plugin.json), installation fichier / dossier / zip — idempotent.
Branche widgets/plugin_install.py (nouveau) sur le chargeur, l'installation du Panneau de contrôle, la barre des plugins et l'API ;
corrige au passage les gabarits i18n de plugins.py à emplacements nommés ({label}, {e}...) que tf() ne pouvait pas remplir."""
import json, re
from pathlib import Path
R = Path(__file__).resolve().parent.parent

def rw(rel, fn):
    p = R / rel; s = p.read_text(encoding="utf-8"); n = fn(s)
    if n != s: p.write_text(n, encoding="utf-8"); print("modifié", rel)
def once(s, old, new):
    if new in s: return s
    assert s.count(old) == 1, old[:70]
    return s.replace(old, new)

def loader(s):
    s = once(s, "from ..async_utils import run_async\n",
        "from ..async_utils import run_async\nfrom .plugin_install import list_entries, manifest_name, plugin_id, plugin_root\n")
    s = once(s, '''    if not plugins_dir.is_dir():
        return []
    return sorted(
        (p for p in plugins_dir.glob("*.py") if p.is_file() and not p.name.startswith("_")),
        key=lambda p: p.stem.lower(),
    )
''', '''    return list_entries(plugins_dir)   # dossiers marqués plugin.json (point d'entrée) + anciens .py à la racine (plugin_install.py)
''')
    s = s.replace('"""Liste triée (par nom) des fichiers .py installés — ignore les fichiers\n    privés (préfixés par _) et tout ce qui n\'est pas un simple fichier."""',
                  '"""Points d\'entrée triés des plugins installés : un par dossier-plugin (plugin.json à sa racine) et un par ancien\n    fichier .py posé à la racine ; fichiers privés (préfixés par _) ignorés."""')
    s = once(s, "    return path.stem.replace(", "    return plugin_id(path).replace(")
    s = once(s, "def load_plugin(path: Path):", '''def _prepare_root(root: Path) -> None:
    """Plugin-dossier : son dossier devient importable (import absolu entre ses modules) et ses modules déjà chargés sont
    oubliés, pour que la modification d'un de ses fichiers soit prise en compte sans redémarrer (comme pour le point d'entrée)."""
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None)
        try:
            if f and Path(f).resolve().is_relative_to(root.resolve()):
                sys.modules.pop(name, None)
        except (OSError, ValueError):
            signaler_erreur()


def load_plugin(path: Path):''')
    s = once(s, "    global _counter\n    _counter += 1\n", "    global _counter\n    _counter += 1\n    if plugin_root(path) != path:\n        _prepare_root(plugin_root(path))\n")
    s = once(s, 'getattr(module, "PLUGIN_NAME", None) or default_display_name(path)', 'getattr(module, "PLUGIN_NAME", None) or manifest_name(path) or default_display_name(path)')
    return s
rw("widgets/plugin_loader.py", loader)

def panel(s):
    s = once(s, "from ..plugin_loader import get_plugins_dir, list_plugin_files, load_plugin\n",
        "from ..plugin_loader import get_plugins_dir, list_plugin_files, load_plugin\nfrom ..plugin_install import install_sources, plugin_id, remove_plugin\n")
    s = once(s, 'py_filter.set_name(t("widgets/control_panel.py:keys:filter_python_files")); py_filter.add_pattern("*.py")',
        'py_filter.set_name(t("widgets/control_panel/plugins.py:filter_plugin")); py_filter.add_pattern("*.py"); py_filter.add_pattern("*.zip")')
    s = once(s, '''        found = []
        for p in sources:
            found.extend(remote_fetch.find_py_files(Path(p)))
        if not found:
            self.show_toast(t("widgets/control_panel/plugins.py:275:29"))
            return
        installed = []
        for src in found:
            dest = self._unique_plugin_dest(plugins_dir, src.name)
            try:
                shutil.copy2(src, dest)
                installed.append(dest.name)
            except Exception as e:
                self.show_toast(tf("widgets/control_panel/plugins.py:285:34", src.name, e))
        if installed:
''', '''        try:   # un dossier par plugin : fichier seul -> dossier créé, dossier -> copié, zip -> décompressé (plugin_install.py)
            installed = install_sources(plugins_dir, sources)
        except Exception as e:
            self.show_toast(tf("widgets/control_panel/plugins.py:285:34", ", ".join(Path(s).name for s in sources), e))
            return
        if not installed:
            self.show_toast(t("widgets/control_panel/plugins.py:275:29"))
            return
        if installed:
''')
    s = re.sub(r"            def _thread\(\):\n.*?            threading\.Thread\(target=_thread, daemon=True\)\.start\(\)\n", '''            def _thread():
                tmpd = plugins_dir / f".__download_{int(time.time() * 1000)}"
                try:
                    tmpd.mkdir(parents=True, exist_ok=True)
                    name = url.rstrip("/").split("/")[-1].split("?")[0] or "plugin"
                    if kind == "zip":
                        name += "" if name.lower().endswith(".zip") else ".zip"
                    elif not name.endswith(".py"):
                        name += ".py"
                    dest = tmpd / name
                    if via_tor:
                        remote_fetch.download_file_via_torpy(url, dest)
                    else:
                        remote_fetch.download_file_plain(url, dest)
                    installed = install_sources(plugins_dir, [dest])   # un dossier par plugin, activé au rafraîchissement
                    if not installed:
                        GLib.idle_add(_on_error, t("widgets/control_panel/plugins.py:r:224:57"))
                        return
                    GLib.idle_add(_on_success, installed)
                except Exception as e:
                    GLib.idle_add(_on_error, str(e))
                finally:
                    shutil.rmtree(tmpd, ignore_errors=True)

            threading.Thread(target=_thread, daemon=True).start()
''', s, count=1, flags=re.S) if "install_sources(plugins_dir, [dest])" not in s else s
    s = once(s, "self._known_plugin_files = {p.name for p in files}", "self._known_plugin_files = {plugin_id(p) for p in files}")
    s = once(s, "current_names = {p.name for p in files}", "current_names = {plugin_id(p) for p in files}")
    s = once(s, "            path.unlink(missing_ok=True)\n", "            remove_plugin(path)   # dossier entier pour un plugin-dossier\n")
    s = once(s, 'tf("widgets/control_panel/plugins.py:422:26", path.stem)', 'tf("widgets/control_panel/plugins.py:422:26", plugin_id(path))')
    return s
rw("widgets/control_panel/plugins.py", panel)

def bar(s):
    s = once(s, "from .plugin_loader import get_plugins_dir, list_plugin_files, load_plugin\n\n        child", "from .plugin_loader import get_plugins_dir, list_plugin_files, load_plugin, plugin_id\n\n        child")
    return once(s, "display_name or path.stem)", "display_name or plugin_id(path))")
rw("widgets/activity_bar.py", bar)

def api(s):
    s = once(s, '            _window_meta[wid]["plugin_name"] = Path(path).stem', '            from .widgets.plugin_install import plugin_id\n            _window_meta[wid]["plugin_name"] = plugin_id(Path(path))')
    s = once(s, "                from .widgets.plugin_loader import get_plugins_dir, list_plugin_files, load_plugin\n                cp = a.control_panel",
                "                from .widgets.plugin_loader import get_plugins_dir, list_plugin_files, load_plugin, plugin_id\n                cp = a.control_panel")
    s = once(s, '"name": path.stem, "file": path.name,', '"name": plugin_id(path), "file": path.name,')
    s = once(s, '"display_name": display_name or path.stem,', '"display_name": display_name or plugin_id(path),')
    s = once(s, '"open": path.stem in open_names,', '"open": plugin_id(path) in open_names,')
    s = once(s, "                from .widgets.plugin_loader import get_plugins_dir, list_plugin_files\n                cp = a.control_panel",
                "                from .widgets.plugin_loader import get_plugins_dir, list_plugin_files, plugin_id\n                cp = a.control_panel")
    return once(s, "if p.stem == name), None)", "if plugin_id(p) == name), None)")
rw("plugin_api_server.py", api)

TXT = {
 "fr": {"widgets/control_panel/plugins.py:filter_plugin": "Plugins (.py, .zip)",
        "widgets/control_panel/plugins.py:40:19": "Chaque plugin vit dans son propre dossier : un fichier seul reçoit son dossier automatiquement. Choisissez la source :",
        "widgets/control_panel/plugins.py:44:36": "Fichier(s) .py ou archive(s) .zip locaux…",
        "widgets/control_panel/plugins.py:46:37": "Dossier local (copié tel quel)…",
        "widgets/control_panel/plugins.py:76:19": "Choisir un ou plusieurs plugins (.py ou .zip)",
        "widgets/control_panel/plugins.py:105:19": "Choisir un dossier de plugin",
        "widgets/control_panel/plugins.py:275:29": "Aucun plugin trouvé dans la sélection",
        "widgets/control_panel/plugins.py:r:224:57": "Aucun plugin trouvé dans le fichier téléchargé",
        "widgets/control_panel/plugins.py:200:34": "Plugin(s) installé(s) : {0}",
        "widgets/control_panel/plugins.py:285:34": "Échec pour {0} : {1}",
        "widgets/control_panel/plugins.py:288:30": "Plugin(s) installé(s) : {0}",
        "widgets/control_panel/plugins.py:315:30": "{0} nouveau(x) plugin(s) détecté(s) : {1}",
        "widgets/control_panel/plugins.py:318:30": "Rescan effectué — {0} plugin(s) disparu(s) du dossier.",
        "widgets/control_panel/plugins.py:320:30": "Rescan effectué — aucun nouveau plugin ({0} au total).",
        "widgets/control_panel/plugins.py:371:30": "Plugin invalide : {0}",
        "widgets/control_panel/plugins.py:386:38": "Impossible d'ouvrir le plugin : {0}",
        "widgets/control_panel/plugins.py:390:30": "Erreur du plugin « {0} » : {1}",
        "widgets/control_panel/plugins.py:396:30": "Impossible d'afficher le plugin : {0}",
        "widgets/control_panel/plugins.py:420:30": "Échec de la désinstallation : {0}",
        "widgets/control_panel/plugins.py:422:26": "Plugin désinstallé : {0}"},
 "en": {"widgets/control_panel/plugins.py:filter_plugin": "Plugins (.py, .zip)",
        "widgets/control_panel/plugins.py:40:19": "Each plugin lives in its own folder: a single file automatically gets its own folder. Choose the source:",
        "widgets/control_panel/plugins.py:44:36": "Local .py file(s) or .zip archive(s)…",
        "widgets/control_panel/plugins.py:46:37": "Local folder (copied as is)…",
        "widgets/control_panel/plugins.py:76:19": "Choose one or more plugins (.py or .zip)",
        "widgets/control_panel/plugins.py:105:19": "Choose a plugin folder",
        "widgets/control_panel/plugins.py:275:29": "No plugin found in the selection",
        "widgets/control_panel/plugins.py:r:224:57": "No plugin found in the downloaded file",
        "widgets/control_panel/plugins.py:200:34": "Plugin(s) installed: {0}",
        "widgets/control_panel/plugins.py:285:34": "Failed for {0}: {1}",
        "widgets/control_panel/plugins.py:288:30": "Plugin(s) installed: {0}",
        "widgets/control_panel/plugins.py:315:30": "{0} new plugin(s) detected: {1}",
        "widgets/control_panel/plugins.py:318:30": "Rescan done — {0} plugin(s) gone from the folder.",
        "widgets/control_panel/plugins.py:320:30": "Rescan done — no new plugin ({0} in total).",
        "widgets/control_panel/plugins.py:371:30": "Invalid plugin: {0}",
        "widgets/control_panel/plugins.py:386:38": "Unable to open the plugin: {0}",
        "widgets/control_panel/plugins.py:390:30": "Error in plugin \"{0}\": {1}",
        "widgets/control_panel/plugins.py:396:30": "Unable to display the plugin: {0}",
        "widgets/control_panel/plugins.py:420:30": "Uninstall failed: {0}",
        "widgets/control_panel/plugins.py:422:26": "Plugin uninstalled: {0}"}}
for lang, kv in TXT.items():
    p = R / "i18n_defaults" / f"{lang}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    if any(d.get(k) != v for k, v in kv.items()):
        d.update(kv); p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"); print("modifié", p.name)
