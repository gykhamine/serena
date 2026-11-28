#!/usr/bin/env python3
"""Inventaire des `pass` du projet : trouve les gestionnaires d'exception qui avalent l'erreur (`except ...: pass`), les classe par forme
et par type d'exception, et en déduit le motif (regex) commun. Lecture seule. Réutilisé par patchs/pass_patch.py (une seule implémentation).
Usage : python3 patchs/pass_inventaire.py"""
import ast, collections, re, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
HORS = {"patchs", "scripts", "tests", "base_projects", "__pycache__"}  # outils et tests autonomes : pas de signalement dans l'interface
# Fichiers du chemin de signalement lui-même (config.global_log/console, notifier) : journal seul, jamais de notification ni d'écriture console ici.
CHEMIN = {"config.py", "notifications.py"}
# Exceptions attendues, qui servent de flux de contrôle (module absent, import/version facultatifs, dialogue fermé sans choix, file vide, saisie de code en cours, processus déjà disparu) : jamais une faille.
ATTENDUES = re.compile(r"\b(ImportError|ModuleNotFoundError|StopIteration|StopAsyncIteration|KeyboardInterrupt|SystemExit|GeneratorExit|CancelledError|"
                       r"Empty|ProcessLookupError|_Remplace|GLib\.Error|SyntaxError|LogicSyntaxError|NativeSyntaxError)\b")
# Un `pass` seul dans un gestionnaire, qu'il soit sur sa ligne (forme A) ou après les deux-points (forme B), avec ou sans commentaire final.
MOTIF = re.compile(r"^(?P<tete>[ \t]*except\b[^\n]*:)(?:[ \t]*(?P<b>pass)\b|(?:[ \t]*#[^\n]*)?\n(?:[ \t]*(?:#[^\n]*)?\n)*[ \t]*(?P<a>pass)\b)", re.M)


def fichiers():
    return [p for p in sorted(RACINE.rglob("*.py")) if not HORS & set(p.relative_to(RACINE).parts)]


def gestionnaires(p: Path):
    """Les gestionnaires dont le corps est un seul `pass` : (nœud except, nœud pass). Syntaxe invalide : fichier ignoré."""
    try:
        arbre = ast.parse(p.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return
    for t in ast.walk(arbre):
        for n in (t.handlers if isinstance(t, ast.Try) else []):
            if len(n.body) == 1 and isinstance(n.body[0], ast.Pass):
                yield n, n.body[0], t


def sondage(t: ast.Try) -> bool:
    """Le `try` teste une dépendance facultative (import, gi.require_version) : l'échec est la réponse, pas une erreur."""
    return any(isinstance(x, (ast.Import, ast.ImportFrom)) or getattr(x, "attr", "") == "require_version" for b in t.body for x in ast.walk(b))


def action(p: Path, h: ast.ExceptHandler, t: ast.Try):
    """Fonction d'erreurs.py qui remplace le `pass` : signaler_erreur (notification + terminal + Console + journal) pour une erreur
    inattendue ; journaliser_erreur (journal seul, en arrière-plan) pour les cas conservés silencieux : essais d'import/version,
    erreurs attendues, chemin de signalement. None : fichier d'erreurs.py lui-même."""
    if p.name == "erreurs.py":
        return None
    return "journaliser_erreur" if p.name in CHEMIN or sondage(t) or ATTENDUES.search(ast.unparse(h.type) if h.type else "") else "signaler_erreur"


def main():
    forme, a_signaler, journal, dossiers = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    total_pass = 0
    for p in fichiers():
        src = p.read_text(encoding="utf-8")
        total_pass += len(re.findall(r"^[ \t]*pass\b", src, re.M))
        n_motif = len(MOTIF.findall(src))
        gs = list(gestionnaires(p))
        if n_motif != len(gs):
            print(f"ECART regex/AST : {p.relative_to(RACINE)} regex={n_motif} ast={len(gs)} (texte de code généré dans une chaîne : l'AST fait foi)")
        for h, ps, tr in gs:
            forme["B  except X: pass (même ligne)" if ps.lineno == h.lineno else "A  except X:⏎    pass"] += 1
            t, a = ast.unparse(h.type) if h.type else "<nu>", action(p, h, tr)
            if a == "signaler_erreur":
                a_signaler[t] += 1
            elif a:
                journal[f"{t}  [{'chemin' if p.name in CHEMIN else 'sondage' if sondage(tr) else 'attendue'}]"] += 1
            if a:
                dossiers[p.relative_to(RACINE).parts[0] if len(p.relative_to(RACINE).parts) > 1 else "(racine)"] += 1
    print(f"`pass` au total : {total_pass} ; avalent une exception : {sum(forme.values())} ; autres (corps vides légitimes) : {total_pass - sum(forme.values())}")
    print("\nMotif commun (re.M) :\n" + MOTIF.pattern)
    print("\nFormes :", *(f"  {k} : {v}" for k, v in sorted(forme.items())), sep="\n")
    print(f"\nsignaler_erreur (notification + terminal + Console + journal) : {sum(a_signaler.values())}", *(f"  {k} : {v}" for k, v in a_signaler.most_common()), sep="\n")
    print(f"\njournaliser_erreur (journal seul, silencieux) : {sum(journal.values())}", *(f"  {k} : {v}" for k, v in journal.most_common()), sep="\n")
    print("\nPar dossier :", *(f"  {k} : {v}" for k, v in dossiers.most_common()), sep="\n")


if __name__ == "__main__":
    sys.exit(main())
