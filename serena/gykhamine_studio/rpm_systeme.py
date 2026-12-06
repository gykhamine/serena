"""rpm_systeme — les paquets RPM INSTALLÉS sur ce système (dnf / rpm) : liste, explications, documentation, fichiers.

Module pur (ni GTK, ni i18n : les erreurs portent une clé i18n, traduite par l'appelant via libelle()), utilisé par l'onglet
« Paquets système » du manuel système (widgets/manuel_paquets.py). Rien n'est installé, modifié ni exécuté du paquet lui-même : seules
des commandes de LECTURE sont lancées, sans shell (liste d'arguments), avec un délai maximal.

  lister_installes()  `dnf list --installed` (repli : `rpm -qa` si dnf est absent ou ne répond pas)
  explications(p)     `rpm -qi`  : nom, version, résumé, description, licence, URL…
  documents(p)        `rpm -qd`  : fichiers de documentation installés par le paquet
  fichiers(p)         `rpm -q --qf` : pour chaque fichier installé — droits, propriétaire, groupe, taille, date, type,
                      indicateurs (configuration, documentation, licence, fantôme…), cible du lien et chemin

Différent de rpm_support.py, qui lit un fichier .rpm pour l'ouvrir comme projet : ici c'est la base rpm du système."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time

DELAI_LISTE = 180      # `dnf list` peut charger sa configuration : jamais bloquant, mais pas tronqué trop tôt
DELAI_REQUETE = 60     # une requête rpm sur un paquet

_ARCH = re.compile(r"^(noarch|x86_64|i[3-6]86|aarch64|arm64|armv\d\w*|ppc64(le)?|ppc|s390x?|riscv64|loongarch64|src|\(none\))$")
_NOM_SUR = re.compile(r"^[A-Za-z0-9_][\w.+~^:-]*$")    # nom/version/release RPM : jamais d'option (« -x »), jamais d'espace
_TYPES = {"-": "file", "d": "dir", "l": "link", "c": "chardev", "b": "blockdev", "p": "fifo", "s": "socket"}


class PaquetsErreur(RuntimeError):
    """Erreur de lecture des paquets : `cle` = clé i18n (rpm_systeme.py:err:<code>), traduite par l'appelant via libelle()."""
    def __init__(self, code, *args):
        super().__init__(code)
        self.cle, self.args_ = "rpm_systeme.py:err:" + code, args


def libelle(exc, tf) -> str:
    """Texte de `exc` pour l'utilisateur : traduit si c'est une PaquetsErreur (tf = i18n.tf), sinon son message."""
    return tf(exc.cle, *exc.args_) if isinstance(exc, PaquetsErreur) else str(exc)


def disponible() -> bool:
    """Vrai si la commande `rpm` existe sur ce système (sinon l'onglet des paquets n'a rien à lire)."""
    return shutil.which("rpm") is not None


def _lancer(cmd: list[str], delai: int, env_c: bool = False) -> str:
    """Sortie standard de `cmd` (sans shell). Échec de lancement, délai dépassé ou code de sortie ≠ 0 → PaquetsErreur.
    env_c : langue neutre (LC_ALL=C) pour une sortie à analyser (les titres de colonnes de dnf dépendent de la langue)."""
    env = dict(os.environ, LC_ALL="C") if env_c else None
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=delai, env=env)
    except FileNotFoundError:
        raise PaquetsErreur("absent", cmd[0]) from None
    except subprocess.TimeoutExpired:
        raise PaquetsErreur("delai", " ".join(cmd), delai) from None
    if p.returncode != 0:
        lignes = (p.stderr or p.stdout or "").strip().splitlines()
        raise PaquetsErreur("cmd", " ".join(cmd), lignes[0] if lignes else "")
    return p.stdout


# ── liste : dnf list --installed (repli rpm -qa) ──────────────────────────────────────────────────────────────

def _paquet(nom: str, arch: str, vr: str, depot: str = "") -> dict | None:
    """Construit l'entrée d'un paquet à partir de « nom », « arch » et « [epoch:]version-release »."""
    epoch = ""
    m = re.match(r"^(\d+):(.+)$", vr)
    if m:
        epoch, vr = m.group(1), m.group(2)
    version, sep, release = vr.rpartition("-")
    if not sep:
        version, release = vr, ""
    if not (nom and version):
        return None
    ident = f"{nom}-{version}-{release}" if release else f"{nom}-{version}"
    return {"nom": nom, "arch": arch, "epoch": epoch, "version": version, "release": release, "depot": depot,
            "nevra": f"{ident}.{arch}" if arch and arch != "(none)" else ident}


def analyser_dnf_list(texte: str) -> list[dict]:
    """Analyse la sortie de `dnf list --installed` : « nom.arch  [epoch:]version-release  @depot ». Les titres (« Installed Packages »…)
    sont ignorés ; un nom trop long que dnf met seul sur sa ligne est rejoint à la ligne suivante."""
    paquets, attente = [], ""
    for ligne in texte.splitlines():
        if not ligne.strip():
            continue
        mots = ligne.split()
        if attente and ligne[:1].isspace():
            mots = [attente] + mots
        attente = ""
        nom_arch = mots[0]
        nom, point, arch = nom_arch.rpartition(".")
        if not (point and _ARCH.match(arch)):
            continue                                  # titre, ligne d'information : pas un paquet
        if len(mots) == 1:
            attente = nom_arch                        # le reste (version, dépôt) est sur la ligne suivante
            continue
        p = _paquet(nom, arch, mots[1], mots[2] if len(mots) > 2 else "")
        if p:
            paquets.append(p)
    return paquets


def lister_installes() -> list[dict]:
    """Paquets installés, triés par nom : `dnf list --installed` d'abord ; si dnf est absent, en erreur ou ne rend rien, la même
    base lue par `rpm -qa` (nom, version, release, arch). PaquetsErreur seulement si aucune des deux ne répond."""
    paquets: list[dict] = []
    if shutil.which("dnf"):
        try:
            paquets = analyser_dnf_list(_lancer(["dnf", "list", "--installed", "-q"], DELAI_LISTE, env_c=True))
        except PaquetsErreur:
            paquets = []
    if not paquets:
        sortie = _lancer(["rpm", "-qa", "--qf", "%{NAME}\\t%{EPOCHNUM}\\t%{VERSION}\\t%{RELEASE}\\t%{ARCH}\\n"], DELAI_LISTE, env_c=True)
        for ligne in sortie.splitlines():
            c = ligne.split("\t")
            if len(c) == 5 and (p := _paquet(c[0], c[4], f"{c[1]}:{c[2]}-{c[3]}" if c[1] not in ("", "0", "(none)") else f"{c[2]}-{c[3]}")):
                paquets.append(p)
    return sorted(paquets, key=lambda p: (p["nom"].lower(), p["nevra"]))


# ── un paquet : rpm -qi / -qd / -ql ───────────────────────────────────────────────────────────────────────────

def _cible(paquet) -> str:
    """Identifiant passé à rpm : le NEVRA (sans époque) d'une entrée de lister_installes(), ou un nom déjà sûr."""
    ident = paquet["nevra"] if isinstance(paquet, dict) else str(paquet)
    if not _NOM_SUR.match(ident or ""):
        raise PaquetsErreur("nom", ident)
    return ident


def explications(paquet) -> str:
    """Texte de `rpm -qi` : nom, version, résumé, description, licence, URL, date de compilation, dépôt d'origine…"""
    return _lancer(["rpm", "-qi", _cible(paquet)], DELAI_REQUETE).strip()


def documents(paquet) -> list[str]:
    """Chemins des fichiers de documentation installés par le paquet (`rpm -qd`) ; liste vide s'il n'en a pas."""
    sortie = _lancer(["rpm", "-qd", _cible(paquet)], DELAI_REQUETE)
    return [l for l in sortie.splitlines() if l.strip() and not l.startswith("(")]       # « (contains no files) » : aucun fichier


_QF_FICHIERS = ("[%{FILEMODES:perms}\\t%{FILEUSERNAME}\\t%{FILEGROUPNAME}\\t%{FILESIZES}\\t%{FILEMTIMES}\\t"
                "%{FILEFLAGS:fflags}\\t%{FILELINKTOS}\\t%{FILENAMES}\\n]")


def fichiers(paquet) -> list[dict]:
    """Fichiers installés par le paquet, dans l'ordre de rpm : droits (« -rw-r--r-- »), propriétaire, groupe, taille (octets), date
    (« AAAA-MM-JJ HH:MM »), type (file, dir, link, chardev, blockdev, fifo, socket), indicateurs rpm (c = configuration, d = documentation,
    g = fantôme, l = licence, m, n, r…), cible du lien et chemin."""
    sortie = _lancer(["rpm", "-q", "--qf", _QF_FICHIERS, _cible(paquet)], DELAI_REQUETE)
    liste = []
    for ligne in sortie.splitlines():
        c = ligne.split("\t", 7)                      # le chemin est le dernier champ : il peut contenir n'importe quoi
        if len(c) != 8:
            continue
        droits, user, groupe, taille, mtime, indic, lien, chemin = c
        try:
            date = time.strftime("%Y-%m-%d %H:%M", time.localtime(int(mtime))) if int(mtime) > 0 else ""
            octets = int(taille)
        except (ValueError, OverflowError, OSError):
            date, octets = "", 0
        liste.append({"droits": droits, "user": user, "groupe": groupe, "taille": octets, "date": date,
                      "type": _TYPES.get(droits[:1], "file"), "indicateurs": indic.strip(), "lien": lien, "chemin": chemin})
    return liste


def taille_lisible(octets: int) -> str:
    """12345 → « 12.1 KiB » (unités binaires, symboles internationaux)."""
    v = float(octets)
    for u in ("B", "KiB", "MiB", "GiB", "TiB"):
        if v < 1024 or u == "TiB":
            return f"{int(v)} {u}" if u == "B" else f"{v:.1f} {u}"
        v /= 1024
    return f"{octets} B"
