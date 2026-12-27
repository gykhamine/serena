"""serena_update.py — Mise à jour de Serena sans redémarrer le système.
Sources : archive .zip, dossier, dépôt Git. Seuls les fichiers nouveaux ou modifiés (sha256) sont écrits ;
un fichier absent de la source est conservé, sauf s'il est listé dans .gyboard_delete.txt.
Éléments présents dans le dossier mis à jour mais absents de la source (« orphelins » : Markdown, JSON, images… tout sauf le code .py/.html) :
un dossier absent de la source est UNE seule entrée (le dossier entier), pas un fichier par ligne. Par défaut rien n'est touché ; l'utilisateur coche
« Supprimer » (copie d'abord dans .gyboard_corbeille/<date>/) ou « Omettre » (oublié volontairement, voir maj_choix.py : ni supprimé, ni écrasé,
et le contenu de même chemin de la source n'entre jamais dans la destination)."""
from __future__ import annotations
from .i18n import t
import difflib
import errno
import re
import hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import arret, maj_appliquer
from .i18n import tf
from .maj_choix import EXT_CODE, EXT_SENSIBLES, Entree, couvert, regrouper

INSTALL_DIR = Path(__file__).resolve().parent
APPLIQUEES = 0   # mises à jour appliquées depuis le démarrage : la veille sait ainsi que son signal est périmé
LISTE_SUPPRESSION = ".gyboard_delete.txt"
# Jamais touchés : réglages locaux (env/), caches, dépôt et environnements.
CORBEILLE = ".gyboard_corbeille"   # copie de sécurité des fichiers supprimés : <cible>/.gyboard_corbeille/<date>/<chemin>
IGNORES = {"__pycache__", ".git", "venv", ".venv", "node_modules", ".idea", ".vscode", CORBEILLE}
# Orphelins : jamais proposés à la suppression (toujours conservés, sans apparaître dans la liste) — le code, et ce qui porte des données ou des secrets
# (EXT_CODE et EXT_SENSIBLES : voir maj_choix.py).


@dataclass
class Plan:
    temp: Path
    source: Path = None
    cible: Path = None                              # dossier mis à jour (INSTALL_DIR par défaut ; pour un projet : racine réellement appariée)
    decalage: tuple = ()                            # projet : dossiers entre le dossier choisi et la racine appariée dans la cible (cible enveloppée)
    nouveaux: dict = field(default_factory=dict)    # {chemin relatif: sha256}
    modifies: dict = field(default_factory=dict)
    supprimes: list = field(default_factory=list)
    identiques: int = 0
    entrees: list = field(default_factory=list)         # éléments de la cible absents de la source (maj_choix.Entree : dossier entier ou fichier), à trier
    a_supprimer: set = field(default_factory=set)       # clés d'entrées à supprimer (case « Supprimer ») ; par défaut aucune
    a_omettre: set = field(default_factory=set)         # clés d'entrées à omettre (case « Omettre ») : oubliées volontairement, mémorisées
    omis: set = field(default_factory=set)              # omissions déjà mémorisées pour cette cible, appliquées à l'analyse

    @property
    def vide(self) -> bool:
        return not (self.nouveaux or self.modifies or self.supprimes)

    @property
    def orphelins(self) -> list:
        """Tous les fichiers couverts par les entrées (à plat)."""
        return sorted(f for e in self.entrees for f in e.fichiers)

    @property
    def a_supprimer_orphelins(self) -> list:
        """Fichiers à supprimer : ceux des entrées cochées « Supprimer » (un dossier = ses fichiers supprimables), hors entrées omises."""
        return sorted(f for e in self.entrees if e.cle in self.a_supprimer and e.cle not in self.a_omettre for f in e.fichiers)

    def nettoyer(self) -> None:
        shutil.rmtree(self.temp, ignore_errors=True)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _ignore(rel: Path) -> bool:
    return (rel.parts[0] == "env" or rel.name in (LISTE_SUPPRESSION, ".gyboard_install.json", ".gyboard_meta.json")
            or rel.suffix == ".pyc" or any(x in IGNORES for x in rel.parts))


def _chercher_orphelins(cible: Path, presents: set, supprimes: set, deja_conserves: set, omis: set = frozenset()) -> list:
    """Fichiers de la cible absents de la source. Exclus : dossiers/fichiers ignorés, code (.py/.html), données et secrets, fichiers déjà
    marqués « à supprimer » par .gyboard_delete.txt, ceux que l'utilisateur a déjà choisi de conserver lors d'une mise à jour précédente
    (fichiers ou dossiers entiers) et les éléments omis."""
    trouves = []
    for dossier, sous, fichiers in os.walk(cible):
        rel_dossier = Path(dossier).relative_to(cible)
        sous[:] = [d for d in sous if not _ignore(rel_dossier / d)]
        for nom in fichiers:
            rel = rel_dossier / nom
            chemin = Path(dossier) / nom
            if chemin.is_symlink() or _ignore(rel):
                continue
            ext = rel.suffix.lower()
            if ext in EXT_CODE or ext in EXT_SENSIBLES or nom.startswith(".env"):
                continue
            cle = rel.as_posix()
            if cle in presents or cle in supprimes or couvert(cle, deja_conserves) or couvert(cle, omis):
                continue
            trouves.append(cle)
    return sorted(trouves)


def _racine(dossier: Path, projet: Path = None) -> Path:
    """Dossier du paquet Serena dans la source (à la racine ou dans un sous-dossier) : évite d'écraser avec autre chose.
    Mise à jour d'un projet (`projet` = dossier du projet) : la source est le projet lui-même, à plat ou emballé dans un dossier unique
    (archive, dossier parent choisi par erreur) — quel que soit le nom de ce dossier : on descend dedans, les fichiers REMPLACENT ceux du
    projet au lieu de créer `<projet>/<enveloppe>/…`. Un dossier unique n'est gardé tel quel que s'il fait réellement partie du projet
    (il existe à la racine du projet et son contenu ne recoupe pas celui du projet)"""
    if projet is not None:
        niveau = dossier
        for _ in range(4):
            sous = [p for p in niveau.iterdir() if p.name != "__MACOSX"]
            if not (len(sous) == 1 and sous[0].is_dir() and not sous[0].is_symlink()):
                break
            enfant = sous[0]
            if enfant.name != projet.name:
                try:
                    noms_projet = {p.name for p in projet.iterdir() if p.name not in IGNORES and not _ignore(Path(p.name))}
                    noms_enfant = {p.name for p in enfant.iterdir()}
                except OSError:
                    noms_projet = noms_enfant = set()
                if enfant.name in noms_projet and not (noms_projet & noms_enfant):
                    break   # vrai sous-dossier du projet, pas une enveloppe
            niveau = enfant
        return niveau
    trouves = [p.parent.parent for p in dossier.rglob("app/core.py")
               if (p.parent.parent / "config.py").is_file() and (p.parent.parent / "__init__.py").is_file()]
    if not trouves:
        raise ValueError("Cette source ne contient pas Serena (app/core.py et config.py introuvables).")
    trouves.sort(key=lambda p: len(p.parts))
    if len(trouves) > 1 and len(trouves[0].parts) == len(trouves[1].parts):
        raise ValueError(t("ui2.000"))
    return trouves[0]


def _fichiers(base: Path) -> dict:
    """{parties du chemin relatif: chemin réel} des fichiers de `base`, hors ignorés, liens et __MACOSX."""
    out = {}
    for dossier, sous, fichiers in os.walk(base):
        rel_d = Path(dossier).relative_to(base)
        sous[:] = [d for d in sous if d != "__MACOSX" and not _ignore(rel_d / d)]
        for nom in fichiers:
            rel, p = rel_d / nom, Path(dossier) / nom
            if not p.is_symlink() and not _ignore(rel):
                out[rel.parts] = p
    return out


def _aligner(source: Path, cible: Path):
    """Introspection : trouve par le CONTENU où la source et la cible se correspondent, quelle que soit l'enveloppe de l'une ou de l'autre
    (source emballée dans un dossier, projet installé dans un sous-dossier, ou les deux, sous des noms sans rapport).
    Chaque couple de fichiers de même nom vote pour un décalage (A, B) : la source privée de A et la cible privée de B se superposent sur la
    partie commune du chemin. Un contenu identique (sha256) pèse 3, un même nom seul (unique, ou chemin commun d'au moins deux niveaux) 1 ;
    les fichiers vides ne comptent pas. Retourne (A, B) — tuples de dossiers — ou None s'il n'y a aucun indice (cible vide : installation)."""
    src, dst = _fichiers(source), _fichiers(cible)
    if not src or not dst:
        return None
    par_nom_dst, par_nom_src = defaultdict(list), Counter(p[-1] for p in src)
    for parts in dst:
        par_nom_dst[parts[-1]].append(parts)
    shas = {}

    def sha(p: Path) -> str:
        if p not in shas:
            shas[p] = _sha(p)
        return shas[p]

    votes = Counter()
    for sp, sf in src.items():
        cands = par_nom_dst.get(sp[-1])
        if not cands:
            continue
        try:
            taille = sf.stat().st_size
        except OSError:
            continue
        if taille == 0:
            continue
        for cp in cands:
            df = dst[cp]
            k = 0
            while k < min(len(sp), len(cp)) and sp[-1 - k] == cp[-1 - k]:
                k += 1
            try:
                pareil = df.stat().st_size == taille and sha(df) == sha(sf)
            except OSError:
                pareil = False
            poids = 3 if pareil else (1 if (k >= 2 or (len(cands) == 1 and par_nom_src[sp[-1]] == 1)) else 0)
            if poids:
                votes[(sp[:len(sp) - k], cp[:len(cp) - k])] += poids
    if not votes:
        return None
    meilleur = max(votes.items(), key=lambda kv: (kv[1], -(len(kv[0][0]) + len(kv[0][1]))))
    return meilleur[0]


def _replacer(source: Path, cible: Path, plan_temp: Path) -> "Path | None":
    """Zip partiel ou fichier seul. D'abord le décalage commun (_aligner : un zip qui correspond à un dossier du projet y va tel quel) ;
    seuls les fichiers restés sans correspondance sont cherchés par nom et fin de chemin, puis départagés par le contenu.
    Retourne None si rien n'est à déplacer, sinon une copie de la source aux chemins du projet."""
    src, dst = _fichiers(source), _fichiers(cible)
    a, b = _aligner(source, cible) or ((), ())
    prevu = {p: (*b, *p[len(a):]) if p[:len(a)] == a else p for p in src}
    pris = {v for v in prevu.values() if v in dst}
    deplaces = False
    for parts, fichier in src.items():
        if prevu[parts] in dst:
            continue
        noms = [parts[-1], re.sub(r"\s?\(\d+\)(?=(?:\.[^.]*)?$)", "", parts[-1])]     # « x (1).py » téléchargé deux fois
        fins = [(*parts[len(a):-1], n) for n in noms] + [(*parts[:-1], n) for n in noms]
        cands = next((c for f in fins if (c := [d for d in dst if d[-len(f):] == f and d not in pris])), [])
        if len(cands) > 1:
            texte = fichier.read_bytes().splitlines()[:3000]
            notes = sorted(((difflib.SequenceMatcher(None, dst[c].read_bytes().splitlines()[:3000], texte, False).ratio(), c)
                            for c in cands), reverse=True)
            if notes[0][0] < 0.5 or notes[0][0] - notes[1][0] < 0.2:      # aucun ne ressemble nettement plus : on ne devine pas
                choix = ", ".join(sorted("/".join(c) for c in cands))
                raise ValueError(f"{'/'.join(parts)} : plusieurs emplacements possibles ({choix}). "
                                 "Envoyez un zip qui contient le dossier du fichier.")
            cands = [notes[0][1]]
        if cands:
            prevu[parts], deplaces = cands[0], True
            pris.add(cands[0])
    if not deplaces:
        return None
    neuf = Path(tempfile.mkdtemp(prefix="range_", dir=plan_temp))
    for parts, fichier in src.items():
        arrivee = neuf.joinpath(*prevu[parts])
        arrivee.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fichier, arrivee)
    liste = source.joinpath(*a, LISTE_SUPPRESSION)
    if liste.is_file():
        lignes = ["/".join((*b, x.strip())) for x in liste.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
        (neuf / LISTE_SUPPRESSION).write_text("\n".join(lignes), encoding="utf-8")
    return neuf


def _cloner(url: str, branche: str, dest: Path) -> None:
    from . import git_support
    git = shutil.which("git")
    if not git:
        raise RuntimeError(t("ui2.001"))
    cmd = [git, "clone", "--depth", "1", *(["--branch", branche] if branche else []), "--", url, str(dest)]
    r = arret.run(cmd, capture_output=True, text=True, timeout=600, env=git_support.clone_env(git))
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[-400:])


def analyser(genre: str, valeur: str, branche: str = "", cible: Path = INSTALL_DIR, conserves=(), omis=(), projet: bool = False) -> Plan:
    """genre : "zip", "dossier" ou "git". Prépare la source et la compare à l'installation, sans rien modifier.
    `conserves` : fichiers ou dossiers absents de la source que l'utilisateur a déjà choisi de garder (ne sont plus proposés).
    `omis` : fichiers ou dossiers (clé « dossier/ ») oubliés volontairement : jamais copiés depuis la source, jamais supprimés, jamais proposés.
    `projet` : la cible est un projet (updater.py, project_update_server.py) et non Serena : la source n'a pas à contenir Serena, tout le reste est identique."""
    valeur, branche = valeur.strip(), branche.strip()
    if not valeur:
        raise ValueError(t("ui2.002"))
    cible = Path(cible).expanduser()
    if not cible.is_dir():
        raise ValueError(tf("serena_update.py:cible_absente", str(cible)))
    omis = set(omis or ())
    plan = Plan(temp=Path(tempfile.mkdtemp(prefix="serena_maj_")), cible=cible, omis=omis)
    try:
        brut = plan.temp / "source"
        if genre == "git":
            _cloner(valeur, branche, brut)
        elif genre == "zip":
            with zipfile.ZipFile(Path(valeur).expanduser()) as z:
                z.extractall(brut)        # zipfile neutralise les « .. » et les chemins absolus
        else:
            brut = Path(valeur).expanduser()
        range_ = _replacer(_racine(brut, cible), cible, plan.temp) if projet and genre == "zip" else None
        apparie = None if range_ else _aligner(brut, cible) if projet else None   # projet : la correspondance vient du contenu (noms + sha256), pas du nom des dossiers
        if apparie is not None:
            haut, bas = apparie
            plan.source, plan.decalage = brut.joinpath(*haut), bas
            cible = plan.cible = cible.joinpath(*bas)
        elif range_:
            plan.source = range_
        else:
            plan.source = _racine(brut, cible if projet else None)
        if plan.source.resolve() == cible.resolve():
            raise ValueError(t("ui2.003"))
        presents = set()
        for p in sorted(plan.source.rglob("*")):
            rel = p.relative_to(plan.source)
            if p.is_symlink() or not p.is_file() or _ignore(rel) or couvert(rel.as_posix(), omis):
                continue
            presents.add(rel.as_posix())
            actuel, sha = cible / rel, _sha(p)
            if not actuel.is_file():
                plan.nouveaux[rel.as_posix()] = sha
            elif _sha(actuel) != sha:
                plan.modifies[rel.as_posix()] = sha
            else:
                plan.identiques += 1
        liste = plan.source / LISTE_SUPPRESSION
        if liste.is_file():
            for ligne in liste.read_text(encoding="utf-8").splitlines():
                rel = Path(ligne.strip())
                if ligne.strip() and not ligne.startswith("#") and not rel.is_absolute() and ".." not in rel.parts \
                        and not _ignore(rel) and not couvert(rel.as_posix(), omis) and (cible / rel).is_file():
                    plan.supprimes.append(rel.as_posix())
        plan.entrees = regrouper(_chercher_orphelins(cible, presents, set(plan.supprimes), set(conserves or ()), omis), presents)
        # par défaut rien n'est supprimé ni omis : rien n'est touché sans choix explicite
        for rel in [*plan.nouveaux, *plan.modifies]:   # un .py cassé empêcherait Serena de redémarrer : refus ici
            if rel.endswith(".py") and not rel.startswith(("plugin_template/", "extension_template/", "serena_extension_template/", "mobile_template/", "legal/")):
                try:
                    compile((plan.source / rel).read_bytes(), rel, "exec")
                except (SyntaxError, ValueError) as e:
                    from .code_guard import montrer_exception
                    raise ValueError(tf("ui2.005", rel, e) + montrer_exception(e)) from None
        return plan
    except BaseException:
        plan.nettoyer()
        raise


def _inscriptible(d: Path) -> bool:
    while not d.exists():
        d = d.parent
    try:
        with tempfile.TemporaryFile(dir=d):
            return True
    except OSError:
        return False


def est_installation_courante(cible) -> bool:
    """Vrai si `cible` est le dossier d'où tourne Serena (seul cas où un redémarrage a un sens)."""
    return Path(cible).expanduser().resolve() == INSTALL_DIR


def appliquer(plan: Plan, cible: Path = None) -> None:
    global APPLIQUEES
    arret.verifier()      # dernier moment pour s'arrêter : la copie, elle, ne s'interrompt pas
    _appliquer(plan, cible)
    APPLIQUEES += 1
    from . import etat_session
    etat_session.noter_travail("maj", cible or plan.cible or INSTALL_DIR)


def _appliquer(plan: Plan, cible: Path = None) -> None:
    """Écrit les seuls fichiers du plan. Dossier protégé (lecture seule ou root) : une seule élévation (sudo -n, sinon pkexec) ; la partition de
    chaque fichier touché est vérifiée et remontée en lecture-écriture si besoin, comme l'éditeur du .env (elle reste inscriptible)."""
    cible = Path(cible).joinpath(*plan.decalage) if cible else Path(plan.cible or INSTALL_DIR)   # cible explicite = dossier choisi : on y ajoute l'enveloppe appariée
    supprimer = [*plan.supprimes, *plan.a_supprimer_orphelins]
    corbeille = f"{CORBEILLE}/{datetime.now():%Y-%m-%d_%H%M%S}" if supprimer else ""   # relatif à la cible : tout fichier supprimé y est copié d'abord
    demande = {"source": str(plan.source), "cible": str(cible),
               "copier": {**plan.nouveaux, **plan.modifies}, "supprimer": supprimer, "corbeille": corbeille}
    touches = [*demande["copier"], *supprimer, *([corbeille + "/x"] if corbeille else [])]
    if all(_inscriptible((cible / rel).parent) for rel in touches):
        try:
            maj_appliquer.appliquer(**demande)
            return
        except OSError as e:
            if e.errno != errno.EROFS:   # partition passée en lecture seule en cours de route (clé live) : on reprend en root, qui la remonte
                raise
    pre = []
    if os.geteuid() != 0:
        sans_mdp = subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=5).returncode == 0 if shutil.which("sudo") else False
        pre = ["sudo", "-n"] if sans_mdp else ["pkexec"]
    code = Path(maj_appliquer.__file__).read_text(encoding="utf-8")
    r = subprocess.run(pre + [sys.executable, "-I", "-c", code], input=json.dumps({**demande, "messages": {k: t(k) for k in ("ui2.011", "ui2.012", "ui2.013")}}),
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        sortie = (r.stderr or r.stdout).strip()
        if "LECTURE_SEULE_NATURELLE:" in sortie:   # ex. média live ISO monté sur /run/initramfs/live
            raise RuntimeError(tf("serena_update.py:iso_lecture_seule", sortie.split("LECTURE_SEULE_NATURELLE:", 1)[1].splitlines()[0]))
        raise RuntimeError(sortie[-400:] or tf("ui2.004", r.returncode))


def redemarrer() -> None:
    """Relance le processus avec la même commande. execv garde le PID et n'émet pas le signal « shutdown » : pas de reboot."""
    os.execv(sys.executable, [sys.executable, *sys.orig_argv[1:]])
