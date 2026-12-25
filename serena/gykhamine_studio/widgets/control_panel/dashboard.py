"""dashboard — tableau de bord du panneau : une tuile par section (carte), la section s'ouvre au clic.

Habillage seulement : les cartes (et leurs boutons) sont celles de _group_into_cards(), rien n'est recréé."""
from ..responsive import suivre_taille
from ...i18n import t, tf
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk


def _count_buttons(w):
    n, c = 0, w.get_first_child()
    while c is not None:
        n += int(isinstance(c, (Gtk.Button, Gtk.ToggleButton))) + _count_buttons(c)
        c = c.get_next_sibling()
    return n


# Icône de tuile selon le contenu réel de la carte : sans ça, toutes les
# tuiles du tableau de bord affichaient la même icône générique
# "view-grid-symbolic", ce qui les rendait indistinguables les unes des
# autres (même icône, et — avant que les traductions manquantes de
# panel.py:_build ne soient comblées — même libellé "Divers" en repli).
# Un mot-clé du TITRE traduit (déjà distinct depuis ce correctif) suffit à
# retrouver une icône symbolique standard Adwaita pertinente ; jamais
# d'exception si aucun mot-clé ne correspond, on retombe simplement sur
# l'icône générique d'avant.
_ICON_KEYWORDS = (
    # Cartes aux icônes jadis communes (grille générique, lecture, « serveur ») : mots-clés propres, testés AVANT les génériques.
    ("nfs server", "folder-remote-symbolic"), ("serveur nfs", "folder-remote-symbolic"),
    ("nfs client", "folder-download-symbolic"), ("client nfs", "folder-download-symbolic"),
    ("nfs replication", "folder-publicshare-symbolic"), ("réplication nfs", "folder-publicshare-symbolic"),
    ("réplication postgres", "edit-copy-symbolic"), ("postgresql replication", "edit-copy-symbolic"),
    ("réplication redis", "emblem-synchronizing-symbolic"), ("redis replication", "emblem-synchronizing-symbolic"),
    ("project tools", "applications-engineering-symbolic"), ("outils du projet", "applications-engineering-symbolic"),
    ("git", "emblem-shared-symbolic"), ("gnome", "preferences-desktop-display-symbolic"),
    ("coturn", "call-start-symbolic"), ("cluster", "network-workgroup-symbolic"),
    ("docker", "application-x-appliance-symbolic"), ("archive", "media-zip-symbolic"),
    ("session", "network-transmit-receive-symbolic"),
    ("port", "network-transmit-receive-symbolic"),
    ("serveur", "media-playback-start-symbolic"),
    ("server", "media-playback-start-symbolic"),
    ("django", "text-x-python-symbolic"),
    ("configuration", "preferences-system-symbolic"),
    ("statistique", "x-office-spreadsheet-symbolic"),
    ("statistic", "x-office-spreadsheet-symbolic"),
    ("ssl", "channel-secure-symbolic"),
    ("https", "channel-secure-symbolic"),
    ("postgres", "drive-multidisk-symbolic"),
    ("redis", "media-flash-symbolic"),
    ("nfs", "folder-remote-symbolic"),
    ("nginx", "network-server-symbolic"),
    ("ssh", "utilities-terminal-symbolic"),
    ("venv", "package-x-generic-symbolic"),
    ("environnement virtuel", "package-x-generic-symbolic"),
    ("virtual environment", "package-x-generic-symbolic"),
    ("outils", "applications-utilities-symbolic"),
    ("tools", "applications-utilities-symbolic"),
    ("périphérique", "input-gaming-symbolic"),
    ("device", "input-gaming-symbolic"),
    ("pip", "input-gaming-symbolic"),
    ("capsule", "emblem-system-symbolic"),
    ("llama", "brain-symbolic"),
    ("ia locale", "brain-symbolic"),
    ("local ai", "brain-symbolic"),
    ("reconnaissance vocale", "audio-input-microphone-symbolic"),
    ("speech recognition", "audio-input-microphone-symbolic"),
    ("whisper", "audio-input-microphone-symbolic"),
    ("synthèse vocale", "audio-speakers-symbolic"),
    ("text-to-speech", "audio-speakers-symbolic"),
    ("tts", "audio-speakers-symbolic"),
    ("tableau de bord", "video-display-symbolic"),
    ("dashboard", "video-display-symbolic"),
    ("hud", "video-display-symbolic"),
    ("plugin", "application-x-addon-symbolic"),
    ("extension", "application-x-addon-symbolic"),
)


def _icon_for_card(card, title):
    """Icône explicite déjà posée par le code (ex. carte HUD WebView, voir
    webkit_dashboard.py) prioritaire ; sinon, premier mot-clé du titre
    traduit qui correspond ; sinon repli générique inchangé."""
    explicit = getattr(card, "_card_icon", None)
    if explicit:
        return explicit
    low = (title or "").lower()
    for keyword, icon_name in _ICON_KEYWORDS:
        if keyword in low:
            return icon_name
    return "view-grid-symbolic"


# Type de la carte (couleur de la tuile) d'après le titre traduit, comme les icônes : le premier groupe qui correspond gagne ;
# repli = utilitaire système. Les noms de classe CSS (ctrl-type-*) sont définis dans styles.py.
_TYPES = (
    ("commande", ("git", "django", "docker", "gnome", "command")),
    ("utilitaire", ("configuration",)),
    ("serveur", ("serveur", "server", "postgres", "redis", "nfs", "nginx", "coturn", "cluster", "dns")),
    ("outil", ("outil", "tool", "capsule", "llama", "ia locale", "local ai", "whisper", "tts", "speech", "reconnaissance vocale",
               "synthèse vocale", "hud", "tableau de bord", "dashboard", "plugin", "extension")),
)


def _type_for_card(title):
    low = (title or "").lower()
    for nom, mots in _TYPES:
        if any(m in low for m in mots):
            return nom
    return "utilitaire"


class DashboardMixin:
    """Méthodes de ControlPanel : matrice de tuiles (tableau de bord) ↔ section ouverte."""

    def _build_dashboard(self):
        # hexpand=True manquait ici (déjà présent dans le patron équivalent
        # _matrix_flowbox(), voir widgets/responsive.py) : sans lui, ce
        # FlowBox ne réclame que sa largeur naturelle (celle de 2 tuiles,
        # min_children_per_line) auprès de son parent (self, en pleine
        # largeur pourtant — set_hexpand(True)/FILL posés dans __init__) —
        # il restait donc figé, petit, sur la gauche, quelle que soit la
        # largeur réelle du panneau, d'où le tableau de bord qui ne
        # prenait pas toute la largeur et semblait mal redimensionné.
        # halign=CENTER reste volontaire (même patron) : une fois la
        # largeur disponible réclamée via hexpand, il centre les tuiles
        # plutôt que de les tasser à gauche sur une dernière ligne
        # incomplète.
        self._dash_flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, valign=Gtk.Align.START, halign=Gtk.Align.FILL, hexpand=True,
                                      min_children_per_line=2, max_children_per_line=6, row_spacing=12, column_spacing=12)
        for card in self._cards:
            title = card._card_title or t("widgets/control_panel/dashboard.py:fallback:title")
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            box.append(Gtk.Image(icon_name=_icon_for_card(card, title), pixel_size=32))
            box.append(Gtk.Label(label=title, css_classes=["ctrl-tile-title"], wrap=True,
                                 justify=Gtk.Justification.CENTER, max_width_chars=16))   # un titre long passe à la ligne, il n'élargit pas les colonnes
            tile = Gtk.Button(css_classes=["ctrl-tile", "ctrl-type-" + _type_for_card(title)], hexpand=True, child=box, tooltip_text=tf("widgets/control_panel/dashboard.py:29:97", _count_buttons(card)))
            tile.set_halign(Gtk.Align.FILL); tile.set_valign(Gtk.Align.FILL); tile.set_vexpand(True)  # aucune taille fixe : la tuile suit la largeur
            tile.connect("clicked", lambda _b, c=card: self._open_section(c))
            self._dash_flow.append(tile)
        self._dash_legend = Gtk.Box(spacing=8, halign=Gtk.Align.START)   # légende des couleurs
        for nom, _m in _TYPES[:1] + _TYPES[2:] + _TYPES[1:2]:
            self._dash_legend.append(Gtk.Label(label=t("widgets/control_panel/dashboard.py:type:" + nom), css_classes=["ctrl-legend", "ctrl-type-" + nom]))
        self._dash_back = Gtk.Button(icon_name="view-grid-symbolic", halign=Gtk.Align.START, css_classes=["flat"],
                                     tooltip_text=t("widgets/control_panel/dashboard.py:33:51"))
        self._dash_back.connect("clicked", lambda *_: self._show_dashboard())
        suivre_taille(self._dash_flow, self._adapt_dash_columns)
        self.prepend(self._dash_flow)
        self.prepend(self._dash_legend)
        self.prepend(self._dash_back)
        self._show_dashboard()

    def _adapt_dash_columns(self, flow, _clock):
        """5 tuiles par ligne dès que le panneau est assez large ; le nombre ne dépend que de sa largeur, jamais du contenu."""
        width = self.get_width()
        if width > 0:
            cols = max(2, min(5, width // 170))
            if flow.get_max_children_per_line() != cols or flow.get_min_children_per_line() != cols:
                flow.set_max_children_per_line(max(cols, flow.get_min_children_per_line()))
                flow.set_min_children_per_line(cols)
                flow.set_max_children_per_line(cols)
        return True

    def _show_dashboard(self):
        self._dash_flow.set_visible(True); self._dash_legend.set_visible(True)
        self._dash_back.set_visible(False)
        self._cards_flow.set_visible(False)

    def _open_section(self, card):
        self._dash_flow.set_visible(False); self._dash_legend.set_visible(False)
        self._dash_back.set_visible(True)
        self._cards_flow.set_visible(True)
        for c in self._cards:
            c.get_parent().set_visible(c is card)
        card.set_hexpand(True)
        fill = getattr(card, "_gy_fill", False)  # carte HUD (WebView) : prend toute la hauteur ; sinon hauteur naturelle (valign START) comme avant
        self._cards_flow.set_valign(Gtk.Align.FILL if fill else Gtk.Align.START); self._cards_flow.set_vexpand(fill)
        if fill: card.get_parent().set_valign(Gtk.Align.FILL)

    def _reveal_widget(self, widget):
        """Recherche : ouvre la section qui contient `widget` avant de s'y rendre."""
        while widget is not None and not hasattr(widget, "_card_title"):
            widget = widget.get_parent()
        if widget is not None:
            self._open_section(widget)
