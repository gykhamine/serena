"""Assistant de déploiement (navigateur intégré) : étapes et commandes par plateforme, sans GTK (testable seul).

Le texte affiché (titre et explication de chaque étape) n'est PAS ici : il vit dans les catalogues de langue
(clés « widgets/deploy_guide.py:<id>_t » et « …_d »). Ici : l'ordre des étapes, les liens et les commandes à copier.
Un emplacement {user} {repo} {proj} {app} {pyv} {host} est remplacé par la saisie de la personne (fill) ; toute autre
accolade (ex. ${{Postgres.DATABASE_URL}}) reste telle quelle.
"""
from __future__ import annotations

import os
import re
import subprocess

CHAMPS = ("user", "repo", "proj", "app", "pyv", "host")  # ordre d'affichage des champs
DEFAUTS = {"user": "USERNAME", "repo": "https://github.com/USERNAME/PROJECT.git", "proj": "PROJECT",
           "app": "project", "pyv": "3.13", "host": "example.com"}
_EMPL = re.compile(r"\{(" + "|".join(CHAMPS) + r")\}")


def fill(texte: str, valeurs: dict) -> str:
    """Remplace les emplacements connus ; une valeur vide retombe sur son exemple (DEFAUTS)."""
    return _EMPL.sub(lambda m: (valeurs.get(m.group(1)) or "").strip() or DEFAUTS[m.group(1)], texte)


def S(ident, url=None, *cmds):
    return (ident, url, [c.strip("\n") for c in cmds])


_SETTINGS = '''cat >> {proj}/settings.py <<'EOF'

import os as _os
SECRET_KEY = _os.environ.get("SECRET_KEY", SECRET_KEY)
if "DEBUG" in _os.environ:
    DEBUG = _os.environ["DEBUG"] == "1"
if "ALLOWED_HOSTS" in _os.environ:
    ALLOWED_HOSTS = [h for h in _os.environ["ALLOWED_HOSTS"].split(",") if h]
if "CSRF_TRUSTED_ORIGINS" in _os.environ:
    CSRF_TRUSTED_ORIGINS = [o for o in _os.environ["CSRF_TRUSTED_ORIGINS"].split(",") if o]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
STATIC_ROOT = BASE_DIR / "staticfiles"
if "whitenoise.middleware.WhiteNoiseMiddleware" not in MIDDLEWARE:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
if _os.environ.get("DATABASE_URL"):
    import dj_database_url
    DATABASES["default"] = dj_database_url.parse(_os.environ["DATABASE_URL"], conn_max_age=600)
EOF'''

COMMUN = [
    S("c_git", None,
      "printf '%s\\n' '.env' 'db.sqlite3' '__pycache__/' '*.pyc' '.venv/' 'staticfiles/' 'media/' >> .gitignore",
      "git init\ngit add .\ngit commit -m \"Initial commit\"\ngit branch -M main\ngit remote add origin {repo}\ngit push -u origin main"),
    S("c_req", None,
      'python -m pip install gunicorn whitenoise dj-database-url "psycopg[binary]"',
      "python -m pip freeze > requirements.txt"),
    S("c_settings", None, _SETTINGS, "python manage.py check\npython manage.py collectstatic --noinput",
      "git add .\ngit commit -m \"Production settings\"\ngit push"),
    S("c_secret", None, 'python -c "import secrets; print(secrets.token_urlsafe(50))"'),
]

_UPDATE_VENV = ("cd ~/{app}\ngit pull\nsource ~/.virtualenvs/{app}-venv/bin/activate\npip install -r requirements.txt\n"
                "python manage.py migrate --noinput\npython manage.py collectstatic --noinput")

PLATEFORMES = {
    "PythonAnywhere": [
        S("pa_signup", "https://www.pythonanywhere.com/registration/register/beginner/"),
        S("pa_console", "https://www.pythonanywhere.com/user/{user}/consoles/"),
        S("pa_clone", None, "git clone {repo} ~/{app}"),
        S("pa_venv", None, "mkvirtualenv --python=/usr/bin/python{pyv} {app}-venv\ncd ~/{app}\npip install -r requirements.txt"),
        S("pa_migrate", None, "cd ~/{app}\npython manage.py migrate --noinput\npython manage.py collectstatic --noinput\npython manage.py createsuperuser"),
        S("pa_web", "https://www.pythonanywhere.com/user/{user}/webapps/"),
        S("pa_paths", None, "/home/{user}/{app}", "/home/{user}/.virtualenvs/{app}-venv"),
        S("pa_wsgi", None, "import os\nimport sys\n\npath = '/home/{user}/{app}'\nif path not in sys.path:\n    sys.path.insert(0, path)\n\n"
          "os.environ['DJANGO_SETTINGS_MODULE'] = '{proj}.settings'\nos.environ['SECRET_KEY'] = 'PASTE_SECRET_KEY'\nos.environ['DEBUG'] = '0'\n"
          "os.environ['ALLOWED_HOSTS'] = '{user}.pythonanywhere.com'\nos.environ['CSRF_TRUSTED_ORIGINS'] = 'https://{user}.pythonanywhere.com'\n\n"
          "from django.core.wsgi import get_wsgi_application\napplication = get_wsgi_application()"),
        S("pa_static", None, "/static/", "/home/{user}/{app}/staticfiles", "/media/", "/home/{user}/{app}/media"),
        S("pa_reload", "https://{user}.pythonanywhere.com"),
        S("pa_update", None, _UPDATE_VENV),
    ],
    "Render": [
        S("rn_signup", "https://dashboard.render.com/register"),
        S("rn_build", None,
          "printf '%s\\n' '#!/usr/bin/env bash' 'set -o errexit' 'pip install -r requirements.txt' 'python manage.py collectstatic --noinput' "
          "'python manage.py migrate --noinput' 'python manage.py createsuperuser --noinput || true' > build.sh\nchmod +x build.sh\n"
          "git add build.sh\ngit update-index --chmod=+x build.sh\ngit commit -m \"Render build script\"\ngit push"),
        S("rn_db", "https://dashboard.render.com/new/database"),
        S("rn_web", "https://dashboard.render.com/select-repo?type=web", "./build.sh", "python -m gunicorn {proj}.wsgi:application"),
        S("rn_env", None, "PYTHON_VERSION={pyv}.0\nSECRET_KEY=PASTE_SECRET_KEY\nDEBUG=0\nALLOWED_HOSTS=.onrender.com\n"
          "CSRF_TRUSTED_ORIGINS=https://*.onrender.com\nDATABASE_URL=PASTE_INTERNAL_DATABASE_URL\nDJANGO_SUPERUSER_USERNAME=admin\n"
          "DJANGO_SUPERUSER_EMAIL=admin@example.com\nDJANGO_SUPERUSER_PASSWORD=CHOOSE_A_STRONG_PASSWORD"),
        S("rn_deploy", "https://dashboard.render.com"),
        S("rn_update", None, "git add .\ngit commit -m \"Update\"\ngit push"),
    ],
    "Hostinger": [
        S("hs_signup", "https://www.hostinger.com/vps-hosting"),
        S("hs_ssh", None, "ssh root@{host}"),
        S("hs_user", None, "adduser deploy\nusermod -aG sudo deploy\nsu - deploy"),
        S("hs_pkgs", None, "sudo apt update && sudo apt -y upgrade\nsudo apt -y install python3-venv python3-pip git nginx firewalld",
          "sudo systemctl enable --now firewalld\nsudo firewall-cmd --permanent --add-service=ssh --add-service=http --add-service=https\nsudo firewall-cmd --reload"),
        S("hs_clone", None, "git clone {repo} ~/{app}\ncd ~/{app}\npython3 -m venv .venv\nsource .venv/bin/activate\npip install -r requirements.txt"),
        S("hs_env", None, "cat > ~/{app}/.env <<EOF\nSECRET_KEY=$(python3 -c \"import secrets; print(secrets.token_urlsafe(50))\")\nDEBUG=0\n"
          "ALLOWED_HOSTS={host}\nCSRF_TRUSTED_ORIGINS=http://{host}\nEOF\nchmod 600 ~/{app}/.env"),
        S("hs_migrate", None, "cd ~/{app}\nsource .venv/bin/activate\nset -a; . ./.env; set +a\npython manage.py migrate --noinput\n"
          "python manage.py collectstatic --noinput\npython manage.py createsuperuser"),
        S("hs_gunicorn", None, "sudo tee /etc/systemd/system/{app}.service > /dev/null <<'EOF'\n[Unit]\nDescription=Gunicorn {app}\nAfter=network.target\n\n"
          "[Service]\nUser=deploy\nGroup=www-data\nWorkingDirectory=/home/deploy/{app}\nEnvironmentFile=/home/deploy/{app}/.env\n"
          "RuntimeDirectory={app}\nExecStart=/home/deploy/{app}/.venv/bin/gunicorn --workers 3 --bind unix:/run/{app}/gunicorn.sock {proj}.wsgi:application\n"
          "Restart=on-failure\n\n[Install]\nWantedBy=multi-user.target\nEOF",
          "sudo systemctl daemon-reload\nsudo systemctl enable --now {app}\nsudo systemctl status {app} --no-pager"),
        S("hs_nginx", None, "sudo tee /etc/nginx/sites-available/{app} > /dev/null <<'EOF'\nserver {\n    listen 80;\n    server_name {host};\n\n"
          "    location /static/ { alias /home/deploy/{app}/staticfiles/; }\n    location /media/ { alias /home/deploy/{app}/media/; }\n\n"
          "    location / {\n        include proxy_params;\n        proxy_pass http://unix:/run/{app}/gunicorn.sock;\n    }\n}\nEOF",
          "sudo chmod 711 /home/deploy\nsudo ln -sf /etc/nginx/sites-available/{app} /etc/nginx/sites-enabled/{app}\n"
          "sudo rm -f /etc/nginx/sites-enabled/default\nsudo nginx -t && sudo systemctl restart nginx"),
        S("hs_https", None, "sudo apt -y install certbot python3-certbot-nginx\nsudo certbot --nginx -d {host}",
          "sed -i 's#^CSRF_TRUSTED_ORIGINS=.*#CSRF_TRUSTED_ORIGINS=https://{host}#' ~/{app}/.env\nsudo systemctl restart {app}"),
        S("hs_update", None, "cd ~/{app}\ngit pull\nsource .venv/bin/activate\npip install -r requirements.txt\nset -a; . ./.env; set +a\n"
          "python manage.py migrate --noinput\npython manage.py collectstatic --noinput\nsudo systemctl restart {app}"),
    ],
    "Railway": [
        S("rw_signup", "https://railway.com"),
        S("rw_procfile", None,
          "printf '%s\\n' 'web: python manage.py migrate --noinput && python manage.py collectstatic --noinput && "
          "(python manage.py createsuperuser --noinput || true) && python -m gunicorn {proj}.wsgi --bind 0.0.0.0:$PORT' > Procfile\n"
          "git add Procfile\ngit commit -m \"Railway Procfile\"\ngit push"),
        S("rw_project", "https://railway.com/new"),
        S("rw_db"),
        S("rw_domain"),
        S("rw_vars", None, "SECRET_KEY=PASTE_SECRET_KEY\nDEBUG=0\nALLOWED_HOSTS=.up.railway.app\nCSRF_TRUSTED_ORIGINS=https://*.up.railway.app\n"
          "DATABASE_URL=${{Postgres.DATABASE_URL}}\nDJANGO_SUPERUSER_USERNAME=admin\nDJANGO_SUPERUSER_EMAIL=admin@example.com\n"
          "DJANGO_SUPERUSER_PASSWORD=CHOOSE_A_STRONG_PASSWORD"),
        S("rw_check", "https://railway.com/dashboard"),
        S("rw_update", None, "git add .\ngit commit -m \"Update\"\ngit push"),
    ],
    "Fly.io": [
        S("fl_signup", "https://fly.io/app/sign-up"),
        S("fl_cli", None, "curl -L https://fly.io/install.sh | sh", 'export PATH="$HOME/.fly/bin:$PATH"\nfly version\nfly auth login'),
        S("fl_files", None, "cat > Dockerfile <<'EOF'\nFROM python:{pyv}-slim\nENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1\nWORKDIR /app\n"
          "COPY requirements.txt .\nRUN pip install --no-cache-dir -r requirements.txt\nCOPY . .\nRUN python manage.py collectstatic --noinput\n"
          "EXPOSE 8080\nCMD [\"gunicorn\", \"{proj}.wsgi:application\", \"--bind\", \"0.0.0.0:8080\"]\nEOF",
          "printf '%s\\n' '.git' '__pycache__/' '*.pyc' '.venv/' '.env' 'db.sqlite3' > .dockerignore\ngit add Dockerfile .dockerignore\n"
          "git commit -m \"Fly.io Dockerfile\"\ngit push"),
        S("fl_launch", None, "fly launch --name {app} --no-deploy"),
        S("fl_secrets", None, 'fly secrets set SECRET_KEY=PASTE_SECRET_KEY DEBUG=0 ALLOWED_HOSTS=.fly.dev CSRF_TRUSTED_ORIGINS="https://*.fly.dev"'),
        S("fl_deploy", None, "fly deploy\nfly open"),
        S("fl_admin", None, 'fly ssh console -C "python manage.py migrate --noinput"', 'fly ssh console --pty -C "python manage.py createsuperuser"'),
        S("fl_update", None, "fly deploy\nfly logs"),
    ],
    "DigitalOcean": [
        S("do_signup", "https://cloud.digitalocean.com/registrations/new"),
        S("do_app", "https://cloud.digitalocean.com/apps/new"),
        S("do_run", None, "gunicorn --worker-tmp-dir /dev/shm --bind 0.0.0.0:8080 {proj}.wsgi:application"),
        S("do_db"),
        S("do_env", None, "SECRET_KEY=PASTE_SECRET_KEY\nDEBUG=0\nALLOWED_HOSTS=.ondigitalocean.app\nCSRF_TRUSTED_ORIGINS=https://*.ondigitalocean.app\n"
          "DATABASE_URL=${db.DATABASE_URL}\nDJANGO_SUPERUSER_USERNAME=admin\nDJANGO_SUPERUSER_EMAIL=admin@example.com\n"
          "DJANGO_SUPERUSER_PASSWORD=CHOOSE_A_STRONG_PASSWORD"),
        S("do_job", None, "python manage.py migrate --noinput && (python manage.py createsuperuser --noinput || true)"),
        S("do_deploy", "https://cloud.digitalocean.com/apps"),
        S("do_update", None, "git add .\ngit commit -m \"Update\"\ngit push"),
    ],
    "Heroku": [
        S("hk_signup", "https://signup.heroku.com"),
        S("hk_cli", None, "curl https://cli-assets.heroku.com/install.sh | sh", "heroku --version\nheroku login"),
        S("hk_files", None, "printf '%s\\n' 'web: gunicorn {proj}.wsgi --log-file -' 'release: python manage.py migrate --noinput' > Procfile\n"
          "printf '%s\\n' '{pyv}' > .python-version\ngit add Procfile .python-version\ngit commit -m \"Heroku files\"\ngit push"),
        S("hk_create", None, "heroku create {app}\ngit remote -v"),
        S("hk_db", None, "heroku addons:plans heroku-postgresql", "heroku addons:create heroku-postgresql:essential-0"),
        S("hk_config", None, 'heroku config:set SECRET_KEY=PASTE_SECRET_KEY DEBUG=0 ALLOWED_HOSTS=.herokuapp.com CSRF_TRUSTED_ORIGINS="https://*.herokuapp.com"'),
        S("hk_push", None, "git push heroku main\nheroku logs --tail"),
        S("hk_admin", None, "heroku run python manage.py createsuperuser\nheroku open"),
        S("hk_update", None, "git add .\ngit commit -m \"Update\"\ngit push heroku main"),
    ],
}


def etapes(plateforme):
    """Étapes communes (préparation) puis celles de la plateforme : [(id, url, [commandes])]."""
    return COMMUN + PLATEFORMES.get(plateforme, [])


def champs_utilises(plateforme):
    """Champs du formulaire dont la plateforme a besoin (lus dans ses commandes et liens) ; dépôt et projet toujours."""
    vus = {"repo", "proj"}
    for _i, url, cmds in etapes(plateforme):
        for s in ([url] if url else []) + cmds:
            vus.update(_EMPL.findall(s))
    return [c for c in CHAMPS if c in vus]


def cles_textes():
    """Toutes les clés de catalogue attendues pour les étapes (suffixes _t titre, _d explication)."""
    ids = [i for i, _u, _c in COMMUN] + [i for p in PLATEFORMES.values() for i, _u, _c in p]
    return [f"widgets/deploy_guide.py:{i}{s}" for i in ids for s in ("_t", "_d")]


def nettoyer_url_git(url):
    """Adresse ssh de GitHub -> https ; jamais d'identifiant ni de jeton dans un champ affiché."""
    url = re.sub(r"^git@([^:]+):", r"https://\1/", url)
    return re.sub(r"//[^/@]+@", "//", url)


def _lecture_git(racine):
    try:
        r = subprocess.run(["git", "-C", str(racine), "remote", "get-url", "origin"], capture_output=True, text=True, timeout=3)
    except Exception:
        return ""
    return nettoyer_url_git(r.stdout.strip() if r.returncode == 0 else "")


def detecter_projet(racine):
    """Valeurs de départ lues dans le projet ouvert : {proj, app, repo} (clés absentes si introuvables)."""
    out = {}
    if not racine or not os.path.isdir(str(racine)):
        return out
    base = str(racine)
    for dossier, sous, fichiers in os.walk(base):
        sous[:] = [d for d in sous if d not in (".git", ".venv", "venv", "node_modules", "__pycache__", "base_projects")]
        if dossier[len(base):].count(os.sep) > 2:
            sous[:] = []
        if "wsgi.py" in fichiers:
            out["proj"] = os.path.basename(dossier)
            break
    nom = out.get("proj") or os.path.basename(base.rstrip(os.sep))
    app = re.sub(r"[^a-z0-9-]+", "-", nom.lower()).strip("-")
    if app:
        out["app"] = app
    repo = _lecture_git(base)
    if repo:
        out["repo"] = repo
    return out
