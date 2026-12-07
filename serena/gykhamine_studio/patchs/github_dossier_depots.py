"""Deeper GitHub : (1) champ « utilisateur/dépôt/dossier » (l'upload s'ouvre directement dans le dossier) ; (2) liste de MES dépôts lue
sur la page GitHub, un clic = git clone dans work_dir/projects + ouverture comme projet ; (3) bouton « Modifier » (i18n) à côté de chaque
fichier d'un dépôt déjà repris en local : ouvre le fichier local dans l'éditeur principal. i18n fr/en, icônes. Idempotent."""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent


def patch(rel, old, new):
    p = R / rel
    s = p.read_text(encoding="utf-8")
    if new in s:
        return
    if s.count(old) != 1:
        sys.exit(f"ancre introuvable ou multiple dans {rel} : {old[:70]!r}")
    p.write_text(s.replace(old, new), encoding="utf-8")


D = "widgets/deeper.py"
patch(D, "import base64, json, mimetypes, os, pwd, re\nfrom pathlib import Path\n",
      "import base64, json, mimetypes, os, pwd, re, subprocess\nfrom pathlib import Path\nfrom urllib.parse import quote, unquote\n")
patch(D, "get_graphical_session_user, global_log, _STACK_HOST\n",
      "get_graphical_session_user, global_log, _STACK_HOST, get_projects_root\n")

JS = r'''

# Deeper GitHub, injecté dans la page principale seulement : un bouton « Modifier » à côté de chaque fichier d'un dépôt déjà repris en
# local (window.__gsL = liste « utilisateur/dépôt » posée par Python, _gh_push) ; le clic envoie le lien du fichier à Python (gsgh).
_GH_JS = (
    "(()=>{const H=window.webkit&&webkit.messageHandlers&&webkit.messageHandlers.gsgh;if(!H||location.hostname!=='github.com')return;"
    "const T=__T__,mk=(f,st)=>{const b=document.createElement('button');b.type='button';b.textContent=T;b.title=T;b.dataset.gsb=1;"
    "b.style.cssText='font:12px sans-serif;padding:1px 8px;border:1px solid #3d444d;border-radius:6px;background:#212830;color:#f0f6fc;cursor:pointer;'+st;"
    "b.onclick=e=>{e.preventDefault();e.stopPropagation();H.postMessage(JSON.stringify({open:f()}))};return b};"
    "let k=0;const run=()=>{clearTimeout(k);k=setTimeout(()=>{const p=location.pathname.split('/').filter(Boolean),L=window.__gsL||[],"
    "ok=p.length>1&&L.includes((p[0]+'/'+p[1]).toLowerCase()),B=document.getElementById('gs-blob');if(!ok){B&&B.remove();return}"
    "document.querySelectorAll('a[href^=\"/'+p[0]+'/'+p[1]+'/blob/\"]').forEach(a=>{"
    "if(a.closest('.markdown-body,[role=tree],[role=treeitem],nav')||!a.textContent.trim()||(a.nextElementSibling&&a.nextElementSibling.dataset.gsb))return;"
    "a.after(mk(()=>a.getAttribute('href'),'margin-left:8px;'))});"
    "if(p[2]==='blob'){if(!B){const b=mk(()=>location.pathname,'position:fixed;right:16px;bottom:16px;z-index:9999;');b.id='gs-blob';document.body.append(b)}}"
    "else B&&B.remove()},150)};window.__gsRun=run;new MutationObserver(run).observe(document,{childList:true,subtree:true});run()})()")
# Page « dépôts » d'un utilisateur : liens des dépôts + y a-t-il une page suivante ?
_GH_SCRAPE_JS = ("JSON.stringify({r:[...document.querySelectorAll('#user-repositories-list h3 a,[itemprop~=\"codeRepository\"]')]"
                 ".map(a=>a.getAttribute('href')),n:!!document.querySelector('a.next_page,a[rel=next]')})")
'''
patch(D, "\"document.addEventListener('keyup',e=>e.shiftKey&&s(),true)})()\")\n",
      "\"document.addEventListener('keyup',e=>e.shiftKey&&s(),true)})()\")\n" + JS)

patch(D, "        self._multi, self._captures = multi, []\n",
      "        self._multi, self._captures = multi, []\n"
      "        self._gh_pend = self._gh_sc = self._gh_e = None  # Deeper GitHub : dossier à ajouter après la redirection, lecture des dépôts en cours, champ\n"
      "        self._gh_repos = []\n")
patch(D, "        self._t_project = icon_toggle_button(\"deeper_project\")\n"
         "        for tgl in (self._t_side, self._t_ctx, self._t_files, self._t_project, self._t_back):",
      "        self._t_project = icon_toggle_button(\"deeper_project\")\n"
      "        self._t_repos = icon_toggle_button(\"deeper_repos\")\n"
      "        for tgl in (self._t_side, self._t_ctx, self._t_files, self._t_project, self._t_repos, self._t_back):")
patch(D, "(() if github else (self._t_project, self._t_files, self._btn_upload_files)):",
      "(() if github else (self._t_project, self._t_files, self._btn_upload_files, self._t_repos)):")
patch(D, "                 self._t_files, self._t_project, self._t_back):\n            bar.append(w)",
      "                 self._t_files, self._t_project, self._t_repos, self._t_back):\n            bar.append(w)")
patch(D, "        for tgl in (self._t_ctx, self._t_files, self._t_project):  # ouvrir",
      "        for tgl in (self._t_ctx, self._t_files, self._t_project, self._t_repos):  # ouvrir")
patch(D, "        self._t_project.connect(\"toggled\", self._fill_project_files)\n",
      "        self._t_project.connect(\"toggled\", self._fill_project_files)\n"
      "\n"
      "        # Deeper GitHub : mes dépôts (lus sur la page GitHub) ; un clic = repris en local puis ouvert comme projet\n"
      "        self._gh_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)\n"
      "        self._gh_list.connect(\"row-activated\", self._gh_row)\n"
      "        rep = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, vexpand=True)\n"
      "        rep.append(_navbar(_ib(\"view-refresh-symbolic\", t(\"widgets/deeper.py:gh:scan\"), self._gh_scan)))\n"
      "        rep.append(Gtk.ScrolledWindow(child=self._gh_list, min_content_height=60, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))\n"
      "        panes.append(_pane(rep, self._t_repos))\n")
patch(D, "            ucm.connect(\"script-message-received::gsdeeper\", self._on_selection)\n",
      "            ucm.connect(\"script-message-received::gsdeeper\", self._on_selection)\n"
      "            if github:\n"
      "                ucm.add_script(_WEBKIT.UserScript.new(_GH_JS.replace(\"__T__\", json.dumps(t(\"widgets/deeper.py:gh:edit\"))),\n"
      "                                                      _WEBKIT.UserContentInjectedFrames.TOP_FRAME,\n"
      "                                                      _WEBKIT.UserScriptInjectionTime.END, None, None))\n"
      "                ucm.register_script_message_handler(\"gsgh\", None)\n"
      "                ucm.connect(\"script-message-received::gsgh\", self._gh_msg)\n")
patch(D, "                wv.connect(\"decide-policy\", self._on_wv_policy)\n",
      "                wv.connect(\"decide-policy\", self._on_wv_policy)\n"
      "                if github:\n"
      "                    wv.connect(\"notify::uri\", self._gh_uri)\n"
      "                    wv.connect(\"load-changed\", self._gh_loaded)\n")

OLD_ENTRY = '''    def _gh_entry(self):
        """Deeper GitHub (à la place du menu des IA) : « utilisateur/dépôt » + Entrée = page d'upload de ce dépôt."""
        e = Gtk.Entry(placeholder_text=t("widgets/deeper.py:545:40"), width_chars=34)
        e.connect("activate", lambda w: self._wv and self._wv.load_uri(f"https://github.com/{w.get_text().strip().strip('/')}/upload"))
        return e
'''
NEW_ENTRY = '''    def _gh_entry(self):
        """Deeper GitHub (à la place du menu des IA) : « utilisateur/dépôt[/dossier] » (ou une URL GitHub collée) + Entrée."""
        e = self._gh_e = Gtk.Entry(placeholder_text=t("widgets/deeper.py:545:40"), width_chars=34)
        e.connect("activate", lambda w: self._gh_go(w.get_text()))
        return e

    def _gh_go(self, text):
        """Ouvre la page d'upload DIRECTEMENT dans le dossier saisi : « user/repo/dossier/sous-dossier », « user/repo@branche/dossier »
        ou une URL github.com (…/tree/<branche>/dossier). Sans branche, GitHub redirige /upload vers /upload/<branche> et _gh_uri ajoute le dossier."""
        s = re.sub(r"^(?:https?://)?(?:www\\.)?github\\.com/|^git@github\\.com:", "", text.strip()).strip("/")
        p = [x for x in s.split("/") if x]
        if len(p) < 2 or not self._wv:
            return
        u, (r, _, br) = p[0], p[1].removesuffix(".git").partition("@")
        rest = p[2:]
        if len(rest) > 1 and rest[0] in ("tree", "upload"):  # URL de page collée : branche, puis dossier
            br, rest = rest[1], rest[2:]
        folder = quote("/".join(rest))
        self._gh_pend = (u, r, folder) if folder and not br else None
        self._wv.load_uri(f"https://github.com/{u}/{r}/upload" + ("/" + "/".join(x for x in (br, folder) if x) if br else ""))

    def _gh_uri(self, wv, _p=None):
        """Dossier demandé sans branche : dès que GitHub redirige vers /upload/<branche>, on y ajoute le dossier."""
        uri = wv.get_uri() or ""
        if self._gh_pend:
            u, r, f = self._gh_pend
            if re.fullmatch(rf"https://github\\.com/{re.escape(u)}/{re.escape(r)}/upload/[^/?#]+/?", uri, re.I):
                self._gh_pend = None
                GLib.idle_add(wv.load_uri, uri.rstrip("/") + "/" + f)

    def _gh_loaded(self, wv, ev):
        """Fin de chargement : les boutons « Modifier » de la page sont remis à jour ; lecture de la liste des dépôts si elle est en cours."""
        if ev != _WEBKIT.LoadEvent.FINISHED:
            return
        self._gh_push(wv)
        if self._gh_sc and "tab=repositories" in (wv.get_uri() or ""):
            wv.evaluate_javascript(_GH_SCRAPE_JS, -1, None, None, None, self._gh_scraped)

    def _gh_locals(self):
        """Dépôts GitHub déjà repris en local : {« utilisateur/dépôt » en minuscules: dossier}, d'après le .git/config du projet ouvert
        et de chaque dossier de work_dir/projects."""
        root = get_projects_root(_STACK_HOST["app"].config.get("work_dir"))
        dirs = ([Path(self._project_root)] if self._project_root else []) + (sorted(root.iterdir()) if root.is_dir() else [])
        out = {}
        for d in dirs:
            try:
                for m in re.finditer(r"github\\.com[:/]+([^/\\s]+)/([^/\\s]+?)(?:\\.git)?\\s*$", (d / ".git" / "config").read_text(errors="ignore"), re.M):
                    out.setdefault(f"{m[1]}/{m[2]}".lower(), d)
            except OSError:
                pass
        return out

    def _gh_push(self, wv=None):
        """Donne à la page la liste des dépôts locaux (les boutons « Modifier » n'apparaissent que pour eux)."""
        wv = wv or self._wv
        if wv:
            wv.evaluate_javascript("window.__gsL=%s;window.__gsRun&&window.__gsRun()" % json.dumps(list(self._gh_locals())),
                                   -1, None, None, None, None)

    def _gh_msg(self, _ucm, value):
        """Bouton « Modifier » d'un fichier : ouvre le même fichier du dépôt local dans l'éditeur principal (le projet est
        rouvert si c'est un autre dépôt que le projet courant)."""
        m = re.match(r"/([^/]+)/([^/]+)/blob/(.+)", json.loads(value.to_string()).get("open", "").split("#")[0].split("?")[0])
        d = m and self._gh_locals().get(f"{m[1]}/{m[2]}".lower())
        if not d:
            return self._status.set_text(t("widgets/deeper.py:gh:nolocal"))
        segs = unquote(m[3]).split("/")  # branche (qui peut contenir « / ») puis chemin : 1er découpage dont le fichier existe
        f = next((d.joinpath(*segs[k:]) for k in range(1, len(segs)) if d.joinpath(*segs[k:]).is_file()), None)
        if f is None:
            return self._status.set_text(tf("widgets/deeper.py:gh:nofile", "/".join(segs[1:])))
        app = _STACK_HOST["app"]
        if not (app.project_root and Path(app.project_root).resolve() == d.resolve()):
            app._load_project(d)
        app._on_file_selected(f)

    def _gh_scan(self, *_):
        """Liste des dépôts : la session GitHub de l'onglet charge la page « dépôts » de l'utilisateur (celui saisi seul dans le champ,
        sinon le compte connecté), page après page ; _gh_scraped en lit les liens."""
        typed = self._gh_e.get_text().strip().strip("/") if self._gh_e else ""

        def _go(login):
            if not login:
                self._status.set_text(t("widgets/deeper.py:gh:login"))
                return self._wv.load_uri("https://github.com/login")
            self._gh_sc = {"u": login, "p": 1, "r": []}
            self._wv.load_uri(f"https://github.com/{login}?tab=repositories&page=1")

        def _login(wv, res):
            try:
                _go(wv.evaluate_javascript_finish(res).to_string())
            except Exception:
                _go("")
        if typed and "/" not in typed:
            _go(typed)
        elif self._wv:
            self._wv.evaluate_javascript("(document.querySelector('meta[name=user-login]')||{}).content||''", -1, None, None, None, _login)

    def _gh_scraped(self, wv, res):
        sc = self._gh_sc
        try:
            d = json.loads(wv.evaluate_javascript_finish(res).to_string())
        except Exception as e:
            self._gh_sc = None
            return self._status.set_text(str(e))
        new = [h for h in d["r"] if h and h not in sc["r"]]
        sc["r"] += new
        if d["n"] and new and sc["p"] < 30:
            sc["p"] += 1
            return wv.load_uri(f"https://github.com/{sc['u']}?tab=repositories&page={sc['p']}")
        self._gh_sc, self._gh_repos = None, sc["r"]
        self._gh_fill()
        self._status.set_text(tf("widgets/deeper.py:gh:found", len(sc["r"])))

    def _gh_fill(self):
        """Liste des dépôts : l'icône dit s'il est déjà en local."""
        loc = self._gh_locals()
        while (c := self._gh_list.get_first_child()) is not None:
            self._gh_list.remove(c)
        for h in self._gh_repos:
            p = h.strip("/").split("/")
            if len(p) < 2:
                continue
            row, box = Gtk.ListBoxRow(tooltip_text=f"https://github.com/{p[0]}/{p[1]}"), Gtk.Box(spacing=6)
            row._gh = (p[0], p[1])
            set_margins(box, 4)
            box.append(Gtk.Image.new_from_icon_name(resolve("gh_repo_local" if f"{p[0]}/{p[1]}".lower() in loc else "gh_repo_remote")[0]))
            box.append(Gtk.Label(label=f"{p[0]}/{p[1]}", xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END))
            row.set_child(box)
            self._gh_list.append(row)

    def _gh_row(self, _lb, row):
        """Clic sur un dépôt : repris en local s'il ne l'est pas (git clone dans work_dir/projects), puis ouvert comme projet."""
        u, r = row._gh
        app = _STACK_HOST["app"]
        d = self._gh_locals().get(f"{u}/{r}".lower())
        dst = d or get_projects_root(app.config.get("work_dir")) / r

        def _clone():
            if not d and dst.exists():
                raise RuntimeError(t("widgets/deeper.py:gh:exists"))
            if not d:
                dst.parent.mkdir(parents=True, exist_ok=True)
                p = subprocess.run(["git", "clone", "--depth", "1", f"https://github.com/{u}/{r}.git", str(dst)], capture_output=True,
                                   text=True, timeout=300, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
                if p.returncode:
                    raise RuntimeError((p.stderr or p.stdout).strip()[-300:])
            return dst

        def _done(path):
            if app._load_project(path):
                self._project_root = path
                self._fill_project_files()
                self._gh_fill()
                self._gh_push()
                app._show_toast(tf("widgets/deeper.py:gh:opened", r))
                w = _S["gh"]  # le projet est ouvert : la fenêtre GitHub se rétracte (retour à l'IDE) comme « Nouveau projet », si elle est encore devant
                if w is not None and getattr(app._main_stack.get_visible_child(), "_gy_stack_window", None) is w:
                    app._go_home()
        self._status.set_text(tf("widgets/deeper.py:gh:cloning", f"{u}/{r}"))
        run_async(_clone, _done, lambda e: self._status.set_text(str(e)))
'''
patch(D, OLD_ENTRY, NEW_ENTRY)

# Icônes (clés ACTION_ICONS, infobulles i18n)
patch("ui_icons.py", '    "deeper_use_context":',
      '    "deeper_repos":        ("view-list-symbolic", "ui_icons.py:deeper_repos"),\n'
      '    "gh_repo_local":       ("emblem-ok-symbolic", "ui_icons.py:gh_repo_local"),\n'
      '    "gh_repo_remote":      ("folder-download-symbolic", "ui_icons.py:gh_repo_remote"),\n'
      '    "deeper_use_context":')

FR = {
    "widgets/deeper.py:545:40": "utilisateur/dépôt/dossier — Entrée : page d'upload dans ce dossier",
    "widgets/deeper.py:gh:edit": "Modifier",
    "widgets/deeper.py:gh:nolocal": "Ce dépôt n'a pas encore été repris en local : ouvrez la liste de vos dépôts et cliquez dessus.",
    "widgets/deeper.py:gh:nofile": "Fichier introuvable dans le dépôt local : {0}",
    "widgets/deeper.py:gh:scan": "Actualiser la liste des dépôts (ceux de l'utilisateur saisi seul dans le champ, sinon du compte connecté)",
    "widgets/deeper.py:gh:login": "Connectez-vous à GitHub dans cette fenêtre, puis actualisez la liste des dépôts.",
    "widgets/deeper.py:gh:found": "{0} dépôt(s) trouvé(s)",
    "widgets/deeper.py:gh:cloning": "Clonage de « {0} »…",
    "widgets/deeper.py:gh:opened": "Dépôt « {0} » ouvert comme projet",
    "widgets/deeper.py:gh:exists": "Un dossier du même nom existe déjà dans les projets et n'est pas ce dépôt.",
    "ui_icons.py:deeper_repos": "Mes dépôts GitHub : afficher / masquer la liste (un clic = repris en local et ouvert comme projet)",
    "ui_icons.py:gh_repo_local": "Déjà repris en local",
    "ui_icons.py:gh_repo_remote": "Pas encore en local : un clic le clone",
}
EN = {
    "widgets/deeper.py:545:40": "user/repo/folder — Enter: upload page in that folder",
    "widgets/deeper.py:gh:edit": "Edit",
    "widgets/deeper.py:gh:nolocal": "This repository has not been cloned yet: open your repository list and click it.",
    "widgets/deeper.py:gh:nofile": "File not found in the local repository: {0}",
    "widgets/deeper.py:gh:scan": "Refresh the repository list (the user typed alone in the field, otherwise the signed-in account)",
    "widgets/deeper.py:gh:login": "Sign in to GitHub in this window, then refresh the repository list.",
    "widgets/deeper.py:gh:found": "{0} repository(ies) found",
    "widgets/deeper.py:gh:cloning": "Cloning “{0}”…",
    "widgets/deeper.py:gh:opened": "Repository “{0}” opened as project",
    "widgets/deeper.py:gh:exists": "A folder with the same name already exists in the projects and is not this repository.",
    "ui_icons.py:deeper_repos": "My GitHub repositories: show / hide the list (one click = cloned and opened as a project)",
    "ui_icons.py:gh_repo_local": "Already cloned locally",
    "ui_icons.py:gh_repo_remote": "Not local yet: one click clones it",
}
for lang, new in (("fr", FR), ("en", EN)):
    p = R / "i18n_defaults" / f"{lang}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    if all(d.get(k) == v for k, v in new.items()):
        continue
    d.update(new)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
