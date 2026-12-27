"""Chargé au démarrage des scripts du canal : input() et getpass() deviennent un formulaire sur la page."""
import builtins, getpass, json, os, re, sys, time

_FICHIER = os.environ.get("SERENA_DEMANDE")


def analyser_invite(invite):
    """genre : oui_non (avec les deux réponses attendues), chemin, texte ou appareil."""
    if invite.startswith("[appareil] "):       # demander_appareil() de canal.FONCTION
        try:
            return {**json.loads(invite[11:]), "genre": "appareil"}
        except (ValueError, TypeError):
            pass
    m = re.search(r"\b(oui|o|yes|y)\s*/\s*(non|no|n)\b", invite, re.I)
    if m:
        return {"genre": "oui_non", "oui": m[1].lower(), "non": m[2].lower()}
    if re.match(r"\s*(confirm|continuer|voulez|souhaitez|are you sure|do you)", invite, re.I):
        anglais = re.match(r"\s*(are|do)\b", invite, re.I)
        return {"genre": "oui_non", "oui": "yes" if anglais else "oui", "non": "no" if anglais else "non"}
    chemin = re.search(r"\b(chemin|fichier|file|path)\b", invite, re.I) or (      # « Nom du dossier » reste un texte
        re.search(r"\b(dossier|répertoire|folder|directory|emplacement)\b", invite, re.I)
        and not re.search(r"\b(nom|name)\b", invite, re.I))
    # « Votre image : » demande aussi un fichier ; « Largeur de l'image » reste un texte
    media = re.search(r"\b(image|photo|logo|vid[ée]o|audio|pdf|csv|excel|zip|document)s?\b", invite, re.I) and not re.search(
        r"\b(nom|name|titre|title|largeur|hauteur|width|height|taille|size|nombre|number|combien|format|qualit[ée]|quality)\b", invite, re.I)
    return {"genre": "chemin" if chemin or media else "texte"}


def _demander(invite, secret=False):
    invite = str(invite)
    print(invite, end="", flush=True)
    demande = {**analyser_invite(invite), "n": str(time.time_ns()), "invite": invite, "secret": secret}
    with open(_FICHIER + ".tmp", "w", encoding="utf-8") as f:
        json.dump(demande, f)
    os.replace(_FICHIER + ".tmp", _FICHIER)
    ligne = sys.stdin.readline()
    if not ligne:
        raise EOFError
    reponse = ligne.rstrip("\n")
    print("***" if secret else reponse, flush=True)
    return reponse


if _FICHIER:
    builtins.input = lambda invite="": _demander(invite)
    getpass.getpass = lambda prompt="Password: ", stream=None, **_: _demander(prompt, True)
