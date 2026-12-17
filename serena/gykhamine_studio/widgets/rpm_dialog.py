"""Maintenance d'un paquet RPM ouvert comme projet (rpm_support.py) : spec, dépendances et dépendants, recompilation."""
from __future__ import annotations
import getpass, subprocess
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from .. import rpm_support as rs
from ..i18n import t, tf
from ..config import set_margins, enable_window_controls, clean_pty_output
from ..async_utils import run_async
from ..ui_icons import icon_button, tab_label_box
from .flowbox_borne import borner_flowbox

K = "widgets/rpm_dialog.py:"
_ICONES = {"prep": "rpm_step", "compiler": "rpm_step", "binaire": "rpm_build", "complet": "rpm_build", "srpm": "rpm_build",
           "builddep": "rpm_install", "installer": "rpm_install", "source": "rpm_download"}
_PAQUET_OUTIL = {"rpmbuild": "rpm-build", "dnf": "dnf", "rpm": "rpm"}


class RpmDialog(Gtk.Window):
    """Fenêtre non modale (le projet reste utilisable derrière). `ouvrir_rpm(chemin, parent)` / `ouvrir_projet(chemin)` / `ouvrir_editeur(chemin)` : app/projects.py."""
    def __init__(self, parent, projet, racine, telechargements, ouvrir_projet, ouvrir_rpm, ouvrir_editeur, toast):
        super().__init__(transient_for=parent)
        self.projet, self.racine, self.dl = Path(projet), Path(racine), Path(telechargements)
        self.ouvrir_projet, self.ouvrir_rpm, self.ouvrir_editeur, self.toast = ouvrir_projet, ouvrir_rpm, ouvrir_editeur, toast
        self.m = rs.marqueur(self.projet) or {}
        self.spec = next(iter(rs.specs(self.projet)), None)
        self.set_default_size(780, 620)
        enable_window_controls(self, t(K + "title"))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); set_margins(box, 10); self.set_child(box)
        genre = t(K + "genre_source") if self.m.get("source") else t(K + "genre_binaire")
        box.append(Gtk.Label(label=tf(K + "entete", self.m.get("nom"), self.m.get("version"), self.m.get("release"), self.m.get("arch"), genre), xalign=0, wrap=True, css_classes=["heading"]))
        box.append(Gtk.Label(label=tf(K + "origine", self.m.get("rpm", "")), xalign=0, wrap=True, selectable=True, css_classes=["dim-label"]))
        nb = Gtk.Notebook(vexpand=True); box.append(nb)
        nb.append_page(self._page_spec(), tab_label_box("text-x-generic-symbolic", t(K + "tab_spec")))
        nb.append_page(self._page_deps(), tab_label_box("package-x-generic-symbolic", t(K + "tab_deps")))
        nb.append_page(self._page_build(), tab_label_box("applications-engineering-symbolic", t(K + "tab_build")))

    # ── Spec ──────────────────────────────────────────────────────────────────
    def _page_spec(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); set_margins(page, 6)
        if not self.m.get("source"):
            page.append(Gtk.Label(label=t(K + "note_binaire"), xalign=0, wrap=True, css_classes=["dim-label"]))
        self.spec_view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.NONE, cursor_visible=False)
        page.append(Gtk.ScrolledWindow(child=self.spec_view, vexpand=True))
        bar = Gtk.Box(spacing=6)
        b_ed = icon_button("open_file", label=t(K + "editer"), tooltip_override=t(K + "editer_tip")); b_ed.connect("clicked", lambda *_: self.spec and self.ouvrir_editeur(self.spec))
        self.msg = Gtk.Entry(hexpand=True, placeholder_text=t(K + "msg_ph")); self.msg.connect("activate", self._evoluer)
        b_ev = icon_button("rpm_bump", label=t(K + "evoluer")); b_ev.connect("clicked", self._evoluer)
        for w in (b_ed, self.msg, b_ev): bar.append(w)
        page.append(bar); self._lire_spec()
        return page

    def _lire_spec(self):
        try:
            txt = self.spec.read_text(encoding="utf-8", errors="replace") if self.spec else t(K + "aucun_spec")
        except OSError as e:
            txt = tf(K + "lecture_ko", e)
        self.spec_view.get_buffer().set_text(txt)

    def _evoluer(self, *_):
        if not self.spec: return
        try:
            nv = rs.nouvelle_release(self.spec, self.msg.get_text().strip() or t(K + "msg_defaut"), getpass.getuser())
        except (OSError, ValueError) as e:
            self.toast(tf(K + "evoluer_ko", rs.libelle(e, tf))); return
        self.msg.set_text(""); self._lire_spec(); self.toast(tf(K + "evoluer_ok", nv))

    # ── Dépendances, dépendants, projets liés ───────────────────────────────────
    def _page_deps(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); set_margins(page, 6)
        self.deps_etat = Gtk.Label(label=t(K + "analyse"), xalign=0, css_classes=["dim-label"]); page.append(self.deps_etat)
        self.deps_liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        page.append(Gtk.ScrolledWindow(child=self.deps_liste, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        run_async(self._analyser, self._remplir_deps, lambda e: self.deps_etat.set_text(tf(K + "analyse_ko", type(e).__name__, rs.libelle(e, tf))))
        return page

    def _analyser(self):
        info = rs.lire_entete(self.m["rpm"])
        etat = rs.etat_dependances(info["requires"])
        return dict(etat=etat, dependants=rs.dependants(info["nom"]), enfants=rs.enfants(self.projet, self.racine), parent=self.m.get("parent"))

    def _rang(self, titre, detail="", action=None):
        row = Gtk.Box(spacing=8); set_margins(row, 6)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        col.append(Gtk.Label(label=titre, xalign=0, ellipsize=3, selectable=True))
        if detail: col.append(Gtk.Label(label=detail, xalign=0, ellipsize=3, css_classes=["dim-label"]))
        row.append(col)
        if action:
            b = icon_button("rpm_open", css_classes=["flat"], tooltip_override=t(K + "ouvrir_tip")); b.connect("clicked", lambda *_: action()); row.append(b)
        self.deps_liste.append(row)

    def _section(self, titre):
        self.deps_liste.append(Gtk.Label(label=titre, xalign=0, css_classes=["heading"], margin_top=6, margin_start=6))

    def _remplir_deps(self, r):
        paquets, absents = {}, []
        for dep, paquet in r["etat"]:
            if paquet == self.m.get("nom"): continue
            (paquets.setdefault(paquet, []).append(dep) if paquet else absents.append(dep))
        self.deps_etat.set_text(tf(K + "bilan", len(paquets), len(absents), len(r["dependants"]), len(r["enfants"])))
        if r["parent"]:
            self._section(t(K + "sec_parent")); self._rang(Path(r["parent"]).name, r["parent"], lambda p=r["parent"]: self._ouvrir_projet(p))
        self._section(tf(K + "sec_deps", len(paquets)))
        for p, deps in sorted(paquets.items()):
            self._rang(p, ", ".join(deps[:3]) + (" …" if len(deps) > 3 else ""), lambda p=p: self._ouvrir_paquet(p))
        if absents:
            self._section(tf(K + "sec_absents", len(absents)))
            for d in absents: self._rang(d, t(K + "absent"))
        self._section(tf(K + "sec_dependants", len(r["dependants"])))
        for p in r["dependants"]: self._rang(p, t(K + "dependant_detail"), lambda p=p: self._ouvrir_paquet(p))
        if r["enfants"]:
            self._section(tf(K + "sec_enfants", len(r["enfants"])))
            for d in r["enfants"]: self._rang(d.name, str(d), lambda d=d: self._ouvrir_projet(str(d)))

    def _ouvrir_projet(self, chemin):
        self.close(); self.ouvrir_projet(Path(chemin))

    def _ouvrir_paquet(self, nom):
        """Paquet système → projet enfant : RPM déjà téléchargé, sinon téléchargé (dnf download), puis extrait et ouvert."""
        self.toast(tf(K + "recherche", nom))
        def fini(p):
            if p is None: self.toast(tf(K + "introuvable", nom))
            else: self.close(); self.ouvrir_rpm(p, self.projet)
        run_async(lambda: rs.telecharger(nom, self.dl), fini, self._erreur)

    # ── Recompilation ───────────────────────────────────────────────────────────
    def _page_build(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); set_margins(page, 6)
        self.cmds = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, homogeneous=False); page.append(self.cmds)
        self.log_view = Gtk.TextView(editable=False, monospace=True, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        page.append(Gtk.ScrolledWindow(child=self.log_view, vexpand=True)); self._boutons(); return page

    def _boutons(self):
        while (c := self.cmds.get_first_child()): self.cmds.remove(c)
        if not self.spec: return
        for ident in rs.commandes(self.projet, self.spec):
            b = icon_button(_ICONES.get(ident, "rpm_step"), label=t(K + "cmd:" + ident), tooltip_override=t(K + "cmd_tip:" + ident))
            b.connect("clicked", lambda _b, i=ident: self._lancer(i)); self.cmds.append(b)
        borner_flowbox(self.cmds, 4)

    def _log(self, texte):
        buf = self.log_view.get_buffer(); buf.insert(buf.get_end_iter(), texte)
        GLib.idle_add(lambda: self.log_view.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0) and False)

    def _lancer(self, ident):
        cmd = rs.commandes(self.projet, self.spec).get(ident)
        if not cmd: return
        argv, root = cmd
        self._log("$ " + " ".join(argv) + "\n"); self.cmds.set_sensitive(False)
        def travail():
            if root:                                     # dnf builddep / install : sudo -n puis pkexec (une seule authentification)
                from .control_panel.nginx_shared import run_privileged
                p = run_privileged(argv, timeout=3600)
                GLib.idle_add(self._log, clean_pty_output((p.stdout or "") + (p.stderr or ""))); return p.returncode
            p = subprocess.Popen(argv, cwd=self.projet, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            for ligne in p.stdout: GLib.idle_add(self._log, clean_pty_output(ligne))
            return p.wait()
        run_async(travail, lambda code: self._fin(ident, code), lambda e: self._erreur(e, argv[0]))

    def _fin(self, ident, code):
        self.cmds.set_sensitive(True); self._boutons()
        self._log(t(K + "fin_ok") + "\n" if code == 0 else tf(K + "fin_echec", code) + "\n")
        if ident == "source" and code == 0:             # sources récupérés : ils deviennent un projet enfant
            srpms = sorted((self.projet / "SRPMS").glob("*.src.rpm"), key=lambda p: p.stat().st_mtime)
            if srpms: self.close(); self.ouvrir_rpm(srpms[-1], self.projet)

    def _erreur(self, exc, outil=None):
        self.cmds.set_sensitive(True)
        msg = tf(K + "outil_absent", outil, _PAQUET_OUTIL.get(outil, outil)) if isinstance(exc, FileNotFoundError) and outil else tf(K + "erreur", type(exc).__name__, rs.libelle(exc, tf))
        self._log(msg + "\n"); self.toast(msg)
