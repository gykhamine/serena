"""
Désassembleur binaire — Serena
Utilise objdump pour désassembler un binaire ELF/PE, découpe chaque
fonction/section en blocs, et permet :
  - de réécrire le code en NASM
  - d'expliquer un bloc via l'IA
  - de découper les sections trop longues avec ##-----

Réintégré directement au Panneau de contrôle (n'est plus une extension
de extensions_disponibles/). Le chat IA propriétaire qui existait ici
(appel HTTP direct + prompt système « reverse engineering ») a été
abandonné : les boutons 💡 Expliquer / 🐛 Déboguer / 🔄 Reverse ouvrent
désormais AIExplainDialog via use_dialog.open_explain_dialog, exactement
le même canal que le bouton « Expliquer » des éditeurs no-code — un seul
mécanisme d'explication pour toute l'application (voir use_dialog.py).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
import re, subprocess, threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
gi.require_version("Adw", "1")  # requis par enable_window_controls (config.py)
from gi.repository import Gtk, GtkSource, GLib

from ..config import global_log, set_margins, enable_window_controls
from ..ui_icons import icon_button, glyph_button
from .use_dialog import open_explain_dialog


# ── Constantes ────────────────────────────────────────────────────────
DEFAULT_CHUNK_SIZE = 40   # lignes max par bloc avant découpage
CHUNK_SEP = "##-----"     # délimiteur de découpage


# ══════════════════════════════════════════════════════════════════════
#  Parseur objdump
# ══════════════════════════════════════════════════════════════════════

def run_objdump(binary_path: str) -> str:
    """Lance objdump -d -M intel et retourne la sortie brute."""
    result = subprocess.run(
        ["objdump", "-d", "-M", "intel", binary_path],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or t("widgets/disasm_dialog.py:r:49:52"))
    return result.stdout


def parse_objdump(raw: str, chunk_size: int = DEFAULT_CHUNK_SIZE) -> list[dict]:
    """
    Parse la sortie objdump en blocs.
    Chaque fonction/label devient un bloc de type ASM_SECTION.
    Si le bloc dépasse chunk_size lignes, il est découpé en sous-blocs
    séparés par CHUNK_SEP.

    Retourne une liste de dicts :
      { section, name, addr, lines: [str], is_chunk, chunk_idx }
    """
    blocks = []
    current_section = ""
    current_name = ""
    current_addr = ""
    current_lines: list[str] = []

    # Patterns
    RE_SECTION = re.compile(r'^Disassembly of section (.+):')
    RE_FUNC    = re.compile(r'^([0-9a-f]+)\s+<([^>]+)>:')
    RE_INSN    = re.compile(r'^\s+([0-9a-f]+):\s+([0-9a-f ]+?)\s{2,}(\S.*?)(?:\s+#\s*(.+))?$')

    def flush():
        if not current_lines:
            return
        # Découpage si trop long
        if len(current_lines) <= chunk_size:
            blocks.append({
                "section": current_section,
                "name": current_name,
                "addr": current_addr,
                "lines": list(current_lines),
                "is_chunk": False,
                "chunk_idx": 0,
            })
        else:
            chunks = [
                current_lines[i:i + chunk_size]
                for i in range(0, len(current_lines), chunk_size)
            ]
            for idx, chunk in enumerate(chunks):
                blocks.append({
                    "section": current_section,
                    "name": f"{current_name} [{idx + 1}/{len(chunks)}]",
                    "addr": current_addr,
                    "lines": list(chunk),
                    "is_chunk": True,
                    "chunk_idx": idx,
                })

    for raw_line in raw.splitlines():
        m_sec = RE_SECTION.match(raw_line)
        if m_sec:
            flush()
            current_section = m_sec.group(1).strip()
            current_name = ""
            current_addr = ""
            current_lines = []
            continue

        m_func = RE_FUNC.match(raw_line)
        if m_func:
            flush()
            current_addr = m_func.group(1)
            current_name = m_func.group(2)
            current_lines = []
            continue

        m_insn = RE_INSN.match(raw_line)
        if m_insn:
            addr    = m_insn.group(1)
            opcodes = m_insn.group(2).strip()
            mnemonic_full = m_insn.group(3).strip()
            comment = m_insn.group(4) or ""
            # Sépare mnémonique et opérandes
            parts = mnemonic_full.split(None, 1)
            mnem = parts[0]
            ops  = parts[1] if len(parts) > 1 else ""
            current_lines.append({
                "addr": addr,
                "opcodes": opcodes,
                "mnem": mnem,
                "ops": ops,
                "comment": comment,
            })
        elif raw_line.strip() and current_name:
            # Ligne brute non parsée (data, etc.)
            current_lines.append({
                "addr": "", "opcodes": "", "mnem": raw_line.strip(), "ops": "", "comment": ""
            })

    flush()
    return blocks


def block_to_text(block: dict) -> str:
    """Formate un bloc en texte tabulaire (colonnes alignées)."""
    lines = []
    header = f"; Section: {block['section']}  Fonction: {block['name']}  @{block['addr']}"
    if block["is_chunk"]:
        header += f"  [chunk {block['chunk_idx'] + 1}]"
    lines.append(header)
    lines.append("; " + "-" * 72)
    lines.append(f"; {'ADDR':<12} {'OPCODES':<24} {'MNÉMONIQUE':<10} {'OPÉRANDES':<30} COMMENTAIRE")
    lines.append("; " + "-" * 72)

    for insn in block["lines"]:
        if isinstance(insn, str):
            lines.append(insn)
            continue
        addr    = insn["addr"].ljust(12)
        opcodes = insn["opcodes"].ljust(24)
        mnem    = insn["mnem"].ljust(10)
        ops     = insn["ops"].ljust(30)
        comment = f"# {insn['comment']}" if insn["comment"] else ""
        lines.append(f"  {addr} {opcodes} {mnem} {ops} {comment}".rstrip())

    return "\n".join(lines)


def block_to_nasm(block: dict) -> str:
    """Génère un squelette NASM à partir d'un bloc assembleur."""
    lines = [
        "; Généré par Serena — Désassembleur → NASM",
        f"; Section: {block['section']}  Fonction: {block['name']}",
        "BITS 64",
        "SECTION .text",
        f"global {block['name'].replace('@', '_').replace('-', '_').split('[')[0].strip()}",
        f"{block['name'].replace('@', '_').replace('-', '_').split('[')[0].strip()}:",
    ]
    for insn in block["lines"]:
        if not isinstance(insn, dict) or not insn["mnem"]:
            continue
        if insn["ops"]:
            lines.append(f"    {insn['mnem']:<10} {insn['ops']}")
        else:
            lines.append(f"    {insn['mnem']}")
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════
#  Dialogue principal
# ══════════════════════════════════════════════════════════════════════

class DisasmDialog(Gtk.Window):
    """Désassembleur binaire intégré au Panneau de contrôle."""

    def __init__(self, parent, ai_engine=None, log_callback=None, on_open_in_editor=None):
        super().__init__()
        self.set_transient_for(parent)
        self.set_default_size(1300, 860)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        enable_window_controls(self, t("widgets/disasm_dialog.py:r:205:37"))

        self.ai_engine = ai_engine
        self.log_callback = log_callback or global_log
        self.on_open_in_editor = on_open_in_editor
        self._blocks: list[dict] = []
        self._selected_block: dict | None = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        # ── Barre d'onglets (même pattern que file_panel.py / db_manager_dialog.py :
        # boutons + Gtk.Stack) — le nombre d'onglets suit ce que le dialogue a
        # réellement à montrer, pas un compte fixe.
        nav_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        set_margins(nav_bar, 8)
        self.stack = Gtk.Stack()
        self.stack.set_vexpand(True)

        tabs = [
            ("config", "Configuration", self._build_tab_config()),
            ("bloc",   t("widgets/disasm_dialog.py:v:226:23"), self._build_tab_bloc()),
        ]
        for name, label, widget in tabs:
            self.stack.add_titled(widget, name, label)
        for name, label, _widget in tabs:
            _icon = {"config": "preferences-system-symbolic", "bloc": "document-open-symbolic"}.get(name, "view-grid-symbolic")
            btn = Gtk.Button(icon_name=_icon)
            btn.set_tooltip_text(label)
            btn.add_css_class("flat")
            btn.set_hexpand(True)
            btn.connect("clicked", lambda _b, n=name: self.stack.set_visible_child_name(n))
            nav_bar.append(btn)

        root.append(nav_bar)
        root.append(Gtk.Separator())
        root.append(self.stack)

        # ── Barre de statut (remplace l'ancien chat IA pour les messages
        # d'état — la conversation avec l'IA se fait désormais dans
        # AIExplainDialog, une fenêtre à part, voir _on_explain) ──────────
        self._lbl_status = Gtk.Label(label=t("widgets/disasm_dialog.py:245:44"), xalign=0, css_classes=["dim-label"])
        set_margins(self._lbl_status, 6)
        root.append(Gtk.Separator())
        root.append(self._lbl_status)

    # ── Onglet 1 : configuration + liste des blocs ─────────────────────
    def _build_tab_config(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        cfg_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(cfg_bar, 8)
        cfg_bar.add_css_class("toolbar")

        lbl_bin = Gtk.Label(label=t("widgets/disasm_dialog.py:258:35"), css_classes=["dim-label"])
        self.entry_bin = Gtk.Entry()
        self.entry_bin.set_placeholder_text(t("widgets/disasm_dialog.py:260:45"))
        self.entry_bin.set_hexpand(True)
        btn_browse_bin = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse_bin.set_tooltip_text(t("widgets/disasm_dialog.py:263:41"))
        btn_browse_bin.connect("clicked", self._browse_binary)

        lbl_out = Gtk.Label(label=t("widgets/disasm_dialog.py:266:35"), css_classes=["dim-label"])
        self.entry_out = Gtk.Entry()
        self.entry_out.set_placeholder_text(t("widgets/disasm_dialog.py:268:45"))
        from ..config import work_subdir; self.entry_out.set_text(str(work_subdir("exports", "desassemblage")))   # sortie par défaut : dossier de travail
        self.entry_out.set_width_chars(24)
        btn_browse_out = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse_out.set_tooltip_text(t("widgets/disasm_dialog.py:271:41"))
        btn_browse_out.connect("clicked", self._browse_output)

        lbl_chunk = Gtk.Label(label=t("widgets/disasm_dialog.py:274:37"), css_classes=["dim-label"])
        self.spin_chunk = Gtk.SpinButton()
        adj = Gtk.Adjustment(value=DEFAULT_CHUNK_SIZE, lower=5, upper=500, step_increment=5)
        self.spin_chunk.set_adjustment(adj)
        self.spin_chunk.set_width_chars(4)

        self.btn_disasm = icon_button("disassemble", suggested=True)
        self.btn_disasm.connect("clicked", self._on_disasm)

        for w in (lbl_bin, self.entry_bin, btn_browse_bin,
                  Gtk.Separator(orientation=Gtk.Orientation.VERTICAL),
                  lbl_out, self.entry_out, btn_browse_out,
                  Gtk.Separator(orientation=Gtk.Orientation.VERTICAL),
                  lbl_chunk, self.spin_chunk,
                  Gtk.Separator(orientation=Gtk.Orientation.VERTICAL),
                  self.btn_disasm):
            cfg_bar.append(w)
        box.append(cfg_bar)
        box.append(Gtk.Separator())

        lbl_blocks = Gtk.Label(label=t("widgets/disasm_dialog.py:294:38"), css_classes=["dim-label"])
        lbl_blocks.set_margin_top(6); lbl_blocks.set_margin_bottom(4)
        lbl_blocks.set_xalign(0)
        set_margins(lbl_blocks, 8)
        box.append(lbl_blocks)

        self.search_blocks = Gtk.SearchEntry()
        self.search_blocks.set_placeholder_text(t("widgets/disasm_dialog.py:301:49"))
        set_margins(self.search_blocks, 8)
        self.search_blocks.connect("search-changed", self._on_filter_blocks)
        box.append(self.search_blocks)

        list_scroll = Gtk.ScrolledWindow()
        list_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        list_scroll.set_vexpand(True)
        self._list_box = Gtk.ListBox()
        self._list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._list_box.add_css_class("navigation-sidebar")
        self._list_box.connect("row-selected", self._on_block_selected)
        list_scroll.set_child(self._list_box)
        box.append(list_scroll)

        self._lbl_stats = Gtk.Label(label="—", css_classes=["dim-label"])
        self._lbl_stats.set_margin_top(4); self._lbl_stats.set_margin_bottom(4)
        box.append(self._lbl_stats)

        return box

    # ── Onglet 2 : bloc désassemblé (vue + actions + explication IA) ───
    def _build_tab_bloc(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        block_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(block_bar, 6)

        self._lbl_block_title = Gtk.Label(label=t("widgets/disasm_dialog.py:329:49"), xalign=0)
        self._lbl_block_title.add_css_class("heading")
        self._lbl_block_title.set_hexpand(True)
        block_bar.append(self._lbl_block_title)

        btn_copy = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_copy.add_css_class("ctrl-btn")
        btn_copy.set_tooltip_text(t("widgets/disasm_dialog.py:336:35"))
        btn_copy.connect("clicked", self._on_copy_block)
        block_bar.append(btn_copy)

        btn_save_asm = Gtk.Button( icon_name="document-save-symbolic")
        btn_save_asm.add_css_class("ctrl-btn")
        btn_save_asm.set_tooltip_text(t("widgets/disasm_dialog.py:342:39"))
        btn_save_asm.connect("clicked", lambda *_: self._save_block("asm"))
        block_bar.append(btn_save_asm)

        btn_nasm = Gtk.Button( icon_name="applications-system-symbolic")
        btn_nasm.add_css_class("ctrl-btn-warn")
        btn_nasm.set_tooltip_text(t("widgets/disasm_dialog.py:348:35"))
        btn_nasm.connect("clicked", self._on_to_nasm)
        block_bar.append(btn_nasm)

        btn_save_all = Gtk.Button( icon_name="document-save-symbolic")
        btn_save_all.add_css_class("ctrl-btn")
        btn_save_all.set_tooltip_text(t("widgets/disasm_dialog.py:354:39"))
        btn_save_all.connect("clicked", self._on_save_all)
        block_bar.append(btn_save_all)

        btn_open_block_editor = Gtk.Button( icon_name="view-grid-symbolic")
        btn_open_block_editor.add_css_class("ctrl-btn")
        btn_open_block_editor.set_tooltip_text(t("widgets/disasm_dialog.py:360:48"))
        btn_open_block_editor.connect("clicked", self._on_open_in_block_editor)
        block_bar.append(btn_open_block_editor)

        box.append(block_bar)
        box.append(Gtk.Separator())

        # Boutons d'explication IA — même canal que le bouton 💡 Expliquer
        # des éditeurs no-code (use_dialog.open_explain_dialog /
        # AIExplainDialog), plus de chat/prompt système propres à ce dialogue.
        ia_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(ia_bar, 6)
        for label, preset in [
            ("💡 Expliquer", "Explique ce code assembleur instruction par instruction."),
            (t("widgets/disasm_dialog.py:v:375:13"),  "Identifie les bugs ou comportements suspects dans ce code assembleur."),
            ("🔄 Reverse",   "Fais la rétro-ingénierie de ce code assembleur : explique ce que fait la fonction à haut niveau et propose un équivalent C."),
        ]:
            btn = glyph_button(label, preset)
            btn.add_css_class("ctrl-btn")
            btn.add_css_class("btn-ai")
            btn.connect("clicked", lambda _b, q=preset: self._on_explain(q))
            ia_bar.append(btn)
        box.append(ia_bar)
        box.append(Gtk.Separator())

        block_scroll = Gtk.ScrolledWindow()
        block_scroll.set_vexpand(True)
        block_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self._source_buf = GtkSource.Buffer()
        lang_mgr = GtkSource.LanguageManager.get_default()
        asm_lang = lang_mgr.get_language("asm")
        if asm_lang:
            self._source_buf.set_language(asm_lang)
        sm = GtkSource.StyleSchemeManager.get_default()
        scheme = sm.get_scheme("oblivion") or sm.get_scheme("classic")
        if scheme:
            self._source_buf.set_style_scheme(scheme)
        self._source_view = GtkSource.View.new_with_buffer(self._source_buf)
        self._source_view.set_monospace(True)
        self._source_view.set_show_line_numbers(True)
        self._source_view.set_highlight_current_line(True)
        self._source_view.set_editable(True)
        block_scroll.set_child(self._source_view)
        box.append(block_scroll)

        return box

    # ── Statut (remplace les anciens messages du chat IA) ──────────────
    def _set_status(self, msg: str):
        self._lbl_status.set_label(msg)
        self.log_callback(f"🔬 Disasm : {msg}")

    # ── Navigation fichiers ───────────────────────────────────────────
    def _browse_binary(self, *_):
        d = Gtk.FileDialog(title=t("widgets/disasm_dialog.py:414:34"))
        d.open(self.get_root(), None, self._on_binary_chosen)

    def _on_binary_chosen(self, dialog, result):
        try:
            f = dialog.open_finish(result)
            if f:
                self.entry_bin.set_text(f.get_path())
        except Exception:
            signaler_erreur()

    def _browse_output(self, *_):
        d = Gtk.FileDialog(title=t("widgets/disasm_dialog.py:426:34"))
        d.select_folder(self.get_root(), None, self._on_output_chosen)

    def _on_output_chosen(self, dialog, result):
        try:
            f = dialog.select_folder_finish(result)
            if f:
                self.entry_out.set_text(f.get_path())
        except Exception:
            signaler_erreur()

    # ── Désassemblage ─────────────────────────────────────────────────
    def _on_disasm(self, *_):
        binary = self.entry_bin.get_text().strip()
        if not binary or not Path(binary).exists():
            self._set_status(t("widgets/disasm_dialog.py:r:442:29"))
            return
        self.btn_disasm.set_sensitive(False)
        self.btn_disasm.set_icon_name("emblem-synchronizing-symbolic"); self.btn_disasm.set_tooltip_text(t("widgets/disasm_dialog.py:444:106"))
        self._list_box_clear()
        self._source_buf.set_text("")
        chunk_size = int(self.spin_chunk.get_value())
        threading.Thread(target=self._thread_disasm, args=(binary, chunk_size), daemon=True).start()

    def _thread_disasm(self, binary: str, chunk_size: int):
        try:
            raw = run_objdump(binary)
            blocks = parse_objdump(raw, chunk_size)
            GLib.idle_add(self._on_disasm_done, blocks, binary)
        except Exception as e:
            GLib.idle_add(self._set_status, tf("widgets/disasm_dialog.py:r:457:44", e))
            GLib.idle_add(self._reset_disasm_btn)

    def _on_disasm_done(self, blocks: list, binary: str):
        self._blocks = blocks
        self._reset_disasm_btn()
        self._populate_list(blocks)
        n = len(blocks)
        self._lbl_stats.set_label(tf("widgets/disasm_dialog.py:465:36", n))
        self._set_status(tf("widgets/disasm_dialog.py:r:466:25", n, Path(binary).name))

    def _reset_disasm_btn(self):
        self.btn_disasm.set_sensitive(True)
        self.btn_disasm.set_icon_name("edit-find-symbolic"); self.btn_disasm.set_tooltip_text(t("widgets/disasm_dialog.py:469:95"))

    # ── Liste des blocs ───────────────────────────────────────────────
    def _list_box_clear(self):
        child = self._list_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._list_box.remove(child)
            child = nxt

    def _populate_list(self, blocks: list, filter_text: str = ""):
        self._list_box_clear()
        ft = filter_text.lower()
        for block in blocks:
            label = f"{block['name']}"
            if ft and ft not in label.lower() and ft not in block["section"].lower():
                continue
            row = Gtk.ListBoxRow()
            row._block = block
            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            set_margins(vbox, 4)
            lbl_name = Gtk.Label(label=block["name"], xalign=0)
            lbl_name.add_css_class("body")
            lbl_sec = Gtk.Label(label=f"§ {block['section']}  @{block['addr']}", xalign=0)
            lbl_sec.add_css_class("caption")
            lbl_sec.add_css_class("dim-label")
            vbox.append(lbl_name)
            vbox.append(lbl_sec)
            row.set_child(vbox)
            self._list_box.append(row)

    def _on_filter_blocks(self, entry):
        self._populate_list(self._blocks, entry.get_text())

    def _on_block_selected(self, listbox, row):
        if row is None:
            return
        block = row._block
        self._selected_block = block
        self._lbl_block_title.set_label(
            f"§ {block['section']}  ›  {block['name']}  @{block['addr']}"
        )
        text = block_to_text(block)
        self._source_buf.set_text(text)
        # Bascule automatiquement sur l'onglet du bloc pour éviter un
        # clic supplémentaire après la sélection dans la liste.
        self.stack.set_visible_child_name("bloc")

    # ── Actions bloc ─────────────────────────────────────────────────
    def _get_current_text(self) -> str:
        """Retourne le texte actuellement dans la vue (peut être édité)."""
        buf = self._source_buf
        return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)

    def _on_copy_block(self, *_):
        text = self._get_current_text()
        if text:
            self.get_clipboard().set(text)
            self._set_status(t("widgets/disasm_dialog.py:r:528:29"))

    def _on_to_nasm(self, *_):
        if not self._selected_block:
            self._set_status(t("widgets/disasm_dialog.py:r:532:29"))
            return
        nasm = block_to_nasm(self._selected_block)
        self._source_buf.set_text(nasm)
        # Coloration NASM
        lang_mgr = GtkSource.LanguageManager.get_default()
        lang = lang_mgr.get_language("asm")
        if lang:
            self._source_buf.set_language(lang)
        self._set_status(tf("widgets/disasm_dialog.py:r:541:25", self._selected_block['name']))

    def _save_block(self, mode: str = "asm") -> Path | None:
        out_dir = self.entry_out.get_text().strip()
        if not out_dir:
            self._set_status(t("widgets/disasm_dialog.py:r:546:29"))
            return None
        if not self._selected_block:
            self._set_status(t("widgets/disasm_dialog.py:r:549:29"))
            return None
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r'[^\w\-.]', '_', self._selected_block["name"])
        filename = f"{safe_name}.{'nasm' if mode == 'nasm' else 'asm'}"
        filepath = out_path / filename
        text = self._get_current_text()
        filepath.write_text(text, encoding="utf-8")
        self._set_status(tf("widgets/disasm_dialog.py:r:558:25", filepath))
        return filepath

    def _on_open_in_block_editor(self, *_):
        """Sauvegarde le bloc désassemblé actuellement affiché (objdump) puis
        l'ouvre directement dans l'éditeur de blocs principal de l'appli,
        pour pouvoir l'annoter/le découper comme un fichier de projet."""
        if not self.on_open_in_editor:
            self._set_status(t("widgets/disasm_dialog.py:r:566:29"))
            return
        filepath = self._save_block("asm")
        if filepath:
            self.on_open_in_editor(filepath)
            self._set_status(tf("widgets/disasm_dialog.py:r:571:29", filepath.name))

    def _on_save_all(self, *_):
        out_dir = self.entry_out.get_text().strip()
        if not out_dir:
            self._set_status(t("widgets/disasm_dialog.py:r:576:29"))
            return
        if not self._blocks:
            self._set_status(t("widgets/disasm_dialog.py:r:579:29"))
            return
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        saved = 0
        for block in self._blocks:
            safe_name = re.sub(r'[^\w\-.]', '_', block["name"])
            filepath = out_path / f"{safe_name}.asm"
            filepath.write_text(block_to_text(block), encoding="utf-8")
            saved += 1
        self._set_status(tf("widgets/disasm_dialog.py:r:589:25", saved, out_dir))

    # ── Explication IA (canal partagé) ──────────────────────────────────
    def _on_explain(self, initial_question: str):
        if not self._selected_block:
            self._set_status(t("widgets/disasm_dialog.py:r:594:29"))
            return
        code = self._get_current_text()
        open_explain_dialog(
            self,
            self._selected_block["name"],
            "asm_block",
            code,
            self.ai_engine,
            log=self.log_callback,
            initial_question=initial_question,
        )
