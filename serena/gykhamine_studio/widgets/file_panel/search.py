"""search — barre de recherche de l'explorateur de fichiers.

Même fonctionnement que la barre du panneau de contrôle (widgets/control_panel/search.py) :
entrée de recherche + liste de résultats inline (Revealer, jamais de Popover, le focus reste dans la
recherche), insensible à la casse et aux accents, 30 résultats maximum (nom + chemin relatif),
Entrée = premier résultat, clic = aller à l'élément, Échap = fermer les résultats."""
import os, select, shutil, subprocess, unicodedata
from pathlib import Path
import gi
from ...i18n import t, tf
from ...async_utils import run_async
from ...erreurs import journaliser_erreur
from .tree_scan import IGNORED_DIRS
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

CONTENT_MAX = 200   # résultats de contenu affichés au plus ; le dépassement est dit à l'écran


SCAN_MAX = 5000   # résultats collectés avant tri (les CONTENT_MAX plus courts sont affichés)


_VARIANTES = {}   # lettre de base -> toutes ses formes accentuées (minuscules et majuscules)
for _c in list(range(0xC0, 0x250)) + list(range(0x1E00, 0x1F00)):
    _ch = chr(_c)
    _base = "".join(x for x in unicodedata.normalize("NFKD", _ch) if not unicodedata.combining(x))
    if len(_base) == 1 and _base.isalpha() and _base.isascii():
        _VARIANTES.setdefault(_base.lower(), set()).update({_ch, _ch.lower(), _ch.upper()})


def _motif_accents(text):
    """Motif grep -E : chaque lettre tapée correspond à elle-même ET à toutes ses formes accentuées (e = e é è ê ë…, é = e é è…),
    majuscules comprises ; les autres caractères sont cherchés tels quels."""
    out = []
    for ch in text:
        base = "".join(x for x in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(x))
        base = base.lower() if len(base) == 1 else ch.lower()
        if len(base) == 1 and base.isascii() and base.isalpha():
            out.append("[" + base + base.upper() + "".join(sorted(_VARIANTES.get(base, ()))) + "]")
        else:
            out.append("\\" + ch if ch in "\\.[]{}()*+?^$|" else ch)
    return "".join(out)


def _grep_contents(root, raw, show_hidden, cancelled):
    """Vraie commande `grep -rIn` (texte seulement, sans casse, accents et lettres de base trouvés ensemble). Renvoie None si grep est absent ou en échec
    (l'appelant retombe alors sur le parcours Python), sinon [(chemin, n° de ligne, extrait)]."""
    exe = shutil.which("grep")
    if not exe:
        return None
    cmd = [exe, "-rInHZ", "-i", "-E"] + [f"--exclude-dir={d}" for d in IGNORED_DIRS if "*" not in d] + ["-e", _motif_accents(raw), "--", root]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C.UTF-8"})   # UTF-8 : les classes d'accents comptent comme des caractères
    except OSError:
        journaliser_erreur()
        return None
    out, buf = [], b""
    try:
        while True:
            if cancelled():
                return out
            if not select.select([proc.stdout], [], [], 0.2)[0]:
                if proc.poll() is not None:
                    break
                continue
            chunk = os.read(proc.stdout.fileno(), 65536)
            if not chunk:
                break
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for ln in lines:
                path, sep, rest = ln.partition(b"\0")
                num, _, txt = rest.partition(b":")
                if not sep or not num.isdigit():
                    continue
                p = path.decode("utf-8", "replace")
                if not show_hidden and any(c.startswith(".") for c in os.path.relpath(p, root).split(os.sep)):
                    continue
                out.append((p, int(num), txt.decode("utf-8", "replace").strip()[:160]))
            if len(out) >= SCAN_MAX:
                break
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
    if proc.returncode not in (0, 1, -9) and not out:
        return None   # grep a échoué : repli sur le parcours Python
    return out


def scan_contents(root, query, show_hidden, cancelled, norm, raw=None):
    """[(chemin, n° de ligne, extrait)] des lignes de texte du projet contenant la recherche, les plus courtes d'abord.
    Avec grep si présent (rapide) ; sans grep : parcours Python (sans casse ni accents)."""
    res = _grep_contents(root, raw, show_hidden, cancelled) if raw else None
    if res is None:
        res = _scan_python(root, query, show_hidden, cancelled, norm)
    res.sort(key=lambda r: (len(r[2]), r[0], r[1]))
    return res


def _scan_python(root, query, show_hidden, cancelled, norm):
    """Repli sans grep : [(chemin, n° de ligne, extrait)] des lignes des fichiers texte contenant `query` (sans casse ni accents)."""
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in IGNORED_DIRS and (show_hidden or not x.startswith("."))]
        for f in files:
            if cancelled() or (f.startswith(".") and not show_hidden):
                continue
            p = os.path.join(d, f)
            try:
                with open(p, "rb") as fh:
                    if b"\0" in fh.read(4096):
                        continue   # binaire : pas de contenu texte
                with open(p, encoding="utf-8", errors="replace") as fh:
                    for n, line in enumerate(fh, 1):
                        if query in norm(line):
                            out.append((p, n, line.strip()[:160]))
                            if len(out) >= SCAN_MAX:
                                return out
            except OSError:
                journaliser_erreur()
    return out


class FileSearchMixin:
    """Méthodes de FilePanel : recherche d'un fichier ou dossier de l'arbre affiché."""

    @staticmethod
    def _fp_normalize(text):
        if not text:
            return ""
        decomposed = unicodedata.normalize("NFKD", text)
        return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()

    def build_file_search_bar(self):
        """Construit (une seule fois) la barre de recherche et son Revealer de résultats ; retourne la boîte
        de la barre, `self.file_search_revealer` est à placer juste dessous par l'appelant."""
        if getattr(self, "_file_search_bar_box", None) is not None:
            return self._file_search_bar_box
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)   # champ pleine largeur, case dessous : le champ ne se fait plus écraser
        box.set_margin_start(8); box.set_margin_end(8); box.set_margin_top(6); box.set_margin_bottom(4)

        self.file_search_entry = Gtk.SearchEntry()
        self.file_search_entry.set_placeholder_text(t("widgets/file_panel/search.py:placeholder"))
        self.file_search_entry.add_css_class("ctrl-search-entry")
        self.file_search_entry.set_hexpand(True)
        self.file_search_entry.connect("search-changed", self._on_file_search_changed)
        self.file_search_entry.connect("activate", self._on_file_search_activate)
        self.file_search_entry.connect("stop-search", lambda *_: self._hide_file_search_results())
        box.append(self.file_search_entry)
        self.file_search_content = Gtk.CheckButton(label=t("widgets/file_panel/search.py:content_mode"),
                                                   tooltip_text=t("widgets/file_panel/search.py:content_tip"))
        self.file_search_content.set_halign(Gtk.Align.START)
        self.file_search_content.connect("toggled", self._on_file_search_mode)
        box.append(self.file_search_content)

        self.file_search_listbox = Gtk.ListBox()
        self.file_search_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.file_search_listbox.add_css_class("ctrl-search-results")
        self.file_search_listbox.connect("row-activated", self._on_file_search_result_activated)
        self.file_search_listbox.set_can_focus(False)

        results_scroll = Gtk.ScrolledWindow()
        results_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        results_scroll.set_min_content_height(0)
        results_scroll.set_max_content_height(320)
        results_scroll.set_propagate_natural_height(True)
        results_scroll.set_can_focus(False)
        results_scroll.set_child(self.file_search_listbox)

        self.file_search_revealer = Gtk.Revealer()
        self.file_search_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.file_search_revealer.set_transition_duration(120)
        self.file_search_revealer.set_reveal_child(False)
        self.file_search_revealer.set_can_focus(False)
        self.file_search_revealer.set_child(results_scroll)

        self._file_search_bar_box = box
        return box

    def _hide_file_search_results(self):
        self.file_search_revealer.set_reveal_child(False)

    def _file_search_matches(self, query):
        """[(chemin complet, nom, chemin relatif)] des éléments de l'arbre affiché dont le nom contient la requête.
        Lit directement l'arbre courant : toujours à jour, rien à réindexer après un rafraîchissement."""
        root = self.project_root
        out = []
        for full_path in list(self._tree_path_map.keys()):
            name = Path(full_path).name
            if query in self._fp_normalize(name):
                try:
                    rel = str(Path(full_path).relative_to(root)) if root else full_path
                except ValueError:
                    rel = full_path
                out.append((full_path, name, rel))
        def _rang(m):
            n = self._fp_normalize(m[1])
            return (0 if n == query or os.path.splitext(n)[0] == query else 1 if n.startswith(query) else 2, len(n), m[2].lower())
        out.sort(key=_rang)   # nom exact d'abord, puis début de nom, puis contient ; à rang égal le plus court
        return out

    def _clear_search_rows(self):
        while (row := self.file_search_listbox.get_first_child()) is not None:
            self.file_search_listbox.remove(row)

    def _on_file_search_mode(self, check):
        """Case « Contenu des fichiers » : change le mode (noms / contenu) et relance la recherche en cours."""
        self.file_search_entry.set_placeholder_text(t("widgets/file_panel/search.py:" + ("placeholder_content" if check.get_active() else "placeholder")))
        self._on_file_search_changed(self.file_search_entry)

    def _search_row(self, main, sec, path):
        row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        for txt, css in ((main, None), (sec, "ctrl-search-result-section")):
            if txt:
                lbl = Gtk.Label(label=txt, xalign=0, ellipsize=3)
                if css:
                    lbl.add_css_class(css)
                row_box.append(lbl)
        row = Gtk.ListBoxRow(child=row_box, can_focus=False)
        row._target_path = path
        self.file_search_listbox.append(row)

    def _search_contents(self, query):
        """Mode contenu : lecture des fichiers hors du fil UI ; un résultat périmé (frappe suivante) est ignoré."""
        token, root, hidden = self._fcs_token, self.project_root, self.show_hidden
        raw = self.file_search_entry.get_text().strip()
        self._search_row(t("widgets/file_panel/search.py:busy"), "", None)
        self.file_search_revealer.set_reveal_child(True)
        run_async(lambda: scan_contents(root, query, hidden, lambda: token != self._fcs_token, self._fp_normalize, raw),
                  lambda res: token == self._fcs_token and self._show_contents(res),
                  lambda e: token == self._fcs_token and (self._clear_search_rows(), self._search_row(str(e), "", None)))

    def _show_contents(self, res):
        self._clear_search_rows()
        root = self.project_root
        for p, n, txt in res[:CONTENT_MAX]:
            self._search_row(os.path.relpath(p, root) if root else p, tf("widgets/file_panel/search.py:line", n, txt), p)
        if len(res) > CONTENT_MAX:
            self._search_row(tf("widgets/file_panel/search.py:limit", CONTENT_MAX), "", None)
        if not res:
            self._search_row(t("widgets/file_panel/search.py:nocontent"), "", None)
        self._fcs_first = res[0][0] if res else None

    def _on_file_search_changed(self, entry):
        query = self._fp_normalize(entry.get_text())
        self._fcs_token = getattr(self, "_fcs_token", 0) + 1   # toute recherche de contenu en cours devient périmée
        self._fcs_first = None
        self._clear_search_rows()
        if not query:
            self.file_search_revealer.set_reveal_child(False)
            return
        if self.file_search_content.get_active():
            return self._search_contents(query)
        matches = self._file_search_matches(query)
        if not matches:
            self.file_search_revealer.set_reveal_child(False)
            return
        for full_path, name, rel in matches[:30]:
            row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            main_lbl = Gtk.Label(label=name); main_lbl.set_xalign(0)
            row_box.append(main_lbl)
            if rel and rel != name:
                sec_lbl = Gtk.Label(label=rel); sec_lbl.set_xalign(0)
                sec_lbl.add_css_class("ctrl-search-result-section")
                row_box.append(sec_lbl)
            row = Gtk.ListBoxRow()
            row.set_child(row_box)
            row.set_can_focus(False)
            row._target_path = full_path
            self.file_search_listbox.append(row)
        self.file_search_revealer.set_reveal_child(True)

    def _on_file_search_activate(self, entry):
        """Touche Entrée : va directement au premier résultat."""
        query = self._fp_normalize(entry.get_text())
        if not query:
            return
        if self.file_search_content.get_active():   # mode contenu : premier fichier trouvé
            if self._fcs_first:
                self._jump_to_file(self._fcs_first)
                self._hide_file_search_results()
            return
        matches = self._file_search_matches(query)
        if matches:
            self._jump_to_file(matches[0][0])
            self._hide_file_search_results()

    def _on_file_search_result_activated(self, listbox, row):
        path = getattr(row, "_target_path", None)
        self._hide_file_search_results()
        if path is not None:
            self._jump_to_file(path)

    def _jump_to_file(self, full_path):
        """Déplie les dossiers parents, sélectionne la ligne et la centre dans l'arbre ; le focus est rendu à la
        barre de recherche pour continuer la frappe."""
        tree_iter = self._tree_path_map.get(full_path)
        if tree_iter is None:
            return
        try:
            self.stack.set_visible_child_name("files")  # l'arbre doit être affiché (pas la liste « Récents »)
            path = self.tree_store.get_path(tree_iter)
            self.tree_view.expand_to_path(path)
            self.tree_view.get_selection().select_path(path)
            self.tree_view.set_cursor(path, None, False)
            self.tree_view.scroll_to_cell(path, None, True, 0.5, 0.0)
        except Exception:
            return
        self.file_search_entry.grab_focus()
