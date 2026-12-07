"""Tests hors GTK de web_route_resolver : nom de page -> vue -> route (regex), include() suivis, routes dynamiques ignorées."""
import importlib.util, tempfile, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("web_route_resolver", RACINE / "web_route_resolver.py")
wr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wr)


def _w(base, rel, txt):
    p = Path(base) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(txt, encoding="utf-8")
    return p


class RouteTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        b = self.d.name
        _w(b, "manage.py", "")
        _w(b, "site/settings.py", "ROOT_URLCONF = 'site.urls'\n")
        _w(b, "site/urls.py", "from django.urls import path, include\nfrom django.views.generic import TemplateView\n"
           "urlpatterns = [\n  path('admin/', admin.site.urls),\n  path('blog/', include('blog.urls')),\n"
           "  path('apropos/', TemplateView.as_view(template_name='about.html'), name='about'),\n  path('', views.accueil, name='home'),\n]\n")
        _w(b, "blog/urls.py", "from django.urls import path\nfrom . import views\nurlpatterns = [\n"
           "  path('<int:pk>/', views.detail, name='detail'),\n  path('archives/', views.Archives.as_view(), name='arch'),\n"
           "  path('', views.liste, name='liste'),\n]\n")
        _w(b, "blog/views.py", "from django.shortcuts import render\n\ndef liste(request):\n    return render(request, 'blog/liste.html', {})\n\n"
           "def detail(request, pk):\n    return render(request, 'blog/detail.html')\n\n"
           "class Archives(View):\n    def get(self, request):\n        return render(request, 'blog/archives.html')\n")
        _w(b, "site/views.py", "def accueil(request):\n    return render(request, 'home.html')\n")
        _w(b, "templates/home.html", "{% extends 'base.html' %}")
        _w(b, "templates/base.html", "<html></html>")
        _w(b, "templates/about.html", "x")
        _w(b, "blog/templates/blog/liste.html", "{% extends 'base.html' %}")
        _w(b, "blog/templates/blog/archives.html", "x")
        _w(b, "blog/templates/blog/detail.html", "x")
        _w(b, "templates/partial.html", "x")
        self.b = Path(b)

    def tearDown(self):
        self.d.cleanup()

    def test_vue_fonction_avec_include(self):
        self.assertEqual(wr.resoudre_route(self.b / "blog/templates/blog/liste.html", self.b), "/blog/")

    def test_vue_classe(self):
        self.assertEqual(wr.resoudre_route(self.b / "blog/templates/blog/archives.html", self.b), "/blog/archives/")

    def test_template_view_directe(self):
        self.assertEqual(wr.resoudre_route(self.b / "templates/about.html", self.b), "/apropos/")

    def test_racine(self):
        self.assertEqual(wr.resoudre_route(self.b / "templates/home.html", self.b), "/")

    def test_route_dynamique_jamais_devinee(self):
        self.assertIsNone(wr.resoudre_route(self.b / "blog/templates/blog/detail.html", self.b))

    def test_base_remontee_par_extends(self):
        self.assertIn(wr.resoudre_route(self.b / "templates/base.html", self.b), ("/", "/blog/"))

    def test_page_sans_vue(self):
        self.assertIsNone(wr.resoudre_route(self.b / "templates/partial.html", self.b))


if __name__ == "__main__":
    unittest.main()
