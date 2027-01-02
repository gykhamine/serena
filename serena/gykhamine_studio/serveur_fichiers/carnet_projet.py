"""Notebook de la page relié au projet : API de Serena (canal, pages, journal), enregistrement et ouverture des .ipynb.

Le .ipynb reste à la racine du projet (ou là où il a été ouvert) ; le script, les images et tout ce que les cellules
créent vont dans « notebook_script »."""
from __future__ import annotations

import base64
import json
import os
import re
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
    import sys
    return _serena_demander(invite, cadre=sys._getframe(1))
def _serena_demander(invite, secret=False, cadre=None):
    import json, os, time, runpy
    invite, demande = str(invite), os.environ["SERENA_SAISIE"]
    reponse = os.path.join(os.path.dirname(demande), "reponse.json")
    try:
        analyse = runpy.run_path(os.environ["SERENA_ANALYSE"])
        genre = analyse["analyser_invite"](invite)
        if genre["genre"] != "appareil":
            genre = analyse["enveloppe"](cadre) or genre      # int(input()) : champ numérique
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
_getpass.getpass = lambda prompt="Password: ", stream=None, **_: _serena_demander(prompt, True, __import__("sys")._getframe(1))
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
    # ajouts (noyau_projet.py) : venv du projet, lecture depuis la racine, rechargement des modules modifiés
    module = str(Path(__file__).resolve().parent / "noyau_projet.py")
    try:
        python = str(canal.python(racine))
    except Exception as exc:
        canal.sur_erreur(exc)
        python = ""
    code += (f"if '_serena_noyau' not in globals():\n"
             f"    import importlib.util as _iu\n"
             f"    _spec = _iu.spec_from_file_location('_serena_noyau_projet', {module!r})\n"
             f"    _serena_noyau = _iu.module_from_spec(_spec)\n"
             f"    _spec.loader.exec_module(_serena_noyau)\n"
             f"    _serena_noyau.ouvrir(globals())\n"
             f"_serena_noyau.chemins[:] = {chemins!r}\n"
             f"_serena_noyau.venv({python!r})\n"
             f"_serena_noyau.recharger(globals())\n")
    return retour, code


# après la cellule : retient la version chargée des modules du projet qu'elle a importés
APRES_CELLULE = "if '_serena_noyau' in globals():\n    _serena_noyau.noter()\n    _serena_noyau.retirer()\n"


def copies_natives(code: str) -> str:
    """À exécuter juste avant la cellule : copies lisibles par les bibliothèques natives (noyau_projet.poser)."""
    return f"if '_serena_noyau' in globals():\n    _serena_noyau.poser({code!r})\n"


def ouvrir_suivi(canal, retour: Path, projet: str, fichier: str, racine: str, pid, relancer) -> dict:
    """La cellule devient tout de suite une exécution du canal : journal en direct, pause, arrêt, « Relancer »."""
    script = (fichier if _serena("actions_fichier").est_python(fichier or "")
              else script_lie(str(Path(racine)), fichier or "") or f"{DOSSIER}/{Path(fichier or 'notebook').stem}.py")
    etat = {"id": retour.name, "projet": projet, "boite": None, "script": script, "etat": "cours", "code": None,
            "skill": True, "notebook": True, "debut": time.strftime("%Y-%m-%d %H:%M:%S")}
    canal.ouvrir_execution(retour, etat, racine, pid, relancer)
    return etat


def terminer(canal, retour: Path, etat: dict, sorties: list, arrete: bool = False):
    """Journal complet et état final. Rend l'identifiant, ou None si l'exécution a été supprimée du canal."""
    journal, erreur = [], False
    for o in sorties:
        erreur = erreur or o.get("output_type") == "error"
        texte = o.get("text") or "\n".join(o.get("traceback") or []) or (o.get("data") or {}).get("text/plain", "")
        journal.append("".join(texte).rstrip("\n"))
    final = {**etat, "etat": "arrete" if arrete else "echec" if erreur else "reussi", "code": 1 if erreur or arrete else 0,
             "skill": (retour / "etapes.jsonl").is_file()}
    texte = _serena("notebook_core").strip_ansi("\n".join(journal))
    return retour.name if canal.fermer_execution(retour, final, texte) else None


def fichiers_cites(racine: str, sorties: list) -> list[str]:
    """Chemins de fichiers du projet écrits dans les retours d'une cellule (relatifs au projet).
    Hors projet, cachés ou exclus : jamais proposés (dans_projet)."""
    base, travail = Path(racine).resolve(), Path(_dossier(racine)).resolve()
    candidats: dict = {}
    for o in sorties:
        texte = o.get("text") or (o.get("data") or {}).get("text/plain") or ""
        texte = "".join(texte) if isinstance(texte, list) else str(texte)
        for ligne in texte.splitlines():
            # découpage en mots : reste rapide même sur une très longue ligne
            for c in (*re.findall(r"""['"]([^'"]+)['"]""", ligne), ligne, ligne.partition(": ")[2],
                      *re.split(r"[\s'\"<>()\[\]{},;=]+", ligne)):
                c = c.strip().rstrip(".")
                if "." in c:
                    candidats[c] = None
    trouves: dict = {}
    for c in candidats:
        for depart in (travail, base):
            try:
                rel = Path(os.path.normpath(depart / c)).relative_to(base).as_posix()
                if dans_projet(base, rel).is_file():
                    trouves[rel] = None
                    break
            except (OSError, ValueError):
                pass
    return list(trouves)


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
            garde[cle] = [{k: str(a.get(k) or "") for k in ("first", "last", "id")}
                          for a in (d.get(cle) or []) if isinstance(a, dict)]
        elif isinstance(defaut, bool):
            garde[cle] = bool(d.get(cle, defaut))
        else:
            garde[cle] = str(d.get(cle) or "")
    nbc.set_cover(nb, garde)


# ── notebook ouvert depuis un script : le script lui-même est enregistré, aucun autre fichier n'est créé ──────────────
_BASH = "%%bash\n"           # une cellule « Commande » est, dans le .ipynb, une cellule de code %%bash (lisible par Jupyter)


def cellule_nb(nbc, c: dict) -> dict:
    """Cellule de la page -> cellule nbformat."""
    genre = c.get("type") if c.get("type") in ("markdown", "raw") else "code"
    source = str(c.get("code", ""))
    return nbc.new_cell(genre, _BASH + source if c.get("type") == "commande" else source)


def cellule_page(c: dict) -> tuple[str, str]:
    """(type, source) d'une cellule nbformat, tels que la page les montre."""
    genre, source = c.get("cell_type", "code"), c["source"]
    if genre == "code" and source.startswith(_BASH):
        return "commande", source[len(_BASH):]
    return genre, source


_APRES = "serena_apres"      # métadonnée : espacement qui suit le bloc


def _script(racine: str, fichier: str) -> Path:
    chemin = dans_projet(Path(racine), fichier)
    if not _serena("actions_fichier").est_python(chemin.name):
        raise ValueError(fichier)
    return chemin


def cellules_du_script(texte: str, chemin) -> list[tuple[str, str]]:
    """(source, fin) par bloc : les couples mis bout à bout redonnent exactement `texte` (garantie de parse_blocks)."""
    cellules, avant = [], ""
    for bloc in _serena("parser").parse_blocks(texte, str(chemin)):
        code = avant + bloc.get("code", "")
        source = code.rstrip()
        if source:
            cellules.append((source, code[len(source):]))
            avant = ""
        elif cellules:          # lignes vides seules : elles restent à la suite de la cellule précédente
            cellules[-1] = (cellules[-1][0], cellules[-1][1] + code)
        else:
            avant = code
    return cellules


def script_des_cellules(cellules: list) -> str:
    """Contenu du script : le code, et le Markdown en docstrings (à leur origine si elle est connue, sinon à la racine).
    Commandes et cellules retirées ignorées."""
    elements = []
    for c in cellules:
        genre = "code" if c.get("type") in (None, "code") else c.get("type")
        meta = (c.get("meta") or {}).get("metadata") or {}
        if genre in ("code", "markdown") and "remove_cell" not in (meta.get("tags") or []):
            elements.append((genre, str(c.get("code", "")), meta))
    return _serena("docstrings_cellules").script(elements)


def _ouvrir_script(racine: str, fichier: str, texte) -> dict:
    chemin = _script(racine, fichier)
    empreinte = str(chemin.stat().st_mtime_ns)
    if not isinstance(texte, str):      # saisie en cours à l'écran, sinon le fichier enregistré
        texte = chemin.read_bytes().decode("utf-8-sig")
    cellules = []
    ds = _serena("docstrings_cellules")

    def poser(genre, code, meta):
        cellules.append({"type": genre, "code": code, "sorties": [], "numero": 0, "meta": {"metadata": meta}})

    for source, fin in cellules_du_script(texte.replace("\r\n", "\n"), chemin):
        parts = ds.extraire(source)
        if not parts:
            poser("code", source, {_APRES: fin})
        for i, (genre, code, extra) in enumerate(parts):
            if i == len(parts) - 1:      # le dernier morceau porte l'espacement qui suivait le bloc
                if genre == "code":
                    extra = fin
                else:
                    extra = dict(extra, apres=fin)
            poser(genre, code, {_APRES: extra} if genre == "code" else {ds.CLE: extra})
    return {"fichier": fichier, "empreinte": empreinte, "cellules": cellules, "garde": None}


def _sauver_script(racine: str, fichier: str, empreinte: str, cellules: list, textes: dict) -> dict:
    chemin = _script(racine, fichier)
    if not chemin.is_file():
        raise ValueError(textes["fp_conflit"])
    if not empreinte:
        raise ValueError(textes["fp_existe"])
    if str(chemin.stat().st_mtime_ns) != empreinte:
        raise ValueError(textes["fp_conflit"])
    texte = script_des_cellules(cellules)
    if not texte:       # jamais un script vidé par un notebook vide
        raise ValueError(textes["fp_conflit"])
    _ecrire_texte(chemin, texte)
    return {"fichier": fichier, "empreinte": str(chemin.stat().st_mtime_ns)}


def _ecrire_texte(chemin: Path, texte: str) -> None:
    ancien = chemin.read_bytes() if chemin.exists() else b""      # BOM et fins de ligne Windows du fichier gardés
    if b"\r\n" in ancien:
        texte = texte.replace("\n", "\r\n")
    nouveau = texte.encode("utf-8-sig" if ancien.startswith(b"\xef\xbb\xbf") else "utf-8")
    if nouveau != ancien:
        chemin.write_bytes(nouveau)


# ── notebook .ipynb lié à un script du projet, dont le chemin est choisi la première fois ──────────────────────────────
_LIEN = "serena_script"      # métadonnée du notebook


def _lie(racine: str, nb: dict) -> tuple[str, str]:
    """(chemin du script lié, empreinte de sa version présente) ; vides sans lien, empreinte vide s'il a disparu."""
    lien = str((nb.get("metadata") or {}).get(_LIEN) or "")
    try:
        chemin = _script(racine, lien)
        return lien, str(chemin.stat().st_mtime_ns) if chemin.is_file() else ""
    except (OSError, ValueError):
        return "", ""


def script_lie(racine: str, fichier: str) -> str:
    try:
        return _lie(racine, _serena("notebook_core").load_notebook(_notebook(racine, fichier)))[0]
    except (OSError, ValueError):
        return ""


def ecrire_script(racine: str, d: dict, textes: dict) -> dict:
    """Met à jour le script choisi avec les cellules de la page. Le notebook ne reçoit que le lien, jamais les cellules."""
    cible = str(d.get("cible") or "").strip().lstrip("/")
    if not cible:
        raise ValueError(textes["fp_refuse"])
    if not _serena("actions_fichier").est_python(cible):
        cible += ".py"
    chemin = _script(racine, cible)
    base = Path(racine).resolve()
    cible = chemin.relative_to(base).as_posix()
    if chemin.exists() and not d.get("remplacer"):      # jamais par-dessus sans accord un fichier inconnu ou modifié
        if not d.get("empreinte_script"):
            raise ValueError(textes["fp_existe"])
        if str(chemin.stat().st_mtime_ns) != d["empreinte_script"]:
            raise ValueError(textes["fp_conflit"])
    texte = script_des_cellules(d["cellules"])
    if not texte:
        raise ValueError(textes["fp_vide"])
    nouveaux = [p for p in (chemin, *chemin.parents) if p != base and base in p.parents and not p.exists()]
    chemin.parent.mkdir(parents=True, exist_ok=True)
    _ecrire_texte(chemin, texte)
    for p in nouveaux:
        rendre_au_proprietaire(p, racine)
    res = {"script": cible, "empreinte_script": str(chemin.stat().st_mtime_ns)}
    fichier, empreinte = str(d.get("fichier") or ""), str(d.get("empreinte") or "")
    if fichier:
        fichier += "" if fichier.endswith(".ipynb") else ".ipynb"
        notebook = _notebook(racine, fichier)
        # seulement le notebook que la page a ouvert, et non modifié depuis
        if notebook.is_file() and str(notebook.stat().st_mtime_ns) == empreinte:
            nbc = _serena("notebook_core")
            nb = nbc.load_notebook(notebook)
            if nb["metadata"].get(_LIEN) != cible:
                nb["metadata"][_LIEN] = cible
                nbc.save_notebook(nb, notebook)
                rendre_au_proprietaire(notebook, notebook.parent)
            res["empreinte"] = str(notebook.stat().st_mtime_ns)
    return res


def ouvrir(racine: str, fichier: str, rendre, texte=None) -> dict:
    if _serena("actions_fichier").est_python(fichier):
        return _ouvrir_script(racine, fichier, texte)
    chemin = _notebook(racine, fichier)
    nb = _serena("docstrings_cellules").decouper_notebook(_serena("notebook_core").load_notebook(chemin))
    cellules = [{"type": cellule_page(c)[0], "code": cellule_page(c)[1], "sorties": rendre(c.get("outputs") or []),
                 "numero": c.get("execution_count") or 0,
                 "meta": {k: c[k] for k in ("id", "metadata", "attachments") if k in c}} for c in nb["cells"]]
    nbc = _serena("notebook_core")
    garde = nbc.get_cover(nb) if nbc.COVER_KEY in (nb.get("metadata") or {}) else None
    lien, empreinte_script = _lie(racine, nb)
    return {"fichier": fichier, "empreinte": str(chemin.stat().st_mtime_ns), "cellules": cellules, "garde": garde,
            "script": lien, "empreinte_script": empreinte_script}


def convertir(racine: str, d: dict) -> dict:
    """Script Python du projet ouvert en notebook : rien n'est créé, c'est lui qui sera enregistré."""
    fichier = str(d["fichier"])
    if not _script(racine, fichier).is_file():
        raise ValueError(fichier)
    return {"fichier": fichier, "existant": True}


def sauver(racine: str, d: dict, textes: dict) -> dict:
    nbc = _serena("notebook_core")
    fichier, empreinte = str(d.get("fichier") or "").strip(), str(d.get("empreinte") or "")
    if _serena("actions_fichier").est_python(fichier):
        return _sauver_script(racine, fichier, empreinte, d["cellules"], textes)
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
    for rang, c in enumerate(d["cellules"], 1):
        cellule = cellule_nb(nbc, c)
        genre = cellule["cell_type"]
        cellule.update(c.get("meta") or {})
        if genre == "code":
            cellule["execution_count"] = c.get("numero") or None
            cellule["outputs"] = [{k: v for k, v in o.items() if k not in ("rendu", "affiche")} for o in c.get("sorties") or []]
            for i, o in enumerate(cellule["outputs"], 1):
                for mime, ext in (("image/png", "png"), ("image/jpeg", "jpg"), ("image/svg+xml", "svg")):
                    if contenu := (o.get("data") or {}).get(mime):
                        contenu = "".join(contenu)
                        image = travail / f"{stem}_{rang}_{i}.{ext}"
                        image.write_bytes(contenu.encode() if ext == "svg" else base64.b64decode(contenu))
                        rendre_au_proprietaire(image, travail)
        nb["cells"].append(cellule)
    poser_garde(nb, d.get("garde"))
    if "script" in d:
        nb["metadata"].pop(_LIEN, None)
        if d["script"]:
            nb["metadata"][_LIEN] = str(d["script"])
    nbc.save_notebook(nb, chemin)
    rendre_au_proprietaire(chemin, chemin.parent)
    if not nb["metadata"].get(_LIEN):      # lié à un script choisi : pas de copie en plus
        script = travail / f"{stem}.py"
        script.write_text(nbc.export_script(nb, True), encoding="utf-8")
        rendre_au_proprietaire(script, travail)
    return {"fichier": fichier, "empreinte": str(chemin.stat().st_mtime_ns)}
