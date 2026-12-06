"""Manuel système — le livre des docstrings Python et des pages man/help du système (bouton 📖 de la barre d'activité).

Ce n'est PAS un second explorateur : c'est l'explorateur de dépendances (UniversalBuilderDialog) restreint à Python (modules installés)
et aux commandes — même parcours (source -> module -> classe -> méthode, ou commande), même recherche, même retour en arrière — dont
l'onglet « Paramètres » (construction d'un appel) est remplacé par l'onglet « Manuel » :

  • Python : `obj.__doc__` de l'élément choisi, nettoyé et mis en forme (widgets/doc_blocs.py) ;
  • commande : `man` ou `help` au choix (la même ligne de choix que l'explorateur) ; AUCUNE exécution de la commande elle-même ;
  • le texte est découpé en blocs (section, option, paramètre) ; chaque bloc a son bouton « Traduire par IA » vers la langue indiquée,
    pour ne jamais envoyer toute une page à l'IA (lent) — « Traduire tout » ne traduit que les blocs affichés.

  • paquets système : si la commande `rpm` existe, un 3e onglet « Paquets système » (widgets/manuel_paquets.py, commandes dans rpm_systeme.py)
    liste les paquets RPM installés (dnf list) et, pour le paquet choisi, ses explications (rpm -qi), sa documentation (rpm -qd) et ses
    fichiers installés avec droits, propriétaire, taille, date, type et chemin (rpm -q --qf) — lecture seule ; les explications ont leur bouton « Traduire par IA ».

  • mots-clés : un onglet « Mots-clés » (widgets/manuel_mots_cles.py, données dans mots_cles.py) — dictionnaire Python / JavaScript / C / C++ :
    mot-clé, signification, cas d'usage et correspondance dans les autres langages, chaque ligne avec son bouton « Traduire par IA ».

Rien ne se lit tout seul : importer un module pour lire son `__doc__` (ou lancer `man`) est un geste explicite (bouton de lecture).
"""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gtk, GLib, Pango

from .. import rpm_systeme
from ..async_utils import run_async
from ..callable_operation import LANG_COMMAND
from ..config import set_margins
from ..i18n import t, tf, current_language
from ..ui_icons import icon_button, tab_label_box
from .doc_blocs import blocs_commande, blocs_docstring
from .external_module_inspector import resolve_dotted_path
from .manuel_mots_cles import MotsClesPage
from .manuel_paquets import PaquetsSystemePage
from .shell_command_analyzer import get_command_man_text, get_command_builtin_help
from .universal_builder_dialog import UniversalBuilderDialog

PAGE = 60   # blocs affichés d'un coup (une page man géante compte des milliers de blocs)
_NOMS = {"fr": "français", "en": "English", "es": "español", "de": "Deutsch", "it": "italiano", "pt": "português"}
_ROLE = ("Tu es un traducteur technique. Traduis fidèlement en {langue} le texte de la DEMANDE (extrait d'un manuel ou d'une docstring). "
         "Conserve tels quels les noms de commandes, d'options, de paramètres, de fonctions, les chemins et le code ; garde la structure et "
         "les retours à la ligne. Réponds UNIQUEMENT par la traduction, sans commentaire ni explication.")
_derniere_langue = ""   # langue cible choisie, gardée d'une ouverture à l'autre


def chemin_pointe(op) -> str:
    """Chemin pointé réel d'une opération Python (module, classe ou méthode), tel que l'explorateur l'a listé."""
    e = op.extra or {}
    if e.get("_is_module_node"):
        return op.symbol
    if e.get("_is_class_node"):
        return f"{e.get('_class_module') or op.module}.{op.symbol}"
    return ".".join(x for x in (op.module, op.parent, op.symbol) if x)


def doc_python(op) -> str:
    """`__doc__` de l'élément (résolution réelle du chemin pointé, comme le reste de l'explorateur) ; "" s'il n'en a pas."""
    return resolve_dotted_path(chemin_pointe(op))[0].__doc__ or ""


class ManuelSystemeDialog(UniversalBuilderDialog):
    def __init__(self, parent=None, project_root=None, log_callback=None, ai_engine=None):
        super().__init__(parent, project_root, log_callback=log_callback, ai_engine=ai_engine,
                         sources=["py_installed", "commands_path"], title=t("widgets/manuel_systeme.py:title"))
        self._gen, self._cache, self._cartes, self._reste, self._textes, self._btn_plus, self._mono = 0, {}, [], [], {}, None, False
        self._titre = Gtk.Label(label=t("widgets/manuel_systeme.py:hint"), xalign=0, wrap=True, css_classes=["title-2"])
        self._meta = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        self._info = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        self._doc_source_row.get_parent().remove(self._doc_source_row)   # help / man : la ligne de choix de l'explorateur, déplacée ici
        self._langue = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/manuel_systeme.py:lang_ph"),
                                 text=_derniere_langue or _NOMS.get(current_language(), current_language()))
        tout = Gtk.Button(label=t("widgets/manuel_systeme.py:translate_all"), tooltip_text=t("widgets/manuel_systeme.py:translate_all_tip"),
                          css_classes=["suggested-action"])
        tout.connect("clicked", lambda *_: self._traduire(list(self._cartes)))
        trad = Gtk.Box(spacing=6)
        for w in (Gtk.Label(label=t("widgets/manuel_systeme.py:lang")), self._langue, tout):
            trad.append(w)
        self._blocs = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(page, 8)
        for w in (self._titre, self._meta, self._doc_source_row, trad, self._info,
                  Gtk.ScrolledWindow(child=self._blocs, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)):
            page.append(w)
        self._main_nb.remove_page(self._main_nb.page_num(self._right_page))   # « Paramètres » (construire un appel) n'a pas de sens ici
        self._main_nb.insert_page(page, tab_label_box("help-contents-symbolic", t("widgets/manuel_systeme.py:tab")), 1)
        if rpm_systeme.disponible():   # paquets RPM installés (dnf / rpm) : onglet ajouté à la suite, rien d'existant n'est remplacé
            self._main_nb.append_page(PaquetsSystemePage(self.ai_engine), tab_label_box("package-x-generic-symbolic", t("widgets/manuel_paquets.py:tab")))
        self._main_nb.append_page(MotsClesPage(self.ai_engine), tab_label_box("accessories-dictionary-symbolic", t("widgets/manuel_mots_cles.py:tab")))   # dictionnaire des mots-clés Python / JavaScript / C / C++
        self._btn_explain.set_tooltip_text(t("widgets/manuel_systeme.py:read_tip"))   # le bouton d'explication devient « lire le manuel »

    # ── parcours : celui de l'explorateur, sans rien exécuter ──────────────────────────────────────────────────────

    def _expand_command(self, op):
        """Une commande se sélectionne sans être lancée (l'explorateur lance `--help` pour en extraire les options : inutile ici)."""
        GLib.idle_add(self._show_operation, op)

    def _show_operation(self, op):
        e = op.extra or {}
        self._selected_op = op
        self._registry.register(op)
        self._btn_explain.set_sensitive(True)
        self._btn_explore.set_visible(bool(e.get("_is_module_node") or e.get("_is_class_node")))
        self._set_status(op.symbol)

    def _clear_detail(self):
        super()._clear_detail()
        self._gen += 1
        self._vider()
        self._titre.set_label(t("widgets/manuel_systeme.py:hint"))
        self._meta.set_label("")
        self._info.set_label("")
        self._doc_source_row.set_visible(False)

    def _on_explain(self, *_):
        """Bouton de lecture : l'unique geste qui lit le manuel de l'élément choisi (import du module, ou man/help de la commande)."""
        op = self._selected_op
        if op is None:
            return
        self._gen += 1
        gen, cmd = self._gen, op.language == LANG_COMMAND
        self._vider()
        self._textes = {}
        self._titre.set_label(f"{op.parent} › {op.symbol}" if op.parent else op.symbol)
        self._meta.set_label(t("widgets/manuel_systeme.py:meta_cmd") if cmd else tf("widgets/manuel_systeme.py:meta_py", chemin_pointe(op)))
        self._doc_source_row.set_visible(cmd)
        self._info.set_label(t("widgets/manuel_systeme.py:loading"))
        self._main_nb.set_current_page(1)
        erreur = lambda exc: gen == self._gen and self._info.set_label(tf("widgets/manuel_systeme.py:err", exc))
        if cmd:
            run_async(lambda: (get_command_man_text(op.symbol), get_command_builtin_help(op.symbol)),
                      lambda r: self._cmd_pret(gen, *r), erreur)
        else:
            run_async(lambda: doc_python(op), lambda txt: self._afficher(gen, blocs_docstring(txt), False, t("widgets/manuel_systeme.py:no_doc_py")), erreur)

    # ── commandes : man / help ─────────────────────────────────────────────────────────────────────────────────────

    def _cmd_pret(self, gen, man, aide):
        if gen != self._gen:
            return
        self._textes = {"man": man, "help": aide}
        self._doc_src_man.set_sensitive(bool(man))
        self._doc_src_help.set_sensitive(bool(aide))
        (self._doc_src_man if man or not aide else self._doc_src_help).set_active(True)   # man par défaut, sinon help
        self._afficher_cmd()

    def _on_doc_source_changed(self, *_):
        """Radio help / man : bascule instantanée, les deux textes sont déjà lus."""
        if self._textes:
            self._afficher_cmd()

    def _afficher_cmd(self):
        cle = "man" if self._doc_src_man.get_active() else "help"
        self._afficher(self._gen, blocs_commande(self._textes.get(cle, "")), True, t("widgets/manuel_systeme.py:no_doc_cmd"))

    # ── blocs ──────────────────────────────────────────────────────────────────────────────────────────────────────

    def _vider(self):
        while (c := self._blocs.get_first_child()):
            self._blocs.remove(c)
        self._cartes, self._reste, self._btn_plus = [], [], None

    def _afficher(self, gen, blocs, mono, vide):
        if gen != self._gen:
            return
        self._vider()
        self._reste, self._mono = list(blocs), mono
        self._info.set_label(tf("widgets/manuel_systeme.py:count", len(blocs)) if blocs else vide)
        self._plus()

    def _plus(self, *_):
        """Affiche les PAGE blocs suivants."""
        if self._btn_plus is not None:
            self._blocs.remove(self._btn_plus)
            self._btn_plus = None
        for titre, corps in self._reste[:PAGE]:
            self._carte(titre, corps)
        self._reste = self._reste[PAGE:]
        if self._reste:
            self._btn_plus = Gtk.Button(label=tf("widgets/manuel_systeme.py:more", len(self._reste)), css_classes=["flat"])
            self._btn_plus.connect("clicked", self._plus)
            self._blocs.append(self._btn_plus)

    def _carte(self, titre, corps):
        carte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=["card"])
        set_margins(carte, 8)
        btn = icon_button("translate_ai", css_classes=["flat"])
        tete = Gtk.Box(spacing=6)
        tete.append(Gtk.Label(label=titre, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END, css_classes=["heading"]))
        tete.append(btn)
        orig = Gtk.Label(label=corps, xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True,
                         css_classes=["monospace"] if self._mono else [])
        trad = Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, visible=False, css_classes=["accent"])
        for w in (tete, orig, trad):
            carte.append(w)
        entree = (corps, trad, btn)
        self._cartes.append(entree)
        btn.connect("clicked", lambda *_: self._traduire([entree]))
        self._blocs.append(carte)

    # ── traduction par IA, bloc par bloc ───────────────────────────────────────────────────────────────────────────

    def _traduire(self, cartes):
        """Envoie à l'IA, un par un, les blocs donnés (jamais la page entière) ; chaque traduction apparaît dès qu'elle arrive."""
        global _derniere_langue
        langue = self._langue.get_text().strip()
        if not self.ai_engine:
            return self._info.set_label(t("widgets/manuel_systeme.py:no_ai"))
        if not langue:
            return self._langue.grab_focus()
        _derniere_langue, gen = langue, self._gen
        for _corps, trad, btn in cartes:
            btn.set_sensitive(False)
            trad.set_visible(True)
            trad.set_label(t("widgets/manuel_systeme.py:busy"))

        def travail():
            for corps, trad, btn in cartes:
                if gen != self._gen:   # l'utilisateur est passé à un autre élément : on arrête d'interroger l'IA
                    return
                try:
                    if (langue.lower(), corps) not in self._cache:
                        rep = self.ai_engine.process_modification("other", "", corps, mode="business_process", custom_role=_ROLE.format(langue=langue))
                        if not rep:
                            raise RuntimeError(t("widgets/manuel_systeme.py:failed"))
                        self._cache[(langue.lower(), corps)] = rep.strip()   # même bloc, même langue : jamais redemandé
                    res = self._cache[(langue.lower(), corps)]
                except Exception as exc:
                    res = f"⚠ {exc}"
                GLib.idle_add(self._poser, gen, trad, btn, res)
        run_async(travail)

    def _poser(self, gen, trad, btn, res):
        if gen == self._gen:
            trad.set_label(res)
            btn.set_sensitive(True)


def open_manuel_systeme(parent, project_root, log_callback=None, ai_engine=None):
    """Ouvre le manuel système (même mécanisme que open_dependency_picker : page du stack, pas une fenêtre séparée)."""
    dlg = ManuelSystemeDialog(parent, project_root, log_callback=log_callback, ai_engine=ai_engine)
    dlg.present(parent)
    return dlg
