"""html_sure — nettoie du HTML venu d'un README ou d'un aperçu Markdown : seules les balises et attributs de la liste blanche passent (module pur, sans GTK).

Règles (comme GitHub) : jamais de <script>, <style>, <iframe>, <object>, <form>…, jamais d'attribut on*, style ou class, jamais d'adresse javascript: ou
data: (sauf une image png/jpeg/gif/webp en data: pour <img src>). Tout ce qui n'est pas autorisé n'est PAS exécuté : le texte de la balise est affiché
tel quel (échappé), donc rien ne disparaît en silence. Les commentaires HTML sont supprimés.
Tests : tests/test_html_sure.py
"""
from __future__ import annotations

import html as _html
import re
from html.parser import HTMLParser

AUTORISEES = frozenset(
    "a abbr article aside b bdi bdo blockquote br caption center cite code col colgroup dd del details dfn div dl dt em figcaption figure footer "
    "h1 h2 h3 h4 h5 h6 header hr i img ins kbd li mark nav ol p picture pre q rp rt ruby s samp section small source span strike strong sub summary "
    "sup table tbody td tfoot th thead tr tt u ul var wbr".split())
VIDES = frozenset({"br", "hr", "img", "col", "source", "wbr"})   # sans balise fermante

_ALIGN = {"left", "right", "center", "justify", "top", "middle", "bottom"}
_NOMBRE = re.compile(r"^\d{1,5}$")
_TAILLE = re.compile(r"^\d{1,5}(%|px)?$")
_TEXTE_COURT = re.compile(r"^[A-Za-z0-9\s():,.\-<>=/]{1,120}$")
_MOT = re.compile(r"^[\w\-.:]{1,80}$")


def url_sure(u: str, image: bool = False):
    """L'adresse nettoyée, ou None si elle n'est pas sûre. Autorisés : http, https, mailto et les chemins relatifs (+ image png/jpeg/gif/webp en data: si
    `image`). Les espaces et caractères de contrôle cachés (« java\\nscript: ») sont ignorés pour DÉCIDER, comme le fait le navigateur."""
    cle = re.sub(r"[\x00-\x20\x7f]+", "", u or "")
    if not cle:
        return None
    m = re.match(r"^([A-Za-z][A-Za-z0-9+.\-]*):", cle)
    if m:
        schema = m.group(1).lower()
        if schema in ("http", "https", "mailto"):
            return (u or "").strip()
        if image and schema == "data" and re.match(r"(?i)^data:image/(png|jpe?g|gif|webp);base64,[A-Za-z0-9+/=]+$", cle):
            return cle
        return None
    return (u or "").strip()


def _srcset_sur(v: str):
    bons = []
    for cand in v.split(","):
        morceaux = cand.strip().split(None, 1)
        if morceaux and (u := url_sure(morceaux[0])) is not None:
            bons.append(u + (" " + morceaux[1].strip() if len(morceaux) > 1 and re.match(r"^[\d.]+[wx]$", morceaux[1].strip()) else ""))
    return ", ".join(bons) or None


def _valeur_sure(tag: str, nom: str, v: str):
    """Valeur d'attribut nettoyée, ou None pour retirer l'attribut."""
    v = v.strip()
    if nom == "href":
        return url_sure(v)
    if nom == "src":
        return url_sure(v, image=(tag == "img"))
    if nom == "srcset":
        return _srcset_sur(v)
    if nom == "align" or nom == "valign":
        return v.lower() if v.lower() in _ALIGN | {"baseline"} else None
    if nom in ("width", "height"):
        return v if _TAILLE.match(v) else None
    if nom in ("colspan", "rowspan", "span", "border", "cellpadding", "cellspacing", "start", "value"):
        return v if _NOMBRE.match(v) else None
    if nom == "type":
        return v if re.match(r"^[\w/+.\-]{1,60}$", v) else None
    if nom == "media":
        return v if _TEXTE_COURT.match(v) else None
    if nom == "name":
        return v if _MOT.match(v) else None
    if nom == "lang":
        return v if re.match(r"^[A-Za-z\-]{1,12}$", v) else None
    if nom == "dir":
        return v.lower() if v.lower() in ("ltr", "rtl") else None
    return v   # title, alt : du texte, échappé à l'écriture


_ATTRS = {
    "a": {"href", "name"}, "img": {"src", "alt", "width", "height"},
    "table": {"border", "cellpadding", "cellspacing", "width"},
    "td": {"colspan", "rowspan", "valign", "width", "height"}, "th": {"colspan", "rowspan", "valign", "width", "height"},
    "col": {"span", "width"}, "colgroup": {"span"}, "details": {"open"}, "source": {"srcset", "media", "type"},
    "ol": {"start", "type", "reversed"}, "li": {"value"}, "hr": {"width"},
}
_GLOBAUX = {"align", "title", "lang", "dir"}
_BOOLEENS = {"open", "reversed"}


class _Nettoyeur(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sortie: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag not in AUTORISEES:
            self.sortie.append(_html.escape(self.get_starttag_text() or "", quote=False))   # affichée telle quelle, jamais interprétée
            return
        permis = _GLOBAUX | _ATTRS.get(tag, set())
        morceaux = []
        for nom, val in attrs:
            nom = nom.lower()
            if nom not in permis:
                continue
            if nom in _BOOLEENS:
                morceaux.append(" " + nom)
                continue
            propre = _valeur_sure(tag, nom, val or "")
            if propre is not None:
                morceaux.append(f' {nom}="{_html.escape(propre, quote=True)}"')
        self.sortie.append("<" + tag + "".join(morceaux) + ">")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)   # « <br/> », « <img … /> » : pas de balise fermante en plus

    def handle_endtag(self, tag):
        if tag in VIDES:
            return
        self.sortie.append(f"</{tag}>" if tag in AUTORISEES else _html.escape(f"</{tag}>", quote=False))

    def handle_data(self, data):
        self.sortie.append(_html.escape(data, quote=False))

    # commentaires, déclarations, instructions de traitement : supprimés
    def handle_comment(self, data): pass
    def handle_decl(self, decl): pass
    def handle_pi(self, data): pass
    def unknown_decl(self, data): pass


def nettoyer_html(fragment: str) -> str:
    """Fragment HTML nettoyé (balises non fermées laissées telles : un <div> ouvert ici peut être fermé plus loin dans le document)."""
    p = _Nettoyeur()
    p.feed(fragment or "")
    p.close()
    return "".join(p.sortie)


def balise_autorisee(jeton: str):
    """Pour le texte courant d'un paragraphe : un jeton « <…> » devient sa version nettoyée s'il s'agit d'une balise autorisée, sinon None (le
    texte sera alors affiché tel quel)."""
    m = re.match(r"</?([A-Za-z][A-Za-z0-9]*)", jeton)
    if not m or m.group(1).lower() not in AUTORISEES:
        return None
    return nettoyer_html(jeton)
