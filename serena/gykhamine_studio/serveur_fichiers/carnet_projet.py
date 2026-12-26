"""Notebook de la page relié au projet : API de Serena (canal, pages, journal), enregistrement et ouverture des .ipynb.

Le .ipynb reste à la racine du projet (ou là où il a été ouvert) ; le script, les images et tout ce que les cellules
créent vont dans « notebook_script »."""
from __future__ import annotations

import base64
import json
import os
import re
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


# input() et getpass() d'une cellule : même question que le canal (analyser_invite de pont_saisie), par fichiers
_SAISIE = '''def input(invite=""):
    return _serena_demander(invite)
def _serena_demander(invite, secret=False):
    import json, os, time, runpy
    invite, demande = str(invite), os.environ["SERENA_SAISIE"]
    reponse = os.path.join(os.path.dirname(demande), "reponse.json")
    try:
        genre = runpy.run_path(os.environ["SERENA_ANALYSE"])["analyser_invite"](invite)
    except OSError:
        genre = {"genre": "texte"}
    n = str(time.time_ns())
    print(invite, end="", flush=True)
    with open(demande + ".tmp", "w", encoding="utf-8") as f:
        json.dump({**genre, "n": n, "invite": invite, "secret": secret}, f)
    os.replace(demande + ".tmp", demande)
    try:
        while True:
            try:
                with open(reponse, encoding="utf-8") as f:
                    r = json.load(f)
                if r["n"] == n:
                    break
            except (OSError, ValueError):
                pass
            time.sleep(0.3)
    finally:
        for f in (demande, reponse):
            if os.path.exists(f):
                os.remove(f)
    v = r["valeur"]
    dans_projet = os.path.join(os.environ["SERENA_PROJET"], v)
    if genre["genre"] == "chemin" and v and not os.path.exists(v) and os.path.exists(dans_projet):
        v = dans_projet      # choisi dans l'arbre du projet : relatif à sa racine, pas à notebook_script/
    print("***" if secret else v, flush=True)
    return v
import getpass as _getpass
_getpass.getpass = lambda prompt="Password: ", stream=None, **_: _serena_demander(prompt, True)
'''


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
    fonctions = _serena("canal").FONCTION + "\n" + _SAISIE
    env.update(SERENA_SAISIE=str((retour / "demande.json").resolve()), SERENA_ANALYSE=str(paquet / "pont_saisie" / "sitecustomize.py"))
    code = (f"import os as _os, sys as _sys\n_os.environ.update({env!r})\n_os.chdir({str(travail)!r})\n"
            f"_sys.path[:0] = [p for p in {chemins!r} if p not in _sys.path]\n"
            # le noyau est lancé avec « -f connexion.json » : un script qui lit sys.argv le prendrait pour ses arguments
            f"if 'ipykernel' in _sys.argv[0] and _sys.argv[1:2] == ['-f']:\n    del _sys.argv[1:]\n"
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


def fichiers_cites(racine: str, sorties: list) -> list[str]:
    """Chemins de fichiers du projet écrits dans les retours d'une cellule (relatifs au projet, 20 au plus).
    Hors projet, cachés ou exclus : jamais proposés (dans_projet)."""
    base, travail = Path(racine).resolve(), Path(_dossier(racine)).resolve()
    candidats: dict = {}
    for o in sorties:
        texte = o.get("text") or (o.get("data") or {}).get("text/plain") or ""
        texte = "".join(texte) if isinstance(texte, list) else str(texte)
        for ligne in texte[-20000:].splitlines():
            for c in (*re.findall(r"""['"]([^'"]{1,300})['"]""", ligne), ligne, ligne.partition(": ")[2],
                      *re.findall(r"[^\s'\"<>()\[\]{},;=]+\.\w{1,8}", ligne)):
                c = c.strip().rstrip(".")
                if 0 < len(c) <= 300 and "." in c:
                    candidats[c] = None
    trouves: dict = {}
    for c in list(candidats)[:500]:
        for depart in (travail, base):
            try:
                rel = Path(os.path.normpath(depart / c)).relative_to(base).as_posix()
                if dans_projet(base, rel).is_file():
                    trouves[rel] = None
                    break
            except (OSError, ValueError):
                pass
    return list(trouves)[:20]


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


def convertir(racine: str, d: dict) -> dict:
    """Fichier Python du projet -> .ipynb à côté (rouvert s'il existe), une cellule par bloc : même découpage que le bureau."""
    chemin = dans_projet(Path(racine), str(d["fichier"]))
    af = _serena("actions_fichier")
    if not af.est_python(chemin.name) or not chemin.is_file():
        raise ValueError(str(d["fichier"]))
    existant = dans_projet(Path(racine), Path(str(d["fichier"])).with_suffix(".ipynb").as_posix())
    if existant.is_file():      # déjà enregistré : on le rouvre et on le met à jour, jamais de copie
        return {"fichier": existant.relative_to(Path(racine).resolve()).as_posix(), "existant": True}
    texte = d.get("texte")      # saisie en cours à l'écran, sinon le fichier enregistré
    if not isinstance(texte, str):
        texte = chemin.read_text(encoding="utf-8-sig")
    blocs = _serena("parser").parse_blocks(texte.replace("\r\n", "\n"), str(chemin))
    cible, nombre = af.ecrire_notebook(blocs, chemin)
    rendre_au_proprietaire(str(cible), racine)
    return {"fichier": cible.relative_to(Path(racine).resolve()).as_posix(), "nombre": nombre}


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
