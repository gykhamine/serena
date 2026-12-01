"""Présentations et motion design, sans GTK : modèle JSON (.gspres), rendu image par Pillow, exports PowerPoint (python-pptx, animations
et transitions comprises), images PNG et MP4 (MoviePy, sinon FFmpeg). Tout est en pourcentages de la diapositive : le même plan sert
au format ordinateur (16:9) et au format mobile portrait (9:16). L'écran (widgets/presentation_studio.py) et les exports partagent
les mêmes fonctions de rendu : ce qu'on voit est ce qui est exporté."""
from __future__ import annotations
import copy, functools, json, math, re, shutil, subprocess, tempfile, uuid, wave
from collections import Counter
from pathlib import Path
try:
    from . import presentation_edit as pe
except ImportError:  # module chargé seul (tests)
    import presentation_edit as pe

FORMATS = {"desktop": (1920, 1080), "mobile": (1080, 1920)}
ANIMS = ("none", "fade", "slide_left", "slide_right", "slide_up", "slide_down", "zoom")
TRANSITIONS = ("none", "fade", "push")
TRANS = 0.5  # durée (s) d'une transition entre deux diapositives
VOICE_RATE = 44100         # format interne des voix : WAV 16 bits mono 44,1 kHz (mixage sans bibliothèque, quelle que soit la source)
MUSIC_UNDER_VOICE_DB = -14  # la musique de fond baisse d'autant quand une voix la recouvre
_EL = {
    "text": dict(kind="text", text="", rot=0, x=10, y=10, w=80, h=20, size=6, color="#ffffff", bold=False, align="left", font="", italic=False, underline=False, spans=[], anim="fade", delay=0.0, dur=0.8, group=""),
    "image": dict(kind="image", path="", rot=0, x=10, y=10, w=80, h=50, anim="fade", delay=0.0, dur=0.8, group=""),
    "shape": dict(kind="shape", rot=0, x=10, y=10, w=40, h=20, color="#3584e4", radius=8, anim="fade", delay=0.0, dur=0.8, group=""),
    "table": dict(kind="table", cells={}, rows=[["A", "B", "C"], ["", "", ""], ["", "", ""]], x=10, y=30, w=80, h=30, size=3.5, color="#101820", fill="#ffffff", head="#3584e4", anim="fade", delay=0.0, dur=0.8, group=""),
    "chart": dict(kind="chart", chart="bar", rows=[["", "2025", "2026"], ["A", "3", "5"], ["B", "4", "6"], ["C", "2", "7"]], x=10, y=25, w=80, h=55, size=3, color="#ffffff", anim="fade", delay=0.0, dur=0.8, group=""),
}
SHAPES = ("rect", "ellipse", "triangle", "line", "arrow")
EMPHS = ("none", "pulse", "spin", "flash")
STILL = 1e6  # t >= STILL : image fixe (vignette, export), sans sortie ni accentuation
_COMMON = dict(everywhere=False, opacity=100, shadow=False, link="", out="none", out_delay=3.0, out_dur=0.5, emph="none", emph_delay=1.0, emph_dur=1.0)
for _k in _EL:
    _EL[_k] = {**_COMMON, **_EL[_k]}
_EL["shape"].update(shape="rect", outline="#ffffff", outline_w=0.0, color2="", grad=90)
_EL["text"].update(spacing=1.25)
LAYOUTS = ("title", "title_content", "two_columns", "blank")
CHARTS = ("bar", "line", "pie")
PALETTE = ("#3584e4", "#ff7800", "#33d17a", "#e5a50a", "#9141ac", "#e01b24", "#2ec2c9", "#986a44")


class Missing(Exception):
    """Bibliothèque ou commande absente ; le message nomme ce qu'il faut installer."""


class Cancelled(Exception):
    """Export interrompu par l'utilisateur."""


def new_slide() -> dict:
    return {"duration": 4.0, "notes": "", "voice": "", "bg": None, "transition": "fade", "hidden": False, "section": "", "elements": []}


def new_deck(fmt: str = "desktop") -> dict:
    return {"format": fmt, "fps": 30, "bg": "#101820", "audio": "", "footer": {"number": False, "text": "", "date": False, "skip_first": True}, "slides": [new_slide()]}


def new_element(kind: str, text: str = "") -> dict:
    e = copy.deepcopy(_EL[kind])
    if kind == "text":
        e["text"] = text
    return e


def load(path) -> dict:
    """Lit un .gspres ; les champs absents reprennent leur valeur par défaut (fichier d'une version antérieure)."""
    d = {**new_deck(), **json.loads(Path(path).read_text(encoding="utf-8"))}
    d["footer"] = {**new_deck()["footer"], **(d.get("footer") or {})}
    d["slides"] = [{**new_slide(), **s, "elements": [{**copy.deepcopy(_EL[e["kind"]]), **e} for e in s.get("elements", []) if e.get("kind") in _EL]} for s in d["slides"]] or [new_slide()]
    return d


def save(deck: dict, path) -> None:
    Path(path).write_text(json.dumps(deck, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def duration(deck: dict) -> float:
    return sum(s["duration"] for s in deck["slides"])


def size(deck: dict, scale: float = 1.0) -> tuple[int, int]:
    W, H = FORMATS.get(deck["format"], FORMATS["desktop"])
    return max(2, round(W * scale)), max(2, round(H * scale))


def missing(*, pptx=False) -> list[str]:
    """Paquets pip absents pour le rendu (et pour PowerPoint si pptx)."""
    need = [("PIL", "pillow"), ("numpy", "numpy")] + ([("pptx", "python-pptx")] if pptx else [])
    out = []
    for mod, pip in need:
        try:
            __import__(mod)
        except ImportError:
            out.append(pip)
    return out


# ── rendu ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────

def _rgb(h: str) -> tuple[int, int, int]:
    h = (h or "#000000").lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


@functools.lru_cache(maxsize=64)
def _font(px: int, bold: bool, family: str, italic: bool = False):
    from PIL import ImageFont
    try:
        f = subprocess.run(["fc-match", "-f", "%{file}", f"{family or 'sans'}:{'bold' if bold else 'regular'}" + (":italic" if italic else "")], capture_output=True, text=True, timeout=5).stdout.strip()
        return ImageFont.truetype(f, px)
    except Exception:
        return ImageFont.load_default(px)


@functools.lru_cache(maxsize=32)
def _image(path: str, mtime: float):
    from PIL import Image
    return Image.open(path).convert("RGBA")


def _load_image(path: str):
    try:
        return _image(path, Path(path).stat().st_mtime)
    except Exception:
        return None  # fichier absent ou illisible : l'élément reste vide, jamais d'erreur à l'écran


def _wrap(draw, text: str, font, maxw: float) -> list[str]:
    lines = []
    for para in text.split("\n"):
        cur = ""
        for wd in para.split(" "):
            test = (cur + " " + wd).strip()
            if cur and draw.textlength(test, font=font) > maxw:
                lines.append(cur); cur = wd
            else:
                cur = test
        lines.append(cur)
    return lines


def _rich(d, el: dict, w: int, H: int):
    """Texte riche : gras, italique, souligné, couleur et taille par morceau ; puces et numéros avec retrait."""
    y = 0.0; fam = el.get("font", "")
    for chunks in pe.runs(el["text"], el.get("spans")):
        line = "".join(c for c, _ in chunks); level, kind, cut = pe.list_prefix(line)
        def look(st):
            px = max(1, int(st.get("s", el["size"]) * H / 100)); fl = tuple(bool(st.get(k, el.get(n))) for k, n in (("b", "bold"), ("i", "italic")))
            return px, _font(px, fl[0], fam, fl[1]), _rgb(st.get("c", el["color"])), bool(st.get("u", el.get("underline"))) or bool(el.get("link"))
        words = []; pos = 0
        for chunk, st in chunks:
            part = chunk[max(0, cut - pos):]; pos += len(chunk)
            words += [(wd, look(st)) for wd in re.findall(r"\S*\s*", part) if wd]
        base = look(chunks[0][1] if chunks else {}); mark = line[:cut].lstrip("\t")
        indent = level * base[0] * 1.5; hang = d.textlength(mark, font=base[1]) if kind else 0
        rows = [[]]; used = 0.0
        for wd, lk in words:
            wl = d.textlength(wd, font=lk[1])
            if rows[-1] and used + d.textlength(wd.rstrip(), font=lk[1]) > w - indent - hang:
                rows.append([]); used = 0.0
            rows[-1].append((wd, lk, wl)); used += wl
        for n, row in enumerate(rows):
            if row:
                wd, lk, _ = row[-1]; row[-1] = (wd.rstrip(), lk, d.textlength(wd.rstrip(), font=lk[1]))
            tw = sum(r[2] for r in row); px = max([r[1][0] for r in row] or [base[0]])
            gap = (w - indent - hang - tw) / (len(row) - 1) if el.get("align") == "justify" and n < len(rows) - 1 and len(row) > 1 else 0.0
            x = indent + hang + {"center": (w - indent - hang - tw) / 2, "right": w - indent - hang - tw}.get(el.get("align"), 0)
            if kind and n == 0:
                d.text((x - hang, y + px - base[0]), mark, font=base[1], fill=base[2] + (255,))
            for wd, (p, f, col, ul), wl in row:
                d.text((x, y + px - p), wd, font=f, fill=col + (255,))
                if ul: d.line((x, y + px * 1.1, x + wl, y + px * 1.1), fill=col + (255,), width=max(1, p // 14))
                x += wl + gap
            y += px * el.get("spacing", 1.25)


def _cell(d, box, text, font, fill, align="left"):
    """Texte d'une case, centré verticalement, coupé s'il dépasse."""
    x0, y0, x1, y1 = box; s = str(text).replace("\n", " ")
    while s and d.textlength(s, font=font) > x1 - x0 - 6:
        s = s[:-1]
    at, anchor = {"center": ((x0 + x1) / 2, "mm"), "right": (x1 - 4, "rm")}.get(align, (x0 + 4, "lm"))
    d.text((at, (y0 + y1) / 2), s, font=font, fill=fill, anchor=anchor)


def _table(d, el, w, h, H):
    rows = el["rows"]; nr, nc = len(rows), len(rows[0])
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            box = (j * (w - 1) / nc, i * (h - 1) / nr, (j + 1) * (w - 1) / nc, (i + 1) * (h - 1) / nr)
            st = pe.cell_style(el, i, j)
            d.rectangle(box, fill=_rgb(st["fill"]) + (255,), outline=(128, 128, 128, 255))
            _cell(d, box, v, _font(max(1, int(st["s"] * H / 100)), st["b"], "", st["i"]), _rgb(st["color"]) + (255,), st["align"])


def _chart(d, el, w, h, H):
    """Histogramme, courbes ou secteurs (1re série) avec légende."""
    cats, series = pe.chart_data(el["rows"]); px = max(1, int(el["size"] * H / 100)); f = _font(px, False, ""); col = _rgb(el["color"]) + (255,)
    pie = el["chart"] == "pie"; pal = lambda i: _rgb(PALETTE[i % len(PALETTE)]) + (255,)
    names = cats if pie else [n for n, _ in series]; x = 0.0
    for i, n in enumerate(names):
        d.rectangle((x, h - px, x + px * .8, h - px * .2), fill=pal(i)); d.text((x + px, h - px * .6), str(n), font=f, fill=col, anchor="lm")
        x += px * 2 + d.textlength(str(n), font=f)
    if not cats or not series:
        return
    bottom = h - px * 1.6
    if pie:
        vals = [max(0.0, v) for v in series[0][1]]; total = sum(vals); side = max(2, min(w, bottom)); a = -90.0
        for i, v in enumerate(vals):
            if total and v:
                b = a + v * 360 / total
                d.pieslice(((w - side) / 2, 0, (w + side) / 2 - 1, side - 1), a, b, fill=pal(i)); a = b
        return
    allv = [v for _, vs in series for v in vs]; lo, hi = min(0.0, *allv), max(0.0, *allv)
    if hi == lo: hi = lo + 1
    ticks = (lo, (lo + hi) / 2, hi); left = max(d.textlength(f"{v:g}", font=f) for v in ticks) + px * .5; base = max(px, bottom - px * 1.4); top = px * .6
    Y = lambda v: base - (v - lo) / (hi - lo) * (base - top); step = (w - left) / len(cats)
    for v in ticks:
        d.line((left, Y(v), w, Y(v)), fill=col[:3] + (90,)); d.text((left - px * .3, Y(v)), f"{v:g}", font=f, fill=col, anchor="rm")
    for i, c in enumerate(cats):
        d.text((left + (i + .5) * step, base + px * .8), c[:max(1, int(step / (px * .55)))], font=f, fill=col, anchor="mm")
    for j, (_, vs) in enumerate(series):
        if el["chart"] == "line":
            pts = [(left + (i + .5) * step, Y(v)) for i, v in enumerate(vs)]
            if len(pts) > 1: d.line(pts, fill=pal(j), width=max(2, px // 6), joint="curve")
            for a, b in pts: d.ellipse((a - px * .2, b - px * .2, a + px * .2, b + px * .2), fill=pal(j))
        else:
            bw = step * .8 / len(series)
            for i, v in enumerate(vs):
                a = left + i * step + step * .1 + j * bw
                d.rectangle((a, min(Y(v), Y(0)), a + bw * .92, max(Y(v), Y(0))), fill=pal(j))


def _gradient(w, h, a, b, angle):
    """Dégradé linéaire a -> b ; angle en degrés dans le sens horaire (90 = de haut en bas)."""
    import numpy as np
    from PIL import Image
    th = math.radians(angle); ux, uy = math.cos(th), math.sin(th)
    ys, xs = np.mgrid[0:h, 0:w]; span = (abs(w / 2 * ux) + abs(h / 2 * uy)) or 1.0
    q = np.clip(((xs - w / 2) * ux + (ys - h / 2) * uy) / (2 * span) + .5, 0, 1)[..., None]
    arr = np.array(a, dtype=float) * (1 - q) + np.array(b, dtype=float) * q
    return Image.fromarray(np.dstack([arr, np.full((h, w, 1), 255.0)]).astype("uint8"), "RGBA")


def _shape(el: dict, w: int, h: int, H: int):
    """Rectangle arrondi, ellipse, triangle, ligne ou flèche : remplissage uni ou dégradé, contour."""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); kind = el.get("shape", "rect"); d = ImageDraw.Draw(img)
    ow = int(el.get("outline_w", 0) * H / 100); col = _rgb(el["color"]) + (255,) if el.get("color") else None
    if kind in ("line", "arrow"):
        th = max(1, int((el.get("outline_w") or 0.5) * H / 100)); cy = h / 2; end = w
        if kind == "arrow":
            hl = min(max(h, th * 3), w * .5); end = w - hl * .8
            d.polygon([(w - hl, max(0, cy - max(h, th * 2) / 2)), (w - 1, cy), (w - hl, min(h - 1, cy + max(h, th * 2) / 2))], fill=col or (255, 255, 255, 255))
        d.line((0, cy, end, cy), fill=col or (255, 255, 255, 255), width=th)
        return img
    def path(dr, **kw):
        if kind == "ellipse": dr.ellipse((0, 0, w - 1, h - 1), **kw)
        elif kind == "triangle": dr.polygon([(w / 2, 0), (w - 1, h - 1), (0, h - 1)], **kw)
        else: dr.rounded_rectangle((0, 0, w - 1, h - 1), int(min(w, h) * el.get("radius", 8) / 100), **kw)
    if col:
        mask = Image.new("L", (w, h), 0); path(ImageDraw.Draw(mask), fill=255)
        fill = _gradient(w, h, _rgb(el["color"]), _rgb(el["color2"]), el.get("grad", 90)) if el.get("color2") else Image.new("RGBA", (w, h), col)
        img.paste(fill, (0, 0), mask)
    if ow > 0:
        path(d, outline=_rgb(el.get("outline") or "#ffffff") + (255,), width=ow)
    return img


def _draw(el: dict, w: int, h: int, H: int):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img); k = el["kind"]
    if k == "shape":
        return _shape(el, w, h, H)
    elif k == "text":
        _rich(d, el, w, H)
    elif k == "table":
        _table(d, el, w, h, H)
    elif k == "chart":
        _chart(d, el, w, h, H)
    elif k == "image" and el.get("path"):
        im = _load_image(el["path"])
        if im is not None:
            s = min(w / im.width, h / im.height); sz = (max(1, int(im.width * s)), max(1, int(im.height * s)))
            img.paste(im.resize(sz), ((w - sz[0]) // 2, (h - sz[1]) // 2))
    return img


def _ease(p: float) -> float:
    return p * p * (3 - 2 * p)


def apply_layout(slide: dict, name: str, labels: dict | None = None) -> None:
    """Ajoute à la diapositive les zones d'une disposition (titre, contenu, deux colonnes) ; labels = textes d'exemple {title, body}."""
    lb = {"title": "Titre", "body": "• Texte", **(labels or {})}
    def add(kind="text", text="", **kw):
        e = new_element(kind, text); e.update(kw); slide["elements"].append(e)
    if name == "title":
        add(text=lb["title"], x=10, y=38, w=80, h=24, size=9, align="center", bold=True, anim="slide_up")
    elif name == "title_content":
        add(text=lb["title"], x=6, y=5, w=88, h=16, size=7, bold=True)
        add(text=lb["body"], x=6, y=25, w=88, h=66, size=4.5)
    elif name == "two_columns":
        add(text=lb["title"], x=6, y=5, w=88, h=16, size=7, bold=True)
        add(text=lb["body"], x=6, y=25, w=42, h=66, size=4.5); add(text=lb["body"], x=52, y=25, w=42, h=66, size=4.5)


def flatten(deck: dict) -> dict:
    """Copie de la présentation où les éléments « sur toutes les diapositives » sont recopiés dans chaque diapositive (derrière les autres)."""
    out = copy.deepcopy(deck)
    for i, sl in enumerate(out["slides"]):
        shared = [copy.deepcopy(e) for j, o in enumerate(deck["slides"]) if j != i for e in o["elements"] if e.get("everywhere")]
        for e in shared + sl["elements"]: e["everywhere"] = False
        sl["elements"] = shared + sl["elements"]
    return out


def visible(deck: dict) -> dict:
    """Présentation prête à jouer ou exporter : éléments communs recopiés, diapositives masquées retirées (toutes masquées = aucune retirée)."""
    out = flatten(deck); keep = [s for s in out["slides"] if not s.get("hidden")]
    out["slides"] = keep or out["slides"]
    return out


def _footer(canvas, deck: dict, si: int, bg) -> None:
    """Numéro de diapositive (à droite), pied de page (au centre), date (à gauche)."""
    from PIL import ImageDraw
    import datetime
    f = deck.get("footer") or {}
    if not (f.get("number") or f.get("text") or f.get("date")) or (f.get("skip_first") and si == 0):
        return
    W, H = canvas.size; px = max(10, int(H * 0.025)); font = _font(px, False, ""); d = ImageDraw.Draw(canvas); y = H - px * 1.6
    ink = (255, 255, 255) if sum(bg) < 380 else (0, 0, 0); ink = tuple((c + b) // 2 for c, b in zip(ink, bg))
    if f.get("date"): d.text((W * .03, y), datetime.date.today().strftime("%d/%m/%Y"), font=font, fill=ink)
    if f.get("text"): d.text((W / 2, y), f["text"], font=font, fill=ink, anchor="ma")
    if f.get("number"): d.text((W * .97, y), str(si + 1), font=font, fill=ink, anchor="ra")


def _move(a: str, p: float, W: int, H: int):
    """(échelle, dx, dy) d'un effet `a` quand l'élément est à l'avancement p (0 = hors champ, 1 = en place)."""
    if a == "zoom":
        return 0.6 + 0.4 * p, 0, 0
    if a.startswith("slide_"):
        d = 0.3 * (1 - p); dx, dy = {"slide_left": (-d * W, 0), "slide_right": (d * W, 0), "slide_up": (0, -d * H), "slide_down": (0, d * H)}[a]
        return 1.0, int(dx), int(dy)
    return 1.0, 0, 0


def settled(deck: dict, si: int) -> float:
    """Instant où toutes les animations de la diapositive (entrée, sortie, accentuation) sont terminées."""
    ends = [0.0]
    for e in [e for j, o in enumerate(deck["slides"]) if j != si for e in o["elements"] if e.get("everywhere")] + deck["slides"][si]["elements"]:
        if e.get("anim", "none") != "none": ends.append(e.get("delay", 0) + e.get("dur", 0.8))
        if e.get("out", "none") != "none": ends.append(e.get("out_delay", 0) + e.get("out_dur", 0.5))
        if e.get("emph", "none") != "none": ends.append(e.get("emph_delay", 0) + e.get("emph_dur", 1.0))
    return max(ends)


def rest_time(deck: dict, si: int, cap: bool = False) -> float:
    """Instant de l'image de fin d'une diapositive : STILL (tout visible) sauf si un élément sort ; cap = plafonné à sa durée (vidéo)."""
    sl = deck["slides"][si]
    if not any(e.get("out", "none") != "none" for o in deck["slides"] for e in o["elements"] if o is sl or e.get("everywhere")):
        return STILL
    t = settled(deck, si) + 0.01
    return min(t, max(0.0, sl["duration"] - 0.001)) if cap else t


def render_frame(deck: dict, si: int, t: float, scale: float = 1.0):
    """Image PIL (RGB) de la diapositive `si` à l'instant `t` (s) depuis son début ; t >= STILL = état final, tout visible."""
    from PIL import Image, ImageFilter
    W, H = size(deck, scale); sl = deck["slides"][si]
    bgc = _rgb(sl.get("bg") or deck["bg"]); canvas = Image.new("RGB", (W, H), bgc)
    shared = [e for j, o in enumerate(deck["slides"]) if j != si for e in o["elements"] if e.get("everywhere")]
    for el in shared + sl["elements"]:
        a = el.get("anim", "none"); o = el.get("out", "none"); em = el.get("emph", "none")
        p = 1.0 if a == "none" else _ease(min(1.0, max(0.0, (t - el.get("delay", 0)) / max(0.05, el.get("dur", 0.8)))))
        if p <= 0:
            continue
        q = 0.0
        if o != "none" and t < STILL:
            q = _ease(min(1.0, max(0.0, (t - el.get("out_delay", 0)) / max(0.05, el.get("out_dur", 0.5)))))
            if q >= 1: continue
        s1, dx1, dy1 = _move(a, p, W, H) if a != "none" else (1.0, 0, 0)
        s2, dx2, dy2 = _move(o, 1 - q, W, H) if q > 0 else (1.0, 0, 0)
        sc = s1 * s2; ang = 0.0; fade = 1.0
        if em != "none" and t < STILL:
            u = (t - el.get("emph_delay", 0)) / max(0.05, el.get("emph_dur", 1.0))
            if 0 < u < 1:
                if em == "pulse": sc *= 1 + 0.15 * math.sin(math.pi * u)
                elif em == "spin": ang = 360 * _ease(u)
                elif em == "flash": fade = 1 - 0.75 * math.sin(math.pi * u)
        w, h = max(1, int(el["w"] * W / 100)), max(1, int(el["h"] * H / 100)); x, y = int(el["x"] * W / 100) + dx1 + dx2, int(el["y"] * H / 100) + dy1 + dy2
        im = _draw(el, w, h, H)
        if abs(sc - 1) > 1e-6:
            nw, nh = max(1, int(w * sc)), max(1, int(h * sc)); im = im.resize((nw, nh)); x += (w - nw) // 2; y += (h - nh) // 2
        rot = (el.get("rot") or 0) + ang
        if rot:
            ow, oh = im.size; im = im.rotate(-rot, expand=True, resample=Image.BICUBIC); x -= (im.width - ow) // 2; y -= (im.height - oh) // 2
        al = im.getchannel("A"); k = p * (1 - q) * fade * el.get("opacity", 100) / 100
        if k < 1:
            al = al.point(lambda v: int(v * k))
        if el.get("shadow"):
            blur = max(2, int(0.006 * H)); off = int(0.008 * H); pad = blur * 3
            sh = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 0); sh.paste(al, (pad, pad)); sh = sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * .45))
            canvas.paste((0, 0, 0), (x + off - pad, y + off - pad), sh)
        canvas.paste(im.convert("RGB"), (x, y), al)
    _footer(canvas, deck, si, bgc)
    return canvas


def frame_at(deck: dict, t: float, scale: float = 1.0):
    """Image de la présentation entière à l'instant `t` (transitions comprises)."""
    from PIL import Image
    acc = 0.0; n = len(deck["slides"])
    for i, sl in enumerate(deck["slides"]):
        if t < acc + sl["duration"] or i == n - 1:
            break
        acc += sl["duration"]
    lt = t - acc; cur = render_frame(deck, i, lt, scale); tr = sl.get("transition", "none")
    if i and tr != "none" and lt < TRANS:
        prev = render_frame(deck, i - 1, rest_time(deck, i - 1, cap=True), scale); q = _ease(lt / TRANS)
        if tr == "fade":
            return Image.blend(prev, cur, q)
        out = Image.new("RGB", cur.size); out.paste(prev, (-int(cur.width * q), 0)); out.paste(cur, (int(cur.width * (1 - q)), 0)); return out
    return cur


# ── voix par diapositive (visualisation complète et MP4 seulement ; jamais dans le fichier PowerPoint) ──────────────────────────

def voice_seconds(path) -> float:
    try:
        with wave.open(str(path)) as w:
            return w.getnframes() / w.getframerate()
    except (wave.Error, EOFError, OSError):
        return 0.0


def voice_import(src, dest_dir) -> tuple[str, float]:
    """Convertit un fichier audio (ou une vidéo : on garde le son), PEU IMPORTE son extension, en WAV interne dans `dest_dir`.
    PyDub d'abord, puis FFmpeg ; renvoie (chemin du WAV, durée en s)."""
    src, dest_dir = Path(src), Path(dest_dir); dest_dir.mkdir(parents=True, exist_ok=True)
    out = dest_dir / f"{re.sub(r'[^\w.-]+', '_', src.stem)[:40] or 'voix'}_{uuid.uuid4().hex[:8]}.wav"; err = None
    try:
        from pydub import AudioSegment
    except ImportError:
        AudioSegment = None
    if AudioSegment:
        try:
            seg = AudioSegment.from_file(str(src)).set_frame_rate(VOICE_RATE).set_channels(1).set_sample_width(2)
            seg.export(str(out), format="wav")
            return str(out), len(seg) / 1000
        except Exception as e:  # codec que PyDub ne sait pas lire sans FFmpeg : on essaie FFmpeg seul
            err = e; out.unlink(missing_ok=True)
    ff = shutil.which("ffmpeg")
    if not ff:
        if err: raise RuntimeError(str(err))
        raise Missing("pydub / ffmpeg")
    r = subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", str(VOICE_RATE), "-sample_fmt", "s16", str(out)], capture_output=True)
    if r.returncode or not out.is_file():
        out.unlink(missing_ok=True); raise RuntimeError(r.stderr.decode(errors="replace")[-300:] or "ffmpeg")
    return str(out), voice_seconds(out)


def voice_save_pcm(frames: bytes, rate: int, dest_dir) -> tuple[str, float]:
    """Enregistre un son brut (16 bits mono, pris au micro) en WAV interne ; rééchantillonné si le micro n'a pas pu travailler à 44,1 kHz."""
    dest_dir = Path(dest_dir); dest_dir.mkdir(parents=True, exist_ok=True); out = dest_dir / f"voix_{uuid.uuid4().hex[:8]}.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(frames)
    if rate == VOICE_RATE:
        return str(out), voice_seconds(out)
    try:
        return voice_import(out, dest_dir)
    finally:
        out.unlink(missing_ok=True)


def _voice_pcm(path, tmp) -> bytes:
    """Échantillons du WAV de voix ; un WAV d'un autre format (fichier posé à la main) est d'abord converti."""
    for _ in range(2):
        try:
            with wave.open(str(path)) as w:
                if (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, VOICE_RATE):
                    return w.readframes(w.getnframes())
        except (wave.Error, EOFError):
            pass
        path = voice_import(path, tmp)[0]
    return b""


def voice_track(deck: dict, out) -> bool:
    """Écrit la piste voix de toute la présentation : chaque voix démarre au début de sa diapositive et s'arrête à la fin de celle-ci
    (silence sinon). Renvoie False, sans rien écrire, si aucune diapositive n'a de voix."""
    sl = deck["slides"]
    if not any(s.get("voice") and Path(s["voice"]).is_file() for s in sl):
        return False
    done = 0; t_end = 0.0
    with tempfile.TemporaryDirectory() as tmp, wave.open(str(out), "wb") as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(VOICE_RATE)
        for s in sl:
            t_end += s["duration"]; n = max(0, round(t_end * VOICE_RATE) - done)   # bornes absolues : aucune dérive au fil des diapositives
            data = _voice_pcm(s["voice"], tmp)[: n * 2] if s.get("voice") and Path(s["voice"]).is_file() else b""
            o.writeframes(data + b"\0" * (n * 2 - len(data))); done += n
    return True


def _mp4_audio(deck: dict, tmp) -> str:
    """Son de la vidéo : la voix seule, la musique de fond seule, ou les deux (musique baissée sous la voix)."""
    music = deck["audio"] if deck.get("audio") and Path(deck["audio"]).is_file() else ""
    voice = Path(tmp) / "voix.wav"
    if not voice_track(deck, voice):
        return music
    if not music:
        return str(voice)
    mix = Path(tmp) / "mix.wav"
    try:
        from pydub import AudioSegment
        v = AudioSegment.from_wav(str(voice)); v.overlay(AudioSegment.from_file(music)[: len(v)] + MUSIC_UNDER_VOICE_DB).export(str(mix), format="wav")
        return str(mix)
    except Exception:
        pass
    ff = shutil.which("ffmpeg")
    if ff:
        r = subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(voice), "-i", music, "-filter_complex",
                            f"[1:a]volume={10 ** (MUSIC_UNDER_VOICE_DB / 20):.3f}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0", "-ac", "1", str(mix)], capture_output=True)
        if not r.returncode and mix.is_file():
            return str(mix)
    return str(voice)  # mixage impossible : la voix prime sur la musique



# ── exports ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────

def export_images(deck: dict, folder, scale: float = 1.0) -> list[Path]:
    """Une image PNG par diapositive (état final), à la taille du format choisi."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); out = []; deck = visible(deck)
    for i in range(len(deck["slides"])):
        out.append(folder / f"slide_{i + 1:02d}.png"); render_frame(deck, i, 1e9, scale).save(out[-1])
    return out


def export_pdf(deck: dict, path, scale: float = 1.0) -> None:
    """PDF : une page par diapositive (état final) au format de la présentation (13,33 po de large en 16:9, 7,5 po en portrait) ;
    les éléments qui portent un lien y restent cliquables. Écrit sans bibliothèque (images JPEG + annotations de lien)."""
    from io import BytesIO
    from urllib.parse import quote
    deck = visible(deck); FW, FH = FORMATS.get(deck["format"], FORMATS["desktop"]); pw, ph = FW / 2, FH / 2   # 144 points par pouce : 1 px = 0,5 pt
    objs: list[bytes] = [b"", b""]   # 1 = catalogue, 2 = arbre des pages (remplis à la fin)
    def add(b: bytes) -> int:
        objs.append(b); return len(objs)
    kids = []
    for i, sl in enumerate(deck["slides"]):
        im = render_frame(deck, i, STILL, scale); buf = BytesIO(); im.save(buf, "JPEG", quality=92); jpg = buf.getvalue()
        img = add(f"<< /Type /XObject /Subtype /Image /Width {im.width} /Height {im.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(jpg)} >>\nstream\n".encode() + jpg + b"\nendstream")
        cs = f"q {pw:.2f} 0 0 {ph:.2f} 0 0 cm /Im0 Do Q".encode(); content = add(f"<< /Length {len(cs)} >>\nstream\n".encode() + cs + b"\nendstream")
        annots = []
        for e in sl["elements"]:
            link = (e.get("link") or "").strip()
            if link and e.get("out", "none") == "none":
                uri = quote(link, safe=":/?&=#%+@~.-_;,!*$").encode("ascii", "ignore").decode()
                x0, x1 = e["x"] * pw / 100, (e["x"] + e["w"]) * pw / 100; y1, y0 = ph - e["y"] * ph / 100, ph - (e["y"] + e["h"]) * ph / 100
                annots.append(add(f"<< /Type /Annot /Subtype /Link /Rect [{x0:.2f} {y0:.2f} {x1:.2f} {y1:.2f}] /Border [0 0 0] /A << /S /URI /URI ({uri}) >> >>".encode()))
        an = (" /Annots [" + " ".join(f"{n} 0 R" for n in annots) + "]") if annots else ""
        kids.append(add(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {pw:.2f} {ph:.2f}] /Resources << /XObject << /Im0 {img} 0 R >> >> /Contents {content} 0 R{an} >>".encode()))
    objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"; objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode()
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"); pos = []
    for n, b in enumerate(objs, 1):
        pos.append(len(out)); out += f"{n} 0 obj\n".encode() + b + b"\nendobj\n"
    xref = len(out); out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{p:010d} 00000 n \n".encode() for p in pos)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    Path(path).write_bytes(bytes(out))


def _timing(items) -> str:
    """Animations d'entrée PowerPoint lancées d'elles-mêmes à l'ouverture de la diapositive ; items : [(spid, classe entr|exit|emph, effet, délai ms, durée ms)]."""
    n = [2]
    def nid():
        n[0] += 1; return n[0]
    def tgt(s): return f'<p:tgtEl><p:spTgt spid="{s}"/></p:tgtEl>'
    def mv(s, attr, a, b, d):
        return (f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{nid()}" dur="{d}" fill="hold"/>{tgt(s)}<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr>'
                f'<p:tavLst><p:tav tm="0"><p:val><p:strVal val="{a}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="{b}"/></p:val></p:tav></p:tavLst></p:anim>')
    def fade(s, d): return f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{nid()}" dur="{d}"/>{tgt(s)}</p:cBhvr></p:animEffect>'
    def hide(s, at): return (f'<p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="{at}"/></p:stCondLst></p:cTn>{tgt(s)}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                             '<p:to><p:strVal val="hidden"/></p:to></p:set>')
    def fade_out(s, d): return f'<p:animEffect transition="out" filter="fade"><p:cBhvr><p:cTn id="{nid()}" dur="{d}"/>{tgt(s)}</p:cBhvr></p:animEffect>'
    out = ""
    for s, cls, a, delay, d in items:
        if cls == "entr":
            pid, sub, body = {
                "fade": lambda: (10, 0, fade(s, d)),
                "slide_left": lambda: (2, 8, mv(s, "ppt_x", "0-#ppt_w/2", "#ppt_x", d) + mv(s, "ppt_y", "#ppt_y", "#ppt_y", d)),
                "slide_right": lambda: (2, 2, mv(s, "ppt_x", "1+#ppt_w/2", "#ppt_x", d) + mv(s, "ppt_y", "#ppt_y", "#ppt_y", d)),
                "slide_up": lambda: (2, 1, mv(s, "ppt_x", "#ppt_x", "#ppt_x", d) + mv(s, "ppt_y", "0-#ppt_h/2", "#ppt_y", d)),
                "slide_down": lambda: (2, 4, mv(s, "ppt_x", "#ppt_x", "#ppt_x", d) + mv(s, "ppt_y", "1+#ppt_h/2", "#ppt_y", d)),
                "zoom": lambda: (53, 16, mv(s, "ppt_w", "0", "#ppt_w", d) + mv(s, "ppt_h", "0", "#ppt_h", d) + fade(s, d)),
            }[a]()
            body = (f'<p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{tgt(s)}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                    f'<p:to><p:strVal val="visible"/></p:to></p:set>') + body
        elif cls == "exit":
            pid, sub, body = {
                "fade": lambda: (10, 0, fade_out(s, d)),
                "slide_left": lambda: (2, 8, mv(s, "ppt_x", "#ppt_x", "0-#ppt_w/2", d) + mv(s, "ppt_y", "#ppt_y", "#ppt_y", d)),
                "slide_right": lambda: (2, 2, mv(s, "ppt_x", "#ppt_x", "1+#ppt_w/2", d) + mv(s, "ppt_y", "#ppt_y", "#ppt_y", d)),
                "slide_up": lambda: (2, 1, mv(s, "ppt_x", "#ppt_x", "#ppt_x", d) + mv(s, "ppt_y", "#ppt_y", "0-#ppt_h/2", d)),
                "slide_down": lambda: (2, 4, mv(s, "ppt_x", "#ppt_x", "#ppt_x", d) + mv(s, "ppt_y", "#ppt_y", "1+#ppt_h/2", d)),
                "zoom": lambda: (53, 16, mv(s, "ppt_w", "#ppt_w", "0", d) + mv(s, "ppt_h", "#ppt_h", "0", d) + fade_out(s, d)),
            }[a]()
            body += hide(s, max(1, d - 1))
        else:
            half = max(50, d // 2)
            pid, sub, body = {
                "spin": lambda: (8, 0, f'<p:animRot by="21600000"><p:cBhvr><p:cTn id="{nid()}" dur="{d}" fill="hold"/>{tgt(s)}<p:attrNameLst><p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot>'),
                "pulse": lambda: (6, 0, f'<p:animScale><p:cBhvr><p:cTn id="{nid()}" dur="{half}" autoRev="1" fill="hold"/>{tgt(s)}</p:cBhvr><p:by x="115000" y="115000"/></p:animScale>'),
                "flash": lambda: (9, 0, f'<p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="{nid()}" dur="{half}" autoRev="1" fill="hold"/>{tgt(s)}<p:attrNameLst><p:attrName>style.opacity</p:attrName></p:attrNameLst></p:cBhvr>'
                                  '<p:tavLst><p:tav tm="0"><p:val><p:fltVal val="1"/></p:val></p:tav><p:tav tm="100000"><p:val><p:fltVal val="0.25"/></p:val></p:tav></p:tavLst></p:anim>'),
            }[a]()
        out += (f'<p:par><p:cTn id="{nid()}" presetID="{pid}" presetClass="{cls}" presetSubtype="{sub}" fill="hold" nodeType="withEffect"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>{body}</p:childTnLst></p:cTn></p:par>')
    return ('<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            f'<p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
            f'<p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{out}</p:childTnLst></p:cTn></p:par>'
            '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
            '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')


def _pptx_text(tf, el: dict, H: int) -> None:
    """Paragraphes et morceaux mis en forme ; puces et numéros natifs de PowerPoint."""
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.oxml.ns import qn
    tf.word_wrap = True; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, chunks in enumerate(pe.runs(el["text"], el.get("spans"))):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "justify": PP_ALIGN.JUSTIFY}.get(el.get("align"), PP_ALIGN.LEFT)
        p.line_spacing = max(0.5, el.get("spacing", 1.25) / 1.25)
        level, kind, cut = pe.list_prefix("".join(c for c, _ in chunks)); pos = 0
        if kind:
            p.level = min(level, 8); ind = int(el["size"] * H / 100 * 1.2); pp = p._p.get_or_add_pPr()
            pp.set("marL", str(ind * (p.level + 1))); pp.set("indent", str(-ind))
            bu = pp.makeelement(qn("a:buChar" if kind == "bullet" else "a:buAutoNum"), {"char": "•"} if kind == "bullet" else {"type": "arabicPeriod"}); pp.append(bu)
        for chunk, st in chunks:
            part = chunk[max(0, cut - pos):]; pos += len(chunk)
            if not part: continue
            r = p.add_run(); r.text = part; f = r.font
            f.size = Pt(max(1, st.get("s", el["size"]) * H / 100 / 12700)); f.color.rgb = RGBColor(*_rgb(st.get("c", el["color"])))
            if st.get("b", el.get("bold")): f.bold = True
            if st.get("i", el.get("italic")): f.italic = True
            if st.get("u", el.get("underline")): f.underline = True
            if el.get("font"): f.name = el["font"]
            if el.get("link"): r.hyperlink.address = el["link"]
            if el.get("opacity", 100) < 100:
                sf = r._r.get_or_add_rPr().find(qn("a:solidFill"))
                if sf is not None and len(sf): sf[0].append(sf[0].makeelement(qn("a:alpha"), {"val": str(int(el["opacity"] * 1000))}))


def _pptx_table(s, el, x, y, w, h, H):
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    rows = el["rows"]; sh = s.shapes.add_table(len(rows), len(rows[0]), x, y, w, h)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            st = pe.cell_style(el, i, j); c = sh.table.cell(i, j); c.text = str(v); c.fill.solid(); c.fill.fore_color.rgb = RGBColor(*_rgb(st["fill"]))
            for p in c.text_frame.paragraphs:
                p.font.size = Pt(max(1, st["s"] * H / 100 / 12700)); p.font.color.rgb = RGBColor(*_rgb(st["color"])); p.font.bold = st["b"]
                if st["i"]: p.font.italic = True
                p.alignment = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}.get(st["align"], PP_ALIGN.LEFT)
    return sh


def _pptx_chart(s, el, x, y, w, h, H):
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
    cats, series = pe.chart_data(el["rows"]); data = CategoryChartData(); data.categories = cats
    for name, vals in series: data.add_series(name, vals)
    kind = {"line": XL_CHART_TYPE.LINE_MARKERS, "pie": XL_CHART_TYPE.PIE}.get(el["chart"], XL_CHART_TYPE.COLUMN_CLUSTERED)
    sh = s.shapes.add_chart(kind, x, y, w, h, data); ch = sh.chart; ch.has_title = False; ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
    ch.font.size = Pt(max(1, el["size"] * H / 100 / 12700)); ch.font.color.rgb = RGBColor(*_rgb(el["color"]))
    fills = [ch.plots[0].series[0].points[i] for i in range(len(cats))] if el["chart"] == "pie" else list(ch.plots[0].series)
    for i, item in enumerate(fills):
        color = RGBColor(*_rgb(PALETTE[i % len(PALETTE)]))
        if el["chart"] == "line":
            item.format.line.color.rgb = color
        else:
            item.format.fill.solid(); item.format.fill.fore_color.rgb = color
    return sh


def _pptx_shape(s, el, x, y, w, h, H):
    """Forme native : rectangle arrondi, ellipse, triangle, ligne ou flèche ; dégradé, contour, transparence."""
    from pptx.util import Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
    from pptx.oxml.ns import qn
    kind = el.get("shape", "rect"); rgb = lambda c: RGBColor(*_rgb(c)); ow = int(el.get("outline_w", 0) * H / 100)
    if kind in ("line", "arrow"):
        cy = y + h // 2; sh = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x, cy, x + w, cy)
        sh.line.color.rgb = rgb(el["color"] or "#ffffff"); sh.line.width = Emu(max(6350, int((el.get("outline_w") or 0.5) * H / 100)))
        if kind == "arrow":
            ln = sh.line._get_or_add_ln(); ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "lg", "len": "lg"}))
        return sh
    sh = s.shapes.add_shape({"ellipse": MSO_SHAPE.OVAL, "triangle": MSO_SHAPE.ISOSCELES_TRIANGLE}.get(kind, MSO_SHAPE.ROUNDED_RECTANGLE), x, y, w, h)
    if kind == "rect": sh.adjustments[0] = min(0.5, max(0.0, el.get("radius", 8) / 100))
    if not el.get("color"): sh.fill.background()
    elif el.get("color2"):
        sh.fill.gradient(); sh.fill.gradient_angle = (360 - el.get("grad", 90)) % 360; st = sh.fill.gradient_stops
        st[0].color.rgb = rgb(el["color"]); st[-1].color.rgb = rgb(el["color2"])
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(el["color"])
    if ow > 0: sh.line.color.rgb = rgb(el.get("outline") or "#ffffff"); sh.line.width = Emu(ow)
    else: sh.line.fill.background()
    if el.get("opacity", 100) < 100:
        for fill in sh._element.spPr:
            if fill.tag in (qn("a:solidFill"), qn("a:gradFill")):
                for clr in fill.iter(qn("a:srgbClr")): clr.append(clr.makeelement(qn("a:alpha"), {"val": str(int(el["opacity"] * 1000))}))
    return sh


def _pptx_fx(sh, el, H) -> None:
    """Ombre portée, transparence d'image et lien de l'élément."""
    from pptx.oxml.ns import qn
    spPr = getattr(sh._element, "spPr", None)
    if el.get("shadow") and spPr is not None and spPr.find(qn("a:effectLst")) is None:
        from lxml import etree
        spPr.append(etree.fromstring(f'<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:outerShdw blurRad="{int(.006 * H)}" dist="{int(.008 * H * 1.4)}" dir="2700000" algn="tl" rotWithShape="0"><a:srgbClr val="000000"><a:alpha val="45000"/></a:srgbClr></a:outerShdw></a:effectLst>'))
    if el["kind"] == "image" and el.get("opacity", 100) < 100:
        blip = sh._element.find(".//" + qn("a:blip"))
        if blip is not None: blip.append(blip.makeelement(qn("a:alphaModFix"), {"amt": str(int(el["opacity"] * 1000))}))
    if el.get("link") and el["kind"] != "text":
        try: sh.click_action.hyperlink.address = el["link"]
        except Exception: pass


def _el_anims(el: dict) -> list:
    """Effets PowerPoint de l'élément : [(classe, effet, délai ms, durée ms)] pour l'entrée, la sortie et l'accentuation."""
    out = []
    for cls, key, dk, uk, du in (("entr", "anim", "delay", "dur", 0.8), ("exit", "out", "out_delay", "out_dur", 0.5), ("emph", "emph", "emph_delay", "emph_dur", 1.0)):
        if el.get(key, "none") != "none":
            out.append((cls, el[key], int(el.get(dk, 0) * 1000), max(50, int(el.get(uk, du) * 1000))))
    return out


_GSNS = "urn:gscode:element"
_KEEP_SKIP = ("x", "y", "w", "h", "rot", "anim", "delay", "dur", "group")


def _pptx_flat(s, el, x, y, w, h, H):
    """Tableau ou graphique tourné : PowerPoint ne fait pas pivoter ces objets, donc image (rendue comme à l'écran, 2x) ; l'élément complet est gardé
    dans la forme pour que le studio retrouve le tableau ou le graphique modifiable à la réouverture."""
    import base64, zlib
    from io import BytesIO
    from lxml import etree
    from pptx.oxml.ns import qn
    px = 6350  # EMU par pixel
    im = _draw(el, max(1, int(w / px * 2)), max(1, int(h / px * 2)), max(1, int(H / px * 2))); buf = BytesIO(); im.save(buf, "PNG"); buf.seek(0)
    sh = s.shapes.add_picture(buf, x, y, w, h); sh.name = "Tableau" if el["kind"] == "table" else "Graphique"
    keep = {k: v for k, v in el.items() if k not in _KEEP_SKIP}
    ext = etree.SubElement(etree.SubElement(sh._element.nvPicPr.cNvPr, qn("a:extLst")), qn("a:ext"), uri=_GSNS)
    etree.SubElement(ext, f"{{{_GSNS}}}el").text = base64.b64encode(zlib.compress(json.dumps(keep, ensure_ascii=False).encode())).decode()
    return sh


def _read_flat(sh):
    """Élément (tableau ou graphique) gardé par _pptx_flat dans une image, sinon None."""
    import base64, zlib
    node = next(sh._element.iter(f"{{{_GSNS}}}el"), None)
    if node is None or not node.text:
        return None
    try:
        keep = json.loads(zlib.decompress(base64.b64decode(node.text)).decode())
    except Exception:
        return None
    return keep if keep.get("kind") in ("table", "chart") else None


def _pptx_group(s, members, depth):
    """Groupe natif, groupes intérieurs d'abord ; members : [(forme, chemin de groupes)] ; même place dans l'empilement."""
    children = {}
    for sh, path in members:
        children.setdefault(path[depth] if len(path) > depth else sh.shape_id, []).append((sh, path))
    shapes = [_pptx_group(s, m, depth + 1) if len(m[0][1]) > depth else m[0][0] for m in children.values()]
    tree = s.shapes._spTree; at = tree.index(shapes[0]._element)
    g = s.shapes.add_group_shape(shapes); tree.insert(at, g._element)
    g.name = f"gsgrp:{'/'.join(members[0][1][:depth])}:{g.shape_id}"  # chemin du groupe d'origine : l'import retrouve le même groupe même scindé en plusieurs
    return g


def _pptx_footer(s, deck: dict, si: int, W: int, H: int) -> None:
    """Numéro (champ natif « numéro de diapositive »), pied de page et date en zones de texte."""
    from lxml import etree
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.oxml.ns import qn
    import datetime
    f = deck.get("footer") or {}
    if not (f.get("number") or f.get("text") or f.get("date")) or (f.get("skip_first") and si == 0):
        return
    bg = _rgb(deck["slides"][si].get("bg") or deck["bg"]); ink = (255, 255, 255) if sum(bg) < 380 else (0, 0, 0); ink = tuple((c + b) // 2 for c, b in zip(ink, bg))
    px = max(10, int(H / 6350 * 0.025)); sz = int(px * 6350 / 12700 * 100); y = int(H - px * 6350 * 1.7)
    def box(x, w, align):
        tb = s.shapes.add_textbox(int(x), y, int(w), int(px * 6350 * 1.4)); tf = tb.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.paragraphs[0].alignment = align; return tb, tf.paragraphs[0]
    def run(p, text, fld=False):
        if not fld:
            r = p.add_run(); r.text = text; r.font.size = Pt(sz / 100); r.font.color.rgb = RGBColor(*ink); return
        node = etree.Element(qn("a:fld"), id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum")
        rp = etree.SubElement(node, qn("a:rPr"), lang="fr-FR", sz=str(sz)); sf = etree.SubElement(rp, qn("a:solidFill")); etree.SubElement(sf, qn("a:srgbClr"), val="%02x%02x%02x" % ink)
        etree.SubElement(node, qn("a:t")).text = text
        end = p._p.find(qn("a:endParaRPr"))
        end.addprevious(node) if end is not None else p._p.append(node)
    if f.get("date"): run(box(W * .03, W * .2, PP_ALIGN.LEFT)[1], datetime.date.today().strftime("%d/%m/%Y"))
    if f.get("text"): run(box(W * .3, W * .4, PP_ALIGN.CENTER)[1], f["text"])
    if f.get("number"): run(box(W * .77, W * .2, PP_ALIGN.RIGHT)[1], str(si + 1), fld=True)


def _pptx_sections(prs, deck: dict) -> None:
    """Sections PowerPoint : une section commence à chaque diapositive qui porte un nom de section (la 1re en a toujours une)."""
    import uuid
    from lxml import etree
    from pptx.oxml.ns import qn
    if not any(sl.get("section") for sl in deck["slides"]):
        return
    ids = [i.get("id") for i in prs.slides._sldIdLst]; secs = []
    for i, sl in enumerate(deck["slides"]):
        if sl.get("section") or i == 0:
            secs.append([sl.get("section") or "Section", []])
        secs[-1][1].append(ids[i])
    P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
    from xml.sax.saxutils import quoteattr
    lst = "".join(f'<p14:section name={quoteattr(n)} id="{{{str(uuid.uuid4()).upper()}}}"><p14:sldIdLst>' + "".join(f'<p14:sldId id="{i}"/>' for i in sl) + "</p14:sldIdLst></p14:section>" for n, sl in secs)
    ext = etree.fromstring(f'<p:ext xmlns:p="{_PNS}" uri="{{521415D9-36F7-43E2-AB2F-B90AF26B5E84}}"><p14:sectionLst xmlns:p14="{P14}">{lst}</p14:sectionLst></p:ext>')
    root = prs.part._element; ext_lst = root.find(qn("p:extLst"))
    if ext_lst is None:
        ext_lst = etree.SubElement(root, qn("p:extLst"))
    ext_lst.append(ext)


def export_pptx(deck: dict, path) -> None:
    """Fichier PowerPoint : même plan que l'écran, animations d'entrée, de sortie et d'accentuation et transitions natives (avance automatique à la durée de la diapositive)."""
    from pptx import Presentation
    from pptx.util import Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from lxml import etree
    W, H = (v * 6350 for v in FORMATS.get(deck["format"], FORMATS["desktop"]))  # 1 px = 6350 EMU : 1920 px = 13,333 po
    prs = Presentation(); prs.slide_width, prs.slide_height = Emu(W), Emu(H); deck = flatten(deck)
    for si, sl in enumerate(deck["slides"]):
        s = prs.slides.add_slide(prs.slide_layouts[6]); f = s.background.fill; f.solid(); f.fore_color.rgb = RGBColor(*_rgb(sl.get("bg") or deck["bg"]))
        anims = []; groups = {}
        if sl.get("notes"):
            s.notes_slide.notes_text_frame.text = sl["notes"]
        for el in sl["elements"]:
            x, y, w, h = (int(el[k] * (W if k in "xw" else H) / 100) for k in "xywh"); sh = None
            if el["kind"] == "shape":
                sh = _pptx_shape(s, el, x, y, w, h, H)
            elif el["kind"] == "text":
                sh = s.shapes.add_textbox(x, y, w, h); _pptx_text(sh.text_frame, el, H)
            elif el["kind"] == "table":
                sh = _pptx_flat(s, el, x, y, w, h, H) if el.get("rot") else _pptx_table(s, el, x, y, w, h, H)
            elif el["kind"] == "chart" and len(el["rows"]) > 1 and len(el["rows"][0]) > 1:
                sh = _pptx_flat(s, el, x, y, w, h, H) if el.get("rot") else _pptx_chart(s, el, x, y, w, h, H)
            elif el["kind"] == "image" and _load_image(el.get("path", "")) is not None:
                im = _load_image(el["path"]); k = min(w / im.width, h / im.height); nw, nh = int(im.width * k), int(im.height * k)
                sh = s.shapes.add_picture(el["path"], x + (w - nw) // 2, y + (h - nh) // 2, nw, nh)
            if sh is None:
                continue
            if el.get("rot") and el["kind"] in pe.ROTATABLE:
                sh.rotation = el["rot"]
            _pptx_fx(sh, el, H); an = _el_anims(el)
            if el.get("group"):
                groups.setdefault(pe.outer_group(el), []).append((sh, an, el["group"].split("/")))
            else:
                anims.extend((sh.shape_id, *a) for a in an)
        for members in groups.values():
            runs = []  # séries consécutives de membres de même animation : chacune devient un groupe natif (PowerPoint n'anime pas les membres d'un groupe à part)
            for m in members:
                if runs and runs[-1][0][1] == m[1]: runs[-1].append(m)
                else: runs.append([m])
            for run in runs:
                if len(run) == 1:
                    sh, an, chain = run[0]; sh.name = f"gsgrp:{'/'.join(chain)}:{sh.shape_id}"
                    anims.extend((sh.shape_id, *a) for a in an)
                    continue
                g = _pptx_group(s, [(sh, chain) for sh, _, chain in run], 1)
                anims.extend((g.shape_id, *a) for a in run[0][1])
        _pptx_footer(s, deck, si, W, H)
        if sl.get("hidden"): s._element.set("show", "0")
        tr = {"fade": "<p:fade/>", "push": '<p:push dir="l"/>'}.get(sl.get("transition"), "")
        ns = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
        s._element.append(etree.fromstring(f'<p:transition {ns} spd="med" advTm="{int(sl["duration"] * 1000)}">{tr}</p:transition>'))
        if anims:
            s._element.append(etree.fromstring(_timing(anims)))
    _pptx_sections(prs, deck); prs.save(str(path))


# ── lecture d'un PowerPoint ──────────────────────────────────────────────────────────────────────────────────────────────────
_PNS = "http://schemas.openxmlformats.org/presentationml/2006/main"
_PRESET = {(10, 0): "fade", (2, 8): "slide_left", (2, 2): "slide_right", (2, 1): "slide_up", (2, 4): "slide_down", (53, 16): "zoom"}


def _read_anims(slide) -> dict:
    """Animations d'entrée existantes : {id de forme: (animation, délai s, durée s)} ; un effet inconnu devient un fondu."""
    out = {}
    for c in slide._element.iter(f"{{{_PNS}}}cTn"):
        tg = c.find(f".//{{{_PNS}}}spTgt")
        if c.get("presetClass") != "entr" or tg is None:
            continue
        pid, sub = int(c.get("presetID", 0)), int(c.get("presetSubtype", 0))
        cond = c.find(f"{{{_PNS}}}stCondLst/{{{_PNS}}}cond"); dl = cond.get("delay", "0") if cond is not None else "0"
        durs = [int(x.get("dur")) for x in c.iter(f"{{{_PNS}}}cTn") if x.get("dur", "").isdigit() and int(x.get("dur")) > 1]
        out[int(tg.get("spid"))] = (_PRESET.get((pid, sub)) or _PRESET.get((pid, 0)) or "fade", int(dl) / 1000 if dl.isdigit() else 0.0, (max(durs) if durs else 500) / 1000)
    return out


_EXIT_EMPH = {8: "spin", 6: "pulse", 26: "pulse", 9: "flash", 35: "flash"}


def _read_fx(slide) -> dict:
    """Sorties et accentuations existantes : {id de forme: champs du modèle}."""
    out = {}
    for c in slide._element.iter(f"{{{_PNS}}}cTn"):
        tg = c.find(f".//{{{_PNS}}}spTgt"); cls = c.get("presetClass")
        if cls not in ("exit", "emph") or tg is None:
            continue
        pid, sub = int(c.get("presetID", 0)), int(c.get("presetSubtype", 0))
        cond = c.find(f"{{{_PNS}}}stCondLst/{{{_PNS}}}cond"); dl = cond.get("delay", "0") if cond is not None else "0"
        cts = list(c.iter(f"{{{_PNS}}}cTn")); durs = [int(x.get("dur")) for x in cts if x.get("dur", "").isdigit() and int(x.get("dur")) > 1]
        d = (max(durs) if durs else 500) * (2 if any(x.get("autoRev") == "1" for x in cts) else 1) / 1000; dl = int(dl) / 1000 if dl.isdigit() else 0.0
        e = out.setdefault(int(tg.get("spid")), {})
        if cls == "exit": e.update(out=_PRESET.get((pid, sub)) or _PRESET.get((pid, 0)) or "fade", out_delay=dl, out_dur=d)
        else: e.update(emph=_EXIT_EMPH.get(pid, "pulse"), emph_delay=dl, emph_dur=d)
    return out


def _read_look(sh, H: int) -> dict:
    """Ombre, transparence et lien d'une forme PowerPoint (seulement les champs présents)."""
    from pptx.oxml.ns import qn
    out = {}; sp = getattr(sh._element, "spPr", None)
    if sp is not None and sp.find(qn("a:effectLst")) is not None and sp.find(".//" + qn("a:outerShdw")) is not None:
        out["shadow"] = True
    alpha = sh._element.find(".//" + qn("a:alphaModFix"))
    if alpha is not None and alpha.get("amt", "").isdigit():
        out["opacity"] = int(alpha.get("amt")) / 1000
    elif sp is not None:
        for fill in sp:
            if fill.tag in (qn("a:solidFill"), qn("a:gradFill")):
                a = fill.find(".//" + qn("a:alpha"))
                if a is not None and a.get("val", "").isdigit(): out["opacity"] = int(a.get("val")) / 1000
    try:
        if sh.click_action.hyperlink.address: out["link"] = sh.click_action.hyperlink.address
    except Exception:
        pass
    return out


def _read_shape(sh, st, H: int) -> dict:
    """Champs de forme du modèle (type, remplissage uni ou dégradé, contour) ; {} si rien de lisible."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    out = {"shape": {"OVAL": "ellipse", "ISOSCELES_TRIANGLE": "triangle"}.get(sh.auto_shape_type.name if st == MSO_SHAPE_TYPE.AUTO_SHAPE else "", "rect")}
    ft = sh.fill.type; filled = False
    if ft == 1 and _hex(sh.fill.fore_color):
        out["color"] = _hex(sh.fill.fore_color); filled = True
    elif ft == 3:
        stops = list(sh.fill.gradient_stops); c1, c2 = _hex(stops[0].color), _hex(stops[-1].color)
        if c1: out.update(color=c1, color2=c2 or c1, grad=round((360 - (sh.fill.gradient_angle or 0)) % 360, 1)); filled = True
    if not filled:
        out["color"] = ""
    try:
        if sh.line.fill.type == 1 and sh.line.width:
            out.update(outline=_hex(sh.line.color) or "#ffffff", outline_w=round(sh.line.width * 100 / H, 3))
    except Exception:
        pass
    return out if (filled or "outline" in out) else {}


def _hex(color):
    try:
        return "#%02x%02x%02x" % tuple(color.rgb)
    except Exception:
        return None  # couleur de thème : non lisible sans résoudre le thème


def _read_text(frame, H: int, default: str) -> dict:
    """Zone de texte -> champs texte du modèle : style de base = 1er morceau, écarts en spans, puces et numéros en préfixe de ligne."""
    from pptx.enum.text import PP_ALIGN
    from pptx.oxml.ns import qn
    paras = frame.paragraphs; text = ""; styles = []; num = 0
    def look(f):
        return {"b": bool(f.bold), "i": bool(f.italic), "u": bool(f.underline), "s": round((f.size.pt if f.size else 18) * 12700 * 100 / H, 3),
                "c": (_hex(f.color) if f.color and f.color.type is not None else None) or default}
    first = next((r for p in paras for r in p.runs), None)
    base = look(first.font) if first else {"b": False, "i": False, "u": False, "s": round(18 * 12700 * 100 / H, 3), "c": default}
    for n, p in enumerate(paras):
        if n:
            text += "\n"; styles.append({})
        pp = p._p.pPr; pre = ""
        if pp is not None and pp.find(qn("a:buAutoNum")) is not None:
            num += 1; pre = "\t" * p.level + f"{num}. "
        else:
            num = 0
            if pp is not None and pp.find(qn("a:buChar")) is not None: pre = "\t" * p.level + "• "
        text += pre; styles += [{} for _ in pre]
        for r in p.runs:
            diff = {k: v for k, v in look(r.font).items() if v != base[k]}
            t = r.text.replace("\v", " ").replace("\n", " "); text += t; styles += [diff for _ in t]
    al = {PP_ALIGN.CENTER: "center", PP_ALIGN.RIGHT: "right", PP_ALIGN.JUSTIFY: "justify"}.get(paras[0].alignment, "left")
    ls = paras[0].line_spacing; link = next((r.hyperlink.address for p in paras for r in p.runs if r.hyperlink.address), "")
    return dict(spacing=round(ls * 1.25, 2) if isinstance(ls, float) else 1.25, link=link or "", text=text, spans=pe.to_spans(styles), color=base["c"], size=base["s"], bold=base["b"], italic=base["i"], underline=base["u"], align=al,
                font=(first.font.name or "") if first else "")


def _read_table(table, H: int) -> dict:
    """Style du tableau = valeurs les plus fréquentes (en-tête à part) ; les écarts deviennent des réglages de case."""
    rows = [list(r.cells) for r in table.rows]; out = dict(rows=[[c.text.replace("\v", " ") for c in r] for r in rows])
    body = [c for r in reversed(rows[1:] or rows) for c in r]
    def common(cells, get):
        found = Counter(v for v in map(get, cells) if v)
        return found.most_common(1)[0][0] if found else None
    fill = lambda c: _hex(c.fill.fore_color) if c.fill.type == 1 else None
    font = lambda c: c.text_frame.paragraphs[0].font
    size = common(body, lambda c: font(c).size.pt if font(c).size else None)
    for key, value in (("head", common(rows[0], fill)), ("fill", common(body, fill)), ("size", round(size * 12700 * 100 / H, 3) if size else None)):
        if value: out[key] = value
    out["color"] = common(body, lambda c: _hex(font(c).color) if font(c).color and font(c).color.type is not None else None) or "#101820"
    base = {**copy.deepcopy(_EL["table"]), **out}; cells = {}
    from pptx.enum.text import PP_ALIGN
    for i, row in enumerate(table.rows):
        for j, c in enumerate(row.cells):
            p = c.text_frame.paragraphs[0]; f = p.font; default = pe.cell_style(base, i, j)
            got = {"fill": _hex(c.fill.fore_color) if c.fill.type == 1 else None, "color": _hex(f.color) if f.color and f.color.type is not None else None,
                   "b": f.bold, "i": f.italic, "align": {PP_ALIGN.CENTER: "center", PP_ALIGN.RIGHT: "right", PP_ALIGN.LEFT: "left"}.get(p.alignment),
                   "s": round(f.size.pt * 12700 * 100 / H, 3) if f.size else None}
            diff = {k: v for k, v in got.items() if v is not None and (abs(v - default[k]) > 0.05 if k == "s" else v != default[k])}
            if diff: cells[f"{i},{j}"] = diff
    return {**out, "cells": cells}


def _read_chart(chart, H: int, default: str):
    """Graphique à catégories -> grille ; None si le type n'est pas un histogramme, des courbes ou des secteurs."""
    name = chart.chart_type.name
    kind = "pie" if name.startswith("PIE") else "line" if name.startswith("LINE") else "bar" if name.startswith("COLUMN") else None
    if not kind:
        return None
    plot = chart.plots[0]; cats = [str(c) for c in plot.categories]; series = list(plot.series)
    num = lambda v: "" if v is None else f"{v:.12g}"
    rows = [[""] + [s.name for s in series]] + [[c] + [num(s.values[i]) if i < len(s.values) else "" for s in series] for i, c in enumerate(cats)]
    f = chart.font
    return dict(chart=kind, rows=rows, size=round(f.size.pt * 12700 * 100 / H, 3) if f.size else 3,
                color=(_hex(f.color) if f.color and f.color.type is not None else None) or default)


def _read_sections(prs) -> dict:
    """{id de diapositive: nom de section} pour la 1re diapositive de chaque section."""
    P14 = "{http://schemas.microsoft.com/office/powerpoint/2010/main}"; out = {}
    for sec in prs.part._element.iter(P14 + "section"):
        first = next(sec.iter(P14 + "sldId"), None)
        if first is not None and first.get("id", "").isdigit(): out[int(first.get("id"))] = sec.get("name", "")
    return out


def import_pptx(path, media_dir) -> tuple[dict, int]:
    """Lit un .pptx en présentation du studio : texte riche, images (extraites dans media_dir), formes pleines, tableaux, graphiques, groupes,
    fond, animations d'entrée, transition et avance automatique. Renvoie (présentation, nombre d'éléments non pris en charge)."""
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    prs = Presentation(str(path)); W, H = prs.slide_width, prs.slide_height; media = Path(media_dir); lost = 0
    deck = new_deck("desktop" if W >= H else "mobile"); deck["slides"] = []; sections = _read_sections(prs)
    for n, sd in enumerate(prs.slides):
        sl = new_slide(); sl["hidden"] = sd._element.get("show") == "0"; sl["section"] = sections.get(sd.slide_id, ""); anims = _read_anims(sd); fxs = _read_fx(sd); look = {}
        try:
            sl["bg"] = _hex(sd.background.fill.fore_color) if sd.background.fill.type == 1 else None
        except Exception:
            pass
        bg = sl["bg"] or "#ffffff"; dark = sum(_rgb(bg)) < 380; sl["bg"] = bg; ink = "#ffffff" if dark else "#000000"
        tr = next(sd._element.iter(f"{{{_PNS}}}transition"), None)
        if tr is not None:
            kids = [k.tag.split("}")[1] for k in tr.iter() if k is not tr]
            sl["transition"] = "push" if "push" in kids else ("fade" if kids else "none"); sl["duration"] = int(tr.get("advTm")) / 1000 if tr.get("advTm", "").isdigit() else 4.0
        else:
            sl["transition"] = "none"

        def add(kind, box, an, **extra):
            sl["elements"].append({**copy.deepcopy(_EL[kind]), **box, **an, **extra, **look}); look.clear()

        if sd.has_notes_slide and sd.notes_slide.notes_text_frame is not None:
            sl["notes"] = sd.notes_slide.notes_text_frame.text

        def read(sh, tf, gid, inherited, turns=()):
            """tf = (kx, ky, dx, dy) : repère du groupe vers la diapositive."""
            nonlocal lost
            try:
                st = sh.shape_type
            except NotImplementedError:
                st = None
            if sh.left is None or sh.top is None or sh.width is None or sh.height is None:
                lost += 1; return
            kx, ky, dx, dy = tf; a = anims.get(sh.shape_id)
            an = {**(dict(anim=a[0], delay=a[1], dur=a[2]) if a else inherited), **fxs.get(sh.shape_id, {})}
            rot = getattr(sh, "rotation", 0.0) or 0.0
            named = sh.name.split(":")[1] if sh.name.startswith("gsgrp:") else ""
            if named and st != MSO_SHAPE_TYPE.GROUP:
                gid = named
            if st == MSO_SHAPE_TYPE.GROUP:
                x = sh._element.grpSpPr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}xfrm")
                sx = sy = 1.0; ox = oy = cx = cy = 0
                if x is not None and x.chExt is not None and x.chExt.cx and x.chExt.cy:
                    sx, sy = sh.width / x.chExt.cx, sh.height / x.chExt.cy; ox, oy, cx, cy = sh.left, sh.top, x.chOff.x, x.chOff.y
                inner = (kx * sx, ky * sy, dx + kx * (ox - cx * sx), dy + ky * (oy - cy * sy))
                center = (dx + kx * (sh.left + sh.width / 2), dy + ky * (sh.top + sh.height / 2))
                mine = named or (gid + "/" if gid else "") + f"g{n}_{sh.shape_id}"
                for child in sh.shapes:
                    read(child, inner, mine, an, turns + ((center, rot),) if rot else turns)
                return
            box = dict(x=(dx + kx * sh.left) * 100 / W, y=(dy + ky * sh.top) * 100 / H, w=kx * sh.width * 100 / W, h=ky * sh.height * 100 / H)
            isline = st == MSO_SHAPE_TYPE.LINE and hasattr(sh, "begin_x")
            if isline:  # trait ou flèche : segment (début, fin) -> boîte horizontale tournée
                X1, Y1, X2, Y2 = dx + kx * sh.begin_x, dy + ky * sh.begin_y, dx + kx * sh.end_x, dy + ky * sh.end_y
                ln = sh._element.spPr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}ln"); ends = {e.tag.split("}")[1]: e.get("type", "none") for e in (ln if ln is not None else []) if e.tag.split("}")[1] in ("headEnd", "tailEnd")}
                arrow = ends.get("tailEnd", "none") != "none" or ends.get("headEnd", "none") != "none"; back = ends.get("headEnd", "none") != "none" and ends.get("tailEnd", "none") == "none"
                length = math.hypot(X2 - X1, Y2 - Y1); lh = 2.0 if arrow else 1.0
                rot += math.degrees(math.atan2(Y2 - Y1, X2 - X1)) + (180 if back else 0)
                box = dict(x=((X1 + X2) / 2 - length / 2) * 100 / W, y=(Y1 + Y2) / 2 * 100 / H - lh / 2, w=length * 100 / W, h=lh)
            cx, cy = (box["x"] + box["w"] / 2) * W / 100, (box["y"] + box["h"] / 2) * H / 100
            for (gx, gy), deg in reversed(turns):  # groupes tournés : le centre tourne autour du leur, les angles s'ajoutent
                cx, cy = pe.turn(cx, cy, gx, gy, deg); rot += deg
            if turns:
                box.update(x=cx * 100 / W - box["w"] / 2, y=cy * 100 / H - box["h"] / 2)
            extra = {"group": gid}; before = len(sl["elements"]); look.clear(); look.update(_read_look(sh, H))
            if rot % 360:
                extra["rot"] = round(rot % 360, 2)
            if isline:
                try:
                    colr = _hex(sh.line.color)
                except Exception:
                    colr = None
                add("shape", box, an, shape="arrow" if arrow else "line", color=colr or ink, outline_w=round(sh.line.width * 100 / H, 3) if sh.line.width else 0.5, **extra); return
            if st == MSO_SHAPE_TYPE.PICTURE:
                kept = _read_flat(sh)
                if kept:  # tableau ou graphique tourné exporté en image : on le retrouve modifiable
                    add(kept.pop("kind"), box, an, **kept, **extra); return
                media.mkdir(parents=True, exist_ok=True); p = media / f"s{n + 1}_{sh.shape_id}.{sh.image.ext}"; p.write_bytes(sh.image.blob)
                add("image", box, an, path=str(p), **extra); return
            if getattr(sh, "has_table", False):
                add("table", box, an, **_read_table(sh.table, H), **extra); return
            if getattr(sh, "has_chart", False):
                try:
                    data = _read_chart(sh.chart, H, ink)
                except Exception:
                    data = None
                if data: add("chart", box, an, **data, **extra)
                else: lost += 1
                return
            if st in (MSO_SHAPE_TYPE.EMBEDDED_OLE_OBJECT, MSO_SHAPE_TYPE.MEDIA):
                lost += 1; return
            try:
                style = _read_shape(sh, st, H) if st in (MSO_SHAPE_TYPE.AUTO_SHAPE, None) or hasattr(sh, "fill") else {}
                if style and not (style.get("color") == "" and sh.has_text_frame and sh.text_frame.text.strip() and "outline" not in style):
                    radius = 0
                    if st == MSO_SHAPE_TYPE.AUTO_SHAPE and sh.auto_shape_type.name == "ROUNDED_RECTANGLE" and len(sh.adjustments):
                        radius = round(sh.adjustments[0] * 100, 1)
                    add("shape", box, an, radius=radius, **style, **extra)
            except Exception:
                pass
            made = len(sl["elements"]) > before
            if sh.has_text_frame and sh.text_frame.text.strip():
                add("text", box, an if not made else dict(anim="none"), **_read_text(sh.text_frame, H, ink), **extra)
            elif not made and not sh.is_placeholder:
                lost += 1  # trait, connecteur ou remplissage de thème : signalé au lieu de disparaître sans message

        for sh in sd.shapes:
            read(sh, (1, 1, 0, 0), "", dict(anim="none"))
        deck["slides"].append(sl)
    deck["slides"] = deck["slides"] or [new_slide()]
    return deck, lost


def _moviepy():
    try:
        from moviepy import VideoClip, AudioFileClip           # MoviePy 2.x
    except ImportError:
        try:
            from moviepy.editor import VideoClip, AudioFileClip  # MoviePy 1.x
        except ImportError:
            return None
    return VideoClip, AudioFileClip


def export_mp4(deck: dict, path, progress=None, cancelled=None) -> None:
    """Vidéo MP4 (H.264 + AAC) à la taille du format : MoviePy si présent, sinon FFmpeg directement. progress(fait, total), cancelled() -> bool.
    Le son = voix des diapositives + musique de fond (voir _mp4_audio) ; l'export PowerPoint, lui, ignore les voix."""
    deck = visible(deck)
    with tempfile.TemporaryDirectory() as tmp:
        _render_mp4(deck, path, progress, cancelled, _mp4_audio(deck, tmp))


def _render_mp4(deck: dict, path, progress, cancelled, aud: str) -> None:
    import numpy as np
    fps = int(deck.get("fps", 30)); total = max(1, int(duration(deck) * fps)); n = [0]
    def frame(t):
        if cancelled and cancelled():
            raise Cancelled()
        n[0] += 1
        if progress: progress(min(n[0], total), total)
        return np.asarray(frame_at(deck, t))
    lib = _moviepy()
    if lib:
        VideoClip, AudioFileClip = lib; clip = VideoClip(frame, duration=total / fps); a = None
        try:
            if aud:
                a = AudioFileClip(aud); a = (getattr(a, "subclipped", None) or a.subclip)(0, min(a.duration, clip.duration)); clip = (getattr(clip, "with_audio", None) or clip.set_audio)(a)
            clip.write_videofile(str(path), fps=fps, codec="libx264", audio_codec="aac", ffmpeg_params=["-movflags", "+faststart"], logger=None)
        finally:
            clip.close()
        return
    ff = shutil.which("ffmpeg")
    if not ff:
        raise Missing("moviepy / ffmpeg")
    W, H = size(deck)
    cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"] + (["-i", aud] if aud else []) + \
          ["-t", f"{total / fps:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart"] + (["-c:a", "aac"] if aud else []) + [str(path)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(total):
            pr.stdin.write(frame(i / fps).tobytes())
        pr.stdin.close(); err = pr.stderr.read()
        if pr.wait():
            raise RuntimeError(err.decode(errors="replace")[-400:])
        pr.stderr.close()
    except BaseException:
        pr.kill(); pr.wait(); pr.stdin.close(); pr.stderr.close(); raise
