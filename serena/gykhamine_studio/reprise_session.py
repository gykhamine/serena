"""Reprise de session web : la dernière page vue sur chaque site (sans GTK, testable).

Les cookies (connexion) sont gardés par la NetworkSession persistante ; ce module garde l'autre moitié : OÙ l'utilisateur
en était. Un fichier JSON unique `browser/dernieres_pages.json` (dossier de travail) : « @hôte » → dernière URL du site,
« <clé> » → dernière URL d'un composant (ex. « navigateur »). Les pages de connexion/déconnexion/OAuth, les adresses à jeton
et la boucle locale ne sont jamais retenues : y revenir ne servirait à rien (le jeton est mort, le serveur local peut être arrêté).
"""
from __future__ import annotations
import json, os, re
from pathlib import Path
from urllib.parse import urlsplit

_A_IGNORER = re.compile(r"log-?(in|out)|sign-?(in|out|up)|oauth|/auth(?:[/?#]|$)|accounts\.google|callback|consent|checkpoint|"
                        r"password|2fa|[?&](?:token|code|access_token|state|session)=", re.I)
_LOCAL = ("localhost", "127.0.0.1", "::1")


def _fichier() -> Path:
    from .widgets.embedded_browser import _work_browser   # import tardif : dossier de travail courant
    return _work_browser("dernieres_pages.json")


def _lire(fichier=None) -> dict:
    try:
        d = json.loads(Path(fichier or _fichier()).read_text("utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def retenir_page(uri, cle=None, fichier=None) -> bool:
    """Mémorise `uri` pour son site (et pour `cle`). False si l'adresse n'est pas à retenir ou déjà retenue."""
    p = urlsplit(uri or "")
    if p.scheme not in ("http", "https") or not p.hostname or p.hostname in _LOCAL or len(uri) > 2000 or _A_IGNORER.search(uri):
        return False
    d, f = _lire(fichier), Path(fichier or _fichier())
    nouveau = {"@" + p.netloc: uri, **({cle: uri} if cle else {})}
    if all(d.get(k) == v for k, v in nouveau.items()):
        return False
    d.update(nouveau)
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f.name + ".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=0), "utf-8")
        os.replace(tmp, f)   # écriture atomique : un arrêt brutal ne laisse jamais un fichier tronqué
        return True
    except OSError:
        return False


def derniere_page(cle, fichier=None):
    """Dernière URL retenue pour `cle` (ex. « navigateur »), ou None."""
    return _lire(fichier).get(cle) or None


def reprise_site(url, fichier=None):
    """Si `url` est la page d'accueil nue d'un site (https://site/ sans chemin ni paramètre) et qu'on y a déjà navigué : la
    dernière page vue sur ce site ; sinon `url` inchangée (une adresse précise est toujours respectée)."""
    p = urlsplit(url or "")
    if p.scheme not in ("http", "https") or p.path not in ("", "/") or p.query or p.fragment:
        return url
    return _lire(fichier).get("@" + p.netloc) or url
