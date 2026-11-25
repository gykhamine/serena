"""Constructeur Low-Code CSS — Serena
===========================================================
Même patron exact que widgets/js_builder_dialog.py et
native_cpp_builder_dialog.py (§4 : ne jamais dupliquer) :

- SCAN     : django_template_analyzer.find_css_files + parse_css
             (déjà utilisés par le Constructeur de Templates — jamais un
             second parseur CSS, jamais un second scanner de fichiers).
- VISUALIZE/EDIT : corps de règle édité via css_editor_widget.CssEditorWidget
             (déjà existant — catalogue propriétés, ▲▼/🗑, saisie libre).
- GENERATE REAL CODE : django_template_analyzer.write_css_rule_properties
             (déjà utilisé par le Constructeur de Templates) — remplacement
             chirurgical du corps de la règle, backup .bak, garde-fou
             anti-conflit body_raw identique à l'analyse de js_builder.

Création : formulaire « ➕ Nouvelle règle CSS » — ajoute un squelette en
fin de fichier CSS (même patron que append_new_function de js_builder).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from pathlib import Path
import re

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..config import global_log, set_margins, enable_window_controls
from ..async_utils import run_async, StaleGuard, chunked
from .nocode import builder_layout
from .django_template_analyzer import (
    find_css_files, parse_css, CssRule,
    can_write_css_rule, write_css_rule_properties,
    TemplateWriteError, _backup, build_project_graph,
)
from .. import css_ir
from .css_editor_widget import CssEditorWidget
from .use_dialog import open_explain_dialog


# ── helpers ──────────────────────────────────────────────────────────────────

def _rule_label(rule: CssRule) -> str:
    sel = ", ".join(rule.selectors)
    return f"  🎨 {sel}" + (f"  @media {rule.media}" if rule.media else "")


def _append_new_rule(path: Path, selector: str, props: dict) -> CssRule:
    """Ajoute un squelette de règle CSS en fin de fichier (même discipline
    que django_template_analyzer.get_or_create_css_rule — écriture strictement
    additive, backup .bak, jamais de remplacement d'existant)."""
    src = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    _backup(path, src)
    sep = "" if (not src or src.endswith("\n")) else "\n"
    body = "".join(f"  {p}: {v};\n" for p, v in props.items()) if props else t("widgets/css_builder_dialog.py:r:56:77")
    block = f"{sep}{selector} {{\n{body}}}\n"
    new_src = src + block
    path.write_text(new_src, encoding="utf-8")
    # Reconstitue un CssRule minimal avec offsets corrects pour que le
    # panneau détail puisse proposer immédiatement l'édition (même logique
    # que get_or_create_css_rule dans django_template_analyzer).
    body_start = len(src) + len(sep) + len(selector) + len(" {\n")
    body_end = body_start + len(body)
    line = new_src.count("\n", 0, body_start) + 1
    return CssRule(selectors=[selector], properties=list(props.items()),
                   media=None, source_file=path, line=line,
                   body_start=body_start, body_end=body_end, body_raw=body)


# ── Constructeur ─────────────────────────────────────────────────────────────

class CssBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel des règles CSS d'un projet : scan →
    règles en liste → édition des propriétés via CssEditorWidget + catalogue
    → écriture chirurgicale dans le fichier source."""

    def __init__(self, parent, project_root: Path | None,
                 log_callback=None, on_open_in_editor=None, ai_engine=None):
        super().__init__()
        self.set_default_size(1080, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/css_builder_dialog.py:v:84:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.on_open_in_editor = on_open_in_editor
        self.ai_engine = ai_engine
        self._files: list[Path] = []
        self._rules: list[CssRule] = []
        self.graph = None
        self._scan_guard: StaleGuard | None = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        self._status_label = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(self._status_label, 10)
        root.append(self._status_label)

        if not project_root:
            self._status_label.set_label(t("widgets/css_builder_dialog.py:102:42"))
            return

        self._status_label.set_label(t("widgets/css_builder_dialog.py:105:38"))

        banner = Adw.Banner(
            title=t("widgets/css_builder_dialog.py:109:18"),
            revealed=True,
        )
        root.append(banner)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        from .responsive import adaptive_paned; adaptive_paned(paned)  # empilé en portrait
        paned.set_hexpand(True)
        paned.set_vexpand(True)
        paned.set_position(340)
        root.append(paned)

        left_scroll = Gtk.ScrolledWindow()
        left_scroll.set_size_request(340, -1)
        left_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(self._left_box, 10)
        left_scroll.set_child(self._left_box)
        paned.set_start_child(left_scroll)
        paned.set_resize_start_child(False)

        paned.set_shrink_start_child(False)

        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_hexpand(True)
        right_scroll.set_vexpand(True)
        self._detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self._detail_box, 14)
        right_scroll.set_child(self._detail_box)
        paned.set_end_child(right_scroll)

        self._detail_box.append(Gtk.Label(
            label=t("widgets/css_builder_dialog.py:140:19"),
            xalign=0, css_classes=["dim-label"]))

        self._rescan(then=self._rebuild_left_list)

    # ── scan ─────────────────────────────────────────────────────────────────

    def _rescan(self, then=None):
        """Scan disque (find_css_files + lecture/parsing de chaque fichier
        CSS du projet) — potentiellement coûteux sur un gros projet : lancé
        sur un thread d'arrière-plan (async_utils.run_async) pour ne jamais
        geler l'interface. `StaleGuard` évite qu'un scan devenu obsolète
        (l'utilisateur a créé/modifié une règle et relancé un scan entre-temps)
        n'écrase un résultat plus récent. `then()`, si fourni, est rappelé
        après la mise à jour de l'état (ex. pour reconstruire la liste)."""
        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
        guard = self._scan_guard = StaleGuard()
        project_root = self.project_root

        def _work():
            files = find_css_files(project_root)
            rules: list[CssRule] = []
            for f in files:
                try:
                    rules.extend(parse_css(
                        f.read_text(encoding="utf-8", errors="replace"), f))
                except Exception:
                    signaler_erreur()
            # §correctif « brancher tous les constructeurs no-code »
            # (19/09/2026) : le graphe projet (déjà construit par le
            # Constructeur de Templates via django_template_analyzer,
            # jamais un second indexeur) donne, pour chaque classe/id, les
            # templates où il est réellement utilisé — sans lui, ce
            # constructeur ne pouvait éditer une règle CSS que dans le
            # vide, sans jamais savoir où (ni si) elle sert vraiment.
            graph = build_project_graph(project_root)
            return files, rules, graph

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self._files, self._rules, self.graph = result
            self._status_label.set_label(
                tf("widgets/css_builder_dialog.py:g:185:16", len(self._files), len(self._rules)))
            if then is not None:
                then()

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self._status_label.set_label(tf("widgets/css_builder_dialog.py:193:43", exc))
            self.log(tf("widgets/css_builder_dialog.py:r:194:21", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error, log=self.log)

    # ── liste gauche ─────────────────────────────────────────────────────────

    @chunked()
    def _rebuild_left_list(self):
        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt

        if not self._files:
            self._left_box.append(Gtk.Label(
                label=t("widgets/css_builder_dialog.py:208:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            return

        by_file: dict[Path, list[CssRule]] = {}
        for r in self._rules:
            by_file.setdefault(r.source_file, []).append(r)

        for f in sorted(self._files):
            rel = f.relative_to(self.project_root) if self.project_root else f
            file_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            file_row.append(Gtk.Label(label=str(rel), xalign=0,
                                      hexpand=True, css_classes=["dim-label"]))
            btn_add = Gtk.Button(icon_name="list-add-symbolic")
            btn_add.set_tooltip_text(t("widgets/css_builder_dialog.py:222:38"))
            btn_add.connect("clicked", lambda _, fp=f, rp=str(rel): self._open_new_rule_form(fp, rp))
            file_row.append(btn_add)
            _blk = builder_layout.wrap_file_row(self._left_box, file_row)

            for rule in by_file.get(f, []):
                btn = Gtk.Button(label=_rule_label(rule))
                btn.add_css_class("flat")
                btn.set_halign(Gtk.Align.START)
                btn.connect("clicked", self._on_select_rule, rule)
                builder_layout.style_item_button(btn); _blk.append(btn)
                yield

        # Fichiers sans règles encore détectés
        for f in sorted(self._files):
            if f not in by_file:
                rel = f.relative_to(self.project_root) if self.project_root else f
                self._left_box.append(Gtk.Label(
                    label=tf("widgets/css_builder_dialog.py:240:28", rel),
                    xalign=0, css_classes=["dim-label", "caption"]))

    # ── nouvelle règle ───────────────────────────────────────────────────────

    def _open_new_rule_form(self, target_file: Path, rel_str: str):
        dlg = Gtk.Window()
        dlg.set_title(t("widgets/css_builder_dialog.py:246:23"))
        dlg.set_default_size(460, 220)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, t("widgets/css_builder_dialog.py:r:252:36"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 14)

        outer.append(Gtk.Label(label=tf("widgets/css_builder_dialog.py:255:39", rel_str), xalign=0,
                               css_classes=["dim-label"]))
        outer.append(Gtk.Label(label=t("widgets/css_builder_dialog.py:256:38"), xalign=0))
        entry_sel = Gtk.Entry(text=t("widgets/css_builder_dialog.py:257:36"))
        outer.append(entry_sel)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            sel = entry_sel.get_text().strip()
            if not sel:
                status_lbl.set_label(t("widgets/css_builder_dialog.py:266:38"))
                return
            try:
                rule = _append_new_rule(target_file, sel, {})
            except Exception as exc:
                status_lbl.set_label(f"❌ {exc}")
                return
            self.log(tf("widgets/css_builder_dialog.py:r:276:21", sel, rel_str))
            self._rescan(then=self._rebuild_left_list)
            dlg.close()
            self._show_rule_detail(rule)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/css_builder_dialog.py:281:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button( css_classes=["suggested-action"], icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/css_builder_dialog.py:284:37"))
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    # ── détail d'une règle ───────────────────────────────────────────────────

    def _clear_detail(self):
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

    def _on_select_rule(self, _btn, rule: CssRule):
        self._show_rule_detail(rule)

    def _open_template_at(self, path: Path):
        """Ouvre le Constructeur de Templates directement sur `path` (§ «
        gérer le concept CSS à 100% » — jusqu'ici la section « Utilisé dans
        le projet » n'affichait qu'un texte, sans aucun moyen d'ouvrir le
        template concerné). Le chemin est déjà résolu ici (self.graph
        l'a trouvé en indexant les templates), donc appel direct sans
        passer par la résolution par nom (django_view_analyzer.
        resolve_template_path, utilisée elle depuis les Vues qui ne
        connaissent le template QUE par son nom Django)."""
        from .django_templates_dialog import DjangoTemplateBuilderDialog
        DjangoTemplateBuilderDialog(
            self.get_root(), self.project_root, self.log,
            ai_engine=self.ai_engine, focus_path=path).present()

    def _append_usage_info(self, rule: CssRule):
        """§correctif « brancher tous les constructeurs no-code »
        (19/09/2026) : pour chaque sélecteur simple (.classe ou #id) de la
        règle, cherche dans le graphe projet (déjà construit par
        _rescan, self.graph) où il est réellement utilisé dans les
        templates HTML — jamais un second scanner, juste la lecture d'un
        index déjà calculé. Les sélecteurs composés (« .carte .titre »,
        pseudo-classes, combinateurs) sont décomposés en leurs tokens
        .classe/#id simples ; ce qui n'en contient aucun (ex. « body »,
        « * ») n'affiche rien, comme pour le reste du graphe (§179)."""
        if not self.graph:
            return
        seen: set[str] = set()
        usage_lines: list[str] = []
        for sel in rule.selectors:
            for tok in re.findall(r'[.#][A-Za-z_-][\w-]*', sel):
                if tok in seen:
                    continue
                seen.add(tok)
                index = self.graph.class_index if tok[0] == "." else self.graph.id_index
                hits = index.get(tok[1:], [])
                if not hits:
                    continue
                templates = sorted({
                    (p, str(p.relative_to(self.project_root) if self.project_root else p))
                    for p, _el in hits
                }, key=lambda t: t[1])
                usage_lines.append((tok, hits, templates))
        if usage_lines:
            self._detail_box.append(Gtk.Label(
                label=t("widgets/css_builder_dialog.py:349:23"), xalign=0, css_classes=["dim-label"]))
            for tok, hits, templates in usage_lines:
                line_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                line_row.append(Gtk.Label(
                    label=tf("widgets/css_builder_dialog.py:354:28", tok, len(hits)), xalign=0, css_classes=["dim-label"]))
                for tmpl_path, tmpl_rel in templates:
                    btn_t = Gtk.Button(label=tmpl_rel)
                    btn_t.set_has_frame(False)
                    btn_t.add_css_class("dim-label")
                    btn_t.set_tooltip_text(tf("widgets/css_builder_dialog.py:359:45", tmpl_rel))
                    btn_t.connect("clicked", lambda *_, p=tmpl_path: self._open_template_at(p))
                    line_row.append(btn_t)
                self._detail_box.append(line_row)
        elif seen:
            self._detail_box.append(Gtk.Label(
                label=t("widgets/css_builder_dialog.py:365:22"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

    def _show_rule_detail(self, rule: CssRule):
        self._clear_detail()

        sel = ", ".join(rule.selectors)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.append(Gtk.Label(label=f"🎨 {sel}", xalign=0,
                                css_classes=["control-section-title"]))
        if self.on_open_in_editor and rule.source_file:
            btn_open = Gtk.Button(icon_name="document-open-symbolic")
            btn_open.set_tooltip_text(t("widgets/css_builder_dialog.py:377:39"))
            btn_open.connect("clicked", lambda *_: self.on_open_in_editor(rule.source_file))
            header.append(btn_open)
        if self.ai_engine:
            code_preview = css_ir.render_indented_body(
                css_ir.parse_block(rule.body_raw), "  ")
            btn_explain = Gtk.Button( icon_name="help-about-symbolic")
            btn_explain.set_tooltip_text(t("widgets/css_builder_dialog.py:384:42"))
            btn_explain.connect("clicked", lambda *_: open_explain_dialog(
                self, sel, "css", code_preview, self.ai_engine, log=self.log))
            header.append(btn_explain)
        self._detail_box.append(header)

        rel = (rule.source_file.relative_to(self.project_root)
               if self.project_root and rule.source_file else rule.source_file)
        meta = f"{rel}  ligne {rule.line}"
        if rule.media:
            meta += f"  @media {rule.media}"
        self._detail_box.append(Gtk.Label(label=meta, xalign=0,
                                           css_classes=["dim-label"]))

        self._append_usage_info(rule)

        ok, reason = can_write_css_rule(rule)
        if not ok:
            self._detail_box.append(Gtk.Label(
                label=tf("widgets/css_builder_dialog.py:404:24", reason), xalign=0,
                wrap=True, css_classes=["dim-label"]))
            # Affiche quand même le contenu en lecture seule
            tv = Gtk.TextView(editable=False, monospace=True,
                               cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD)
            tv.get_buffer().set_text(rule.body_raw)
            frame = Gtk.Frame()
            frame.set_child(tv)
            self._detail_box.append(frame)
            return

        # ── éditeur no-code des propriétés ──────────────────────────────────
        nodes = css_ir.parse_block(rule.body_raw)
        editor = CssEditorWidget(nodes)
        editor.set_vexpand(True)
        self._detail_box.append(editor)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        self._detail_box.append(status_lbl)

        def _on_save(*_):
            # new_nodes vient du widget d'édition (GTK) : lu ici, sur le
            # thread principal, AVANT de passer la main au thread
            # d'arrière-plan (write_css_rule_properties + lecture/écriture
            # disque + reparsing complet du fichier CSS) — potentiellement
            # coûteux sur un gros fichier, lancé via async_utils.run_async
            # pour ne jamais geler l'interface pendant l'enregistrement.
            new_nodes = editor.get_nodes()
            raw_lines = [n.raw for n in new_nodes if n.kind == "raw" and n.raw.strip()]
            decl_props = {n.prop: n.value for n in new_nodes
                          if n.kind == "decl" and n.prop}

            def _work():
                # write_css_rule_properties attend un dict ordonné
                # prop→valeur ; reconstruit depuis les nodes éditées.
                write_css_rule_properties(rule, decl_props)
                # Lignes \"raw\" (règles imbriquées, commentaires) : ajoutées
                # après les déclarations si présentes — écriture additive
                # du reste du corps en une deuxième passe.
                if raw_lines:
                    # Relit et réécrit le corps entier pour inclure les raw.
                    src = rule.source_file.read_text(encoding="utf-8", errors="replace")
                    # Recalcule les offsets après la première écriture.
                    rules_fresh = parse_css(src, rule.source_file)
                    fresh = next((r for r in rules_fresh
                                  if r.selectors == rule.selectors
                                  and r.line == rule.line), None)
                    if fresh:
                        _backup(rule.source_file, src)
                        raw_block = "".join(f"  {r}\n" for r in raw_lines)
                        updated = src[:fresh.body_end] + raw_block + src[fresh.body_end:]
                        rule.source_file.write_text(updated, encoding="utf-8")

            def _on_write_done(_result):
                rel2 = (rule.source_file.relative_to(self.project_root)
                        if self.project_root else rule.source_file)
                self.log(tf("widgets/css_builder_dialog.py:r:461:25", sel, rel2))
                status_lbl.set_label(tf("widgets/css_builder_dialog.py:461:39", rel2))
                self._rescan(then=self._rebuild_left_list)

            def _on_write_error(exc):
                if isinstance(exc, TemplateWriteError):
                    status_lbl.set_label(f"❌ {exc}")
                else:
                    status_lbl.set_label(f"❌ {type(exc).__name__} — {exc}")

            run_async(_work, on_done=_on_write_done, on_error=_on_write_error, log=self.log)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/css_builder_dialog.py:474:37"))
        btn_cancel.connect("clicked", lambda *_: self._clear_detail())
        btn_save = Gtk.Button( css_classes=["suggested-action"], icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/css_builder_dialog.py:477:35"))
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        self._detail_box.append(btn_row)
