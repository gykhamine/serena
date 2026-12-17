"""Options de compilation d'un bloc .py (bloc card) — Serena
=====================================================================
Petite fenêtre flottante ouverte par les boutons « Compiler en .so / en binaire » d'une carte de bloc
(widgets/block_card.py). Les réglages sont ceux du déployeur (scripts/compiler_vers_so.py) ; le .py d'origine
n'est JAMAIS supprimé ici (compilation sur place, source gardée). Réglages gardés pour la session.
Textes : clés i18n `widgets/block_compile_options.py:opt:<nom>` (patchs/block_compile_options.py).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..popover_borne import borner_popover
import shlex
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ..i18n import t
from ..config import set_margins

_K = "widgets/block_compile_options.py:opt:"
_DEFAUT = {"lto": False, "docstrings": False, "strip": True, "saute": True, "extra": ""}
_session = dict(_DEFAUT)   # dernières options choisies (durée de la session)


def args_nuitka(opts: dict) -> list[str]:
    """Arguments Nuitka correspondant aux options (extra : analysé comme une ligne de commande)."""
    a = []
    if opts.get("lto"):
        a.append("--lto=yes")
    if opts.get("docstrings"):
        a.append("--python-flag=no_docstrings")
    try:
        a += shlex.split(opts.get("extra") or "")
    except ValueError:
        signaler_erreur()
    return a


def demander_options(ancre: Gtk.Widget, exe: bool, on_run, choisir_cible: bool = False) -> None:
    """Affiche les options sous le bouton `ancre` ; `on_run(opts)` est appelé au clic sur Compiler."""
    pop = Gtk.Popover()
    borner_popover(pop)   # ne dépasse jamais la fenêtre
    pop.set_parent(ancre)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    set_margins(box, 10)
    cases = {}
    radios = {}
    if choisir_cible:   # bouton de la barre : le choix .so / binaire se fait ici
        r_so = Gtk.CheckButton(label=t(_K + "cible_so"), active=not _session.get("exe", False))
        r_exe = Gtk.CheckButton(label=t(_K + "cible_exe"), active=bool(_session.get("exe", False)))
        r_exe.set_group(r_so)
        r_so.set_tooltip_text(t(_K + "cible_so_tip")); r_exe.set_tooltip_text(t(_K + "cible_exe_tip"))
        box.append(r_so); box.append(r_exe); box.append(Gtk.Separator())
        radios = {"so": r_so, "exe": r_exe}
    for cle, defaut in (("lto", "lto"), ("docstrings", "docstrings"), ("strip", "strip"), ("saute", "saute")):
        if exe and cle == "saute" and not choisir_cible:
            continue   # un binaire est toujours reconstruit
        c = Gtk.CheckButton(label=t(_K + cle), active=bool(_session[cle]))
        c.set_tooltip_text(t(_K + cle + "_tip"))
        box.append(c); cases[cle] = c
    extra = Gtk.Entry(text=_session["extra"], placeholder_text=t(_K + "extra"))
    extra.set_tooltip_text(t(_K + "extra_tip"))
    box.append(extra)
    go = Gtk.Button(icon_name="media-playback-start-symbolic", css_classes=["suggested-action"])
    go.set_tooltip_text(t(_K + "run"))

    def lancer(*_):
        opts = {k: c.get_active() for k, c in cases.items()}
        if radios:
            opts["exe"] = radios["exe"].get_active()
        opts.setdefault("saute", False)
        opts["extra"] = extra.get_text().strip()
        _session.update(opts)
        pop.popdown()
        on_run(opts)
    go.connect("clicked", lancer)
    box.append(go)
    pop.set_child(box)
    pop.connect("closed", lambda p: GLib.idle_add(p.unparent))
    pop.popup()
