"""python_environment_analyzer.py — Découverte réelle de l'environnement
Python — Serena
=============================================================================
Répond aux §§ 6/7/8/9/10/11/12/13/48/49/50/51/64 du PROMPT MAÎTRE :

  « Utiliser l'environnement Python réellement sélectionné par
    l'utilisateur. Ne pas supposer /usr/bin/python. »
  « La découverte doit être dynamique. Ne PAS coder de liste en dur. »
  « DIR() en deux niveaux : module sélectionné -> DIR #1, classe
    sélectionnée -> DIR #2, sous-module -> DIR suivant. »
  « Prévoir un registre (operation_id -> module/source/symbole/signature/
    parent/fichier/ligne/backend). »

Ne réanalyse rien depuis zéro :
  - le scan du PROJET réutilise TEL QUEL
    widgets/logic_module_analyzer.find_logic_module_files /
    analyze_logic_module (§4 : ne jamais dupliquer un composant existant) ;
  - l'introspection d'UN module déjà nommé réutilise
    widgets/external_module_inspector.inspect_external_module ;
  - la construction d'objets CallableOperation réutilise
    callable_operation.inspect_python_module / inspect_python_class /
    from_python_function.

Ce fichier ajoute la pièce manquante : l'ARBRE de découverte (quels
modules existent réellement dans CET environnement — projet, stdlib, pip,
extensions natives) et le REGISTRE (§64), qui n'existaient pas encore.

Aucune dépendance GTK — pure logique de données, comme callable_operation.py.
Lecture seule, jamais bloquant : un échec d'import ou d'inspection sur UN
module ne doit jamais interrompre la découverte des autres (§§ 11/77/78).
"""
from __future__ import annotations

from .erreurs import signaler_erreur
import importlib
import importlib.util
import inspect
import pkgutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    from importlib import metadata as _importlib_metadata
except ImportError:  # pragma: no cover — Python < 3.8, non supporté par l'app
    _importlib_metadata = None


# ─────────────────────────────────────────────────────────────────────────
# §6 — Environnement réel (interpréteur, venv/conda/système)
# ─────────────────────────────────────────────────────────────────────────

ENV_KIND_VENV = "venv"
ENV_KIND_CONDA = "conda"
ENV_KIND_SYSTEM = "system"


@dataclass
class PythonEnvironmentInfo:
    """Environnement Python réellement actif — jamais supposé (§6).

    Tous les champs viennent de ``sys`` / variables d'environnement du
    processus courant. Si Serena doit un jour piloter un AUTRE
    interpréteur (sélectionné par l'utilisateur, §48), cette même
    dataclass doit être remplie en interrogeant CET interpréteur (ex. via
    un sous-processus `python -c "import sys,json;..."`), pas en devinant.
    """
    executable: str
    prefix: str
    base_prefix: str
    is_virtual: bool
    kind: str
    sys_path: list = field(default_factory=list)


def detect_environment() -> PythonEnvironmentInfo:
    """Détecte l'environnement du processus courant — §6.

    is_virtual : prefix != base_prefix (méthode standard, fonctionne pour
    venv/virtualenv). kind : « conda » si les marqueurs conda usuels sont
    présents, « venv » si is_virtual, sinon « system ».
    """
    prefix = sys.prefix
    base_prefix = getattr(sys, "base_prefix", prefix)
    is_virtual = prefix != base_prefix

    kind = ENV_KIND_SYSTEM
    if is_virtual:
        kind = ENV_KIND_VENV
    # Marqueurs conda réels — jamais supposés si absents.
    conda_prefix = __import__("os").environ.get("CONDA_PREFIX")
    conda_marker = Path(prefix, "conda-meta").is_dir()
    if conda_prefix or conda_marker:
        kind = ENV_KIND_CONDA

    return PythonEnvironmentInfo(
        executable=sys.executable,
        prefix=prefix,
        base_prefix=base_prefix,
        is_virtual=is_virtual,
        kind=kind,
        sys_path=list(sys.path),
    )


def detect_environment_for_executable(python_executable: str) -> PythonEnvironmentInfo | None:
    """§48 — Environnement d'UN interpréteur choisi par l'utilisateur,
    potentiellement différent du processus GTK courant. Interroge ce
    binaire réel (pas de supposition) ; retourne None si l'appel échoue
    (interpréteur invalide, timeout, …) — §77, jamais d'exception qui
    remonte à l'appelant.
    """
    import subprocess
    import json as _json
    probe = (
        "import sys, json, os; "
        "print(json.dumps({"
        "'executable': sys.executable, 'prefix': sys.prefix, "
        "'base_prefix': getattr(sys, 'base_prefix', sys.prefix), "
        "'sys_path': sys.path, "
        "'conda': bool(os.environ.get('CONDA_PREFIX')) "
        "or os.path.isdir(os.path.join(sys.prefix, 'conda-meta'))"
        "}))"
    )
    try:
        proc = subprocess.run(
            [python_executable, "-c", probe],
            capture_output=True, text=True, timeout=5,
        )
        data = _json.loads(proc.stdout.strip())
    except Exception:
        return None

    is_virtual = data["prefix"] != data["base_prefix"]
    kind = ENV_KIND_CONDA if data.get("conda") else (
        ENV_KIND_VENV if is_virtual else ENV_KIND_SYSTEM
    )
    return PythonEnvironmentInfo(
        executable=data["executable"], prefix=data["prefix"],
        base_prefix=data["base_prefix"], is_virtual=is_virtual, kind=kind,
        sys_path=data.get("sys_path", []),
    )


# ─────────────────────────────────────────────────────────────────────────
# §8 — Bibliothèque standard (découverte dynamique, jamais une liste figée)
# ─────────────────────────────────────────────────────────────────────────

def list_stdlib_module_names(private: bool = False) -> list[str]:
    """Noms de modules stdlib réellement connus de CET interpréteur —
    jamais une liste écrite en dur (§8/§79). ``sys.stdlib_module_names``
    (Python ≥ 3.10) est la source de vérité ; repli sur
    ``sys.builtin_module_names`` + un scan du dossier stdlib réel si
    l'attribut est absent sur une version plus ancienne.
    """
    names = getattr(sys, "stdlib_module_names", None)
    if names:
        return sorted((n for n in names if private or not n.startswith("_")), key=lambda n: (n.startswith("_"), n))

    # Repli §9 : dérivé du dossier réel de la stdlib de CET interpréteur,
    # jamais d'un chemin supposé comme /usr/lib/pythonX.
    discovered: set[str] = set(sys.builtin_module_names)
    stdlib_dir = Path(inspect.getfile(inspect)).parent  # module 'inspect' == cœur stdlib
    try:
        for entry in stdlib_dir.iterdir():
            if entry.name.startswith("_") and not private:
                continue
            if entry.is_dir() and (entry / "__init__.py").exists():
                discovered.add(entry.name)
            elif entry.suffix == ".py":
                discovered.add(entry.stem)
    except OSError:
        signaler_erreur()
    return sorted((n for n in discovered if private or not n.startswith("_")), key=lambda n: (n.startswith("_"), n))


def is_stdlib_module(name: str) -> bool:
    top = name.split(".")[0]
    return top in getattr(sys, "stdlib_module_names", ()) or top in sys.builtin_module_names


# ─────────────────────────────────────────────────────────────────────────
# §10/§49 — Packages installés par pip (découverte dynamique via
# importlib.metadata, jamais une liste figée de bibliothèques connues)
# ─────────────────────────────────────────────────────────────────────────

@dataclass
class PipPackageInfo:
    """Un package réellement installé dans l'environnement — §10/§49."""
    distribution_name: str     # nom de distribution (ex. "Pillow")
    version: str               # réellement lue, jamais supposée
    location: str = ""         # emplacement réel sur disque
    top_level_modules: list = field(default_factory=list)  # noms importables


# Le module « serena » (pont vers Serena) n'est pas installé par pip, mais on sait où il est : il est déclaré ici, à la
# source, pour que la recherche, le manuel et l'explorateur (GTK et web) le trouvent comme tout module installé.
DOSSIER_PONT = str(Path(__file__).resolve().parent / "pont")
if DOSSIER_PONT not in sys.path:
    sys.path.insert(0, DOSSIER_PONT)


def list_pip_packages() -> list[PipPackageInfo]:
    """Énumère les distributions réellement installées — §10.

    N'IMPORTE aucun module ici (§11 : « ne jamais importer aveuglément
    tout site-packages ») ; se contente des métadonnées déjà écrites sur
    disque par pip (installed-files/RECORD/top_level.txt), donc sans
    risque d'exécuter du code tiers.
    """
    if _importlib_metadata is None:
        return []

    packages = [PipPackageInfo(distribution_name="serena", version="", location=DOSSIER_PONT, top_level_modules=["serena"])]
    seen_names = {"serena"}
    for dist in _importlib_metadata.distributions():
        try:
            name = dist.metadata["Name"] or dist.metadata.get("Summary", "") or ""
        except Exception:
            name = ""
        if not name or name in seen_names:
            continue
        seen_names.add(name)

        top_level: list[str] = []
        try:
            raw = dist.read_text("top_level.txt")
            if raw:
                top_level = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        except Exception:
            top_level = []

        location = ""
        try:
            if dist.files:
                # Le fichier METADATA/RECORD lui-même donne un chemin réel
                # d'ancrage, sans supposer de convention site-packages fixe.
                located = dist.locate_file("")
                location = str(located)
        except Exception:
            location = ""

        try:
            version = dist.version or ""
        except Exception:
            version = ""

        packages.append(PipPackageInfo(
            distribution_name=name, version=version,
            location=location, top_level_modules=top_level,
        ))
    return sorted(packages, key=lambda p: p.distribution_name.lower())


# ─────────────────────────────────────────────────────────────────────────
# §12/§13 — Exploration récursive / DIR() à deux niveaux
# ─────────────────────────────────────────────────────────────────────────

@dataclass
class ModuleTreeEntry:
    """Un nœud dans l'arbre package/sous-package/module — §7/§12.

    ``is_package`` détermine si un niveau supplémentaire est explorable
    (sous-module) ; ``has_source`` distingue Python pur / extension
    native (§50), déterminé sans importer le module (via
    importlib.util.find_spec, en lecture seule).
    """
    name: str                  # nom pleinement qualifié, ex. "django.db"
    is_package: bool
    has_source: bool           # False si extension compilée / builtin
    origin: str = ""           # chemin du fichier réel, "builtin" ou ""


def list_submodules(module_name: str, private: bool = False) -> list[ModuleTreeEntry]:
    """DIR #1/#2/#suivant (§12/§13) : sous-modules réellement présents
    d'un package, SANS importer le module lui-même (§11 : prudence à
    l'import). Utilise ``importlib.util.find_spec`` + ``pkgutil`` sur le
    chemin de recherche déjà déclaré par le spec — donc lecture seule.

    Retourne [] si le module est introuvable, n'est pas un package, ou si
    une extension native ne fournit pas de chemin de recherche listable
    (§9 : ne rend pas l'objet inutilisable pour autant — voir
    inspect_module_members ci-dessous pour les membres directs).
    """
    try:
        spec = importlib.util.find_spec(module_name)
    except (ImportError, ValueError, AttributeError):
        return []
    if spec is None or not spec.submodule_search_locations:
        return []

    entries: list[ModuleTreeEntry] = []
    seen: set[str] = set()
    for search_path in spec.submodule_search_locations:
        try:
            for finder, sub_name, is_pkg in pkgutil.iter_modules([search_path]):
                if sub_name in seen or (sub_name.startswith("_") and not private):
                    continue
                seen.add(sub_name)
                full_name = f"{module_name}.{sub_name}"
                sub_spec = None
                try:
                    sub_spec = importlib.util.find_spec(full_name)
                except Exception:
                    sub_spec = None
                origin = getattr(sub_spec, "origin", "") or ""
                has_source = bool(origin) and origin not in ("built-in", "frozen") \
                    and not origin.endswith((".so", ".pyd"))
                entries.append(ModuleTreeEntry(
                    name=full_name, is_package=is_pkg,
                    has_source=has_source, origin=origin or "",
                ))
        except Exception:
            continue
    return sorted(entries, key=lambda e: e.name)


def module_source_available(module_name: str) -> bool:
    """§50/§51 — « source disponible » ou « source non disponible »,
    déterminé sans deviner : extension native (.so/.pyd), builtin, ou
    spec introuvable => False.
    """
    try:
        spec = importlib.util.find_spec(module_name)
    except (ImportError, ValueError, AttributeError):
        return False
    if spec is None:
        return False
    origin = getattr(spec, "origin", None) or ""
    if origin in ("built-in", "frozen", ""):
        return False
    return not origin.endswith((".so", ".pyd"))


def find_stub_file(module_name: str) -> str | None:
    """§51 — Fichier .pyi réellement présent pour un module donné, si
    l'environnement en fournit un (utile quand ``module_source_available``
    est False). Ne confond jamais le stub avec l'implémentation réelle :
    l'appelant doit étiqueter la provenance en conséquence.
    """
    try:
        spec = importlib.util.find_spec(module_name)
    except (ImportError, ValueError, AttributeError):
        return None
    if spec is None or not spec.origin:
        return None
    origin_path = Path(spec.origin)
    stub = origin_path.with_suffix(".pyi")
    if stub.exists():
        return str(stub)
    return None


# ─────────────────────────────────────────────────────────────────────────
# §7 — Modules du PROJET : réutilise find_logic_module_files (§4, aucune
# duplication) et les regroupe en arbre package/sous-package/module.
# ─────────────────────────────────────────────────────────────────────────

@dataclass
class ProjectModuleTree:
    """Arbre package -> sous-package -> [fichiers .py] du projet — §7.
    Construit uniquement à partir de fichiers réellement présents.
    """
    project_root: str
    tree: dict = field(default_factory=dict)   # {package_path: [Path, ...]}
    file_count: int = 0


def build_project_module_tree(project_root: Path) -> ProjectModuleTree:
    """Regroupe les fichiers réellement scannés par
    ``widgets.logic_module_analyzer.find_logic_module_files`` selon leur
    chemin relatif — ne réanalyse pas le contenu ici (ça reste le travail
    de ``analyze_logic_module``, appelé à la demande par l'appelant sur
    UN fichier sélectionné, §12 : analyse progressive/à la demande).
    """
    from .widgets.logic_module_analyzer import find_logic_module_files

    files = find_logic_module_files(project_root)
    tree: dict = {}
    for f in files:
        try:
            rel = f.relative_to(project_root)
        except ValueError:
            rel = f
        package_path = "/".join(rel.parts[:-1]) or "."
        tree.setdefault(package_path, []).append(f)

    return ProjectModuleTree(
        project_root=str(project_root), tree=tree, file_count=len(files),
    )


# ─────────────────────────────────────────────────────────────────────────
# §56 — Arbre unifié pour l'explorateur (Projet / Stdlib / Pip / Natif)
# ─────────────────────────────────────────────────────────────────────────

@dataclass
class PythonExplorerTree:
    """Racine de l'arborescence Python affichée dans l'explorateur —
    §12/§56 : « EXPLORATEUR > Python > Projet/Stdlib/Pip/Extensions
    natives ». Chaque branche est calculée à la demande (§46 : pas de
    rescan systématique de tout le système) — cette fonction ne fait PAS
    d'introspection profonde, seulement le premier niveau de chaque
    branche ; l'exploration continue via list_submodules /
    inspect_python_module / inspect_python_class (dir() progressif).
    """
    environment: PythonEnvironmentInfo
    project: ProjectModuleTree
    stdlib_top_level: list          # list[str]
    pip_packages: list              # list[PipPackageInfo]


def build_python_explorer_tree(project_root: Path | None = None) -> PythonExplorerTree:
    env = detect_environment()
    project = (
        build_project_module_tree(project_root)
        if project_root is not None
        else ProjectModuleTree(project_root="", tree={}, file_count=0)
    )
    return PythonExplorerTree(
        environment=env,
        project=project,
        stdlib_top_level=list_stdlib_module_names(),
        pip_packages=list_pip_packages(),
    )


# ─────────────────────────────────────────────────────────────────────────
# §64 — Registre des opérations
# ─────────────────────────────────────────────────────────────────────────

class OperationRegistry:
    """Registre en mémoire des CallableOperation découvertes — §64.

    Permet de retrouver, à partir d'un ``operation_id`` (celui affiché
    dans un nœud du canevas, §38), l'objet CallableOperation complet et
    donc module/source/symbole/signature/parent/fichier/ligne/backend.

    Volontairement simple (dict) — §2 : pas de mécanisme inventé au-delà
    du besoin réel. Le registre est dérivé, jamais une source de vérité
    indépendante : ``register`` ne fait qu'indexer des objets déjà
    construits par callable_operation.py à partir du code réel.
    """

    def __init__(self, project_root=None) -> None:
        self._by_id: dict = {}
        self._by_module: dict = {}   # module -> list[operation_id]
        # §4 : contexte minimal nécessaire pour rejouer l'analyse d'une
        # opération DU PROJET (fonction/méthode/fichier natif/JS) quand
        # elle n'est pas (ou plus) en mémoire — voir resolve_operation().
        self.project_root = project_root

    def register(self, operation) -> str:
        self._by_id[operation.id] = operation
        if operation.module:
            self._by_module.setdefault(operation.module, []).append(operation.id)
        return operation.id

    def register_many(self, operations) -> list:
        return [self.register(op) for op in operations]

    def get(self, operation_id: str):
        """§4/§64 : le dict en mémoire n'est qu'un CACHE. Si l'id demandé
        n'y est pas (nouvelle fenêtre, nœud rechargé après redémarrage,
        registre jamais peuplé pour cette session…), on retombe sur
        `callable_operation.resolve_operation`, qui reconstruit l'objet en
        relançant le VRAI analyseur (réimport Python, re-scan du fichier
        C/C++/JS, ré-exécution de --help) plutôt que de renvoyer None et
        de laisser le nœud du canevas devenir une étiquette morte."""
        op = self._by_id.get(operation_id)
        if op is not None:
            return op
        from .callable_operation import resolve_operation
        op = resolve_operation(operation_id, project_root=self.project_root)
        if op is not None:
            self.register(op)
        return op

    def all(self) -> list:
        return list(self._by_id.values())

    def by_module(self, module_name: str) -> list:
        return [self._by_id[i] for i in self._by_module.get(module_name, [])]

    def clear(self) -> None:
        self._by_id.clear()
        self._by_module.clear()

    def set_project_root(self, project_root) -> None:
        self.project_root = project_root

    def invalidate_module(self, module_name: str) -> None:
        """§43 — à appeler quand un fichier source change sous les pieds
        du registre : retire les opérations obsolètes de ce module pour
        forcer une réanalyse au prochain accès, plutôt que de servir des
        données périmées.
        """
        for op_id in self._by_module.pop(module_name, []):
            self._by_id.pop(op_id, None)


# ─────────────────────────────────────────────────────────────────────────
# Registre PARTAGÉ du processus (§4/§21/§23)
# ─────────────────────────────────────────────────────────────────────────
#
# Chaque constructeur (Model/Form/View/Logic/Middleware) doit pouvoir
# retrouver une même CallableOperation depuis SON propre canevas local,
# sans dépendre d'avoir ouvert au préalable UniversalBuilderDialog dans
# cette session : ils partagent donc UN registre par processus (pas par
# fenêtre), qui reste malgré tout un simple cache — voir
# OperationRegistry.get() ci-dessus, qui retombe toujours sur
# callable_operation.resolve_operation() en cas d'absence.

_shared_registry: OperationRegistry | None = None


def get_shared_registry(project_root=None) -> OperationRegistry:
    """Renvoie le registre unique du processus, en le créant si besoin et
    en mettant à jour son `project_root` (utile quand l'utilisateur change
    de projet en cours de session)."""
    global _shared_registry
    if _shared_registry is None:
        _shared_registry = OperationRegistry(project_root=project_root)
    elif project_root:
        _shared_registry.set_project_root(project_root)
    return _shared_registry


# ─────────────────────────────────────────────────────────────────────────
# Variantes asynchrones (§4 : mêmes helpers communs — async_utils.run_async
# — que widgets/block_editor_view.py / widgets/file_panel.py)
# ─────────────────────────────────────────────────────────────────────────
#
# Comme callable_operation.py, ce module reste « pure logique de données,
# aucune dépendance GTK » (voir la docstring d'en-tête) : les fonctions
# ci-dessus gardent donc leur signature ET leur comportement synchrones
# inchangés (utilisées telles quelles par tests/test_python_environment_analyzer.py
# et par widgets/control_panel.py / widgets/universal_builder_dialog.py /
# widgets/external_module_inspector.py, hors du périmètre de cette passe).
# Mais certaines sont réellement coûteuses et actuellement appelées depuis
# le thread GTK par ces widgets :
#   - list_pip_packages() lit les métadonnées de CHAQUE distribution
#     installée (peut être des centaines) ;
#   - detect_environment_for_executable() lance un sous-processus Python
#     complet (timeout 5s) ;
#   - build_python_explorer_tree() cumule les deux plus un scan récursif
#     du projet (build_project_module_tree → find_logic_module_files).
# Ces variantes async, prêtes à l'emploi pour tout futur appelant GTK,
# évitent de geler l'interface le temps de ces opérations.


def list_pip_packages_async(on_done=None, on_error=None):
    """Variante asynchrone de list_pip_packages() ci-dessus."""
    from .async_utils import run_async
    return run_async(list_pip_packages, on_done=on_done, on_error=on_error)


def detect_environment_for_executable_async(python_executable: str, on_done=None, on_error=None):
    """Variante asynchrone de detect_environment_for_executable() ci-dessus
    (elle-même lance un sous-processus avec un timeout de 5s)."""
    from .async_utils import run_async

    def _work():
        return detect_environment_for_executable(python_executable)

    return run_async(_work, on_done=on_done, on_error=on_error)


def build_python_explorer_tree_async(project_root: Path | None = None, on_done=None, on_error=None):
    """Variante asynchrone de build_python_explorer_tree() ci-dessus —
    point d'entrée principal de l'explorateur Python (§56), qui cumule le
    scan du projet, la liste stdlib et l'énumération des packages pip."""
    from .async_utils import run_async

    def _work():
        return build_python_explorer_tree(project_root)

    return run_async(_work, on_done=on_done, on_error=on_error)
