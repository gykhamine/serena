"""modeles_hf — installer un modèle depuis Hugging Face dans le dossier « models » (onglet « IA Serena » de la page web).

Recherche, liste des fichiers d'un dépôt, téléchargement en arrière-plan : reprise d'un fichier partiel, empreinte SHA-256
vérifiée quand le dépôt la publie, jamais d'écrasement. Le jeton d'accès (dépôts à conditions) n'est ni gardé ni journalisé.
Tests : tests/test_modeles_hf.py"""
from __future__ import annotations

import hashlib
import re
import shutil
import threading
from pathlib import Path
from urllib.parse import quote

from .i18n import tf

SITE = "https://huggingface.co"
EXTENSIONS = (".gguf", ".bin", ".onnx")
DOSSIERS = ("llama", "whisper", "crispasr")
DEPOT = re.compile(r"[A-Za-z0-9][\w.-]*/[A-Za-z0-9][\w.-]*")
MORCEAU = re.compile(r"^(.*)-\d{5}-of-(\d{5})(\.gguf)$")
BLOC = 1 << 20

_taches: dict[str, dict] = {}      # chemin relatif dans « models » -> avancement
_verrou = threading.Lock()


def _erreur(cle: str, *a) -> ValueError:
    return ValueError(tf("serveur_fichiers:page_ia_hf_" + cle, *a))


def _get(url: str, jeton: str = "", **k):
    import requests
    entetes = {**k.pop("headers", {}), **({"Authorization": f"Bearer {jeton}"} if jeton else {})}
    try:
        r = requests.get(url, headers=entetes, timeout=(15, 60), **k)
    except requests.exceptions.RequestException as exc:
        raise _erreur("reseau", type(exc).__name__) from exc
    if r.status_code in (401, 403):
        raise _erreur("acces")
    if r.status_code >= 400:
        raise _erreur("http", r.status_code)
    return r


def _depot(nom: str) -> str:
    nom = str(nom).strip().removeprefix(SITE + "/").strip("/")
    if not DEPOT.fullmatch(nom):
        raise _erreur("depot")
    return nom


def chercher(texte: str, jeton: str = "") -> list[dict]:
    texte = str(texte).strip()
    if not texte:
        return []
    r = _get(f"{SITE}/api/models", jeton, params={"search": texte, "limit": 15, "sort": "downloads", "direction": -1})
    return [{"depot": m["id"], "telechargements": int(m.get("downloads") or 0)} for m in r.json() if m.get("id")]


def fichiers(depot: str, jeton: str = "") -> list[dict]:
    """Fichiers de modèles du dépôt (toutes les pages de la liste)."""
    url, trouves = f"{SITE}/api/models/{_depot(depot)}/tree/main?recursive=true", []
    while url:
        r = _get(url, jeton)
        for f in r.json():
            chemin = str(f.get("path") or "")
            if f.get("type") == "file" and chemin.lower().endswith(EXTENSIONS):
                lfs = f.get("lfs") or {}
                trouves.append({"chemin": chemin, "taille": int(lfs.get("size") or f.get("size") or 0), "sha256": str(lfs.get("oid") or "")})
        url = r.links.get("next", {}).get("url", "")
    return trouves


def _avec_morceaux(choisi: str, liste: list[dict]) -> list[dict]:
    """Le fichier choisi ; pour un modèle découpé (-00001-of-00003), tous ses morceaux."""
    m = MORCEAU.match(choisi)
    voulus = [f for f in liste if f["chemin"] == choisi]
    if m and voulus:
        motif = re.compile(re.escape(m[1]) + r"-\d{5}-of-" + m[2] + re.escape(m[3]) + "$")
        voulus = [f for f in liste if motif.match(f["chemin"])]
    if not voulus:
        raise _erreur("fichier")
    return sorted(voulus, key=lambda f: f["chemin"])


def installer(racine: Path, depot: str, chemin: str, dossier: str, jeton: str = "", lancer=True, arrive=None) -> list[str]:
    """Met en route le téléchargement ; rend les chemins relatifs des fichiers attendus."""
    depot = _depot(depot)
    if dossier not in DOSSIERS:
        raise _erreur("fichier")
    voulus = _avec_morceaux(str(chemin), fichiers(depot, jeton))
    cible = Path(racine) / dossier
    cible.mkdir(parents=True, exist_ok=True)
    noms = [f"{dossier}/{Path(f['chemin']).name}" for f in voulus]
    manque = 0
    with _verrou:
        for f, nom in zip(voulus, noms):
            if _taches.get(nom, {}).get("etat") == "cours":
                raise _erreur("en_cours", nom)
            fin = Path(racine) / nom
            if fin.exists():
                raise _erreur("existe", nom)
            partiel = fin.with_name(fin.name + ".part")
            manque += max(0, f["taille"] - (partiel.stat().st_size if partiel.exists() else 0))
        if manque > shutil.disk_usage(cible).free:
            raise _erreur("place", f"{manque / 1e9:.1f}")
        for f, nom in zip(voulus, noms):
            _taches[nom] = {"etat": "cours", "recu": 0, "taille": f["taille"], "erreur": "", "annule": False}
    if lancer:
        threading.Thread(target=_telecharger, args=(Path(racine), depot, list(zip(voulus, noms)), jeton, arrive), daemon=True).start()
    return noms


def _telecharger(racine: Path, depot: str, voulus: list, jeton: str, arrive=None) -> None:
    for f, nom in voulus:
        tache, fin = _taches[nom], racine / nom
        partiel = fin.with_name(fin.name + ".part")
        try:
            if tache["annule"]:
                raise _erreur("annule")
            empreinte, deja = hashlib.sha256(), 0
            if partiel.exists() and partiel.stat().st_size <= f["taille"]:
                with partiel.open("rb") as x:
                    while bloc := x.read(BLOC):
                        empreinte.update(bloc)
                        deja += len(bloc)
            if not (deja and deja == f["taille"]):
                r = _get(f"{SITE}/{depot}/resolve/main/{quote(f['chemin'])}", jeton, stream=True,
                         headers={"Range": f"bytes={deja}-"} if deja else {})
                if deja and r.status_code != 206:      # reprise refusée : depuis le début
                    empreinte, deja = hashlib.sha256(), 0
                tache["recu"] = deja
                with r, partiel.open("ab" if deja else "wb") as x:
                    for bloc in r.iter_content(BLOC):
                        if tache["annule"]:
                            raise _erreur("annule")
                        x.write(bloc)
                        empreinte.update(bloc)
                        tache["recu"] += len(bloc)
            if f["taille"] and partiel.stat().st_size != f["taille"]:
                raise _erreur("incomplet")
            if f["sha256"] and empreinte.hexdigest() != f["sha256"]:
                partiel.unlink()
                raise _erreur("empreinte")
            partiel.replace(fin)
            # dernier fichier, les autres réussis : choisi avant d'annoncer « fini », la page relit alors le bon choix
            if arrive and nom == voulus[-1][1] and all(_taches[n]["etat"] == "fini" for _, n in voulus[:-1]):
                try:
                    premier = racine / voulus[0][1]
                    arrive(premier, voulus[0][1].split("/")[0])
                except Exception as exc_:      # le modèle est bien là : seul le choix automatique a échoué
                    tache["erreur"] = str(exc_)
            tache.update(etat="fini", recu=f["taille"])
        except Exception as exc:      # tout échec se lit sur la page ; le fichier partiel sert à reprendre
            message = str(exc) if isinstance(exc, ValueError) else tf("serveur_fichiers:page_ia_hf_reseau", type(exc).__name__)
            tache.update(etat="echec", erreur=message)


def annuler(nom: str) -> None:
    if nom in _taches:
        _taches[nom]["annule"] = True


def suivi() -> list[dict]:
    return [{"nom": n, **{c: t[c] for c in ("etat", "recu", "taille", "erreur")}} for n, t in list(_taches.items())]


def traiter(racine: Path, action: str, d: dict, arrive=None) -> dict:
    """Actions « hf_… » de la page. Seule hf_suivi se passe du code administrateur."""
    jeton = str(d.get("jeton") or "").strip()
    if action == "hf_chercher":
        return {"depots": chercher(d.get("texte") or "", jeton)}
    if action == "hf_fichiers":
        return {"depot": _depot(d.get("depot")), "fichiers": fichiers(d.get("depot"), jeton)}
    if action == "hf_installer":
        installer(racine, d.get("depot"), d.get("fichier"), d.get("dossier"), jeton, arrive=arrive)
    elif action == "hf_annuler":
        annuler(str(d.get("nom")))
    elif action != "hf_suivi":
        raise ValueError(action)
    return {"telechargements": suivi()}
