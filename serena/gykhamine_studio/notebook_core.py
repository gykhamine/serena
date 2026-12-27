"""Cœur du notebook natif (sans GTK) : fichier .ipynb, noyau Python, aplatissement Markdown/sorties, exports PDF et DOCX.

Un seul format interne : le dictionnaire nbformat v4 (celui de Jupyter), donc un fichier .ipynb ouvert ici s'ouvre tel quel
dans Jupyter et inversement. Une seule chaîne de rendu : `notebook_blocks()` aplatit le notebook en blocs (titres, paragraphes,
code, sorties, images, tableaux) que l'écran (widgets/notebook_view.py), le PDF (ReportLab) et le DOCX (python-docx) consomment
tous les trois ; le Markdown passe par widgets/markdown_preview.md_to_html, le même convertisseur que l'aperçu Markdown.
"""
from __future__ import annotations
import base64, copy, io, json, queue as _q, re, sys, uuid
from html import escape as _esc
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from .i18n import t, tf

_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")  # caractères interdits en XML (DOCX)


def strip_ansi(s: str) -> str:
    return _ANSI.sub("", s or "")


# ── fichier .ipynb ──────────────────────────────────────────────────────────────────────────────────────────────────────
def new_cell(kind: str = "code", source: str = "") -> dict:
    c = {"cell_type": kind, "id": uuid.uuid4().hex[:8], "metadata": {}, "source": source}
    if kind == "code":
        c.update(execution_count=None, outputs=[])
    return c


def new_notebook() -> dict:
    return {"cells": [new_cell()], "nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}}}


def _join(v):
    return "".join(v) if isinstance(v, list) else (v or "")


def load_notebook(path) -> dict:
    """Lit un .ipynb (v4, v3 refusé) ; les listes de lignes deviennent des chaînes, chaque cellule reçoit un id."""
    nb = json.loads(Path(path).read_text(encoding="utf-8"))
    if int(nb.get("nbformat", 4)) < 4:
        raise ValueError("nbformat < 4")
    nb.setdefault("metadata", {})
    nb["cells"] = nb.get("cells") or []
    for c in nb["cells"]:
        c["source"] = _join(c.get("source"))
        c.setdefault("metadata", {}); c.setdefault("id", uuid.uuid4().hex[:8])
        if c.get("cell_type") == "code":
            c.setdefault("execution_count", None); c["outputs"] = c.get("outputs") or []
            for o in c["outputs"]:
                if "text" in o: o["text"] = _join(o["text"])
                for k, v in (o.get("data") or {}).items():
                    o["data"][k] = _join(v) if k.startswith("text/") or k == "image/svg+xml" else v
    return nb


def save_notebook(nb: dict, path) -> None:
    """Écrit un .ipynb au format Jupyter (sources et textes en listes de lignes, indentation 1, UTF-8)."""
    out = copy.deepcopy(nb); out["nbformat"] = 4; out["nbformat_minor"] = max(5, int(out.get("nbformat_minor", 5)))
    lines = lambda s: s.splitlines(True) if isinstance(s, str) else s
    for c in out["cells"]:
        c["source"] = lines(c["source"])
        for o in c.get("outputs", []):
            if "text" in o: o["text"] = lines(o["text"])
            for k, v in (o.get("data") or {}).items():
                if k.startswith("text/") or k == "image/svg+xml": o["data"][k] = lines(v)
    p = Path(path); tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(p)  # jamais de fichier à moitié écrit


# ── page de garde, sommaire, modèle de rapport ─────────────────────────────────────────────────────────────────────────
# La page de garde vit dans nb["metadata"]["gs_cover"] (métadonnée libre : Jupyter l'ignore et la conserve). Tous les textes
# affichés passent par t()/tf() (clés « notebook_core.py:… »), donc l'écran, le PDF et le DOCX suivent la langue de l'interface.
COVER_KEY, TOC_MARK, NO_EXPORT_TAG = "gs_cover", "[[toc]]", "remove_cell"
WORK_TYPES = ("project", "study", "report", "thesis", "internship", "practical", "case", "other")
TEMPLATE_PARTS = ("exec", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9", "annex")  # même ordre que le plan du rapport
_CODE_PARTS = ("s2", "s3", "s4", "s5")  # parties où une cellule de code vide est prévue


def new_cover() -> dict:
    return {"enabled": True, "institution": "", "department": "", "formation": "", "course": "", "academic_year": "", "work_type": "project",
            "work_type_custom": "", "title": "", "subtitle": "", "authors": [{"first": "", "last": "", "id": ""}], "supervisor": "", "client": "",
            "place": "", "date": "", "version": "", "logo": "", "logo_name": "", "toc": True, "break_h1": False}


def get_cover(nb: dict) -> dict:
    c = new_cover(); c.update((nb.get("metadata") or {}).get(COVER_KEY) or {}); c["authors"] = copy.deepcopy(c.get("authors") or []); return c


def set_cover(nb: dict, cover: dict) -> None:
    nb.setdefault("metadata", {})[COVER_KEY] = copy.deepcopy(cover)


def _authors(c):
    return [a for a in c.get("authors") or [] if (a.get("first") or a.get("last") or "").strip()]


def cover_filled(c: dict) -> bool:
    """Page de garde active ET renseignée (sinon elle n'apparaît ni à l'écran ni dans les exports)."""
    return bool(c.get("enabled")) and bool((c.get("title") or "").strip() or (c.get("institution") or "").strip() or _authors(c))


def work_type_label(c: dict) -> str:
    return (c.get("work_type_custom") or "").strip() if c.get("work_type") == "other" else t("notebook_core.py:wt_" + str(c.get("work_type") or "project"))


def cover_lines(c: dict) -> list:
    """Page de garde -> lignes (style, texte) ; styles : logo (octets) inst inst2 small type title subtitle label name meta ; (\"gap\",) entre groupes.
    Une seule source pour l'écran, le PDF et le DOCX."""
    s = lambda k: str(c.get(k) or "").strip()
    logo = []
    if s("logo"):
        try: logo = [("logo", base64.b64decode(s("logo")))]
        except Exception: pass
    au = _authors(c)
    groups = [logo, [("inst", s("institution")), ("inst2", s("department")), ("small", s("formation")), ("small", s("course"))],
              [("type", work_type_label(c)), ("title", s("title")), ("subtitle", s("subtitle"))],
              ([("label", t("notebook_core.py:authors" if len(au) > 1 else "notebook_core.py:author"))]
               + [("name", " ".join(x for x in (a.get("first", "").strip(), a.get("last", "").strip().upper()) if x) + (f" — {a['id'].strip()}" if (a.get("id") or "").strip() else "")) for a in au]) if au else [],
              [("label", t("notebook_core.py:supervisor")), ("name", s("supervisor"))] if s("supervisor") else [],
              [("label", t("notebook_core.py:client")), ("name", s("client"))] if s("client") else [],
              [("meta", tf("notebook_core.py:academic_year", s("academic_year")) if s("academic_year") else ""), ("meta", ", ".join(x for x in (s("place"), s("date")) if x)),
               ("meta", tf("notebook_core.py:version", s("version")) if s("version") else "")]]
    out = []
    for g in groups:
        g = [x for x in g if x[0] == "logo" or x[1]]
        if g: out += ([("gap",)] if out else []) + g
    return out


def template_notebook() -> dict:
    """Modèle « étude data de bout en bout » (plan du sujet : résumé exécutif, sommaire, 9 parties, annexes) dans la langue de l'interface.
    Chaque partie = un titre (exporté), une cellule de consignes (étiquette remove_cell : jamais exportée), une cellule à rédiger."""
    nb = new_notebook(); set_cover(nb, dict(new_cover(), toc=True, break_h1=True))
    note = lambda txt: dict(new_cell("markdown", txt), metadata={"tags": [NO_EXPORT_TAG]})
    cells = [note(t("notebook_core.py:tpl_brief"))]
    for k in TEMPLATE_PARTS:
        cells += [new_cell("markdown", "# " + t(f"notebook_core.py:tpl_{k}_title")), note(t(f"notebook_core.py:tpl_{k}_help")), new_cell("markdown")]
        if k in _CODE_PARTS: cells.append(new_cell("code"))
        if k == "exec": cells.append(new_cell("raw", TOC_MARK))  # le sommaire et les listes s'insèrent ici (après le résumé exécutif)
    nb["cells"] = cells
    return nb


# ── aspect du rapport : polices du système, couleurs, Markdown façon Jupyter ───────────────────────────────────────────
# L'aspect vit dans nb["metadata"]["gs_style"] (métadonnée libre, comme gs_cover). Valeur vide = réglage d'avant (rien ne change tant qu'on ne touche à rien).
# Les morceaux de texte portent leur mise en forme dans leurs drapeaux : "b" "i" "c" "u" "s" "sub" "sup" et « clé=valeur » (color, bg, font, size en pt,
# href, align) ; run_style() les lit. Le HTML que Jupyter laisse passer dans une cellule Markdown (span/font/mark/u/s/sub/sup/a/center/div/p/h1-h6 avec
# style=, color=, face=, size=, align=, et img) alimente ces drapeaux : écran, PDF et DOCX les reprennent donc à l'identique.
STYLE_KEY = "gs_style"
_URL_OK = re.compile(r"(https?://|mailto:)", re.I)
_FONT_PT = {"1": 7, "2": 8.5, "3": 10, "4": 12, "5": 15, "6": 20, "7": 28}  # <font size=1..7> -> pt
H_PT = (20, 18, 16, 14, 12, 11)  # tailles des titres 1 à 6 pour un texte de 10 pt (mises à l'échelle avec la taille du texte)


def new_style() -> dict:
    return {"preset": "default", "body_font": "", "heading_font": "", "mono_font": "", "body_size": 10.0, "body_color": "", "heading_color": "",
            "accent_color": "#303f9f", "table_head_bg": "#eeeeee", "quote_color": "#555555", "justify": False, "include_code": False}


def get_style(nb: dict) -> dict:
    st = new_style(); st.update((nb.get("metadata") or {}).get(STYLE_KEY) or {})
    try: st["body_size"] = max(7.0, min(16.0, float(st["body_size"])))
    except (TypeError, ValueError): st["body_size"] = 10.0
    for k in ("body_color", "heading_color", "accent_color", "table_head_bg", "quote_color"): st[k] = norm_color(st[k]) or new_style()[k]
    return st


def set_style(nb: dict, st: dict) -> None:
    nb.setdefault("metadata", {})[STYLE_KEY] = copy.deepcopy(st)


def norm_color(v) -> str:
    """Couleur CSS (#rgb, #rrggbb, rgb(r,g,b), nom comme « navy ») -> « #rrggbb » ; chaîne vide si illisible."""
    v = str(v or "").strip().lower()
    if m := re.fullmatch(r"#([0-9a-f]{6}|[0-9a-f]{3})", v): h = m.group(1); return "#" + (h if len(h) == 6 else "".join(c * 2 for c in h))
    if m := re.fullmatch(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)[^)]*\)", v): return "#%02x%02x%02x" % tuple(min(255, int(x)) for x in m.groups())
    try:
        from matplotlib.colors import is_color_like, to_hex
        return to_hex(v) if v and is_color_like(v) else ""
    except Exception:
        return ""


def system_fonts() -> list:
    """Familles de polices réellement installées sur ce système (fichiers TrueType trouvés par matplotlib : ce sont celles que le PDF peut embarquer)."""
    try:
        from matplotlib import font_manager as fm
        return sorted({e.name for e in fm.fontManager.ttflist if e.fname.lower().endswith(".ttf")}, key=str.casefold)
    except Exception:
        return []


def font_file(family: str, bold=False, italic=False) -> str:
    """Fichier .ttf d'une famille installée (variante la plus proche) ; ValueError si la famille est absente ou n'est pas TrueType."""
    from matplotlib import font_manager as fm
    f = fm.findfont(fm.FontProperties(family=family, weight="bold" if bold else "normal", style="italic" if italic else "normal"), fallback_to_default=False)
    if not f.lower().endswith(".ttf"): raise ValueError(f)
    return f


STYLE_PRESETS = ("default", "academic", "modern", "sober", "business")
_PRESET = {"academic": {"body_font": ("Liberation Serif", "DejaVu Serif"), "heading_font": ("Liberation Serif", "DejaVu Serif"), "body_size": 11.0, "justify": True,
                        "heading_color": "#1a237e", "accent_color": "#1a237e", "table_head_bg": "#e8eaf6"},
           "modern": {"body_font": ("Liberation Sans", "DejaVu Sans"), "heading_font": ("Liberation Sans", "DejaVu Sans"), "heading_color": "#00695c", "accent_color": "#00796b",
                      "table_head_bg": "#e0f2f1"},
           "sober": {"body_color": "#212121", "heading_color": "#212121", "accent_color": "#424242", "quote_color": "#616161", "table_head_bg": "#e0e0e0"},
           "business": {"body_font": ("Liberation Sans", "DejaVu Sans"), "heading_font": ("Liberation Sans", "DejaVu Sans"), "heading_color": "#0d47a1", "accent_color": "#0d47a1",
                        "table_head_bg": "#e3f2fd", "body_size": 10.5}}


def apply_preset(st: dict, name: str) -> dict:
    """Aspect prédéfini ; la police du code et le choix « inclure le code » de l'utilisateur sont conservés ; seules les polices installées sont retenues."""
    out, have = dict(new_style(), preset=name, mono_font=st.get("mono_font", ""), include_code=bool(st.get("include_code"))), set(system_fonts())
    for k, v in _PRESET.get(name, {}).items(): out[k] = next((f for f in v if f in have), "") if isinstance(v, tuple) else v
    return out


def run_style(fl) -> dict:
    """Drapeaux d'un morceau de texte -> {"b": True, …, "color": "#rrggbb", "font": "Arial", …} ; en cas de doublon, le dernier (le plus interne) l'emporte."""
    d = {}
    for f in fl:
        k, sep, v = f.partition("=")
        d[k] = v if sep else True
    return d


def block_align(runs) -> str:
    """Alignement demandé pour tout un bloc (center, right, justify, left) ou chaîne vide."""
    return next((r["align"] for _, fl in runs for r in (run_style(fl),) if r.get("align")), "")


def _css(style) -> dict:
    d = {}
    for part in (style or "").split(";"):
        k, _, v = part.partition(":")
        if v.strip(): d[k.strip().lower()] = v.strip()
    return d


def _style_flags(tag: str, a: dict) -> list:
    """Balise HTML (style=, color=, face=, size=, align=, href=) -> drapeaux de texte."""
    css = _css(a.get("style")); f = []
    if tag == "font":
        for k, v in (("color", a.get("color")), ("font-family", a.get("face"))):
            if v: css.setdefault(k, v)
        if a.get("size"): css.setdefault("font-size", f"{_FONT_PT.get(a['size'].strip(), 10)}pt")
    f += {"mark": ["bg=#ffff00"], "u": ["u"], "ins": ["u"], "s": ["s"], "del": ["s"], "strike": ["s"], "sub": ["sub"], "sup": ["sup"], "center": ["align=center"],
          "a": ["href=" + a.get("href", "")] if _URL_OK.match(a.get("href", "")) else []}.get(tag, [])
    if c := norm_color(css.get("color")): f.append("color=" + c)
    if c := norm_color(css.get("background-color") or css.get("background")): f.append("bg=" + c)
    if css.get("font-family"): f.append("font=" + css["font-family"].split(",")[0].strip(" '\""))
    if m := re.fullmatch(r"([\d.]+)\s*(pt|px|em|rem|%)?", css.get("font-size", "")):
        try: v = float(m.group(1)); f.append("size=%g" % max(5.0, min(72.0, v * {"px": 0.75, "em": 10, "rem": 10, "%": 0.1}.get(m.group(2), 1))))
        except ValueError: pass
    if css.get("font-weight") in ("bold", "bolder", "600", "700", "800", "900"): f.append("b")
    if "italic" in css.get("font-style", ""): f.append("i")
    if "underline" in css.get("text-decoration", ""): f.append("u")
    if "line-through" in css.get("text-decoration", ""): f.append("s")
    if (al := (css.get("text-align") or a.get("align") or "").lower()) in ("left", "center", "right", "justify"): f.append("align=" + al)
    return f


def _load_img(src: str, base):
    """Image d'une cellule Markdown : données en ligne (data:image/…) ou fichier relatif, DANS le dossier du notebook (comme Jupyter) ; None sinon."""
    try:
        if src.startswith("data:image/"): return base64.b64decode(src.split(",", 1)[1])
        if base and src and "://" not in src:
            b = Path(base).resolve(); p = (b / unquote(src)).resolve()
            if p.is_relative_to(b) and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif") and p.is_file() and p.stat().st_size <= 20 * 2 ** 20: return p.read_bytes()
    except Exception:
        pass
    return None


_PT_PAR_UNITE = {"": 0.75, "px": 0.75, "pt": 1.0, "cm": 72 / 2.54, "mm": 72 / 25.4, "in": 72.0}  # sans unité = px CSS (96 dpi = 0,75 pt)


def _dim_pt(v):
    """'300', '300px', '5cm', '50%'… -> ('pt', points) ou ('%', pourcentage) ; None si illisible."""
    m = re.match(r"\s*([\d.]+)\s*(px|pt|cm|mm|in|%)?\s*$", str(v), re.I)
    if not m: return None
    try: n = float(m.group(1))
    except ValueError: return None
    u = (m.group(2) or "").lower()
    return ("%", n) if u == "%" else ("pt", n * _PT_PAR_UNITE[u])


def _img_spec(a: dict, meta: dict | None = None) -> dict:
    """Taille demandée d'une image : attributs width/height de <img>, style="width:…;height:…", ou métadonnées de sortie Jupyter (width/height en px)."""
    sp = {}
    for k in ("width", "height"):
        v = (meta or {}).get(k, (a or {}).get(k))
        m = re.search(r"(?:^|;)\s*" + k + r"\s*:\s*([^;]+)", (a or {}).get("style") or "", re.I)
        if m: v = m.group(1)
        d = _dim_pt(v) if v not in (None, "") else None
        if d and d[1] > 0: sp[k[0]] = d
    return sp


def img_size_pt(data: bytes, spec: dict | None, max_w: float, max_h: float) -> tuple[float, float]:
    """Taille finale (points) d'une image dans une page : celle demandée (width/height ; % = part de la largeur utile), sinon sa taille naturelle
    à 96 dpi. Un seul côté donné : proportions gardées. Jamais plus grande que la zone utile (proportions gardées)."""
    from PIL import Image as _PIL
    with _PIL.open(io.BytesIO(data)) as im: nw, nh = im.size
    sp = spec or {}
    w = None if "w" not in sp else (sp["w"][1] * max_w / 100 if sp["w"][0] == "%" else sp["w"][1])
    h = None if "h" not in sp else (sp["h"][1] * nh * 0.75 / 100 if sp["h"][0] == "%" else sp["h"][1])
    if w is None and h is None: w, h = nw * 0.75, nh * 0.75
    elif h is None: h = w * nh / nw
    elif w is None: w = h * nw / nh
    k = min(1.0, max_w / w, max_h / h)
    return w * k, h * k


# ── noyau Python (ipykernel via jupyter_client) ─────────────────────────────────────────────────────────────────────────
def kernel_available() -> bool:
    import importlib.util as u
    return all(u.find_spec(m) for m in ("jupyter_client", "ipykernel"))


def kernel_output(msg_type: str, c: dict):
    """Message iopub -> sortie nbformat ; \"clear\" pour clear_output ; None pour le reste."""
    if msg_type == "stream": return {"output_type": "stream", "name": c.get("name", "stdout"), "text": c.get("text", "")}
    if msg_type == "execute_result": return {"output_type": "execute_result", "execution_count": c.get("execution_count"),
                                             "data": c.get("data", {}), "metadata": c.get("metadata", {})}
    if msg_type in ("display_data", "update_display_data"): return {"output_type": "display_data", "data": c.get("data", {}), "metadata": c.get("metadata", {})}
    if msg_type == "error": return {"output_type": "error", "ename": c.get("ename", ""), "evalue": c.get("evalue", ""), "traceback": c.get("traceback", [])}
    return "clear" if msg_type == "clear_output" else None


class KernelSession:
    """Un noyau par notebook. Les méthodes bloquantes (start, execute, restart) se lancent dans un fil ; les rappels sont appelés
    depuis ce fil (l'appelant GTK les renvoie dans la boucle principale avec GLib.idle_add)."""

    def __init__(self, cwd=None, python=None):
        self.cwd, self.python, self.km, self.kc = (str(cwd) if cwd else None), python, None, None

    def start(self):
        from jupyter_client.manager import KernelManager
        km = KernelManager(kernel_name="python3")
        if self.python and self.python != sys.executable:  # autre interpréteur (environnement choisi) : même module, autre python
            km.kernel_cmd = [self.python, "-m", "ipykernel_launcher", "-f", "{connection_file}"]
        km.start_kernel(cwd=self.cwd)
        kc = km.client(); kc.start_channels(); kc.wait_for_ready(timeout=60)
        self.km, self.kc = km, kc

    @property
    def alive(self) -> bool:
        return bool(self.km and self.km.is_alive())

    def execute(self, code: str, on_item, should_stop=lambda: False, identifiants=False):
        """Exécute `code` ; on_item(\"count\", n) | on_item(\"output\", dict) | on_item(\"clear\", None). Retourne True si fini sans panne du noyau."""
        mid = self.kc.execute(code, store_history=True, allow_stdin=False)  # input() : erreur claire plutôt que blocage
        while True:
            try:
                m = self.kc.get_iopub_msg(timeout=0.5)
            except _q.Empty:
                if not self.alive:
                    on_item("output", {"output_type": "error", "ename": "KernelDied", "evalue": "", "traceback": ["The kernel died."]})
                    return False
                continue
            if m["parent_header"].get("msg_id") != mid: continue
            mt, c = m["msg_type"], m["content"]
            if mt == "status" and c.get("execution_state") == "idle": return True
            if mt == "execute_input": on_item("count", c.get("execution_count"))
            else:
                o = kernel_output(mt, c)
                if o == "clear": on_item("clear", None)
                elif o:
                    # demandé par la page seulement : de quoi remplacer sur place un update_display (clé retirée avant enregistrement)
                    if identifiants and (ident := (c.get("transient") or {}).get("display_id")):
                        o["transient"] = {"id": ident, "maj": mt == "update_display_data"}
                    on_item("output", o)

    def interrupt(self):
        if self.alive: self.km.interrupt_kernel()

    def restart(self):
        self.km.restart_kernel(now=True); self.kc.wait_for_ready(timeout=60)

    def shutdown(self):
        try:
            if self.kc: self.kc.stop_channels()
            if self.km: self.km.shutdown_kernel(now=True)
        except Exception:
            pass
        self.km = self.kc = None


# ── Markdown / HTML -> blocs ────────────────────────────────────────────────────────────────────────────────────────────
# Blocs : ("h", niveau, runs) ("p", runs) ("li", runs, (profondeur, puce)) ("quote", runs) ("pre", texte) ("hr",)
#         ("table", lignes) ("code", n, source) ("out", texte) ("err", texte) ("image", octets) ; runs = [(texte, {"b","i","c"})]
class _Flat(HTMLParser):
    def __init__(s, base=None):
        super().__init__(convert_charrefs=True)
        s.out, s.runs, s.fl, s.kind, s.lvl, s.lists, s.pre, s.rows, s.row, s.cell, s.skip, s.quote = [], [], [], None, 0, [], None, None, None, None, 0, 0
        s._li, s.base, s.stk = (0, "•"), base, []  # stk : (balise, drapeaux qu'elle a ajoutés) pour les retirer à sa fermeture

    def _flush(s, extra=None):
        if any(r[0].strip() for r in s.runs):
            k = "quote" if (s.quote and s.kind in (None, "p")) else (s.kind or "p")
            s.out.append(("h", s.lvl, s.runs) if k == "h" else (k, s.runs, extra or s._li) if k == "li" else (k, s.runs))
        s.runs, s.kind = [], None

    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == "p": s._pop("p")  # en HTML, un nouveau <p> ferme le précédent : sa mise en forme ne déborde pas
        if tag not in ("br", "hr", "img", "input", "meta", "link", "wbr"):  # mise en forme portée par la balise (style=, color=, align=…)
            f = _style_flags(tag, a); s.stk.append((tag, f)); s.fl.extend(f)
        if tag in ("style", "script"): s.skip += 1
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"): s._flush(); s.kind, s.lvl = "h", int(tag[1])
        elif tag == "p": s._flush(); s.kind = "p"
        elif tag in ("ul", "ol"): s._flush(); s.lists.append([tag, 0])
        elif tag == "li":
            s._flush()
            if s.lists: s.lists[-1][1] += 1
            s.kind = "li"; s._li = (max(0, len(s.lists) - 1), "•" if not s.lists or s.lists[-1][0] == "ul" else f"{s.lists[-1][1]}.")
        elif tag == "pre": s._flush(); s.pre = []
        elif tag in ("strong", "b"): s.fl.append("b")
        elif tag in ("em", "i"): s.fl.append("i")
        elif tag == "code": s.fl.append("c")
        elif tag == "br": s._add("\n")
        elif tag == "hr": s._flush(); s.out.append(("hr",))
        elif tag == "blockquote": s._flush(); s.quote += 1
        elif tag == "table": s._flush(); s.rows = []
        elif tag == "tr" and s.rows is not None: s.row = []
        elif tag in ("td", "th") and s.row is not None: s.cell = []
        elif tag == "img":
            b = _load_img(a.get("src", ""), s.base) if s.cell is None and s.pre is None else None
            if b: s._flush(); s.out.append(("image", b, _img_spec(a)))
            else: s._add("[" + (a.get("alt") or "image") + "]")

    def _pop(s, tag):
        for i in range(len(s.stk) - 1, -1, -1):
            if s.stk[i][0] == tag:
                for x in s.stk.pop(i)[1]: del s.fl[len(s.fl) - 1 - s.fl[::-1].index(x)]
                return

    def handle_endtag(s, tag):
        s._end(tag); s._pop(tag)

    def _end(s, tag):
        if tag in ("style", "script"): s.skip = max(0, s.skip - 1)
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6", "p"): s._flush()
        elif tag == "li": s._flush(s._li)
        elif tag in ("ul", "ol"): s._flush(s._li); s.lists and s.lists.pop()
        elif tag == "pre" and s.pre is not None: s.out.append(("pre", "".join(s.pre).strip("\n"))); s.pre = None
        elif tag in ("strong", "b") and "b" in s.fl: s.fl.remove("b")
        elif tag in ("em", "i") and "i" in s.fl: s.fl.remove("i")
        elif tag == "code" and "c" in s.fl: s.fl.remove("c")
        elif tag == "blockquote": s._flush(); s.quote = max(0, s.quote - 1)
        elif tag in ("td", "th") and s.cell is not None: s.row.append(" ".join("".join(s.cell).split())); s.cell = None
        elif tag == "tr" and s.row is not None: s.rows.append(s.row); s.row = None
        elif tag == "table" and s.rows is not None:
            if s.rows: s.out.append(("table", s.rows))
            s.rows = None

    def _add(s, txt):
        if s.pre is not None: s.pre.append(txt)
        elif s.cell is not None: s.cell.append(txt)
        else:
            if s.kind is None: s.kind = "p"
            s.runs.append((txt, tuple(s.fl)))

    def handle_data(s, d):
        if s.skip: return
        if s.pre is None and s.cell is None:
            d = d.replace("\n", " ")
            if not d.strip() and not s.runs: return
        s._add(d)

    def close(s):
        super().close(); s._flush(); return s.out


def html_blocks(html: str, base=None) -> list:
    p = _Flat(base); p.feed(html or ""); return p.close()


def md_blocks(text: str, base=None) -> list:
    """Cellule Markdown -> blocs ; le HTML en ligne passe (comme Jupyter) ; `base` : dossier du notebook, pour les images relatives."""
    from .widgets.markdown_preview import md_to_html  # même convertisseur que l'aperçu Markdown
    return html_blocks(md_to_html(text or ""), base)


def output_blocks(o: dict, rich: bool = False) -> list:
    """Sortie nbformat -> blocs. rich=True (écran) : le HTML devient des blocs ; sinon (PDF/DOCX) le texte brut prime, sauf un tableau HTML (DataFrame) qui reste un tableau."""
    ot, clean = o.get("output_type"), (lambda x: x) if rich else strip_ansi  # à l'écran, les couleurs ANSI sont gardées
    if ot == "stream": return [("err" if o.get("name") == "stderr" else "out", clean(o.get("text", "")))]
    if ot == "error": return [("err", clean("\n".join(o.get("traceback") or []) or f"{o.get('ename')}: {o.get('evalue')}"))]
    d = o.get("data") or {}
    for k in ("image/png", "image/jpeg"):
        if k in d:
            try: return [("image", base64.b64decode(_join(d[k])), _img_spec({}, (o.get("metadata") or {}).get(k)))]
            except Exception: pass
    if "text/markdown" in d: return md_blocks(_join(d["text/markdown"]))
    if "text/html" in d and (rich or "<table" in _join(d["text/html"])):   # tableau pandas (DataFrame) : tableau tracé aussi dans le PDF/DOCX, pas le texte brut
        b = html_blocks(_join(d["text/html"]))
        if b: return b
    if "text/plain" in d:
        txt = _join(d["text/plain"])
        return [("out", clean(_chaine_multiligne(txt) if ot == "execute_result" else txt))]
    return []


def _chaine_multiligne(txt: str) -> str:
    """Résultat `Out[n]` qui est la représentation (repr) d'une chaîne contenant des retours à la ligne : on affiche la chaîne elle-même,
    avec ses vrais retours à la ligne (comme print). Chaîne d'une seule ligne, ou autre résultat : texte inchangé (guillemets gardés, comme Jupyter)."""
    t_ = txt.strip()
    if len(t_) < 2 or t_[0] not in "'\"" or t_[-1] != t_[0] or "\\n" not in t_: return txt
    try:
        import ast
        v = ast.literal_eval(t_)
    except Exception: return txt   # pas une chaîne littérale valide : on ne touche à rien
    return v if isinstance(v, str) and "\n" in v else txt


def notebook_blocks(nb: dict, with_code: bool = True, base=None) -> list:
    """Notebook entier -> blocs, dans l'ordre : l'unique source du PDF et du DOCX. Cellule étiquetée remove_cell : jamais exportée ;
    cellule brute « [[toc]] » : repère du sommaire ; légende d'une cellule de code : bloc ("cap", "fig"|"tab", texte).
    with_code=False : le code des cellules est omis (le rapport garde leurs résultats) ; le rapport exporté l'omet par défaut."""
    out = []
    for c in nb["cells"]:
        k, src, md = c.get("cell_type"), c.get("source", ""), c.get("metadata") or {}
        if NO_EXPORT_TAG in (md.get("tags") or []): continue
        if k == "markdown": out += md_blocks(src, base)
        elif k == "raw": out.append(("toc",) if src.strip() == TOC_MARK else ("pre", src))
        elif k == "code":
            if with_code: out.append(("code", c.get("execution_count"), src))
            n0 = len(out)
            for o in c.get("outputs", []): out += output_blocks(o)
            if (md.get("gs_caption") or "").strip():
                out.append(("cap", "fig" if any(b[0] == "image" for b in out[n0:]) else "tab", md["gs_caption"].strip()))
    return out


def report_blocks(nb: dict, base=None) -> list:
    """Blocs du rapport exporté : page de garde, sommaire et listes, corps (légendes numérotées Figure n / Tableau n), sauts de page.
    Blocs en plus : ("cover", lignes) ("toc", titres, figures, tableaux) ("pagebreak",) ; ("cap", genre, n, texte)."""
    cv, body, n, caps, heads, mid = get_cover(nb), notebook_blocks(nb, bool(get_style(nb)["include_code"]), base), {"fig": 0, "tab": 0}, {"fig": [], "tab": []}, [], []
    for b in body:
        if b[0] == "cap": n[b[1]] += 1; b = ("cap", b[1], n[b[1]], b[2]); caps[b[1]].append((b[2], b[3]))
        elif b[0] == "h" and b[1] <= 3: heads.append((b[1], _plain(b[2]).strip()))
        mid.append(b)
    toc = ("toc", heads, caps["fig"], caps["tab"]); pb = ("pagebreak",)
    seen, body = False, []
    for b in mid:  # repère « [[toc]] » : le premier devient le sommaire (si demandé), les autres disparaissent
        if b[0] == "toc":
            if cv.get("toc") and not seen: body += [pb, toc, pb]
            seen = True
        else:
            if cv.get("break_h1") and b[0] == "h" and b[1] == 1: body.append(pb)
            body.append(b)
    out = ([("cover", cover_lines(cv)), pb] if cover_filled(cv) else []) + ([toc, pb] if cv.get("toc") and not seen and (heads or caps["fig"] or caps["tab"]) else []) + body
    res = []
    for b in out:  # jamais de saut de page en tête, en queue ou en double
        if b[0] == "pagebreak" and (not res or res[-1][0] == "pagebreak"): continue
        res.append(b)
    while res and res[-1][0] == "pagebreak": res.pop()
    return res


# ── exports ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _plain(runs) -> str:
    return "".join(r[0] for r in runs)


# ───────────────────────── Tableaux de rapport (PDF, DOCX, exports système) ─────────────────────────
# Un seul moteur de mise en page : largeurs de colonnes calculées sur le contenu (jamais de mot coupé tant que la page le permet),
# chiffres alignés à droite, lignes de total repérées, filets fins, en-tête répété à chaque page, lignes jamais coupées en deux.
_NUM_RE = re.compile(r"^\(?[+\-\u2212\u2013]?\s*[€$£]?\s*(?:\d{1,3}(?:[\s\u00a0\u202f.,']\d{3})+|\d+)(?:[.,]\d+)?\s*"
                     r"(?:%|pts?|[kKMG]?\s?[€$£]|Md\s?[€$£]?|[kMG]|x|\u00d7|ms|s|h|j|jours?|bn|mn)?\)?$")
_NEUTRAL = {"", "-", "\u2013", "\u2014", "n/a", "n.a.", "na", "nd", "n/d", "ns", "\u2026", "..."}
_TOTAL_RE = re.compile(r"^\s*(total|totaux|somme|sous-total|ensemble|grand total|sum)\b", re.I)


def table_numeric_cols(rows: list) -> list:
    """Colonnes numériques (>= 80 % des cellules non vides du corps sont des nombres, pourcentages, montants...) : alignées à droite."""
    n = max(len(r) for r in rows); out = []
    for j in range(n):
        vals = [str(r[j]).strip() for r in rows[1:] if j < len(r) and str(r[j]).strip().lower() not in _NEUTRAL]
        out.append(bool(vals) and sum(1 for v in vals if _NUM_RE.match(v)) / len(vals) >= 0.8)
    return out


def table_col_widths(rows: list, width: float, font: str, bold_font: str, size: float, pad_x: float = 5.0, floor: float = 0.72, num=None) -> tuple:
    """(largeurs en points, corps de police). Chaque colonne reçoit au moins la largeur de son mot le plus long (aucun mot coupé) ;
    le reste de la place va aux colonnes de texte long, au prorata de ce qu'elles ont besoin. Si même les mots les plus longs ne tiennent pas
    sur la page, la police diminue (jusqu'à `floor` x la taille d'origine) avant de resserrer les colonnes."""
    from reportlab.pdfbase.pdfmetrics import stringWidth as sw
    n = max(len(r) for r in rows); sz = size
    while True:
        mins, maxs = [0.0] * n, [0.0] * n
        for i, r in enumerate(rows):
            f = bold_font if i == 0 else font
            for j in range(n):
                c = str(r[j]) if j < len(r) else ""
                ws = c.split()
                if not ws: continue
                mins[j] = max(mins[j], max(sw(w, f, sz) for w in ws))
                maxs[j] = max(maxs[j], max(sw(" ".join(l.split()), f, sz) for l in c.split("\n")))
        ex = [2 * pad_x + 1.5 + (6 if num and num[j] else 0) for j in range(n)]   # colonne numérique : marge droite élargie, pour ne pas coller au texte voisin
        mins = [m + e for m, e in zip(mins, ex)]; maxs = [max(a + e, m) for a, e, m in zip(maxs, ex, mins)]
        if sum(mins) <= width or sz <= size * floor: break
        sz = max(size * floor, sz - 0.5)
    nat = sum(maxs)
    target = width if nat > 0.7 * width else min(width, max(nat * 1.15, 0.5 * width))   # tableau étroit : pas étiré sur toute la page
    if nat <= target:
        ws_ = [m * target / nat for m in maxs]
    elif sum(mins) >= target:
        ws_ = [m * target / sum(mins) for m in mins]
    else:   # partage équitable : les colonnes courtes reçoivent d'abord leur largeur naturelle (pas de retour à la ligne inutile), le reste va aux colonnes de texte long
        ws_ = mins[:]; free = target - sum(mins); left = n
        for j in sorted(range(n), key=lambda j: maxs[j] - mins[j]):
            give = min(maxs[j] - mins[j], free / left); ws_[j] += give; free -= give; left -= 1
    return ws_, sz


def pdf_table(rows: list, width: float, font: str, bold_font: str, size: float = 8.5, text_color: str = "#222222",
              head_bg: str = "#eeeeee", accent: str = "#303f9f", align_cols=None):
    """Tableau ReportLab de qualité « rapport de direction » (voir le bloc de commentaires ci-dessus). rows[0] = en-têtes."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, Table, TableStyle
    hx = colors.HexColor
    n = max(len(r) for r in rows); rows = [[_CTRL.sub("", str(c)) for c in list(r) + [""] * (n - len(r))] for r in rows]
    num = align_cols if align_cols is not None else table_numeric_cols(rows)
    widths, sz = table_col_widths(rows, width, font, bold_font, size, num=num)
    lead = sz * 1.3
    mk = lambda name, fn, al, col: ParagraphStyle(name, fontName=fn, fontSize=sz, leading=lead, alignment=al, textColor=hx(col), splitLongWords=1)
    body_l, body_r = mk("tb_l", font, TA_LEFT, text_color), mk("tb_r", font, TA_RIGHT, text_color)
    head_l, head_r = mk("th_l", bold_font, TA_LEFT, text_color), mk("th_r", bold_font, TA_RIGHT, text_color)
    tot_l, tot_r = mk("tt_l", bold_font, TA_LEFT, text_color), mk("tt_r", bold_font, TA_RIGHT, text_color)
    totals = [i for i, r in enumerate(rows) if i and _TOTAL_RE.match(r[0])]
    data = []
    for i, r in enumerate(rows):
        sty = (head_l, head_r) if i == 0 else (tot_l, tot_r) if i in totals else (body_l, body_r)
        data.append([Paragraph(_esc(c).replace("\n", "<br/>"), sty[1] if num[j] else sty[0]) for j, c in enumerate(r)])
    ac, hair = hx(accent), hx("#d9dce1")
    cmds = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)] + [("RIGHTPADDING", (j, 0), (j, -1), 11) for j in range(n) if num[j]] + [
            ("BACKGROUND", (0, 0), (-1, 0), hx(head_bg)), ("LINEABOVE", (0, 0), (-1, 0), 1.0, ac), ("LINEBELOW", (0, 0), (-1, 0), 1.0, ac),
            ("LINEBELOW", (0, -1), (-1, -1), 1.0, ac)]
    if len(rows) > 2:
        cmds += [("LINEBELOW", (0, 1), (-1, -2), 0.25, hair), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, hx("#f6f7f9")]),
                 ("NOSPLIT", (0, 0), (-1, 1)), ("NOSPLIT", (0, -2), (-1, -1))]   # jamais l'en-tête seul, jamais une seule ligne orpheline en fin de tableau
    for i in totals: cmds += [("LINEABOVE", (0, i), (-1, i), 0.75, hx(text_color)), ("BACKGROUND", (0, i), (-1, i), hx(head_bg))]
    return Table(data, colWidths=widths, repeatRows=1, hAlign="CENTER" if sum(widths) < width - 1 else "LEFT", style=TableStyle(cmds))


def export_pdf(nb: dict, path, title: str = "", base=None) -> None:
    """PDF ReportLab (A4) : page de garde, sommaire avec numéros de page, listes des figures et tableaux, titres, Markdown (couleurs, polices, tailles,
    alignements, liens, images), sorties texte, images, tableaux, légendes numérotées, pied de page ; sans le code (sauf réglage contraire).
    Aspect : nb["metadata"]["gs_style"] (polices installées sur le système) ; DejaVu (livrée avec matplotlib) sinon."""
    from reportlab.lib import colors, pagesizes
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import CondPageBreak, Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.platypus.tableofcontents import TableOfContents
    sans, mono = "Helvetica", "Courier"
    try:
        import matplotlib
        d = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
        for n, f in (("GS", "DejaVuSans"), ("GS-B", "DejaVuSans-Bold"), ("GS-I", "DejaVuSans-Oblique"), ("GS-BI", "DejaVuSans-BoldOblique"),
                     ("GSM", "DejaVuSansMono"), ("GSM-B", "DejaVuSansMono-Bold")):
            pdfmetrics.registerFont(TTFont(n, str(d / f"{f}.ttf")))
        pdfmetrics.registerFontFamily("GS", normal="GS", bold="GS-B", italic="GS-I", boldItalic="GS-BI")
        pdfmetrics.registerFontFamily("GSM", normal="GSM", bold="GSM-B", italic="GSM", boldItalic="GSM-B")
        sans, mono = "GS", "GSM"
    except Exception:
        pass
    bolds = {"GS": "GS-B", "GSM": "GSM-B", "Helvetica": "Helvetica-Bold", "Courier": "Courier-Bold"}
    cache = {}

    def reg(fam, fb):  # famille installée -> police ReportLab (4 variantes, via son fichier .ttf) ; repli `fb` si absente ou illisible
        if not fam: return fb
        if fam not in cache:
            try:
                key = "U_" + re.sub(r"\W+", "_", fam); nm = {(b, i): f"{key}-{b}{i}" for b in (0, 1) for i in (0, 1)}
                for (b, i), n in nm.items(): pdfmetrics.registerFont(TTFont(n, font_file(fam, bool(b), bool(i))))
                pdfmetrics.registerFontFamily(nm[0, 0], normal=nm[0, 0], bold=nm[1, 0], italic=nm[0, 1], boldItalic=nm[1, 1]); bolds[nm[0, 0]] = nm[1, 0]; cache[fam] = nm[0, 0]
            except Exception:
                cache[fam] = None
        return cache[fam] or fb

    ss = get_style(nb); kz = ss["body_size"] / 10; sans = reg(ss["body_font"], sans); mono = reg(ss["mono_font"], mono); hfont = reg(ss["heading_font"], sans)
    bold, hbold = bolds[sans], bolds[hfont]; hx = lambda c: colors.HexColor(c); bcol = hx(ss["body_color"] or "#000000"); acc = ss["accent_color"]
    st = getSampleStyleSheet(); W = pagesizes.A4[0] - 4 * cm
    body = ParagraphStyle("nbp", parent=st["BodyText"], fontName=sans, fontSize=ss["body_size"], leading=ss["body_size"] * 1.4, textColor=bcol, alignment=TA_JUSTIFY if ss["justify"] else TA_LEFT)
    code = ParagraphStyle("nbc", fontName=mono, fontSize=8 * kz, leading=10.5 * kz, backColor=colors.HexColor("#f5f5f5"), borderPadding=3, spaceBefore=6, spaceAfter=4)
    outs = ParagraphStyle("nbo", parent=code, backColor=None, borderPadding=0, spaceBefore=0, spaceAfter=4)
    errs = ParagraphStyle("nbe", parent=outs, textColor=colors.HexColor("#b71c1c"))
    quote = ParagraphStyle("nbq", parent=body, leftIndent=14, textColor=hx(ss["quote_color"]))
    heads = {n: ParagraphStyle(f"nbh{n}", parent=body, fontName=hbold, fontSize=H_PT[n - 1] * kz, leading=(H_PT[n - 1] + 4) * kz, spaceBefore=10, spaceAfter=6, alignment=TA_LEFT,
                               textColor=hx(ss["heading_color"] or ss["body_color"] or "#000000")) for n in range(1, 7)}
    capst = ParagraphStyle("nbcap", parent=body, fontSize=9 * kz, alignment=TA_CENTER, textColor=colors.HexColor("#444444"), spaceAfter=8)
    tabcap = ParagraphStyle("nbtcap", parent=body, fontSize=9 * kz, leading=12 * kz, alignment=TA_LEFT, textColor=bcol, spaceBefore=10, spaceAfter=5)
    tab_at = tab_end = land_tail = 0; tab_at = None
    # tab_at : position du dernier tableau dans le récit (sa légende vient se placer au-dessus)
    cs = lambda n, **kw: ParagraphStyle(n, parent=body, alignment=TA_CENTER, **kw)
    cover_st = {"inst": cs("cv1", fontName=hbold, fontSize=15, leading=19), "inst2": cs("cv2", fontSize=11), "small": cs("cv3", fontSize=10, textColor=colors.HexColor("#555555")),
                "type": cs("cv4", fontName=hbold, fontSize=12, textColor=hx(acc), spaceBefore=14), "title": cs("cv5", fontName=hbold, fontSize=26, leading=32, spaceBefore=6, spaceAfter=6),
                "subtitle": cs("cv6", fontSize=14, leading=18, textColor=colors.HexColor("#444444")), "label": cs("cv7", fontSize=8, textColor=colors.HexColor("#777777"), spaceAfter=2),
                "name": cs("cv8", fontSize=12, leading=16), "meta": cs("cv9", fontSize=10, textColor=colors.HexColor("#555555"))}

    def inline(runs):
        s = ""
        for txt, fl in runs:
            t_ = _esc(_CTRL.sub("", txt)).replace("\n", "<br/>"); r = run_style(fl)
            if "c" in r: t_ = f'<font face="{mono}">{t_}</font>'
            if "b" in r: t_ = f"<b>{t_}</b>"
            if "i" in r: t_ = f"<i>{t_}</i>"
            if "u" in r: t_ = f"<u>{t_}</u>"
            if "s" in r: t_ = f"<strike>{t_}</strike>"
            if "sup" in r: t_ = f"<super>{t_}</super>"
            if "sub" in r: t_ = f"<sub>{t_}</sub>"
            ft = {"face": reg(r["font"], None) if r.get("font") else None, "size": r.get("size"), "color": r.get("color"), "backColor": r.get("bg")}
            if any(ft.values()): t_ = "<font " + " ".join(f'{a}="{v}"' for a, v in ft.items() if v) + f">{t_}</font>"
            if r.get("href"): t_ = f'<a href="{_esc(r["href"])}" color="{acc}"><u>{t_}</u></a>'
            s += t_
        return s

    AL = {"center": TA_CENTER, "right": TA_RIGHT, "justify": TA_JUSTIFY, "left": TA_LEFT}
    para = lambda runs, sty: Paragraph(inline(runs), ParagraphStyle("nbal", parent=sty, alignment=AL[block_align(runs)]) if block_align(runs) else sty)  # alignement demandé en Markdown/HTML

    def entry(par, kind, level, text):  # repère lu par _Doc.afterFlowable pour remplir sommaire et listes (avec la page)
        par._nb_toc = (kind, level, text); return par

    class _List(TableOfContents):  # liste à part (figures, tableaux) : n'écoute que son propre genre de repère
        def __init__(s, kind, **k): super().__init__(**k); s._nb_kind = kind
        def notify(s, kind, stuff):
            if kind == s._nb_kind: s.addEntry(*stuff)

    class _Doc(SimpleDocTemplate):
        def afterFlowable(s, f):
            e = getattr(f, "_nb_toc", None)
            if e: s.notify(e[0], (e[1], e[2], s.page))

    def listing(kind, levels=1):
        lst = _List(kind, dotsMinLevel=0) if kind != "TOCEntry" else TableOfContents(dotsMinLevel=0)
        lst.levelStyles = [ParagraphStyle(f"nbtoc{kind}{i}", parent=body, leftIndent=14 * i, firstLineIndent=0, spaceBefore=3 if i else 5, fontName=bold if (i == 0 and kind == "TOCEntry") else sans) for i in range(levels)]
        return lst

    pre = lambda txt, sty: Preformatted(_CTRL.sub("", txt), sty, maxLineLength=96)
    blocks = report_blocks(nb, base); has_cover = any(b[0] == "cover" for b in blocks)
    story = [Paragraph(_esc(title or "Notebook"), heads[1])] if title and not has_cover else []
    for b in blocks:
        k = b[0]
        if k == "h":
            story.append(CondPageBreak(3.5 * cm))   # un titre n'est jamais seul en bas de page
            p = para(b[2], heads[b[1]])
            story.append(entry(p, "TOCEntry", b[1] - 1, _esc(_plain(b[2]).strip())) if b[1] <= 3 else p)
        elif k == "p": story.append(para(b[1], body))
        elif k == "quote": story.append(para(b[1], quote))
        elif k == "li": story.append(Paragraph(f"{b[2][1]} " + inline(b[1]), ParagraphStyle("nbl", parent=body, leftIndent=14 + 14 * b[2][0], firstLineIndent=-10, alignment=AL.get(block_align(b[1]), body.alignment))))
        elif k == "pre": story.append(pre(b[1], code))
        elif k == "code":
            story.append(Paragraph(f'<font color="#303f9f">In [{b[1] if b[1] is not None else " "}]:</font>', ParagraphStyle("nbi", parent=body, fontSize=8, spaceBefore=6, spaceAfter=0)))
            story.append(pre(b[2], code))
        elif k in ("out", "err"): story.append(pre(b[1], outs if k == "out" else errs))
        elif k == "hr": story.append(Spacer(1, 8))
        elif k == "pagebreak": story.append(PageBreak())
        elif k == "cap":
            lab = f"{t('notebook_core.py:fig_label' if b[1] == 'fig' else 'notebook_core.py:tab_label')} {b[2]} — {b[3]}"
            if b[1] == "tab" and tab_at is not None and len(story) == tab_end:   # légende de tableau : AU-DESSUS du tableau, solidaire de lui
                head = f"{t('notebook_core.py:tab_label')} {b[2]}"
                story.insert(tab_at, entry(Paragraph(f"<b>{_esc(head)}</b> — {_esc(str(b[3]))}", tabcap), "LOT", 0, _esc(lab))); tab_at = None
            else:
                story.append(entry(Paragraph(f"<i>{_esc(lab)}</i>", capst), "LOF" if b[1] == "fig" else "LOT", 0, _esc(lab)))
        elif k == "cover":
            story.append(Spacer(1, 0.5 * cm))
            for ln in b[1]:
                if ln[0] == "gap": story.append(Spacer(1, 0.6 * cm))
                elif ln[0] == "logo":
                    try:
                        w, h = ImageReader(io.BytesIO(ln[1])).getSize(); s = min(4 * cm / w, 2.5 * cm / h)
                        story.append(Image(io.BytesIO(ln[1]), width=w * s, height=h * s, hAlign="CENTER"))
                    except Exception:
                        pass
                else: story.append(Paragraph(_esc(ln[1].upper() if ln[0] == "label" else ln[1]).replace("\n", "<br/>"), cover_st[ln[0]]))
        elif k == "toc":
            for title_key, kind, items, lv in (("toc_title", "TOCEntry", b[1], 3), ("lof_title", "LOF", b[2], 1), ("lot_title", "LOT", b[3], 1)):
                if not items: continue
                story += [Paragraph(_esc(t("notebook_core.py:" + title_key)), ParagraphStyle("nbtt", parent=heads[1], spaceBefore=14 if kind != "TOCEntry" else 0)), listing(kind, lv)]
        elif k == "table":
            if not b[1]: continue
            tb = pdf_table(b[1], W, sans, bold, 8.5 * kz, ss["body_color"] or "#222222", ss["table_head_bg"], acc)
            story.append(CondPageBreak(min(tb.wrap(W, 10 ** 6)[1] + 30, 20 * cm) if len(b[1]) <= 14 else 5 * cm))   # petit tableau : jamais coupé entre deux pages ; grand : au moins la légende, l'en-tête et quelques lignes
            tab_at = len(story); story.append(tb); story.append(Spacer(1, 12))
            tab_end = len(story)
        elif k == "image":
            try:
                w, h = img_size_pt(b[1], b[2] if len(b) > 2 else None, W, 18 * cm)
                story += [Image(io.BytesIO(b[1]), width=w, height=h, hAlign="LEFT"), Spacer(1, 6)]
            except Exception:
                pass

    def footer(cv, doc):  # numéro de page (pas sur la page de garde)
        cv.saveState(); cv.setFont(sans, 8); cv.setFillColor(colors.HexColor("#777777")); cv.drawCentredString(cv._pagesize[0] / 2, 1 * cm, str(doc.page)); cv.restoreState()
    doc = _Doc(str(path), pagesize=pagesizes.A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm, title=title or "Notebook")
    first = (lambda *_: None) if has_cover else footer
    doc.multiBuild(story or [Spacer(1, 1)], onFirstPage=first, onLaterPages=footer)


def docstring_markdown(textes: list) -> str:
    """Cellules Markdown qui se suivent -> une seule docstring, Python valide quel que soit leur contenu."""
    texte = "\n\n".join(t.strip("\n") for t in textes)
    if "\\" in texte and '"""' not in texte:      # LaTeX, chemins Windows : gardés tels quels
        return 'r"""\n' + texte + '\n"""'
    return '"""\n' + texte.replace("\\", "\\\\").replace('"""', '\\"\\"\\"') + '\n"""'


def export_script(nb: dict, python_seul: bool = False) -> str:
    """Notebook -> script Python au format « # %% » (VS Code, Spyder, Jupytext) : code tel quel, magics (%, !) commentées pour
    que le script reste exécutable avec python. Le Markdown devient docstring : dans la classe ou la fonction d'où il vient,
    sinon à la racine. Le texte brut est en commentaires (ignoré avec python_seul=True) ; les cellules %%bash sont ignorées."""
    from .docstrings_cellules import replacer      # import tardif : ce module-là importe celui-ci
    elements = []
    for c in nb["cells"]:
        k, src = c.get("cell_type"), c.get("source", "").rstrip("\n")
        meta = c.get("metadata") or {}
        if not src.strip() or src.startswith("%%bash") or (python_seul and k == "raw"):
            continue
        if k == "markdown" and NO_EXPORT_TAG in (meta.get("tags") or []):
            continue
        elements.append((k, src, meta))
    out, notes = ["# -*- coding: utf-8 -*-"], []
    for k, src, _ in replacer(elements):
        if k == "markdown":
            notes.append(src)
            continue
        if notes:
            out += ["", docstring_markdown(notes)]
            notes = []
        if k == "code":
            out += ["", "# %%"] + [("# " + l if l.lstrip().startswith(("%", "!")) else l) for l in src.split("\n")]
        else:
            out += ["", "# %% [raw]"] + [("# " + l).rstrip() for l in src.split("\n")]
    if notes:
        out += ["", docstring_markdown(notes)]
    return "\n".join(out) + "\n"


def export_docx(nb: dict, path, title: str = "", base=None) -> None:
    """DOCX python-docx : mêmes blocs et même aspect que le PDF (page de garde, sommaire et listes en champs Word mis à jour à l'ouverture, titres,
    Markdown avec couleurs, polices, tailles, alignements et liens, sorties, images, tableaux, légendes numérotées) ; sans le code (sauf réglage contraire).
    Les polices sont référencées par leur nom : Word les affiche si elles sont installées sur la machine du lecteur."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    from docx.text.run import Run
    doc = Document(); blocks = report_blocks(nb, base); ss = get_style(nb); mono_name = ss["mono_font"] or "Consolas"
    rgb = lambda c: RGBColor.from_string(c[1:].upper())

    def setfont(style, name):  # nom de police sur un style Word ; retire les polices « thème » qui l'emporteraient sinon
        style.font.name = name; rf = style.element.rPr.rFonts
        for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"): rf.attrib.pop(qn("w:" + a), None)
        rf.set(qn("w:eastAsia"), name)

    def shade(el, fill):  # fond coloré (paragraphe, cellule ou morceau de texte)
        sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), fill[1:].upper()); el.append(sh)

    nm = doc.styles["Normal"]; nm.font.size = Pt(ss["body_size"])
    if ss["body_font"]: setfont(nm, ss["body_font"])
    if ss["body_color"]: nm.font.color.rgb = rgb(ss["body_color"])
    for lv in range(0, 10):
        try: hs = doc.styles["Title" if lv == 0 else f"Heading {lv}"]
        except KeyError: continue
        if ss["heading_font"]: setfont(hs, ss["heading_font"])
        if ss["heading_color"]: hs.font.color.rgb = rgb(ss["heading_color"])
    if title and not any(b[0] == "cover" for b in blocks): doc.add_heading(title, 0)

    def link(par, url, txt):  # lien hypertexte (relation externe Word) ; renvoie le morceau de texte
        rid = par.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
        h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid); par._p.append(h); w = OxmlElement("w:r"); h.append(w); r = Run(w, par); r.text = txt; return r

    def runs(par, rs):
        for txt, fl in rs:
            x, tx = run_style(fl), _CTRL.sub("", txt)
            r = link(par, x["href"], tx) if x.get("href") else par.add_run(tx)
            if x.get("bg"): shade(r._r.get_or_add_rPr(), x["bg"])  # d'abord : python-docx place ensuite chaque propriété dans l'ordre du schéma
            if "b" in x: r.bold = True
            if "i" in x: r.italic = True
            if "u" in x or x.get("href"): r.underline = True
            if "s" in x: r.font.strike = True
            if "sup" in x: r.font.superscript = True
            if "sub" in x: r.font.subscript = True
            if "c" in x: r.font.name = mono_name
            elif x.get("font"): r.font.name = x["font"]
            if x.get("size"): r.font.size = Pt(float(x["size"]))
            if x.get("color") or x.get("href"): r.font.color.rgb = rgb(x.get("color") or ss["accent_color"])

    def align(par, rs, justify=False):  # alignement demandé en Markdown/HTML, sinon justifié si le réglage l'impose
        a = block_align(rs) or ("justify" if justify else "")
        if a: par.alignment = {"center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "left": WD_ALIGN_PARAGRAPH.LEFT}[a]

    def mono(txt, color=None, grey=False, label=None):
        p = doc.add_paragraph()
        if label: lr = p.add_run(label + "\n"); lr.font.size = Pt(8); lr.font.color.rgb = RGBColor(0x30, 0x3f, 0x9f)
        r = p.add_run(_CTRL.sub("", txt)); r.font.name = mono_name; r.font.size = Pt(8.5)
        if color: r.font.color.rgb = RGBColor(*color)
        if grey: shade(p._p.get_or_add_pPr(), "#f5f5f5")

    def fld(par, kind, text=None):  # morceau de champ Word : begin / instr / separate / end
        r = par.add_run()
        if kind == "instr":
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = text
        else:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind)
        r._r.append(e)

    def field_list(instr, items):  # champ sur plusieurs paragraphes ; le texte déjà présent s'affiche partout, Word le met à jour (numéros de page)
        for i, (lv, tx) in enumerate(items):
            p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.6 * lv)
            if i == 0: fld(p, "begin"); fld(p, "instr", instr); fld(p, "separate")
            p.add_run(_CTRL.sub("", tx))
            if i == len(items) - 1: fld(p, "end")

    def big(text, size=16):
        r = doc.add_paragraph().add_run(text); r.bold = True; r.font.size = Pt(size)

    sty = {"inst": (15, True, None), "inst2": (11, False, None), "small": (10, False, (0x55, 0x55, 0x55)), "type": (12, True, tuple(rgb(ss["accent_color"]))), "title": (26, True, None),
           "subtitle": (14, False, (0x44, 0x44, 0x44)), "label": (8, False, (0x77, 0x77, 0x77)), "name": (12, False, None), "meta": (10, False, (0x55, 0x55, 0x55))}
    for b in blocks:
        k = b[0]
        if k == "h":
            p = doc.add_heading("", min(b[1], 9)); runs(p, b[2]); align(p, b[2])  # le titre garde ses couleurs/polices du style ; le HTML peut les surcharger
        elif k in ("p", "quote"):
            p = doc.add_paragraph(style="Quote" if k == "quote" else None); runs(p, b[1]); align(p, b[1], k == "p" and ss["justify"])
            if k == "quote":
                for r in p.runs:
                    if r.font.color.rgb is None: r.font.color.rgb = rgb(ss["quote_color"])
        elif k == "li":
            p = doc.add_paragraph(style="List Bullet" if b[2][1] == "•" else "List Number"); runs(p, b[1]); align(p, b[1])
            p.paragraph_format.left_indent = Cm(0.63 * (b[2][0] + 1))
        elif k == "pre": mono(b[1], grey=True)
        elif k == "code": mono(b[2], grey=True, label=f"In [{b[1] if b[1] is not None else ' '}]:")
        elif k == "out": mono(b[1])
        elif k == "err": mono(b[1], color=(0xB7, 0x1C, 0x1C))
        elif k == "hr": doc.add_paragraph()
        elif k == "pagebreak": doc.add_page_break()
        elif k == "cap":
            lab = t("notebook_core.py:fig_label" if b[1] == "fig" else "notebook_core.py:tab_label")  # « Légende » Word + champ SEQ : la liste Word les retrouve
            p = doc.add_paragraph(style="Caption"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run(lab + " ")
            fld(p, "begin"); fld(p, "instr", f" SEQ {lab} \\* ARABIC "); fld(p, "separate"); p.add_run(str(b[2])); fld(p, "end"); p.add_run(" — " + _CTRL.sub("", b[3]))
        elif k == "cover":
            for ln in b[1]:
                if ln[0] == "gap": g = doc.add_paragraph(); g.paragraph_format.space_after = Pt(10); g.add_run(" ").font.size = Pt(4)
                elif ln[0] == "logo":
                    try: doc.add_picture(io.BytesIO(ln[1]), height=Cm(3)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                    except Exception: pass
                else:
                    size, bd, col = sty[ln[0]]; p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(2)
                    r = p.add_run(_CTRL.sub("", ln[1].upper() if ln[0] == "label" else ln[1])); r.bold = bd; r.font.size = Pt(size)
                    if col: r.font.color.rgb = RGBColor(*col)
        elif k == "toc":
            for title_key, instr, items, lv in (("toc_title", 'TOC \\o "1-3" \\h \\z \\u', [(h[0] - 1, h[1]) for h in b[1]], 1), ("lof_title", f'TOC \\h \\z \\c "{t("notebook_core.py:fig_label")}"', [(0, f"{t('notebook_core.py:fig_label')} {n} — {x}") for n, x in b[2]], 0),
                                                ("lot_title", f'TOC \\h \\z \\c "{t("notebook_core.py:tab_label")}"', [(0, f"{t('notebook_core.py:tab_label')} {n} — {x}") for n, x in b[3]], 0)):
                if items: big(t("notebook_core.py:" + title_key)); field_list(instr, items)
            up = OxmlElement("w:updateFields"); up.set(qn("w:val"), "true"); doc.settings.element.append(up)  # Word propose d'actualiser les numéros de page
        elif k == "table":
            n = max(len(r) for r in b[1]); t_ = doc.add_table(rows=len(b[1]), cols=n); t_.style = "Table Grid"
            for i, r in enumerate(b[1]):
                for j, c in enumerate(r):
                    t_.cell(i, j).text = _CTRL.sub("", c)
                    if i == 0: shade(t_.cell(i, j)._tc.get_or_add_tcPr(), ss["table_head_bg"])  # même fond d'en-tête que le PDF
            doc.add_paragraph()
        elif k == "image":
            try:
                sec = doc.sections[0]  # zone utile réelle de la page (et non plus 15 cm fixes)
                w, h = img_size_pt(b[1], b[2] if len(b) > 2 else None, (sec.page_width - sec.left_margin - sec.right_margin) / 12700,
                                   (sec.page_height - sec.top_margin - sec.bottom_margin) / 12700 * 0.9)
                doc.add_picture(io.BytesIO(b[1]), width=Pt(w), height=Pt(h))
            except Exception: pass
    doc.save(str(path))
