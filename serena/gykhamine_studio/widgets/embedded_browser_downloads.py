"""embedded_browser_downloads — gestionnaire de téléchargements du navigateur principal.

Extrait d'embedded_browser.py et complété (2026-09-23) : progression en direct (taille reçue/totale, débit,
temps restant), annuler, ouvrir le fichier, l'afficher dans son dossier, relancer un échec, retirer une ligne,
vider l'historique terminé ; notification « Ouvrir » à la fin ; état réel (échec/annulé/interrompu/fichier
supprimé). Historique persisté en base (database.browser_downloads, statuts historiques en français conservés)."""
from ..erreurs import journaliser_erreur, signaler_erreur
import os, tempfile, time, weakref
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio, Pango
from ..i18n import t, tf
from . import gnome_extensions, gnome_look
from ..config import set_margins, global_log, _STACK_HOST, work_subdir
from ..database import (add_browser_download, update_browser_download_status, get_browser_downloads,
                        delete_browser_downloads)

K = "widgets/embedded_browser_downloads.py:"
_RUNNING, _DONE, _FAILED, _CANCELLED = "en cours", t("ui3.053"), t("ui3.054"), t("ui3.055")  # valeurs déjà en base

# Types qu'un navigateur sait afficher (comme Firefox : le fichier est enregistré PUIS ouvert dans un nouvel onglet).
# Liste fermée : un type hors liste, ouvert en file://, serait re-téléchargé par WebKit en boucle.
_AFFICHABLES = {"text/plain", "text/css", "text/html", "application/xhtml+xml", "text/xml", "application/xml", "application/json",
                "image/png", "image/jpeg", "image/gif", "image/webp", "image/avif", "image/bmp", "image/x-icon", "image/vnd.microsoft.icon",
                "image/svg+xml", "audio/mpeg", "audio/ogg", "audio/x-wav", "audio/wav", "audio/flac", "audio/x-flac", "audio/webm", "audio/mp4",
                "video/mp4", "video/webm", "video/ogg"}
_SANS_SCRIPT = {"text/html", "application/xhtml+xml", "image/svg+xml", "text/xml", "application/xml"}  # un fichier téléchargé n'exécute jamais de JavaScript

# Les téléchargements WebKit arrivent sur la NetworkSession, PARTAGÉE par tous les navigateurs/onglets : le signal ne doit pas rester lié
# au premier navigateur câblé (détruit ou masqué, il laissait le téléchargement en attente). Chaque webview est donc rattachée à son
# navigateur, et un seul relais par session redirige « download-started » vers le bon.
_DL_OWNERS = weakref.WeakKeyDictionary()  # webview -> weakref du navigateur qui la porte


_DL_WIRED = set()   # sessions réseau déjà reliées au relais (hash du GObject : survit à un nouveau wrapper Python, contrairement à un attribut)


def _etape(texte: str):
    """Repère de journal : jusqu'où va un téléchargement (signal reçu, emplacement décidé…)."""
    global_log(f"downloads: {texte}")


def cabler_session(target) -> bool:
    """Relie « download-started » d'une NetworkSession au relais, UNE fois. Utilisable par tout composant qui crée une WebView
    (navigateur, onglets IA) : sans ce câblage le téléchargement reste en attente, sans aucune boîte « Enregistrer »."""
    try:
        key = hash(target)
        if key in _DL_WIRED:
            return True
        target.connect("download-started", _relay_download_started)
        _DL_WIRED.add(key)
        return True
    except Exception as e:
        global_log(f"downloads: câblage de la session impossible : {e}")
        return False


def _relay_download_started(source, download):
    owner = None
    try:
        ref = _DL_OWNERS.get(download.get_web_view())
        owner = ref() if ref else None
    except Exception:
        signaler_erreur()
    if owner is None:  # téléchargement sans page (download_uri, clic droit) : dernier navigateur encore vivant
        for ref in list(_DL_OWNERS.values()):
            owner = ref() or owner
    _etape(f"1/3 signal received ({'browser' if owner is not None else 'no browser'})")
    if owner is not None:
        try:
            owner._on_download_started(source, download)
            return
        except Exception as e:
            global_log(f"downloads: gestionnaire du navigateur en échec ({type(e).__name__}: {e}), repli")
    try:
        download.connect("decide-destination", _decide_sans_navigateur)   # aucun navigateur vivant (onglet IA seul…) : boîte d'enregistrement minimale
    except Exception as e:
        global_log(f"downloads: repli impossible : {e}")


def _decide_sans_navigateur(download, suggested_filename):
    """Repli sans le gestionnaire du navigateur (pas d'historique ni de barre de progression) : enregistrement IMMÉDIAT dans le
    dossier des téléchargements, sans boîte (comme Firefox) — rien ne peut le laisser en attente."""
    name = Path(suggested_filename or "").name or t("ui3.056")

    def _chosen(dlg, result, auto=None):
        chemin = auto
        if chemin is None:
            try:
                gfile = dlg.save_finish(result)
                chemin = gfile.get_path() if gfile is not None else None
            except Exception as e:
                if _dialogue_annule(e):
                    global_log("downloads: boîte Enregistrer refermée par l'utilisateur")
                else:
                    global_log(f"downloads: la boîte Enregistrer a ÉCHOUÉ ({type(e).__name__}: {e}) : enregistrement automatique")
                    chemin = str(_destination_automatique(name))
        if not chemin:
            try:
                download.cancel()
            except Exception:
                signaler_erreur()
            return
        try:
            Path(chemin).parent.mkdir(parents=True, exist_ok=True)
            download.set_destination(chemin)
            global_log(f"downloads: enregistrement vers {chemin}")
        except Exception as e:
            global_log(f"downloads: destination refusée : {e}")
            try:
                download.cancel()
            except Exception:
                signaler_erreur()
    _etape("save now (no browser handler)")
    _chosen(None, None, auto=str(_destination_automatique(name)))
    return True


def _writable_dir(path: Path) -> Path:
    """`path` s'il est inscriptible ; sinon Téléchargements du système, sinon le dossier personnel (volume non monté / lecture seule)."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        if os.access(path, os.W_OK):
            return path
    except OSError:
        signaler_erreur()
    try:
        alt = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
    except Exception:
        alt = None
    for cand in (Path(alt) if alt else None, Path.home() / "Downloads", Path.home()):
        if cand is not None and cand.is_dir() and os.access(cand, os.W_OK):
            global_log(f"downloads: {path} non inscriptible, repli sur {cand}")
            return cand
    return Path(tempfile.gettempdir())


def _dialogue_annule(err) -> bool:
    """True si l'utilisateur a refermé la boîte (Gtk.DialogError CANCELLED/DISMISSED). False = la boîte a ÉCHOUÉ
    (portail de fichiers absent, session sans bus, pas de fenêtre parente…) : ce n'est pas un refus, le fichier doit être enregistré."""
    try:
        q = Gtk.dialog_error_quark()
        return bool(err.matches(q, int(Gtk.DialogError.CANCELLED)) or err.matches(q, int(Gtk.DialogError.DISMISSED)))
    except Exception:
        return False


def _destination_automatique(name: str) -> Path:
    """Emplacement de repli quand la boîte « Enregistrer » ne peut pas s'afficher : dossier de téléchargements, sans écraser."""
    base = _writable_dir(_get_downloads_dir())
    cand = base / name
    i = 1
    while cand.exists():
        cand = base / f"{Path(name).stem} ({i}){Path(name).suffix}"
        i += 1
    return cand


def _type_fichier(path) -> str:
    ctype, _ = Gio.content_type_guess(str(path), None)
    return (Gio.content_type_get_mime_type(ctype) or "").lower() if ctype else ""


def _media_locale(url):
    """Chemin du fichier local (file://) si c'est une image, un son ou une vidéo que MediaViewer sait lire, sinon None."""
    from urllib.parse import unquote, urlparse
    from .media_viewer import media_kind
    u = urlparse(url or "")
    p = Path(unquote(u.path)) if u.scheme == "file" else None
    return p if p is not None and media_kind(p) and p.is_file() else None


def _get_downloads_dir() -> Path:
    """Dossier des téléchargements : <dossier de travail>/downloads (plus le dossier « Téléchargements » du système)."""
    return work_subdir("downloads")


def _file_icon(name: str) -> Gtk.Image:
    ctype, _ = Gio.content_type_guess(name, None)
    return Gtk.Image(gicon=Gio.content_type_get_symbolic_icon(ctype), pixel_size=24)


def _btn(icon, tip, cb):
    b = Gtk.Button(icon_name=icon, tooltip_text=tip, css_classes=["flat"], valign=Gtk.Align.CENTER)
    b.connect("clicked", lambda *_: cb())
    return b


def _toast(title, button=None, cb=None):
    from ..notifications import notifier
    notifier(title, bouton=button, cb=cb)


class BrowserDownloadsMixin:
    """Méthodes d'EmbeddedBrowser : téléchargements (voir docstring du module)."""

    # ── Menu ──────────────────────────────────────────────────────────
    def _build_downloads_menu(self):
        self._dl_live, self._dl_rows = {}, {}  # id en base -> WebKit.Download actif ; id -> (libellé, barre)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(outer, 8)
        head = Gtk.Box(spacing=4)
        head.append(Gtk.Label(label=t("widgets/embedded_browser.py:287:46"), xalign=0, hexpand=True, css_classes=["heading"]))
        head.append(_btn("folder-open-symbolic", t(K + "dossier"), lambda: self._launch(_get_downloads_dir())))
        head.append(_btn("edit-clear-all-symbolic", t(K + "vider"), self._clear_download_history))
        self._dl_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        sw = Gtk.ScrolledWindow(child=self._dl_box, hscrollbar_policy=Gtk.PolicyType.NEVER,
                                propagate_natural_width=True, propagate_natural_height=True,
                                min_content_width=380, min_content_height=60, max_content_height=480)
        outer.append(head)
        outer.append(sw)
        self._downloads_btn.panneau.definir_contenu(outer)
        self._downloads_btn.panneau.a_louverture(lambda: self._refresh_downloads_menu())   # relu à chaque ouverture
        GLib.idle_add(self._refresh_downloads_menu)

    def _refresh_downloads_menu(self):
        box = self._dl_box
        while (c := box.get_first_child()) is not None:
            box.remove(c)
        self._dl_rows = {}
        downloads = get_browser_downloads(self._get_config(), limit=30)
        if not downloads:
            box.append(Gtk.Label(label=t("widgets/embedded_browser.py:1007:40"), xalign=0, css_classes=["dim-label"]))
        for dl in downloads:
            box.append(self._download_row(dl))
        return False

    def _download_row(self, dl):
        rid, path, status = dl["id"], Path(dl["dest_path"]), dl["status"]
        live = self._dl_live.get(rid)
        if status == _RUNNING and live is None:
            status = "interrompu"  # session précédente fermée pendant le téléchargement
        exists = path.exists()
        row = Gtk.Box(spacing=8, css_classes=["card"])
        set_margins(row, 2)
        row.append(_file_icon(dl["filename"]))
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True, valign=Gtk.Align.CENTER)
        info.append(Gtk.Label(label=dl["filename"], xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE, max_width_chars=40,
                              tooltip_text=str(path)))
        sub = Gtk.Label(xalign=0, css_classes=["dim-label", "caption"], ellipsize=Pango.EllipsizeMode.END)
        info.append(sub)
        row.append(info)
        if live is not None:
            bar = Gtk.ProgressBar(hexpand=True)
            info.append(bar)
            self._dl_rows[rid] = (sub, bar)
            self._update_download_row(live)
            row.append(_btn("process-stop-symbolic", t(K + "annuler"), lambda: self._cancel_download(live)))
            return row
        if status == _DONE and exists:
            sub.set_text(tf(K + "fini", GLib.format_size(path.stat().st_size)))
            row.append(_btn("document-open-symbolic", t(K + "ouvrir"), lambda: self._launch(path)))
            row.append(_btn("folder-symbolic", t(K + "montrer"), lambda: self._show_in_folder(path)))
        else:
            sub.set_text(t(K + ("supprime" if status == _DONE else "st_" + {_FAILED: "echec", _CANCELLED: "annule"}.get(status, "interrompu"))))
            if dl.get("url"):
                row.append(_btn("view-refresh-symbolic", t(K + "relancer"), lambda u=dl["url"]: self._retry_download(u)))
        row.append(_btn("window-close-symbolic", t(K + "retirer"), lambda: self._forget_download(rid)))
        return row

    def _update_download_row(self, download):
        """Progression en direct (appelée à chaque notify::estimated-progress) : ligne + bouton de la barre."""
        rid = getattr(download, "_gscode_record_id", None)
        got = download.get_received_data_length()
        resp = download.get_response()
        total = resp.get_content_length() if resp is not None else 0
        frac = download.get_estimated_progress()
        speed = got / max(0.5, time.monotonic() - getattr(download, "_gs_t0", time.monotonic()))
        if rid in self._dl_rows:
            sub, bar = self._dl_rows[rid]
            bar.set_fraction(frac)
            if total > 0:
                left = int((total - got) / speed) if speed > 0 else 0
                sub.set_text(tf(K + "progres", GLib.format_size(got), GLib.format_size(total),
                                GLib.format_size(int(speed)), f"{left // 60} min {left % 60:02d} s"))
            else:
                sub.set_text(tf(K + "progres_inconnu", GLib.format_size(got), GLib.format_size(int(speed))))
        self._downloads_btn.set_tooltip_text(tf(K + "bouton_actif", len(self._dl_live), int(frac * 100)))

    # ── Actions ───────────────────────────────────────────────────────
    def _launch(self, path):
        try:
            Gio.AppInfo.launch_default_for_uri(Path(path).as_uri(), None)
        except Exception as e:
            global_log(tf("widgets/embedded_browser_downloads.py:log:154:23", path, e))

    def _open_download_tab(self, path):
        """Fichier enregistré lisible dans un navigateur (PDF, image, texte, JSON, audio, vidéo, HTML/SVG/XML) : nouvel onglet."""
        mime = _type_fichier(path)
        if mime == "application/pdf":
            return self._open_pdf_tab(path)
        if _media_locale(Path(path).as_uri()):
            return self._open_media_tab(path)  # image/son/vidéo : MediaViewer, comme l'éditeur (pas de GStreamer)
        if mime not in _AFFICHABLES:
            return False
        self._new_tab(url=None)  # onglet vide : les réglages sont posés AVANT tout chargement
        wv = self._nb.get_nth_page(self._nb.get_current_page())
        if mime in _SANS_SCRIPT:
            try:
                wv.get_settings().set_enable_javascript(False)
            except Exception:
                signaler_erreur()
        wv.load_uri(Path(path).as_uri())
        return False  # GLib.idle_add : une seule exécution

    def _open_pdf_tab(self, path):
        """Comme Firefox : un PDF téléchargé est enregistré PUIS ouvert dans un nouvel onglet (visionneuse native Poppler,
        WebKitGTK n'a pas de visionneuse PDF). Sans Poppler ou si le PDF est illisible/chiffré : application par défaut."""
        from .pdf_viewer import PdfViewer, try_import_poppler
        poppler = try_import_poppler()
        viewer = PdfViewer(poppler) if poppler is not None else None
        if viewer is None or not viewer.load(Path(path)):
            self._launch(path)
            return False
        viewer.title, viewer._gs_pdf, viewer._gs_icon_name = Path(path).name, True, "x-office-document-symbolic"
        viewer._gs_uri = Path(path).as_uri()
        viewer._wv = self._create_webview()  # WebView interne inerte (jamais affichée, jamais chargée) : la barre de navigation reste cohérente
        self._new_tab(url=None, page=viewer)
        self._url_entry.set_text(viewer._gs_uri)
        return False  # GLib.idle_add : une seule exécution

    def _open_media_tab(self, path):
        """Image, son ou vidéo locale : onglet MediaViewer (OpenCV / MoviePy / PyDub), même principe que l'éditeur ; WebKit/GStreamer
        ne sont pas sollicités. Même câblage que l'onglet PDF (WebView interne inerte, barre d'adresse = fichier)."""
        from .media_viewer import MediaViewer, media_kind
        path = Path(path)
        viewer = MediaViewer()
        viewer.title, viewer._gs_media, viewer._gs_uri = path.name, True, path.as_uri()
        viewer._gs_icon_name = {"image": "image-x-generic-symbolic", "audio": "audio-x-generic-symbolic", "video": "video-x-generic-symbolic"}[media_kind(path)]
        viewer._wv = self._create_webview()
        self._new_tab(url=None, page=viewer)
        self._url_entry.set_text(viewer._gs_uri)
        viewer.open(path)  # ne lève jamais : un échec ou un paquet manquant s'écrit dans la zone d'affichage
        return False  # GLib.idle_add : une seule exécution

    def _open_download_folder(self, dest_path):
        self._launch(Path(dest_path).parent)

    def _show_in_folder(self, path):
        """Ouvre le dossier en sélectionnant le fichier (GTK ≥ 4.10), sinon ouvre simplement le dossier."""
        try:
            def _done(launcher, res):
                try:
                    launcher.open_containing_folder_finish(res)
                except Exception:
                    self._open_download_folder(path)
            Gtk.FileLauncher.new(Gio.File.new_for_path(str(path))).open_containing_folder(self.get_root(), None, _done)
        except Exception:
            self._open_download_folder(path)

    def _cancel_download(self, download):
        download._gs_cancelled = True  # état fiable, indépendant du code d'erreur WebKit
        download.cancel()

    def _retry_download(self, url):
        try:
            self._webview.download_uri(url)
        except Exception as e:
            global_log(tf("widgets/embedded_browser_downloads.py:log:212:23", url, e))

    def _forget_download(self, rid):
        if rid in self._dl_live:
            self._cancel_download(self._dl_live[rid])
        delete_browser_downloads(self._get_config(), rid)
        self._refresh_downloads_menu()

    def _clear_download_history(self):
        delete_browser_downloads(self._get_config(), None, keep_ids=list(self._dl_live))  # tout sauf ceux en cours
        self._refresh_downloads_menu()

    # ── Signaux WebKit ────────────────────────────────────────────────
    def _wire_downloads(self, webview, session):
        """Branche les téléchargements sur la session réseau (WebKitGTK 6), repli sur le WebContext. Un seul relais par session."""
        from .embedded_browser import _get_persistent_session
        try:
            webview.connect("decide-policy", self._on_wv_decide_policy)
        except Exception as e:
            global_log(f"downloads: politique de réponse non branchée : {e}")
        try:
            _DL_OWNERS[webview] = weakref.ref(self)
        except TypeError:
            signaler_erreur()
        # On câble la session RÉELLEMENT utilisée par la webview (get_network_session) ET celle demandée : si la création avec la session
        # persistante a échoué (repli sur la session par défaut), la session demandée n'est pas celle de la page et les téléchargements
        # de cette page n'atteignaient jamais le relais — aucune boîte « Enregistrer ». Le relais est unique par session (hash).
        reelle = None
        try:
            reelle = webview.get_network_session()
        except Exception:
            signaler_erreur()
        cibles = [c for c in (reelle, session) if c is not None]
        if not cibles:
            cibles = [c for c in (_get_persistent_session(),) if c is not None]
        global_log(f"downloads: câblage de {len(cibles)} session(s) (session de la page {'identique' if reelle is not None and session is not None and hash(reelle) == hash(session) else 'différente ou inconnue'})")
        if [cabler_session(c) for c in cibles].count(True) and cibles:
            return
        try:
            ctx = webview.get_context()
            if not getattr(ctx, "_gs_dl_wired", False):
                ctx.connect("download-started", _relay_download_started)
                ctx._gs_dl_wired = True
        except Exception as e:
            _etape(f"0/3 wiring failed: {e}")

    def _on_wv_decide_policy(self, wv, decision, decision_type):
        """CAUSE des téléchargements muets : pour une réponse que WebKit ne sait pas afficher (zip, binaire, PDF…) ou marquée
        « Content-Disposition: attachment », WebKitGTK IGNORE par défaut (erreur 102 « Frame load interrupted ») au lieu de télécharger :
        « download-started » n'était donc jamais émis. Comme Firefox/Epiphany : on déclenche explicitement le téléchargement."""
        from .embedded_browser import _WEBKIT
        try:
            if _WEBKIT is None or decision_type != _WEBKIT.PolicyDecisionType.RESPONSE:
                return False
            resp = decision.get_response()
            if resp is None:
                return False
            dispo = (resp.get_http_headers().get_one("Content-Disposition") or "").strip().lower() if resp.get_http_headers() else ""
            if dispo.startswith("attachment") or not decision.is_mime_type_supported():
                _etape(f"0/3 response -> download ({resp.get_mime_type()})")
                decision.download()
                return True
        except Exception as e:
            global_log(f"downloads: décision de politique en échec ({type(e).__name__}: {e})")
        return False

    def _on_download_started(self, _source, download):
        download._gs_t0 = time.monotonic()
        self._downloads_btn.add_css_class("suggested-action")
        for sig, cb in (("decide-destination", self._decide_ou_repli),
                        ("finished", self._on_download_finished), ("failed", self._on_download_failed),
                        ("notify::estimated-progress", lambda d, *_: self._update_download_row(d))):
            try:
                download.connect(sig, cb)
            except Exception:
                signaler_erreur()

    def _decide_ou_repli(self, download, suggested_filename):
        """Jamais de téléchargement muet : si le gestionnaire complet échoue, la boîte minimale prend le relais."""
        _etape(f"2/3 destination requested: {suggested_filename}")
        try:
            return self._on_download_decide_destination(download, suggested_filename)
        except Exception as e:
            global_log(f"downloads: gestionnaire en échec ({type(e).__name__}: {e}), repli")
            return _decide_sans_navigateur(download, suggested_filename)

    def _on_download_decide_destination(self, download, suggested_filename):
        # L'emplacement DOIT être fixé (set_destination) : le téléchargement WebKit reste en attente tant qu'il ne l'est pas.
        # Par défaut il l'est tout de suite (voir plus bas, comme Firefox) ; la boîte Gtk.FileDialog n'est qu'un réglage.
        if gnome_extensions.is_extension_zip(suggested_filename):  # extension GNOME : zip temporaire, installé à la fin
            download._gs_ext_zip = work_subdir("downloads", "extensions") / Path(suggested_filename).name
            download.set_allow_overwrite(True)
            download.set_destination(str(download._gs_ext_zip))
            return True
        try:  # archive de gnome-look.org : zip/tar temporaire, reconnue et installée à la fin (gnome_look)
            page, fichier = download.get_web_view().get_uri(), download.get_request().get_uri()
        except Exception:
            page = fichier = None
        if gnome_look.is_look_download(page, fichier, suggested_filename):
            download._gs_look_zip = Path(tempfile.mkdtemp(prefix="gs_look_")) / Path(suggested_filename).name
            download.set_destination(str(download._gs_look_zip))
            return True
        dest_dir = _writable_dir(_get_downloads_dir())
        name = Path(suggested_filename or "").name or t("ui3.056")

        dialog = Gtk.FileDialog(initial_name=name)
        try:
            dialog.set_initial_folder(Gio.File.new_for_path(str(dest_dir)))
        except Exception:
            signaler_erreur()

        def _on_chosen(dlg, result, auto=None):
            gfile = None
            if auto is not None:
                chemin = auto
            else:
                chemin = None
                try:
                    gfile = dlg.save_finish(result)
                    chemin = gfile.get_path() if gfile is not None else None
                except Exception as e:
                    if _dialogue_annule(e):
                        global_log("downloads: boîte Enregistrer refermée par l'utilisateur")
                    else:
                        global_log(f"downloads: la boîte Enregistrer a ÉCHOUÉ ({type(e).__name__}: {e}) : enregistrement automatique")
                        chemin = str(_destination_automatique(name))
            if not chemin:
                # Emplacement non choisi (annulé) : impossible de laisser le
                # téléchargement WebKit en attente indéfiniment.
                try:
                    download.cancel()
                except Exception:
                    signaler_erreur()
                global_log(tf("widgets/embedded_browser_downloads.py:log:296:27", name))
                return
            dest_path = Path(chemin)
            try:
                dest_path.parent.mkdir(parents=True, exist_ok=True)
            except Exception:
                signaler_erreur()
            try:
                download.set_destination(str(dest_path))
            except Exception:
                signaler_erreur()
            try:
                url = download.get_request().get_uri()
            except Exception:
                url = None
            try:
                rid = add_browser_download(self._get_config(), dest_path.name, url, str(dest_path), status=_RUNNING)
            except Exception as e:  # l'historique est un confort : jamais une raison de bloquer le fichier
                global_log(f"downloads: historique indisponible ({type(e).__name__}: {e})")
                rid = None
            download._gscode_record_id, download._gs_path = rid, dest_path
            if rid is not None:
                self._dl_live[rid] = download
            global_log(tf("widgets/embedded_browser_downloads.py:log:315:23", dest_path.name))
            GLib.idle_add(self._refresh_downloads_menu)

        # Comme Firefox : le fichier est enregistré TOUT DE SUITE dans le dossier des téléchargements (nom unique, jamais d'écrasement),
        # affiché dans la liste avec sa progression. Une boîte « Enregistrer » peut rester en attente indéfiniment (portail de fichiers
        # muet) et laisse alors le téléchargement bloqué sans un mot : elle n'est ouverte que si le réglage `browser_download_ask` est vrai.
        if not (self._get_config() or {}).get("browser_download_ask"):
            _etape(f"save now: {name}")
            _on_chosen(None, None, auto=str(_destination_automatique(name)))
            return True
        try:
            _etape("save dialog")
            dialog.save(self.get_root(), None, _on_chosen)
        except Exception as e:
            global_log(f"downloads: boîte Enregistrer impossible ({type(e).__name__}: {e}) : enregistrement automatique")
            _on_chosen(None, None, auto=str(_destination_automatique(name)))
        return True

    def _end_download(self, download, status):
        """Fin unique d'un téléchargement : WebKit émet « finished » APRÈS « failed » — le premier gagne."""
        if getattr(download, "_gs_ended", False):
            return False
        download._gs_ended = True
        rid = getattr(download, "_gscode_record_id", None)
        self._dl_live.pop(rid, None)
        if rid:
            update_browser_download_status(self._get_config(), rid, status)
        if not self._dl_live:
            self._downloads_btn.remove_css_class("suggested-action")
            self._downloads_btn.set_tooltip_text(t("widgets/embedded_browser.py:287:46"))
        GLib.idle_add(self._refresh_downloads_menu)
        return True

    def _on_download_finished(self, download, *_):
        if getattr(download, "_gs_ext_zip", None) is not None:
            self._end_download(download, _DONE)
            return gnome_extensions.install_async(download._gs_ext_zip, _toast)
        if getattr(download, "_gs_look_zip", None) is not None:
            if self._end_download(download, _DONE):  # une seule fin (« finished » suit « failed »)
                gnome_look.handle_async(download._gs_look_zip, self.get_root(), _toast, _get_downloads_dir())
            return
        if self._end_download(download, _DONE):
            path = getattr(download, "_gs_path", None)
            global_log(tf("widgets/embedded_browser_downloads.py:log:346:23", path))
            if path is not None:
                _toast(tf(K + "toast_fini", path.name), t(K + "ouvrir"), lambda: self._launch(path))
            if path is not None and path.suffix.lower() == ".zip" and gnome_extensions.zip_has_extension(path):  # zip GitHub : extension GNOME reconnue à son contenu
                _toast(tf(K + "toast_ext", path.name), t(K + "installer"), lambda: gnome_extensions.install_from(str(path), _toast))
            if path is not None:
                GLib.idle_add(self._open_download_tab, path)

    def _on_download_failed(self, download, error, *_):
        cancelled = getattr(download, "_gs_cancelled", False)
        try:
            from .embedded_browser import _WEBKIT
            cancelled = cancelled or int(getattr(error, "code", -1)) == int(_WEBKIT.DownloadError.CANCELLED_BY_USER)
        except Exception:
            journaliser_erreur()
        for attr in ("_gs_look_zip", "_gs_ext_zip"):  # fichier temporaire d'un thème/extension : jamais laissé en place après échec
            tmp = getattr(download, attr, None)
            if tmp is not None:
                Path(tmp).unlink(missing_ok=True)
                if Path(tmp).parent.name.startswith("gs_look_"):
                    Path(tmp).parent.rmdir()
        if self._end_download(download, _CANCELLED if cancelled else _FAILED):
            global_log(tf("widgets/embedded_browser_downloads.py:log:368:23", 'annulé' if cancelled else 'échoué', error))
            if not cancelled:
                _toast(t(K + "toast_echec") + " — " + str(getattr(error, "message", error)))
