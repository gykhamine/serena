"""open_with_dialog — dialogue « Ouvrir avec ».

Extrait de `widgets/file_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import os, subprocess
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio
from ...config import global_log, bind_window_close_controls, as_session_user


from ...config import close_routed
def show_open_with_dialog(parent_window, path: str, show_toast=None):
    """Dialogue personnalisé de choix d'application, style Nautilus.

    Fonction indépendante (pas une méthode de FilePanel) pour pouvoir être
    réutilisée ailleurs dans l'appli — notamment par l'éditeur de blocs quand
    il tombe sur un fichier qu'il ne sait pas éditer (binaire, format non
    supporté...) — sans dupliquer tout le dialogue.
    """
    import mimetypes

    # Détecter le type MIME du fichier
    mime_type, _ = mimetypes.guess_type(path)
    if not mime_type:
        mime_type = "application/octet-stream"

    # Récupérer les apps recommandées pour ce type, puis toutes les apps
    recommended = Gio.AppInfo.get_all_for_type(mime_type)
    all_apps    = Gio.AppInfo.get_all()
    # Dédupliquer : recommandées en haut, reste en dessous
    rec_ids = {a.get_id() for a in recommended}
    others  = [a for a in all_apps if a.get_id() not in rec_ids and a.should_show()]

    dialog = Gtk.Window()
    dialog.set_title(tf("widgets/file_panel.py:65:23", Path(path).name))
    dialog.set_transient_for(parent_window)
    dialog.set_default_size(420, 520)
    dialog.set_decorated(False)
    dialog.set_modal(True)
    dialog.add_css_class("rounded-dialog")
    # Plein écran, comme toutes les autres fenêtres de l'app (en était
    # dépourvue — incohérence signalée).
    dialog.maximize()

    root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    dialog.set_child(root_box)
    # Le bouton "Annuler" (voir plus bas) sert déjà de fermeture visible ;
    # on ajoute juste Échap pour rester cohérent avec le reste de l'app.
    bind_window_close_controls(dialog)
    from gi.repository import GLib
    from ...config import _STACK_HOST
    dialog.connect("destroy", lambda *_: GLib.idle_add(lambda: _STACK_HOST["app"]._retract_origin("filepanel") and False if _STACK_HOST.get("app") else False))  # fin d'interaction : File Panel rétracté comme la suppression

    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    content.set_margin_top(8); content.set_margin_bottom(8)
    content.set_margin_start(12); content.set_margin_end(12)

    # Info fichier
    lbl_file = Gtk.Label(xalign=0)
    lbl_file.set_markup(tf("widgets/file_panel.py:86:26", Path(path).name, mime_type))
    content.append(lbl_file)
    content.append(Gtk.Separator())

    scroll = Gtk.ScrolledWindow()
    scroll.set_vexpand(True)
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    list_box = Gtk.ListBox()
    list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
    list_box.add_css_class("navigation-sidebar")

    def make_row(app_info):
        row = Gtk.ListBoxRow()
        row._app_info = app_info
        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hbox.set_margin_top(6); hbox.set_margin_bottom(6)
        hbox.set_margin_start(8); hbox.set_margin_end(8)
        # Icône
        icon = app_info.get_icon()
        if icon:
            img = Gtk.Image.new_from_gicon(icon)
            img.set_pixel_size(24)
            hbox.append(img)
        lbl = Gtk.Label(label=app_info.get_name(), xalign=0)
        lbl.set_hexpand(True)
        hbox.append(lbl)
        row.set_child(hbox)
        return row

    if recommended:
        lbl_rec = Gtk.Label(label=t("widgets/file_panel.py:115:35"), xalign=0, css_classes=["dim-label"])
        lbl_rec.set_margin_top(4); lbl_rec.set_margin_start(8)
        list_box.append(Gtk.ListBoxRow())  # spacer
        list_box.get_row_at_index(list_box.get_row_at_index(0) and 0)
        # Header section
        hdr_row = Gtk.ListBoxRow()
        hdr_row.set_selectable(False)
        hdr_row.set_child(lbl_rec)
        list_box.append(hdr_row)
        for app in recommended:
            list_box.append(make_row(app))
        sep_row = Gtk.ListBoxRow()
        sep_row.set_selectable(False)
        sep_row.set_child(Gtk.Separator())
        list_box.append(sep_row)

    if others:
        lbl_other = Gtk.Label(label=t("widgets/file_panel.py:132:37"), xalign=0, css_classes=["dim-label"])
        lbl_other.set_margin_top(4); lbl_other.set_margin_start(8)
        hdr_row2 = Gtk.ListBoxRow()
        hdr_row2.set_selectable(False)
        hdr_row2.set_child(lbl_other)
        list_box.append(hdr_row2)
        for app in others[:40]:  # limiter à 40 pour la lisibilité
            list_box.append(make_row(app))

    scroll.set_child(list_box)
    content.append(scroll)

    # Entrée commande personnalisée
    content.append(Gtk.Separator())
    lbl_custom = Gtk.Label(label=t("widgets/file_panel.py:146:34"), xalign=0, css_classes=["dim-label"])
    content.append(lbl_custom)
    custom_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    entry_custom = Gtk.Entry()
    entry_custom.set_placeholder_text(t("widgets/file_panel.py:150:39"))
    entry_custom.set_hexpand(True)
    btn_custom = Gtk.Button(icon_name="list-add-symbolic")
    btn_custom.set_tooltip_text(t("widgets/file_panel.py:152:35"))
    btn_custom.add_css_class("suggested-action")
    custom_box.append(entry_custom)
    custom_box.append(btn_custom)
    content.append(custom_box)

    # Boutons
    btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    btn_box.set_halign(Gtk.Align.END)
    btn_box.set_margin_top(8)
    btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
    btn_cancel.set_tooltip_text(t("widgets/file_panel.py:162:35"))
    btn_cancel.connect("clicked", lambda *_: close_routed(dialog))
    btn_open = Gtk.Button(icon_name="folder-open-symbolic")
    btn_open.set_tooltip_text(t("widgets/file_panel.py:164:33"))
    btn_open.add_css_class("suggested-action")
    btn_box.append(btn_cancel)
    btn_box.append(btn_open)
    content.append(btn_box)

    root_box.append(content)

    def _toast(msg):
        if show_toast:
            show_toast(msg)

    def launch_app(app_info):
        try:
            if os.geteuid() == 0:
                # En root, Gio.AppInfo.launch_uris() lance l'appli en root elle
                # aussi (elle hérite du process courant) : beaucoup d'applis
                # graphiques refusent alors carrément de démarrer, ou plantent
                # faute d'accès au bus D-Bus/affichage de la session graphique
                # réelle — d'où « certaines applications ne s'ouvrent pas ».
                # On extrait la ligne de commande de l'appli et on la relance
                # nous-mêmes dans la session de l'utilisateur graphique réel.
                import shlex
                cmdline = app_info.get_commandline() or app_info.get_executable()
                if not cmdline:
                    raise RuntimeError(t("widgets/file_panel/open_with_dialog.py:r:166:39"))
                argv = shlex.split(cmdline)
                new_argv, replaced = [], False
                for tok in argv:
                    if tok in ("%f", "%F", "%u", "%U"):
                        new_argv.append(path); replaced = True
                    elif tok.startswith("%"):
                        continue  # %i, %c... : icône/nom, non pertinents en CLI
                    else:
                        new_argv.append(tok)
                if not replaced:
                    new_argv.append(path)
                subprocess.Popen(as_session_user(new_argv), start_new_session=True)
            else:
                app_info.launch_uris([f"file://{path}"], None)
        except Exception as e:
            _toast(tf("widgets/file_panel/open_with_dialog.py:187:21", e))
            global_log(tf("widgets/file_panel/open_with_dialog.py:log:183:23", app_info.get_name(), type(e).__name__, e))
        close_routed(dialog)

    def on_open(*_):
        row = list_box.get_selected_row()
        if row and hasattr(row, '_app_info'):
            launch_app(row._app_info)
        else:
            # Rien sélectionné → lancer commande custom si renseignée
            cmd = entry_custom.get_text().strip()
            if cmd:
                # Saisie non vide → action tentée : le dialogue se ferme
                # qu'elle réussisse ou échoue (même règle que partout
                # ailleurs dans le panneau fichiers — création, suppression,
                # import) ; seule une saisie vide laisse le dialogue ouvert.
                try:
                    subprocess.Popen(as_session_user([cmd, path]), start_new_session=True)
                except Exception as e:
                    _toast(f"❌ {e}")
                close_routed(dialog)

    def on_custom(*_):
        cmd = entry_custom.get_text().strip()
        if cmd:
            try:
                subprocess.Popen(as_session_user([cmd, path]), start_new_session=True)
            except Exception as e:
                _toast(f"❌ {e}")
            close_routed(dialog)

    # Double-clic sur une app → ouvrir directement
    list_box.connect("row-activated", lambda lb, row: launch_app(row._app_info) if hasattr(row, '_app_info') else None)
    btn_open.connect("clicked", on_open)
    btn_custom.connect("clicked", on_custom)
    entry_custom.connect("activate", on_custom)

    dialog.present()
