"""Édition des présentations, sans GTK : historique, sélection, groupes, déplacement et redimensionnement, guides magnétiques, alignement,
répartition, presse-papiers, mise en forme d'une partie de texte, grilles (tableaux et graphiques) et frise de temps. Tout est en
pourcentages de la diapositive, comme le modèle (presentation_core.py). python -m unittest tests.test_presentation_edit"""
from __future__ import annotations
import copy, itertools, math, re, time, uuid

HANDLES = {"nw": (0, 0), "n": (.5, 0), "ne": (1, 0), "e": (1, .5), "se": (1, 1), "s": (.5, 1), "sw": (0, 1), "w": (0, .5)}
MIN = 1.0  # côté minimal d'un élément (%)
ROTATABLE = ("text", "image", "shape", "table", "chart")  # tous : un tableau ou un graphique tourné est exporté en image pivotée (données gardées dans le fichier)


# ── historique ───────────────────────────────────────────────────────────────────────────────────────────────────────────────
class History:
    """Annuler/rétablir par instantanés. Des changements de même `tag` rapprochés (saisie, flèches) ne comptent qu'une fois."""

    def __init__(self, state, limit=200):
        self.limit = limit; self.reset(state)

    def reset(self, state):
        self.past = [copy.deepcopy(state)]; self.future = []; self._tag = None; self._at = 0.0

    def record(self, state, tag=None):
        if state == self.past[-1]:
            return
        now = time.monotonic()
        if tag and tag == self._tag and len(self.past) > 1 and not self.future and now - self._at < 1.0:
            self.past[-1] = copy.deepcopy(state)
        else:
            self.past.append(copy.deepcopy(state)); del self.past[:-self.limit]
        self.future = []; self._tag = tag; self._at = now

    def undo(self):
        if len(self.past) < 2:
            return None
        self.future.append(self.past.pop()); self._tag = None
        return copy.deepcopy(self.past[-1])

    def redo(self):
        if not self.future:
            return None
        self.past.append(self.future.pop()); self._tag = None
        return copy.deepcopy(self.past[-1])


# ── sélection et groupes ─────────────────────────────────────────────────────────────────────────────────────────────────────
def outer_group(e) -> str:
    """Groupe le plus englobant ; "group" est un chemin extérieur/intérieur."""
    return (e.get("group") or "").split("/")[0]


def expand(els, sel) -> list[int]:
    """Indices triés, complétés par les autres membres des groupes (les plus englobants) touchés."""
    ids = {outer_group(els[i]) for i in sel if 0 <= i < len(els)} - {""}
    return sorted({i for i in sel if 0 <= i < len(els)} | {i for i, e in enumerate(els) if outer_group(e) in ids})


def units(els, sel) -> list[list[int]]:
    """La sélection découpée en blocs indivisibles : un groupe = un bloc."""
    out = {}
    for i in expand(els, sel):
        out.setdefault(outer_group(els[i]) or i, []).append(i)
    return list(out.values())


def bbox(els, sel):
    """Rectangle englobant (x, y, w, h) des éléments choisis."""
    x = min(els[i]["x"] for i in sel); y = min(els[i]["y"] for i in sel)
    return (x, y, max(els[i]["x"] + els[i]["w"] for i in sel) - x, max(els[i]["y"] + els[i]["h"] for i in sel) - y)


def turn(x, y, cx, cy, deg):
    """Point tourné de `deg` degrés (sens horaire à l'écran) autour de (cx, cy), unités carrées (pixels)."""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c


def hit(els, px, py, aspect=1.0):
    """Indice de l'élément le plus haut sous le point (rotation comprise), sinon None ; aspect = hauteur/largeur de la diapositive."""
    for i in range(len(els) - 1, -1, -1):
        e = els[i]; cx, cy = e["x"] + e["w"] / 2, (e["y"] + e["h"] / 2) * aspect
        x, y = turn(px, py * aspect, cx, cy, -e.get("rot", 0))
        if abs(x - cx) <= e["w"] / 2 and abs(y - cy) <= e["h"] * aspect / 2:
            return i
    return None


def resize_rotated(box, handle, dx, dy, rot, keep=False):
    """resize() d'un cadre tourné (unités carrées) : le côté opposé à la poignée reste en place à l'écran."""
    x, y, w, h = box; ldx, ldy = turn(dx, dy, 0, 0, -rot)
    nx, ny, nw, nh = resize(box, handle, ldx, ldy, keep)
    cx, cy = x + w / 2, y + h / 2; mx, my = turn(nx + nw / 2, ny + nh / 2, cx, cy, rot)
    return (mx - nw / 2, my - nh / 2, nw, nh)


def rotate(els, sel, deg, aspect=1.0):
    """Fait tourner la sélection autour de son centre (tous les types d'éléments)."""
    bx, by, bw, bh = bbox(els, sel); cx, cy = bx + bw / 2, (by + bh / 2) * aspect
    for i in sel:
        e = els[i]; x, y = turn(e["x"] + e["w"] / 2, (e["y"] + e["h"] / 2) * aspect, cx, cy, deg)
        e["x"] = round(x - e["w"] / 2, 3); e["y"] = round(y / aspect - e["h"] / 2, 3)
        if e["kind"] in ROTATABLE:
            e["rot"] = round((e.get("rot", 0) + deg) % 360, 2)


def inside(els, x0, y0, x1, y1) -> list[int]:
    """Éléments entièrement dans le rectangle tracé à la souris."""
    a, b, c, d = min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)
    return [i for i, e in enumerate(els) if a <= e["x"] and e["x"] + e["w"] <= c and b <= e["y"] and e["y"] + e["h"] <= d]


def group(els, sel) -> list[int]:
    """Groupe la sélection ; les membres deviennent voisins dans l'ordre d'empilement (nécessaire à PowerPoint)."""
    sel = expand(els, sel)
    if len(sel) < 2:
        return sel
    gid = uuid.uuid4().hex[:8]; members = [els[i] for i in sel]; at = sel[-1] - len(sel) + 1
    for i in reversed(sel):
        del els[i]
    for e in members:
        e["group"] = gid + ("/" + e["group"] if e.get("group") else "")  # les anciens groupes restent à l'intérieur
    els[at:at] = members
    return list(range(at, at + len(members)))


def ungroup(els, sel):
    """Défait un seul niveau : le groupe le plus englobant."""
    for i in expand(els, sel):
        els[i]["group"] = (els[i].get("group") or "").partition("/")[2]


def reorder(els, sel, step) -> list[int]:
    """Avance (+1) ou recule (-1) les blocs choisis d'un cran ; ±2 = tout devant / tout derrière. Un groupe reste entier."""
    blocks = {}
    for i, e in enumerate(els):
        blocks.setdefault(outer_group(e) or ("#", i), []).append(i)
    order = [(any(i in sel for i in b), [els[i] for i in b]) for b in blocks.values()]
    if abs(step) > 1:
        order.sort(key=lambda b: b[0] if step > 0 else not b[0])
    else:
        idx = range(len(order) - 2, -1, -1) if step > 0 else range(1, len(order))
        for i in idx:
            j = i + step
            if order[i][0] and not order[j][0]:
                order[i], order[j] = order[j], order[i]
    chosen = {id(e) for on, b in order if on for e in b}
    els[:] = [e for _, b in order for e in b]
    return [i for i, e in enumerate(els) if id(e) in chosen]


# ── géométrie ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def fit(aw, ah, W, H):
    """Place d'une image W×H contenue et centrée dans aw×ah : (décalage x, décalage y, largeur, hauteur)."""
    k = min(aw / W, ah / H) if W and H else 1
    return ((aw - W * k) / 2, (ah - H * k) / 2, max(1e-6, W * k), max(1e-6, H * k))


def place(els, sel, old, new):
    """Reporte le passage du rectangle `old` au rectangle `new` sur les éléments (déplacement comme redimensionnement)."""
    kx = new[2] / old[2] if old[2] else 1; ky = new[3] / old[3] if old[3] else 1
    for i in sel:
        e = els[i]
        e.update(x=round(new[0] + (e["x"] - old[0]) * kx, 3), y=round(new[1] + (e["y"] - old[1]) * ky, 3), w=round(e["w"] * kx, 3), h=round(e["h"] * ky, 3))


def resize(box, handle, dx, dy, keep=False):
    """Nouveau rectangle quand la poignée `handle` bouge de (dx, dy) ; keep = proportions gardées."""
    x, y, w, h = box; hx, hy = HANDLES[handle]
    nw = max(MIN, w + dx * (1 if hx == 1 else -1 if hx == 0 else 0)); nh = max(MIN, h + dy * (1 if hy == 1 else -1 if hy == 0 else 0))
    if keep and w and h:
        k = nw / w if hy == .5 else nh / h if hx == .5 else max(nw / w, nh / h)
        nw, nh = w * k, h * k
    return (x + (w - nw if hx == 0 else (w - nw) / 2 if hx == .5 else 0), y + (h - nh if hy == 0 else (h - nh) / 2 if hy == .5 else 0), nw, nh)


def snap(box, others, tol=(0.8, 1.2), edges=((0, .5, 1), (0, .5, 1))):
    """Magnétisme vers les bords et centres de la diapositive et des autres éléments : (dx, dy, guides[(axe, position)])."""
    out = [0.0, 0.0]; guides = []
    for ax in (0, 1):
        targets = [0, 50, 100] + [o[ax] + o[ax + 2] * f for o in others for f in (0, .5, 1)]
        best = min(((t - (box[ax] + box[ax + 2] * f), t) for f in edges[ax] for t in targets), key=lambda c: abs(c[0]), default=None)
        if best and abs(best[0]) <= tol[ax]:
            out[ax] = best[0]; guides.append((ax, best[1]))
    return out[0], out[1], guides


def align(els, sel, mode):
    """left/hcenter/right/top/vcenter/bottom : sur la sélection, ou sur la diapositive s'il n'y a qu'un bloc ; dist_h/dist_v : espaces égaux."""
    us = units(els, sel)
    if not us:
        return
    boxes = [bbox(els, u) for u in us]; ax = 0 if mode in ("left", "hcenter", "right", "dist_h") else 1
    ref = bbox(els, expand(els, sel)) if len(us) > 1 else (0, 0, 100, 100)
    if mode.startswith("dist"):
        if len(us) < 3:
            return
        order = sorted(range(len(us)), key=lambda i: boxes[i][ax])
        gap = (ref[ax + 2] - sum(b[ax + 2] for b in boxes)) / (len(us) - 1); pos = ref[ax]
        targets = {}
        for i in order:
            targets[i] = pos; pos += boxes[i][ax + 2] + gap
    else:
        f = {"left": 0, "top": 0, "hcenter": .5, "vcenter": .5, "right": 1, "bottom": 1}[mode]
        targets = {i: ref[ax] + (ref[ax + 2] - b[ax + 2]) * f for i, b in enumerate(boxes)}
    for i, u in enumerate(us):
        new = list(boxes[i]); new[ax] = targets[i]; place(els, u, boxes[i], new)


# ── presse-papiers ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def copy_elements(els, sel) -> list[dict]:
    return [copy.deepcopy(els[i]) for i in expand(els, sel)]


def paste(els, clip, offset=2.0) -> list[int]:
    """Colle au-dessus ; décalé tant qu'un élément identique occupe la place ; les groupes collés reçoivent un nouvel identifiant."""
    new = copy.deepcopy(clip)
    if not new:
        return []
    key = lambda e: (e["kind"], round(e["x"], 2), round(e["y"], 2))
    taken = {key(e) for e in els}
    while any(key(e) in taken for e in new):
        for e in new:
            e["x"] += offset; e["y"] += offset
    ids = {}
    for e in new:
        if e.get("group"):
            e["group"] = "/".join(ids.setdefault(g, uuid.uuid4().hex[:8]) for g in e["group"].split("/"))
    els.extend(new)
    return list(range(len(els) - len(new), len(els)))


# ── texte : mise en forme d'une partie, puces ────────────────────────────────────────────────────────────────────────────────
def char_styles(text, spans) -> list[dict]:
    out = [{} for _ in text]
    for a, b, st in spans or []:
        for i in range(max(0, a), min(len(text), b)):
            out[i].update(st)
    return out


def to_spans(styles) -> list[list]:
    """Styles caractère par caractère -> intervalles [début, fin, style] compacts."""
    out = []; pos = 0
    for st, grp in itertools.groupby(styles):
        n = len(list(grp))
        if st:
            out.append([pos, pos + n, dict(st)])
        pos += n
    return out


def set_style(text, spans, a, b, key, value) -> list[list]:
    """Pose (ou retire si value est None) un attribut b/i/u/c/s sur text[a:b]."""
    styles = char_styles(text, spans)
    for st in styles[a:b]:
        if value is None:
            st.pop(key, None)
        else:
            st[key] = value
    return to_spans(styles)


def runs(text, spans) -> list[list[tuple[str, dict]]]:
    """Par ligne : [(morceau, style)]."""
    styles = char_styles(text, spans); out = []; pos = 0
    for line in text.split("\n"):
        chunk = []; j = pos
        for st, grp in itertools.groupby(styles[pos:pos + len(line)]):
            n = len(list(grp)); chunk.append((text[j:j + n], st)); j += n
        out.append(chunk); pos += len(line) + 1
    return out


_LIST = re.compile(r"^(\t*)(• |\d+\. )")


def list_prefix(line):
    """(niveau, "bullet" | "number" | None, longueur du préfixe) d'une ligne."""
    m = _LIST.match(line)
    if not m:
        return 0, None, 0
    return len(m[1]), "bullet" if m[2] == "• " else "number", len(m[0])


def toggle_list(text, spans, a, b, kind):
    """Pose ou retire puces/numéros sur les lignes couvrant [a, b] ; renvoie (texte, spans)."""
    lines = text.split("\n"); styles = char_styles(text, spans); starts = list(itertools.accumulate([0] + [len(l) + 1 for l in lines[:-1]]))
    chosen = [i for i, s in enumerate(starts) if s <= b and s + len(lines[i]) >= a]
    remove = all(list_prefix(lines[i])[1] == kind for i in chosen); out = []; new = []; n = 0
    for i, line in enumerate(lines):
        st = styles[starts[i]:starts[i] + len(line)]
        if i in chosen:
            cut = list_prefix(line)[2]; n += 1
            pre = "" if remove else "• " if kind == "bullet" else f"{n}. "
            line = pre + line[cut:]; st = [{} for _ in pre] + st[cut:]
        out.append(line); new += st + ([{}] if i < len(lines) - 1 else [])
    return "\n".join(out), to_spans(new)


# ── grilles (tableaux et données de graphiques) ──────────────────────────────────────────────────────────────────────────────
def grid_resize(rows, drow=0, dcol=0):
    """Ajoute (+1) ou retire (-1) la dernière ligne ou colonne ; jamais moins de 1×1."""
    if drow > 0: rows.append([""] * len(rows[0]))
    elif drow < 0 and len(rows) > 1: rows.pop()
    if dcol > 0:
        for r in rows: r.append("")
    elif dcol < 0 and len(rows[0]) > 1:
        for r in rows: r.pop()


def number(s) -> float:
    try:
        v = float(str(s).replace(" ", "").replace("\xa0", "").replace(" ", "").replace(",", ".").rstrip("%"))
        return v if abs(v) < 1e15 else 0.0
    except ValueError:
        return 0.0


def cell_style(el, i, j) -> dict:
    """Mise en forme d'une case : celle du tableau (en-tête distinct), complétée par ses réglages propres."""
    head = i == 0
    base = {"fill": el["head" if head else "fill"], "color": "#ffffff" if head else el["color"], "b": head, "i": False, "align": "left", "s": el["size"]}
    return {**base, **el.get("cells", {}).get(f"{i},{j}", {})}


def style_cells(el, i, j, scope, key=None, value=None):
    """Pose key=value sur la case, sa ligne ou sa colonne (scope : cell/row/col) ; key None = revenir au style du tableau."""
    rows = el["rows"]; cells = el.setdefault("cells", {})
    for a in range(len(rows)) if scope == "col" else (i,):
        for b in range(len(rows[0])) if scope == "row" else (j,):
            if key is None: cells.pop(f"{a},{b}", None)
            else: cells.setdefault(f"{a},{b}", {})[key] = value


def chart_data(rows):
    """Grille (1re ligne : noms des séries ; 1re colonne : catégories) -> (catégories, [(série, valeurs)])."""
    cats = [r[0] for r in rows[1:]]
    return cats, [(rows[0][j] or str(j), [number(r[j]) for r in rows[1:]]) for j in range(1, len(rows[0]))]


# ── frise de temps ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def retime(el, mode, delay0, dur0, dt, total, keys=("delay", "dur")):
    """Glisser une barre : "move" change le délai, "end" la durée de l'animation (au dixième de seconde) ; keys = champs de l'effet (entrée, accentuation ou sortie)."""
    if mode == "move":
        el[keys[0]] = round(min(max(0.0, delay0 + dt), max(0.0, total - 0.1)), 1)
    else:
        el[keys[1]] = round(min(max(0.1, dur0 + dt), 30.0), 1)
