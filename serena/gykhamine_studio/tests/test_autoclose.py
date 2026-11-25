"""Tests hors GTK de la fermeture automatique des paires (autoclose.py).

`|` = curseur ; `«…»` = sélection. `frappe()` rejoue ce que fait installer() :
même contexte (texte avant/après sur la ligne), même application de l'Edit.
"""
import unittest

from gscode_v34.autoclose import config, on_char, on_backspace, on_delete, on_enter


class Zone:
    doc = True   # False = seule la ligne courante est connue (ancien mode)
    tronque = False   # fonction de lecture complète pour simuler une fenêtre trop courte

    def __init__(self, motif, lang="python", ext=None):
        self.cfg = config(lang, ext)
        self.sel = ""
        if "«" in motif:
            a, b = motif.index("«"), motif.index("»")
            self.texte = motif[:a] + motif[a + 1:b] + motif[b + 1:]
            self.pos, self.fin = a, b - 1
            self.sel = self.texte[self.pos:self.fin]
        else:
            self.pos = self.fin = motif.index("|")
            self.texte = motif.replace("|", "")

    def _ctx(self):
        d = self.texte.rfind("\n", 0, self.pos) + 1
        f = self.texte.find("\n", self.fin)
        f = len(self.texte) if f < 0 else f
        ligne = self.texte[d:f]
        return (self.texte[d:self.pos], self.texte[self.fin:f],
                ligne[:len(ligne) - len(ligne.lstrip(" \t"))])

    def _appliquer(self, e):
        if e is None:
            return False
        if e.move:
            self.pos = self.fin = self.pos + e.move
            return True
        t, p = self.texte, self.pos
        t = t[:p] + t[self.fin:]
        t = t[:p - e.del_before] + t[p + e.del_after:]
        p -= e.del_before
        t = t[:p] + e.text + t[p:]
        self.texte, self.pos = t, p + e.cursor
        self.fin = self.pos + e.sel
        self.sel = t[self.pos:self.fin]
        return True

    def tape(self, signes):
        for ch in signes:
            av, ap, _ = self._ctx()
            doc = self.texte[:self.pos] if self.doc else None
            if not self._appliquer(on_char(ch, av, ap, self.sel, self.cfg, doc, self.tronque)):
                self.texte = self.texte[:self.pos] + ch + self.texte[self.fin:]
                self.pos = self.fin = self.pos + 1
                self.sel = ""
        return self

    def retour(self, n=1):
        for _ in range(n):
            av, ap, _i = self._ctx()
            if not self._appliquer(on_backspace(av, ap, self.cfg)):
                self.texte = self.texte[:self.pos - 1] + self.texte[self.pos:]
                self.pos = self.fin = self.pos - 1
        return self

    def suppr(self):
        av, ap, _i = self._ctx()
        if not self._appliquer(on_delete(av, ap, self.cfg)):
            self.texte = self.texte[:self.pos] + self.texte[self.pos + 1:]
        return self

    def entree(self, unite="    "):
        av, ap, ind = self._ctx()
        if not self._appliquer(on_enter(av, ap, ind, unite, self.cfg)):
            self.texte = self.texte[:self.pos] + "\n" + ind + self.texte[self.pos:]
            self.pos = self.fin = self.pos + 1 + len(ind)
        return self

    def __str__(self):
        if self.sel:
            return self.texte[:self.pos] + "«" + self.sel + "»" + self.texte[self.fin:]
        return self.texte[:self.pos] + "|" + self.texte[self.pos:]


def z(motif, lang="python", ext=None):
    return Zone(motif, lang, ext)


class Paires(unittest.TestCase):
    def test_ouverture_ferme_la_paire(self):
        for o, f in ("()", "[]", "{}", '""', "''"):
            self.assertEqual(str(z("|").tape(o)), o + "|" if False else o[0] + "|" + f)

    def test_taper_le_signe_fermant_enjambe(self):
        for seq, res in (("()", "()|"), ("[]", "[]|"), ("{}", "{}|"), ('""', '""|'), ("''", "''|")):
            self.assertEqual(str(z("|").tape(seq)), res)

    def test_double_frappe_pas_de_doublon(self):
        self.assertEqual(str(z("|").tape("((")), "((|))")
        self.assertEqual(str(z("|").tape("(())")), "(())|")
        self.assertEqual(str(z("|").tape('f("a")')), 'f("a")|')
        self.assertEqual(str(z("|", "javascript").tape("{[()]}")), "{[()]}|")

    def test_pas_de_fermeture_devant_un_mot(self):
        self.assertEqual(str(z("|abc").tape("(")), "(|abc")
        self.assertEqual(str(z("|abc").tape('"')), '"|abc')
        self.assertEqual(str(z("|)").tape("(")), "(|))")

    def test_apostrophe_dun_mot(self):
        self.assertEqual(str(z("don|").tape("'")), "don'|")
        self.assertEqual(str(z("# l|", "python").tape("'")), "# l'|")
        self.assertEqual(str(z("x = |").tape("'")), "x = '|'")

    def test_prefixes_de_chaine(self):
        self.assertEqual(str(z("x = f|").tape('"')), 'x = f"|"')
        self.assertEqual(str(z("x = rb|").tape("'")), "x = rb'|'")
        self.assertEqual(str(z("x = foo|").tape('"')), 'x = foo"|')
        self.assertEqual(str(z("x = af|").tape('"')), 'x = af"|')

    def test_antislash(self):
        self.assertEqual(str(z('"a\\|"').tape('"')), '"a\\"|"')
        self.assertEqual(str(z('"a\\\\|"').tape('"')), '"a\\\\"|')

    def test_guillemets_triples_python(self):
        self.assertEqual(str(z("|").tape('"""')), '"""|"""')
        self.assertEqual(str(z("|").tape('"""abc"""')), '"""abc"""|')
        self.assertEqual(str(z("|").tape("'''")), "'''|'''")
        self.assertEqual(str(z("|", "javascript").tape('"""')), '"""|')

    def test_selection_entouree_et_conservee(self):
        self.assertEqual(str(z("x = «abc»").tape("(")), "x = («abc»)")
        self.assertEqual(str(z("x = «abc»").tape('"')), 'x = "«abc»"')
        self.assertEqual(str(z("«abc»").tape("[{")), "[{«abc»}]")
        self.assertEqual(str(z("«abc»").tape(")")), ")|")  # fermant : remplace (comportement GTK)

    def test_retour_arriere_supprime_les_deux(self):
        for motif in ("(|)", "[|]", "{|}", '"|"', "'|'"):
            self.assertEqual(str(z(motif).retour()), "|")
        self.assertEqual(str(z("a(|)b").retour()), "a|b")
        self.assertEqual(str(z("((|))").retour()), "(|)")
        self.assertEqual(str(z("((|))").retour(2)), "|")

    def test_retour_arriere_ne_touche_pas_ce_qui_nest_pas_une_paire(self):
        self.assertEqual(str(z("(a|)").retour()), "(|)")
        self.assertEqual(str(z("'a'|'b'").retour()), "'a|'b'")
        self.assertEqual(str(z("()|").retour()), "(|")

    def test_tape_puis_efface_revient_a_zero(self):
        for seq in ("(", "[", "{", '"', "'", "((", '"""', "{[("):
            r = z("|").tape(seq)
            for _ in range(len(seq) * 3):
                r.retour()
                if r.texte == "":
                    break
            self.assertEqual(r.texte, "", seq)

    def test_suppr_milieu_de_paire(self):
        self.assertEqual(str(z("(|)").suppr()), "|")
        self.assertEqual(str(z("|(a)").suppr()), "|a)")

    def test_entree_entre_deux_signes(self):
        self.assertEqual(str(z("{|}").entree()), "{\n    |\n}")
        self.assertEqual(str(z("    f(|)").entree()), "    f(\n        |\n    )")
        self.assertEqual(str(z("[|]").entree("\t")), "[\n\t|\n]")
        self.assertEqual(str(z("(a|)").entree()), "(a\n|)")


class Langages(unittest.TestCase):
    def test_backtick_selon_langage(self):
        self.assertEqual(str(z("|", "javascript").tape("`")), "`|`")
        self.assertEqual(str(z("|", "markdown").tape("`")), "`|`")
        self.assertEqual(str(z("|", "python").tape("`")), "`|")
        self.assertEqual(str(z("|", "c").tape("`")), "`|")

    def test_rust_apostrophe_libre(self):
        self.assertEqual(str(z("fn f(x: &|", "rust").tape("'")), "fn f(x: &'|")
        self.assertEqual(str(z("let s = |", "rust").tape('"')), 'let s = "|"')
        self.assertEqual(str(z("let s = b|", "rust").tape('"')), 'let s = b"|"')

    def test_json_yaml_sh(self):
        self.assertEqual(str(z("|", "json").tape('{"a": [1]}')), '{"a": [1]}|')
        self.assertEqual(str(z("echo |", "sh").tape('"$(')), 'echo "$(|)"')
        self.assertEqual(str(z("|", "sh").tape("${")), "${|}")

    def test_parenthese_dans_une_chaine(self):
        self.assertEqual(str(z('x = "a |"').tape("(")), 'x = "a (|)"')
        self.assertEqual(str(z('x = |"a"').tape("(")), 'x = (|"a"')

    def test_diff_et_inconnu(self):
        self.assertIsNone(config("diff"))
        self.assertIsNotNone(config("langage-inconnu"))
        self.assertIsNotNone(config(None))

    def test_c_include_et_generiques(self):
        self.assertEqual(str(z("#include |", "c").tape("<")), "#include <|>")
        self.assertEqual(str(z("#include |", "cpp").tape("<stdio.h>")), "#include <stdio.h>|")
        self.assertEqual(str(z("if (a|", "c").tape("<")), "if (a<|")
        self.assertEqual(str(z("|", "java").tape("List<")), "List<|>")
        self.assertEqual(str(z("|", "java").tape("Map<String, List<Integer>>")), "Map<String, List<Integer>>|")
        self.assertEqual(str(z("if (a|", "java").tape("<")), "if (a<|")
        self.assertEqual(str(z("<|>", "java").retour()), "|")

    def test_chaine_c_prefixee(self):
        self.assertEqual(str(z("x = L|", "cpp").tape('"')), 'x = L"|"')

    def test_triple_kotlin_seulement_double(self):
        self.assertEqual(str(z("|", "kotlin").tape('"""')), '"""|"""')
        self.assertEqual(str(z("|", "kotlin").tape("'''")), "'''|")


class Balises(unittest.TestCase):
    def test_ferme_la_balise(self):
        self.assertEqual(str(z("|", "html").tape("<div>")), "<div>|</div>")
        self.assertEqual(str(z("|", "html").tape('<a href="x">')), '<a href="x">|</a>')
        self.assertEqual(str(z("|", "html").tape("<h1>Titre")), "<h1>Titre|</h1>")
        self.assertEqual(str(z("|", "xml").tape("<ns:item>")), "<ns:item>|</ns:item>")

    def test_balises_sans_fermeture(self):
        self.assertEqual(str(z("|", "html").tape("<br>")), "<br>|")
        self.assertEqual(str(z("|", "html").tape("<img src='a'>")), "<img src='a'>|")
        self.assertEqual(str(z("|", "html").tape("<img src='a' />")), "<img src='a' />|")
        self.assertEqual(str(z("|", "html").tape("<br/>")), "<br/>|")
        self.assertEqual(str(z("|", "html").tape("<!DOCTYPE html>")), "<!DOCTYPE html>|")
        self.assertEqual(str(z("|", "xml").tape("<?xml version='1.0'?>")), "<?xml version='1.0'?>|")
        self.assertEqual(str(z("|", "xml").tape("<br>")), "<br>|</br>")  # XML : pas d'orphelines

    def test_pas_de_doublon_si_deja_fermee(self):
        self.assertEqual(str(z("<div|></div>", "html").tape(">")), "<div>|</div>")
        self.assertEqual(str(z("<div|>x</div>", "html").tape(">")), "<div>|x</div>")

    def test_chevron_ordinaire(self):
        self.assertEqual(str(z("a |", "html").tape("> b")), "a > b|")
        self.assertEqual(str(z('<a title="x|', "html").tape(">")), '<a title="x>|')

    def test_retour_arriere_supprime_les_deux_balises(self):
        self.assertEqual(str(z("<div>|</div>", "html").retour()), "|")
        self.assertEqual(str(z('x<a href="u">|</a>y', "html").retour()), "x|y")
        self.assertEqual(str(z("<div>|</p>", "html").retour()), "<div|</p>")
        self.assertEqual(str(z("<div>a|</div>", "html").retour()), "<div>|</div>")

    def test_tape_puis_efface(self):
        r = z("|", "html").tape("<section class='a'>")
        self.assertEqual(r.texte, "<section class='a'></section>")
        self.assertEqual(str(r.retour()), "|")

    def test_entree_entre_balises(self):
        self.assertEqual(str(z("  <div>|</div>", "html").entree()), "  <div>\n      |\n  </div>")
        self.assertEqual(str(z("<br>|</br>", "html").entree()), "<br>\n|</br>")

    def test_attributs_avec_guillemets(self):
        self.assertEqual(str(z("<div class=|", "html").tape('"')), '<div class="|"')

    def test_jsx_tsx(self):
        self.assertEqual(str(z("return |", "javascript", "jsx").tape("<div>")), "return <div>|</div>")
        self.assertEqual(str(z("const [a] = useState|", "typescript", "tsx").tape("<string>")),
                         "const [a] = useState<string>|")
        self.assertEqual(str(z("x: Array|", "typescript", "tsx").tape("<string>")), "x: Array<string>|")
        self.assertEqual(str(z("return |", "typescript", "tsx").tape("<Foo.Bar>")), "return <Foo.Bar>|</Foo.Bar>")

    def test_ts_sans_tsx_pas_de_balises(self):
        self.assertEqual(str(z("x: Array|", "typescript", "ts").tape("<string>")), "x: Array<string>|")

    def test_php_melange(self):
        self.assertEqual(str(z("|", "php").tape("<p>")), "<p>|</p>")
        self.assertEqual(str(z("|", "php").tape("<?php")), "<?php|")


class SansLimite(unittest.TestCase):
    def test_docstring_sur_plusieurs_lignes(self):
        r = z('def f():\n    """Doc\n    suite|', "python")
        self.assertEqual(str(r.tape('"')), 'def f():\n    """Doc\n    suite"|')
        self.assertEqual(str(z('def f():\n    """Doc\n    suite|').tape('"""')), 'def f():\n    """Doc\n    suite"""|')
        # une fois fermé, on retrouve le comportement normal
        self.assertEqual(str(z('"""a\nb"""\nx = |').tape('"')), '"""a\nb"""\nx = "|"')
        self.assertEqual(str(z('"""a\nb"""\nx = |').tape('"""')), '"""a\nb"""\nx = """|"""')

    def test_enjambement_seulement_si_paire_ouverte(self):
        self.assertEqual(str(z("f(a,\n  b|)").tape(")")), "f(a,\n  b)|")
        self.assertEqual(str(z("a|)").tape(")")), "a)|)")
        self.assertEqual(str(z("x = [1, (2|)]").tape(")")), "x = [1, (2)|]")
        self.assertEqual(str(z("x|]").tape("]")), "x]|]")

    def test_alias_extensions(self):
        self.assertEqual(str(z("|", "js").tape("`")), "`|`")
        self.assertEqual(str(z("|", "py").tape('"""')), '"""|"""')
        self.assertEqual(str(z("return |", "tsx").tape("<div>")), "return <div>|</div>")
        self.assertEqual(str(z("|", "md").tape("`")), "`|`")

    def test_sans_doc_ancien_comportement(self):
        class Z(Zone):
            doc = False
        self.assertEqual(str(Z("a|)").tape(")")), "a)|")


class DerniersCas(unittest.TestCase):
    def test_signes_dans_chaines_et_commentaires_ignores(self):
        # le « ( » de la chaîne terminée ne compte pas : le « ) » suivant est un vrai signe
        self.assertEqual(str(z('f("(" , a|)').tape(")")), 'f("(" , a)|')
        self.assertEqual(str(z('x = "(" + a|)').tape(")")), 'x = "(" + a)|)')
        self.assertEqual(str(z("# note (\nf(a|)").tape(")")), "# note (\nf(a)|")
        self.assertEqual(str(z("# note (\na|)").tape(")")), "# note (\na)|)")
        self.assertEqual(str(z("/* ( */ a|)", "c").tape(")")), "/* ( */ a)|)")
        self.assertEqual(str(z("echo $# ; f(a|)", "sh").tape(")")), "echo $# ; f(a)|")

    def test_signes_dans_le_texte_en_cours_comptent(self):
        self.assertEqual(str(z('x = "foo (a|)"').tape(")")), 'x = "foo (a)|"')
        self.assertEqual(str(z("# voir (a|)").tape(")")), "# voir (a)|")
        self.assertEqual(str(z('"""doc (a|)').tape(")")), '"""doc (a)|')

    def test_fenetre_trop_courte_lit_le_fichier_entier(self):
        class Z(Zone):
            pass
        r = Z("f(a,\n  b|)")
        r.tronque = lambda: r.texte[:r.pos]
        self.assertEqual(str(r.tape(")")), "f(a,\n  b)|")
        r = Z("a|)")
        r.tronque = lambda: r.texte[:r.pos]
        self.assertEqual(str(r.tape(")")), "a)|)")
        r = Z('"""a\nb|')
        r.tronque = lambda: r.texte[:r.pos]
        self.assertEqual(str(r.tape('"')), '"""a\nb"|')
        r = Z("a|)")
        r.tronque = True   # ancien repli : enjambement systématique
        self.assertEqual(str(r.tape(")")), "a)|")


class RegexEtGabarits(unittest.TestCase):
    def test_regex_js_ignore(self):
        # le « ( » du regex terminé ne compte pas ; ni le guillemet qu'il contient
        self.assertEqual(str(z("x = /a(/.test(s); f(a|)", "js").tape(")")), "x = /a(/.test(s); f(a)|")
        self.assertEqual(str(z("x = /a(/.test(s); a|)", "js").tape(")")), "x = /a(/.test(s); a)|)")
        self.assertEqual(str(z("s.replace(/'/g, \"\"); f(a|)", "js").tape(")")), "s.replace(/'/g, \"\"); f(a)|")
        self.assertEqual(str(z("a = /[/(]/; f(a|)", "ts").tape(")")), "a = /[/(]/; f(a)|")   # « / » dans [...]
        self.assertEqual(str(z("if (/\\(/.test(s)) f(a|)", "js").tape(")")), "if (/\\(/.test(s)) f(a)|")

    def test_division_pas_un_regex(self):
        self.assertEqual(str(z("x = (a / b) + f(c / 2, d|)", "js").tape(")")), "x = (a / b) + f(c / 2, d)|")
        self.assertEqual(str(z("x = a / (b / c|)", "js").tape(")")), "x = a / (b / c)|")
        self.assertEqual(str(z("x = a / 2; y = 'b' + (c / 3|)", "js").tape(")")), "x = a / 2; y = 'b' + (c / 3)|")

    def test_regex_apres_mot_cle_et_fleche(self):
        self.assertEqual(str(z("return /\\(/.test(s) && f(a|)", "js").tape(")")), "return /\\(/.test(s) && f(a)|")
        self.assertEqual(str(z("g = s => /\\(/.test(s) ?? h(a|)", "ts").tape(")")), "g = s => /\\(/.test(s) ?? h(a)|")

    def test_regex_en_cours_compte(self):
        self.assertEqual(str(z("x = /ab(c|)", "js").tape(")")), "x = /ab(c)|")

    def test_jsx_balise_fermante_pas_un_regex(self):
        self.assertEqual(str(z("<p>(a)</p>; f(b|)", "tsx").tape(")")), "<p>(a)</p>; f(b)|")

    def test_regex_sans_effet_hors_js(self):
        self.assertEqual(str(z("x = /a(/ ; a|)", "python").tape(")")), "x = /a(/ ; a)|")   # ici le « ( » compte
        self.assertEqual(str(z("x = /a(/ ; a|)", "js").tape(")")), "x = /a(/ ; a)|)")

    def test_gabarit_expression_et_accolades(self):
        # ${…} : le code compte, le texte du gabarit non
        self.assertEqual(str(z("`a ( ${f(x|)} b`", "js").tape(")")), "`a ( ${f(x)|} b`")
        self.assertEqual(str(z("`a ) ${x} b`; f(a|)", "js").tape(")")), "`a ) ${x} b`; f(a)|")
        self.assertEqual(str(z("`${a} ( ${b}`; g(c|)", "ts").tape(")")), "`${a} ( ${b}`; g(c)|")
        self.assertEqual(str(z("`x ${ {a: 1}.a } }` ; {b|}", "js").tape("}")), "`x ${ {a: 1}.a } }` ; {b}|")
        self.assertEqual(str(z("`x ${a|}`", "js").tape("}")), "`x ${a}|`")   # fermer l'expression

    def test_gabarit_imbrique(self):
        self.assertEqual(str(z("`a ${ `b ( ${c}` } d`; f(e|)", "js").tape(")")), "`a ${ `b ( ${c}` } d`; f(e)|")
        self.assertEqual(str(z("`a ${ b ? `(${c|})` : 1 }`", "js").tape("}")), "`a ${ b ? `(${c}|)` : 1 }`")

    def test_gabarit_non_termine_compte(self):
        self.assertEqual(str(z("`texte (a|)", "js").tape(")")), "`texte (a)|")
        self.assertEqual(str(z("`a ${f(x|)", "js").tape(")")), "`a ${f(x)|")

    def test_gabarit_sans_effet_hors_js(self):
        self.assertEqual(str(z("`a ${x} ( ` ; f(a|)", "go").tape(")")), "`a ${x} ( ` ; f(a)|")


class SyntaxeFine(unittest.TestCase):
    def test_regex_apres_parenthese_de_controle_ou_accolade_en_fin_de_ligne(self):
        self.assertEqual(str(z("if (x) /\\(/.test(s); b|)", "js").tape(")")), "if (x) /\\(/.test(s); b)|)")
        self.assertEqual(str(z("{}\n/\\(/.test(s); b|)", "js").tape(")")), "{}\n/\\(/.test(s); b)|)")
        # division : après `)` d'un appel ou `}` sur la même ligne
        self.assertEqual(str(z("x = f(a) / 2; y = (b / 3|)", "js").tape(")")), "x = f(a) / 2; y = (b / 3)|")
        self.assertEqual(str(z("x = {a: 1}.a / 2; y = (b / 3|)", "js").tape(")")), "x = {a: 1}.a / 2; y = (b / 3)|")

    def test_gabarits_kotlin_swift_scala(self):
        self.assertEqual(str(z('val s = "${f("(")} )"; a|)', "kotlin").tape(")")), 'val s = "${f("(")} )"; a)|)')
        self.assertEqual(str(z('val s = "a ${f(x|)}"', "kotlin").tape(")")), 'val s = "a ${f(x)|}"')
        self.assertEqual(str(z('let s = "\\(f("(")) )"; a|)', "swift").tape(")")), 'let s = "\\(f("(")) )"; a)|)')
        self.assertEqual(str(z('let s = "a \\(f(x|))"', "swift").tape(")")), 'let s = "a \\(f(x)|)"')
        self.assertEqual(str(z('val s = s"${f("(")} )"; a|)', "scala").tape(")")), 'val s = s"${f("(")} )"; a)|)')
        # chaîne à guillemets non terminée en fin de ligne : la ligne suivante est libre
        self.assertEqual(str(z('"a ${\nf(b|)', "kotlin").tape(")")), '"a ${\nf(b)|')

    def test_texte_jsx_ignore(self):
        self.assertEqual(str(z("const a = <p>l'idée ( ) </p>; f(b|)", "tsx").tape(")")), "const a = <p>l'idée ( ) </p>; f(b)|")
        self.assertEqual(str(z("const a = <p>it's (</p>; b|)", "tsx").tape(")")), "const a = <p>it's (</p>; b)|)")
        self.assertEqual(str(z("x = <ul>{xs.map(x => <li>it's {x}</li>)}</ul>; g(a|)", "tsx").tape(")")), "x = <ul>{xs.map(x => <li>it's {x}</li>)}</ul>; g(a)|")
        self.assertEqual(str(z("x = <ul>{xs.map(x => <li>it's {x}</li>)}</ul>; a|)", "jsx").tape(")")), "x = <ul>{xs.map(x => <li>it's {x}</li>)}</ul>; a)|)")

    def test_balises_jsx_attributs_fragments(self):
        self.assertEqual(str(z('x = <A b={y > 1} c="(" />; f(a|)', "tsx").tape(")")), 'x = <A b={y > 1} c="(" />; f(a)|')
        self.assertEqual(str(z('x = <A b={y > 1} c="(" />; a|)', "tsx").tape(")")), 'x = <A b={y > 1} c="(" />; a)|)')
        self.assertEqual(str(z("x = <><b>(</b></>; a|)", "tsx").tape(")")), "x = <><b>(</b></>; a)|)")
        self.assertEqual(str(z("x = <A\n  b={c}\n/>; a|)", "tsx").tape(")")), "x = <A\n  b={c}\n/>; a)|)")
        self.assertEqual(str(z("x = <p>{/* ( */}(</p>; a|)", "tsx").tape(")")), "x = <p>{/* ( */}(</p>; a)|)")

    def test_jsx_texte_en_cours_et_generiques(self):
        self.assertEqual(str(z("x = <p>foo (a|)", "tsx").tape(")")), "x = <p>foo (a)|")
        self.assertEqual(str(z("const [a, b] = useState<string>(x); f(c|)", "tsx").tape(")")), "const [a, b] = useState<string>(x); f(c)|")
        self.assertEqual(str(z("if (a < b) { f(c|)", "tsx").tape(")")), "if (a < b) { f(c)|")

    def test_jsx_seulement_tsx_jsx(self):
        self.assertEqual(str(z("x = <p>it's (</p>; a|)", "ts").tape(")")), "x = <p>it's (</p>; a)|")


class GeneriquesEtJsxDansJs(unittest.TestCase):
    def test_generique_de_fonction_flechee_tsx(self):
        # `<T,>(x) =>` n'est pas une balise : la suite reste du code
        self.assertEqual(str(z("const f = <T,>(x: T) => { return x }; a|)", "tsx").tape(")")),
                         "const f = <T,>(x: T) => { return x }; a)|)")
        self.assertEqual(str(z("const f = <T,>(x: T) => x; g(a|)", "tsx").tape(")")),
                         "const f = <T,>(x: T) => x; g(a)|")
        self.assertEqual(str(z("const f = <T extends object>(x: T) => { return x }; a|)", "tsx").tape(")")),
                         "const f = <T extends object>(x: T) => { return x }; a)|)")
        self.assertEqual(str(z("const f = <T, U = Map<string, T>>(x: T) => x; g(a|)", "tsx").tape(")")),
                         "const f = <T, U = Map<string, T>>(x: T) => x; g(a)|")
        self.assertEqual(str(z("const f = <T extends (a: number) => void>(x: T) => x; g(a|)", "tsx").tape(")")),
                         "const f = <T extends (a: number) => void>(x: T) => x; g(a)|")

    def test_generique_tsx_pas_de_balise_automatique(self):
        self.assertEqual(str(z("const f = |", "tsx").tape("<T extends object>")), "const f = <T extends object>|")
        self.assertEqual(str(z("const f = |", "tsx").tape("<T,>")), "const f = <T,>|")
        self.assertEqual(str(z("return |", "tsx").tape("<Foo>")), "return <Foo>|</Foo>")

    def test_arguments_de_type_dun_composant_tsx(self):
        self.assertEqual(str(z("x = <Liste<string> items={a} />; f(b|)", "tsx").tape(")")),
                         "x = <Liste<string> items={a} />; f(b)|")
        self.assertEqual(str(z("x = <Liste<string> items={a}>it's (</Liste>; b|)", "tsx").tape(")")),
                         "x = <Liste<string> items={a}>it's (</Liste>; b)|)")

    def test_jsx_dans_un_fichier_js(self):
        for lang, ext in (("js", None), ("javascript", "js"), ("mjs", None), ("javascript", "cjs")):
            self.assertEqual(str(z("const a = <p>l'idée ( ) </p>; f(b|)", lang, ext).tape(")")),
                             "const a = <p>l'idée ( ) </p>; f(b)|")
            self.assertEqual(str(z("const a = <p>it's (</p>; b|)", lang, ext).tape(")")),
                             "const a = <p>it's (</p>; b)|)")
        self.assertEqual(str(z("x = <ul>{xs.map(x => <li>it's {x}</li>)}</ul>; a|)", "js").tape(")")),
                         "x = <ul>{xs.map(x => <li>it's {x}</li>)}</ul>; a)|)")
        self.assertEqual(str(z('x = <A b={y > 1} c="(" />; f(a|)', "js").tape(")")), 'x = <A b={y > 1} c="(" />; f(a)|')

    def test_balise_fermee_dans_un_fichier_js(self):
        self.assertEqual(str(z("return |", "js").tape("<div>")), "return <div>|</div>")
        self.assertEqual(str(z("x = (|", "js").tape("<ul><li>")), "x = (<ul><li>|</li></ul>")
        self.assertEqual(str(z("const [a] = useState|", "js").tape("<string>")), "const [a] = useState<string>|")

    def test_comparaison_dans_un_fichier_js_pas_une_balise(self):
        self.assertEqual(str(z("if (a <b && c|", "js").tape(">")), "if (a <b && c>|")
        self.assertEqual(str(z("for (i = 0; i <n; i++) { f(a|)", "js").tape(")")), "for (i = 0; i <n; i++) { f(a)|")
        self.assertEqual(str(z("if (a < b) { f(c|)", "js").tape(")")), "if (a < b) { f(c)|")

    def test_ts_et_python_inchanges(self):
        self.assertEqual(str(z("x = <p>it's (</p>; a|)", "ts").tape(")")), "x = <p>it's (</p>; a)|")
        self.assertEqual(str(z("x = <T,>(a); f(b|)", "ts").tape(")")), "x = <T,>(a); f(b)|")


class Sécurité(unittest.TestCase):
    def test_signes_non_geres_intacts(self):
        for ch in "abc1 ;,.":
            self.assertIsNone(on_char(ch, "x", "y", "", config("python")))

    def test_retour_et_entree_sans_paire_laissent_gtk(self):
        cfg = config("python")
        self.assertIsNone(on_backspace("abc", "def", cfg))
        self.assertIsNone(on_enter("abc", "def", "", "    ", cfg))
        self.assertIsNone(on_backspace("", "", cfg))

    def test_ligne_tres_longue(self):
        longue = "x" * 5000
        self.assertEqual(str(z(longue + "|").tape("(")), longue + "(|)")


if __name__ == "__main__":
    unittest.main()
