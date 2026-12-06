"""callable_operation.py — Abstraction commune à toutes les opérations
appelables — Serena
=============================================================================
Répond au § 3 du PROMPT MAÎTRE CONSTRUCTEUR UNIVERSEL NO-CODE :

  « Créer une abstraction commune CallableOperation capable de représenter :
    fonction Python, méthode Python, fonction C, fonction C++, méthode C++,
    fonction JavaScript, méthode JavaScript, commande système,
    appel HTML/JS exploitable, opération native. »

  « Cette abstraction ne doit PAS remplacer les IR existants.
    Elle doit servir de couche commune AU-DESSUS de :
    logic_ir / native_ir / js_ir / HTML parser / command analyzer. »

Conforme à §§ 2/30/32/35/62 :
- Le code réel est la source de vérité — CallableOperation référence
  toujours source_file + line_start/line_end réels.
- Jamais d'API inventée — chaque instance vient d'un analyseur existant.
- Pas de liste statique — toujours construit par introspection réelle.
- Les commandes système sont des opérations comme les autres (§35).

Conforme à §§ 8/34 (imports automatiques) :
- required_imports liste les noms à importer si l'opération est insérée.

Conforme à §§ 36/37 (code généré prévisible, l'IA n'écrit pas le code) :
- generate_call() produit la syntaxe correcte selon le langage/backend.

Ce fichier ne contient aucune dépendance GTK — pure logique de données.
"""
from __future__ import annotations

import ast
import inspect
import shutil
import subprocess
import importlib
import re
import reprlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


# ── Constantes de langage/source ─────────────────────────────────────────

LANG_PYTHON  = "python"
LANG_C       = "c"
LANG_CPP     = "c++"
LANG_JS      = "javascript"
LANG_HTML    = "html"
LANG_CSS     = "css"
LANG_COMMAND = "command"   # /bin, /usr/bin, …

BACKEND_NONE        = ""
BACKEND_OS_SYSTEM   = "os.system"
BACKEND_SUBPROCESS  = "subprocess.run"
BACKEND_POPEN       = "subprocess.Popen"
# §correctif « dépendance dans le contexte du code C » : insérer une
# commande système depuis l'éditeur C/C++ (widgets/native_editor_widget.py,
# via universal_builder_dialog.open_dependency_picker(target_language="c"))
# ne peut structurellement pas produire os.system()/subprocess.* — ce sont
# des appels Python. system() (<stdlib.h>) est l'équivalent C direct, avec
# exactement la même limite que os.system() (pas d'entrée/sortie
# programmable — hérite le terminal du process), donc traité EXACTEMENT
# comme BACKEND_OS_SYSTEM partout où ce dernier désactive stdin/capture
# (voir universal_builder_dialog.py::_update_io_sensitivity/_collect_io_extra).
BACKEND_C_SYSTEM    = "c.system"
# Éditeur no-code Bash (target_language="sh") : la commande système EST déjà
# une instruction shell — aucune enveloppe os.system()/subprocess/system().
BACKEND_SHELL       = "shell"


def _c_string_literal(s: str) -> str:
    """Échappe `s` en littéral chaîne C ("..."), jamais un repr() Python
    (guillemets simples, échappement différent) — utilisé uniquement par
    _generate_command_call pour BACKEND_C_SYSTEM."""
    escaped = s.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _safe_identifier(name: str) -> str:
    """Nom de variable Python valide et stable dérivé de `name` (nom réel
    de la commande, jamais inventé) — pour nommer sans collision la
    variable qui reçoit la sortie capturée d'une commande (§ résultat
    prévisible, aucun nom généré au hasard)."""
    ident = "".join(c if (c.isalnum() or c == "_") else "_" for c in name)
    if not ident or ident[0].isdigit():
        ident = f"cmd_{ident}"
    return ident or "cmd"


@dataclass
class OperationParam:
    """Un paramètre réel d'une opération (§§ 8/22).

    - ``name``        : libellé réel (Python) ou nom de l'option (commande).
    - ``annotation``  : type Python annoté, type C/C++, ou « » si inconnu.
    - ``default``     : valeur par défaut (chaîne) ou « » si obligatoire.
    - ``kind``        : "positional" | "keyword_only" | "vararg" | "kwarg" |
                        "option" (commande) | "attribute" (HTML).
    - ``required``    : True si le paramètre est obligatoire (pas de défaut).
    - ``description`` : extrait du docstring ou du --help, jamais inventé.
    """
    name: str
    annotation: str = ""
    default: str = ""
    kind: str = "positional"   # positional | keyword_only | vararg | kwarg | option | attribute
    required: bool = True
    description: str = ""


@dataclass
class CallableOperation:
    """Opération appelable unifiée — §§ 3/28/35.

    Chaque champ référence UNIQUEMENT ce qui a été réellement trouvé dans
    le code source, le fichier binaire ou la sortie --help : jamais de
    valeur inventée.  Un champ inconnu reste « » ou [], jamais faux.

    Attributs minimaux garantis :
      id, language, symbol, source_file

    Attributs enrichis par les analyseurs :
      parent, signature, parameters, return_type, documentation,
      source_code, required_imports
    """
    # ── Identification ─────────────────────────────────────────────────
    id: str                          # UUID ou clé stable pour le canevas
    language: str                    # LANG_* ci-dessus
    symbol: str                      # nom de la fonction/méthode/commande/élément
    source_file: str                 # chemin absolu (str) ou "builtin" / "stdlib"

    # ── Hiérarchie ────────────────────────────────────────────────────
    parent: str = ""                 # classe, namespace, module, ou "" si top-level
    module: str = ""                 # module Python, header C/C++, fichier JS, …

    # ── Signature ─────────────────────────────────────────────────────
    signature: str = ""              # texte brut de la signature réelle
    parameters: list = field(default_factory=list)   # list[OperationParam]
    return_type: str = ""            # type de retour réel ou ""

    # ── Documentation ────────────────────────────────────────────────
    documentation: str = ""          # docstring, --help, doxygen, commentaire

    # ── Code source ──────────────────────────────────────────────────
    source_code: str = ""            # texte source complet (jamais truncated)
    line_start: int = 0
    line_end: int = 0

    # ── Exécution ────────────────────────────────────────────────────
    execution_backend: str = BACKEND_NONE  # commandes uniquement (§§ 12/13)

    # ── Imports nécessaires (§34) ─────────────────────────────────────
    required_imports: list = field(default_factory=list)   # list[str] — ex. ["subprocess", "math"]

    # ── Alias / import ciblé (formulaire de l'explorateur, jamais deviné) ──
    # import_alias : nom donné par l'utilisateur via `as` — "" = aucun alias.
    # import_as_symbol : True → importer directement le symbole
    # (`from module import symbol [as alias]`, appel non qualifié) plutôt
    # que le module entier (`import module [as alias]`, appel qualifié) ;
    # ignoré pour une méthode de classe (self.parent non vide), où
    # l'import du module reste nécessaire pour qualifier l'appel.
    import_alias: str = ""
    import_as_symbol: bool = False

    # ── Métadonnées complémentaires ───────────────────────────────────
    extra: dict = field(default_factory=dict)  # clés libres (is_async, is_method, …)

    # ── Réutilisation d'une fonction/méthode déjà existante — §nouveau ──
    # (demande « prendre en compte les fonctions définies dans le code
    # pour les réutiliser comme méthode ou les passer comme objet ») :
    # - usage_mode="reference"  → generate_call ne produit QUE le nom
    #   qualifié du symbole, sans parenthèses ni arguments (§37 : jamais
    #   un second mécanisme de génération, un simple mode de sortie
    #   supplémentaire de la même opération) — pour passer la fonction
    #   en argument/callback à un autre appel plutôt que l'exécuter.
    # - bound_object, s'il est renseigné, remplace le qualifieur
    #   module/classe déduit de l'analyse par le nom RÉEL — tapé par
    #   l'utilisateur, jamais deviné — d'un objet/variable déjà présent
    #   dans le code appelant : la fonction/méthode est alors appelée
    #   (ou référencée) COMME SI elle appartenait à cet objet
    #   (`objet.symbole(...)` / `objet.symbole`), utile pour réutiliser
    #   une fonction existante comme méthode d'une instance sans
    #   dupliquer son code.
    usage_mode: str = "call"         # "call" | "reference"
    bound_object: str = ""           # nom réel d'un objet/variable, ou ""
    assign_to: str = ""              # variable cible (mode reference seulement) : "var = <ref>"

    # ─────────────────────────────────────────────────────────────────
    # Génération de code (§36)
    # ─────────────────────────────────────────────────────────────────

    def generate_call(self, values: dict[str, str]) -> str:
        """Produit l'instruction réelle à partir des valeurs saisies par
        l'utilisateur — jamais de code inventé, seulement la syntaxe
        correcte pour ce langage/backend (§§ 36/37).

        ``values`` : {param.name: valeur_saisie} — les paramètres absents
        sont omis (pour les optionnels) ou remplacés par leur nom en
        placeholder (pour les obligatoires).
        """
        if (self.extra or {}).get("_is_attribute"):
            # Attribut spécial (__doc__, __name__, __dict__…) : une valeur, pas un appel — nom qualifié seul, sans « () ».
            return self._resolve_callable_expr()
        if (self.extra or {}).get("_is_module_node"):
            # §nouveau : une opération « module » sélectionnée directement
            # (sans être explorée plus loin) ne s'appelle pas — elle
            # s'IMPORTE. self.symbol porte le nom complet réel du module
            # ou sous-module (ex. "os.path"), jamais un nom deviné.
            self.required_imports = [self.symbol.split(".")[0]]
            return f"import {self.symbol}"
        if self.usage_mode == "reference" and self.language in (
            LANG_PYTHON, LANG_C, LANG_CPP, LANG_JS,
        ):
            # §nouveau : « passer comme objet » — seuls les langages où une
            # fonction/méthode est une valeur de première classe (Python,
            # JS, pointeur de fonction C/C++) ont un sens ici ; une
            # commande système ou un extrait HTML n'ont pas d'équivalent
            # honnête, donc ce mode reste ignoré pour eux (retombe sur
            # l'appel normal ci-dessous) plutôt que d'inventer une syntaxe.
            ref = self.generate_reference()
            target = (self.assign_to or "").strip()
            return f"{target} = {ref}" if target else ref
        if self.language == LANG_COMMAND:
            return self._generate_command_call(values)
        if self.language in (LANG_PYTHON, LANG_CPP, LANG_C, LANG_JS):
            return self._generate_function_call(values)
        if self.language == LANG_HTML:
            return self._generate_html_snippet(values)
        return f"{self.symbol}()"

    def _resolve_callable_expr(self) -> str:
        """Nom (qualifié ou non) désignant la fonction/méthode ELLE-MÊME,
        sans parenthèses ni arguments — factorisé pour être partagé par
        _generate_function_call (qui y ajoute `(...)`) et generate_reference
        (qui le renvoie tel quel, §nouveau « passer comme objet »). Fixe
        self.required_imports comme effet de bord exactement comme avant
        ce factoring (§34) : le comportement de _generate_function_call
        pour usage_mode="call" est inchangé bit à bit.
        """
        bound = (self.bound_object or "").strip()
        if bound:
            # §nouveau : l'utilisateur a explicitement désigné un objet
            # réel du code appelant sur lequel réutiliser ce symbole comme
            # une méthode (`objet.symbole`) — l'objet est par définition
            # déjà accessible dans la portée courante, donc aucun import
            # du module de définition n'est nécessaire ici.
            self.required_imports = []
            return f"{bound}.{self.symbol}"
        if self.language == LANG_PYTHON and self.module:
            alias = (self.import_alias or "").strip()
            if self.import_as_symbol and not self.parent:
                # from module import symbol [as alias] — appel non qualifié,
                # demandé explicitement (formulaire « Alias »/« importer
                # directement la méthode ») plutôt que déduit.
                name = alias or self.symbol
                self.required_imports = [
                    {"module": self.module, "symbol": self.symbol, "alias": alias or None}
                ]
                return name
            if alias:
                # import module.sous_module as alias — l'alias se lie
                # directement au (sous-)module visé (§ Python : `import a.b
                # as c` lie `c`, contrairement à `import a.b` qui ne lie
                # que `a`), donc le qualifieur devient l'alias seul.
                qualifier = f"{alias}.{self.parent}" if self.parent else alias
                self.required_imports = [
                    {"module": self.module, "symbol": None, "alias": alias}
                ]
                return f"{qualifier}.{self.symbol}"
            # §34 : required_imports pour un symbole résolu via
            # inspect_python_module/inspect_python_class/resolve_operation
            # contient toujours `import <module>` (jamais `from <module>
            # import <symbole>`) — l'appel généré doit donc être qualifié
            # par ce même module (et la classe, si methode), sous peine de
            # produire un appel qui échoue à l'exécution malgré un import
            # correct (bug corrigé : auparavant seul `self.parent` était
            # utilisé, donc `math.sqrt` se générait en `sqrt(25)` nu).
            qualifier = f"{self.module}.{self.parent}" if self.parent else self.module
            return f"{qualifier}.{self.symbol}"
        if self.parent:
            return f"{self.parent}.{self.symbol}"
        return self.symbol

    def generate_reference(self) -> str:
        """§nouveau — « passer comme objet » : produit le nom qualifié de
        la fonction/méthode SEULE (sans appel), pour la passer en argument
        ou l'assigner à une variable (callback), jamais pour l'exécuter.
        Un module (self.extra["_is_module_node"]) n'est jamais une
        référence de fonction — retombe sur son nom réel tel quel."""
        if (self.extra or {}).get("_is_module_node"):
            return self.symbol
        return self._resolve_callable_expr()

    def _generate_function_call(self, values: dict[str, str]) -> str:
        args = []
        for p in self.parameters:
            if p.kind in ("vararg", "kwarg"):
                continue
            val = values.get(p.name, "")
            if not val:
                if not p.required:
                    continue  # optionnel non renseigné → omis
                val = p.name  # placeholder
            if p.kind == "keyword_only" or not p.required:
                args.append(f"{p.name}={val}")
            else:
                args.append(val)
        call = f"{self._resolve_callable_expr()}({', '.join(args)})"
        if self.language == LANG_JS:
            ret = values.get("__result__", "")
            return f"const {ret or 'result'} = {call};" if ret != "__no_assign__" else f"{call};"
        if self.language in (LANG_C, LANG_CPP):
            # §correctif « insertion dans le contexte du code C » : une
            # feuille native_ir (native_editor_widget.py) est une
            # instruction C/C++ complète — terminée par ';' — jamais une
            # simple expression nue comme pour une feuille Python (logic_ir
            # accepte une expression seule en instruction).
            return f"{call};"
        return call

    def to_method_source(self) -> str:
        """§nouveau — « réutiliser comme méthode » (transformer une
        fonction Python libre en méthode d'une classe existante) : adapte
        self.source_code (le texte RÉEL de la fonction, jamais réécrit
        depuis zéro, §32) pour qu'il s'insère directement dans le corps
        d'une classe — ajoute `self` en premier paramètre (si absent) et
        réindente le bloc d'un niveau. Le corps de la fonction lui-même
        n'est jamais modifié au-delà de ces deux transformations
        mécaniques. Ne s'applique qu'à une fonction Python top-level déjà
        analysée (source_code non vide) — sinon renvoie source_code
        inchangé plutôt que d'inventer un résultat.
        """
        if self.language != LANG_PYTHON or not self.source_code:
            return self.source_code
        try:
            tree = ast.parse(self.source_code)
        except SyntaxError:
            return self.source_code
        func_node = next(
            (n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))),
            None,
        )
        if func_node is None:
            return self.source_code

        lines = self.source_code.splitlines()
        already_method = bool(func_node.args.args) and func_node.args.args[0].arg == "self"
        if not already_method:
            def_kw = "async def" if isinstance(func_node, ast.AsyncFunctionDef) else "def"
            header_idx = func_node.lineno - 1
            header = lines[header_idx]
            marker = f"{def_kw} {func_node.name}("
            pos = header.find(marker)
            if pos != -1:
                insert_at = pos + len(marker)
                has_other_params = not header[insert_at:].lstrip().startswith(")")
                prefix = "self, " if has_other_params else "self"
                lines[header_idx] = header[:insert_at] + prefix + header[insert_at:]

        indented = "\n".join(("    " + ln if ln.strip() else ln) for ln in lines)
        return indented

    def _generate_command_call(self, values: dict[str, str]) -> str:
        cmd = [self.symbol]
        for p in self.parameters:
            val = values.get(p.name, "")
            if not val:
                continue
            cmd.append(p.name)  # option (--flag)
            # Une option dont --help n'annonce aucune valeur (annotation vide)
            # est un simple interrupteur : tout texte saisi = « activée », il
            # n'est jamais ajouté comme argument (sinon `-a` + « a » → `-a a`).
            if p.annotation and val.lower() not in ("true", "oui", "yes", "✓"):
                cmd.append(val)
        backend = self.execution_backend or BACKEND_SUBPROCESS
        cmd_repr = repr(cmd)

        # §correctif « capture entrées/sorties + séquence d'interaction » :
        # une commande interactive (qui lit plusieurs fois sur son entrée
        # standard, dans un ordre précis) ne doit JAMAIS recevoir ses
        # entrées au hasard — `stdin_lines`, si fourni via `self.extra`
        # (rempli par l'UI juste avant l'appel à generate_call, jamais
        # deviné ici), est une liste ORDONNÉE de valeurs à envoyer EXACTEMENT
        # dans l'ordre saisi par l'utilisateur, une par ligne, via `input=`
        # — la seule façon déterministe d'alimenter un enchaînement de
        # prompts sans dépendre d'un minutage ou d'une supposition sur le
        # texte des prompts eux-mêmes.
        stdin_lines = (self.extra or {}).get("stdin_lines") or []
        capture_output = bool((self.extra or {}).get("capture_output"))
        stdin_text = ("\n".join(stdin_lines) + "\n") if stdin_lines else ""
        safe_var = _safe_identifier(self.symbol)

        # §34 : l'import réellement nécessaire dépend du backend choisi
        # (os.system → `os`, subprocess.run/Popen → `subprocess`) — une
        # commande est une opération appelable comme une autre (§3),
        # jamais un cas à part, donc son required_imports doit rester
        # exact quel que soit le backend sélectionné dans l'UI, sous
        # peine d'insérer un appel qui échoue à l'exécution (NameError)
        # malgré un import "correct" mais pour le mauvais module.
        if backend == BACKEND_SHELL:
            import shlex
            self.required_imports = []
            return shlex.join(cmd)
        if backend == BACKEND_C_SYSTEM:
            # §correctif « insertion cmd dans le contexte du code C » :
            # équivalent C direct de os.system() ci-dessous — même limite
            # structurelle (ni entrée programmable ni capture de sortie,
            # hérite le terminal du process), donc `stdin_lines`/
            # `capture_output` ignorés ici aussi (l'UI désactive déjà ces
            # contrôles pour ce backend, voir universal_builder_dialog.py).
            # `required_imports` porte ici un nom d'en-tête C (pas un nom
            # de module Python) — consommé par graph_compiler.
            # ensure_includes_in_file, jamais par ensure_imports_in_file.
            self.required_imports = ["stdlib.h"]
            return f"system({_c_string_literal(' '.join(cmd))});"
        if backend == BACKEND_OS_SYSTEM:
            # os.system() ne peut structurellement ni recevoir d'entrée
            # programmatique, ni capturer stdout/stderr (il hérite le
            # terminal du process) — jamais fait semblant que ça marche :
            # `stdin_lines`/`capture_output` sont simplement ignorés pour
            # ce backend (l'UI les désactive déjà quand os.system est
            # sélectionné, voir universal_builder_dialog.py).
            self.required_imports = ["os"]
            return f"os.system({repr(' '.join(cmd))})"

        self.required_imports = ["subprocess"]

        if not stdin_lines and not capture_output:
            # Comportement historique inchangé : aucune entrée à fournir,
            # aucune sortie à capturer → appel « fire-and-forget » simple.
            if backend == BACKEND_POPEN:
                return f"subprocess.Popen({cmd_repr})"
            return f"subprocess.run({cmd_repr})"

        # À partir d'ici, au moins l'entrée ou la sortie est demandée —
        # toujours en une SEULE instruction Python (une feuille de
        # l'éditeur de logique = une seule instruction ast, cf.
        # logic_ir.new_leaf) : text=True dès que input= ou capture_output
        # est utilisé, pour ne jamais mélanger bytes/str dans le code généré.
        if backend == BACKEND_POPEN:
            # Une seule instruction : Popen(...).communicate(...) — jamais
            # deux lignes séparées (une 2ᵉ instruction serait silencieusement
            # perdue par new_leaf, qui ne garde que tree.body[0]).
            popen_kwargs = ["stdin=subprocess.PIPE"]
            if capture_output:
                popen_kwargs += ["stdout=subprocess.PIPE", "stderr=subprocess.PIPE"]
            popen_kwargs.append("text=True")
            call = f"subprocess.Popen({cmd_repr}, {', '.join(popen_kwargs)}).communicate(input={stdin_text!r})"
            if capture_output:
                return f"{safe_var}_stdout, {safe_var}_stderr = {call}"
            return call

        # BACKEND_SUBPROCESS (subprocess.run)
        run_kwargs = []
        if stdin_lines:
            run_kwargs.append(f"input={stdin_text!r}")
        if capture_output:
            run_kwargs.append("capture_output=True")
        run_kwargs.append("text=True")
        call = f"subprocess.run({cmd_repr}, {', '.join(run_kwargs)})"
        if capture_output:
            return f"{safe_var}_result = {call}"
        return call

    def _generate_html_snippet(self, values: dict[str, str]) -> str:
        attrs = []
        for p in self.parameters:
            val = values.get(p.name, "")
            if not val:
                continue
            if val.lower() in ("true", "oui", "yes", "✓"):
                attrs.append(p.name)
            else:
                attrs.append(f'{p.name}="{val}"')
        tag = self.symbol.lower()
        attr_str = (" " + " ".join(attrs)) if attrs else ""
        void_tags = {"input", "br", "hr", "img", "link", "meta", "source", "track", "wbr"}
        if tag in void_tags:
            return f"<{tag}{attr_str}>"
        content = values.get("__content__", "")
        return f"<{tag}{attr_str}>{content}</{tag}>"


# ─────────────────────────────────────────────────────────────────────────
# Constructeurs depuis les schémas existants (§§ 30/49)
# ─────────────────────────────────────────────────────────────────────────

def _uid(prefix: str, name: str, source: str) -> str:
    return f"{prefix}:{name}@{Path(source).name if source else 'unknown'}"


def from_python_function(schema, source_file: Path | None = None) -> CallableOperation:
    """Construit depuis un FunctionSchema (logic_module_analyzer) — §§ 5/30."""
    from .widgets.logic_module_analyzer import FunctionSchema, ParamSchema
    sf = str(source_file or schema.source_file or "")
    params = []
    for p in getattr(schema, "parameters", []):
        kind = getattr(p, "kind", "positional")
        params.append(OperationParam(
            name=p.name,
            annotation=getattr(p, "annotation", ""),
            default=getattr(p, "default", ""),
            kind=kind,
            required=not getattr(p, "default", ""),
            description="",
        ))
    sig_parts = []
    for p in params:
        part = p.name
        if p.annotation:
            part += f": {p.annotation}"
        if p.default:
            part += f" = {p.default}"
        sig_parts.append(part)
    sig = f"{schema.name}({', '.join(sig_parts)})"
    if getattr(schema, "return_annotation", ""):
        sig += f" -> {schema.return_annotation}"

    req_imports: list[str] = []
    mod = getattr(schema, "source_file", None)
    if mod:
        mod_str = str(mod)
        if "/stdlib/" in mod_str or "site-packages" in mod_str:
            req_imports = []

    return CallableOperation(
        id=_uid("py", schema.name, sf),
        language=LANG_PYTHON,
        symbol=schema.name,
        source_file=sf,
        parent=getattr(schema, "class_name", "") or "",
        signature=sig,
        parameters=params,
        return_type=getattr(schema, "return_annotation", ""),
        documentation=getattr(schema, "docstring", ""),
        line_start=getattr(schema, "line_start", 0),
        line_end=getattr(schema, "line_end", 0),
        required_imports=req_imports,
        extra={
            "is_async": getattr(schema, "is_async", False),
            "decorators": getattr(schema, "decorators", []),
            "status": getattr(schema, "status", ""),
        },
    )


def from_native_function(schema, source_file: Path | None = None) -> CallableOperation:
    """Construit depuis un NativeFunctionSchema (native_module_analyzer) — §§ 15/30.
    Utilise params_raw (texte brut entre parenthèses) — jamais sur-interprété (§10).
    """
    sf = str(source_file or getattr(schema, "source_file", "") or "")
    params_raw = getattr(schema, "params_raw", "") or ""
    params = []
    for part in re.split(r",(?![^()<>]*[)>])", params_raw):
        part, _, default = part.partition("=")
        part, default = part.strip(), default.strip()
        if not part or part in ("void", "..."):
            continue
        # Dernier token = nom du paramètre (heuristique C/C++)
        tokens = part.split()
        name = "".join(next(iter(re.findall(r"\(\s*\*\s*(\w+)|(\w+)\W*$", part)), ("",)))  # « (*cb) » = pointeur de fonction
        ctype = (part[:(i := part.rfind(name))] + part[i + len(name):]).strip() if len(tokens) > 1 else ""
        params.append(OperationParam(
            name=name or part,
            annotation=ctype,
            default=default,
            kind="positional",
            required=not default,
        ))
    ret_type = getattr(schema, "return_type", "")

    # Signature réelle (§2/§16) : on privilégie un texte de signature déjà
    # capturé par l'analyseur natif s'il existe (attrs possibles selon la
    # version de native_module_analyzer) — jamais reconstruit au-delà de ce
    # qui est réellement connu (name / return_type / params_raw).
    raw_sig = (
        getattr(schema, "signature", "")
        or getattr(schema, "raw_signature", "")
        or getattr(schema, "signature_text", "")
    )
    if raw_sig:
        sig = raw_sig
    else:
        ret_part = f"{ret_type} " if ret_type else ""
        sig = f"{ret_part}{schema.name}({params_raw})"

    return CallableOperation(
        id=_uid("native", schema.name, sf),
        language=LANG_CPP,
        symbol=schema.name,
        source_file=sf,
        parent=getattr(schema, "class_name", "") or "",
        module=getattr(schema, "namespace", "") or "",
        signature=sig,
        parameters=params,
        return_type=ret_type,
        documentation=getattr(schema, "docstring", ""),
        source_code=getattr(schema, "code", ""),
        line_start=getattr(schema, "line_start", 0),
        line_end=getattr(schema, "line_end", 0),
        extra={},
    )


def from_js_function(schema, source_file: Path | None = None) -> CallableOperation:
    """Construit depuis un JsFunctionSchema (js_module_analyzer) — §§ 19/30."""
    sf = str(source_file or getattr(schema, "source_file", "") or "")
    raw = getattr(schema, "params_raw", "") or ""
    params = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        name, _, default = part.partition("=")
        params.append(OperationParam(
            name=name.strip(),
            default=default.strip(),
            kind="positional",
            required=not default.strip(),
        ))
    kind_label = getattr(schema, "kind", "function")
    sig = f"{'async ' if 'async' in kind_label else ''}{schema.name}({raw})"

    return CallableOperation(
        id=_uid("js", schema.name, sf),
        language=LANG_JS,
        symbol=schema.name,
        source_file=sf,
        signature=sig,
        parameters=params,
        source_code=getattr(schema, "code", ""),
        line_start=getattr(schema, "line_start", 0),
        line_end=getattr(schema, "line_end", 0),
        extra={"kind": kind_label},
    )


def from_command(name: str, help_text: str, options: list[tuple[str, str]]) -> CallableOperation:
    """Construit depuis la sortie réelle de --help (shell_command_analyzer) — §§ 11/13/35."""
    path = shutil.which(name) or name
    params = [
        OperationParam(
            name=opt,
            annotation=val or "",
            kind="option",
            required=False,
            description="",
        )
        for opt, val in options
    ]
    return CallableOperation(
        id=_uid("cmd", name, path),
        language=LANG_COMMAND,
        symbol=name,
        source_file=path,
        signature=f"{name} [OPTIONS]",
        parameters=params,
        documentation=help_text[:3000],
        execution_backend=BACKEND_SUBPROCESS,
        required_imports=["subprocess"],
    )


def from_html_element(tag: str, attrs: dict[str, str],
                      source_file: str = "", line: int = 0) -> CallableOperation:
    """Construit depuis un élément HTML analysé (§§ 21/22)."""
    params = [
        OperationParam(
            name=k,
            default=v,
            kind="attribute",
            required=False,
        )
        for k, v in attrs.items()
    ]
    return CallableOperation(
        id=_uid("html", tag, source_file or "html"),
        language=LANG_HTML,
        symbol=tag.upper(),
        source_file=source_file,
        signature=f"<{tag} {' '.join(f'{k}=\"{v}\"' for k, v in attrs.items())}>",
        parameters=params,
        line_start=line,
        line_end=line,
    )


# ─────────────────────────────────────────────────────────────────────────
# Introspection Python par module réel (§§ 5.1/5.2)
# ─────────────────────────────────────────────────────────────────────────

def _code_params(src_file: str, parent: str = "") -> dict:
    """{nom: paramètres} des méthodes de `parent` (top-level si vide), lus dans
    l'AST du .py RÉEL sur disque — jamais docstring ; {} si pas de source .py."""
    if not str(src_file).endswith(".py"):
        return {}
    from .widgets.logic_module_analyzer import analyze_logic_module
    try:
        schema = analyze_logic_module(Path(src_file))
    except Exception:
        return {}
    scope = next((c.methods for c in schema.classes if c.name == parent), []) if parent else schema.functions
    return {f.name: from_python_function(f).parameters for f in scope}


def _ops_gnome(module_name: str, class_name: str = ""):
    """Bibliothèques GNOME privées (St, Shell, Meta, Clutter…) : lues par introspection dans un sous-processus
    (gjs_support), jamais importées ici. None si le module n'est pas de ce type (le chemin Python habituel suit)."""
    from . import gjs_support
    ns = module_name.removeprefix("gi.repository.")
    if ns == module_name or not gjs_support.est_prive(ns):
        return None
    ops = []
    for nom, val in gjs_support.membres(ns).items():
        if class_name and (nom != class_name or not isinstance(val, dict)):
            continue
        for sym, doc, cls in (((m, d, False) for m, d in val.items()) if class_name
                              else [(nom, val if isinstance(val, str) else "", isinstance(val, dict))]):
            pars, ret = gjs_support.parametres(doc)
            ops.append(CallableOperation(
                id=_uid("py", f"{module_name}.{class_name + '.' if class_name else ''}{sym}", "gnome"),
                language=LANG_PYTHON, symbol=sym, source_file="gnome", module=module_name, parent=class_name,
                signature=doc.split("\n")[0] or f"{sym}(...)", return_type=ret, documentation=doc,
                parameters=[OperationParam(name=n, annotation=ty, default=d or "", kind="positional", required=d is None)
                            for n, ty, d in pars],
                required_imports=["gi"],
                extra={"_is_class_node": True, "_class_module": module_name} if cls else {}))
    return ops


def _est_dunder(name: str) -> bool:
    return len(name) > 4 and name.startswith("__") and name.endswith("__")


def _est_prive(name: str) -> bool:
    """Nom « _privé » à UN SEUL underscore initial (_cache, _lock, _initialized…) : ni dunder, ni nom mangé (__x)."""
    return len(name) > 1 and name[0] == "_" and name[1] != "_"


_REPR_BORNE = reprlib.Repr()      # repr plafonné : une valeur privée peut être un énorme cache/dict
_REPR_BORNE.maxstring = _REPR_BORNE.maxother = 200
_REPR_BORNE.maxlevel, _REPR_BORNE.maxdict, _REPR_BORNE.maxlist = 2, 8, 8


def _attribute_op(module_name: str, name: str, obj, src_file: str, parent: str = "") -> CallableOperation:
    """Opération « attribut » pour un nom spécial (__doc__, __name__, __file__…) ou _privé (_lock, _cache…) NON appelable : proposé et
    explorable comme les autres membres, mais s'écrit sans parenthèses (extra['_is_attribute'])."""
    try:
        valeur = obj if (name == "__doc__" and isinstance(obj, str)) else f"{type(obj).__name__} = {_REPR_BORNE.repr(obj)}"
    except Exception:
        valeur = type(obj).__name__
    return CallableOperation(
        id=_uid("py", f"{module_name}.{parent + '.' if parent else ''}{name}", src_file),
        language=LANG_PYTHON, symbol=name, source_file=src_file, module=module_name, parent=parent,
        signature=name, documentation=(valeur or "")[:600],
        required_imports=[module_name.split(".")[0]], extra={"_is_attribute": True})


def inspect_python_module(module_name: str) -> list[CallableOperation]:
    """Charge un module Python réellement, utilise dir() + inspect.signature()
    — jamais de liste statique (§§ 2/5.1).  Retourne uniquement les symboles
    réellement appelables.
    """
    if (g := _ops_gnome(module_name)) is not None:
        return g
    try:
        mod = importlib.import_module(module_name)
    except Exception:
        return []

    ops: list[CallableOperation] = []
    for name in sorted(dir(mod), key=lambda n: (n.startswith("_"), n)):  # publics d'abord, puis les « _privés »
        dunder = _est_dunder(name)              # __doc__, __name__, __file__… : toujours listés (même None / non appelables)
        try:
            obj = getattr(mod, name, None)
        except Exception:
            continue  # attribut paresseux/déprécié dont l'accès plante : on l'ignore
        if dunder and (obj is None or not callable(obj) or inspect.ismodule(obj)):
            try:
                src_attr = getattr(mod, "__file__", None) or "builtin"
            except Exception:
                src_attr = "builtin"
            ops.append(_attribute_op(module_name, name, obj, str(src_attr)))
            continue
        if _est_prive(name) and not callable(obj) and not inspect.ismodule(obj):   # _variable à un seul underscore (même None)
            try:
                src_attr = getattr(mod, "__file__", None) or "builtin"
            except Exception:
                src_attr = "builtin"
            ops.append(_attribute_op(module_name, name, obj, str(src_attr)))
            continue
        if obj is None:
            continue
        # Tout objet APPELABLE est listé (fonctions Python, builtins, classes, mais aussi
        # ufuncs et fonctions enveloppées comme numpy._ArrayFunctionDispatcher, partial,
        # descripteurs…). Ne jamais restreindre à isfunction/isbuiltin/isclass : cela
        # masquait la majorité de NumPy (ex. numpy.rot90).
        if not callable(obj) or inspect.ismodule(obj):
            continue
        try:
            sig = inspect.signature(obj)
            sig_str = f"{name}{sig}"
        except (ValueError, TypeError):
            sig_str = f"{name}(...)"
            sig = None

        params: list[OperationParam] = []
        if sig:
            for pname, p in sig.parameters.items():
                ann = "" if p.annotation is inspect.Parameter.empty else str(p.annotation)
                default = "" if p.default is inspect.Parameter.empty else repr(p.default)
                kind_map = {
                    inspect.Parameter.POSITIONAL_ONLY: "positional",
                    inspect.Parameter.POSITIONAL_OR_KEYWORD: "positional",
                    inspect.Parameter.KEYWORD_ONLY: "keyword_only",
                    inspect.Parameter.VAR_POSITIONAL: "vararg",
                    inspect.Parameter.VAR_KEYWORD: "kwarg",
                }
                kind = kind_map.get(p.kind, "positional")
                params.append(OperationParam(
                    name=pname, annotation=ann, default=default,
                    kind=kind, required=(default == ""),
                ))

        doc = (inspect.getdoc(obj) or "")[:800]
        try:
            src_file = inspect.getfile(obj)
        except TypeError:
            src_file = "builtin"

        is_class = inspect.isclass(obj)
        ops.append(CallableOperation(
            id=_uid("py", f"{module_name}.{name}", src_file),
            language=LANG_PYTHON,
            symbol=name,
            source_file=src_file,
            module=module_name,
            signature=sig_str,
            parameters=params,
            return_type="",
            documentation=doc,
            required_imports=[module_name.split(".")[0]],
            # §correctif « méthodes de classe » : une classe trouvée dans un
            # module (ex. datetime.datetime, pathlib.Path) n'est pas juste
            # « appelable » (constructeur) — dir(classe) donne accès à ses
            # méthodes réelles (§5.1). Marquée pour permettre le même choix
            # explicite Insérer/Explorer qu'un module.
            extra={"_is_class_node": True, "_class_module": module_name} if is_class else {},
        ))
    return ops


def inspect_python_class(module_name: str, class_name: str) -> list[CallableOperation]:
    """dir(classe) réel — §5.1 : « si une classe est sélectionnée :
    exécuter dir(classe) ; présenter ses membres »."""
    if (g := _ops_gnome(module_name, class_name)) is not None:
        return g
    try:
        mod = importlib.import_module(module_name)
        cls = getattr(mod, class_name)
    except Exception:
        return []

    ops: list[CallableOperation] = []
    try:
        code_params = _code_params(inspect.getfile(cls), class_name)
    except TypeError:
        code_params = {}
    for name in sorted(dir(cls), key=lambda n: (n.startswith("_"), n)):
        dunder = _est_dunder(name)              # __doc__, __dict__, __module__, __repr__, __eq__… : tous listés
        try:
            obj = getattr(cls, name, None)
        except Exception:
            continue
        if dunder and (obj is None or not callable(obj)):
            try:
                src_attr = inspect.getfile(cls)
            except TypeError:
                src_attr = "builtin"
            ops.append(_attribute_op(module_name, name, obj, src_attr, class_name))
            continue
        if _est_prive(name) and not callable(obj):                # _attribut à un seul underscore (même None)
            try:
                src_attr = inspect.getfile(cls)
            except TypeError:
                src_attr = "builtin"
            ops.append(_attribute_op(module_name, name, obj, src_attr, class_name))
            continue
        if obj is None or not callable(obj):
            continue
        try:
            sig = inspect.signature(obj)
            sig_str = f"{name}{sig}"
        except (ValueError, TypeError):
            sig_str = f"{name}(...)"
            sig = None

        params: list[OperationParam] = []
        if sig:
            for pname, p in sig.parameters.items():
                if pname in ("self", "cls"):
                    continue
                ann = "" if p.annotation is inspect.Parameter.empty else str(p.annotation)
                default = "" if p.default is inspect.Parameter.empty else repr(p.default)
                params.append(OperationParam(
                    name=pname, annotation=ann, default=default,
                    kind="positional", required=(default == ""),
                ))

        params = code_params.get(name) or params
        doc = (inspect.getdoc(obj) or "")[:600]
        try:
            src_file = inspect.getfile(cls)
        except TypeError:
            src_file = "builtin"

        ops.append(CallableOperation(
            id=_uid("py", f"{module_name}.{class_name}.{name}", src_file),
            language=LANG_PYTHON,
            symbol=name,
            source_file=src_file,
            module=module_name,
            parent=class_name,
            signature=sig_str,
            parameters=params,
            documentation=doc,
            required_imports=[module_name.split(".")[0]],
        ))
    return ops


# ─────────────────────────────────────────────────────────────────────────
# Variantes asynchrones (§4 : construites sur le même helper commun que
# widgets/block_editor_view.py / widgets/file_panel.py, jamais un mécanisme
# de thread réinventé ici)
# ─────────────────────────────────────────────────────────────────────────
#
# callable_operation.py reste un module de logique pure (aucun widget GTK
# importé ici, voir la docstring d'en-tête) : inspect_python_module() et
# inspect_python_class() ci-dessus gardent donc leur signature ET leur
# comportement synchrone inchangés (utilisés tels quels par
# tests/test_callable_operation_roundtrip.py et
# tests/test_python_environment_analyzer.py). Mais elles importent
# réellement le module demandé (importlib.import_module exécute tout son
# code de niveau module) puis appellent inspect.signature() sur chacun de
# ses symboles — potentiellement lent (gros module, import avec effets de
# bord réseau/disque) et actuellement appelé directement depuis un thread
# GTK par widgets/universal_builder_dialog.py (hors du périmètre de cette
# passe, non modifié ici). Ces variantes async, prêtes à l'emploi pour tout
# futur appelant GTK, évitent de geler l'interface le temps de l'import.


def inspect_python_module_async(module_name: str, on_done=None, on_error=None):
    """Variante asynchrone de inspect_python_module() ci-dessus.
    `on_done(list[CallableOperation])` est rappelé sur le thread GTK
    principal (voir async_utils.run_async)."""
    from .async_utils import run_async

    def _work():
        return inspect_python_module(module_name)

    return run_async(_work, on_done=on_done, on_error=on_error)


def inspect_python_class_async(module_name: str, class_name: str, on_done=None, on_error=None):
    """Variante asynchrone de inspect_python_class() ci-dessus.
    `on_done(list[CallableOperation])` est rappelé sur le thread GTK
    principal (voir async_utils.run_async)."""
    from .async_utils import run_async

    def _work():
        return inspect_python_class(module_name, class_name)

    return run_async(_work, on_done=on_done, on_error=on_error)


# ─────────────────────────────────────────────────────────────────────────
# Résolution — le registre est un CACHE, jamais la source de vérité (§4/§64)
# ─────────────────────────────────────────────────────────────────────────
#
# Problème corrigé ici : jusqu'à présent, `OperationRegistry` n'était
# rempli que pendant la durée de vie d'un `UniversalBuilderDialog` (une
# instance neuve à chaque ouverture, §4 du fichier universal_builder_dialog
# — voir `self._registry = pyenv.OperationRegistry()`). Une opération dont
# seul l'`operation_id` avait été conservé (ex. réouverture d'un dialogue
# après redémarrage de l'application, ou fenêtre différente de celle qui
# a servi à la sélectionner) ne pouvait donc PLUS jamais retrouver sa
# `CallableOperation` : plus aucun paramètre/type/génération de code
# possible pour cette opération — exactement le défaut décrit au §4 de
# la mission.
#
# `resolve_operation` répare cela : l'id d'une opération encode déjà tout
# ce qu'il faut (langage, symbole qualifié, fichier d'origine) pour la
# RECONSTRUIRE à la demande en relançant le même analyseur réel qui l'a
# produite la première fois — jamais une copie mise en cache qui devient
# la seule source de vérité. `OperationRegistry.get()` (voir
# python_environment_analyzer.py) appelle cette fonction en repli
# automatique dès que l'id demandé n'est pas déjà en mémoire.

def _split_operation_id(operation_id: str) -> tuple[str, str, str]:
    """« kind:qualname@basename » -> (kind, qualname, basename)."""
    kind, _, rest = operation_id.partition(":")
    qualname, _, basename = rest.rpartition("@")
    return kind, qualname, basename


def _resolve_py_installed(qualname: str) -> CallableOperation | None:
    """Réimporte réellement un chemin pointé Python (stdlib ou pip) — pas
    de projet impliqué. Réutilise external_module_inspector.resolve_dotted_path
    qui gère déjà n'importe quelle profondeur (module.sous.classe.méthode)."""
    from .widgets.external_module_inspector import resolve_dotted_path

    try:
        obj, root_name, _is_stdlib = resolve_dotted_path(qualname)
    except Exception:
        return None

    parts = qualname.split(".")
    qname_attr = getattr(obj, "__qualname__", "") or ""
    parent = qname_attr.rsplit(".", 1)[0] if "." in qname_attr else ""
    module_name = getattr(obj, "__module__", "") or ".".join(
        parts[:-2] if parent else parts[:-1]
    ) or root_name
    symbol = parts[-1]

    try:
        sig = inspect.signature(obj)
        sig_str = f"{symbol}{sig}"
    except (ValueError, TypeError):
        sig, sig_str = None, f"{symbol}(...)"

    params: list[OperationParam] = []
    if sig:
        for pname, p in sig.parameters.items():
            if pname in ("self", "cls"):
                continue
            ann = "" if p.annotation is inspect.Parameter.empty else str(p.annotation)
            default = "" if p.default is inspect.Parameter.empty else repr(p.default)
            kind_map = {
                inspect.Parameter.POSITIONAL_ONLY: "positional",
                inspect.Parameter.POSITIONAL_OR_KEYWORD: "positional",
                inspect.Parameter.KEYWORD_ONLY: "keyword_only",
                inspect.Parameter.VAR_POSITIONAL: "vararg",
                inspect.Parameter.VAR_KEYWORD: "kwarg",
            }
            params.append(OperationParam(
                name=pname, annotation=ann, default=default,
                kind=kind_map.get(p.kind, "positional"),
                required=(default == ""),
            ))

    try:
        src_file = inspect.getfile(obj)
    except TypeError:
        src_file = "builtin"

    params = _code_params(src_file, parent).get(symbol) or params
    return CallableOperation(
        id=_uid("py", qualname, src_file),
        language=LANG_PYTHON,
        symbol=symbol,
        source_file=src_file,
        module=module_name,
        parent=parent,
        signature=sig_str,
        parameters=params,
        documentation=(inspect.getdoc(obj) or "")[:800],
        required_imports=[root_name],
    )


def _resolve_py_project(qualname: str, basename: str, project_root) -> CallableOperation | None:
    """Repli §10 : fonction/méthode d'un fichier DU PROJET (pas installée).
    `from_python_function` n'encode que le nom nu + le nom de fichier dans
    l'id (§ pas de garantie d'unicité globale au-delà de « ce fichier »),
    donc la résolution doit rebalayer les fichiers du projet portant ce
    nom de fichier — même limite que le registre le faisait déjà en
    mémoire, aucune régression."""
    if not project_root:
        return None
    from .widgets.logic_module_analyzer import find_logic_module_files, analyze_logic_module

    for path in find_logic_module_files(Path(project_root)):
        if path.name != basename:
            continue
        try:
            schema = analyze_logic_module(path)
        except Exception:
            continue
        for fn in schema.functions:
            if fn.name == qualname:
                return from_python_function(fn)
        for cls in schema.classes:
            for meth in cls.methods:
                if meth.name == qualname:
                    return from_python_function(meth)
    return None


def _resolve_native(qualname: str, basename: str, project_root) -> CallableOperation | None:
    if project_root:
        from .widgets.native_module_analyzer import find_native_files, analyze_native_file

        for path in find_native_files(Path(project_root)):
            if path.name != basename:
                continue
            try:
                schema = analyze_native_file(path)
            except Exception:
                continue
            for fn in schema.callables:
                if fn.name == qualname:
                    return from_native_function(fn, schema.path)
    # §correctif « le C pense être la méthode » : une dépendance choisie
    # depuis « C/C++ — /usr/include » (§28/§43) n'est PAS un fichier du
    # projet — s'arrêter ici (comme avant ce correctif) la rendait
    # irrésolvable dès que le nœud n'était plus en mémoire (nouvelle
    # fenêtre, redémarrage, registre pas encore peuplé) : OperationRegistry.
    # get() retombe alors sur du texte brut, une « étiquette morte » sans
    # plus aucun lien vers la vraie fonction/le vrai fichier système.
    # Miroir exact de _resolve_py_installed pour Python (qui, lui,
    # cherche déjà dans les vraies installations système — stdlib/pip —
    # avant de retomber sur le projet) : on relance ici le même
    # analyseur réel (native_module_analyzer.analyze_native_file, AST
    # synthétique via parser.py) mais sur les vraies installations
    # système (/usr/include), jamais un texte reconstruit à la main.
    return _resolve_native_system(qualname, basename)


def _resolve_native_system(qualname: str, basename: str) -> CallableOperation | None:
    """Repli §nouveau — recherche RÉCURSIVE du header système `basename`
    sous /usr/include (même racine que _load_c_system dans
    universal_builder_dialog.py), puis rejoue l'analyse réelle du fichier
    trouvé pour en extraire la fonction `qualname` elle-même — jamais une
    signature ou un nom reconstitués. Premier fichier trouvé qui contient
    réellement la fonction gagne (plusieurs headers peuvent partager un
    même nom de base sous des sous-dossiers différents, ex. `time.h`
    existe à la fois à la racine et dans des sous-répertoires) ; lecture
    seule, jamais bloquant (fichier illisible ou non-C ignoré, §71)."""
    if not basename:
        return None
    include_root = Path("/usr/include")
    if not include_root.is_dir():
        return None
    from .widgets.native_module_analyzer import analyze_native_file

    try:
        candidates = sorted(include_root.rglob(basename))
    except OSError:
        return None
    for path in candidates:
        try:
            if not path.is_file():
                continue
            schema = analyze_native_file(path)
        except Exception:
            continue
        for fn in schema.callables:
            if fn.name == qualname:
                return from_native_function(fn, schema.path)
    return None


def _resolve_js(qualname: str, basename: str, project_root) -> CallableOperation | None:
    if not project_root:
        return None
    from .widgets.js_module_analyzer import find_js_files, analyze_js_file

    for path in find_js_files(Path(project_root)):
        if path.name != basename:
            continue
        try:
            schema = analyze_js_file(path)
        except Exception:
            continue
        for fn in schema.functions:
            if fn.name == qualname:
                return from_js_function(fn, schema.path)
    return None


def _resolve_command(qualname: str) -> CallableOperation | None:
    from .widgets.shell_command_analyzer import analyze_command

    try:
        name, options = analyze_command(qualname)
    except Exception:
        return None
    help_text = ""
    from .widgets.shell_command_analyzer import get_command_doc_text
    help_text = get_command_doc_text(qualname)  # man <cmd> ou help <cmd> (jamais --help)
    return from_command(name, help_text, options)


def resolve_operation(operation_id: str, project_root: "Path | str | None" = None) -> CallableOperation | None:
    """Reconstruit une CallableOperation à partir de son seul `operation_id`
    en relançant l'analyseur réel qui l'a produite — jamais depuis un cache
    qui pourrait être périmé ou absent (§4/§28/§64).

    Retourne None si l'opération n'existe plus / plus introuvable (module
    désinstallé, fichier supprimé, commande absente du PATH…) — c'est à
    l'appelant (UI) d'afficher que la dépendance est devenue invalide,
    jamais d'inventer un remplacement (§39).
    """
    if not operation_id:
        return None
    kind, qualname, basename = _split_operation_id(operation_id)
    if not qualname:
        return None
    try:
        if kind == "py":
            op = _resolve_py_installed(qualname)
            if op is None:
                op = _resolve_py_project(qualname, basename, project_root)
            return op
        if kind == "native":
            return _resolve_native(qualname, basename, project_root)
        if kind == "js":
            return _resolve_js(qualname, basename, project_root)
        if kind == "cmd":
            return _resolve_command(qualname)
        # "html" et sources ad hoc (py_mod:* module-sentinels) : rien à
        # rejouer sans contexte supplémentaire — pas de reconstruction
        # possible uniquement depuis l'id, ce qui est un état honnête
        # (jamais d'objet inventé), pas une erreur cachée.
        return None
    except Exception:
        return None
