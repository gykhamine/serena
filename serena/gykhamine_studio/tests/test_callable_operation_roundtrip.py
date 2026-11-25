"""Tests — callable_operation.py
=============================================================================
§§ 68/70/71/72 du PROMPT MAÎTRE :
  §68 Validation AVANT génération (signature valide, obligatoires présents).
  §70 Tests couvrant Python (module local/stdlib, obligatoires/optionnels),
      commandes (chaque backend), et round-trip.
  §71 Round-trip : code original -> analyse -> visuel -> AUCUNE
      modification -> régénération -> le résultat reste un appel Python
      syntaxiquement valide de la même fonction.
  §72 Construction non comprise -> conservée, jamais supprimée (ici :
      un paramètre sans annotation/valeur par défaut déterminable reste
      "" / required=True, jamais une valeur devinée).

Générique (§74) : aucun nom de package tiers codé en dur — uniquement la
stdlib (garantie présente) et des fixtures locales créées par le test
lui-même (source de vérité 100% contrôlée pour les assertions fines).
"""
from __future__ import annotations

import ast
import shutil
import textwrap
from pathlib import Path

import pytest

from .. import callable_operation as co


# ─────────────────────────────────────────────────────────────────────────
# §21/§68 — Paramètres obligatoires vs optionnels, dérivés de la signature
# réelle uniquement (jamais codés en dur pour une fonction précise).
# ─────────────────────────────────────────────────────────────────────────

def test_required_vs_optional_from_real_stdlib_signature():
    """json.dumps(obj, *, skipkeys=False, ...) — obj est obligatoire,
    tout le reste a un défaut réel. On vérifie la RÈGLE (default vide =>
    required), pas une liste figée de noms de paramètres."""
    ops = co.inspect_python_module("json")
    dumps_ops = [o for o in ops if o.symbol == "dumps"]
    if not dumps_ops:
        pytest.skip("json.dumps introuvable dans dir(json) sur cet interpréteur")
    dumps = dumps_ops[0]
    assert dumps.parameters, "json.dumps doit exposer au moins un paramètre réel"

    required_params = [p for p in dumps.parameters if p.required]
    optional_params = [p for p in dumps.parameters if not p.required]
    assert required_params, "au moins un paramètre obligatoire attendu (obj)"
    assert optional_params, "au moins un paramètre optionnel attendu (kwargs par défaut)"
    for p in required_params:
        assert p.default == ""
    for p in optional_params:
        assert p.default != ""


# ─────────────────────────────────────────────────────────────────────────
# §36/§37/§70 — Génération de code Python réel, prévisible
# ─────────────────────────────────────────────────────────────────────────

def test_generate_call_python_omits_unfilled_optionals():
    op = co.CallableOperation(
        id="test:fn", language=co.LANG_PYTHON, symbol="fn", source_file="test.py",
        parameters=[
            co.OperationParam(name="a", required=True),
            co.OperationParam(name="b", required=False, default="1"),
        ],
    )
    call = op.generate_call({"a": "10"})   # b non renseigné -> optionnel omis
    assert call == "fn(10)"
    assert ast.parse(call)  # §69 : validation syntaxique après génération


def test_generate_call_python_required_placeholder_when_missing():
    """§68 : un obligatoire non fourni ne doit jamais être supprimé — il
    reste visible sous forme de placeholder (son propre nom), signalant
    clairement qu'une vraie valeur manque, plutôt que de générer un
    appel silencieusement invalide ou d'inventer une valeur."""
    op = co.CallableOperation(
        id="test:fn2", language=co.LANG_PYTHON, symbol="fn2", source_file="test.py",
        parameters=[co.OperationParam(name="required_arg", required=True)],
    )
    call = op.generate_call({})
    assert "required_arg" in call
    assert ast.parse(call)


def test_generate_call_python_keyword_only_uses_equals():
    op = co.CallableOperation(
        id="test:fn3", language=co.LANG_PYTHON, symbol="fn3", source_file="test.py",
        parameters=[co.OperationParam(name="timeout", kind="keyword_only", required=False, default="30")],
    )
    call = op.generate_call({"timeout": "5"})
    assert call == "fn3(timeout=5)"
    assert ast.parse(call)


# ─────────────────────────────────────────────────────────────────────────
# §26/§27/§36 — Commandes : chaque backend produit le code Python correct
# ─────────────────────────────────────────────────────────────────────────

def _any_real_command_name() -> str:
    """Choisit dynamiquement une commande réellement présente sur ce
    système, sans jamais en coder le nom en dur (§74/§79)."""
    import os
    for d in os.environ.get("PATH", "").split(os.pathsep):
        p = Path(d)
        if not p.is_dir():
            continue
        for entry in p.iterdir():
            if entry.is_file() and os.access(entry, os.X_OK):
                return entry.name
    pytest.skip("aucune commande exécutable trouvée sur $PATH pour ce test")


def test_generate_call_command_each_backend():
    name = _any_real_command_name()
    op = co.from_command(name, help_text="", options=[("--verbose", "")])

    op.execution_backend = co.BACKEND_OS_SYSTEM
    call_os = op.generate_call({"--verbose": "true"})
    assert call_os.startswith("os.system(")
    assert ast.parse(call_os)

    op.execution_backend = co.BACKEND_SUBPROCESS
    call_sub = op.generate_call({"--verbose": "true"})
    assert call_sub.startswith("subprocess.run(")
    assert ast.parse(call_sub)

    op.execution_backend = co.BACKEND_POPEN
    call_pop = op.generate_call({"--verbose": "true"})
    assert call_pop.startswith("subprocess.Popen(")
    assert ast.parse(call_pop)


def test_command_without_options_value_generates_flag_only():
    name = _any_real_command_name()
    op = co.from_command(name, help_text="", options=[("--flag", "")])
    op.execution_backend = co.BACKEND_SUBPROCESS
    call = op.generate_call({"--flag": "true"})
    assert "--flag" in call
    assert ast.parse(call)


# ─────────────────────────────────────────────────────────────────────────
# §71 — Round-trip complet sur un vrai fichier Python créé par le test
# (source de vérité 100% contrôlée), via logic_module_analyzer existant.
# ─────────────────────────────────────────────────────────────────────────

def test_roundtrip_from_python_function_preserves_real_signature(tmp_path: Path):
    """CODE RÉEL -> analyse (logic_module_analyzer, déjà existant,
    réutilisé tel quel) -> CallableOperation -> generate_call -> le
    résultat doit rester un appel valide de LA MÊME fonction avec LES
    MÊMES paramètres obligatoires — rien inventé, rien perdu (§45)."""
    src = textwrap.dedent('''
        def calculer_total(prix, quantite=1, *, remise=0):
            """Calcule un total avec remise optionnelle."""
            return prix * quantite - remise
    ''')
    f = tmp_path / "exemple.py"
    f.write_text(src)

    from ..widgets.logic_module_analyzer import find_logic_module_files, analyze_logic_module

    files = find_logic_module_files(tmp_path)
    assert f in files, "le fichier de test doit être détecté par le scanner existant"

    schema = analyze_logic_module(f)
    functions = {fn.name: fn for fn in schema.functions}
    assert "calculer_total" in functions

    op = co.from_python_function(functions["calculer_total"], source_file=f)
    assert op.symbol == "calculer_total"
    names_required = {p.name for p in op.parameters if p.required}
    names_optional = {p.name for p in op.parameters if not p.required}
    assert "prix" in names_required
    assert "quantite" in names_optional or "quantite" in names_required
    assert "remise" in names_optional

    call = op.generate_call({"prix": "100", "quantite": "2"})
    assert ast.parse(call)   # §69 : reste un Python valide
    assert "calculer_total(" in call
    assert "100" in call and "2" in call


# ─────────────────────────────────────────────────────────────────────────
# §nouveau — réutiliser une fonction existante comme méthode ou la passer
# comme objet (référence sans appel).
# ─────────────────────────────────────────────────────────────────────────

def test_generate_reference_omits_parentheses():
    op = co.CallableOperation(
        id="test:ref", language=co.LANG_PYTHON, symbol="fn", source_file="test.py",
        module="mymod",
    )
    op.usage_mode = "reference"
    ref = op.generate_call({})
    assert ref == "mymod.fn"
    assert "(" not in ref


def test_bound_object_overrides_qualifier_for_call_and_reference():
    """« comme méthode » : appeler/référencer un symbole réel comme s'il
    appartenait à un objet donné, sans exiger l'import de son module
    d'origine (l'objet est déjà dans la portée courante)."""
    op = co.CallableOperation(
        id="test:bound", language=co.LANG_PYTHON, symbol="fn", source_file="test.py",
        module="mymod", parameters=[co.OperationParam(name="a", required=True)],
    )
    op.bound_object = "mon_objet"
    call = op.generate_call({"a": "1"})
    assert call == "mon_objet.fn(1)"
    assert op.required_imports == []

    op.usage_mode = "reference"
    ref = op.generate_call({})
    assert ref == "mon_objet.fn"


def test_to_method_source_adds_self_and_indents():
    src = "def greet(name, age=1):\n    print(name, age)\n    return name\n"
    op = co.CallableOperation(
        id="test:m", language=co.LANG_PYTHON, symbol="greet", source_file="test.py",
        source_code=src,
    )
    method_src = op.to_method_source()
    assert "def greet(self, name, age=1):" in method_src
    # Réinséré tel quel dans un corps de classe, le résultat doit rester
    # un Python syntaxiquement valide (§69).
    ast.parse("class C:\n" + method_src)


def test_to_method_source_no_duplicate_self():
    src = "def already(self, x):\n    return x\n"
    op = co.CallableOperation(
        id="test:m2", language=co.LANG_PYTHON, symbol="already", source_file="test.py",
        source_code=src,
    )
    method_src = op.to_method_source()
    assert method_src.count("self") == 1
