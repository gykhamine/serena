"""HTML des README (Serena Hub, aperçu Markdown) : filtre de sécurité html_sure.py et convertisseur de secours de widgets/markdown_preview.py.

    python3 -m unittest tests.test_html_sure        (depuis le dossier PARENT du paquet)

Sans GTK : pour le convertisseur, un faux module `gi` suffit (seules les fonctions de conversion sont testées, pas le widget)."""
import importlib
import os
import sys
import types
import unittest
import unittest.mock
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
hs = importlib.import_module(PKG.name + ".html_sure")


def _charger_markdown_preview():
    """widgets.markdown_preview avec un faux `gi` (GTK absent de l'environnement de test)."""
    saved = {k: sys.modules.get(k) for k in ("gi", "gi.repository")}
    vide = type("Vide", (), {"__init__": lambda self, *a, **k: None})
    fake = types.ModuleType("gi")
    fake.require_version = lambda *a, **k: None
    rep = types.ModuleType("gi.repository")

    def _permissif(nom, **vrais):
        m = types.ModuleType(nom)
        m.__dict__.update(vrais)
        m.__getattr__ = lambda attr: unittest.mock.MagicMock()   # tout ce que les autres modules du paquet touchent à l'import, jamais utilisé ici
        return m

    rep.Gtk = _permissif("Gtk", Box=vide, Orientation=types.SimpleNamespace(VERTICAL=1))
    rep.GLib, rep.Pango = _permissif("GLib"), _permissif("Pango")
    rep.__getattr__ = lambda nom: _permissif(nom)   # Adw, Gio, Gdk… : importés ailleurs
    fake.repository = rep
    sys.modules["gi"], sys.modules["gi.repository"] = fake, rep
    try:
        for k in [k for k in sys.modules if k.startswith(PKG.name + ".widgets.markdown_preview") or k.startswith(PKG.name + ".async_utils")]:
            del sys.modules[k]
        return importlib.import_module(PKG.name + ".widgets.markdown_preview")
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


class Filtre(unittest.TestCase):
    def test_balises_courantes_gardees(self):
        h = hs.nettoyer_html('<p align="center"><img src="deploy/logo.png" width="120" alt="Logo"></p>')
        self.assertEqual(h, '<p align="center"><img src="deploy/logo.png" width="120" alt="Logo"></p>')   # ordre des attributs conservé

    def test_script_jamais_interprete(self):
        h = hs.nettoyer_html('<script>alert(1)</script><p>ok</p>')
        self.assertNotIn("<script", h)
        self.assertIn("&lt;script&gt;", h)
        self.assertIn("<p>ok</p>", h)

    def test_attributs_dangereux_retires(self):
        h = hs.nettoyer_html('<img src="a.png" onerror="alert(1)" style="x:y" class="z">')
        self.assertEqual(h, '<img src="a.png">')

    def test_javascript_refuse(self):
        for u in ("javascript:alert(1)", "JaVaScRiPt:alert(1)", "java\nscript:alert(1)", " javascript:x", "vbscript:x", "data:text/html;base64,AAAA"):
            self.assertNotIn("href", hs.nettoyer_html(f'<a href="{u}">x</a>'), u)

    def test_image_data_autorisee_seulement_en_img(self):
        png = "data:image/png;base64,iVBORw0KGgo="
        self.assertIn("src=", hs.nettoyer_html(f'<img src="{png}">'))
        self.assertNotIn("href", hs.nettoyer_html(f'<a href="{png}">x</a>'))
        self.assertNotIn("src", hs.nettoyer_html('<img src="data:image/svg+xml;base64,AAAA">'))

    def test_liens_normaux(self):
        self.assertIn('href="https://github.com/x/y"', hs.nettoyer_html('<a href="https://github.com/x/y">x</a>'))
        self.assertIn('href="docs/a.md"', hs.nettoyer_html('<a href="docs/a.md">x</a>'))
        self.assertIn('href="mailto:a@b.c"', hs.nettoyer_html('<a href="mailto:a@b.c">x</a>'))

    def test_guillemet_dans_valeur_echappe(self):
        h = hs.nettoyer_html('<img src="a.png" alt=\'x" onerror="y\'>')
        self.assertNotIn(' onerror="', h)   # jamais un attribut à part : le texte reste enfermé dans la valeur de alt
        self.assertEqual(h.count('"'), 4)   # src="…" et alt="…" seulement
        self.assertIn("&quot;", h)

    def test_commentaires_supprimes(self):
        self.assertEqual(hs.nettoyer_html("a<!-- secret -->b"), "ab")

    def test_picture_et_details(self):
        h = hs.nettoyer_html('<details open><summary>Plus</summary>texte</details>'
                             '<picture><source media="(prefers-color-scheme: dark)" srcset="d.png"><img src="l.png"></picture>')
        for attendu in ("<details open>", "<summary>", "srcset=\"d.png\"", "<img src=\"l.png\">"):
            self.assertIn(attendu, h)

    def test_balise_inconnue_affichee(self):
        self.assertEqual(hs.balise_autorisee("<votre-jeton>"), None)
        self.assertEqual(hs.balise_autorisee("<br>"), "<br>")

    def test_auto_fermante(self):
        self.assertEqual(hs.nettoyer_html("a<br/>b"), "a<br>b")


class ConvertisseurDeSecours(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.mp = _charger_markdown_preview()
        except Exception as e:   # noqa: BLE001
            raise unittest.SkipTest(f"widgets.markdown_preview non chargeable sans GTK : {e}")

    def md(self, texte):
        return self.mp._fallback_markdown(texte)

    def test_readme_typique(self):
        h = self.md('<p align="center">\n  <img src="deploy/logo.png" width="120">\n</p>\n\n# Mon projet\n\nTexte avec <b>gras</b> et <kbd>Ctrl</kbd>.\n')
        self.assertIn('<p align="center">', h)
        self.assertIn('<img src="deploy/logo.png" width="120">', h)
        self.assertNotIn("&lt;p", h)
        self.assertIn("<h1>Mon projet</h1>", h)
        self.assertIn("<b>gras</b>", h)
        self.assertIn("<kbd>Ctrl</kbd>", h)

    def test_div_centre_avec_ligne_vide(self):
        h = self.md('<div align="center">\n\n# Titre\n\n</div>\n')
        self.assertIn('<div align="center">', h)
        self.assertIn("<h1>Titre</h1>", h)
        self.assertIn("</div>", h)

    def test_badges_lien_image_en_ligne(self):
        h = self.md('<a href="https://x.y"><img src="https://img.shields.io/a.svg"></a>\n')
        self.assertIn('<a href="https://x.y">', h)
        self.assertIn('<img src="https://img.shields.io/a.svg">', h)

    def test_script_neutralise_partout(self):
        h = self.md('<script>alert(1)</script>\n\nTexte <script>alert(2)</script> fin\n\n[x](javascript:alert(3))\n\n![i](javascript:alert(4))\n')
        self.assertNotIn("<script", h)
        self.assertNotIn("javascript:", h)

    def test_commentaire_html_supprime(self):
        h = self.md('avant\n\n<!-- note\nsur deux lignes -->\n\naprès\n')
        self.assertNotIn("note", h)
        self.assertIn("après", h)

    def test_texte_entre_chevrons_reste_visible(self):
        self.assertIn("&lt;votre-jeton&gt;", self.md("Mettez <votre-jeton> ici.\n"))

    def test_code_non_touche(self):
        h = self.md("```\n<div>pas du HTML</div>\n```\n")
        self.assertIn("&lt;div&gt;pas du HTML&lt;/div&gt;", h)
        self.assertNotIn("<div>", h)

    def test_pre_avec_lignes_vides(self):
        h = self.md("<pre>\nA\n\nB\n</pre>\n\nsuite\n")
        self.assertIn("<pre>", h)
        self.assertIn("B", h)
        self.assertIn("<p>suite</p>", h)

    def test_markdown_ordinaire_inchange(self):
        h = self.md("# T\n\n**gras** et [lien](https://a.b)\n\n- a\n- b\n")
        self.assertIn("<strong>gras</strong>", h)
        self.assertIn('<a href="https://a.b">lien</a>', h)
        self.assertIn("<li>a</li>", h)


class MoteurMarkdownIt(unittest.TestCase):
    """md_to_html avec markdown-it-py SEUL (python-markdown rendu indisponible), comme sur un système qui n'a que lui."""

    @classmethod
    def setUpClass(cls):
        try:
            import markdown_it  # noqa: F401
            cls.mp = _charger_markdown_preview()
        except Exception as e:   # noqa: BLE001
            raise unittest.SkipTest(f"markdown-it-py ou markdown_preview indisponible : {e}")

    def md(self, texte):
        with unittest.mock.patch.dict(sys.modules, {"markdown": None}):   # « import markdown » lève ImportError
            return self.mp.md_to_html(texte)

    def test_html_de_readme_rendu(self):
        h = self.md('<p align="center">\n  <img src="deploy/logo.png" width="120">\n</p>\n\n# Titre\n\nTexte <kbd>Ctrl</kbd>\n')
        self.assertIn('<p align="center">', h)
        self.assertIn('<img src="deploy/logo.png" width="120">', h)
        self.assertNotIn("&lt;p", h)
        self.assertIn("<h1>Titre</h1>", h)
        self.assertIn("<kbd>Ctrl</kbd>", h)

    def test_tableau_et_barre(self):
        h = self.md("| a | b |\n|---|---|\n| 1 | 2 |\n\n~~x~~\n")
        self.assertIn("<table>", h)
        self.assertIn("<td>1</td>", h)
        self.assertIn("<s>x</s>", h)

    def test_script_neutralise(self):
        h = self.md('<script>alert(1)</script>\n\n<img src="a.png" onerror="alert(2)">\n\n[x](javascript:alert(3))\n\ntexte <b onclick="y()">b</b>\n')
        self.assertNotIn("<script", h)
        self.assertNotIn("onerror", h)
        self.assertNotIn("onclick", h)
        self.assertNotIn("<a ", h)   # markdown-it refuse déjà le lien javascript: : il reste du texte, sans adresse cliquable

    def test_code_non_interprete(self):
        h = self.md("```html\n<div>x</div>\n```\n")
        self.assertIn("&lt;div&gt;x&lt;/div&gt;", h)
        self.assertNotIn("<div>", h)

    def test_repli_si_aucun_moteur(self):
        with unittest.mock.patch.dict(sys.modules, {"markdown": None, "markdown_it": None}):
            h = self.mp.md_to_html('<p align="center">x</p>\n\n# T\n')
        self.assertIn('<p align="center">x</p>', h)
        self.assertIn("<h1>T</h1>", h)


if __name__ == "__main__":
    unittest.main()
