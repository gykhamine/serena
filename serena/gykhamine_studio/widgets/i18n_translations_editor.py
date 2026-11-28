"""i18n_translations_editor.py — Éditeur graphique no-code des traductions
(i18n_defaults/fr.json et en.json), dans la même famille que les boutons
de maintenance sudoers/polkit/SELinux (app/workspace.py) : un bouton dédié
ouvrant DIRECTEMENT les deux fichiers système du projet, sans jamais taper
de code ni de JSON à la main.

Principe : chaque clé JSON est un repère "fichier.py:ligne:colonne" généré
par i18n_extract.py (voir i18n.py) — la modifier casserait le lien avec
l'emplacement du texte dans le code source. Les clés sont donc affichées
en LECTURE SEULE (aucun ajout/suppression/renommage possible ici : la
liste des clés ne bouge que via i18n_extract.py, un passage séparé sur le
code) ; seules les VALEURS (le texte affiché à l'écran, une par langue)
sont éditables, dans un simple formulaire ligne par ligne — jamais de
texte JSON brut à retaper.

Les deux fichiers partagent exactement le même jeu de clés (i18n.py :
« les clés ne changent jamais ») ; l'éditeur les affiche donc côte à côte,
une ligne par clé, avec une case Français et une case English.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf

import json
import threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import global_log, set_margins, enable_window_controls
from .. import i18n


_PAGE = 100   # lignes réellement construites à la fois : 7000+ clés × 2 champs = des dizaines de milliers de widgets (ouverture longue, interface lente après fermeture)


class I18nTranslationsEditorDialog(Gtk.Window):
    """Formulaire no-code clé (lecture seule) / valeur fr / valeur en.

    `on_saved_cb` (optionnel) est rappelé après un enregistrement réussi,
    pour laisser l'appelant proposer par exemple de reconstruire
    l'interface (même mécanisme que LanguageDialog._rebuild_ui)."""

    def __init__(self, parent=None, toast_cb=None, on_saved_cb=None):
        super().__init__()
        # Fenêtre INDÉPENDANTE : exemptée du canal stack (config._should_use_stack). Sinon son
        # contenu (des milliers de widgets) était greffé dans l'interface principale, qui le
        # redessinait au moindre survol, y compris après la fermeture.
        self._gy_stack_exempt = True
        self.set_default_size(1150, 760)
        self.set_modal(False)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "🌐 Traductions — fr.json / en.json")

        self._toast = toast_cb or (lambda _m: None)
        self._on_saved_cb = on_saved_cb
        self._fr_path = i18n.LANGUES_DIR / "fr.json"
        self._en_path = i18n.LANGUES_DIR / "en.json"

        # une entrée par clé : {key: {"fr":…, "en":… (valeurs en cours), "fr_orig":…, "en_orig":…, "blob":…}}
        # — les widgets ne sont construits que pour les _shown premières lignes affichées (voir _render)
        self._data: dict[str, dict] = {}
        self._shown = _PAGE
        self._more_row = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        root.append(self._build_toolbar())
        root.append(Gtk.Separator())
        root.append(self._build_header())

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        self._list = Gtk.ListBox()
        self._list.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll.set_child(self._list)
        root.append(scroll)

        self._closed = False
        self.connect("close-request", self._on_close_request)
        self._load_async()

    def _on_close_request(self, *_):
        # libère tout : valeurs en mémoire et widgets de la liste
        self._closed = True
        try:
            self._list.remove_all()
        except Exception:
            signaler_erreur()
        self._data.clear()
        self._more_row = None
        return False

    def _load_async(self):
        """Lit fr.json / en.json hors du thread GTK, puis construit la liste."""
        def _work():
            fr = self._read_json(self._fr_path)
            en = self._read_json(self._en_path)
            GLib.idle_add(self._apply_loaded, fr, en)
        threading.Thread(target=_work, daemon=True).start()

    def _apply_loaded(self, fr: dict, en: dict):
        if not self._closed:
            self._load_from_disk(fr, en)
        return False

    # ════════════════════════════════════════════════════════════════
    # Barre d'outils : recherche + compteur + recharger + enregistrer
    # ════════════════════════════════════════════════════════════════

    def _build_toolbar(self) -> Gtk.Box:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(bar, 10)

        self._search = Gtk.SearchEntry(placeholder_text=t("widgets/i18n_translations_editor.py:83:57"))
        self._search.set_hexpand(True)
        self._search.connect("search-changed", self._on_search_changed)
        bar.append(self._search)

        self._counter = Gtk.Label(css_classes=["dim-label"])
        bar.append(self._counter)

        btn_reload = Gtk.Button(icon_name="view-refresh-symbolic",
                                 tooltip_text=t("widgets/i18n_translations_editor.py:92:47"))
        btn_reload.connect("clicked", self._on_reload_clicked)
        bar.append(btn_reload)

        self._save_btn = Gtk.Button(icon_name="document-save-symbolic",
                                     css_classes=["suggested-action"],
                                     tooltip_text=t("widgets/i18n_translations_editor.py:98:51"))
        self._save_btn.connect("clicked", self._on_save_clicked)
        bar.append(self._save_btn)

        btn_export = Gtk.Button(icon_name="document-export-symbolic",
                                 tooltip_text=t("widgets/i18n_translations_editor.py:103:47"))
        btn_export.connect("clicked", self._on_export_language_clicked)
        bar.append(btn_export)

        return bar

    def _build_header(self) -> Gtk.Box:
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, css_classes=["dim-label"])
        set_margins(head, 6)
        lbl_key = Gtk.Label(label=t("widgets/i18n_translations_editor.py:112:35"), xalign=0, width_chars=42)
        lbl_fr = Gtk.Label(label=t("widgets/i18n_translations_editor.py:113:34"), xalign=0, hexpand=True)
        lbl_en = Gtk.Label(label=t("widgets/i18n_translations_editor.py:114:34"), xalign=0, hexpand=True)
        head.append(lbl_key)
        head.append(lbl_fr)
        head.append(lbl_en)
        return head

    # ════════════════════════════════════════════════════════════════
    # Chargement / construction des lignes
    # ════════════════════════════════════════════════════════════════

    def _read_json(self, path: Path) -> dict:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            global_log(tf("widgets/i18n_translations_editor.py:log:165:23", path, type(e).__name__, e))
            return {}

    def _load_from_disk(self, fr: dict | None = None, en: dict | None = None):
        if fr is None or en is None:
            fr = self._read_json(self._fr_path)
            en = self._read_json(self._en_path)
        # fr.json = source de vérité pour l'ordre et le jeu de clés (i18n.py) ;
        # une clé présente uniquement dans en.json (traduction orpheline,
        # jamais censée arriver) est ajoutée à la suite pour ne rien perdre.
        keys = list(fr.keys()) + [k for k in en.keys() if k not in fr]

        # repartir de zéro (utile pour le bouton Recharger)
        self._data.clear()
        for key in keys:
            f, e = fr.get(key, ""), en.get(key, "")
            # texte de recherche pré-calculé une fois (clé + valeurs d'origine) —
            # une recherche filtre "ce que contient le fichier", pas la saisie en cours.
            self._data[key] = {"fr_orig": f, "en_orig": e, "fr": f, "en": e,
                               "blob": f"{key} {f} {e}".lower()}
        self._shown = _PAGE
        self._render()

    def _matching_keys(self) -> list:
        needle = self._search.get_text().strip().lower()
        return [k for k, d in self._data.items() if not needle or needle in d["blob"]]

    def _on_search_changed(self, *_):
        self._shown = _PAGE
        self._render()

    def _render(self):
        keys = self._matching_keys()
        self._list.remove_all()
        self._more_row = None
        for key in keys[:self._shown]:
            self._add_row(key)
        self._append_more_row(len(keys) - self._shown)
        self._update_counter(len(keys))

    def _append_more_row(self, rest: int):
        if rest <= 0:
            return
        btn = Gtk.Button(label=f"+{min(_PAGE, rest)}  ({rest})")
        btn.connect("clicked", self._on_more_clicked)
        self._more_row = Gtk.ListBoxRow(selectable=False, activatable=False, child=btn)
        self._list.append(self._more_row)

    def _on_more_clicked(self, *_):
        keys = self._matching_keys()
        start = self._shown
        self._shown += _PAGE
        if self._more_row is not None:
            self._list.remove(self._more_row)
            self._more_row = None
        for key in keys[start:self._shown]:
            self._add_row(key)
        self._append_more_row(len(keys) - self._shown)

    def _add_row(self, key: str):
        d = self._data[key]
        row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        set_margins(row_box, 4)

        key_lbl = Gtk.Label(label=key, xalign=0, width_chars=42, max_width_chars=42,
                             ellipsize=3, css_classes=["dim-label", "monospace"],
                             tooltip_text=key, selectable=True)
        row_box.append(key_lbl)

        fr_entry = Gtk.Entry(text=d["fr"], hexpand=True, placeholder_text=t("widgets/i18n_translations_editor.py:157:74"))
        en_entry = Gtk.Entry(text=d["en"], hexpand=True, placeholder_text=t("widgets/i18n_translations_editor.py:158:74"))
        fr_entry.connect("changed", self._on_value_changed, key, "fr")
        en_entry.connect("changed", self._on_value_changed, key, "en")
        row_box.append(fr_entry)
        row_box.append(en_entry)
        if d["fr"] != d["fr_orig"] or d["en"] != d["en_orig"]:
            row_box.add_css_class("warning")

        self._list.append(Gtk.ListBoxRow(selectable=False, child=row_box))

    # ════════════════════════════════════════════════
    # Compteur / marquage "modifié"
    # ════════════════════════════════════════════════

    def _update_counter(self, shown: int | None = None):
        total = len(self._data)
        needle = self._search.get_text().strip().lower()
        if needle:
            if shown is None:
                shown = len(self._matching_keys())
            self._counter.set_label(tf("widgets/i18n_translations_editor.py:192:38", shown, total))
        else:
            self._counter.set_label(tf("widgets/i18n_translations_editor.py:194:38", total))

    def _on_value_changed(self, entry: Gtk.Entry, key: str, side: str):
        d = self._data.get(key)
        if not d:
            return
        d[side] = entry.get_text()
        changed = (d["fr"] != d["fr_orig"] or d["en"] != d["en_orig"])
        css = entry.get_parent()  # row_box — on marque toute la ligne
        if css is not None:
            (css.add_css_class if changed else css.remove_css_class)("warning")

    # ════════════════════════════════════════════════════════════════
    # Recharger / Enregistrer
    # ════════════════════════════════════════════════════════════════

    def _has_unsaved_changes(self) -> bool:
        return any(d["fr"] != d["fr_orig"] or d["en"] != d["en_orig"]
                   for d in self._data.values())

    def _on_reload_clicked(self, *_):
        if not self._has_unsaved_changes():
            self._load_from_disk()
            self._toast(t("widgets/i18n_translations_editor.py:218:25"))
            return
        dlg = Adw.MessageDialog(
            transient_for=self, heading=t("widgets/i18n_translations_editor.py:221:41"),
            body=t("widgets/i18n_translations_editor.py:223:17"))
        dlg.add_response("cancel", t("widgets/i18n_translations_editor.py:g:224:35"))
        dlg.add_response("discard", t("widgets/i18n_translations_editor.py:g:225:36"))
        dlg.set_response_appearance("discard", Adw.ResponseAppearance.DESTRUCTIVE)
        def _cb(_d, resp):
            if resp == "discard":
                self._load_from_disk()
                self._toast(t("widgets/i18n_translations_editor.py:230:29"))
        dlg.connect("response", _cb)
        dlg.present()

    def _on_save_clicked(self, *_):
        fr_out = {}
        en_out = {}
        for key, d in self._data.items():
            fr_out[key] = d["fr"]
            en_out[key] = d["en"]
        try:
            self._fr_path.write_text(
                json.dumps(fr_out, ensure_ascii=False, indent=2), encoding="utf-8")
            self._en_path.write_text(
                json.dumps(en_out, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            global_log(tf("widgets/i18n_translations_editor.py:log:307:23", type(e).__name__, e))
            self._toast(tf("widgets/i18n_translations_editor.py:248:26", e))
            return

        # recharge le(s) catalogue(s) en mémoire (fr.json = filet de secours
        # toujours actif, voir i18n.py) pour que la prochaine reconstruction
        # de l'interface (LanguageDialog._rebuild_ui) reflète les nouveaux
        # textes sans redémarrer l'application.
        i18n.init_default_catalog()
        i18n.load_language(i18n.current_language())

        for d in self._data.values():
            d["fr_orig"] = d["fr"]
            d["en_orig"] = d["en"]
        self._render()

        self._toast(t("widgets/i18n_translations_editor.py:264:21"))
        global_log(tf("widgets/i18n_translations_editor.py:log:324:19", len(fr_out), self._fr_path, self._en_path))
        if self._on_saved_cb:
            self._on_saved_cb()

    # ════════════════════════════════════════════════════════════════
    # Exporter comme nouvelle langue (nouveau fichier i18n_defaults/<code>.json)
    # ════════════════════════════════════════════════════════════════

    def _on_export_language_clicked(self, *_):
        """Ouvre un petit formulaire (code de langue + langue de départ à
        copier) puis écrit DIRECTEMENT i18n_defaults/<code>.json — un point
        de départ pour une nouvelle traduction, avec exactement le même jeu
        de clés (lecture seule, comme partout dans cet éditeur) que fr/en.
        Le nouveau fichier apparaît aussitôt dans le sélecteur de langue
        (widgets/language_dialog.py scanne i18n_defaults/ à chaque ouverture),
        sans rien changer au code."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 4)

        row_code = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row_code.append(Gtk.Label(label=t("widgets/i18n_translations_editor.py:285:41"), xalign=0))
        entry_code = Gtk.Entry(placeholder_text=t("widgets/i18n_translations_editor.py:286:49"), hexpand=True)
        row_code.append(entry_code)
        box.append(row_code)

        row_src = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row_src.append(Gtk.Label(label=t("widgets/i18n_translations_editor.py:291:40"), xalign=0))
        dd_source = Gtk.DropDown.new_from_strings(["Français", "English"])
        row_src.append(dd_source)
        box.append(row_src)

        box.append(Gtk.Label(
            label=t("widgets/i18n_translations_editor.py:298:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        dlg = Adw.MessageDialog(transient_for=self, heading=t("widgets/i18n_translations_editor.py:302:61"))
        dlg.set_extra_child(box)
        dlg.add_response("cancel", t("widgets/i18n_translations_editor.py:g:302:35"))
        dlg.add_response("create", t("widgets/i18n_translations_editor.py:g:303:35"))
        dlg.set_response_appearance("create", Adw.ResponseAppearance.SUGGESTED)
        dlg.set_default_response("create")

        def _on_response(_d, resp):
            if resp != "create":
                return
            code = entry_code.get_text().strip().lower()
            if not code or not all(c.isalnum() or c == "-" for c in code):
                self._toast(t("widgets/i18n_translations_editor.py:314:29"))
                return
            source_key = "fr" if dd_source.get_selected() == 0 else "en"
            target = i18n.LANGUES_DIR / f"{code}.json"
            if target.exists():
                self._confirm_overwrite_export(target, code, source_key)
            else:
                self._write_new_language(target, code, source_key)

        dlg.connect("response", _on_response)
        dlg.present()

    def _confirm_overwrite_export(self, target: Path, code: str, source_key: str):
        dlg = Adw.MessageDialog(
            transient_for=self, heading=t("widgets/i18n_translations_editor.py:328:41"),
            body=tf("widgets/i18n_translations_editor.py:330:19", code))
        dlg.add_response("cancel", t("widgets/i18n_translations_editor.py:g:328:35"))
        dlg.add_response("overwrite", "Remplacer")
        dlg.set_response_appearance("overwrite", Adw.ResponseAppearance.DESTRUCTIVE)
        def _cb(_d, resp):
            if resp == "overwrite":
                self._write_new_language(target, code, source_key)
        dlg.connect("response", _cb)
        dlg.present()

    def _write_new_language(self, target: Path, code: str, source_key: str):
        out = {key: d[source_key] for key, d in self._data.items()}
        try:
            target.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            global_log(tf("widgets/i18n_translations_editor.py:log:401:23", code, target, type(e).__name__, e))
            self._toast(tf("widgets/i18n_translations_editor.py:346:26", e))
            return
        source_label = t("widgets/i18n_translations_editor.py:r:345:23") if source_key == "fr" else "English"
        self._toast(tf("widgets/i18n_translations_editor.py:349:22", code, len(out), source_label))
        global_log(tf("widgets/i18n_translations_editor.py:log:406:19", target, len(out), source_label))
