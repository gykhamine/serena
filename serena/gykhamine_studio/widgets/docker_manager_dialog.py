"""Gestionnaire Docker du Control Panel : conteneurs et images en liste, une action par bouton, formulaires de création et de
modification, Dockerfile dans l'éditeur. Chaque action passe par DockerCommandsMixin._docker_exec / _run_cmd (journal du terminal,
sudo -n puis pkexec, registre de processus) ; seules les lectures (liste, inspect) sont faites ici, via docker_support.build."""
from ..erreurs import journaliser_erreur
import json, os, re, shlex, subprocess, threading
from collections import defaultdict
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio
from ..i18n import t, tf
from ..config import set_margins, enable_window_controls
from ..ui_icons import icon_button, tab_label_box
from ..docker_support import build, files_dir, data_root
from .responsive import buttons_as_list

_P = "widgets/docker_manager_dialog.py:"
_RUN = ["image", "name", "ports", "volumes", "env", "restart"]
# (clé, icône d'onglet, arguments de la liste, ligne affichée, cible de l'action)
_LISTS = [("containers", "package-x-generic-symbolic", ["ps", "-a"], "{Names} · {Image} · {Status}", "{Names}"),
          ("images", "folder-download-symbolic", ["images"], "{Repository}:{Tag} · {Size}", "{Repository}:{Tag}")]


# ── Lectures (fil secondaire, jamais d'écriture) ─────────────────────────────

def _out(cfg, args):
    """Sortie standard de `docker <args>` ; "" si Docker est absent ou injoignable (le terminal du panneau montre l'erreur réelle)."""
    built = build(cfg, args)
    if built is None: return ""
    argv, env = built
    if argv[0] == "sudo": argv = ["sudo", "-n"] + argv[1:]  # jamais d'invite sans tty
    try: return subprocess.run(argv, capture_output=True, text=True, timeout=8, env={**os.environ, **env}).stdout
    except (OSError, subprocess.SubprocessError): return ""


def _rows(cfg, args):
    return [json.loads(l) for l in _out(cfg, args + ["--format", "{{json .}}"]).splitlines() if l.startswith("{")]


def _inspect(cfg, *args):
    try: data = json.loads(_out(cfg, ["inspect", *args]))
    except ValueError: return {}
    return data[0] if data else {}


def _prefill(cfg, name):
    """Les réglages RÉELS du conteneur `name`, dans les champs du formulaire (variables propres à l'image retirées)."""
    c = _inspect(cfg, name)
    cf, hc = c.get("Config") or {}, c.get("HostConfig") or {}
    base = set(((_inspect(cfg, "--type", "image", cf.get("Image", "")).get("Config") or {}).get("Env")) or [])
    ports = [f"{b['HostPort']}:{p.split('/')[0] if p.endswith('/tcp') else p}" for p, bs in (hc.get("PortBindings") or {}).items() for b in bs or [] if b.get("HostPort")]
    policy = (hc.get("RestartPolicy") or {}).get("Name", "")
    return {"image": cf.get("Image", ""), "name": name, "ports": shlex.join(ports), "volumes": shlex.join(hc.get("Binds") or []),
            "env": shlex.join(e for e in cf.get("Env") or [] if e not in base), "restart": "" if policy in ("", "no") else policy}


# ── Construction des commandes ───────────────────────────────────────────────

def _run_args(verb, v):
    """docker run -d / create : nom, redémarrage, puis -p / -v / -e (valeurs séparées par des espaces, guillemets permis)."""
    a = [verb] + (["-d"] if verb == "run" else [])
    if v["name"]: a += ["--name", v["name"]]
    if v["restart"]: a += ["--restart", v["restart"]]
    for opt, key in (("-p", "ports"), ("-v", "volumes"), ("-e", "env")):
        for x in shlex.split(v[key]): a += [opt, x]
    return a + [v["image"]]


def _chain(cfg, steps):
    """argv unique « sh -c 'docker A && docker B' » : les étapes s'enchaînent, la première erreur arrête tout ; sudo posé une seule fois
    (_run_cmd tente alors sudo -n puis pkexec). None si Docker est introuvable."""
    cmds, sudo = [], False
    for args in steps:
        built = build(cfg, args)
        if built is None: return None
        argv, env = built
        if argv[0] == "sudo": sudo, argv = True, argv[1:]
        cmds.append(shlex.join((["env"] + [f"{k}={v}" for k, v in env.items()] if env else []) + argv))
    return (["sudo"] if sudo else []) + ["sh", "-c", " && ".join(cmds)]


# ── Interface ────────────────────────────────────────────────────────────────

def _form(panel, verb, fields, on_ok, defaults=None):
    """Formulaire à champs texte ; le 1er est obligatoire, aucune valeur ne commence par « - » (jamais une option de docker)
    et les guillemets doivent être fermés."""
    dlg = Gtk.Dialog(title=t(_P + "form:" + verb), transient_for=panel.get_root()); panel._arm_dialog(dlg)
    enable_window_controls(dlg, t(_P + "form:" + verb))
    box = dlg.get_content_area(); box.set_spacing(6); set_margins(box, 12)
    ents = {k: Gtk.Entry(hexpand=True, text=(defaults or {}).get(k, "")) for k in fields}
    for k, e in ents.items():
        box.append(Gtk.Label(label=t(_P + "f:" + k), xalign=0)); box.append(e)
    def _ok(*_):
        v = {k: e.get_text().strip() for k, e in ents.items()}
        try: [shlex.split(x) for x in v.values()]
        except ValueError: return ents[fields[0]].grab_focus()
        if not v[fields[0]] or any(x.startswith("-") for x in v.values()): return ents[fields[0]].grab_focus()
        dlg.close(); on_ok(v)
    ok = Gtk.Button(css_classes=["suggested-action"], icon_name="emblem-ok-symbolic", halign=Gtk.Align.END)
    ok.set_tooltip_text(t("widgets/control_panel.py:1270:35")); ok.connect("clicked", _ok)
    ents[fields[0]].connect("activate", _ok); box.append(ok); dlg.present()


def show_docker_manager(panel):
    dlg = Gtk.Dialog(title=t(_P + "title"), transient_for=panel.get_root()); panel._arm_dialog(dlg)
    enable_window_controls(dlg, t(_P + "title")); dlg.set_default_size(620, 460)
    box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
    book, lists, bar = Gtk.Notebook(vexpand=True), [], Gtk.Box(spacing=6)
    for key, icon, *_ in _LISTS:
        lists.append(Gtk.ListBox()); book.append_page(Gtk.ScrolledWindow(child=lists[-1]), tab_label_box(icon, t(_P + "tab:" + key)))
    box.append(book); box.append(bar)

    def sel():  # (page, cible de la ligne choisie ou None)
        pg = book.get_current_page(); return pg, getattr(lists[pg].get_selected_row(), "target", None)

    def ask(verb, fields, make, defaults=None, cwd=None):
        _form(panel, verb, fields, lambda v: panel._docker_exec(make(v), cwd=cwd), defaults)

    def on(page, args):  # commande sur la ligne choisie de la page `page`
        pg, tgt = sel()
        if pg == page and tgt: panel._docker_exec(args + [tgt])

    def confirm(message, go):  # suppression : jamais en un seul clic
        a = Gtk.AlertDialog(message=message); a.set_buttons([t("widgets/control_panel.py:1269:39"), t("widgets/control_panel.py:1270:35")])
        a.set_cancel_button(0); a.set_default_button(0)
        def done(d, res):
            try:
                if d.choose_finish(res) == 1: go()
            except GLib.Error: journaliser_erreur()  # fermé sans choix
        a.choose(dlg, None, done)

    def remove():
        pg, tgt = sel()
        if tgt: confirm(tf(_P + "confirm", tgt), lambda: panel._docker_exec((["rm"] if pg == 0 else ["rmi"]) + [tgt]))

    def rename():
        pg, tgt = sel()
        if pg == 0 and tgt: ask("rename", ["new"], lambda v: ["rename", tgt, v["new"]])

    def recreate(old, v):
        """Docker ne modifie pas les ports/volumes d'un conteneur : arrêt, ancien mis de côté (« .ancien »), nouveau lancé, ancien supprimé
        seulement si le nouveau a démarré (sinon l'ancien reste, intact, sous son nom de secours)."""
        argv = _chain(panel.get_config(), [["stop", old], ["rename", old, old + ".ancien"], _run_args("run", v), ["rm", old + ".ancien"]])
        if argv: panel._run_cmd(argv)
        else: panel.terminal._log(t("widgets/control_panel/docker_commands.py:absent"))

    def edit():
        pg, tgt = sel()
        if pg != 0 or not tgt: return
        cfg = panel.get_config()  # lu ici (fil principal), jamais dans le fil
        def work(): GLib.idle_add(lambda: _form(panel, "edit", _RUN, lambda v: recreate(tgt, v), _prefill(cfg, tgt)) and False)
        threading.Thread(target=work, daemon=True).start()

    def project(fn):  # Dockerfile et build : dossier des fichiers Docker (dossier de travail par défaut), sinon le projet ouvert
        root = files_dir(panel.get_config()) or panel.get_project_root()
        if root: fn(root)
        else: panel.show_toast(t("widgets/control_panel/db_archives.py:215:45"))

    def dockerfile(root):
        (root / "Dockerfile").touch()
        if panel.on_open_in_editor: panel.on_open_in_editor(root / "Dockerfile")
        else: panel.show_toast(t("widgets/control_panel/db_archives.py:221:29"))

    def pick(key, on_path):  # fichier local (.tar) : on part du dossier des fichiers Docker
        fd, d = Gtk.FileDialog(title=t(_P + "pick:" + key)), files_dir(panel.get_config())
        if d: fd.set_initial_folder(Gio.File.new_for_path(str(d)))
        def done(f, res):
            try: gf = f.open_finish(res)
            except GLib.Error: return  # annulé
            if gf and gf.get_path(): on_path(gf.get_path())
        fd.open(dlg, None, done)

    def tar_target(sub_dir, name):  # <dossier Docker>/<sous-dossier>/<nom>.tar
        d = files_dir(panel.get_config())
        if not d: return panel.show_toast(t(_P + "no_dir"))
        (d / sub_dir).mkdir(parents=True, exist_ok=True)
        return str(d / sub_dir / (re.sub(r"[^\w.-]", "_", name) + ".tar"))

    def save():  # image locale -> .tar (à copier, sauvegarder, recharger ailleurs)
        pg, tgt = sel()
        f = tgt and pg == 1 and tar_target("images", tgt)
        if f: panel._docker_exec(["save", "-o", f, tgt])

    def export():  # conteneur local -> .tar de son système de fichiers
        pg, tgt = sel()
        f = tgt and pg == 0 and tar_target("containers", tgt)
        if f: panel._docker_exec(["export", "-o", f, tgt])

    def commit():  # conteneur « maison » -> nouvelle image locale
        pg, tgt = sel()
        if pg == 0 and tgt: ask("commit", ["newtag"], lambda v: ["commit", tgt, v["newtag"]])

    def data_dir():  # le démon stocke dans le dossier configuré : confirmation (le démon redémarre)
        wanted = data_root(panel.get_config())
        if wanted: confirm(tf(_P + "confirm_data", wanted), panel._apply_docker_data_root)
        else: panel._apply_docker_data_root()

    pre = lambda: {"image": sel()[1] or ""} if sel()[0] == 1 else {}  # image choisie = image du formulaire
    actions = (("docker_run", lambda: ask("run", _RUN, lambda v: _run_args("run", v), pre())),
               ("docker_create", lambda: ask("create", _RUN, lambda v: _run_args("create", v), pre())),
               ("docker_pull", lambda: ask("pull", ["image"], lambda v: ["pull", v["image"]])),
               ("docker_start", lambda: on(0, ["start"])), ("docker_stop", lambda: on(0, ["stop"])), ("docker_restart", lambda: on(0, ["restart"])),
               ("docker_logs", lambda: on(0, ["logs", "--tail", "200"])), ("docker_edit", edit), ("docker_rename", rename), ("docker_rm", remove),
               ("docker_load", lambda: pick("load", lambda f: panel._docker_exec(["load", "-i", f]))),
               ("docker_import", lambda: pick("import", lambda f: ask("import", ["newtag"], lambda v: ["import", f, v["newtag"]]))),
               ("docker_save", save), ("docker_export", export), ("docker_commit", commit), ("docker_data_root", data_dir),
               ("docker_dockerfile", lambda: project(dockerfile)),
               ("docker_build", lambda: project(lambda r: ask("build", ["tag"], lambda v: ["build", "-t", v["tag"], "."], cwd=str(r)))))
    for key, fn in actions:
        b = icon_button(key, destructive=(key == "docker_rm")); b.connect("clicked", lambda _, f=fn: f()); bar.append(b)

    def fill(i, rows):  # la ligne choisie reste choisie d'un rafraîchissement à l'autre
        keep = getattr(lists[i].get_selected_row(), "target", None); lists[i].remove_all()
        for r in rows:
            d = defaultdict(str, r); tgt = _LISTS[i][4].format_map(d)
            row = Gtk.ListBoxRow(child=Gtk.Label(label=_LISTS[i][3].format_map(d), xalign=0, margin_top=4, margin_bottom=4))
            row.target = d["ID"] if "<none>" in tgt else tgt
            lists[i].append(row)
            if row.target == keep: lists[i].select_row(row)

    def refresh():
        cfg = panel.get_config()  # lu ici (fil principal), jamais dans les fils
        for i, spec in enumerate(_LISTS): threading.Thread(target=lambda i=i, a=spec[2]: GLib.idle_add(fill, i, _rows(cfg, a)), daemon=True).start()
        return dlg.get_visible()

    refresh(); GLib.timeout_add_seconds(5, refresh); buttons_as_list(bar); dlg.present()
