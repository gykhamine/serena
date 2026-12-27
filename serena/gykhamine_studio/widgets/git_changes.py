"""git_changes — fenêtre « Modifications » façon GitHub Desktop (liste des fichiers modifiés, diff coloré, commit, historique, branches).

Disposition de GitHub Desktop : barre du haut (dépôt courant, branche courante, bouton Fetch / Pull / Push / Publish selon l'état), à gauche
l'onglet Modifications (fichiers à cocher + zone de commit) ou Historique (commits puis fichiers du commit), à droite le diff du fichier
choisi (numéros de ligne ancien / nouveau, ajouts en vert, suppressions en rouge). Connexion : un jeton saisi UNE fois (bouton clé de la barre),
gardé dans <dossier de travail>/conf/git-credentials et déclaré dans ~/.gitconfig : le Control Panel, le terminal et le clonage ne le redemandent plus.

Toute la logique (état, diff, commit, historique, jeton) est dans git_support.py (testée sans GTK) ; ce module ne fait que l'affichage.
Les commandes sont de vrais appels à git (environnement de git_support.env : identifiants, pas d'éditeur ni de pager), lancés dans un
thread, et chacune est écrite dans le terminal du panneau. Tous les textes passent par i18n (clés « widgets/git_changes.py:… »)."""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..popover_borne import borner_popover
import os
import shlex
import shutil
import threading
from pathlib import Path

import gi
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk, Pango

from ..config import enable_window_controls, set_margins, work_subdir
from ..i18n import t, tf
from .. import maj_auto, git_support as gs

_P = "widgets/git_changes.py:"
_HINT = "widgets/control_panel/git_commands.py:hint:"   # aides déjà traduites pour les échecs réseau / authentification
_ICON = {"modified": ("document-edit-symbolic", "warning"), "added": ("list-add-symbolic", "success"), "deleted": ("list-remove-symbolic", "error"),
         "renamed": ("go-next-symbolic", "accent"), "conflict": ("dialog-warning-symbolic", "error")}
_MAX_COCHES = 1500   # au-delà, cases par bloc seulement (une icône par ligne modifiée ferait ramer la fenêtre) : on choisit bloc par bloc, jamais « tout ou rien »
_MAX_LIGNES = 4000   # au-delà, le diff est coupé (message) : un fichier généré de 100 000 lignes ne gèle pas la fenêtre


def _rgba(s):
    c = Gdk.RGBA()
    c.parse(s)
    return c


def _make_tags(buf):
    for name, props in (("add", {"paragraph-background-rgba": _rgba("rgba(46,160,67,0.28)")}),
                        ("del", {"paragraph-background-rgba": _rgba("rgba(248,81,73,0.28)")}),
                        ("hunk", {"paragraph-background-rgba": _rgba("rgba(56,139,253,0.18)"), "foreground-rgba": _rgba("rgba(120,130,150,1)")}),
                        ("addw", {"background-rgba": _rgba("rgba(46,160,67,0.60)")}),
                        ("delw", {"background-rgba": _rgba("rgba(248,81,73,0.60)")}),
                        ("gut", {"foreground-rgba": _rgba("rgba(130,130,130,1)")}),
                        ("note", {"foreground-rgba": _rgba("rgba(130,130,130,1)"), "style": Pango.Style.ITALIC})):
        buf.create_tag(name, **props)


def _clear(box):
    while (c := box.get_first_child()) is not None:
        box.remove(c)


def _icon_label(icon, text, css=()):
    b = Gtk.Box(spacing=6)
    b.append(Gtk.Image(icon_name=icon))
    lab = Gtk.Label(label=text, ellipsize=Pango.EllipsizeMode.END)
    b.append(lab)
    for c in css:
        b.add_css_class(c)
    return b, lab


class GitChanges:
    """Une fenêtre par appel de open_git_changes(). `panel` : le panneau de contrôle (fenêtre parente, journal du terminal, projet ouvert)."""

    def __init__(self, panel, root):
        self.panel, self.git, self._alive = panel, shutil.which("git"), True
        self.cwd, self.st, self.stamps, self.remotes, self.sig = str(root or ""), None, {}, [], None
        self.checked, self.known, self.sel, self.busy, self._lock = set(), set(), None, False, False
        self.commit_sel, self.commits, self.rows, self._diff_token, self.partial = None, [], {}, 0, {}
        if self.git and self.cwd:
            code, top = gs.run(self.git, self.cwd, ["rev-parse", "--show-toplevel"])
            if code == 0 and top.strip():
                self.cwd = top.strip()   # status/diff/commit : chemins relatifs à la RACINE du dépôt (un projet peut être un sous-dossier)
        self._build()

    # ── Outils ────────────────────────────────────────────────────────────────────────────────────────
    def _log(self, text):
        try:
            self.panel.terminal._log(text)
        except Exception:
            signaler_erreur()

    def _bg(self, fn, done=None):
        def w():
            try:
                r = fn()
            except Exception:
                signaler_erreur()
                r = None
            if done:
                GLib.idle_add(lambda: bool(self._alive and done(r)) and False)
        threading.Thread(target=w, daemon=True).start()

    def _say(self, text, error=False):
        self.msg.set_text(text or "")
        (self.msg.add_css_class if error else self.msg.remove_css_class)("error")
        self.msg.set_tooltip_text(text or None)

    def _hint(self, out):
        k = gs.diagnostic(out)
        return t(_HINT + k) if k else ""

    def _run_steps(self, steps, ok_text, done=None):
        """Lance des commandes git l'une après l'autre (arrêt à la première en échec), dans un thread ; chaque commande est écrite dans le
        terminal du panneau ; message de fin + aide si l'échec est reconnu (identifiants, réseau, branche protégée…)."""
        if self.busy:
            return
        self.busy = True
        self.spin.start()
        self._say(t(_P + "running"))

        def work():
            for s in steps:
                self._log("▶ " + shlex.join(["git", *s]))
                code, out = gs.run(self.git, self.cwd, s, timeout=600)
                if out.strip():
                    self._log(out.rstrip())
                if code != 0:
                    return code, out
            return 0, ""

        def end(r):
            self.busy = False
            self.spin.stop()
            code, out = r if r else (-1, "")
            if code == 0:
                self._say(ok_text)
            else:
                first = next((l for l in out.splitlines() if l.strip()), t(_P + "failed"))
                self._say(first + ((" — " + self._hint(out)) if self._hint(out) else ""), True)
            if done:
                done(code == 0)
            self._refresh(force=True)
        self._bg(work, end)

    # ── Construction ──────────────────────────────────────────────────────────────────────────────────
    def _build(self):
        title = t(_P + "titre")
        self.dlg = dlg = Gtk.Dialog(title=title, transient_for=self.panel.get_root())
        try:
            self.panel._arm_dialog(dlg)
        except Exception:
            signaler_erreur()
        dlg.set_default_size(1180, 760)
        enable_window_controls(dlg, title)
        dlg.connect("close-request", self._on_close)
        self.stack = Gtk.Stack()
        dlg.get_content_area().append(self.stack)
        self.stack.set_vexpand(True)
        self.stack.add_named(self._build_main(), "main")
        self.stack.add_named(self._build_norepo(), "norepo")
        self.stack.set_visible_child_name("main" if self._is_repo() else "norepo")
        dlg.present()
        GLib.timeout_add_seconds(3, self._tick)
        self._refresh(force=True)

    def _is_repo(self):
        return bool(self.git and self.cwd and gs.in_repo(self.cwd))

    def _on_close(self, *_):
        self._alive = False
        return False

    def _build_norepo(self):
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
        self.norepo_label = Gtk.Label(label=t(_P + ("norepo" if self.git else "nogit")), wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=60)
        b.append(self.norepo_label)
        if self.git and self.cwd:
            btn = Gtk.Button(css_classes=["suggested-action", "pill"], halign=Gtk.Align.CENTER)
            btn.set_child(_icon_label("folder-new-symbolic", t(_P + "init"))[0])
            btn.connect("clicked", lambda *_: self._run_steps([["init"]], t(_P + "init_ok"), lambda ok: ok and self.stack.set_visible_child_name("main")))
            b.append(btn)
        pick = self._repo_button()
        pick.set_halign(Gtk.Align.CENTER)
        b.append(pick)
        return b

    def _build_main(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(self._build_toolbar())
        root.append(Gtk.Separator())
        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, vexpand=True, position=380, shrink_start_child=False, shrink_end_child=False)
        paned.set_start_child(self._build_left())
        paned.set_end_child(self._build_diff())
        root.append(paned)
        root.append(Gtk.Separator())
        bar = Gtk.Box(spacing=8)
        set_margins(bar, 6)
        self.spin = SpinnerPct()
        self.msg = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END, css_classes=["dim-label"])
        bar.append(self.spin)
        bar.append(self.msg)
        root.append(bar)
        return root

    # barre du haut : dépôt courant | branche courante | Fetch/Pull/Push | connexion
    def _build_toolbar(self):
        bar = Gtk.Box(spacing=8)
        set_margins(bar, 8)
        self.repo_btn = self._repo_button()
        self.branch_btn = self._branch_button()
        self.sync_btn = Gtk.Button(hexpand=True, halign=Gtk.Align.FILL)
        self.sync_btn.connect("clicked", self._sync)
        self.sync_lab = _icon_label("emblem-synchronizing-symbolic", t(_P + "fetch"))
        self.sync_btn.set_child(self.sync_lab[0])
        bar.append(self.repo_btn)
        bar.append(self.branch_btn)
        bar.append(self.sync_btn)
        login = Gtk.MenuButton(icon_name="dialog-password-symbolic", tooltip_text=t(_P + "login_tip"), popover=self._login_popover())
        refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=t(_P + "refresh_tip"))
        refresh.connect("clicked", lambda *_: self._refresh(force=True))
        bar.append(refresh)
        bar.append(login)
        return bar

    def _menu_button(self, caption, icon):
        """Bouton à deux lignes (petite légende, valeur) qui ouvre un popover, comme « Current Repository » / « Current Branch »."""
        mb = Gtk.MenuButton(hexpand=True, halign=Gtk.Align.FILL)
        inner = Gtk.Box(spacing=8)
        inner.append(Gtk.Image(icon_name=icon))
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        col.append(Gtk.Label(label=caption, xalign=0, css_classes=["caption", "dim-label"]))
        val = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=["heading"])
        col.append(val)
        inner.append(col)
        mb.set_child(inner)
        mb.value_label = val
        return mb

    def _popover_list(self, mb, fill, search_ph):
        """Popover : champ de recherche + liste ; `fill(listbox, filtre)` la remplit (rappelé à chaque frappe et à chaque ouverture)."""
        pop = Gtk.Popover()
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 8)
        box.set_size_request(360, -1)
        search = Gtk.SearchEntry(placeholder_text=search_ph)
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        sc = Gtk.ScrolledWindow(min_content_height=240, max_content_height=360, propagate_natural_height=True)
        sc.set_child(lb)
        box.append(search)
        box.append(sc)
        pop.set_child(box)
        search.connect("search-changed", lambda e: fill(lb, e.get_text().strip().lower(), pop))
        pop.connect("show", lambda *_: (search.set_text(""), fill(lb, "", pop)))
        mb.set_popover(pop)
        return lb, box

    def _repo_button(self):
        mb = self._menu_button(t(_P + "repo_cap"), "folder-symbolic")
        mb.value_label.set_text(os.path.basename(self.cwd.rstrip("/")) or "—")

        def fill(lb, flt, pop):
            _clear(lb)
            repos = []
            for d in [Path(self.cwd)] if self._is_repo() else []:
                repos.append(d)
            try:
                repos += [d for d in gs.find_repos(work_subdir("projects"), 2) if d not in repos]
            except Exception:
                signaler_erreur()
            for d in repos:
                if flt and flt not in d.name.lower():
                    continue
                b = Gtk.Button(css_classes=["flat"])
                col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                col.append(Gtk.Label(label=d.name, xalign=0))
                col.append(Gtk.Label(label=str(d), xalign=0, ellipsize=Pango.EllipsizeMode.START, css_classes=["caption", "dim-label"]))
                b.set_child(col)
                b.connect("clicked", lambda _b, p=d: (pop.popdown(), self._switch_repo(str(p))))
                lb.append(b)
            self._account_section(lb, flt, pop, lambda: fill(lb, flt, pop))   # dépôts du compte (jeton enregistré une fois)
        self._popover_list(mb, fill, t(_P + "repo_search"))
        return mb

    def _account_section(self, lb, flt, pop, again):
        """Dépôts du compte connecté (jeton enregistré une seule fois par le bouton clé) : chargés en tâche de fond puis gardés 5 minutes ;
        un clic ouvre le dépôt s'il est déjà cloné dans le dossier des projets, sinon le clone d'abord. `again()` redessine la liste."""
        import time
        logins = gs.list_logins()
        if not logins:
            lb.append(Gtk.Label(label=t(_P + "acct_nologin"), xalign=0, wrap=True, max_width_chars=44, css_classes=["caption", "dim-label"]))
            return
        acct = getattr(self, "_acct", None)
        if acct is None or (not acct["loading"] and time.time() - acct["t"] > 300):
            acct = self._acct = {"t": time.time(), "data": None, "loading": True}
            hosts = list(dict.fromkeys(h for h, _u in logins))

            def work():
                return {h: gs.account_repos(h) for h in hosts}

            def end(data):
                acct["data"], acct["loading"], acct["t"] = data or {}, False, time.time()
                if lb.get_root() is not None:
                    again()
            self._bg(work, end)
        if acct["loading"] or acct["data"] is None:
            lb.append(Gtk.Label(label=t(_P + "acct_loading"), xalign=0, css_classes=["caption", "dim-label"]))
            return
        projects = Path(work_subdir("projects"))
        user_of = {}
        for hh, uu in logins:
            user_of.setdefault(hh, uu)
        for h in acct["data"]:
            u = user_of.get(h, "")
            repos, err = acct["data"][h]
            head = Gtk.Box(spacing=6)
            head.append(Gtk.Label(label=tf(_P + "acct_head", u, h), xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END, css_classes=["caption", "heading"]))
            rf = Gtk.Button(icon_name="view-refresh-symbolic", css_classes=["flat"], tooltip_text=t(_P + "acct_refresh"))
            rf.connect("clicked", lambda *_: (setattr(self, "_acct", None), again()))
            head.append(rf)
            lb.append(head)
            if err:
                lb.append(Gtk.Label(label=t(_P + "acct_err_" + err), xalign=0, wrap=True, max_width_chars=44, css_classes=["caption", "error"]))
            shown = [r for r in repos if not flt or flt in r["full"].lower()]
            if not shown and not err:
                lb.append(Gtk.Label(label=t(_P + "acct_empty"), xalign=0, css_classes=["caption", "dim-label"]))
            for r in shown[:300]:
                local = (projects / r["name"] / ".git").exists()
                btn = Gtk.Button(css_classes=["flat"])
                row = Gtk.Box(spacing=6)
                col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
                col.append(Gtk.Label(label=r["name"], xalign=0, ellipsize=Pango.EllipsizeMode.END))
                col.append(Gtk.Label(label=r["full"], xalign=0, ellipsize=Pango.EllipsizeMode.START, css_classes=["caption", "dim-label"]))
                row.append(col)
                for flag, key in ((r["private"], "acct_private"), (local, "acct_local")):
                    if flag:
                        row.append(Gtk.Label(label=t(_P + key), css_classes=["caption", "dim-label"]))
                btn.set_child(row)
                btn.connect("clicked", lambda _b, rr=r: (pop.popdown(), self._open_account_repo(rr)))
                lb.append(btn)
            if len(shown) > 300:
                lb.append(Gtk.Label(label=tf(_P + "acct_more", len(shown) - 300), xalign=0, css_classes=["caption", "dim-label"]))

    def _open_account_repo(self, r):
        """Ouvre un dépôt du compte : déjà cloné dans le dossier des projets -> on l'ouvre ; sinon `git clone` (identifiants enregistrés) puis on l'ouvre."""
        if not self.git:
            self._say(t(_P + "nogit"), True)
            return
        if self.busy:
            return
        parent = Path(work_subdir("projects"))
        dest = parent / r["name"]
        if dest.exists() and not (dest / ".git").exists():
            dest = parent / r["full"].replace("/", "__")   # même nom de dossier déjà pris par autre chose
        if (dest / ".git").exists():
            self._switch_repo(str(dest))
            return
        self.busy = True
        self.spin.start()
        self._say(tf(_P + "clone_running", r["full"]))

        def work():
            parent.mkdir(parents=True, exist_ok=True)
            self._log("▶ " + shlex.join(["git", "clone", r["url"], str(dest)]))
            code, out = gs.run(self.git, str(parent), ["clone", r["url"], str(dest)], timeout=3600)
            if out.strip():
                self._log(out.rstrip())
            return code, out

        def end(res):
            self.busy = False
            self.spin.stop()
            code, out = res if res else (-1, "")
            if code == 0:
                self._say(tf(_P + "clone_ok", r["full"]))
                self._switch_repo(str(dest))
            else:
                first = next((l for l in out.splitlines() if l.strip()), t(_P + "failed"))
                self._say(first + ((" — " + self._hint(out)) if self._hint(out) else ""), True)
        self._bg(work, end)

    def _branch_button(self):
        mb = self._menu_button(t(_P + "branch_cap"), "media-playlist-shuffle-symbolic")
        mb.value_label.set_text("—")

        def fill(lb, flt, pop):
            _clear(lb)
            loc, rem = gs.branches(self.git, self.cwd) if self._is_repo() else ([], [])
            names = [(b, False) for b in loc] + [(b, True) for b in rem if b.split("/", 1)[-1] not in loc]
            for b, remote in names:
                if flt and flt not in b.lower():
                    continue
                cur = bool(self.st) and b == self.st["branch"]
                btn = Gtk.Button(css_classes=["flat"])
                row = Gtk.Box(spacing=6)
                row.append(Gtk.Image(icon_name="object-select-symbolic" if cur else "media-playlist-shuffle-symbolic", opacity=1.0 if cur else 0.35))
                row.append(Gtk.Label(label=b, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE))
                if remote:
                    row.append(Gtk.Label(label=t(_P + "remote_tag"), css_classes=["caption", "dim-label"]))
                btn.set_child(row)
                btn.connect("clicked", lambda _b, n=b, r=remote: (pop.popdown(), self._switch_branch(n.split("/", 1)[1] if r and "/" in n else n)))
                lb.append(btn)
            new = Gtk.Box(spacing=6)
            ent = Gtk.Entry(placeholder_text=t(_P + "branch_new_ph"), hexpand=True)
            ok = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t(_P + "branch_new_tip"))
            go = lambda *_: (ent.get_text().strip() and (pop.popdown(), self._branche(ent.get_text().strip(), True)))
            ok.connect("clicked", go)
            ent.connect("activate", go)
            new.append(ent)
            new.append(ok)
            lb.append(new)
        self._popover_list(mb, fill, t(_P + "branch_search"))
        return mb

    def _login_popover(self):
        """Connexion par jeton, une fois pour toutes : hôte, utilisateur, jeton ; liste des connexions enregistrées (retirer)."""
        pop = Gtk.Popover()
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)
        box.set_size_request(380, -1)
        box.append(Gtk.Label(label=t(_P + "login_titre"), xalign=0, css_classes=["heading"]))
        box.append(Gtk.Label(label=t(_P + "login_aide"), xalign=0, wrap=True, max_width_chars=48, css_classes=["dim-label"]))
        host = Gtk.Entry(text="github.com", placeholder_text=t(_P + "login_host"))
        user = Gtk.Entry(placeholder_text=t(_P + "login_user"))
        token = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=t(_P + "login_token"))
        for w in (host, user, token):
            box.append(w)
        saved = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        res = Gtk.Label(xalign=0, wrap=True, max_width_chars=48)

        def show_saved():
            _clear(saved)
            for h, u in gs.list_logins():
                row = Gtk.Box(spacing=6)
                row.append(Gtk.Image(icon_name="emblem-ok-symbolic", css_classes=["success"]))
                row.append(Gtk.Label(label=f"{u} @ {h}", xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END))
                eye = Gtk.ToggleButton(icon_name="view-reveal-symbolic", css_classes=["flat"], tooltip_text=t(_P + "login_voir"))
                detail = Gtk.Box(spacing=6, visible=False)
                lbl = Gtk.Label(xalign=0, hexpand=True, selectable=True, wrap=True, wrap_mode=Pango.WrapMode.CHAR, max_width_chars=44, css_classes=["monospace", "caption"])
                cp = Gtk.Button(icon_name="edit-copy-symbolic", css_classes=["flat"], tooltip_text=t(_P + "login_copier"))
                detail.append(lbl)
                detail.append(cp)

                def voir(b, hh=h, lbl=lbl, detail=detail, cp=cp):   # jeton ACTIF de cet hôte (celui que git utilise), affiché seulement à la demande
                    if not b.get_active():
                        lbl.set_text("")
                        detail.set_visible(False)
                        return
                    trouve = gs.token_for(hh)
                    lbl.set_text(trouve[1] if trouve else t(_P + "login_token_absent"))
                    cp.set_sensitive(bool(trouve))
                    detail.set_visible(True)
                eye.connect("toggled", voir)
                cp.connect("clicked", lambda b, l=lbl: (b.get_clipboard().set(l.get_text()), res.remove_css_class("error"), res.set_text(t(_P + "login_copie"))))
                row.append(eye)
                rm = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"], tooltip_text=t(_P + "login_remove"))
                rm.connect("clicked", lambda _b, hh=h: (gs.remove_login(hh), show_saved()))
                row.append(rm)
                item = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                item.append(row)
                item.append(detail)
                saved.append(item)

        def save(*_):
            try:
                gs.save_token(host.get_text(), user.get_text(), token.get_text())
            except ValueError:
                res.set_text(t(_P + "login_invalid"))
                res.add_css_class("error")
                return
            gs.ensure_global_helper(self.git or "git")
            token.set_text("")
            res.remove_css_class("error")
            res.set_text(tf(_P + "login_saved", host.get_text().strip().lower()))
            self._log(tf(_P + "login_saved", host.get_text().strip().lower()))
            show_saved()
        ok = Gtk.Button(css_classes=["suggested-action"], halign=Gtk.Align.END)
        ok.set_child(_icon_label("emblem-ok-symbolic", t(_P + "login_save"))[0])
        ok.connect("clicked", save)
        token.connect("activate", save)
        box.append(ok)
        box.append(res)
        box.append(saved)
        box.append(Gtk.Label(label=t(_P + "login_url"), xalign=0, selectable=True, css_classes=["caption", "dim-label"]))
        pop.set_child(box)
        pop.connect("show", lambda *_: (res.set_text(""), show_saved()))
        pop.connect("closed", lambda *_: _clear(saved))   # le jeton affiché n'est pas gardé dans l'interface une fois la fenêtre refermée
        return pop

    # colonne de gauche : onglets Modifications / Historique
    def _build_left(self):
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        tabs = Gtk.Box(css_classes=["linked"], homogeneous=True)
        set_margins(tabs, 6)
        self.tab_changes = Gtk.ToggleButton(active=True)
        self.tab_hist = Gtk.ToggleButton(group=self.tab_changes)
        self.tab_changes.set_child(Gtk.Label(label=t(_P + "tab_changes")))
        self.tab_hist.set_child(Gtk.Label(label=t(_P + "tab_history")))
        self.tab_changes.connect("toggled", lambda b: b.get_active() and self._tab("changes"))
        self.tab_hist.connect("toggled", lambda b: b.get_active() and self._tab("history"))
        tabs.append(self.tab_changes)
        tabs.append(self.tab_hist)
        col.append(tabs)
        self.left = Gtk.Stack(vexpand=True)
        self.left.add_named(self._build_changes(), "changes")
        self.left.add_named(self._build_history(), "history")
        col.append(self.left)
        return col

    def _tab(self, name):
        self.left.set_visible_child_name(name)
        if name == "history":
            self._load_history()
        else:
            self._show_selected()

    def _build_changes(self):
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        head = Gtk.Box(spacing=8)
        set_margins(head, 6)
        self.master = Gtk.CheckButton()
        self.master.connect("toggled", self._on_master)
        self.count = Gtk.Label(xalign=0, hexpand=True)
        head.append(self.master)
        head.append(self.count)
        self.stash_btn = Gtk.MenuButton(tooltip_text=t(_P + "stash_tip"), popover=self._stash_popover())
        self.stash_btn.set_child(_icon_label("folder-download-symbolic", t(_P + "stash"))[0])
        head.append(self.stash_btn)
        col.append(head)
        col.append(Gtk.Separator())
        self.files = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.files.connect("row-selected", self._on_file)
        self.empty = Gtk.Label(label=t(_P + "no_changes"), wrap=True, justify=Gtk.Justification.CENTER, vexpand=True, css_classes=["dim-label"])
        self.files_stack = Gtk.Stack(vexpand=True)
        sc = Gtk.ScrolledWindow()
        sc.set_child(self.files)
        self.files_stack.add_named(sc, "list")
        self.files_stack.add_named(self.empty, "empty")
        col.append(self.files_stack)
        col.append(Gtk.Separator())
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 8)
        self.summary = Gtk.Entry(placeholder_text=t(_P + "summary_ph"), max_length=200)
        self.summary.connect("changed", lambda *_: self._update_commit())
        self.desc = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=4, bottom_margin=4, left_margin=6, right_margin=6)
        dsc = Gtk.ScrolledWindow(min_content_height=70, max_content_height=140, has_frame=True)
        dsc.set_child(self.desc)
        dph = Gtk.Label(label=t(_P + "desc_ph"), xalign=0, css_classes=["caption", "dim-label"])
        self.commit_btn = Gtk.Button(css_classes=["suggested-action"], sensitive=False)
        self.commit_lab = _icon_label("emblem-ok-symbolic", "")
        self.commit_btn.set_child(self.commit_lab[0])
        self.commit_btn.connect("clicked", self._commit)
        self.amend = Gtk.CheckButton(label=t(_P + "amend"), tooltip_text=t(_P + "amend_tip"))
        self.amend.connect("toggled", lambda *_: self._update_commit())
        self.auto_box = Gtk.Box(spacing=8, visible=False, tooltip_text=t(_P + "auto_tip"))
        self.auto_box.append(Gtk.Label(label=t(_P + "auto"), xalign=0, hexpand=True, wrap=True))
        self.auto_switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.auto_switch.connect("notify::active", self._on_auto)
        self.auto_box.append(self.auto_switch)
        for w in (self.summary, dph, dsc, self.amend, self.auto_box, self.commit_btn):
            box.append(w)
        col.append(box)
        return col

    def _stash_popover(self):
        """Remisage (stash) : mettre de côté toutes les modifications (fichiers non suivis compris), puis restaurer ou supprimer un remisage."""
        pop = Gtk.Popover()
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)
        box.set_size_request(340, -1)
        self.stash_msg = Gtk.Entry(placeholder_text=t(_P + "stash_msg_ph"))
        self.stash_go = Gtk.Button(css_classes=["suggested-action"])
        self.stash_go.set_child(_icon_label("folder-download-symbolic", t(_P + "stash_new"))[0])
        self.stash_go.connect("clicked", lambda *_: (pop.popdown(), self._run_steps(gs.stash_steps("push", msg=self.stash_msg.get_text()), t(_P + "stash_ok"))))
        self.stash_rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        for w in (self.stash_msg, self.stash_go, Gtk.Separator(), self.stash_rows):
            box.append(w)
        sc = Gtk.ScrolledWindow(propagate_natural_width=True, propagate_natural_height=True, min_content_width=340, min_content_height=60, max_content_height=480)
        sc.set_child(box)
        pop.set_child(sc)
        pop.connect("show", lambda *_: self._load_stash(pop))
        return pop

    def _load_stash(self, pop):
        self.stash_msg.set_text("")
        self.stash_go.set_sensitive(bool(self.rows) and not self.busy)
        if self._is_repo():
            self._bg(lambda: gs.stash_list(self.git, self.cwd), lambda lst: self._fill_stash(pop, lst or []))

    def _fill_stash(self, pop, lst):
        _clear(self.stash_rows)
        if not lst:
            self.stash_rows.append(Gtk.Label(label=t(_P + "stash_none"), xalign=0, css_classes=["dim-label"]))
        for sv in lst:
            row = Gtk.Box(spacing=6)
            row.append(Gtk.Label(label=sv["subject"], xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END, tooltip_text=sv["subject"]))
            back = Gtk.Button(icon_name="edit-undo-symbolic", css_classes=["flat"], tooltip_text=t(_P + "stash_restore"))
            back.connect("clicked", lambda _b, r=sv["ref"]: (pop.popdown(), self._run_steps(gs.stash_steps("pop", r), t(_P + "stash_restored"))))
            drop = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"], tooltip_text=t(_P + "stash_drop"))
            drop.connect("clicked", lambda b, r=sv["ref"]: self._ask_stash_drop(b, r))
            row.append(back)
            row.append(drop)
            self.stash_rows.append(row)

    def _ask_stash_drop(self, btn, ref):
        """Confirmation avant de supprimer un remisage (irréversible)."""
        pop = Gtk.Popover()
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)
        box.append(Gtk.Label(label=t(_P + "stash_drop_ask"), wrap=True, max_width_chars=40, xalign=0))
        yes = Gtk.Button(css_classes=["destructive-action"], halign=Gtk.Align.END)
        yes.set_child(_icon_label("user-trash-symbolic", t(_P + "stash_drop"))[0])
        yes.connect("clicked", lambda *_: (pop.popdown(), self._run_steps(gs.stash_steps("drop", ref), t(_P + "stash_dropped"))))
        box.append(yes)
        pop.set_child(box)
        pop.set_parent(btn)
        pop.connect("closed", lambda p: GLib.idle_add(p.unparent))
        pop.popup()

    def _build_history(self):
        pan = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL, vexpand=True, position=330, shrink_start_child=False, shrink_end_child=False)
        self.hist = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.hist.connect("row-selected", self._on_commit)
        s1 = Gtk.ScrolledWindow()
        s1.set_child(self.hist)
        self.cfiles = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.cfiles.connect("row-selected", self._on_commit_file)
        s2 = Gtk.ScrolledWindow()
        s2.set_child(self.cfiles)
        pan.set_start_child(s1)
        pan.set_end_child(s2)
        return pan

    # colonne de droite : le diff (unifié ou côte à côte), avec une case par ligne modifiée
    def _mk_view(self):
        buf = Gtk.TextBuffer()
        _make_tags(buf)
        return buf, Gtk.TextView(buffer=buf, editable=False, cursor_visible=False, monospace=True, wrap_mode=Gtk.WrapMode.NONE)

    def _build_diff(self):
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        head = Gtk.Box(spacing=8)
        set_margins(head, 8)
        self.diff_title = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.START, css_classes=["heading"])
        head.append(self.diff_title)
        mode = Gtk.Box(css_classes=["linked"])
        self.btn_uni = Gtk.ToggleButton(active=True, label=t(_P + "view_unified"))
        self.btn_split = Gtk.ToggleButton(group=self.btn_uni, label=t(_P + "view_split"))
        self.btn_split.connect("toggled", lambda *_: self._cur is not None and self._render(self._cur))
        mode.append(self.btn_uni)
        mode.append(self.btn_split)
        head.append(mode)
        col.append(head)
        col.append(Gtk.Separator())
        self.buf, self.view = self._mk_view()
        self.bufL, self.viewL = self._mk_view()
        self.bufR, self.viewR = self._mk_view()
        self._icons, self._cur, self._cur_entry, self._edit = [], None, None, False
        self._coarse = False
        uni = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        uni.set_child(self.view)
        right = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        left = Gtk.ScrolledWindow(vexpand=True, hexpand=True, vscrollbar_policy=Gtk.PolicyType.EXTERNAL)
        left.set_vadjustment(right.get_vadjustment())   # même défilement vertical : les deux côtés restent alignés
        left.set_child(self.viewL)
        right.set_child(self.viewR)
        split = Gtk.Box(homogeneous=True)
        split.append(left)
        split.append(right)
        self.diff_stack = Gtk.Stack(vexpand=True, hexpand=True)
        self.diff_stack.add_named(uni, "uni")
        self.diff_stack.add_named(split, "split")
        col.append(self.diff_stack)
        self._note(t(_P + "pick_file"))
        return col

    # ── Affichage du diff ──────────────────────────────────────────────────────────────────────────────
    def _clear_icons(self):
        for v, img, _k in self._icons:
            try:
                if img.get_parent() is v:
                    v.remove(img)
            except Exception:
                signaler_erreur()
        self._icons = []

    def _note(self, text):
        self._clear_icons()
        self._cur = None
        self.buf.set_text("")
        self.buf.insert_with_tags_by_name(self.buf.get_end_iter(), text, "note")
        self.diff_stack.set_visible_child_name("uni")

    def _editable(self, d):
        """Lignes cochables : fichier modifié ou créé (ni renommé, ni supprimé, ni binaire), dépôt avec au moins un commit. Aucune limite de taille : grand diff = cases par bloc."""
        e = self._cur_entry
        if not e or e.get("orig") or e["kind"] not in ("modified", "added") or (self.st or {}).get("unborn"):
            return False
        return True

    def _metrics(self, view):
        w, h = view.create_pango_layout("0000000000").get_pixel_size()
        return max(w // 10, 6), max(h, 12)

    def _pre(self, buf, view, keys, cw, lh, tip=""):
        """Colonne des cases (3 caractères de large). keys : lignes que la case coche ; None : trois espaces. Rien si le diff n'est pas cochable."""
        if not self._edit:
            return
        if not keys:
            return buf.insert(buf.get_end_iter(), "   ")
        img = Gtk.Image(pixel_size=14, tooltip_text=tip)
        img.set_size_request(3 * cw, lh)
        g = Gtk.GestureClick()
        g.connect("released", lambda *_a, k=keys: self._toggle_keys(k))
        img.add_controller(g)
        view.add_child_at_anchor(img, buf.create_child_anchor(buf.get_end_iter()))
        self._icons.append((view, img, keys))

    def _sel_now(self):
        """Lignes cochées du fichier affiché : ce que dit la sélection partielle, sinon tout (fichier coché) ou rien (fichier décoché)."""
        p = self._cur_entry["path"]
        pt = self.partial.get(p)
        return set(pt["sel"]) if pt else (gs.changeable(self._cur) if p in self.checked else set())

    def _toggle_keys(self, keys):
        sel = self._sel_now()
        self._set_sel((sel | keys) if not keys <= sel else (sel - keys))

    def _set_sel(self, sel):
        d, e = self._cur, self._cur_entry
        p, allk = e["path"], gs.changeable(self._cur)
        if sel == allk:
            self.partial.pop(p, None)
        else:
            self.partial[p] = {"sel": sel, "diff": d, "stamp": self.stamps.get(p)}
        (self.checked.add if sel else self.checked.discard)(p)
        row = self.rows.get(p)
        if row:
            self._lock = True
            row.cb.set_active(bool(sel))
            row.cb.set_inconsistent(bool(sel) and sel != allk)
            self._lock = False
        self._refresh_icons()
        self._update_commit()

    def _refresh_icons(self):
        sel = self._sel_now() if (self._cur is not None and self._cur_entry and self._edit) else set()
        for _v, img, keys in self._icons:
            n = len(keys & sel)
            img.set_from_icon_name("checkbox-checked-symbolic" if n == len(keys) else "checkbox-symbolic" if n == 0 else "checkbox-mixed-symbolic")

    def _render(self, d):
        self._clear_icons()
        self._cur = None
        self.buf.set_text("")
        if d is None or (not d["hunks"] and not d["binary"]):
            return self._note(t(_P + "diff_empty"))
        if d["binary"]:
            return self._note(t(_P + "diff_binary"))
        self._cur, self._edit = d, self._editable(d)
        self._coarse = len(gs.changeable(d)) > _MAX_COCHES   # trop de lignes : une case par bloc, pas par ligne
        split = self.btn_split.get_active()
        (self._render_split if split else self._render_unified)(d)
        self.diff_stack.set_visible_child_name("split" if split else "uni")
        self._refresh_icons()

    @staticmethod
    def _width(d):
        return max((len(str(x)) for h in d["hunks"] for _s, a, b, _t in h["lines"] for x in (a, b) if x), default=1)

    @staticmethod
    def _end(buf):
        return buf.get_end_iter().get_offset()

    def _apply_tag(self, buf, name, a, b):
        buf.apply_tag_by_name(name, buf.get_iter_at_offset(a), buf.get_iter_at_offset(b))

    def _cell(self, buf, view, key, sign, num, text, spans, w, cw, lh):
        """Une ligne d'un côté : [case] numéros, signe, texte. sign None : ligne vide (alignement du côté opposé)."""
        ls = self._end(buf)
        self._pre(buf, view, frozenset([key]) if key and not self._coarse else None, cw, lh, t(_P + "line_tip"))
        if sign is None:
            return buf.insert(buf.get_end_iter(), "\n")
        g0 = self._end(buf)
        buf.insert(buf.get_end_iter(), f"{num if num else '':>{w}} ")
        g1 = self._end(buf)
        buf.insert(buf.get_end_iter(), f"{sign} {text}\n")
        end = self._end(buf)
        if sign in "+-":
            self._apply_tag(buf, "add" if sign == "+" else "del", ls, end)
        self._apply_tag(buf, "gut", g0, g1)
        for x, y in spans:   # mots qui changent : fond plus marqué (GitHub Desktop)
            self._apply_tag(buf, "addw" if sign == "+" else "delw", g1 + 2 + x, g1 + 2 + y)

    def _head_line(self, buf, view, keys, header, cw, lh):
        ls = self._end(buf)
        self._pre(buf, view, keys, cw, lh, t(_P + "hunk_tip"))
        buf.insert(buf.get_end_iter(), header + "\n")
        self._apply_tag(buf, "hunk", ls, self._end(buf))

    def _note_line(self, buf, text, w):
        buf.insert_with_tags_by_name(buf.get_end_iter(), ("   " if self._edit else "") + " " * (2 * w + 3) + text + "\n", "note")

    def _render_unified(self, d):
        buf, view, n, w = self.buf, self.view, 0, self._width(d)
        cw, lh = self._metrics(view)
        for hi, h in enumerate(d["hunks"]):
            self._head_line(buf, view, frozenset((hi, j) for j, l in enumerate(h["lines"]) if l[0] in "+-"), h["header"], cw, lh)
            words = self._pair_words(h["lines"])
            for li, (sign, a, b, text) in enumerate(h["lines"]):
                if n >= _MAX_LIGNES:
                    return buf.insert_with_tags_by_name(buf.get_end_iter(), tf(_P + "diff_trunc", _MAX_LIGNES) + "\n", "note")
                n += 1
                if sign == "\\":
                    self._note_line(buf, text, w)
                else:
                    ls = self._end(buf)
                    self._pre(buf, view, frozenset([(hi, li)]) if sign in "+-" and not self._coarse else None, cw, lh, t(_P + "line_tip"))
                    g0 = self._end(buf)
                    buf.insert(buf.get_end_iter(), f"{a if a else '':>{w}} {b if b else '':>{w}} ")
                    g1 = self._end(buf)
                    buf.insert(buf.get_end_iter(), f"{sign} {text}\n")
                    if sign in "+-":
                        self._apply_tag(buf, "add" if sign == "+" else "del", ls, self._end(buf))
                    self._apply_tag(buf, "gut", g0, g1)
                    for x, y in words.get(li, ()):
                        self._apply_tag(buf, "addw" if sign == "+" else "delw", g1 + 2 + x, g1 + 2 + y)

    def _render_split(self, d):
        """Deux colonnes : à gauche l'ancien (« - » et contexte), à droite le nouveau (« + » et contexte) ; une suite de « - » est mise en face de
        la suite de « + » qui la suit, la plus courte est complétée par des lignes vides, pour que les deux côtés restent alignés."""
        L, R, vl, vr, n, w = self.bufL, self.bufR, self.viewL, self.viewR, 0, self._width(d)
        L.set_text("")
        R.set_text("")
        cw, lh = self._metrics(vl)
        for hi, h in enumerate(d["hunks"]):
            self._head_line(L, vl, frozenset((hi, j) for j, l in enumerate(h["lines"]) if l[0] in "+-"), h["header"], cw, lh)
            self._head_line(R, vr, None, h["header"], cw, lh)
            lines, words, i = h["lines"], self._pair_words(h["lines"]), 0
            while i < len(lines):
                if n >= _MAX_LIGNES:
                    for b in (L, R):
                        b.insert_with_tags_by_name(b.get_end_iter(), tf(_P + "diff_trunc", _MAX_LIGNES) + "\n", "note")
                    return
                sign, a, b, text = lines[i]
                if sign == " ":
                    self._cell(L, vl, None, " ", a, text, (), w, cw, lh)
                    self._cell(R, vr, None, " ", b, text, (), w, cw, lh)
                    i += 1
                elif sign == "\\":
                    self._note_line(L, text, w)
                    self._note_line(R, text, w)
                    i += 1
                else:
                    j = i
                    while j < len(lines) and lines[j][0] == "-":
                        j += 1
                    k = j
                    while k < len(lines) and lines[k][0] == "+":
                        k += 1
                    for m in range(max(j - i, k - j)):
                        x, y = (i + m if i + m < j else None), (j + m if j + m < k else None)
                        if x is None:
                            self._cell(L, vl, None, None, 0, "", (), w, cw, lh)
                        else:
                            self._cell(L, vl, (hi, x), "-", lines[x][1], lines[x][3], words.get(x, ()), w, cw, lh)
                        if y is None:
                            self._cell(R, vr, None, None, 0, "", (), w, cw, lh)
                        else:
                            self._cell(R, vr, (hi, y), "+", lines[y][2], lines[y][3], words.get(y, ()), w, cw, lh)
                        n += 1
                    i = k

    @staticmethod
    def _pair_words(lines):
        """{index de ligne: [(début, fin)]} : chaque suite de « - » est appariée, ligne à ligne, à la suite de « + » qui la suit."""
        out, i = {}, 0
        while i < len(lines):
            j = i
            while j < len(lines) and lines[j][0] == "-":
                j += 1
            k = j
            while k < len(lines) and lines[k][0] == "+":
                k += 1
            for m in range(min(j - i, k - j) if j > i else 0):
                out[i + m], out[j + m] = gs.word_spans(lines[i + m][3], lines[j + m][3])
            i = max(k, i + 1)
        return out

    def _show_selected(self):
        if self.left.get_visible_child_name() == "history":
            return self._on_commit_file(self.cfiles, self.cfiles.get_selected_row())
        self._on_file(self.files, self.files.get_selected_row())

    def _load_diff(self, title, loader, entry=None):
        self._cur_entry = entry   # fichier de l'onglet Modifications (lignes cochables) ; None : commit de l'historique
        self._diff_token += 1
        tok = self._diff_token
        self.diff_title.set_text(title)
        self._bg(loader, lambda d: tok == self._diff_token and self._render(d))

    # ── Onglet Modifications ───────────────────────────────────────────────────────────────────────────
    def _snapshot(self):
        st = gs.status(self.git, self.cwd)
        if st is None:
            return None
        stamps = {}
        for f in st["files"]:
            try:
                s = os.stat(os.path.join(self.cwd, f["path"]))
                stamps[f["path"]] = (s.st_mtime_ns, s.st_size)
            except OSError:
                stamps[f["path"]] = None
        return st, stamps, gs.run(self.git, self.cwd, ["remote"])[1].split()

    def _tick(self):
        if not self._alive:
            return False
        if not self.busy and self.left.get_visible_child_name() == "changes":
            self._refresh()
        self._ticks = getattr(self, "_ticks", 0) + 1
        if self._ticks % 100 == 0 and not self.busy and self.remotes and self._is_repo():   # toutes les 5 min : fetch discret, sans fenêtre d'identifiants
            self._bg(lambda: gs.run(self.git, self.cwd, ["fetch", "--all", "--prune"], timeout=120, quiet=True), lambda _r: self._refresh(force=False))
        return True

    def _sync_auto(self):
        """Interrupteur « mise à jour automatique » : visible seulement pour un projet Serena."""
        d = maj_auto.preparer(self.cwd)
        self.auto_box.set_visible(d is not None)
        if d is not None:
            self._lock_auto = True
            self.auto_switch.set_active(maj_auto.autorisee(d))
            self._lock_auto = False

    def _on_auto(self, sw, _p):
        d = maj_auto.paquet(self.cwd)
        if getattr(self, "_lock_auto", False) or d is None:
            return
        try:
            maj_auto.regler(d, sw.get_active())
        except OSError as e:
            self._say(str(e), True)
        self._refresh(force=True)

    def _refresh(self, force=False):
        if not self._alive or not self._is_repo():
            return
        self._bg(self._snapshot, lambda r: self._apply(r, force))

    def _apply(self, r, force):
        if r is None:
            self.stack.set_visible_child_name("norepo")
            return
        self.stack.set_visible_child_name("main")
        self._sync_auto()
        st, stamps, remotes = r
        files = st["files"]
        paths = {f["path"] for f in files}
        for p, pt in list(self.partial.items()):
            if p not in paths or stamps.get(p) != pt["stamp"]:
                del self.partial[p]
                self.checked.discard(p)
        self.checked |= paths - self.known   # fichier nouveau : coché d'office (GitHub Desktop) ; décoché à la main : le reste
        self.known = set(paths)
        self.checked &= paths
        sig = (tuple((f["path"], f["x"], f["y"], stamps.get(f["path"])) for f in files), st["branch"], st["ahead"], st["behind"], st["upstream"], tuple(remotes))
        self.st, self.stamps, self.remotes = st, stamps, remotes
        self.branch_btn.value_label.set_text(st["branch"] or "—")
        self._update_sync()
        if sig == self.sig and not force:
            return
        changed_files = (self.sig or ((),))[0] != sig[0]
        self.sig = sig
        if changed_files or force:
            self._fill_files(files)
        self._update_commit()

    def _fill_files(self, files):
        keep = self.sel
        self._lock = True
        _clear(self.files)
        self.rows = {}
        for f in files:
            row = Gtk.ListBoxRow()
            row.entry = f
            box = Gtk.Box(spacing=8)
            set_margins(box, 4)
            pt = self.partial.get(f["path"])
            cb = Gtk.CheckButton(active=f["path"] in self.checked, inconsistent=bool(pt and pt["sel"]))
            cb.connect("toggled", lambda b, p=f["path"]: self._on_check(p, b.get_active()))
            box.append(cb)
            name = os.path.basename(f["path"])
            folder = os.path.dirname(f["path"])
            lab = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.START, use_markup=True)
            lab.set_markup((f"<span alpha='55%'>{GLib.markup_escape_text(folder)}/</span>" if folder else "") + GLib.markup_escape_text(name))
            lab.set_tooltip_text(f["path"] + (f"  ←  {f['orig']}" if f.get("orig") else ""))
            box.append(lab)
            ic, css = _ICON.get(f["kind"], _ICON["modified"])
            img = Gtk.Image(icon_name=ic, css_classes=[css], tooltip_text=t(_P + "kind_" + f["kind"]))
            box.append(img)
            rm = Gtk.Button(icon_name="edit-undo-symbolic", css_classes=["flat"], tooltip_text=t(_P + "discard_tip"))
            rm.connect("clicked", lambda b, e=f: self._ask_discard(b, e))
            box.append(rm)
            row.set_child(box)
            row.cb = cb
            self.files.append(row)
            self.rows[f["path"]] = row
        self._lock = False
        self.files_stack.set_visible_child_name("list" if files else "empty")
        self.count.set_text(tf(_P + "count", len(files)) if files else t(_P + "count_none"))
        self.master.set_sensitive(bool(files))
        if files:
            row = self.rows.get(keep) or self.files.get_row_at_index(0)
            self.files.select_row(row)
            self._on_file(self.files, row)   # même ligne reselectionnée : row-selected n'est pas émis, le diff est quand même relu
        else:
            self.sel = None
            self.diff_title.set_text("")
            self._note(t(_P + "diff_none"))

    def _on_file(self, _lb, row):
        if row is None or self._lock:
            return
        self.sel, e, unborn = row.entry["path"], row.entry, bool(self.st and self.st["unborn"])
        self._load_diff(e["path"], lambda: gs.diff_file(self.git, self.cwd, e, unborn), e)

    def _on_check(self, path, on):
        if self._lock:
            return
        self.partial.pop(path, None)   # case du fichier : tout ou rien (les lignes choisies une à une sont abandonnées)
        if path in self.rows:
            self.rows[path].cb.set_inconsistent(False)
        (self.checked.add if on else self.checked.discard)(path)
        self._refresh_icons()
        self._update_commit()

    def _on_master(self, b):
        if self._lock:
            return
        on = b.get_active()
        self._lock = True
        self.partial.clear()
        for p, row in self.rows.items():
            row.cb.set_inconsistent(False)
            row.cb.set_active(on)
            (self.checked.add if on else self.checked.discard)(p)
        self._lock = False
        self._refresh_icons()
        self._update_commit()

    def _update_commit(self):
        n, tot = len(self.checked), len(self.rows)
        self._lock = True
        self.master.set_inconsistent(0 < n < tot)
        self.master.set_active(tot > 0 and n == tot)
        self._lock = False
        br = (self.st or {}).get("branch") or "—"
        self.commit_lab[1].set_text(tf(_P + "commit_to", br))
        am = self.amend.get_active()
        self.commit_btn.set_sensitive(bool((n or am) and self.summary.get_text().strip()) and not self.busy)
        self.commit_btn.set_tooltip_text(None if n else t(_P + "commit_none"))

    def _commit(self, *_):
        d = self.desc.get_buffer()
        text = d.get_text(d.get_start_iter(), d.get_end_iter(), False)
        order = [p for p in self.rows if p in self.checked]
        full = [p for p in order if p not in self.partial]
        extra = [self.rows[p].entry["orig"] for p in full if self.rows[p].entry.get("orig")]   # renommage : l'ancien nom aussi
        if any(self.partial[p]["stamp"] != self.stamps.get(p) for p in order if p in self.partial):
            return self._say(t(_P + "stale"), True)   # le fichier a changé depuis le choix des lignes
        lines, tmp = gs.partial_steps([(self.rows[p].entry, self.partial[p]["diff"], self.partial[p]["sel"]) for p in order if p in self.partial], self.cwd)
        try:
            steps = gs.commit_steps(full + extra, self.summary.get_text(), text, self.amend.get_active(), lines)
        except ValueError:
            gs.cleanup(tmp)
            return self._say(t(_P + "commit_invalid"), True)

        def after(ok):
            gs.cleanup(tmp)
            if ok:
                self.partial.clear()   # le diff a changé : les numéros de ligne choisis ne valent plus
                self.summary.set_text("")
                d.set_text("")
                self.amend.set_active(False)
        self._run_steps(steps, t(_P + "commit_ok"), after)

    def _ask_discard(self, btn, e):
        """Confirmation avant d'annuler les modifications d'un fichier (irréversible)."""
        pop = Gtk.Popover()
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)
        box.append(Gtk.Label(label=tf(_P + "discard_ask", e["path"]), wrap=True, max_width_chars=40, xalign=0))
        yes = Gtk.Button(css_classes=["destructive-action"], halign=Gtk.Align.END)
        yes.set_child(_icon_label("user-trash-symbolic", t(_P + "discard_yes"))[0])
        yes.connect("clicked", lambda *_: (pop.popdown(), self._run_steps(gs.discard_steps(e), t(_P + "discard_ok"))))
        box.append(yes)
        pop.set_child(box)
        pop.set_parent(btn)
        pop.connect("closed", lambda p: GLib.idle_add(p.unparent))
        pop.popup()

    # ── Fetch / Pull / Push ────────────────────────────────────────────────────────────────────────────
    def _sync_key(self):
        st = self.st
        if not st:
            return None
        if not self.remotes:
            return "create_remote"   # aucun dépôt distant : créer celui de l'hébergeur (GitHub, GitLab, Gitea…) et l'y relier
        if not st["upstream"]:
            return "push_upstream"
        return "pull" if st["behind"] else "push" if st["ahead"] else "fetch"

    def _update_sync(self):
        key = self._sync_key()
        st = self.st or {}
        icon = {"push_upstream": "network-transmit-symbolic", "pull": "go-down-symbolic", "push": "go-up-symbolic",
                "create_remote": "network-server-symbolic"}.get(key, "emblem-synchronizing-symbolic")
        text = {"create_remote": t(_P + "create_remote"), "push_upstream": t(_P + "publish"), "pull": tf(_P + "pull", st.get("behind", 0)), "push": tf(_P + "push", st.get("ahead", 0)),
                "fetch": t(_P + "fetch")}.get(key, t(_P + "no_remote"))
        self.sync_lab[0].get_first_child().set_from_icon_name(icon)
        self.sync_lab[1].set_text(text)
        self.sync_btn.set_sensitive(key is not None and not self.busy)

    def _sync(self, *_):
        key = self._sync_key()
        if key == "create_remote":
            return self._create_remote()
        if key:
            self._run_steps(gs.build(key)[0], t(_P + "sync_ok"))

    def _create_remote(self):
        """Fenêtre « Créer le dépôt distant » (widgets/create_remote_dialog.py) : dépôt créé chez l'hébergeur, relié, branche envoyée."""
        if self.busy or not self.git:
            return
        from .create_remote_dialog import show_create_remote_dialog
        show_create_remote_dialog(self.dlg, self.git, self.cwd, self._log, lambda ok, text: (self._say(text, not ok), self._refresh(force=True)),
                                  getattr(self.panel, "_arm_dialog", None))

    # ── Dépôt et branche ───────────────────────────────────────────────────────────────────────────────
    def _switch_repo(self, path):
        self.cwd = path
        if self.git:
            code, top = gs.run(self.git, path, ["rev-parse", "--show-toplevel"])
            if code == 0 and top.strip():
                self.cwd = top.strip()
        self.st, self.sig, self.sel, self.checked, self.known, self.partial = None, None, None, set(), set(), {}
        self.repo_btn.value_label.set_text(os.path.basename(self.cwd.rstrip("/")) or "—")
        self.stack.set_visible_child_name("main" if self._is_repo() else "norepo")
        _clear(self.files)
        self._say("")
        self._refresh(force=True)
        if self.left.get_visible_child_name() == "history":
            self._load_history()

    def _switch_branch(self, name):
        self._branche(name, False)

    def _branche(self, name, creer):
        """Même règle que la page du serveur de fichiers (git_support.basculer)."""
        if self.busy:
            return
        self.busy = True
        self.spin.start()
        self._say(t(_P + "running"))

        def end(r):
            self.busy = False
            self.spin.stop()
            code, cle, out = r or (-1, "", "")
            if out:
                self._log(out)
            if code == 0:
                self._say(t(_P + "branch_created") if creer else tf(_P + "branch_switched", name))
            else:
                first = next((l for l in out.splitlines()[1:] if l.strip()), t(_P + "failed"))
                self._say(t("serveur_fichiers:page_" + cle) if cle else first, True)
            self._refresh(force=True)
        self._bg(lambda: gs.basculer(self.git, self.cwd, name, creer), end)

    # ── Onglet Historique ──────────────────────────────────────────────────────────────────────────────
    def _load_history(self):
        if not self._is_repo():
            return
        self._bg(lambda: gs.history(self.git, self.cwd), self._fill_history)

    def _fill_history(self, commits):
        self.commits = commits or []
        _clear(self.hist)
        _clear(self.cfiles)
        for c in self.commits:
            row = Gtk.ListBoxRow()
            row.commit = c
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            set_margins(box, 6)
            box.append(Gtk.Label(label=c["subject"], xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=["heading"]))
            box.append(Gtk.Label(label=f"{c['author']} · {c['date']} · {c['short']}", xalign=0, ellipsize=Pango.EllipsizeMode.END,
                                 css_classes=["caption", "dim-label"]))
            row.set_child(box)
            self.hist.append(row)
        if self.commits:
            self.hist.select_row(self.hist.get_row_at_index(0))
        else:
            self.diff_title.set_text("")
            self._note(t(_P + "history_none"))

    def _on_commit(self, _lb, row):
        if row is None:
            return
        self.commit_sel = row.commit
        self._bg(lambda: gs.commit_files(self.git, self.cwd, row.commit["sha"]), self._fill_commit_files)

    def _fill_commit_files(self, files):
        _clear(self.cfiles)
        for f in files or []:
            row = Gtk.ListBoxRow()
            row.entry = f
            box = Gtk.Box(spacing=8)
            set_margins(box, 4)
            ic, css = _ICON.get(f["kind"], _ICON["modified"])
            box.append(Gtk.Label(label=f["path"], xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.START, tooltip_text=f["path"]))
            box.append(Gtk.Image(icon_name=ic, css_classes=[css], tooltip_text=t(_P + "kind_" + f["kind"])))
            row.set_child(box)
            self.cfiles.append(row)
        first = self.cfiles.get_row_at_index(0)
        if first:
            self.cfiles.select_row(first)
        else:
            self._note(t(_P + "diff_empty"))

    def _on_commit_file(self, _lb, row):
        if row is None or not self.commit_sel:
            return
        sha, path = self.commit_sel["sha"], row.entry["path"]
        self._load_diff(path, lambda: gs.commit_diff(self.git, self.cwd, sha, path))


def open_git_changes(panel):
    """Ouvre la fenêtre « Modifications » sur le projet ouvert du panneau (ou sur un dépôt du dossier des projets, au choix dans la barre)."""
    root = None
    try:
        root = panel.get_project_root()
    except Exception:
        signaler_erreur()
    if not root:
        try:
            repos = gs.find_repos(work_subdir("projects"), 2)
            root = repos[0] if repos else work_subdir("projects")
        except Exception:
            signaler_erreur()
    return GitChanges(panel, root)
