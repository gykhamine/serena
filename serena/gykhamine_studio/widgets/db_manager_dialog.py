"""Gestionnaire DB (admin complet) : projets récents, mémoire (memory), configuration
(table config) et fichier de log — la base système gy_studio.db, pas la base du projet
Django."""
from ..i18n import t, tf
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Pango

from ..async_utils import run_async, StaleGuard
from ..config import global_log, set_margins, bind_window_close_controls, _install_failsafe_close_bar
from ..database import (
    get_recent_projects_full, delete_recent_project, clear_recent_projects,
    get_memory_entries, get_memory_count, delete_memory_entry, clear_memory,
    get_config_entries, delete_config_entry,
    get_log_tail, get_log_size, clear_log_file,
)


def _row_box(children, spacing=8):
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing)
    for c in children:
        box.append(c)
    return box


def _ellipsized_label(text, xalign=0, css=None, hexpand=False):
    lbl = Gtk.Label(label=text)
    lbl.set_xalign(xalign)
    lbl.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
    lbl.set_hexpand(hexpand)
    if css:
        lbl.add_css_class(css)
    return lbl


class RecentProjectsSection(Gtk.Box):
    """Liste des projets récents (table recent_projects) avec suppression individuelle."""

    def __init__(self, get_config, on_changed, show_toast):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.get_config, self.on_changed, self.show_toast = get_config, on_changed, show_toast

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.lbl_count = Gtk.Label(label=t("widgets/db_manager_dialog.py:43:42")); self.lbl_count.add_css_class("dim-label"); self.lbl_count.set_hexpand(True); self.lbl_count.set_xalign(0)
        btn_clear = Gtk.Button(icon_name="edit-clear-symbolic"); btn_clear.add_css_class("ctrl-btn-warn")
        btn_clear.set_tooltip_text(t("widgets/db_manager_dialog.py:44:38"))
        btn_clear.connect("clicked", self._on_clear_all)
        header.append(self.lbl_count); header.append(btn_clear)
        self.append(header)

        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_min_content_height(320)
        self.list_box = Gtk.ListBox(); self.list_box.add_css_class("file-list")
        self.list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll.set_child(self.list_box)
        self.append(scroll)

    def refresh(self):
        # Lecture SQLite (+ Path.exists() par entrée) en arrière-plan
        # (async_utils.run_async) — jamais geler l'interface, même si la base
        # système est sur un disque lent. StaleGuard : un refresh plus
        # récent (rafraîchissement manuel, suppression) invalide celui
        # encore en vol.
        prev_guard = getattr(self, "_refresh_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._refresh_guard = guard
        config = self.get_config()

        def _work():
            return get_recent_projects_full(config)

        def _on_done(entries):
            if guard.stale:
                return
            self._apply_entries(entries)

        def _on_error(exc):
            if guard.stale:
                return
            self.show_toast(tf("widgets/db_manager_dialog.py:82:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _apply_entries(self, entries):
        while (child := self.list_box.get_first_child()):
            self.list_box.remove(child)
        self.lbl_count.set_text(tf("widgets/db_manager_dialog.py:60:34", len(entries)))
        if not entries:
            row = Gtk.ListBoxRow(); row.set_selectable(False)
            lbl = Gtk.Label(label=t("widgets/db_manager_dialog.py:62:35")); lbl.add_css_class("dim-label"); lbl.set_xalign(0)
            set_margins(lbl, 8); row.set_child(lbl)
            self.list_box.append(row)
            return
        for entry in entries:
            row = Gtk.ListBoxRow(); row.set_selectable(False)
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2); set_margins(inner, 6)
            top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            icon = "📁" if entry["exists"] else "⚠️"
            lbl_path = _ellipsized_label(f"{icon} {entry['path']}", hexpand=True, css="tbl-cell")
            if not entry["exists"]:
                lbl_path.add_css_class("dim-label")
                lbl_path.set_tooltip_text(t("widgets/db_manager_dialog.py:74:43"))
            btn_del = Gtk.Button(icon_name="user-trash-symbolic"); btn_del.add_css_class("flat"); btn_del.set_tooltip_text(t("widgets/db_manager_dialog.py:75:102"))
            btn_del.connect("clicked", self._on_delete, entry["id"])
            top.append(lbl_path); top.append(btn_del)
            lbl_date = Gtk.Label(label=tf("widgets/db_manager_dialog.py:79:41", entry['opened_at'][:19])); lbl_date.add_css_class("dim-label"); lbl_date.set_xalign(0)
            inner.append(top); inner.append(lbl_date)
            row.set_child(inner)
            self.list_box.append(row)

    def _on_delete(self, btn, project_id):
        # Écriture SQLite en arrière-plan (async_utils.run_async).
        btn.set_sensitive(False)
        config = self.get_config()

        def _work():
            return delete_recent_project(config, project_id)

        def _on_done(ok):
            if ok:
                self.show_toast(t("widgets/db_manager_dialog.py:123:33"))
                self.refresh()
                if self.on_changed: self.on_changed()
            else:
                btn.set_sensitive(True)
                self.show_toast(t("widgets/db_manager_dialog.py:128:33"))

        def _on_error(exc):
            btn.set_sensitive(True)
            self.show_toast(tf("widgets/db_manager_dialog.py:132:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_clear_all(self, btn):
        btn.set_sensitive(False)
        config = self.get_config()

        def _work():
            return clear_recent_projects(config)

        def _on_done(ok):
            btn.set_sensitive(True)
            if ok:
                self.show_toast(t("widgets/db_manager_dialog.py:146:33"))
                self.refresh()
                if self.on_changed: self.on_changed()
            else:
                self.show_toast(t("widgets/db_manager_dialog.py:150:33"))

        def _on_error(exc):
            btn.set_sensitive(True)
            self.show_toast(tf("widgets/db_manager_dialog.py:154:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)


class MemorySection(Gtk.Box):
    """Liste des entrées de la table memory (historique d'édition par bloc/fichier)."""

    def __init__(self, get_config, show_toast):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.get_config, self.show_toast = get_config, show_toast

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.lbl_count = Gtk.Label(label=t("widgets/db_manager_dialog.py:108:42")); self.lbl_count.add_css_class("dim-label"); self.lbl_count.set_hexpand(True); self.lbl_count.set_xalign(0)
        btn_clear = Gtk.Button(icon_name="edit-clear-symbolic"); btn_clear.add_css_class("ctrl-btn-warn")
        btn_clear.set_tooltip_text(t("widgets/db_manager_dialog.py:109:38"))
        btn_clear.connect("clicked", self._on_clear_all)
        header.append(self.lbl_count); header.append(btn_clear)
        self.append(header)

        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_min_content_height(320)
        self.list_box = Gtk.ListBox(); self.list_box.add_css_class("file-list")
        self.list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll.set_child(self.list_box)
        self.append(scroll)

    def refresh(self):
        # Deux lectures SQLite (comptage + page de 200 entrées) en
        # arrière-plan (async_utils.run_async) — même raisonnement que
        # RecentProjectsSection.refresh.
        prev_guard = getattr(self, "_refresh_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._refresh_guard = guard
        config = self.get_config()

        def _work():
            total = get_memory_count(config)
            entries = get_memory_entries(config, limit=200)
            return total, entries

        def _on_done(result):
            if guard.stale:
                return
            total, entries = result
            self._apply_entries(total, entries)

        def _on_error(exc):
            if guard.stale:
                return
            self.show_toast(tf("widgets/db_manager_dialog.py:205:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _apply_entries(self, total, entries):
        while (child := self.list_box.get_first_child()):
            self.list_box.remove(child)
        self.lbl_count.set_text(tf("widgets/db_manager_dialog.py:127:34", total, len(entries)))
        if not entries:
            row = Gtk.ListBoxRow(); row.set_selectable(False)
            lbl = Gtk.Label(label=t("widgets/db_manager_dialog.py:129:35")); lbl.add_css_class("dim-label"); lbl.set_xalign(0)
            set_margins(lbl, 8); row.set_child(lbl)
            self.list_box.append(row)
            return
        for entry in entries:
            row = Gtk.ListBoxRow(); row.set_selectable(False)
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2); set_margins(inner, 6)
            top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            title = f"{entry['action']} · {entry['file_path']}" + (f" [{entry['block_name']}]" if entry['block_name'] else "")
            lbl_title = _ellipsized_label(title, hexpand=True, css="tbl-cell")
            btn_del = Gtk.Button(icon_name="user-trash-symbolic"); btn_del.add_css_class("flat"); btn_del.set_tooltip_text(t("widgets/db_manager_dialog.py:139:102"))
            btn_del.connect("clicked", self._on_delete, entry["id"])
            top.append(lbl_title); top.append(btn_del)
            lbl_sub = Gtk.Label(label=f"📦 {entry['project']}  •  {entry['ts'][:19]}"); lbl_sub.add_css_class("dim-label"); lbl_sub.set_xalign(0)
            inner.append(top); inner.append(lbl_sub)
            row.set_child(inner)
            self.list_box.append(row)

    def _on_delete(self, btn, entry_id):
        btn.set_sensitive(False)
        config = self.get_config()

        def _work():
            return delete_memory_entry(config, entry_id)

        def _on_done(ok):
            if ok:
                self.show_toast(t("widgets/db_manager_dialog.py:242:33"))
                self.refresh()
            else:
                btn.set_sensitive(True)
                self.show_toast(t("widgets/db_manager_dialog.py:246:33"))

        def _on_error(exc):
            btn.set_sensitive(True)
            self.show_toast(tf("widgets/db_manager_dialog.py:250:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_clear_all(self, btn):
        btn.set_sensitive(False)
        config = self.get_config()

        def _work():
            return clear_memory(config)

        def _on_done(ok):
            btn.set_sensitive(True)
            if ok:
                self.show_toast(t("widgets/db_manager_dialog.py:264:33"))
                self.refresh()
            else:
                self.show_toast(t("widgets/db_manager_dialog.py:267:33"))

        def _on_error(exc):
            btn.set_sensitive(True)
            self.show_toast(tf("widgets/db_manager_dialog.py:271:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)


class ConfigSection(Gtk.Box):
    """Liste brute des clés/valeurs stockées dans la table config (persistées en base,
    en plus/à la place des valeurs par défaut de DEFAULT_CONFIG)."""

    def __init__(self, get_config, show_toast):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.get_config, self.show_toast = get_config, show_toast

        hint = Gtk.Label(label=t("widgets/db_manager_dialog.py:170:32"))
        hint.add_css_class("dim-label"); hint.set_xalign(0); hint.set_wrap(True)
        self.append(hint)

        self.lbl_count = Gtk.Label(label=t("widgets/db_manager_dialog.py:174:42")); self.lbl_count.add_css_class("dim-label"); self.lbl_count.set_xalign(0)
        self.append(self.lbl_count)

        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_min_content_height(300)
        self.list_box = Gtk.ListBox(); self.list_box.add_css_class("file-list")
        self.list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll.set_child(self.list_box)
        self.append(scroll)

    def refresh(self):
        # Lecture SQLite en arrière-plan (async_utils.run_async) — même
        # raisonnement que RecentProjectsSection.refresh.
        prev_guard = getattr(self, "_refresh_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._refresh_guard = guard
        config = self.get_config()

        def _work():
            return get_config_entries(config)

        def _on_done(entries):
            if guard.stale:
                return
            self._apply_entries(entries)

        def _on_error(exc):
            if guard.stale:
                return
            self.show_toast(tf("widgets/db_manager_dialog.py:318:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _apply_entries(self, entries):
        while (child := self.list_box.get_first_child()):
            self.list_box.remove(child)
        self.lbl_count.set_text(tf("widgets/db_manager_dialog.py:188:34", len(entries)))
        if not entries:
            row = Gtk.ListBoxRow(); row.set_selectable(False)
            lbl = Gtk.Label(label=t("widgets/db_manager_dialog.py:190:35")); lbl.add_css_class("dim-label"); lbl.set_xalign(0)
            set_margins(lbl, 8); row.set_child(lbl)
            self.list_box.append(row)
            return
        for entry in entries:
            row = Gtk.ListBoxRow(); row.set_selectable(False)
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8); set_margins(inner, 6)
            val_preview = (entry["value"] or "").replace("\n", " ")
            if len(val_preview) > 60: val_preview = val_preview[:60] + "…"
            lbl = _ellipsized_label(f"{entry['key']} = {val_preview}", hexpand=True, css="tbl-cell")
            btn_del = Gtk.Button(icon_name="user-trash-symbolic"); btn_del.add_css_class("flat"); btn_del.set_tooltip_text(t("widgets/db_manager_dialog.py:200:102"))
            btn_del.connect("clicked", self._on_delete, entry["key"])
            inner.append(lbl); inner.append(btn_del)
            row.set_child(inner)
            self.list_box.append(row)

    def _on_delete(self, btn, key):
        btn.set_sensitive(False)
        config = self.get_config()

        def _work():
            return delete_config_entry(config, key)

        def _on_done(ok):
            if ok:
                self.show_toast(tf("widgets/db_manager_dialog.py:353:34", key))
                self.refresh()
            else:
                btn.set_sensitive(True)
                self.show_toast(t("widgets/db_manager_dialog.py:357:33"))

        def _on_error(exc):
            btn.set_sensitive(True)
            self.show_toast(tf("widgets/db_manager_dialog.py:361:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)


class LogsSection(Gtk.Box):
    """Aperçu (tail) du fichier de log et bouton pour le vider."""

    def __init__(self, get_config, show_toast):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.get_config, self.show_toast = get_config, show_toast

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.lbl_size = Gtk.Label(label=t("widgets/db_manager_dialog.py:222:41")); self.lbl_size.add_css_class("dim-label"); self.lbl_size.set_hexpand(True); self.lbl_size.set_xalign(0)
        btn_clear = Gtk.Button(icon_name="edit-clear-symbolic"); btn_clear.add_css_class("ctrl-btn-warn")
        btn_clear.set_tooltip_text(t("widgets/db_manager_dialog.py:223:38"))
        btn_clear.connect("clicked", self._on_clear)
        header.append(self.lbl_size); header.append(btn_clear)
        self.append(header)

        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_min_content_height(320)
        self.text_view = Gtk.TextView(); self.text_view.set_editable(False); self.text_view.set_monospace(True)
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        scroll.set_child(self.text_view)
        self.append(scroll)

    def refresh(self):
        # get_log_tail lit le fichier de log ENTIER avant d'en garder les
        # dernières lignes (voir database.py) — potentiellement coûteux sur
        # un gros fichier : lancé en arrière-plan (async_utils.run_async).
        # StaleGuard : un refresh plus récent invalide celui encore en vol.
        prev_guard = getattr(self, "_refresh_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._refresh_guard = guard
        config = self.get_config()

        def _work():
            size = get_log_size(config)
            tail = get_log_tail(config, max_lines=300)
            return size, tail

        def _on_done(result):
            if guard.stale:
                return
            size, tail = result
            self.lbl_size.set_text(tf("widgets/db_manager_dialog.py:238:33", size / 1024))
            self.text_view.get_buffer().set_text(tail or t("widgets/db_manager_dialog.py:g:409:57"))

        def _on_error(exc):
            if guard.stale:
                return
            self.show_toast(tf("widgets/db_manager_dialog.py:414:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_clear(self, btn):
        btn.set_sensitive(False)
        config = self.get_config()

        def _work():
            return clear_log_file(config)

        def _on_done(ok):
            btn.set_sensitive(True)
            if ok:
                self.show_toast(t("widgets/db_manager_dialog.py:428:33"))
                self.refresh()
            else:
                self.show_toast(t("widgets/db_manager_dialog.py:431:33"))

        def _on_error(exc):
            btn.set_sensitive(True)
            self.show_toast(tf("widgets/db_manager_dialog.py:435:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)


class DbManagerDialog(Gtk.Window):
    """Fenêtre d'administration complète de la base système (gy_studio.db) :
    projets récents, mémoire, configuration persistée et fichier de log."""

    def __init__(self, parent, get_config, show_toast=None, on_recent_changed=None):
        super().__init__(title=t("widgets/db_manager_dialog.py:254:32"))
        self.set_transient_for(parent)
        self.set_default_size(680, 620)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        # La fenêtre construit sa propre Adw.HeaderBar juste en dessous : sans
        # set_decorated(False), GTK affiche EN PLUS sa barre de titre système
        # avec le même texte -> double titre superposé.
        self.set_decorated(False)
        self.set_resizable(True)
        self.add_css_class("rounded-dialog")
        self.get_config = get_config
        self.show_toast = show_toast or (lambda msg: None)
        self.on_recent_changed = on_recent_changed

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        # Actions de la fenêtre descendues sous la barre de titre (et non
        # plus dedans) : toutes les fenêtres de l'app suivent désormais la
        # même disposition, avec un bouton fermer systématiquement seul
        # dans la barre de titre (voir bind_window_close_controls).
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        toolbar.set_halign(Gtk.Align.END)
        set_margins(toolbar, 10)
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic"); btn_refresh.set_tooltip_text(t("widgets/db_manager_dialog.py:274:75"))
        btn_refresh.connect("clicked", lambda *_: self._reload())
        toolbar.append(btn_refresh)
        root_box.append(toolbar)

        # Barre d'onglets (même pattern que file_panel.py : boutons + Gtk.Stack)
        nav_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        set_margins(nav_bar, 8)
        self.stack = Gtk.Stack(); self.stack.set_vexpand(True)
        set_margins(self.stack, 14)

        self.recent_section = RecentProjectsSection(get_config, self._on_recent_changed, self.show_toast)
        self.memory_section = MemorySection(get_config, self.show_toast)
        self.config_section = ConfigSection(get_config, self.show_toast)
        self.logs_section = LogsSection(get_config, self.show_toast)

        self.stack.add_titled(self.recent_section, "recent", t("widgets/db_manager_dialog.py:g:484:61"))
        self.stack.add_titled(self.memory_section, "memory", t("widgets/db_manager_dialog.py:g:485:61"))
        self.stack.add_titled(self.config_section, "config", t("ui3.041"))
        self.stack.add_titled(self.logs_section, "logs", t("ui3.042"))

        for name, _icon in [("recent", "document-open-recent-symbolic"), ("memory", "emblem-system-symbolic"), ("config", "preferences-system-symbolic"), ("logs", "text-x-generic-symbolic")]:
            _lbl = {"recent": t("ui2.065"), "memory": t("ui2.066"), "config": "⚙️ Config", "logs": "📜 Logs"}[name]
            btn = Gtk.Button(icon_name=_icon); btn.set_tooltip_text(_lbl); btn.add_css_class("flat"); btn.set_hexpand(True)
            btn.connect("clicked", lambda _b, n=name: self.stack.set_visible_child_name(n))
            nav_bar.append(btn)

        root_box.append(nav_bar)
        root_box.append(self.stack)
        self.set_child(root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)

        self._reload()

    def _reload(self):
        self.recent_section.refresh()
        self.memory_section.refresh()
        self.config_section.refresh()
        self.logs_section.refresh()

    def _on_recent_changed(self):
        if self.on_recent_changed:
            self.on_recent_changed()
