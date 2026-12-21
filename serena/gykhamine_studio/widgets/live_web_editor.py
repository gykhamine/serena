"""Édition en direct des templates, CSS et JS — remplace les anciens éditeurs de ces
trois familles (ordre explicite de l'utilisateur, 20/09/2026).

Principe, IDENTIQUE pour les trois : à gauche, le MÊME éditeur de blocs que
Python/JS/C — BlockEditorView (widgets/block_editor_view.py) est déjà multi-langage :
templates Django, CSS et JS y sont déjà des familles supportées (voir
widgets/block_card.py::TYPE_ICONS — html_tag, django_tag, django_variable, css_selector,
css_at_media, style, script, etc.) et utilisent déjà les mêmes formulaires no-code que
py/js/c (widgets/nocode/leaf_form.py). Rien de nouveau à écrire côté formulaire : on
réutilise le même composant tel quel, adapté par lui-même au contexte du langage.

À droite, un WebView d'APERÇU. Ce dialogue ne lance JAMAIS de serveur (ni Django, ni statique) :
  - un serveur web du projet est-il déjà actif ? On s'ALIGNE sur le même que le navigateur principal (même source :
    ControlPanel._detect_active_urls, serveurs d'un autre projet écartés). L'URL n'est pas devinée : le nom de la page
    est cherché par REGEX dans le projet (widgets → web_route_resolver.py : vue qui rend le template, puis route de la
    vue dans les urls*.py, include() suivis) et l'URL est reconstruite ; projet HTML pur : serveur + chemin du fichier.
  - sinon (aucun serveur, ou page sans route retrouvée) : le fichier seul, affiché dans le WebView via file://.
Pour un .css/.js, l'aperçu cible la page HTML qui l'utilise (_find_pages_using, sélecteur si plusieurs).

Ce dialogue n'est plus ouvert automatiquement : app/workspace.py demande d'abord « éditeur principal » ou « éditeur avec
aperçu » (21/11/2026, ordre explicite de l'utilisateur).

Même stratégie d'import optionnel de WebKit et même identité de navigation que
widgets/django_webview_dialog.py (duplication volontaire de _try_import_webkit).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf

import re
from pathlib import Path
from urllib.parse import urlparse, unquote

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import set_margins, enable_window_controls
from ..navigation_identity import apply_firefox_identity, creer_webview
from ..ui_icons import icon_toggle_button
from .django_project_utils import is_django_project
from ..web_route_resolver import resoudre_route
from .block_editor_view import BlockEditorView


def _try_import_webkit():
    """Tente d'importer WebKitGTK (namespace GTK4). Retourne le module WebKit ou
    None si indisponible sur la machine — voir widgets/django_webview_dialog.py."""
    for version in ("6.0",):
        try:
            gi.require_version("WebKit", version)
            from gi.repository import WebKit  # noqa
            return WebKit
        except Exception:
            continue
    return None


_SKIP_DIR_NAMES = {".git", "__pycache__", "node_modules", "venv", ".venv", "env",
                    "media", "staticfiles", "dist", "build"}


def _find_pages_using(target: Path, project_root: Path) -> list[Path]:
    """Pour un fichier .css/.js, retrouve les pages .html du projet qui le
    référencent — simple recherche du NOM de fichier dans le texte (couvre
    href=/src= classiques et {% static '...' %} sans avoir à reconstruire le
    chemin STATICFILES_DIRS réel, ce qui varie trop d'un projet à l'autre).
    Volontairement pas de parsing HTML : le nom de fichier suffit ici."""
    if not project_root:
        return []
    name = target.name
    found = []
    try:
        for p in project_root.rglob("*.html"):
            try:
                if any(part in _SKIP_DIR_NAMES for part in p.relative_to(project_root).parts):
                    continue
                if name in p.read_text(encoding="utf-8", errors="replace"):
                    found.append(p)
            except Exception:
                continue
    except Exception:
        signaler_erreur()
    return found


_AUTRE_PROJET = re.compile(r" \((.+)\)$")   # suffixe « (nom) » ajouté par _detect_active_urls aux serveurs d'un AUTRE projet


def _serveur_du_projet(get_active_urls, project_root) -> str | None:
    """URL de base du serveur web déjà actif pour le projet courant — la même cible que le navigateur principal
    (EmbeddedBrowser._project_url) : on ignore .onion, Llama, Whisper et les serveurs d'un autre projet. None = aucun."""
    try:
        entrees = (get_active_urls() if get_active_urls else None) or []
    except Exception:
        return None
    nom_projet = Path(project_root).name if project_root else None
    for name, url in entrees:
        if ".onion" in url or "Llama" in name or "Whisper" in name:
            continue
        m = _AUTRE_PROJET.search(name)
        if m and m.group(1) != nom_projet:
            continue
        return url.rstrip("/")
    return None


class LiveWebEditorDialog(Gtk.Window):
    """Dialogue plein cadre (mêmes dimensions que la fenêtre principale, jamais plein écran) : à gauche BlockEditorView
    sur `file_path`, à droite un WebView d'aperçu. Aucun serveur n'est lancé ici (voir docstring du module).

    `get_active_urls_cb` : [(nom, url)] des serveurs actifs (ControlPanel._detect_active_urls, comme le navigateur
    principal). `control_panel` n'est plus utilisé (conservé pour ne pas casser les appelants).
    `get_project_root_cb`/`get_config_cb`/`ai_engine`/`toast_cb` : transmis tels quels à BlockEditorView.
    """

    def __init__(self, parent_window, file_path: Path, get_project_root_cb,
                 ai_engine=None, control_panel=None, toast_cb=None, get_config_cb=None,
                 refresh_explorer_cb=None, get_active_urls_cb=None):
        super().__init__(title=tf("widgets/live_web_editor.py:121:33", file_path.name))
        if parent_window is not None:
            self.set_transient_for(parent_window)
        self.set_destroy_with_parent(True)
        self.set_modal(False)

        w = h = 0
        if parent_window is not None:
            try:
                w, h = parent_window.get_width(), parent_window.get_height()
            except Exception:
                w = h = 0
            if not w or not h:
                try:
                    w, h = parent_window.get_default_size()
                except Exception:
                    signaler_erreur()
        self.set_default_size(w or 1440, h or 860)

        self._file_path = file_path
        self._project_root = get_project_root_cb() if get_project_root_cb else None
        self._is_django = is_django_project(self._project_root)
        self._get_active_urls = get_active_urls_cb
        self._aligned_base: str | None = None   # base du serveur sur lequel l'aperçu est aligné (None = aperçu du fichier seul)
        self._webkit = _try_import_webkit()
        self._webview = None

        # .css/.js : l'aperçu cible la PAGE qui l'utilise (voir _find_pages_using), modifiable via le sélecteur.
        self._page_candidates: list[Path] = []
        self._selected_page: Path | None = None
        self._selected_page_route: str | None = None
        if self._project_root and file_path.suffix.lower() in (".css", ".js"):
            self._page_candidates = _find_pages_using(file_path, self._project_root)
            if self._page_candidates:
                self._selected_page = self._page_candidates[0]
        self._compute_route()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.set_hexpand(True)
        root.set_vexpand(True)

        # ── Gauche : le formulaire d'édition (identique à Python/JS/C) ─────────
        editor = BlockEditorView(
            toast_cb or (lambda *_a, **_k: None),
            lambda *_a, **_k: None,  # pas d'exécution directe depuis un template/CSS/JS
            get_config_cb=get_config_cb,
            ai_engine=ai_engine,
            refresh_explorer_cb=refresh_explorer_cb,
            get_project_root_cb=get_project_root_cb,
        )
        editor.load_file(file_path)
        self._editor = editor  # suivi de la navigation de l'aperçu (_follow_local_page)

        # ── Droite : barre (URL éditable + Recharger) + WebView plein cadre ────
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        right.set_hexpand(True)
        right.set_vexpand(True)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(toolbar, 8)
        self._page_dropdown = None
        if self._page_candidates:
            self._page_dropdown = Gtk.DropDown.new_from_strings(
                [str(p.relative_to(self._project_root)) for p in self._page_candidates])
            self._page_dropdown.set_tooltip_text(
                t("widgets/live_web_editor.py:g:270:16"))
            self._page_dropdown.set_selected(self._page_candidates.index(self._selected_page))
            self._page_dropdown.connect("notify::selected", self._on_page_selected)
            toolbar.append(self._page_dropdown)
        self._url_entry = Gtk.Entry()
        self._url_entry.set_hexpand(True)
        self._url_entry.set_placeholder_text(t("widgets/live_web_editor.py:173:46"))
        self._url_entry.connect("activate", self._on_url_activated)
        toolbar.append(self._url_entry)
        # Recharger : relit aussi le serveur actif du projet (il a pu démarrer depuis l'ouverture) et refait l'analyse de route.
        btn_reload = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_reload.set_tooltip_text(
            t("widgets/live_web_editor.py:g:284:12"))
        btn_reload.add_css_class("suggested-action")
        btn_reload.connect("clicked", self._on_reload_clicked)
        toolbar.append(btn_reload)
        right.append(toolbar)
        right.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))

        if self._webkit is not None:
            self._webview = creer_webview(self._webkit)
            self._webview.set_hexpand(True)
            self._webview.set_vexpand(True)
            apply_firefox_identity(self._webview, self._webkit)
            self._webview.connect("notify::uri", self._on_webview_uri_changed)
            right.append(self._webview)
        else:
            banner = Gtk.Label(
                label=(t("widgets/live_web_editor.py:203:23")),
                justify=Gtk.Justification.CENTER, wrap=True)
            banner.set_vexpand(True)
            self._url_entry.set_sensitive(False)
            right.append(banner)

        split = Adw.OverlaySplitView(
            sidebar_width_fraction=0.38, min_sidebar_width=0, max_sidebar_width=100000,
            show_sidebar=True, sidebar=editor, content=right)
        split.set_vexpand(True)
        self._split, self._preview_box = split, right
        # Bouton masquer/afficher l'aperçu, dans la rangée d'actions de l'éditeur.
        self._btn_preview = icon_toggle_button(
            "preview_toggle", css_classes=["toolbar-btn"],
            tooltip_override=t("widgets/live_web_editor.py:g:249:16"))
        self._btn_preview.set_active(True)
        self._btn_preview.connect("toggled", self._on_preview_toggled)
        editor.add_toolbar_button(self._btn_preview)
        root.append(split)

        self.set_child(root)
        enable_window_controls(self, tf("widgets/live_web_editor.py:r:333:37", file_path.name))
        self._load_current_url()

    # ── Page ciblée et route ────────────────────────────────────────────────
    def _page_cible(self) -> Path:
        """Fichier dont on montre l'aperçu : la page choisie pour un .css/.js, sinon le fichier édité."""
        return self._selected_page or self._file_path

    def _compute_route(self):
        """Projet Django : route de la page ciblée, retrouvée par regex (web_route_resolver). Pour un .css/.js sans page
        choisie, rien à chercher. Aucune route sûre -> None (l'aperçu retombe alors sur le fichier seul)."""
        self._selected_page_route = None
        cible = self._page_cible()
        if self._is_django and self._project_root and cible.suffix.lower() in (".html", ".htm"):
            try:
                self._selected_page_route = resoudre_route(cible, Path(self._project_root))
            except Exception:
                self._selected_page_route = None

    # ── URL de l'aperçu ─────────────────────────────────────────────────────
    def _resolve_url(self) -> str | None:
        """Serveur du projet déjà actif et page retrouvée -> URL reconstruite sur CE serveur (le même que le navigateur
        principal). Sinon -> file:// du fichier seul. Ne démarre jamais rien."""
        cible = self._page_cible()
        base = _serveur_du_projet(self._get_active_urls, self._project_root)
        self._aligned_base = None
        if base:
            if self._is_django:
                if self._selected_page_route:
                    self._aligned_base = base
                    return f"{base}/{self._selected_page_route.lstrip('/')}"
            elif self._project_root:
                try:
                    rel = cible.resolve().relative_to(Path(self._project_root).resolve()).as_posix()
                except Exception:
                    rel = None
                if rel is not None:
                    self._aligned_base = base
                    return f"{base}/{rel}"
        return cible.resolve().as_uri() if cible.is_file() else None

    def _on_preview_toggled(self, btn):
        """Masque/affiche tout le volet d'aperçu (barre d'URL + WebView) ; masqué,
        l'éditeur occupe 100 % de la largeur, affiché il retrouve ses 38 %."""
        shown = btn.get_active()
        self._preview_box.set_visible(shown)
        self._split.set_sidebar_width_fraction(0.38 if shown else 1.0)

    def _on_page_selected(self, dropdown, *_a):
        """Changement de page via le sélecteur : route recalculée, barre d'URL vidée (la page choisie reprend la main)."""
        idx = dropdown.get_selected()
        if not (0 <= idx < len(self._page_candidates)):
            return
        self._selected_page = self._page_candidates[idx]
        self._compute_route()
        self._url_entry.set_text("")
        self._load_current_url()

    def _on_url_activated(self, *_a):
        target = self._url_entry.get_text().strip()
        if target and self._webview is not None:
            if "://" not in target:
                target = "http://" + target
            self._webview.load_uri(target)

    def _on_webview_uri_changed(self, webview, *_a):
        try:
            current = webview.get_uri()
        except Exception:
            current = None
        if current:
            self._url_entry.set_text(current)
            # Jamais dans le rappel WebKit : reconstruire l'éditeur au milieu d'une navigation peut tuer le process.
            self._uri_a_suivre = current
            if not getattr(self, "_suivi_programme", False):
                self._suivi_programme = True
                GLib.idle_add(self._suivre_apres_navigation)

    def _suivre_apres_navigation(self):
        self._suivi_programme = False
        try:
            self._follow_local_page(self._uri_a_suivre)   # seule la dernière adresse compte (redirections)
        except Exception:
            signaler_erreur()
        return False

    def _follow_local_page(self, uri: str):
        """Développement LOCAL statique seulement : naviguer dans l'aperçu vers une autre page HTML du projet (file://, ou
        serveur du projet HTML pur sur lequel l'aperçu est aligné) ouvre ce fichier dans l'éditeur. Projet Django / URL
        distante : rien ne change. Les modifs non enregistrées du fichier quitté restent dans son onglet (load_file)."""
        u, f = urlparse(uri), None
        if u.scheme == "file":
            f = Path(unquote(u.path))
        elif (not self._is_django and self._aligned_base and self._project_root and u.port == urlparse(self._aligned_base).port
              and u.hostname in ("127.0.0.1", "localhost", "::1")):
            f = Path(self._project_root) / unquote(u.path).lstrip("/")
            f = f / "index.html" if f.is_dir() else f
        if f is None or f.suffix.lower() not in (".html", ".htm") or not f.is_file() or f == self._file_path:
            return
        try:
            if u.scheme != "file" and not f.resolve().is_relative_to(Path(self._project_root).resolve()):
                return
        except Exception:
            return
        self._file_path = f
        self._selected_page = None
        self._editor.load_file(f)
        self.set_title(tf("widgets/live_web_editor.py:121:33", f.name))

    def _on_reload_clicked(self, *_a):
        """Recharge l'aperçu : relit le serveur actif du projet (peut avoir démarré depuis l'ouverture), refait l'analyse
        de route (le fichier a pu changer) puis recharge. Ne démarre ni ne redémarre aucun serveur."""
        self._compute_route()
        self._url_entry.set_text("")
        self._load_current_url()

    def _load_current_url(self):
        typed = self._url_entry.get_text().strip()
        url = typed or self._resolve_url()
        if url:
            self._url_entry.set_text(url)
            if self._webview is not None:
                self._webview.load_uri(url)
        return False
