"""Branche l'assistance Django (widgets/django_assistance.py + widgets/control_panel/assistance_django.py) dans le projet.

Idempotent : relancer ne change rien de plus. Modifie panel.py, django_commands.py, ui_icons.py, i18n_defaults/{fr,en}.json et la règle
CONTROL PANEL VERROUILLÉ (exception accordée à la demande explicite du 2026-11-27). Usage : python3 patchs/assistance_django.py"""
import json, re
from pathlib import Path

R = Path(__file__).resolve().parent.parent


def remplacer(rel, ancien, nouveau, regex=False):
    p = R / rel; s = p.read_text(encoding="utf-8")
    if nouveau.replace("\\1", "").strip() in s: return  # déjà appliqué (\1 = rétroréférence de regex)
    n = re.subn(ancien, nouveau, s, count=1, flags=re.S)[0] if regex else s.replace(ancien, nouveau, 1)
    if n == s: raise SystemExit(f"{rel} : motif introuvable : {ancien[:60]!r}")
    p.write_text(n, encoding="utf-8")


# panneau : mixin + section après « Autres commandes »
remplacer("widgets/control_panel/panel.py", "from .docker_commands import DockerCommandsMixin\n", "from .assistance_django import AssistanceDjangoMixin\nfrom .docker_commands import DockerCommandsMixin\n")
remplacer("widgets/control_panel/panel.py", "DjangoCommandsMixin, DockerCommandsMixin,", "DjangoCommandsMixin, AssistanceDjangoMixin, DockerCommandsMixin,")
remplacer("widgets/control_panel/panel.py", "        self.append(grid)\n\n        # ── Sauvegarde & maintenance BDD",
          "        self.append(grid)\n        self._build_assistance_section()  # assistance Django (widgets/control_panel/assistance_django.py)\n\n        # ── Sauvegarde & maintenance BDD")
# startapp / startproject : sortent complets
remplacer("widgets/control_panel/django_commands.py",
          r'( +)self\._run_cmd\(\[sys\.executable, str\(mp\), "startapp", app_name\].*?GLib\.timeout_add_seconds\(2, refresh_explorer\)',
          r"\1self._assist_startapp(mp, app_name)  # startapp + tout ce qu'une vraie application attend (widgets/django_assistance.py)", regex=True)
remplacer("widgets/control_panel/django_commands.py",
          r'( +)self\._run_cmd\(\[sys\.executable, "-m", "django", "startproject", project_name, "\."\], cwd=str\(root\), retract=True\).*?GLib\.timeout_add_seconds\(2, refresh_explorer\)',
          r"\1self._assist_startproject(root, project_name)  # startproject + structure de projet sérieux", regex=True)
remplacer("widgets/control_panel/django_commands.py",
          '                else:\n                    GLib.idle_add(self._fin_independant, cible, "", project_name)',
          '                else:\n                    from ..django_assistance import completer_projet\n                    completer_projet(cible / "manage.py", self._assist_log)  # structure de projet sérieux\n                    GLib.idle_add(self._fin_independant, cible, "", project_name)')
# icônes
remplacer("ui_icons.py", '    "docker_manager":',
          '    "dj_assist_projet":   ("emblem-system-symbolic", "ui_icons.py:dj_assist_projet"),\n    "dj_assist_app":      ("folder-new-symbolic", "ui_icons.py:dj_assist_app"),\n'
          '    "dj_assist_install": ("system-software-install-symbolic", "ui_icons.py:dj_assist_install"),\n    "docker_manager":')

_P = "widgets/control_panel/assistance_django.py:"
FR = {
    "ui_icons.py:dj_assist_projet": "Compléter le projet Django", "ui_icons.py:dj_assist_app": "Compléter une application Django",
    "ui_icons.py:dj_assist_install": "Installer et configurer automatiquement",
    "titre": "Assistance Django — installation et structure automatiques", "projet": "Projet complet", "app": "Compléter une app",
    "app_aide": "Ajoute à l'application choisie tout ce qui manque : urls, formulaires, tests, templates, static, signaux, admin, et API/tâches si DRF/Celery sont en place. Rien d'existant n'est écrasé.",
    "tip:projet": "Crée templates/, static/, media/, logs/, .gitignore, .env.example et requirements.txt, puis règle settings.py (dossiers, journalisation, compression GZip, connexions persistantes). Rien n'est écrasé.",
    "tip:app": "Complète une application existante avec les fichiers attendus d'un vrai projet, et les formulaires, l'admin, les serializers et l'API de ses modèles.",
    "tip:whitenoise": "Installe WhiteNoise et règle les fichiers statiques (gunicorn/uvicorn sans serveur web devant), puis lance collectstatic.",
    "tip:drf": "Installe Django REST Framework et django-filter, règle settings.py et les urls ; les applications reçoivent serializers et API.",
    "tip:celery": "Installe Celery et redis, crée <projet>/celery.py et règle le broker ; les applications reçoivent tasks.py.",
    "tip:cors": "Installe django-cors-headers et le règle (origines autorisées à compléter).",
    "tip:toolbar": "Installe Django Debug Toolbar, actif uniquement en DEBUG, avec ses urls.",
    "tip:redis": "Installe le client Redis ; le cache Redis s'active dès que la variable REDIS_URL est définie, sinon le cache local reste en place.",
    "log:cree": "  + {0}", "log:modifie": "  ~ {0} (bloc ajouté en fin de fichier)", "log:cmd": "▶ {0}", "log:erreur": "Erreur : {0}",
    "log:settings_absent": "settings.py introuvable : réglage impossible.", "log:pip_echec": "Échec de l'installation de {0}.",
    "log:pip_externe": "Le Python de l'application est protégé par le système (PEP 668) : installez le paquet dans son environnement ou autorisez pip, puis relancez le bouton.",
    "log:deja_installe": "  = {0} déjà installé", "log:deja_configure": "  = {0} déjà réglé dans settings.py",
    "log:tests_existants": "  = {0} contient déjà des tests : conservé tel quel", "log:app_prete": "Application {0} prête.",
    "app_ok": "Application {0} complète", "app_echec": "Échec de la création de l'application {0}", "projet_ok": "Projet {0} créé et complété",
    "projet_echec": "Échec de la création du projet {0}", "paquet_ok": "{0} installé et réglé", "paquet_echec": "{0} : échec (voir le terminal)",
    "projet_complete": "Projet complété", "aucune_app": "Aucune application dans ce projet",
}
EN = {
    "ui_icons.py:dj_assist_projet": "Complete the Django project", "ui_icons.py:dj_assist_app": "Complete a Django application",
    "ui_icons.py:dj_assist_install": "Install and configure automatically",
    "titre": "Django assistance — automatic install and structure", "projet": "Full project", "app": "Complete an app",
    "app_aide": "Adds everything missing to the chosen app: urls, forms, tests, templates, static, signals, admin, and API/tasks if DRF/Celery are set up. Nothing existing is overwritten.",
    "tip:projet": "Creates templates/, static/, media/, logs/, .gitignore, .env.example and requirements.txt, then configures settings.py (folders, logging, GZip compression, persistent connections). Nothing is overwritten.",
    "tip:app": "Completes an existing app with the files a real project expects, plus forms, admin, serializers and API for its models.",
    "tip:whitenoise": "Installs WhiteNoise and configures static files (gunicorn/uvicorn with no web server in front), then runs collectstatic.",
    "tip:drf": "Installs Django REST Framework and django-filter, configures settings.py and urls; apps get serializers and an API.",
    "tip:celery": "Installs Celery and redis, creates <project>/celery.py and configures the broker; apps get tasks.py.",
    "tip:cors": "Installs django-cors-headers and configures it (allowed origins to complete).",
    "tip:toolbar": "Installs Django Debug Toolbar, active only in DEBUG, with its urls.",
    "tip:redis": "Installs the Redis client; the Redis cache turns on as soon as REDIS_URL is set, otherwise the local cache stays.",
    "log:cree": "  + {0}", "log:modifie": "  ~ {0} (block added at the end of the file)", "log:cmd": "▶ {0}", "log:erreur": "Error: {0}",
    "log:settings_absent": "settings.py not found: cannot configure.", "log:pip_echec": "Installing {0} failed.",
    "log:pip_externe": "The application's Python is protected by the system (PEP 668): install the package in its environment or allow pip, then press the button again.",
    "log:deja_installe": "  = {0} already installed", "log:deja_configure": "  = {0} already configured in settings.py",
    "log:tests_existants": "  = {0} already holds tests: kept as is", "log:app_prete": "App {0} ready.",
    "app_ok": "App {0} complete", "app_echec": "Creating app {0} failed", "projet_ok": "Project {0} created and completed",
    "projet_echec": "Creating project {0} failed", "paquet_ok": "{0} installed and configured", "paquet_echec": "{0}: failed (see the terminal)",
    "projet_complete": "Project completed", "aucune_app": "No application in this project",
}
for langue, cat in (("fr", FR), ("en", EN)):
    p = R / "i18n_defaults" / f"{langue}.json"; s = p.read_text(encoding="utf-8")
    if _P + "titre" in s: continue
    ajout = ",\n".join(f"  {json.dumps(k if k.startswith('ui_icons.py:') else _P + k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}" for k, v in cat.items())
    p.write_text(s.rstrip().removesuffix("}").rstrip() + ",\n" + ajout + "\n}\n", encoding="utf-8")
    json.loads(p.read_text(encoding="utf-8"))  # le JSON doit rester valide

remplacer("obligation_pour_les_ia_avant_de_commencer.txt", "VARIABLES LOCALES : jamais",
          "CONTROL PANEL — exception 2026-11-27 (demande explicite : boutons Django « bruts » -> assistance complète) : nouvelle section « Assistance Django » (panel.py : 3 lignes ;\n"
          "widgets/control_panel/assistance_django.py), startapp/startproject branchés sur l'assistance (django_commands.py). Logique pure dans widgets/django_assistance.py ;\n"
          "ajouts dans settings.py/urls.py = blocs balisés « # >>> gscode:<clé> >>> » EN FIN de fichier, jamais de réécriture du code de l'utilisateur ; aucun fichier\n"
          "existant écrasé. Installation pip dans le Python qui lance manage.py (sys.executable), sur clic explicite seulement (exception DÉPENDANCES : demande explicite).\n\nVARIABLES LOCALES : jamais")
print("OK")
