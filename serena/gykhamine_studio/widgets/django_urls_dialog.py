"""Éditeur visuel de urls.py — Serena
==================================================
Deux niveaux d'édition, tous deux sous forme de formulaires (le client ne
touche jamais du code Python directement) :

1. « Inclusion des apps » : quelles apps sont incluses dans le urls.py
   racine (celui référencé par ROOT_URLCONF), avec leur préfixe d'URL et
   leur namespace — préremplis à partir de ce qui est déjà écrit si l'app
   a déjà été incluse par cet éditeur.

2. « Routes de l'app » (dépliable par app) : la vraie liste des chemins
   (path()) de l'app — route, vue (choisie parmi celles détectées dans
   views.py, ou personnalisée), nom — avec ajout/suppression de lignes.
   « Enregistrer » régénère les imports, app_name et urlpatterns de l'app
   (blocs marqués, idempotents ; le reste du fichier n'est jamais touché).

Toute app cochée mais sans urls.py existant se voit créer un urls.py minimal
qui utilise directement ces mêmes blocs marqués.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf, t_const
from pathlib import Path
import ast

import gi
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from .. import logic_ir
from ..config import global_log, set_margins, enable_window_controls
from ..async_utils import run_async, StaleGuard
from .django_project_utils import (
    find_settings_py, find_root_urls_py, find_local_apps, apply_block,
    parse_urlpatterns_nodes, detect_view_names, parse_root_includes,
)


def _get_literal_text(node, key) -> str:
    """Relit un argument-littéral (route ou name) d'une feuille "appel"
    SANS les guillemets Python — l'utilisateur ne doit jamais voir ni
    taper de code, juste la valeur. Le VRAI ast_node reste la source de
    vérité (logic_ir.get_call_arg) ; ceci n'est qu'une présentation."""
    raw = logic_ir.get_call_arg(node, key)
    if not raw:
        return ""
    try:
        val = ast.literal_eval(raw)
        return val if isinstance(val, str) else raw
    except Exception:
        return raw


def _set_literal_text(node, key, text: str) -> None:
    """Écrit un argument-littéral (route ou name) depuis du texte brut
    saisi par l'utilisateur — jamais un fragment de code : ``repr()``
    produit toujours une source Python valide pour logic_ir.set_call_arg,
    quels que soient les guillemets/apostrophes présents dans le texte."""
    logic_ir.set_call_arg(node, key, repr(text))

_CUSTOM = t("ui3.044")


class DjangoUrlsEditorDialog(Gtk.Window):
    """Éditeur visuel de urls.py."""

    def __init__(self, parent, project_root: Path | None, log_callback=None):
        super().__init__()
        self.set_default_size(880, 720)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/django_urls_dialog.py:r:72:37"))

        self.log = log_callback or global_log
        self.project_root = project_root

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(self.root)

        self.status = Gtk.Label(xalign=0)
        self.status.set_margin_start(12); self.status.set_margin_end(12)
        self.status.set_margin_top(10); self.status.set_margin_bottom(4)
        self.root.append(self.status)

        if not project_root:
            self.status.set_label(t("widgets/django_urls_dialog.py:61:30"))
            return

        # find_settings_py/find_root_urls_py/find_local_apps parcourent le
        # projet, et detect_view_names/parse_urlpatterns_nodes reparsent
        # chaque views.py/urls.py d'app (une passe par app, potentiellement
        # nombreuses) : tout est lancé sur un thread d'arrière-plan
        # (async_utils.run_async) pour ne jamais geler l'ouverture de la
        # fenêtre sur un gros projet Django. Le reste de l'interface n'est
        # construit qu'une fois l'analyse terminée, dans _build_body().
        self._analysis_spinner = SpinnerPct(); self._analysis_spinner.set_size_request(28, 28)
        self._analysis_spinner.set_halign(Gtk.Align.START)
        self._analysis_spinner.start()
        self.root.append(self._analysis_spinner)
        self.status.set_label(t("widgets/django_urls_dialog.py:100:31"))

        prev_guard = getattr(self, "_analysis_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # une analyse précédente encore en vol devient obsolète
        guard = StaleGuard()
        self._analysis_guard = guard

        def _work():
            return self._run_analysis(project_root)

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self._apply_analysis(result)
            self.root.remove(self._analysis_spinner)
            self._build_body()

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/django_urls_dialog.py:r:121:21", type(exc).__name__, exc))
            self.root.remove(self._analysis_spinner)
            self.status.set_label(tf("widgets/django_urls_dialog.py:123:36", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _run_analysis(self, project_root: Path) -> dict:
        """Analyse complète (lecture seule) du projet — settings.py, urls.py
        racine, apps locales, vues détectées et routes existantes de chaque
        app. Pure I/O + parsing `ast`, aucun appel GTK : conçu pour tourner
        sur le thread d'arrière-plan lancé par __init__ (voir run_async
        ci-dessus)."""
        settings_path = find_settings_py(project_root)
        urls_path = find_root_urls_py(project_root, settings_path)
        apps = find_local_apps(project_root)
        existing_includes = parse_root_includes(urls_path)
        app_extra: dict[str, dict] = {}
        for app in apps:
            detected_views = detect_view_names(app["path"])
            existing_nodes, tail_extra = (
                parse_urlpatterns_nodes(app["path"] / "urls.py") if app["has_urls"] else ([], "")
            )
            # Si le fichier a déjà un urlpatterns mais que le parsing n'a
            # rien pu en tirer (ni littéral de liste, ni chaîne de
            # concaténations simples — voir parse_urlpatterns_nodes),
            # c'est une forme non reconnue par cet éditeur : signalé à
            # l'app_entry ci-dessous ("unparsed") pour ne jamais proposer
            # une ligne factice ni permettre un "Enregistrer" destructeur
            # sur ce bloc (§mandat « jamais une valeur inventée »).
            unparsed = False
            if app["has_urls"] and not existing_nodes:
                try:
                    raw = (app["path"] / "urls.py").read_text(encoding="utf-8", errors="replace")
                    unparsed = "urlpatterns" in raw
                except OSError:
                    signaler_erreur()
            app_extra[app["name"]] = {
                "detected_views": detected_views, "existing_nodes": existing_nodes,
                "tail_extra": tail_extra, "unparsed": unparsed,
            }
        return {
            "settings_path": settings_path, "urls_path": urls_path, "apps": apps,
            "existing_includes": existing_includes, "app_extra": app_extra,
        }

    def _apply_analysis(self, result: dict):
        """Affecte le résultat de _run_analysis() aux attributs d'instance —
        appelé uniquement depuis le thread GTK principal (on_done)."""
        self.settings_path = result["settings_path"]
        self.urls_path = result["urls_path"]
        self.apps = result["apps"]
        self._existing_includes = result["existing_includes"]
        self._app_extra = result["app_extra"]

    def _build_body(self):
        """Construit le reste de l'interface (liste des apps, routes,
        boutons) une fois l'analyse terminée — déjà sur le thread GTK
        principal (appelé depuis on_done)."""
        root = self.root
        status = self.status

        if not self.urls_path:
            status.set_label(t("widgets/django_urls_dialog.py:65:30"))
            return
        status.set_label(tf("widgets/django_urls_dialog.py:69:27", self.urls_path, len(self.apps)))

        scroller = Gtk.ScrolledWindow(); scroller.set_vexpand(True)
        root.append(scroller)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(content, 12)
        scroller.set_child(content)

        content.append(Gtk.Label(
            label=t("widgets/django_urls_dialog.py:78:19"),
            xalign=0, css_classes=["control-section-title"]))

        self._app_rows: dict[str, dict] = {}
        if not self.apps:
            content.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:83:44"), xalign=0))
        for app in self.apps:
            self._build_app_block(content, app)

        btn_row = Gtk.Box(spacing=8)
        set_margins(btn_row, 12)
        btn_apply_all = Gtk.Button(icon_name="emblem-ok-symbolic")
        btn_apply_all.set_tooltip_text(t("widgets/django_urls_dialog.py:89:42"))
        btn_apply_all.add_css_class("suggested-action")
        btn_apply_all.connect("clicked", self._on_apply_all)
        btn_row.append(btn_apply_all)
        root.append(btn_row)

        self.status_line = Gtk.Label(label="", xalign=0)
        self.status_line.set_margin_start(12); self.status_line.set_margin_bottom(10)
        root.append(self.status_line)

    # ── Construction d'un bloc « app » (inclusion + routes) ─────────────────

    def _build_app_block(self, content: Gtk.Box, app: dict):
        name = app["name"]
        existing = self._existing_includes.get(name)

        frame = Gtk.Frame()
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(outer, 8)
        frame.set_child(outer)
        content.append(frame)

        # -- Ligne d'inclusion --------------------------------------------------
        inc_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        outer.append(inc_row)

        sw = Gtk.Switch(active=(existing is not None) or True)
        sw.set_valign(Gtk.Align.CENTER)
        inc_row.append(sw)

        lbl = Gtk.Label(label=name, xalign=0)
        lbl.set_size_request(140, -1)
        inc_row.append(lbl)

        has_urls_lbl = Gtk.Label(label=t("widgets/django_urls_dialog.py:123:40") if app["has_urls"] else t("widgets/django_urls_dialog.py:g:240:105"))
        has_urls_lbl.add_css_class("dim-label")
        inc_row.append(has_urls_lbl)

        inc_row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:127:40")))
        prefix_entry = Gtk.Entry(text=(existing["prefix"] if existing else f"{name}/"))
        prefix_entry.set_hexpand(True)
        inc_row.append(prefix_entry)

        ns_entry = Gtk.Entry(text=(existing["namespace"] if existing else name))
        ns_entry.set_tooltip_text(t("widgets/django_urls_dialog.py:133:35"))
        inc_row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:134:40")))
        inc_row.append(ns_entry)

        # -- Routes (dépliable) --------------------------------------------------
        expander = Gtk.Expander(label=tf("widgets/django_urls_dialog.py:139:40", name))
        outer.append(expander)
        routes_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(routes_box, 8)
        expander.set_child(routes_box)

        extra = self._app_extra.get(name, {})
        detected_views = extra.get("detected_views", [])
        tail_extra = extra.get("tail_extra", "")
        unparsed = extra.get("unparsed", False)
        if detected_views:
            hint = Gtk.Label(
                label=t("widgets/django_urls_dialog.py:147:23") + ", ".join(v.replace("views.", "") for v in detected_views),
                xalign=0, wrap=True)
            hint.add_css_class("dim-label")
            routes_box.append(hint)
        else:
            routes_box.append(Gtk.Label(
                label=t("widgets/django_urls_dialog.py:153:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
        if tail_extra:
            # urlpatterns = [...] + tail_extra (ex. + urlpatterns_paiement +
            # urlpatterns_wallet + urlpatterns_blockchain dans engine/urls.py
            # d'agentgy) : la concaténation est conservée telle quelle par
            # _build_app_urls_body, jamais aplatie ni perdue — signalé ici
            # pour que ce ne soit pas une surprise au moment d'Enregistrer.
            routes_box.append(Gtk.Label(
                label=tf("widgets/django_urls_dialog.py:g:282:22", tail_extra),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        rows_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        routes_box.append(rows_list)

        app_entry = {
            "app": app, "switch": sw, "prefix": prefix_entry, "namespace": ns_entry,
            "detected_views": detected_views, "rows_list": rows_list, "route_rows": [],
            "tail_extra": tail_extra,
        }
        self._app_rows[name] = app_entry

        existing_nodes = extra.get("existing_nodes", [])
        if unparsed:
            # urls.py existant avec un vrai urlpatterns, mais dans une forme
            # que cet éditeur ne sait pas décomposer route par route (ni un
            # littéral de liste, ni une simple chaîne de concaténations) :
            # §mandat « jamais une valeur inventée » — pas de ligne factice
            # ci-dessous, et "Enregistrer"/"Ajouter" désactivés pour ce
            # bloc plus bas pour ne jamais écraser des routes qu'on n'a pas
            # pu relire.
            routes_box.append(Gtk.Label(
                label=t("widgets/django_urls_dialog.py:g:305:22"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
        else:
            if not existing_nodes:
                existing_nodes = [logic_ir.new_call_leaf("path", args=[repr(""), "views.TODO"])]
            for node in existing_nodes:
                self._add_route_row(app_entry, node)

        btns = Gtk.Box(spacing=8)
        btn_add = Gtk.Button(icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_urls_dialog.py:172:36"))
        btn_add.connect("clicked", lambda *_: self._add_route_row(app_entry))
        btn_add.set_sensitive(not unparsed)
        btns.append(btn_add)
        btn_save = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=tf("widgets/django_urls_dialog.py:176:38", name))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", lambda *_: self._save_app_routes(app_entry))
        btn_save.set_sensitive(not unparsed)
        btns.append(btn_save)
        routes_box.append(btns)

        app_entry["own_status"] = Gtk.Label(label="", xalign=0)
        routes_box.append(app_entry["own_status"])

    def _add_route_row(self, app_entry: dict, node=None):
        """Une ligne = une feuille logic_ir réelle (ast.Call `path(...)`) —
        jamais un dict de valeurs reconstruites au moment d'Enregistrer.
        Chaque champ édite directement CET ast_node via
        logic_ir.set_call_arg, exactement comme LogicEditorLevel._on_leaf_
        edited le fait pour une instruction du corps de fonction (§mandat
        « projection exacte de l'éditeur de bloc » : même décomposition,
        même façon de modifier — seule différence, des champs de
        formulaire dédiés route/vue/nom au lieu d'un texte Python libre)."""
        node = node or logic_ir.new_call_leaf("path", args=[repr(""), "views.TODO"])
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        route_entry = Gtk.Entry(text=_get_literal_text(node, 0))
        route_entry.set_placeholder_text(t("widgets/django_urls_dialog.py:189:42"))
        route_entry.set_hexpand(True)
        route_entry.connect("changed", lambda w, n=node: _set_literal_text(n, 0, w.get_text().strip()))
        row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:191:36")))
        row.append(route_entry)

        current_view = logic_ir.get_call_arg(node, 1)
        options = app_entry["detected_views"] + [_CUSTOM]
        dd = Gtk.DropDown.new_from_strings(options[:-1] + [t_const(_CUSTOM, "widgets/django_urls_dialog.py")])
        selected_idx = len(options) - 1  # défaut : Personnalisé…
        if current_view in app_entry["detected_views"]:
            selected_idx = app_entry["detected_views"].index(current_view)
        dd.set_selected(selected_idx)
        row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:200:36")))
        row.append(dd)

        custom_entry = Gtk.Entry(text=(current_view if selected_idx == len(options) - 1 else ""))
        custom_entry.set_placeholder_text(t("widgets/django_urls_dialog.py:204:43"))
        custom_entry.set_hexpand(True)
        custom_entry.set_visible(selected_idx == len(options) - 1)

        def _apply_view(n=node):
            options_count = len(dd.get_model())
            text = (custom_entry.get_text().strip() if dd.get_selected() == options_count - 1
                    else dd.get_model().get_string(dd.get_selected()))
            if text:
                logic_ir.set_call_arg(n, 1, text)

        dd.connect("notify::selected", lambda w, *_: (custom_entry.set_visible(w.get_selected() == len(options) - 1), _apply_view()))
        custom_entry.connect("changed", lambda *_: _apply_view())
        row.append(custom_entry)

        btn_open_view = Gtk.Button(icon_name="insert-link-symbolic")
        btn_open_view.set_tooltip_text(
            t("widgets/django_urls_dialog.py:333:12"))

        def _open_view(*_a, n=node, app=app_entry):
            target = logic_ir.get_call_arg(n, 1) or ""
            if not target:
                return
            from .django_views_builder_dialog import open_and_select_view
            open_and_select_view(self, self.project_root, self.log, target, app_hint=app["name"])

        btn_open_view.connect("clicked", _open_view)
        row.append(btn_open_view)

        name_entry = Gtk.Entry(text=_get_literal_text(node, "name"))
        name_entry.set_placeholder_text(t("widgets/django_urls_dialog.py:211:41"))
        name_entry.connect("changed", lambda w, n=node: _set_literal_text(n, "name", w.get_text().strip()))
        row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:212:36")))
        row.append(name_entry)

        btn_del = Gtk.Button(icon_name="user-trash-symbolic")
        btn_del.set_tooltip_text(t("widgets/django_urls_dialog.py:216:34"))
        row.append(btn_del)

        route_entry_dict = {"widget": row, "node": node}

        def _remove(*_):
            app_entry["route_rows"].remove(route_entry_dict)
            app_entry["rows_list"].remove(row)

        btn_del.connect("clicked", _remove)

        app_entry["route_rows"].append(route_entry_dict)
        app_entry["rows_list"].append(row)

    # ── Génération / écriture ────────────────────────────────────────────────
    # Régénération via logic_ir.render_list_body — jamais un f-string
    # reconstruit à la main : chaque route reste le VRAI ast.Call édité en
    # place ci-dessus, du chargement à l'écriture (§mandat § alignement
    # bloc/no-code).

    def _build_app_urls_body(self, app_entry: dict) -> tuple[str, str, str] | None:
        """Retourne (imports, app_name, urlpatterns) ou None si aucune route valide."""
        kept = []
        for r in app_entry["route_rows"]:
            node = r["node"]
            route = logic_ir.get_call_arg(node, 0)
            view = logic_ir.get_call_arg(node, 1)
            if not _get_literal_text(node, 0) and not view.strip('"\''):
                continue  # ligne totalement vide, ignorée (même règle qu'avant)
            kept.append(node)
        if not kept:
            return None
        imports = "from django.urls import path\nfrom . import views"
        namespace = app_entry["namespace"].get_text().strip() or app_entry["app"]["name"]
        app_name_block = f'app_name = "{namespace}"'
        urlpatterns_block = "urlpatterns = [\n" + logic_ir.render_list_body(kept) + "\n]"
        tail_extra = app_entry.get("tail_extra", "")
        if tail_extra:
            # Concaténation existante (ex. + urlpatterns_paiement + ...)
            # jamais aplatie dans le littéral ci-dessus : réinjectée telle
            # quelle, à l'identique de ce qui a été relu par
            # parse_urlpatterns_nodes (voir django_project_utils.py).
            urlpatterns_block += " + " + tail_extra
        return imports, app_name_block, urlpatterns_block

    def _save_app_routes(self, app_entry: dict):
        app = app_entry["app"]
        urls_file = app["path"] / "urls.py"
        try:
            built = self._build_app_urls_body(app_entry)
            if built is None:
                app_entry["own_status"].set_label(t("widgets/django_urls_dialog.py:269:51"))
                return
            imports, app_name_block, urlpatterns_block = built
            if not urls_file.is_file():
                urls_file.parent.mkdir(parents=True, exist_ok=True)
                urls_file.write_text(
                    f'"""urls.py de l\'app « {app["name"]} » — géré par Serena."""\n',
                    encoding="utf-8",
                )
                app["has_urls"] = True
            apply_block(urls_file, "URLS_IMPORTS", imports)
            apply_block(urls_file, "URLS_APPNAME", app_name_block)
            apply_block(urls_file, "URLS_PATTERNS", urlpatterns_block)
            app_entry["own_status"].set_label(tf("widgets/django_urls_dialog.py:283:48", urls_file.name, len(app_entry['route_rows'])))
            self.log(tf("widgets/django_urls_dialog.py:r:460:21", app['name'], urls_file))
        except Exception as e:
            app_entry["own_status"].set_label(tf("widgets/django_urls_dialog.py:286:48", e))
            self.log(tf("widgets/django_urls_dialog.py:r:463:21", app['name'], type(e).__name__, e))

    def _on_apply_all(self, *_):
        if not self.urls_path:
            return
        included = [e for e in self._app_rows.values() if e["switch"].get_active()]
        try:
            for entry in included:
                app = entry["app"]
                if not app["has_urls"] and not (app["path"] / "urls.py").is_file():
                    self._create_minimal_urls_py(app["path"], entry["namespace"].get_text().strip() or app["name"])

            body_lines = ["from django.urls import path, include", ""]
            body_lines.append("urlpatterns += [")
            for entry in included:
                app = entry["app"]
                prefix = entry["prefix"].get_text().strip()
                ns = entry["namespace"].get_text().strip() or app["name"]
                body_lines.append(
                    f'    path("{prefix}", include(("{app["name"]}.urls", "{app["name"]}"), namespace="{ns}")),'
                )
            body_lines.append("]")
            body = t("widgets/django_urls_dialog.py:436:20").join(body_lines)

            existing = self.urls_path.read_text(encoding="utf-8") if self.urls_path.is_file() else ""
            if "urlpatterns" not in existing:
                body = t("widgets/django_urls_dialog.py:440:24") + body

            apply_block(self.urls_path, "URLS_INCLUDES", body)

            # Puis les routes de chaque app cochée (formulaires du bas).
            n_routes_apps = 0
            for entry in included:
                if self._build_app_urls_body(entry) is not None:
                    self._save_app_routes(entry)
                    n_routes_apps += 1

            self.status_line.set_label(
                tf("widgets/django_urls_dialog.py:g:501:16", len(included), n_routes_apps)
            )
            self.log(tf("widgets/django_urls_dialog.py:r:503:21", self.urls_path))
        except Exception as e:
            self.status_line.set_label(tf("widgets/django_urls_dialog.py:330:41", e))
            self.log(tf("widgets/django_urls_dialog.py:r:506:21", type(e).__name__, e))

    def _create_minimal_urls_py(self, app_dir: Path, namespace: str):
        urls_file = app_dir / "urls.py"
        if urls_file.is_file():
            return
        urls_file.write_text(
            f'"""urls.py minimal généré par Serena pour l\'app « {app_dir.name} »."""\n'
            "from django.urls import path\n"
            "from . import views\n\n"
            f'app_name = "{namespace}"\n\n'
            "urlpatterns = [\n"
            "    # path(\"\", views.index, name=\"index\"),\n"
            "]\n",
            encoding="utf-8",
        )
