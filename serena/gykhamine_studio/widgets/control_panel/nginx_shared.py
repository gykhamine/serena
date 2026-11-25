"""nginx_shared — moteur unique de rendu/écriture de nginx.conf.

Partagé entre :
  - widgets/control_panel/nginx_ssh.py (dialogue « Configuration Avancée
    Nginx » du panneau de contrôle : reverse proxy / load balancer HTTPS)
  - widgets/tor_hidden_service_dialog.py (pont Tor → backends locaux)

Pourquoi un seul module : les deux points d'entrée (HTTPS classique sur
443, et le pont Tor en loopback) doivent redistribuer vers le MÊME pool
de backends réel (même bloc `upstream`), sinon on maintient deux listes
de serveurs qui peuvent diverger silencieusement. Toute la logique de
lecture/écriture/validation de nginx.conf vit ici, une seule fois.

Sécurité de mise en production : chaque écriture est vérifiée avec
`nginx -t` avant d'être considérée comme appliquée ; en cas d'échec,
rien n'appelle `systemctl restart/reload` avec une configuration
invalide (ce qui couperait tous les sites déjà servis par ce Nginx).
"""
from __future__ import annotations
import re
import subprocess

from ...i18n import t, tf
from ...net_dualstack import ipv6_available


def _v6_listen(port) -> str:
    """Ligne `listen [::]:port;` (IPv6) à insérer APRÈS la ligne IPv4, ou chaîne vide si la
    machine n'a pas d'IPv6 (nginx refuse de démarrer sur une adresse qu'il ne peut pas lier)."""
    return f"\nlisten       [::]:{port};" if ipv6_available() else ""

DEFAULT_UPSTREAM_NAME = "gunicorn"
DEFAULT_NGINX_CONF_PATH = "/etc/nginx/nginx.conf"

# Marqueurs du bloc géré côté HTTPS / load balancer.
MARK_UPSTREAM = "# --- Upstream (pool de backends) ---"
MARK_HTTP_REDIRECT = "# --- Redirection HTTP vers HTTPS ---"
MARK_STATIC = "# --- Fichiers Statiques ---"
MARK_MEDIA = "# --- Fichiers Media (Sécurisés) ---"
MARK_PROXY = "# --- Proxy vers Gunicorn ---"
_ALL_MARKS = (MARK_UPSTREAM, MARK_HTTP_REDIRECT, MARK_STATIC, MARK_MEDIA, MARK_PROXY)

# Marqueurs du pont Tor (noms conservés à l'identique de l'ancienne
# implémentation de tor_hidden_service_dialog.py, pour rester compatible
# avec un torrc/nginx.conf déjà déployé par une version précédente).
TOR_BEGIN = "# --- GSCODE_TOR_NGINX_BEGIN ---"
TOR_END = "# --- GSCODE_TOR_NGINX_END ---"
_TOR_BLOCK_RE = re.compile(re.escape(TOR_BEGIN) + r".*?" + re.escape(TOR_END) + r"\n?", re.DOTALL)


def run_privileged(argv: list[str], input_text: str | None = None,
                    timeout: int = 15, log_cb=None) -> subprocess.CompletedProcess:
    """sudo -n d'abord (session/NOPASSWD déjà en cache), repli pkexec
    (authentification graphique Polkit) sinon — même convention que
    tor_hidden_service_dialog.py._run_privileged, partagée ici pour ne
    pas la dupliquer une troisième fois côté Nginx."""
    log_cb = log_cb or (lambda *_a: None)
    proc = subprocess.run(["sudo", "-n"] + argv, input=input_text,
                           capture_output=True, text=True, timeout=timeout)
    stderr_low = (proc.stderr or "").lower()
    if proc.returncode != 0 and ("password" in stderr_low or "terminal" in stderr_low or "mot de passe" in stderr_low):
        from ... import automation
        if automation.sans_fenetre():            # étape d'automatisation : pas de fenêtre Polkit, l'échec de sudo -n est rendu tel quel
            return proc
        log_cb(t("widgets/control_panel/nginx_shared.py:pkexec:fallback"))
        proc = subprocess.run(["pkexec"] + argv, input=input_text,
                               capture_output=True, text=True, timeout=max(timeout, 120))  # temps de saisir le mot de passe
    return proc


def get_upstream_name(cfg: dict) -> str:
    return cfg.get("nginx_upstream_name", DEFAULT_UPSTREAM_NAME)


def get_upstream_servers(cfg: dict, fallback_port=None) -> list[str]:
    raw = (cfg.get("nginx_upstream_servers") or "").strip()
    servers = [s.strip() for s in raw.split(",") if s.strip()]
    if not servers and fallback_port:
        servers = [f"127.0.0.1:{fallback_port}"]
    return servers


def _insert_into_http_block(content: str, snippet: str) -> str:
    """Insère `snippet` juste après l'ouverture `http {` — position
    toujours valide (les accolades restent équilibrées, peu importe où
    à l'intérieur du bloc on insère) : pas besoin de repérer l'accolade
    fermante correspondante. Si aucun bloc http{} n'existe (fichier
    absent/minimal), on l'ajoute nous-mêmes."""
    if re.search(r'http\s*\{', content):
        return re.sub(r'(http\s*\{)', lambda m: m.group(1) + "\n" + snippet, content, count=1)
    base = content.rstrip("\n")
    header = base + "\n\n" if base else ""
    return (
        f"{header}events {{\n    worker_connections 1024;\n}}\n\n"
        f"http {{\n    include       /etc/nginx/mime.types;\n"
        f"    default_type  application/octet-stream;\n    sendfile        on;\n"
        f"    keepalive_timeout  65;\n\n{snippet}\n}}\n"
    )


def _render_managed_block(cfg: dict) -> str:
    """Le bloc géré (upstream + redirection HTTP + serveur HTTPS avec
    static/media/proxy) — sans le wrapper events{}/http{}, pour pouvoir
    l'insérer tel quel dans un http{} déjà existant."""
    upstream_name = get_upstream_name(cfg)
    servers = get_upstream_servers(cfg) or ["127.0.0.1:8000"]
    servers_lines = "\n".join(f"    server {s};" for s in servers)
    server_name = cfg.get("nginx_server_name", "localhost")
    listen_port = cfg.get("nginx_listen_port", "443")
    v6_80 = _v6_listen(80)
    v6_ssl = f"\nlisten       [::]:{listen_port} ssl http2;" if ipv6_available() else ""
    ssl_cert = cfg.get("nginx_ssl_cert", "/etc/pki/nginx/server.crt")
    ssl_key = cfg.get("nginx_ssl_key", "/etc/pki/nginx/private/server.key")
    static_url = cfg.get("nginx_static_url", "/static/")
    static_path = cfg.get("nginx_static_path", "/chemin/vers/ton/projet/static/")
    media_url = cfg.get("nginx_media_url", "/media/")
    media_path = cfg.get("nginx_media_path", "/chemin/vers/ton/projet/media/")
    return f"""{MARK_UPSTREAM}
upstream {upstream_name} {{
    least_conn;
{servers_lines}
    keepalive 32;
}}

{MARK_HTTP_REDIRECT}
server {{
listen       80;{v6_80}
server_name  {server_name};
return 301 https://$host$request_uri;
}}

server {{
listen       {listen_port} ssl http2;{v6_ssl}
server_name  {server_name};

ssl_certificate  "{ssl_cert}";
ssl_certificate_key  "{ssl_key}";

{MARK_STATIC}
location {static_url} {{
alias {static_path};
expires 30d;
add_header Cache-Control "public, no-transform";
access_log off;
}}

{MARK_MEDIA}
location {media_url} {{
alias {media_path};
location ~* \\.(php|py|pl|sh|cgi|exe)$ {{
deny all;
}}
}}

{MARK_PROXY}
location / {{
proxy_pass http://{upstream_name};
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_connect_timeout 60s;
proxy_read_timeout 60s;
proxy_buffering on;
client_max_body_size 20M;
}}
}}"""


def _end_of_n_top_level_groups(text: str, start: int, n: int) -> int:
    """À partir de `start`, avance jusqu'à la fin du n-ième groupe {…}
    rencontré à ce niveau (accolades équilibrées) et renvoie l'index
    juste après son accolade fermante. Sert à isoler EXACTEMENT notre
    bloc géré (upstream{} + server{} redirection + server{} HTTPS) sans
    toucher au reste d'un nginx.conf qui héberge déjà d'autres sites."""
    depth = 0
    groups_done = 0
    i = start
    while i < len(text):
        c = text[i]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                groups_done += 1
                if groups_done >= n:
                    return i + 1
        i += 1
    return len(text)


def _read_conf(conf_path: str, log_cb) -> str:
    try:
        proc = run_privileged(["cat", conf_path], log_cb=log_cb, timeout=10)
        return proc.stdout if proc.returncode == 0 else ""
    except Exception as e:
        log_cb(f"❌ {e}")
        return ""


def ensure_skeleton(conf_path: str, cfg: dict, log_cb=None) -> str:
    """Garantit que conf_path contient déjà les 5 marqueurs attendus par
    apply_nginx_config, en préservant tout le reste du fichier (autres
    server{}/vhosts) : sans ce bootstrap, un nginx.conf frais (sortie de
    paquet, sans nos marqueurs) laisse toutes les substitutions ciblées
    de apply_nginx_config sans ancre où s'insérer, et la config
    load-balancer + HTTPS ne prend jamais effet réellement."""
    log_cb = log_cb or (lambda *_a: None)
    content = _read_conf(conf_path, log_cb)
    if content and all(m in content for m in _ALL_MARKS):
        return content
    log_cb(t("widgets/control_panel/nginx_shared.py:bootstrap:1"))
    return _insert_into_http_block(content, _render_managed_block(cfg))


def apply_nginx_config(cfg: dict, log_cb=None) -> bool:
    """Met à jour nginx.conf (upstream/load-balancer, redirection HTTPS,
    static/media, proxy) à partir de cfg, écrit le résultat, puis valide
    avec `nginx -t` avant de considérer l'opération réussie. Ne fait
    JAMAIS confiance à une config non testée : c'est cette validation qui
    manquait pour une mise en production sereine."""
    log_cb = log_cb or (lambda *_a: None)
    conf_path = cfg.get("nginx_conf_path", DEFAULT_NGINX_CONF_PATH)
    upstream_name = get_upstream_name(cfg)
    servers = get_upstream_servers(cfg)
    if not servers:
        log_cb(t("widgets/control_panel/nginx_shared.py:apply:no_servers"))
        return False

    full_content = ensure_skeleton(conf_path, cfg, log_cb)
    servers_lines = "\n".join(f"    server {s};" for s in servers)
    escaped_name = re.escape(upstream_name)

    # On isole STRICTEMENT notre bloc géré (upstream{} + server{} de
    # redirection + server{} HTTPS) avant toute substitution, pour ne
    # jamais toucher un autre site déjà présent dans le même nginx.conf
    # (server_name, ssl_certificate, listen 443... y existent peut-être
    # aussi, pour un domaine différent).
    if MARK_UPSTREAM not in full_content:
        log_cb(t("widgets/control_panel/nginx_shared.py:apply:no_marker"))
        return False
    span_start = full_content.index(MARK_UPSTREAM)
    span_end = _end_of_n_top_level_groups(full_content, span_start, 3)
    head, content, tail = full_content[:span_start], full_content[span_start:span_end], full_content[span_end:]

    if re.search(rf'upstream\s+{escaped_name}\s*\{{', content):
        # Bloc plat (jamais d'accolade imbriquée dans un upstream{}) : on
        # peut remplacer tout le bloc jusqu'à sa première accolade
        # fermante par une version fraîche complète (least_conn + serveurs
        # + keepalive), sans dépendre de ce qui s'y trouvait avant.
        replacement = f"upstream {upstream_name} {{\n    least_conn;\n{servers_lines}\n    keepalive 32;\n}}"
        content = re.sub(rf'upstream\s+{escaped_name}\s*\{{.*?\}}',
                          lambda m: replacement, content, count=1, flags=re.DOTALL)
    else:
        upstream_block = f"{MARK_UPSTREAM}\nupstream {upstream_name} {{\n    least_conn;\n{servers_lines}\n    keepalive 32;\n}}\n"
        content = re.sub(rf'(\s*{re.escape(MARK_HTTP_REDIRECT)}\s*server\s*\{{)',
                          lambda m: "\n" + upstream_block + m.group(1), content, count=1)

    server_name = cfg.get("nginx_server_name", "localhost")
    content = re.sub(r'server_name\s+[^;]+;', lambda m: f'server_name  {server_name};', content)

    force_https = cfg.get("nginx_force_https", True)
    listen_port = cfg.get("nginx_listen_port", "443")
    v6_80 = _v6_listen(80)
    if force_https:
        redirect_text = f"""{MARK_HTTP_REDIRECT}
server {{
listen       80;{v6_80}
server_name  {server_name};
return 301 https://$host$request_uri;
}}"""
    else:
        redirect_text = f"""{MARK_HTTP_REDIRECT}
server {{
listen       80;{v6_80}
server_name  {server_name};
}}"""
    content = re.sub(rf'{re.escape(MARK_HTTP_REDIRECT)}\s*server\s*\{{[^}}]+\}}',
                      lambda m: redirect_text, content, count=1, flags=re.DOTALL)

    # IPv6 : on retire d'abord d'éventuelles anciennes lignes [::] (jamais de doublon, et aucune
    # ligne IPv6 si la machine n'en a plus), puis on réajoute proprement celle du port HTTPS.
    content = re.sub(r'\n?[ \t]*listen\s+\[::\]:\d+\s+ssl\s+http2;', '', content)
    content = re.sub(r'listen\s+443\s+ssl\s+http2;', lambda m: f'listen       {listen_port} ssl http2;', content)
    if ipv6_available():
        content = re.sub(rf'(listen\s+{re.escape(str(listen_port))}\s+ssl\s+http2;)', lambda m: m.group(1) + f'\nlisten       [::]:{listen_port} ssl http2;', content, count=1)
    ssl_cert = cfg.get("nginx_ssl_cert", "/etc/pki/nginx/server.crt")
    ssl_key = cfg.get("nginx_ssl_key", "/etc/pki/nginx/private/server.key")
    content = re.sub(r'ssl_certificate\s+[^;]+;', lambda m: f'ssl_certificate  "{ssl_cert}";', content, count=1)
    content = re.sub(r'ssl_certificate_key\s+[^;]+;', lambda m: f'ssl_certificate_key  "{ssl_key}";', content, count=1)

    static_url = cfg.get("nginx_static_url", "/static/")
    static_path = cfg.get("nginx_static_path", "/chemin/vers/ton/projet/static/")
    new_static = f"""{MARK_STATIC}
location {static_url} {{
alias {static_path};
expires 30d;
add_header Cache-Control "public, no-transform";
access_log off;
}}"""
    content = re.sub(rf'{re.escape(MARK_STATIC)}\s*location\s+\S+\s*\{{.*?\n\s*\}}',
                      lambda m: new_static, content, count=1, flags=re.DOTALL)

    media_url = cfg.get("nginx_media_url", "/media/")
    media_path = cfg.get("nginx_media_path", "/chemin/vers/ton/projet/media/")
    new_media = f"""{MARK_MEDIA}
location {media_url} {{
alias {media_path};
location ~* \\.(php|py|pl|sh|cgi|exe)$ {{
deny all;
}}
}}"""
    content = re.sub(rf'{re.escape(MARK_MEDIA)}\s*location\s+\S+\s*\{{.*?\n\s*\}}\s*\n\s*\}}',
                      lambda m: new_media, content, count=1, flags=re.DOTALL)

    proxy_pass_url = cfg.get("nginx_proxy_pass", f"http://{upstream_name}")
    max_body = cfg.get("nginx_max_body", "20M")
    read_timeout = cfg.get("nginx_read_timeout", "60s")
    connect_timeout = cfg.get("nginx_connect_timeout", "60s")
    proxy_buffering = "on" if cfg.get("nginx_proxy_buffering", True) else "off"
    new_location = f"""{MARK_PROXY}
location / {{
proxy_pass {proxy_pass_url};
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_connect_timeout {connect_timeout};
proxy_read_timeout {read_timeout};
proxy_buffering {proxy_buffering};
client_max_body_size {max_body};
}}"""
    content = re.sub(rf'{re.escape(MARK_PROXY)}\s*location\s+/\s*\{{.*?\n\s*\}}',
                      lambda m: new_location, content, count=1, flags=re.DOTALL)

    if not cfg.get("nginx_security_headers", True):
        content = re.sub(r'^\s*add_header\s+[^;]+;\s*$', '', content, flags=re.MULTILINE)

    custom_redirects = cfg.get("nginx_custom_redirects", "")
    if custom_redirects.strip():
        redirect_lines = []
        for r in custom_redirects.split('\n'):
            if '->' in r:
                parts = r.split('->')
                redirect_lines.append(f"    rewrite ^{parts[0].strip()}$ {parts[1].strip()} permanent;")
        if redirect_lines:
            redirect_block = "\n".join(redirect_lines) + "\n"
            content = re.sub(re.escape(MARK_PROXY), lambda m, rb=redirect_block: rb + "\n" + m.group(0),
                              content, count=1)

    content = head + content + tail

    try:
        proc = run_privileged(["tee", conf_path], input_text=content, log_cb=log_cb, timeout=15)
        if proc.returncode != 0:
            log_cb(tf("widgets/control_panel/nginx_shared.py:apply:write_failed", proc.stderr.strip()))
            return False
    except Exception as e:
        log_cb(f"❌ {e}")
        return False

    try:
        test = run_privileged(["nginx", "-t"], log_cb=log_cb, timeout=15)
        log_cb((test.stdout or "") + (test.stderr or ""))
        if test.returncode != 0:
            log_cb(t("widgets/control_panel/nginx_shared.py:apply:invalid"))
            return False
    except Exception as e:
        log_cb(f"❌ {e}")
        return False

    log_cb(t("widgets/control_panel/nginx_shared.py:apply:ok"))
    return True


def ensure_tor_bridge(cfg: dict, local_port=None, nginx_port=8090, log_cb=None) -> tuple[bool, int]:
    """Ajoute/actualise, DANS LE MÊME nginx.conf, un petit serveur dédié
    écoutant en LOOPBACK UNIQUEMENT (127.0.0.1:nginx_port, jamais exposé
    directement sur le réseau) qui redistribue vers le MÊME pool de
    backends (`upstream {upstream_name}`) que la configuration HTTPS
    classique — un seul pool de load-balancing, deux portes d'entrée
    (accès normal en HTTPS, et ce pont pour le HiddenServicePort Tor qui
    reçoit le trafic .onion et le redistribue en backend par le réseau
    classique). Bloquant — à appeler depuis un thread.

    Retourne (ok, nginx_port) : nginx_port est le port à donner en cible
    au HiddenServicePort Tor.
    """
    log_cb = log_cb or (lambda *_a: None)
    servers = get_upstream_servers(cfg, fallback_port=local_port)
    if not servers:
        log_cb(t("widgets/control_panel/nginx_shared.py:tor:no_servers"))
        return False, nginx_port

    work_cfg = dict(cfg)
    if not (work_cfg.get("nginx_upstream_servers") or "").strip():
        work_cfg["nginx_upstream_servers"] = ", ".join(servers)

    if not apply_nginx_config(work_cfg, log_cb):
        return False, nginx_port

    upstream_name = get_upstream_name(work_cfg)
    conf_path = work_cfg.get("nginx_conf_path", DEFAULT_NGINX_CONF_PATH)
    content = _read_conf(conf_path, log_cb)
    if not content:
        log_cb(tf("widgets/control_panel/nginx_shared.py:nginx:2", conf_path))
        return False, nginx_port

    content = _TOR_BLOCK_RE.sub("", content)
    bridge = (
        f"{TOR_BEGIN}\n"
        f"server {{\n"
        f"    listen 127.0.0.1:{nginx_port};\n"
        f"    server_name _;\n"
        f"    location / {{\n"
        f"        proxy_pass http://{upstream_name};\n"
        f"        proxy_set_header Host $host;\n"
        f"        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n"
        f"        proxy_set_header X-Forwarded-Proto $scheme;\n"
        f"        proxy_connect_timeout 60s;\n"
        f"        proxy_read_timeout 60s;\n"
        f"    }}\n"
        f"}}\n"
        f"{TOR_END}\n"
    )
    new_content = _insert_into_http_block(content, bridge)

    try:
        proc = run_privileged(["tee", conf_path], input_text=new_content, log_cb=log_cb, timeout=15)
        if proc.returncode != 0:
            log_cb(f"❌ {proc.stderr.strip()}")
            return False, nginx_port
    except Exception as e:
        log_cb(f"❌ {e}")
        return False, nginx_port

    try:
        test = run_privileged(["nginx", "-t"], log_cb=log_cb, timeout=15)
        log_cb((test.stdout or "") + (test.stderr or ""))
        if test.returncode != 0:
            log_cb(t("widgets/control_panel/nginx_shared.py:nginx:3"))
            return False, nginx_port
        run_privileged(["systemctl", "reload", "nginx"], log_cb=log_cb, timeout=20)
    except Exception as e:
        log_cb(f"❌ {e}")
        return False, nginx_port

    log_cb(tf("widgets/control_panel/nginx_shared.py:nginx:4", nginx_port, len(servers)))
    return True, nginx_port
