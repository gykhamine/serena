"""django_assistance — assistance automatique des projets Django (logique pure, sans GTK).

Trois services, tous idempotents (relancer ne change rien de plus) et qui n'écrasent jamais un fichier existant :
  • creer_app_complete / completer_app : `startapp` puis tout ce qu'un vrai projet attend (urls, formulaires, tests, templates,
    static, signaux, templatetags, commande de gestion, admin, serializers/API si DRF, tâches si Celery) + enregistrement dans
    INSTALLED_APPS et dans les urls du projet ; les modèles déjà écrits reçoivent leur formulaire/admin/serializer/viewset.
  • completer_projet : structure d'un projet sérieux (templates/, static/, media/, logs/, .gitignore, requirements.txt, LOGGING, GZip…).
  • appliquer_paquet : installation pip + configuration (WhiteNoise, DRF, Celery, CORS, Debug Toolbar, cache Redis).
Les ajouts dans settings.py / urls.py sont des blocs balisés « # >>> gscode:<clé> >>> » ajoutés EN FIN de fichier : le code existant n'est jamais réécrit.
`log(clé, *args)` : la clé est un message d'étape (traduit par l'appelant) ; la clé « raw » transmet une ligne brute (sortie de pip, de manage.py).
"""
from __future__ import annotations
import importlib.util, re, subprocess, sys
from pathlib import Path


# ── fichiers & blocs balisés ──
def _lire(p: Path | None) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p and p.is_file() else ""


def ecrire_si_absent(p: Path, contenu: str, log=None, racine: Path | None = None) -> bool:
    if p.exists():
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(contenu, encoding="utf-8")
    if log: log("cree", str(p.relative_to(racine)) if racine else str(p))
    return True


def ajouter_bloc(fichier: Path, cle: str, code: str) -> bool:
    deb, fin = f"# >>> gscode:{cle} >>>", f"# <<< gscode:{cle} <<<"
    txt = _lire(fichier)
    if deb in txt:
        return False
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(txt.rstrip("\n") + ("\n\n" if txt.strip() else "") + f"{deb}\n{code.strip()}\n{fin}\n", encoding="utf-8")
    return True


def lancer(cmd: list, cwd, log, sortie: list | None = None) -> int:
    """Commande dont chaque ligne de sortie part au journal ; retourne le code de retour."""
    log("cmd", " ".join(str(c) for c in cmd))
    p = subprocess.Popen([str(c) for c in cmd], cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True)
    for ligne in p.stdout:
        log("raw", ligne.rstrip())
        if sortie is not None: sortie.append(ligne)
    return p.wait()


# ── repérage du projet ──
def fichier_settings(manage: Path) -> Path | None:
    m = re.search(r"DJANGO_SETTINGS_MODULE['\"]\s*,\s*['\"]([\w.]+)['\"]", _lire(manage))
    cands = []
    if m:
        base = manage.parent.joinpath(*m.group(1).split("."))
        cands += [base.with_suffix(".py"), base / "__init__.py"]
    cands += sorted(manage.parent.glob("*/settings.py"))
    return next((c for c in cands if c.is_file()), None)


def _module_settings(manage: Path, fs: Path) -> str:
    rel = fs.relative_to(manage.parent).with_suffix("")
    return ".".join(rel.parts[:-1] if rel.name == "__init__" else rel.parts)


def fichier_urls(manage: Path, fs: Path) -> Path:
    m = re.search(r"^ROOT_URLCONF\s*=\s*['\"]([\w.]+)['\"]", _lire(fs), re.M)
    pkg = manage.parent / _module_settings(manage, fs).split(".")[0]
    return manage.parent.joinpath(*m.group(1).split(".")).with_suffix(".py") if m else pkg / "urls.py"


def applications(manage: Path) -> list[str]:
    return sorted(p.parent.name for p in manage.parent.glob("*/apps.py") if not p.parent.name.startswith((".", "venv", "env")))


def etat(manage: Path) -> set[str]:
    """Clés déjà en place : blocs posés par l'assistance OU présence du paquet dans le projet (réglé à la main)."""
    fs = fichier_settings(manage); txt = _lire(fs)
    deja = {c for c in list(PAQUETS) + ["structure"] if f"gscode:{c} >>>" in txt}
    deja |= {c for c, s in PAQUETS.items() if s["mention"] in txt}
    return deja


# ── paquets ──
_APPS = "INSTALLED_APPS = [*INSTALLED_APPS, *[_a for _a in ({0}) if _a not in INSTALLED_APPS]]"
_WHITENOISE = """import sys as _sys
if "whitenoise.middleware.WhiteNoiseMiddleware" not in MIDDLEWARE:
    _sec = "django.middleware.security.SecurityMiddleware"
    MIDDLEWARE = list(MIDDLEWARE)
    MIDDLEWARE.insert(MIDDLEWARE.index(_sec) + 1 if _sec in MIDDLEWARE else 0, "whitenoise.middleware.WhiteNoiseMiddleware")
if "STATIC_ROOT" not in globals():
    STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"}, **globals().get("STORAGES", {}),
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage" if globals().get("DEBUG", False) or "test" in _sys.argv
                    else "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}"""
_DRF = _APPS.format('"rest_framework", "django_filters"') + """
if "REST_FRAMEWORK" not in globals():
    REST_FRAMEWORK = {
        "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticatedOrReadOnly"],
        "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
        "PAGE_SIZE": 50,
        "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend",
                                    "rest_framework.filters.SearchFilter", "rest_framework.filters.OrderingFilter"],
    }"""
_CELERY = """import os as _os
CELERY_BROKER_URL = _os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = _os.environ.get("CELERY_RESULT_BACKEND", CELERY_BROKER_URL)
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_TIMEZONE = globals().get("TIME_ZONE", "UTC")"""
_CORS = _APPS.format('"corsheaders",') + """
if "corsheaders.middleware.CorsMiddleware" not in MIDDLEWARE:
    _com = "django.middleware.common.CommonMiddleware"
    MIDDLEWARE = list(MIDDLEWARE)
    MIDDLEWARE.insert(MIDDLEWARE.index(_com) if _com in MIDDLEWARE else 0, "corsheaders.middleware.CorsMiddleware")
if "CORS_ALLOWED_ORIGINS" not in globals():
    CORS_ALLOWED_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]"""
_TOOLBAR = """if globals().get("DEBUG", False):
    """ + _APPS.format('"debug_toolbar",') + """
    if "debug_toolbar.middleware.DebugToolbarMiddleware" not in MIDDLEWARE:
        _gz = "django.middleware.gzip.GZipMiddleware"
        MIDDLEWARE = list(MIDDLEWARE)
        MIDDLEWARE.insert(MIDDLEWARE.index(_gz) + 1 if _gz in MIDDLEWARE else 0, "debug_toolbar.middleware.DebugToolbarMiddleware")
    INTERNAL_IPS = [*globals().get("INTERNAL_IPS", []), "127.0.0.1"]"""
_REDIS = """import os as _os
if _os.environ.get("REDIS_URL"):  # sans REDIS_URL : cache local par défaut de Django (aucun service requis)
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": _os.environ["REDIS_URL"]}}"""
_DAPHNE = ('if "daphne" not in INSTALLED_APPS:  # en premier : runserver passe aussi en ASGI\n'
          '    INSTALLED_APPS = ["daphne", *INSTALLED_APPS]\n'
          'if "ASGI_APPLICATION" not in globals():\n'
          '    ASGI_APPLICATION = globals().get("ROOT_URLCONF", "config.urls").rsplit(".", 1)[0] + ".asgi.application"')
_URLS_DRF = """from django.urls import include as _include, path as _path
urlpatterns += [_path("api-auth/", _include("rest_framework.urls"))]"""
_URLS_TOOLBAR = """from django.conf import settings as _settings
from django.urls import include as _include, path as _path
if _settings.DEBUG:
    urlpatterns = [_path("__debug__/", _include("debug_toolbar.urls")), *urlpatterns]"""

# clé -> paquets pip, module testé (déjà installé ?), texte qui signale une configuration manuelle, blocs settings/urls
PAQUETS = {
    "whitenoise": dict(pip=["whitenoise"], module="whitenoise", mention="whitenoise", settings=_WHITENOISE, apres=["collectstatic", "--noinput"]),
    "drf": dict(pip=["djangorestframework", "django-filter"], module="rest_framework", mention="rest_framework", settings=_DRF, urls=_URLS_DRF),
    "celery": dict(pip=["celery", "redis"], module="celery", mention="CELERY_BROKER_URL", settings=_CELERY),
    "cors": dict(pip=["django-cors-headers"], module="corsheaders", mention="corsheaders", settings=_CORS),
    "toolbar": dict(pip=["django-debug-toolbar"], module="debug_toolbar", mention="debug_toolbar", settings=_TOOLBAR, urls=_URLS_TOOLBAR),
    "daphne": dict(pip=["daphne"], module="daphne", mention="daphne", settings=_DAPHNE),
    "redis": dict(pip=["redis"], module="redis", mention="RedisCache", settings=_REDIS),
}


def _celery_fichiers(manage: Path, fs: Path, log) -> None:
    mod = _module_settings(manage, fs); pkg = manage.parent / mod.split(".")[0]
    ecrire_si_absent(pkg / "celery.py", (
        f'import os\nfrom celery import Celery\n\nos.environ.setdefault("DJANGO_SETTINGS_MODULE", "{mod}")\n\n'
        f'app = Celery("{pkg.name}")\napp.config_from_object("django.conf:settings", namespace="CELERY")\napp.autodiscover_tasks()\n'), log, manage.parent)
    init = pkg / "__init__.py"
    if "celery_app" not in _lire(init):
        ajouter_bloc(init, "celery", 'from .celery import app as celery_app\n\n__all__ = ("celery_app",)')
        log("modifie", str(init.relative_to(manage.parent)))


def appliquer_paquet(cle: str, manage: Path, log) -> bool:
    """Installe (si le module manque) puis configure le projet. False = échec (journalisé)."""
    spec, fs = PAQUETS[cle], fichier_settings(manage)
    if fs is None:
        log("settings_absent"); return False
    if importlib.util.find_spec(spec["module"]) is None:
        sortie: list = []
        if lancer([sys.executable, "-m", "pip", "install", *spec["pip"]], manage.parent, log, sortie) != 0:
            log("pip_echec", " ".join(spec["pip"]))
            if any("externally-managed" in l for l in sortie): log("pip_externe")  # Python du système protégé (PEP 668) : l'appelant explique quoi faire
            return False
    else:
        log("deja_installe", spec["pip"][0])
    if ajouter_bloc(fs, cle, spec["settings"]): log("modifie", str(fs.relative_to(manage.parent)))
    else: log("deja_configure", cle)
    if "urls" in spec:
        u = fichier_urls(manage, fs)
        if ajouter_bloc(u, cle, spec["urls"]): log("modifie", str(u.relative_to(manage.parent)))
    if cle == "celery": _celery_fichiers(manage, fs, log)
    if "apres" in spec: lancer([sys.executable, str(manage), *spec["apres"]], manage.parent, log)
    return True


# ── projet sérieux ──
_GITIGNORE = "__pycache__/\n*.py[cod]\nvenv/\n.venv/\n.env\ndb.sqlite3\nstaticfiles/\nmedia/*\n!media/.gitkeep\nlogs/*\n!logs/.gitkeep\n.idea/\n.vscode/\n"
_ENV = "# Variables lues par le projet quand elles sont définies (voir settings.py)\nCELERY_BROKER_URL=redis://localhost:6379/0\nCELERY_RESULT_BACKEND=redis://localhost:6379/0\nREDIS_URL=\n"
_BASE = ('{% load static %}<!doctype html>\n<html lang="{{ LANGUAGE_CODE|default:\'en\' }}">\n<head>\n  <meta charset="utf-8">\n'
         '  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <title>{% block title %}{% endblock %}</title>\n'
         '  <link rel="stylesheet" href="{% static \'css/app.css\' %}">\n  {% block head %}{% endblock %}\n</head>\n<body>\n'
         '  {% block content %}{% endblock %}\n  <script src="{% static \'js/app.js\' %}" defer></script>\n</body>\n</html>\n')
_STRUCTURE = """TEMPLATES[0]["DIRS"] = [*TEMPLATES[0].get("DIRS", []), BASE_DIR / "templates"]
STATICFILES_DIRS = [*globals().get("STATICFILES_DIRS", []), BASE_DIR / "static"]
MEDIA_URL = globals().get("MEDIA_URL", "/media/")
MEDIA_ROOT = globals().get("MEDIA_ROOT", BASE_DIR / "media")
if "django.middleware.gzip.GZipMiddleware" not in MIDDLEWARE:
    MIDDLEWARE = ["django.middleware.gzip.GZipMiddleware", *MIDDLEWARE]
if "default" in DATABASES:
    DATABASES["default"].setdefault("CONN_MAX_AGE", 60)
if "LOGGING" not in globals():
    (BASE_DIR / "logs").mkdir(exist_ok=True)
    LOGGING = {
        "version": 1, "disable_existing_loggers": False,
        "formatters": {"std": {"format": "{asctime} {levelname} {name} {message}", "style": "{"}},
        "handlers": {
            "console": {"class": "logging.StreamHandler", "formatter": "std"},
            "fichier": {"class": "logging.handlers.RotatingFileHandler", "filename": str(BASE_DIR / "logs" / "django.log"),
                        "maxBytes": 5_000_000, "backupCount": 3, "formatter": "std", "encoding": "utf-8"},
        },
        "root": {"handlers": ["console", "fichier"], "level": "INFO"},
    }"""


def completer_projet(manage: Path, log) -> None:
    r, fs = manage.parent, fichier_settings(manage)
    v = subprocess.run([sys.executable, "-c", "import django;print(django.VERSION[0], django.VERSION[1])"], capture_output=True, text=True).stdout.split()
    exigence = f"Django>={v[0]}.{v[1]},<{v[0]}.{int(v[1]) + 1}\n" if len(v) == 2 else "Django\n"
    for rel, contenu in ((".gitignore", _GITIGNORE), (".env.example", _ENV), ("requirements.txt", exigence), ("templates/base.html", _BASE),
                         ("static/css/app.css", ""), ("static/js/app.js", ""), ("media/.gitkeep", ""), ("logs/.gitkeep", "")):
        ecrire_si_absent(r / rel, contenu, log, r)
    if fs is None:
        log("settings_absent")
    elif ajouter_bloc(fs, "structure", _STRUCTURE):
        log("modifie", str(fs.relative_to(r)))


# ── application complète ──
_TESTS = {
    "test_urls.py": 'from django.test import SimpleTestCase\nfrom django.urls import resolve, reverse\n\n\nclass UrlsTests(SimpleTestCase):\n'
                    '    def test_index_resolue(self):\n        self.assertEqual(resolve(reverse("{a}:index")).view_name, "{a}:index")\n',
    "test_views.py": 'from django.test import TestCase\nfrom django.urls import reverse\n\n\nclass VuesTests(TestCase):\n'
                     '    def test_index_repond_200(self):\n        self.assertEqual(self.client.get(reverse("{a}:index")).status_code, 200)\n',
    "test_forms.py": 'from django.test import SimpleTestCase\n\n\nclass FormulairesTests(SimpleTestCase):\n'
                     '    def test_module_importable(self):\n        from .. import forms  # noqa: F401\n',
}


def _modeles(models_py: Path) -> list[str]:
    """Classes de modèles (concrètes) de models.py, héritage indirect compris ; analyse de texte, rien n'est importé."""
    txt, connus, res = _lire(models_py), set(), []
    morceaux = re.split(r"(?m)^(?=class \w+\()", txt)
    for m in morceaux:
        d = re.match(r"class (\w+)\(([^)]*)\):", m)
        if d and (re.search(r"\bModel\b", d.group(2)) or connus & set(re.findall(r"\w+", d.group(2)))):
            connus.add(d.group(1))
            if "abstract = True" not in m: res.append(d.group(1))
    return res


def _ajouter_si_absent(p: Path, entete: str, nom: str, bloc: str) -> None:
    """Ajoute `bloc` à p (créé avec `entete` si absent) quand `nom` n'y figure pas encore."""
    txt = _lire(p) if p.exists() else entete
    if re.search(rf"\b{nom}\b", txt if p.exists() else ""):
        return
    p.write_text(txt.rstrip("\n") + "\n" + bloc, encoding="utf-8")


def completer_app(manage: Path, app_dir: Path, log) -> None:
    a, r = app_dir.name, manage.parent
    fs = fichier_settings(manage); deja = etat(manage); modeles = _modeles(app_dir / "models.py")
    base = "structure" in deja and (r / "templates" / "base.html").exists()
    ecrire_si_absent(app_dir / "urls.py", f'from django.urls import path\n\nfrom . import views\n\napp_name = "{a}"\nurlpatterns = [\n    path("", views.index, name="index"),\n]\n', log, r)
    _ajouter_si_absent(app_dir / "views.py", "from django.shortcuts import render\n", "index", f'\n\ndef index(request):\n    return render(request, "{a}/index.html")\n')
    ecrire_si_absent(app_dir / "templates" / a / "index.html", ('{% extends "base.html" %}\n{% block title %}' + a + '{% endblock %}\n{% block content %}<h1>' + a + '</h1>{% endblock %}\n') if base
                     else f'<!doctype html>\n<html><head><meta charset="utf-8"><title>{a}</title></head>\n<body><h1>{a}</h1></body></html>\n', log, r)
    ecrire_si_absent(app_dir / "forms.py", "from django import forms\n", log, r)  # présent dès la création, même sans modèle
    for rel in (f"static/{a}/.gitkeep", "templatetags/__init__.py", "management/__init__.py", "management/commands/__init__.py"):
        ecrire_si_absent(app_dir / rel, "", log, r)
    ecrire_si_absent(app_dir / "signals.py", "from django.db.models.signals import post_save  # noqa: F401\nfrom django.dispatch import receiver  # noqa: F401\n", log, r)
    apps_py = _lire(app_dir / "apps.py")
    if re.search(r"class \w+\(AppConfig\):", apps_py) and "def ready" not in apps_py:
        (app_dir / "apps.py").write_text(apps_py.rstrip("\n") + "\n\n    def ready(self):\n        from . import signals  # noqa: F401\n", encoding="utf-8")
        log("modifie", f"{a}/apps.py")
    # tests : le tests.py vide de startapp est remplacé par un paquet tests/ ; un tests.py déjà rempli n'est jamais touché
    tests_py = app_dir / "tests.py"
    if tests_py.exists() and [l for l in _lire(tests_py).splitlines() if l.strip() and not l.lstrip().startswith("#")] == ["from django.test import TestCase"]:
        tests_py.unlink()
    if not tests_py.exists():
        ecrire_si_absent(app_dir / "tests" / "__init__.py", "", log, r)
        for nom, src in _TESTS.items(): ecrire_si_absent(app_dir / "tests" / nom, src.format(a=a), log, r)
    else:
        log("tests_existants", f"{a}/tests.py")
    if "celery" in deja:
        ecrire_si_absent(app_dir / "tasks.py", 'from celery import shared_task\n\n\n@shared_task\ndef ping():\n    return "pong"\n', log, r)
    for m in modeles:  # modèles déjà écrits : formulaire, admin, serializer, viewset
        _ajouter_si_absent(app_dir / "forms.py", "from django import forms\n", f"{m}Form", f"\nfrom .models import {m}  # noqa: E402\n\n\nclass {m}Form(forms.ModelForm):\n    class Meta:\n        model = {m}\n        fields = \"__all__\"\n")
        _ajouter_si_absent(app_dir / "admin.py", "from django.contrib import admin\n", m, f"\nfrom django.contrib import admin as _admin  # noqa: E402\nfrom .models import {m}  # noqa: E402\n\nif not _admin.site.is_registered({m}):\n    _admin.site.register({m})\n")
        if "drf" in deja:
            _ajouter_si_absent(app_dir / "serializers.py", "from rest_framework import serializers\n", f"{m}Serializer", f"\nfrom .models import {m}  # noqa: E402\n\n\nclass {m}Serializer(serializers.ModelSerializer):\n    class Meta:\n        model = {m}\n        fields = \"__all__\"\n")
            _ajouter_si_absent(app_dir / "api.py", "from rest_framework import routers, viewsets\n\nrouter = routers.DefaultRouter()\n", f"{m}ViewSet", f"\nfrom .models import {m}  # noqa: E402\nfrom .serializers import {m}Serializer  # noqa: E402\n\n\nclass {m}ViewSet(viewsets.ModelViewSet):\n    queryset = {m}.objects.all()\n    serializer_class = {m}Serializer\n\n\nrouter.register(\"{m.lower()}\", {m}ViewSet)\n")
    if "drf" in deja and (app_dir / "api.py").exists():
        ajouter_bloc(app_dir / "urls.py", "api", 'from django.urls import include as _include, path as _path\nfrom .api import router\nurlpatterns += [_path("api/", _include(router.urls))]')
    # enregistrement dans le projet
    if fs is not None:
        cfg = re.search(r"class (\w+)\(AppConfig\)", _lire(app_dir / "apps.py"))
        ref = f"{a}.apps.{cfg.group(1)}" if cfg else a
        if ajouter_bloc(fs, f"app:{a}", f'if not any(_a == "{a}" or _a.startswith("{a}.") for _a in INSTALLED_APPS):\n    INSTALLED_APPS = [*INSTALLED_APPS, "{ref}"]'):
            log("modifie", str(fs.relative_to(r)))
        u = fichier_urls(manage, fs)
        if f"{a}.urls" not in _lire(u) and ajouter_bloc(u, f"urls:{a}", f'from django.urls import include as _include, path as _path\nurlpatterns += [_path("{a}/", _include("{a}.urls"))]'):
            log("modifie", str(u.relative_to(r)))


def creer_app_complete(manage: Path, app: str, log) -> bool:
    if lancer([sys.executable, str(manage), "startapp", app], manage.parent, log) != 0:
        return False
    completer_app(manage, manage.parent / app, log)
    log("app_prete", app)
    return True
