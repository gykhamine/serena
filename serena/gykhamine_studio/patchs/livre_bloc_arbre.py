"""Livre des docstrings : bouton « ouvrir le bloc » ; fiche fichier (explorateur des utilisations) : onglet « Arbre » — idempotent.
Aucun texte en dur : clés i18n fr/en ajoutées ici ; l'arbre se construit paresseusement à partir de fiche()["tree"] (adjacence déjà indexée)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parent.parent

def rw(rel, fn):
    p = R / rel; s = p.read_text(encoding="utf-8"); n = fn(s)
    if n != s: p.write_text(n, encoding="utf-8"); print("modifié", rel)
def once(s, old, new):
    if new in s: return s
    assert s.count(old) == 1, old[:70]
    return s.replace(old, new)

def livre(s):
    return once(s, '''        lien.connect("clicked", lambda *_: self._ouvrir(rel, e["line"]))
        card.append(lien)
''', '''        lien.connect("clicked", lambda *_: self._ouvrir(rel, e["line"]))
        bloc = Gtk.Button(icon_name="view-grid-symbolic", css_classes=["flat"], valign=Gtk.Align.CENTER, tooltip_text=t(K + "btn_open_block"))
        bloc.connect("clicked", lambda *_: self._ouvrir(rel, e["line"]))   # le bloc qui contient la ligne est sélectionné par BlockEditorView.goto_line
        lien.set_hexpand(True)
        ligne = Gtk.Box(spacing=4)
        ligne.append(lien)
        ligne.append(bloc)
        card.append(ligne)
''')
rw("widgets/file_panel/livre_dialog.py", livre)

def fiche_fichier(s):
    s = once(s, "def _bfs(start: str, nxt):", '''def _adjacence(start: str, nxt) -> dict:
    """{fichier: [voisins]} pour `start` et tout fichier atteint depuis lui : de quoi dessiner l'ARBRE (chaque fichier se déplie
    en ses voisins) sans rien recalculer dans l'interface. Les cycles restent dans le graphe ; c'est l'affichage qui les coupe."""
    adj, frontier = {}, [start]
    while frontier:
        suite = []
        for f in frontier:
            if f not in adj:
                adj[f] = nxt(f)
                suite += [n for n in adj[f] if n not in adj]
        frontier = suite
    return adj


def _bfs(start: str, nxt):''')
    return once(s, '        "needs": _bfs(rel, link_out),      # niveaux : de quoi ce fichier dépend, directement ou non\n',
        '        "needs": _bfs(rel, link_out),      # niveaux : de quoi ce fichier dépend, directement ou non\n'
        '        "tree": {"needs": _adjacence(rel, link_out), "impact": _adjacence(rel, link_in)},   # même parcours, en arbre (onglet Arbre)\n')
rw("fiche_fichier.py", fiche_fichier)

def dialog(s):
    s = once(s, 'for name in ("impact", "out", "inn", "defs", "mentions", "diag", "modules"):', 'for name in ("impact", "tree", "out", "inn", "defs", "mentions", "diag", "modules"):')
    s = once(s, '        self._set_title("out", tf("widgets/file_panel/fiche_dialog.py:tab_out", n_uses))\n',
                '        self._set_title("tree", t("widgets/file_panel/fiche_dialog.py:tab_tree"))\n        self._set_title("out", tf("widgets/file_panel/fiche_dialog.py:tab_out", n_uses))\n')
    s = once(s, "        self._render_impact(data)\n        self._render_diag(data[\"diag\"])", "        self._render_impact(data)\n        self._render_tree(data)\n        self._render_diag(data[\"diag\"])")
    return once(s, "    def _edge_sub(self, edges):", '''    # ── onglet Arbre : ce que le fichier utilise / qui l'utilise, en arbre ; un fichier se déplie à la demande (jamais tout d'un coup) ──
    def _tree_node(self, rel, adj, chemin, ouvert=False):
        """Un nœud : flèche (si le fichier a des voisins), nom, nombre de voisins, boutons fiche / ouvrir ; enfants construits au premier dépliage.
        `chemin` = ancêtres : un voisin déjà dans le chemin est un cycle, affiché sans flèche (sinon l'arbre ne finirait jamais)."""
        K = "widgets/file_panel/fiche_dialog.py:"
        enfants = adj.get(rel, [])
        node = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        tete = Gtk.Box(spacing=4)
        fleche = Gtk.ToggleButton(icon_name="pan-end-symbolic", css_classes=["flat"], valign=Gtk.Align.CENTER, tooltip_text=t(K + "tree_toggle"), sensitive=bool(enfants) and rel not in chemin)
        tete.append(fleche)
        sub = tf(K + "tree_count", len(enfants)) if enfants else ""
        if rel in chemin:
            sub = t(K + "tree_cycle")
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        col.append(Gtk.Label(label=rel, xalign=0, wrap=True, wrap_mode=Pango.WrapMode.CHAR))
        if sub:
            col.append(Gtk.Label(label=sub, xalign=0, css_classes=["dim-label", "caption"]))
        tete.append(col)
        tete.append(self._icon_btn("dialog-information-symbolic", t(K + "btn_fiche"), lambda *_b, r=rel: self._goto(r)))
        tete.append(self._icon_btn("document-edit-symbolic", t(K + "btn_open"), lambda *_b, r=rel: self._open(r)))
        node.append(tete)
        if enfants and rel not in chemin:
            sous = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_start=22, visible=False)
            node.append(sous)
            etat = {"fait": False}

            def _bascule(b):
                if b.get_active() and not etat["fait"]:
                    etat["fait"] = True
                    for c in enfants:
                        sous.append(self._tree_node(c, adj, chemin | {rel}))
                b.set_icon_name("pan-down-symbolic" if b.get_active() else "pan-end-symbolic")
                sous.set_visible(b.get_active())
            fleche.connect("toggled", _bascule)
            if ouvert:
                fleche.set_active(True)
        return node

    def _render_tree(self, data):
        page, K = self.pages["tree"], "widgets/file_panel/fiche_dialog.py:"
        page.append(self._note(t(K + "tree_hint")))
        for cle, vide, titre in (("needs", "needs_none", "tree_needs_head"), ("impact", "impact_none", "tree_impact_head")):
            adj = data["tree"][cle]
            page.append(self._heading(t(K + titre)))
            page.append(self._tree_node(data["rel"], adj, frozenset(), ouvert=True) if adj.get(data["rel"]) else self._note(t(K + vide)))

    def _edge_sub(self, edges):''')
rw("widgets/file_panel/fiche_dialog.py", dialog)

TXT = {"fr": {"tab_tree": "Arbre", "tree_hint": "Chaque fichier se déplie pour montrer ce qu'il utilise, ou ce qui l'utilise, niveau après niveau.",
              "tree_needs_head": "Ce fichier utilise (arbre)", "tree_impact_head": "Ce fichier est utilisé par (arbre)",
              "tree_count": "{0} fichier(s)", "tree_cycle": "cycle : déjà présent plus haut", "tree_toggle": "Déplier / replier"},
       "en": {"tab_tree": "Tree", "tree_hint": "Each file expands to show what it uses, or what uses it, level by level.",
              "tree_needs_head": "This file uses (tree)", "tree_impact_head": "This file is used by (tree)",
              "tree_count": "{0} file(s)", "tree_cycle": "cycle: already shown above", "tree_toggle": "Expand / collapse"}}
OPEN = {"fr": "Ouvrir le bloc dans l'éditeur de blocs", "en": "Open the block in the block editor"}
for lang in ("fr", "en"):
    kv = {"widgets/file_panel/fiche_dialog.py:" + k: v for k, v in TXT[lang].items()}
    kv["widgets/file_panel/livre_dialog.py:btn_open_block"] = OPEN[lang]
    p = R / "i18n_defaults" / f"{lang}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    if any(d.get(k) != v for k, v in kv.items()):
        d.update(kv); p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"); print("modifié", p.name)
