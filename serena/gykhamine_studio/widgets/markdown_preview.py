"""Aperçu Markdown rendu façon GitHub (titres, tableaux, listes, code, etc.).

Ce module fournit :
  - md_to_html(text) : convertit du Markdown en HTML.
    Utilise le paquet `markdown` (python-markdown) s'il est installé
    (rendu le plus fidèle : tables, listes imbriquées, notes de bas de
    page…), sinon bascule sur un petit convertisseur interne qui gère les
    cas les plus courants (titres, gras/italique, code, listes, citations,
    liens/images, règles horizontales et surtout les tableaux `| a | b |`).
  - GITHUB_LIKE_CSS : une feuille de style originale imitant l'apparence
    du rendu Markdown de GitHub (pas une copie du CSS de GitHub).
  - MarkdownPreviewView : un widget GTK4 affichant ce rendu. Utilise
    WebKit (WebKitGTK 6.0) quand disponible pour un vrai rendu HTML ; si
    WebKit n'est pas installé sur la machine, replie sur un rendu texte
    dégradé (Pango) avec un message expliquant comment activer le rendu
    complet.
"""
from ..i18n import t, tf
import re
import html as _html

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Pango

from ..async_utils import run_async, StaleGuard
from ..html_sure import nettoyer_html, balise_autorisee, url_sure

# ─────────────────────────────────────────────────────────────────────────
#  CSS façon GitHub (feuille originale, pas une copie du CSS de github.com)
# ─────────────────────────────────────────────────────────────────────────
GITHUB_LIKE_CSS = """
:root { color-scheme: dark; }
body {
    background: #0d1117;
    color: #c9d1d9;
    font-family: -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    font-size: 16px;
    line-height: 1.6;
    max-width: 860px;
    margin: 0 auto;
    padding: 32px 24px 64px;
}
h1, h2, h3, h4, h5, h6 {
    font-weight: 600;
    line-height: 1.25;
    margin-top: 24px;
    margin-bottom: 16px;
}
h1 { font-size: 2em; padding-bottom: .3em; border-bottom: 1px solid #21262d; }
h2 { font-size: 1.5em; padding-bottom: .3em; border-bottom: 1px solid #21262d; }
h3 { font-size: 1.25em; }
h4 { font-size: 1em; }
h5 { font-size: .875em; }
h6 { font-size: .85em; color: #8b949e; }
p { margin-top: 0; margin-bottom: 16px; }
a { color: #58a6ff; text-decoration: none; }
a:hover { text-decoration: underline; }
strong { font-weight: 600; }
hr {
    height: .25em;
    padding: 0;
    margin: 24px 0;
    background-color: #21262d;
    border: 0;
}
ul, ol { margin-top: 0; margin-bottom: 16px; padding-left: 2em; }
li + li { margin-top: .25em; }
blockquote {
    margin: 0 0 16px;
    padding: 0 1em;
    color: #8b949e;
    border-left: .25em solid #30363d;
}
code, tt {
    font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
    background-color: #20252c;
    padding: .2em .4em;
    border-radius: 0;
    font-size: 85%;
}
pre {
    background-color: #161b22;
    border-radius: 0;
    padding: 16px;
    overflow: auto;
    margin-bottom: 16px;
}
pre code {
    background: none;
    padding: 0;
    font-size: 85%;
    white-space: pre;
}
table {
    border-collapse: collapse;
    width: max-content;
    max-width: 100%;
    margin-bottom: 16px;
    display: block;
    overflow: auto;
}
table th, table td {
    border: 1px solid #30363d;
    padding: 6px 13px;
}
table th {
    background-color: #161b22;
    font-weight: 600;
}
table tr { background-color: #0d1117; border-top: 1px solid #21262d; }
table tr:nth-child(2n) { background-color: #161b22; }
img { max-width: 100%; box-sizing: border-box; }
input[type="checkbox"] { margin-right: .5em; }
.task-list-item { list-style-type: none; margin-left: -1.5em; }
"""

HTML_TEMPLATE = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>{css}</style>
</head><body>
{body}
</body></html>"""


# ─────────────────────────────────────────────────────────────────────────
#  Conversion Markdown → HTML
# ─────────────────────────────────────────────────────────────────────────
def md_to_html(text: str) -> str:
    """Convertit du texte Markdown en fragment HTML (body uniquement).
    Ordre : 1. python-markdown (`markdown`) s'il est installé ; 2. markdown-it-py (`markdown_it`, déjà présent sur beaucoup de systèmes, y compris
    les live : rendu CommonMark comme GitHub, HTML des README compris) ; 3. le convertisseur interne, sans dépendance."""
    try:
        import markdown as _pymarkdown
        return _pymarkdown.markdown(
            text,
            extensions=[
                "tables", "fenced_code", "sane_lists", "nl2br",
                "toc", "codehilite",
            ],
            extension_configs={"codehilite": {"guess_lang": False}},
        )
    except Exception:
        pass
    try:
        from markdown_it import MarkdownIt
        # html=True : le HTML d'un README (<p align="center">, <img>, <details>…) est rendu au lieu d'être écrit en texte. Le résultat passe ensuite
        # par le filtre de html_sure (jamais de script, d'attribut on*, d'adresse javascript:) : le texte vient d'internet.
        moteur = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])
        return nettoyer_html(moteur.render(text))
    except Exception:
        return _fallback_markdown(text)


def _esc(s: str) -> str:
    return _html.escape(s, quote=False)


_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_BOLD_RE = re.compile(r"\*\*([^\*\n]+)\*\*|__([^_\n]+)__")
_ITALIC_RE = re.compile(r"\*([^\*\n]+)\*|(?<!\w)_([^_\n]+)_(?!\w)")
_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_STRIKE_RE = re.compile(r"~~([^~\n]+)~~")


_BALISE_RE = re.compile(r"</?[A-Za-z][^<>]*>")
_COMMENTAIRE_RE = re.compile(r"<!--.*?-->", re.S)


def _adresse(brut_echappe: str, image: bool = False) -> str:
    """Adresse d'un lien ou d'une image Markdown (déjà échappée par _esc) : vérifiée (jamais javascript:), puis prête pour un attribut HTML."""
    u = url_sure(_html.unescape(brut_echappe), image=image)
    return _html.escape(u if u is not None else "#", quote=True)


def _inline(s: str) -> str:
    # HTML en ligne (<img>, <a>, <br>, <b>, <kbd>…) : les balises autorisées sont mises de côté, nettoyées, puis remises APRÈS l'échappement du texte.
    # Sans cela tout le HTML d'un README s'affichait en brut.
    s = _COMMENTAIRE_RE.sub("", s)
    gardees = []

    def _met_de_cote(m):
        propre = balise_autorisee(m.group(0))
        if propre is None:
            return m.group(0)   # non autorisée : restera du texte, échappé ci-dessous
        gardees.append(propre)
        return f"\x00{len(gardees) - 1}\x00"

    s = _BALISE_RE.sub(_met_de_cote, s)
    s = _esc(s)
    s = _IMG_RE.sub(lambda m: f'<img alt="{_html.escape(_html.unescape(m.group(1)), quote=True)}" src="{_adresse(m.group(2), True)}">', s)
    s = _LINK_RE.sub(lambda m: f'<a href="{_adresse(m.group(2))}">{m.group(1)}</a>', s)
    s = _INLINE_CODE_RE.sub(lambda m: f"<code>{m.group(1)}</code>", s)
    s = _BOLD_RE.sub(lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", s)
    s = _STRIKE_RE.sub(lambda m: f"<del>{m.group(1)}</del>", s)
    s = _ITALIC_RE.sub(lambda m: f"<em>{m.group(1) or m.group(2)}</em>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: gardees[int(m.group(1))], s)


# Début d'un bloc HTML (comme CommonMark/GitHub) : la ligne commence par une balise de bloc ; le bloc va jusqu'à la ligne vide.
_HTML_BLOC_RE = re.compile(r"^ {0,3}</?(?:div|p|h[1-6]|table|thead|tbody|tfoot|tr|td|th|caption|details|summary|center|ul|ol|li|dl|dt|dd|blockquote|hr|"
                           r"picture|figure|figcaption|section|article|aside|header|footer|nav|pre)(?=[\s/>]|$)", re.I)


def _is_table_separator(line: str) -> bool:
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if not cells:
        return False
    return all(re.fullmatch(r":?-{3,}:?", c) for c in cells)


def _split_row(line: str):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    # Ne coupe pas sur un "\|" échappé
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)]


def _fallback_markdown(text: str) -> str:
    """Petit convertisseur Markdown → HTML sans dépendance externe.

    Gère : titres, gras/italique/barré/code inline, blocs de code ```,
    citations >, règles horizontales, listes à puces/numérotées,
    tableaux façon GitHub (| a | b |), liens et images, paragraphes.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    out = []
    i, n = 0, len(lines)
    para_buf = []

    def flush_para():
        if para_buf:
            out.append("<p>" + _inline(" ".join(para_buf)) + "</p>")
            para_buf.clear()

    while i < n:
        line = lines[i]

        # Bloc de code fenced ```
        m = re.match(r"^```(\w*)\s*$", line)
        if m:
            flush_para()
            lang = m.group(1)
            code_lines = []
            i += 1
            while i < n and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # saute la ``` de fermeture
            cls = f' class="language-{lang}"' if lang else ""
            out.append(f"<pre><code{cls}>{_esc(chr(10).join(code_lines))}</code></pre>")
            continue

        # Commentaire HTML <!-- … --> (sur une ou plusieurs lignes) : supprimé
        if re.match(r"^ {0,3}<!--", line):
            flush_para()
            while i < n:
                fini = "-->" in lines[i]
                i += 1
                if fini:
                    break
            continue

        # Bloc HTML (<p align="center">, <div>, <table>, <details>…) : rendu comme tel après nettoyage, jamais échappé en texte
        if _HTML_BLOC_RE.match(line):
            flush_para()
            bloc = []
            pre = re.match(r"^ {0,3}<pre\b", line, re.I) is not None
            while i < n and (pre or lines[i].strip()):
                bloc.append(lines[i])
                i += 1
                if pre and "</pre>" in bloc[-1].lower():
                    break
            out.append(nettoyer_html("\n".join(bloc)))
            continue

        # Titre ATX
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            flush_para()
            level = len(m.group(1))
            out.append(f"<h{level}>{_inline(m.group(2))}</h{level}>")
            i += 1
            continue

        # Règle horizontale
        if re.match(r"^\s*([-*_])\s*(\1\s*){2,}$", line):
            flush_para()
            out.append("<hr>")
            i += 1
            continue

        # Tableau : ligne d'en-tête suivie d'une ligne de séparation ---|---
        if "|" in line and i + 1 < n and _is_table_separator(lines[i + 1]):
            flush_para()
            header_cells = _split_row(line)
            out.append("<table><thead><tr>")
            for c in header_cells:
                out.append(f"<th>{_inline(c)}</th>")
            out.append("</tr></thead><tbody>")
            i += 2
            while i < n and "|" in lines[i] and lines[i].strip():
                row_cells = _split_row(lines[i])
                out.append("<tr>")
                for c in row_cells:
                    out.append(f"<td>{_inline(c)}</td>")
                out.append("</tr>")
                i += 1
            out.append("</tbody></table>")
            continue

        # Citation
        if line.startswith(">"):
            flush_para()
            quote_lines = []
            while i < n and lines[i].startswith(">"):
                quote_lines.append(re.sub(r"^>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>" + _inline(" ".join(quote_lines)) + "</blockquote>")
            continue

        # Liste (à puces ou numérotée), avec sous-listes indentées simples
        m = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.*)$", line)
        if m:
            flush_para()
            ordered = m.group(2)[0].isdigit()
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>")
            while i < n:
                m2 = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.*)$", lines[i])
                if not m2:
                    break
                out.append(f"<li>{_inline(m2.group(3))}</li>")
                i += 1
            out.append(f"</{tag}>")
            continue

        # Ligne vide → sépare les paragraphes
        if not line.strip():
            flush_para()
            i += 1
            continue

        # Texte normal → accumulé dans le paragraphe courant
        para_buf.append(line.strip())
        i += 1

    flush_para()
    return "\n".join(out)


def render_full_html(markdown_text: str) -> str:
    """Retourne un document HTML complet (avec le CSS façon GitHub)."""
    body = md_to_html(markdown_text)
    return HTML_TEMPLATE.format(css=GITHUB_LIKE_CSS, body=body)


# ─────────────────────────────────────────────────────────────────────────
#  Widget GTK4 d'aperçu
# ─────────────────────────────────────────────────────────────────────────
def _try_import_webkit():
    """Tente d'importer WebKitGTK (namespace GTK4). Retourne le module
    WebKit ou None si indisponible sur la machine."""
    for version in ("6.0",):
        try:
            gi.require_version("WebKit", version)
            from gi.repository import WebKit  # noqa
            return WebKit
        except Exception:
            continue
    return None


class MarkdownPreviewView(Gtk.Box):
    """Affiche un rendu Markdown façon GitHub. Utilise WebKit si présent,
    sinon un repli texte lisible (sans tableaux/HTML riches) accompagné
    d'un message d'information."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_vexpand(True)
        self.set_hexpand(True)
        self._webkit = _try_import_webkit()
        self._webview = None

        if self._webkit is not None:
            self._webview = self._webkit.WebView()
            from ..config import webkit_vue_sans_gel; webkit_vue_sans_gel(self._webview, self._webkit)  # pas de gel au défilement
            from ..text_zoom import bind_webview; bind_webview(self._webview)  # l'aperçu suit la taille du texte
            self._webview.set_vexpand(True)
            self._webview.set_hexpand(True)
            self.append(self._webview)
        else:
            banner = Gtk.Label(
                label=(t("widgets/markdown_preview.py:336:23"))
            )
            banner.set_wrap(True)
            banner.add_css_class("dim-label")
            banner.set_xalign(0)
            banner.set_margin_start(12)
            banner.set_margin_end(12)
            banner.set_margin_top(8)
            banner.set_margin_bottom(4)
            self.append(banner)

            scroll = Gtk.ScrolledWindow()
            scroll.set_vexpand(True)
            scroll.set_hexpand(True)
            scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
            self._fallback_view = Gtk.TextView()
            self._fallback_view.set_editable(False)
            self._fallback_view.set_cursor_visible(False)
            self._fallback_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
            self._fallback_view.set_left_margin(16)
            self._fallback_view.set_right_margin(16)
            self._fallback_view.set_top_margin(12)
            self._fallback_view.set_bottom_margin(12)
            self._fallback_buf = self._fallback_view.get_buffer()
            self._setup_fallback_tags()
            scroll.set_child(self._fallback_view)
            self.append(scroll)

    def _setup_fallback_tags(self):
        buf = self._fallback_buf
        buf.create_tag("h1", weight=Pango.Weight.BOLD, scale=1.6, pixels_below_lines=8)
        buf.create_tag("h2", weight=Pango.Weight.BOLD, scale=1.4, pixels_below_lines=6)
        buf.create_tag("h3", weight=Pango.Weight.BOLD, scale=1.2, pixels_below_lines=4)
        buf.create_tag("bold", weight=Pango.Weight.BOLD)
        buf.create_tag("italic", style=Pango.Style.ITALIC)
        buf.create_tag("code", family="monospace", background="#161b22")
        buf.create_tag("row", family="monospace")

    def set_markdown(self, text: str, base_uri: str = None):
        """Met à jour l'aperçu avec le contenu Markdown donné.

        La conversion (regex de md_to_html/_fallback_markdown, ou le calcul
        d'alignement des tableaux du rendu de repli) est un traitement CPU
        pur — aucun accès disque, mais qui peut prendre un temps perceptible
        sur un très gros document. Exécutée sur un thread d'arrière-plan
        (async_utils.run_async) pour ne jamais geler l'interface pendant la
        frappe ; seule la mise à jour du widget (load_html / TextBuffer) se
        fait ensuite, sur le thread GTK principal (on_done). Un StaleGuard
        ignore un rendu devenu obsolète si set_markdown() est rappelé
        (nouveau contenu) avant la fin du précédent."""
        prev_guard = getattr(self, "_render_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._render_guard = guard

        if self._webview is not None:
            def _work():
                return render_full_html(text)

            def _on_done(html_doc, _g=guard):
                if _g.stale:
                    return
                self._webview.load_html(html_doc, base_uri or None)

            def _on_error(exc, _g=guard):
                if _g.stale:
                    return
                self._webview.load_html(
                    tf("widgets/markdown_preview.py:v:405:20", _html.escape(str(exc))), None)

            run_async(_work, on_done=_on_done, on_error=_on_error)
        else:
            def _work():
                return self._build_fallback_plan(text)

            def _on_done(plan, _g=guard):
                if _g.stale:
                    return
                self._apply_fallback_plan(plan)

            def _on_error(exc, _g=guard):
                if _g.stale:
                    return
                self._fallback_buf.set_text(tf("widgets/markdown_preview.py:422:46", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

    def _build_fallback_plan(self, text: str) -> list:
        """Calcule la liste (tag_ou_None, texte) à insérer dans le TextBuffer
        de repli — pur calcul (regex, alignement de tableaux), aucun appel
        GTK : conçu pour tourner sur le thread d'arrière-plan lancé par
        set_markdown() ci-dessus."""
        plan: list = []
        lines = text.replace("\r\n", "\n").split("\n")
        i, n = 0, len(lines)
        while i < n:
            line = lines[i]
            m = re.match(r"^(#{1,3})\s+(.*)$", line)
            if m:
                tag = {1: "h1", 2: "h2", 3: "h3"}[len(m.group(1))]
                plan.append((tag, m.group(2) + "\n"))
                i += 1
                continue
            if "|" in line and i + 1 < n and _is_table_separator(lines[i + 1]):
                header = _split_row(line)
                rows = [header]
                i += 2
                while i < n and "|" in lines[i] and lines[i].strip():
                    rows.append(_split_row(lines[i]))
                    i += 1
                widths = [max(len(r[c]) for r in rows if c < len(r)) for c in range(len(header))]
                for ridx, row in enumerate(rows):
                    formatted = " | ".join(
                        (row[c] if c < len(row) else "").ljust(widths[c])
                        for c in range(len(header))
                    )
                    plan.append(("row", formatted + "\n"))
                    if ridx == 0:
                        plan.append(("row", "-+-".join("-" * w for w in widths) + "\n"))
                continue
            plan.append((None, line + "\n"))
            i += 1
        return plan

    def _apply_fallback_plan(self, plan: list):
        """Applique le plan calculé par _build_fallback_plan() au
        TextBuffer — seul endroit qui touche encore GTK, appelé uniquement
        depuis le thread principal (on_done)."""
        buf = self._fallback_buf
        buf.set_text("")
        it = buf.get_end_iter()
        for tag, chunk in plan:
            if tag is None:
                buf.insert(it, chunk)
            else:
                buf.insert_with_tags_by_name(it, chunk, tag)
