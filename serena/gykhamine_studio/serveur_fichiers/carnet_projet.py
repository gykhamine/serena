"""Notebook de la page relié au projet : API de Serena (canal, pages, journal), enregistrement et ouverture des .ipynb.

Le .ipynb reste à la racine du projet (ou là où il a été ouvert) ; le script, les images et tout ce que les cellules
créent vont dans « notebook_script »."""
from __future__ import annotations

import base64
import json
import shutil
import time
from pathlib import Path

from .edition import _serena
from .fichiers import rendre_au_proprietaire
from .projets import dans_projet

DOSSIER = "notebook_script"


def _dossier(racine: str) -> Path:
    d = dans_projet(Path(racine), DOSSIER)
    if not d.is_dir():
        d.mkdir()
        rendre_au_proprietaire(d, racine)
    return d


def preparer(canal, projet: str, racine: str, fichier: str):
    """Ouvre le dossier de retour d'une cellule. Rend (dossier, code à exécuter avant la cellule)."""
    travail = _dossier(racine)
    retour = canal.dossier / str(time.time_ns())
    (retour / "fichiers").mkdir(parents=True)
    env = {"SERENA_CANAL": str((retour / "fichiers").resolve()), "SERENA_PROJET": str(racine),
           "SERENA_ETAPES": str((retour / "etapes.jsonl").resolve())}
    try:
        env.update(canal.env())      # accès à l'API interne ; en cas d'échec la cellule tourne quand même
    except Exception as exc:
        canal.sur_erreur(exc)
    paquet = Path(__file__).resolve().parents[1]
    chemins = [str(paquet / "pont"), str((Path(racine) / fichier).parent), str(racine)]
    fonctions = _serena("canal").FONCTION
    code = (f"import os as _os, sys as _sys\n_os.environ.update({env!r})\n_os.chdir({str(travail)!r})\n"
            f"_sys.path[:0] = [p for p in {chemins!r} if p not in _sys.path]\n"
            f"if '_serena_pret' not in globals():\n    exec({fonctions!r}, globals())\n    _serena_pret = True\n")
    return retour, code


def terminer(canal, retour: Path, projet: str, fichier: str, sorties: list):
    """Si la cellule s'est servie de l'API (fichier, page, étape), elle devient une exécution du canal, avec son journal.
    Sinon ses retours restent dans le notebook et le dossier est retiré. Rend l'identifiant ou None."""
    utile = (retour / "etapes.jsonl").is_file() or any(f.is_file() and not f.name.startswith(".") for f in (retour / "fichiers").iterdir())
    if not utile:
        shutil.rmtree(retour, ignore_errors=True)
        return None
    journal, erreur = [], False
    for o in sorties:
        erreur = erreur or o.get("output_type") == "error"
        texte = o.get("text") or "\n".join(o.get("traceback") or []) or (o.get("data") or {}).get("text/plain", "")
        journal.append("".join(texte))
    (retour / "journal.txt").write_text(_serena("notebook_core").strip_ansi("\n".join(journal)), encoding="utf-8")
    canal._ecrire(retour, {"id": retour.name, "projet": projet, "boite": None, "script": f"{DOSSIER}/{Path(fichier or 'notebook').stem}.py",
                           "etat": "echec" if erreur else "reussi", "code": 1 if erreur else 0,
                           "skill": (retour / "etapes.jsonl").is_file(), "debut": time.strftime("%Y-%m-%d %H:%M:%S")})
    return retour.name


def _notebook(racine: str, fichier: str) -> Path:
    if not fichier.endswith(".ipynb"):
        raise ValueError(fichier)
    return dans_projet(Path(racine), fichier)


def poser_garde(nb: dict, d) -> None:
    """Page de garde saisie dans la page, ramenée aux champs connus de notebook_core.new_cover()."""
    if not isinstance(d, dict):
        return
    nbc = _serena("notebook_core")
    garde = nbc.new_cover()
    for cle, defaut in garde.items():
        if cle == "authors":
            garde[cle] = [{k: str(a.get(k) or "")[:200] for k in ("first", "last", "id")}
                          for a in (d.get(cle) or [])[:50] if isinstance(a, dict)]
        elif isinstance(defaut, bool):
            garde[cle] = bool(d.get(cle, defaut))
        else:
            garde[cle] = str(d.get(cle) or "")[:2_000_000 if cle == "logo" else 500]
    nbc.set_cover(nb, garde)


def ouvrir(racine: str, fichier: str, rendre) -> dict:
    chemin = _notebook(racine, fichier)
    nb = _serena("notebook_core").load_notebook(chemin)
    cellules = [{"type": c.get("cell_type", "code"), "code": c["source"], "sorties": rendre(c.get("outputs") or []),
                 "numero": c.get("execution_count") or 0,
                 "meta": {k: c[k] for k in ("id", "metadata", "attachments") if k in c}} for c in nb["cells"]]
    nbc = _serena("notebook_core")
    garde = nbc.get_cover(nb) if nbc.COVER_KEY in (nb.get("metadata") or {}) else None
    return {"fichier": fichier, "empreinte": str(chemin.stat().st_mtime_ns), "cellules": cellules, "garde": garde}


def sauver(racine: str, d: dict, textes: dict) -> dict:
    nbc = _serena("notebook_core")
    fichier, empreinte = str(d.get("fichier") or "").strip(), str(d.get("empreinte") or "")
    if not fichier:      # nouveau notebook : premier nom libre à la racine
        n, fichier = 1, "notebook.ipynb"
        while (Path(racine) / fichier).exists():
            n += 1
            fichier = f"notebook_{n}.ipynb"
    elif not fichier.endswith(".ipynb"):
        fichier += ".ipynb"
    chemin = _notebook(racine, fichier)
    if chemin.exists():      # jamais par-dessus un fichier non ouvert ici, ou modifié depuis
        if not empreinte:
            raise ValueError(textes["fp_existe"])
        if str(chemin.stat().st_mtime_ns) != empreinte:
            raise ValueError(textes["fp_conflit"])
        nb = nbc.load_notebook(chemin)      # ses métadonnées sont gardées
    else:
        nb = nbc.new_notebook()
    nb["cells"] = []
    travail, stem = _dossier(racine), chemin.stem
    for rang, c in enumerate(d["cellules"][:1000], 1):
        genre = c.get("type") if c.get("type") in ("markdown", "raw") else "code"
        cellule = nbc.new_cell(genre, str(c.get("code", "")))
        cellule.update(c.get("meta") or {})
        if genre == "code":
            cellule["execution_count"] = c.get("numero") or None
            cellule["outputs"] = [{k: v for k, v in o.items() if k != "rendu"} for o in c.get("sorties") or []]
            for i, o in enumerate(cellule["outputs"], 1):
                for mime, ext in (("image/png", "png"), ("image/jpeg", "jpg"), ("image/svg+xml", "svg")):
                    if contenu := (o.get("data") or {}).get(mime):
                        contenu = "".join(contenu)
                        image = travail / f"{stem}_{rang}_{i}.{ext}"
                        image.write_bytes(contenu.encode() if ext == "svg" else base64.b64decode(contenu))
                        rendre_au_proprietaire(image, travail)
        nb["cells"].append(cellule)
    poser_garde(nb, d.get("garde"))
    nbc.save_notebook(nb, chemin)
    rendre_au_proprietaire(chemin, chemin.parent)
    script = travail / f"{stem}.py"
    script.write_text(nbc.export_script(nb), encoding="utf-8")
    rendre_au_proprietaire(script, travail)
    return {"fichier": fichier, "empreinte": str(chemin.stat().st_mtime_ns)}
