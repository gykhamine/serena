"""Lecture, coloration et CSS."""
from __future__ import annotations

import html
import importlib.util
import re
import mimetypes
from pathlib import Path
try:
    from ..types_projets import COULEURS
except ImportError:
    from types_projets import COULEURS


def decoder(donnees: bytes) -> tuple[str, str, bytes]:
    """(texte, codec, BOM) d'un fichier texte, quelle que soit sa taille : UTF-8, UTF-16 avec BOM, sinon Windows-1252
    ou Latin-1. ValueError si le fichier est binaire."""
    for bom, codec in ((b"\xef\xbb\xbf", "utf-8"), (b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be")):
        if donnees.startswith(bom):
            texte = donnees[len(bom):].decode(codec)
            if "\0" in texte:
                raise ValueError("binaire")
            return texte, codec, bom
    if b"\0" in donnees:
        raise ValueError("binaire")
    try:
        return donnees.decode("utf-8"), "utf-8", b""
    except UnicodeDecodeError:
        if re.search(rb"[\x01-\x08\x0e-\x1a\x1c-\x1f]", donnees):
            raise ValueError("binaire") from None
    try:
        return donnees.decode("cp1252"), "cp1252", b""
    except UnicodeDecodeError:
        return donnees.decode("latin-1"), "latin-1", b""


_IMAGES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def _type_lecture(nom: str, debut: bytes) -> str:
    """Type servi pour la lecture dans un onglet. HTML et tout texte : en texte brut, jamais exécutés."""
    type_ = mimetypes.guess_type(nom)[0] or ""
    if type_ == "application/pdf" or (type_.startswith(("image/", "audio/", "video/"))):
        return type_
    if b"\0" not in debut:
        return "text/plain; charset=utf-8"
    return "application/octet-stream"


def _charger_palette():
    spec = importlib.util.spec_from_file_location("_gy_palette", Path(__file__).parent.parent / "widgets" / "nocode" / "syntax_palette.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_PALETTE = _charger_palette()
_LANGAGES = {".py": "python", ".pyw": "python", ".js": "js", ".mjs": "js", ".cjs": "js", ".jsx": "js", ".ts": "ts",
             ".tsx": "ts", ".c": "c", ".h": "c", ".cpp": "cpp", ".cc": "cpp", ".hpp": "cpp"}


# langages sans analyseur dans la palette du bureau : mêmes couleurs, règles simples
_CH = r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'"""
_REGLES = {
    "css": [("comment", r"/\*[\s\S]*?(?:\*/|\Z)"), ("string", _CH), ("keyword", r"@[\w-]+|!important"),
            ("attribute", r"(?<![\w-])-{0,2}[A-Za-z][\w-]*(?=\s*:[^{}\n]*(?:;|\}|$))"),
            ("number", r"#[0-9A-Fa-f]{3,8}\b|(?<![\w-])-?(?:\d*\.)?\d+(?:%|[a-z]+)?"),
            ("type", r"[.#][A-Za-z_][\w-]*|::?[a-z-]+"), ("function", r"[A-Za-z-]+(?=\()")],
    "html": [("comment", r"<!--[\s\S]*?(?:-->|\Z)|\{#[^\n]*?#\}"), ("decorator", r"\{%[\s\S]*?%\}|\{\{[\s\S]*?\}\}"),
             ("keyword", r"</?[A-Za-z!][\w:-]*|/?>"), ("attribute", r"(?<=\s)[A-Za-z_:@][\w:.-]*(?==)"), ("string", r"(?<==)(?:" + _CH + ")")],
    "sh": [("string", _CH), ("comment", r"(?<![\w$\\{])#[^\n]*"), ("attribute", r"\$\{[^}\n]*\}|\$[\w@*#?!-]+"),
           ("keyword", r"(?<![\w.-])(?:if|then|else|elif|fi|for|in|do|done|while|until|case|esac|function|return|local|export|exit)(?![\w.-])"),
           ("number", r"\b\d+\b")],
    "json": [("attribute", r'"(?:\\.|[^"\\\n])*"(?=\s*:)'), ("string", _CH), ("constant", r"\b(?:true|false|null)\b"),
             ("number", r"-?\b\d+(?:\.\d+)?\b")],
}
_AUTRES = {".css": "css", ".scss": "css", ".html": "html", ".htm": "html", ".xml": "html", ".svg": "html",
           ".sh": "sh", ".bash": "sh", ".json": "json"}


def _jetons_simples(texte: str, langage: str) -> list:
    motif = re.compile("|".join(f"(?P<g{i}>{r})" for i, (_, r) in enumerate(_REGLES[langage])), re.M)
    jetons, fin = [], 0
    for m in motif.finditer(texte):
        jetons += [("plain", texte[fin:m.start()]), (_REGLES[langage][int(m.lastgroup[1:])][0], m.group())]
        fin = m.end()
    return jetons + [("plain", texte[fin:])]


def _jetons(texte: str, suffixe: str):
    langage = _AUTRES.get(suffixe)
    if langage is None:
        return _PALETTE.tokenize(texte, _LANGAGES.get(suffixe))
    if langage != "html":
        return _jetons_simples(texte, langage)
    jetons, fin = [], 0      # <script> et <style> gardent les couleurs de leur langage
    for m in re.finditer(r"(<(script|style)\b[^>]*>)([\s\S]*?)(?=</\2\s*>|\Z)", texte, re.I):
        jetons += _jetons_simples(texte[fin:m.end(1)], "html")
        jetons += _PALETTE.tokenize(m[3], "js") if m[2].lower() == "script" else _jetons_simples(m[3], "css")
        fin = m.end()
    return jetons + _jetons_simples(texte[fin:], "html")


def _colorer(texte: str, nom: str) -> str:
    """HTML échappé du code, coloré comme dans Serena ; texte simple si pas d'analyseur ou fichier trop gros."""
    jetons = _jetons(texte, Path(nom).suffix.lower()) if len(texte) < 120000 else None
    if jetons is None:
        return html.escape(texte)
    return "".join(f'<span class="gy-{g}">{html.escape(t)}</span>' if g in _PALETTE.PALETTE else html.escape(t)
                   for g, t in jetons)


_MARQUES_TYPES = {"serena": "Serena", "plugin": "Plugin", "extension": "Extension", "mobile": "Mobile",
                  "gtk": "GTK", "django": "Django", "api": "API", "blackops": "Black Ops", "projet": ""}


def _libelle_projet(nom: str, type_: str) -> str:
    """Nom dans le sélecteur de projet : pastille et type, lisibles même quand le téléphone ignore les couleurs."""
    libelle = _MARQUES_TYPES.get(type_, _MARQUES_TYPES["projet"])
    return html.escape(nom) + (f" — {libelle}" if libelle else "")


def _css_types() -> str:
    """Couleurs des types de projet, comme les cartes du Serena Hub (fond léger, liseré en haut)."""
    projets = "".join(f'#sb[data-t="{t}"]{{background:color-mix(in srgb,{c} 14%,Canvas);border-top:8px solid {c}}}'
                      f'#fp[data-t="{t}"]{{background:{c}22!important;border-top:4px solid {c}!important}}[data-t="{t}"]>#fq,#sb[data-t="{t}"] #fq{{border:2px solid {c}}}'
                      for t, c in COULEURS.items())
    return projets + "".join(f".t-{t}{{background:{c}2e!important;border-top:3px solid {c}!important}}option.t-{t}{{background:color-mix(in srgb,{c} 25%,Canvas)!important}}"
                   for t, c in COULEURS.items())


def _css_code() -> str:
    def regles(clair):
        return "".join(f".gy-{g}{{color:{_PALETTE.lisible(c, clair)}}}" for g, c in _PALETTE.PALETTE.items())
    return (regles(True) + "@media(prefers-color-scheme:dark){" + regles(False) + "}"
            + ".gy-comment,.gy-builtin{font-style:italic}#fe,#ce{font:var(--z,14px) monospace;white-space:pre;overflow:auto;"
              "max-height:70vh;border:1px solid #8886;border-radius:8px;padding:12px;margin:8px 0;display:flex;align-items:flex-start}"
            "#fe code,#ce code{font:inherit}.bn:not([hidden]){display:flex;align-items:flex-start}.nl{flex:none;color:#888;text-align:right;"
            "padding-right:.8em;margin-right:.8em;border-right:1px solid #8886;user-select:none;-webkit-user-select:none}")


# Champs de saisie : la même famille que les boutons (dégradé léger, bordure teintée, halo au focus). Partagé par la porte et la page.
_CSS_CHAMPS = """
input,select,textarea{--t:88,128,184;accent-color:rgb(var(--t))}
input:not([type=checkbox],[type=radio],[type=range],[type=file]),select,textarea{-webkit-appearance:none;appearance:none;box-sizing:border-box;font:inherit;color:inherit;padding:.7em .9em;border:1.5px solid rgba(var(--t),.45);border-radius:.7em;background:linear-gradient(135deg,rgba(var(--t),.13),rgba(var(--t),.04));box-shadow:inset 0 1px 3px rgba(var(--t),.18);outline:0;transition:border-color .15s,box-shadow .15s}
textarea{width:100%;min-height:6em;resize:vertical;line-height:1.4}
input::placeholder,textarea::placeholder{color:inherit;opacity:.5}
input:not([type=checkbox],[type=radio],[type=file]):hover,select:hover,textarea:hover{border-color:rgba(var(--t),.75)}
input:focus,select:focus,textarea:focus{border-color:rgb(var(--t))!important;box-shadow:0 0 0 3px rgba(var(--t),.28),0 2px 8px rgba(var(--t),.22)!important;outline:0}
input:disabled,select:disabled,textarea:disabled{opacity:.45}
select{padding-right:2.4em!important;cursor:pointer;background:linear-gradient(45deg,transparent 50%,rgb(var(--t)) 50%) right 1.15em center/.38em .38em no-repeat,linear-gradient(135deg,rgb(var(--t)) 50%,transparent 50%) right .77em center/.38em .38em no-repeat,linear-gradient(135deg,rgba(var(--t),.13),rgba(var(--t),.04))}
select[class^=t-]{background-image:linear-gradient(45deg,transparent 50%,rgb(var(--t)) 50%),linear-gradient(135deg,rgb(var(--t)) 50%,transparent 50%)!important;background-position:right 1.15em center,right .77em center!important;background-size:.38em .38em!important;background-repeat:no-repeat!important}
option{background:Canvas;color:CanvasText}
input[type=checkbox],input[type=radio]{-webkit-appearance:none;appearance:none;display:inline-grid!important;place-content:center;flex:none;width:1.25em!important;height:1.25em;margin:0 .55em 0 0!important;padding:0!important;vertical-align:-.25em;border:1.5px solid rgba(var(--t),.75);border-radius:.35em;background:linear-gradient(135deg,rgba(var(--t),.18),rgba(var(--t),.05));box-shadow:0 1px 4px rgba(var(--t),.22);cursor:pointer}
input[type=radio]{border-radius:50%}
input[type=checkbox]:checked,input[type=radio]:checked{background:rgb(var(--t));border-color:rgb(var(--t))}
input[type=checkbox]:checked::before{content:"";width:.3em;height:.62em;margin-top:-.12em;border:solid #fff;border-width:0 .16em .16em 0;transform:rotate(45deg)}
input[type=radio]:checked::before{content:"";width:.45em;height:.45em;border-radius:50%;background:#fff}
input[type=file]{box-sizing:border-box;font:inherit;font-size:.85em;padding:.7em;border:1.5px dashed rgba(var(--t),.6);border-radius:.8em;background:rgba(var(--t),.06);cursor:pointer}
input[type=file]:hover{background:rgba(var(--t),.14);border-color:rgb(var(--t))}
label{font-weight:600;font-size:.92em}
.cc-wrap:has(>.nc-ligne){flex:1 1 7em}textarea.nc-ligne{display:block;width:100%;min-height:0;margin:0;resize:none;overflow-y:hidden}
select.nc-plus{display:block;width:2.2em!important;height:2.2em;margin:.2em 0;padding:0!important;text-align:center;text-align-last:center;font-size:.9em;border:1px dashed rgba(var(--t),.7);border-radius:50%;background:rgba(var(--t),.1);box-shadow:none}
"""


# Toutes les pages : un mot n'est jamais coupé, son texte rétrécit (retour à la ligne aux espaces seulement)
_AJUSTE_TEXTE = b"""<style>button,summary,.app .nom{overflow-wrap:normal;word-break:normal}button{max-width:100%}.app>*,.app button{max-width:100%;min-width:0}.app .nom{align-self:stretch}</style>
<script>(()=>{const S="button,summary,.app .nom",deborde=e=>e.scrollWidth>e.clientWidth+1,
un=e=>{if(e.dataset.ajuste){e.style.fontSize=e.style.overflowWrap="";delete e.dataset.ajuste}if(!e.clientWidth||!deborde(e))return;e.dataset.ajuste=1;
 let t=parseFloat(getComputedStyle(e).fontSize);while(deborde(e)&&t>9)e.style.fontSize=--t+"px";if(deborde(e))e.style.overflowWrap="anywhere"},
tout=n=>{if(n.nodeType!=1)n=n.parentElement;if(!n)return;if(n.matches(S))un(n);n.querySelectorAll(S).forEach(un)};
new MutationObserver(m=>new Set(m.map(x=>x.target)).forEach(tout)).observe(document.body,{subtree:true,childList:true,characterData:true,attributeFilter:["open","hidden"]});
addEventListener("resize",()=>tout(document.body));tout(document.body)})()</script>"""
