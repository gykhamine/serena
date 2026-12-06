# @NAME@ — GTK dictionary: element → code

Complete correspondence table to **help write a user interface** in this plugin: for each element (widget, controller, library, styling or event mechanism): **what it is for** and **the code to create, manipulate, style, read events from and control it**. Covers GTK 4, Libadwaita, GtkSource 5, WebKit 6.0, Gdk/Gsk/Graphene, Gio/GLib/GObject, Pango/cairo, GStreamer, Poppler, Vte, Soup.

> In the examples, `w` is any widget, `win` the window, `cb` a callback. Snippets are **templates to adapt**, not whole programs (whole programs: §Recipes at the end). The base plugin (`window.py`, `view.py`) shows these elements in action; the host API is in `README.en.md`.

**Three rules to never forget**: (1) GTK 4 only — `gi.require_version("Gtk", "4.0")` before any import; (2) never block the graphical loop: long work = thread + `GLib.idle_add`, or `_async` APIs; (3) touch the UI from the main thread only.

## Contents

1. [Imports and library versions](#s1)
2. [GObject: properties, signals, bindings, subclasses](#s2)
3. [Application, windows, actions, menus](#s3)
4. [Properties and methods common to all widgets (Gtk.Widget)](#s4)
5. [Containers and layout](#s5)
6. [Display: text, images, progress](#s6)
7. [Buttons and toggles](#s7)
8. [Input: entries, sliders, dropdowns](#s8)
9. [Lists and data models (ListView, ColumnView, TreeView)](#s9)
10. [Dialogs, popovers, notifications](#s10)
11. [Libadwaita (Adw): modern adaptive UI](#s11)
12. [Events: keyboard, mouse, gestures, drag and drop, shortcuts](#s12)
13. [2D/3D drawing: cairo, Snapshot, Gsk, colours](#s13)
14. [Styling: GTK CSS, themes, ready-made classes](#s14)
15. [Rich text and code editor: TextView, GtkSource](#s15)
16. [WebKit 6.0: embedded browser (WebView)](#s16)
17. [Gio / GLib: files, tasks, time, processes, settings](#s17)
18. [Other libraries: Pango, GStreamer, Poppler, Vte, Rsvg](#s18)
19. [UI described in XML (Gtk.Builder, .ui)](#s19)
20. [Pitfalls: GTK 3 → GTK 4 (old names to stop using)](#s20)
21. [Recipes: from need to program](#recettes)
22. [Alphabetical index of elements](#index)

<a id="s1"></a>
## 1. Imports and library versions

`gi.require_version` must come before the import. GTK 4 only: never `Gtk 3`, never `WebKit2` (it is `WebKit` 6.0).

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk** | GTK 4 toolkit (widgets, windows, controllers) | `gi.require_version("Gtk","4.0"); from gi.repository import Gtk` |
| **Gdk** | Display, keyboard, mouse, clipboard, RGBA colours, textures | `gi.require_version("Gdk","4.0"); from gi.repository import Gdk` |
| **Gsk** | Render nodes (used by Gtk.Snapshot) | `gi.require_version("Gsk","4.0"); from gi.repository import Gsk` |
| **Graphene** | Points, rectangles, 3D matrices for Snapshot | `gi.require_version("Graphene","1.0"); from gi.repository import Graphene` |
| **Adw** | Libadwaita: modern adaptive widgets, preferences, toasts, themes | `gi.require_version("Adw","1"); from gi.repository import Adw` |
| **GtkSource** | Code editor (highlighting, line numbers, search, completion) | `gi.require_version("GtkSource","5"); from gi.repository import GtkSource` |
| **WebKit** | Embedded browser (WebView) for GTK 4 | `gi.require_version("WebKit","6.0"); from gi.repository import WebKit` |
| **Gio** | Files, actions, menus, list models, subprocess, D-Bus, settings | `from gi.repository import Gio` |
| **GLib** | Main loop, timers, threads, variants, paths | `from gi.repository import GLib` |
| **GObject** | Object system: properties, signals, bindings | `from gi.repository import GObject` |
| **Pango** | Text layout, fonts, attributes | `gi.require_version("Pango","1.0"); from gi.repository import Pango` |
| **PangoCairo** | Pango text on a cairo context | `gi.require_version("PangoCairo","1.0"); from gi.repository import PangoCairo` |
| **cairo** | 2D vector drawing (pycairo, not gi) | `import cairo` |
| **GdkPixbuf** | Bitmap image loading/scaling | `gi.require_version("GdkPixbuf","2.0"); from gi.repository import GdkPixbuf` |
| **Gst** | GStreamer: audio/video | `gi.require_version("Gst","1.0"); from gi.repository import Gst; Gst.init(None)` |
| **Poppler** | PDF rendering | `gi.require_version("Poppler","0.18"); from gi.repository import Poppler` |
| **Vte** | Embedded terminal (GTK 4) | `gi.require_version("Vte","3.91"); from gi.repository import Vte` |
| **Soup** | HTTP client/server (libsoup 3) | `gi.require_version("Soup","3.0"); from gi.repository import Soup` |
| **Rsvg** | SVG rendering | `gi.require_version("Rsvg","2.0"); from gi.repository import Rsvg` |
| **Secret** | Password keyring | `gi.require_version("Secret","1"); from gi.repository import Secret` |
| **Test d'import** | Check a library exists without crashing | `try: gi.require_version("Vte","3.91")`<br>`except ValueError: Vte = None` |

<a id="s2"></a>
## 2. GObject: properties, signals, bindings, subclasses

Every widget is a GObject: same tools everywhere.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Lire une propriété** | Read a property (dashes → underscores with .props) | `w.get_property("hexpand"); w.props.hexpand; w.get_hexpand()` |
| **Écrire une propriété** | Set a property | `w.set_property("hexpand", True); w.props.hexpand = True` |
| **Créer avec propriétés** | Construct with named properties | `Gtk.Button(label="OK", hexpand=True)` |
| **connect** | Attach a handler to a signal (returns an id) | `hid = w.connect("clicked", self.on_click, user_data)` |
| **connect_after** | Run after the default handler | `w.connect_after("key-pressed", cb)` |
| **notify::prop** | React to a property change | `w.connect("notify::visible", lambda o, pspec: print(o.get_visible()))` |
| **disconnect** | Remove a handler | `w.disconnect(hid)` |
| **handler_block / unblock** | Suspend a handler (avoid loops) | `w.handler_block(hid); w.set_active(True); w.handler_unblock(hid)` |
| **emit** | Emit a signal by hand | `w.emit("clicked")` |
| **freeze_notify** | Batch notifications | `w.freeze_notify(); ...; w.thaw_notify()` |
| **bind_property** | Bind two properties (SYNC_CREATE, BIDIRECTIONAL, INVERT_BOOLEAN) | `a.bind_property("active", b, "sensitive", GObject.BindingFlags.SYNC_CREATE)` |
| **bind_property_full** | Binding with transform function | `a.bind_property("value", lbl, "label", 0, lambda b, v: f"{v:.0f}")` |
| **GObject.Property** | Declare a property on your class | `@GObject.Property(type=str, default="")`<br>`def nom(self): return self._nom` |
| **GObject.Signal** | Declare a custom signal | `@GObject.Signal(arg_types=(int,))`<br>`def change(self, valeur): pass` |
| **Sous-classe** | Subclass a widget | `class Mon(Gtk.Box): __gtype_name__ = "Mon"; def __init__(self): super().__init__(orientation=Gtk.Orientation.VERTICAL)` |
| **Override virtuel** | Override a virtual method (do_ prefix) | `def do_snapshot(self, snapshot): Gtk.Widget.do_snapshot(self, snapshot)` |
| **GObject.Object** | Plain data object for list models | `class Ligne(GObject.Object): nom = GObject.Property(type=str)` |
| **Gtk.Template** | Bind a class to a .ui file/string | `@Gtk.Template(string=XML)`<br>`class W(Gtk.Box): __gtype_name__ = "W"` |
| **Template.Child** | Get a child declared in the .ui | `bouton = Gtk.Template.Child("bouton")` |
| **Template.Callback** | Named handler in the .ui | `@Gtk.Template.Callback()`<br>`def on_click(self, btn): ...` |
| **GObject.Value** | Generic typed value | `v = GObject.Value(str, "x"); v.get_string()` |
| **Types** | Type constants for properties and models | `GObject.TYPE_STRING, TYPE_INT, TYPE_BOOLEAN, TYPE_DOUBLE, TYPE_PYOBJECT` |
| **Référence faible** | Avoid reference cycles (memory leaks) | `import weakref; ref = weakref.ref(self); w.connect("clicked", lambda *_: ref() and ref().on_click())` |

<a id="s3"></a>
## 3. Application, windows, actions, menus

A plugin receives its parent window from the host: create transient `Gtk.Window`/`Adw.Window`, never a second `Gtk.Application`.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.Application** | App lifecycle (application_id, run, activate/startup/shutdown/open signals) | `app = Gtk.Application(application_id="org.ex.App"); app.connect("activate", lambda a: Fenetre(a).present()); app.run(None)` |
| **Gtk.ApplicationWindow** | App-bound window (menus, shortcuts) | `win = Gtk.ApplicationWindow(application=app, title="T")` |
| **Gtk.Window** | Plain window | `win = Gtk.Window(title="T", default_width=800, default_height=600)` |
| **set_child** | Single window content | `win.set_child(box)` |
| **set_title / set_titlebar** | Title; custom title bar (HeaderBar) | `win.set_title("T"); win.set_titlebar(Gtk.HeaderBar())` |
| **set_default_size** | Initial size | `win.set_default_size(900, 600)` |
| **maximize / fullscreen** | Maximize / fullscreen (and unmaximize/unfullscreen) | `win.maximize(); win.fullscreen()` |
| **present / close / destroy** | Show on top; close; destroy | `win.present(); win.close(); win.destroy()` |
| **set_modal / set_transient_for** | Modal dialog tied to a parent | `dlg.set_modal(True); dlg.set_transient_for(parent)` |
| **set_hide_on_close** | Hide instead of destroy on close | `win.set_hide_on_close(True)` |
| **close-request** | Intercept closing (True = block) | `win.connect("close-request", lambda w: False)` |
| **set_resizable / set_decorated** | Resizable; decorations | `win.set_resizable(False); win.set_decorated(False)` |
| **set_default_widget / set_focus** | Default button (Enter); focused widget | `win.set_default_widget(btn); win.set_focus(entry)` |
| **is_active / is_maximized** | Window state | `win.is_active(); win.is_maximized(); win.is_fullscreen()` |
| **get_surface / get_native** | Underlying Gdk surface | `w.get_native().get_surface()` |
| **Gio.SimpleAction** | Named action (menus, shortcuts, buttons) | `a = Gio.SimpleAction.new("ouvrir", None); a.connect("activate", cb); win.add_action(a)` |
| **Action avec état** | Stateful action (bool/string) | `Gio.SimpleAction.new_stateful("mode", GLib.VariantType("s"), GLib.Variant("s","a"))` |
| **set_accels_for_action** | Keyboard accelerator for an action | `app.set_accels_for_action("win.ouvrir", ["<Primary>o"])` |
| **action_name** | Bind a button to an action | `Gtk.Button(label="Ouvrir", action_name="win.ouvrir")` |
| **Gio.Menu** | Declarative menu model | `m = Gio.Menu(); m.append("Ouvrir", "win.ouvrir"); m.append_section(None, autre)` |
| **Gio.MenuItem** | Detailed menu item (icon, target) | `it = Gio.MenuItem.new("Ouvrir","win.ouvrir"); m.append_item(it)` |
| **set_menubar** | Application menu bar | `app.set_menubar(menu_model)` |
| **Gtk.ShortcutsWindow** | Shortcuts help window | `défini en XML Gtk.Builder (ShortcutsSection/Group/Shortcut)` |
| **Adw.Application** | App with Libadwaita init (theme, style manager) | `app = Adw.Application(application_id="org.ex.App")` |
| **Adw.ApplicationWindow** | Libadwaita window (content via set_content, no GTK titlebar) | `win = Adw.ApplicationWindow(application=app); win.set_content(Adw.ToolbarView())` |
| **hold / release** | Keep app alive without window | `app.hold(); ...; app.release()` |
| **Gtk.Settings** | Global settings (dark theme, font, animations) | `s = Gtk.Settings.get_default(); s.set_property("gtk-application-prefer-dark-theme", True)` |
| **Gdk.Display** | Current display, clipboard, monitors | `d = Gdk.Display.get_default(); d.get_monitors(); d.get_clipboard()` |
| **Gdk.Monitor** | Monitor geometry | `m = d.get_monitors().get_item(0); r = m.get_geometry(); r.width, r.height` |

<a id="s4"></a>
## 4. Properties and methods common to all widgets (Gtk.Widget)

Valid for ALL widgets below.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **visible** | Show/hide (GTK 4: no more show_all) | `w.set_visible(False); w.get_visible(); w.is_visible()` |
| **sensitive** | Enabled/greyed out | `w.set_sensitive(False)` |
| **hexpand / vexpand** | Take free space | `w.set_hexpand(True); w.set_vexpand(True)` |
| **halign / valign** | Alignment: START, CENTER, END, FILL, BASELINE | `w.set_halign(Gtk.Align.CENTER)` |
| **Marges** | Outer margins | `w.set_margin_top(8); set_margin_bottom/start/end` |
| **size_request** | Requested minimum size (-1 = auto) | `w.set_size_request(200, -1)` |
| **css_classes** | Widget CSS classes | `w.add_css_class("suggested-action"); w.remove_css_class("x"); w.set_css_classes(["a","b"]); w.has_css_class("a")` |
| **css_name / name** | CSS node name / identifier (#id) | `w.set_name("ma-zone"); w.get_css_name()` |
| **tooltip** | Text or markup tooltip | `w.set_tooltip_text("Aide"); w.set_tooltip_markup("<b>Aide</b>")` |
| **opacity** | Transparency 0..1 | `w.set_opacity(0.5)` |
| **overflow** | Clip content (HIDDEN) | `w.set_overflow(Gtk.Overflow.HIDDEN)` |
| **focusable** | Can receive focus | `w.set_focusable(True); w.grab_focus(); w.has_focus(); w.is_focus()` |
| **can_target** | Receives/ignores clicks | `w.set_can_target(False)` |
| **cursor** | Mouse cursor | `w.set_cursor_from_name("pointer")` |
| **Parenté** | Walk the tree | `w.get_parent(); w.get_root(); w.get_ancestor(Gtk.Window); w.get_first_child(); w.get_last_child(); w.get_next_sibling(); w.get_prev_sibling()` |
| **Parcourir les enfants** | Loop over direct children | `c = w.get_first_child()`<br>`while c: ...; c = c.get_next_sibling()` |
| **Taille réelle** | Allocated size | `w.get_width(); w.get_height(); w.measure(Gtk.Orientation.HORIZONTAL, -1)` |
| **Coordonnées** | Convert/locate a position | `w.translate_coordinates(autre, x, y); w.compute_bounds(autre); w.pick(x, y, Gtk.PickFlags.DEFAULT)` |
| **Redessiner** | Request redraw/re-measure | `w.queue_draw(); w.queue_resize(); w.queue_allocate()` |
| **Tick** | Per-frame callback (animation) | `w.add_tick_callback(lambda wid, clock: GLib.SOURCE_CONTINUE)` |
| **Signaux de cycle** | Creation/display/destruction | `w.connect("realize", cb); "map"; "unmap"; "unrealize"; "destroy"; "show"; "hide"` |
| **state-flags-changed** | Hover/active/focus (states) | `w.get_state_flags() & Gtk.StateFlags.PRELIGHT` |
| **add_controller** | Add keyboard/mouse/gestures (see §Events) | `w.add_controller(ctrl); w.remove_controller(ctrl)` |
| **layout_manager** | Layout manager | `w.set_layout_manager(Gtk.BinLayout())` |
| **direction** | Text direction LTR/RTL | `w.set_direction(Gtk.TextDirection.RTL)` |
| **scale_factor** | Screen scale factor (HiDPI) | `w.get_scale_factor()` |
| **Pango du widget** | Text context/layout | `w.get_pango_context(); w.create_pango_layout("txt")` |
| **activate_action** | Trigger an action by name | `w.activate_action("win.ouvrir", None)` |
| **Accessibilité** | Role and properties for screen readers | `w.update_property([Gtk.AccessibleProperty.LABEL], ["Fermer"])` |
| **unparent** | Detach a child from its parent | `w.unparent()` |

<a id="s5"></a>
## 5. Containers and layout

GTK 4: add with `append`/`set_child`/`attach`; no more `pack_start`/`add`.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.Box** | Stacks horizontally/vertically | `b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); b.append(w); b.prepend(w); b.insert_child_after(w, ref); b.remove(w); b.reorder_child_after(w, ref); b.set_homogeneous(True)` |
| **Gtk.Grid** | Row/column grid | `g = Gtk.Grid(row_spacing=6, column_spacing=6); g.attach(w, col, row, largeur, hauteur); g.attach_next_to(w, ref, Gtk.PositionType.RIGHT, 1, 1); g.remove(w); g.set_row_homogeneous(True)` |
| **Gtk.CenterBox** | Start / center / end | `c = Gtk.CenterBox(); c.set_start_widget(a); c.set_center_widget(b); c.set_end_widget(d)` |
| **Gtk.Fixed** | Absolute pixel positions | `f = Gtk.Fixed(); f.put(w, x, y); f.move(w, x, y)` |
| **Gtk.Overlay** | Layer widgets | `o = Gtk.Overlay(); o.set_child(fond); o.add_overlay(dessus); o.set_measure_overlay(dessus, True)` |
| **Gtk.Paned** | Two resizable panes | `p = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL); p.set_start_child(a); p.set_end_child(b); p.set_position(250); p.set_resize_start_child(True); p.set_shrink_start_child(False)` |
| **Gtk.Stack** | Pages, one visible at a time | `s = Gtk.Stack(); s.add_titled(w, "id", "Titre"); s.add_named(w, "id"); s.set_visible_child_name("id"); s.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT); s.get_page(w).set_icon_name("x")` |
| **Gtk.StackSwitcher** | Tabs for a Stack | `sw = Gtk.StackSwitcher(stack=s)` |
| **Gtk.StackSidebar** | Sidebar for a Stack | `sb = Gtk.StackSidebar(stack=s)` |
| **Gtk.Notebook** | Classic tabs | `n = Gtk.Notebook(); n.append_page(contenu, Gtk.Label(label="T")); n.set_current_page(0); n.set_tab_reorderable(w, True); n.connect("switch-page", cb)` |
| **Gtk.Revealer** | Reveal/hide with animation | `r = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN); r.set_child(w); r.set_reveal_child(True)` |
| **Gtk.Expander** | Collapsible area | `e = Gtk.Expander(label="Plus"); e.set_child(w); e.set_expanded(True)` |
| **Gtk.Frame** | Frame with title | `f = Gtk.Frame(label="Titre"); f.set_child(w)` |
| **Gtk.AspectFrame** | Fixed aspect ratio | `a = Gtk.AspectFrame(ratio=16/9, obey_child=False)` |
| **Gtk.ScrolledWindow** | Scrollable area | `s = Gtk.ScrolledWindow(); s.set_child(w); s.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); s.set_min_content_height(200); s.set_propagate_natural_height(True); s.get_vadjustment().set_value(0)` |
| **Gtk.Viewport** | Window over larger content | `v = Gtk.Viewport(); v.set_child(w)` |
| **Gtk.FlowBox** | Reflowing grid (button matrix) | `fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, min_children_per_line=3, max_children_per_line=6); fb.append(w); fb.remove_all(); fb.set_filter_func(f); fb.set_sort_func(f); fb.connect("child-activated", cb)` |
| **Gtk.ListBox** | Vertical list of rows | `lb = Gtk.ListBox(); lb.append(Gtk.Label(label="x")); lb.get_row_at_index(0); lb.select_row(row); lb.connect("row-activated", cb); lb.set_header_func(f); lb.add_css_class("boxed-list")` |
| **Gtk.HeaderBar** | Title bar | `h = Gtk.HeaderBar(); h.pack_start(btn); h.pack_end(btn); h.set_title_widget(w); h.set_show_title_buttons(True)` |
| **Gtk.ActionBar** | Bottom action bar | `ab = Gtk.ActionBar(); ab.pack_start(w); ab.pack_end(w); ab.set_center_widget(w)` |
| **Gtk.Separator** | Separator line | `Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)` |
| **Gtk.SizeGroup** | Force the same size | `sg = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL); sg.add_widget(w)` |
| **Gtk.WindowHandle** | Area that drags the window | `Gtk.WindowHandle(child=w)` |
| **Gtk.Window.set_child multiple** | Single child: group them in a Box | `win.set_child(Gtk.Box())` |
| **Gtk.BinLayout / BoxLayout / GridLayout / CustomLayout / ConstraintLayout** | Custom layout managers | `w.set_layout_manager(Gtk.ConstraintLayout())` |
| **Gtk.Constraint** | Relative constraints between widgets | `Gtk.Constraint.new(a, Gtk.ConstraintAttribute.START, Gtk.ConstraintRelation.EQ, b, Gtk.ConstraintAttribute.END, 1.0, 8.0, Gtk.ConstraintStrength.REQUIRED)` |

<a id="s6"></a>
## 6. Display: text, images, progress

Widgets that show information without editing it.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.Label** | Text (Pango markup, wrap, ellipsis) | `l = Gtk.Label(label="x"); l.set_markup("<b>x</b>"); l.set_wrap(True); l.set_ellipsize(Pango.EllipsizeMode.END); l.set_xalign(0); l.set_selectable(True); l.set_max_width_chars(40); l.set_use_markup(True); l.set_justify(Gtk.Justification.CENTER); l.set_lines(2)` |
| **Gtk.Image** | Icon or image | `i = Gtk.Image.new_from_icon_name("document-open-symbolic"); i.set_from_file("a.png"); i.set_pixel_size(32); i.set_from_paintable(tex)` |
| **Gtk.Picture** | Scaling image (resizable content) | `p = Gtk.Picture.new_for_filename("a.png"); p.set_content_fit(Gtk.ContentFit.CONTAIN); p.set_can_shrink(True)` |
| **Gtk.Spinner** | Busy indicator | `sp = Gtk.Spinner(); sp.start(); sp.stop(); sp.set_spinning(True)` |
| **Gtk.ProgressBar** | Progress bar | `pb = Gtk.ProgressBar(); pb.set_fraction(0.4); pb.pulse(); pb.set_text("40%"); pb.set_show_text(True)` |
| **Gtk.LevelBar** | Level (threshold gauge) | `lv = Gtk.LevelBar(min_value=0, max_value=10); lv.set_value(7); lv.add_offset_value("high", 8)` |
| **Gtk.Calendar** | Calendar | `c = Gtk.Calendar(); c.get_date(); c.select_day(GLib.DateTime.new_now_local()); c.connect("day-selected", cb)` |
| **Gtk.Video / MediaControls** | Video playback and controls | `v = Gtk.Video.new_for_filename("a.webm"); v.set_autoplay(True); v.set_loop(True)` |
| **Gtk.MediaFile** | Headless media stream | `m = Gtk.MediaFile.new_for_filename("a.ogg"); m.play(); m.pause(); m.set_volume(0.5)` |
| **Gtk.DrawingArea** | Cairo drawing area | `da = Gtk.DrawingArea(); da.set_content_width(300); da.set_draw_func(lambda area, cr, w, h: ...)` |
| **Gtk.GLArea** | OpenGL area | `g = Gtk.GLArea(); g.connect("render", cb); g.connect("realize", cb); g.queue_render()` |
| **Gtk.Separator** | Separator | `Gtk.Separator()` |
| **Gtk.Tooltip** | Rich tooltip (query-tooltip signal) | `w.set_has_tooltip(True); w.connect("query-tooltip", lambda w, x, y, kb, tip: tip.set_text("t") or True)` |
| **Gtk.Fixed (icônes symboliques)** | Theme icon names: *-symbolic follow text colour | `"list-add-symbolic", "edit-delete-symbolic", "system-run-symbolic", "folder-open-symbolic", "document-save-symbolic"` |
| **Gtk.IconTheme** | Look up/add icons | `t = Gtk.IconTheme.get_for_display(Gdk.Display.get_default()); t.has_icon("x"); t.add_search_path("/chemin")` |
| **Texte Pango (balisage)** | <b> <i> <u> <s> <big> <small> <tt> <span foreground="#f00" size="large"> | `GLib.markup_escape_text(texte)` |

<a id="s7"></a>
## 7. Buttons and toggles

Main signal: `clicked` (Button), `toggled` (ToggleButton/CheckButton), `notify::active` (Switch).

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.Button** | Button (label or icon) | `b = Gtk.Button(label="OK"); b = Gtk.Button.new_from_icon_name("list-add-symbolic"); b.connect("clicked", cb); b.set_child(box); b.set_has_frame(False); b.add_css_class("suggested-action")` |
| **Gtk.ToggleButton** | Two-state button, groupable | `t = Gtk.ToggleButton(label="x"); t.set_active(True); t.set_group(autre); t.connect("toggled", cb)` |
| **Gtk.CheckButton** | Checkbox / radio (via group) | `c = Gtk.CheckButton(label="x"); c.set_active(True); r2.set_group(r1); c.set_inconsistent(True)` |
| **Gtk.Switch** | Switch | `s = Gtk.Switch(); s.set_active(True); s.connect("notify::active", lambda sw, p: sw.get_active())` |
| **Gtk.LinkButton** | Clickable link | `Gtk.LinkButton.new_with_label("https://x.org", "Site")` |
| **Gtk.MenuButton** | Button that opens a popover/menu | `m = Gtk.MenuButton(label="⋮"); m.set_popover(pop); m.set_menu_model(menu); m.set_direction(Gtk.ArrowType.LEFT); m.set_icon_name("open-menu-symbolic"); m.popdown()` |
| **Gtk.ColorDialogButton** | Colour picker | `cb = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog()); cb.get_rgba(); cb.connect("notify::rgba", cb2)` |
| **Gtk.FontDialogButton** | Font picker | `fb = Gtk.FontDialogButton(dialog=Gtk.FontDialog()); fb.get_font_desc()` |
| **Gtk.ScaleButton / VolumeButton** | Slider button (volume) | `v = Gtk.ScaleButton(); v.set_value(0.5)` |
| **Gtk.Button + Box** | Button with icon AND text | `b = Gtk.Button(); bx = Gtk.Box(spacing=6); bx.append(Gtk.Image.new_from_icon_name("x-symbolic")); bx.append(Gtk.Label(label="T")); b.set_child(bx)` |
| **Adw.ButtonContent** | Ready-made icon + text | `b.set_child(Adw.ButtonContent(icon_name="list-add-symbolic", label="Ajouter"))` |
| **Adw.SplitButton** | Button + dropdown menu | `Adw.SplitButton(label="Go", menu_model=m)` |
| **Adw.ToggleGroup** | Exclusive toggle button group | `g = Adw.ToggleGroup(); g.add(Adw.Toggle(label="A", name="a")); g.set_active_name("a")` |
| **Gtk.Button (appui long/clic droit)** | See §Events: GestureLongPress/GestureClick(button=3) | `g = Gtk.GestureClick(button=3); b.add_controller(g)` |

<a id="s8"></a>
## 8. Input: entries, sliders, dropdowns

Common `Gtk.Editable` interface: `get_text`, `set_text`, `changed`, `insert_text`, `select_region`.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.Entry** | Single-line text field | `e = Gtk.Entry(placeholder_text="Nom"); e.get_text(); e.set_text("x"); e.connect("activate", cb); e.connect("changed", cb); e.set_max_length(20); e.set_visibility(False); e.set_input_purpose(Gtk.InputPurpose.DIGITS); e.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, "x-symbolic")` |
| **Gtk.PasswordEntry** | Password (reveal button) | `p = Gtk.PasswordEntry(show_peek_icon=True)` |
| **Gtk.SearchEntry** | Search field (built-in delay) | `s = Gtk.SearchEntry(); s.connect("search-changed", cb); s.connect("stop-search", cb)` |
| **Gtk.SearchBar** | Hideable search bar | `sb = Gtk.SearchBar(); sb.set_child(s); sb.connect_entry(s); sb.set_key_capture_widget(win); sb.set_search_mode(True)` |
| **Gtk.SpinButton** | Number with arrows | `sp = Gtk.SpinButton.new_with_range(0, 100, 1); sp.set_value(5); sp.get_value_as_int(); sp.connect("value-changed", cb)` |
| **Gtk.Scale** | Slider | `sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); sc.set_draw_value(True); sc.add_mark(50, Gtk.PositionType.BOTTOM, "50"); sc.connect("value-changed", cb)` |
| **Gtk.Adjustment** | Shared value range | `a = Gtk.Adjustment(value=0, lower=0, upper=100, step_increment=1, page_increment=10)` |
| **Gtk.DropDown** | Dropdown (modern model) | `d = Gtk.DropDown.new_from_strings(["A","B"]); d.set_selected(1); d.get_selected_item().get_string(); d.connect("notify::selected", cb); d.set_enable_search(True)` |
| **Gtk.ComboBoxText** | Simple dropdown (legacy) | `c = Gtk.ComboBoxText(); c.append("id","Texte"); c.set_active_id("id"); c.get_active_id()` |
| **Gtk.TextView** | Multi-line text (see §Text) | `tv = Gtk.TextView(); tv.get_buffer().set_text("x")` |
| **Gtk.EditableLabel** | Click-to-edit label | `el = Gtk.EditableLabel(text="Titre"); el.start_editing()` |
| **Gtk.Editable** | Selection, cursor, input filtering | `e.select_region(0, -1); e.set_position(-1); e.set_editable(False); e.set_alignment(0.5)` |
| **Gtk.EntryBuffer** | Text shared between entries | `b = Gtk.EntryBuffer(); Gtk.Entry(buffer=b)` |
| **Gtk.EmojiChooser** | Emoji picker | `c = Gtk.EmojiChooser(); c.connect("emoji-picked", cb); c.set_parent(btn); c.popup()` |
| **Gtk.StringList** | String model for DropDown | `m = Gtk.StringList.new(["A","B"]); m.append("C"); m.remove(0); d.set_model(m)` |
| **Gtk.Expression** | Read a property from a model item | `Gtk.PropertyExpression.new(Item, None, "nom")` |
| **Validation de saisie** | Filter as you type (insert-text on the delegate) | `e.get_delegate().connect("insert-text", lambda ed, txt, ln, pos: ed.stop_emission_by_name("insert-text") if not txt.isdigit() else None)` |

<a id="s9"></a>
## 9. Lists and data models (ListView, ColumnView, TreeView)

GTK 4: `Gio.ListStore` + factory. `TreeView/ListStore` are the legacy system (kept for compatibility).

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gio.ListStore** | List model of objects | `st = Gio.ListStore.new(Ligne); st.append(o); st.remove(0); st.splice(0, st.get_n_items(), liste); st.remove_all(); st.get_item(i); st.get_n_items(); st.connect("items-changed", cb)` |
| **Gtk.SignalListItemFactory** | Cell factory (setup/bind/unbind/teardown) | `f = Gtk.SignalListItemFactory(); f.connect("setup", lambda fa, li: li.set_child(Gtk.Label())); f.connect("bind", lambda fa, li: li.get_child().set_text(li.get_item().nom))` |
| **Gtk.ListView** | Virtualised list | `lv = Gtk.ListView(model=Gtk.SingleSelection(model=st), factory=f); lv.connect("activate", lambda v, pos: ...)` |
| **Gtk.GridView** | Virtualised grid | `gv = Gtk.GridView(model=sel, factory=f); gv.set_max_columns(6); gv.set_min_columns(2)` |
| **Gtk.ColumnView** | Table with sortable columns | `cv = Gtk.ColumnView(model=sel); col = Gtk.ColumnViewColumn(title="Nom", factory=f); col.set_resizable(True); col.set_expand(True); cv.append_column(col)` |
| **Gtk.SingleSelection** | Single selection | `sel = Gtk.SingleSelection(model=st); sel.get_selected(); sel.get_selected_item(); sel.connect("selection-changed", cb)` |
| **Gtk.MultiSelection** | Multiple selection | `sel = Gtk.MultiSelection(model=st); sel.get_selection()` |
| **Gtk.NoSelection** | No selection | `Gtk.NoSelection(model=st)` |
| **Gtk.FilterListModel** | Filter a model | `fm = Gtk.FilterListModel(model=st, filter=Gtk.CustomFilter.new(lambda o: "a" in o.nom)); flt.changed(Gtk.FilterChange.DIFFERENT)` |
| **Gtk.StringFilter** | Text filter on a property | `Gtk.StringFilter(expression=Gtk.PropertyExpression.new(Ligne, None, "nom"), search="a")` |
| **Gtk.SortListModel** | Sort a model | `sm = Gtk.SortListModel(model=st, sorter=Gtk.CustomSorter.new(lambda a, b, d: (a.n > b.n) - (a.n < b.n)))` |
| **Gtk.StringSorter / ColumnView.sorter** | Sort by property; column sorting | `col.set_sorter(Gtk.StringSorter(expression=expr)); Gtk.SortListModel(model=st, sorter=cv.get_sorter())` |
| **Gtk.TreeListModel** | Tree (expandable rows) | `t = Gtk.TreeListModel.new(racine, False, True, lambda o: o.enfants_model); Gtk.TreeExpander` |
| **Gtk.TreeExpander** | Expand arrow in a cell | `ex = Gtk.TreeExpander(); ex.set_list_row(li.get_item())` |
| **Gtk.FlattenListModel / SliceListModel / MapListModel** | Flatten, slice, map a model | `Gtk.SliceListModel(model=st, offset=0, size=10)` |
| **Gtk.ListItem** | Cell: get_item/get_position/set_child/get_selected | `li.get_item(); li.get_position(); li.set_child(w)` |
| **Gtk.TreeView (ancien)** | Classic tree/table with Gtk.ListStore/TreeStore | `ls = Gtk.ListStore(str, int); ls.append(["a", 1]); tv = Gtk.TreeView(model=ls); tv.append_column(Gtk.TreeViewColumn("N", Gtk.CellRendererText(), text=0)); tv.get_selection().connect("changed", cb)` |
| **Défilement vers ligne** | Scroll an item into view | `lv.scroll_to(pos, Gtk.ListScrollFlags.FOCUS, None)` |

<a id="s10"></a>
## 10. Dialogs, popovers, notifications

GTK 4: file/colour/message dialogs are ASYNCHRONOUS (never a blocking `run()`).

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.AlertDialog** | Message with buttons | `d = Gtk.AlertDialog(message="Supprimer ?", detail="Irréversible"); d.set_buttons(["Annuler","Supprimer"]); d.set_cancel_button(0); d.set_default_button(0); d.choose(win, None, lambda dlg, res: dlg.choose_finish(res))` |
| **Gtk.FileDialog** | Open/save file or folder | `d = Gtk.FileDialog(title="Ouvrir"); d.open(win, None, lambda dlg, res: dlg.open_finish(res).get_path()); d.save(...); d.select_folder(...); d.open_multiple(...)` |
| **Gtk.FileFilter** | File type filter | `f = Gtk.FileFilter(); f.set_name("Python"); f.add_suffix("py"); f.add_mime_type("text/x-python"); ls = Gio.ListStore.new(Gtk.FileFilter); ls.append(f); d.set_filters(ls)` |
| **Gtk.ColorDialog** | Async colour chooser | `Gtk.ColorDialog().choose_rgba(win, Gdk.RGBA(), None, lambda d, r: d.choose_rgba_finish(r))` |
| **Gtk.FontDialog** | Async font chooser | `Gtk.FontDialog().choose_font(win, None, None, cb)` |
| **Gtk.UriLauncher / FileLauncher** | Open URL/file with default app | `Gtk.UriLauncher.new("https://x.org").launch(win, None, None)` |
| **Gtk.AboutDialog** | About window | `a = Gtk.AboutDialog(program_name="App", version="1.0", authors=["Moi"], license_type=Gtk.License.GPL_3_0); a.present()` |
| **Gtk.Dialog (déprécié)** | Legacy dialog: prefer Window/AlertDialog | `d = Gtk.Dialog(transient_for=win, modal=True)` |
| **Gtk.Popover** | Bubble anchored to a widget | `p = Gtk.Popover(); p.set_parent(btn); p.set_child(box); p.popup(); p.popdown(); p.set_autohide(True); p.set_position(Gtk.PositionType.BOTTOM); p.set_has_arrow(False); p.set_pointing_to(Gdk.Rectangle())` |
| **Gtk.PopoverMenu** | Context menu from a Gio.Menu | `pm = Gtk.PopoverMenu.new_from_model(menu); pm.set_parent(w); pm.popup()` |
| **Gtk.PopoverMenuBar** | Menu bar | `Gtk.PopoverMenuBar.new_from_model(menu)` |
| **Menu contextuel clic droit** | Button-3 GestureClick + popover | `g = Gtk.GestureClick(button=3); g.connect("pressed", lambda g, n, x, y: pm.popup()); w.add_controller(g)` |
| **Gtk.Window comme dialogue** | Modal secondary window | `d = Gtk.Window(transient_for=win, modal=True, title="T"); d.set_child(box); d.present()` |
| **Gtk.Window.set_destroy_with_parent** | Close with parent | `d.set_destroy_with_parent(True)` |
| **Adw.AlertDialog** | Modern alert (named responses) | `d = Adw.AlertDialog(heading="Quitter ?", body="Perte"); d.add_response("non","Non"); d.add_response("oui","Oui"); d.set_response_appearance("oui", Adw.ResponseAppearance.DESTRUCTIVE); d.choose(win, None, cb)` |
| **Adw.Dialog** | Adaptive window or sheet dialog | `d = Adw.Dialog(title="T"); d.set_child(box); d.present(win); d.close()` |
| **Adw.Toast** | Transient non-blocking notification | `overlay.add_toast(Adw.Toast(title="Enregistré", timeout=3)); t.set_button_label("Annuler"); t.connect("button-clicked", cb)` |
| **Gio.Notification** | System notification | `n = Gio.Notification.new("T"); n.set_body("x"); app.send_notification("id", n)` |
| **Gtk.InfoBar (ancien) / Adw.Banner** | Information banner | `b = Adw.Banner(title="Hors ligne", button_label="Réessayer", revealed=True)` |

<a id="s11"></a>
## 11. Libadwaita (Adw): modern adaptive UI

Requires `Adw.init()` or `Adw.Application`.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Adw.ToolbarView** | Content + top/bottom bars | `tv = Adw.ToolbarView(); tv.add_top_bar(Adw.HeaderBar()); tv.set_content(w); tv.add_bottom_bar(bar)` |
| **Adw.HeaderBar** | Modern title bar | `h = Adw.HeaderBar(); h.pack_start(b); h.set_title_widget(Adw.WindowTitle(title="T", subtitle="S"))` |
| **Adw.ToastOverlay** | Toast host | `o = Adw.ToastOverlay(); o.set_child(w)` |
| **Adw.NavigationView** | Page stack with back | `nv = Adw.NavigationView(); nv.add(Adw.NavigationPage.new(w, "Titre")); nv.push(page); nv.pop(); nv.get_visible_page()` |
| **Adw.NavigationSplitView** | Adaptive sidebar + content | `sv = Adw.NavigationSplitView(); sv.set_sidebar(Adw.NavigationPage.new(a,"A")); sv.set_content(Adw.NavigationPage.new(b,"B"))` |
| **Adw.OverlaySplitView** | Collapsible sidebar | `ov = Adw.OverlaySplitView(); ov.set_sidebar(a); ov.set_content(b); ov.set_show_sidebar(True)` |
| **Adw.TabView / TabBar / TabOverview** | Closable draggable tabs | `tv = Adw.TabView(); p = tv.append(w); p.set_title("T"); bar = Adw.TabBar(view=tv); tv.set_selected_page(p); tv.close_page(p)` |
| **Adw.ViewStack / ViewSwitcher** | Pages + tab switcher | `st = Adw.ViewStack(); st.add_titled_with_icon(w, "id", "T", "x-symbolic"); Adw.ViewSwitcher(stack=st, policy=Adw.ViewSwitcherPolicy.WIDE)` |
| **Adw.Clamp** | Limit content width | `c = Adw.Clamp(maximum_size=600); c.set_child(w)` |
| **Adw.Carousel** | Swipeable pages | `c = Adw.Carousel(); c.append(w); c.scroll_to(w, True)` |
| **Adw.Bin** | Single-child container | `b = Adw.Bin(); b.set_child(w)` |
| **Adw.Breakpoint** | Change properties by width | `bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 500sp")); bp.add_setter(sv, "collapsed", True); win.add_breakpoint(bp)` |
| **Adw.StatusPage** | Empty/error page with icon | `s = Adw.StatusPage(icon_name="folder-symbolic", title="Vide", description="Aucun fichier")` |
| **Adw.PreferencesPage / Group** | Preferences page in groups | `pg = Adw.PreferencesPage(); gr = Adw.PreferencesGroup(title="G"); pg.add(gr); gr.add(row)` |
| **Adw.PreferencesDialog** | Full preferences window | `d = Adw.PreferencesDialog(); d.add(pg); d.present(win)` |
| **Adw.ActionRow** | Title/subtitle row + widgets | `r = Adw.ActionRow(title="T", subtitle="S"); r.add_prefix(w); r.add_suffix(w); r.set_activatable_widget(sw)` |
| **Adw.SwitchRow** | Row with switch | `r = Adw.SwitchRow(title="Actif"); r.get_active(); r.connect("notify::active", cb)` |
| **Adw.EntryRow / PasswordEntryRow** | Row with entry | `r = Adw.EntryRow(title="Nom"); r.get_text()` |
| **Adw.ComboRow** | Row with dropdown | `r = Adw.ComboRow(title="Choix", model=Gtk.StringList.new(["A","B"])); r.get_selected()` |
| **Adw.SpinRow** | Row with number | `r = Adw.SpinRow.new_with_range(0, 100, 1)` |
| **Adw.ExpanderRow** | Expandable row | `r = Adw.ExpanderRow(title="Plus"); r.add_row(sub)` |
| **Adw.ButtonRow** | Button row | `Adw.ButtonRow(title="Ajouter")` |
| **Adw.Avatar** | User avatar | `Adw.Avatar(size=48, text="Alice", show_initials=True)` |
| **Adw.Spinner** | Modern busy indicator | `Adw.Spinner()` |
| **Adw.StyleManager** | Light/dark/system theme | `m = Adw.StyleManager.get_default(); m.set_color_scheme(Adw.ColorScheme.FORCE_DARK); m.get_dark(); m.connect("notify::dark", cb)` |
| **Adw.Animation** | Timed/spring animations | `a = Adw.TimedAnimation.new(w, 0, 1, 300, Adw.PropertyAnimationTarget.new(w, "opacity")); a.play()` |
| **Adw.WindowTitle** | Title + subtitle | `Adw.WindowTitle(title="T", subtitle="S")` |
| **Adw.Window / ApplicationWindow** | Window without GTK titlebar | `w = Adw.Window(); w.set_content(Adw.ToolbarView())` |
| **Adw.AboutDialog** | Modern about | `Adw.AboutDialog(application_name="App", version="1.0").present(win)` |
| **Adw.Bottom/Top sheet** | Sliding sheet | `Adw.BottomSheet()` |

<a id="s12"></a>
## 12. Events: keyboard, mouse, gestures, drag and drop, shortcuts

GTK 4: no more `button-press-event` signals. Add a CONTROLLER to the widget: `w.add_controller(...)`.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.EventControllerKey** | Keyboard keys (key-pressed/released) | `k = Gtk.EventControllerKey(); k.connect("key-pressed", lambda c, keyval, keycode, state: keyval == Gdk.KEY_Escape); w.add_controller(k)` |
| **Modificateurs** | Ctrl/Shift/Alt in state | `state & Gdk.ModifierType.CONTROL_MASK; SHIFT_MASK; ALT_MASK; SUPER_MASK` |
| **Noms de touches** | Constants and conversions | `Gdk.KEY_Return, KEY_Escape, KEY_Tab, KEY_Delete, KEY_F1, KEY_space; Gdk.keyval_name(keyval); Gdk.keyval_to_unicode(keyval)` |
| **Phase de propagation** | CAPTURE (before) or BUBBLE (after) | `k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)` |
| **Retour du gestionnaire** | True = event consumed, False = continues | `return Gdk.EVENT_STOP  # ou Gdk.EVENT_PROPAGATE` |
| **Gtk.GestureClick** | Single/double/triple click, chosen button | `g = Gtk.GestureClick(button=1); g.connect("pressed", lambda g, n_press, x, y: ...); g.connect("released", cb); w.add_controller(g)` |
| **Gtk.GestureLongPress** | Long press | `g = Gtk.GestureLongPress(); g.connect("pressed", lambda g, x, y: ...)` |
| **Gtk.GestureDrag** | Drag (offsets from start) | `g = Gtk.GestureDrag(); g.connect("drag-begin", lambda g, x, y: ...); g.connect("drag-update", lambda g, dx, dy: ...); g.connect("drag-end", cb)` |
| **Gtk.GestureSwipe** | Swipe (velocity) | `g = Gtk.GestureSwipe(); g.connect("swipe", lambda g, vx, vy: ...)` |
| **Gtk.GesturePan** | Directional pan | `Gtk.GesturePan(orientation=Gtk.Orientation.HORIZONTAL)` |
| **Gtk.GestureZoom** | Touch pinch | `g = Gtk.GestureZoom(); g.connect("scale-changed", lambda g, scale: ...)` |
| **Gtk.GestureRotate** | Touch rotate | `g = Gtk.GestureRotate(); g.connect("angle-changed", lambda g, angle, delta: ...)` |
| **Gtk.GestureStylus** | Stylus (pressure, tilt) | `Gtk.GestureStylus()` |
| **Gtk.EventControllerMotion** | Mouse: enter/leave/motion | `m = Gtk.EventControllerMotion(); m.connect("motion", lambda c, x, y: ...); m.connect("enter", cb); m.connect("leave", cb)` |
| **Gtk.EventControllerScroll** | Wheel/touchpad | `s = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL); s.connect("scroll", lambda c, dx, dy: ...)` |
| **Gtk.EventControllerFocus** | Focus gained/lost | `f = Gtk.EventControllerFocus(); f.connect("enter", cb); f.connect("leave", cb)` |
| **Gtk.EventControllerLegacy** | All raw Gdk events | `Gtk.EventControllerLegacy()` |
| **Gtk.ShortcutController** | Local shortcuts | `sc = Gtk.ShortcutController(); sc.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Control>s"), Gtk.CallbackAction.new(lambda w, a: True))); w.add_controller(sc); sc.set_scope(Gtk.ShortcutScope.GLOBAL)` |
| **Gtk.DragSource** | Drag source | `ds = Gtk.DragSource(); ds.set_actions(Gdk.DragAction.COPY); ds.connect("prepare", lambda s, x, y: Gdk.ContentProvider.new_for_value("texte")); w.add_controller(ds)` |
| **Gtk.DropTarget** | Drop target (text, files) | `dt = Gtk.DropTarget.new(Gio.File, Gdk.DragAction.COPY); dt.connect("drop", lambda t, value, x, y: print(value.get_path()) or True); w.add_controller(dt)` |
| **Types de dépôt** | str for text, Gdk.FileList for several files | `Gtk.DropTarget.new(str, Gdk.DragAction.COPY); Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)` |
| **Gtk.DropControllerMotion** | Hover during a drag | `Gtk.DropControllerMotion()` |
| **Gdk.Clipboard** | Clipboard (async) | `cb = w.get_clipboard(); cb.set("texte"); cb.read_text_async(None, lambda c, res: c.read_text_finish(res))` |
| **Gdk.ContentProvider** | Data offered to drag/copy | `Gdk.ContentProvider.new_for_value(GObject.Value(str, "x"))` |
| **Gestes multiples** | Make two gestures cooperate | `g2.group(g1); g1.set_state(Gtk.EventSequenceState.CLAIMED)` |
| **Minuterie** | Repeat over time (see §GLib) | `GLib.timeout_add(100, fonction)` |
| **Souris : position** | Widget-relative coordinates | `dans motion/pressed : x, y ; w.translate_coordinates(root, x, y)` |

<a id="s13"></a>
## 13. 2D/3D drawing: cairo, Snapshot, Gsk, colours

Two ways: `DrawingArea.set_draw_func` (cairo, simple) or `do_snapshot` (Gtk.Snapshot, GPU).

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **set_draw_func** | Cairo draw function | `da.set_draw_func(lambda area, cr, w, h, data=None: (cr.set_source_rgb(1,0,0), cr.rectangle(10,10,50,50), cr.fill()))` |
| **cairo contexte** | Paths and fills | `cr.move_to(x,y); cr.line_to(x,y); cr.curve_to(...); cr.arc(cx,cy,r,0,2*math.pi); cr.rectangle(x,y,w,h); cr.close_path(); cr.stroke(); cr.fill(); cr.paint()` |
| **cairo couleurs/traits** | Colour, width, alpha, gradients | `cr.set_source_rgba(r,g,b,a); cr.set_line_width(2); cr.set_line_cap(cairo.LINE_CAP_ROUND); g = cairo.LinearGradient(0,0,0,h); g.add_color_stop_rgb(0,1,1,1); cr.set_source(g)` |
| **cairo transformations** | Translate/rotate/scale/state | `cr.save(); cr.translate(x,y); cr.rotate(angle); cr.scale(sx,sy); cr.restore(); cr.clip()` |
| **cairo texte** | Text via Pango (preferred) | `l = PangoCairo.create_layout(cr); l.set_text("x", -1); l.set_font_description(Pango.FontDescription("Sans 12")); PangoCairo.show_layout(cr, l)` |
| **cairo image** | Draw an image/surface | `s = cairo.ImageSurface.create_from_png("a.png"); cr.set_source_surface(s, 0, 0); cr.paint()` |
| **cairo export** | PDF/SVG/PNG surfaces | `s = cairo.PDFSurface("o.pdf", 595, 842); cr = cairo.Context(s); cr.show_page(); s.finish()` |
| **Gtk.Snapshot** | GPU drawing: append_color, push/pop, translate, rotate | `def do_snapshot(self, snap): snap.append_color(Gdk.RGBA(1,0,0,1), Graphene.Rect().init(0,0,50,50))` |
| **Snapshot transformations** | save/restore, translate, scale, rotate, clip | `snap.save(); snap.translate(Graphene.Point().init(x,y)); snap.rotate(45); snap.restore(); snap.push_clip(rect); snap.pop()` |
| **Snapshot texte/texture** | Pango text, texture, blur, opacity | `snap.append_layout(layout, rgba); snap.append_texture(tex, rect); snap.push_blur(8); snap.push_opacity(0.5)` |
| **Graphene** | Geometry: Point, Rect, Size, Matrix | `Graphene.Rect().init(x, y, w, h); Graphene.Point().init(x, y)` |
| **Gdk.RGBA** | Float colour (0..1) | `c = Gdk.RGBA(); c.parse("#ff8800"); c.red, c.green, c.blue, c.alpha; c.to_string()` |
| **Gdk.Texture** | Immutable GPU image | `t = Gdk.Texture.new_from_filename("a.png"); t.get_width()` |
| **Gdk.Paintable** | Drawable source (images, animations) | `img.set_from_paintable(t)` |
| **GdkPixbuf** | Load/scale a bitmap | `p = GdkPixbuf.Pixbuf.new_from_file_at_scale("a.png", 64, 64, True); Gdk.Texture.new_for_pixbuf(p)` |
| **Gtk.WidgetPaintable** | Capture a widget's appearance | `Gtk.WidgetPaintable.new(w)` |
| **Boucle d'animation** | Update/redraw per frame | `da.add_tick_callback(lambda wid, clock: (da.queue_draw(), GLib.SOURCE_CONTINUE)[1])` |
| **Gtk.GLArea** | Dedicated OpenGL (render, realize) | `g.set_required_version(3, 3); g.make_current(); g.queue_render()` |
| **Capture d'écran d'un widget** | Render a widget to an image | `p = Gtk.WidgetPaintable.new(w); s = Gtk.Snapshot(); p.snapshot(s, w.get_width(), w.get_height()); node = s.to_node()` |
| **Pango.FontDescription** | Font: family, size, weight | `f = Pango.FontDescription.from_string("Monospace Bold 12"); lbl.set_attributes(attrs)` |
| **Pango.AttrList** | Text attributes (bold, colour…) | `a = Pango.AttrList(); a.insert(Pango.attr_weight_new(Pango.Weight.BOLD)); a.insert(Pango.attr_foreground_new(65535, 0, 0))` |

<a id="s14"></a>
## 14. Styling: GTK CSS, themes, ready-made classes

GTK CSS ≈ restricted web CSS: `color`, `background`, `border`, `padding`, `margin`, `font`, `transition`, `@keyframes`, `:hover`, `:active`, `:focus`, `:disabled`, `:checked`, `@define-color` variables.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.CssProvider** | Load CSS (string or file) | `p = Gtk.CssProvider(); p.load_from_string("button { color: red; }"); p.load_from_path("style.css")` |
| **Appliquer globalement** | For the whole display | `Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)` |
| **Priorités** | FALLBACK 1 < THEME 200 < SETTINGS 400 < APPLICATION 600 < USER 800 | `Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION` |
| **Sélecteurs** | Type, class, id, state, child | `button.flat:hover { } ; #mon-id { } ; box > label { } ; entry:focus-within { }` |
| **Nœuds internes** | Compound widgets have sub-nodes to target | `entry text { } ; scale trough slider { } ; switch slider { } ; notebook header tab { } ; headerbar windowcontrols { } ; scrollbar slider { } ; checkbutton check { } ; popover contents { } ; progressbar trough progress { }` |
| **Classes de bouton** | Standard styles | `flat, suggested-action, destructive-action, circular, pill, raised, opaque, osd, image-button, text-button` |
| **Classes de texte** | Standard typography | `title-1 … title-4, heading, caption-heading, caption, body, monospace, numeric, dim-label, large-title` |
| **Classes de conteneur** | Cards, lists, bars | `card, boxed-list, frame, view, sidebar, navigation-sidebar, toolbar, linked, background, osd, app-notification` |
| **Classes d'état** | Semantic colours | `error, warning, success, accent, destructive-action` |
| **Classes d'entrée** | Visual validation | `w.add_css_class("error")  # champ en erreur` |
| **Boutons collés** | Group visually | `box.add_css_class("linked")` |
| **Variables de couleur** | Theme named colours | `@accent_bg_color, @accent_fg_color, @window_bg_color, @window_fg_color, @view_bg_color, @card_bg_color, @headerbar_bg_color, @borders, @error_color, @warning_color, @success_color` |
| **Définir une couleur** | Reusable colour | `@define-color ma_couleur #3584e4;  puis  color: @ma_couleur;` |
| **Couleurs calculées** | Colour functions | `alpha(@window_fg_color, 0.5); mix(@a, @b, 0.5); shade(@a, 1.2); darker(@a); lighter(@a)` |
| **Animations CSS** | transition and keyframes | `button { transition: background 200ms ease; } @keyframes clignote { to { opacity: 0.3; } } .x { animation: clignote 1s infinite; }` |
| **Propriétés utiles** | Box and text | `border-radius, box-shadow, min-width, min-height, padding, margin, opacity, font-size, font-weight, letter-spacing, text-decoration, outline, background-image: linear-gradient(...)` |
| **Sélection de texte** | Selection colour | `selection { background: #000; color: #38f; } ; text selection { }` |
| **Styler un widget seul** | Local provider (deprecated but handy) | `w.get_style_context().add_provider(p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)` |
| **Thème sombre** | Follow/force the theme | `Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK); @media (prefers-color-scheme: dark)  (GTK ≥ 4.20)` |
| **Inspecteur GTK** | Test CSS live | `GTK_DEBUG=interactive python3 app.py   (ou Ctrl+Maj+I)` |
| **Dépréciations** | Old style/colour APIs persist but avoid them | `préférer CSS + classes plutôt que override_color / modify_bg` |

<a id="s15"></a>
## 15. Rich text and code editor: TextView, GtkSource

`Gtk.TextView` displays a `Gtk.TextBuffer`; `GtkSource.View`/`Buffer` are subclasses with highlighting.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.TextView** | Multi-line text area | `tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, editable=True, monospace=True); tv.set_left_margin(8); tv.set_top_margin(4); tv.set_cursor_visible(True); tv.set_accepts_tab(True)` |
| **Gtk.TextBuffer** | Content: set_text, get_text, insert, delete | `b = tv.get_buffer(); b.set_text("x"); b.get_text(b.get_start_iter(), b.get_end_iter(), True); b.insert_at_cursor("x"); b.delete(i1, i2)` |
| **Gtk.TextIter** | Position in the text | `i = b.get_iter_at_offset(10); i = b.get_iter_at_line(3); i.get_line(); i.get_line_offset(); i.forward_char(); i.forward_line(); i.forward_search("x", 0, None); i.get_char()` |
| **Sélection** | Read/change selection | `b.get_selection_bounds(); b.select_range(i1, i2); b.get_has_selection(); b.place_cursor(i)` |
| **Gtk.TextMark** | Marker that follows text | `m = b.create_mark("nom", i, True); b.get_iter_at_mark(m); tv.scroll_to_mark(m, 0.1, False, 0, 0)` |
| **Gtk.TextTag** | Range style (bold, colour…) | `tag = b.create_tag("gras", weight=Pango.Weight.BOLD, foreground="red"); b.apply_tag(tag, i1, i2); b.remove_tag(tag, i1, i2); b.remove_all_tags(i1, i2)` |
| **Insérer widget/image** | Child anchor in text | `a = b.create_child_anchor(i); tv.add_child_at_anchor(widget, a); b.insert_paintable(i, tex)` |
| **Annuler/Refaire** | Native history | `b.set_enable_undo(True); b.undo(); b.redo()  (GtkSource.Buffer : can_undo, can_redo)` |
| **Signaux texte** | Change, cursor, insertion | `b.connect("changed", cb); b.connect("notify::cursor-position", cb); b.connect("insert-text", cb); b.connect("delete-range", cb); b.connect("mark-set", cb)` |
| **Coordonnées** | Screen position of an offset | `r = tv.get_iter_location(i); tv.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x, r.y); tv.get_iter_at_location(x, y)` |
| **GtkSource.View** | Code editor | `v = GtkSource.View(show_line_numbers=True, highlight_current_line=True, auto_indent=True, indent_width=4, insert_spaces_instead_of_tabs=True, show_right_margin=True, right_margin_position=100, smart_home_end=GtkSource.SmartHomeEndType.BEFORE)` |
| **GtkSource.Buffer** | Buffer with language and scheme | `b = GtkSource.Buffer(); v.set_buffer(b); b.set_highlight_syntax(True); b.set_highlight_matching_brackets(True)` |
| **GtkSource.LanguageManager** | Choose highlighting language | `lm = GtkSource.LanguageManager.get_default(); b.set_language(lm.get_language("python")); lm.guess_language("a.py", None); lm.get_language_ids()` |
| **GtkSource.StyleSchemeManager** | Highlighting themes | `sm = GtkSource.StyleSchemeManager.get_default(); b.set_style_scheme(sm.get_scheme("Adwaita-dark")); sm.get_scheme_ids()` |
| **GtkSource.SearchContext** | Search/replace | `s = GtkSource.SearchSettings(search_text="x", case_sensitive=False, regex_enabled=False); c = GtkSource.SearchContext.new(b, s); ok, i1, i2, wrapped = c.forward(i, ); c.replace(i1, i2, "y", -1); c.replace_all("y", -1)` |
| **GtkSource.Map** | File minimap | `m = GtkSource.Map(); m.set_view(v)` |
| **GtkSource.Gutter / Mark** | Gutter: markers, numbers, breakpoints | `v.set_show_line_marks(True); b.create_source_mark("bp", "break", i); a = GtkSource.MarkAttributes(); a.set_icon_name("media-record-symbolic"); v.set_mark_attributes("break", a, 1)` |
| **GtkSource.Completion** | Auto-completion | `c = v.get_completion(); c.add_provider(prov); v.set_show_completion = ... (provider : GObject implémentant GtkSource.CompletionProvider)` |
| **GtkSource.Hover** | Hover tooltips | `v.get_hover().add_provider(prov)` |
| **GtkSource.File / FileLoader / FileSaver** | Read/write with encoding detection | `f = GtkSource.File(); f.set_location(Gio.File.new_for_path(p)); l = GtkSource.FileLoader.new(b, f); l.load_async(0, None, None, None, cb)` |
| **GtkSource.Encoding** | Encodings | `GtkSource.Encoding.get_utf8()` |
| **Indentation / commentaire** | Editing helpers (view) | `v.indent_lines(i1, i2); v.unindent_lines(i1, i2); GtkSource.Buffer.change_case(GtkSource.ChangeCaseType.UPPER, i1, i2); b.sort_lines(i1, i2, 0, 0)` |
| **Espaces visibles** | Show spaces/tabs | `v.get_space_drawer().set_enable_matrix(True); .set_types_for_locations(GtkSource.SpaceLocationFlags.ALL, GtkSource.SpaceTypeFlags.ALL)` |

<a id="s16"></a>
## 16. WebKit 6.0: embedded browser (WebView)

`WebKit.WebView` is a regular GTK 4 widget. Always wire up the load signals.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **WebKit.WebView** | Embedded web page | `wv = WebKit.WebView(); wv.set_hexpand(True); wv.set_vexpand(True); box.append(wv)` |
| **load_uri / load_html** | Load a URL / HTML | `wv.load_uri("https://x.org"); wv.load_html("<h1>Salut</h1>", "file:///"); wv.load_bytes(GLib.Bytes.new(b"..."), "text/html", "UTF-8", None)` |
| **Navigation** | Back, forward, reload, stop | `wv.go_back(); wv.go_forward(); wv.reload(); wv.reload_bypass_cache(); wv.stop_loading(); wv.can_go_back()` |
| **Infos de page** | URI, title, progress | `wv.get_uri(); wv.get_title(); wv.get_estimated_load_progress(); wv.is_loading()` |
| **load-changed** | Loading stages | `wv.connect("load-changed", lambda w, ev: ev == WebKit.LoadEvent.FINISHED)   # STARTED, REDIRECTED, COMMITTED, FINISHED` |
| **load-failed** | Load error | `wv.connect("load-failed", lambda w, ev, uri, err: False)` |
| **notify::title / uri / estimated-load-progress** | Track title, address, progress | `wv.connect("notify::title", cb); wv.connect("notify::estimated-load-progress", cb)` |
| **decide-policy** | Allow/block navigation and downloads | `wv.connect("decide-policy", lambda w, d, t: (d.ignore(), True)[1] if bloquer else False)` |
| **create** | New window requested by page | `wv.connect("create", lambda w, nav: WebKit.WebView(related_view=w))` |
| **Exécuter du JavaScript** | Run a script in the page | `wv.evaluate_javascript("document.title", -1, None, None, None, lambda w, res: w.evaluate_javascript_finish(res).to_string())` |
| **WebKit.UserContentManager** | Inject scripts/styles, receive messages | `ucm = WebKit.UserContentManager(); ucm.add_script(WebKit.UserScript.new("...", WebKit.UserContentInjectedFrames.ALL_FRAMES, WebKit.UserScriptInjectionTime.END, None, None)); wv = WebKit.WebView(user_content_manager=ucm)` |
| **Pont JS → Python** | window.webkit.messageHandlers.name.postMessage(x) | `ucm.register_script_message_handler("nom", None); ucm.connect("script-message-received::nom", lambda m, v: print(v.to_string()))` |
| **WebKit.Settings** | Settings: JS, console, zoom, fonts | `s = wv.get_settings(); s.set_enable_javascript(True); s.set_enable_developer_extras(True); s.set_user_agent("X"); s.set_enable_write_console_messages_to_stdout(True)` |
| **Zoom** | Zoom level | `wv.set_zoom_level(1.25); wv.get_zoom_level()` |
| **WebKit.FindController** | Search in the page | `fc = wv.get_find_controller(); fc.search("mot", WebKit.FindOptions.CASE_INSENSITIVE \| WebKit.FindOptions.WRAP_AROUND, 100); fc.search_next(); fc.search_finish()` |
| **WebKit.NetworkSession** | Cookies, cache, storage, proxy, downloads | `ns = WebKit.NetworkSession.get_default(); ns = WebKit.NetworkSession.new("/data", "/cache"); wv = WebKit.WebView(network_session=ns)` |
| **Téléchargements** | Track a download | `ns.connect("download-started", lambda s, d: d.connect("decide-destination", lambda dl, name: (dl.set_destination("/tmp/"+name), True)[1]))` |
| **Cookies** | Manage cookies | `cm = ns.get_cookie_manager(); cm.set_persistent_storage("/c.txt", WebKit.CookiePersistentStorage.TEXT); cm.set_accept_policy(WebKit.CookieAcceptPolicy.NO_THIRD_PARTY)` |
| **WebKit.WebsiteDataManager** | Clear cache/cookies/storage | `dm = ns.get_website_data_manager(); dm.clear(WebKit.WebsiteDataTypes.ALL, 0, None, None, None)` |
| **Capture d'écran** | Page snapshot | `wv.get_snapshot(WebKit.SnapshotRegion.VISIBLE, WebKit.SnapshotOptions.NONE, None, cb)` |
| **Impression** | Print the page | `WebKit.PrintOperation.new(wv).run_dialog(win)` |
| **Authentification/permissions** | Camera, mic, geolocation, certificates | `wv.connect("permission-request", lambda w, req: (req.deny(), True)[1]); wv.connect("authenticate", cb); wv.connect("load-failed-with-tls-errors", cb)` |
| **Menu contextuel** | Customise right click | `wv.connect("context-menu", lambda w, menu, hit: False)` |
| **Mode lecture/éditable** | Edit the page (contenteditable) | `wv.set_editable(True)` |
| **Couleur de fond** | Transparent or coloured background | `c = Gdk.RGBA(); c.parse("#222"); wv.set_background_color(c)` |
| **Plein écran et audio** | Signals and mute | `wv.set_is_muted(True); wv.connect("enter-fullscreen", cb); wv.connect("leave-fullscreen", cb)` |
| **Sécurité** | Never load untrusted content with JS + message bridge | `filtrer decide-policy ; ne pas exposer d'API Python aux pages distantes` |

<a id="s17"></a>
## 17. Gio / GLib: files, tasks, time, processes, settings

Golden rule: NEVER block the GTK loop; long work goes in a thread or an `_async` API.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **GLib.idle_add** | Run in the GTK loop ASAP (from a thread) | `GLib.idle_add(lambda: (label.set_text("fini"), False)[1])` |
| **GLib.timeout_add** | Repeat every N ms (True = continue) | `id = GLib.timeout_add(500, fonction); GLib.timeout_add_seconds(1, fonction); GLib.source_remove(id)` |
| **Valeurs de retour** | Continue/stop constants | `GLib.SOURCE_CONTINUE (True); GLib.SOURCE_REMOVE (False)` |
| **Thread + UI** | Background work then UI update | `threading.Thread(target=lambda: GLib.idle_add(maj, calcul()), daemon=True).start()` |
| **GLib.MainLoop** | Standalone loop (scripts without GTK) | `l = GLib.MainLoop(); l.run(); l.quit()` |
| **GLib.MainContext** | Iterate the loop by hand | `c = GLib.MainContext.default(); while c.pending(): c.iteration(False)` |
| **GLib.Variant** | Typed values (actions, D-Bus, settings) | `v = GLib.Variant("s", "x"); v.get_string(); GLib.Variant("a{sv}", {"a": GLib.Variant("i", 1)})` |
| **GLib.DateTime** | Date/time | `d = GLib.DateTime.new_now_local(); d.format("%Y-%m-%d %H:%M"); d.add_days(1); d.to_unix()` |
| **GLib chemins** | XDG folders | `GLib.get_user_config_dir(); get_user_data_dir(); get_user_cache_dir(); get_home_dir(); get_tmp_dir(); GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)` |
| **GLib.Bytes** | Shared immutable bytes | `GLib.Bytes.new(b"abc")` |
| **GLib.KeyFile** | Read/write .ini / .desktop files | `k = GLib.KeyFile(); k.load_from_file(p, 0); k.get_string("Groupe", "cle"); k.set_string("G","c","v"); k.save_to_file(p)` |
| **GLib.spawn_async** | Launch a process | `GLib.spawn_async(["ls","-l"], flags=GLib.SpawnFlags.SEARCH_PATH)` |
| **Gio.Subprocess** | Process with async output | `p = Gio.Subprocess.new(["ls"], Gio.SubprocessFlags.STDOUT_PIPE); p.communicate_utf8_async(None, None, lambda pr, res: pr.communicate_utf8_finish(res))` |
| **Gio.File** | Abstract file/folder | `f = Gio.File.new_for_path(p); f.get_path(); f.get_basename(); f.query_exists(); f.load_contents_async(None, cb); f.replace_contents_async(...); f.delete(None); f.make_directory_with_parents(None); f.get_parent()` |
| **Gio.File lister** | List a folder | `for i in f.enumerate_children("standard::name", 0, None): i.get_name()` |
| **Gio.FileMonitor** | Watch for changes | `m = f.monitor_file(Gio.FileMonitorFlags.NONE, None); m.connect("changed", lambda mon, a, b, ev: ...)` |
| **Gio.Settings** | dconf/GSettings (schema required) | `s = Gio.Settings.new("org.ex.App"); s.get_string("cle"); s.set_boolean("b", True); s.bind("b", w, "active", Gio.SettingsBindFlags.DEFAULT)` |
| **Gio.AppInfo** | Launch an app / open by default | `Gio.AppInfo.launch_default_for_uri("https://x.org", None); Gio.AppInfo.get_all()` |
| **Gio.DBus** | Talk to D-Bus | `b = Gio.bus_get_sync(Gio.BusType.SESSION, None); Gio.DBusProxy.new_sync(b, 0, None, "org.x", "/org/x", "org.x.I", None)` |
| **Gio.Task / Cancellable** | Cancellable operations | `c = Gio.Cancellable(); op(None, c, cb); c.cancel()` |
| **Gio.ListModel** | List model interface | `m.get_n_items(); m.get_item(i); m.connect("items-changed", lambda m, pos, rem, add: ...)` |
| **Gio.Resource** | Embedded resources | `r = Gio.Resource.load("a.gresource"); Gio.resources_register(r)` |
| **Gio.NetworkMonitor** | Network state | `Gio.NetworkMonitor.get_default().get_network_available()` |
| **Gio.Icon / ThemedIcon** | Abstract icons | `Gio.ThemedIcon.new("folder-symbolic")` |
| **Gio.ContentType** | File MIME type | `Gio.content_type_guess("a.png", None)[0]` |
| **Gio.Socket* / Soup.Session** | Networking (HTTP with Soup) | `s = Soup.Session(); m = Soup.Message.new("GET", "https://x.org"); s.send_and_read_async(m, GLib.PRIORITY_DEFAULT, None, cb)` |
| **Gio.UnixInputStream / DataInputStream** | Line-by-line read streams | `Gio.DataInputStream.new(stream).read_line_utf8(None)` |

<a id="s18"></a>
## 18. Other libraries: Pango, GStreamer, Poppler, Vte, Rsvg

Each loads with `gi.require_version` (see §Imports).

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Pango.Layout** | Text layout | `l = w.create_pango_layout("x"); l.set_width(300*Pango.SCALE); l.set_wrap(Pango.WrapMode.WORD_CHAR); l.get_pixel_size()` |
| **Pango.EllipsizeMode** | Truncation | `Pango.EllipsizeMode.END / MIDDLE / START / NONE` |
| **Gst.parse_launch** | Pipeline by description | `p = Gst.parse_launch("playbin uri=file:///a.mp3"); p.set_state(Gst.State.PLAYING); p.set_state(Gst.State.NULL)` |
| **Gst bus** | Messages (EOS, errors) | `b = p.get_bus(); b.add_signal_watch(); b.connect("message::eos", cb); b.connect("message::error", cb)` |
| **Gst position** | Duration/position/seek | `p.query_duration(Gst.Format.TIME); p.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, ns)` |
| **Gtk.MediaFile** | Simple playback without direct GStreamer | `Gtk.MediaFile.new_for_filename("a.mp3").play()` |
| **Poppler.Document** | Open a PDF | `d = Poppler.Document.new_from_file("file:///a.pdf", None); d.get_n_pages(); d.get_page(0).get_size()` |
| **Poppler.Page** | Render a page into cairo | `page.render(cr); page.get_text()` |
| **Vte.Terminal** | Embedded terminal | `t = Vte.Terminal(); t.spawn_async(Vte.PtyFlags.DEFAULT, None, ["/bin/bash"], None, GLib.SpawnFlags.DEFAULT, None, None, -1, None, None); t.feed_child(b"ls\n"); t.copy_clipboard()` |
| **Vte réglages** | Font, colours, scrollback | `t.set_font(Pango.FontDescription("Monospace 11")); t.set_scrollback_lines(10000); t.set_colors(fg, bg, palette)` |
| **Rsvg.Handle** | Load an SVG | `h = Rsvg.Handle.new_from_file("a.svg"); h.render_cairo(cr)` |
| **Secret** | Passwords in keyring | `Secret.password_store_sync(schema, {"k":"v"}, Secret.COLLECTION_DEFAULT, "label", "mdp", None)` |
| **GdkPixbuf.PixbufAnimation** | Animated GIFs | `GdkPixbuf.PixbufAnimation.new_from_file("a.gif")` |

<a id="s19"></a>
## 19. UI described in XML (Gtk.Builder, .ui)

Optional: everything can be built in Python. Useful to separate visuals from code.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.Builder** | Build from a string/file | `b = Gtk.Builder.new_from_string(XML, -1); w = b.get_object("fenetre"); Gtk.Builder.new_from_file("a.ui")` |
| **Structure .ui** | Minimal skeleton | `<interface><object class="GtkBox" id="b"><property name="orientation">vertical</property><child><object class="GtkButton"><property name="label">OK</property><signal name="clicked" handler="on_ok"/></object></child></object></interface>` |
| **Connecter les signaux** | Link handler="…" to methods | `b.connect_signals(self)  # GTK 4 : via Gtk.Template ou BuilderScope` |
| **Template** | <template class="Mon" parent="GtkBox"> + @Gtk.Template | `@Gtk.Template(string=XML) class Mon(Gtk.Box): __gtype_name__ = "Mon"` |
| **Menu XML** | <menu id="m"><item><attribute name="label">…</attribute><attribute name="action">win.x</attribute></item></menu> | `b.get_object("m")` |
| **Libellés traduisibles** | translatable="yes" | `<property name="label" translatable="yes">Texte</property>` |
| **Blueprint** | Alternative language compiled to .ui | `blueprint-compiler compile a.blp > a.ui` |

<a id="s20"></a>
## 20. Pitfalls: GTK 3 → GTK 4 (old names to stop using)

If an online example uses the left column, it is GTK 3: convert it.

| Element | Purpose | Code (create · manipulate · events) |
|---|---|---|
| **Gtk.main()** | Main loop | `app.run(None)  /  GLib.MainLoop().run()` |
| **window.show_all()** | No more show_all | `window.present()  (les widgets sont visibles par défaut)` |
| **container.add(w)** | Adding to a container | `box.append(w)  /  win.set_child(w)` |
| **pack_start / pack_end** | Box packing | `box.append(w) / box.prepend(w) ; HeaderBar : pack_start/pack_end restent` |
| **Gtk.VBox / Gtk.HBox** | Boxes | `Gtk.Box(orientation=Gtk.Orientation.VERTICAL)` |
| **Gtk.Window.set_position** | Window position | `supprimé (le compositeur décide) — present() seulement` |
| **button-press-event** | Event signals | `Gtk.GestureClick / Gtk.EventControllerKey / EventControllerMotion` |
| **Gtk.Menu / MenuItem** | Menus | `Gio.Menu + Gtk.PopoverMenu / Gtk.MenuButton` |
| **Gtk.FileChooserDialog** | File chooser | `Gtk.FileDialog (asynchrone)` |
| **dialog.run()** | Blocking dialog | `dlg.choose(...)/present() + callback ; jamais de run()` |
| **Gtk.Image.new_from_stock** | Stock icons | `noms d'icônes freedesktop *-symbolic` |
| **Gtk.Label.set_text avec &** | Mnemonics/escaping | `GLib.markup_escape_text(texte) avant set_markup` |
| **Gtk.STYLE_PROVIDER** | Global style | `add_provider_for_display(Gdk.Display.get_default(), p, prio)` |
| **Gtk.Widget.override_background_color** | Colours in Python | `CSS + add_css_class` |
| **Gtk.Widget.get_window / Gdk.Window** | Gdk windows | `get_native().get_surface() ; Gdk.Surface` |
| **Gtk.ScrolledWindow.add** | Scrolled content | `sw.set_child(w)` |
| **Gtk.Button.set_image** | Image in button | `Gtk.Button.new_from_icon_name(...) ou set_child(box)` |
| **Gtk.StatusIcon / SystemTray** | Tray icon | `non disponible : Gio.Notification ou portail` |
| **Gtk.ComboBox + ListStore** | Dropdowns | `Gtk.DropDown + Gtk.StringList` |
| **Gtk.TreeView** | Tables/trees | `Gtk.ColumnView / ListView (TreeView reste utilisable, déprécié en 4.10)` |
| **WebKit2 (4.0/4.1)** | Browser | `WebKit 6.0 : gi.require_version("WebKit","6.0")` |
| **Gtk.Window.set_keep_above** | Always on top | `non garanti sous Wayland ; X11 : propriétés EWMH en best-effort` |
| **Gdk.Screen** | Screen | `Gdk.Display.get_default()` |
| **GLib.idle_add depuis thread** | Always go through idle_add to touch the UI | `GLib.idle_add(callback, *args) ; jamais widget.set_* directement dans un thread` |
| **Callback qui renvoie True** | idle/timeout repeat while True | `renvoyer False pour s'arrêter` |

<a id="recettes"></a>
## 21. Recipes: from need to program

### Minimal window with a button

```python
import gi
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
app.run(None)
```

### Button matrix without scrollbar

```python
grid = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                   min_children_per_line=3, max_children_per_line=6, column_spacing=4, row_spacing=4)
for nom in noms:
    b = Gtk.Button(label=nom)
    b.connect("clicked", lambda _b, n=nom: print(n))
    grid.append(b)
pop = Gtk.Popover(); pop.set_child(grid)
menu = Gtk.MenuButton(label="⇄"); menu.set_popover(pop)
```

### Long task without freezing the UI

```python
import threading
from gi.repository import GLib

def travail():
    resultat = calcul_long()
    GLib.idle_add(afficher, resultat)

def afficher(resultat):
    label.set_text(str(resultat))
    return GLib.SOURCE_REMOVE

threading.Thread(target=travail, daemon=True).start()
```

### Open a file (async dialog)

```python
def choisi(dlg, res):
    try:
        f = dlg.open_finish(res)
    except GLib.Error:
        return
    print(f.get_path())

Gtk.FileDialog(title="Ouvrir").open(win, None, choisi)
```

### Confirm before deleting

```python
d = Gtk.AlertDialog(message="Supprimer ?", detail="Cette action est irréversible.")
d.set_buttons(["Annuler", "Supprimer"]); d.set_cancel_button(0); d.set_default_button(0)
def fini(dlg, res):
    if dlg.choose_finish(res) == 1:
        supprimer()
d.choose(win, None, fini)
```

### Window-wide keyboard shortcut

```python
def touche(ctrl, keyval, keycode, state):
    if keyval == Gdk.KEY_s and state & Gdk.ModifierType.CONTROL_MASK:
        enregistrer(); return True
    return False
k = Gtk.EventControllerKey(); k.connect("key-pressed", touche); win.add_controller(k)
```

### Right click → context menu

```python
menu = Gio.Menu(); menu.append("Copier", "win.copier"); menu.append("Coller", "win.coller")
pm = Gtk.PopoverMenu.new_from_model(menu); pm.set_parent(widget); pm.set_has_arrow(False)
g = Gtk.GestureClick(button=3)
def droit(gest, n, x, y):
    r = Gdk.Rectangle(); r.x, r.y, r.width, r.height = int(x), int(y), 1, 1
    pm.set_pointing_to(r); pm.popup()
g.connect("pressed", droit); widget.add_controller(g)
```

### Drag and drop files onto a widget

```python
def depose(cible, value, x, y):
    for f in value.get_files():
        print(f.get_path())
    return True
dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
dt.connect("drop", depose); widget.add_controller(dt)
```

### Modern list with search filter

```python
class Ligne(GObject.Object):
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
recherche = Gtk.SearchEntry(); recherche.connect("search-changed", lambda e: filtre.set_search(e.get_text()))
```

### Draw with cairo and animate

```python
import math
angle = [0.0]
def dessiner(area, cr, w, h):
    cr.translate(w / 2, h / 2); cr.rotate(angle[0])
    cr.set_source_rgb(0.9, 0.2, 0.2); cr.rectangle(-30, -30, 60, 60); cr.fill()
da = Gtk.DrawingArea(content_width=200, content_height=200); da.set_draw_func(dessiner)
def tick(widget, clock):
    angle[0] += 0.03; widget.queue_draw(); return GLib.SOURCE_CONTINUE
da.add_tick_callback(tick)
```

### Minimal browser with address bar

```python
wv = WebKit.WebView(hexpand=True, vexpand=True)
adresse = Gtk.Entry(hexpand=True)
adresse.connect("activate", lambda e: wv.load_uri(e.get_text()))
wv.connect("notify::uri", lambda w, p: adresse.set_text(w.get_uri() or ""))
barre = Gtk.Box(spacing=4); barre.append(adresse)
page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); page.append(barre); page.append(wv)
wv.load_uri("https://example.org")
```

### Code editor with highlighting

```python
buf = GtkSource.Buffer()
buf.set_language(GtkSource.LanguageManager.get_default().get_language("python"))
buf.set_style_scheme(GtkSource.StyleSchemeManager.get_default().get_scheme("Adwaita-dark"))
vue = GtkSource.View(buffer=buf, show_line_numbers=True, monospace=True, auto_indent=True)
sc = Gtk.ScrolledWindow(child=vue, vexpand=True)
```

### Apply a CSS style app-wide

```python
css = Gtk.CssProvider()
css.load_from_string('''
.carte { background: alpha(@accent_bg_color, 0.15); border-radius: 12px; padding: 12px; }
.carte:hover { background: alpha(@accent_bg_color, 0.3); }
''')
Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
widget.add_css_class("carte")
```

### Non-blocking notification (toast)

```python
overlay = Adw.ToastOverlay(); overlay.set_child(contenu)
overlay.add_toast(Adw.Toast(title="Enregistré", timeout=3))
```

### Libadwaita preferences page

```python
page = Adw.PreferencesPage(); groupe = Adw.PreferencesGroup(title="Général"); page.add(groupe)
ligne = Adw.SwitchRow(title="Mode sombre"); groupe.add(ligne)
ligne.connect("notify::active", lambda r, p: Adw.StyleManager.get_default().set_color_scheme(
    Adw.ColorScheme.FORCE_DARK if r.get_active() else Adw.ColorScheme.DEFAULT))
dlg = Adw.PreferencesDialog(); dlg.add(page); dlg.present(win)
```

### Run a command and read its output

```python
p = Gio.Subprocess.new(["ls", "-l"], Gio.SubprocessFlags.STDOUT_PIPE)
def fini(proc, res):
    ok, sortie, _err = proc.communicate_utf8_finish(res)
    texte.get_buffer().set_text(sortie or "")
p.communicate_utf8_async(None, None, fini)
```

### JavaScript → Python bridge in a WebView

```python
ucm = WebKit.UserContentManager()
ucm.register_script_message_handler("app", None)
ucm.connect("script-message-received::app", lambda m, v: print("reçu :", v.to_string()))
wv = WebKit.WebView(user_content_manager=ucm)
wv.load_html("<button onclick=\"window.webkit.messageHandlers.app.postMessage('salut')\">Envoyer</button>", "file:///")
```

### Bind a switch to a property

```python
sw = Gtk.Switch(); zone = Gtk.Box()
sw.bind_property("active", zone, "visible", GObject.BindingFlags.SYNC_CREATE)
```

### React to resizing (adaptive layout)

```python
def verifier(widget, clock):
    portrait = widget.get_height() > widget.get_width()
    boite.set_orientation(Gtk.Orientation.VERTICAL if portrait else Gtk.Orientation.HORIZONTAL)
    return GLib.SOURCE_CONTINUE
win.add_tick_callback(verifier)   # ou Adw.Breakpoint pour une condition de largeur
```

<a id="index"></a>
## 22. Alphabetical index of elements

(element → section)

[Accessibilité](#s4) · [Action avec état](#s3) · [action_name](#s3) · [activate_action](#s4) · [add_controller](#s4) · [Adw](#s1) · [Adw.AboutDialog](#s11) · [Adw.ActionRow](#s11) · [Adw.AlertDialog](#s10) · [Adw.Animation](#s11) · [Adw.Application](#s3) · [Adw.ApplicationWindow](#s3) · [Adw.Avatar](#s11) · [Adw.Bin](#s11) · [Adw.Bottom/Top sheet](#s11) · [Adw.Breakpoint](#s11) · [Adw.ButtonContent](#s7) · [Adw.ButtonRow](#s11) · [Adw.Carousel](#s11) · [Adw.Clamp](#s11) · [Adw.ComboRow](#s11) · [Adw.Dialog](#s10) · [Adw.EntryRow / PasswordEntryRow](#s11) · [Adw.ExpanderRow](#s11) · [Adw.HeaderBar](#s11) · [Adw.NavigationSplitView](#s11) · [Adw.NavigationView](#s11) · [Adw.OverlaySplitView](#s11) · [Adw.PreferencesDialog](#s11) · [Adw.PreferencesPage / Group](#s11) · [Adw.Spinner](#s11) · [Adw.SpinRow](#s11) · [Adw.SplitButton](#s7) · [Adw.StatusPage](#s11) · [Adw.StyleManager](#s11) · [Adw.SwitchRow](#s11) · [Adw.TabView / TabBar / TabOverview](#s11) · [Adw.Toast](#s10) · [Adw.ToastOverlay](#s11) · [Adw.ToggleGroup](#s7) · [Adw.ToolbarView](#s11) · [Adw.ViewStack / ViewSwitcher](#s11) · [Adw.Window / ApplicationWindow](#s11) · [Adw.WindowTitle](#s11) · [Animations CSS](#s14) · [Annuler/Refaire](#s15) · [Appliquer globalement](#s14) · [Authentification/permissions](#s16) · [bind_property](#s2) · [bind_property_full](#s2) · [Blueprint](#s19) · [Boucle d'animation](#s13) · [Boutons collés](#s14) · [button-press-event](#s20) · [cairo](#s1) · [cairo contexte](#s13) · [cairo couleurs/traits](#s13) · [cairo export](#s13) · [cairo image](#s13) · [cairo texte](#s13) · [cairo transformations](#s13) · [Callback qui renvoie True](#s20) · [can_target](#s4) · [Capture d'écran](#s16) · [Capture d'écran d'un widget](#s13) · [Classes d'entrée](#s14) · [Classes d'état](#s14) · [Classes de bouton](#s14) · [Classes de conteneur](#s14) · [Classes de texte](#s14) · [close-request](#s3) · [connect](#s2) · [connect_after](#s2) · [Connecter les signaux](#s19) · [container.add(w)](#s20) · [Cookies](#s16) · [Coordonnées](#s4) · [Coordonnées](#s15) · [Couleur de fond](#s16) · [Couleurs calculées](#s14) · [create](#s16) · [Créer avec propriétés](#s2) · [css_classes](#s4) · [css_name / name](#s4) · [cursor](#s4) · [decide-policy](#s16) · [dialog.run()](#s20) · [direction](#s4) · [disconnect](#s2) · [Défilement vers ligne](#s9) · [Définir une couleur](#s14) · [Dépréciations](#s14) · [emit](#s2) · [Espaces visibles](#s15) · [Exécuter du JavaScript](#s16) · [focusable](#s4) · [freeze_notify](#s2) · [Gdk](#s1) · [Gdk.Clipboard](#s12) · [Gdk.ContentProvider](#s12) · [Gdk.Display](#s3) · [Gdk.Monitor](#s3) · [Gdk.Paintable](#s13) · [Gdk.RGBA](#s13) · [Gdk.Screen](#s20) · [Gdk.Texture](#s13) · [GdkPixbuf](#s1) · [GdkPixbuf](#s13) · [GdkPixbuf.PixbufAnimation](#s18) · [Gestes multiples](#s12) · [get_surface / get_native](#s3) · [Gio](#s1) · [Gio.AppInfo](#s17) · [Gio.ContentType](#s17) · [Gio.DBus](#s17) · [Gio.File](#s17) · [Gio.File lister](#s17) · [Gio.FileMonitor](#s17) · [Gio.Icon / ThemedIcon](#s17) · [Gio.ListModel](#s17) · [Gio.ListStore](#s9) · [Gio.Menu](#s3) · [Gio.MenuItem](#s3) · [Gio.NetworkMonitor](#s17) · [Gio.Notification](#s10) · [Gio.Resource](#s17) · [Gio.Settings](#s17) · [Gio.SimpleAction](#s3) · [Gio.Socket* / Soup.Session](#s17) · [Gio.Subprocess](#s17) · [Gio.Task / Cancellable](#s17) · [Gio.UnixInputStream / DataInputStream](#s17) · [GLib](#s1) · [GLib chemins](#s17) · [GLib.Bytes](#s17) · [GLib.DateTime](#s17) · [GLib.idle_add](#s17) · [GLib.idle_add depuis thread](#s20) · [GLib.KeyFile](#s17) · [GLib.MainContext](#s17) · [GLib.MainLoop](#s17) · [GLib.spawn_async](#s17) · [GLib.timeout_add](#s17) · [GLib.Variant](#s17) · [GObject](#s1) · [GObject.Object](#s2) · [GObject.Property](#s2) · [GObject.Signal](#s2) · [GObject.Value](#s2) · [Graphene](#s1) · [Graphene](#s13) · [Gsk](#s1) · [Gst](#s1) · [Gst bus](#s18) · [Gst position](#s18) · [Gst.parse_launch](#s18) · [Gtk](#s1) · [Gtk.AboutDialog](#s10) · [Gtk.ActionBar](#s5) · [Gtk.Adjustment](#s8) · [Gtk.AlertDialog](#s10) · [Gtk.Application](#s3) · [Gtk.ApplicationWindow](#s3) · [Gtk.AspectFrame](#s5) · [Gtk.BinLayout / BoxLayout / GridLayout / CustomLayout / ConstraintLayout](#s5) · [Gtk.Box](#s5) · [Gtk.Builder](#s19) · [Gtk.Button](#s7) · [Gtk.Button (appui long/clic droit)](#s7) · [Gtk.Button + Box](#s7) · [Gtk.Button.set_image](#s20) · [Gtk.Calendar](#s6) · [Gtk.CenterBox](#s5) · [Gtk.CheckButton](#s7) · [Gtk.ColorDialog](#s10) · [Gtk.ColorDialogButton](#s7) · [Gtk.ColumnView](#s9) · [Gtk.ComboBox + ListStore](#s20) · [Gtk.ComboBoxText](#s8) · [Gtk.Constraint](#s5) · [Gtk.CssProvider](#s14) · [Gtk.Dialog (déprécié)](#s10) · [Gtk.DragSource](#s12) · [Gtk.DrawingArea](#s6) · [Gtk.DropControllerMotion](#s12) · [Gtk.DropDown](#s8) · [Gtk.DropTarget](#s12) · [Gtk.Editable](#s8) · [Gtk.EditableLabel](#s8) · [Gtk.EmojiChooser](#s8) · [Gtk.Entry](#s8) · [Gtk.EntryBuffer](#s8) · [Gtk.EventControllerFocus](#s12) · [Gtk.EventControllerKey](#s12) · [Gtk.EventControllerLegacy](#s12) · [Gtk.EventControllerMotion](#s12) · [Gtk.EventControllerScroll](#s12) · [Gtk.Expander](#s5) · [Gtk.Expression](#s8) · [Gtk.FileChooserDialog](#s20) · [Gtk.FileDialog](#s10) · [Gtk.FileFilter](#s10) · [Gtk.FilterListModel](#s9) · [Gtk.Fixed](#s5) · [Gtk.Fixed (icônes symboliques)](#s6) · [Gtk.FlattenListModel / SliceListModel / MapListModel](#s9) · [Gtk.FlowBox](#s5) · [Gtk.FontDialog](#s10) · [Gtk.FontDialogButton](#s7) · [Gtk.Frame](#s5) · [Gtk.GestureClick](#s12) · [Gtk.GestureDrag](#s12) · [Gtk.GestureLongPress](#s12) · [Gtk.GesturePan](#s12) · [Gtk.GestureRotate](#s12) · [Gtk.GestureStylus](#s12) · [Gtk.GestureSwipe](#s12) · [Gtk.GestureZoom](#s12) · [Gtk.GLArea](#s6) · [Gtk.GLArea](#s13) · [Gtk.Grid](#s5) · [Gtk.GridView](#s9) · [Gtk.HeaderBar](#s5) · [Gtk.IconTheme](#s6) · [Gtk.Image](#s6) · [Gtk.Image.new_from_stock](#s20) · [Gtk.InfoBar (ancien) / Adw.Banner](#s10) · [Gtk.Label](#s6) · [Gtk.Label.set_text avec &](#s20) · [Gtk.LevelBar](#s6) · [Gtk.LinkButton](#s7) · [Gtk.ListBox](#s5) · [Gtk.ListItem](#s9) · [Gtk.ListView](#s9) · [Gtk.main()](#s20) · [Gtk.MediaFile](#s6) · [Gtk.MediaFile](#s18) · [Gtk.Menu / MenuItem](#s20) · [Gtk.MenuButton](#s7) · [Gtk.MultiSelection](#s9) · [Gtk.NoSelection](#s9) · [Gtk.Notebook](#s5) · [Gtk.Overlay](#s5) · [Gtk.Paned](#s5) · [Gtk.PasswordEntry](#s8) · [Gtk.Picture](#s6) · [Gtk.Popover](#s10) · [Gtk.PopoverMenu](#s10) · [Gtk.PopoverMenuBar](#s10) · [Gtk.ProgressBar](#s6) · [Gtk.Revealer](#s5) · [Gtk.Scale](#s8) · [Gtk.ScaleButton / VolumeButton](#s7) · [Gtk.ScrolledWindow](#s5) · [Gtk.ScrolledWindow.add](#s20) · [Gtk.SearchBar](#s8) · [Gtk.SearchEntry](#s8) · [Gtk.Separator](#s5) · [Gtk.Separator](#s6) · [Gtk.Settings](#s3) · [Gtk.ShortcutController](#s12) · [Gtk.ShortcutsWindow](#s3) · [Gtk.SignalListItemFactory](#s9) · [Gtk.SingleSelection](#s9) · [Gtk.SizeGroup](#s5) · [Gtk.Snapshot](#s13) · [Gtk.SortListModel](#s9) · [Gtk.SpinButton](#s8) · [Gtk.Spinner](#s6) · [Gtk.Stack](#s5) · [Gtk.StackSidebar](#s5) · [Gtk.StackSwitcher](#s5) · [Gtk.StatusIcon / SystemTray](#s20) · [Gtk.StringFilter](#s9) · [Gtk.StringList](#s8) · [Gtk.StringSorter / ColumnView.sorter](#s9) · [Gtk.STYLE_PROVIDER](#s20) · [Gtk.Switch](#s7) · [Gtk.Template](#s2) · [Gtk.TextBuffer](#s15) · [Gtk.TextIter](#s15) · [Gtk.TextMark](#s15) · [Gtk.TextTag](#s15) · [Gtk.TextView](#s8) · [Gtk.TextView](#s15) · [Gtk.ToggleButton](#s7) · [Gtk.Tooltip](#s6) · [Gtk.TreeExpander](#s9) · [Gtk.TreeListModel](#s9) · [Gtk.TreeView](#s20) · [Gtk.TreeView (ancien)](#s9) · [Gtk.UriLauncher / FileLauncher](#s10) · [Gtk.VBox / Gtk.HBox](#s20) · [Gtk.Video / MediaControls](#s6) · [Gtk.Viewport](#s5) · [Gtk.Widget.get_window / Gdk.Window](#s20) · [Gtk.Widget.override_background_color](#s20) · [Gtk.WidgetPaintable](#s13) · [Gtk.Window](#s3) · [Gtk.Window comme dialogue](#s10) · [Gtk.Window.set_child multiple](#s5) · [Gtk.Window.set_destroy_with_parent](#s10) · [Gtk.Window.set_keep_above](#s20) · [Gtk.Window.set_position](#s20) · [Gtk.WindowHandle](#s5) · [GtkSource](#s1) · [GtkSource.Buffer](#s15) · [GtkSource.Completion](#s15) · [GtkSource.Encoding](#s15) · [GtkSource.File / FileLoader / FileSaver](#s15) · [GtkSource.Gutter / Mark](#s15) · [GtkSource.Hover](#s15) · [GtkSource.LanguageManager](#s15) · [GtkSource.Map](#s15) · [GtkSource.SearchContext](#s15) · [GtkSource.StyleSchemeManager](#s15) · [GtkSource.View](#s15) · [halign / valign](#s4) · [handler_block / unblock](#s2) · [hexpand / vexpand](#s4) · [hold / release](#s3) · [Impression](#s16) · [Indentation / commentaire](#s15) · [Infos de page](#s16) · [Inspecteur GTK](#s14) · [Insérer widget/image](#s15) · [is_active / is_maximized](#s3) · [layout_manager](#s4) · [Libellés traduisibles](#s19) · [Lire une propriété](#s2) · [load-changed](#s16) · [load-failed](#s16) · [load_uri / load_html](#s16) · [Marges](#s4) · [maximize / fullscreen](#s3) · [Menu contextuel](#s16) · [Menu contextuel clic droit](#s10) · [Menu XML](#s19) · [Minuterie](#s12) · [Mode lecture/éditable](#s16) · [Modificateurs](#s12) · [Navigation](#s16) · [Noms de touches](#s12) · [notify::prop](#s2) · [notify::title / uri / estimated-load-progress](#s16) · [Nœuds internes](#s14) · [opacity](#s4) · [overflow](#s4) · [Override virtuel](#s2) · [pack_start / pack_end](#s20) · [Pango](#s1) · [Pango du widget](#s4) · [Pango.AttrList](#s13) · [Pango.EllipsizeMode](#s18) · [Pango.FontDescription](#s13) · [Pango.Layout](#s18) · [PangoCairo](#s1) · [Parcourir les enfants](#s4) · [Parenté](#s4) · [Phase de propagation](#s12) · [Plein écran et audio](#s16) · [Pont JS → Python](#s16) · [Poppler](#s1) · [Poppler.Document](#s18) · [Poppler.Page](#s18) · [present / close / destroy](#s3) · [Priorités](#s14) · [Propriétés utiles](#s14) · [Redessiner](#s4) · [Retour du gestionnaire](#s12) · [Rsvg](#s1) · [Rsvg.Handle](#s18) · [Référence faible](#s2) · [scale_factor](#s4) · [Secret](#s1) · [Secret](#s18) · [sensitive](#s4) · [set_accels_for_action](#s3) · [set_child](#s3) · [set_default_size](#s3) · [set_default_widget / set_focus](#s3) · [set_draw_func](#s13) · [set_hide_on_close](#s3) · [set_menubar](#s3) · [set_modal / set_transient_for](#s3) · [set_resizable / set_decorated](#s3) · [set_title / set_titlebar](#s3) · [Signaux de cycle](#s4) · [Signaux texte](#s15) · [size_request](#s4) · [Snapshot texte/texture](#s13) · [Snapshot transformations](#s13) · [Soup](#s1) · [Souris : position](#s12) · [Sous-classe](#s2) · [state-flags-changed](#s4) · [Structure .ui](#s19) · [Styler un widget seul](#s14) · [Sécurité](#s16) · [Sélecteurs](#s14) · [Sélection](#s15) · [Sélection de texte](#s14) · [Taille réelle](#s4) · [Template](#s19) · [Template.Callback](#s2) · [Template.Child](#s2) · [Test d'import](#s1) · [Texte Pango (balisage)](#s6) · [Thread + UI](#s17) · [Thème sombre](#s14) · [Tick](#s4) · [tooltip](#s4) · [Types](#s2) · [Types de dépôt](#s12) · [Téléchargements](#s16) · [unparent](#s4) · [Valeurs de retour](#s17) · [Validation de saisie](#s8) · [Variables de couleur](#s14) · [visible](#s4) · [Vte](#s1) · [Vte réglages](#s18) · [Vte.Terminal](#s18) · [WebKit](#s1) · [WebKit.FindController](#s16) · [WebKit.NetworkSession](#s16) · [WebKit.Settings](#s16) · [WebKit.UserContentManager](#s16) · [WebKit.WebsiteDataManager](#s16) · [WebKit.WebView](#s16) · [WebKit2 (4.0/4.1)](#s20) · [window.show_all()](#s20) · [Zoom](#s16) · [Écrire une propriété](#s2)

---
This dictionary is **generated**: to extend it, add an `Element ¦ FR ¦ EN ¦ code` line in the data files of `scripts/generer_gtk_dictionnaire.py` then rerun it; do not edit GTK.en.md by hand.
