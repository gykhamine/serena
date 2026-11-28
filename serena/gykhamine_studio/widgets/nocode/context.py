"""§24 du cahier des charges : un objet de contexte unique, pour que le
registre (et demain d'autres constructeurs — Django View/Model/Form/
Admin, Celery, Signals...) n'aille pas chacun chercher séparément
language/block_type/fichier courant/project_root dans BlockCard."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class NoCodeBlockContext:
    """Ce dont un éditeur no-code a besoin pour décider s'il peut éditer
    un bloc réel, et comment. Construit une seule fois par
    BlockCard._nocode_context() à partir de ce que BlockCard sait déjà —
    aucun nouvel accès disque, aucune ré-analyse du projet (§40)."""

    block_type: str
    file_ext: str
    code: str
    block_name: str = ""
    has_current_file: bool = False
    project_root: Optional[str] = None
