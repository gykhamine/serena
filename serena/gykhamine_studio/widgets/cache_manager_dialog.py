"""Gestionnaire du cache IA : consulter et vider les 3 tables de cache alimentées
par ai_engine.py (commandes shell générées, blocs de code générés, processus JSON
générés par l'Élaborateur)."""
from ..i18n import t, tf, t_const
from ..popover_borne import borner_popover
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Pango

from ..config import global_log, set_margins, bind_window_close_controls, _install_failsafe_close_bar
from ..database import (
    AI_CACHE_TABLES, get_cache_stats, get_cache_entries, clear_cache_table,
    clear_all_ai_cache, delete_cache_entry, update_cache_entry,
)
from ..async_utils import run_async, StaleGuard


class CacheTableSection(Gtk.Box):
    """Une section pour une table de cache : compteur, aperçu des dernières entrées, bouton Vider."""

    def __init__(self, table: str, meta: dict, on_cleared, show_toast):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.table = table
        self.meta = meta
        self.on_cleared = on_cleared
        self.show_toast = show_toast
        self.add_css_class("block-card")
        set_margins(self, 10)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.lbl_title = Gtk.Label(label=meta["label"]); self.lbl_title.add_css_class("heading"); self.lbl_title.set_xalign(0); self.lbl_title.set_hexpand(True)
        self.lbl_count = Gtk.Label(label=t("widgets/cache_manager_dialog.py:30:42")); self.lbl_count.add_css_class("dim-label")
        btn_clear = Gtk.Button(icon_name="edit-clear-symbolic"); btn_clear.add_css_class("ctrl-btn-warn")
        btn_clear.set_tooltip_text(t("widgets/cache_manager_dialog.py:31:38"))
        btn_clear.connect("clicked", self._on_clear)
        header.append(self.lbl_title); header.append(self.lbl_count); header.append(btn_clear)
        self.append(header)

        self.preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.append(self.preview_box)

    def refresh(self, count: int, entries: list):
        self.lbl_count.set_text(tf("widgets/cache_manager_dialog.py:41:34", count))
        while (child := self.preview_box.get_first_child()):
            self.preview_box.remove(child)
        # Chaque occurrence en cache est listée individuellement (plus
        # seulement un aperçu des 5 dernières) : on peut la voir en entier,
        # la modifier, ou la supprimer une par une, sans vider toute la table.
        for entry in entries:
            self.preview_box.append(self._build_entry_row(entry))
        if not entries:
            lbl = Gtk.Label(label=t("widgets/cache_manager_dialog.py:49:35")); lbl.set_xalign(0); lbl.add_css_class("dim-label")
            self.preview_box.append(lbl)

    def _build_entry_row(self, entry: dict) -> Gtk.Box:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.add_css_class("cache-entry-row")

        preview = (entry["content"] or "").replace("\n", " ").strip()
        if len(preview) > 90:
            preview = preview[:90] + "…"
        lbl = Gtk.Label(label=f"• {preview}  ({entry['created_at'][:19]})")
        lbl.set_xalign(0); lbl.set_hexpand(True)
        lbl.set_ellipsize(Pango.EllipsizeMode.END); lbl.add_css_class("dim-label")
        row.append(lbl)

        btn_edit = Gtk.Button(); btn_edit.set_child(Gtk.Image.new_from_icon_name("document-edit-symbolic"))
        btn_edit.add_css_class("block-action-btn")
        btn_edit.set_tooltip_text(t("widgets/cache_manager_dialog.py:66:35"))
        btn_edit.connect("clicked", lambda *_: self._open_edit_popover(btn_edit, entry))
        row.append(btn_edit)

        btn_del = Gtk.Button(); btn_del.set_child(Gtk.Image.new_from_icon_name("user-trash-symbolic"))
        btn_del.add_css_class("block-action-btn")
        btn_del.set_tooltip_text(t("widgets/cache_manager_dialog.py:72:34"))
        btn_del.connect("clicked", lambda *_: self._on_delete_entry(entry))
        row.append(btn_del)

        return row

    def _open_edit_popover(self, anchor: Gtk.Widget, entry: dict):
        """Popover d'édition : montre le contenu COMPLET de l'occurrence (pas
        le résumé tronqué de la liste), modifiable puis enregistrable — ne
        touche qu'à CETTE entrée, identifiée par son intent_hash."""
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        popover.set_parent(anchor)
        popover.set_size_request(-1, -1)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 0)

        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_hexpand(True)
        text_view = Gtk.TextView(); text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        text_view.set_monospace(True)
        text_view.get_buffer().set_text(entry["content"] or "")
        scroll.set_child(text_view)
        box.append(scroll)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/cache_manager_dialog.py:97:39"))
        btn_cancel.connect("clicked", lambda *_: popover.popdown())
        btn_save = Gtk.Button( css_classes=["suggested-action"], icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/cache_manager_dialog.py:99:37"))

        def _on_save(*_):
            buf = text_view.get_buffer()
            new_text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)

            # Écriture SQLite sur un thread d'arrière-plan (async_utils.run_async) :
            # un cache volumineux ne doit pas geler ce popover le temps de la MAJ.
            def _work():
                return update_cache_entry(self.table, entry["intent_hash"], new_text)

            def _on_done(ok):
                if ok:
                    self.show_toast(tf("widgets/cache_manager_dialog.py:117:38", self.meta['label']))
                    popover.popdown()
                    if self.on_cleared:  # même callback que pour un vidage : recharge la liste
                        self.on_cleared()
                else:
                    self.show_toast(t("widgets/cache_manager_dialog.py:122:37"))

            def _on_error(exc):
                self.show_toast(tf("widgets/cache_manager_dialog.py:125:34", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_save.connect("clicked", _on_save)
        btn_box.append(btn_cancel)
        btn_box.append(btn_save)
        box.append(btn_box)

        popover.set_child(box)
        popover.popup()

    def _on_delete_entry(self, entry: dict):
        # Suppression SQLite sur un thread d'arrière-plan (async_utils.run_async).
        def _work():
            return delete_cache_entry(self.table, entry["intent_hash"])

        def _on_done(ok):
            if ok:
                self.show_toast(tf("widgets/cache_manager_dialog.py:144:34", self.meta['label']))
                if self.on_cleared:
                    self.on_cleared()
            else:
                self.show_toast(t("widgets/cache_manager_dialog.py:148:33"))

        def _on_error(exc):
            self.show_toast(tf("widgets/cache_manager_dialog.py:151:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_clear(self, *_):
        # Vidage de table SQLite (peut être volumineux) sur un thread
        # d'arrière-plan (async_utils.run_async).
        def _work():
            return clear_cache_table(self.table)

        def _on_done(ok):
            if ok:
                self.show_toast(tf("widgets/cache_manager_dialog.py:163:34", self.meta['label']))
                if self.on_cleared:
                    self.on_cleared()
            else:
                self.show_toast(t("widgets/cache_manager_dialog.py:167:33"))

        def _on_error(exc):
            self.show_toast(tf("widgets/cache_manager_dialog.py:170:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)


class CacheManagerDialog(Gtk.Window):
    """Fenêtre listant les 3 tables de cache IA, avec vidage individuel ou global."""

    def __init__(self, parent, show_toast=None):
        super().__init__(title=t("widgets/cache_manager_dialog.py:141:32"))
        self.set_transient_for(parent)
        self.set_default_size(640, 520)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        # La fenêtre construit sa propre Adw.HeaderBar juste en dessous : sans
        # set_decorated(False), GTK affiche EN PLUS sa barre de titre système
        # avec le même texte -> double titre superposé.
        self.set_decorated(False)
        self.set_resizable(True)
        self.add_css_class("rounded-dialog")
        self.show_toast = show_toast or (lambda msg: None)

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        # Actions de la fenêtre descendues sous la barre de titre (et non
        # plus dedans) : toutes les fenêtres de l'app suivent désormais la
        # même disposition, avec un bouton fermer systématiquement seul
        # dans la barre de titre (voir bind_window_close_controls).
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        toolbar.set_halign(Gtk.Align.END)
        set_margins(toolbar, 10)
        btn_clear_all = Gtk.Button(icon_name="edit-clear-symbolic"); btn_clear_all.add_css_class("destructive-action")
        btn_clear_all.set_tooltip_text(t("widgets/cache_manager_dialog.py:161:42"))
        btn_clear_all.connect("clicked", self._on_clear_all)
        toolbar.append(btn_clear_all)
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic"); btn_refresh.set_tooltip_text(t("widgets/cache_manager_dialog.py:164:75"))
        btn_refresh.connect("clicked", lambda *_: self._reload())
        toolbar.append(btn_refresh)
        root_box.append(toolbar)

        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_hexpand(True)
        self.sections_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self.sections_box, 14)
        scroll.set_child(self.sections_box)
        root_box.append(scroll)

        self.set_child(root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)

        self.sections = {}
        for table, meta in AI_CACHE_TABLES.items():
            section = CacheTableSection(table, dict(meta, label=t_const(meta['label'], 'database.py')), on_cleared=self._reload, show_toast=self.show_toast)
            self.sections[table] = section
            self.sections_box.append(section)

        self._reload()

    def _reload(self):
        # Lecture des stats + jusqu'à 50 entrées par table (SQLite) : peut
        # être volumineux sur un cache IA très rempli — exécuté sur un
        # thread d'arrière-plan (async_utils.run_async) pour ne jamais
        # geler la fenêtre. Jeton de fraîcheur (StaleGuard) : un nouveau
        # rechargement lancé avant la fin du précédent (clic rapide sur 🔄,
        # vidage/suppression en cascade...) rend l'ancien obsolète.
        prev_guard = getattr(self, "_reload_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._reload_guard = guard

        def _work():
            stats = get_cache_stats()
            return {
                table: (stats.get(table, 0), get_cache_entries(table, limit=50))
                for table in self.sections.keys()
            }

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            for table, section in self.sections.items():
                count, entries = result.get(table, (0, []))
                section.refresh(count, entries)

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.show_toast(tf("widgets/cache_manager_dialog.py:266:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_clear_all(self, *_):
        # Vidage complet des 3 tables (potentiellement volumineux) sur un
        # thread d'arrière-plan (async_utils.run_async).
        def _work():
            return clear_all_ai_cache()

        def _on_done(ok):
            if ok:
                self.show_toast(t("widgets/cache_manager_dialog.py:278:33"))
                self._reload()
            else:
                self.show_toast(t("widgets/cache_manager_dialog.py:281:33"))

        def _on_error(exc):
            self.show_toast(tf("widgets/cache_manager_dialog.py:284:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)
