"""Agent GY et Black Ops en plein écran, à l'adresse de Serena (cadre + en-tête escamotable)."""
from __future__ import annotations

import html
from urllib.parse import parse_qs
from urllib.parse import urlsplit

from .relais import (DECALAGE, Relais)

NOMS = {"agentgy": "Agent GY", "blackops": "Black Ops"}


def page(depot, nom: str, adresse: str) -> str:
    cookie = f"serena_page_{depot.port}"
    autres = "".join(f'<a href="/appli?nom={n}"{" class=ici" if n == nom else ""}>{t}</a>'
                     for n, t in NOMS.items() if getattr(depot, n, None))
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{NOMS[nom]}</title><style>:root{{color-scheme:light dark}}'
            'html,body{margin:0;padding:0;height:100%;overflow:hidden;font-family:system-ui,sans-serif}'
            'iframe{position:fixed;inset:0;width:100%;height:100%;border:0;background:#fff}'
            'header{position:fixed;top:0;left:0;right:0;z-index:2;display:flex;flex-wrap:wrap;align-items:center;gap:.5em;padding:.4em .6em;background:Canvas;border-bottom:1px solid #8886}'
            'header[hidden]{display:none}header img{width:2em;height:2em;object-fit:contain}header b{margin-right:auto}'
            'header a{padding:.4em .7em;border:1px solid #8886;border-radius:.6em;color:inherit;text-decoration:none}header a.ici{font-weight:bold;border-color:#5880b8}'
            # la poignée : collée au coin en bas à droite, sans marge
            '#p{position:fixed;right:0;bottom:0;margin:0;padding:0;z-index:3;width:2em;height:2em;border:0;border-radius:.8em 0 0 0;'
            'background:rgba(88,128,184,.55);color:#fff;font:inherit;line-height:2em;cursor:pointer}</style></head><body>'
            f'<iframe src="{html.escape(adresse)}" allow="camera; microphone; fullscreen; clipboard-read; clipboard-write; geolocation" allowfullscreen></iframe>'
            f'<header><img src="/logo.png" alt=""><b>Serena</b>{autres}'
            f'<a href="/appli" onclick="document.cookie=\'{cookie}=; Path=/; Max-Age=0\'">&#8592; {html.escape(depot.textes["page_retour"])}</a></header>'
            f'<button id="p" type="button" aria-label="{html.escape(depot.textes["menu"])}">&#9776;</button>'
            '<script>(()=>{const h=document.querySelector("header");let m;const masquer=()=>{h.hidden=true};'
            'const armer=()=>{clearTimeout(m);m=setTimeout(masquer,5000)};'
            'document.getElementById("p").onclick=()=>{h.hidden=!h.hidden;armer()};h.onpointerdown=armer;armer()})()</script></body></html>')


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
        return self._repondre(200, page(depot, nom, adresse).encode(), "text/html; charset=utf-8")


def relayer(depot, nom: str) -> int:
    """Ouvre (une fois) le relais de l'application et rend son port."""
    with depot.verrou_session:
        if nom not in depot.relais:
            service = getattr(depot, nom)
            depot.relais[nom] = Relais(depot, depot.port + DECALAGE[nom], service.port_local)
        return depot.relais[nom].server_address[1]
