"""Thème unifié (couleur de texte bleue + état « sélectionné » explicite), chargé à priorité USER.
Les règles visent tous les widgets de texte GTK4 : champs, barres de recherche/URL, vues de texte, labels, lignes de liste."""
from __future__ import annotations

from .erreurs import journaliser_erreur, signaler_erreur
import colorsys
import os
import re
import subprocess
from pathlib import Path

BLEU = "#5b9dd9"          # texte par défaut
BLEU_ETAT = "#a8d4ff"     # texte survolé / actif / focus
SEL_BG = "#ffffff"       # thème SOMBRE : fond d'un texte sélectionné = blanc (net sur une interface noire)
SEL_FG = "#000000"       # thème SOMBRE : texte sélectionné = noir sur fond blanc (le texte normal est blanc : jamais blanc sur blanc)
SEL_BG_CLAIR = "#1a1c1f" # thème CLAIR : fond sélectionné = noir (texte normal noir -> sélection : fond noir, texte bleu clair)
SEL_FG_CLAIR = "#a8d4ff" # thème CLAIR : texte sélectionné = bleu clair (comme avant : « noir bleu »)
TEXTE = "#ffffff"        # thème SOMBRE : TOUT le texte est blanc (interface, terminal, panneaux)
TEXTE_CLAIR = "#000000"  # thème CLAIR : TOUT le texte est noir
ACCENT_BG = "#a8d4ff"    # accent de l'interface (boutons, interrupteurs) : inchangé, distinct de la sélection

# ── Thème CLAIR : même feuille que le thème sombre, couleurs reportées en inversant les contrastes ─────────────────
# Le thème sombre reste la référence (jamais modifié) ; le thème blanc en est DÉRIVÉ au chargement (aucune feuille dupliquée).
_FIXES_CLAIR = {"#1a1c1f": "#ffffff", "#202327": "#f4f5f7"}   # fond de base -> blanc ; panneaux -> gris très pâle
LUM_TEXTE_MAX = 0.32   # luminosité maximale d'un texte en thème clair (teinte gardée, seulement plus foncé)
_RE_COULEUR = re.compile(r"((?<![\w-])color:\s*)?#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?(?![0-9a-zA-Z])")   # groupe 1 = « color: » (texte ; pas background-color / border-color)
_RE_HEX = re.compile(r"#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?(?![0-9a-zA-Z])")


def _clair(h: str, texte: bool = False) -> str:
    """Couleur « #rrggbb » du thème sombre -> son inverse pour fond blanc. texte=True (coloration de code) : on ne fait
    qu'assombrir les teintes (teinte gardée, luminosité plafonnée à LUM_TEXTE_MAX) pour rester lisible sur blanc."""
    h = h.lower()
    if not texte and h in _FIXES_CLAIR:
        return _FIXES_CLAIR[h]
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    teinte, lum, sat = colorsys.rgb_to_hls(r, g, b)
    lum = min(lum, LUM_TEXTE_MAX) if texte else (1 - 0.6 * lum if lum < 0.3 else 0.82 * ((1 - lum) / 0.7) ** 1.6)
    if not texte and sat > 0.4:
        lum = min(lum, 0.36)   # teintes vives (vert, jaune, rouge d'état) : assez foncées pour se lire sur blanc
    return "#%02x%02x%02x" % tuple(round(c * 255) for c in colorsys.hls_to_rgb(teinte, lum, sat))


def _clair_texte_css(h: str) -> str:
    """Couleur de TEXTE d'une feuille CSS sombre -> thème blanc : inversion habituelle, puis encore plus foncée
    (même teinte, même saturation) pour un bon contraste sur blanc."""
    r, g, b = (int(c[i:i + 2], 16) / 255 for c in (_clair(h),) for i in (1, 3, 5))
    teinte, lum, sat = colorsys.rgb_to_hls(r, g, b)
    lum = min(lum * 0.7, 0.20)   # 2026-11-22 : encore plus foncé (0,85/0,30 restait pâle sur écran peu contrasté : noms de blocs, explorateur, terminal)
    return "#%02x%02x%02x" % tuple(round(c * 255) for c in colorsys.hls_to_rgb(teinte, lum, sat))


def vers_clair(css: str) -> str:
    """Feuille CSS GTK sombre -> même feuille en thème blanc (fonds sombres -> blancs, textes clairs -> foncés, accents
    assombris, canal alpha conservé). Les couleurs de TEXTE (« color: #hex ») sont encore plus foncées que les autres."""
    def _un(m):
        if m.group(1):   # « color: #hex » : texte
            return m.group(1) + _clair_texte_css("#" + m.group(2)) + (m.group(3) or "")
        return _clair("#" + m.group(2)) + (m.group(3) or "")
    css = _RE_COULEUR.sub(_un, css)
    # Sélection sombre (fond blanc + texte bleu profond, éventuel contour) -> thème clair : fond bleu franc + texte blanc.
    # Les couleurs ayant déjà été converties plus haut, on reconnaît la paire sur ses valeurs converties.
    sel = re.compile(r"(background-color:\s*)%s(;[^{}]*?color:\s*)%s" % (_clair("#ffffff"), _clair_texte_css(SEL_FG)))
    css = sel.sub(r"\g<1>%s\g<2>%s" % (SEL_BG_CLAIR, SEL_FG_CLAIR), css)
    # contour d'une ligne sélectionnée : de la couleur du fond (aucun filet noir/bleu autour)
    return re.sub(r"(background-color:\s*%s;\s*)border-color:\s*[^;]+;" % SEL_BG_CLAIR, r"\g<1>border-color: %s;" % SEL_BG_CLAIR, css)


_repli_sombre = None   # résultat mémorisé de _sombre_par_repli() (None = pas encore calculé)


def _forcage_env():
    """GY_THEME=dark|sombre -> True ; light|clair -> False ; sinon (ou « system ») None : on suit le système."""
    v = os.environ.get("GY_THEME", "").strip().lower()
    return True if v in ("dark", "sombre") else (False if v in ("light", "clair") else None)


def _sombre_par_repli() -> bool:
    """Le système est-il en sombre alors que libadwaita ne le sait pas ? (session sans portail org.freedesktop.appearance,
    KDE/XFCE/Cinnamon, thème GTK « …-dark », GTK_THEME, kdeglobals). Sert quand Adw dit « clair » à tort."""
    if "dark" in os.environ.get("GTK_THEME", "").lower():
        return True
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gtk
        st = Gtk.Settings.get_default()
        if st is not None and (st.get_property("gtk-application-prefer-dark-theme")
                               or "dark" in (st.get_property("gtk-theme-name") or "").lower()):
            return True
    except Exception:  # noqa: BLE001
        journaliser_erreur()
    for cle in ("color-scheme", "gtk-theme"):
        try:
            sortie = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", cle], capture_output=True, text=True, timeout=1).stdout.lower()
            if "prefer-dark" in sortie or (cle == "gtk-theme" and "dark" in sortie):
                return True
        except Exception:  # noqa: BLE001
            signaler_erreur()
    try:
        kde = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kdeglobals"
        if kde.is_file() and "dark" in kde.read_text(encoding="utf-8", errors="ignore").lower().split("colorscheme=", 1)[-1][:40]:
            return True
    except Exception:  # noqa: BLE001
        signaler_erreur()
    return False


_GSETTINGS_SCHEMA = "org.gnome.desktop.interface"
_systeme = None   # (« sombre » | « clair » | None, source) mémorisé ; None = pas encore détecté. Mis à jour par _surveiller_systeme().


def _lire_gsettings(cle: str) -> str:
    """Valeur brute de « gsettings get org.gnome.desktop.interface <cle> » dans la session de l'utilisateur RÉEL.
    Fedora : `gsettings get org.gnome.desktop.interface color-scheme` -> 'prefer-dark' | 'prefer-light' | 'default'.
    Si l'appli tourne en root (sudo), gsettings lirait les réglages DE ROOT (toujours « default » = clair) : on exécute donc
    la commande sous l'identité de l'utilisateur de la session graphique, avec son bus de session. Chaîne vide si illisible."""
    try:
        return subprocess.run(_cmd_gsettings("get", _GSETTINGS_SCHEMA, cle), capture_output=True, text=True, timeout=2).stdout.strip().strip("'").lower()
    except Exception:  # noqa: BLE001 — pas de gsettings / runuser : on passe à la source suivante
        return ""


def _cmd_gsettings(*args) -> list:
    """Commande « gsettings <args> » ; en root, exécutée sous l'identité de l'utilisateur de la session graphique (son bus, son HOME)."""
    cmd = ["gsettings", *args]
    try:
        if os.geteuid() == 0:
            from .config import get_graphical_session_user
            import pwd
            uid, nom = get_graphical_session_user()
            if nom and uid:
                cmd = ["runuser", "-u", nom, "--", "env", f"HOME={pwd.getpwuid(uid).pw_dir}", f"XDG_RUNTIME_DIR=/run/user/{uid}",
                       f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus"] + cmd
    except Exception:  # noqa: BLE001
        journaliser_erreur()
    return cmd


_moniteur = None   # processus « gsettings monitor » (un seul)


def _demarrer_moniteur() -> None:
    """Réaction INSTANTANÉE (comme Nautilus) : « gsettings monitor org.gnome.desktop.interface » écrit une ligne à chaque
    changement de réglage ; dès que color-scheme ou gtk-theme bouge, on réévalue et on repose le thème. Le minuteur de 3 s
    (_surveiller_systeme) reste en filet de sécurité si le moniteur meurt ou si la session n'a pas de gsettings."""
    global _moniteur
    if _moniteur is not None:
        return
    import atexit
    import threading
    try:
        _moniteur = subprocess.Popen(_cmd_gsettings("monitor", _GSETTINGS_SCHEMA), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except Exception:  # noqa: BLE001 — pas de gsettings : le minuteur suffit
        return
    atexit.register(lambda: _moniteur.terminate() if _moniteur and _moniteur.poll() is None else None)

    def _lire():
        proc = _moniteur
        for ligne in proc.stdout:
            if "color-scheme" in ligne or "gtk-theme" in ligne:
                _verifier_systeme()
    threading.Thread(target=_lire, daemon=True).start()


def _detecter_systeme():
    """Interroge le SYSTÈME lui-même (avant toute question à libadwaita). Retourne (« sombre » | « clair » | None, source).
    1) GTK_THEME  2) gsettings color-scheme (prefer-dark / prefer-light)  3) gsettings gtk-theme (« …-dark »)
    None = le système ne dit rien d'exploitable : on laisse la main à Adw puis aux replis (Gtk.Settings, KDE)."""
    gtk = os.environ.get("GTK_THEME", "")
    if gtk:
        return ("sombre" if "dark" in gtk.lower() else "clair"), f"GTK_THEME={gtk}"
    cs = _lire_gsettings("color-scheme")
    if "prefer-dark" in cs:
        return "sombre", "gsettings color-scheme=prefer-dark"
    if "prefer-light" in cs:
        return "clair", "gsettings color-scheme=prefer-light"
    th = _lire_gsettings("gtk-theme")   # color-scheme « default » (ou absent) : le nom du thème GTK tranche (Adwaita-dark, Yaru-dark…)
    if th:
        return ("sombre" if "dark" in th else "clair"), f"gsettings gtk-theme={th}" + (f" (color-scheme={cs})" if cs else "")
    return None, "gsettings illisible"


def _systeme_courant():
    global _systeme
    if _systeme is None:
        _systeme = _detecter_systeme()
    return _systeme


def _verifier_systeme() -> None:
    """Relit le thème du système ; s'il a changé, réaligne libadwaita et repose toutes les feuilles (dans la boucle GTK).
    À appeler depuis un thread (la lecture lance gsettings) : jamais de blocage de l'interface."""
    global _systeme
    nouveau = _detecter_systeme()
    if _systeme is not None and nouveau[0] == _systeme[0]:
        return
    from gi.repository import GLib

    def _appliquer():
        global _systeme
        _systeme = nouveau
        import sys
        print(f"[theme] changement détecté -> {'CLAIR' if est_clair() else 'SOMBRE'} ({nouveau[1]})", file=sys.stderr)
        _reglages_changes()
        return False
    GLib.idle_add(_appliquer)


def _surveiller_systeme(*_a) -> bool:
    """Filet de sécurité : toutes les 3 s, relecture du thème dans un thread (en plus du moniteur instantané)."""
    import threading
    threading.Thread(target=_verifier_systeme, daemon=True).start()
    return True   # le minuteur GLib continue


def est_clair() -> bool:
    """Vrai si le thème du système est clair. Ordre : GY_THEME (forçage) > SYSTÈME (gsettings color-scheme / gtk-theme, lus
    dans la session de l'utilisateur réel même en root) > Adw.StyleManager > repli thème GTK / KDE. Sombre = thème historique."""
    f = _forcage_env()
    if f is not None:
        return not f
    sys_theme = _systeme_courant()[0]
    if sys_theme is not None:
        return sys_theme == "clair"
    try:
        import gi
        gi.require_version("Adw", "1")
        from gi.repository import Adw
        g = Adw.StyleManager.get_default()
        if g.get_dark():
            return False
        if not g.get_system_supports_color_schemes():
            global _repli_sombre
            if _repli_sombre is None:
                _repli_sombre = _sombre_par_repli()
            return not _repli_sombre
        return True
    except Exception:  # noqa: BLE001 — sans Adw : thème historique
        return False


def nom_schema() -> str:
    """Schéma GtkSourceView du thème courant (legal/gtksource_schemes/gy-dark.xml ou gy-light.xml)."""
    return "gy-light" if est_clair() else "gy-dark"


def couleur_texte() -> str:
    """Couleur du texte normal pour les rendus hors CSS (cellules d'arbre…) : noir en thème blanc, blanc en thème noir."""
    return TEXTE_CLAIR if est_clair() else TEXTE


def couleurs_selection() -> tuple[str, str]:
    """(fond, texte) d'une ligne ou d'un texte sélectionné du thème courant (mêmes valeurs que css_unifie)."""
    return (SEL_BG_CLAIR, SEL_FG_CLAIR) if est_clair() else (SEL_BG, SEL_FG)


def fond_survol_arbre() -> str:
    """Fond d'une ligne d'arbre survolée : bleu très sombre en thème noir, bleu très pâle en thème blanc."""
    return "#dbe9f5" if est_clair() else "#10222e"


def css_unifie(clair: bool = False) -> str:
    """Feuille de sélection/accents. clair=False : thème sombre (historique) ; clair=True : thème blanc, sélection inversée."""
    sb, sf = (SEL_BG_CLAIR, SEL_FG_CLAIR) if clair else (SEL_BG, SEL_FG)
    bl, be, ab, af = (_clair_texte_css(BLEU), TEXTE_CLAIR, vers_clair(BLEU), "#ffffff") if clair \
        else (BLEU, TEXTE, ACCENT_BG, "#0b0d10")
    return f"""
@define-color theme_selected_bg_color {sb};
@define-color theme_selected_fg_color {sf};
@define-color accent_bg_color {ab};
@define-color accent_fg_color {af};
@define-color accent_color {bl};

/* GTK4 n'accepte PAS « !important » (déclaration rejetée) : la priorité USER du fournisseur suffit à passer devant tout le reste.
   Sélection de texte : mêmes couleurs partout, avec ou sans focus, avec ou sans survol */
selection, selection:focus-within, selection:backdrop,
text selection, text selection:focus-within,
entry selection, entry text selection, entry:focus text selection, entry:hover text selection,
entry.search-entry text selection, searchentry text selection, entryrow text selection,
textview text selection, textview:focus text selection, textview:hover text selection,
.view text selection, .view selection, label selection, label:hover selection {{
    background-color: {sb};
    color: {sf};
    -gtk-secondary-caret-color: {sf};
}}
entry, text, textview text, .view text {{
    caret-color: {be};
}}

/* Lignes sélectionnées : même inversion */
row:selected, row:selected:hover, row:selected:focus,
listbox row:selected, treeview.view:selected, treeview.view row:selected {{
    background-color: {sb};
    color: {sf};
}}
row:selected label, listbox row:selected label {{
    color: {sf};
}}
/* Enfants d'une ligne sélectionnée : sans fond propre, sinon le fond des box/labels (styles.py) recouvre le blanc */
row:selected box, row:selected label, row:selected image, row:selected > *,
list > row:selected box, list > row:selected label, list > row:selected:hover box, list > row:selected:hover label,
list > row:nth-child(even):selected box, list > row:nth-child(even):selected label,
listbox row:selected box, listbox row:selected label {{
    background-color: transparent;
    color: {sf};
}}
"""

# Contenu web (WebKit) : sélection explicite aussi dans les pages. Niveau USER sans : une page qui
# définit elle-même ::selection garde son rendu (le navigateur sert à tester ses propres sites), les autres
# reçoivent la sélection unifiée. La couleur du texte des pages n'est PAS forcée (contenu de l'utilisateur).
WEB_CSS = f"::selection{{background:{SEL_BG};color:{SEL_FG}}}input::selection,textarea::selection{{background:{SEL_BG};color:{SEL_FG}}}"
WEB_CSS_CLAIR = WEB_CSS.replace(SEL_BG, SEL_BG_CLAIR).replace(SEL_FG, SEL_FG_CLAIR)
_webkit_branche = False


def brancher_webkit() -> bool:
    """Injecte WEB_CSS dans TOUT WebView créé ensuite (un seul point : le constructeur de WebKit.WebView),
    sans toucher aux ~15 endroits qui créent des vues. Sans effet si WebKit n'est pas chargé."""
    global _webkit_branche
    import sys
    wk = sys.modules.get("gi.repository.WebKit") or sys.modules.get("gi.repository.WebKit2")
    if _webkit_branche or wk is None:
        return _webkit_branche
    try:
        WV, orig = wk.WebView, wk.WebView.__init__

        def __init__(self, *a, **k):
            orig(self, *a, **k)
            try:
                from .config import appliquer_rendu_webkit_sans_gel
                appliquer_rendu_webkit_sans_gel(self, wk)   # pas de gel de l'interface au défilement (voir config.force_webkit_sans_gel)
                from .config import brancher_recuperation_webkit
                brancher_recuperation_webkit(self)   # page rechargée seule si son processus web s'arrête
            except Exception:  # noqa: BLE001
                signaler_erreur()
            try:
                from .anti_glisser import SCRIPT_WEB
                ucm = self.get_user_content_manager()
                if not getattr(ucm, "_gy_anti_glisser", False):
                    ucm.add_script(wk.UserScript.new(SCRIPT_WEB, wk.UserContentInjectedFrames.ALL_FRAMES,
                                                     wk.UserScriptInjectionTime.START, None, None))
                    ucm._gy_anti_glisser = True
            except Exception:  # noqa: BLE001
                signaler_erreur()
            try:
                ucm = self.get_user_content_manager()
                if not getattr(ucm, "_gy_sel_css", False):
                    ucm.add_style_sheet(wk.UserStyleSheet.new(WEB_CSS_CLAIR if est_clair() else WEB_CSS, wk.UserContentInjectedFrames.ALL_FRAMES,
                                                              wk.UserStyleLevel.USER, None, None))
                    ucm._gy_sel_css = True
            except Exception:  # noqa: BLE001 — jamais bloquer l'ouverture d'une page
                signaler_erreur()

        WV.__init__ = __init__
        _webkit_branche = True
    except Exception:  # noqa: BLE001
        signaler_erreur()
    return _webkit_branche


import weakref
_TAMPONS = weakref.WeakSet()   # tampons GtkSource à re-peindre quand le thème change
_RAPPELS_THEME = []   # fonctions() appelées à chaque changement de thème (couleurs de TextTag fixes, ex. journal du terminal) ; elles renvoient False pour se retirer


def au_changement_theme(rappel) -> None:
    """Inscrit rappel() : rappelé à chaque changement de thème, jusqu'à ce qu'il renvoie False."""
    _RAPPELS_THEME.append(rappel)


SCHEMA_SOURCE = "gy-dark"   # schéma GtkSourceView (legal/gtksource_schemes/gy-dark.xml) : Adwaita-dark + même sélection


def enregistrer_schema_gtksource() -> None:
    """Rend le schéma « gy-dark » visible du gestionnaire GtkSourceView (idempotent). Les zones de code (terminal, blocs,
    éditeurs) peignent leur sélection avec leur schéma, pas avec le CSS : sans lui elles gardent le bleu clair d'Adwaita-dark."""
    try:
        import gi
        gi.require_version("GtkSource", "5")
        from gi.repository import GtkSource
        mgr = GtkSource.StyleSchemeManager.get_default()
        d = str(Path(__file__).resolve().parent / "legal" / "gtksource_schemes")
        if d not in (mgr.get_search_path() or []):
            mgr.append_search_path(d)
        if not getattr(GtkSource.Buffer, "_gy_schema_suivi", False):   # tout tampon peint avec gy-dark/gy-light suit le thème
            GtkSource.Buffer._gy_schema_suivi, orig = True, GtkSource.Buffer.set_style_scheme

            def set_style_scheme(self, scheme):
                orig(self, scheme)
                if scheme is not None and scheme.get_id() in ("gy-dark", "gy-light"):
                    _TAMPONS.add(self)
            GtkSource.Buffer.set_style_scheme = set_style_scheme
    except Exception:  # noqa: BLE001 — sans GtkSource ou sans dossier : on garde les schémas existants
        journaliser_erreur()


_installe = False
_app_ok = False
_FOURNISSEURS = []   # (Gtk.CssProvider, source) — source : str (feuille SOMBRE, convertie par vers_clair) ou fonction(clair) -> str


def _feuille(source, clair: bool) -> str:
    return source(clair) if callable(source) else (vers_clair(source) if clair else source)


def installer_css(source, priorite=None):
    """Point unique de chargement d'une feuille CSS d'interface : suit le thème du système (sombre = feuille telle quelle,
    clair = dérivée). À utiliser à la place de Gtk.CssProvider + add_provider_for_display."""
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gdk, Gtk
    display = Gdk.Display.get_default()
    if display is None:
        return None
    provider = Gtk.CssProvider()
    provider.load_from_data(_feuille(source, est_clair()).encode())
    Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION if priorite is None else priorite)
    _FOURNISSEURS.append((provider, source))
    return provider


def _recharger(*_a) -> None:
    """Le thème du système a changé : toutes les feuilles, les tags de code et les schémas GtkSource sont reposés."""
    clair = est_clair()
    for provider, source in _FOURNISSEURS:
        provider.load_from_data(_feuille(source, clair).encode())
    for rappel in list(_RAPPELS_THEME):   # couleurs fixes hors CSS (tags du terminal…)
        try:
            if rappel() is False:
                _RAPPELS_THEME.remove(rappel)
        except Exception:  # noqa: BLE001
            journaliser_erreur()
    try:
        from .widgets.nocode.syntax_palette import appliquer_theme
        appliquer_theme()
        import gi
        gi.require_version("GtkSource", "5")
        from gi.repository import GtkSource
        scheme = GtkSource.StyleSchemeManager.get_default().get_scheme(nom_schema())
        for tampon in list(_TAMPONS):
            if scheme is not None:
                tampon.set_style_scheme(scheme)
    except Exception:  # noqa: BLE001 — sans GtkSource : les feuilles CSS suffisent
        journaliser_erreur()


def _css_elements(clair: bool) -> str:
    from .widgets.nocode.syntax_palette import css as _css_el   # couleurs d'éléments (champs et pastilles no-code)
    from .widgets.nocode.signaleur_longueur import css as _css_lg   # point rouge de longueur (bloc/fichier)
    return _css_el(clair) + _css_lg()


def _aligner_adw(gestionnaire) -> None:
    """Règle le schéma de libadwaita sur la détection (widgets natifs compris) : forçage GY_THEME > système (DEFAULT) > repli."""
    global _repli_sombre
    from gi.repository import Adw
    f = _forcage_env()
    if f is None and _systeme_courant()[0] is not None:
        f = _systeme_courant()[0] == "sombre"   # le système a parlé : libadwaita (widgets natifs) s'aligne dessus, sans discussion
    elif f is None and not gestionnaire.get_system_supports_color_schemes():
        _repli_sombre = _sombre_par_repli()
        f = True if _repli_sombre else None
    gestionnaire.set_color_scheme(Adw.ColorScheme.DEFAULT if f is None else (Adw.ColorScheme.FORCE_DARK if f else Adw.ColorScheme.FORCE_LIGHT))


def _reglages_changes(*_a) -> None:
    import gi
    gi.require_version("Adw", "1")
    from gi.repository import Adw
    _aligner_adw(Adw.StyleManager.get_default())
    _recharger()


def installer(css_app=None) -> None:
    """Charge le thème une seule fois (priorité USER : passe devant tous les CSS de l'appli) et le fait SUIVRE le thème du
    système (Adw.StyleManager : sombre = thème historique, clair = thème blanc). css_app : feuille principale de l'appli (styles.CSS)."""
    global _installe, _app_ok
    brancher_webkit()
    enregistrer_schema_gtksource()
    if css_app is not None and not _app_ok:
        _app_ok = bool(installer_css(css_app))
    if _installe:
        return
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gdk, Gtk
    if Gdk.Display.get_default() is None:
        return
    try:
        from . import anti_glisser
        anti_glisser.installer()
    except Exception:  # noqa: BLE001
        signaler_erreur()
    gestionnaire = Adw.StyleManager.get_default()
    _aligner_adw(gestionnaire)
    import sys
    print(f"[theme] {'CLAIR' if est_clair() else 'SOMBRE'} — système : {_systeme_courant()[1]} (Adw.dark={gestionnaire.get_dark()}, portail={gestionnaire.get_system_supports_color_schemes()}, repli_sombre={_repli_sombre}, GY_THEME={os.environ.get('GY_THEME', '-')})", file=sys.stderr)
    gestionnaire.connect("notify::dark", _recharger)
    try:   # suit le thème du système en direct : moniteur gsettings (instantané) + relecture toutes les 3 s en filet, même en root
        from gi.repository import GLib
        _demarrer_moniteur()
        GLib.timeout_add_seconds(3, _surveiller_systeme)
    except Exception:  # noqa: BLE001
        journaliser_erreur()
    try:   # thème GTK / préférence sombre changés à chaud (sessions sans portail) : on réévalue et on repose tout
        reglages = Gtk.Settings.get_default()
        for prop in ("gtk-theme-name", "gtk-application-prefer-dark-theme"):
            reglages.connect(f"notify::{prop}", _reglages_changes)
    except Exception:  # noqa: BLE001
        signaler_erreur()
    installer_css(css_unifie, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    installer_css(_css_elements, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    _installe = True
