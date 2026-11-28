"""Graphe global du projet — Serena
================================================================
Relie les 6 constructeurs (Models, Vues, App_admin, Forme,
Middleware/Celery, Templates) qui, jusqu'ici, analysaient chacun leur
code de façon isolée dans son propre panneau du control panel — cahier
des charges §178/§179 (module Templates), point resté "pas fait" à la
dernière passe.

RÈGLE ABSOLUE (identique à celle de chaque analyseur individuel) :
ce module est 100% LECTURE SEULE. Il ne fait qu'appeler les fonctions
d'analyse déjà exposées par chaque module (`analyze_view_file`,
`build_project_graph` de Templates, `_parse_models_from_file`,
`_parse_forms_from_file`, `analyze_admin_file`, ...) et recoupe leurs
résultats. Il ne réécrit jamais de code — les écritures restent la
responsabilité de chaque dialog (règle §3 du cahier).

Liens construits :
  - Vues → Templates   (nouveau, §178) : chaque `render()`/`template_name`
    détecté par l'analyseur de Vues est résolu vers un fichier réel de
    templates, et croisé avec le graphe interne du module Templates.
  - Templates → Vues   (réciproque de ce qui précède)
  - Models → Forme     (existait déjà en interne à django_forms_dialog.py
    via `_resolve_form_fields`/`model_ref` ; rejoué ici pour que le reste
    de l'appli en profite, + ajout d'une validation qui n'existait pas :
    un champ de form qui ne correspond à aucun champ du modèle).
  - Models → App_admin (nouveau) : un `ModelAdmin`/`admin.site.register`
    qui référence un modèle introuvable dans Models.

Usage typique (control_panel.py) :
    from .project_graph import build_global_graph
    graph = build_global_graph(self.project_root)
    ...
    templates_dialog = DjangoTemplateBuilderDialog(..., project_graph=graph)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .django_view_analyzer import find_view_files, analyze_view_file, ViewSchema
from .django_template_analyzer import (
    build_project_graph as _build_template_graph,
    ProjectTemplateGraph,
    find_template_files,
    _resolve_template,
)
from .django_models_dialog import (
    _find_model_files,
    _parse_models_from_file,
    ModelDef,
)
from .django_forms_dialog import (
    _find_form_files,
    _parse_forms_from_file,
    _resolve_form_fields,
    FormDef,
    FieldSource,
)
from ..async_utils import run_async
from .django_admin_analyzer import (
    find_admin_files,
    analyze_admin_file,
    ModelAdminSchema,
)
from ..i18n import t, tf


@dataclass
class GraphDiagnostic:
    """Une observation issue du recoupement entre deux modules."""
    severity: str        # "error" | "warning" | "info"
    link: str             # "vues->templates" | "models->forme" | "models->admin" | ...
    message: str
    source_file: Path | None = None
    line: int = 0

    def __str__(self) -> str:  # pratique pour affichage direct dans les dialogs
        loc = f"{self.source_file.name}:{self.line}" if self.source_file else "?"
        return f"[{self.severity}] ({self.link}) {loc} — {self.message}"


@dataclass
class GlobalProjectGraph:
    """État recoupé des 6 constructeurs pour un projet donné.

    Un objet unique, construit une fois par control_panel.py et partagé
    (en lecture) avec les dialogs qui veulent afficher des références
    croisées. Il ne se met PAS à jour tout seul : après une sauvegarde
    dans un des 6 modules, control_panel.py doit rappeler
    `build_global_graph()` et redistribuer la nouvelle instance.
    """
    project_root: Path

    views: list[ViewSchema] = field(default_factory=list)
    templates_graph: ProjectTemplateGraph | None = None
    models_index: dict[str, ModelDef] = field(default_factory=dict)
    forms: list[FormDef] = field(default_factory=list)
    admins: list[ModelAdminSchema] = field(default_factory=list)

    # index croisés — clés en str(Path) pour rester hashable/simple à afficher
    views_by_template: dict[str, list[ViewSchema]] = field(default_factory=dict)
    templates_by_view: dict[str, list[str]] = field(default_factory=dict)

    diagnostics: list[GraphDiagnostic] = field(default_factory=list)

    # ── Requêtes pratiques pour les dialogs ────────────────────────────────

    def views_for_template(self, template_path: Path) -> list[ViewSchema]:
        """Toutes les vues qui rendent ce fichier de template."""
        return self.views_by_template.get(str(template_path), [])

    def templates_for_view(self, view: ViewSchema) -> list[str]:
        """Chemins résolus des templates rendus par cette vue."""
        return self.templates_by_view.get(_view_key(view), [])

    def diagnostics_for(self, link: str) -> list[GraphDiagnostic]:
        return [d for d in self.diagnostics if d.link == link]

    def diagnostics_for_file(self, path: Path) -> list[GraphDiagnostic]:
        return [d for d in self.diagnostics if d.source_file == path]


def _view_key(view: ViewSchema) -> str:
    return f"{view.source_file}:{view.name}"


def build_global_graph(project_root: Path) -> GlobalProjectGraph:
    """Construit le graphe complet. Chaque section est isolée dans son
    propre try/except : un module cassé ne doit pas empêcher les cinq
    autres de rester exploitables (même logique défensive que
    `build_project_graph()` du module Templates)."""
    graph = GlobalProjectGraph(project_root=project_root)

    # 1) Templates — le module a déjà son propre graphe interne (§179,
    #    extends/include/CSS). On le réutilise tel quel plutôt que de
    #    reparser les fichiers HTML une deuxième fois.
    try:
        graph.templates_graph = _build_template_graph(project_root)
    except Exception as exc:
        graph.diagnostics.append(GraphDiagnostic(
            "error", "templates", f"graphe interne Templates indisponible : {exc}"))

    # §correctif « templates simples introuvables » : les templates
    # peuvent être n'importe où dans le projet — on résout Vues→Templates
    # parmi TOUS les fichiers HTML détectés (déjà un rglob project-wide),
    # jamais restreint aux dossiers de templates conventionnels de
    # Django. Réutilise la liste déjà scannée par le graphe interne
    # Templates ci-dessus quand il a pu être construit ; sinon un scan
    # direct de secours (le lien Vues→Templates doit rester utilisable
    # même si le graphe interne Templates a échoué).
    all_html_files = (
        list(graph.templates_graph.templates.keys())
        if graph.templates_graph else find_template_files(project_root)
    )
    known_template_paths = (
        set(graph.templates_graph.templates.keys()) if graph.templates_graph else set()
    )

    # 2) Vues
    try:
        for vf in find_view_files(project_root):
            graph.views.extend(analyze_view_file(vf))
    except Exception as exc:
        graph.diagnostics.append(GraphDiagnostic(
            "error", "vues", tf("widgets/project_graph.py:r:164:29", exc)))

    # 3) Lien Vues → Templates (§178, le lien manquant identifié)
    for v in graph.views:
        vkey = _view_key(v)
        for tmpl_name in v.templates:
            resolved = _resolve_template(tmpl_name, all_html_files)
            if resolved is None:
                graph.diagnostics.append(GraphDiagnostic(
                    "error", "vues->templates",
                    tf("widgets/project_graph.py:r:174:20", v.name, tmpl_name),
                    v.source_file, v.line_start,
                ))
                continue
            if resolved not in known_template_paths:
                graph.diagnostics.append(GraphDiagnostic(
                    "warning", "vues->templates",
                    tf("widgets/project_graph.py:r:182:20", tmpl_name),
                    resolved, 0,
                ))
            graph.views_by_template.setdefault(str(resolved), []).append(v)
            graph.templates_by_view.setdefault(vkey, []).append(str(resolved))

    # 4) Templates jamais rendus par une vue détectée — info seulement :
    #    peut être un include, un email, un usage dynamique (get_template()
    #    avec nom construit), donc pas une erreur en soi.
    if graph.templates_graph:
        for tpath in graph.templates_graph.templates:
            if str(tpath) not in graph.views_by_template:
                graph.diagnostics.append(GraphDiagnostic(
                    "info", "vues->templates",
                    t("widgets/project_graph.py:r:196:20"),
                    tpath, 0,
                ))

    # 5) Models
    try:
        for mf in _find_model_files(project_root):
            for m in _parse_models_from_file(mf):
                graph.models_index[m.name] = m
    except Exception as exc:
        graph.diagnostics.append(GraphDiagnostic(
            "error", "models", tf("widgets/project_graph.py:r:208:31", exc)))

    # 6) Lien Models → Forme. La résolution model_ref/champs générés
    #    existait déjà DANS django_forms_dialog.py (isolée à ce module) ;
    #    on la rejoue ici avec le même helper pour que le graphe global la
    #    reflète, et on ajoute la validation qui manquait : un champ de
    #    form qui ne correspond à aucun champ réel du modèle.
    try:
        for ff in _find_form_files(project_root):
            for f in _parse_forms_from_file(ff):
                _resolve_form_fields(f, graph.models_index)
                graph.forms.append(f)

                if not (f.is_model_form and f.meta):
                    continue

                if f.model_ref is None:
                    graph.diagnostics.append(GraphDiagnostic(
                        "error", "models->forme",
                        tf("widgets/project_graph.py:r:227:24", f.name, f.meta.model_name),
                        f.source_file, f.line_start,
                    ))
                    continue

                model_field_names = {mfld.name for mfld in f.model_ref.fields}
                for ffield in f.form_fields:
                    if ffield.source in (FieldSource.CUSTOM, FieldSource.DYNAMIC,
                                          FieldSource.UNKNOWN):
                        continue  # champ volontairement propre au form, pas du modèle
                    if ffield.model_field is None and ffield.name not in model_field_names:
                        graph.diagnostics.append(GraphDiagnostic(
                            "warning", "models->forme",
                            tf("widgets/project_graph.py:r:241:28", ffield.name, f.name, f.model_ref.name),
                            f.source_file, f.line_start,
                        ))

                # `_resolve_form_fields` ne génère un FormFieldDef que pour
                # les noms de Meta.fields qui correspondent à un vrai champ
                # du modèle — un nom cité dans Meta.fields mais absent du
                # modèle est donc silencieusement ignoré et n'apparaît pas
                # dans form.form_fields. On revalide donc aussi la liste
                # brute de Meta.fields elle-même.
                if f.meta:
                    fields_spec = f.meta.fields_spec.strip("'\"")
                    if fields_spec not in ("__all__", ""):
                        try:
                            import ast as _ast_mod
                            named_fields = _ast_mod.literal_eval(f.meta.fields_spec)
                        except Exception:
                            named_fields = None
                        if isinstance(named_fields, list):
                            for fname in named_fields:
                                if fname not in model_field_names:
                                    graph.diagnostics.append(GraphDiagnostic(
                                        "error", "models->forme",
                                        f"Meta.fields de '{f.name}' cite '{fname}', absent "
                                        f"de {f.model_ref.name}",
                                        f.source_file, f.line_start,
                                    ))
    except Exception as exc:
        graph.diagnostics.append(GraphDiagnostic(
            "error", "forme", tf("widgets/project_graph.py:r:271:30", exc)))

    # 7) Lien Models → App_admin (nouveau, même schéma que Forme mais qui
    #    n'existait pas du tout côté Admin).
    #    NB : `a.model` et `a.attributes[...]` sont des rendus AST->source
    #    (ast.unparse), pas des listes Python — plusieurs modèles peuvent
    #    être joints par ", " (ex. @admin.register(Product, Category)), et
    #    chaque attribut liste-like est une chaîne du type "('name', 'sku')".
    try:
        for af in find_admin_files(project_root):
            admins, _inlines = analyze_admin_file(af)
            for a in admins:
                graph.admins.append(a)
                if not a.model:
                    continue
                for model_name in (m.strip() for m in a.model.split(",")):
                    if not model_name:
                        continue
                    # les registrations peuvent référencer "app.Model" ou juste "Model"
                    short_name = model_name.split(".")[-1]
                    model = graph.models_index.get(short_name)
                    if model is None:
                        graph.diagnostics.append(GraphDiagnostic(
                            "warning", "models->admin",
                            tf("widgets/project_graph.py:r:295:28", a.name, model_name),
                            a.source_file, a.line_start,
                        ))
                        continue
                    model_field_names = {mfld.name for mfld in model.fields}
                    for attr_name in ("list_display", "list_filter", "search_fields"):
                        for fname in _extract_string_items(a.attributes.get(attr_name, "")):
                            base = fname.lstrip("-").split("__")[0]  # ordering "-x", lookups "x__y"
                            if base and base not in model_field_names and base not in a.custom_methods:
                                graph.diagnostics.append(GraphDiagnostic(
                                    "info", "models->admin",
                                    tf("widgets/project_graph.py:r:307:36", attr_name, a.name, fname, model.name),
                                    a.source_file, a.line_start,
                                ))
    except Exception as exc:
        graph.diagnostics.append(GraphDiagnostic(
            "error", "admin", tf("widgets/project_graph.py:r:313:30", exc)))

    return graph


def build_global_graph_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `build_global_graph` — la fonction d'analyse
    la plus coûteuse du studio (agrège vues+templates+models+forms+admin sur
    tout le projet). Appelée en synchrone aujourd'hui depuis
    `widgets/control_panel.py` (méthode de cache retournant directement la
    valeur) : la migration de cet appelant vers cette variante nécessite de
    faire dépendre son cache d'un callback plutôt que d'une valeur de retour
    directe — hors du périmètre de cette modification ciblée, fournie ici
    pour que ce futur appelant n'ait pas à réimplémenter le threading."""
    return run_async(lambda: build_global_graph(project_root), on_done=on_done, on_error=on_error)


def _extract_string_items(rendered: str) -> list[str]:
    """Extrait les littéraux ('...'/"...") d'une valeur d'attribut rendue
    par ast.unparse (ex. "('name', 'sku')" -> ['name', 'sku']). Ignore les
    valeurs dynamiques (expressions, appels de fonction, variables)."""
    import re
    if not rendered:
        return []
    return [m.group(1) or m.group(2) for m in re.finditer(r"'([^']*)'|\"([^\"]*)\"", rendered)]
