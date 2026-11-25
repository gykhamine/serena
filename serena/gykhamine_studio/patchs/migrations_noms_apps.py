"""Boutons makemigrations/migrate : nom(s) d'application (et migration pour migrate) en option ; --fake/--fake-initial : app
facultative (vide = toutes) ; makemigrations --empty : le champ « nom de migration » était passé comme application (corrigé :
application obligatoire + nom optionnel en -n). i18n fr/en. Idempotent."""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
F = "widgets/control_panel/django_commands.py"
p = R / F
s = p.read_text(encoding="utf-8")


def sub(old, new):
    global s
    if new in s:
        return
    if s.count(old) != 1:
        sys.exit(f"ancre introuvable ou multiple : {old[:60]}")
    s = s.replace(old, new, 1)


K = "widgets/control_panel/django_commands.py:"
# 1. makemigrations / migrate et variantes : dialogue d'applications facultatives
sub('''        self.terminal._log(f"▶ python {mp.name} {label}")
        self._run_cmd(args, cwd=str(mp.parent))

    def _show_dumpdata_dialog(self, mp):''',
    '''        if cmd.split("_")[0] in ("makemigrations", "migrate"):
            return self._ask_apps_then_run(mp, args, label, cmd == "migrate")
        self.terminal._log(f"▶ python {mp.name} {label}")
        self._run_cmd(args, cwd=str(mp.parent))

    def _ask_apps_then_run(self, mp, args, label, ask_migration=False):
        """makemigrations / migrate et leurs variantes : application(s) en option (vide = toutes), migration en option pour migrate."""
        title = tf("%sapps_titre", label)
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t("%sapps_label"), xalign=0, wrap=True))
        entry_apps = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1299:48")); entry_apps.set_hexpand(True)
        box.append(entry_apps)
        entry_mig = None
        if ask_migration:
            box.append(Gtk.Label(label=t("widgets/control_panel.py:1303:40"), xalign=0))
            entry_mig = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1304:52")); entry_mig.set_hexpand(True)
            box.append(entry_mig)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))
        def _do(*_):
            extra = entry_apps.get_text().split()
            mig = entry_mig.get_text().strip() if entry_mig else ""
            if mig and len(extra) != 1:  # une migration ne se désigne qu'avec UNE application
                entry_apps.grab_focus(); return
            dlg.close()
            extra += [mig] if mig else []
            self.terminal._log(f"▶ python {mp.name} {label}" + "".join(" " + a for a in extra))
            self._run_cmd(list(args) + extra, cwd=str(mp.parent), retract=True)
        btn_ok.connect("clicked", _do)
        entry_apps.connect("activate", _do)
        if entry_mig: entry_mig.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()

    def _show_dumpdata_dialog(self, mp):''' % (K, K))

# 2. --fake / --fake-initial : application facultative
sub('box.append(Gtk.Label(label=t("widgets/control_panel.py:1298:36"), xalign=0))\n        entry_app = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1299:48"))',
    'box.append(Gtk.Label(label=t("%sapp_facultative"), xalign=0))\n        entry_app = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1299:48"))' % K)
sub('''            app_label = entry_app.get_text().strip()
            if not app_label: return
            dlg.close()
            cmd_args = [sys.executable, str(mp), "migrate", flag, app_label]
            log_parts = f"migrate {flag} {app_label}"
            if entry_mig:
                mig = entry_mig.get_text().strip()
                if mig:''',
    '''            app_label = entry_app.get_text().strip()
            mig = entry_mig.get_text().strip() if entry_mig else ""
            if mig and not app_label:  # une migration ne se désigne qu'avec son application
                entry_app.grab_focus(); return
            dlg.close()
            cmd_args = [sys.executable, str(mp), "migrate", flag] + ([app_label] if app_label else [])
            log_parts = f"migrate {flag} {app_label}".rstrip()
            if entry_mig:
                if mig:''')

# 3. makemigrations --empty : application obligatoire + nom de migration facultatif (-n)
sub('''        box.append(Gtk.Label(label=t("widgets/control_panel.py:1333:36"), xalign=0))
        entry = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1334:44")); entry.set_hexpand(True)
        box.append(entry)''',
    '''        box.append(Gtk.Label(label=t("widgets/control_panel.py:1298:36"), xalign=0))
        entry = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1299:48")); entry.set_hexpand(True)
        box.append(entry)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1333:36"), xalign=0))
        entry_name = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1334:44")); entry_name.set_hexpand(True)
        box.append(entry_name)''')
sub('''            if not app_label: return
            dlg.close()
            self.terminal._log(f"▶ python {mp.name} makemigrations --empty {app_label}")
            self._run_cmd([sys.executable, str(mp), "makemigrations", "--empty", app_label], cwd=str(mp.parent), retract=True)
        btn_ok.connect("clicked", _do)
        entry.connect("activate", _do)''',
    '''            if not app_label:
                entry.grab_focus(); return
            name = entry_name.get_text().strip()
            dlg.close()
            extra = ["-n", name] if name else []
            self.terminal._log(f"▶ python {mp.name} makemigrations --empty {app_label} " + " ".join(extra))
            self._run_cmd([sys.executable, str(mp), "makemigrations", "--empty", app_label] + extra, cwd=str(mp.parent), retract=True)
        btn_ok.connect("clicked", _do)
        entry.connect("activate", _do)
        entry_name.connect("activate", _do)''')
p.write_text(s, encoding="utf-8")

# i18n fr/en
TXT = {
    "apps_titre": ("Applications concernées ({0})", "Target apps ({0})"),
    "apps_label": ("Application(s), séparées par un espace — laisser vide pour toutes :",
                   "App name(s), separated by a space — leave empty for all:"),
    "app_facultative": ("Application (vide = toutes) :", "App (empty = all):"),
}
for f in sorted((R / "i18n_defaults").glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    new = {K + k: v[0 if f.stem == "fr" else 1] for k, v in TXT.items() if K + k not in d}
    if new:
        d.update(new)
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
