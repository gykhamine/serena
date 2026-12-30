"""Agent GY en plein écran, à l'adresse de Serena (cadre + en-tête escamotable)."""
from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import parse_qs
from urllib.parse import urlsplit

from .relais import (DECALAGE, DECALAGE_TOR, Relais)
from .reglages import (LOGO)
from .rendu import (_IMAGES)
from .bulle_chemins import SCRIPT as _BULLE
from .ramener import SCRIPT as _RAMENER


def _profil(depot) -> tuple[str, str, str]:
    """(prénom, profession, adresse de la photo) de l'utilisateur de Serena ; vides s'il n'y en a pas."""
    try:
        u = depot.utilisateur() or {}
        chemin, photo = str(u.get("photo") or ""), ""
        if Path(chemin).suffix.lower() in _IMAGES and Path(chemin).is_file():
            depot.photo = chemin
            photo = f"/photo?j={depot.jeton('photo', chemin)}"
        return str(u.get("prenom") or u.get("nom") or u.get("compte") or ""), str(u.get("profession") or ""), photo
    except Exception as exc:
        depot.sur_erreur(exc)
        return "", "", ""


def page(depot, adresse: str, titre: str = "Agent GY", retour: str = "/appli", direct: bool = False) -> str:
    # les styles de la page principale, repris tels quels : même en-tête, même logo, mêmes boutons
    styles = "".join(re.findall(r"<style>.*?</style>", depot.page(False), re.S))
    prenom, profession, photo = _profil(depot)
    cache = "" if prenom else " hidden"
    image = f'<img id="ph" alt="" src="{photo}" onerror="this.hidden=true">' if photo else ""
    logo = '<img class="serena" src="/logo.png" alt="Serena">' if LOGO.is_file() else ""
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(titre)}</title>{styles}<style>html,body{{margin:0;padding:0;max-width:none;height:100%;overflow:hidden}}'
            'iframe#app{position:fixed;inset:0;width:100%;height:100%;border:0;margin:0;background:#fff}'
            # fond transparent : l'application reste visible et utilisable autour de la photo, du logo et du bouton
            '#haut{position:fixed;top:0;left:0;right:0;z-index:6;background:transparent;pointer-events:none}'
            '#haut #tete>*,#haut>img,#haut>.nom{pointer-events:auto}'
            '#haut #qui,#haut #barre>button{background-color:Canvas}#haut[hidden]{display:none}#haut #tete{position:static;pointer-events:none}#haut>img{margin:0 auto}#haut .nom{margin:0 auto;width:fit-content}'
            # la poignée : collée au coin en bas à droite, sans marge
            '#p{position:fixed;right:0;bottom:0;z-index:7;margin:0;padding:0;width:2em;height:2em;line-height:2em;border:0;'
            'border-radius:.8em 0 0 0;background:rgba(88,128,184,.55);color:#fff;cursor:pointer}'
            '#reprise{position:fixed;inset:0;z-index:5;background:Canvas;display:flex;align-items:center;justify-content:center}#reprise[hidden]{display:none}</style></head><body>'
            f'<iframe id="app" data-src="{html.escape(adresse)}" allow="camera; microphone; fullscreen; clipboard-read; clipboard-write; geolocation" allowfullscreen></iframe>'
            f'<div id="reprise" hidden><button id="ouvrir" type="button">{html.escape(depot.textes["appli_ouvrir"].format(titre))}</button></div>'
            '<div id="haut"><header id="tete">'
            f'<div id="av"{cache}><svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><circle cx="12" cy="9" r="4.2"/>'
            f'<path d="M3.5 22c.6-4.8 4.1-7.5 8.5-7.5s7.9 2.7 8.5 7.5z"/></svg>{image}</div>'
            f'<div id="qui"{cache}><b id="qn">{html.escape(prenom)}</b><span id="qd">{html.escape(profession)}</span></div>'
            f'<div id="barre"><button id="retour" type="button">&#8592; {html.escape(depot.textes["page_retour"])}</button></div></header>'
            f'{logo}<div class="nom serena">Serena</div></div>'
            f'<button id="p" type="button" aria-label="{html.escape(depot.textes["menu"])}">&#9776;</button>'
            '<script>(()=>{const h=document.getElementById("haut"),a=document.getElementById("app"),r=document.getElementById("reprise");'
            # l'en-tête reste visible tant que l'application n'est pas chargée
            'let m,pret=false;const armer=()=>{clearTimeout(m);if(pret)m=setTimeout(()=>{h.hidden=true},5000)};'
            'document.getElementById("p").onclick=()=>{h.hidden=!h.hidden;armer()};h.onpointerdown=armer;'
            # recharger = sortir d'une application qui fige la page : elle n'est alors pas relancée d'office
            'const lancer=()=>{r.hidden=true;a.onload=()=>{pret=true;armer()};setTimeout(()=>{a.src=a.dataset.src},300)};'
            'document.getElementById("ouvrir").onclick=lancer;'
            f'if({"false&&" if direct else ""}performance.getEntriesByType("navigation")[0]?.type==="reload")r.hidden=false;else lancer();'
            f'document.getElementById("retour").onclick=()=>{{document.cookie="serena_page_{depot.port}=; Path=/; Max-Age=0";location.href="{retour}"}}}})()</script>'
            + (_BULLE + _RAMENER if direct else "") + '</body></html>')


class _Appli:
    def _appli_ouverte(self) -> str:
        """Application retenue par cet appareil (cookie), ou « »."""
        prefixe = f"serena_page_{self.server.depot.port}=app="
        for c in self.headers.get("Cookie", "").split(";"):
            nom = c.strip().removeprefix(prefixe)
            if nom != c.strip() and nom in DECALAGE and getattr(self.server.depot, nom, None) and not self._restreint():
                return nom
        return ""

    def _ouvrir_appli(self):
        """GET /appli?nom=… : retient l'application puis revient à « / » ; sans nom, retour à Serena."""
        depot = self.server.depot
        nom = parse_qs(urlsplit(self.path).query).get("nom", [""])[0]
        if self._restreint() or not self._connecte() or (nom and (nom not in DECALAGE or not getattr(depot, nom, None))):
            return self._repondre(403)
        valeur = f"app={nom}" if nom else "; Max-Age=0"
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Set-Cookie", f"serena_page_{depot.port}={valeur}; Path=/; SameSite=Lax" + ("; Secure" if depot.https else ""))
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()

    def _page_appli(self, nom: str):
        depot = self.server.depot
        try:
            port = depot.relayer(nom)
        except OSError as exc:
            depot.sur_erreur(exc)
            self.cookie_connexion = f"serena_page_{depot.port}=; Path=/; Max-Age=0"
            return self._repondre(503, str(exc).encode())
        hote = urlsplit("//" + self.headers.get("Host", "")).hostname or "127.0.0.1"
        hote = f"[{hote}]" if ":" in hote else hote
        adresse = f"{'https' if depot.https else 'http'}://{hote}:{port}/"
        titre = getattr(getattr(depot, nom), "titre", lambda: "Agent GY")()
        return self._repondre(200, page(depot, adresse, titre).encode(), "text/html; charset=utf-8")


def relayer(depot, nom: str) -> int:
    """Ouvre (une fois) le relais de l'application et rend son port."""
    with depot.verrou_session:
        if nom not in depot.relais:
            service = getattr(depot, nom)
            depot.relais[nom] = Relais(depot, depot.port + DECALAGE[nom], service.port_local,
                                      getattr(service, "ouvert", lambda: False))
        return depot.relais[nom].server_address[1]


def porte_tor(depot, nom: str) -> int:
    """Port local vers lequel pointe l'adresse .onion de l'application (Host et Origin y sont réécrits pour Django)."""
    cle = "tor:" + nom
    with depot.verrou_session:
        if cle not in depot.relais:
            depot.relais[cle] = Relais(depot, depot.port + DECALAGE_TOR[nom], getattr(depot, nom).port_local, tor=True)
        return depot.relais[cle].server_address[1]
