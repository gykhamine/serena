"""No code Python fidèle au texte : l'arbre montre les lignes d'origine et une action ne touche que les siennes."""
from __future__ import annotations

import ast
import io
import tokenize

from .nocode_formes import Formes


def _suites(texte: str) -> set:
    """Numéros (à partir de 0) des lignes qui continuent une chaîne : leur retrait fait partie de la chaîne."""
    res, debut = set(), []
    try:
        for t in tokenize.generate_tokens(io.StringIO(texte).readline):
            nom = tokenize.tok_name[t.type]
            if nom == "FSTRING_START":
                debut.append(t.start[0])
            elif nom == "FSTRING_END":
                res.update(range(debut.pop(), t.end[0]))
            elif nom == "STRING":
                res.update(range(t.start[0], t.end[0]))
    except (tokenize.TokenError, SyntaxError):
        pass
    return res


def _retirer(lignes: list, retrait: str, suites: set) -> str:
    return "\n".join(l[len(retrait):] if i not in suites and l.startswith(retrait) else l.rstrip("\r\n")
                     for i, l in enumerate(x.rstrip("\r\n") for x in lignes))


def _poser(texte: str, retrait: str) -> list:
    suites = _suites(texte)
    return [(retrait + l if l.strip() and i not in suites else l) + "\n"
            for i, l in enumerate(texte.rstrip().split("\n"))]


def _retrait(ligne: str) -> str:
    return ligne[:len(ligne) - len(ligne.lstrip())]


class Source:
    def __init__(self, ir, code: str, fonction: bool):
        self.ir = ir
        self.lignes = code.splitlines(keepends=True)
        if self.lignes and not self.lignes[-1].endswith("\n"):
            self.lignes[-1] += "\n"
        self.suites = _suites(code)
        corps = ast.parse(code).body
        self.formes = None
        if fonction:
            f = next(n for n in corps if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
            retrait = _retrait(self.lignes[f.body[0].lineno - 1])
            entete = self._ligne_entete(f)
            if f.body[0].lineno - 1 <= entete:        # « def f(): return x » : montrée en entier
                self.racine = self._liste(corps, 0, len(self.lignes), "")
            else:
                self.racine = self._liste(f.body, entete + 1, f.end_lineno, retrait)
        else:
            self.racine = self._liste(corps, 0, len(self.lignes), "")

    def _position(self, ligne: int, colonne: int) -> int:
        """Position (en caractères) d'un repère ast (ligne à partir de 1, colonne en octets)."""
        l = self.lignes[ligne - 1]
        return sum(map(len, self.lignes[:ligne - 1])) + len(l.encode()[:colonne].decode())

    def _ligne_entete(self, s) -> int:
        """Indice de la ligne qui porte le « : » final de l'en-tête."""
        niveau = 0
        flux = io.StringIO("".join(self.lignes[s.lineno - 1:])).readline
        for t in tokenize.generate_tokens(flux):
            if t.string in ("(", "[", "{"):
                niveau += 1
            elif t.string in (")", "]", "}"):
                niveau -= 1
            elif t.string == ":" and not niveau:
                return s.lineno - 1 + t.start[0] - 1
        return s.lineno - 1

    def _liste(self, instructions: list, debut: int, fin: int, retrait: str) -> dict:
        """Éléments (commentaires et instructions) des lignes [debut, fin[."""
        elements, i = [], debut

        def commentaires(jusqua):
            j = i
            while j < jusqua:
                l = self.lignes[j]
                if l.lstrip().startswith("#") and len(_retrait(l)) >= len(retrait):
                    k = j + 1
                    while k < jusqua and self.lignes[k].lstrip().startswith("#"):
                        k += 1
                    elements.append({"genre": "comment", "a": j, "b": k, "listes": {}})
                    j = k
                else:
                    j += 1

        for s in instructions:
            a = min([s.lineno] + [d.lineno for d in getattr(s, "decorator_list", [])]) - 1
            b = s.end_lineno
            if a < i:                      # « a = 1; b = 2 » : déjà compris dans l'élément précédent
                elements[-1].update(genre="leaf", b=max(b, elements[-1]["b"]), listes={})
                i = elements[-1]["b"]
                continue
            commentaires(a)
            elements.append(self._element(s, a, b))
            i = b
        commentaires(fin)
        return {"elements": elements, "retrait": retrait, "debut": debut}

    def _element(self, s, a: int, b: int) -> dict:
        noeud = self.ir.build_node(s)
        e = {"genre": noeud.kind, "a": a, "b": b, "s": s, "listes": {}}
        corps = s.cases[0].body if noeud.kind == "match" else getattr(s, "body", None)
        # décorée ou écrite sur une ligne (« if x: return ») : montrée telle quelle
        if noeud.kind == "leaf" or getattr(s, "decorator_list", None) or (
                noeud.kind != "match" and corps and corps[0].lineno - 1 <= self._ligne_entete(s)):
            e["genre"] = "leaf"
            return e
        parties = []                        # (clé, instructions, ligne d'en-tête)
        if noeud.kind == "match":
            for cle in noeud.branches:
                cas = s.cases[int(cle.split("::")[0].split("_")[1])]
                parties.append((cle, cas.body, cas.pattern.lineno - 1))
        else:
            parties.append(("", s.body, a))
            for i, h in enumerate(getattr(s, "handlers", [])):
                cle = next(k for k in noeud.branches if k.startswith(f"handler_{i}::"))
                parties.append((cle, h.body, h.lineno - 1))
            for attribut, mot in (("orelse", "else"), ("finalbody", "finally")):
                suite = getattr(s, attribut, None)
                if not suite:
                    continue
                premiere = self.lignes[suite[0].lineno - 1].lstrip()
                if mot == "else" and premiere.startswith("elif"):
                    parties.append(("elif", suite, suite[0].lineno - 1))
                    continue
                j = suite[0].lineno - 1
                while not (self.lignes[j].lstrip().startswith(mot) and len(_retrait(self.lignes[j])) == s.col_offset):
                    j -= 1
                parties.append((mot, suite, j))
        for n, (cle, suite, entete) in enumerate(parties):
            fin = parties[n + 1][2] if n + 1 < len(parties) else b
            if cle == "elif":
                e["listes"][cle] = {"elements": [self._element(suite[0], entete, b)], "retrait": None, "debut": entete}
                break
            if suite[0].lineno - 1 == entete:      # « except X: pass » : reste dans le texte, non découpé
                continue
            bloc = self._liste(suite, self._apres_entete(entete), fin, _retrait(self.lignes[suite[0].lineno - 1]))
            bloc["entete"] = entete
            e["listes"][cle] = bloc
        return e

    def _apres_entete(self, i: int) -> int:
        niveau = 0
        for t in tokenize.generate_tokens(io.StringIO("".join(x.lstrip() if n == 0 else x
                                                              for n, x in enumerate(self.lignes[i:]))).readline):
            if t.type == tokenize.NEWLINE or (t.string == ":" and not niveau):
                return i + t.start[0]
            niveau += (t.string in ("(", "[", "{")) - (t.string in (")", "]", "}"))
        return i + 1

    # ── lecture ──
    def _portee(self, e: dict):
        """Portion de l'en-tête que le champ modifie : (début, fin) en caractères."""
        s, genre = e["s"], e["genre"]
        if genre in ("if", "while"):
            d, f = s.test, s.test
        elif genre == "for":
            d, f = s.target, s.iter
        elif genre == "with":
            d, f = s.items[0].context_expr, s.items[-1].optional_vars or s.items[-1].context_expr
        elif genre == "match":
            d, f = s.subject, s.subject
        else:                              # def, class : du nom jusqu'au « : »
            texte = "".join(self.lignes)
            debut = texte.index(s.name, texte.index("class" if genre == "class" else "def", self._position(s.lineno, s.col_offset)) + 3)
            i = self._ligne_entete(s)
            return debut, sum(map(len, self.lignes[:i])) + self.lignes[i].split("#")[0].rindex(":")
        return self._position(d.lineno, d.col_offset), self._position(f.end_lineno, f.end_col_offset)

    def _valeur(self, e: dict, retrait: str) -> str:
        if e["genre"] in ("leaf", "comment"):
            return _retirer(self.lignes[e["a"]:e["b"]], retrait,
                            {i - e["a"] for i in self.suites})
        if e["genre"] == "try":
            return ""
        a, b = self._portee(e)
        return "".join(self.lignes)[a:b]

    def arbre(self, liste: dict | None = None) -> list:
        self.formes = self.formes or Formes(self.ir, self)
        liste = liste or self.racine
        res = []
        for e in liste["elements"]:
            retrait = liste["retrait"]
            if retrait is None:
                retrait = _retrait(self.lignes[e["a"]])
            forme = self.formes.champs(e)
            res.append({"genre": e["genre"], "valeur": self._valeur(e, retrait),
                        **({"titre": forme[0], "champs": forme[1]} if forme else {}), "listes": [
                {"cle": k, "nom": k.rpartition("::")[2], "noeuds": self.arbre(v)} for k, v in e["listes"].items()]})
        return res

    # ── écriture : une seule zone de texte change ──
    def appliquer(self, op: dict, fabriquer) -> str:
        liste, parent = self.racine, None
        for i, cle in op["liste"]:
            parent = liste["elements"][i]
            if cle == "else" and cle not in parent["listes"]:
                liste = None
            else:
                liste = parent["listes"][cle]
        action, i, lignes = op["action"], op["i"], list(self.lignes)
        if liste is None:                   # ajout d'un « Sinon »
            tete = _retrait(lignes[parent["a"]])
            fils = parent["listes"][""]["retrait"]
            lignes[parent["b"]:parent["b"]] = [tete + "else:\n", fils + "pass\n"]
            return "".join(lignes)
        if liste["retrait"] is None and action not in ("modifier", "champ"):
            if action != "supprimer":
                raise ValueError("elif")
            e = liste["elements"][0]
            del lignes[e["a"]:e["b"]]
            return "".join(lignes)
        elements, retrait = liste["elements"], liste["retrait"]
        if action == "champ":
            e = elements[i]
            self.formes = self.formes or Formes(self.ir, self)
            return self.formes.ecrire(e, op["champ"], op["valeur"].replace("\r\n", "\n"),
                                      retrait if retrait is not None else _retrait(lignes[e["a"]]))
        if action == "modifier":
            e = elements[i]
            valeur = op["valeur"].replace("\r\n", "\n")
            if e["genre"] in ("leaf", "comment"):
                lignes[e["a"]:e["b"]] = _poser(valeur if valeur.strip() else "pass", retrait)
                return "".join(lignes)
            a, b = self._portee(e)
            texte = "".join(lignes)
            return texte[:a] + valeur + texte[b:]
        if action == "deplacer":
            j = i + op["sens"]
            if 0 <= j < len(elements):
                x, y = sorted((elements[i], elements[j]), key=lambda e: e["a"])
                lignes[x["a"]:y["b"]] = lignes[y["a"]:y["b"]] + lignes[x["b"]:y["a"]] + lignes[x["a"]:x["b"]]
        elif action == "supprimer":
            e = elements[i]
            seul = e["genre"] != "comment" and sum(x["genre"] != "comment" for x in elements) == 1
            entete = liste.get("entete")
            if seul and entete is not None and lignes[entete].lstrip().startswith(("else", "finally")):
                del lignes[entete:e["b"]]
            else:
                lignes[e["a"]:e["b"]] = [retrait + "pass\n"] if seul and entete is not None else []
        elif action == "inserer":
            if op.get("valeur"):
                neuf = _poser(op["valeur"], retrait)
            else:
                neuf = self.ir.render_indented_body([fabriquer(op["genre"])], retrait).splitlines(keepends=True)
            ou = elements[i]["a"] if i < len(elements) else elements[-1]["b"] if elements else liste["debut"]
            lignes[ou:ou] = neuf
        return "".join(lignes)
