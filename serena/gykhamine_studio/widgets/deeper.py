"""Deeper — passerelle vers les interfaces web des IA (dépendance partagée).

Partout où l'app propose une édition par IA, un bouton Deeper peut être posé à côté de la
saisie : il garde le contexte de l'endroit où il a été cliqué et ouvre l'IA choisie
(WEB_AI_LINKS, config.py) dans un WebView (session persistante, identité Firefox via
navigation_identity). Bascules de la barre : contexte (liste repliable, un clic copie
l'élément) ; ramener (tant qu'active, toute sélection/copie de texte dans la fenêtre
demande confirmation puis renvoie le texte à l'éditeur d'origine, comme une réponse IA).

Contrat (UNE ligne, rien d'autre à écrire) : zone_de_saisie.append(deeper_button(contexte,
ramener, ai_engine)). Dans un _ChatView : chat.set_deeper(contexte, ramener, ai_engine).
Mode multi (deeper_button(..., multi=True)) : chaque sélection/copie confirmée s'accumule
dans une liste au lieu de partir immédiatement ; le bouton Envoyer appelle ramener(liste) une
seule fois, dans l'ordre des captures (ex. BlockEditorView._on_deeper_multi_back).

Destination du « ramener » (§correctif, demande dictée) : deeper_button/_ChatView.set_deeper
posent single_target=True par défaut — un dialogue de modification/explication IA (le seul
type d'appelant de set_deeper) n'a qu'UNE destination possible : lui-même, quel que soit le
nombre d'éléments dans son contexte (ex. AIModificationDialog envoie bloc + fichier entier
comme DEUX éléments de CONTEXTE pour l'IA, mais « ramener » doit toujours revenir directement
au dialogue, jamais proposer un choix entre les deux). Avec single_target=True, `_bring()`
saute la boîte de dialogue « Ramener vers… » (_bring_with_target) et appelle toujours
directement on_bring_back, qui replace lui-même la vue exacte (ex. AIModificationDialog.
_on_deeper_back rebascule sur l'onglet « Proposition IA »). Seul l'éditeur de blocs
(BlockEditorView._open_deeper_multi, qui appelle open_deeper() directement, pas via
_ChatView) garde single_target=False : plusieurs blocs Ctrl+cliqués sont de VRAIES
destinations distinctes, la boîte de dialogue de routage doit y rester. Par ailleurs, la clé
d'onglet (_key_of) intègre désormais l'identité de la fenêtre appelante (id(parent)) quand
single_target=True : deux dialogues de modification IA distincts portant sur un bloc de même
nom (deux fichiers différents, par ex.) ne partagent plus le même onglet Deeper — sans cela,
rouvrir Deeper depuis le second dialogue réattribuait l'onglet et son « ramener » au premier,
qui ne repartait alors plus vers son propre dialogue.

Session IA persistante : open_deeper() ouvre TOUJOURS le même onglet (_AI_SESSION_KEY), quelle
que soit la source (fichier, bloc, dialogue). Changer de contexte appelle inject_context() sur
l'onglet existant : la conversation web, l'historique et la WebView restent intacts — seuls le
panneau de contexte, les callbacks « ramener » et le titre de l'onglet sont mis à jour. « Retour
à la source » (_go_to_source) fait quitter le plein écran au navigateur.

Cycle de vie lié à la source : chaque onglet connaît la fenêtre qui l'a ouvert (bind_owner) ;
si elle se ferme, l'onglet se ferme avec elle (DeeperTab._orphan, DeeperDialog.close_tab).
Rouvrir le même sujet depuis une fenêtre encore ouverte rattache seulement (rebind) le
nouveau propriétaire, sans fermer l'onglet.

Mode projet dissous (21/09/2026) : plus de ZIP/mise à jour ni d'éditeur de blocs intégré dans
l'onglet — fichiers, envois et mises à jour passent par le File Panel et l'éditeur de blocs, et
l'IA web a son propre bouton « joindre ». Seul Deeper GitHub garde une vraie fenêtre à part
(DeeperDialog, upload seulement) avec son propre arbre du projet (fichiers à mettre en attente
d'envoi + actualiser — pas d'édition ni de zip/copie depuis cet arbre).

Deeper Mail (open_deeper_mail, bouton de la barre du navigateur) : même principe, autre fenêtre à part — la page de la boîte mail
seule. Un menu propose les boîtes (config.WEB_MAIL_LINKS) + un champ « autre webmail » ; on se connecte UNE fois (session web
persistante partagée) et la dernière page est reprise à la réouverture (reprise_session, clé « deeper_mail »).
"""
from __future__ import annotations
from ..erreurs import journaliser_erreur, signaler_erreur
from ..popover_borne import borner_popover
from ..i18n import t, tf

import weakref
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, Adw
import base64, json, mimetypes, os, pwd, re, subprocess
from pathlib import Path
from urllib.parse import quote, unquote

from ..async_utils import run_async
from ..net_dualstack import http_url
from ..config import set_margins, enable_window_controls, WEB_AI_LINKS, WEB_SEARCH_LINKS, get_graphical_session_user, global_log, _STACK_HOST, get_projects_root
from ..navigation_identity import apply_firefox_identity
from ..reprise_session import reprise_site, derniere_page
from ..ui_icons import icon_button, icon_toggle_button, resolve
from .responsive import RigidPane, free_paned
from .embedded_browser import _WEBKIT, _get_persistent_session, _get_tor_session, make_tor_toggle_widgets
from .. import profils_navigateur as _profils   # profils de connexion partagés avec le navigateur
from .profils_navigateur_ui import build_profiles_menu_button
from .mic_context_button import MicContextButton
from .deeper_extras import DeeperExtrasMixin, LabelPrompt  # LabelPrompt réexporté (ai_engine/chat_view.py)
from .flowbox_borne import borner_flowbox

# ── Droits utilisateur réels (l'app tourne en root) ─────────────────────────

def _real_uid_gid() -> tuple[int | None, int | None]:
    """UID/GID de l'utilisateur graphique réel (SUDO_USER / loginctl)."""
    uid, _ = get_graphical_session_user()
    if uid is None:
        return None, None
    try:
        pw = pwd.getpwuid(uid)
        return pw.pw_uid, pw.pw_gid
    except Exception:
        return uid, None

def _as_user(fn):
    """Exécute fn() avec les droits de l'utilisateur réel, puis restaure root.
    À appeler depuis un thread (run_async) — jamais depuis le thread GTK."""
    uid, gid = _real_uid_gid()
    if uid is None:
        return fn()
    try:
        if gid is not None:
            os.setegid(gid)
        os.seteuid(uid)
        return fn()
    finally:
        os.seteuid(0)
        if gid is not None:
            os.setegid(0)

# ── Corbeille session : fichiers temporaires à supprimer en fin de session ───
# Registre persistant pour nettoyer les restes d'un crash de la session précédente.

def _trash_registry() -> Path:
    """<dossier de travail>/temp/deeper_tmp.json (registre des fichiers temporaires de Deeper)."""
    from ..config import work_subdir
    return work_subdir("temp") / "deeper_tmp.json"

def _trash_unregister(path: str) -> None:
    """Retire un chemin du registre et supprime le fichier s'il existe encore."""
    try:
        p = Path(path)
        if p.exists():
            p.unlink(missing_ok=True)
        if _trash_registry().exists():
            try:
                entries = [e for e in json.loads(_trash_registry().read_text(encoding="utf-8")) if e != path]
                _trash_registry().write_text(json.dumps(entries), encoding="utf-8")
            except Exception:
                signaler_erreur()
    except Exception:
        signaler_erreur()

def _trash_purge_orphans() -> None:
    """Supprime les fichiers temporaires laissés par une session précédente (crash).
    À appeler à l'ouverture de DeeperDialog."""
    try:
        if not _trash_registry().exists():
            return
        entries = json.loads(_trash_registry().read_text(encoding="utf-8"))
        for path in list(entries):
            try:
                Path(path).unlink(missing_ok=True)
            except Exception:
                signaler_erreur()
        _trash_registry().write_text(json.dumps([]), encoding="utf-8")
    except Exception:
        signaler_erreur()

# Injecté dans toutes les frames : envoie le texte sélectionné (souris ou Maj+flèches) ;
# c'est Python qui décide (bascule « ramener ») s'il faut réagir.
_SEL_JS = (
    "(()=>{const H=window.webkit&&webkit.messageHandlers&&webkit.messageHandlers.gsdeeper;if(!H)return;let l='';"
    "const s=()=>{const t=String(getSelection()).trim();if(!t){l='';return}if(t!==l){l=t;H.postMessage(t)}};"
    "document.addEventListener('mouseup',()=>setTimeout(s,50),true);"
    "document.addEventListener('keyup',e=>e.shiftKey&&s(),true)})()")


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


_S = {"win": None, "gh": None, "mail": None, "last": None}  # l'unique fenêtre Deeper (+ GitHub, + Mail) ; dernière IA web choisie (les nouveaux onglets s'y ouvrent)

# Clé unique de la session IA persistante (un seul onglet pour tous les contextes).
# Changer de contexte (fichier, bloc) injecte le nouveau contexte dans cet onglet
# au lieu d'en créer un nouveau — la conversation web reste intacte entre les contextes.
_AI_SESSION_KEY = ("__ai_session__",)


# Collage direct de TEXTE dans la page de l'IA (Ctrl+V simulé) — pendant du _INJECT_JS ci-dessous mais pour du texte
# brut (contexte, code d'un fichier du projet) plutôt que des fichiers.
_INJECT_TEXT_JS = """(text)=>{try{const dt=new DataTransfer();dt.setData('text/plain',text);
const a=document.activeElement,ok=e=>e&&(e.isContentEditable||/^(TEXTAREA|INPUT)$/.test(e.tagName)),
ed=ok(a)?a:document.querySelector('textarea,[contenteditable="true"]');if(ed)ed.focus();const T=ed||document.body;
T.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));
return'ok'}catch(e){return'err '+e}}"""


# Envoi de fichiers DANS la page de l'IA (Ctrl+V ou glisser-déposer simulés) : pour les IA sans bouton « joindre »
# ou dont le bouton ouvre plusieurs dialogues. items = [[nom, type MIME, contenu base64]].
_INJECT_JS = """(items,mode)=>{try{const dt=new DataTransfer();for(const [n,t,b] of items){const s=atob(b),u=new Uint8Array(s.length);
for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);dt.items.add(new File([u],n,{type:t}))}
const a=document.activeElement,ok=e=>e&&(e.isContentEditable||/^(TEXTAREA|INPUT)$/.test(e.tagName)),
ed=ok(a)?a:document.querySelector('textarea,[contenteditable="true"]');if(ed)ed.focus();const T=ed||document.body;
if(mode==='paste')T.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));
else for(const n of['dragenter','dragover','drop'])T.dispatchEvent(new DragEvent(n,{dataTransfer:dt,bubbles:true,cancelable:true}));
return'ok '+dt.files.length}catch(e){return'err '+e}}"""


def _ib(icon, tip, cb):
    """Petit bouton icône du panneau gauche — même style que la barre du File Panel (plat, nav-icon-btn)."""
    b = Gtk.Button(icon_name=icon, tooltip_text=tip, css_classes=["flat", "nav-icon-btn"])
    b.connect("clicked", cb)
    return b


def _navbar(*btns):
    """Barre de boutons du panneau gauche : FlowBox comme celle du File Panel (tous les boutons restent visibles)."""
    fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=False, row_spacing=2, column_spacing=2,
                     min_children_per_line=1, max_children_per_line=7)
    fb.set_overflow(Gtk.Overflow.HIDDEN)
    set_margins(fb, 4)
    for b in btns:
        fb.insert(b, -1)
    return borner_flowbox(fb, 7)


def _hl(t):
    """Une bascule active se voit : fond bleu (indicateur de mode, ex. « ramener »)."""
    (t.add_css_class if t.get_active() else t.remove_css_class)("suggested-action")


def _key_of(items, project_root, owner_id=None):
    """Sujet d'un onglet : le projet (Mode Projet) ou, sinon, l'ensemble des libellés du contexte.
    owner_id (id() de la fenêtre appelante, posé seulement quand single_target=True — voir
    open_deeper) distingue deux dialogues à destination unique portant sur un contexte aux
    libellés identiques (même nom de bloc dans deux fichiers différents, par ex.), qui sinon
    partageraient à tort le même onglet Deeper."""
    if project_root:
        return ("projet", str(project_root))
    base = ("contexte", tuple(l for l, _ in items))
    return base + (owner_id,) if owner_id is not None else base


# Zones du panneau de contexte : un type de contexte = sa propre zone (titre + cadre), dans cet ordre.
_CTX_KINDS = ("code", "files", "project", "logs", "roles", "dictation", "other")



def _ctx_kind(label):
    """Type d'un élément de contexte, déduit de son libellé (les appelants gardent le contrat (libellé, texte))."""
    core = re.sub(r"^[\W_]+", "", label).lower()  # retire l'emoji / le glyphe de tête
    if core.startswith("transcription"):
        return "dictation"
    if core.startswith("logs"):
        return "logs"
    if core.startswith(("rôle", "role")):
        return "roles"
    if core.startswith(t("ui3.dos").lower()):
        return "project"
    if core.startswith(("fichier", "file")):
        return "files"
    if core.startswith(("bloc ", "code ")) or re.search(r"\(\w+\)\s*$", core):
        return "code"
    if "/" in core or re.search(r"\.\w{1,5}$", core):  # chemin de fichier (Mode Projet)
        return "files"
    return "other"


def _ctx_zone(kind, rows, count):
    """Une zone : bandeau (icône + titre + nombre d'éléments) au-dessus de ses lignes, dans un cadre carré."""
    head = Gtk.Box(spacing=6, css_classes=["deeper-ctx-zone-head"])
    head.append(Gtk.Image.new_from_icon_name(resolve(f"deeper_zone_{kind}")[0]))
    head.append(Gtk.Label(label=f"{t(f'deeper.ctx.zone.{kind}')} ({count})", xalign=0, hexpand=True,
                          css_classes=["heading"]))
    zone = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["deeper-ctx-zone"])
    zone.append(head)
    set_margins(rows, 6)
    zone.append(rows)
    return zone


def _panel(child, shown=False, toggle=None):
    """Panneau repliable ; lié à une bascule si `toggle` est donné."""
    rv = Gtk.Revealer(child=child, reveal_child=shown, transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN)
    if toggle is not None:
        toggle.connect("toggled", lambda t: rv.set_reveal_child(t.get_active()))
    return rv


def _pane(child, toggle):
    """Section du panneau gauche : défile seule, disparaît avec sa bascule."""
    sw = Gtk.ScrolledWindow(child=child, hscrollbar_policy=Gtk.PolicyType.NEVER, overlay_scrolling=False,
                            visible=toggle.get_active())
    toggle.connect("toggled", lambda t: sw.set_visible(t.get_active()))
    return sw


def _init_pos(paned, frac):
    """Position de départ en fraction de la taille, posée une seule fois dès que le Paned est alloué ; libre ensuite."""
    def _tick(w, _clock):
        size = w.get_height() if w.get_orientation() == Gtk.Orientation.VERTICAL else w.get_width()
        if size > 0:
            w.set_position(int(size * frac))
        return size <= 0
    paned.add_tick_callback(_tick)


def _vpaned(panes):
    """Sections empilées par des Gtk.Paned imbriqués (poignées déplaçables) ; une section masquée rend sa place."""
    if len(panes) == 1:
        return panes[0]
    p = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL, start_child=panes[0], end_child=_vpaned(panes[1:]),
                  vexpand=True, wide_handle=True)
    free_paned(p)
    _init_pos(p, 1 / len(panes))
    for c in (p.get_start_child(), p.get_end_child()):  # plus aucune section visible dedans : le Paned s'efface aussi
        c.connect("notify::visible", lambda *_: p.set_visible(p.get_start_child().get_visible() or p.get_end_child().get_visible()))
    return p


def _show_window(win):
    """Affiche la fenêtre Deeper : sa page du stack si elle y est routée (jamais de present() sur la fenêtre native
    vidée, ce qui rouvrait une fenêtre vide), sinon la fenêtre native (repli)."""
    from ..config import bring_stack_dialog_to_front
    if not bring_stack_dialog_to_front(win):
        win.set_visible(True)
        if getattr(win, "_gy_stack_slot", None) is None:
            win.present()


class DeeperTab(DeeperExtrasMixin, Gtk.Box):
    """Un onglet Deeper = un SUJET (contexte) : sa barre d'outils, son panneau gauche et son WebView (la conversation
    web est gardée tant que l'onglet existe). Tout est affiché par défaut : les éléments non pertinents sont grisés."""

    def _on_profil_change(self, _slug):
        """Profil de connexion changé : la page de cet onglet est recréée dans la session du nouveau profil (même adresse). En mode Tor : rien."""
        if self._deeper_swap_tor_cb and not self._btn_deeper_tor.get_active():
            self._deeper_swap_tor_cb(False)

    def __init__(self, context=(), on_bring_back=None, ai_engine=None, multi=False,
                 project_root=None, get_project_files=None, on_download_project=None, on_open_file=None,
                 github=False, single_target=False, key_override=None, mail=False):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._github = github  # Deeper GitHub : clone épuré, seule connexion = github.com, uniquement l'upload de fichiers
        self._mail = mail  # Deeper Mail : clone épuré, une boîte mail au choix (menu), connexion faite une fois, session gardée
        project_root = project_root() if callable(project_root) else project_root  # Mode Projet : dossier de destination courant
        self._on_open_file = on_open_file  # (repli, non utilisé par l'arbre Deeper GitHub actuel — gardé pour compatibilité d'appel)
        self.set_hexpand(True)
        self.set_vexpand(True)
        self._ctx_src, self._on_back, self._ai, self._pending, self._own = context, on_bring_back, ai_engine, None, False
        self._multi, self._captures = multi, []
        self._gh_pend = self._gh_sc = self._gh_e = None  # Deeper GitHub : dossier à ajouter après la redirection, lecture des dépôts en cours, champ
        self._gh_repos = []
        self._x_init()  # outils de deeper_extras.py
        # single_target=True (dialogue de modification/explication IA) : « ramener » revient
        # toujours directement au dialogue (via on_bring_back), jamais de choix de destination
        # à proposer — voir _bring() et le contrat en tête de fichier.
        self._single_target = single_target
        self._project_root = project_root
        self._get_project_files = get_project_files
        self._on_download = on_download_project
        self._files_to_share = []  # Fichiers en cours de partage
        self._hids, self._page, self._owner, self._win = [], None, None, None  # écouteurs, page Adw, éditeur d'origine, fenêtre Deeper
        items = self._items()
        self._key = key_override if key_override is not None else _key_of(items, project_root)
        self.title = tf("widgets/deeper.py:311:23", Path(project_root).name) if project_root else \
            (items[0][0] if items else "Deeper") + (f" +{len(items) - 1}" if len(items) > 1 else "")
        if github:
            self._key, self.title = ("github",), "GitHub"
        if mail:
            self._key, self.title = ("mail",), "Mail"

        # ── Barre d'outils : montée dans l'en-tête de la fenêtre (avec Réduire / Fermer) ──
        bar = self._bar = Gtk.Box(spacing=6)
        self._t_side = icon_toggle_button("deeper_sidebar")
        self._t_ctx = icon_toggle_button("deeper_context")
        self._t_files = icon_toggle_button("deeper_files")
        self._t_back = icon_toggle_button("deeper_back")
        self._t_project = icon_toggle_button("deeper_project")
        self._t_repos = icon_toggle_button("deeper_repos")
        for tgl in (self._t_side, self._t_ctx, self._t_files, self._t_project, self._t_repos, self._t_back):
            tgl.set_active(tgl is not self._t_back and (github or tgl in (self._t_side, self._t_ctx)))  # contexte affiché ; « ramener » et fichiers : au choix
            tgl.connect("toggled", _hl)
            _hl(tgl)
        self._t_back.connect("toggled", lambda *_: self._refresh_ind())

        # Indicateurs visibles (aussi repris sur l'onglet) : mode ramener, captures et fichiers en attente
        self._chip_back = Gtk.Label(label=t("widgets/deeper.py:332:43"), css_classes=["deeper-chip", "deeper-chip-on"], visible=False,
                                    tooltip_text=t("widgets/deeper.py:333:50"))
        self._chip_cap = Gtk.Label(css_classes=["deeper-chip"], visible=False, tooltip_text=t("widgets/deeper.py:334:93"))
        self._chip_files = Gtk.Label(css_classes=["deeper-chip"], visible=False, tooltip_text=t("widgets/deeper.py:335:95"))

        self._btn_send = Gtk.Button(icon_name="mail-send-symbolic", tooltip_text=t("widgets/deeper.py:337:82"), sensitive=False)
        self._btn_send.connect("clicked", self._send_captures)
        self._btn_upload_files = Gtk.Button(icon_name="go-up-symbolic", sensitive=False,
                                            tooltip_text=t("widgets/deeper.py:348:58"))
        self._btn_upload_files.connect("clicked", self._share_files)
        self._btn_to_source = Gtk.Button(icon_name="go-previous-symbolic", sensitive=False,
                                         tooltip_text=t("widgets/deeper.py:351:55"))
        self._btn_to_source.connect("clicked", self._go_to_source)
        self._status = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END, css_classes=["dim-label"])

        for w in (() if github else (self._t_project, self._t_files, self._btn_upload_files, self._t_repos)):
            w.set_visible(False)  # (22/09/2026, ordre explicite) : Deeper standard = contexte + ramener SEULEMENT ;
            # fichiers et envois = File Panel, éditeur de blocs, « joindre » de l'IA
        self._btn_search_menu = self._search_menu()
        self._btn_mic_ctx = self._mic_context_button()
        for w in (self._ai_menu(), self._btn_search_menu, self._btn_mic_ctx, self._btn_to_source, self._t_side, self._t_ctx,
                 self._t_files, self._t_project, self._t_repos, self._t_back):
            bar.append(w)
        # Indicateurs d'onglet : un séparateur entre chacun pour les distinguer visuellement
        chips = [self._chip_back, self._chip_cap, self._chip_files]
        for i, chip in enumerate(chips):
            if i:
                bar.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
            bar.append(chip)
        self._deeper_tor_error = Gtk.Label(label="", visible=False, wrap=True, xalign=0,
                                           css_classes=["dim-label"], ellipsize=Pango.EllipsizeMode.END)
        self._deeper_swap_tor_cb = None  # sera assigné après _swap_deeper_tor
        self._btn_deeper_tor, self._deeper_tor_badge, self._update_deeper_tor_visual = make_tor_toggle_widgets(
            swap_cb=lambda tor: self._deeper_swap_tor_cb(tor) if self._deeper_swap_tor_cb else None,
            error_cb=lambda msg: (
                self._deeper_tor_error.set_text(msg),
                self._deeper_tor_error.set_visible(True),
            ),
        )
        self._btn_profils = build_profiles_menu_button()   # profil de connexion (comptes Google…) : même choix que dans le navigateur
        _profils.abonner(self._on_profil_change)
        for w in (self._btn_send, self._btn_upload_files,
                  self._deeper_tor_badge, self._deeper_tor_error, self._btn_profils, self._btn_deeper_tor, self._status):
            bar.append(w)

        # Écran coupé en deux : options (10 % au départ, masquable) | interface (le reste) — poignée déplaçable
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, vexpand=True)
        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main.set_hexpand(True)
        main.set_vexpand(True)
        split = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, start_child=RigidPane(side), end_child=main,
                          vexpand=True, wide_handle=True)
        free_paned(split)
        _init_pos(split, 0.10)
        self._t_side.connect("toggled", lambda tgl: split.get_start_child().set_visible(tgl.get_active()))
        for tgl in (self._t_ctx, self._t_files, self._t_project, self._t_repos):  # ouvrir une section rouvre le panneau masqué
            tgl.connect("toggled", lambda tgl: tgl.get_active() and self._t_side.set_active(True))
        self.append(split)

        # Contexte gardé : un clic copie « libellé + code » dans le presse-papiers
        self._ctx_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)  # espace net entre zones
        set_margins(self._ctx_box, 8)
        self._fill_ctx()
        # Barre bas du panneau contexte : bouton "tout fermer" coin droit
        ctx_footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        set_margins(ctx_footer, 4)
        btn_close_all_ctx = Gtk.Button(icon_name="edit-clear-all-symbolic",
                                       tooltip_text=t("widgets/deeper.py:327:53"),
                                       css_classes=["flat", "nav-icon-btn"],
                                       halign=Gtk.Align.END, hexpand=True)
        btn_close_all_ctx.connect("clicked", self._close_all_contexts)
        ctx_footer.append(btn_close_all_ctx)
        ctx_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        ctx_wrap.append(self._ctx_box)
        ctx_wrap.append(Gtk.Separator())
        ctx_wrap.append(self._extras_bar())
        ctx_wrap.append(ctx_footer)
        panes = [_pane(ctx_wrap, self._t_ctx)]

        # Fichiers RÉELS du projet (bascule dossier) : même arbre et même apparence que le File Panel
        self._hover = None
        self._tree_store = Gtk.TreeStore(str, str, bool)  # nom, chemin complet, dossier ?
        tv = self._tree_view = Gtk.TreeView(model=self._tree_store, headers_visible=False, css_classes=["file-tree-view"],
                                            enable_grid_lines=Gtk.TreeViewGridLines.HORIZONTAL)
        tv.get_selection().set_mode(Gtk.SelectionMode.MULTIPLE)
        rend = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
        col = Gtk.TreeViewColumn(t("widgets/deeper.py:r:425:33"), rend, text=0)
        col.set_sizing(Gtk.TreeViewColumnSizing.GROW_ONLY)
        col.set_max_width(320)
        col.set_cell_data_func(rend, self._tree_cell)
        tv.append_column(col)
        # infobulle (chemin complet) posée au survol de chaque ligne par _tree_set_hover : lue par le mécanisme d'infobulles de l'application
        tv.connect("row-activated", self._tree_open)
        mc = Gtk.EventControllerMotion()
        mc.connect("motion", self._tree_motion)
        mc.connect("leave", lambda *_: self._tree_set_hover(None))
        tv.add_controller(mc)
        # Glisser-déposer : une ligne (ou la sélection) de l'arbre se dépose dans la zone d'envoi ; un dossier part avec son contenu
        drag = Gtk.DragSource(actions=Gdk.DragAction.COPY)
        drag.connect("prepare", self._tree_drag_prepare)
        tv.add_controller(drag)
        proj = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, vexpand=True)
        proj.append(_navbar(
            _ib("go-up-symbolic", t("widgets/deeper.py:r:438:34"), self._tree_queue),
            _ib("view-refresh-symbolic", t("ui3.017"), lambda *_: self._fill_project_files())))
        proj.append(Gtk.ScrolledWindow(child=tv, min_content_height=60, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER,
                                       overlay_scrolling=False))
        if not project_root:
            proj.append(Gtk.Label(label=t("widgets/deeper.py:429:41"), css_classes=["dim-label"]))
        panes.append(_pane(proj, self._t_project))
        self._t_project.connect("toggled", self._fill_project_files)

        # Deeper GitHub : mes dépôts (lus sur la page GitHub) ; un clic = repris en local puis ouvert comme projet
        self._gh_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self._gh_list.connect("row-activated", self._gh_row)
        rep = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, vexpand=True)
        rep.append(_navbar(_ib("view-refresh-symbolic", t("widgets/deeper.py:gh:scan"), self._gh_scan)))
        rep.append(Gtk.ScrolledWindow(child=self._gh_list, min_content_height=60, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        panes.append(_pane(rep, self._t_repos))

        # Confirmation « ramener » (apparaît à chaque sélection tant que la bascule est active)
        conf = Gtk.Box(spacing=6)
        set_margins(conf, 8)
        self._conf_lbl = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        yes = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"], tooltip_text=t("widgets/deeper.py:437:105"))
        no = Gtk.Button(icon_name="window-close-symbolic", tooltip_text=t("widgets/deeper.py:438:73"))
        yes.connect("clicked", self._bring)
        no.connect("clicked", lambda *_: (setattr(self, "_pending", None), self._conf.set_reveal_child(False)))
        for w in (self._conf_lbl, yes, no):
            conf.append(w)
        self._conf = _panel(conf)
        main.append(self._conf)

        # ── Fichiers à envoyer : dépôt, liste, barre d'actions (même style que le File Panel) ──
        files_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, vexpand=True)
        set_margins(files_panel, 4)
        drop_target = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop_target.connect("drop", self._on_files_dropped)
        drop_box = Gtk.Box(halign=Gtk.Align.FILL, css_classes=["card"])
        drop_box.append(Gtk.Label(label=t("widgets/deeper.py:452:41"), wrap=True, hexpand=True, css_classes=["dim-label"]))
        files_panel.add_controller(drop_target)  # toute la zone (carte + liste) reçoit : fichiers du gestionnaire ou de l'arbre du projet
        set_margins(drop_box, 6)
        files_panel.append(drop_box)
        self._files_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        files_panel.append(Gtk.ScrolledWindow(child=self._files_list, vexpand=True, min_content_height=40,
                                              hscrollbar_policy=Gtk.PolicyType.NEVER, overlay_scrolling=False))
        self._lbl_files_count = Gtk.Label(xalign=0, css_classes=["dim-label"], ellipsize=Pango.EllipsizeMode.END)
        files_panel.append(self._lbl_files_count)
        files_panel.append(_navbar(
            _ib("document-open-symbolic", t("ui3.018"), self._browse_files),
            _ib("edit-paste-symbolic", t("widgets/deeper.py:r:477:39"), lambda *_: self._inject("paste")),
            _ib("document-send-symbolic", t("widgets/deeper.py:r:478:42"), lambda *_: self._inject("drop")),
            _ib("edit-clear-all-symbolic", t("widgets/deeper.py:r:479:43"), self._clear_files)))
        self._files_revealer = _pane(files_panel, self._t_files)
        panes.append(self._files_revealer)
        side.append(_vpaned(panes))

        # Côté droit : simple conteneur pour le WebView
        web_page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        main.append(web_page)

        self._wv = None
        self._deeper_ucm = None  # gardé pour recréer la WebView lors du swap Tor
        if _WEBKIT is None:
            web_page.append(Gtk.Label(label=t("widgets/deeper.py:481:45"), vexpand=True))
        else:
            ucm = self._deeper_ucm = _WEBKIT.UserContentManager()
            ucm.add_script(_WEBKIT.UserScript.new(_SEL_JS, _WEBKIT.UserContentInjectedFrames.ALL_FRAMES,
                                                  _WEBKIT.UserScriptInjectionTime.END, None, None))
            ucm.register_script_message_handler("gsdeeper", None)
            ucm.connect("script-message-received::gsdeeper", self._on_selection)
            if github:
                ucm.add_script(_WEBKIT.UserScript.new(_GH_JS.replace("__T__", json.dumps(t("widgets/deeper.py:gh:edit"))),
                                                      _WEBKIT.UserContentInjectedFrames.TOP_FRAME,
                                                      _WEBKIT.UserScriptInjectionTime.END, None, None))
                ucm.register_script_message_handler("gsgh", None)
                ucm.connect("script-message-received::gsgh", self._gh_msg)

            def _make_deeper_wv(sess):
                kw = {"network_session": sess} if sess else {}
                try:
                    wv = _WEBKIT.WebView(user_content_manager=self._deeper_ucm, **kw)
                except Exception:
                    wv = _WEBKIT.WebView(user_content_manager=self._deeper_ucm)
                apply_firefox_identity(wv, _WEBKIT, "deeper_mail" if mail else "deeper")   # Mail : sa propre « dernière page » (la boîte où l'on était)
                try:   # téléchargements d'un onglet IA : sans câblage de la session, aucune boîte « Enregistrer »
                    from .embedded_browser_downloads import cabler_session
                    cabler_session(wv.get_network_session())
                except Exception:
                    journaliser_erreur()
                wv.connect("run-file-chooser", self._on_file_chooser)
                wv.connect("create", self._on_wv_create)
                wv.connect("decide-policy", self._on_wv_policy)
                if github:
                    wv.connect("notify::uri", self._gh_uri)
                    wv.connect("load-changed", self._gh_loaded)
                wv.set_hexpand(True)
                wv.set_vexpand(True)
                return wv

            def _swap_deeper_tor(tor):
                url = self._wv.get_uri() if self._wv else None
                new_sess = _get_tor_session() if tor else _get_persistent_session()
                new_wv = _make_deeper_wv(new_sess)
                web_page.append(new_wv)
                if self._wv:
                    web_page.remove(self._wv)
                self._wv = new_wv
                if url:
                    new_wv.load_uri(url)

            self._deeper_swap_tor_cb = _swap_deeper_tor
            self._wv = _make_deeper_wv(_get_persistent_session())
            web_page.append(self._wv)
            if github:
                self._wv.load_uri(reprise_site("https://github.com"))   # GitHub : la dernière page où l'on était, déjà connecté
            elif mail:
                self._mail_restore()   # Mail : la dernière boîte utilisée, à sa dernière page, déjà connectée
            elif _S["last"]:  # nouvel onglet : la dernière IA choisie, à sa dernière page
                self._wv.load_uri(reprise_site(_S["last"]))

        if github or mail:  # épuré : ni contexte, ni ramener, ni captures, ni moteurs de recherche, ni dictée
            for w in (self._t_ctx, self._t_back, self._chip_back, self._chip_cap, self._btn_send, self._btn_search_menu,
                     self._btn_mic_ctx):
                w.set_visible(False)
            self._t_ctx.set_active(False)
        if mail:  # Deeper Mail : la page seule, sans panneau gauche (ni contexte, ni dépôts)
            self._t_side.set_visible(False)
            self._t_side.set_active(False)

        # Toute copie faite dans la fenêtre (le presse-papiers change) déclenche aussi la demande
        clip = Gdk.Display.get_default().get_clipboard()
        self._hids.append((clip, clip.connect("changed", self._on_clip)))
        if project_root:
            self._fill_project_files()

    def _items(self):
        return list(self._ctx_src() if callable(self._ctx_src) else self._ctx_src)

    def _gh_entry(self):
        """Deeper GitHub (à la place du menu des IA) : « utilisateur/dépôt[/dossier] » (ou une URL GitHub collée) + Entrée."""
        e = self._gh_e = Gtk.Entry(placeholder_text=t("widgets/deeper.py:545:40"), width_chars=34)
        e.connect("activate", lambda w: self._gh_go(w.get_text()))
        return e

    def _gh_go(self, text):
        """Ouvre la page d'upload DIRECTEMENT dans le dossier saisi : « user/repo/dossier/sous-dossier », « user/repo@branche/dossier »
        ou une URL github.com (…/tree/<branche>/dossier). Sans branche, GitHub redirige /upload vers /upload/<branche> et _gh_uri ajoute le dossier."""
        s = re.sub(r"^(?:https?://)?(?:www\.)?github\.com/|^git@github\.com:", "", text.strip()).strip("/")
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
            if re.fullmatch(rf"https://github\.com/{re.escape(u)}/{re.escape(r)}/upload/[^/?#]+/?", uri, re.I):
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
                for m in re.finditer(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?\s*$", (d / ".git" / "config").read_text(errors="ignore", encoding="utf-8"), re.M):
                    out.setdefault(f"{m[1]}/{m[2]}".lower(), d)
            except OSError:
                signaler_erreur()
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
        from .. import git_support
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
                                   text=True, timeout=300, env=git_support.clone_env("git", app.config.get("git_clone_ask_credentials", True)))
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

    def _ai_menu(self):
        """Les IA web : UN seul bouton menu (popover), toujours visible ; le choix ouvre l'IA dans cet onglet."""
        if self._github:
            return self._gh_entry()
        if self._mail:
            return self._mail_menu()
        from ..config import DEFAULT_CONFIG, WEB_SEARCH_LINKS
        pop, lst = Gtk.Popover(), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        set_margins(lst, 4)
        # Serveur local llama.cpp
        llama_host = DEFAULT_CONFIG.get("llama_host", "") or "127.0.0.1"
        llama_port = DEFAULT_CONFIG.get("llama_port", "") or "8080"
        local_url = http_url(llama_host, llama_port)
        b_local = Gtk.Button(label=t("widgets/deeper.py:g:560:35"), css_classes=["flat"])
        b_local.connect("clicked", lambda _b: (pop.popdown(), self._open_ai(local_url)))
        lst.append(b_local)
        lst.append(Gtk.Separator())
        # IA web
        for name, url in WEB_AI_LINKS.items():
            b = Gtk.Button(label=name, css_classes=["flat"])
            b.connect("clicked", lambda _b, u=url: (pop.popdown(), self._open_ai(u)))
            lst.append(b)
        lst.append(Gtk.Separator())
        # Moteurs de recherche
        for name, url in WEB_SEARCH_LINKS.items():
            b = Gtk.Button(label=name, css_classes=["flat"])
            b.connect("clicked", lambda _b, u=url: (pop.popdown(), self._open_ai(u)))
            lst.append(b)
        pop.set_child(lst)
        return Gtk.MenuButton(icon_name="applications-science-symbolic", tooltip_text=t("widgets/deeper.py:560:87"),
                              popover=pop, css_classes=["flat", "nav-icon-btn"])

    def _mail_menu(self):
        """Deeper Mail (à la place du menu des IA) : UN bouton menu (popover) listant les boîtes mail (config.WEB_MAIL_LINKS) +
        un champ pour un autre webmail. Le choix ouvre la boîte dans cet onglet ; la connexion se fait une seule fois (session
        persistante partagée, comme les autres sites) et la dernière page de chaque boîte est reprise (reprise_site)."""
        from ..config import WEB_MAIL_LINKS
        pop, lst = Gtk.Popover(), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        set_margins(lst, 4)
        for name, url in WEB_MAIL_LINKS.items():
            b = Gtk.Button(label=name, css_classes=["flat"])
            b.connect("clicked", lambda _b, u=url: (pop.popdown(), self._mail_open(u)))
            lst.append(b)
        lst.append(Gtk.Separator())
        autre = Gtk.Entry(placeholder_text=t("widgets/deeper.py:mail:other"), width_chars=30)
        autre.connect("activate", lambda e: (pop.popdown(), self._mail_open(e.get_text())))
        lst.append(autre)
        pop.set_child(lst)
        return Gtk.MenuButton(icon_name="mail-unread-symbolic", tooltip_text=t("widgets/deeper.py:mail:menu"),
                              popover=pop, css_classes=["flat", "nav-icon-btn"])

    def _mail_open(self, url):
        """Ouvre la boîte mail `url` (adresse sans schéma acceptée) à sa dernière page, connexion déjà active."""
        url = (url or "").strip()
        if not url or self._wv is None:
            return
        self._status.set_text("")
        self._wv.load_uri(reprise_site(url if "://" in url else "https://" + url))

    def _mail_restore(self):
        """Ouverture de la fenêtre : la dernière page vue dans Deeper Mail (donc la dernière boîte utilisée, déjà connectée) ;
        si aucune boîte n'a encore été choisie, invite à en choisir une dans le menu."""
        url = derniere_page("deeper_mail")
        if url and self._wv is not None:
            self._wv.load_uri(url)
        else:
            self._status.set_text(t("widgets/deeper.py:mail:choose"))

    def _search_menu(self):
        """Moteurs de recherche web (DuckDuckGo/Google/Bing) — même mécanisme que
        _ai_menu (popover de boutons, ouverture dans cet onglet via _open_ai) ;
        déplacés ici depuis le navigateur principal, qui n'en a plus besoin
        (banc de test avant production, orienté serveur du projet)."""
        pop, lst = Gtk.Popover(), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        set_margins(lst, 4)
        for name, url in WEB_SEARCH_LINKS.items():
            b = Gtk.Button(label=name, css_classes=["flat"])
            b.connect("clicked", lambda _b, u=url: (pop.popdown(), self._open_ai(u)))
            lst.append(b)
        pop.set_child(lst)
        return Gtk.MenuButton(icon_name="system-search-symbolic", tooltip_text=t("widgets/deeper.py:g:591:79"),
                              popover=pop, css_classes=["flat", "nav-icon-btn"])

    def _mic_context_button(self):
        """Bouton 🎙️ : dicte un texte (même pipeline STT que les dialogues de
        modification par IA — google/sphinx/whispercpp) et en fait un NOUVEAU
        contexte indépendant, ajouté à la liste sans toucher aux contextes déjà
        présents (même logique d'ajout que inject_context)."""
        return MicContextButton(self._add_transcribed_context,
                                tooltip=t("widgets/deeper.py:g:600:40"))

    def _add_transcribed_context(self, text: str):
        items = self._items()
        n = sum(1 for label, _ in items if label.startswith("🎙️ Transcription")) + 1
        items.append((f"🎙️ Transcription {n}", text))
        self._ctx_src = items
        self._fill_ctx()
        self._update_tab_title()
        self._status.set_text(t("widgets/deeper.py:g:609:30"))

    def _model_menu(self):
        """Menu rapide de sélection du modèle API local (fournisseur + modèle) sans passer par les Paramètres."""
        from ..config import DEFAULT_CONFIG, WEB_AI_LINKS
        from ..database import save_config
        from ..model_rotation import llama_request_model
        _PRESETS = {
            "Local":             (http_url(DEFAULT_CONFIG.get('llama_host'), DEFAULT_CONFIG.get('llama_port') or '8080', '/v1'), llama_request_model(DEFAULT_CONFIG) or DEFAULT_CONFIG.get("llama_model_path", "") or "local"),
            "OpenAI":            ("https://api.openai.com/v1",                              "gpt-4o-mini"),
            "Claude":            ("https://api.anthropic.com/v1",                           "claude-sonnet-4-6"),
            "DeepSeek":          ("https://api.deepseek.com",                               "deepseek-v4-pro"),
            "Qwen":              ("https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "qwen3.8-max"),
            "GLM":               ("https://api.z.ai/api/paas/v4",                           "glm-5.3"),
        }
        pop = Gtk.Popover()
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        set_margins(box, 6)

        # Ligne clé API (PasswordEntry compact)
        cle_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        cle_lbl = Gtk.Label(label=t("widgets/deeper.py:502:35"), xalign=0)
        cle_e = Gtk.PasswordEntry()
        cle_e.set_hexpand(True)
        cle_e.set_text(str(DEFAULT_CONFIG.get("llama_cle_api", "")))
        cle_e.set_show_peek_icon(True)
        cle_box.append(cle_lbl)
        cle_box.append(cle_e)
        box.append(cle_box)
        box.append(Gtk.Separator())

        # Ligne modèle (Entry compact)
        mod_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        mod_lbl = Gtk.Label(label=t("widgets/deeper.py:514:35"), xalign=0)
        mod_e = Gtk.Entry()
        mod_e.set_hexpand(True)
        mod_e.set_text(str(DEFAULT_CONFIG.get("llama_modele_externe", "")))
        mod_box.append(mod_lbl)
        mod_box.append(mod_e)
        box.append(mod_box)
        box.append(Gtk.Separator())

        def _apply(url, model):
            mod_e.set_text(model)
            DEFAULT_CONFIG["llama_url_externe"] = url
            DEFAULT_CONFIG["llama_modele_externe"] = model
            save_config(DEFAULT_CONFIG)

        def _save(*_):
            DEFAULT_CONFIG["llama_cle_api"] = cle_e.get_text()
            DEFAULT_CONFIG["llama_modele_externe"] = mod_e.get_text()
            save_config(DEFAULT_CONFIG)
            pop.popdown()

        # Boutons presets
        for name, (url, model) in _PRESETS.items():
            b = Gtk.Button(label=name, css_classes=["flat"])
            b.connect("clicked", lambda _b, u=url, m=model: _apply(u, m))
            box.append(b)

        box.append(Gtk.Separator())
        btn_ok = Gtk.Button(label=t("widgets/deeper.py:542:35"), css_classes=["suggested-action"])
        btn_ok.connect("clicked", _save)
        box.append(btn_ok)

        pop.set_child(box)
        return Gtk.MenuButton(icon_name="emblem-system-symbolic",
                              tooltip_text=t("widgets/deeper.py:548:44"),
                              popover=pop, css_classes=["flat", "nav-icon-btn"])

    def _open_ai(self, url):
        _S["last"] = url
        if self._wv is not None:
            self._wv.load_uri(reprise_site(url))   # l'IA reprend sa dernière conversation, connexion déjà active

    def _fill_ctx(self):
        """(Re)construit la liste du contexte : à l'ouverture, et à chaque réouverture du même sujet (code à jour)."""
        box, multi = self._ctx_box, self._multi
        while (c := box.get_first_child()) is not None:
            box.remove(c)
        zones = {}  # type de contexte -> [boîte des lignes, nombre de lignes]

        def add_row(kind, row):
            z = zones.setdefault(kind, [Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4), 0])
            if z[1]:
                z[0].append(Gtk.Separator())  # un séparateur entre chaque élément d'une même zone
            z[0].append(row)
            z[1] += 1

        for label, text in self._items():
            row = Gtk.Box(spacing=6)
            row.append(Gtk.Label(label=f"{label} — {' '.join(text.split())[:80]}", xalign=0, hexpand=True,
                                 ellipsize=Pango.EllipsizeMode.END))
            cp = _ib("edit-copy-symbolic", t("widgets/deeper.py:r:705:43"), lambda _b, l=label, x=text: self._copy(l, x))
            cp.set_sensitive(bool(text))
            row.append(cp)
            paste = _ib("edit-paste-symbolic", t("widgets/deeper.py:r:708:47"),
                       lambda _b, l=label, x=text: self._inject_text(self._x_text(l, x)))
            paste.set_sensitive(bool(text))
            row.append(paste)
            row.append(_ib("window-close-symbolic", t("widgets/deeper_extras.py:rm_tip"), lambda _b, l=label: self._x_remove(l)))
            # Proposer de ramener directement si le bouton est disponible
            if multi and text:
                row.append(_ib("go-down-symbolic", t("widgets/deeper.py:r:715:51"), lambda _b, x=text: self._bring_direct(x)))
            add_row(_ctx_kind(label), row)
        # Ajouter les fichiers du projet s'il y en a
        if callable(self._get_project_files):
            try:
                project_files = self._get_project_files()
                if project_files:
                    for pf_label, pf_code in project_files:
                        row = Gtk.Box(spacing=6)
                        row.append(Gtk.Label(label=f"📄 {pf_label} — {' '.join(pf_code.split())[:60]}…",
                                             xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END))
                        row.append(_ib("edit-copy-symbolic", t("widgets/deeper.py:r:726:61"), lambda _b, l=pf_label, x=pf_code: self._copy(l, x)))
                        row.append(_ib("edit-paste-symbolic", t("widgets/deeper.py:r:727:62"),
                                      lambda _b, x=pf_code: self._inject_text(x)))
                        if multi:
                            row.append(_ib("go-down-symbolic", t("widgets/deeper.py:r:730:63"), lambda _b, x=pf_code: self._bring_direct(x)))
                        add_row("project", row)
            except Exception:
                signaler_erreur()
        # Une zone par type de contexte, toujours dans le même ordre ; rien du tout : l'ancien libellé
        for kind in _CTX_KINDS:
            if kind in zones:
                box.append(_ctx_zone(kind, *zones[kind]))
        if not zones:
            box.append(Gtk.Label(label=t("widgets/deeper.py:g:734:39"), xalign=0, css_classes=["dim-label"]))
        self._x_refresh()

    def _close_all_contexts(self, *_):
        """Vide la liste des contextes de cet onglet."""
        self._ctx_src = []
        self._fill_ctx()
        self._status.set_text(t("widgets/deeper.py:604:31"))

    def rebind(self, context, on_bring_back, ai_engine, multi, get_project_files, on_download_project, on_open_file=None,
               single_target=False):
        """Même sujet rouvert : callbacks du nouvel éditeur d'origine + contexte rafraîchi ; la conversation reste."""
        self._ctx_src, self._on_back, self._ai, self._multi = context, on_bring_back, ai_engine, multi
        self._get_project_files, self._on_download, self._on_open_file = get_project_files, on_download_project, on_open_file
        self._single_target = single_target
        self._fill_ctx()
        self._update_tab_title()

    def inject_context(self, context, on_bring_back, ai_engine, multi, single_target, owner_label):
        """Session persistante : le nouveau contexte s'AJOUTE à celui déjà présent dans l'onglet EXISTANT,
        sans toucher à la conversation web NI perdre le contexte déjà là — c'est à l'utilisateur de le
        retirer (bouton « tout fermer ») quand il n'en a plus besoin, jamais un effet de bord d'un nouvel ajout.
        Appelé par open_deeper() quand la session globale est déjà ouverte (quel que soit l'ancien contexte).
        - on_bring_back / ai_engine / multi / single_target : remplacent les anciens (nouveau point d'origine)
        - owner_label : libellé court affiché dans la barre de statut pour signaler le changement de contexte
        La barre d'outils, les indicateurs et la liste de contexte sont mis à jour ; la WebView et son historique restent."""
        new_items = list(context() if callable(context) else context)
        merged = self._items()  # contexte déjà présent, conservé tel quel
        for label, text in new_items:
            for i, (l, _t) in enumerate(merged):
                if l == label:
                    merged[i] = (label, text)  # même sujet déjà présent : texte rafraîchi, pas dupliqué
                    break
            else:
                merged.append((label, text))  # sujet inédit : s'ajoute, sans rien retirer
        self._ctx_src, self._on_back, self._ai = merged, on_bring_back, ai_engine
        self._multi, self._single_target = multi, single_target
        self._get_project_files = None  # mode standard : pas de projet
        self._fill_ctx()
        self._update_tab_title()
        if owner_label:
            self._status.set_text(f"📍 {owner_label}")

    def _update_tab_title(self):
        """Met à jour le titre de l'onglet dans l'AdwTabView après un changement de contexte."""
        items = self._items()
        self.title = (items[0][0] if items else "Deeper") + (f" +{len(items) - 1}" if len(items) > 1 else "")
        if self._page is not None:
            self._page.set_title(self.title)

    def bind_owner(self, owner, return_focus=None):
        """Éditeur d'origine (fenêtre) : s'il est fermé, « ramener » est neutralisé (l'onglet et sa conversation restent).
        ``return_focus`` : widget qui avait le focus dans l'éditeur d'origine au moment d'ouvrir l'IA (l'onglet/le bloc
        précis en cours d'édition) — retenu en weakref pour que _go_to_source y revienne exactement, pas seulement à la
        vue générale. Toujours mis à jour, même si owner est inchangé (réouverture depuis un autre bloc/onglet)."""
        self._return_focus = weakref.ref(return_focus) if return_focus is not None else None
        if owner is self._owner:
            return
        self._owner = owner
        self._btn_to_source.set_sensitive(owner is not None)
        if owner is not None:
            owner.connect("destroy", lambda *_: self._orphan(owner))

    def _go_to_source(self, *_, auto=False):
        """Retour à la vue qui a ouvert l'IA : le navigateur principal quitte le plein écran, la vue d'origine revient
        (auto=True : renvoi suite à « ramener » / « envoyer »), puis le focus est rendu au widget précis (onglet/bloc)
        qui était en cours d'édition — pas seulement l'interface principale générique, pour ne pas perdre ce contexte."""
        app = _STACK_HOST["app"]
        if self._owner is not None and app._main_stack.get_visible_child_name() == "browser":
            app._open_embedded_browser()
            ref = getattr(self, "_return_focus", None)
            w = ref() if ref is not None else None
            if w is not None:
                GLib.idle_add(self._restore_return_focus, w)

    @staticmethod
    def _restore_return_focus(w):
        if w.get_root() is not None:
            if isinstance(w.get_root(), Gtk.Window): w.get_root().present()   # source dans sa propre fenêtre (notebook) : elle revient au premier plan
            w.grab_focus()
        return False

    def _orphan(self, owner):
        """La source (fenêtre) qui possède actuellement cet onglet se ferme : la vie de l'onglet dépend de sa
        source, donc l'onglet se ferme avec elle (sauf si une autre source a entre-temps repris l'onglet)."""
        if self._owner is owner:
            self._on_back, self._owner = None, None
            self._btn_to_source.set_sensitive(False)
            if self._win is not None:
                self._win.close_tab(self)

    def _refresh_ind(self):
        """Indicateurs : mode ramener, captures et fichiers en attente — sur la barre ET sur l'onglet."""
        back, n, f = self._t_back.get_active(), len(self._captures), len(self._files_to_share)
        self._chip_back.set_visible(back)
        self._chip_cap.set_visible(n > 0)
        self._chip_cap.set_label(f"📥 {n}")
        self._chip_files.set_visible(f > 0)
        self._chip_files.set_label(f"📎 {f}")
        if self._page is not None:
            self._page.set_title(self.title + (f" · 📥{n}" if n else ""))
            self._page.set_indicator_icon(Gio.ThemedIcon.new("go-jump-symbolic") if back else None)
            self._page.set_indicator_tooltip(t("widgets/deeper.py:g:834:45") if back else "")

    def close(self):
        """Fin de l'onglet : libère les écouteurs et nettoie les fichiers temporaires (ZIP projet)."""
        for obj, h in self._hids:
            obj.disconnect(h)
        self._hids, self._on_back = [], None
        # Supprimer les ZIP temporaires du projet encore en liste d'attente (corbeille session)
        if self._project_root:
            root_name = Path(self._project_root).name
            for f in list(self._files_to_share):
                p = f.get("path", "")
                if p.startswith((GLib.get_tmp_dir(), __import__("tempfile").gettempdir())) and p.endswith(".zip") and root_name in p:
                    _trash_unregister(p)

    def _copy(self, label, text):
        self._own = True  # notre propre copie (contexte) ne déclenche pas « ramener »
        Gdk.Display.get_default().get_clipboard().set(self._x_text(label, text, force=True))
        GLib.idle_add(setattr, self, "_own", False)
        self._status.set_text(t("widgets/deeper.py:678:31"))

    def _on_clip(self, clip):
        w = self.get_root()
        if self._own or not (self.get_mapped() and w is not None and w.is_active()):  # copie d'une autre application ou d'un autre onglet : ignorée
            return

        def _done(c, res):
            try:
                self._ask(c.read_text_finish(res) or "")
            except Exception:
                signaler_erreur()
        clip.read_text_async(None, _done)

    def _on_selection(self, _ucm, value):
        self._ask(value.to_string())

    def _ask(self, text):
        """Sélection ou copie : demande confirmation (si « ramener » est active)."""
        text = text.strip()
        if not (text and self._t_back.get_active()):
            return
        self._pending = text
        self._conf_lbl.set_text(t("widgets/deeper.py:701:33") + self._x_diff(text) + " ".join(text.split()))
        self._conf.set_reveal_child(True)

    def _bring(self, *_):
        text, self._pending = self._pending, None
        self._conf.set_reveal_child(False)
        if not text:
            return
        if self._multi:
            # Mode multi : accumule brut (pas de nettoyage — le Mode Projet a besoin
            # des en-têtes ### / ``` intacts pour reconnaître les fichiers).
            self._captures.append(text)
            self._btn_send.set_sensitive(True)
            self._refresh_ind()
            self._status.set_text(tf("widgets/deeper.py:716:36", len(self._captures)))
            return
        if not self._on_back:
            self._status.set_text(t("widgets/deeper.py:718:35"))
            return
        if self._single_target:
            # Dialogue de modification/explication IA : une seule destination possible
            # (le dialogue lui-même) — jamais de choix à proposer, même si son contexte
            # contient plusieurs éléments (ex. bloc + fichier entier).
            self._bring_send(text)
            return
        # Sélecteur de destination : si plusieurs contextes disponibles, on demande
        # vers lequel ramener le texte (fichier / bloc précis) avant de valider.
        items = self._items()
        if len(items) > 1:
            self._bring_with_target(text, items)
        else:
            self._bring_send(text)

    def _bring_send(self, text: str):
        """Envoie le texte vers on_bring_back ; plusieurs blocs de code : l'utilisateur choisit (deeper_extras)."""
        if not self._x_choose(text, self._bring_final):
            self._bring_final(text)

    def _bring_final(self, text: str):
        """Envoie le texte vers on_bring_back après nettoyage standard."""
        self._x_hist_add(text)
        code = self._ai._clean_code_output(text, "") if self._ai else ""
        self._on_back(text if not code or code.startswith(t("ui3.fmt")) else code)
        self._status.set_text(t("widgets/deeper.py:723:35"))
        self._go_to_source(auto=True)

    def _bring_with_target(self, text: str, items: list):
        """Dialogue de sélection de destination : choisir le fichier / bloc cible avant de ramener.
        Chaque élément du contexte (label, code) devient un bouton ; l'utilisateur choisit
        précisément où le texte ramené doit aller, puis valide — rien n'est modifié avant ce choix."""
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/deeper.py:g:922:20"),
            body=t("widgets/deeper.py:g:923:17"),
        )
        for label, _ in items:
            short = label if len(label) <= 60 else label[:57] + "…"
            dlg.add_response(label, short)
        dlg.add_response("__cancel__", t("widgets/deeper.py:g:928:39"))
        dlg.set_close_response("__cancel__")

        def _on_resp(d, response):
            d.close()
            if response != "__cancel__":
                self._bring_send(text)

        dlg.connect("response", _on_resp)
        dlg.present()

    # ── Nouveaux onglets WebKit et téléchargements ──────────────────────────

    def _on_wv_create(self, wv, navigation_action):
        """Lien target=_blank ou window.open() : ouvre un NOUVEL onglet Deeper
        au lieu de bloquer silencieusement. La nouvelle WebView est créée dans
        un onglet frère ; elle reçoit les mêmes réglages (session, identité)
        que la WebView d'origine."""
        if _WEBKIT is None:
            return None
        if not hasattr(self.get_root(), "_view"):  # onglet Deeper du navigateur principal : lien = nouvel onglet du navigateur
            try:
                uri = navigation_action.get_request().get_uri()
            except Exception:
                uri = None
            app = _STACK_HOST.get("app")
            if app is not None and uri and uri != "about:blank":
                GLib.idle_add(lambda: app.open_url_in_browser(uri) and False)
            return None
        try:
            sess = wv.get_network_session()
        except Exception:
            sess = None
        kw = {"network_session": sess} if sess else {}
        try:
            new_wv = _WEBKIT.WebView(**kw)
        except Exception:
            new_wv = _WEBKIT.WebView()
        apply_firefox_identity(new_wv, _WEBKIT, "deeper")
        new_wv.connect("run-file-chooser", self._on_file_chooser)
        new_wv.connect("create", self._on_wv_create)
        new_wv.connect("decide-policy", self._on_wv_policy)
        new_wv.set_hexpand(True)
        new_wv.set_vexpand(True)

        # Crée un onglet Deeper frère qui accueille cette WebView
        tab_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        tab_box.append(new_wv)
        win = self.get_root()
        if win is not None and hasattr(win, "_view"):
            page = win._view.append(tab_box)
            page.set_title(t("widgets/deeper.py:g:970:27"))
            win._view.set_selected_page(page)
            # Mettre à jour le titre dès que la page se charge
            new_wv.connect("notify::title", lambda w, _p: page.set_title(w.get_title() or t("ui3.020")))
        return new_wv

    def _on_wv_policy(self, wv, decision, decision_type):
        """Intercepte les téléchargements (PDF, fichiers) : les laisse s'effectuer
        normalement via WebKit au lieu de les bloquer. Les navigations normales
        ne sont pas touchées."""
        if _WEBKIT is None:
            return False
        try:
            DT = _WEBKIT.PolicyDecisionType
            if decision_type == DT.RESPONSE:
                resp = decision.get_response()
                mime = resp.get_mime_type() if resp else ""
                if mime and not wv.can_show_mime_type(mime):
                    # Fichier non affichable (PDF si le plugin est absent, zip, etc.) → télécharger
                    decision.download()
                    return True
        except Exception:
            signaler_erreur()
        return False

    # ────────────────────────────────────────────────────────────────────────

    def _bring_direct(self, text: str):
        """Mode multi : ajoute directement du contexte aux captures sans confirmation."""
        text = text.strip()
        if text and self._multi:
            self._captures.append(text)
            self._btn_send.set_sensitive(True)
            self._refresh_ind()
            self._status.set_text(tf("widgets/deeper.py:734:36", len(self._captures)))

    def _on_files_dropped(self, drop, value, *_):
        """Dépôt de fichiers/dossiers (gestionnaire de fichiers ou arbre du projet) : un dossier est ajouté avec son contenu."""
        if not isinstance(value, Gdk.FileList):
            return False
        self._queue_paths([f.get_path() for f in value if f.get_path()])
        return True

    def _queue_paths(self, paths):
        """Met en attente des fichiers et, pour un dossier, tous ses fichiers (sans .git, node_modules, __pycache__, venv ; 500 au plus)."""
        skip, n = {".git", "node_modules", "__pycache__", ".venv", "venv"}, 0
        for raw in paths:
            p = Path(raw)
            if p.is_dir():
                for d, dirs, fs in os.walk(p):
                    dirs[:] = sorted(x for x in dirs if x not in skip)
                    for f in sorted(fs):
                        if n >= 500:
                            break
                        self._queue_file(str(Path(d, f)), refresh=False)
                        n += 1
            elif p.is_file():
                self._queue_file(str(p), refresh=False)
                n += 1
        if n:
            self._update_files_list()
            self._t_files.set_active(True)
            self._status.set_text(tf("widgets/deeper.py:dnd:queued", n))

    def _tree_drag_prepare(self, _src, x, y):
        """Début de glisser depuis l'arbre : la sélection si la ligne saisie en fait partie, sinon cette seule ligne."""
        tv = self._tree_view
        sel = tv.get_selection()
        model, paths = sel.get_selected_rows()
        try:
            bx, by = tv.convert_widget_to_bin_window_coords(int(x), int(y))
            hit = tv.get_path_at_pos(bx, by)
        except Exception:
            hit = None
        if hit:
            if not any(hit[0].compare(q) == 0 for q in paths):
                sel.unselect_all()
                sel.select_path(hit[0])
                model, paths = sel.get_selected_rows()
        files = [Gio.File.new_for_path(model[p][1]) for p in paths if model[p][1]]
        if not files:
            return None
        flist = Gdk.FileList.new_from_list(files)
        try:
            from gi.repository import GObject
            return Gdk.ContentProvider.new_for_value(GObject.Value(Gdk.FileList, flist))
        except Exception:
            return Gdk.ContentProvider.new_for_value(flist)

    def _browse_files(self, *_):
        """Ouvre une boîte de sélection de fichiers."""
        dialog = Gtk.FileDialog(title=t("widgets/deeper.py:768:39"))
        dialog.set_modal(True)
        
        def _on_files_selected(dlg, result):
            try:
                files = dlg.open_multiple_finish(result)
                for file_obj in files:
                    if file_obj.get_path():
                        self._queue_file(file_obj.get_path())
            except Exception:
                signaler_erreur()
        
        dialog.open_multiple(self.get_root(), None, _on_files_selected)
    
    def _get_file_size(self, path: str) -> str:
        """Retourne la taille formatée d'un fichier."""
        try:
            import os
            size = os.path.getsize(path)
            if size < 1024:
                return f"{size} B"
            elif size < 1024 * 1024:
                return f"{size / 1024:.1f} KB"
            else:
                return f"{size / (1024 * 1024):.1f} MB"
        except Exception:
            return "?"
    
    def _update_files_list(self):
        """Rafraîchit l'affichage de la liste des fichiers."""
        # Effacer la liste
        child = self._files_list.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._files_list.remove(child)
            child = nxt
        
        # Ajouter les fichiers
        for idx, f in enumerate(self._files_to_share):
            row = Gtk.Box(spacing=6)
            row.set_margin_top(2)
            row.set_margin_bottom(2)
            
            # Nom et taille
            lbl = Gtk.Label(
                label=f"📄 {f['name']} ({f['size']})",
                xalign=0, hexpand=True,
                ellipsize=Pango.EllipsizeMode.END
            )
            lbl.set_tooltip_text(f['path'])
            row.append(lbl)
            
            # Bouton supprimer
            row.append(_ib("window-close-symbolic", t("ui3.019"), lambda _b, i=idx: self._remove_file(i)))
            
            self._files_list.append(row)
        
        # Mettre à jour le compteur
        n = len(self._files_to_share)
        if n > 0:
            self._lbl_files_count.set_text(tf("widgets/deeper.py:829:45", n, self._get_total_size()))
            self._btn_upload_files.set_sensitive(True)
        else:
            self._lbl_files_count.set_text(t("widgets/deeper.py:831:44"))
            self._btn_upload_files.set_sensitive(False)
        self._refresh_ind()
    
    def _get_total_size(self) -> str:
        """Retourne la taille totale des fichiers."""
        total = 0
        for f in self._files_to_share:
            try:
                import os
                total += os.path.getsize(f["path"])
            except Exception:
                journaliser_erreur()
        
        if total < 1024:
            return f"{total} B"
        elif total < 1024 * 1024:
            return f"{total / 1024:.1f} KB"
        else:
            return f"{total / (1024 * 1024):.1f} MB"
    
    def _remove_file(self, idx: int):
        """Retire un fichier de la liste."""
        if 0 <= idx < len(self._files_to_share):
            self._files_to_share.pop(idx)
            self._update_files_list()
    
    def _clear_files(self, *_):
        """Efface tous les fichiers."""
        self._files_to_share.clear()
        self._update_files_list()
    
    def _share_files(self, *_):
        """Bouton « envoyer » : dépose les fichiers en attente dans la page de l'IA (collage simulé)."""
        self._inject("paste")

    def _inject(self, mode="paste"):
        """Dépose les fichiers en attente DANS la page de l'IA (Ctrl+V ou glisser-déposer simulés, _INJECT_JS) —
        sans passer par son bouton « joindre » (absent, ou qui ouvre plusieurs dialogues)."""
        if not (self._files_to_share and self._wv):
            self._status.set_text(t("widgets/deeper.py:871:35"))
            return
        paths = [f["path"] for f in self._files_to_share]

        def _read():
            def _do():
                if sum(Path(p).stat().st_size for p in paths) > 30 * 2**20:
                    raise ValueError(t("widgets/deeper.py:r:1140:37"))
                return [[Path(p).name, mimetypes.guess_type(p)[0] or "application/octet-stream",
                         base64.b64encode(Path(p).read_bytes()).decode()] for p in paths]
            return _as_user(_do)
        self._status.set_text(t("widgets/deeper.py:882:31"))
        run_async(_read, lambda items: self._wv.evaluate_javascript(f"({_INJECT_JS})({json.dumps(items)},{json.dumps(mode)})",
                                                                     -1, None, None, None, self._on_inject_done),
                  lambda e: self._status.set_text(f"❌ {e}"))

    def _inject_text(self, text):
        """Colle directement du texte DANS la page de l'IA (Ctrl+V simulé, _INJECT_TEXT_JS) — pendant de _inject()
        pour les fichiers : évite le détour copier (presse-papiers) puis coller à la main dans la page."""
        text = text.strip()
        if not (text and self._wv):
            self._status.set_text(t("widgets/deeper.py:892:35"))
            return
        self._status.set_text(t("widgets/deeper.py:894:31"))
        self._wv.evaluate_javascript(f"({_INJECT_TEXT_JS})({json.dumps(text)})", -1, None, None, None, self._on_inject_text_done)

    def _on_inject_text_done(self, wv, res):
        try:
            r = wv.evaluate_javascript_finish(res).to_string()
        except Exception as e:
            r = f"err {e}"
        self._status.set_text(t("widgets/deeper.py:902:31") if r.startswith("ok")
                              else tf("widgets/deeper.py:g:1153:35", r))

    def _on_inject_done(self, wv, res):
        try:
            r = wv.evaluate_javascript_finish(res).to_string()
        except Exception as e:
            r = f"err {e}"
        self._status.set_text(t("widgets/deeper.py:910:31") if r.startswith("ok")
                              else f"⚠️ {r} — essayez l'autre mode ou « joindre »")

    def _queue_file(self, path: str, refresh: bool = True):
        """Met un fichier en attente d'envoi à l'IA (joint d'office par _on_file_chooser) ; l'entrée est refaite s'il y était déjà."""
        self._files_to_share = [f for f in self._files_to_share if f["path"] != path]
        self._files_to_share.append({"path": path, "name": Path(path).name, "size": self._get_file_size(path)})
        if refresh:
            self._update_files_list()

    def _fill_project_files(self, tgl=None):
        """Charge l'arbre réel du projet (même scan et même apparence que le File Panel) : à la 1re ouverture de la
        bascule, ou à chaque clic sur « actualiser » (tgl=None)."""
        if tgl is not None and (not tgl.get_active() or self._tree_store.get_iter_first()):
            return
        from .file_panel import scan_project_tree

        def _add(nodes, parent):
            for n in nodes:
                _add(n["children"], self._tree_store.append(parent, [n["name"], n["path"], n["is_folder"]]))

        def _done(nodes):
            self._tree_store.clear()
            _add(nodes, None)
        run_async(lambda: scan_project_tree(Path(self._project_root), False), _done,
                  lambda e: self._status.set_text(f"❌ {e}"))

    def _tree_cell(self, _col, cell, model, it, _data):
        """Apparence d'une ligne : celle du File Panel (file_row_props) + surbrillance de la ligne survolée."""
        from .file_panel import file_row_props
        try:
            selectionne = self._tree_view.get_selection().iter_is_selected(it)
        except Exception:  # noqa: BLE001 — jamais bloquer le rendu d'une ligne
            selectionne = False
        text, bold, color = file_row_props(model[it][0], model[it][2], selectionne)
        cell.set_property("text", text)
        cell.set_property("weight", Pango.Weight.BOLD if bold else Pango.Weight.NORMAL)
        cell.set_property("foreground", color)
        if self._hover is not None and model.get_path(it).compare(self._hover) == 0:
            rgba = Gdk.RGBA()
            from ..styles_unifie import fond_survol_arbre
            rgba.parse(fond_survol_arbre())
            cell.set_property("cell-background-rgba", rgba)
        else:
            cell.set_property("cell-background-set", False)

    def _tree_motion(self, _c, x, y):
        r = self._tree_view.get_path_at_pos(int(x), int(y))
        self._tree_set_hover((r[1] if r[0] else None) if r and isinstance(r[0], bool) else (r[0] if r else None))

    def _tree_set_hover(self, p):
        try:
            self._tree_view.set_tooltip_text(self._tree_store[p][1] if p is not None else None)   # chemin complet de la ligne survolée
        except Exception:
            pass
        if (p is None) != (self._hover is None) or (p is not None and p.compare(self._hover) != 0):
            self._hover = p
            self._tree_view.queue_draw()

    def _tree_open(self, tv, path, _col):
        """Double-clic : dossier = déplier/replier ; fichier = mis en attente d'envoi."""
        row = self._tree_store[path]
        if row[2]:
            tv.collapse_row(path) if tv.row_expanded(path) else tv.expand_row(path, False)
        else:
            self._tree_queue(files=[(row[0], Path(row[1]))])

    def _tree_files(self):
        """Fichiers (pas les dossiers) sélectionnés dans l'arbre → [(chemin relatif, Path)]."""
        model, paths = self._tree_view.get_selection().get_selected_rows()
        root = Path(self._project_root)
        return [(Path(model[p][1]).relative_to(root).as_posix(), Path(model[p][1])) for p in paths if not model[p][2]]

    def _tree_queue(self, *_, files=None):
        fs = files or self._tree_files()
        for _r, f in fs:
            self._queue_file(str(f))
        if fs:
            self._t_files.set_active(True)
            self._status.set_text(tf("widgets/deeper.py:1021:36", len(fs)))
        else:
            self._status.set_text(t("widgets/deeper.py:1022:35"))

    def _on_file_chooser(self, _wv, req):
        """La page IA ouvre son sélecteur de fichier : les fichiers en attente y sont sélectionnés d'office."""
        if not self._files_to_share:
            return False
        paths = [f["path"] for f in self._files_to_share]
        req.select_files(paths if req.get_select_multiple() else paths[:1])
        self._status.set_text(tf("widgets/deeper.py:1031:32", len(paths)))
        return True

    def _send_captures(self, *_):
        """Mode multi : envoie toutes les captures accumulées en un seul appel, dans l'ordre."""
        if self._captures and self._on_back:
            n = len(self._captures)
            self._on_back(list(self._captures))
            self._captures.clear()
            self._btn_send.set_sensitive(False)
            self._refresh_ind()
            self._status.set_text(tf("widgets/deeper.py:1149:36", n))
            self._go_to_source(auto=True)


class DeeperDialog(Gtk.Window):
    """L'UNIQUE interface Deeper : une fenêtre, un onglet par sujet (contexte). Chaque onglet garde sa conversation web,
    sa barre d'outils et ses indicateurs ; la barre de l'onglet actif, Réduire et Fermer sont dans l'en-tête."""

    def __init__(self, parent, github=False, mail=False):
        super().__init__()
        if not (_S["win"] or _S["gh"] or _S["mail"]):
            DeeperDialog._purge_session_trash()  # nettoyer les restes d'un éventuel crash précédent
        if parent is not None:
            self.set_transient_for(parent)
        self.set_modal(True)
        self.set_default_size(1440, 860)
        self.maximize()  # rendu WebKit : hauteur et largeur au maximum
        self._root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._bars = Gtk.Stack(hexpand=True)  # barre d'outils de l'onglet actif (dans l'en-tête)
        self._view = Adw.TabView(vexpand=True)
        self._root.append(Adw.TabBar(view=self._view, autohide=True))  # la bande d'onglets n'apparaît qu'à partir de 2 onglets
        self._root.append(self._view)
        self._view.connect("notify::selected-page", self._on_page)
        self._view.connect("close-page", self._on_close_page)
        self.set_child(self._root)
        self.set_title(t("widgets/deeper.py:1549:24") if github else "Deeper Mail" if mail else "Deeper")
        self._header = enable_window_controls(self, "Deeper GitHub" if github else "Deeper Mail" if mail else "Deeper", keep_header=True)
        self._header.set_title_widget(self._bars)  # navigation dans l'en-tête : tout le corps est laissé au WebKit
        self.connect("realize", self._merge_bar)
        self.connect("close-request", self._on_close)

    def _merge_bar(self, *_):
        """Réduire / Fermer (posés par config._install_failsafe_close_bar sur une ligne à part) passent dans l'en-tête,
        à côté de la barre d'outils : la ligne libérée est rendue au corps de la fenêtre (WebKit)."""
        vb = self.get_child()
        bar = vb.get_first_child() if vb is not None else None
        if bar is not None and bar.has_css_class("failsafe-close-bar"):
            btns = []
            while (c := bar.get_first_child()) is not None:
                bar.remove(c)
                btns.append(c)
            for c in reversed(btns):  # pack_end : le premier posé est le plus à droite (Fermer)
                self._header.pack_end(c)
            vb.remove(bar)

    def _tabs(self):
        return [self._view.get_nth_page(i).get_child() for i in range(self._view.get_n_pages())]

    def find(self, key):
        return next((t for t in self._tabs() if t._key == key), None)

    def open_tab(self, tab):
        tab._win = self
        self._bars.add_child(tab._bar)
        tab._page = self._view.append(tab)
        tab._page.set_icon(Gio.ThemedIcon.new(resolve("deeper_github" if tab._github else "deeper_mail" if tab._mail else
                                                       "deeper_project" if tab._project_root else "deeper_ais")[0]))
        self.select(tab)
        tab._refresh_ind()

    def close_tab(self, tab):
        """Ferme l'onglet quand sa source (fenêtre d'origine) vient de se fermer — voir DeeperTab._orphan."""
        if tab._page is not None:
            self._view.close_page(tab._page)

    def select(self, tab):
        self._view.set_selected_page(tab._page)

    def _on_page(self, view, _p):
        pg = view.get_selected_page()
        if pg is not None:
            self._bars.set_visible_child(pg.get_child()._bar)

    def _on_close_page(self, view, page):
        tab = page.get_child()
        tab.close()
        self._bars.remove(tab._bar)
        view.close_page_finish(page, True)
        if view.get_n_pages() == 0:
            GLib.idle_add(self.close)
        return True

    def _on_close(self, *_):
        for t in self._tabs():
            t.close()
        for k in ("win", "gh", "mail"):
            if _S[k] is self:
                _S[k] = None
        from ..dialog_manager import forget_window
        forget_window(self)
        return False

    @staticmethod
    def _purge_session_trash():
        """Supprime les fichiers temporaires orphelins laissés par un crash de la session précédente."""
        _trash_purge_orphans()


def open_deeper(parent, context=(), on_bring_back=None, ai_engine=None, multi=False,
                project_root=None, get_project_files=None, on_download_project=None, on_open_file=None,
                single_target=False):
    """Session IA persistante : UN SEUL onglet Deeper pour toute la session de travail.

    Changer de contexte (nouveau fichier, nouveau bloc, nouveau dialogue) injecte le nouveau
    contexte dans l'onglet existant — la conversation web, l'historique et la WebView restent
    intacts. Revenir à un contexte précédent rebinde l'onglet à la nouvelle source sans le recréer.

    Comportement :
    - Premier appel → crée l'onglet avec _AI_SESSION_KEY (clé fixe, indépendante du contexte).
    - Appels suivants → injecte le nouveau contexte (inject_context) dans l'onglet existant.
    - L'onglet GitHub reste séparé (open_deeper_github), il n'utilise pas cette session.

    Mode single_target (posé par deeper_button/_ChatView.set_deeper) : « ramener » revient
    directement au dialogue d'origine sans proposer de choix, comme avant. Ce flag est transmis
    à inject_context / DeeperTab pour que _bring() se comporte correctement.

    project_root / get_project_files / on_download_project : mode projet dissous — ignorés
    (signature gardée pour compatibilité des appelants existants)."""
    app = _STACK_HOST["app"]
    # Widget qui avait le focus dans l'éditeur d'origine — retenu pour _go_to_source
    return_focus = parent.get_focus() if parent is not None else None
    # Libellé court pour la barre de statut (1er élément du contexte, tronqué)
    items = list(context() if callable(context) else context)
    owner_label = items[0][0] if items else ""

    tab = app.embedded_browser.ai_tab(_AI_SESSION_KEY)
    if tab is None:
        # Première ouverture : crée l'onglet unique avec la clé fixe de session
        tab = DeeperTab(context, on_bring_back, ai_engine, multi, None, None, None, on_open_file,
                        single_target=single_target, key_override=_AI_SESSION_KEY)
    else:
        # Session déjà ouverte : injecte le nouveau contexte sans toucher à la conversation
        tab.inject_context(context, on_bring_back, ai_engine, multi, single_target, owner_label)
    if app._main_stack.get_visible_child_name() != "browser":
        app._switch_main("browser")
    app.embedded_browser.show_ai_tab(tab)
    tab.bind_owner(parent, return_focus)
    return tab


def open_deeper_github(parent, project_root=None):
    """Deeper GitHub : fenêtre à part (clone épuré de Deeper, mêmes propriétés : session persistante, identité Firefox,
    dépôt de fichiers, envoi collé/glisser-déposé dans la page). Une seule connexion (github.com), uniquement l'upload."""
    pr = project_root() if callable(project_root) else project_root
    win = _S["gh"]
    if win is None:
        win = _S["gh"] = DeeperDialog(parent, github=True)
        win.open_tab(DeeperTab(project_root=pr, github=True))
    else:
        if parent is not None:
            win.set_transient_for(parent)
        tab = win.find(("github",))
        if tab is not None and pr and tab._project_root != pr:  # autre projet ouvert depuis : l'arbre suit
            tab._project_root = pr
            tab._fill_project_files()
    from ..dialog_manager import forget_window
    forget_window(win)
    _show_window(win)
    return win


def open_deeper_mail(parent):
    """Deeper Mail : fenêtre à part (clone épuré de Deeper, mêmes propriétés : session persistante partagée, identité Firefox).
    On choisit la boîte mail dans le menu, on se connecte UNE fois ; la session et la dernière page sont gardées."""
    win = _S["mail"]
    if win is None:
        win = _S["mail"] = DeeperDialog(parent, mail=True)
        win.tab_mail = DeeperTab(mail=True)
        win.open_tab(win.tab_mail)
    elif parent is not None:
        win.set_transient_for(parent)
    from ..dialog_manager import forget_window
    forget_window(win)
    _show_window(win)
    return win


def open_mail_account(parent, url):
    """Deeper Mail sur la boîte `url`, dans le profil de connexion actif (choisi par l'appelant)."""
    open_deeper_mail(parent).tab_mail._mail_open(url)


def deeper_button(context=(), on_bring_back=None, ai_engine=None, multi=False,
                  project_root=None, get_project_files=None, on_download_project=None, on_open_file=None,
                  single_target=True) -> Gtk.Button:
    """Bouton Deeper prêt à poser à côté de toute édition par IA (voir le contrat en tête).

    Paramètres additionnels (mode projet dissous — gardés pour compatibilité d'appel, ignorés par open_deeper) :
    - project_root, get_project_files, on_download_project, on_open_file

    single_target=True par défaut : ce bouton est toujours posé à côté d'un dialogue de
    modification/explication IA à destination unique (lui-même) — « ramener » y revient
    toujours directement, sans proposer de choix, même si le contexte a plusieurs éléments
    (ex. bloc + fichier entier). À poser explicitement à False pour un appelant qui a de VRAIES
    destinations multiples à faire choisir (aucun appelant de ce genre actuellement : le seul
    appelant à destinations multiples, BlockEditorView._open_deeper_multi, appelle open_deeper()
    directement, pas ce bouton)."""
    btn = icon_button("deeper")
    btn.connect("clicked", lambda b: open_deeper(b.get_root(), context, on_bring_back, ai_engine, multi,
                                                  project_root, get_project_files, on_download_project, on_open_file,
                                                  single_target))
    return btn
