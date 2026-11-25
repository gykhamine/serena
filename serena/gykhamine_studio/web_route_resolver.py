"""Retrouve, par analyse REGEX du projet, l'URL qui affiche une page (template Django) — sans GTK, sans serveur.

Chemin suivi (le même qu'un humain) :
  nom du fichier .html  ->  vue qui le rend (render(request, 'x.html'), template_name = 'x.html', TemplateView...)
  ->  route de cette vue dans les urls*.py (path/re_path/url, include() suivis pour reconstruire le préfixe)
  ->  « /blog/archives/ ».
Un template qui n'est qu'un morceau (base.html, partial) est remonté par {% extends %} / {% include %} jusqu'à une
page qui a une route. Les routes dynamiques (<int:pk>, groupes regex) ne sont jamais devinées : on passe à la suivante.
Retourne None si rien de sûr n'est trouvé (l'appelant n'invente alors aucune URL).
"""
from __future__ import annotations

import re
from pathlib import Path

_SKIP_DIRS = {".git", "__pycache__", "node_modules", "venv", ".venv", "env", "site-packages", "migrations",
              "media", "staticfiles", "dist", "build", ".tox"}
_APPELS_URL = re.compile(r"(?<![\w.])(?:re_path|path|url)\s*\(")
_INCLUDE = re.compile(r"include\s*\(\s*\(?\s*['\"]([\w.]+)['\"]")
_ROOT_URLCONF = re.compile(r"ROOT_URLCONF\s*=\s*['\"]([\w.]+)['\"]")
_DEF_HAUT = re.compile(r"^(?:async\s+def|def|class)\s+(\w+)")
_EXTENDS_INCLUDE = r"\{%-?\s*(?:extends|include)\s+['\"]([^'\"]+)['\"]"
_TEMPLATE_NAME = re.compile(r"template_name\s*=\s*['\"]([^'\"]+)['\"]")
_VUE_FINALE = re.compile(r"^(?:[\w]+\.)*([A-Za-z_]\w*)(?:\.as_view\s*\(.*\))?\s*$", re.S)


def _fichiers(racine: Path, motif: str):
    try:
        for p in racine.rglob(motif):
            try:
                if any(part in _SKIP_DIRS for part in p.relative_to(racine).parts):
                    continue
            except ValueError:
                continue
            yield p
    except OSError:
        return


def _lire(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _parenthese_fermante(texte: str, debut: int) -> int:
    """Index de la « ) » qui ferme la « ( » placée juste avant `debut` (guillemets et imbrications respectés), ou -1."""
    prof, quote, i = 1, "", debut
    while i < len(texte):
        c = texte[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = ""
        elif c in "'\"":
            quote = c
        elif c in "([{":
            prof += 1
        elif c in ")]}":
            prof -= 1
            if prof == 0:
                return i
        i += 1
    return -1


def _arguments(corps: str) -> list[str]:
    """Découpe le corps d'un appel aux virgules de premier niveau."""
    args, prof, quote, cur, i = [], 0, "", [], 0
    while i < len(corps):
        c = corps[i]
        if quote:
            cur.append(c)
            if c == "\\" and i + 1 < len(corps):
                i += 1
                cur.append(corps[i])
            elif c == quote:
                quote = ""
        elif c in "'\"":
            quote = c
            cur.append(c)
        elif c in "([{":
            prof += 1
            cur.append(c)
        elif c in ")]}":
            prof -= 1
            cur.append(c)
        elif c == "," and prof == 0:
            args.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    if "".join(cur).strip():
        args.append("".join(cur).strip())
    return args


def _litteral(arg: str) -> str | None:
    m = re.match(r"^[rRbBuU]*(['\"])(.*)\1$", arg.strip(), re.S)
    return m.group(2) if m else None


def _route_statique(brut: str, regex: bool) -> str | None:
    """Route sans paramètre, ou None si elle en contient (<int:pk>, (?P<x>..), [0-9]+...)."""
    r = brut
    if regex:
        r = r.lstrip("^").rstrip("$")
        if re.search(r"[()\[\]\\|?*+{}]", r):
            return None
    elif "<" in r:
        return None
    return r


class _Route:
    __slots__ = ("route", "vue", "template", "fichier", "include")

    def __init__(self, route, vue, template, fichier, include):
        self.route, self.vue, self.template, self.fichier, self.include = route, vue, template, fichier, include


def _routes_du_fichier(p: Path) -> list[_Route]:
    texte = _lire(p)
    out = []
    for m in _APPELS_URL.finditer(texte):
        fin = _parenthese_fermante(texte, m.end())
        if fin < 0:
            continue
        args = _arguments(texte[m.end():fin])
        if len(args) < 2:
            continue
        brut = _litteral(args[0])
        if brut is None:
            continue
        regex = not m.group(0).startswith("path")
        route = _route_statique(brut, regex)
        expr = args[1]
        inc = _INCLUDE.search(expr)
        if inc and expr.lstrip().startswith("include"):
            out.append(_Route(route, None, None, p, inc.group(1)))
            continue
        tpl = _TEMPLATE_NAME.search(expr)
        vm = _VUE_FINALE.match(expr)
        out.append(_Route(route, vm.group(1) if vm else None, tpl.group(1) if tpl else None, p, None))
    return out


def _module_vers_fichier(dotted: str, fichiers_urls: list[Path], racine: Path) -> Path | None:
    suffixe = dotted.replace(".", "/") + ".py"
    meilleur = None
    for p in fichiers_urls:
        rel = p.relative_to(racine).as_posix()
        if rel == suffixe or rel.endswith("/" + suffixe):
            if meilleur is None or len(rel) < len(meilleur.relative_to(racine).as_posix()):
                meilleur = p
    return meilleur


def toutes_les_routes(racine: Path) -> list[tuple[str | None, _Route]]:
    """[(route complète avec préfixes d'include, entrée)] pour tout le projet. Route None = dynamique."""
    urls = [p for p in _fichiers(racine, "*.py") if p.name.startswith("urls") or "urlpatterns" in _lire(p)]
    par_fichier = {p: _routes_du_fichier(p) for p in urls}
    inclus = set()
    for entrees in par_fichier.values():
        for e in entrees:
            if e.include:
                cible = _module_vers_fichier(e.include, urls, racine)
                if cible:
                    inclus.add(cible)
    racines = [p for p in urls if p not in inclus]   # fichiers annexes urls_*.py fusionnés : tous au préfixe vide
    resultat: list[tuple[str | None, _Route]] = []

    def descendre(p: Path, prefixe: str | None, vus: tuple):
        if p in vus:
            return
        for e in par_fichier.get(p, []):
            if e.include:
                cible = _module_vers_fichier(e.include, urls, racine)
                if cible:
                    descendre(cible, None if prefixe is None or e.route is None else prefixe + e.route, vus + (p,))
                continue
            resultat.append((None if prefixe is None or e.route is None else prefixe + e.route, e))

    for r in racines:
        descendre(r, "", ())
    return resultat


def _noms_possibles(template: Path, racine: Path) -> list[str]:
    """Suffixes du chemin du template, du plus long au plus court (« app/templates/blog/a.html » ->
    « templates/blog/a.html », « blog/a.html », « a.html »)."""
    try:
        parts = template.resolve().relative_to(racine.resolve()).parts
    except ValueError:
        parts = (template.name,)
    return ["/".join(parts[i:]) for i in range(len(parts))]


def _vues_qui_rendent(noms: list[str], racine: Path) -> list[tuple[int, str | None, Path, str]]:
    """[(score, vue, fichier, nom_trouvé)] : vue = nom de la fonction/classe de premier niveau contenant le littéral.
    Score = nombre de segments du chemin reconnu (« blog/a.html » > « a.html »)."""
    trouves = []
    motif = re.compile(r"""(['"])((?:[\w.\-]+/)*[\w.\-]+\.(?:html?|txt))\1""")
    voulus = set(noms)
    for p in _fichiers(racine, "*.py"):
        texte = _lire(p)
        if not any(n in texte for n in voulus):
            continue
        lignes = texte.splitlines()
        debuts, pos = [], 0
        for ln in lignes:
            debuts.append(pos)
            pos += len(ln) + 1
        for m in motif.finditer(texte):
            s = m.group(2)
            if s not in voulus:
                continue
            # ligne du littéral, puis remontée jusqu'au def/class de premier niveau
            ligne = max(i for i, d in enumerate(debuts) if d <= m.start())
            vue = None
            for j in range(ligne, -1, -1):
                d = _DEF_HAUT.match(lignes[j])
                if d:
                    vue = d.group(1)
                    break
            trouves.append((s.count("/") + 1, vue, p, s))
    trouves.sort(key=lambda t: -t[0])
    return trouves


def _route_de_template(template: Path, racine: Path, routes) -> tuple[str, str | None] | None:
    noms = _noms_possibles(template, racine)
    # 1) template_name posé directement dans le path() (TemplateView.as_view(template_name='x.html'))
    for complete, e in routes:
        if complete is not None and e.template in noms:
            return "/" + complete.lstrip("/"), e.vue
    # 2) vue qui rend le template -> route de cette vue
    for _score, vue, _p, _nom in _vues_qui_rendent(noms, racine):
        if not vue:
            continue
        for complete, e in routes:
            if complete is not None and e.vue == vue:
                return "/" + complete.lstrip("/"), vue
    return None


def _parents(template: Path, racine: Path) -> list[Path]:
    """Templates qui {% extends %} / {% include %} celui-ci."""
    noms = set(_noms_possibles(template, racine))
    motif = re.compile(_EXTENDS_INCLUDE)
    return [p for p in _fichiers(racine, "*.html") if p != template and any(m.group(1) in noms for m in motif.finditer(_lire(p)))]


def resoudre_route(template: Path, racine: Path, profondeur: int = 3) -> str | None:
    """Route (« /blog/ ») de la page `template`, ou None. Remonte les {% extends %}/{% include %} sur `profondeur` niveaux."""
    racine, template = Path(racine), Path(template)
    routes = toutes_les_routes(racine)
    if not routes:
        return None
    courants, vus = [template], {template}
    for _ in range(profondeur + 1):
        suivants = []
        for t in courants:
            r = _route_de_template(t, racine, routes)
            if r:
                return r[0]
            for parent in _parents(t, racine):
                if parent not in vus:
                    vus.add(parent)
                    suivants.append(parent)
        courants = suivants
        if not courants:
            break
    return None
