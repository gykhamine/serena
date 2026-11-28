"""
Diaporama de fond d'écran — Serena.

Change automatiquement, en boucle, le fond d'écran GNOME à partir d'un
dossier d'images choisi par l'utilisateur. Les réglages (dossier, délai,
ordre aléatoire, mode d'affichage) sont configurés une bonne fois pour
toutes via cette fenêtre et persistés dans la base de données (comme le
reste de la config de l'appli) ; le diaporama se relance ensuite d'un
simple clic, sans tout ressaisir.

Le changement effectif du fond d'écran passe par `gsettings set
org.gnome.desktop.background ...`, exécuté dans la session graphique
réelle de l'utilisateur (voir as_session_user dans config.py) : si
Serena tourne en root (comme pour d'autres fonctionnalités du
Panneau de contrôle), gsettings échouerait silencieusement sans ce
mécanisme, faute d'accès au bus D-Bus de session.

Le moteur (WallpaperSlideshow) est un singleton indépendant de cette
fenêtre : fermer la fenêtre ne coupe pas le diaporama en cours, seul le
bouton "⏹ Arrêter" le fait (comportement boucle/service, pas dialogue
modal).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t
import subprocess, threading, random
from pathlib import Path

import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

# Dossiers standards des fonds d'écran GNOME sur Fedora Workstation — proposés
# par défaut à l'ouverture (sélecteur de dossier ET champ texte) tant que
# l'utilisateur n'a encore jamais choisi son propre dossier ; il reste bien
# sûr libre d'en sélectionner un autre à tout moment.
_DEFAULT_WALLPAPER_DIRS = ["/usr/share/backgrounds/gnome", "/usr/share/backgrounds"]


def _default_wallpaper_dir() -> str:
    for d in _DEFAULT_WALLPAPER_DIRS:
        if Path(d).is_dir():
            return d
    return ""

from ..config import global_log, set_margins, enable_window_controls, as_session_user
from ..database import load_config, save_config

# ═══════════════════════════════════════════════════════════════════════
#  MOTEUR (indépendant de l'UI — singleton pour tout le processus)
# ═══════════════════════════════════════════════════════════════════════
# Formats pris en charge par GNOME/gdk-pixbuf pour un fond d'écran. On
# reste volontairement permissif (dont .svg) plutôt que de se limiter à
# jpg/png comme demandé, puisque GNOME sait aussi afficher ces formats.
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".svg"}

# Valeurs valides pour org.gnome.desktop.background picture-options
WALLPAPER_MODES = ["zoom", "scaled", "stretched", "centered", "wallpaper", "spanned", "none"]


class WallpaperSlideshow:
    """Boucle d'arrière-plan qui change le fond d'écran GNOME à intervalle
    régulier. Un seul diaporama actif à la fois pour tout le logiciel."""

    def __init__(self):
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self.running = False
        self.images: list[Path] = []
        self.current_index = -1
        self.folder = ""
        self.interval = 300
        self.shuffle = False
        self.mode = "zoom"
        self.apply_dark = True
        self._log = global_log
        self._listeners = []

    # ── Abonnement UI (fenêtre ouverte -> mises à jour en direct) ──
    def register_listener(self, cb):
        if cb not in self._listeners:
            self._listeners.append(cb)

    def unregister_listener(self, cb):
        try:
            self._listeners.remove(cb)
        except ValueError:
            signaler_erreur()

    def _notify(self):
        status = self.get_status()
        for cb in list(self._listeners):
            try:
                cb(status)
            except Exception:
                signaler_erreur()

    def get_status(self) -> dict:
        current = ""
        if 0 <= self.current_index < len(self.images):
            current = self.images[self.current_index].name
        return {
            "running": self.running,
            "folder": self.folder,
            "count": len(self.images),
            "index": self.current_index,
            "current": current,
            "interval": self.interval,
        }

    @staticmethod
    def scan_images(folder: str) -> list[Path]:
        p = Path(folder)
        if not p.is_dir():
            return []
        return sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() in SUPPORTED_EXTS)

    def start(self, folder: str, interval, shuffle: bool, mode: str, apply_dark: bool, log_callback=None) -> tuple[bool, str]:
        """Démarre le diaporama. Retourne (ok, message)."""
        self.stop()  # relance propre : coupe toute boucle précédente d'abord
        self._log = log_callback or global_log

        folder_path = Path(folder) if folder else None
        if not folder or not folder_path.is_dir():
            return False, tf("widgets/wallpaper_dialog.py:r:126:26", folder)

        images = self.scan_images(folder)
        if not images:
            exts = ", ".join(sorted(SUPPORTED_EXTS))
            return False, tf("widgets/wallpaper_dialog.py:r:131:26", exts, folder)

        try:
            interval = max(1, int(interval))
        except (TypeError, ValueError):
            interval = 300

        self.folder, self.interval, self.shuffle = folder, interval, bool(shuffle)
        self.mode = mode if mode in WALLPAPER_MODES else "zoom"
        self.apply_dark = bool(apply_dark)
        self.images = images
        self.current_index = -1

        self._stop_event.clear()
        self.running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return True, tf("widgets/wallpaper_dialog.py:r:148:21", len(images), folder, interval)

    def stop(self):
        was_running = self.running
        self._stop_event.set()
        # Ne PAS appeler thread.join() ici : cette méthode est appelée
        # depuis le thread GTK principal (callback bouton). Un join() bloque
        # l'UI pendant toute la durée de l'attente (jusqu'à 2s).
        # Le thread est daemon=True → il s'arrête seul dès que _stop_event
        # est positionné (au prochain _stop_event.wait() dans _loop).
        self.running = False
        self._thread = None
        if was_running:
            self._log(t("widgets/wallpaper_dialog.py:r:161:22"))
        self._notify()

    def _loop(self):
        order = list(range(len(self.images)))
        if self.shuffle:
            random.shuffle(order)
        self._log(tf("widgets/wallpaper_dialog.py:r:168:18", len(self.images), self.folder, self.interval))
        pos = 0
        while not self._stop_event.is_set():
            idx = order[pos % len(order)]
            self.current_index = idx
            img = self.images[idx]
            ok, err = self._apply_wallpaper(img)
            if ok:
                self._log(tf("widgets/wallpaper_dialog.py:r:176:26", img.name))
            else:
                self._log(tf("widgets/wallpaper_dialog.py:r:178:26", img.name, err))
            self._notify()
            pos += 1
            if self.shuffle and pos % len(order) == 0:
                random.shuffle(order)
            # Attente interruptible : "Arrêter" réagit immédiatement au
            # lieu de patienter jusqu'à la fin de l'intervalle en cours.
            self._stop_event.wait(self.interval)
        self.running = False
        self._notify()

    def _apply_wallpaper(self, path: Path) -> tuple[bool, str]:
        uri = f"file://{path.resolve()}"
        try:
            cmds = [
                ["gsettings", "set", "org.gnome.desktop.background", "picture-uri", uri],
                ["gsettings", "set", "org.gnome.desktop.background", "picture-options", self.mode],
            ]
            if self.apply_dark:
                cmds.append(["gsettings", "set", "org.gnome.desktop.background", "picture-uri-dark", uri])
            for cmd in cmds:
                proc = subprocess.run(as_session_user(cmd), capture_output=True, text=True, timeout=10)
                if proc.returncode != 0:
                    return False, (proc.stderr or proc.stdout or f"code {proc.returncode}").strip()
            return True, ""
        except Exception as e:
            return False, f"{type(e).__name__}: {e}"


# Singleton du processus : la boucle survit à la fermeture de la fenêtre.
_wallpaper_slideshow = WallpaperSlideshow()


def get_wallpaper_slideshow() -> WallpaperSlideshow:
    return _wallpaper_slideshow


# ═══════════════════════════════════════════════════════════════════════
#  FENÊTRE DE CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════
class WallpaperSlideshowDialog(Gtk.Window):
    def __init__(self, parent=None, get_config=None, log_callback=None):
        super().__init__()
        self.set_default_size(620, 460)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/wallpaper_dialog.py:r:224:37"))

        self.get_config = get_config or load_config
        self.log_callback = log_callback or global_log
        self.slideshow = get_wallpaper_slideshow()
        cfg = self.get_config()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(root, 16)
        self.set_child(root)

        info = Gtk.Label(
            label=(t("widgets/wallpaper_dialog.py:235:19")),
            xalign=0, wrap=True, css_classes=["dim-label"],
        )
        root.append(info)

        # ── Dossier ──
        row_folder = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row_folder.append(Gtk.Label(label=t("widgets/wallpaper_dialog.py:242:43")))
        self.entry_folder = Gtk.Entry()
        self.entry_folder.set_hexpand(True)
        self.entry_folder.set_text(cfg.get("wallpaper_dir", "") or _default_wallpaper_dir())
        self.entry_folder.set_placeholder_text(t("widgets/wallpaper_dialog.py:246:48"))
        row_folder.append(self.entry_folder)
        btn_browse = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse.set_tooltip_text(t("widgets/wallpaper_dialog.py:249:37"))
        btn_browse.connect("clicked", self._on_browse)
        row_folder.append(btn_browse)
        root.append(row_folder)

        # ── Intervalle ──
        row_interval = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row_interval.append(Gtk.Label(label=t("widgets/wallpaper_dialog.py:256:45")))
        adj = Gtk.Adjustment(lower=5, upper=86400, step_increment=5, page_increment=60)
        self.spin_interval = Gtk.SpinButton(adjustment=adj, numeric=True)
        self.spin_interval.set_value(int(cfg.get("wallpaper_interval_sec", 300) or 300))
        row_interval.append(self.spin_interval)
        root.append(row_interval)

        # ── Mode d'affichage ──
        row_mode = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row_mode.append(Gtk.Label(label=t("widgets/wallpaper_dialog.py:265:41")))
        self.combo_mode = Gtk.ComboBoxText()
        for mode in WALLPAPER_MODES:
            self.combo_mode.append(mode, mode)
        self.combo_mode.set_active_id(cfg.get("wallpaper_mode", "zoom"))
        row_mode.append(self.combo_mode)
        root.append(row_mode)

        # ── Options ──
        self.switch_shuffle = Adw.SwitchRow(title=t("widgets/wallpaper_dialog.py:274:51"))
        self.switch_shuffle.set_active(bool(cfg.get("wallpaper_shuffle", False)))
        self.switch_dark = Adw.SwitchRow(title=t("widgets/wallpaper_dialog.py:276:48"))
        self.switch_dark.set_active(bool(cfg.get("wallpaper_apply_dark", True)))
        opts_list = Gtk.ListBox(css_classes=["boxed-list"])
        opts_list.append(self.switch_shuffle)
        opts_list.append(self.switch_dark)
        root.append(opts_list)

        # ── Statut ──
        self.lbl_status = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        root.append(self.lbl_status)

        # ── Actions ──
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/wallpaper_dialog.py:289:37"))
        btn_save.connect("clicked", self._on_save)
        actions.append(btn_save)

        self.btn_start = Gtk.Button(icon_name="media-playback-start-symbolic", tooltip_text=t("widgets/wallpaper_dialog.py:293:43"))
        self.btn_start.add_css_class("suggested-action")
        self.btn_start.connect("clicked", self._on_start)
        actions.append(self.btn_start)

        self.btn_stop = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t("widgets/wallpaper_dialog.py:298:42"))
        self.btn_stop.add_css_class("destructive-action")
        self.btn_stop.connect("clicked", self._on_stop)
        actions.append(self.btn_stop)
        root.append(actions)

        self.slideshow.register_listener(self._on_status)
        self.connect("destroy", self._on_destroy)
        self._on_status(self.slideshow.get_status())

    # ────────────────────────────────────────────────────────────────
    def _on_browse(self, *_):
        d = Gtk.FileDialog(title=t("widgets/wallpaper_dialog.py:310:34"))
        initial = self.entry_folder.get_text().strip() or _default_wallpaper_dir()
        if initial and Path(initial).is_dir():
            from gi.repository import Gio
            d.set_initial_folder(Gio.File.new_for_path(initial))

        def _cb(dialog, result):
            try:
                folder = dialog.select_folder_finish(result)
                if folder:
                    self.entry_folder.set_text(folder.get_path())
            except Exception as e:
                self.log_callback(tf("widgets/wallpaper_dialog.py:r:324:34", type(e).__name__, e))
        d.select_folder(self, None, _cb)

    def _collect_settings(self) -> dict:
        return {
            "wallpaper_dir": self.entry_folder.get_text().strip(),
            "wallpaper_interval_sec": int(self.spin_interval.get_value()),
            "wallpaper_shuffle": self.switch_shuffle.get_active(),
            "wallpaper_mode": self.combo_mode.get_active_id() or "zoom",
            "wallpaper_apply_dark": self.switch_dark.get_active(),
        }

    def _on_save(self, *_):
        cfg = self.get_config()
        cfg.update(self._collect_settings())
        save_config(cfg)
        self.log_callback(t("widgets/wallpaper_dialog.py:r:340:26"))

    def _on_start(self, *_):
        # On enregistre toujours avant de lancer : le prochain clic sur
        # "▶ Lancer" (même après avoir rouvert la fenêtre plus tard)
        # repart directement avec les bons réglages, sans tout ressaisir.
        self._on_save()
        s = self._collect_settings()
        ok, msg = self.slideshow.start(
            s["wallpaper_dir"], s["wallpaper_interval_sec"], s["wallpaper_shuffle"],
            s["wallpaper_mode"], s["wallpaper_apply_dark"], log_callback=self.log_callback,
        )
        self.log_callback(msg)
        if not ok:
            self.lbl_status.set_label(msg)

    def _on_stop(self, *_):
        self.slideshow.stop()

    def _on_status(self, status: dict):
        GLib.idle_add(self._render_status, status)

    def _render_status(self, status: dict):
        if status["running"]:
            self.lbl_status.set_label(
                tf("widgets/wallpaper_dialog.py:g:364:16", status['index'] + 1, status['count'], status['current'], status['interval'])
            )
        else:
            self.lbl_status.set_label(t("widgets/wallpaper_dialog.py:367:39"))
        return False

    def _on_destroy(self, *_):
        # Fermer la fenêtre n'arrête PAS le diaporama : c'est une boucle
        # de fond, pas un dialogue modal ; seul "⏹ Arrêter" le coupe.
        self.slideshow.unregister_listener(self._on_status)
