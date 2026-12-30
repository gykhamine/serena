"""« Fichiers du projet » sur la Serena qui tourne (/run/initramfs/live…). Toute écriture passe par le moteur de la mise à jour :
remontage en lecture-écriture, élévation si besoin, tout ou rien, copie dans .gyboard_corbeille avant suppression."""
from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

CLE = "@serena"      # valeur du sélecteur de projet : jamais dans cibles(), réservée à _fichier_projet et /p
RACINE = Path(__file__).resolve().parents[1]
MODELES = "@modeles"      # dossier des modèles d'IA, réservé au propriétaire comme Serena
LECTURE_MAX = 5 * 1024 * 1024      # au-delà, un modèle n'est pas chargé en mémoire pour être affiché


def racine_modeles() -> Path:
    try:
        from ..page_modeles import dossier_modeles
    except ImportError:      # importé hors du paquet (tests)
        from page_modeles import dossier_modeles
    return dossier_modeles()


def ecrire(racine: Path, copier: dict, supprimer=()) -> None:
    """copier = {chemin relatif: octets} ; supprimer = chemins relatifs de fichiers."""
    try:
        from .. import serena_update
    except ImportError:      # importé hors du paquet (tests)
        import serena_update
    plan = serena_update.Plan(temp=Path(tempfile.mkdtemp(prefix="serena_fichier_")), cible=Path(racine))
    try:
        plan.source = plan.temp / "source"
        plan.source.mkdir()
        for rel, donnees in copier.items():
            f = plan.source / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(donnees)
            (plan.modifies if (plan.cible / rel).is_file() else plan.nouveaux)[rel] = hashlib.sha256(donnees).hexdigest()
        plan.supprimes = list(supprimer)
        serena_update._appliquer(plan)
    finally:
        plan.nettoyer()
