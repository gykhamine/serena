"""Deeper — outils de travail ajoutés au panneau de contexte (mixin de DeeperTab).

1 Copier tout le contexte en un bloc · 2 Estimation des jetons (alerte si énorme) · 3 Masquage des secrets
(clés API, jetons, mots de passe, clés privées) · 4 Compactage (espaces de fin, lignes vides en trop) ·
5 Retirer UN élément du contexte · 6 Consignes rapides (ajoutées en tête du prompt) · 7 Historique des
réponses ramenées (en ramener une à nouveau) · 8 Écart +/- lignes affiché avant de ramener · 9 Choix du
bloc de code quand la réponse en contient plusieurs · 10 Presse-papiers ajouté au contexte.
Prompt, consigne, nom du fichier puis contenu : ordre unique, voir _full().
"""
from __future__ import annotations
import difflib, re
from ..popover_borne import borner_popover
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Gdk, Adw
from ..i18n import t, tf

K = "widgets/deeper_extras.py:"
_CONSIGNES = ("explain", "fix", "refactor", "tests", "secure", "optimize")
_SECRETS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S),
    re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}"
               r"|AIza[0-9A-Za-z_-]{30,}|xox[baprs]-[A-Za-z0-9-]{10,})\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}"),
)
_SECRET_KV = re.compile(r"(?i)\b((?:api[_-]?key|secret|token|passw(?:or)?d|pwd)[\w-]*\s*[:=]\s*)([\"']?)[^\s\"',;]{4,}\2")
_JETONS_ALERTE = 30000


class LabelPrompt(str):
    """Étiquette de contexte (nom du fichier/bloc) qui porte aussi le prompt IA à l'origine du contexte.
    Reste un `str` ordinaire pour tout le reste de Deeper (titres, fusion par étiquette, zones)."""
    def __new__(cls, label, prompt=""):
        o = super().__new__(cls, label)
        o.prompt = (prompt or "").strip()
        return o


def _tete(label, consigne=""):
    p = "\n".join(x for x in (consigne, getattr(label, "prompt", "")) if x)
    return f"Prompt :\n```\n{p}\n```" if p else ""


def _full(label, text, consigne=""):
    """Texte à copier : prompt (+ consigne), puis nom du fichier, puis contenu."""
    corps = f"{label} :\n```\n{text}\n```" if label else text
    tete = _tete(label, consigne)
    return f"{tete}\n\n{corps}" if tete else corps


def masquer_secrets(text):
    n = 0
    for rx in _SECRETS:
        text, k = rx.subn("[SECRET MASQUÉ]", text)
        n += k
    text, k = _SECRET_KV.subn(lambda m: f"{m.group(1)}{m.group(2)}[SECRET MASQUÉ]{m.group(2)}", text)
    return text, n + k


def compacter(text):
    return re.sub(r"\n{3,}", "\n\n", "\n".join(l.rstrip() for l in text.splitlines())).strip("\n")


def ecart_lignes(ancien, nouveau):
    if not ancien or len(ancien) + len(nouveau) > 400_000:
        return None
    plus = moins = 0
    for l in difflib.unified_diff(ancien.splitlines(), nouveau.splitlines(), lineterm="", n=0):
        if l.startswith("+") and not l.startswith("+++"):
            plus += 1
        elif l.startswith("-") and not l.startswith("---"):
            moins += 1
    return plus, moins


class DeeperExtrasMixin:
    def _x_init(self):
        self._x_mask, self._x_compact, self._x_consigne, self._x_hist, self._x_tok = True, False, "", [], None

    # ── barre d'outils du panneau de contexte ───────────────────────────────
    def _extras_bar(self):
        from .deeper import _ib, _navbar, _hl
        mask = Gtk.ToggleButton(icon_name="dialog-password-symbolic", active=True, css_classes=["flat", "nav-icon-btn"],
                                tooltip_text=t(K + "mask"))
        compact = Gtk.ToggleButton(icon_name="format-indent-less-symbolic", css_classes=["flat", "nav-icon-btn"],
                                   tooltip_text=t(K + "compact"))
        mask.connect("toggled", lambda b: (setattr(self, "_x_mask", b.get_active()), _hl(b)))
        compact.connect("toggled", lambda b: (setattr(self, "_x_compact", b.get_active()), _hl(b), self._x_refresh()))
        _hl(mask)
        self._x_tok = Gtk.Label(css_classes=["dim-label"], tooltip_text=t(K + "tok_tip"))
        self._x_refresh()
        return _navbar(self._x_tok, mask, compact,
                       self._x_menu("document-edit-symbolic", t(K + "consigne_tip"), self._x_fill_consignes),
                       self._x_menu("document-open-recent-symbolic", t(K + "hist_tip"), self._x_fill_hist),
                       _ib("insert-text-symbolic", t(K + "clip_tip"), lambda *_: self._x_clip_ctx()),
                       _ib("edit-select-all-symbolic", t(K + "all_tip"), lambda *_: self._x_copy_all()))

    def _x_menu(self, icon, tip, fill):
        pop, box = Gtk.Popover(), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_top=4, margin_bottom=4,
                                          margin_start=4, margin_end=4)
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        sw = Gtk.ScrolledWindow(child=box, propagate_natural_width=True, propagate_natural_height=True,
                                min_content_width=160, min_content_height=60, max_content_height=480)
        pop.set_child(sw)
        pop.connect("show", lambda *_: fill(pop, box))
        return Gtk.MenuButton(icon_name=icon, tooltip_text=tip, popover=pop, css_classes=["flat", "nav-icon-btn"])

    @staticmethod
    def _x_vider(box):
        while (c := box.get_first_child()) is not None:
            box.remove(c)

    def _x_entree(self, box, pop, texte, cb):
        b = Gtk.Button(label=texte, css_classes=["flat"], halign=Gtk.Align.FILL)
        b.get_child().set_xalign(0)
        b.connect("clicked", lambda *_: (pop.popdown(), cb()))
        box.append(b)

    # ── 6 consignes rapides ─────────────────────────────────────────────────
    def _x_fill_consignes(self, pop, box):
        self._x_vider(box)
        self._x_entree(box, pop, t(K + "c_none"), lambda: self._x_set_consigne(""))
        for k in _CONSIGNES:
            txt = t(K + "c_" + k)
            self._x_entree(box, pop, txt, lambda x=txt: self._x_set_consigne(x))

    def _x_set_consigne(self, txt):
        self._x_consigne = txt
        self._status.set_text(tf(K + "c_set", txt) if txt else t(K + "c_off"))

    # ── 7 historique des réponses ramenées ──────────────────────────────────
    def _x_hist_add(self, text):
        self._x_hist = [h for h in self._x_hist if h != text][-9:] + [text]

    def _x_fill_hist(self, pop, box):
        self._x_vider(box)
        if not self._x_hist:
            box.append(Gtk.Label(label=t(K + "hist_empty"), css_classes=["dim-label"]))
        for h in reversed(self._x_hist):
            self._x_entree(box, pop, " ".join(h.split())[:60], lambda x=h: self._bring_send(x))

    # ── texte envoyé à l'IA : compactage + masquage + prompt/consigne/fichier/contenu ─
    def _x_prepare(self, text):
        if self._x_compact:
            text = compacter(text)
        if self._x_mask:
            text, n = masquer_secrets(text)
            if n:
                self._status.set_text(tf(K + "masked", n))
        return text

    def _x_text(self, label, text, force=False):
        body = self._x_prepare(text)
        if force or getattr(label, "prompt", "") or self._x_consigne:
            return _full(label, body, self._x_consigne)
        return body

    # ── 1 copier tout ───────────────────────────────────────────────────────
    def _x_copy_all(self):
        items = [(l, x) for l, x in self._items() if x]
        if not items:
            return
        tete = _tete(next((l for l, _ in items if getattr(l, "prompt", "")), ""), self._x_consigne)
        corps = "\n\n".join(_full(str(l), self._x_prepare(x)) for l, x in items)
        self._own = True
        Gdk.Display.get_default().get_clipboard().set(f"{tete}\n\n{corps}" if tete else corps)
        from gi.repository import GLib
        GLib.idle_add(setattr, self, "_own", False)
        self._status.set_text(t(K + "all_done"))

    # ── 2 jetons ────────────────────────────────────────────────────────────
    def _x_refresh(self):
        if self._x_tok is None:
            return
        n = sum(len(self._x_prepare_quiet(x)) for _, x in self._items()) // 4
        self._x_tok.set_text(tf(K + "tok", n))
        (self._x_tok.add_css_class if n > _JETONS_ALERTE else self._x_tok.remove_css_class)("error")
        self._x_tok.set_tooltip_text(t(K + "tok_warn") if n > _JETONS_ALERTE else t(K + "tok_tip"))

    def _x_prepare_quiet(self, text):
        return compacter(text) if self._x_compact else text

    # ── 5 retirer un élément ────────────────────────────────────────────────
    def _x_remove(self, label):
        self._ctx_src = [(l, x) for l, x in self._items() if l != label]
        self._fill_ctx()
        self._update_tab_title()

    # ── 10 presse-papiers → contexte ────────────────────────────────────────
    def _x_clip_ctx(self):
        def _done(c, res):
            try:
                txt = (c.read_text_finish(res) or "").strip()
            except Exception:
                txt = ""
            if not txt:
                self._status.set_text(t(K + "clip_empty"))
                return
            items = self._items()
            n = sum(1 for l, _ in items if l.startswith(t(K + "clip_label"))) + 1
            items.append((f"{t(K + 'clip_label')} {n}", txt))
            self._ctx_src = items
            self._fill_ctx()
            self._update_tab_title()
        Gdk.Display.get_default().get_clipboard().read_text_async(None, _done)

    # ── 8 écart avant de ramener ────────────────────────────────────────────
    def _x_diff(self, text):
        items = self._items()
        e = ecart_lignes(items[0][1], text) if items else None
        return tf(K + "diff", *e) if e else ""

    # ── 9 plusieurs blocs de code : lequel ramener ? ────────────────────────
    def _x_choose(self, text, cb):
        blocs = re.findall(r"```[^\n]*\n(.*?)```", text, re.S)
        if len(blocs) < 2:
            return False
        dlg = Adw.MessageDialog(transient_for=self.get_root(), heading=t(K + "pick_head"), body=t(K + "pick_body"))
        for i, b in enumerate(blocs):
            dlg.add_response(f"b{i}", tf(K + "pick_block", i + 1, len(b.strip().splitlines())))
        dlg.add_response("all", t(K + "pick_all"))
        dlg.add_response("__cancel__", t("widgets/deeper.py:g:928:39"))
        dlg.set_close_response("__cancel__")

        def _resp(d, r):
            d.close()
            if r == "all":
                cb(text)
            elif r.startswith("b"):
                cb(blocs[int(r[1:])].strip("\n"))
        dlg.connect("response", _resp)
        dlg.present()
        return True
