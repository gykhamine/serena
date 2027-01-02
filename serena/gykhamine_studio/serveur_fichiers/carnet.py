"""Onglet Notebook de la page : un noyau Python par projet (KernelSession de Serena). Sans ipykernel, un
interpréteur persistant de la bibliothèque standard prend le relais."""
from __future__ import annotations
try:
    from ..i18n import tf
except ImportError:
    from i18n import tf

import ast
import atexit
import base64
import tempfile
import textwrap
from pathlib import Path
import json
import re
import subprocess
import sys
import threading
import time

from . import carnet_projet
from .edition import _serena, decouper

_BOUCLE = r'''
import ast, base64, codecs, io, json, linecache, os, re, shlex, shutil, subprocess, sys, threading, traceback, uuid, warnings
# canal privé : input() lit une entrée vide ; print(), logging et sous-processus écrivent dans un même tube, lu en direct
entree, canal = os.fdopen(os.dup(0), encoding="utf-8"), os.fdopen(os.dup(1), "w", encoding="utf-8")
lecture, ecriture = os.pipe()
os.dup2(os.open(os.devnull, os.O_RDONLY), 0); os.dup2(ecriture, 1); os.dup2(ecriture, 2); os.close(ecriture)
sys.stdin = open(os.devnull)
# un seul flux pour toute la vie de l'interpréteur : un logging.basicConfig() reste valable d'une cellule à l'autre
flux = open(1, "w", buffering=1, encoding="utf-8", errors="replace", closefd=False)
sys.stdout = sys.stderr = flux
os.environ["MPLBACKEND"] = "Agg"
warnings.filterwarnings("ignore", message=".*non-interactive.*")
marque = b"\0fin-" + uuid.uuid4().hex.encode() + b"\0"
atteinte, verrou = threading.Event(), threading.Lock()

def envoyer(message):
    with verrou:
        canal.write(json.dumps(message) + "\n")
        canal.flush()

def lire():
    decodeur, reste = codecs.getincrementaldecoder("utf-8")("replace"), b""
    def transmettre(octets):
        texte = decodeur.decode(octets)
        if texte:
            envoyer({"t": texte})
    while True:
        bloc = os.read(lecture, 65536)
        if not bloc:
            return
        reste += bloc
        while (i := reste.find(marque)) >= 0:
            transmettre(reste[:i])
            reste = reste[i + len(marque):]
            atteinte.set()
        garde = next((n for n in range(min(len(reste), len(marque) - 1), 0, -1) if marque.startswith(reste[-n:])), 0)
        transmettre(reste[:len(reste) - garde])
        reste = reste[len(reste) - garde:]

threading.Thread(target=lire, daemon=True).start()

def vider():      # tout ce qui a été écrit est transmis avant la suite
    flux.flush()
    atteinte.clear()
    os.write(1, marque)
    atteinte.wait()

def donnees(v):
    d = {"text/plain": repr(v)}
    if isinstance(v, type):
        return d
    for methode, mime in (("_repr_html_", "text/html"), ("_repr_markdown_", "text/markdown"),
                          ("_repr_png_", "image/png"), ("_repr_jpeg_", "image/jpeg")):
        f = getattr(v, methode, None)
        if not callable(f):
            continue
        try:
            r = f()
        except Exception:
            traceback.print_exc()
            continue
        if isinstance(r, tuple):
            r = r[0]
        if isinstance(r, bytes):
            r = base64.b64encode(r).decode()
        if isinstance(r, str) and r:
            d[mime] = r
    return d

def montrer(genre, data):
    vider()
    envoyer({"s": {"output_type": genre, "data": data, "metadata": {}}})

def display(*objets):
    for v in objets:
        montrer("display_data", donnees(v))

def figures():
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None:
        return
    for numero in plt.get_fignums():
        figure, tampon = plt.figure(numero), io.BytesIO()
        figure.savefig(tampon, format="png", bbox_inches="tight")
        montrer("display_data", {"image/png": base64.b64encode(tampon.getvalue()).decode()})
        plt.close(figure)

def commande(texte):
    flux.flush()
    code = subprocess.run(texte, shell=True, executable=shutil.which("bash"), stdin=subprocess.DEVNULL).returncode
    if code:
        print(f"Commande terminée avec le code {code}")

def traduire(code):      # sans IPython : !commande, %cd, %pip, %%bash, %%sh et %%writefile
    if code.lstrip().startswith("%%"):
        tete, _, corps = code.lstrip().partition("\n")
        nom, _, suite = tete[2:].strip().partition(" ")
        if nom in ("bash", "sh"):
            return f"__commande__({corps!r})"
        if nom == "writefile":
            mots = shlex.split(suite)
            mode = "a" if "-a" in mots else "w"
            chemin = [m for m in mots if m != "-a"][0]
            return f"with open({chemin!r}, {mode!r}, encoding='utf-8') as _f:\n    _f.write({corps!r})"
        raise SyntaxError(f"%%{nom} demande ipykernel sur le serveur")
    try:
        ast.parse(code)
        return code
    except SyntaxError:
        pass
    lignes = []
    for ligne in code.split("\n"):
        m = re.match(r"([ \t]*)([!%])(.*)$", ligne)
        if not m:
            lignes.append(ligne)
            continue
        retrait, signe, reste = m.groups()
        nom, _, suite = reste.strip().partition(" ")
        if signe == "!":
            lignes.append(f"{retrait}__commande__({reste!r})")
        elif nom == "cd":
            lignes.append(f"{retrait}__import__('os').chdir(__import__('os').path.expanduser({suite.strip() or '~'!r}))")
        elif nom == "pip":
            lignes.append(f"{retrait}__commande__({shlex.quote(sys.executable) + ' -m pip ' + suite!r})")
        else:
            raise SyntaxError(f"%{nom} demande ipykernel sur le serveur")
    return "\n".join(lignes)

espace = {"__name__": "__main__", "display": display, "__commande__": commande}
for numero, ligne in enumerate(entree, 1):
    erreur = ""
    sys.stdout = sys.stderr = flux
    try:
        source = traduire(json.loads(ligne))
        # la source reste lisible (input() enveloppé par int/float, lignes dans les traces)
        nom = f"<cellule {numero}>"
        linecache.cache[nom] = (len(source), None, source.splitlines(True), nom)
        arbre = ast.parse(source)
        fin = arbre.body.pop() if arbre.body and isinstance(arbre.body[-1], ast.Expr) else None
        exec(compile(arbre, nom, "exec"), espace)
        if fin:
            v = eval(compile(ast.Expression(fin.value), nom, "eval"), espace)
            if v is not None:
                d = donnees(v)
                if len(d) > 1:
                    montrer("execute_result", d)
                else:
                    print(d["text/plain"])
        figures()
    except BaseException:
        erreur = traceback.format_exc()
    vider()
    envoyer({"fin": erreur})
'''


def imports_seuls(code: str) -> bool:
    """La cellule ne contient que des importations (commentaires et docstrings mis à part)."""
    try:
        corps = ast.parse(textwrap.dedent(code)).body
    except (SyntaxError, ValueError):
        return False
    utiles = [n for n in corps if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str))]
    return bool(utiles) and all(isinstance(n, (ast.Import, ast.ImportFrom)) for n in utiles)


class _Simple:
    def __init__(self, cwd):
        self.p = subprocess.Popen([sys.executable, "-u", "-c", _BOUCLE], cwd=cwd, text=True, encoding="utf-8",
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)
        self.pid = self.p.pid
        self.arrete, self.message = False, "Python"

    def execute(self, code, sur):
        try:
            self.p.stdin.write(json.dumps(code) + "\n")
            self.p.stdin.flush()
            while "fin" not in (m := json.loads(self.p.stdout.readline())):
                sur("output", m["s"] if "s" in m else {"output_type": "stream", "name": "stdout", "text": m["t"]})
            erreur = m["fin"]
        except (OSError, ValueError):
            erreur = "" if self.arrete else self.message
        if erreur:
            sur("output", {"output_type": "error", "ename": "Error", "evalue": erreur.strip().rsplit("\n", 1)[-1], "traceback": erreur.splitlines()})

    def vivant(self):
        return self.p.poll() is None

    def interrompre(self):      # sans noyau : on arrête, les variables sont perdues
        self.arreter()

    def arreter(self):
        self.arrete = True
        self.p.kill()


class _Noyau:
    def __init__(self, nbc, cwd):
        self.k = nbc.KernelSession(cwd=cwd)
        self.k.start()
        self.k.execute("get_ipython().magics_manager.auto_magic = False", lambda *a: None)
        self.pid = getattr(getattr(self.k.km, "provisioner", None), "pid", None)

    def execute(self, code, sur):
        self.k.execute(code, sur, identifiants=True)

    def vivant(self):
        return self.k.alive

    def interrompre(self):
        self.k.interrupt()

    def arreter(self):
        self.k.shutdown()


class _Session:
    def __init__(self):
        self.noyau, self.sorties, self.cours, self.numero, self.message = None, [], False, 0, "Python"
        self.id_canal, self.retour = None, None
        self.affichages, self.journal = {}, None
        self.echec_import = "Import"

    def demarrer(self, code, cwd, canal=None, projet="", fichier="", imports=()):
        """À appeler sous _VERROU, session libre."""
        self.cours, self.sorties, self.numero, self.id_canal = True, [], self.numero + 1, None
        self.retour, self.affichages, self.journal = None, {}, None
        threading.Thread(target=self.travail, args=(code, cwd, canal, projet, fichier, imports), daemon=True).start()

    def recevoir(self, genre, v):
        if genre == "clear":
            self.sorties.clear()
            self.affichages.clear()
            return
        if genre != "output":
            return
        transient = v.pop("transient", None)
        texte = v.get("text") or "\n".join(v.get("traceback") or []) or (v.get("data") or {}).get("text/plain", "")
        texte = "".join(texte)
        if transient and transient["maj"] and (rangs := self.affichages.get(transient["id"])):
            for i in rangs:      # update_display : remplacé sur place
                if i < len(self.sorties):
                    self.sorties[i] = v
            return
        if transient:
            self.affichages.setdefault(transient["id"], []).append(len(self.sorties))
        dernier = self.sorties[-1] if self.sorties else None
        if v.get("output_type") == "stream" and dernier and dernier.get("output_type") == "stream" and dernier.get("name") == v.get("name"):
            dernier["text"].append(texte)
        else:
            if v.get("output_type") == "stream":
                v = {**v, "text": [texte]}
            self.sorties.append(v)
        if self.journal and texte:      # le canal suit la cellule en direct
            try:
                with open(self.journal, "a", encoding="utf-8", errors="replace") as f:
                    f.write(_serena("notebook_core").strip_ansi(texte))
            except OSError:
                pass

    def relancer(self, code, cwd, canal, projet, fichier):
        """« Relancer » du canal : la même cellule, sur le noyau du projet."""
        for _ in range(50):      # le noyau qu'on vient d'arrêter termine sa cellule
            with _VERROU:
                if not self.cours:
                    return self.demarrer(code, cwd, canal, projet, fichier)
            time.sleep(0.1)
        raise ValueError(tf("serveur_fichiers:page_srv_occupe"))

    def importer(self, noyau, imports, textes_echec="Import") -> bool:
        """Lance les cellules d'imports pas encore faites sur ce noyau. False : interrompu, la cellule ne doit pas partir."""
        faits = noyau.__dict__.setdefault("importes", set())
        for code in imports:
            if code in faits:
                continue
            erreurs = []
            noyau.execute(code, lambda genre, v: erreurs.append(v) if genre == "output" and v.get("output_type") == "error" else None)
            if not noyau.vivant() or any("KeyboardInterrupt" in (str(e.get("ename")) + str(e.get("evalue"))) for e in erreurs):
                for e in erreurs:
                    self.recevoir("output", e)
                return False
            if erreurs:      # signalé sans bloquer : la cellule demandée n'en a peut-être pas besoin
                detail = _serena("notebook_core").strip_ansi(str(erreurs[0].get("evalue") or erreurs[0].get("ename")))
                self.recevoir("output", {"output_type": "stream", "name": "stderr", "text": f"{textes_echec} : {detail}\n"})
            else:
                faits.add(code)
        return True

    def travail(self, code, cwd, canal=None, projet="", fichier="", imports=()):
        retour = etat = None
        try:
            if not (self.noyau and self.noyau.vivant()):
                nbc = _serena("notebook_core")
                self.noyau = _Noyau(nbc, cwd) if nbc.kernel_available() else _Simple(cwd)
            noyau = self.noyau
            noyau.message = self.message
            if canal:
                retour, avant = carnet_projet.preparer(canal, projet, cwd, fichier)
                self.retour = retour
                etat = carnet_projet.ouvrir_suivi(canal, retour, projet, fichier, cwd, noyau.pid,
                                                  lambda: self.relancer(code, cwd, canal, projet, fichier))
                self.journal = retour / "journal.txt"
                noyau.execute(avant, lambda genre, v: self.recevoir(genre, v) if genre == "output" and v.get("output_type") == "error" else None)
            if self.importer(noyau, imports, self.echec_import):
                if canal:
                    noyau.execute(carnet_projet.copies_natives(code), lambda *a: None)
                noyau.execute(code, self.recevoir)
            if canal and noyau.vivant():
                noyau.execute(carnet_projet.APRES_CELLULE, lambda *a: None)
        except Exception as exc:
            self.recevoir("output", {"output_type": "error", "ename": type(exc).__name__, "evalue": str(exc), "traceback": [str(exc)]})
        finally:
            self.journal = None
            if etat:
                try:
                    arrete = bool(self.noyau) and not self.noyau.vivant()
                    self.id_canal = carnet_projet.terminer(canal, retour, etat, self.sorties, arrete)
                except OSError as exc:
                    self.recevoir("output", {"output_type": "error", "ename": "OSError", "evalue": str(exc), "traceback": [str(exc)]})
            self.cours = False


_SESSIONS: dict = {}
_VERROU = threading.Lock()


def _html_md(texte: str) -> str:
    """Markdown rendu par le convertisseur du bureau, puis nettoyé (html_sure)."""
    try:
        html = _serena("widgets.markdown_preview").md_to_html(texte)
    except (ImportError, ValueError):     # sans GTK : paquet markdown
        import markdown
        html = markdown.markdown(texte, extensions=["tables", "fenced_code"])
    return _html_sur(html)


def _html_sur(html: str) -> str:
    html = re.sub(r"(?is)<(style|script)\b.*?</\1\s*>", "", html)     # les DataFrame portent un <style>
    return _serena("html_sure").nettoyer_html(html)


def _rendre(sorties: list) -> list:
    """Comme le bureau : flux consécutifs réunis, tableaux HTML et Markdown rendus."""
    res: list = []
    for o in sorties:
        o = dict(o)
        if o.get("output_type") == "stream":
            o["text"] = "".join(o.get("text", ""))
            if res and res[-1].get("output_type") == "stream" and res[-1].get("name") == o.get("name"):
                res[-1]["text"] += o["text"]
                continue
        data = o.get("data") or {}
        if not ("image/png" in data or "image/jpeg" in data):
            if "text/markdown" in data:
                o["rendu"] = _html_md("".join(data["text/markdown"]))
            elif "text/html" in data:
                o["rendu"] = _html_sur("".join(data["text/html"]))
        if o.get("output_type") == "execute_result" and "rendu" not in o and "text/plain" in data:
            # comme le bureau : une chaîne à plusieurs lignes s'affiche avec ses vrais retours à la ligne
            brut = "".join(data["text/plain"])
            lisible = _serena("notebook_core")._chaine_multiligne(brut)
            if lisible != brut:
                o["affiche"] = lisible      # affichage seulement : retiré à l'enregistrement
        res.append(o)
    return res


def _question(s):
    if not s.cours or not s.retour:
        return None
    try:
        return json.loads((s.retour / "demande.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def decouper_cellule(code: str) -> list[str]:
    if code.lstrip().startswith("%%"):     # la magie de cellule vaut pour toute la cellule
        return [code]
    try:                                   # lignes prises à l'intérieur d'une instruction : jamais coupées
        arbre = ast.parse(re.sub(r"(?m)^([ \t]*)[%!].*$", r"\1pass", code))
    except (SyntaxError, ValueError):
        return [code]
    dedans = set()
    for n in arbre.body:
        debut = min([n.lineno, *(d.lineno for d in getattr(n, "decorator_list", []))])
        dedans.update(range(debut + 1, n.end_lineno + 1))
    codes, attente, imports, ligne = [], "", False, 1
    for b in decouper(code, "cellule.py"):
        t = b["code"]
        suite, ligne = ligne in dedans, ligne + t.count("\n")
        if suite:
            if codes and not attente:
                codes[-1] += t
            else:
                attente += t
            continue
        utiles = [l for l in t.splitlines() if l.strip() and not l.lstrip().startswith("#")]
        if not utiles:                      # commentaires et lignes vides : avec le bloc qui suit
            attente += t
            continue
        imp = all(l.startswith(("import ", "from ")) for l in utiles)
        if codes and (imp and imports):   # imports à la suite
            codes[-1] += attente + t
        else:
            codes.append(attente + t)
        attente, imports = "", imp
    if attente:
        codes = codes[:-1] + [(codes[-1] if codes else "") + attente]
    return [c.strip("\n") for c in codes]


def code_commande(commande: str) -> str:
    """Code Python qui exécute une cellule « Commande » dans le shell, avec ou sans ipykernel."""
    commande = re.sub(r"(?m)^([ \t]*)!(?=\S)", r"\1", commande)      # « !ls » reste accepté
    return ("def _commande(texte):\n"
            "    import shutil, subprocess\n"
            "    p = subprocess.Popen(texte, shell=True, executable=shutil.which('bash'), stdin=subprocess.DEVNULL,\n"
            "                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')\n"
            "    for ligne in p.stdout:\n"
            "        print(ligne, end='', flush=True)\n"
            "    if p.wait():\n"
            "        raise RuntimeError(f'Commande terminée avec le code {p.returncode}')\n"
            f"_commande({commande!r})\n")


def _montrer(numero: int, texte: str, colonne: int) -> str:
    from .edition import _serena
    return _serena("code_guard").montrer(numero, texte, colonne)


def code_a_executer(genre, code: str, textes: dict) -> str:
    """Code envoyé au noyau selon le type de la cellule. ValueError : ce type n'a pas le droit d'exécuter cela.

    « commande » : shell. « code » : Python seulement (ni !commande, ni %magie, ni %%bash). Tout autre type : rien."""
    if genre == "commande":
        return code_commande(code)
    if genre != "code":
        raise ValueError(textes["fp_nb_pas_executable"])
    try:
        ast.parse(textwrap.dedent(code))
    except (SyntaxError, ValueError) as exc:
        numero = getattr(exc, "lineno", None) or 1
        ligne = (textwrap.dedent(code).splitlines() or [""])[min(numero, len(code.splitlines()) or 1) - 1]
        if re.match(r"\s*[!%]|[^#]*=\s*[!%]", ligne):      # syntaxe de commande
            raise ValueError(f'{textes["fp_nb_pas_python"]} {numero}') from None
        # simple erreur de Python : le message de Python, rien n'est exécuté
        raise ValueError(f'SyntaxError: {getattr(exc, "msg", exc)} (line {numero})\n' + _montrer(numero, ligne, getattr(exc, "offset", 0) or 0)) from None
    return code


def carnet(projet: str, cwd: str, d: dict, message: str = "Python", canal=None, textes=None) -> dict:
    action = d["action"]
    if action == "exporter":
        return exporter(cwd, d)
    if action == "liens":        # la clé des liens change à chaque démarrage : la page redemande ceux d'un retour gardé
        ident = str(d.get("canal") or "")
        valide = canal and re.fullmatch(r"\d+", ident) and (canal.dossier / ident / "fichiers").is_dir()
        return {"brut": [o for o in d.get("sorties") or [] if isinstance(o, dict)], "canal": ident if valide else None}
    if action == "markdown":
        return {"html": _html_md(str(d["code"]))}
    if action == "decouper":     # mêmes blocs que pour un fichier, un par cellule
        return {"codes": decouper_cellule(str(d["code"]))}
    if action == "garde":        # libellés de l'éditeur du bureau : mêmes champs, même langue
        i18n, nbc = _serena("i18n"), _serena("notebook_core")
        cles = ("title o_enabled sec_school sec_work sec_authors sec_more sec_options f_institution f_department f_formation f_course f_year "
                "f_type f_type_custom f_title f_subtitle f_supervisor f_client f_place f_date f_version ph_year ph_date ph_version a_first a_last "
                "a_id a_add a_remove f_logo logo_none logo_clear o_toc o_break apply cancel").split()
        return {"textes": {c: i18n.t("widgets/notebook_cover.py:" + c) for c in cles},
                "types": [[k, i18n.t("notebook_core.py:wt_" + k)] for k in nbc.WORK_TYPES], "defaut": nbc.new_cover()}
    if action == "ouvrir":
        return carnet_projet.ouvrir(cwd, str(d["fichier"]), _rendre, d.get("texte"))
    if action == "convertir":
        return carnet_projet.convertir(cwd, d)
    if action == "script":
        return carnet_projet.ecrire_script(cwd, d, textes)
    if action == "sauver":
        return carnet_projet.sauver(cwd, d, textes)
    with _VERROU:
        s = _SESSIONS.setdefault(projet, _Session())
        s.message = message
        if action == "executer" and not s.cours:
            code = code_a_executer(d.get("type"), str(d["code"]), textes)
            autres = [str(x) for x in d.get("imports") or []] if d.get("type") == "code" else []
            s.echec_import = (textes or {}).get("fp_nb_import_echec", "Import")
            s.demarrer(code, cwd, canal, projet, str(d.get("fichier") or ""), [x for x in autres if imports_seuls(x)])
        elif action == "executer":
            raise ValueError(tf("serveur_fichiers:page_srv_occupe"))
        elif action == "repondre":      # réponse à un input() en attente
            question = _question(s)
            if not question or question["n"] != d["n"]:
                raise ValueError(str(d["n"]))
            temp = s.retour / "reponse.tmp"
            temp.write_text(json.dumps({"n": d["n"], "valeur": str(d["valeur"])}), encoding="utf-8")
            temp.replace(s.retour / "reponse.json")
        elif action == "interrompre" and s.noyau:
            s.noyau.interrompre()
        elif action == "redemarrer" and s.noyau:
            s.noyau.arreter()
            s.noyau = None
    nettoyer = _serena("notebook_core").strip_ansi
    sorties = []
    for o in list(s.sorties):
        data = o.get("data", {})
        texte = o.get("text") or "\n".join(o.get("traceback", [])) or data.get("text/plain", "")
        texte = "".join(texte) if isinstance(texte, list) else texte
        sorties.append({"texte": nettoyer(texte), "erreur": o.get("output_type") == "error", "image": data.get("image/png")})
    return {"demande": _question(s), "cours": s.cours, "numero": s.numero, "sorties": sorties, "brut": _rendre(list(s.sorties)), "canal": None if s.cours else s.id_canal}


def exporter(cwd: str, d: dict) -> dict:
    """PDF, Word, script ou .ipynb des cellules de la page, par les exports du notebook du bureau (notebook_core)."""
    nbc, fmt = _serena("notebook_core"), d["format"]
    if fmt not in ("pdf", "docx", "py", "ipynb"):
        raise ValueError(str(fmt))
    nb = nbc.new_notebook()
    nb["cells"] = []
    for c in d["cellules"]:
        cellule = carnet_projet.cellule_nb(nbc, c)
        if cellule["cell_type"] == "code":
            cellule["outputs"] = [{k: v for k, v in o.items() if k not in ("rendu", "affiche")} for o in c.get("sorties") or []]
            cellule["execution_count"] = c.get("numero") or None
        nb["cells"].append(cellule)
    carnet_projet.poser_garde(nb, d.get("garde"))
    if fmt in ("pdf", "docx") and d.get("avec_code") is True:      # case « Inclure le code » de la page
        nbc.set_style(nb, {**nbc.get_style(nb), "include_code": True})
    with tempfile.TemporaryDirectory() as tmp:
        sortie = Path(tmp) / f"notebook.{fmt}"
        if fmt == "py":
            sortie.write_text(nbc.export_script(nb, True), encoding="utf-8")
        elif fmt == "ipynb":
            nbc.save_notebook(nb, sortie)
        else:
            (nbc.export_pdf if fmt == "pdf" else nbc.export_docx)(nb, str(sortie), "Notebook", Path(cwd))
        return {"nom": sortie.name, "donnees": base64.b64encode(sortie.read_bytes()).decode()}


@atexit.register
def _fermer():
    for s in _SESSIONS.values():
        if s.noyau:
            s.noyau.arreter()


def carte(textes: dict, projets) -> str:
    """Carte de l'onglet, rendue avec la page."""
    from html import escape
    t = lambda c: escape(textes[c])
    return (f'<details class="carte" open id="nbk" data-onglet="Notebook"><summary>Notebook</summary>'
            f'<select id="nbp">' + "".join(f"<option>{escape(p)}</option>" for p in projets) + '</select>'
            f'<input id="nbf" placeholder="{t("fp_nb_nom")}" aria-label="{t("fp_nb_nom")}">'
            f'<button type="button" popovertarget="nbmenu">☰ Actions</button><div id="nbmenu" popover style="margin:4em auto auto;max-height:75vh;overflow:auto;width:min(22em,92vw);background:Canvas;color:CanvasText;border-radius:.8em">'
            '<div class="actions"><button type="button" class="zm" data-d="-2">A−</button><button type="button" class="zm" data-d="2">A+</button></div>'
            f'<button type="button" id="nbg">{escape(_serena("i18n").t("widgets/notebook_cover.py:title"))}</button>'
            f'<button type="button" id="nba">+ {t("fp_nb_cellule")}</button>'
            f'<button type="button" id="nbr">{t("fp_nb_redemarrer")}</button><button type="button" id="nbe">{t("fp_telecharger")}</button></div><div id="nbgc"></div><div id="nbc"></div></details>')
