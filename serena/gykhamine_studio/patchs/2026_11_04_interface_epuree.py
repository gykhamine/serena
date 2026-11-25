"""Interface épurée au premier démarrage (2026-11-04) — idempotent.
Header -> logo + un bouton-panneau ; flèches masquer/afficher (no-code, plugins, boutons du file panel) ;
3 boutons de vues enveloppés dans un bandeau à bordures colorées."""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
def rw(rel, fn):
    p = R / rel; s = p.read_text(encoding="utf-8"); n = fn(s)
    if n != s: p.write_text(n, encoding="utf-8"); print("modifié", rel)
def once(s, old, new):
    if new in s: return s
    assert s.count(old) == 1, old[:60]
    return s.replace(old, new)

# ── ui_icons.py : clés + aide « petite flèche » partagée ──────────────────────────────
def ui(s):
    s = once(s, '    # Édition / gestion de fichiers et d\'entités\n',
      '    "hdr_panel":           ("open-menu-symbolic", "ui_icons.py:hdr_panel"),\n'
      '    "panel_expand":        ("pan-down-symbolic", "ui_icons.py:panel_expand"),\n'
      '    "panel_collapse":      ("pan-up-symbolic", "ui_icons.py:panel_collapse"),\n'
      '    # Édition / gestion de fichiers et d\'entités\n')
    if "def collapse_toggle" not in s:
        s = once(s, "def icon_toggle_button(", '''def collapse_toggle(*targets, shown: bool = False, css_classes=None) -> Gtk.Button:
    """Petite flèche qui affiche/masque `targets` (masqués par défaut) ; icône et infobulle suivent l'état."""
    btn = icon_button("panel_expand", css_classes=["flat", "gy-collapse-btn"] + list(css_classes or []))
    def _sync():
        icon, tip = resolve("panel_collapse" if targets[0].get_visible() else "panel_expand")
        btn.set_icon_name(icon); btn.set_tooltip_text(tip)
    def _click(*_):
        vis = not targets[0].get_visible()
        for w in targets: w.set_visible(vis)
        _sync()
    for w in targets: w.set_visible(shown)
    btn.connect("clicked", _click); _sync()
    return btn


def icon_toggle_button(''')
    return s
rw("ui_icons.py", ui)

# ── styles.py ────────────────────────────────────────────────────────────────────────
def css(s):
    if ".gy-band" in s: return s
    add = '''
/* Bandeau des 3 vues (explorateur / panneau de contrôle / terminal) : bordures colorées symboliques,
   comme les badges de blocs (.badge-*) ; flèches masquer/afficher (.gy-collapse-btn). */
.gy-band { margin: 2px 3px; padding: 2px; border-radius: 8px; background-color: #222427; }
.gy-band-cell { border: 2px solid #3a3e43; border-radius: 6px; margin: 2px 0; }
.gy-band-files { border-color: #3498db; }
.gy-band-ctrl { border-color: #e67e22; }
.gy-band-term { border-color: #2ecc71; }
.gy-collapse-btn { min-height: 18px; min-width: 24px; padding: 0; border-radius: 0; color: #9aa0a6; }
.gy-collapse-btn:hover { color: #ffffff; background-color: #2f6fed33; }
'''
    i = s.rfind('"""')  # CSS = chaîne triple-quotée : on insère avant la fermeture finale
    return s[:i] + add + s[i:]
rw("styles.py", css)

# ── widgets/activity_bar.py ──────────────────────────────────────────────────────────
def ab(s):
    s = once(s, "from ..ui_icons import glyph_button, set_glyph", "from ..ui_icons import glyph_button, set_glyph, collapse_toggle")
    # bandeau : 3 boutons, chacun dans sa cellule à bordure colorée
    s = once(s, '''        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.append(top)
        if on_toggle_explorer is not None:
            self._add_button(top, "📁", t("widgets/activity_bar.py:g:58:42"), on_toggle_explorer)
        if on_toggle_panel is not None:
            self._add_button(top, "🧰", t("widgets/activity_bar.py:g:59:42"), on_toggle_panel)
        if on_toggle_terminal is not None:
            self._add_button(top, "🖥", t("widgets/activity_bar.py:r:62:42"), on_toggle_terminal)
        self._add_separator(top)
''', '''        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        top.add_css_class("gy-band")  # bandeau commun ; une cellule à bordure colorée par vue
        self.append(top)
        for _cb, _ic, _key, _cls in ((on_toggle_explorer, "📁", "widgets/activity_bar.py:g:58:42", "gy-band-files"),
                                     (on_toggle_panel, "🧰", "widgets/activity_bar.py:g:59:42", "gy-band-ctrl"),
                                     (on_toggle_terminal, "🖥", "widgets/activity_bar.py:r:62:42", "gy-band-term")):
            if _cb is not None:
                _cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); _cell.add_css_class("gy-band-cell"); _cell.add_css_class(_cls)
                self._add_button(_cell, _ic, t(_key), _cb); top.append(_cell)
''')
    # no-code : masqué par défaut derrière une flèche
    s = once(s, "        self.append(no_code_scroller)\n",
      "        self.append(collapse_toggle(no_code_scroller))  # flèche : constructeurs no-code masqués au démarrage\n        self.append(no_code_scroller)\n")
    s = once(s, '''            bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            self.append(bottom)
            self._add_separator(bottom)
            self._add_button(bottom, "⚙",''', '''            bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            bottom.set_vexpand(True); bottom.set_valign(Gtk.Align.END)  # reste en bas même quand les no-code sont masqués
            self.append(bottom)
            self._add_separator(bottom)
            self._add_button(bottom, "⚙",''')
    # plugins : tout (liste + bas de barre) derrière une flèche, masqué par défaut
    s = once(s, '''        scroller.set_child(self._plugins_box)
        self.append(scroller)
''', '''        scroller.set_child(self._plugins_box)
        self._arrow = None  # posée après la construction de `bottom` (voir plus bas)
        self.append(scroller)
''')
    s = once(s, '''        self._api_switch, self._api_config_btn = self._build_toggle_group(''',
      '''        self._arrow = collapse_toggle(scroller, bottom)  # plugins masqués au démarrage
        self.prepend(self._arrow)
        self._api_switch, self._api_config_btn = self._build_toggle_group(''')
    return s
rw("widgets/activity_bar.py", ab)

# ── file panel : boutons derrière une flèche ─────────────────────────────────────────
def fp(s):
    s = once(s, "from ...ui_icons import set_glyph, icon_button, resolve", "from ...ui_icons import set_glyph, icon_button, resolve, collapse_toggle")
    s = once(s, "        self.append(nav_bar)\n",
      "        _arrow = collapse_toggle(nav_bar); _arrow.set_hexpand(True)  # boutons du panneau masqués au démarrage\n        self.append(_arrow)\n        self.append(nav_bar)\n")
    return s
rw("widgets/file_panel/panel.py", fp)

# ── app/core.py : en-tête = logo + bouton-panneau ────────────────────────────────────
def core(s):
    if "def _build_header_panel" in s: return s  # déjà appliqué
    s = once(s, "        logo_box.append(btn_home)\n", "        header.pack_start(btn_home)  # coin : logo + bouton-panneau seulement\n")
    a = s.index("        # ── Boutons .gyboard directement à côté du logo ──")
    b = s.index("        header.set_title_widget(logo_box)\n") + len("        header.set_title_widget(logo_box)\n")
    if a < b: s = s[:a] + "        header.set_title_widget(Gtk.Box())  # titre vide : rien d'autre dans l'en-tête\n" + s[b:]
    a = s.index("        btn_open = Gtk.Button(icon_name=\"folder-open-symbolic\")\n        btn_open.set_tooltip_text(t(\"app.py:166:37\"))")
    b = s.index("        header.pack_start(btn_clone)\n") + len("        header.pack_start(btn_clone)\n")
    s = s[:a] + s[b:]
    old = "        header.pack_end(self.token_counter)\n        header.pack_end(zoom_control())  # taille du texte réglable partout (text_zoom.py)\n"
    new = '''        self._build_header_panel(header)  # tous les anciens boutons de l'en-tête : un seul panneau
'''
    s = once(s, old, new)
    if "def _build_header_panel" not in s:
        s = once(s, "    def _build_main_window(self, app):", '''    def _build_header_panel(self, header):
        """Bouton-panneau à côté du logo : ouvre la liste de toutes les actions de l'en-tête (libellés i18n)."""
        from ..ui_icons import resolve
        pop = Gtk.Popover(); col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for icon, key, cb, css in (
            ("folder-open-symbolic", "app.py:166:37", self._open_project_dialog, "suggested-action"),
            ("document-new-symbolic", "app/core.py:423:42", self._open_new_project_dialog, None),
            ("software-update-available-symbolic", "app/core.py:429:38", self._install_agentgy, "destructive-action"),
            ("edit-copy-symbolic", "app.py:172:36", self._open_clone_dialog, None),
            ("folder-open-symbolic", "app.py:107:47", self._open_gyboard_dialog, None),
            ("document-save-symbolic", "app.py:113:47", self._save_to_gyboard, None),
            ("package-x-generic-symbolic", "app.py:119:49", self._export_project_as_gyboard, None)):
            txt = t(key); row = Gtk.Button(css_classes=["flat"] + ([css] if css else []))
            rb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8); rb.append(Gtk.Image.new_from_icon_name(icon))
            rb.append(Gtk.Label(label=txt, xalign=0, hexpand=True, ellipsize=3, max_width_chars=34))
            row.set_child(rb); row.set_tooltip_text(txt)
            row.connect("clicked", lambda b, c=cb: (pop.popdown(), c(b))); col.append(row)
        col.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        tools = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)  # compteur de tokens + taille du texte
        tools.append(self.token_counter); tools.append(zoom_control()); col.append(tools)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sc.set_propagate_natural_width(True); sc.set_propagate_natural_height(True)
        sc.set_min_content_width(240); sc.set_min_content_height(60); sc.set_max_content_height(480); sc.set_child(col)
        pop.set_child(sc)
        btn_web = Gtk.Button(icon_name="applications-internet-symbolic", css_classes=["flat"])  # navigateur : reste avec le logo
        btn_web.set_tooltip_text(t("app/core.py:400:42")); btn_web.connect("clicked", self._open_embedded_browser)
        header.pack_start(btn_web)
        icon, tip = resolve("hdr_panel")
        mb = Gtk.MenuButton(popover=pop, icon_name=icon, css_classes=["flat"]); mb.set_tooltip_text(tip)
        header.pack_start(mb)

    def _build_main_window(self, app):''')
    return s
rw("app/core.py", core)

# ── i18n fr/en ───────────────────────────────────────────────────────────────────────
NEW = {"ui_icons.py:hdr_panel": ("Menu : toutes les actions de l'en-tête", "Menu: all header actions"),
       "ui_icons.py:panel_expand": ("Afficher les boutons", "Show buttons"),
       "ui_icons.py:panel_collapse": ("Masquer les boutons", "Hide buttons")}
for i, lang in enumerate(("fr", "en")):
    p = R / "i18n_defaults" / f"{lang}.json"; d = json.loads(p.read_text(encoding="utf-8"))
    if any(k not in d for k in NEW):
        for k, v in NEW.items(): d.setdefault(k, v[i])
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"); print("i18n", lang)
