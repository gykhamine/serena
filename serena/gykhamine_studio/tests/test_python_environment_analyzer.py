"""Tests — python_environment_analyzer.py
=============================================================================
§§ 70/73/74 du PROMPT MAÎTRE : tests génériques, jamais écrits pour UN
package précis (ex. numpy/django) — doivent réussir avec n'importe quel
environnement Python réellement présent lors de l'exécution.

Lancer avec : pytest tests/test_python_environment_analyzer.py
(depuis la racine du dépôt, avec le paquet installé/sur PYTHONPATH — ces
tests importent le paquet réel, pas de mock de sys/importlib : conforme
au principe « le code réel est la source de vérité », §2).
"""
from __future__ import annotations

import sys
import importlib.util
from pathlib import Path

import pytest

from .. import python_environment_analyzer as pyenv
from .. import callable_operation as co


# ─────────────────────────────────────────────────────────────────────────
# §6 — Environnement réel
# ─────────────────────────────────────────────────────────────────────────

def test_detect_environment_matches_current_process():
    """L'environnement détecté doit être CELUI du processus de test, pas
    un environnement supposé (§6)."""
    env = pyenv.detect_environment()
    assert env.executable == sys.executable
    assert env.prefix == sys.prefix
    assert env.kind in (pyenv.ENV_KIND_VENV, pyenv.ENV_KIND_CONDA, pyenv.ENV_KIND_SYSTEM)
    assert isinstance(env.sys_path, list) and env.sys_path


def test_detect_environment_for_invalid_executable_returns_none():
    """§77 : un interpréteur invalide ne doit jamais lever d'exception —
    juste refléter l'échec (None), jamais planter l'appelant."""
    result = pyenv.detect_environment_for_executable("/no/such/python-binary")
    assert result is None


# ─────────────────────────────────────────────────────────────────────────
# §8 — Stdlib : découverte dynamique, jamais une liste figée
# ─────────────────────────────────────────────────────────────────────────

def test_stdlib_discovery_is_dynamic_not_hardcoded():
    """§79/80 : la fonction ne doit pas retourner une liste statique
    écrite dans CE fichier de test — on vérifie seulement des propriétés
    structurelles (présence de modules connus pour être toujours dans la
    stdlib, absence de doublons, tri)."""
    names = pyenv.list_stdlib_module_names()
    assert len(names) > 50   # une vraie stdlib a des centaines d'entrées
    assert len(names) == len(set(names))       # pas de doublons
    assert names == sorted(names)              # trié
    assert all(not n.startswith("_") for n in names)  # publics uniquement
    # 'sys' et 'os' existent dans TOUTE distribution CPython — vérification
    # de cohérence, pas une liste de modules pris en charge.
    assert "sys" in names or "os" in names


def test_is_stdlib_module_generic():
    top_level_stdlib = pyenv.list_stdlib_module_names()
    assert top_level_stdlib, "aucun module stdlib détecté — environnement invalide"
    assert pyenv.is_stdlib_module(top_level_stdlib[0])
    assert not pyenv.is_stdlib_module("ce_module_nexiste_vraiment_pas_xyz")


# ─────────────────────────────────────────────────────────────────────────
# §10/§49 — Pip : générique, fonctionne avec N'IMPORTE QUEL package présent
# ─────────────────────────────────────────────────────────────────────────

def test_pip_discovery_is_generic():
    """§74 : ne code EN DUR aucun nom de package. Se contente de vérifier
    la forme du résultat, quel que soit l'environnement d'exécution — y
    compris un environnement sans aucun package tiers installé (résultat
    vide alors valide)."""
    packages = pyenv.list_pip_packages()
    assert isinstance(packages, list)
    names_seen = set()
    for pkg in packages:
        assert isinstance(pkg.distribution_name, str) and pkg.distribution_name
        assert isinstance(pkg.version, str)
        assert isinstance(pkg.top_level_modules, list)
        names_seen.add(pkg.distribution_name)
    assert len(names_seen) == len(packages), "distributions dupliquées dans le résultat"


def test_pip_submodule_expansion_roundtrip_on_first_available_package():
    """§74 : prend le PREMIER package pip réellement présent (peu importe
    lequel) et vérifie que le mécanisme d'expansion §12/13 fonctionne
    dessus sans erreur — pas de test lié à un nom de bibliothèque précis."""
    packages = pyenv.list_pip_packages()
    if not packages:
        pytest.skip("aucun package pip installé dans cet environnement de test")

    for pkg in packages:
        for mod_name in (pkg.top_level_modules or [pkg.distribution_name]):
            if not mod_name or mod_name.startswith("_"):
                continue
            # Ne doit jamais lever, même si le module n'est pas réellement
            # importable (nom de distribution != nom de module) — §77.
            subs = pyenv.list_submodules(mod_name)
            assert isinstance(subs, list)
            for s in subs:
                assert s.name.startswith(mod_name + ".")
            return  # un seul échantillon suffit pour ce test générique
    pytest.skip("aucun module importable trouvé parmi les packages listés")


# ─────────────────────────────────────────────────────────────────────────
# §12/§13 — DIR() à deux niveaux, sur un module GARANTI présent (stdlib)
# ─────────────────────────────────────────────────────────────────────────

def test_two_level_dir_on_stdlib_package():
    """'email' est un vrai paquet stdlib avec sous-modules dans toute
    installation CPython standard — utilisé ici comme fixation fiable,
    pas comme liste de fonctionnalités prises en charge (§79)."""
    if importlib.util.find_spec("email") is None:
        pytest.skip("paquet 'email' absent de cet interpréteur (non standard)")
    subs = pyenv.list_submodules("email")
    assert subs, "un paquet stdlib avec sous-modules doit en révéler au moins un"
    assert all(isinstance(s, pyenv.ModuleTreeEntry) for s in subs)
    assert all(s.name.startswith("email.") for s in subs)


def test_module_source_available_never_raises():
    """§77 : ne doit jamais lever, quel que soit le nom fourni."""
    assert pyenv.module_source_available("ce_module_nexiste_vraiment_pas_xyz") is False
    # Un module builtin/frozen doit être signalé comme sans source directe.
    if "sys" in pyenv.list_stdlib_module_names():
        # 'sys' est toujours builtin -> jamais de source .py réelle.
        assert pyenv.module_source_available("sys") is False


# ─────────────────────────────────────────────────────────────────────────
# §64 — Registre
# ─────────────────────────────────────────────────────────────────────────

def test_operation_registry_roundtrip():
    """CODE RÉEL -> ANALYSE -> REGISTRE -> RETROUVÉ (round-trip §71,
    appliqué au registre plutôt qu'au fichier source)."""
    ops = co.inspect_python_module("json")  # 'json' : stdlib garantie
    assert ops, "inspect_python_module doit retourner des opérations réelles pour 'json'"

    registry = pyenv.OperationRegistry()
    ids = registry.register_many(ops)
    assert len(ids) == len(ops)

    first = ops[0]
    fetched = registry.get(first.id)
    assert fetched is first  # même objet, jamais une copie inventée

    by_mod = registry.by_module("json")
    assert first in by_mod

    registry.invalidate_module("json")
    assert registry.get(first.id) is None
    assert registry.by_module("json") == []


def test_registry_unknown_id_returns_none():
    """§77/78 : un id inconnu ne doit jamais lever, juste renvoyer None."""
    registry = pyenv.OperationRegistry()
    assert registry.get("id-qui-nexiste-pas") is None
