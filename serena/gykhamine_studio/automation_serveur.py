"""automation_serveur.py — Actions de démarrage « serveur » de l'éditeur no-code (suite du catalogue de automation.py).

Même règles que automation.py : chaque action est sans fenêtre ni question (personne devant l'écran), attend la fin réelle du travail,
lève une erreur claire si elle échoue (l'étape est alors retentée puis journalisée, la chaîne continue) et peut être rejouée sans effet de bord :
déjà fait = rien à refaire, car la chaîne peut être relancée périodiquement.
Les commandes root passent par `sudo -n` (jamais de fenêtre pkexec) ; sans sudo sans mot de passe, l'étape échoue net.
Pensé pour Fedora (dnf, firewalld, SELinux) ; apt et ufw sont repris quand ils sont seuls présents.
Le catalogue (groupes, ordre) est dans automation._DEMARRAGE ; ce module n'est importé qu'au moment d'exécuter une étape."""
from __future__ import annotations
from .i18n import t, tf
import calendar, importlib, ipaddress, os, re, shutil, socket, ssl, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path
from . import automation as _a
from .erreurs import signaler_erreur
from .i18n import t_ou

_NOM = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.@:+-]*$")          # nom de service / paquet / domaine : jamais d'espace ni de métacaractère
_SSL_DIR = "/etc/pki/nginx"
_SSL_CERT, _SSL_KEY = f"{_SSL_DIR}/server.crt", f"{_SSL_DIR}/private/server.key"


# ── Outils communs ───────────────────────────────────────────────────────────────────────────────────────────────
def _m(cle: str, defaut: str, *args) -> str:
    """Message dans la langue active (clé « automation_serveur.py:<cle> »), sinon le texte français du code."""
    texte = t_ou("automation_serveur.py:" + cle, defaut)
    try:
        return texte.format(*args)
    except (IndexError, KeyError, ValueError):
        return defaut.format(*args)


def _fin(r) -> str:
    """Dernière ligne utile de la sortie d'une commande (pour les messages d'erreur)."""
    lignes = [x for x in ((r.stderr or "") + "\n" + (r.stdout or "")).splitlines() if x.strip()]
    return (lignes[-1] if lignes else f"code {r.returncode}")[-300:]


def _exiger_root() -> None:
    """Sudo sans mot de passe (ou déjà root) : sinon échec net, au lieu d'une fenêtre d'authentification que personne ne validera."""
    if os.geteuid() == 0:
        return
    if subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=10).returncode != 0:
        raise RuntimeError(_m("err:sudo", "sudo sans mot de passe requis en automatisation (personne pour valider la demande)"))


def _root(argv: list[str], timeout: int = 60, entree: str | None = None) -> subprocess.CompletedProcess:
    """Commande root, sans question. Jamais d'exception sur un code de retour : à l'appelant de le lire."""
    _exiger_root()
    if os.geteuid() == 0:
        return subprocess.run(argv, input=entree, capture_output=True, text=True, timeout=timeout)
    return importlib.import_module(f"{_a.PKG}.widgets.control_panel.nginx_shared").run_privileged(argv, input_text=entree, timeout=timeout)


def _root_ok(argv: list[str], timeout: int = 60, entree: str | None = None) -> subprocess.CompletedProcess:
    r = _root(argv, timeout, entree)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(argv[:3])} : {_fin(r)}")
    return r


def _run(argv: list[str], timeout: int = 60, **kw) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL, **kw)
    except FileNotFoundError:
        raise RuntimeError(_m("err:absent", "Commande introuvable : {0}", argv[0]))


def _nom(valeur, quoi: str) -> str:
    v = str(valeur).strip()
    if not _NOM.match(v):
        raise RuntimeError(_m("err:nom", "Valeur invalide pour {0} : « {1} »", quoi, v))
    return v


def _liste(texte) -> list[str]:
    return [x for x in re.split(r"[,\s;]+", str(texte)) if x]


def _projet() -> Path:
    """Dossier du projet Django ouvert (celui de manage.py)."""
    mp = _a.call_method(_a._APP, *_a._DJ, "_manage_path", {})
    if not mp:
        raise RuntimeError(_m("err:projet", "Aucun projet Django ouvert."))
    return Path(mp).parent


def _paquets_manquants(noms: list[str]) -> list[str]:
    if shutil.which("rpm"):
        return [n for n in noms if _run(["rpm", "-q", n]).returncode != 0]
    if shutil.which("dpkg"):
        return [n for n in noms if _run(["dpkg", "-s", n]).returncode != 0]
    raise RuntimeError(_m("err:gestionnaire", "Ni dnf/rpm ni apt/dpkg : gestionnaire de paquets inconnu."))


def _installer(noms: list[str], attente: int = 900) -> None:
    gest = ["dnf", "install", "-y"] if shutil.which("dnf") else ["apt-get", "install", "-y"]
    r = _root(gest + noms, timeout=max(60, int(attente)))
    if r.returncode != 0:
        raise RuntimeError(_m("err:installation", "Installation impossible ({0}) : {1}", " ".join(noms), _fin(r)))


def _fichier_root(chemin: str, contenu: str) -> bool:
    """Écrit `contenu` dans `chemin` (root) seulement s'il diffère ; renvoie True si le fichier a changé."""
    _root_ok(["mkdir", "-p", str(Path(chemin).parent)], 15)
    lu = _root(["cat", chemin], timeout=15)
    if lu.returncode == 0 and lu.stdout == contenu:
        return False
    _root_ok(["tee", chemin], 15, contenu)
    return True


# ── Sécurité : SSL, Tor, pare-feu ───────────────────────────────────────────────────────────────────────────────
def generer_cles_ssl(domaine: str = "localhost", jours: int = 365, forcer: bool = False) -> str:
    """Génère le certificat SSL auto-signé (RSA 4096, domaine + localhost + 127.0.0.1) dans /etc/pki/nginx et l'active pour Gunicorn, Uvicorn et Nginx, comme le bouton « Générer SSL » ; un certificat encore valide 30 jours est conservé (forcer = le refaire) ; renvoie le chemin du certificat."""
    dom = _nom(domaine, "domaine")
    jours = max(1, int(jours))
    valide = (not forcer and _root(["test", "-f", _SSL_KEY], 15).returncode == 0 and _root(["test", "-f", _SSL_CERT], 15).returncode == 0
              and _root(["openssl", "x509", "-checkend", str(30 * 86400), "-noout", "-in", _SSL_CERT], 30).returncode == 0)
    if valide:
        _a._log(_m("log:ssl_deja", t("ui3.003"), _SSL_CERT))
    else:
        try:
            ipaddress.ip_address(dom)
            san = f"IP:{dom},DNS:localhost,IP:127.0.0.1"
        except ValueError:
            san = f"DNS:{dom},DNS:localhost,IP:127.0.0.1"
        _root_ok(["mkdir", "-p", f"{_SSL_DIR}/private"], 15)
        _root_ok(["openssl", "req", "-x509", "-newkey", "rsa:4096", "-nodes", "-keyout", _SSL_KEY, "-out", _SSL_CERT, "-days", str(jours),
                  "-subj", f"/C=CG/ST=Brazzaville/L=Brazzaville/O=Gykhamine/OU=IT/CN={dom}", "-addext", f"subjectAltName={san}"], 180)
        _root_ok(["chmod", "600", _SSL_KEY], 15)
        _root_ok(["chmod", "644", _SSL_CERT], 15)
        _a._log(_m("log:ssl_cree", t("ui3.004"), _SSL_CERT, _SSL_KEY))

    def _activer():                                          # mêmes réglages que le bouton : Gunicorn/Uvicorn et Nginx partagent ces chemins
        from .database import save_config
        cfg = _a._instance(_a._APP, *_a._SRV).get_config()
        cfg.update({"gunicorn_ssl_cert_path": _SSL_CERT, "gunicorn_ssl_key_path": _SSL_KEY, "gunicorn_ssl_enabled": True,
                    "nginx_ssl_cert": _SSL_CERT, "nginx_ssl_key": _SSL_KEY})
        save_config(cfg)
    _a._sur_gtk(_activer)
    return _SSL_CERT


def verifier_certificat_ssl(jours_minimum: int = 14, certificat: str = "/etc/pki/nginx/server.crt") -> int:
    """Vérifie que le certificat SSL existe et ne expire pas dans moins de `jours_minimum` jours (échec sinon, à renouveler) ; renvoie les jours restants (« $N »)."""
    cert = str(certificat).strip() or _SSL_CERT
    jours = max(0, int(jours_minimum))
    if _root(["test", "-f", cert], 15).returncode != 0:
        raise RuntimeError(_m("err:cert_absent", "Certificat introuvable : {0}", cert))
    if _root(["openssl", "x509", "-checkend", str(jours * 86400), "-noout", "-in", cert], 30).returncode != 0:
        raise RuntimeError(_m("err:cert_expire", "Le certificat {0} expire dans moins de {1} jours (ou est déjà expiré).", cert, jours))
    fin = _root_ok(["openssl", "x509", "-enddate", "-noout", "-in", cert], 30).stdout.strip().partition("=")[2]
    try:
        reste = int((calendar.timegm(time.strptime(fin.replace("  ", " "), "%b %d %H:%M:%S %Y %Z")) - time.time()) // 86400)
    except ValueError:
        reste = jours
    _a._log(_m("log:cert_ok", t("ui3.000"), fin, reste))
    return reste


def renouveler_certificat_letsencrypt(attente: int = 300) -> bool:
    """Renouvelle les certificats Let's Encrypt proches de leur fin (certbot renew, silencieux) et recharge Nginx s'il a changé ; certbot absent = erreur claire."""
    if not shutil.which("certbot"):
        raise RuntimeError(_m("err:certbot", "certbot n'est pas installé (dnf install certbot)."))
    r = _root(["certbot", "renew", "--quiet", "--non-interactive"], timeout=max(30, int(attente)))
    if r.returncode != 0:
        raise RuntimeError(_m("err:certbot_renew", "Renouvellement impossible : {0}", _fin(r)))
    if _root(["systemctl", "is-active", "nginx"], 15).stdout.strip() == "active":
        recharger_nginx()
    return True


def preparer_environnement_tor(forcer: bool = False) -> bool:
    """Prépare le système pour Tor comme le bouton « environnement Tor » : installe tor si besoin, crée /var/log/tor, /run/tor, /var/lib/tor avec le bon propriétaire, corrige les HiddenServiceDir, vérifie torrc, active et redémarre tor.service ; déjà prêt (Tor actif, dossiers présents) = rien à faire, sauf forcer."""
    if not forcer and _a._tor_actif() and all(Path(d).is_dir() for d in ("/var/log/tor", "/run/tor", "/var/lib/tor")):
        _a._log(_m("log:tor_pret", t("ui3.005")))
        return False
    _exiger_root()
    _a._preparer_tor()
    return True


def _expose_tor(base: str, attente: int) -> str:
    """Expose le serveur `base` (déjà lancé) en service caché Tor « {projet}_{base} » comme le bouton Tor du panneau ; renvoie l'adresse .onion."""
    from .widgets import tor_hidden_service_dialog as tor
    session = _a.call_method(_a._APP, *_a._SRV, "_get_or_create_session", {})
    racine = getattr(session, "project_root", None)
    fin, attribut = time.time() + max(5, int(attente)), _a._PORT_SERVEUR[base]
    while not getattr(session, attribut, None):
        if time.time() >= fin:
            raise RuntimeError(_m("err:port_serveur", "{0} n'a pas de port après {1} s.", base, attente))
        time.sleep(0.5)
    port = getattr(session, attribut)
    time.sleep(1.5)                                          # laisse le serveur ouvrir son port (même pause que le bouton)
    cfg = _a._instance(_a._APP, *_a._SRV).get_config()
    ssl_actif = bool(_a.call_method(_a._APP, *_a._SRV, "_resolve_ssl_paths", {"cfg": cfg})[0])
    port_onion, schema = (443, "https") if ssl_actif else (80, "http")
    # Même nom que le bouton du panneau (Gunicorn = nom nu du projet) : un serveur n'a qu'une seule adresse.
    nom = (racine.name if base == "gunicorn" else f"{racine.name}_{base}") if racine else base
    slug = tor._slugify(nom)
    hs_dir = tor.hs_dir_for(slug)
    torrc = tor._read_torrc_sync(_a._log)
    debut = torrc.find(tor._BEGIN_RE.format(name=slug))
    bloc = torrc[debut:torrc.find(tor._END_RE.format(name=slug), debut)] if debut >= 0 else ""
    adresse = ""
    if f"HiddenServicePort {port_onion} 127.0.0.1:{port}" in bloc:      # déjà exposé sur ce port : pas de redémarrage de Tor à chaque passage de la chaîne
        adresse = tor.read_onion_address_sync(hs_dir, _a._log, retries=1, delay=0)
        if tor.saved_onion_address(slug) not in ("", adresse):
            adresse = ""                                                 # adresse différente de l'imposée : on la remet
    if not adresse:
        ok, _slug, hs_dir = tor.expose_service_on_tor(nom, port, port_onion, _a._log, extra_lines=[
            "HiddenServiceEnableIntroDoSDefense 1", "HiddenServiceEnableIntroDoSRatePerSec 25", "HiddenServiceEnableIntroDoSBurstPerSec 200"])
        if not ok:
            raise RuntimeError(_m("err:tor_expose", "Exposition Tor de {0} impossible (voir le journal).", base))
        adresse = tor.read_onion_address_sync(hs_dir, _a._log)
    if not adresse:
        raise RuntimeError(_m("err:tor_onion", "Adresse .onion de {0} introuvable : Tor n'a pas encore généré le service.", base))
    if racine:
        _a.call_method(_a._APP, *_a._SRV, "_record_server_onion", {"root": racine, "kind": base.capitalize(), "onion_url": f"{schema}://{adresse}"})
    _a._log(_m("log:onion", t("ui3.001"), base, schema, adresse))
    return adresse


def demarrer_uvicorn_tor(attente: int = 90) -> str:
    """Démarre Uvicorn s'il ne tourne pas puis l'expose en service caché Tor « {projet}_uvicorn » (80, ou 443 si le SSL est actif) comme le bouton Tor placé juste après Uvicorn ; prépare l'environnement Tor au besoin ; renvoie l'adresse .onion (« $N »)."""
    _exiger_root()                                            # l'écriture de torrc passerait sinon par une fenêtre pkexec
    preparer_environnement_tor()                              # installe tor au besoin, crée ses dossiers ; sans effet si tout est prêt
    _a._demarrer("uvicorn", attente)
    return _expose_tor("uvicorn", attente)


def activer_pare_feu() -> bool:
    """Active et démarre le pare-feu (firewalld, ou ufw s'il est seul présent) au démarrage de la machine ; déjà actif = rien à faire."""
    if shutil.which("firewall-cmd") or _run(["systemctl", "cat", "firewalld"]).returncode == 0:
        service = "firewalld"
    elif shutil.which("ufw"):
        service = "ufw"
    else:
        raise RuntimeError(_m("err:pare_feu_absent", "Aucun pare-feu installé (firewalld ou ufw)."))
    if _run(["systemctl", "is-active", service]).stdout.strip() == "active" and _run(["systemctl", "is-enabled", service]).stdout.strip() == "enabled":
        return False
    _root_ok(["systemctl", "enable", "--now", service], 60)
    return True


def ouvrir_ports_pare_feu(ports: str = "80/tcp 443/tcp 8000/tcp", zone: str = "") -> str:
    """Ouvre les ports du serveur dans le pare-feu (firewalld : permanent puis rechargement ; ufw si seul présent) ; ports « 80/tcp 443 8000/udp » (tcp par défaut), zone vide = zone par défaut ; déjà ouverts = rien à faire ; renvoie les ports ajoutés."""
    specs = []
    for p in _liste(ports):
        m = re.fullmatch(r"(\d{1,5})(?:-(\d{1,5}))?(?:/(tcp|udp))?", p.lower())
        if not m or not all(1 <= int(x) <= 65535 for x in m.groups()[:2] if x):
            raise RuntimeError(_m("err:port_invalide", "Port invalide : « {0} » (attendu : 8000, 80/tcp, 8000-8010/udp)", p))
        specs.append(f"{m.group(1)}{'-' + m.group(2) if m.group(2) else ''}/{m.group(3) or 'tcp'}")
    if not specs:
        raise RuntimeError(_m("err:ports_vides", "Aucun port à ouvrir."))
    ajoutes = []
    if shutil.which("firewall-cmd"):
        if _root(["firewall-cmd", "--state"], 20).returncode != 0:
            raise RuntimeError(_m("err:pare_feu_arrete", "firewalld n'est pas démarré (étape « Activer le pare-feu » avant celle-ci)."))
        zone = _nom(zone, "zone") if str(zone).strip() else ""
        z = [f"--zone={zone}"] if zone else []
        for s in specs:
            if _root(["firewall-cmd", *z, "--permanent", f"--query-port={s}"], 20).returncode == 0:
                continue
            _root_ok(["firewall-cmd", *z, "--permanent", f"--add-port={s}"], 30)
            ajoutes.append(s)
        if ajoutes:
            _root_ok(["firewall-cmd", "--reload"], 60)
    elif shutil.which("ufw"):
        for s in specs:
            _root_ok(["ufw", "allow", s.replace("-", ":") if "-" in s else s], 30)
            ajoutes.append(s)
    else:
        raise RuntimeError(_m("err:pare_feu_absent", "Aucun pare-feu installé (firewalld ou ufw)."))
    _a._log(_m("log:ports", t("ui3.002"), " ".join(ajoutes) if ajoutes else t("ui3.006")))
    return " ".join(ajoutes)


def activer_fail2ban(attente: int = 600) -> bool:
    """Installe fail2ban s'il manque, l'active au démarrage et le lance (bloque les IP qui essaient des mots de passe SSH en boucle) ; déjà actif = rien à faire."""
    if shutil.which("fail2ban-client") is None:
        _installer(["fail2ban"], attente)
    if _run(["systemctl", "is-active", "fail2ban"]).stdout.strip() == "active" and _run(["systemctl", "is-enabled", "fail2ban"]).stdout.strip() == "enabled":
        return False
    _root_ok(["systemctl", "enable", "--now", "fail2ban"], 60)
    return True


def autoriser_selinux_reseau() -> bool:
    """SELinux : autorise Nginx/Apache à joindre Gunicorn et Uvicorn (httpd_can_network_connect=on, permanent) — sans cela le reverse proxy répond 502 sur Fedora ; SELinux absent ou désactivé, ou déjà autorisé = rien à faire."""
    if not shutil.which("getenforce") or _run(["getenforce"]).stdout.strip() == "Disabled":
        return False
    if _run(["getsebool", "httpd_can_network_connect"]).stdout.strip().endswith("on"):
        return False
    _root_ok(["setsebool", "-P", "httpd_can_network_connect", "on"], 120)
    return True


def recharger_nginx() -> bool:
    """Valide la configuration Nginx (nginx -t) puis la recharge sans couper les connexions ; configuration invalide = erreur (rien n'est rechargé) ; Nginx absent = erreur claire."""
    if not shutil.which("nginx"):
        raise RuntimeError(_m("err:nginx_absent", "Nginx n'est pas installé."))
    test = _root(["nginx", "-t"], 30)
    if test.returncode != 0:
        raise RuntimeError(_m("err:nginx_conf", "Configuration Nginx invalide : {0}", _fin(test)))
    _root_ok(["systemctl", "reload", "nginx"], 30)
    return True


# ── Préparation du système ───────────────────────────────────────────────────────────────────────────────────────
def installer_paquets(paquets: str = "openssl curl nginx firewalld", attente: int = 900) -> str:
    """Installe les paquets système qui manquent (dnf, ou apt-get) ; ceux déjà présents sont ignorés ; renvoie la liste installée."""
    noms = [_nom(p, "paquet") for p in _liste(paquets)]
    manquants = _paquets_manquants(noms)
    if manquants:
        _installer(manquants, attente)
    return " ".join(manquants)


def mettre_a_jour_systeme(attente: int = 1800) -> bool:
    """Met à jour tous les paquets du système (dnf upgrade --refresh, ou apt-get upgrade) : à placer en tête d'une chaîne lancée rarement, c'est long."""
    if shutil.which("dnf"):
        argv = ["dnf", "upgrade", "-y", "--refresh"]
    elif shutil.which("apt-get"):
        _root_ok(["apt-get", "update"], max(60, int(attente)))
        argv = ["apt-get", "upgrade", "-y"]
    else:
        raise RuntimeError(_m("err:gestionnaire", "Ni dnf/rpm ni apt/dpkg : gestionnaire de paquets inconnu."))
    r = _root(argv, timeout=max(60, int(attente)))
    if r.returncode != 0:
        raise RuntimeError(_m("err:maj", "Mise à jour impossible : {0}", _fin(r)))
    return True


def synchroniser_horloge(fuseau: str = "") -> bool:
    """Active la synchronisation de l'heure par le réseau (timedatectl set-ntp) — certificats, jetons et journaux dépendent de l'heure — et règle le fuseau horaire si `fuseau` est donné (ex. Africa/Brazzaville) ; déjà synchronisée = rien à faire."""
    change = False
    if _run(["timedatectl", "show", "-p", "NTP", "--value"]).stdout.strip() != "yes":
        _root_ok(["timedatectl", "set-ntp", "true"], 30)
        change = True
    fuseau = str(fuseau).strip()
    if fuseau:
        if not re.fullmatch(r"[A-Za-z_]+(/[A-Za-z0-9_+-]+)*", fuseau):
            raise RuntimeError(_m("err:fuseau", "Fuseau horaire invalide : « {0} »", fuseau))
        if _run(["timedatectl", "show", "-p", "Timezone", "--value"]).stdout.strip() != fuseau:
            _root_ok(["timedatectl", "set-timezone", fuseau], 30)
            change = True
    return change


def creer_swap(taille_mo: int = 2048) -> bool:
    """Crée et active un fichier d'échange /swapfile de `taille_mo` Mo si la machine n'a aucun swap (évite que le serveur soit tué faute de mémoire) ; swap déjà présent = rien à faire."""
    if _run(["swapon", "--show", "--noheadings"]).stdout.strip():
        return False
    taille = max(256, int(taille_mo))
    if shutil.disk_usage("/").free < (taille + 512) * 1024 * 1024:
        raise RuntimeError(_m("err:swap_place", "Pas assez de place disque pour un swap de {0} Mo.", taille))
    if _root(["test", "-f", "/swapfile"], 15).returncode != 0:
        if _root(["fallocate", "-l", f"{taille}M", "/swapfile"], 120).returncode != 0:
            _root_ok(["dd", "if=/dev/zero", "of=/swapfile", "bs=1M", f"count={taille}"], 600)
        _root_ok(["chmod", "600", "/swapfile"], 15)
        _root_ok(["mkswap", "/swapfile"], 60)
    _root_ok(["swapon", "/swapfile"], 60)
    if "/swapfile" not in (Path("/etc/fstab").read_text(encoding="utf-8", errors="ignore") if Path("/etc/fstab").exists() else ""):
        ligne = "/swapfile none swap defaults 0 0\n"
        _root_ok(["tee", "-a", "/etc/fstab"], 15, ligne)
    return True


def regler_limites_fichiers(limite: int = 65535) -> bool:
    """Relève le nombre de fichiers/connexions ouverts par processus (limits.d, nofile) : un serveur très sollicité finit sinon par « Too many open files » ; effectif aux prochaines sessions ; déjà réglé = rien à faire."""
    n = max(1024, int(limite))
    contenu = f"# Généré par gscode (automatisation) — ne pas éditer à la main\n* soft nofile {n}\n* hard nofile {n}\n"
    return _fichier_root("/etc/security/limits.d/90-gscode.conf", contenu)


def regler_parametres_noyau(connexions: int = 1024) -> bool:
    """Règle le noyau pour un serveur web (sysctl : file d'attente des connexions net.core.somaxconn, swappiness 10, ports locaux élargis) et l'applique tout de suite ; déjà réglé = rien à faire."""
    n = max(128, int(connexions))
    contenu = (f"# Généré par gscode (automatisation) — ne pas éditer à la main\nnet.core.somaxconn = {n}\nnet.ipv4.tcp_max_syn_backlog = {n}\n"
               "vm.swappiness = 10\nnet.ipv4.ip_local_port_range = 10240 65000\n")
    if not _fichier_root("/etc/sysctl.d/90-gscode.conf", contenu):
        return False
    _root_ok(["sysctl", "--system"], 60)
    return True


def nettoyer_journaux(jours: int = 14) -> bool:
    """Supprime les journaux système (journalctl) plus vieux que `jours` jours et les caches dnf, pour que le disque du serveur ne se remplisse pas."""
    _root_ok(["journalctl", f"--vacuum-time={max(1, int(jours))}d"], 120)
    if shutil.which("dnf"):
        _root(["dnf", "clean", "packages"], 120)
    return True


def activer_service(nom: str = "nginx", attente: int = 60) -> bool:
    """Active un service systemd au démarrage de la machine ET le lance (systemctl enable --now), ex. nginx, docker, sshd, chronyd ; déjà actif et activé = rien à faire."""
    n = _nom(nom, "service")
    if _run(["systemctl", "is-active", n]).stdout.strip() == "active" and _run(["systemctl", "is-enabled", n]).stdout.strip() in ("enabled", "static", "alias"):
        return False
    _root_ok(["systemctl", "enable", "--now", n], max(10, int(attente)))
    return True


def redemarrer_service(nom: str = "nginx", attente: int = 60) -> bool:
    """Redémarre un service systemd (systemctl restart), ex. après un changement de configuration ou de certificat, et vérifie qu'il est actif ensuite."""
    n = _nom(nom, "service")
    _root_ok(["systemctl", "restart", n], max(10, int(attente)))
    if _run(["systemctl", "is-active", n]).stdout.strip() != "active":
        raise RuntimeError(_m("err:service_inactif", "Le service {0} n'est pas actif après le redémarrage.", n))
    return True


# ── Projet Django ───────────────────────────────────────────────────────────────────────────────────────────────
def creer_dossiers_serveur(dossiers: str = "logs media staticfiles backups run") -> str:
    """Crée à côté de manage.py les dossiers dont un serveur a besoin (journaux, médias, statiques, sauvegardes, run) ; ceux qui existent sont laissés tels quels ; renvoie ceux créés."""
    racine, crees = _projet(), []
    for d in _liste(dossiers):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", d) or d in (".", ".."):
            raise RuntimeError(_m("err:dossier", "Nom de dossier invalide : « {0} »", d))
        if not (racine / d).is_dir():
            (racine / d).mkdir(parents=True, exist_ok=True)
            crees.append(d)
    return " ".join(crees)


def installer_dependances_projet(fichier: str = "requirements.txt", attente: int = 900) -> bool:
    """Installe les dépendances Python du projet (pip install -r requirements.txt) avec l'interpréteur de l'application ; fichier absent = rien à faire ; déjà à jour, pip ne change rien."""
    racine = _projet()
    f = (racine / str(fichier).strip()).resolve()
    if racine.resolve() not in f.parents:
        raise RuntimeError(_m("err:fichier", "Le fichier doit être dans le dossier du projet : {0}", fichier))
    if not f.is_file():
        _a._log(_m("log:pas_requirements", t("ui3.007"), f.name))
        return False
    r = _run([sys.executable, "-m", "pip", "install", "-r", str(f), "--disable-pip-version-check"], timeout=max(60, int(attente)), cwd=str(racine))
    if r.returncode != 0:
        raise RuntimeError(_m("err:pip", "pip a échoué : {0}", _fin(r)))
    return True


def compiler_traductions(attente: int = 300) -> str:
    """Compile les traductions du projet (compilemessages) ; nécessite gettext ; aucun dossier locale = rien à faire."""
    racine = _projet()
    if not (list(racine.glob("locale")) + list(racine.glob("*/locale"))):
        return ""
    return _a._django(["compilemessages"], attente=attente)


def verifier_deploiement_django(attente: int = 120) -> str:
    """Contrôle de sécurité du projet avant mise en ligne (manage.py check --deploy) : une erreur de configuration échoue l'étape."""
    return _a._django(["check", "--deploy"], attente=attente)


def verifier_migrations_en_attente(attente: int = 120) -> str:
    """Échoue s'il reste des migrations non appliquées (migrate --check) : à placer avant le lancement du serveur pour ne jamais servir une base en retard."""
    return _a._django(["migrate", "--check"], attente=attente)


def sauvegarder_base_django(dossier: str = "backups", conserver: int = 7, attente: int = 900) -> str:
    """Sauvegarde les données du projet (dumpdata, JSON daté) dans `dossier` à côté de manage.py et ne garde que les `conserver` plus récentes ; renvoie le fichier créé."""
    racine = _projet()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", str(dossier).strip()) or str(dossier).strip() in (".", ".."):
        raise RuntimeError(_m("err:dossier", "Nom de dossier invalide : « {0} »", dossier))
    dest = racine / str(dossier).strip()
    dest.mkdir(parents=True, exist_ok=True)
    fichier = dest / f"sauvegarde_{time.strftime('%Y%m%d_%H%M%S')}.json"
    _a._django(["dumpdata", "--natural-foreign", "--natural-primary", "--exclude", "contenttypes", "--exclude", "auth.permission",
                "--indent", "2", "-o", str(fichier)], attente=attente)
    anciennes = sorted(dest.glob("sauvegarde_*.json"))
    for vieux in anciennes[:max(0, len(anciennes) - max(1, int(conserver)))]:
        try:
            vieux.unlink()
        except OSError:
            signaler_erreur()
    return str(fichier)


# ── Contrôles avant et après le lancement ──────────────────────────────────────────────────────────────────────
def verifier_espace_disque(chemin: str = "/", minimum_go: float = 2.0) -> float:
    """Échoue si le disque contenant `chemin` a moins de `minimum_go` Go libres (un serveur sans place plante en silence) ; renvoie les Go libres (« $N »)."""
    libre = shutil.disk_usage(str(chemin).strip() or "/").free / 1024 ** 3
    if libre < float(minimum_go):
        raise RuntimeError(_m("err:disque", "Espace disque insuffisant sur {0} : {1:.1f} Go libres, {2} Go demandés.", chemin, libre, minimum_go))
    return round(libre, 1)


def verifier_memoire_libre(minimum_mo: int = 256) -> int:
    """Échoue si la mémoire réellement disponible (MemAvailable) est sous `minimum_mo` Mo ; renvoie les Mo disponibles (« $N »)."""
    try:
        ligne = next(x for x in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines() if x.startswith("MemAvailable:"))
        dispo = int(ligne.split()[1]) // 1024
    except (OSError, StopIteration, ValueError, IndexError):
        raise RuntimeError(_m("err:meminfo", "Mémoire disponible illisible (/proc/meminfo)."))
    if dispo < int(minimum_mo):
        raise RuntimeError(_m("err:memoire", "Mémoire disponible insuffisante : {0} Mo, {1} Mo demandés.", dispo, minimum_mo))
    return dispo


def verifier_ports_libres(ports: str = "8000", hote: str = "127.0.0.1") -> bool:
    """Échoue si l'un des ports est déjà occupé (un ancien serveur oublié, un autre service) : à placer avant les lancements ; ports séparés par des espaces ou virgules."""
    h = str(hote).strip() or "127.0.0.1"
    pris = []
    for p in _liste(ports):
        if not p.isdigit() or not 1 <= int(p) <= 65535:
            raise RuntimeError(_m("err:port_invalide", "Port invalide : « {0} » (attendu : 8000, 80/tcp, 8000-8010/udp)", p))
        if _a._joignable(f"{h}:{p}", 1):
            pris.append(p)
    if pris:
        raise RuntimeError(_m("err:ports_pris", "Port(s) déjà occupé(s) : {0}", ", ".join(pris)))
    return True


def verifier_url(url: str = "http://127.0.0.1:8000/", attente: int = 60, code_attendu: int = 0) -> int:
    """Attend qu'une adresse web réponde (test de fumée après le lancement : http ou https, certificat auto-signé accepté) ; code_attendu 0 = toute réponse sous 400, sinon ce code exact ; renvoie le code HTTP (« $N »)."""
    adresse = str(url).strip()
    if not re.match(r"^https?://", adresse):
        raise RuntimeError(_m("err:url", "Adresse invalide : « {0} » (http:// ou https://)", adresse))
    ctx = ssl.create_default_context()
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE        # test local : un certificat auto-signé n'est pas une panne
    ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
    fin, code, derniere = time.time() + max(1, int(attente)), 0, ""
    while True:
        try:
            with ouvreur.open(adresse, timeout=5) as rep:
                code = rep.status
        except urllib.error.HTTPError as e:
            code = e.code
        except (OSError, ValueError, socket.timeout) as e:
            code, derniere = 0, f"{type(e).__name__}: {e}"
        if code and ((int(code_attendu) and code == int(code_attendu)) or (not int(code_attendu) and code < 400)):
            return code
        if time.time() >= fin:
            raise RuntimeError(_m("err:url_repond", "{0} ne répond pas comme prévu après {1} s ({2}).", adresse, attente, f"HTTP {code}" if code else derniere))
        time.sleep(2)
