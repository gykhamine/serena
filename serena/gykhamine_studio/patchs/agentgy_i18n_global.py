#!/usr/bin/env python3
"""agentgy_i18n_global.py — passe en catalogue i18n TOUT le texte français resté gravé dans agentgy.

Pourquoi : les patchs existants ne voient que des formes précises (label=, message=, « >texte< »...). Un texte posé
ailleurs — valeur de dictionnaire (ex. DESCRIPTIONS_RELATIONS de l'ontologie), élément de liste/tuple, retour de
fonction, argument positionnel, f-string — restait en français quelle que soit la langue choisie.

Deux étages, SANS réécrire ce qui existe déjà (réutilise i18n_patch_js_html.py à la racine d'agentgy) :
  1. HTML + JavaScript  : délégué à i18n_patch_js_html.py (balises {% t %} / {% tf %}, tj()), inchangé.
  2. Python (engine/, IA/) : analyse par arbre syntaxique (ast), toutes les chaînes françaises restantes :
       - dans une fonction (évalué à chaque appel) → t("clé") ; f-string simple → tf("clé", v1=expr…) ;
       - à l'import (constante de module, corps de classe, valeur par défaut, décorateur) → tl("clé"), texte
         PARESSEUX résolu à l'affichage (la langue n'est connue qu'à la requête, pas au chargement du module).
     Clés « fichier.py:g:ligne:col » (jamais en collision avec les clés existantes) ; texte français d'origine dans
     engine/i18n_defaults/fr.json, valeur VIDE dans en.json (= à traduire ; t() retombe sur le français d'ici là).

NE TOUCHE PAS (liste dans le rapport avec la raison) :
  - le nom « Agent GY » et les slogans (PROTEGES) ; la configuration du thème (engine/marque.py, marque.js,
    marque_editeur.js, personnalisation.html) ; migrations/ (règle du projet) ; tests ; corpus IA/train ;
  - ce qui sert de DONNÉE et casserait la logique si on le traduisait : opérandes de ==/!=/in, clés de dict, indices,
    arguments de get/filter/startswith/re.*/open/getattr…, texte comparé ailleurs, constantes lues comme donnée,
    valeur écrite dans un attribut ou un champ (stockée en base) ; code Python en chaîne.
  Tout le reste passe en catalogue, y compris journaux, prompts IA, champs/choices de modèles et fragments HTML
  (--prudent les laisse en dur).

Idempotent (un second passage ne trouve plus rien). Sauvegarde .bak de chaque fichier modifié (--no-backup pour
l'éviter). Rapport : i18n_global_rapport.txt à la racine d'agentgy. Ne touche jamais à migrations/.

Usage (depuis la racine du projet gscode) :
    python3 patchs/agentgy_i18n_global.py --dry-run          # compte et rapporte, ne modifie rien
    python3 patchs/agentgy_i18n_global.py                    # JS/HTML puis Python
    python3 patchs/agentgy_i18n_global.py --only-python | --only-js-html | --no-backup
    python3 patchs/agentgy_i18n_global.py --racine base_projects/agentgy
Ensuite : python3 manage.py check, ouvrir chaque page en fr puis en en ; traduire en.json (valeurs vides).
"""
from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

RACINE_DEFAUT = Path(__file__).resolve().parent.parent / "base_projects" / "agentgy"
PRUDENT = False
TOUT = False   # --tout : traite aussi les textes laissés en dur par prudence (voir RAISONS_TOUT_*)
PROTEGES_TXT: set[str] = set()   # renseignés par passe_python() depuis i18n_patch_js_html (nom + slogan)
is_french = None

DOSSIERS = ("engine", "IA")
EXCL_DIRS = {"__pycache__", "migrations", "tests", "train", "node_modules", "venv", ".venv", "scripts"}
EXCL_FICHIERS = {"engine/marque.py", "engine/i18n.py", "engine/i18n_extras.py"}  # thème, prompts, i18n
EXCL_NOMS = re.compile(r"^(tests?(_|\.)|i18n)")

# Appels dont les arguments sont des DONNÉES (jamais traduits).
APPELS_DONNEE = set("""get pop setdefault startswith endswith split rsplit splitlines join replace strip lstrip rstrip find rfind
index count partition rpartition getattr setattr hasattr delattr isinstance issubclass open exists is_file is_dir mkdir joinpath
with_suffix with_name glob rglob Path getenv reverse reverse_lazy resolve_url render redirect strftime strptime encode decode
compile match search fullmatch findall finditer sub subn escape filter exclude Q F Value annotate order_by values values_list
only defer select_related prefetch_related distinct in_bulk lookup get_or_create update_or_create update loads dumps
cache_get cache_set add_edge add_node register getLogger
write writelines send_message group_send execute executemany cursor extra RunSQL RunPython hexdigest sha256 sha1 md5 new
set_cookie delete_cookie headers has_perm lower upper title capitalize casefold zfill ljust rjust center format_map
setdefault update_fields ordering unique_together index_together db_table related_name path re_path include""".split())
# Appels de journal : texte pour développeurs (jamais traduit). messages.error/success… restent du texte d'interface.
JOURNAL = set("debug info warning warn error exception critical log print global_log".split())
# Mots-clés d'appel dont la valeur est du TEXTE d'interface (les autres kwargs sont ignorés).
KW_UI = set("""label help_text verbose_name verbose_name_plural title titre subtitle heading body message msg description
tooltip placeholder text texte libelle libellé caption hint detail erreur error warning avertissement resume résumé summary
short_description success_message error_message warning_message welcome sous_titre intitule intitulé nom_affiche
aide consigne explication""".split())
# Clés de dict dont la valeur est une DONNÉE (jamais traduite).
CLES_DONNEE = set("""type statut status etat état role rôle mode kind nature code slug cle clé key id nom_interne format unite
unité couleur color colour icone icon url chemin path methode méthode method operation opération action sens direction
langue devise fournisseur provider champ colonne table modele modèle classe class tag name champ_id table_id
categorie catégorie niveau source origine event evenement événement resultat résultat phase etape étape""".split())
CLES_UI = {"message", "erreur", "error", "detail", "msg", "titre", "title", "libelle", "libellé", "label", "description",
           "texte", "text", "resume", "résumé", "aide", "help", "info", "avertissement", "warning", "nom_affiche"}

# Raisons de saut ABANDONNÉES par défaut (tout le texte passe en catalogue) ; --prudent les rétablit.
RAISONS_TRADUITES = ("journal", "fonction qui construit un prompt", "prompt IA", "multi-ligne", "champ/choices de modèle",
                     "argument d'une fonction évalué à l'import", "fragment HTML", "assert", "f-string trop complexe")
# Textes d'affichage lus aussi comme donnée : td() (égal au français pour ==/hash/in, traduit à l'affichage).
RAISONS_DONNEE = ("constante lue comme donnée", "sert de donnée ailleurs", "valeur de la clé")
# --tout : raisons de saut ABANDONNÉES. T = texte d'affichage pur (t/tl/tf). D = texte qui peut aussi servir de donnée :
# td() (égal au français pour ==/hash/in, traduit à l'affichage) ; pour une f-string : tf(), listée « à vérifier ».
RAISONS_TOUT_T = ("argument nommé", "écrit dans un attribut", "argument de write()", "argument de join()")
RAISONS_TOUT_D = ("écrit dans un indice", "valeur de la clé", "constante lue comme donnée", "sert de donnée ailleurs", "indice", "clé de dict")
# Jamais traduits, même avec --tout : valeurs stockées/comparées, noms de colonnes, en-têtes HTTP, vrai code.
GARDER_TEXTES = {"NON PAYÉ", "Horodatage", "Entreprise de"}   # comparés ailleurs (marque._PREFIXE_NOM_AUTO, statut, colonne)
GARDER_DEBUT = ("attachment;", "def ", "import fichier")
GARDER_ARGS = {"default"}
FORCER_DEBUT = ("import de '",)   # message utilisateur dont le début ressemble à du code
LLM_RE = re.compile(r"^(?:Tu |Ton |Ta |Tes |Vous êtes|Réponds|Reponds|Retourne |Écris|Ecris|Génère |Genere |Rédige |Redige )")
FONCTION_PROMPT_RE = re.compile(r"prompt|consigne|contexte_pour|contexte_agent|instruction|system_?message|_llm\b", re.I)
CODE_RE = re.compile(r"(^|\n)\s*(def |import |from \w[\w.]* import |return\b|for \w+ in |if .*:\s*$|class \w+)")
HTML_RE = re.compile(r"</?[A-Za-z][^>]*>")
IDENT_RE = re.compile(r"^[\w./:\-#@%<>$|^!?=&*+,()\[\]{}~;]+$")        # sans espace : id, route, sélecteur, URL, code…
MOT_LIBELLE = re.compile(r"^[A-ZÀ-Ý][a-zà-ÿœ]{2,}$")                         # « Moyenne », « Médiane » : un libellé d'un mot


def est_identifiant(texte: str) -> bool:
    return bool(IDENT_RE.match(texte)) and not MOT_LIBELLE.match(texte)


# ═════════════════════════════════════════════════════════════
# Rapport
# ═════════════════════════════════════════════════════════════
class Rapport:
    def __init__(self):
        self.patches: list[tuple[str, str, str, str]] = []   # fichier, clé, mode(t/tl/tf), texte
        self.sautes: list[tuple[str, int, str, str]] = []    # fichier, ligne, raison, texte
        self.verif: list[tuple[str, int, str, str]] = []     # traduits avec --tout mais lus comme donnée

    def saute(self, f, ligne, raison, texte):
        self.sautes.append((f, ligne, raison, texte))


# ═════════════════════════════════════════════════════════════
# Analyse d'un fichier
# ═════════════════════════════════════════════════════════════
class Fichier:
    def __init__(self, chemin: Path, rel: str, src: str, donnees: "Donnees"):
        self.chemin, self.rel, self.src, self.donnees = chemin, rel, src, donnees
        self.tree = ast.parse(src)
        self.parent: dict[int, ast.AST] = {}
        for n in ast.walk(self.tree):
            for c in ast.iter_child_nodes(n):
                self.parent[id(c)] = n
        lignes = src.splitlines(keepends=True)
        self.decal, tot = [], 0
        for l in lignes:
            self.decal.append(tot)
            tot += len(l)
        self.lignes = lignes
        self._portees: dict[int, set[str]] = {}
        self.dans_fstring = {id(d) for n in ast.walk(self.tree) if isinstance(n, ast.JoinedStr)
                             for d in ast.walk(n) if d is not n}

    # ast : col_offset en OCTETS utf-8 → position absolue en caractères
    def pos(self, ligne: int, col: int) -> int:
        l = self.lignes[ligne - 1]
        return self.decal[ligne - 1] + len(l.encode("utf-8")[:col].decode("utf-8", "ignore"))

    def noms_portee(self, portee) -> set[str]:
        """Noms lus comme donnée DANS une fonction (variable locale comparée plus loin dans la même fonction)."""
        cle = id(portee)
        if cle not in self._portees:
            d = Donnees()
            d.scanner(portee)
            self._portees[cle] = d.noms | d.membres
        return self._portees[cle]

    def ancetres(self, n):
        p = self.parent.get(id(n))
        while p is not None:
            yield p
            p = self.parent.get(id(p))


class Donnees:
    """Textes et noms qui servent de donnée quelque part dans le projet (comparés, clés, indices, filtres…)."""

    def __init__(self):
        self.textes: set[str] = set()
        self.noms: set[str] = set()       # noms lus comme donnée (comparés, indices, arguments de get/filter…)
        self.membres: set[str] = set()    # conteneurs testés par « x in NOM » (pour un dict : ses CLÉS sont la donnée)

    @staticmethod
    def _appel_nom(c: ast.Call) -> str:
        f = c.func
        return f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")

    def _absorbe(self, n):
        for x in ast.walk(n):
            if isinstance(x, ast.Constant) and isinstance(x.value, str):
                self.textes.add(x.value)
            elif isinstance(x, ast.Name):
                self.noms.add(x.id)
            elif isinstance(x, ast.Attribute):
                self.noms.add(x.attr)

    def scanner(self, tree):
        for n in ast.walk(tree):
            if isinstance(n, ast.Compare):
                self._absorbe(n.left)
                for op, c in zip(n.ops, n.comparators):
                    if isinstance(op, (ast.In, ast.NotIn)) and isinstance(c, (ast.Name, ast.Attribute)):
                        self.membres.add(nom_cible(c))
                    else:
                        self._absorbe(c)
            elif isinstance(n, ast.Subscript):
                self._absorbe(n.slice)
            elif isinstance(n, ast.Dict):
                for k in n.keys:
                    if k is not None:
                        self._absorbe(k)
            elif isinstance(n, ast.Call) and self._appel_nom(n) in APPELS_DONNEE - {"update", "title", "upper", "lower", "capitalize", "write"}:
                for a in list(n.args) + [k.value for k in n.keywords]:
                    self._absorbe(a)
            elif isinstance(n, ast.Match):
                for c in n.cases:
                    self._absorbe(c.pattern)


# ═════════════════════════════════════════════════════════════
# Décisions
# ═════════════════════════════════════════════════════════════
def nom_cible(n: ast.AST) -> str:
    return n.id if isinstance(n, ast.Name) else (n.attr if isinstance(n, ast.Attribute) else "")


def instant_import(f: Fichier, n) -> bool:
    """True si le nœud est évalué à l'import (module/classe/défaut/décorateur) — donc texte paresseux."""
    prec = n
    for a in f.ancetres(n):
        if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            if isinstance(a, ast.Lambda):
                return prec in a.args.defaults or prec in a.args.kw_defaults
            corps = prec in a.body
            return not corps  # défaut d'argument, décorateur, annotation : évalués à la définition
        prec = a
    return True


def classe_modele(f: Fichier, n) -> bool:
    """Corps (hors méthodes) d'une classe de modèle Django ou d'énumération de choix."""
    prec = n
    for a in f.ancetres(n):
        if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            return False
        if isinstance(a, ast.ClassDef):
            bases = " ".join(ast.unparse(b) for b in a.bases)
            return bool(re.search(r"\b(Model|TextChoices|IntegerChoices|Choices)\b", bases))
        prec = a
    return False


def est_journal(c: ast.Call) -> bool:
    nom = nom_cible(c.func)
    if nom not in JOURNAL:
        return False
    if isinstance(c.func, ast.Name):
        return True
    return "log" in ast.unparse(c.func.value).lower() or nom in ("warn", "print")


def appel_englobant(f: Fichier, n):
    """Premier appel qui contient le nœud avant d'atteindre une instruction (None si aucun)."""
    for a in f.ancetres(n):
        if isinstance(a, ast.stmt):
            return None
        if isinstance(a, ast.Call):
            return a
    return None


def raison_saut(f: Fichier, n, texte: str, fstring=False) -> str | None:
    """None = à traduire ; sinon la raison pour laquelle on laisse en dur."""
    p = f.parent.get(id(n))
    if isinstance(p, ast.Expr):
        return "docstring/commentaire"
    if isinstance(p, ast.Call) and nom_cible(p.func) in ("t", "tf", "tl", "_", "gettext", "gettext_lazy", "_t18", "mark_safe") \
            and n in p.args:
        return "déjà passé par le catalogue" if nom_cible(p.func) != "mark_safe" else "HTML marqué sûr"
    if texte in PROTEGES_TXT:
        return "nom/slogan protégé"
    for a in f.ancetres(n):
        if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef)) and FONCTION_PROMPT_RE.search(a.name):
            return "fonction qui construit un prompt IA"
    if not fstring and "\n" in texte:
        return "multi-ligne (code, prompt ou gabarit)"
    if CODE_RE.search(texte):
        return "code"
    if LLM_RE.match(texte):
        return "prompt IA"
    if HTML_RE.search(texte):
        return "fragment HTML"
    if not fstring and texte in f.donnees.textes:
        return "sert de donnée ailleurs (comparé / clé / filtre)"
    for a in f.ancetres(n):
        if isinstance(a, ast.Assert):
            return "assert"
        if isinstance(a, ast.AnnAssign) and n in ast.walk(a.annotation):
            return "annotation"
    # contexte direct
    prec, a = n, p
    while a is not None and isinstance(a, (ast.Tuple, ast.List, ast.Set, ast.Dict, ast.keyword, ast.IfExp, ast.BoolOp,
                                           ast.BinOp, ast.Starred, ast.Constant)):
        if isinstance(a, ast.Dict):
            if prec in a.keys:
                return "clé de dict"
            i = a.values.index(prec) if prec in a.values else -1
            k = a.keys[i] if i >= 0 else None
            if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value.lower() in CLES_DONNEE:
                return f"valeur de la clé « {k.value} » (donnée)"
        if isinstance(a, ast.keyword):
            if (a.arg or "").lower() not in KW_UI:
                return f"argument nommé « {a.arg} » non-texte d'interface"
            break
        if isinstance(a, ast.Constant):
            break
        prec, a = a, f.parent.get(id(a))
    if isinstance(a, ast.Compare):
        return "comparaison"
    if isinstance(a, ast.Subscript) and (a.slice is prec or prec in ast.walk(a.slice)):
        return "indice"
    if isinstance(a, ast.Call):
        nom = nom_cible(a.func)
        if est_journal(a):
            return "journal (logger/print)"
        if nom in APPELS_DONNEE:
            return f"argument de {nom}() (donnée/journal)"
        if nom in ("sorted", "sort", "set", "frozenset", "dict", "list", "tuple", "isinstance") and not isinstance(prec, ast.keyword):
            return f"argument de {nom}()"
    if isinstance(a, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
        cibles = a.targets if isinstance(a, ast.Assign) else [a.target]
        for c in cibles:
            if isinstance(c, ast.Attribute):
                return "écrit dans un attribut/champ (stocké)"
            if isinstance(c, ast.Subscript):
                k = c.slice
                if not (isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value.lower() in CLES_UI):
                    return "écrit dans un indice (donnée)"
    # affectation englobante (même imbriquée dans un dict/liste) : le nom sert-il de donnée dans sa portée ?
    for anc in f.ancetres(n):
        if isinstance(anc, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            break
        if isinstance(anc, ast.Assign):
            noms = [c.id for c in anc.targets if isinstance(c, ast.Name)]
            portee = next((x for x in f.ancetres(anc) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
            lus = f.noms_portee(portee) if portee is not None else f.donnees.noms | (
                set() if isinstance(anc.value, ast.Dict) else f.donnees.membres)
            if portee is not None and isinstance(anc.value, ast.Dict):
                lus = lus  # dict local : on garde la règle stricte de la portée
            if any(x.startswith("__") or x in lus for x in noms):
                return "constante lue comme donnée"
            break
    if classe_modele(f, n):
        return "champ/choices de modèle (migrations)"
    if instant_import(f, n):
        c = appel_englobant(f, n)
        if c is not None and not nom_cible(c.func)[:1].isupper() and not isinstance(f.parent.get(id(n)), ast.keyword):
            return "argument d'une fonction évalué à l'import (texte paresseux non sûr)"
    return None


def fstring_modele(f: Fichier, n: ast.JoinedStr):
    """(texte_avec_{v1}, [(nom, source)]) ou None si trop complexe."""
    texte, args = "", []
    for v in n.values:
        if isinstance(v, ast.Constant):
            texte += v.value.replace("{", "{{").replace("}", "}}")
        elif isinstance(v, ast.FormattedValue):
            e = v.value
            interdits = (ast.Await, ast.Yield, ast.YieldFrom, ast.NamedExpr, ast.Lambda) if TOUT else (
                ast.Await, ast.Yield, ast.YieldFrom, ast.NamedExpr, ast.Lambda, ast.GeneratorExp,
                ast.ListComp, ast.SetComp, ast.DictComp)
            if any(isinstance(x, interdits) for x in ast.walk(e)):
                return None
            src = ast.get_source_segment(f.src, e)
            if TOUT:
                if not src or len(src) > 600:
                    return None
                src = "(" + " ".join(src.split("\n")) + ")" if ("\n" in src or isinstance(e, ast.GeneratorExp)) else src
            elif not src or "\n" in src or len(src) > 90 or "\\" in src:
                return None
            spec = ""
            if v.format_spec is not None:
                if not all(isinstance(s, ast.Constant) for s in v.format_spec.values):
                    return None
                spec = ":" + "".join(s.value for s in v.format_spec.values)
            conv = {115: "!s", 114: "!r", 97: "!a"}.get(v.conversion, "")
            nom = f"v{len(args) + 1}"
            args.append((nom, src))
            texte += "{" + nom + conv + spec + "}"
        else:
            return None
    return texte, args


# ═════════════════════════════════════════════════════════════
# Insertion des imports
# ═════════════════════════════════════════════════════════════
def liaisons(tree) -> tuple[set[str], set[str]]:
    """(noms liés ailleurs que par un import de i18n, noms déjà importés tels quels depuis i18n)."""
    autres, i18n = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            autres.add(n.id)
        elif isinstance(n, ast.arg):
            autres.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            autres.add(n.name)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            autres.add(n.name)
        elif isinstance(n, ast.Import):
            autres.update((a.asname or a.name).split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            est_i18n = (n.module or "").split(".")[-1] == "i18n"
            for a in n.names:
                if est_i18n and not a.asname:
                    i18n.add(a.name)
                else:
                    autres.add(a.asname or a.name)
    return autres, i18n


def inserer_import(src: str, tree, ligne: str) -> str:
    haut = 0
    corps = tree.body
    i = 0
    if corps and isinstance(corps[0], ast.Expr) and isinstance(getattr(corps[0], "value", None), ast.Constant) \
            and isinstance(corps[0].value.value, str):
        haut, i = corps[0].end_lineno, 1
    while i < len(corps) and isinstance(corps[i], ast.ImportFrom) and corps[i].module == "__future__":
        haut, i = corps[i].end_lineno, i + 1
    lignes = src.splitlines(keepends=True)
    if haut and not lignes[haut - 1].endswith("\n"):
        lignes[haut - 1] += "\n"
    lignes.insert(haut, ligne)
    return "".join(lignes)


# ═════════════════════════════════════════════════════════════
# Patch d'un fichier Python
# ═════════════════════════════════════════════════════════════
def patcher_python(f: Fichier, cat, rap: Rapport):
    """Retourne (nouveau_source, nb) — nb = 0 si rien à faire."""
    autres, i18n = liaisons(f.tree)
    local = {nom: (nom if nom in i18n or nom not in autres else f"_i18n_{nom}") for nom in ("t", "tf", "tl", "td")}
    edits, utilises = [], set()
    for n in ast.walk(f.tree):
        if id(n) in f.dans_fstring:
            continue
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            texte, fstr = n.value, False
        elif isinstance(n, ast.JoinedStr):
            fstr = True
            texte = "".join(v.value for v in n.values if isinstance(v, ast.Constant))
            if not any(isinstance(v, ast.Constant) for v in n.values):
                continue
        else:
            continue
        if est_identifiant(texte.strip()) or not is_french(texte if not fstr else texte + " "):
            continue
        raison = raison_saut(f, n, texte, fstr)
        paresseux = instant_import(f, n)
        if raison is None and fstr and paresseux:
            raison = "f-string à l'import"
        modele = None
        if raison is None and fstr:
            modele = fstring_modele(f, n)
            if modele is None:
                raison = "f-string trop complexe"
        if raison and not PRUDENT and raison.startswith(RAISONS_TRADUITES):
            raison = None
            if fstr and (modele is None):
                modele = fstring_modele(f, n)
                if modele is None:
                    rap.saute(f.rel, n.lineno, "f-string trop complexe", texte)
                    continue
        a_verifier = donnee_tout = False
        if raison and TOUT and not PRUDENT:
            garde = (texte.strip() in GARDER_TEXTES or texte.lstrip().startswith(GARDER_DEBUT)
                     or (raison.startswith("argument nommé") and any(f"« {k} »" in raison for k in GARDER_ARGS)))
            force = texte.startswith(FORCER_DEBUT)
            if force or (not garde and raison.startswith(RAISONS_TOUT_T + RAISONS_TOUT_D)
                         and raison not in ("docstring/commentaire", "déjà passé par le catalogue")):
                a_verifier = raison.startswith(RAISONS_TOUT_D)
                data_force = a_verifier and not fstr
                raison = None
                if fstr and modele is None:
                    modele = fstring_modele(f, n)
                    if modele is None:
                        rap.saute(f.rel, n.lineno, "f-string trop complexe", texte)
                        continue
                donnee_tout = data_force
        en_donnee = donnee_tout or (bool(raison) and not PRUDENT and not fstr and raison.startswith(RAISONS_DONNEE))
        if en_donnee:
            raison = None
        if raison:
            if raison not in ("docstring/commentaire", "déjà passé par le catalogue"):
                rap.saute(f.rel, n.lineno, raison, texte)
            continue
        col = len(f.lignes[n.lineno - 1].encode("utf-8")[:n.col_offset].decode("utf-8", "ignore")) + 1
        cle = f"{f.rel}:g:{n.lineno}:{col}"
        if fstr:
            txt, args = modele
            cle = cat.ajouter(cle, txt)
            code = f'{local["tf"]}("{cle}"' + "".join(f", {k}={s}" for k, s in args) + ")"
            nom = "tf"
        else:
            cle = cat.ajouter(cle, texte)
            nom = "td" if en_donnee else ("tl" if paresseux else "t")
            code = f'{local[nom]}("{cle}")'
        utilises.add(nom)
        if a_verifier:
            rap.verif.append((f.rel, n.lineno, nom, txt if fstr else texte))
        edits.append((f.pos(n.lineno, n.col_offset), f.pos(n.end_lineno, n.end_col_offset), code))
        rap.patches.append((f.rel, cle, nom, txt if fstr else texte))
    if not edits:
        return f.src, 0
    nouveau = f.src
    for deb, fin, code in sorted(edits, reverse=True):
        nouveau = nouveau[:deb] + code + nouveau[fin:]
    manquants = [n for n in ("t", "tf", "tl", "td") if n in utilises and not (local[n] == n and n in i18n)]
    if manquants:
        morceaux = [n if local[n] == n else f"{n} as {local[n]}" for n in manquants]
        nouveau = inserer_import(nouveau, f.tree, f"from engine.i18n import {', '.join(morceaux)}\n")
    return nouveau, len(edits)


def fichiers_python(racine: Path):
    for d in DOSSIERS:
        for p in sorted((racine / d).rglob("*.py")):
            rel = p.relative_to(racine).as_posix()
            if EXCL_DIRS & set(p.relative_to(racine).parts) or EXCL_NOMS.match(p.name) or rel in EXCL_FICHIERS:
                continue
            yield p, rel


def passe_python(racine: Path, dry: bool, sauve: bool) -> dict:
    sys.path.insert(0, str(racine))
    global is_french, PROTEGES_TXT
    from i18n_patch_js_html import Catalogue, is_french, PROTEGES  # noqa: E402  (réutilise l'existant)
    PROTEGES_TXT = set(PROTEGES)
    cat, rap, donnees = Catalogue(racine / "engine" / "i18n_defaults"), Rapport(), Donnees()
    arbres = []
    for p, rel in fichiers_python(racine):
        try:
            src = p.read_text(encoding="utf-8")
            arbres.append((p, rel, src))
            donnees.scanner(ast.parse(src))
        except (SyntaxError, UnicodeDecodeError) as e:
            print(f"  ! {rel} ignoré : {type(e).__name__} {e}")
    # les modules hors périmètre de patch (tests, scripts…) comptent aussi comme lecteurs de données
    for d in DOSSIERS:
        for p in (racine / d).rglob("*.py"):
            if p.name.startswith("tests") or "tests" in p.parts:
                try:
                    donnees.scanner(ast.parse(p.read_text(encoding="utf-8")))
                except (SyntaxError, UnicodeDecodeError):
                    pass
    stats = Counter()
    for p, rel, src in arbres:
        f = Fichier(p, rel, src, donnees)
        nouveau, n = patcher_python(f, cat, rap)
        if not n:
            continue
        try:
            ast.parse(nouveau)
        except SyntaxError as e:  # garde-fou : on n'écrit jamais un fichier invalide
            print(f"  ! {rel} : résultat invalide ({e}), fichier laissé intact")
            rap.patches = [x for x in rap.patches if x[0] != rel]
            continue
        if not dry:
            if sauve:
                p.with_suffix(p.suffix + ".bak").write_text(src, encoding="utf-8")
            p.write_text(nouveau, encoding="utf-8")
        stats["fichiers"] += 1
        stats["textes"] += n
        print(f"  {rel} : {n} texte(s)")
    if not dry:
        cat.ecrire()
    modes = Counter(m for _, _, m, _ in rap.patches)
    raisons = Counter(r.split(" « ")[0] for _, _, r, _ in rap.sautes)
    lignes = [f"agentgy_i18n_global (Python) — {'SIMULATION' if dry else 'patch appliqué'}",
              f"{stats['textes']} texte(s) dans {stats['fichiers']} fichier(s) · {cat.nouvelles} clé(s) nouvelle(s) "
              f"(en.json : valeur vide = à traduire) · t : {modes['t']} · tl (paresseux) : {modes['tl']} · tf : {modes['tf']}",
              "", "== LAISSÉS EN DUR, par raison =="]
    lignes += [f"{n:5d}  {r}" for r, n in raisons.most_common()]
    lignes += ["", f"== PASSÉS EN CATALOGUE ({len(rap.patches)}) =="]
    lignes += [f"{fi} | {c} | {m} | {t[:90]!r}" for fi, c, m, t in rap.patches]
    lignes += ["", f"== LAISSÉS EN DUR ({len(rap.sautes)}) =="]
    lignes += [f"{fi}:{l} | {r} | {t[:90]!r}" for fi, l, r, t in rap.sautes]
    lignes += ["", f"== TRADUITS AVEC --tout MAIS LUS COMME DONNÉE : À VÉRIFIER ({len(rap.verif)}) ==",
               "(td = égal au français pour ==/hash/in, traduit à l'affichage ; tf = f-string traduite : ne plus la comparer)"]
    lignes += [f"{fi}:{l} | {m} | {t[:90]!r}" for fi, l, m, t in rap.verif]
    (racine / "i18n_global_rapport.txt").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return {"fichiers": stats["fichiers"], "textes": stats["textes"], "cles": cat.nouvelles,
            "t": modes["t"], "tl": modes["tl"], "tf": modes["tf"], "sautes": len(rap.sautes)}


def passe_js_html(racine: Path, dry: bool, sauve: bool):
    cmd = [sys.executable, "i18n_patch_js_html.py"] + (["--dry-run"] if dry else []) + ([] if sauve else ["--no-backup"])
    r = subprocess.run(cmd, cwd=racine)
    if r.returncode:
        sys.exit(f"i18n_patch_js_html.py a échoué (code {r.returncode}) : Python non traité")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", default=str(RACINE_DEFAUT), help="dossier d'agentgy (celui de manage.py)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only-python", action="store_true")
    ap.add_argument("--only-js-html", action="store_true")
    ap.add_argument("--no-backup", action="store_true")
    ap.add_argument("--tout", action="store_true", help="traite aussi les textes laissés en dur par prudence (arguments nommés, champs stockés, indices, write(), constantes lues comme donnée, f-strings complexes)")
    ap.add_argument("--prudent", action="store_true", help="laisse en dur journaux, prompts IA, champs de modèles, fragments HTML…")
    a = ap.parse_args()
    global PRUDENT
    PRUDENT = a.prudent
    global TOUT
    TOUT = a.tout
    racine = Path(a.racine).resolve()
    if not (racine / "engine" / "i18n_defaults").is_dir():
        sys.exit(f"{racine}/engine/i18n_defaults introuvable : indiquez --racine base_projects/agentgy")
    if not a.only_python:
        print("== HTML + JavaScript ==")
        passe_js_html(racine, a.dry_run, not a.no_backup)
    if not a.only_js_html:
        print("== Python ==")
        r = passe_python(racine, a.dry_run, not a.no_backup)
        print(f"\nPython : {r['textes']} texte(s), {r['fichiers']} fichier(s), {r['cles']} clé(s) nouvelle(s) "
              f"(t {r['t']} · tl {r['tl']} · tf {r['tf']}) ; {r['sautes']} laissé(s) en dur — voir i18n_global_rapport.txt")


if __name__ == "__main__":
    main()
