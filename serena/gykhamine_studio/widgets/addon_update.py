"""addon_update — mise à jour des plugins et des extensions Serena, sur le MÊME processus que la mise à jour de Serena et des projets (module pur, sans GTK).

Rien de nouveau côté comparaison ni écriture : serena_update.analyser(…, projet=True) compare la source au dossier installé (sha256, .py cassé refusé,
éléments absents de la source à trier « Supprimer » / « Omettre ») et serena_update.appliquer() écrit tout ou rien (corbeille, élévation si dossier protégé).
Ce module ajoute seulement : la mémoire de la SOURCE d'un plugin ou d'une extension (fichier caché .serena_source.json dans son dossier, écrit à l'installation),
la récupération de cette source (git ou archive, avec ou sans git ; zip ; dossier ; fichier ; adresse directe) et le repérage du bon dossier dans la source.

Source mémorisée : {"genre": "git"|"zip"|"dossier"|"fichier"|"url", "valeur": adresse ou chemin, "branche": "", "sous": "dossier/dans/la/source"}.
Les données de l'utilisateur (state.json d'une extension) et le fichier de source ne sont jamais proposés à la suppression."""
from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .. import github_source, remote_fetch, serena_update as maj
from ..i18n import t, tf
from . import extension_install, plugin_install

K = "widgets/addon_update.py:"
ORIGINE = ".serena_source.json"
GARDES = (ORIGINE, "state.json")   # jamais proposés à la suppression : source mémorisée et données de l'extension
PLUGIN, EXTENSION = "plugin", "extension"


@dataclass
class Addon:
    kind: str            # PLUGIN | EXTENSION
    ident: str           # nom du dossier
    dossier: Path
    origine: dict | None


@dataclass
class Mise:
    """Une mise à jour préparée : le plan (rien n'est écrit) et la source récupérée, à nettoyer à la fin (nettoyer) même en cas d'abandon."""
    addon: Addon
    plan: maj.Plan
    _nettoyages: list = field(default_factory=list)

    def nettoyer(self) -> None:
        self.plan.nettoyer()
        for f in self._nettoyages:
            f()
        self._nettoyages.clear()


# ── source mémorisée ─────────────────────────────────────────────────────────────────────────────────────────────────────
def ecrire_origine(dossier, genre: str, valeur: str, branche: str = "", sous: str = "") -> None:
    """Mémorise d'où vient le plugin ou l'extension installé dans `dossier` (jamais d'exception : la mémoire est un confort)."""
    try:
        (Path(dossier) / ORIGINE).write_text(json.dumps({"genre": genre, "valeur": valeur, "branche": branche, "sous": sous}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    except OSError:
        pass


def lire_origine(dossier) -> dict | None:
    try:
        o = json.loads((Path(dossier) / ORIGINE).read_text(encoding="utf-8"))
        return o if isinstance(o, dict) and o.get("genre") and o.get("valeur") else None
    except (OSError, ValueError):
        return None


def lister(plugins_dir, extensions_dir) -> list[Addon]:
    """Plugins (dossiers plugin.json) et extensions (dossiers extension.py) installés, avec leur source mémorisée (None si inconnue)."""
    out = []
    pd, ed = Path(plugins_dir), Path(extensions_dir)
    if pd.is_dir():
        for d in sorted(pd.iterdir()):
            if d.is_dir() and not d.name.startswith((".", "_")) and plugin_install.entry_of(d) is not None:
                out.append(Addon(PLUGIN, d.name, d, lire_origine(d)))
    if ed.is_dir():
        for d in sorted(ed.iterdir()):
            if d.is_dir() and not d.name.startswith((".", "_")) and (d / "extension.py").is_file():
                out.append(Addon(EXTENSION, d.name, d, lire_origine(d)))
    return out


# ── récupération de la source ────────────────────────────────────────────────────────────────────────────────────────────
def _candidats(racine: Path, kind: str) -> list[Path]:
    return plugin_install._marked_folders(racine) if kind == PLUGIN else extension_install.find_extensions(racine)


def _depuis_fichier(kind: str, fichier: Path, ident: str, tmp: Path) -> Path:
    """Même dossier que celui créé à l'installation d'un .py seul (plugin_install.install_file / extension_install.install_sources)."""
    d = tmp / ident
    d.mkdir(parents=True)
    if kind == PLUGIN:
        shutil.copy2(fichier, d / fichier.name)
        plugin_install._write_marker(d, fichier.name, fichier.stem)
    else:
        shutil.copy2(fichier, d / "extension.py")
        (d / "extension.json").write_text(json.dumps({"name": fichier.stem, "api": 1}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return d


def _localiser(racine: Path, kind: str, ident: str, sous: str = "") -> Path:
    """Dossier du plugin/de l'extension dans la source : chemin mémorisé, sinon même nom, sinon l'unique candidat."""
    racine = Path(racine)
    if sous:
        p = (racine / sous).resolve()
        if p.is_relative_to(racine.resolve()) and p.is_dir():
            return p
    cands = _candidats(racine, kind)
    noms = [c for c in cands if c.name == ident or extension_install.ident_pour(c.name) == ident]
    if len(noms) == 1:
        return noms[0]
    if len(cands) == 1:
        return cands[0]
    raise LookupError(tf(K + "introuvable", ident))


def _source(addon: Addon, tmp: Path, via_tor: bool, ask: bool) -> Path:
    """Prépare la source mémorisée sous tmp et renvoie le dossier à comparer."""
    o, genre, valeur = addon.origine or {}, (addon.origine or {}).get("genre"), (addon.origine or {}).get("valeur", "")
    sous = o.get("sous", "")
    if genre == "git":
        spec = github_source.parse(valeur)
        spec.ref, spec.subdir = o.get("branche") or spec.ref, sous or spec.subdir
        got = github_source.fetch(spec, tmp, via_tor=via_tor, ask_credentials=ask)
        return _locale_ou_fichier(got.path, addon, tmp, bool(sous))
    if genre in ("zip", "url"):
        zp = Path(valeur)
        if genre == "url":
            nom = valeur.rstrip("/").split("/")[-1].split("?")[0] or "source"
            zp = tmp / nom
            (remote_fetch.download_file_via_torpy if via_tor else remote_fetch.download_file_plain)(valeur, zp)
        if zp.suffix.lower() == ".zip":
            if not zp.is_file():
                raise FileNotFoundError(tf(K + "source_absente", str(zp)))
            return _localiser(remote_fetch.extract_zip_to_temp(zp, tmp, "maj"), addon.kind, addon.ident, sous)
        return _depuis_fichier(addon.kind, zp, addon.ident, tmp)
    if genre in ("dossier", "fichier"):
        p = Path(valeur).expanduser()
        if not p.exists():
            raise FileNotFoundError(tf(K + "source_absente", valeur))
        return _depuis_fichier(addon.kind, p, addon.ident, tmp) if p.is_file() else _localiser(p, addon.kind, addon.ident, sous)
    raise ValueError(t(K + "sans_source"))


def _locale_ou_fichier(chemin: Path, addon: Addon, tmp: Path, deja_sous: bool) -> Path:
    if chemin.is_file():
        return _depuis_fichier(addon.kind, chemin, addon.ident, tmp)
    return chemin if deja_sous else _localiser(chemin, addon.kind, addon.ident, "")


def analyser(addon: Addon, conserves=(), omis=(), via_tor: bool = False, ask_credentials: bool = True) -> Mise:
    """Compare la source mémorisée au dossier installé, sans rien modifier. ValueError (aucune source mémorisée), puis les erreurs ordinaires
    de la mise à jour (source introuvable, .py cassé…). Appeler Mise.nettoyer() quand le plan n'est plus utile."""
    if not addon.origine:
        raise ValueError(t(K + "sans_source"))
    tmp = Path(tempfile.mkdtemp(prefix="serena_maj_addon_"))
    try:
        src = _source(addon, tmp, via_tor, ask_credentials)
        # Mêmes exclusions qu'à l'installation (caches, .git, install.py, pack.py, *.zip, state.json…) : la comparaison ne voit que ce qui a été installé.
        ignore = extension_install.ec._PAS_INSTALLE if addon.kind == EXTENSION else plugin_install._IGNORE
        shutil.copytree(src, tmp / "copie" / addon.ident, ignore=ignore)
        src = tmp / "copie" / addon.ident
        plan = maj.analyser("dossier", str(src), "", addon.dossier, [*GARDES, *conserves], omis, projet=True)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return Mise(addon, plan, [lambda: shutil.rmtree(tmp, ignore_errors=True)])


def appliquer(mise: Mise) -> None:
    """Écrit le plan (serena_update.appliquer) ; la source temporaire est nettoyée dans tous les cas."""
    try:
        maj.appliquer(mise.plan, mise.addon.dossier)
    finally:
        mise.nettoyer()
