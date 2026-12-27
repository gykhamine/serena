"""inventaire — trois listes mises en cache (modules Python, paquets RPM, commandes), à télécharger ou à interroger.

Tests : tests/test_inventaire.py"""
from __future__ import annotations

import os
import subprocess
import tempfile
import time
from pathlib import Path

FICHIERS = {"modules": "modules_python.txt", "paquets": "paquets_rpm.txt", "commandes": "commandes.txt"}
DOSSIERS_COMMANDES = ("/usr/bin", "/bin")
LIMITE = 50     # résultats proches affichés par liste

_SONDE = """
import importlib.util, pkgutil, sys
natifs = set(sys.builtin_module_names) | {n for n in getattr(sys, "stdlib_module_names", ()) if importlib.util.find_spec(n)}
installes = {m.name for m in pkgutil.iter_modules([p for p in sys.path if p])} - natifs
print("# Python", sys.version.split()[0], sys.executable)
for n in sorted(natifs): print(n, "natif", sep="\\t")
for n in sorted(installes): print(n, "installé", sep="\\t")
"""


def _lancer(commande) -> str:
    r = subprocess.run(commande, capture_output=True, encoding="utf-8", errors="replace", timeout=180, cwd="/",
                       env=dict(os.environ, LC_ALL="C.UTF-8", PYTHONIOENCODING="utf-8"))
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-300:] or f"{commande[0]} : code {r.returncode}")
    return r.stdout


def modules(python: str) -> list[str]:
    return _lancer([python, "-c", _SONDE]).splitlines()


def modules_serena() -> list[str]:
    """Les modules de Serena : ils vivent dans son dossier, l'interpréteur interrogé ne les voit pas."""
    try:
        from . import doc_serena
    except ImportError:      # lancé hors du paquet
        import doc_serena
    return [f"serena.{n}\tSerena" for n in doc_serena.modules()]


def paquets() -> list[str]:
    sortie = _lancer(["dnf", "-q", "-C", "list", "--installed"])
    # Trois colonnes par paquet (nom.arch, version, dépôt) ; dnf4 peut les couper sur plusieurs lignes.
    mots, dedans = [], False
    for ligne in sortie.splitlines():
        if ligne.strip().lower() == "installed packages":
            dedans = True
        elif dedans:
            mots += ligne.split()
    if not mots or len(mots) % 3:
        raise RuntimeError("Sortie de dnf list non reconnue")
    return ["\t".join(mots[i:i + 3]) for i in range(0, len(mots), 3)]


def commandes(dossiers=DOSSIERS_COMMANDES) -> list[str]:
    noms = set()
    for d in {os.path.realpath(d) for d in dossiers}:      # /bin est souvent un lien vers /usr/bin
        if os.path.isdir(d):
            noms.update(e.name for e in os.scandir(d) if e.is_file() and os.access(e.path, os.X_OK))
    return sorted(noms)


def generer(dossier, python: str) -> dict[str, str]:
    """Écrit les trois listes. Rend {liste: erreur} ; une liste en échec n'empêche pas les autres."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    erreurs = {}
    for cle, produire in (("modules", lambda: modules(python) + modules_serena()), ("paquets", paquets), ("commandes", commandes)):
        cible = dossier / FICHIERS[cle]
        try:
            texte = "\n".join(produire()) + "\n"
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=dossier, delete=False) as temp:
                temp.write(texte)
            os.replace(temp.name, cible)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            cible.unlink(missing_ok=True)      # jamais une ancienne liste présentée comme actuelle
            erreurs[cle] = str(exc)
    return erreurs


def _lignes(dossier, cle: str) -> list[str] | None:
    try:
        texte = (Path(dossier) / FICHIERS[cle]).read_text(encoding="utf-8")
    except OSError:
        return None
    return [x for x in texte.splitlines() if x and not x.startswith("#")]


def etat(dossier) -> dict:
    """Listes présentes en cache : nombre d'entrées et date."""
    trouves = {}
    for cle, nom in FICHIERS.items():
        lignes = _lignes(dossier, cle)
        if lignes is not None:
            date = time.localtime((Path(dossier) / nom).stat().st_mtime)
            trouves[cle] = {"nom": nom, "total": len(lignes), "date": time.strftime("%Y-%m-%d %H:%M", date)}
    return trouves


def chercher(dossier, demande: str, liste: str | None = None) -> dict:
    """{liste: {present, resultats}} ; None pour une liste pas encore générée. `liste` : cette catégorie seulement."""
    demande = demande.strip().lower()
    reponse = {}
    for cle in (liste,) if liste in FICHIERS else FICHIERS:
        lignes = _lignes(dossier, cle)
        if lignes is None or not demande:
            reponse[cle] = None
            continue
        voulu = demande.split(".")[0] if cle == "modules" and not demande.startswith("serena.") else demande      # os.path -> os
        exacts, proches = [], []
        for ligne in lignes:
            nom = ligne.split("\t")[0].lower()
            if nom == voulu or (cle == "paquets" and nom.rsplit(".", 1)[0] == voulu):
                exacts.append(ligne)
            elif voulu in nom:
                proches.append(ligne)
        reponse[cle] = {"present": bool(exacts), "resultats": (exacts + proches)[:LIMITE]}
    return reponse
