"""AI-ready documentation of the Canal and the internal API, shown by the file server (English only, static).
Keep it in step with canal.py and plugin_api_server.py."""
from __future__ import annotations

SECTIONS: tuple[tuple[str, str], ...] = (
("1. Context and rules", """You write Python automation scripts for Serena, a GTK desktop IDE with a Control Panel.
- The script file lives inside the user's project. The user runs it from the Serena file server page (project files > Run).
- It runs on the Serena computer: cwd = project root, no sandbox, Serena's rights, no keyboard input (never call input()).
- Command line arguments are optional (sys.argv).
- print() output appears in the Log tab. Exit code 0 = success, anything else = failure.
- Environment: SERENA_PROJET (project root), SERENA_CANAL (folder for files returned to the user), SERENA_API_URL, SERENA_API_TOKEN.
- The internal API works even when the plugin API server is off. Serena itself must be running.
- Use the standard library only. Never print or save SERENA_API_TOKEN."""),

("2. Base functions (copy into every script)", '''import json, os, shutil, sys, time, urllib.error, urllib.request

def api(route, body=None):
    """GET when body is None, otherwise POST. Returns the "data" field (may be None)."""
    request = urllib.request.Request(
        os.environ["SERENA_API_URL"] + route,
        None if body is None else json.dumps(body).encode(),
        {"X-GY-Plugin-Token": os.environ["SERENA_API_TOKEN"], "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=90) as response:
            return json.load(response).get("data")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(json.load(exc).get("error", str(exc))) from None

def send_to_canal(source, name=None):
    """Returns a file (or a folder, zipped) to the user."""
    canal = os.environ.get("SERENA_CANAL") or os.path.abspath("canal_serena")
    os.makedirs(canal, exist_ok=True)
    source = os.path.abspath(source)
    name = os.path.basename(name or source).lstrip(".")
    temp = os.path.join(canal, "." + name + ".part")
    if os.path.isdir(source):
        temp = shutil.make_archive(temp, "zip", source)
        name = name if name.endswith(".zip") else name + ".zip"
    else:
        shutil.copyfile(source, temp)
    os.replace(temp, os.path.join(canal, name))'''),

("3. Open the right project first", """The Control Panel acts on the project currently open in Serena, which may not be the script's project.
Start every script like this:

root = os.environ["SERENA_PROJET"]
if (api("/project") or {}).get("path") != root:
    api("/project/open", {"path": root})
    for _ in range(30):
        time.sleep(1)
        if (api("/project") or {}).get("path") == root:
            break
    else:
        sys.exit("Project did not open")

Opening a project changes what the user sees on the Serena screen.

Exception: if the script must act on the working folder the user has open RIGHT NOW, do NOT open anything.
Use this object instead of SERENA_PROJET (paths are relative to the open project):

from pathlib import Path

class OpenProject:
    def __init__(self):
        path = (api("/project") or {}).get("path")
        if not path:
            sys.exit("No project is open in Serena")
        self.root = Path(path).resolve()
        self.name = self.root.name

    def path(self, relative="."):
        target = (self.root / relative).resolve()
        if not target.is_relative_to(self.root):
            raise ValueError("Outside the project: %s" % relative)
        return target

    def read(self, relative):
        return api("/files/read", {"path": str(self.path(relative))})["content"]

    def write(self, relative, text):
        target = self.path(relative)
        if not target.exists():
            api("/files/create", {"path": str(target)})
        api("/files/write", {"path": str(target), "content": text})"""),

("4. Control Panel actions", """api("/control/actions") -> {"actions": [no-argument names], "avec_arguments": {name: signature}}
api("/control/action", {"name": "_run_pg_rundb"})
api("/control/action", {"name": "_run_manage_command", "args": ["migrate"]})

Common actions without arguments:
Django servers: _start_devserver, _start_gunicorn, _start_uvicorn, _stop_all_services
PostgreSQL: _run_pg_initdb, _run_pg_creatdb, _run_pg_rundb, _run_pg_stopdb, _run_pg_backup
Redis: _run_redis_start, _run_redis_stop
Nginx: _run_nginx_start, _run_nginx_stop, _run_nginx_restart
Coturn: _run_coturn_start, _run_coturn_stop
Venv: _run_venv_create, _run_venv_activate
File server: _run_file_server_stop (cuts the user's page: never call it unless asked)

Rules:
- Use exact method names listed by /control/actions. Do not pass button labels: a partial label can click the wrong button.
- Some actions open a dialog or ask for a password on the Serena screen: a script cannot answer it.
- Never run destructive actions (reset, restore, delete, promote) unless the user explicitly asks."""),

("5. Waiting and checking results (important)", """- An accepted action only means it was started. It returns no exit code and no output.
- If the Serena interface is blocked for more than 10 s, the API can answer success although nothing ran. Always verify the effect.
- For services, poll api("/control/services") -> {name: true/false}. Call it once to learn the exact names.

def wait_service(name, state=True, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        if (api("/control/services") or {}).get(name) is state:
            return
        time.sleep(2)
    raise RuntimeError("Service %s did not reach %s" % (name, state))

- When a step needs a real result (migrations, tests, backup, check), do not use the API. Run it directly:

import subprocess
subprocess.run([sys.executable, "manage.py", "migrate", "--no-input"], check=True)

sys.executable is the project interpreter."""),

("6. Other useful routes", """All routes are relative to SERENA_API_URL. api("/routes") returns the full list.
GET  /ping, /project, /project/recent, /editor/current
POST /files/read {path}        -> {content, path}   (absolute path inside the open project)
POST /files/write {path, content}
POST /files/create {path} | /files/delete {path} | /files/rename {path, new_name}
POST /terminal/run {cmd}       (visible in the Serena terminal; no output returned)
POST /terminal/log {msg}
POST /ui/toast {msg}
POST /ai/prompt {prompt}       -> {response}"""),

("Skill box inside a project", """A project that has a "skill" folder at its root is a skill box, listed as @project.
Its scripts behave like any skill: they run on whichever project is selected, with progress and process controls.
Optional skill/skill.json restricts which files are skills (patterns relative to the project root):
{"scripts": ["tools/*.py"]}
Without it, every .py file of the project is a skill. The box is read-only from the Skills tab: edit the files in the project."""),

("7. Expected script structure", """1. Base functions (section 2).
2. Open and check the project (section 3).
3. One step at a time: act, verify, print the result.
4. Stop at the first failure with sys.exit("clear message").
5. Return logs or backups with send_to_canal(path).
6. Make the script safe to run twice (check before starting a service).
Return one complete .py file and say which steps cannot be verified."""),

("8. Direct bridge: import serena", """Instead of rewriting Serena features, call them. They run inside Serena on the GTK main loop.
import serena
serena.panneau._run_pg_rundb()          # Control Panel method, like clicking the button
serena.panneau.liste()                  # names available (also serena.fichiers, serena.app)
serena.app.project_root.lire()          # read a value
serena.serena_hub.readme("repo")        # any Serena module
Callbacks cannot be passed as arguments. Dialogs open on the Serena computer. A long call freezes the Serena window."""),

("9. Serena modules (import serena)", """serena.app       the application: app.config, app.project_root, app.win, app.extensions
serena.panneau   Control Panel (servers, databases, venv, git...). serena.panneau.liste() lists what it offers
serena.fichiers  file panel
serena.<module>  any module of the Serena package, e.g. serena.serena_hub, serena.projet_gtk, serena.git_support
Useful modules: canal (script runner behind the Skills tab), serveur_fichiers (this web page), serena_hub and
hub_installes (catalogue and installs), creation_projets and types_projets (new projects), extensions,
widgets.plugin_loader (plugins), projet_gtk (project GTK interface), i18n (languages), authors (user profile).
Before calling a module you do not know, read it: print(help(serena.<module>)) or list serena.<module> with dir().
Serena's own UI texts are never hard coded: they are keys in i18n_defaults/fr.json and en.json."""),

("10. Project types", """Serena recognises a project by its files:
plugin.json -> plugin        extension.json or extension.py -> Serena extension      mobile.json -> mobile app
manage.py -> Django          .gscode_gtk.json -> GTK interface                       otherwise -> plain project
Publishing on Serena Hub (optional): deploy/hub.json {"nom","version","date","type","developpeur","compte","logo","captures"},
deploy/description.txt, deploy/logo.png. Types: serena, plugin, extension, mobile, gtk, django, blackops, api, projet."""),

("11. GTK projects", """A project can show its own GTK 4 interface inside the Serena window.
Setting, per project, in <project>/.gscode_gtk.json:
{"entree": "interface/main.py", "auto": true, "plein_ecran": true}
entree = entry file relative to the project; auto = start when the project opens; plein_ecran = full screen.
The entry file defines a Gtk.Window subclass (same contract as a plugin):
    class Main(Gtk.Window):
        def __init__(self, parent=None, log_callback=None, on_open_in_editor=None): ...
Integrated mode imports the file and uses Serena's GTK main loop: never start a second loop, never call sys.exit().
It can also be run separately as a normal program (the project's .venv or venv Python, project root as cwd)."""),

("12. Plugins", """A plugin adds a button and a window to the Control Panel.
Folder form (recommended): <plugins>/<id>/ with plugin.json {"name","id","main":"plugin.py","version","api_version":1,
"description","languages":["fr","en"]}. The old single file form <plugins>/name.py also works.
The entry file sets PLUGIN_NAME (button label) and PLUGIN_DIALOG (the Gtk.Window class):
    class MyWindow(Gtk.Window):
        def __init__(self, parent=None, log_callback=None, on_open_in_editor=None): ...
Keep the logic in a package with a unique name (the plugin folder is added to sys.path), texts in i18n/fr.json and en.json,
tests runnable without GTK."""),

("13. Serena extensions", """An extension changes the Serena interface itself: <plugins>/extensions/<id>/extension.py
with extension.json {"name","id","version","api":1,"enabled":true,"description","languages","settings"}.
def activate(api): ...      required
def deactivate(): ...       optional; everything registered through api is removed anyway
api.on("file.saved", cb)                       events: file.*, editor.tab_*, project.*, window.opened / window.closed
api.add_command(id, title, cb, accel)          api.run_command(id)
api.add_widget(zone, widget), api.add_button(zone, label, cb)
    zones: "editor.toolbar", "editor.tabs", "control_panel", "file_panel"
api.wrap(obj, "method", f)                     replaces a behaviour: f(original, *args, **kwargs); api.before / api.after observe
api.add_css(css), api.timeout(ms, cb), api.run_async(work, on_done), api.toast(text), api.log(text)
api.storage (persistent JSON), api.path (extension folder), api.config
api.window, api.editor, api.files, api.control_panel, api.app     real interface objects
api.on_window(pattern, cb, on_close), api.windows(), api.window_of(name)   windows of plugins and project GTK interfaces
Import GTK only inside the functions that need it. The newest extension wins a conflict."""),

("14. Mobile apps", """A mobile app is a project whose Python scripts appear as buttons (skills) on this web page.
mobile.json {"name","description","version"}      skill/skill.json {"scripts": ["actions/*.py"]}
actions/<name>.py = one button, run from the project root. Optional card: skill/actions/<name>.txt and <name>.png.
input() and getpass.getpass() open a form on the phone; "(y/n)" gives Yes / No buttons; a question containing
"file" or "path" opens the file picker. commun.py holds the functions of section 15 and 2."""),

("15. Returning a page", """A script can answer with a web page. When it finishes, the page opens in the same browser tab
(no new tab), under a "Back to Serena" bar provided by Serena: do not add your own.
    from commun import envoyer_page          # mobile apps created from the template
    envoyer_page("pages/home.html", "Home")  # a .html file, or the HTML string itself
The page must be one self-contained file (inline CSS, JS and images): relative links do not work.
It is isolated: it cannot read the Serena page, its access code or its API. Maximum 5 MB.
The function, to copy into a script or into the commun.py of an older app:
def envoyer_page(source, title="page"):
    import os
    if not str(source).lstrip().startswith("<"):
        source = open(source, encoding="utf-8").read()
    canal = os.environ.get("SERENA_CANAL") or os.path.abspath("canal_serena")
    os.makedirs(canal, exist_ok=True)
    target = os.path.join(canal, title + ".page.html")   # title: no slash, not starting with a dot
    with open(target + ".part", "w", encoding="utf-8") as f:
        f.write(source)
    os.replace(target + ".part", target)"""),
)
