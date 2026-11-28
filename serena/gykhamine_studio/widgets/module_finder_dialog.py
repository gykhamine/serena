"""Chercheur de module / commande (barre système) : l'IA propose, le système vérifie (find_spec, find_command)."""
from __future__ import annotations
import importlib.util, re
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from ..i18n import t, tf
from ..config import set_margins, enable_window_controls
from ..async_utils import run_async
from ..multiline_input import MultilineInput
from ..ui_icons import resolve, icon_button
from .deeper import deeper_button
from .shell_command_analyzer import find_command, get_command_doc_text
from .external_module_inspector import get_explain_source
from .use_dialog import open_explain_dialog

_LIGNE = re.compile(r"\b(py|cmd)\s*:\s*([\w.+-]+)", re.I)   # partout dans le texte (plusieurs par ligne, markdown, virgules)
_IMPORT = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][\w]*)", re.M)
_CODE = re.compile(r"`([A-Za-z_][\w.-]*)`")
_PUCE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s*\**([A-Za-z_][\w.-]*)\**\s*(?:[:\-–—(]|$)", re.M)
_ROLE_PY = "Liste des modules Python pour la demande. Réponds UNIQUEMENT par une liste, un module par ligne, au format :\nPy:nom_du_module\nPy:nom_du_module"
_ROLE_CMD = "Liste des commandes Linux pour la demande. Réponds UNIQUEMENT par une liste, une commande par ligne, au format :\nCmd:nom_commande\nCmd:nom_commande"
_PROMPTS = (("py", _ROLE_PY), ("cmd", _ROLE_CMD))   # chacun son prompt


def existe(genre: str, nom: str) -> bool:
    """Même vérification que l'exploration des modules (find_spec) et des commandes (find_command)."""
    if genre == "cmd":
        return bool(find_command(nom))
    try:
        return importlib.util.find_spec(nom) is not None
    except (ImportError, ValueError, AttributeError):
        return False


class ModuleFinderDialog(Gtk.Window):
    def __init__(self, parent, ai_engine, log=None, project_root=None):
        super().__init__(transient_for=parent, modal=True)
        self.ai_engine, self.log = ai_engine, log or (lambda *_: None)
        self.project_root = project_root   # projet ouvert : l'explorateur de dépendances s'ouvre dessus
        self.set_default_size(640, 560)
        enable_window_controls(self, t("widgets/module_finder_dialog.py:title"))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)
        self.set_child(box)
        self.entry = MultilineInput()
        self.entry.set_placeholder_text(t("widgets/module_finder_dialog.py:placeholder"))
        self.entry.connect("submit", self._ask)
        bar = Gtk.Box(spacing=8)   # Deeper : même bouton qu'ailleurs ; « ramener » = vérification et affichage automatiques
        bar.append(self.entry)
        self.chk = Gtk.CheckButton(label=t("widgets/module_finder_dialog.py:cmd_mode"), tooltip_text=t("widgets/module_finder_dialog.py:cmd_mode_tip"),
                                   valign=Gtk.Align.CENTER)   # coché = commande Linux ; décoché (défaut) = module Python
        bar.append(self.chk)
        go = Gtk.Button(label=t("widgets/module_finder_dialog.py:search"), valign=Gtk.Align.CENTER, css_classes=["suggested-action"])
        go.connect("clicked", self._ask)   # même action que la touche Entrée
        bar.append(go)
        dep = icon_button("pick_dependency", css_classes=["flat"], tooltip_override=t("widgets/module_finder_dialog.py:deps_tip"))
        dep.connect("clicked", self._open_deps)   # indépendant des propositions : ouvre simplement l'explorateur de dépendances
        bar.append(dep)
        bar.append(deeper_button(lambda: [(t("widgets/module_finder_dialog.py:ctx") + f" ({g})", f"{r}\n{self.entry.get_text().strip()}") for g, r in _PROMPTS if g == self._genre()],
                                 self._from_deeper, ai_engine))
        self.status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        self.lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        self.lb.connect("row-activated", self._explain)
        for w in (bar, self.status, Gtk.ScrolledWindow(child=self.lb, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)):
            box.append(w)

    def _ask(self, *_):
        action = self.entry.get_text().strip()
        if not action:
            return
        self.status.set_label(t("widgets/module_finder_dialog.py:busy"))
        genre = self._genre()   # lu ici : jamais un widget depuis le thread d'arrière-plan
        run_async(lambda: self._propose(action, genre), self._show, lambda e: self.status.set_label(str(e)))

    def _genre(self):
        """La case à cocher : coché = commande Linux, décoché (défaut) = module Python."""
        return "cmd" if self.chk.get_active() else "py"

    def _propose(self, action, genre_choisi):
        reps = []
        for genre, role in _PROMPTS:   # une seule demande : le prompt du genre choisi par la case
            if genre != genre_choisi:
                continue
            txt = self.ai_engine.process_modification("other", "", action, mode="business_process", custom_role=role)
            if txt:
                reps.append((genre, txt))
        if not reps:
            raise RuntimeError(t("widgets/module_finder_dialog.py:noanswer"))
        self._brut = "\n".join(x for _g, x in reps)
        return self._verifier_tout(reps)

    def _from_deeper(self, text):
        """Réponse ramenée de Deeper : vérifiée et affichée sans autre geste."""
        self._brut = text
        self.status.set_label(t("widgets/module_finder_dialog.py:busy"))
        run_async(lambda g=self._genre(): self._verifier(text, g), self._show, lambda e: self.status.set_label(str(e)))

    @staticmethod
    def _verifier_tout(reps):
        """Réponses des deux prompts : chacune lue pour son genre, dédoublonnées, ce qui existe d'abord."""
        vus = {}
        for genre, txt in reps:
            vus.update(dict(ModuleFinderDialog._verifier(txt, genre)))
        return sorted(vus.items(), key=lambda kv: not kv[1])

    @staticmethod
    def _verifier(txt, genre=None):
        trouves = [(g.lower(), n) for g, n in _LIGNE.findall(txt) if genre in (None, g.lower())]
        if not trouves and genre != "cmd":   # repli : l'IA n'a pas suivi le format → imports, `noms` en code, puces
            trouves = [("py", n) for n in _IMPORT.findall(txt) + _CODE.findall(txt) + _PUCE.findall(txt)]
        vus = {(g, n): existe(g, n) for g, n in dict.fromkeys(trouves)}
        return sorted(vus.items(), key=lambda kv: not kv[1])   # ce qui existe d'abord

    def _show(self, res):
        while (r := self.lb.get_row_at_index(0)):
            self.lb.remove(r)
        for (genre, nom), ok in res:
            row, rb = Gtk.ListBoxRow(), Gtk.Box(spacing=8)
            row._k, row._ok = (genre, nom), ok
            rb.append(Gtk.Image.new_from_icon_name(resolve("module_existe" if ok else "module_absent")[0]))
            rb.append(Gtk.Label(label=f"{genre}: {nom}", xalign=0, hexpand=True, css_classes=[] if ok else ["dim-label"]))
            rb.append(Gtk.Label(label=t("widgets/module_finder_dialog.py:" + ("exists" if ok else "absent")),
                                css_classes=["success" if ok else "error"]))   # visible d'un coup d'œil : existe / n'existe pas
            ex = icon_button("explain", css_classes=["flat"])   # explication par l'IA, sur le nom seul
            ex.connect("clicked", lambda _b, g=genre, n=nom: self._explain_ai(g, n))
            rb.append(ex)
            set_margins(rb, 6)
            row.set_child(rb)
            self.lb.append(row)
        if not res and getattr(self, "_brut", ""):   # rien de reconnu : montrer ce que l'IA a vraiment répondu
            self.lb.append(Gtk.Label(label=self._brut.strip()[:1500], xalign=0, wrap=True, selectable=True,
                                     css_classes=["dim-label"], margin_top=6, margin_start=6, margin_end=6))
        n = sum(ok for _k, ok in res)
        self.status.set_label(tf("widgets/module_finder_dialog.py:count", n, len(res)) if res else t("widgets/module_finder_dialog.py:none"))

    def _open_deps(self, *_):
        """Ouvre l'explorateur de dépendances (celui des constructeurs), sans lui transmettre de proposition : on y explore le module soi-même."""
        from .universal_builder_dialog import open_dependency_picker
        open_dependency_picker(self.get_transient_for() or self, self.project_root, log_callback=self.log, ai_engine=self.ai_engine)
        self.close()   # fenêtre modale : sinon elle resterait devant l'explorateur

    def _explain_ai(self, genre, nom):
        """Bouton « Expliquer » d'une proposition : l'IA l'explique si elle la connaît. Le nom seul est envoyé (jamais « py: » / « cmd: »)."""
        from ..ai_engine import AIExplainDialog
        AIExplainDialog(self, {"name": nom, "type": "other", "code": ""}, self.ai_engine,
                        initial_question=tf("widgets/module_finder_dialog.py:" + ("explain_q_cmd" if genre == "cmd" else "explain_q_py"), nom)).present()

    def _explain(self, _lb, row):
        """Un clic sur une proposition qui existe ouvre Expliquer sur sa vraie documentation / son vrai code."""
        if not row._ok:
            return
        genre, nom = row._k
        run_async(lambda: (get_command_doc_text(nom), "shell") if genre == "cmd" else (get_explain_source(nom)[0], "function"),
                  lambda r: open_explain_dialog(self, nom, r[1], r[0], self.ai_engine, log=self.log),
                  lambda e: self.status.set_label(str(e)))
