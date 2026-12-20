#!/usr/bin/env python3
"""Génère plugin_template/GTK.md et GTK.en.md (et leur variante serena_extension_template/) : dictionnaire GTK « élément -> code » copié dans chaque plugin et chaque extension créés.

Pour compléter le dictionnaire : ajouter une ligne `Élément ¦ FR ¦ EN ¦ code` dans la section voulue (ou une recette dans RECIPES),
puis relancer : python3 scripts/generer_gtk_dictionnaire.py
Aucun GTK requis. Les fichiers générés ne s'éditent pas à la main.
"""
# Chaque entrée : "Élément ¦ FR ¦ EN ¦ code"  (code sur une ligne, sans « | » ; w = le widget)
S = []

S.append(("Imports et versions des bibliothèques", "Imports and library versions",
"`gi.require_version` doit précéder l'import. GTK 4 : jamais de `Gtk 3`, jamais `WebKit2` (c'est `WebKit` 6.0).",
"`gi.require_version` must come before the import. GTK 4 only: never `Gtk 3`, never `WebKit2` (it is `WebKit` 6.0).", """
Gtk ¦ Boîte à outils GTK 4 (widgets, fenêtres, contrôleurs) ¦ GTK 4 toolkit (widgets, windows, controllers) ¦ gi.require_version("Gtk","4.0"); from gi.repository import Gtk
Gdk ¦ Affichage, clavier, souris, presse-papiers, couleurs RGBA, textures ¦ Display, keyboard, mouse, clipboard, RGBA colours, textures ¦ gi.require_version("Gdk","4.0"); from gi.repository import Gdk
Gsk ¦ Nœuds de rendu (utilisés par Gtk.Snapshot) ¦ Render nodes (used by Gtk.Snapshot) ¦ gi.require_version("Gsk","4.0"); from gi.repository import Gsk
Graphene ¦ Points, rectangles, matrices 3D pour Snapshot ¦ Points, rectangles, 3D matrices for Snapshot ¦ gi.require_version("Graphene","1.0"); from gi.repository import Graphene
Adw ¦ Libadwaita : widgets modernes adaptatifs, préférences, toasts, thèmes ¦ Libadwaita: modern adaptive widgets, preferences, toasts, themes ¦ gi.require_version("Adw","1"); from gi.repository import Adw
GtkSource ¦ Éditeur de code (coloration, numéros de ligne, recherche, complétion) ¦ Code editor (highlighting, line numbers, search, completion) ¦ gi.require_version("GtkSource","5"); from gi.repository import GtkSource
WebKit ¦ Navigateur intégré (WebView) pour GTK 4 ¦ Embedded browser (WebView) for GTK 4 ¦ gi.require_version("WebKit","6.0"); from gi.repository import WebKit
Gio ¦ Fichiers, actions, menus, modèles de liste, sous-processus, D-Bus, réglages ¦ Files, actions, menus, list models, subprocess, D-Bus, settings ¦ from gi.repository import Gio
GLib ¦ Boucle principale, minuteries, threads, variants, chemins ¦ Main loop, timers, threads, variants, paths ¦ from gi.repository import GLib
GObject ¦ Système d'objets : propriétés, signaux, liaisons ¦ Object system: properties, signals, bindings ¦ from gi.repository import GObject
Pango ¦ Mise en page du texte, polices, attributs ¦ Text layout, fonts, attributes ¦ gi.require_version("Pango","1.0"); from gi.repository import Pango
PangoCairo ¦ Texte Pango dans un contexte cairo ¦ Pango text on a cairo context ¦ gi.require_version("PangoCairo","1.0"); from gi.repository import PangoCairo
cairo ¦ Dessin 2D vectoriel (pycairo, pas gi) ¦ 2D vector drawing (pycairo, not gi) ¦ import cairo
GdkPixbuf ¦ Chargement/redimensionnement d'images bitmap ¦ Bitmap image loading/scaling ¦ gi.require_version("GdkPixbuf","2.0"); from gi.repository import GdkPixbuf
Gst ¦ GStreamer : audio/vidéo ¦ GStreamer: audio/video ¦ gi.require_version("Gst","1.0"); from gi.repository import Gst; Gst.init(None)
Poppler ¦ Rendu des PDF ¦ PDF rendering ¦ gi.require_version("Poppler","0.18"); from gi.repository import Poppler
Vte ¦ Terminal intégré (GTK 4) ¦ Embedded terminal (GTK 4) ¦ gi.require_version("Vte","3.91"); from gi.repository import Vte
Soup ¦ Client/serveur HTTP (libsoup 3) ¦ HTTP client/server (libsoup 3) ¦ gi.require_version("Soup","3.0"); from gi.repository import Soup
Rsvg ¦ Rendu SVG ¦ SVG rendering ¦ gi.require_version("Rsvg","2.0"); from gi.repository import Rsvg
Secret ¦ Trousseau de mots de passe ¦ Password keyring ¦ gi.require_version("Secret","1"); from gi.repository import Secret
Test d'import ¦ Vérifier qu'une bibliothèque est présente sans planter ¦ Check a library exists without crashing ¦ try: gi.require_version("Vte","3.91") ⏎ except ValueError: Vte = None
"""))

S.append(("GObject : propriétés, signaux, liaisons, sous-classes", "GObject: properties, signals, bindings, subclasses",
"Tout widget est un GObject : mêmes outils partout.", "Every widget is a GObject: same tools everywhere.", """
Lire une propriété ¦ Valeur d'une propriété (tirets → souligné avec .props) ¦ Read a property (dashes → underscores with .props) ¦ w.get_property("hexpand"); w.props.hexpand; w.get_hexpand()
Écrire une propriété ¦ Modifier une propriété ¦ Set a property ¦ w.set_property("hexpand", True); w.props.hexpand = True
Créer avec propriétés ¦ Construire avec propriétés nommées ¦ Construct with named properties ¦ Gtk.Button(label="OK", hexpand=True)
connect ¦ Brancher un gestionnaire sur un signal (renvoie un id) ¦ Attach a handler to a signal (returns an id) ¦ hid = w.connect("clicked", self.on_click, user_data)
connect_after ¦ Exécuter après le gestionnaire par défaut ¦ Run after the default handler ¦ w.connect_after("key-pressed", cb)
notify::prop ¦ Réagir au changement d'une propriété ¦ React to a property change ¦ w.connect("notify::visible", lambda o, pspec: print(o.get_visible()))
disconnect ¦ Retirer un gestionnaire ¦ Remove a handler ¦ w.disconnect(hid)
handler_block / unblock ¦ Suspendre un gestionnaire (éviter les boucles) ¦ Suspend a handler (avoid loops) ¦ w.handler_block(hid); w.set_active(True); w.handler_unblock(hid)
emit ¦ Émettre un signal à la main ¦ Emit a signal by hand ¦ w.emit("clicked")
freeze_notify ¦ Grouper les notifications ¦ Batch notifications ¦ w.freeze_notify(); ...; w.thaw_notify()
bind_property ¦ Lier deux propriétés (SYNC_CREATE, BIDIRECTIONAL, INVERT_BOOLEAN) ¦ Bind two properties (SYNC_CREATE, BIDIRECTIONAL, INVERT_BOOLEAN) ¦ a.bind_property("active", b, "sensitive", GObject.BindingFlags.SYNC_CREATE)
bind_property_full ¦ Liaison avec fonction de transformation ¦ Binding with transform function ¦ a.bind_property("value", lbl, "label", 0, lambda b, v: f"{v:.0f}")
GObject.Property ¦ Déclarer une propriété sur sa classe ¦ Declare a property on your class ¦ @GObject.Property(type=str, default="") ⏎ def nom(self): return self._nom
GObject.Signal ¦ Déclarer un signal personnalisé ¦ Declare a custom signal ¦ @GObject.Signal(arg_types=(int,)) ⏎ def change(self, valeur): pass
Sous-classe ¦ Classe dérivée d'un widget ¦ Subclass a widget ¦ class Mon(Gtk.Box): __gtype_name__ = "Mon"; def __init__(self): super().__init__(orientation=Gtk.Orientation.VERTICAL)
Override virtuel ¦ Surcharger une méthode virtuelle (préfixe do_) ¦ Override a virtual method (do_ prefix) ¦ def do_snapshot(self, snapshot): Gtk.Widget.do_snapshot(self, snapshot)
GObject.Object ¦ Objet de données simple pour les modèles de liste ¦ Plain data object for list models ¦ class Ligne(GObject.Object): nom = GObject.Property(type=str)
Gtk.Template ¦ Lier une classe à un fichier/chaîne .ui ¦ Bind a class to a .ui file/string ¦ @Gtk.Template(string=XML) ⏎ class W(Gtk.Box): __gtype_name__ = "W"
Template.Child ¦ Récupérer un enfant déclaré dans le .ui ¦ Get a child declared in the .ui ¦ bouton = Gtk.Template.Child("bouton")
Template.Callback ¦ Gestionnaire nommé dans le .ui ¦ Named handler in the .ui ¦ @Gtk.Template.Callback() ⏎ def on_click(self, btn): ...
GObject.Value ¦ Valeur typée générique ¦ Generic typed value ¦ v = GObject.Value(str, "x"); v.get_string()
Types ¦ Constantes de types pour propriétés et modèles ¦ Type constants for properties and models ¦ GObject.TYPE_STRING, TYPE_INT, TYPE_BOOLEAN, TYPE_DOUBLE, TYPE_PYOBJECT
Référence faible ¦ Éviter les cycles de références (fuite mémoire) ¦ Avoid reference cycles (memory leaks) ¦ import weakref; ref = weakref.ref(self); w.connect("clicked", lambda *_: ref() and ref().on_click())
"""))

S.append(("Application, fenêtres, actions, menus", "Application, windows, actions, menus",
"Un plugin reçoit sa fenêtre parente de l'application : on crée des `Gtk.Window`/`Adw.Window` transitoires, jamais un second `Gtk.Application`.",
"A plugin receives its parent window from the host: create transient `Gtk.Window`/`Adw.Window`, never a second `Gtk.Application`.", """
Gtk.Application ¦ Cycle de vie d'une appli (application_id, run, signaux activate/startup/shutdown/open) ¦ App lifecycle (application_id, run, activate/startup/shutdown/open signals) ¦ app = Gtk.Application(application_id="org.ex.App"); app.connect("activate", lambda a: Fenetre(a).present()); app.run(None)
Gtk.ApplicationWindow ¦ Fenêtre liée à l'appli (menus, raccourcis) ¦ App-bound window (menus, shortcuts) ¦ win = Gtk.ApplicationWindow(application=app, title="T")
Gtk.Window ¦ Fenêtre simple ¦ Plain window ¦ win = Gtk.Window(title="T", default_width=800, default_height=600)
set_child ¦ Contenu unique de la fenêtre ¦ Single window content ¦ win.set_child(box)
set_title / set_titlebar ¦ Titre ; barre de titre personnalisée (HeaderBar) ¦ Title; custom title bar (HeaderBar) ¦ win.set_title("T"); win.set_titlebar(Gtk.HeaderBar())
set_default_size ¦ Taille initiale ¦ Initial size ¦ win.set_default_size(900, 600)
maximize / fullscreen ¦ Agrandir / plein écran (et unmaximize/unfullscreen) ¦ Maximize / fullscreen (and unmaximize/unfullscreen) ¦ win.maximize(); win.fullscreen()
present / close / destroy ¦ Afficher au premier plan ; fermer ; détruire ¦ Show on top; close; destroy ¦ win.present(); win.close(); win.destroy()
set_modal / set_transient_for ¦ Dialogue modal attaché à un parent ¦ Modal dialog tied to a parent ¦ dlg.set_modal(True); dlg.set_transient_for(parent)
set_hide_on_close ¦ Masquer au lieu de détruire à la fermeture ¦ Hide instead of destroy on close ¦ win.set_hide_on_close(True)
close-request ¦ Intercepter la fermeture (True = bloquer) ¦ Intercept closing (True = block) ¦ win.connect("close-request", lambda w: False)
set_resizable / set_decorated ¦ Redimensionnable ; décorations ¦ Resizable; decorations ¦ win.set_resizable(False); win.set_decorated(False)
set_default_widget / set_focus ¦ Bouton par défaut (Entrée) ; widget focalisé ¦ Default button (Enter); focused widget ¦ win.set_default_widget(btn); win.set_focus(entry)
is_active / is_maximized ¦ État de la fenêtre ¦ Window state ¦ win.is_active(); win.is_maximized(); win.is_fullscreen()
get_surface / get_native ¦ Surface Gdk sous-jacente ¦ Underlying Gdk surface ¦ w.get_native().get_surface()
Gio.SimpleAction ¦ Action nommée (menus, raccourcis, boutons) ¦ Named action (menus, shortcuts, buttons) ¦ a = Gio.SimpleAction.new("ouvrir", None); a.connect("activate", cb); win.add_action(a)
Action avec état ¦ Action à valeur (booléen/chaîne) ¦ Stateful action (bool/string) ¦ Gio.SimpleAction.new_stateful("mode", GLib.VariantType("s"), GLib.Variant("s","a"))
set_accels_for_action ¦ Raccourci clavier d'une action ¦ Keyboard accelerator for an action ¦ app.set_accels_for_action("win.ouvrir", ["<Primary>o"])
action_name ¦ Lier un bouton à une action ¦ Bind a button to an action ¦ Gtk.Button(label="Ouvrir", action_name="win.ouvrir")
Gio.Menu ¦ Modèle de menu déclaratif ¦ Declarative menu model ¦ m = Gio.Menu(); m.append("Ouvrir", "win.ouvrir"); m.append_section(None, autre)
Gio.MenuItem ¦ Entrée de menu détaillée (icône, cible) ¦ Detailed menu item (icon, target) ¦ it = Gio.MenuItem.new("Ouvrir","win.ouvrir"); m.append_item(it)
set_menubar ¦ Barre de menus de l'appli ¦ Application menu bar ¦ app.set_menubar(menu_model)
Gtk.ShortcutsWindow ¦ Fenêtre d'aide aux raccourcis ¦ Shortcuts help window ¦ défini en XML Gtk.Builder (ShortcutsSection/Group/Shortcut)
Adw.Application ¦ Application avec init Libadwaita (thème, style manager) ¦ App with Libadwaita init (theme, style manager) ¦ app = Adw.Application(application_id="org.ex.App")
Adw.ApplicationWindow ¦ Fenêtre Libadwaita (contenu via set_content, pas de titlebar GTK) ¦ Libadwaita window (content via set_content, no GTK titlebar) ¦ win = Adw.ApplicationWindow(application=app); win.set_content(Adw.ToolbarView())
hold / release ¦ Garder l'appli vivante sans fenêtre ¦ Keep app alive without window ¦ app.hold(); ...; app.release()
Gtk.Settings ¦ Réglages globaux (thème sombre, police, animations) ¦ Global settings (dark theme, font, animations) ¦ s = Gtk.Settings.get_default(); s.set_property("gtk-application-prefer-dark-theme", True)
Gdk.Display ¦ Écran courant, presse-papiers, moniteurs ¦ Current display, clipboard, monitors ¦ d = Gdk.Display.get_default(); d.get_monitors(); d.get_clipboard()
Gdk.Monitor ¦ Géométrie d'un moniteur ¦ Monitor geometry ¦ m = d.get_monitors().get_item(0); r = m.get_geometry(); r.width, r.height
"""))

S.append(("Propriétés et méthodes communes à tous les widgets (Gtk.Widget)", "Properties and methods common to all widgets (Gtk.Widget)",
"Valables pour TOUS les widgets ci-dessous.", "Valid for ALL widgets below.", """
visible ¦ Afficher/masquer (GTK 4 : plus de show_all) ¦ Show/hide (GTK 4: no more show_all) ¦ w.set_visible(False); w.get_visible(); w.is_visible()
sensitive ¦ Activé/grisé ¦ Enabled/greyed out ¦ w.set_sensitive(False)
hexpand / vexpand ¦ Prendre l'espace libre ¦ Take free space ¦ w.set_hexpand(True); w.set_vexpand(True)
halign / valign ¦ Alignement : START, CENTER, END, FILL, BASELINE ¦ Alignment: START, CENTER, END, FILL, BASELINE ¦ w.set_halign(Gtk.Align.CENTER)
Marges ¦ Marges extérieures ¦ Outer margins ¦ w.set_margin_top(8); set_margin_bottom/start/end
size_request ¦ Taille minimale demandée (-1 = auto) ¦ Requested minimum size (-1 = auto) ¦ w.set_size_request(200, -1)
css_classes ¦ Classes CSS du widget ¦ Widget CSS classes ¦ w.add_css_class("suggested-action"); w.remove_css_class("x"); w.set_css_classes(["a","b"]); w.has_css_class("a")
css_name / name ¦ Nom de nœud CSS / identifiant (#id) ¦ CSS node name / identifier (#id) ¦ w.set_name("ma-zone"); w.get_css_name()
tooltip ¦ Info-bulle texte ou balisée ¦ Text or markup tooltip ¦ w.set_tooltip_text("Aide"); w.set_tooltip_markup("<b>Aide</b>")
opacity ¦ Transparence 0..1 ¦ Transparency 0..1 ¦ w.set_opacity(0.5)
overflow ¦ Rogner le contenu (HIDDEN) ¦ Clip content (HIDDEN) ¦ w.set_overflow(Gtk.Overflow.HIDDEN)
focusable ¦ Peut recevoir le focus ¦ Can receive focus ¦ w.set_focusable(True); w.grab_focus(); w.has_focus(); w.is_focus()
can_target ¦ Reçoit/ignore les clics ¦ Receives/ignores clicks ¦ w.set_can_target(False)
cursor ¦ Curseur de souris ¦ Mouse cursor ¦ w.set_cursor_from_name("pointer")
Parenté ¦ Naviguer dans l'arbre ¦ Walk the tree ¦ w.get_parent(); w.get_root(); w.get_ancestor(Gtk.Window); w.get_first_child(); w.get_last_child(); w.get_next_sibling(); w.get_prev_sibling()
Parcourir les enfants ¦ Boucle sur les enfants directs ¦ Loop over direct children ¦ c = w.get_first_child() ⏎ while c: ...; c = c.get_next_sibling()
Taille réelle ¦ Dimensions allouées ¦ Allocated size ¦ w.get_width(); w.get_height(); w.measure(Gtk.Orientation.HORIZONTAL, -1)
Coordonnées ¦ Convertir/retrouver une position ¦ Convert/locate a position ¦ w.translate_coordinates(autre, x, y); w.compute_bounds(autre); w.pick(x, y, Gtk.PickFlags.DEFAULT)
Redessiner ¦ Demander un nouveau rendu/une nouvelle mesure ¦ Request redraw/re-measure ¦ w.queue_draw(); w.queue_resize(); w.queue_allocate()
Tick ¦ Callback à chaque image (animation) ¦ Per-frame callback (animation) ¦ w.add_tick_callback(lambda wid, clock: GLib.SOURCE_CONTINUE)
Signaux de cycle ¦ Création/affichage/destruction ¦ Creation/display/destruction ¦ w.connect("realize", cb); "map"; "unmap"; "unrealize"; "destroy"; "show"; "hide"
state-flags-changed ¦ Survol/actif/focus (états) ¦ Hover/active/focus (states) ¦ w.get_state_flags() & Gtk.StateFlags.PRELIGHT
add_controller ¦ Ajouter clavier/souris/gestes (voir §Événements) ¦ Add keyboard/mouse/gestures (see §Events) ¦ w.add_controller(ctrl); w.remove_controller(ctrl)
layout_manager ¦ Gestionnaire de disposition ¦ Layout manager ¦ w.set_layout_manager(Gtk.BinLayout())
direction ¦ Sens d'écriture LTR/RTL ¦ Text direction LTR/RTL ¦ w.set_direction(Gtk.TextDirection.RTL)
scale_factor ¦ Facteur d'échelle écran (HiDPI) ¦ Screen scale factor (HiDPI) ¦ w.get_scale_factor()
Pango du widget ¦ Contexte/mise en page de texte ¦ Text context/layout ¦ w.get_pango_context(); w.create_pango_layout("txt")
activate_action ¦ Déclencher une action par son nom ¦ Trigger an action by name ¦ w.activate_action("win.ouvrir", None)
Accessibilité ¦ Rôle et propriétés pour lecteurs d'écran ¦ Role and properties for screen readers ¦ w.update_property([Gtk.AccessibleProperty.LABEL], ["Fermer"])
unparent ¦ Détacher un enfant de son parent ¦ Detach a child from its parent ¦ w.unparent()
"""))


S.append(("Conteneurs et mise en page", "Containers and layout",
"GTK 4 : on ajoute avec `append`/`set_child`/`attach`, plus de `pack_start`/`add`.",
"GTK 4: add with `append`/`set_child`/`attach`; no more `pack_start`/`add`.", """
Gtk.Box ¦ Empile horizontalement/verticalement ¦ Stacks horizontally/vertically ¦ b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); b.append(w); b.prepend(w); b.insert_child_after(w, ref); b.remove(w); b.reorder_child_after(w, ref); b.set_homogeneous(True)
Gtk.Grid ¦ Grille lignes/colonnes ¦ Row/column grid ¦ g = Gtk.Grid(row_spacing=6, column_spacing=6); g.attach(w, col, row, largeur, hauteur); g.attach_next_to(w, ref, Gtk.PositionType.RIGHT, 1, 1); g.remove(w); g.set_row_homogeneous(True)
Gtk.CenterBox ¦ Début / centre / fin ¦ Start / center / end ¦ c = Gtk.CenterBox(); c.set_start_widget(a); c.set_center_widget(b); c.set_end_widget(d)
Gtk.Fixed ¦ Positions absolues en pixels ¦ Absolute pixel positions ¦ f = Gtk.Fixed(); f.put(w, x, y); f.move(w, x, y)
Gtk.Overlay ¦ Superposer des widgets ¦ Layer widgets ¦ o = Gtk.Overlay(); o.set_child(fond); o.add_overlay(dessus); o.set_measure_overlay(dessus, True)
Gtk.Paned ¦ Deux zones séparables ¦ Two resizable panes ¦ p = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL); p.set_start_child(a); p.set_end_child(b); p.set_position(250); p.set_resize_start_child(True); p.set_shrink_start_child(False)
Gtk.Stack ¦ Pages, une visible à la fois ¦ Pages, one visible at a time ¦ s = Gtk.Stack(); s.add_titled(w, "id", "Titre"); s.add_named(w, "id"); s.set_visible_child_name("id"); s.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT); s.get_page(w).set_icon_name("x")
Gtk.StackSwitcher ¦ Onglets pour un Stack ¦ Tabs for a Stack ¦ sw = Gtk.StackSwitcher(stack=s)
Gtk.StackSidebar ¦ Barre latérale pour un Stack ¦ Sidebar for a Stack ¦ sb = Gtk.StackSidebar(stack=s)
Gtk.Notebook ¦ Onglets classiques ¦ Classic tabs ¦ n = Gtk.Notebook(); n.append_page(contenu, Gtk.Label(label="T")); n.set_current_page(0); n.set_tab_reorderable(w, True); n.connect("switch-page", cb)
Gtk.Revealer ¦ Révéler/cacher avec animation ¦ Reveal/hide with animation ¦ r = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN); r.set_child(w); r.set_reveal_child(True)
Gtk.Expander ¦ Zone dépliable ¦ Collapsible area ¦ e = Gtk.Expander(label="Plus"); e.set_child(w); e.set_expanded(True)
Gtk.Frame ¦ Cadre avec titre ¦ Frame with title ¦ f = Gtk.Frame(label="Titre"); f.set_child(w)
Gtk.AspectFrame ¦ Ratio fixe ¦ Fixed aspect ratio ¦ a = Gtk.AspectFrame(ratio=16/9, obey_child=False)
Gtk.ScrolledWindow ¦ Zone défilante ¦ Scrollable area ¦ s = Gtk.ScrolledWindow(); s.set_child(w); s.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); s.set_min_content_height(200); s.set_propagate_natural_height(True); s.get_vadjustment().set_value(0)
Gtk.Viewport ¦ Fenêtre sur un contenu plus grand ¦ Window over larger content ¦ v = Gtk.Viewport(); v.set_child(w)
Gtk.FlowBox ¦ Grille qui reflue (matrice de boutons) ¦ Reflowing grid (button matrix) ¦ fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, min_children_per_line=3, max_children_per_line=6); fb.append(w); fb.remove_all(); fb.set_filter_func(f); fb.set_sort_func(f); fb.connect("child-activated", cb)
Gtk.ListBox ¦ Liste verticale de lignes ¦ Vertical list of rows ¦ lb = Gtk.ListBox(); lb.append(Gtk.Label(label="x")); lb.get_row_at_index(0); lb.select_row(row); lb.connect("row-activated", cb); lb.set_header_func(f); lb.add_css_class("boxed-list")
Gtk.HeaderBar ¦ Barre de titre ¦ Title bar ¦ h = Gtk.HeaderBar(); h.pack_start(btn); h.pack_end(btn); h.set_title_widget(w); h.set_show_title_buttons(True)
Gtk.ActionBar ¦ Barre d'actions en bas ¦ Bottom action bar ¦ ab = Gtk.ActionBar(); ab.pack_start(w); ab.pack_end(w); ab.set_center_widget(w)
Gtk.Separator ¦ Ligne de séparation ¦ Separator line ¦ Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
Gtk.SizeGroup ¦ Forcer la même taille ¦ Force the same size ¦ sg = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL); sg.add_widget(w)
Gtk.WindowHandle ¦ Zone qui déplace la fenêtre ¦ Area that drags the window ¦ Gtk.WindowHandle(child=w)
Gtk.Window.set_child multiple ¦ Un seul enfant : les regrouper dans une Box ¦ Single child: group them in a Box ¦ win.set_child(Gtk.Box())
Gtk.BinLayout / BoxLayout / GridLayout / CustomLayout / ConstraintLayout ¦ Gestionnaires de disposition personnalisés ¦ Custom layout managers ¦ w.set_layout_manager(Gtk.ConstraintLayout())
Gtk.Constraint ¦ Contraintes relatives entre widgets ¦ Relative constraints between widgets ¦ Gtk.Constraint.new(a, Gtk.ConstraintAttribute.START, Gtk.ConstraintRelation.EQ, b, Gtk.ConstraintAttribute.END, 1.0, 8.0, Gtk.ConstraintStrength.REQUIRED)
"""))

S.append(("Affichage : texte, images, progression", "Display: text, images, progress",
"Widgets qui montrent une information sans la modifier.", "Widgets that show information without editing it.", """
Gtk.Label ¦ Texte (balisage Pango, retour à la ligne, ellipse) ¦ Text (Pango markup, wrap, ellipsis) ¦ l = Gtk.Label(label="x"); l.set_markup("<b>x</b>"); l.set_wrap(True); l.set_ellipsize(Pango.EllipsizeMode.END); l.set_xalign(0); l.set_selectable(True); l.set_max_width_chars(40); l.set_use_markup(True); l.set_justify(Gtk.Justification.CENTER); l.set_lines(2)
Gtk.Image ¦ Icône ou image ¦ Icon or image ¦ i = Gtk.Image.new_from_icon_name("document-open-symbolic"); i.set_from_file("a.png"); i.set_pixel_size(32); i.set_from_paintable(tex)
Gtk.Picture ¦ Image qui s'adapte (contenu redimensionnable) ¦ Scaling image (resizable content) ¦ p = Gtk.Picture.new_for_filename("a.png"); p.set_content_fit(Gtk.ContentFit.CONTAIN); p.set_can_shrink(True)
Gtk.Spinner ¦ Indicateur d'attente ¦ Busy indicator ¦ sp = Gtk.Spinner(); sp.start(); sp.stop(); sp.set_spinning(True)
Gtk.ProgressBar ¦ Barre de progression ¦ Progress bar ¦ pb = Gtk.ProgressBar(); pb.set_fraction(0.4); pb.pulse(); pb.set_text("40%"); pb.set_show_text(True)
Gtk.LevelBar ¦ Niveau (jauge à seuils) ¦ Level (threshold gauge) ¦ lv = Gtk.LevelBar(min_value=0, max_value=10); lv.set_value(7); lv.add_offset_value("high", 8)
Gtk.Calendar ¦ Calendrier ¦ Calendar ¦ c = Gtk.Calendar(); c.get_date(); c.select_day(GLib.DateTime.new_now_local()); c.connect("day-selected", cb)
Gtk.Video / MediaControls ¦ Lecture vidéo et commandes ¦ Video playback and controls ¦ v = Gtk.Video.new_for_filename("a.webm"); v.set_autoplay(True); v.set_loop(True)
Gtk.MediaFile ¦ Flux média sans interface ¦ Headless media stream ¦ m = Gtk.MediaFile.new_for_filename("a.ogg"); m.play(); m.pause(); m.set_volume(0.5)
Gtk.DrawingArea ¦ Zone de dessin cairo ¦ Cairo drawing area ¦ da = Gtk.DrawingArea(); da.set_content_width(300); da.set_draw_func(lambda area, cr, w, h: ...)
Gtk.GLArea ¦ Zone OpenGL ¦ OpenGL area ¦ g = Gtk.GLArea(); g.connect("render", cb); g.connect("realize", cb); g.queue_render()
Gtk.Separator ¦ Séparateur ¦ Separator ¦ Gtk.Separator()
Gtk.Tooltip ¦ Info-bulle riche (signal query-tooltip) ¦ Rich tooltip (query-tooltip signal) ¦ w.set_has_tooltip(True); w.connect("query-tooltip", lambda w, x, y, kb, tip: tip.set_text("t") or True)
Gtk.Fixed (icônes symboliques) ¦ Noms d'icônes thème : *-symbolic suivent la couleur du texte ¦ Theme icon names: *-symbolic follow text colour ¦ "list-add-symbolic", "edit-delete-symbolic", "system-run-symbolic", "folder-open-symbolic", "document-save-symbolic"
Gtk.IconTheme ¦ Chercher/ajouter des icônes ¦ Look up/add icons ¦ t = Gtk.IconTheme.get_for_display(Gdk.Display.get_default()); t.has_icon("x"); t.add_search_path("/chemin")
Texte Pango (balisage) ¦ <b> <i> <u> <s> <big> <small> <tt> <span foreground="#f00" size="large"> ¦ <b> <i> <u> <s> <big> <small> <tt> <span foreground="#f00" size="large"> ¦ GLib.markup_escape_text(texte)
"""))

S.append(("Boutons et bascules", "Buttons and toggles",
"Signal principal : `clicked` (Button), `toggled` (ToggleButton/CheckButton), `notify::active` (Switch).",
"Main signal: `clicked` (Button), `toggled` (ToggleButton/CheckButton), `notify::active` (Switch).", """
Gtk.Button ¦ Bouton (libellé ou icône) ¦ Button (label or icon) ¦ b = Gtk.Button(label="OK"); b = Gtk.Button.new_from_icon_name("list-add-symbolic"); b.connect("clicked", cb); b.set_child(box); b.set_has_frame(False); b.add_css_class("suggested-action")
Gtk.ToggleButton ¦ Bouton à deux états, groupable ¦ Two-state button, groupable ¦ t = Gtk.ToggleButton(label="x"); t.set_active(True); t.set_group(autre); t.connect("toggled", cb)
Gtk.CheckButton ¦ Case à cocher / radio (via groupe) ¦ Checkbox / radio (via group) ¦ c = Gtk.CheckButton(label="x"); c.set_active(True); r2.set_group(r1); c.set_inconsistent(True)
Gtk.Switch ¦ Interrupteur ¦ Switch ¦ s = Gtk.Switch(); s.set_active(True); s.connect("notify::active", lambda sw, p: sw.get_active())
Gtk.LinkButton ¦ Lien cliquable ¦ Clickable link ¦ Gtk.LinkButton.new_with_label("https://x.org", "Site")
Gtk.MenuButton ¦ Bouton qui ouvre un popover/menu ¦ Button that opens a popover/menu ¦ m = Gtk.MenuButton(label="⋮"); m.set_popover(pop); m.set_menu_model(menu); m.set_direction(Gtk.ArrowType.LEFT); m.set_icon_name("open-menu-symbolic"); m.popdown()
Gtk.ColorDialogButton ¦ Choix de couleur ¦ Colour picker ¦ cb = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog()); cb.get_rgba(); cb.connect("notify::rgba", cb2)
Gtk.FontDialogButton ¦ Choix de police ¦ Font picker ¦ fb = Gtk.FontDialogButton(dialog=Gtk.FontDialog()); fb.get_font_desc()
Gtk.ScaleButton / VolumeButton ¦ Bouton à curseur (volume) ¦ Slider button (volume) ¦ v = Gtk.ScaleButton(); v.set_value(0.5)
Gtk.Button + Box ¦ Bouton avec icône ET texte ¦ Button with icon AND text ¦ b = Gtk.Button(); bx = Gtk.Box(spacing=6); bx.append(Gtk.Image.new_from_icon_name("x-symbolic")); bx.append(Gtk.Label(label="T")); b.set_child(bx)
Adw.ButtonContent ¦ Icône + texte prêts à l'emploi ¦ Ready-made icon + text ¦ b.set_child(Adw.ButtonContent(icon_name="list-add-symbolic", label="Ajouter"))
Adw.SplitButton ¦ Bouton + menu déroulant ¦ Button + dropdown menu ¦ Adw.SplitButton(label="Go", menu_model=m)
Adw.ToggleGroup ¦ Groupe de boutons à bascule exclusifs ¦ Exclusive toggle button group ¦ g = Adw.ToggleGroup(); g.add(Adw.Toggle(label="A", name="a")); g.set_active_name("a")
Gtk.Button (appui long/clic droit) ¦ Voir §Événements : GestureLongPress/GestureClick(button=3) ¦ See §Events: GestureLongPress/GestureClick(button=3) ¦ g = Gtk.GestureClick(button=3); b.add_controller(g)
"""))

S.append(("Saisie : champs, curseurs, listes déroulantes", "Input: entries, sliders, dropdowns",
"Interface `Gtk.Editable` commune : `get_text`, `set_text`, `changed`, `insert_text`, `select_region`.",
"Common `Gtk.Editable` interface: `get_text`, `set_text`, `changed`, `insert_text`, `select_region`.", """
Gtk.Entry ¦ Champ de texte une ligne ¦ Single-line text field ¦ e = Gtk.Entry(placeholder_text="Nom"); e.get_text(); e.set_text("x"); e.connect("activate", cb); e.connect("changed", cb); e.set_max_length(20); e.set_visibility(False); e.set_input_purpose(Gtk.InputPurpose.DIGITS); e.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, "x-symbolic")
Gtk.PasswordEntry ¦ Mot de passe (bouton œil) ¦ Password (reveal button) ¦ p = Gtk.PasswordEntry(show_peek_icon=True)
Gtk.SearchEntry ¦ Champ de recherche (délai intégré) ¦ Search field (built-in delay) ¦ s = Gtk.SearchEntry(); s.connect("search-changed", cb); s.connect("stop-search", cb)
Gtk.SearchBar ¦ Barre de recherche masquable ¦ Hideable search bar ¦ sb = Gtk.SearchBar(); sb.set_child(s); sb.connect_entry(s); sb.set_key_capture_widget(win); sb.set_search_mode(True)
Gtk.SpinButton ¦ Nombre avec flèches ¦ Number with arrows ¦ sp = Gtk.SpinButton.new_with_range(0, 100, 1); sp.set_value(5); sp.get_value_as_int(); sp.connect("value-changed", cb)
Gtk.Scale ¦ Curseur ¦ Slider ¦ sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); sc.set_draw_value(True); sc.add_mark(50, Gtk.PositionType.BOTTOM, "50"); sc.connect("value-changed", cb)
Gtk.Adjustment ¦ Plage de valeurs partagée ¦ Shared value range ¦ a = Gtk.Adjustment(value=0, lower=0, upper=100, step_increment=1, page_increment=10)
Gtk.DropDown ¦ Liste déroulante (modèle moderne) ¦ Dropdown (modern model) ¦ d = Gtk.DropDown.new_from_strings(["A","B"]); d.set_selected(1); d.get_selected_item().get_string(); d.connect("notify::selected", cb); d.set_enable_search(True)
Gtk.ComboBoxText ¦ Liste déroulante simple (ancienne) ¦ Simple dropdown (legacy) ¦ c = Gtk.ComboBoxText(); c.append("id","Texte"); c.set_active_id("id"); c.get_active_id()
Gtk.TextView ¦ Texte multiligne (voir §Texte) ¦ Multi-line text (see §Text) ¦ tv = Gtk.TextView(); tv.get_buffer().set_text("x")
Gtk.EditableLabel ¦ Label modifiable au clic ¦ Click-to-edit label ¦ el = Gtk.EditableLabel(text="Titre"); el.start_editing()
Gtk.Editable ¦ Sélection, curseur, filtrage de saisie ¦ Selection, cursor, input filtering ¦ e.select_region(0, -1); e.set_position(-1); e.set_editable(False); e.set_alignment(0.5)
Gtk.EntryBuffer ¦ Texte partagé entre champs ¦ Text shared between entries ¦ b = Gtk.EntryBuffer(); Gtk.Entry(buffer=b)
Gtk.EmojiChooser ¦ Sélecteur d'émojis ¦ Emoji picker ¦ c = Gtk.EmojiChooser(); c.connect("emoji-picked", cb); c.set_parent(btn); c.popup()
Gtk.StringList ¦ Modèle de chaînes pour DropDown ¦ String model for DropDown ¦ m = Gtk.StringList.new(["A","B"]); m.append("C"); m.remove(0); d.set_model(m)
Gtk.Expression ¦ Lire une propriété depuis un objet du modèle ¦ Read a property from a model item ¦ Gtk.PropertyExpression.new(Item, None, "nom")
Validation de saisie ¦ Filtrer à la frappe (insert-text sur le délégué) ¦ Filter as you type (insert-text on the delegate) ¦ e.get_delegate().connect("insert-text", lambda ed, txt, ln, pos: ed.stop_emission_by_name("insert-text") if not txt.isdigit() else None)
"""))

S.append(("Listes et modèles de données (ListView, ColumnView, TreeView)", "Lists and data models (ListView, ColumnView, TreeView)",
"GTK 4 : `Gio.ListStore` + factory. `TreeView/ListStore` sont l'ancien système (gardés pour compatibilité).",
"GTK 4: `Gio.ListStore` + factory. `TreeView/ListStore` are the legacy system (kept for compatibility).", """
Gio.ListStore ¦ Modèle de liste d'objets ¦ List model of objects ¦ st = Gio.ListStore.new(Ligne); st.append(o); st.remove(0); st.splice(0, st.get_n_items(), liste); st.remove_all(); st.get_item(i); st.get_n_items(); st.connect("items-changed", cb)
Gtk.SignalListItemFactory ¦ Fabrique de cellules (setup/bind/unbind/teardown) ¦ Cell factory (setup/bind/unbind/teardown) ¦ f = Gtk.SignalListItemFactory(); f.connect("setup", lambda fa, li: li.set_child(Gtk.Label())); f.connect("bind", lambda fa, li: li.get_child().set_text(li.get_item().nom))
Gtk.ListView ¦ Liste virtualisée ¦ Virtualised list ¦ lv = Gtk.ListView(model=Gtk.SingleSelection(model=st), factory=f); lv.connect("activate", lambda v, pos: ...)
Gtk.GridView ¦ Grille virtualisée ¦ Virtualised grid ¦ gv = Gtk.GridView(model=sel, factory=f); gv.set_max_columns(6); gv.set_min_columns(2)
Gtk.ColumnView ¦ Tableau à colonnes triables ¦ Table with sortable columns ¦ cv = Gtk.ColumnView(model=sel); col = Gtk.ColumnViewColumn(title="Nom", factory=f); col.set_resizable(True); col.set_expand(True); cv.append_column(col)
Gtk.SingleSelection ¦ Sélection unique ¦ Single selection ¦ sel = Gtk.SingleSelection(model=st); sel.get_selected(); sel.get_selected_item(); sel.connect("selection-changed", cb)
Gtk.MultiSelection ¦ Sélection multiple ¦ Multiple selection ¦ sel = Gtk.MultiSelection(model=st); sel.get_selection()
Gtk.NoSelection ¦ Pas de sélection ¦ No selection ¦ Gtk.NoSelection(model=st)
Gtk.FilterListModel ¦ Filtrer un modèle ¦ Filter a model ¦ fm = Gtk.FilterListModel(model=st, filter=Gtk.CustomFilter.new(lambda o: "a" in o.nom)); flt.changed(Gtk.FilterChange.DIFFERENT)
Gtk.StringFilter ¦ Filtre texte sur une propriété ¦ Text filter on a property ¦ Gtk.StringFilter(expression=Gtk.PropertyExpression.new(Ligne, None, "nom"), search="a")
Gtk.SortListModel ¦ Trier un modèle ¦ Sort a model ¦ sm = Gtk.SortListModel(model=st, sorter=Gtk.CustomSorter.new(lambda a, b, d: (a.n > b.n) - (a.n < b.n)))
Gtk.StringSorter / ColumnView.sorter ¦ Tri par propriété ; tri des colonnes ¦ Sort by property; column sorting ¦ col.set_sorter(Gtk.StringSorter(expression=expr)); Gtk.SortListModel(model=st, sorter=cv.get_sorter())
Gtk.TreeListModel ¦ Arbre (lignes dépliables) ¦ Tree (expandable rows) ¦ t = Gtk.TreeListModel.new(racine, False, True, lambda o: o.enfants_model); Gtk.TreeExpander
Gtk.TreeExpander ¦ Flèche de dépliage dans une cellule ¦ Expand arrow in a cell ¦ ex = Gtk.TreeExpander(); ex.set_list_row(li.get_item())
Gtk.FlattenListModel / SliceListModel / MapListModel ¦ Aplatir, découper, transformer un modèle ¦ Flatten, slice, map a model ¦ Gtk.SliceListModel(model=st, offset=0, size=10)
Gtk.ListItem ¦ Cellule : get_item/get_position/set_child/get_selected ¦ Cell: get_item/get_position/set_child/get_selected ¦ li.get_item(); li.get_position(); li.set_child(w)
Gtk.TreeView (ancien) ¦ Arbre/tableau classique avec Gtk.ListStore/TreeStore ¦ Classic tree/table with Gtk.ListStore/TreeStore ¦ ls = Gtk.ListStore(str, int); ls.append(["a", 1]); tv = Gtk.TreeView(model=ls); tv.append_column(Gtk.TreeViewColumn("N", Gtk.CellRendererText(), text=0)); tv.get_selection().connect("changed", cb)
Défilement vers ligne ¦ Faire apparaître un élément ¦ Scroll an item into view ¦ lv.scroll_to(pos, Gtk.ListScrollFlags.FOCUS, None)
"""))


S.append(("Dialogues, popovers, notifications", "Dialogs, popovers, notifications",
"GTK 4 : les dialogues de fichiers/couleurs/messages sont ASYNCHRONES (jamais de `run()` bloquant).",
"GTK 4: file/colour/message dialogs are ASYNCHRONOUS (never a blocking `run()`).", """
Gtk.AlertDialog ¦ Message avec boutons ¦ Message with buttons ¦ d = Gtk.AlertDialog(message="Supprimer ?", detail="Irréversible"); d.set_buttons(["Annuler","Supprimer"]); d.set_cancel_button(0); d.set_default_button(0); d.choose(win, None, lambda dlg, res: dlg.choose_finish(res))
Gtk.FileDialog ¦ Ouvrir/enregistrer fichier ou dossier ¦ Open/save file or folder ¦ d = Gtk.FileDialog(title="Ouvrir"); d.open(win, None, lambda dlg, res: dlg.open_finish(res).get_path()); d.save(...); d.select_folder(...); d.open_multiple(...)
Gtk.FileFilter ¦ Filtre de types de fichiers ¦ File type filter ¦ f = Gtk.FileFilter(); f.set_name("Python"); f.add_suffix("py"); f.add_mime_type("text/x-python"); ls = Gio.ListStore.new(Gtk.FileFilter); ls.append(f); d.set_filters(ls)
Gtk.ColorDialog ¦ Sélecteur de couleur asynchrone ¦ Async colour chooser ¦ Gtk.ColorDialog().choose_rgba(win, Gdk.RGBA(), None, lambda d, r: d.choose_rgba_finish(r))
Gtk.FontDialog ¦ Sélecteur de police asynchrone ¦ Async font chooser ¦ Gtk.FontDialog().choose_font(win, None, None, cb)
Gtk.UriLauncher / FileLauncher ¦ Ouvrir une URL/un fichier avec l'appli par défaut ¦ Open URL/file with default app ¦ Gtk.UriLauncher.new("https://x.org").launch(win, None, None)
Gtk.AboutDialog ¦ Fenêtre « À propos » ¦ About window ¦ a = Gtk.AboutDialog(program_name="App", version="1.0", authors=["Moi"], license_type=Gtk.License.GPL_3_0); a.present()
Gtk.Dialog (déprécié) ¦ Ancien dialogue : préférer Window/AlertDialog ¦ Legacy dialog: prefer Window/AlertDialog ¦ d = Gtk.Dialog(transient_for=win, modal=True)
Gtk.Popover ¦ Bulle ancrée sur un widget ¦ Bubble anchored to a widget ¦ p = Gtk.Popover(); p.set_parent(btn); p.set_child(box); p.popup(); p.popdown(); p.set_autohide(True); p.set_position(Gtk.PositionType.BOTTOM); p.set_has_arrow(False); p.set_pointing_to(Gdk.Rectangle())
Gtk.PopoverMenu ¦ Menu contextuel depuis un Gio.Menu ¦ Context menu from a Gio.Menu ¦ pm = Gtk.PopoverMenu.new_from_model(menu); pm.set_parent(w); pm.popup()
Gtk.PopoverMenuBar ¦ Barre de menus ¦ Menu bar ¦ Gtk.PopoverMenuBar.new_from_model(menu)
Menu contextuel clic droit ¦ GestureClick bouton 3 + popover ¦ Button-3 GestureClick + popover ¦ g = Gtk.GestureClick(button=3); g.connect("pressed", lambda g, n, x, y: pm.popup()); w.add_controller(g)
Gtk.Window comme dialogue ¦ Fenêtre secondaire modale ¦ Modal secondary window ¦ d = Gtk.Window(transient_for=win, modal=True, title="T"); d.set_child(box); d.present()
Gtk.Window.set_destroy_with_parent ¦ Fermer avec le parent ¦ Close with parent ¦ d.set_destroy_with_parent(True)
Adw.AlertDialog ¦ Dialogue d'alerte moderne (réponses nommées) ¦ Modern alert (named responses) ¦ d = Adw.AlertDialog(heading="Quitter ?", body="Perte"); d.add_response("non","Non"); d.add_response("oui","Oui"); d.set_response_appearance("oui", Adw.ResponseAppearance.DESTRUCTIVE); d.choose(win, None, cb)
Adw.Dialog ¦ Dialogue adaptatif en fenêtre ou en feuille ¦ Adaptive window or sheet dialog ¦ d = Adw.Dialog(title="T"); d.set_child(box); d.present(win); d.close()
Adw.Toast ¦ Notification temporaire non bloquante ¦ Transient non-blocking notification ¦ overlay.add_toast(Adw.Toast(title="Enregistré", timeout=3)); t.set_button_label("Annuler"); t.connect("button-clicked", cb)
Gio.Notification ¦ Notification système ¦ System notification ¦ n = Gio.Notification.new("T"); n.set_body("x"); app.send_notification("id", n)
Gtk.InfoBar (ancien) / Adw.Banner ¦ Bandeau d'information ¦ Information banner ¦ b = Adw.Banner(title="Hors ligne", button_label="Réessayer", revealed=True)
"""))

S.append(("Libadwaita (Adw) : interface moderne et adaptative", "Libadwaita (Adw): modern adaptive UI",
"Nécessite `Adw.init()` ou `Adw.Application`.", "Requires `Adw.init()` or `Adw.Application`.", """
Adw.ToolbarView ¦ Contenu + barres haut/bas ¦ Content + top/bottom bars ¦ tv = Adw.ToolbarView(); tv.add_top_bar(Adw.HeaderBar()); tv.set_content(w); tv.add_bottom_bar(bar)
Adw.HeaderBar ¦ Barre de titre moderne ¦ Modern title bar ¦ h = Adw.HeaderBar(); h.pack_start(b); h.set_title_widget(Adw.WindowTitle(title="T", subtitle="S"))
Adw.ToastOverlay ¦ Hôte des toasts ¦ Toast host ¦ o = Adw.ToastOverlay(); o.set_child(w)
Adw.NavigationView ¦ Pile de pages avec retour ¦ Page stack with back ¦ nv = Adw.NavigationView(); nv.add(Adw.NavigationPage.new(w, "Titre")); nv.push(page); nv.pop(); nv.get_visible_page()
Adw.NavigationSplitView ¦ Barre latérale + contenu adaptatif ¦ Adaptive sidebar + content ¦ sv = Adw.NavigationSplitView(); sv.set_sidebar(Adw.NavigationPage.new(a,"A")); sv.set_content(Adw.NavigationPage.new(b,"B"))
Adw.OverlaySplitView ¦ Barre latérale rétractable ¦ Collapsible sidebar ¦ ov = Adw.OverlaySplitView(); ov.set_sidebar(a); ov.set_content(b); ov.set_show_sidebar(True)
Adw.TabView / TabBar / TabOverview ¦ Onglets fermables et déplaçables ¦ Closable draggable tabs ¦ tv = Adw.TabView(); p = tv.append(w); p.set_title("T"); bar = Adw.TabBar(view=tv); tv.set_selected_page(p); tv.close_page(p)
Adw.ViewStack / ViewSwitcher ¦ Pages + sélecteur d'onglets ¦ Pages + tab switcher ¦ st = Adw.ViewStack(); st.add_titled_with_icon(w, "id", "T", "x-symbolic"); Adw.ViewSwitcher(stack=st, policy=Adw.ViewSwitcherPolicy.WIDE)
Adw.Clamp ¦ Limiter la largeur du contenu ¦ Limit content width ¦ c = Adw.Clamp(maximum_size=600); c.set_child(w)
Adw.Carousel ¦ Pages balayables ¦ Swipeable pages ¦ c = Adw.Carousel(); c.append(w); c.scroll_to(w, True)
Adw.Bin ¦ Conteneur à enfant unique ¦ Single-child container ¦ b = Adw.Bin(); b.set_child(w)
Adw.Breakpoint ¦ Changer propriétés selon la largeur ¦ Change properties by width ¦ bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 500sp")); bp.add_setter(sv, "collapsed", True); win.add_breakpoint(bp)
Adw.StatusPage ¦ Page « vide »/erreur avec icône ¦ Empty/error page with icon ¦ s = Adw.StatusPage(icon_name="folder-symbolic", title="Vide", description="Aucun fichier")
Adw.PreferencesPage / Group ¦ Page de préférences en groupes ¦ Preferences page in groups ¦ pg = Adw.PreferencesPage(); gr = Adw.PreferencesGroup(title="G"); pg.add(gr); gr.add(row)
Adw.PreferencesDialog ¦ Fenêtre de préférences complète ¦ Full preferences window ¦ d = Adw.PreferencesDialog(); d.add(pg); d.present(win)
Adw.ActionRow ¦ Ligne titre/sous-titre + widgets ¦ Title/subtitle row + widgets ¦ r = Adw.ActionRow(title="T", subtitle="S"); r.add_prefix(w); r.add_suffix(w); r.set_activatable_widget(sw)
Adw.SwitchRow ¦ Ligne avec interrupteur ¦ Row with switch ¦ r = Adw.SwitchRow(title="Actif"); r.get_active(); r.connect("notify::active", cb)
Adw.EntryRow / PasswordEntryRow ¦ Ligne avec champ ¦ Row with entry ¦ r = Adw.EntryRow(title="Nom"); r.get_text()
Adw.ComboRow ¦ Ligne avec liste déroulante ¦ Row with dropdown ¦ r = Adw.ComboRow(title="Choix", model=Gtk.StringList.new(["A","B"])); r.get_selected()
Adw.SpinRow ¦ Ligne avec nombre ¦ Row with number ¦ r = Adw.SpinRow.new_with_range(0, 100, 1)
Adw.ExpanderRow ¦ Ligne dépliable ¦ Expandable row ¦ r = Adw.ExpanderRow(title="Plus"); r.add_row(sub)
Adw.ButtonRow ¦ Ligne-bouton ¦ Button row ¦ Adw.ButtonRow(title="Ajouter")
Adw.Avatar ¦ Pastille d'utilisateur ¦ User avatar ¦ Adw.Avatar(size=48, text="Alice", show_initials=True)
Adw.Spinner ¦ Indicateur d'attente moderne ¦ Modern busy indicator ¦ Adw.Spinner()
Adw.StyleManager ¦ Thème clair/sombre/système ¦ Light/dark/system theme ¦ m = Adw.StyleManager.get_default(); m.set_color_scheme(Adw.ColorScheme.FORCE_DARK); m.get_dark(); m.connect("notify::dark", cb)
Adw.Animation ¦ Animations temporelles/ressort ¦ Timed/spring animations ¦ a = Adw.TimedAnimation.new(w, 0, 1, 300, Adw.PropertyAnimationTarget.new(w, "opacity")); a.play()
Adw.WindowTitle ¦ Titre + sous-titre ¦ Title + subtitle ¦ Adw.WindowTitle(title="T", subtitle="S")
Adw.Window / ApplicationWindow ¦ Fenêtre sans titlebar GTK ¦ Window without GTK titlebar ¦ w = Adw.Window(); w.set_content(Adw.ToolbarView())
Adw.AboutDialog ¦ À propos moderne ¦ Modern about ¦ Adw.AboutDialog(application_name="App", version="1.0").present(win)
Adw.Bottom/Top sheet ¦ Feuille coulissante ¦ Sliding sheet ¦ Adw.BottomSheet()
"""))

S.append(("Événements : clavier, souris, gestes, glisser-déposer, raccourcis", "Events: keyboard, mouse, gestures, drag and drop, shortcuts",
"GTK 4 : plus de signaux `button-press-event`. On ajoute un CONTRÔLEUR au widget : `w.add_controller(...)`.",
"GTK 4: no more `button-press-event` signals. Add a CONTROLLER to the widget: `w.add_controller(...)`.", """
Gtk.EventControllerKey ¦ Touches clavier (key-pressed/released) ¦ Keyboard keys (key-pressed/released) ¦ k = Gtk.EventControllerKey(); k.connect("key-pressed", lambda c, keyval, keycode, state: keyval == Gdk.KEY_Escape); w.add_controller(k)
Modificateurs ¦ Ctrl/Maj/Alt dans state ¦ Ctrl/Shift/Alt in state ¦ state & Gdk.ModifierType.CONTROL_MASK; SHIFT_MASK; ALT_MASK; SUPER_MASK
Noms de touches ¦ Constantes et conversions ¦ Constants and conversions ¦ Gdk.KEY_Return, KEY_Escape, KEY_Tab, KEY_Delete, KEY_F1, KEY_space; Gdk.keyval_name(keyval); Gdk.keyval_to_unicode(keyval)
Phase de propagation ¦ CAPTURE (avant) ou BUBBLE (après) ¦ CAPTURE (before) or BUBBLE (after) ¦ k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
Retour du gestionnaire ¦ True = événement consommé, False = continue ¦ True = event consumed, False = continues ¦ return Gdk.EVENT_STOP  # ou Gdk.EVENT_PROPAGATE
Gtk.GestureClick ¦ Clic simple/double/triple, bouton choisi ¦ Single/double/triple click, chosen button ¦ g = Gtk.GestureClick(button=1); g.connect("pressed", lambda g, n_press, x, y: ...); g.connect("released", cb); w.add_controller(g)
Gtk.GestureLongPress ¦ Appui long ¦ Long press ¦ g = Gtk.GestureLongPress(); g.connect("pressed", lambda g, x, y: ...)
Gtk.GestureDrag ¦ Glisser (offsets depuis le départ) ¦ Drag (offsets from start) ¦ g = Gtk.GestureDrag(); g.connect("drag-begin", lambda g, x, y: ...); g.connect("drag-update", lambda g, dx, dy: ...); g.connect("drag-end", cb)
Gtk.GestureSwipe ¦ Balayage (vitesse) ¦ Swipe (velocity) ¦ g = Gtk.GestureSwipe(); g.connect("swipe", lambda g, vx, vy: ...)
Gtk.GesturePan ¦ Déplacement directionnel ¦ Directional pan ¦ Gtk.GesturePan(orientation=Gtk.Orientation.HORIZONTAL)
Gtk.GestureZoom ¦ Pincement tactile ¦ Touch pinch ¦ g = Gtk.GestureZoom(); g.connect("scale-changed", lambda g, scale: ...)
Gtk.GestureRotate ¦ Rotation tactile ¦ Touch rotate ¦ g = Gtk.GestureRotate(); g.connect("angle-changed", lambda g, angle, delta: ...)
Gtk.GestureStylus ¦ Stylet (pression, inclinaison) ¦ Stylus (pressure, tilt) ¦ Gtk.GestureStylus()
Gtk.EventControllerMotion ¦ Souris : enter/leave/motion ¦ Mouse: enter/leave/motion ¦ m = Gtk.EventControllerMotion(); m.connect("motion", lambda c, x, y: ...); m.connect("enter", cb); m.connect("leave", cb)
Gtk.EventControllerScroll ¦ Molette/pavé tactile ¦ Wheel/touchpad ¦ s = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL); s.connect("scroll", lambda c, dx, dy: ...)
Gtk.EventControllerFocus ¦ Focus gagné/perdu ¦ Focus gained/lost ¦ f = Gtk.EventControllerFocus(); f.connect("enter", cb); f.connect("leave", cb)
Gtk.EventControllerLegacy ¦ Tous les événements Gdk bruts ¦ All raw Gdk events ¦ Gtk.EventControllerLegacy()
Gtk.ShortcutController ¦ Raccourcis locaux ¦ Local shortcuts ¦ sc = Gtk.ShortcutController(); sc.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Control>s"), Gtk.CallbackAction.new(lambda w, a: True))); w.add_controller(sc); sc.set_scope(Gtk.ShortcutScope.GLOBAL)
Gtk.DragSource ¦ Source de glisser-déposer ¦ Drag source ¦ ds = Gtk.DragSource(); ds.set_actions(Gdk.DragAction.COPY); ds.connect("prepare", lambda s, x, y: Gdk.ContentProvider.new_for_value("texte")); w.add_controller(ds)
Gtk.DropTarget ¦ Cible de dépôt (texte, fichiers) ¦ Drop target (text, files) ¦ dt = Gtk.DropTarget.new(Gio.File, Gdk.DragAction.COPY); dt.connect("drop", lambda t, value, x, y: print(value.get_path()) or True); w.add_controller(dt)
Types de dépôt ¦ str pour texte, Gdk.FileList pour plusieurs fichiers ¦ str for text, Gdk.FileList for several files ¦ Gtk.DropTarget.new(str, Gdk.DragAction.COPY); Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
Gtk.DropControllerMotion ¦ Survol pendant un glisser ¦ Hover during a drag ¦ Gtk.DropControllerMotion()
Gdk.Clipboard ¦ Presse-papiers (asynchrone) ¦ Clipboard (async) ¦ cb = w.get_clipboard(); cb.set("texte"); cb.read_text_async(None, lambda c, res: c.read_text_finish(res))
Gdk.ContentProvider ¦ Données offertes à glisser/copier ¦ Data offered to drag/copy ¦ Gdk.ContentProvider.new_for_value(GObject.Value(str, "x"))
Gestes multiples ¦ Faire coopérer deux gestes ¦ Make two gestures cooperate ¦ g2.group(g1); g1.set_state(Gtk.EventSequenceState.CLAIMED)
Minuterie ¦ Répéter dans le temps (voir §GLib) ¦ Repeat over time (see §GLib) ¦ GLib.timeout_add(100, fonction)
Souris : position ¦ Coordonnées relatives au widget ¦ Widget-relative coordinates ¦ dans motion/pressed : x, y ; w.translate_coordinates(root, x, y)
"""))

S.append(("Dessin 2D/3D : cairo, Snapshot, Gsk, couleurs", "2D/3D drawing: cairo, Snapshot, Gsk, colours",
"Deux voies : `DrawingArea.set_draw_func` (cairo, simple) ou `do_snapshot` (Gtk.Snapshot, GPU).",
"Two ways: `DrawingArea.set_draw_func` (cairo, simple) or `do_snapshot` (Gtk.Snapshot, GPU).", """
set_draw_func ¦ Fonction de dessin cairo ¦ Cairo draw function ¦ da.set_draw_func(lambda area, cr, w, h, data=None: (cr.set_source_rgb(1,0,0), cr.rectangle(10,10,50,50), cr.fill()))
cairo contexte ¦ Tracés et remplissages ¦ Paths and fills ¦ cr.move_to(x,y); cr.line_to(x,y); cr.curve_to(...); cr.arc(cx,cy,r,0,2*math.pi); cr.rectangle(x,y,w,h); cr.close_path(); cr.stroke(); cr.fill(); cr.paint()
cairo couleurs/traits ¦ Couleur, épaisseur, alpha, dégradés ¦ Colour, width, alpha, gradients ¦ cr.set_source_rgba(r,g,b,a); cr.set_line_width(2); cr.set_line_cap(cairo.LINE_CAP_ROUND); g = cairo.LinearGradient(0,0,0,h); g.add_color_stop_rgb(0,1,1,1); cr.set_source(g)
cairo transformations ¦ Translation/rotation/échelle/état ¦ Translate/rotate/scale/state ¦ cr.save(); cr.translate(x,y); cr.rotate(angle); cr.scale(sx,sy); cr.restore(); cr.clip()
cairo texte ¦ Texte via Pango (préféré) ¦ Text via Pango (preferred) ¦ l = PangoCairo.create_layout(cr); l.set_text("x", -1); l.set_font_description(Pango.FontDescription("Sans 12")); PangoCairo.show_layout(cr, l)
cairo image ¦ Dessiner une image/surface ¦ Draw an image/surface ¦ s = cairo.ImageSurface.create_from_png("a.png"); cr.set_source_surface(s, 0, 0); cr.paint()
cairo export ¦ Surfaces PDF/SVG/PNG ¦ PDF/SVG/PNG surfaces ¦ s = cairo.PDFSurface("o.pdf", 595, 842); cr = cairo.Context(s); cr.show_page(); s.finish()
Gtk.Snapshot ¦ Dessin GPU : append_color, push/pop, translate, rotate ¦ GPU drawing: append_color, push/pop, translate, rotate ¦ def do_snapshot(self, snap): snap.append_color(Gdk.RGBA(1,0,0,1), Graphene.Rect().init(0,0,50,50))
Snapshot transformations ¦ save/restore, translate, scale, rotate, clip ¦ save/restore, translate, scale, rotate, clip ¦ snap.save(); snap.translate(Graphene.Point().init(x,y)); snap.rotate(45); snap.restore(); snap.push_clip(rect); snap.pop()
Snapshot texte/texture ¦ Texte Pango, texture, flou, opacité ¦ Pango text, texture, blur, opacity ¦ snap.append_layout(layout, rgba); snap.append_texture(tex, rect); snap.push_blur(8); snap.push_opacity(0.5)
Graphene ¦ Géométrie : Point, Rect, Size, Matrix ¦ Geometry: Point, Rect, Size, Matrix ¦ Graphene.Rect().init(x, y, w, h); Graphene.Point().init(x, y)
Gdk.RGBA ¦ Couleur flottante (0..1) ¦ Float colour (0..1) ¦ c = Gdk.RGBA(); c.parse("#ff8800"); c.red, c.green, c.blue, c.alpha; c.to_string()
Gdk.Texture ¦ Image GPU immuable ¦ Immutable GPU image ¦ t = Gdk.Texture.new_from_filename("a.png"); t.get_width()
Gdk.Paintable ¦ Source dessinable (images, animations) ¦ Drawable source (images, animations) ¦ img.set_from_paintable(t)
GdkPixbuf ¦ Charger/redimensionner un bitmap ¦ Load/scale a bitmap ¦ p = GdkPixbuf.Pixbuf.new_from_file_at_scale("a.png", 64, 64, True); Gdk.Texture.new_for_pixbuf(p)
Gtk.WidgetPaintable ¦ Capturer l'apparence d'un widget ¦ Capture a widget's appearance ¦ Gtk.WidgetPaintable.new(w)
Boucle d'animation ¦ Mettre à jour/redessiner par image ¦ Update/redraw per frame ¦ da.add_tick_callback(lambda wid, clock: (da.queue_draw(), GLib.SOURCE_CONTINUE)[1])
Gtk.GLArea ¦ OpenGL dédié (render, realize) ¦ Dedicated OpenGL (render, realize) ¦ g.set_required_version(3, 3); g.make_current(); g.queue_render()
Capture d'écran d'un widget ¦ Rendre un widget dans une image ¦ Render a widget to an image ¦ p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height()); node = s.to_node()
Pango.FontDescription ¦ Police : famille, taille, graisse ¦ Font: family, size, weight ¦ f = Pango.FontDescription.from_string("Monospace Bold 12"); lbl.set_attributes(attrs)
Pango.AttrList ¦ Attributs de texte (gras, couleur…) ¦ Text attributes (bold, colour…) ¦ a = Pango.AttrList(); a.insert(Pango.attr_weight_new(Pango.Weight.BOLD)); a.insert(Pango.attr_foreground_new(65535, 0, 0))
"""))

S.append(("Style : CSS GTK, thèmes, classes prêtes à l'emploi", "Styling: GTK CSS, themes, ready-made classes",
"CSS GTK ≈ CSS web restreint : `color`, `background`, `border`, `padding`, `margin`, `font`, `transition`, `@keyframes`, `:hover`, `:active`, `:focus`, `:disabled`, `:checked`, variables `@define-color`.",
"GTK CSS ≈ restricted web CSS: `color`, `background`, `border`, `padding`, `margin`, `font`, `transition`, `@keyframes`, `:hover`, `:active`, `:focus`, `:disabled`, `:checked`, `@define-color` variables.", """
Gtk.CssProvider ¦ Charger du CSS (chaîne ou fichier) ¦ Load CSS (string or file) ¦ p = Gtk.CssProvider(); p.load_from_string("button { color: red; }"); p.load_from_path("style.css")
Appliquer globalement ¦ Pour tout l'affichage ¦ For the whole display ¦ Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
Priorités ¦ FALLBACK 1 < THEME 200 < SETTINGS 400 < APPLICATION 600 < USER 800 ¦ FALLBACK 1 < THEME 200 < SETTINGS 400 < APPLICATION 600 < USER 800 ¦ Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
Sélecteurs ¦ Type, classe, id, état, enfant ¦ Type, class, id, state, child ¦ button.flat:hover { } ; #mon-id { } ; box > label { } ; entry:focus-within { }
Nœuds internes ¦ Les widgets composés ont des sous-nœuds à cibler ¦ Compound widgets have sub-nodes to target ¦ entry text { } ; scale trough slider { } ; switch slider { } ; notebook header tab { } ; headerbar windowcontrols { } ; scrollbar slider { } ; checkbutton check { } ; popover contents { } ; progressbar trough progress { }
Classes de bouton ¦ Styles standard ¦ Standard styles ¦ flat, suggested-action, destructive-action, circular, pill, raised, opaque, osd, image-button, text-button
Classes de texte ¦ Typographie standard ¦ Standard typography ¦ title-1 … title-4, heading, caption-heading, caption, body, monospace, numeric, dim-label, large-title
Classes de conteneur ¦ Cartes, listes, barres ¦ Cards, lists, bars ¦ card, boxed-list, frame, view, sidebar, navigation-sidebar, toolbar, linked, background, osd, app-notification
Classes d'état ¦ Couleurs sémantiques ¦ Semantic colours ¦ error, warning, success, accent, destructive-action
Classes d'entrée ¦ Validation visuelle ¦ Visual validation ¦ w.add_css_class("error")  # champ en erreur
Boutons collés ¦ Grouper visuellement ¦ Group visually ¦ box.add_css_class("linked")
Variables de couleur ¦ Couleurs nommées du thème ¦ Theme named colours ¦ @accent_bg_color, @accent_fg_color, @window_bg_color, @window_fg_color, @view_bg_color, @card_bg_color, @headerbar_bg_color, @borders, @error_color, @warning_color, @success_color
Définir une couleur ¦ Couleur réutilisable ¦ Reusable colour ¦ @define-color ma_couleur #3584e4;  puis  color: @ma_couleur;
Couleurs calculées ¦ Fonctions de couleur ¦ Colour functions ¦ alpha(@window_fg_color, 0.5); mix(@a, @b, 0.5); shade(@a, 1.2); darker(@a); lighter(@a)
Animations CSS ¦ transition et keyframes ¦ transition and keyframes ¦ button { transition: background 200ms ease; } @keyframes clignote { to { opacity: 0.3; } } .x { animation: clignote 1s infinite; }
Propriétés utiles ¦ Boîte et texte ¦ Box and text ¦ border-radius, box-shadow, min-width, min-height, padding, margin, opacity, font-size, font-weight, letter-spacing, text-decoration, outline, background-image: linear-gradient(...)
Sélection de texte ¦ Couleur de sélection ¦ Selection colour ¦ selection { background: #000; color: #38f; } ; text selection { }
Styler un widget seul ¦ Fournisseur local (déprécié mais utile) ¦ Local provider (deprecated but handy) ¦ w.get_style_context().add_provider(p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
Thème sombre ¦ Suivre/forcer le thème ¦ Follow/force the theme ¦ Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK); @media (prefers-color-scheme: dark)  (GTK ≥ 4.20)
Inspecteur GTK ¦ Tester le CSS en direct ¦ Test CSS live ¦ GTK_DEBUG=interactive python3 app.py   (ou Ctrl+Maj+I)
Dépréciations ¦ Les anciennes APIs de style/couleur persistent mais sont à éviter ¦ Old style/colour APIs persist but avoid them ¦ préférer CSS + classes plutôt que override_color / modify_bg
"""))


S.append(("Texte riche et éditeur de code : TextView, GtkSource", "Rich text and code editor: TextView, GtkSource",
"`Gtk.TextView` affiche un `Gtk.TextBuffer` ; `GtkSource.View`/`Buffer` en sont des sous-classes avec coloration.",
"`Gtk.TextView` displays a `Gtk.TextBuffer`; `GtkSource.View`/`Buffer` are subclasses with highlighting.", """
Gtk.TextView ¦ Zone de texte multiligne ¦ Multi-line text area ¦ tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, editable=True, monospace=True); tv.set_left_margin(8); tv.set_top_margin(4); tv.set_cursor_visible(True); tv.set_accepts_tab(True)
Gtk.TextBuffer ¦ Contenu : set_text, get_text, insert, delete ¦ Content: set_text, get_text, insert, delete ¦ b = tv.get_buffer(); b.set_text("x"); b.get_text(b.get_start_iter(), b.get_end_iter(), True); b.insert_at_cursor("x"); b.delete(i1, i2)
Gtk.TextIter ¦ Position dans le texte ¦ Position in the text ¦ i = b.get_iter_at_offset(10); i = b.get_iter_at_line(3); i.get_line(); i.get_line_offset(); i.forward_char(); i.forward_line(); i.forward_search("x", 0, None); i.get_char()
Sélection ¦ Lire/changer la sélection ¦ Read/change selection ¦ b.get_selection_bounds(); b.select_range(i1, i2); b.get_has_selection(); b.place_cursor(i)
Gtk.TextMark ¦ Repère qui suit le texte ¦ Marker that follows text ¦ m = b.create_mark("nom", i, True); b.get_iter_at_mark(m); tv.scroll_to_mark(m, 0.1, False, 0, 0)
Gtk.TextTag ¦ Style d'une plage (gras, couleur…) ¦ Range style (bold, colour…) ¦ tag = b.create_tag("gras", weight=Pango.Weight.BOLD, foreground="red"); b.apply_tag(tag, i1, i2); b.remove_tag(tag, i1, i2); b.remove_all_tags(i1, i2)
Insérer widget/image ¦ Ancre d'enfant dans le texte ¦ Child anchor in text ¦ a = b.create_child_anchor(i); tv.add_child_at_anchor(widget, a); b.insert_paintable(i, tex)
Annuler/Refaire ¦ Historique natif ¦ Native history ¦ b.set_enable_undo(True); b.undo(); b.redo()  (GtkSource.Buffer : can_undo, can_redo)
Signaux texte ¦ Changement, curseur, insertion ¦ Change, cursor, insertion ¦ b.connect("changed", cb); b.connect("notify::cursor-position", cb); b.connect("insert-text", cb); b.connect("delete-range", cb); b.connect("mark-set", cb)
Coordonnées ¦ Position écran d'un offset ¦ Screen position of an offset ¦ r = tv.get_iter_location(i); tv.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x, r.y); tv.get_iter_at_location(x, y)
GtkSource.View ¦ Éditeur de code ¦ Code editor ¦ v = GtkSource.View(show_line_numbers=True, highlight_current_line=True, auto_indent=True, indent_width=4, insert_spaces_instead_of_tabs=True, show_right_margin=True, right_margin_position=100, smart_home_end=GtkSource.SmartHomeEndType.BEFORE)
GtkSource.Buffer ¦ Tampon avec langage et schéma ¦ Buffer with language and scheme ¦ b = GtkSource.Buffer(); v.set_buffer(b); b.set_highlight_syntax(True); b.set_highlight_matching_brackets(True)
GtkSource.LanguageManager ¦ Choisir la langue de coloration ¦ Choose highlighting language ¦ lm = GtkSource.LanguageManager.get_default(); b.set_language(lm.get_language("python")); lm.guess_language("a.py", None); lm.get_language_ids()
GtkSource.StyleSchemeManager ¦ Thèmes de coloration ¦ Highlighting themes ¦ sm = GtkSource.StyleSchemeManager.get_default(); b.set_style_scheme(sm.get_scheme("Adwaita-dark")); sm.get_scheme_ids()
GtkSource.SearchContext ¦ Recherche/remplacement ¦ Search/replace ¦ s = GtkSource.SearchSettings(search_text="x", case_sensitive=False, regex_enabled=False); c = GtkSource.SearchContext.new(b, s); ok, i1, i2, wrapped = c.forward(i, ); c.replace(i1, i2, "y", -1); c.replace_all("y", -1)
GtkSource.Map ¦ Mini-carte du fichier ¦ File minimap ¦ m = GtkSource.Map(); m.set_view(v)
GtkSource.Gutter / Mark ¦ Marge : marqueurs, numéros, points d'arrêt ¦ Gutter: markers, numbers, breakpoints ¦ v.set_show_line_marks(True); b.create_source_mark("bp", "break", i); a = GtkSource.MarkAttributes(); a.set_icon_name("media-record-symbolic"); v.set_mark_attributes("break", a, 1)
GtkSource.Completion ¦ Complétion automatique ¦ Auto-completion ¦ c = v.get_completion(); c.add_provider(prov); v.set_show_completion = ... (provider : GObject implémentant GtkSource.CompletionProvider)
GtkSource.Hover ¦ Info-bulles au survol ¦ Hover tooltips ¦ v.get_hover().add_provider(prov)
GtkSource.File / FileLoader / FileSaver ¦ Lire/écrire avec détection d'encodage ¦ Read/write with encoding detection ¦ f = GtkSource.File(); f.set_location(Gio.File.new_for_path(p)); l = GtkSource.FileLoader.new(b, f); l.load_async(0, None, None, None, cb)
GtkSource.Encoding ¦ Encodages ¦ Encodings ¦ GtkSource.Encoding.get_utf8()
Indentation / commentaire ¦ Aides d'édition (view) ¦ Editing helpers (view) ¦ v.indent_lines(i1, i2); v.unindent_lines(i1, i2); GtkSource.Buffer.change_case(GtkSource.ChangeCaseType.UPPER, i1, i2); b.sort_lines(i1, i2, 0, 0)
Espaces visibles ¦ Afficher espaces/tabulations ¦ Show spaces/tabs ¦ v.get_space_drawer().set_enable_matrix(True); .set_types_for_locations(GtkSource.SpaceLocationFlags.ALL, GtkSource.SpaceTypeFlags.ALL)
"""))

S.append(("WebKit 6.0 : navigateur intégré (WebView)", "WebKit 6.0: embedded browser (WebView)",
"`WebKit.WebView` est un widget GTK 4 normal. Toujours tenir ses signaux de chargement à jour.",
"`WebKit.WebView` is a regular GTK 4 widget. Always wire up the load signals.", """
WebKit.WebView ¦ Page web intégrée ¦ Embedded web page ¦ wv = WebKit.WebView(); wv.set_hexpand(True); wv.set_vexpand(True); box.append(wv)
load_uri / load_html ¦ Charger une URL / du HTML ¦ Load a URL / HTML ¦ wv.load_uri("https://x.org"); wv.load_html("<h1>Salut</h1>", "file:///"); wv.load_bytes(GLib.Bytes.new(b"..."), "text/html", "UTF-8", None)
Navigation ¦ Retour, avant, recharger, stop ¦ Back, forward, reload, stop ¦ wv.go_back(); wv.go_forward(); wv.reload(); wv.reload_bypass_cache(); wv.stop_loading(); wv.can_go_back()
Infos de page ¦ URI, titre, progression ¦ URI, title, progress ¦ wv.get_uri(); wv.get_title(); wv.get_estimated_load_progress(); wv.is_loading()
load-changed ¦ Étapes du chargement ¦ Loading stages ¦ wv.connect("load-changed", lambda w, ev: ev == WebKit.LoadEvent.FINISHED)   # STARTED, REDIRECTED, COMMITTED, FINISHED
load-failed ¦ Erreur de chargement ¦ Load error ¦ wv.connect("load-failed", lambda w, ev, uri, err: False)
notify::title / uri / estimated-load-progress ¦ Suivre titre, adresse, progression ¦ Track title, address, progress ¦ wv.connect("notify::title", cb); wv.connect("notify::estimated-load-progress", cb)
decide-policy ¦ Autoriser/bloquer navigations et téléchargements ¦ Allow/block navigation and downloads ¦ wv.connect("decide-policy", lambda w, d, t: (d.ignore(), True)[1] if bloquer else False)
create ¦ Nouvelle fenêtre demandée par la page ¦ New window requested by page ¦ wv.connect("create", lambda w, nav: WebKit.WebView(related_view=w))
Exécuter du JavaScript ¦ Évaluer un script dans la page ¦ Run a script in the page ¦ wv.evaluate_javascript("document.title", -1, None, None, None, lambda w, res: w.evaluate_javascript_finish(res).to_string())
WebKit.UserContentManager ¦ Injecter scripts/styles, recevoir des messages ¦ Inject scripts/styles, receive messages ¦ ucm = WebKit.UserContentManager(); ucm.add_script(WebKit.UserScript.new("...", WebKit.UserContentInjectedFrames.ALL_FRAMES, WebKit.UserScriptInjectionTime.END, None, None)); wv = WebKit.WebView(user_content_manager=ucm)
Pont JS → Python ¦ window.webkit.messageHandlers.nom.postMessage(x) ¦ window.webkit.messageHandlers.name.postMessage(x) ¦ ucm.register_script_message_handler("nom", None); ucm.connect("script-message-received::nom", lambda m, v: print(v.to_string()))
WebKit.Settings ¦ Réglages : JS, console, zoom, polices ¦ Settings: JS, console, zoom, fonts ¦ s = wv.get_settings(); s.set_enable_javascript(True); s.set_enable_developer_extras(True); s.set_user_agent("X"); s.set_enable_write_console_messages_to_stdout(True)
Zoom ¦ Niveau de zoom ¦ Zoom level ¦ wv.set_zoom_level(1.25); wv.get_zoom_level()
WebKit.FindController ¦ Rechercher dans la page ¦ Search in the page ¦ fc = wv.get_find_controller(); fc.search("mot", WebKit.FindOptions.CASE_INSENSITIVE | WebKit.FindOptions.WRAP_AROUND, 100); fc.search_next(); fc.search_finish()
WebKit.NetworkSession ¦ Cookies, cache, stockage, proxy, téléchargements ¦ Cookies, cache, storage, proxy, downloads ¦ ns = WebKit.NetworkSession.get_default(); ns = WebKit.NetworkSession.new("/data", "/cache"); wv = WebKit.WebView(network_session=ns)
Téléchargements ¦ Suivre un téléchargement ¦ Track a download ¦ ns.connect("download-started", lambda s, d: d.connect("decide-destination", lambda dl, name: (dl.set_destination("/tmp/"+name), True)[1]))
Cookies ¦ Gérer les cookies ¦ Manage cookies ¦ cm = ns.get_cookie_manager(); cm.set_persistent_storage("/c.txt", WebKit.CookiePersistentStorage.TEXT); cm.set_accept_policy(WebKit.CookieAcceptPolicy.NO_THIRD_PARTY)
WebKit.WebsiteDataManager ¦ Purger cache/cookies/stockage ¦ Clear cache/cookies/storage ¦ dm = ns.get_website_data_manager(); dm.clear(WebKit.WebsiteDataTypes.ALL, 0, None, None, None)
Capture d'écran ¦ Image de la page ¦ Page snapshot ¦ wv.get_snapshot(WebKit.SnapshotRegion.VISIBLE, WebKit.SnapshotOptions.NONE, None, cb)
Impression ¦ Imprimer la page ¦ Print the page ¦ WebKit.PrintOperation.new(wv).run_dialog(win)
Authentification/permissions ¦ Caméra, micro, géoloc, certificats ¦ Camera, mic, geolocation, certificates ¦ wv.connect("permission-request", lambda w, req: (req.deny(), True)[1]); wv.connect("authenticate", cb); wv.connect("load-failed-with-tls-errors", cb)
Menu contextuel ¦ Personnaliser le clic droit ¦ Customise right click ¦ wv.connect("context-menu", lambda w, menu, hit: False)
Mode lecture/éditable ¦ Éditer la page (contenteditable) ¦ Edit the page (contenteditable) ¦ wv.set_editable(True)
Couleur de fond ¦ Fond transparent ou coloré ¦ Transparent or coloured background ¦ c = Gdk.RGBA(); c.parse("#222"); wv.set_background_color(c)
Plein écran et audio ¦ Signaux et mute ¦ Signals and mute ¦ wv.set_is_muted(True); wv.connect("enter-fullscreen", cb); wv.connect("leave-fullscreen", cb)
Sécurité ¦ Ne jamais charger de contenu non fiable avec JS + pont de messages ¦ Never load untrusted content with JS + message bridge ¦ filtrer decide-policy ; ne pas exposer d'API Python aux pages distantes
"""))

S.append(("Gio / GLib : fichiers, tâches, temps, processus, réglages", "Gio / GLib: files, tasks, time, processes, settings",
"Règle d'or : ne JAMAIS bloquer la boucle GTK ; tout travail long va dans un thread ou une API `_async`.",
"Golden rule: NEVER block the GTK loop; long work goes in a thread or an `_async` API.", """
GLib.idle_add ¦ Exécuter dans la boucle GTK dès que possible (depuis un thread) ¦ Run in the GTK loop ASAP (from a thread) ¦ GLib.idle_add(lambda: (label.set_text("fini"), False)[1])
GLib.timeout_add ¦ Répéter toutes les N ms (True = continuer) ¦ Repeat every N ms (True = continue) ¦ id = GLib.timeout_add(500, fonction); GLib.timeout_add_seconds(1, fonction); GLib.source_remove(id)
Valeurs de retour ¦ Constantes pour continuer/arrêter ¦ Continue/stop constants ¦ GLib.SOURCE_CONTINUE (True); GLib.SOURCE_REMOVE (False)
Thread + UI ¦ Travail en arrière-plan puis retour UI ¦ Background work then UI update ¦ threading.Thread(target=lambda: GLib.idle_add(maj, calcul()), daemon=True).start()
GLib.MainLoop ¦ Boucle autonome (scripts sans GTK) ¦ Standalone loop (scripts without GTK) ¦ l = GLib.MainLoop(); l.run(); l.quit()
GLib.MainContext ¦ Faire avancer la boucle à la main ¦ Iterate the loop by hand ¦ c = GLib.MainContext.default(); while c.pending(): c.iteration(False)
GLib.Variant ¦ Valeurs typées (actions, D-Bus, réglages) ¦ Typed values (actions, D-Bus, settings) ¦ v = GLib.Variant("s", "x"); v.get_string(); GLib.Variant("a{sv}", {"a": GLib.Variant("i", 1)})
GLib.DateTime ¦ Date/heure ¦ Date/time ¦ d = GLib.DateTime.new_now_local(); d.format("%Y-%m-%d %H:%M"); d.add_days(1); d.to_unix()
GLib chemins ¦ Dossiers XDG ¦ XDG folders ¦ GLib.get_user_config_dir(); get_user_data_dir(); get_user_cache_dir(); get_home_dir(); get_tmp_dir(); GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
GLib.Bytes ¦ Octets immuables partagés ¦ Shared immutable bytes ¦ GLib.Bytes.new(b"abc")
GLib.KeyFile ¦ Lire/écrire fichiers .ini / .desktop ¦ Read/write .ini / .desktop files ¦ k = GLib.KeyFile(); k.load_from_file(p, 0); k.get_string("Groupe", "cle"); k.set_string("G","c","v"); k.save_to_file(p)
GLib.spawn_async ¦ Lancer un processus ¦ Launch a process ¦ GLib.spawn_async(["ls","-l"], flags=GLib.SpawnFlags.SEARCH_PATH)
Gio.Subprocess ¦ Processus avec sortie asynchrone ¦ Process with async output ¦ p = Gio.Subprocess.new(["ls"], Gio.SubprocessFlags.STDOUT_PIPE); p.communicate_utf8_async(None, None, lambda pr, res: pr.communicate_utf8_finish(res))
Gio.File ¦ Fichier/dossier abstrait ¦ Abstract file/folder ¦ f = Gio.File.new_for_path(p); f.get_path(); f.get_basename(); f.query_exists(); f.load_contents_async(None, cb); f.replace_contents_async(...); f.delete(None); f.make_directory_with_parents(None); f.get_parent()
Gio.File lister ¦ Énumérer un dossier ¦ List a folder ¦ for i in f.enumerate_children("standard::name", 0, None): i.get_name()
Gio.FileMonitor ¦ Surveiller les changements ¦ Watch for changes ¦ m = f.monitor_file(Gio.FileMonitorFlags.NONE, None); m.connect("changed", lambda mon, a, b, ev: ...)
Gio.Settings ¦ Réglages dconf/GSettings (schéma requis) ¦ dconf/GSettings (schema required) ¦ s = Gio.Settings.new("org.ex.App"); s.get_string("cle"); s.set_boolean("b", True); s.bind("b", w, "active", Gio.SettingsBindFlags.DEFAULT)
Gio.AppInfo ¦ Lancer une appli / ouvrir par défaut ¦ Launch an app / open by default ¦ Gio.AppInfo.launch_default_for_uri("https://x.org", None); Gio.AppInfo.get_all()
Gio.DBus ¦ Parler à D-Bus ¦ Talk to D-Bus ¦ b = Gio.bus_get_sync(Gio.BusType.SESSION, None); Gio.DBusProxy.new_sync(b, 0, None, "org.x", "/org/x", "org.x.I", None)
Gio.Task / Cancellable ¦ Opérations annulables ¦ Cancellable operations ¦ c = Gio.Cancellable(); op(None, c, cb); c.cancel()
Gio.ListModel ¦ Interface des modèles de liste ¦ List model interface ¦ m.get_n_items(); m.get_item(i); m.connect("items-changed", lambda m, pos, rem, add: ...)
Gio.Resource ¦ Ressources embarquées ¦ Embedded resources ¦ r = Gio.Resource.load("a.gresource"); Gio.resources_register(r)
Gio.NetworkMonitor ¦ État du réseau ¦ Network state ¦ Gio.NetworkMonitor.get_default().get_network_available()
Gio.Icon / ThemedIcon ¦ Icônes abstraites ¦ Abstract icons ¦ Gio.ThemedIcon.new("folder-symbolic")
Gio.ContentType ¦ Type MIME d'un fichier ¦ File MIME type ¦ Gio.content_type_guess("a.png", None)[0]
Gio.Socket* / Soup.Session ¦ Réseau (HTTP avec Soup) ¦ Networking (HTTP with Soup) ¦ s = Soup.Session(); m = Soup.Message.new("GET", "https://x.org"); s.send_and_read_async(m, GLib.PRIORITY_DEFAULT, None, cb)
Gio.UnixInputStream / DataInputStream ¦ Flux de lecture ligne à ligne ¦ Line-by-line read streams ¦ Gio.DataInputStream.new(stream).read_line_utf8(None)
"""))

S.append(("Autres bibliothèques : Pango, GStreamer, Poppler, Vte, Rsvg", "Other libraries: Pango, GStreamer, Poppler, Vte, Rsvg",
"Chacune se charge avec `gi.require_version` (voir §Imports).", "Each loads with `gi.require_version` (see §Imports).", """
Pango.Layout ¦ Mise en page texte ¦ Text layout ¦ l = w.create_pango_layout("x"); l.set_width(300*Pango.SCALE); l.set_wrap(Pango.WrapMode.WORD_CHAR); l.get_pixel_size()
Pango.EllipsizeMode ¦ Troncature ¦ Truncation ¦ Pango.EllipsizeMode.END / MIDDLE / START / NONE
Gst.parse_launch ¦ Pipeline audio/vidéo par description ¦ Pipeline by description ¦ p = Gst.parse_launch("playbin uri=file:///a.mp3"); p.set_state(Gst.State.PLAYING); p.set_state(Gst.State.NULL)
Gst bus ¦ Messages (EOS, erreurs) ¦ Messages (EOS, errors) ¦ b = p.get_bus(); b.add_signal_watch(); b.connect("message::eos", cb); b.connect("message::error", cb)
Gst position ¦ Durée/position/seek ¦ Duration/position/seek ¦ p.query_duration(Gst.Format.TIME); p.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, ns)
Gtk.MediaFile ¦ Lecture simple sans GStreamer direct ¦ Simple playback without direct GStreamer ¦ Gtk.MediaFile.new_for_filename("a.mp3").play()
Poppler.Document ¦ Ouvrir un PDF ¦ Open a PDF ¦ d = Poppler.Document.new_from_file("file:///a.pdf", None); d.get_n_pages(); d.get_page(0).get_size()
Poppler.Page ¦ Rendre une page dans cairo ¦ Render a page into cairo ¦ page.render(cr); page.get_text()
Vte.Terminal ¦ Terminal intégré ¦ Embedded terminal ¦ t = Vte.Terminal(); t.spawn_async(Vte.PtyFlags.DEFAULT, None, ["/bin/bash"], None, GLib.SpawnFlags.DEFAULT, None, None, -1, None, None); t.feed_child(b"ls\\n"); t.copy_clipboard()
Vte réglages ¦ Police, couleurs, défilement ¦ Font, colours, scrollback ¦ t.set_font(Pango.FontDescription("Monospace 11")); t.set_scrollback_lines(10000); t.set_colors(fg, bg, palette)
Rsvg.Handle ¦ Charger un SVG ¦ Load an SVG ¦ h = Rsvg.Handle.new_from_file("a.svg"); h.render_cairo(cr)
Secret ¦ Mots de passe dans le trousseau ¦ Passwords in keyring ¦ Secret.password_store_sync(schema, {"k":"v"}, Secret.COLLECTION_DEFAULT, "label", "mdp", None)
GdkPixbuf.PixbufAnimation ¦ GIF animés ¦ Animated GIFs ¦ GdkPixbuf.PixbufAnimation.new_from_file("a.gif")
"""))

S.append(("Interfaces décrites en XML (Gtk.Builder, .ui)", "UI described in XML (Gtk.Builder, .ui)",
"Facultatif : on peut tout construire en Python. Utile pour séparer le visuel du code.",
"Optional: everything can be built in Python. Useful to separate visuals from code.", """
Gtk.Builder ¦ Construire depuis une chaîne/un fichier ¦ Build from a string/file ¦ b = Gtk.Builder.new_from_string(XML, -1); w = b.get_object("fenetre"); Gtk.Builder.new_from_file("a.ui")
Structure .ui ¦ Squelette minimal ¦ Minimal skeleton ¦ <interface><object class="GtkBox" id="b"><property name="orientation">vertical</property><child><object class="GtkButton"><property name="label">OK</property><signal name="clicked" handler="on_ok"/></object></child></object></interface>
Connecter les signaux ¦ Relier handler="…" à des méthodes ¦ Link handler="…" to methods ¦ b.connect_signals(self)  # GTK 4 : via Gtk.Template ou BuilderScope
Template ¦ <template class="Mon" parent="GtkBox"> + @Gtk.Template ¦ <template class="Mon" parent="GtkBox"> + @Gtk.Template ¦ @Gtk.Template(string=XML) class Mon(Gtk.Box): __gtype_name__ = "Mon"
Menu XML ¦ <menu id="m"><item><attribute name="label">…</attribute><attribute name="action">win.x</attribute></item></menu> ¦ <menu id="m"><item><attribute name="label">…</attribute><attribute name="action">win.x</attribute></item></menu> ¦ b.get_object("m")
Libellés traduisibles ¦ translatable="yes" ¦ translatable="yes" ¦ <property name="label" translatable="yes">Texte</property>
Blueprint ¦ Langage alternatif compilé en .ui ¦ Alternative language compiled to .ui ¦ blueprint-compiler compile a.blp > a.ui
"""))

S.append(("Pièges : GTK 3 → GTK 4 (anciens noms à ne plus utiliser)", "Pitfalls: GTK 3 → GTK 4 (old names to stop using)",
"Si un exemple trouvé en ligne utilise la colonne de gauche, c'est du GTK 3 : à convertir.",
"If an online example uses the left column, it is GTK 3: convert it.", """
Gtk.main() ¦ Boucle principale ¦ Main loop ¦ app.run(None)  /  GLib.MainLoop().run()
window.show_all() ¦ Plus de show_all ¦ No more show_all ¦ window.present()  (les widgets sont visibles par défaut)
container.add(w) ¦ Ajout à un conteneur ¦ Adding to a container ¦ box.append(w)  /  win.set_child(w)
pack_start / pack_end ¦ Empilement Box ¦ Box packing ¦ box.append(w) / box.prepend(w) ; HeaderBar : pack_start/pack_end restent
Gtk.VBox / Gtk.HBox ¦ Boîtes ¦ Boxes ¦ Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
Gtk.Window.set_position ¦ Position de fenêtre ¦ Window position ¦ supprimé (le compositeur décide) — present() seulement
button-press-event ¦ Signaux d'événements ¦ Event signals ¦ Gtk.GestureClick / Gtk.EventControllerKey / EventControllerMotion
Gtk.Menu / MenuItem ¦ Menus ¦ Menus ¦ Gio.Menu + Gtk.PopoverMenu / Gtk.MenuButton
Gtk.FileChooserDialog ¦ Choix de fichier ¦ File chooser ¦ Gtk.FileDialog (asynchrone)
dialog.run() ¦ Dialogue bloquant ¦ Blocking dialog ¦ dlg.choose(...)/present() + callback ; jamais de run()
Gtk.Image.new_from_stock ¦ Icônes stock ¦ Stock icons ¦ noms d'icônes freedesktop *-symbolic
Gtk.Label.set_text avec & ¦ Mnémoniques/échappement ¦ Mnemonics/escaping ¦ GLib.markup_escape_text(texte) avant set_markup
Gtk.STYLE_PROVIDER ¦ Style global ¦ Global style ¦ add_provider_for_display(Gdk.Display.get_default(), p, prio)
Gtk.Widget.override_background_color ¦ Couleurs en Python ¦ Colours in Python ¦ CSS + add_css_class
Gtk.Widget.get_window / Gdk.Window ¦ Fenêtres Gdk ¦ Gdk windows ¦ get_native().get_surface() ; Gdk.Surface
Gtk.ScrolledWindow.add ¦ Contenu défilant ¦ Scrolled content ¦ sw.set_child(w)
Gtk.Button.set_image ¦ Image dans bouton ¦ Image in button ¦ Gtk.Button.new_from_icon_name(...) ou set_child(box)
Gtk.StatusIcon / SystemTray ¦ Icône de notification ¦ Tray icon ¦ non disponible : Gio.Notification ou portail
Gtk.ComboBox + ListStore ¦ Listes déroulantes ¦ Dropdowns ¦ Gtk.DropDown + Gtk.StringList
Gtk.TreeView ¦ Tableaux/arbres ¦ Tables/trees ¦ Gtk.ColumnView / ListView (TreeView reste utilisable, déprécié en 4.10)
WebKit2 (4.0/4.1) ¦ Navigateur ¦ Browser ¦ WebKit 6.0 : gi.require_version("WebKit","6.0")
Gtk.Window.set_keep_above ¦ Au-dessus ¦ Always on top ¦ non garanti sous Wayland ; X11 : propriétés EWMH en best-effort
Gdk.Screen ¦ Écran ¦ Screen ¦ Gdk.Display.get_default()
GLib.idle_add depuis thread ¦ Toujours passer par idle_add pour toucher l'UI ¦ Always go through idle_add to touch the UI ¦ GLib.idle_add(callback, *args) ; jamais widget.set_* directement dans un thread
Callback qui renvoie True ¦ idle/timeout se répètent tant que True ¦ idle/timeout repeat while True ¦ renvoyer False pour s'arrêter
"""))

RECIPES = [
("Fenêtre minimale avec un bouton", "Minimal window with a button", """import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

def activer(app):
    win = Gtk.ApplicationWindow(application=app, title="Exemple", default_width=360, default_height=200)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
    lbl = Gtk.Label(label="Bonjour")
    btn = Gtk.Button(label="Cliquer")
    btn.connect("clicked", lambda b: lbl.set_text("Cliqué"))
    box.append(lbl); box.append(btn)
    win.set_child(box)
    win.present()

app = Gtk.Application(application_id="org.exemple.App")
app.connect("activate", activer)
app.run(None)"""),
("Matrice de boutons sans barre de défilement", "Button matrix without scrollbar", """grid = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                   min_children_per_line=3, max_children_per_line=6, column_spacing=4, row_spacing=4)
for nom in noms:
    b = Gtk.Button(label=nom)
    b.connect("clicked", lambda _b, n=nom: print(n))
    grid.append(b)
pop = Gtk.Popover(); pop.set_child(grid)
menu = Gtk.MenuButton(label="⇄"); menu.set_popover(pop)"""),
("Tâche longue sans geler l'interface", "Long task without freezing the UI", """import threading
from gi.repository import GLib

def travail():
    resultat = calcul_long()
    GLib.idle_add(afficher, resultat)

def afficher(resultat):
    label.set_text(str(resultat))
    return GLib.SOURCE_REMOVE

threading.Thread(target=travail, daemon=True).start()"""),
("Ouvrir un fichier (dialogue asynchrone)", "Open a file (async dialog)", """def choisi(dlg, res):
    try:
        f = dlg.open_finish(res)
    except GLib.Error:
        return
    print(f.get_path())

Gtk.FileDialog(title="Ouvrir").open(win, None, choisi)"""),
("Confirmation avant suppression", "Confirm before deleting", """d = Gtk.AlertDialog(message="Supprimer ?", detail="Cette action est irréversible.")
d.set_buttons(["Annuler", "Supprimer"]); d.set_cancel_button(0); d.set_default_button(0)
def fini(dlg, res):
    if dlg.choose_finish(res) == 1:
        supprimer()
d.choose(win, None, fini)"""),
("Raccourci clavier global de la fenêtre", "Window-wide keyboard shortcut", """def touche(ctrl, keyval, keycode, state):
    if keyval == Gdk.KEY_s and state & Gdk.ModifierType.CONTROL_MASK:
        enregistrer(); return True
    return False
k = Gtk.EventControllerKey(); k.connect("key-pressed", touche); win.add_controller(k)"""),
("Clic droit → menu contextuel", "Right click → context menu", """menu = Gio.Menu(); menu.append("Copier", "win.copier"); menu.append("Coller", "win.coller")
pm = Gtk.PopoverMenu.new_from_model(menu); pm.set_parent(widget); pm.set_has_arrow(False)
g = Gtk.GestureClick(button=3)
def droit(gest, n, x, y):
    r = Gdk.Rectangle(); r.x, r.y, r.width, r.height = int(x), int(y), 1, 1
    pm.set_pointing_to(r); pm.popup()
g.connect("pressed", droit); widget.add_controller(g)"""),
("Glisser-déposer de fichiers sur un widget", "Drag and drop files onto a widget", """def depose(cible, value, x, y):
    for f in value.get_files():
        print(f.get_path())
    return True
dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
dt.connect("drop", depose); widget.add_controller(dt)"""),
("Liste moderne avec filtre de recherche", "Modern list with search filter", """class Ligne(GObject.Object):
    nom = GObject.Property(type=str)
    def __init__(self, nom): super().__init__(nom=nom)

store = Gio.ListStore.new(Ligne)
for n in ["alpha", "beta", "gamma"]: store.append(Ligne(n))
expr = Gtk.PropertyExpression.new(Ligne, None, "nom")
filtre = Gtk.StringFilter(expression=expr, ignore_case=True)
model = Gtk.SingleSelection(model=Gtk.FilterListModel(model=store, filter=filtre))
fabrique = Gtk.SignalListItemFactory()
fabrique.connect("setup", lambda f, li: li.set_child(Gtk.Label(xalign=0)))
fabrique.connect("bind", lambda f, li: li.get_child().set_text(li.get_item().nom))
vue = Gtk.ListView(model=model, factory=fabrique)
recherche = Gtk.SearchEntry(); recherche.connect("search-changed", lambda e: filtre.set_search(e.get_text()))"""),
("Dessiner avec cairo et animer", "Draw with cairo and animate", """import math
angle = [0.0]
def dessiner(area, cr, w, h):
    cr.translate(w / 2, h / 2); cr.rotate(angle[0])
    cr.set_source_rgb(0.9, 0.2, 0.2); cr.rectangle(-30, -30, 60, 60); cr.fill()
da = Gtk.DrawingArea(content_width=200, content_height=200); da.set_draw_func(dessiner)
def tick(widget, clock):
    angle[0] += 0.03; widget.queue_draw(); return GLib.SOURCE_CONTINUE
da.add_tick_callback(tick)"""),
("Navigateur minimal avec barre d'adresse", "Minimal browser with address bar", """wv = WebKit.WebView(hexpand=True, vexpand=True)
adresse = Gtk.Entry(hexpand=True)
adresse.connect("activate", lambda e: wv.load_uri(e.get_text()))
wv.connect("notify::uri", lambda w, p: adresse.set_text(w.get_uri() or ""))
barre = Gtk.Box(spacing=4); barre.append(adresse)
page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); page.append(barre); page.append(wv)
wv.load_uri("https://example.org")"""),
("Éditeur de code avec coloration", "Code editor with highlighting", """buf = GtkSource.Buffer()
buf.set_language(GtkSource.LanguageManager.get_default().get_language("python"))
buf.set_style_scheme(GtkSource.StyleSchemeManager.get_default().get_scheme("Adwaita-dark"))
vue = GtkSource.View(buffer=buf, show_line_numbers=True, monospace=True, auto_indent=True)
sc = Gtk.ScrolledWindow(child=vue, vexpand=True)"""),
("Appliquer un style CSS à toute l'application", "Apply a CSS style app-wide", """css = Gtk.CssProvider()
css.load_from_string('''
.carte { background: alpha(@accent_bg_color, 0.15); border-radius: 12px; padding: 12px; }
.carte:hover { background: alpha(@accent_bg_color, 0.3); }
''')
Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
widget.add_css_class("carte")"""),
("Notification non bloquante (toast)", "Non-blocking notification (toast)", """overlay = Adw.ToastOverlay(); overlay.set_child(contenu)
overlay.add_toast(Adw.Toast(title="Enregistré", timeout=3))"""),
("Page de préférences Libadwaita", "Libadwaita preferences page", """page = Adw.PreferencesPage(); groupe = Adw.PreferencesGroup(title="Général"); page.add(groupe)
ligne = Adw.SwitchRow(title="Mode sombre"); groupe.add(ligne)
ligne.connect("notify::active", lambda r, p: Adw.StyleManager.get_default().set_color_scheme(
    Adw.ColorScheme.FORCE_DARK if r.get_active() else Adw.ColorScheme.DEFAULT))
dlg = Adw.PreferencesDialog(); dlg.add(page); dlg.present(win)"""),
("Lancer une commande et lire sa sortie", "Run a command and read its output", """p = Gio.Subprocess.new(["ls", "-l"], Gio.SubprocessFlags.STDOUT_PIPE)
def fini(proc, res):
    ok, sortie, _err = proc.communicate_utf8_finish(res)
    texte.get_buffer().set_text(sortie or "")
p.communicate_utf8_async(None, None, fini)"""),
("Pont JavaScript → Python dans un WebView", "JavaScript → Python bridge in a WebView", """ucm = WebKit.UserContentManager()
ucm.register_script_message_handler("app", None)
ucm.connect("script-message-received::app", lambda m, v: print("reçu :", v.to_string()))
wv = WebKit.WebView(user_content_manager=ucm)
wv.load_html("<button onclick=\\"window.webkit.messageHandlers.app.postMessage('salut')\\">Envoyer</button>", "file:///")"""),
("Lier un interrupteur à une propriété", "Bind a switch to a property", """sw = Gtk.Switch(); zone = Gtk.Box()
sw.bind_property("active", zone, "visible", GObject.BindingFlags.SYNC_CREATE)"""),
("Réagir au redimensionnement (mise en page adaptative)", "React to resizing (adaptive layout)", """def verifier(widget, clock):
    portrait = widget.get_height() > widget.get_width()
    boite.set_orientation(Gtk.Orientation.VERTICAL if portrait else Gtk.Orientation.HORIZONTAL)
    return GLib.SOURCE_CONTINUE
win.add_tick_callback(verifier)   # ou Adw.Breakpoint pour une condition de largeur"""),
]

import re

def cell(txt, code=False):
    txt = txt.strip().replace("|", "\\|")
    if code:
        parts = [p.strip() for p in txt.split("⏎")]
        txt = "<br>".join("`" + p.replace("`", "'") + "`" for p in parts)
    return txt

def anchor(i, title):
    return f"s{i}"

def render(lang):
    fr = lang == "fr"
    o = []
    o.append("# @NAME@ — " + ("Dictionnaire GTK : élément → code" if fr else "GTK dictionary: element → code"))
    o.append("")
    o.append(("Table de correspondance complète pour **assister l'écriture d'une interface** dans ce plugin : pour chaque élément (widget, contrôleur, "
              "bibliothèque, mécanisme de style ou d'événement) : **à quoi il sert** et **le code pour le créer, le manipuler, le styliser, lire ses événements et le contrôler**. "
              "Couvre GTK 4, Libadwaita, GtkSource 5, WebKit 6.0, Gdk/Gsk/Graphene, Gio/GLib/GObject, Pango/cairo, GStreamer, Poppler, Vte, Soup."
              if fr else
              "Complete correspondence table to **help write a user interface** in this plugin: for each element (widget, controller, library, styling or event mechanism): "
              "**what it is for** and **the code to create, manipulate, style, read events from and control it**. Covers GTK 4, Libadwaita, GtkSource 5, WebKit 6.0, "
              "Gdk/Gsk/Graphene, Gio/GLib/GObject, Pango/cairo, GStreamer, Poppler, Vte, Soup."))
    o.append("")
    o.append(("> Dans les exemples, `w` est un widget quelconque, `win` la fenêtre, `cb` une fonction de rappel. Les extraits sont des **modèles à adapter**, pas des programmes complets (programmes complets : §Recettes à la fin). "
              "Le plugin de base (`window.py`, `view.py`) montre ces éléments en action ; l'API de l'hôte est dans `README.md`."
              if fr else
              "> In the examples, `w` is any widget, `win` the window, `cb` a callback. Snippets are **templates to adapt**, not whole programs (whole programs: §Recipes at the end). "
              "The base plugin (`window.py`, `view.py`) shows these elements in action; the host API is in `README.en.md`."))
    o.append("")
    o.append(("**Trois règles à ne jamais oublier** : (1) GTK 4 uniquement — `gi.require_version(\"Gtk\", \"4.0\")` avant tout import ; (2) ne jamais bloquer la boucle graphique : travail long = thread + `GLib.idle_add`, ou API `_async` ; "
              "(3) toucher l'interface depuis le fil principal uniquement."
              if fr else
              "**Three rules to never forget**: (1) GTK 4 only — `gi.require_version(\"Gtk\", \"4.0\")` before any import; (2) never block the graphical loop: long work = thread + `GLib.idle_add`, or `_async` APIs; "
              "(3) touch the UI from the main thread only."))
    o.append("")
    o.append("## " + ("Sommaire" if fr else "Contents"))
    o.append("")
    for i, s in enumerate(S, 1):
        o.append(f"{i}. [{s[0] if fr else s[1]}](#{anchor(i, s[0])})")
    o.append(f"{len(S)+1}. [{'Recettes : du besoin au programme' if fr else 'Recipes: from need to program'}](#recettes)")
    o.append(f"{len(S)+2}. [{'Index alphabétique des éléments' if fr else 'Alphabetical index of elements'}](#index)")
    o.append("")
    total = 0
    index = []
    for i, (tf, te, intro_f, intro_e, body) in enumerate(S, 1):
        o.append(f'<a id="{anchor(i, tf)}"></a>')
        o.append(f"## {i}. {tf if fr else te}")
        o.append("")
        o.append(intro_f if fr else intro_e)
        o.append("")
        o.append("| " + ("Élément" if fr else "Element") + " | " + ("Rôle" if fr else "Purpose") + " | " + ("Code (créer · manipuler · événements)" if fr else "Code (create · manipulate · events)") + " |")
        o.append("|---|---|---|")
        for line in body.strip().splitlines():
            p = [x.strip() for x in line.split("¦")]
            assert len(p) == 4, line
            name, f_, e_, code = p
            o.append(f"| **{cell(name)}** | {cell(f_ if fr else e_)} | {cell(code, True)} |")
            index.append((name, i)); total += 1
        o.append("")
    o.append('<a id="recettes"></a>')
    o.append("## " + f"{len(S)+1}. " + ("Recettes : du besoin au programme" if fr else "Recipes: from need to program"))
    o.append("")
    for tf, te, code in RECIPES:
        o.append(f"### {tf if fr else te}")
        o.append("")
        o.append("```python"); o.append(code); o.append("```"); o.append("")
    o.append('<a id="index"></a>')
    o.append("## " + f"{len(S)+2}. " + ("Index alphabétique des éléments" if fr else "Alphabetical index of elements"))
    o.append("")
    o.append("(" + ("élément → section" if fr else "element → section") + ")")
    o.append("")
    seen = set(); items = []
    for n, i in sorted(index, key=lambda t: t[0].lower()):
        k = (n, i)
        if k in seen: continue
        seen.add(k); items.append(f"[{n}](#{anchor(i, S[i-1][0])})")
    o.append(" · ".join(items))
    o.append("")
    o.append("---")
    o.append(("Ce dictionnaire est **généré** : pour le compléter, ajouter une ligne `Élément ¦ FR ¦ EN ¦ code` dans les fichiers de données de `scripts/generer_gtk_dictionnaire.py` puis le relancer ; ne pas éditer GTK.md à la main."
              if fr else
              "This dictionary is **generated**: to extend it, add an `Element ¦ FR ¦ EN ¦ code` line in the data files of `scripts/generer_gtk_dictionnaire.py` then rerun it; do not edit GTK.en.md by hand."))
    return "\n".join(o) + "\n", total


# Le dictionnaire est écrit pour les plugins ; la copie du gabarit d'extension (serena_extension_template/) en reprend les phrases qui parlent du plugin.
_POUR_EXTENSION = {
    "fr": (("dans ce plugin", "dans cette extension"),
           ("Le plugin de base (`window.py`, `view.py`) montre ces éléments en action ; l'API de l'hôte est dans `README.md`.",
            "`features/ui.py` montre un bouton en action ; l'API d'extension est dans `README.md`."),
           ("Un plugin reçoit sa fenêtre parente de l'application : on crée des",
            "Une extension ou un plugin s'appuie sur la fenêtre de l'application (`api.window`) : on crée des")),
    "en": (("in this plugin:", "in this extension:"),
           ("The base plugin (`window.py`, `view.py`) shows these elements in action; the host API is in `README.en.md`.",
            "`features/ui.py` shows a button in action; the extension API is in `README.en.md`."),
           ("A plugin receives its parent window from the host: create",
            "An extension or plugin builds on the application window (`api.window`): create")),
}


def pour_extension(txt: str, lang: str) -> str:
    for a, b in _POUR_EXTENSION[lang]:
        txt = txt.replace(a, b)
    return txt


if __name__ == "__main__":
    from pathlib import Path
    racine = Path(__file__).resolve().parent.parent
    for lang, name in (("fr", "GTK.md"), ("en", "GTK.en.md")):
        txt, n = render(lang)
        (racine / "plugin_template" / name).write_text(txt, encoding="utf-8")
        (racine / "serena_extension_template" / name).write_text(pour_extension(txt, lang), encoding="utf-8")   # variante : le texte parle d'extension
        print(name, n, "entrées", len(txt) // 1024, "Ko")
