"""Formulaires no code de la page : les mêmes champs, pastilles et opérateurs que l'éditeur GTK,
demandés aux modules de Serena (logic_ir, logic_editor_widget, expression_builder)."""
from __future__ import annotations

import ast

from .edition import _serena

_SIMPLES = (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Return, ast.Raise, ast.Assert, ast.Delete,
            ast.Global, ast.Nonlocal, ast.Expr, ast.Pass, ast.Break, ast.Continue, ast.Import, ast.ImportFrom)


def _module(nom):
    try:
        return _serena(nom)
    except Exception:          # sans GTK (tests) : libellés bruts, pas de pastilles traduites
        return None


class Formes:
    def __init__(self, ir, source):
        self.ir, self.src = ir, source
        self.eb = _module("widgets.expression_builder")
        editeur = _module("widgets.logic_editor_widget")
        self.libelles = getattr(editeur, "_LEAF_LABELS", {})
        try:
            refs = ir.collect_declared_variables(ir.build_body(ast.parse("".join(source.lignes)).body))
        except SyntaxError:
            refs = []
        choix = self.eb._grouped_var_choices(refs) if self.eb else [(r.name, r.name) for r in refs]
        self.variables = {nom: libelle for libelle, nom in choix}

    def operateurs(self) -> list:
        if not self.eb:
            return []
        return [[o, self.eb._OP_WORDS.get(o, o)] for o in self.eb._operator_choices("python")[1:]]

    def _span(self, n):
        return (self.src._position(n.lineno, n.col_offset), self.src._position(n.end_lineno, n.end_col_offset)) if n else None

    def _texte(self, n) -> str:
        if n is None:
            return ""
        a, b = self._span(n)
        return "".join(self.src.lignes)[a:b]

    def _expr(self, nom, noeud, libelle="", texte=None) -> dict:
        texte = self._texte(noeud) if texte is None else texte
        champ = {"nom": nom, "type": "expr", "libelle": libelle, "valeur": texte, "termes": [], "joins": [], "puces": []}
        if not texte:
            return champ
        etat = None
        if self.eb and "\n" not in texte:      # sur plusieurs lignes : gardé tel quel, jamais reformaté
            etat = self.eb._initial_state_for("python", texte, set(self.variables))
        etat = etat or {"terms": [(False, ("lit", texte), None, None)], "joins": []}
        champ["termes"], champ["joins"] = etat["terms"], etat["joins"]
        for k, terme in enumerate(etat["terms"]):
            if k:
                champ["puces"].append(["ET" if etat["joins"][k - 1] == "and" else "OU", "connector"])
            champ["puces"] += (self.eb._term_chip_words(terme, self.variables) if self.eb
                               else [(terme[1][1], "value")])
        return champ

    @staticmethod
    def _saisie(nom, valeur, libelle="") -> dict:
        return {"nom": nom, "type": "texte", "libelle": libelle, "valeur": valeur}

    def champs(self, e: dict):
        """(titre, champs) de l'élément ; None : formulaire d'en-tête inchangé (def, class, try, match)."""
        s, genre = e.get("s"), e["genre"]
        if genre in ("if", "while"):
            return "", [self._expr("test", s.test)]
        if genre == "for":
            return "", [self._saisie("target", self._texte(s.target)), self._expr("iter", s.iter, "DANS")]
        if genre == "with" and len(s.items) == 1:
            var = s.items[0].optional_vars
            return "", [self._expr("contexte", s.items[0].context_expr),
                        *([self._saisie("variable", self._texte(var), "COMME")] if var else [])]
        if genre not in ("leaf", "comment"):
            return None
        texte = self.src._valeur(e, _retrait(self.src.lignes[e["a"]]))
        if genre == "comment" or not isinstance(s, _SIMPLES) or e["b"] != s.end_lineno:
            return "", [self._saisie("bloc", texte)]
        sorte = self.ir.leaf_statement_kind(self.ir.build_node(s))
        titre = self.libelles.get(sorte, sorte)
        x = self._expr
        if sorte == "assign":
            return titre, [self._saisie("target", self._texte(s.targets[0])), x("value", s.value, "=")]
        if sorte == "ann_assign":
            return titre, [self._saisie("target", self._texte(s.target)), x("annotation", s.annotation, ":"), x("value", s.value, "=")]
        if sorte == "aug_assign":
            op = self.ir.get_leaf_fields(self.ir.build_node(s))["op"]
            return titre, [self._saisie("target", self._texte(s.target)),
                           {"nom": "op", "type": "choix", "libelle": "", "valeur": op, "choix": list(self.ir.AUG_ASSIGN_OPS)},
                           x("value", s.value)]
        if sorte in ("return", "yield"):
            return titre, [x("value", s.value if sorte == "return" else s.value.value)]
        if sorte == "yield_from":
            return titre, [x("value", s.value.value)]
        if sorte == "raise":
            return titre, [x("exc", s.exc), x("cause", s.cause, "depuis")]
        if sorte == "assert":
            return titre, [x("test", s.test), x("msg", s.msg, ",")]
        if sorte in ("delete", "global", "nonlocal"):
            nom = "targets" if sorte == "delete" else "names"
            return titre, [self._saisie(nom, texte.split(None, 1)[1])]
        if sorte in ("break", "continue", "pass"):
            return titre, []
        return "", [x("bloc", None, texte=texte)]

    def ecrire(self, e: dict, nom: str, valeur: str, retrait: str) -> str:
        """Nouveau code après la saisie d'un champ : seule sa portion du texte change."""
        s, code = e.get("s"), "".join(self.src.lignes)
        if nom == "bloc":
            lignes = list(self.src.lignes)
            lignes[e["a"]:e["b"]] = _poser(valeur if valeur.strip() else "pass", retrait)
            return "".join(lignes)
        noeud = None
        if e["genre"] == "for":
            noeud = s.target if nom == "target" else s.iter
        elif e["genre"] == "with":
            noeud = s.items[0].context_expr if nom == "contexte" else s.items[0].optional_vars
        elif nom == "target":
            noeud = s.targets[0] if isinstance(s, ast.Assign) else s.target
        elif nom in ("annotation", "exc", "cause", "test", "msg"):
            noeud = getattr(s, nom)
        elif nom == "value":
            noeud = s.value.value if isinstance(s.value, (ast.Yield, ast.YieldFrom)) else s.value
        if noeud is not None and valeur.strip():
            a, b = self._span(noeud)
            return code[:a] + valeur + code[b:]
        # champ absent ou vidé, opérateur, liste de noms : l'instruction est reconstruite par logic_ir
        n = self.ir.build_node(s)
        champs = self.ir.get_leaf_fields(n)
        champs[nom] = valeur
        self.ir.set_leaf_fields(n, champs)
        lignes = list(self.src.lignes)
        lignes[e["a"]:e["b"]] = self.ir.render_indented_body([n], retrait).splitlines(keepends=True)
        return "".join(lignes)


def _retrait(ligne: str) -> str:
    return ligne[:len(ligne) - len(ligne.lstrip())]


def _poser(texte, retrait):
    from .nocode_py import _poser as poser
    return poser(texte, retrait)
