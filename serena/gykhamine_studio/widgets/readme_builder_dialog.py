"""Constructeur Low-Code README — Serena
===========================================================
Même patron exact que widgets/css_builder_dialog.py et
widgets/js_builder_dialog.py (§4 : ne jamais dupliquer un composant —
mêmes helpers set_margins/enable_window_controls, même chaîne
SCAN → VISUALIZE/EDIT → GENERATE REAL CODE) :

- SCAN     : parse_readme() ci-dessous — découpe un README.md existant
  en (titre H1, intro, sections ## ...) ; squelette par défaut si le
  fichier n'existe pas encore.
- VISUALIZE/EDIT : liste de sections à gauche (➕/🗑/▲/▼), formulaire
  titre + corps à droite, no-code — jamais besoin d'écrire soi-même la
  syntaxe Markdown des titres.
- GENERATE REAL CODE : render_readme() assemble le Markdown final et
  l'écrit dans README.md (backup .bak, écriture additive : jamais de
  perte du contenu si l'utilisateur annule en cours de route).

Aperçu : le panneau de droite (bas) utilise widgets/markdown_preview.py
MarkdownPreviewView — EXACTEMENT le même widget que celui qui affiche un
README dans l'onglet Aperçu du panneau de fichiers (§56 : ne jamais
dupliquer un moteur de rendu) — pour garantir que le Markdown généré ici
s'affiche bien comme l'attend le lecteur de README de l'application.
"""
from __future__ import annotations
from ..i18n import t, tf, t_const
from ..popover_borne import borner_popover
from ..autoclose import installer as _installer_autoclose
from ..ui_icons import tab_label_box
from pathlib import Path
import re

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..config import global_log, set_margins, enable_window_controls
from ..ui_icons import glyph_button
from ..async_utils import run_async, StaleGuard
from .markdown_preview import MarkdownPreviewView
from .use_dialog import open_explain_dialog
from .nocode.node_row import build_node_row

_README_TAB_ICONS = {"📁 Liste": "view-list-symbolic", "📝 Texte": "text-editor-symbolic",
                     "🧩 Insertion": "list-add-symbolic", "⚙ Section": "preferences-system-symbolic"}


def _readme_tab_icon(label):
    """Icône symbolique du sous-onglet de l'onglet Sections (l'emoji du libellé n'est jamais affiché)."""
    return _README_TAB_ICONS.get(label, "text-x-generic-symbolic")


# ── modèle de données ───────────────────────────────────────────────────────
# Une section est un simple dict {"title": str|None, "body": str}.
# title=None ⇒ section « Introduction » (texte affiché juste sous le titre
# H1, avant toute section ##) — toujours présente, jamais supprimable.

_DEFAULT_SECTIONS = [
    {"title": None, "body": t("ui3.058")},
    {"title": "Installation", "body": "```bash\n# Étapes d'installation\n```"},
    {"title": "Utilisation", "body": "Expliquez ici comment utiliser le projet."},
    {"title": "Licence", "body": t("ui3.059")},
]


def _default_sections() -> list:
    """Sections par défaut, traduites À L'USAGE (la table _DEFAULT_SECTIONS reste en français : évaluée avant le choix de la langue)."""
    return [{"title": (t_const(s["title"], "widgets/readme_builder_dialog.py") if s["title"] else None), "body": t_const(s["body"], "widgets/readme_builder_dialog.py")}
            for s in _DEFAULT_SECTIONS]

_H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_H2_SPLIT_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


def parse_readme(text: str, default_title: str) -> tuple[str, list[dict]]:
    """Découpe un README.md existant en (titre, sections). Ne devine rien
    au-delà de la syntaxe Markdown standard (# titre, ## sections) — un
    README qui n'a pas encore ce format est simplement chargé comme une
    unique section « Introduction », rien n'est perdu ni réinterprété."""
    if not text.strip():
        return default_title, _default_sections()

    title = default_title
    m = _H1_RE.search(text)
    body_after_title = text
    if m:
        title = m.group(1).strip()
        body_after_title = text[:m.start()] + text[m.end():]

    parts = _H2_SPLIT_RE.split(body_after_title)
    # re.split avec groupe capturant → [intro, titre1, corps1, titre2, corps2, ...]
    intro = parts[0].strip("\n")
    sections = [{"title": None, "body": intro}]
    for i in range(1, len(parts), 2):
        sec_title = parts[i].strip()
        sec_body = parts[i + 1].strip("\n") if i + 1 < len(parts) else ""
        sections.append({"title": sec_title, "body": sec_body})

    if len(sections) == 1 and not sections[0]["body"]:
        sections = _default_sections()
    return title, sections


def render_readme(title: str, sections: list[dict]) -> str:
    """Assemble le Markdown final — la même syntaxe standard que celle
    lue par markdown_preview.md_to_html (le lecteur de README de
    l'application), donc garantie de s'afficher correctement une fois
    écrite sur disque."""
    out = [f"# {title.strip() or 'Projet'}", ""]
    for sec in sections:
        body = (sec.get("body") or "").strip("\n")
        if sec.get("title"):
            out.append(f"## {sec['title'].strip()}")
            out.append("")
        if body:
            out.append(body)
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def _backup(path: Path, src: str) -> None:
    """Même discipline que django_template_analyzer._backup / css_ir —
    jamais d'écriture destructive sans copie .bak préalable."""
    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")


# ── §correctif « README trop limité » (17/09/2026) ──────────────────────────
# Jusqu'ici, le corps d'une section n'était qu'un Gtk.TextView brut : pour un
# tableau, une liste, un bloc de code, une image... l'utilisateur devait
# taper lui-même la syntaxe Markdown, ce qui contredit le principe même du
# constructeur ("jamais besoin d'écrire soi-même la syntaxe Markdown").
# Les générateurs purs ci-dessous produisent chacun un fragment Markdown
# standard à partir de champs simples ; la barre d'outils "➕ Insérer" plus
# bas (_build_insert_toolbar) les branche à des popovers no-code qui
# l'insèrent dans le corps de la section au point du curseur. Aucune
# dépendance GTK ici — testables et réutilisables tels quels.

def _slugify_heading(title: str) -> str:
    """Ancre GitHub d'un titre ## — même algorithme que celui utilisé par
    GitHub pour la table des matières : minuscule, espaces → tirets,
    ponctuation retirée (hors tirets/underscores déjà présents)."""
    slug = title.strip().lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"\s+", "-", slug).strip("-")
    return slug


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    """Tableau Markdown standard (compatible GitHub ET markdown_preview.py,
    voir son commentaire d'en-tête « tableaux `| a | b |` »). Les lignes
    plus courtes que l'en-tête sont complétées par des cellules vides,
    jamais tronquées ni ignorées."""
    headers = [h.strip() or " " for h in headers] or [" "]
    ncols = len(headers)
    out = ["| " + " | ".join(headers) + " |",
           "| " + " | ".join(["---"] * ncols) + " |"]
    for row in rows:
        cells = [c.strip() for c in row][:ncols]
        cells += [""] * (ncols - len(cells))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def md_list(items: list[str], ordered: bool = False, checklist: bool = False) -> str:
    """Liste à puces, numérotée ou checklist (` - [ ] `) — items vides
    ignorés, jamais de ligne de liste creuse."""
    lines = []
    for idx, item in enumerate(items, start=1):
        item = item.strip()
        if not item:
            continue
        if checklist:
            lines.append(f"- [ ] {item}")
        elif ordered:
            lines.append(f"{idx}. {item}")
        else:
            lines.append(f"- {item}")
    return "\n".join(lines) + ("\n" if lines else "")


def md_code_block(code: str, lang: str = "") -> str:
    return f"```{lang.strip()}\n{code.rstrip(chr(10))}\n```\n"


def md_quote(text: str) -> str:
    lines = text.rstrip("\n").split("\n") or [""]
    return "\n".join(f"> {ln}" if ln else ">" for ln in lines) + "\n"


def md_image(alt: str, url: str, title: str = "") -> str:
    if title.strip():
        return f'![{alt.strip()}]({url.strip()} "{title.strip()}")\n'
    return f"![{alt.strip()}]({url.strip()})\n"


def md_link(text: str, url: str) -> str:
    return f"[{text.strip()}]({url.strip()})\n"


def md_hr() -> str:
    return "---\n"


def md_badge(label: str, message: str, color: str = "blue", link_url: str = "") -> str:
    """Badge shields.io — le format le plus utilisé dans les README
    (build/version/licence/couverture...) ; entièrement générique (label/
    message/couleur libres) plutôt qu'une poignée de préréglages figés."""
    def _enc(s: str) -> str:
        return s.strip().replace(" ", "_").replace("-", "--")
    img = f"![{label.strip() or 'badge'}](https://img.shields.io/badge/{_enc(label)}-{_enc(message)}-{color.strip() or 'blue'})"
    if link_url.strip():
        return f"[{img}]({link_url.strip()})\n"
    return img + "\n"


def md_details(summary: str, body: str) -> str:
    """Section repliable — HTML standard, supporté tel quel par GitHub ET
    par le rendu interne (markdown_preview.py laisse passer le HTML brut)."""
    return f"<details>\n<summary>{summary.strip()}</summary>\n\n{body.strip()}\n\n</details>\n"


def md_toc(sections: list[dict]) -> str:
    """Sommaire auto-généré à partir des sections ## actuelles du README
    (jamais de l'Introduction, ni des sections vides) — liens d'ancre au
    même format que ceux que GitHub génère pour ses propres titres."""
    lines = []
    for sec in sections:
        title = sec.get("title")
        if not title:
            continue
        lines.append(f"- [{title}](#{_slugify_heading(title)})")
    return "\n".join(lines) + ("\n" if lines else "")


# ── Constructeur ─────────────────────────────────────────────────────────────

class ReadmeBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel du README.md d'un projet : scan du
    fichier existant (ou squelette par défaut) → sections en liste →
    édition no-code (titre + corps) → aperçu en direct avec le même
    rendu que le lecteur de README de l'application → écriture."""

    def __init__(self, parent, project_root: Path | None,
                 log_callback=None, on_open_in_editor=None, ai_engine=None,
                 readme_path: Path | None = None, on_saved=None):
        super().__init__()
        self.set_default_size(1180, 780)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/readme_builder_dialog.py:v:243:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.on_open_in_editor = on_open_in_editor
        self.ai_engine = ai_engine
        # readme_path : fichier .md quelconque (ouvert depuis l'éditeur de blocs) ;
        # None = README.md du projet (comportement historique).
        self._custom_path = readme_path is not None
        self.on_saved = on_saved
        self._readme_path: Path | None = (
            Path(readme_path) if readme_path else
            (Path(project_root) / "README.md" if project_root else None))
        self._title = ""
        self._sections: list[dict] = []
        self._selected_index = 0
        self._scan_guard: StaleGuard | None = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        self._status_label = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(self._status_label, 10)

        if not project_root:
            root.append(self._status_label)
            self._status_label.set_label(t("widgets/readme_builder_dialog.py:262:42"))
            return

        self._status_label.set_label(t("widgets/readme_builder_dialog.py:265:38"))

        # ── en-tête : titre du projet + bouton d'enregistrement global ────
        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        title_row.append(Gtk.Label(label=t("widgets/readme_builder_dialog.py:278:43"), xalign=0))
        self._title_entry = Gtk.Entry(text=self._title, hexpand=True)
        self._title_entry.connect("changed", self._on_title_changed)
        title_row.append(self._title_entry)
        if self.ai_engine:
            btn_explain = Gtk.Button( icon_name="help-about-symbolic")
            btn_explain.set_tooltip_text(
                t("widgets/readme_builder_dialog.py:g:290:16"))
            btn_explain.connect("clicked", self._on_explain)
            header_row.append(btn_explain)
        if self.on_open_in_editor and self._readme_path:
            btn_open = Gtk.Button(icon_name="document-open-symbolic")
            btn_open.set_tooltip_text(t("widgets/readme_builder_dialog.py:290:39"))
            btn_open.connect("clicked",
                              lambda *_: self.on_open_in_editor(self._readme_path))
            header_row.append(btn_open)
        self._save_status_label = Gtk.Label(xalign=0, css_classes=["dim-label"])
        btn_save_all = Gtk.Button( icon_name="document-save-symbolic",
                                   css_classes=["suggested-action"])
        btn_save_all.set_tooltip_text(t("widgets/readme_builder_dialog.py:297:39"))
        btn_save_all.connect("clicked", self._on_save_readme)
        header_row.append(btn_save_all)

        # ── corps : onglets séparés par tâche, même système que le
        # Constructeur de Templates (django_templates_dialog.py) : la liste des
        # sections (ex-colonne de gauche) devient le premier onglet, plus de Paned.
        # §correctif « séparer l'interface en 3 onglets » (18/09/2026) :
        # même patron Gtk.Notebook que django_templates_dialog.py — Aperçu /
        # Texte / Options d'édition, au lieu d'un Paned vertical qui montrait
        # tout en même temps (moins de place pour chaque partie, surtout
        # l'aperçu et le texte).
        self._notebook = Gtk.Notebook()
        # Onglets en colonne VERTICALE à gauche : toute la zone de droite sert
        # à l'édition / à l'aperçu (correctif v42 — plus de 2 rangées d'onglets
        # horizontales qui mangeaient la hauteur).
        self._notebook.set_tab_pos(Gtk.PositionType.LEFT)
        self._notebook.set_hexpand(True)
        self._notebook.set_vexpand(True)
        root.append(self._notebook)

        # Onglet « 🧭 Sections » = sous-onglets séparés par tâche, comme
        # « 🧭 Structure » du Constructeur de Templates (_build_structure_page) :
        # 📁 Liste | 📝 Texte | 🧩 Insertion | ⚙ Section — jamais affichés ensemble.
        # Un SEUL Notebook (colonne d'onglets à gauche) : Liste | Texte |
        # Insertion | Section | Aperçu — plus de sous-notebook imbriqué.
        sub = self._notebook
        self._sections_subnb = sub

        def _scroll_box(label, spacing, margin):
            sc = Gtk.ScrolledWindow()
            sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            sc.set_vexpand(True)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
            set_margins(box, margin)
            sc.set_child(box)
            sub.append_page(sc, tab_label_box(_readme_tab_icon(label), label.split(" ", 1)[-1] if " " in label else label))
            return box

        self._left_box = _scroll_box("📁 Liste", 4, 8)            # liste des sections
        self._text_box = _scroll_box("📝 Texte", 10, 14)          # corps Markdown
        self._insert_box = _scroll_box("🧩 Insertion", 10, 14)    # barre d'insertion no-code
        self._options_box = _scroll_box("⚙ Section", 10, 14)      # en-tête / titre ## / ▲▼🗑

        # Onglet « Aperçu » — EXACTEMENT le widget utilisé par le lecteur de
        # README de l'application (widgets/markdown_preview.py), pour que ce
        # qui est visible ici soit une garantie fidèle de ce qui sera
        # affiché une fois README.md enregistré et rouvert dans l'app.
        preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        preview_box.set_hexpand(True)
        preview_box.set_vexpand(True)
        preview_header = Gtk.Label(label=t("widgets/readme_builder_dialog.py:347:42"),
                                    xalign=0, css_classes=["dim-label"])
        set_margins(preview_header, 6)
        preview_box.append(preview_header)
        self._preview = MarkdownPreviewView()
        preview_box.append(self._preview)
        self._notebook.append_page(preview_box, tab_label_box("view-reveal-symbolic", t("widgets/readme_builder_dialog.py:g:358:86")))

        # Onglet « Titre » (en dernier : les index des autres onglets ne bougent pas) : titre H1 + états.
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(title_box, 14)
        title_box.append(title_row)
        title_box.append(self._status_label)
        title_box.append(self._save_status_label)
        self._notebook.append_page(title_box, tab_label_box("document-edit-symbolic", t("widgets/readme_builder_dialog.py:278:43").rstrip(" :").split(" ")[0]))
        # Boutons (expliquer / ouvrir / enregistrer) en haut de la colonne d'onglets, visibles sur tous les onglets.
        self._notebook.set_action_widget(header_row, Gtk.PackType.START)

        # L'onglet « Aperçu » prend TOUTE la fenêtre : bannière, titre, boutons et
        # statuts (communs aux autres onglets) sont masqués tant qu'il est affiché.
        self._preview_page = preview_box
        self._chrome = []
        self._notebook.connect("switch-page", self._on_tab_switched)

        self._rescan(then=self._on_initial_scan_done)

    def _on_tab_switched(self, _nb, page, _num):
        full = page is self._preview_page
        for w in self._chrome:
            w.set_visible(not full)
        if full:
            self._refresh_preview()

    def _on_initial_scan_done(self):
        self._title_entry.set_text(self._title)
        self._rebuild_left_list()
        self._show_section_detail(0)
        self._refresh_preview()

    # ── scan / (re)chargement ───────────────────────────────────────────────

    def _rescan(self, then=None):
        """Lecture disque + découpage du README.md existant (parse_readme) —
        lancé sur un thread d'arrière-plan (async_utils.run_async) pour ne
        jamais geler l'interface, même sur un très gros README. `StaleGuard`
        évite qu'un scan devenu obsolète n'écrase un état plus récent.
        `then()`, si fourni, est rappelé une fois `self._title`/
        `self._sections` mis à jour (ex. pour reconstruire la liste)."""
        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
        guard = self._scan_guard = StaleGuard()
        readme_path = self._readme_path
        default_title = (readme_path.stem if self._custom_path and readme_path else
                         self.project_root.name if self.project_root else "Projet")

        def _work():
            if readme_path and readme_path.exists():
                text = readme_path.read_text(encoding="utf-8", errors="replace")
                return parse_readme(text, default_title)
            return default_title, _default_sections()

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self._title, self._sections = result
            if readme_path and readme_path.exists():
                self._status_label.set_label(
                    tf("widgets/readme_builder_dialog.py:g:410:20", len(self._sections)))
            else:
                self._status_label.set_label(
                    t("widgets/readme_builder_dialog.py:g:413:20"))
            if then is not None:
                then()

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/readme_builder_dialog.py:r:420:21", exc))
            self._title, self._sections = default_title, _default_sections()
            self._status_label.set_label(
                t("widgets/readme_builder_dialog.py:g:423:16"))
            if then is not None:
                then()

        run_async(_work, on_done=_on_done, on_error=_on_error, log=self.log)

    # ── liste gauche ─────────────────────────────────────────────────────────

    def _section_label(self, sec: dict) -> str:
        if sec.get("title") is None:
            return "  🏠 Introduction"
        return f"  📄 {sec['title']}"

    def _rebuild_left_list(self):
        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt

        for idx, sec in enumerate(self._sections):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
            btn = Gtk.Button(label=self._section_label(sec))
            btn.add_css_class("flat")
            btn.set_halign(Gtk.Align.START)
            btn.set_hexpand(True)
            btn.connect("clicked", lambda _b, i=idx: (self._show_section_detail(i),
                                                       self._sections_subnb.set_current_page(1)))  # → 📝 Texte
            row.append(btn)
            self._left_box.append(row)

        add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        set_margins(add_row, 4)
        entry_new = Gtk.Entry(hexpand=True)
        entry_new.set_placeholder_text(t("widgets/readme_builder_dialog.py:451:40"))
        btn_add = Gtk.Button(icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/readme_builder_dialog.py:453:34"))

        def _on_add(*_):
            name = entry_new.get_text().strip()
            if not name:
                return
            self._sections.append({"title": name, "body": ""})
            entry_new.set_text("")
            self._rebuild_left_list()
            self._show_section_detail(len(self._sections) - 1)
            self._refresh_preview()
            self._sections_subnb.set_current_page(1)  # → 📝 Texte

        btn_add.connect("clicked", _on_add)
        entry_new.connect("activate", _on_add)
        add_row.append(entry_new)
        add_row.append(btn_add)
        self._left_box.append(add_row)

    # ── titre H1 ─────────────────────────────────────────────────────────────

    def _on_title_changed(self, entry):
        self._title = entry.get_text()
        self._refresh_preview()

    # ── détail d'une section ────────────────────────────────────────────────

    def _clear_box(self, box: Gtk.Box):
        """Vide une box enfant par enfant — utilisé pour self._options_box
        et self._text_box (un seul _detail_box avant l'éclatement en 3
        onglets ; même logique, appliquée deux fois désormais)."""
        child = box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            box.remove(child)
            child = nxt

    def _show_section_detail(self, index: int):
        if not self._sections:
            return
        index = max(0, min(index, len(self._sections) - 1))
        self._selected_index = index
        sec = self._sections[index]
        self._clear_box(self._options_box)
        self._clear_box(self._text_box)
        self._clear_box(self._insert_box)

        is_intro = sec.get("title") is None

        # §uniformisation (17/09/2026) : même patron que build_node_row
        # (icône + contenu + ▲▼🗑) au lieu d'un Gtk.Box d'en-tête maison —
        # l'intro (sans titre "##") n'a pas de contrôles, comme avant.
        title_label = Gtk.Label(
            label=self._section_label(sec).strip(), xalign=0,
            css_classes=["control-section-title"])
        if is_intro:
            header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            title_label.set_hexpand(True)
            header.append(title_label)
        else:
            header = build_node_row(
                "📄", title_label,
                on_move_up=lambda: self._move_section(index, -1),
                on_move_down=lambda: self._move_section(index, 1),
                on_delete=lambda: self._delete_section(index),
                delete_tooltip=t("widgets/readme_builder_dialog.py:r:524:31"))
        self._options_box.append(header)

        if is_intro:
            self._options_box.append(Gtk.Label(
                label=t("widgets/readme_builder_dialog.py:523:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
        else:
            title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            title_row.append(Gtk.Label(label=t("widgets/readme_builder_dialog.py:527:46"), xalign=0))
            entry_title = Gtk.Entry(text=sec["title"], hexpand=True)

            def _on_title_edit(entry, i=index):
                self._sections[i]["title"] = entry.get_text()
                self._rebuild_left_list()
                self._refresh_preview()

            entry_title.connect("changed", _on_title_edit)
            title_row.append(entry_title)
            self._options_box.append(title_row)

        tv = Gtk.TextView(monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        _installer_autoclose(tv, "markdown")
        tv.set_top_margin(8); tv.set_bottom_margin(8)
        tv.set_left_margin(8); tv.set_right_margin(8)
        buf = tv.get_buffer()
        buf.set_text(sec.get("body") or "")

        def _on_body_changed(_buf, i=index):
            start, end = _buf.get_start_iter(), _buf.get_end_iter()
            self._sections[i]["body"] = _buf.get_text(start, end, True)
            self._refresh_preview()

        buf.connect("changed", _on_body_changed)

        self._text_box.append(Gtk.Label(label=t("widgets/readme_builder_dialog.py:552:47"), xalign=0))
        body_frame = Gtk.Frame()
        body_frame.set_vexpand(True)
        self._text_box.set_vexpand(True)
        body_scroll = Gtk.ScrolledWindow()
        body_scroll.set_vexpand(True)
        body_scroll.set_min_content_height(280)
        body_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        body_scroll.set_child(tv)
        body_frame.set_child(body_scroll)
        self._text_box.append(body_frame)

        # Barre d'insertion no-code déplacée dans l'onglet « Options
        # d'édition » — agit sur le même buffer `buf` que le texte de
        # l'onglet « Texte », donc toute insertion s'y répercute
        # immédiatement (rien à synchroniser manuellement entre les deux
        # onglets, un seul GtkTextBuffer partagé).
        self._insert_box.append(Gtk.Label(label=t("widgets/readme_builder_dialog.py:566:49"), xalign=0,
                                           css_classes=["control-section-title"]))
        self._insert_box.append(self._build_insert_toolbar(buf))

    # ── §correctif « README trop limité » : barre d'insertion no-code ────────
    # Chaque bouton résout un cas qui obligeait jusqu'ici l'utilisateur à
    # taper lui-même la syntaxe Markdown (tableau, liste, citation, bloc de
    # code, image, lien, séparateur, badge, section repliable, sommaire) —
    # un popover recueille les quelques champs nécessaires, insère le
    # fragment généré (voir md_* en tête de fichier) au point du curseur, et
    # le "changed" déjà branché sur buf (_on_body_changed ci-dessus) se
    # charge de répercuter dans self._sections et l'aperçu, sans code
    # dupliqué ici.

    def _insert_snippet(self, buf, text: str):
        buf.insert_at_cursor(text)

    def _build_insert_toolbar(self, buf) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        bar.set_hexpand(True)

        def _btn(label, tooltip, opener):
            b = glyph_button(label, tooltip)
            b.connect("clicked", lambda _b, _b2=b: opener(_b2))
            bar.append(b)

        _btn(t("ui3.028"), t("widgets/readme_builder_dialog.py:r:598:29"), lambda b: self._popover_table(b, buf))
        _btn(t("ui3.029"), t("widgets/readme_builder_dialog.py:r:599:26"), lambda b: self._popover_list(b, buf, "bullet"))
        _btn("1. Liste", t("widgets/readme_builder_dialog.py:r:600:25"), lambda b: self._popover_list(b, buf, "ordered"))
        _btn(t("ui3.030"), t("widgets/readme_builder_dialog.py:r:601:30"), lambda b: self._popover_list(b, buf, "checklist"))
        _btn(t("ui3.031"), t("widgets/readme_builder_dialog.py:r:602:29"), lambda b: self._popover_quote(b, buf))
        _btn("```code```", t("widgets/readme_builder_dialog.py:r:603:27"), lambda b: self._popover_code(b, buf))
        _btn(t("ui3.032"), t("widgets/readme_builder_dialog.py:r:604:27"), lambda b: self._popover_image(b, buf))
        _btn(t("ui3.033"), t("widgets/readme_builder_dialog.py:r:605:26"), lambda b: self._popover_link(b, buf))
        _btn(t("ui3.034"), t("widgets/readme_builder_dialog.py:r:606:27"), lambda b: self._popover_badge(b, buf))
        _btn(t("ui3.035"), t("widgets/readme_builder_dialog.py:r:607:30"), lambda b: self._popover_details(b, buf))
        _btn(t("widgets/readme_builder_dialog.py:r:608:13"), t("widgets/readme_builder_dialog.py:r:608:32"), lambda b: self._insert_snippet(buf, md_hr()))
        _btn(t("ui3.036"), t("widgets/readme_builder_dialog.py:r:609:30"),
             lambda b: self._insert_snippet(buf, md_toc(self._sections)))

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        scroll.set_child(bar)
        return scroll

    def _open_form_popover(self, anchor: Gtk.Widget, title: str, fields: list, on_confirm):
        """Popover générique : `fields` = liste de (clé, label, kind, defaut)
        avec kind in {"entry", "multiline"}. `on_confirm(values: dict)` est
        appelé avec les valeurs saisies quand l'utilisateur clique
        "Insérer" ; le popover se referme ensuite tout seul."""
        pop = Gtk.Popover()
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        pop.set_parent(anchor)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 10)
        box.set_size_request(320, -1)
        box.append(Gtk.Label(label=title, xalign=0, css_classes=["control-section-title"]))

        getters = {}
        for key, label, kind, default in fields:
            box.append(Gtk.Label(label=label, xalign=0, css_classes=["dim-label"]))
            if kind == "multiline":
                sc = Gtk.ScrolledWindow()
                sc.set_min_content_height(80)
                sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
                inner_tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
                inner_buf = inner_tv.get_buffer()
                inner_buf.set_text(default)
                sc.set_child(inner_tv)
                box.append(sc)
                getters[key] = (lambda b=inner_buf: b.get_text(
                    b.get_start_iter(), b.get_end_iter(), True))
            else:
                entry = Gtk.Entry(text=default, hexpand=True)
                box.append(entry)
                getters[key] = (lambda e=entry: e.get_text())

        btn_ok = Gtk.Button( icon_name="emblem-ok-symbolic", css_classes=["suggested-action"])
        btn_ok.set_tooltip_text(t("widgets/readme_builder_dialog.py:643:33"))

        def _confirm(*_):
            values = {k: g() for k, g in getters.items()}
            on_confirm(values)
            pop.popdown()

        btn_ok.connect("clicked", _confirm)
        box.append(btn_ok)
        pop.set_child(box)
        pop.popup()

    def _popover_table(self, anchor, buf):
        self._open_form_popover(
            anchor, "Tableau",
            [("headers", t("widgets/readme_builder_dialog.py:v:664:25"), "entry", "Colonne 1 | Colonne 2"),
             ("rows", t("widgets/readme_builder_dialog.py:v:665:22"), "multiline",
              "valeur A | valeur B\nvaleur C | valeur D")],
            lambda v: self._insert_snippet(buf, md_table(
                [h for h in v["headers"].split("|")],
                [row.split("|") for row in v["rows"].split("\n") if row.strip()],
            )))

    def _popover_list(self, anchor, buf, kind):
        titles = {"bullet": t("widgets/readme_builder_dialog.py:v:673:28"), "ordered": t("widgets/readme_builder_dialog.py:v:673:57"), "checklist": "Checklist"}
        self._open_form_popover(
            anchor, titles[kind],
            [("items", t("widgets/readme_builder_dialog.py:v:676:23"), "multiline", t("ui3.060"))],
            lambda v: self._insert_snippet(buf, md_list(
                v["items"].split("\n"),
                ordered=(kind == "ordered"),
                checklist=(kind == "checklist"),
            )))

    def _popover_quote(self, anchor, buf):
        self._open_form_popover(
            anchor, "Citation",
            [("text", t("widgets/readme_builder_dialog.py:v:686:22"), "multiline", "")],
            lambda v: self._insert_snippet(buf, md_quote(v["text"])))

    def _popover_code(self, anchor, buf):
        self._open_form_popover(
            anchor, t("widgets/readme_builder_dialog.py:v:691:20"),
            [("lang", "Langage (ex : python, bash, js — optionnel)", "entry", ""),
             ("code", "Code", "multiline", "")],
            lambda v: self._insert_snippet(buf, md_code_block(v["code"], v["lang"])))

    def _popover_image(self, anchor, buf):
        self._open_form_popover(
            anchor, "Image",
            [("alt", "Texte alternatif", "entry", ""),
             ("url", "URL de l'image", "entry", ""),
             ("title", "Titre (info-bulle, optionnel)", "entry", "")],
            lambda v: self._insert_snippet(buf, md_image(v["alt"], v["url"], v["title"])))

    def _popover_link(self, anchor, buf):
        self._open_form_popover(
            anchor, "Lien",
            [("text", t("widgets/readme_builder_dialog.py:v:707:22"), "entry", ""),
             ("url", "URL", "entry", "")],
            lambda v: self._insert_snippet(buf, md_link(v["text"], v["url"])))

    def _popover_badge(self, anchor, buf):
        self._open_form_popover(
            anchor, "Badge (shields.io)",
            [("label", "Label (ex : build)", "entry", "build"),
             ("message", "Message (ex : passing)", "entry", "passing"),
             ("color", "Couleur (ex : brightgreen, blue, red)", "entry", "blue"),
             ("link_url", "Lien au clic (optionnel)", "entry", "")],
            lambda v: self._insert_snippet(buf, md_badge(
                v["label"], v["message"], v["color"], v["link_url"])))

    def _popover_details(self, anchor, buf):
        self._open_form_popover(
            anchor, "Section repliable",
            [("summary", t("widgets/readme_builder_dialog.py:v:724:25"), "entry", "Voir plus"),
             ("body", t("widgets/readme_builder_dialog.py:v:725:22"), "multiline", "")],
            lambda v: self._insert_snippet(buf, md_details(v["summary"], v["body"])))

    def _move_section(self, index: int, delta: int):
        target = index + delta
        # index 0 = Introduction, jamais déplaçable ni dépassée.
        if target < 1 or target >= len(self._sections):
            return
        self._sections[index], self._sections[target] = (
            self._sections[target], self._sections[index])
        self._rebuild_left_list()
        self._show_section_detail(target)
        self._refresh_preview()

    def _delete_section(self, index: int):
        if self._sections[index].get("title") is None:
            return  # Introduction non supprimable
        del self._sections[index]
        self._rebuild_left_list()
        self._show_section_detail(min(index, len(self._sections) - 1))
        self._refresh_preview()

    # ── aperçu ───────────────────────────────────────────────────────────────

    def _current_markdown(self) -> str:
        return render_readme(self._title, self._sections)

    def _refresh_preview(self):
        self._preview.set_markdown(self._current_markdown())

    def _on_explain(self, *_):
        open_explain_dialog(self, "README.md", "markdown",
                             self._current_markdown(), self.ai_engine, log=self.log)

    # ── enregistrement ──────────────────────────────────────────────────────

    def _on_save_readme(self, *_):
        if not self._readme_path:
            return
        new_text = self._current_markdown()
        readme_path = self._readme_path

        # Lecture de l'ancien contenu (backup) + écriture — I/O disque lancée
        # sur un thread d'arrière-plan (async_utils.run_async) pour ne jamais
        # geler l'interface pendant l'enregistrement.
        def _work():
            if readme_path.exists():
                old_text = readme_path.read_text(encoding="utf-8", errors="replace")
                _backup(readme_path, old_text)
            readme_path.write_text(new_text, encoding="utf-8")

        def _on_done(_result):
            try:
                rel = readme_path.relative_to(self.project_root)
            except (ValueError, TypeError):
                rel = readme_path
            self.log(tf("widgets/readme_builder_dialog.py:r:781:21", rel))
            self._save_status_label.set_label(tf("widgets/readme_builder_dialog.py:775:48", rel))
            self._refresh_preview()
            if self.on_saved:
                self.on_saved(readme_path)

        def _on_error(exc):
            self._save_status_label.set_label(f"❌ {type(exc).__name__} — {exc}")

        run_async(_work, on_done=_on_done, on_error=_on_error, log=self.log)
