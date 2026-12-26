"""Onglet Notebook de la page : un noyau Python par projet (KernelSession de Serena). Sans ipykernel, un
interpréteur persistant de la bibliothèque standard prend le relais."""
from __future__ import annotations

import ast
import atexit
import base64
import tempfile
from pathlib import Path
import json
import re
import subprocess
import sys
import threading

from . import carnet_projet
from .edition import _serena, decouper

_BOUCLE = r'''
import ast, contextlib, io, json, os, sys, tempfile, traceback
# canal privé : input() lit une entrée vide, ce qu'écrivent les sous-processus est recueilli à part
entree, canal = os.fdopen(os.dup(0), encoding="utf-8"), os.fdopen(os.dup(1), "w", encoding="utf-8")
brut = tempfile.TemporaryFile()
os.dup2(os.open(os.devnull, os.O_RDONLY), 0); os.dup2(brut.fileno(), 1); os.dup2(brut.fileno(), 2)
sys.stdin = open(os.devnull)
espace = {"__name__": "__main__"}
for ligne in entree:
    sortie, erreur = io.StringIO(), ""
    with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(sortie):
        try:
            arbre = ast.parse(json.loads(ligne))
            fin = arbre.body.pop() if arbre.body and isinstance(arbre.body[-1], ast.Expr) else None
            exec(compile(arbre, "<cellule>", "exec"), espace)
            if fin:
                v = eval(compile(ast.Expression(fin.value), "<cellule>", "eval"), espace)
                if v is not None:
                    print(repr(v))
        except BaseException:
            erreur = traceback.format_exc()
    sys.__stdout__.flush()
    brut.seek(0)
    sortie.write(brut.read().decode("utf-8", "replace"))
    brut.seek(0); brut.truncate()
    canal.write(json.dumps([sortie.getvalue()[-100000:], erreur]) + "\n")
    canal.flush()
'''


class _Simple:
    def __init__(self, cwd):
        self.p = subprocess.Popen([sys.executable, "-u", "-c", _BOUCLE], cwd=cwd, text=True, encoding="utf-8",
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.arrete, self.message = False, "Python"

    def execute(self, code, sur):
        try:
            self.p.stdin.write(json.dumps(code) + "\n")
            self.p.stdin.flush()
            texte, erreur = json.loads(self.p.stdout.readline())
        except (OSError, ValueError):
            texte, erreur = "", "" if self.arrete else self.message
        if texte:
            sur("output", {"output_type": "stream", "name": "stdout", "text": texte})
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

    def execute(self, code, sur):
        self.k.execute(code, sur)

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

    def travail(self, code, cwd, canal=None, projet="", fichier=""):
        def sur(genre, v):
            if genre == "output" and len(self.sorties) < 500:
                self.sorties.append(v)
            elif genre == "clear":
                self.sorties.clear()
        retour = None
        try:
            if not (self.noyau and self.noyau.vivant()):
                nbc = _serena("notebook_core")
                self.noyau = _Noyau(nbc, cwd) if nbc.kernel_available() else _Simple(cwd)
            self.noyau.message = self.message
            if canal:
                retour, avant = carnet_projet.preparer(canal, projet, cwd, fichier)
                self.retour = retour
                self.noyau.execute(avant, lambda genre, v: sur(genre, v) if genre == "output" and v.get("output_type") == "error" else None)
            self.noyau.execute(code, sur)
        except Exception as exc:
            sur("output", {"output_type": "error", "ename": type(exc).__name__, "evalue": str(exc), "traceback": [str(exc)]})
        finally:
            if retour:
                try:
                    self.id_canal = carnet_projet.terminer(canal, retour, projet, fichier, self.sorties, cwd)
                except OSError as exc:
                    sur("output", {"output_type": "error", "ename": "OSError", "evalue": str(exc), "traceback": [str(exc)]})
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
                res[-1]["text"] = (res[-1]["text"] + o["text"])[-100000:]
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


def carnet(projet: str, cwd: str, d: dict, message: str = "Python", canal=None, textes=None) -> dict:
    action = d["action"]
    if action == "exporter":
        return exporter(cwd, d)
    if action == "liens":        # la clé des liens change à chaque démarrage : la page redemande ceux d'un retour gardé
        ident = str(d.get("canal") or "")
        valide = canal and re.fullmatch(r"\d+", ident) and (canal.dossier / ident / "fichiers").is_dir()
        return {"brut": [o for o in d.get("sorties") or [] if isinstance(o, dict)][:500], "canal": ident if valide else None}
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
            s.cours, s.sorties, s.numero, s.id_canal = True, [], s.numero + 1, None
            s.retour = None
            threading.Thread(target=s.travail, args=(str(d["code"]), cwd, canal, projet, str(d.get("fichier") or "")), daemon=True).start()
        elif action == "executer":
            raise ValueError("occupé")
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
        sorties.append({"texte": nettoyer(texte)[-100000:], "erreur": o.get("output_type") == "error", "image": data.get("image/png")})
    return {"demande": _question(s), "cours": s.cours, "numero": s.numero, "sorties": sorties, "brut": _rendre(list(s.sorties)), "canal": None if s.cours else s.id_canal}


def exporter(cwd: str, d: dict) -> dict:
    """PDF, Word, script ou .ipynb des cellules de la page, par les exports du notebook du bureau (notebook_core)."""
    nbc, fmt = _serena("notebook_core"), d["format"]
    if fmt not in ("pdf", "docx", "py", "ipynb"):
        raise ValueError(str(fmt))
    nb = nbc.new_notebook()
    nb["cells"] = []
    for c in d["cellules"][:1000]:
        cellule = nbc.new_cell(c.get("type") if c.get("type") in ("markdown", "raw") else "code", str(c.get("code", "")))
        if cellule["cell_type"] == "code":
            cellule["outputs"] = [{k: v for k, v in o.items() if k not in ("rendu", "affiche")} for o in c.get("sorties") or []]
            cellule["execution_count"] = c.get("numero") or None
        nb["cells"].append(cellule)
    carnet_projet.poser_garde(nb, d.get("garde"))
    with tempfile.TemporaryDirectory() as tmp:
        sortie = Path(tmp) / f"notebook.{fmt}"
        if fmt == "py":
            sortie.write_text(nbc.export_script(nb), encoding="utf-8")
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
