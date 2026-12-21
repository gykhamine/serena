"""parametres_script — trouve les paramètres qu'un script Python attend en ligne de commande (argparse, sys.argv),
par lecture AST seule : le script n'est ni modifié ni exécuté. Sans GTK."""
import ast, shlex
from pathlib import Path


def _lit(n, defaut=None):
    try:
        return ast.literal_eval(n)
    except Exception:
        return defaut


def _est_argv(n):
    return isinstance(n, ast.Attribute) and n.attr == "argv" and isinstance(n.value, ast.Name) and n.value.id == "sys"


def _champ(nom, **kw):
    c = dict(nom=nom, genre="texte", option=None, requis=False, defaut=None, aide="", choix=None,
             multiple=False, repeter=False, commande=None, secret=False)
    c.update(kw)
    c["secret"] = any(m in c["nom"].lower() for m in ("password", "passwd", "mot_de_passe", "mdp", "secret", "token"))
    return c


def _argparse(arbre):
    champs, commandes, objets = [], [], {}   # objets : variable -> sous-commande à laquelle elle appartient
    appels = []
    for n in ast.walk(arbre):
        valeur = n.value if isinstance(n, (ast.Assign, ast.Expr)) else None
        if isinstance(valeur, ast.Call) and isinstance(valeur.func, ast.Attribute):
            appels.append((valeur.lineno, n, valeur))
    for _, noeud, appel in sorted(appels, key=lambda a: a[0]):
        methode, objet = appel.func.attr, getattr(appel.func.value, "id", None)
        kw = {k.arg: k.value for k in appel.keywords if k.arg}
        cible = noeud.targets[0].id if isinstance(noeud, ast.Assign) and isinstance(noeud.targets[0], ast.Name) else None
        if methode == "add_parser" and appel.args and isinstance(_lit(appel.args[0]), str):
            commandes.append(_lit(appel.args[0]))
            if cible:
                objets[cible] = commandes[-1]
        elif methode in ("add_argument_group", "add_mutually_exclusive_group") and cible:
            objets[cible] = objets.get(objet)
        elif methode == "add_argument":
            noms = [_lit(a) for a in appel.args]
            if not noms or not all(isinstance(x, str) for x in noms):
                continue
            action, nargs = _lit(kw.get("action")), _lit(kw.get("nargs"))
            if action is None and "action" in kw:
                action = getattr(kw["action"], "attr", None)
            if action in ("help", "version"):
                continue
            option = next((x for x in noms if x.startswith("--")), noms[0]) if noms[0].startswith("-") else None
            champ = _champ(
                (option or noms[0]).lstrip("-"), option=option, commande=objets.get(objet),
                aide=str(_lit(kw.get("help"), "") or "").replace("%%", "%"), defaut=_lit(kw.get("default")),
                requis=bool(_lit(kw.get("required"))) if option else nargs not in ("?", "*"),
                multiple=nargs in ("+", "*") or isinstance(nargs, int),
                repeter=action in ("append", "extend"))
            choix = _lit(kw.get("choices"))
            if action in ("store_true", "store_false", "store_const"):
                champ["genre"] = "drapeau"
            elif action == "BooleanOptionalAction":
                champ.update(genre="bascule", choix=[option, "--no-" + option[2:]])
            elif action == "count":
                champ["genre"] = "compteur"
            elif choix:
                champ.update(genre="choix", choix=[str(x) for x in choix])
            champs.append(champ)
    return champs, commandes


def _sys_argv(arbre):
    indices, libre, noms, teste_longueur = set(), False, {}, False
    lus = set()
    for n in ast.walk(arbre):
        if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "len" and n.args and _est_argv(n.args[0]):
            teste_longueur = True
            lus.add(id(n.args[0]))
        elif isinstance(n, ast.Subscript) and _est_argv(n.value):
            lus.add(id(n.value))
            i = _lit(n.slice)
            if isinstance(i, int):
                if i > 0:
                    indices.add(i)
            elif isinstance(n.slice, ast.Slice):
                libre = True
        elif isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
            for s in ast.walk(n.value):   # nom = sys.argv[1], nom = int(sys.argv[2]) if ... else 3
                if isinstance(s, ast.Subscript) and _est_argv(s.value) and isinstance(_lit(s.slice), int):
                    noms.setdefault(_lit(s.slice), n.targets[0].id)
    champs = [_champ(noms.get(i, f"argument {i}"), requis=not teste_longueur) for i in range(1, max(indices, default=0) + 1)]
    return champs, libre


def analyser(path):
    """-> None si le script n'attend rien (ou est illisible), sinon {"champs", "commandes", "libre"}."""
    try:
        arbre = ast.parse(Path(path).read_bytes())
    except (OSError, SyntaxError, ValueError):
        return None   # Python affichera lui-même l'erreur à l'exécution
    imports = {a.name for n in ast.walk(arbre) if isinstance(n, ast.Import) for a in n.names}
    imports |= {n.module for n in ast.walk(arbre) if isinstance(n, ast.ImportFrom)}
    champs, commandes, libre = [], [], False
    if "argparse" in imports:
        champs, commandes = _argparse(arbre)
    if not champs and not commandes:
        champs, libre = _sys_argv(arbre)
    if not (champs or commandes or libre):
        return None
    return {"champs": champs, "commandes": commandes, "libre": libre}


def construire(champs, valeurs, commande=None, extra=""):
    """champs + valeurs saisies (même ordre : str, ou bool pour un drapeau) -> liste d'arguments.
    ValueError((code, nom)) si un champ requis manque, ou si la saisie est mal formée."""
    avant, apres, trou = [], [], None
    for c, v in zip(champs, valeurs):
        if c["commande"] not in (None, commande):
            continue
        sortie = avant if c["commande"] is None else apres
        if c["genre"] == "drapeau":
            if v:
                sortie.append(c["option"])
            continue
        v = v if c["secret"] else v.strip()
        if not v:
            if c["requis"]:
                raise ValueError(("requis", c["nom"]))
            if not c["option"]:
                trou = c["nom"]
            continue
        if c["genre"] == "bascule":
            sortie.append(v)
            continue
        if c["genre"] == "compteur":
            if not v.isdigit():
                raise ValueError(("invalide", c["nom"]))
            sortie += [c["option"]] * int(v)
            continue
        try:
            parts = shlex.split(v) if c["multiple"] or c["repeter"] else [v]
        except ValueError:
            raise ValueError(("invalide", c["nom"])) from None
        if not c["option"]:
            if trou:   # sinon la valeur glisserait à la place du champ vide
                raise ValueError(("requis", trou))
            sortie += parts
        elif c["repeter"] and not c["multiple"]:
            sortie += [f"{c['option']}={p}" if c["option"].startswith("--") else c["option"] + p for p in parts]
        elif len(parts) == 1 and parts[0].startswith("-") and c["option"].startswith("--"):
            sortie.append(f"{c['option']}={parts[0]}")
        else:
            sortie += [c["option"], *parts]
    try:
        libres = shlex.split(extra)
    except ValueError:
        raise ValueError(("invalide", "arguments")) from None
    return avant + ([commande] if commande else []) + apres + libres
