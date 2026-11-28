#!/usr/bin/env python3
"""v50 — liens (navigateur, terminal, Deeper), création de projet Django, ouverture de projet (copier ou non),
langue par défaut de la page de configuration (suit le système, anglais sinon).

Idempotent : chaque remplacement est ignoré si son texte neuf est déjà présent ; un ancien texte introuvable
(et sans texte neuf) arrête le script. Lancer depuis la racine du projet : python3 patchs/v50_liens_projets_langue.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sub(fichier, ancien, nouveau, count=1):
    p = ROOT / fichier
    s = p.read_text(encoding="utf-8")
    if nouveau in s:
        return
    n = s.count(ancien)
    if n != count:
        sys.exit(f"ECHEC {fichier} : {n} occurrence(s) au lieu de {count} pour : {ancien[:70]!r}")
    p.write_text(s.replace(ancien, nouveau), encoding="utf-8")


# ── 1. Navigateur : tout lien « nouvelle fenêtre » devient un onglet ─────────────────────────────
F = "widgets/embedded_browser.py"
sub(F, "    def _load_query(self, text: str):\n",
    "    def _load_query(self, text: str, new_tab: bool = False):\n")
sub(F, "        if getattr(self._nb.get_nth_page(self._nb.get_current_page()), \"_gs_pdf\", False):\n"
       "            self._new_tab(url=url)  # onglet PDF",
    "        if new_tab or getattr(self._nb.get_nth_page(self._nb.get_current_page()), \"_gs_pdf\", False):\n"
    "            self._new_tab(url=url)  # nouvel onglet demandé, ou onglet PDF")
sub(F, "    def _project_url(self):\n",
    '''    def open_in_new_tab(self, url: str):
        """POINT UNIQUE d'ouverture d'un lien dans un NOUVEL onglet : target=_blank, window.open, Ctrl/clic milieu,
        « Ouvrir le lien dans une nouvelle fenêtre », lien du terminal, d'un onglet IA ou d'une autre vue (shell.open_url_in_browser)."""
        if not url or self._webview is None:
            return
        if self._page_fs:
            self.set_page_fullscreen(False)  # le nouvel onglet doit montrer sa barre d'adresse
        self._load_query(url, new_tab=True)

    def _on_wv_create(self, wv, navigation_action):
        """Signal « create » d'une page : un lien qui veut une nouvelle fenêtre s'ouvre dans un onglet (jamais perdu en silence)."""
        try:
            uri = navigation_action.get_request().get_uri()
        except Exception:
            uri = None
        if uri and uri != "about:blank":
            GLib.idle_add(lambda: self.open_in_new_tab(uri) or False)
        return None

    def _project_url(self):
''')
sub(F, "        accepter_tls_local(wv)\n        wv.connect(\"notify::uri\"",
    "        accepter_tls_local(wv)\n        wv.connect(\"create\", self._on_wv_create)\n        wv.connect(\"notify::uri\"")

# Point d'entrée unique côté application
sub("app/shell.py", "    def _open_settings(self, *_):\n",
    '''    def open_url_in_browser(self, url, new_tab=True):
        """POINT UNIQUE : ouvre `url` dans le navigateur intégré (nouvel onglet par défaut) depuis n'importe quelle vue
        (terminal, onglet IA, éditeur...). Ne bascule jamais « en retour » : si le navigateur est déjà affiché, on y reste."""
        br = getattr(self, "embedded_browser", None)
        if br is None or not url:
            return False
        if self._main_stack.get_visible_child_name() != "browser":
            self._switch_main("browser")
        (br.open_in_new_tab if new_tab else br.navigate_to)(url)
        return True

    def _open_settings(self, *_):
''')

# Onglet Deeper du navigateur principal : le lien target=_blank ne partait nulle part (WebView orpheline)
sub("widgets/deeper.py",
    '''        if _WEBKIT is None:
            return None
        try:
            sess = wv.get_network_session()''',
    '''        if _WEBKIT is None:
            return None
        if not hasattr(self.get_root(), "_view"):  # onglet Deeper du navigateur principal : lien = nouvel onglet du navigateur
            try:
                uri = navigation_action.get_request().get_uri()
            except Exception:
                uri = None
            app = _STACK_HOST.get("app")
            if app is not None and uri and uri != "about:blank":
                GLib.idle_add(lambda: app.open_url_in_browser(uri) and False)
            return None
        try:
            sess = wv.get_network_session()''')

# ── 2. Terminal : URL détectées et ouvrables d'un clic ───────────────────────────────────────────
(ROOT / "url_links.py").write_text('''"""Liens cliquables d'un texte de terminal (Gtk.TextView) : les URL http(s) sont repérées (soulignées) et s'ouvrent
dans le navigateur intégré d'un clic. Une seule implémentation, partagée par TerminalPanel et NativeTtyTerminal."""
from __future__ import annotations
import re

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, Gio, Pango

from .config import _STACK_HOST

_TAG = "gs-url"
_URL_RE = re.compile(r"https?://[^\\s<>\\"'`]+")
_FIN = ".,;:!?)]}>"  # ponctuation de fin de phrase : jamais dans l'adresse


def open_url(url: str):
    """Ouvre `url` dans le navigateur intégré (nouvel onglet) ; sans application hôte : navigateur du système."""
    app = _STACK_HOST.get("app")
    if app is not None and getattr(app, "open_url_in_browser", None):
        app.open_url_in_browser(url)
        return
    try:
        Gio.AppInfo.launch_default_for_uri(url, None)
    except Exception:
        pass


def _tag(buf):
    tag = buf.get_tag_table().lookup(_TAG)
    return tag or buf.create_tag(_TAG, foreground="#6bcfff", underline=Pango.Underline.SINGLE)


def tag_urls(buf, start_offset: int = 0):
    """Marque les URL du texte inséré depuis `start_offset` (la ligne entière : une URL peut arriver en deux morceaux)."""
    tag = _tag(buf)
    it = buf.get_iter_at_offset(start_offset)
    it.set_line_offset(0)
    end = buf.get_end_iter()
    buf.remove_tag(tag, it, end)
    base = it.get_offset()
    for m in _URL_RE.finditer(buf.get_text(it, end, False)):
        url = m.group(0).rstrip(_FIN)
        if len(url) > 8:
            buf.apply_tag(tag, buf.get_iter_at_offset(base + m.start()), buf.get_iter_at_offset(base + m.start() + len(url)))


def _url_at(view, x, y):
    bx, by = view.window_to_buffer_coords(Gtk.TextWindowType.WIDGET, int(x), int(y))
    ok, it = view.get_iter_at_location(bx, by)
    buf = view.get_buffer()
    tag = buf.get_tag_table().lookup(_TAG)
    if not ok or tag is None or not it.has_tag(tag):
        return None
    a, b = it.copy(), it.copy()
    if not a.starts_tag(tag):
        a.backward_to_tag_toggle(tag)
    b.forward_to_tag_toggle(tag)
    return buf.get_text(a, b, False)


def connect_url_clicks(view):
    """Clic sur une URL repérée = ouverture ; la main remplace le curseur texte au survol. Sélectionner du texte n'ouvre rien."""
    _tag(view.get_buffer())
    click = Gtk.GestureClick(button=1)

    def _released(_g, _n, x, y):
        if view.get_buffer().get_has_selection():
            return
        url = _url_at(view, x, y)
        if url:
            open_url(url)

    click.connect("released", _released)
    view.add_controller(click)
    motion = Gtk.EventControllerMotion()
    motion.connect("motion", lambda _c, x, y: view.set_cursor_from_name("pointer" if _url_at(view, x, y) else "text"))
    view.add_controller(motion)
''', encoding="utf-8")

F = "widgets/terminal_panel.py"
sub(F, "from ..terminal_tty import NativeTtyTerminal\n",
    "from ..terminal_tty import NativeTtyTerminal\nfrom ..url_links import tag_urls, connect_url_clicks\n")
sub(F, "        log_buf.create_tag(\"log-default\", foreground=\"#4aa3df\")\n",
    "        log_buf.create_tag(\"log-default\", foreground=\"#4aa3df\")\n        connect_url_clicks(self.log_view)  # créé APRÈS les tags de niveau : sa couleur l'emporte ; clic = ouverture dans le navigateur\n")
sub(F, "            buf.apply_tag_by_name(tag_name, buf.get_iter_at_offset(start_offset), buf.get_end_iter())\n",
    "            buf.apply_tag_by_name(tag_name, buf.get_iter_at_offset(start_offset), buf.get_end_iter())\n            tag_urls(buf, start_offset)\n")

F = "terminal_tty.py"
sub(F, "from .async_utils import run_async\n",
    "from .async_utils import run_async\nfrom .url_links import tag_urls, connect_url_clicks\n")
sub(F, "        self.buf = self.text_view.get_buffer()\n",
    "        self.buf = self.text_view.get_buffer()\n        connect_url_clicks(self.text_view)  # URL cliquables (navigateur intégré)\n")
sub(F, "        end_iter = self.buf.get_end_iter()\n        self.buf.insert(end_iter, text)\n",
    "        end_iter = self.buf.get_end_iter()\n        _debut = end_iter.get_offset()\n        self.buf.insert(end_iter, text)\n        tag_urls(self.buf, _debut)\n")

# ── 3. (Nouveau projet Django de l'en-tête : dialogue retracté dès la validation, app/projects.py, appliqué à la main) ──

# ── 5. Ouverture d'un projet : copier dans le dossier de travail OU ouvrir sur place (choix) ─────
F = "app/projects.py"
sub(F, """        if not silent:
            self._show_toast(tf("app/projects.py:81:31", src.name))

        def _thread():
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(src, dest)
                marker.write_text(str(src_resolved), encoding="utf-8")
            except Exception as e:
                GLib.idle_add(self._show_toast, tf("app/projects.py:r:102:48", e))
                global_log(f"❌ Erreur copie projet vers work_dir: {type(e).__name__} - {e}")
                return
            def _finish():
                if self._load_project(dest):
                    self.file_panel.stack.set_visible_child_name("files")
                else:
                    shutil.rmtree(dest, ignore_errors=True)
            GLib.idle_add(_finish)

        threading.Thread(target=_thread, daemon=True).start()
""", """        def _open_in_place():
            if self._load_project(src):
                self.file_panel.stack.set_visible_child_name("files")

        def _copy_then_open():
            self._show_toast(tf("app/projects.py:81:31", src.name))

            def _thread():
                try:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(src, dest)
                    marker.write_text(str(src_resolved), encoding="utf-8")
                except Exception as e:
                    GLib.idle_add(self._show_toast, tf("app/projects.py:r:102:48", e))
                    global_log(f"❌ Erreur copie projet vers work_dir: {type(e).__name__} - {e}")
                    return
                def _finish():
                    if self._load_project(dest):
                        self.file_panel.stack.set_visible_child_name("files")
                    else:
                        shutil.rmtree(dest, ignore_errors=True)
                GLib.idle_add(_finish)

            threading.Thread(target=_thread, daemon=True).start()

        if silent:  # redémarrage / argument de lancement : jamais de copie ni de question (une copie déjà faite est rouverte plus haut)
            _open_in_place()
            return
        self._ask_open_mode(src.name, _copy_then_open, _open_in_place)

    def _ask_open_mode(self, name: str, on_copy, on_place):
        \"\"\"Un projet hors du dossier de travail : copier (l'original reste intact) ou ouvrir sur place. Annuler n'ouvre rien.\"\"\"
        dlg = Gtk.AlertDialog()
        dlg.set_message(tf("app/projects.py:open_choice:title", name))
        dlg.set_detail(t("app/projects.py:open_choice:body"))
        dlg.set_buttons([t("app/projects.py:open_choice:cancel"), t("app/projects.py:open_choice:inplace"), t("app/projects.py:open_choice:copy")])
        dlg.set_cancel_button(0)
        dlg.set_default_button(1)

        def _resp(d, res):
            try:
                idx = d.choose_finish(res)
            except Exception:
                return
            if idx == 1:
                on_place()
            elif idx == 2:
                on_copy()

        dlg.choose(self.win, None, _resp)
""")
sub(F, """    # ── RÈGLE : tout projet vit sous le dossier de travail ─────────────
    # (work_dir/projects/<nom>, voir config.get_projects_root). Un projet
    # ouvert depuis un autre emplacement du disque y est COPIÉ avant
    # d'être chargé — l'original n'est jamais modifié ni supprimé. Si ce""",
    """    # ── RÈGLE : un projet hors du dossier de travail s'ouvre sur place OU par copie (choix) ─
    # (work_dir/projects/<nom>, voir config.get_projects_root). Ouvert depuis un autre
    # emplacement du disque, il est copié SEULEMENT si la personne le choisit (_ask_open_mode) —
    # l'original n'est jamais modifié ni supprimé ; sans choix (redémarrage), ouverture sur place. Si ce""")

# ── 6. Langue de la voix : suit le système (anglais si inconnu), plus de « fr-FR » écrit en dur ──
F = "i18n.py"
sub(F, '''    names: list[str] = []
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        names += os.environ.get(var, "").split(":")
    try:
        from gi.repository import GLib
        names += list(GLib.get_language_names())
    except Exception:
        pass
    try:
        for line in Path("/etc/locale.conf").read_text(encoding="utf-8").splitlines():
            m = re.match(r"\\s*(?:LANGUAGE|LC_MESSAGES|LANG)\\s*=\\s*\\"?([^\\"\\s]+)", line)
            if m:
                names.append(m.group(1))
    except OSError:
        pass
    codes = available_languages()
''', '''    names = _system_names()
    codes = available_languages()
''')
sub(F, "def detect_system_language() -> str:\n",
    '''def _system_names() -> list[str]:
    """Noms de locale du système, par ordre de priorité (LANGUAGE, LC_ALL, LC_MESSAGES, LANG, GLib, /etc/locale.conf)."""
    names: list[str] = []
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        names += os.environ.get(var, "").split(":")
    try:
        from gi.repository import GLib
        names += list(GLib.get_language_names())
    except Exception:
        pass
    try:
        for line in Path("/etc/locale.conf").read_text(encoding="utf-8").splitlines():
            m = re.match(r"\\s*(?:LANGUAGE|LC_MESSAGES|LANG)\\s*=\\s*\\"?([^\\"\\s]+)", line)
            if m:
                names.append(m.group(1))
    except OSError:
        pass
    return names


_REGIONS = {"en": "US", "fr": "FR", "es": "ES", "de": "DE", "it": "IT", "pt": "PT"}  # région par défaut d'une langue sans région


def speech_language(cfg) -> str:
    """Langue de la reconnaissance vocale : réglage `stt_language` s'il est rempli, sinon la langue du système
    (« fr_CA.UTF-8 » -> « fr-CA »), sinon l'anglais (en-US). Aucune langue n'est écrite en dur ailleurs."""
    v = str((cfg or {}).get("stt_language") or "").strip()
    if v:
        return v
    for name in _system_names():
        m = re.match(r"([A-Za-z]{2,3})(?:[_-]([A-Za-z]{2}))?(?![A-Za-z])", name.strip())
        if m and m.group(1).lower() not in ("c", "posix"):
            lang = m.group(1).lower()
            region = (m.group(2) or _REGIONS.get(lang, "")).upper()
            return f"{lang}-{region}" if region else lang
    return "en-US"


def detect_system_language() -> str:
''')

for F in ("widgets/mic_context_button.py", "ai_engine/chat_view.py"):
    sub(F, "from ..i18n import tf\n", "from ..i18n import tf\nfrom ..i18n import speech_language\n")
    sub(F, 'cfg.get("stt_language", "fr-FR")', "speech_language(cfg)", count=2)

F = "widgets/settings_dialog.py"
sub(F, 'stt_lang_row.set_text(config.get("stt_language", "fr-FR"))',
    'stt_lang_row.set_text(i18n.speech_language(config))  # vide = langue du système (anglais si inconnue)')
sub(F, '            elif hasattr(row, "get_text"): self.config[key] = row.get_text()\n',
    '            elif hasattr(row, "get_text"): self.config[key] = row.get_text()\n'
    '        if self.config.get("stt_language", "") == i18n.speech_language({}):\n'
    '            self.config["stt_language"] = ""  # inchangée : continue de suivre le système\n')
sub(F, '("ssh_client_port", "Port Client", "22"), ("ssh_client_user", "Utilisateur Client", "root")',
    '("ssh_client_port", t("widgets/settings_dialog.py:ssh_client_port"), "22"), ("ssh_client_user", t("widgets/settings_dialog.py:ssh_client_user"), "root")')
sub(F, '[("venv_name", "Nom de l\'environnement", "venv")]',
    '[("venv_name", t("widgets/settings_dialog.py:venv_name"), "venv")]')

# ── Catalogues (aucune valeur vide, fr + en) ─────────────────────────────────────────────────────
NEW = {
    "app/projects.py:open_choice:title": ("Ouvrir « {0} »", "Open “{0}”"),
    "app/projects.py:open_choice:body": (
        "Ce dossier est hors du dossier de travail. L'ouvrir sur place, ou le copier dans le dossier de travail "
        "(l'original reste intact) ?",
        "This folder is outside the working folder. Open it in place, or copy it into the working folder "
        "(the original stays untouched)?"),
    "app/projects.py:open_choice:cancel": ("Annuler", "Cancel"),
    "app/projects.py:open_choice:inplace": ("Ouvrir sur place", "Open in place"),
    "app/projects.py:open_choice:copy": ("Copier puis ouvrir", "Copy, then open"),
    "widgets/settings_dialog.py:ssh_client_port": ("Port client", "Client port"),
    "widgets/settings_dialog.py:ssh_client_user": ("Utilisateur client", "Client user"),
    "widgets/settings_dialog.py:venv_name": ("Nom de l'environnement", "Environment name"),
}
for code, idx in (("fr", 0), ("en", 1)):
    p = ROOT / "i18n_defaults" / f"{code}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for k, v in NEW.items():
        d[k] = v[idx]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK v50")
