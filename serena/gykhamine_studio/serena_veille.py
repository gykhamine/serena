"""serena_veille.py — Veille de la source GitHub de Serena (module pur, sans GTK).

Tant que Serena tourne et que la machine est connectée, un thread d'arrière-plan regarde la branche du dépôt réglé dans la mise à jour de Serena
(source « Dépôt Git / GitHub », réglages serena_update_repo / serena_update_branch). Deux étapes :
  1. regard léger : `git ls-remote` donne le commit de tête de la branche, sans rien télécharger ;
  2. si ce commit est nouveau (ou au premier regard après le démarrage), comparaison réelle avec le code installé : serena_update.analyser (clone
     superficiel, sha256 fichier par fichier, aucune écriture). S'il y a au moins un fichier nouveau, modifié ou à supprimer, `on_update` est appelé
     UNE fois pour ce commit ; le même commit n'est jamais signalé deux fois pendant la session.
Hors ligne, dépôt inaccessible ou erreur passagère : aucune alerte, nouvelle tentative automatique (délai croissant, jamais plus long que
l'intervalle réglé) ; le problème n'est journalisé qu'une fois, le retour à la normale aussi.

Mise à jour forcée (maj_auto.py) : si le dépôt porte .use/maj_auto à « true », elle est installée 10 minutes après le signalement, dès que la
connexion répond et que rien ne s'y oppose (nouvel essai chaque minute sinon).

Réglages (config) : serena_veille_actif (True par défaut), serena_veille_intervalle (secondes entre deux regards, 900 par défaut).
Lus à chaque tour : un changement s'applique sans redémarrer. Tous les messages passent par l'i18n (clés « serena_veille.py:… »)."""
from __future__ import annotations

import shutil
import subprocess
import threading
import time
from pathlib import Path

from . import github_source, maj_auto, maj_choix, serena_update as maj
from .i18n import t, tf

K = "serena_veille.py:"
INTERVALLE_DEFAUT = 900.0   # secondes
PREMIER_REGARD = 20.0       # laisse l'application finir de démarrer
RETRAIT_BASE = 60.0         # premier délai après un échec, doublé à chaque échec consécutif (jamais au-delà de l'intervalle réglé)


def tete_distante(depot: str, branche: str = "") -> str:
    """Commit de tête de la branche (ou de HEAD si `branche` est vide) via `git ls-remote`. RuntimeError si injoignable ou introuvable."""
    git = shutil.which("git")
    if not git:
        raise FileNotFoundError(t(K + "sans_git"))
    spec = github_source.parse(depot)
    from . import git_support
    cmd = [git, "ls-remote", "--", spec.clone_url, *([branche, f"refs/heads/{branche}"] if branche else ["HEAD"])]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, env=git_support.clone_env(git, False))
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout or "").strip()[-300:] or t(K + "introuvable"))
    lignes = [l.split("\t", 1) for l in r.stdout.splitlines() if "\t" in l]
    if not lignes:
        raise RuntimeError(t(K + "introuvable"))
    if branche:   # une étiquette peut porter le même nom : la branche l'emporte
        lignes.sort(key=lambda x: x[1] != f"refs/heads/{branche}")
    return lignes[0][0].strip()


def _nombre_positif(valeur, defaut: float) -> float:
    try:
        v = float(valeur)
    except (TypeError, ValueError):
        return defaut
    return v if v > 0 else defaut


class Veille(threading.Thread):
    """Regarde le dépôt en continu ; `on_update(resume: dict)` est appelé depuis ce thread (à l'appelant de revenir sur le thread GTK).
    resume = {"sha", "nouveaux", "modifies", "supprimes" (nombres de fichiers), "auto" (installation forcée prévue)}.
    Installation forcée seulement si `on_force(cible)` est fourni ; `occupe()` renvoie la raison d'attendre ("" : libre)."""

    def __init__(self, app, on_update, on_force=None, occupe=None):
        super().__init__(daemon=True, name="serena-veille")
        self.app, self.on_update = app, on_update
        self.on_force, self.occupe = on_force, occupe
        self.delai = maj_auto.DELAI
        self._echeance, self._attente_loggee = None, ""
        self._stop_evt = threading.Event()
        self._dernier = None        # dernier commit examiné pendant cette session
        self._echecs = 0
        self._panne = False         # un problème est déjà journalisé : pas de répétition tant qu'il dure
        self._resume, self._generation = None, maj.APPLIQUEES

    def stop(self) -> None:
        self._stop_evt.set()

    # -- réglages --------------------------------------------------------------------------------------------------------------------------
    def _cfg(self) -> dict:
        return getattr(self.app, "config", None) or {}

    def _intervalle(self) -> float:
        return _nombre_positif(self._cfg().get("serena_veille_intervalle"), INTERVALLE_DEFAUT)

    def _source(self):
        """(dépôt, branche, cible) si la veille est active et qu'une source Git est réglée ; sinon None."""
        cfg = self._cfg()
        if cfg.get("serena_veille_actif") is False or cfg.get("serena_update_source") != "git":
            return None
        depot = (cfg.get("serena_update_repo") or "").strip()
        if not depot:
            return None
        return depot, (cfg.get("serena_update_branch") or "").strip(), (cfg.get("serena_update_cible") or "").strip() or maj.INSTALL_DIR

    def _log(self, msg: str) -> None:
        try:
            from .config import global_log
            global_log(msg)
        except Exception:
            pass

    # -- état (veilleuse de la page mobile) ----------------------------------------------------------------------------------------------------
    def noter(self, resume) -> None:
        """Résultat d'un examen (None : à jour), qu'il vienne de la veille ou d'une vérification demandée."""
        self._resume, self._generation = resume, maj.APPLIQUEES

    def etat(self):
        """Résumé de la mise à jour en attente, sinon None. Ne touche ni au réseau ni au disque."""
        if self._generation != maj.APPLIQUEES or self._source() is None:
            return None
        return self._resume

    # -- un tour ---------------------------------------------------------------------------------------------------------------------------
    def _tour(self) -> None:
        if self._generation != maj.APPLIQUEES:   # mise à jour installée entre-temps : on réexamine
            self._dernier = None
            self._echeance = None
            self.noter(None)
        src = self._source()
        if src is None:
            self._resume = None
            self._echeance = None
            self._dernier = None   # réglages changés ou veille coupée : on repart d'un regard complet au retour
            return
        depot, branche, cible = src
        if self._echeance is not None and time.monotonic() >= self._echeance:
            self._forcer(depot, branche, cible)
            return
        sha = tete_distante(depot, branche)
        if sha == self._dernier:
            return
        deja = list(self._cfg().get("serena_update_conserves") or [])
        omis = maj_choix.omis_de(self._cfg(), cible)
        try:
            plan = maj.analyser("git", depot, branche, Path(cible), deja, omis)
        except ValueError as e:   # source inutilisable tant que ce commit reste en tête (ex. .py cassé) : inutile de recloner en boucle
            self._dernier = sha
            self._echeance = None
            self.noter(None)
            self._log(tf(K + "echec_analyse", e))
            return
        try:
            resume = {"sha": sha, "nouveaux": len(plan.nouveaux), "modifies": len(plan.modifies), "supprimes": len(plan.supprimes),
                      "auto": self.on_force is not None and maj_auto.autorisee(plan.source)}
            disponible = not plan.vide
        finally:
            plan.nettoyer()
        self._dernier = sha
        self.noter(resume if disponible else None)
        if not (disponible and resume["auto"]):
            self._echeance = None
        elif self._echeance is None:   # des commits rapprochés ne repoussent pas l'échéance déjà annoncée
            self._echeance = time.monotonic() + self.delai
        if disponible:
            self.on_update(resume)

    def _forcer(self, depot: str, branche: str, cible) -> None:
        """Échéance atteinte. Une erreur de réseau remonte à run() : l'échéance reste, on réessaie."""
        cfg = self._cfg()
        plan = maj.analyser("git", depot, branche, Path(cible), list(cfg.get("serena_update_conserves") or []), maj_choix.omis_de(cfg, cible))
        try:
            if plan.vide or not maj_auto.autorisee(plan.source):   # déjà à jour, ou autorisation retirée entre-temps
                self._echeance, self._dernier = None, None
                return
            ecrits = dict(cfg.get("serena_maj_auto_ecrits") or {})
            raison = maj_auto.obstacle(plan, ecrits) or (self.occupe() if self.occupe else "")
            if raison:
                self._echeance = time.monotonic() + RETRAIT_BASE
                if raison != self._attente_loggee:
                    self._attente_loggee = raison
                    self._log(tf(K + "attente", t(K + "raison_" + raison)))
                return
            self._echeance, self._attente_loggee = None, ""
            try:
                maj.appliquer(plan)
            except Exception as e:   # échec d'écriture : pas de boucle, la mise à jour reste proposée
                self._log(tf(K + "echec_force", str(e) or type(e).__name__))
                return
            ecrits.update({**plan.nouveaux, **plan.modifies})
            self._retenir(ecrits)
            self.noter(None)
            self.on_force(plan.cible)
        finally:
            plan.nettoyer()

    def _retenir(self, ecrits: dict) -> None:
        try:
            self._cfg()["serena_maj_auto_ecrits"] = ecrits
            from .database import save_config
            db = self._cfg().get("db_path")
            save_config({"serena_maj_auto_ecrits": ecrits, **({"db_path": db} if db else {})})
        except Exception:
            self._log(t(K + "non_memorise"))

    def run(self) -> None:
        src = self._source()
        if src:
            self._log(tf(K + "demarree", src[0], int(self._intervalle())))
        attente = PREMIER_REGARD
        while not self._stop_evt.wait(attente):
            try:
                self._tour()
            except FileNotFoundError as e:   # git absent : rien à surveiller sans lui
                self._log(str(e))
                return
            except Exception as e:           # hors ligne, dépôt privé sans accès, délai dépassé… : on réessaie, sans alerte
                self._echecs += 1
                if not self._panne:
                    self._panne = True
                    self._log(tf(K + "injoignable", str(e) or type(e).__name__))
                attente = min(self._intervalle(), RETRAIT_BASE * 2 ** (self._echecs - 1))
                continue
            if self._panne:
                self._panne = False
                self._log(t(K + "reconnecte"))
            self._echecs = 0
            attente = self._intervalle()
            if self._echeance is not None:
                attente = min(attente, max(1.0, self._echeance - time.monotonic()))


def demarrer(app, on_update, on_force=None, occupe=None) -> Veille:
    """Lance la veille (thread démon) et la renvoie (stop() pour l'arrêter)."""
    v = Veille(app, on_update, on_force, occupe)
    v.start()
    return v
