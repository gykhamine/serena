#!/usr/bin/env python3
"""activer_session_auto.py — ouverture de session automatique de GDM (sans elle, rien ne démarre après une coupure de courant).

Usage (droits administrateur) : sudo python3 scripts/activer_session_auto.py [--utilisateur NOM] [--fichier /etc/gdm/custom.conf] [--retirer]
Écrit AutomaticLoginEnable=True et AutomaticLogin=<utilisateur> dans la section [daemon] ; les autres lignes et les commentaires sont conservés ;
une copie du fichier d'origine est gardée une fois (<fichier>.gscode.bak) ; relancer le script ne change rien (idempotent). --retirer enlève ces deux lignes.
Pris en compte à la prochaine ouverture de session GDM. Ne touche à rien d'autre ; jamais pour root."""
from __future__ import annotations
import argparse, getpass, os, re, shutil, sys
from pathlib import Path

_CLES = re.compile(r"^\s*AutomaticLogin(Enable)?\s*=", re.IGNORECASE)
_SECTION = re.compile(r"^\s*\[([^\]]*)\]\s*$")


def appliquer(texte: str, utilisateur: str = "", retirer: bool = False) -> str:
    """Texte d'un custom.conf avec la session automatique activée (ou retirée) dans [daemon]."""
    lignes, debut, fin = texte.splitlines(), None, None
    for i, l in enumerate(lignes):
        m = _SECTION.match(l)
        if m and debut is None and m.group(1).strip().lower() == "daemon":
            debut = i
        elif m and debut is not None and fin is None:
            fin = i
    if debut is None:
        lignes += ([""] if lignes and lignes[-1].strip() else []) + ["[daemon]"]
        debut, fin = len(lignes) - 1, len(lignes)
    fin = len(lignes) if fin is None else fin
    corps = [l for l in lignes[debut + 1:fin] if not _CLES.match(l)]
    ajout = [] if retirer else ["AutomaticLoginEnable=True", f"AutomaticLogin={utilisateur}"]
    return "\n".join(lignes[:debut + 1] + ajout + corps + lignes[fin:]) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--utilisateur", default=os.environ.get("SUDO_USER") or getpass.getuser())
    ap.add_argument("--fichier", default="/etc/gdm/custom.conf")
    ap.add_argument("--retirer", action="store_true")
    a = ap.parse_args(argv)
    if not a.retirer and a.utilisateur in ("", "root"):
        print("Refusé : jamais d'ouverture de session automatique pour root.", file=sys.stderr)
        return 2
    f = Path(a.fichier)
    try:
        ancien = f.read_text(encoding="utf-8") if f.exists() else ""
        nouveau = appliquer(ancien, a.utilisateur, a.retirer)
        if nouveau == ancien:
            print("Déjà à jour :", f)
            return 0
        bak = f.with_name(f.name + ".gscode.bak")
        if f.exists() and not bak.exists():
            shutil.copy2(f, bak)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f.name + ".tmp")
        tmp.write_text(nouveau, encoding="utf-8")
        shutil.copymode(f, tmp) if f.exists() else os.chmod(tmp, 0o644)
        os.replace(tmp, f)
    except OSError as e:
        print(f"Impossible d'écrire {f} ({e}) — relancer avec sudo.", file=sys.stderr)
        return 1
    print(("Session automatique retirée" if a.retirer else f"Session automatique activée pour {a.utilisateur}") + f" : {f} (copie : {bak.name if f.exists() else '-'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
