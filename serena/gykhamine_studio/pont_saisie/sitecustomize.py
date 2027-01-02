"""Chargé au démarrage des scripts du canal : input() et getpass() deviennent un formulaire sur la page."""
import ast, builtins, getpass, json, linecache, os, re, sys, time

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


def enveloppe(cadre):
    """int(input(…)), float(input(…)) : {"genre": "nombre", "type", "vide"} ; str(input(…)) : {"genre": "texte"} ;
    None si la réponse n'est pas enveloppée."""
    try:
        code = cadre.f_code
        lignes = linecache.getlines(code.co_filename, cadre.f_globals)
        # une cellule peut contenir des « !commande » et « %magie » que Python ne sait pas lire
        arbre = ast.parse("".join(re.sub(r"^([ \t]*)[!%].*", r"\1pass", x) for x in lignes))
        appels = [n for n in ast.walk(arbre) if isinstance(n, ast.Call)
                  and getattr(n.func, "id", getattr(n.func, "attr", "")) in ("input", "getpass")]
        positions = list(code.co_positions())[cadre.f_lasti // 2] if hasattr(code, "co_positions") else None
        exact = [n for n in appels if (n.lineno, n.end_lineno, n.col_offset, n.end_col_offset) == positions]
        noeud = (exact or [n for n in appels if n.lineno <= cadre.f_lineno <= n.end_lineno])[0]
        parents = {f: p for p in ast.walk(arbre) for f in ast.iter_child_nodes(p)}
        vide = False
        while True:
            haut = parents.get(noeud)
            if (isinstance(haut, ast.Attribute) and haut.attr in ("strip", "lstrip", "rstrip", "replace")
                    and isinstance(parents.get(haut), ast.Call) and parents[haut].func is haut):
                noeud = parents[haut]          # float(input().replace(",", "."))
            elif isinstance(haut, ast.BoolOp) and isinstance(haut.op, ast.Or) and haut.values[0] is noeud:
                noeud, vide = haut, True       # int(input() or 5) : réponse vide permise
            else:
                break
        if isinstance(haut, ast.Call) and isinstance(haut.func, ast.Name) and haut.func.id in ("int", "float", "str") \
                and haut.args and haut.args[0] is noeud:
            if haut.func.id == "str":      # str(input()) : texte libre, quelle que soit la question
                return {"genre": "texte"}
            return {"genre": "nombre", "type": haut.func.id, "vide": vide}
    except Exception:       # source illisible : champ texte ordinaire
        pass
    return None


def _demander(invite, secret=False, cadre=None):
    invite = str(invite)
    print(invite, end="", flush=True)
    genre = analyser_invite(invite)
    if genre["genre"] != "appareil":
        genre = enveloppe(cadre) or genre
    demande = {**genre, "n": str(time.time_ns()), "invite": invite, "secret": secret}
    with open(_FICHIER + ".tmp", "w", encoding="utf-8") as f:
        json.dump(demande, f)
    os.replace(_FICHIER + ".tmp", _FICHIER)
    ligne = sys.stdin.readline()
    if not ligne:
        raise EOFError
    reponse = ligne.rstrip("\n")
    if reponse.startswith("\0"):           # réponse sur plusieurs lignes : transmise en JSON (canal.repondre)
        reponse = json.loads(reponse[1:])
    print("***" if secret else reponse, flush=True)
    return reponse


if _FICHIER:
    builtins.input = lambda invite="": _demander(invite, cadre=sys._getframe(1))
    getpass.getpass = lambda prompt="Password: ", stream=None, **_: _demander(prompt, True, sys._getframe(1))
