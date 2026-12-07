"""Identité de navigation Firefox — dépendance partagée par tous les WebView
WebKitGTK qui se connectent à Internet (navigateur intégré, dialogue Django,
éditeur web en direct).

Sans cela WebKitGTK se présente comme un navigateur embarqué (UA « Version/…
Safari/… ») : Google et d'autres sites refusent alors la connexion. Ce module
présente le WebView comme un Firefox Linux : en-tête User-Agent (WebKitSettings)
+ propriétés JS `navigator.*` alignées sur Firefox (script injecté au début de
chaque frame). Un seul endroit à maintenir : `FIREFOX_VERSION` (à remonter
quand Firefox sort une nouvelle version stable).

Usage : `apply_firefox_identity(webview, WebKit)` juste après la création du
WebView, avant son premier `load_uri`.
"""
from __future__ import annotations
from .erreurs import signaler_erreur

FIREFOX_VERSION = "156.0"
FIREFOX_UA = (f"Mozilla/5.0 (X11; Linux x86_64; rv:{FIREFOX_VERSION}) "
              f"Gecko/20100101 Firefox/{FIREFOX_VERSION}")

# Propriétés que Firefox expose autrement que WebKit (vendor vide, productSub
# figé, oscpu/buildID inexistants côté WebKit, appVersion sans détail moteur).
_NAV_JS = (
    "(()=>{const N=Navigator.prototype,P=(k,v)=>{try{Object.defineProperty(N,k,"
    "{get:()=>v,configurable:true})}catch(e){}};"
    f"P('userAgent','{FIREFOX_UA}');P('appVersion','5.0 (X11)');"
    "P('platform','Linux x86_64');P('oscpu','Linux x86_64');P('vendor','');"
    "P('productSub','20100101');P('buildID','20181001000000')})()")


def creer_webview(webkit_module, **kw):
    """WebView sur la session PERSISTANTE partagée (cookies, connexions et stockage des sites gardés d'un lancement à l'autre,
    comme Firefox). Repli sur la session par défaut si elle est indisponible : jamais d'échec."""
    try:
        from .widgets.embedded_browser import _get_persistent_session
        session = _get_persistent_session()
        if session is not None:
            return webkit_module.WebView(network_session=session, **kw)
    except Exception:
        signaler_erreur()
    return webkit_module.WebView(**kw)


def apply_firefox_identity(webview, webkit_module, cle=None):
    """Donne l'identité Firefox à `webview` (chaque étape protégée : une API
    absente dans cette version de WebKitGTK ne doit jamais empêcher la page).
    Retient aussi la dernière page vue sur chaque site (reprise_session.py) ; `cle` = repère du composant (ex. « navigateur »).
    Règle aussi le rendu sans gel au défilement (config.webkit_vue_sans_gel) : tous les appelants en profitent, sans y penser."""
    try:
        from .config import webkit_vue_sans_gel
        webkit_vue_sans_gel(webview, webkit_module)
    except Exception:
        signaler_erreur()
    try:
        from .reprise_session import retenir_page
        webview.connect("load-changed", lambda wv, ev: ev == webkit_module.LoadEvent.FINISHED and retenir_page(wv.get_uri(), cle))
    except Exception:
        signaler_erreur()
    try:
        webview.get_settings().set_user_agent(FIREFOX_UA)
    except Exception:
        signaler_erreur()
    try:
        ucm = webview.get_user_content_manager()
        if not getattr(ucm, "_gs_nav_identity", False):  # UCM partagé entre onglets : 1 seul script
            ucm.add_script(webkit_module.UserScript.new(
                _NAV_JS, webkit_module.UserContentInjectedFrames.ALL_FRAMES,
                webkit_module.UserScriptInjectionTime.START, None, None))
            ucm._gs_nav_identity = True
    except Exception:
        signaler_erreur()
