"""serena_update.py — Mise à jour de Serena sans redémarrer le système.
Sources : archive .zip, dossier, dépôt Git. Seuls les fichiers nouveaux ou modifiés (sha256) sont écrits ;
un fichier absent de la source est conservé, sauf s'il est listé dans .gyboard_delete.txt."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
from dataclasses import dataclass, field
from pathlib import Path

from . import maj_appliquer
from .i18n import tf

INSTALL_DIR = Path(__file__).resolve().parent
LISTE_SUPPRESSION = ".gyboard_delete.txt"
# Jamais touchés : réglages locaux (env/), caches, dépôt et environnements.
IGNORES = {"__pycache__", ".git", "venv", ".venv", "node_modules", ".idea", ".vscode"}


@dataclass
class Plan:
    temp: Path
    source: Path = None
    cible: Path = None                              # dossier mis à jour (INSTALL_DIR par défaut)
    nouveaux: dict = field(default_factory=dict)    # {chemin relatif: sha256}
    modifies: dict = field(default_factory=dict)
    supprimes: list = field(default_factory=list)
    identiques: int = 0

    @property
    def vide(self) -> bool:
        return not (self.nouveaux or self.modifies or self.supprimes)

    def nettoyer(self) -> None:
        shutil.rmtree(self.temp, ignore_errors=True)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _ignore(rel: Path) -> bool:
    return (rel.parts[0] == "env" or rel.name in (LISTE_SUPPRESSION, ".gyboard_install.json", ".gyboard_meta.json")
            or rel.suffix == ".pyc" or any(x in IGNORES for x in rel.parts))


def _racine(dossier: Path) -> Path:
    """Dossier du paquet Serena dans la source (à la racine ou dans un sous-dossier) : évite d'écraser avec autre chose."""
    trouves = [p.parent.parent for p in dossier.rglob("app/core.py")
               if (p.parent.parent / "config.py").is_file() and (p.parent.parent / "__init__.py").is_file()]
    if not trouves:
        raise ValueError("Cette source ne contient pas Serena (app/core.py et config.py introuvables).")
    trouves.sort(key=lambda p: len(p.parts))
    if len(trouves) > 1 and len(trouves[0].parts) == len(trouves[1].parts):
        raise ValueError("Plusieurs copies de Serena dans cette source : choisissez directement le bon dossier.")
    return trouves[0]


def _cloner(url: str, branche: str, dest: Path) -> None:
    from . import git_support
    git = shutil.which("git")
    if not git:
        raise RuntimeError("git est introuvable sur ce système.")
    cmd = [git, "clone", "--depth", "1", *(["--branch", branche] if branche else []), "--", url, str(dest)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, env=git_support.clone_env(git))
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[-400:])


def analyser(genre: str, valeur: str, branche: str = "", cible: Path = INSTALL_DIR) -> Plan:
    """genre : "zip", "dossier" ou "git". Prépare la source et la compare à l'installation, sans rien modifier."""
    valeur, branche = valeur.strip(), branche.strip()
    if not valeur:
        raise ValueError("Indiquez la source de la mise à jour.")
    cible = Path(cible).expanduser()
    if not cible.is_dir():
        raise ValueError(tf("serena_update.py:cible_absente", str(cible)))
    plan = Plan(temp=Path(tempfile.mkdtemp(prefix="serena_maj_")), cible=cible)
    try:
        brut = plan.temp / "source"
        if genre == "git":
            _cloner(valeur, branche, brut)
        elif genre == "zip":
            with zipfile.ZipFile(Path(valeur).expanduser()) as z:
                z.extractall(brut)        # zipfile neutralise les « .. » et les chemins absolus
        else:
            brut = Path(valeur).expanduser()
        plan.source = _racine(brut)
        if plan.source.resolve() == cible.resolve():
            raise ValueError("La source est le dossier installé lui-même.")
        for p in sorted(plan.source.rglob("*")):
            rel = p.relative_to(plan.source)
            if p.is_symlink() or not p.is_file() or _ignore(rel):
                continue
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
                        and not _ignore(rel) and (cible / rel).is_file():
                    plan.supprimes.append(rel.as_posix())
        for rel in [*plan.nouveaux, *plan.modifies]:   # un .py cassé empêcherait Serena de redémarrer : refus ici
            if rel.endswith(".py") and not rel.startswith(("plugin_template/", "extension_template/", "legal/")):
                try:
                    compile((plan.source / rel).read_bytes(), rel, "exec")
                except (SyntaxError, ValueError) as e:
                    raise ValueError(f"Mise à jour refusée, erreur de syntaxe dans {rel} : {e}") from None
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
    """Écrit les seuls fichiers du plan. Dossier protégé (lecture seule ou root) : une seule élévation (sudo -n, sinon pkexec) ; la partition de
    chaque fichier touché est vérifiée et remontée en lecture-écriture si besoin, comme l'éditeur du .env (elle reste inscriptible)."""
    cible = Path(cible or plan.cible or INSTALL_DIR)
    demande = {"source": str(plan.source), "cible": str(cible),
               "copier": {**plan.nouveaux, **plan.modifies}, "supprimer": plan.supprimes}
    touches = [*demande["copier"], *plan.supprimes]
    if all(_inscriptible((cible / rel).parent) for rel in touches):
        maj_appliquer.appliquer(**demande)
        return
    pre = []
    if os.geteuid() != 0:
        sans_mdp = subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=5).returncode == 0 if shutil.which("sudo") else False
        pre = ["sudo", "-n"] if sans_mdp else ["pkexec"]
    code = Path(maj_appliquer.__file__).read_text(encoding="utf-8")
    r = subprocess.run(pre + [sys.executable, "-I", "-c", code], input=json.dumps(demande),
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        sortie = (r.stderr or r.stdout).strip()
        if "LECTURE_SEULE_NATURELLE:" in sortie:   # ex. média live ISO monté sur /run/initramfs/live
            raise RuntimeError(tf("serena_update.py:iso_lecture_seule", sortie.split("LECTURE_SEULE_NATURELLE:", 1)[1].splitlines()[0]))
        raise RuntimeError(sortie[-400:] or f"Autorisation refusée (code {r.returncode}).")


def redemarrer() -> None:
    """Relance le processus avec la même commande. execv garde le PID et n'émet pas le signal « shutdown » : pas de reboot."""
    os.execv(sys.executable, [sys.executable, *sys.orig_argv[1:]])
