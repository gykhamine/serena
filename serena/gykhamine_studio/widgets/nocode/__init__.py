"""Registre universel des éditeurs no-code — §3/§4/§23/§24 du cahier des
charges "évolution no-code universelle" (13/09/2026).

Ne remplace RIEN de l'existant : LogicEditorWidget/logic_ir (Python),
JsEditorWidget/js_ir (JavaScript), NativeEditorWidget/native_ir (C/C++)
et le Constructeur de Templates (HTML/Django/CSS) restent les seuls
moteurs réels. Ce package ne fait que généraliser la résolution
« langage + type de bloc + contexte → éditeur » qui vivait jusqu'ici en
dur dans BlockCard._nocode_eligible/_nocode_family (cascade if/elif),
pour que le bouton 🧬 devienne une capacité générique de BlockCard
plutôt qu'une liste de cas particuliers (§43 : rien à dupliquer, rien à
réécrire).

Bash (shell_ir/ShellEditorWidget) est la 4e famille, à la demande explicite de
l'utilisateur (les §12/§43 qui l'excluaient sont levés) — voir registry.py.
"""
from .context import NoCodeBlockContext
from .registry import NoCodeEditorDescriptor, NoCodeRegistry, nocode_registry

__all__ = [
    "NoCodeBlockContext",
    "NoCodeEditorDescriptor",
    "NoCodeRegistry",
    "nocode_registry",
]
