#!/usr/bin/env python3
"""verifier_i18n_affiche.py — échoue (code 1) s'il reste du français AFFICHÉ en dur dans agentgy.

Contrôle (engine/ de base_projects/agentgy) :
  * HTML : attributs data-guide/title/placeholder/alt/aria-label/data-tip/data-title en français ;
           texte entre balises (hors {% %}, {{ }}, <script>, <style>) en français ;
  * JS   : mêmes attributs dans les gabarits ; chaînes passées à toast/alert/confirm/prompt/
           notifier*/afficherErreur/setTitle… en français, non enveloppées dans tj().
Exclus : migrations, tests, vendor, marque*/personnalisation (thème), nom « Agent GY » et slogan.
  * GTK (app/, widgets/, racine du paquet) : chaîne française passée à une méthode/constructeur
           d'affichage (Label, Button, set_label, toast, dialogues, tooltips…) hors t()/tf()/tl()/td().
Usage : python3 scripts/verifier_i18n_affiche.py [chemin_agentgy]   (0 = propre, 1 = reste du français)
"""
import ast, os, re, sys

RACINE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base_projects", "agentgy")
ENG = os.path.join(RACINE, "engine")
EXCL = ("migrations", "tests", "vendor", "marque", "personnalisation", ".min.", "i18n_defaults", ".bak")
PROT = ("agent gy", "plateforme de gestion de données")
FR = re.compile(r"[àâçéèêëîïôûùüÿœ]|\b(le|la|les|des|une|vos|votre|pour|avec|dans|ajouter|supprimer|ouvrir|fermer|nom|choisir|cliquez|saisir|aucun\w*|erreur|impossible|ce|cette|ces|ne|pas|qui|que|est|sont|sur|sans|aux|vous|nous|mot de passe|annuler|reprendre|terminer|ramener|nouvel|nouveau|moteurs|journal|identifiant|facultatif|valeur|cible|depuis|serveur|exemple|projets?|dossiers?|fichiers?|enregistrer|appliquer|rechercher|supprim\w+|ouvr\w+|lancer|arr[eê]ter|activer|d[eé]sactiver|automatique|statique|manuel|uniquement|disponible|adresse)\b", re.I)
ATTR = re.compile(r'(?<![\w-])(data-guide|title|placeholder|alt|aria-label|data-tip|data-title)=\\?"([^"<>{}$]{3,}?)\\?"')
APPEL = re.compile(r'\b(toast|alert|confirm|prompt|notifier\w*|afficherErreur|afficherMessage|setTitle)\(\s*(["\'])((?:(?!\2).){4,})\2')
TEXTE = re.compile(r">([^<>{}%$]{4,}?)<")

def francais(t):
    t = t.strip()
    return bool(re.search(r"[A-Za-zÀ-ÿ]{3,}", t)) and bool(FR.search(t)) and not any(p in t.lower() for p in PROT)

GTK_EXCL = ("base_projects", "migrations", "tests", "patchs", "scripts", "experience", "etape", "docs",
            "documentation_officielle", "log_de_maintenace", "i18n_defaults", "__pycache__", "legal", "architecture")
_GTK_LOG = ("t", "tl", "tf", "td", "_", "print", "debug", "info", "warning", "error", "exception", "critical", "getLogger")
_GTK_AFF = re.compile(r"toast|dialog|label|title|tooltip|heading|body|response|subtitle|placeholder|markup|button|statuspage|notify|message|text", re.I)


_GTK_KW = {"label", "title", "subtitle", "tooltip_text", "tooltip_markup", "placeholder_text", "heading",
           "body", "description", "markup"}


def _txt_fr(n):
    """Texte statique d'un nœud chaîne (Constant) ou f-string (JoinedStr), sinon None."""
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return n.value
    if isinstance(n, ast.JoinedStr):
        return " ".join(v.value for v in n.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
    return None


def candidats_gtk(racine, niveau_module=False):
    """[(chemin, nœud)] : chaînes (Constant) et f-strings (JoinedStr, y compris sur plusieurs lignes) françaises
    affichées en dur : passées à un constructeur/méthode d'affichage OU données à un argument nommé d'affichage
    (title=, label=, subtitle=, tooltip_text=, ...). Par défaut DANS une fonction (le niveau module/classe est évalué
    à l'import, avant le choix de la langue : `niveau_module=True` ne renvoie QUE ceux-là, pour les signaler).
    Exclus : comparaison, clé de dict, indice, journaux, partie statique d'une f-string déjà comptée."""
    out = []
    racine = os.path.normpath(racine)
    for r, _, fs in os.walk(racine):
        if any(x in os.path.relpath(r, racine) for x in GTK_EXCL): continue
        for fn in fs:
            if not fn.endswith(".py"): continue
            p = os.path.join(r, fn)
            try: tree = ast.parse(open(p, encoding="utf-8").read())
            except Exception: continue
            par = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
            for n in ast.walk(tree):
                txt = _txt_fr(n)
                if txt is None or len(txt) < 3: continue
                if isinstance(par.get(n), (ast.JoinedStr, ast.FormattedValue)): continue  # morceau d'une f-string
                if not (FR.search(txt) and re.search(r"[A-Za-zÀ-ÿ]{3,}", txt)): continue
                if " " not in txt and ":" in txt: continue  # clé de catalogue déjà passée à une fonction qui traduit
                q = par.get(n)
                if isinstance(q, (ast.Expr, ast.Compare, ast.Subscript)) or (isinstance(q, ast.Dict) and n in q.keys): continue
                aff = infn = False
                while q is not None and not isinstance(q, ast.Module):
                    if isinstance(q, (ast.FunctionDef, ast.AsyncFunctionDef)): infn = True; break
                    if isinstance(q, ast.ClassDef): break
                    if isinstance(q, ast.keyword) and q.arg in _GTK_KW: aff = True
                    if isinstance(q, (ast.List, ast.Tuple)) and isinstance(par.get(q), ast.BoolOp): aff = True  # `x or ["texte"]`
                    if isinstance(q, ast.Call):
                        nom = q.func.attr if isinstance(q.func, ast.Attribute) else getattr(q.func, "id", "")
                        if nom in _GTK_LOG or nom.startswith(("log", "write")) or nom in ("get", "setdefault", "getenv"): aff = False; break  # write_text : contenu de fichier, pas affichage
                        if _GTK_AFF.search(nom) or nom in ("Label", "Button", "set_buttons") or "StringList" in ast.unparse(q.func): aff = True
                    q = par.get(q)
                if aff and (not infn) == niveau_module: out.append((p, n))
            # frères : si un item d'une liste est français, les autres items de la MÊME liste le sont aussi
            # (« Local (127.0.0.1) » à côté de « Réseau (…) ») — sinon la liste s'afficherait mi-traduite
            deja = {id(x) for pp, x in out if pp == p}
            for pp, x in [o for o in out if o[0] == p]:
                lst = par.get(x)
                if isinstance(lst, (ast.List, ast.Tuple)) and not isinstance(par.get(lst), ast.BoolOp) or isinstance(lst, (ast.List, ast.Tuple)):
                    for e in lst.elts:
                        if (isinstance(e, ast.Constant) and isinstance(e.value, str) and id(e) not in deja
                                and re.search(r"[A-Za-zÀ-ÿ]{3,}", e.value) and not re.fullmatch(r"[a-z0-9_./:-]+", e.value)):
                            out.append((p, e)); deja.add(id(e))
    return out


def main():
    trouves = []
    for r, _, fs in os.walk(ENG):
        if any(x in r for x in EXCL): continue
        for fn in fs:
            ext = fn.rsplit(".", 1)[-1]
            if ext not in ("html", "js") or any(x in fn for x in EXCL): continue
            p = os.path.join(r, fn); rel = os.path.relpath(p, RACINE)
            src = open(p, encoding="utf-8", errors="ignore").read()
            if ext == "html":
                nu = re.sub(r"<(script|style)\b.*?</\1>", lambda m: re.sub(r"[^\n]", " ", m.group(0)), src, flags=re.S | re.I)
                nu = re.sub(r"<!--.*?-->|\{#.*?#\}", lambda m: re.sub(r"[^\n]", " ", m.group(0)), nu, flags=re.S)
            else:
                nu = src
            for i, l in enumerate(nu.split("\n"), 1):
                for m in ATTR.finditer(l):
                    if francais(m.group(2)): trouves.append((rel, i, "attribut", m.group(2)))
                if ext == "js":
                    for m in APPEL.finditer(l):
                        if francais(m.group(3)): trouves.append((rel, i, "appel JS", m.group(3)))
                else:
                    for m in TEXTE.finditer(l):
                        if francais(m.group(1)): trouves.append((rel, i, "texte", m.group(1)))
    gtk_racine = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    if len(sys.argv) <= 1:
        for p, n in candidats_gtk(gtk_racine):
            trouves.append((os.path.relpath(p, gtk_racine), n.lineno, "GTK", _txt_fr(n)))
    for rel, i, kind, t in trouves:
        print(f"{rel}:{i} [{kind}] {t.strip()[:80]}")
    print(f"\n{len(trouves)} texte(s) français affiché(s) en dur.")
    return 1 if trouves else 0

if __name__ == "__main__":
    sys.exit(main())
