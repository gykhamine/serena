# Cours : administrer un système Linux serveur avec Python, d'après l'implémentation de gscode

Cours en 16 leçons, construit sur le code réel du projet. Le cours sur l'interface graphique existe déjà (`architecture/COURS_GTK.md`) : celui-ci ne traite que le côté serveur. Les widgets GTK n'apparaissent que là où ils entourent un appel système.

Chaque leçon : la notion, un extrait réel du projet (parfois raccourci), le fichier où le voir. La dernière partie recense les défauts relevés dans le code, avec la correction à retenir.

Les commandes elles-mêmes (`ip`, `systemctl`, `nginx`...) sont détaillées dans `legal/formation/Commandes_linux/` (chapitres 01 à 22). Ce cours montre comment les piloter depuis Python, proprement.

## Carte du projet : quel fichier gère quoi

| Domaine Linux | Fichier | Outils système appelés |
|---|---|---|
| Gestion du capot (logind) | `lid_switch.py` | `systemd-analyze`, drop-in logind |
| Services systemd, pare-feu, réseau, GRUB | `widgets/control_panel/system_network.py` | `systemctl`, `firewall-cmd`, `ip`, `grub-mkpasswd-pbkdf2` |
| DNS, hosts, dnsmasq | `widgets/control_panel/system_dns_hosts.py` | `/etc/hosts`, `/etc/resolv.conf`, `dnsmasq` |
| Paquets | `widgets/control_panel/system_packages.py` | `dnf`, `pip` |
| Reverse proxy, load balancer | `widgets/control_panel/nginx_shared.py`, `nginx_ssh.py` | `nginx -t`, `tee` |
| Serveurs d'application | `widgets/control_panel/servers.py` | `gunicorn`, `uvicorn` |
| Double pile IPv4/IPv6 | `net_dualstack.py` | module `socket` |
| Partage de fichiers | `widgets/control_panel/nfs_server.py`, `nfs_replication.py` | `/etc/exports`, `exportfs`, sockets |
| Disques | `block_devices.py` | `/sys/block`, `/proc/mounts` |
| Bases de données | `widgets/control_panel/postgres.py`, `redis_service.py` | `initdb`, `pg_ctl`, `pg_dump`, `pg_basebackup`, `redis-cli` |
| Anonymat | `widgets/control_panel/system_tor.py`, `scripts/prepare_tor_env.py` | `tor`, `torrc` |

Distribution visée : famille Fedora/RHEL (`dnf`, `firewalld`, `/etc/pki/nginx`, `/var/lib/pgsql/data`). Une partie de GRUB suit pourtant les noms Debian : voir la leçon 15.

---

## Leçon 1. Piloter Linux depuis Python : subprocess

Python n'administre pas Linux lui-même : il lance les mêmes commandes qu'un administrateur et lit leur résultat. Le module est `subprocess`. Trois règles reviennent partout dans le projet.

1. Une liste d'arguments, pas une chaîne : `["systemctl", "is-active", nom]`.
2. `capture_output=True, text=True` pour récupérer `stdout`, `stderr` et le code retour.
3. Un `timeout`, et aucune exception qui remonte jusqu'à l'utilisateur pour une commande de simple lecture.

```python
def _systemctl(*args: str) -> subprocess.CompletedProcess:
    """Appel systemctl en lecture seule — jamais bloquant si systemd/le
    service sont absents (retourne simplement un code non nul)."""
    try:
        return subprocess.run(
            ["systemctl", *args], capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 1, "", str(exc))
```

- Quand la commande est absente ou trop lente, on fabrique un `CompletedProcess` de code 1 : l'appelant n'a qu'un seul cas d'échec à traiter (`returncode != 0`).
- Le code retour fait foi, pas le texte : `systemctl is-enabled` renvoie 0 si activé, et `stdout` contient `enabled`. Le projet teste le texte, plus précis que le code seul (`static` et `alias` renvoient aussi 0).


## Leçon 2. Les privilèges : sudo, pkexec, et jamais un programme root permanent

L'application tourne sous l'utilisateur de la session. Chaque action qui touche `/etc` ou un service demande une élévation ponctuelle. Le projet en utilise deux, dans cet ordre :

```python
# widgets/control_panel/nginx_shared.py
def run_privileged(argv, input_text=None, timeout=15, log_cb=None):
    """sudo -n d'abord (session/NOPASSWD déjà en cache), repli pkexec
    (authentification graphique Polkit) sinon."""
    proc = subprocess.run(["sudo", "-n"] + argv, input=input_text,
                          capture_output=True, text=True, timeout=timeout)
    stderr_low = (proc.stderr or "").lower()
    if proc.returncode != 0 and ("password" in stderr_low or "terminal" in stderr_low
                                 or "mot de passe" in stderr_low):
        proc = subprocess.run(["pkexec"] + argv, input=input_text,
                              capture_output=True, text=True, timeout=timeout)
    return proc
```

- `sudo -n` (non interactif) échoue tout de suite s'il faudrait un mot de passe, au lieu de bloquer sur un terminal que l'application n'a pas.
- `pkexec` (Polkit) ouvre la fenêtre graphique d'authentification. Un refus ou une annulation donne le code 126 ou 127 (commentaire de `lid_switch.py`).
- `input_text=` envoie un contenu sur l'entrée standard : c'est ainsi que le projet écrit un fichier root sans fichier temporaire (`sudo tee`).


Exception notable : les scripts d'installation (`scripts/prepare_tor_env.py`) exigent root dès l'entrée (`os.geteuid() != 0`) et le disent clairement, au lieu d'échouer au milieu.

## Leçon 3. Lire l'état réel, ne jamais le supposer

Un service peut être activé ou arrêté en dehors de l'application (autre administrateur, autre outil). Le projet relit donc l'état à chaque affichage, et le range dans une `dataclass`.

```python
@dataclass
class SystemdInstallStatus:
    """État RÉEL relu à chaque appel — jamais mémorisé d'un appel à l'autre."""
    script_present: bool
    unit_present: bool
    enabled: bool
    active: bool
    sources_missing: list[str]
    script_current: bool | None = None   # contenu installé == contenu du dépôt ?
    unit_current: bool | None = None

    @property
    def outdated(self) -> bool:
        return self.fully_installed and (self.script_current is False or self.unit_current is False)
```

La comparaison « installé = dépôt » se fait par empreinte SHA-256 :

```python
def _same_content(src: Path, dst: Path) -> bool | None:
    try:
        if not src.is_file() or not dst.is_file():
            return None
        return hashlib.sha256(src.read_bytes()).digest() == hashlib.sha256(dst.read_bytes()).digest()
    except OSError:
        return None
```

- Un booléen à trois valeurs (`True`, `False`, `None` = « on ne sait pas ») évite de confondre « différent » et « illisible ».
- Pour la configuration de logind, l'état affiché vient de la configuration **fusionnée** (`systemd-analyze cat-config systemd/logind.conf`), pas de la lecture d'un seul fichier : si un autre drop-in prend le dessus, l'affichage reste vrai (`lid_switch.is_ignored`).
- Autres sources de vérité du noyau lues directement : `/proc/mounts` (montages), `/sys/block` (disques, leçon 12), `ip -j addr` (réseau, leçon 7).

## Leçon 4. Écrire un fichier de configuration sans le casser

Écrire dans `/etc` est l'opération qui fait le plus de dégâts. Le projet applique cinq techniques, parfois ensemble.

| Technique | Exemple dans le projet |
|---|---|
| Écriture atomique : fichier temporaire puis `mv` | `lid_switch.set_ignored` : `mktemp`, `printf`, `chmod 644`, `mv -f` |
| Fichier dédié plutôt que modifier l'existant | drop-in `/etc/systemd/logind.conf.d/90-gykhamine-lid.conf`, `/etc/dnsmasq.d/local.conf` |
| Bloc géré entre marqueurs | `# --- Gykhamine NFS ---`, `GSCODE_TOR_NGINX_BEGIN/END`, bloc GRUB |
| Validation par l'outil avant `reload` | `nginx -t` (leçon 11) |

L'écriture atomique, telle que le projet la fait en shell :

```python
# lid_switch.py (extrait)
sh = ("set -e; d=$(dirname '%s'); " % DROPIN
      + "mkdir -p \"$d\"; t=$(mktemp \"$d/.lid.XXXXXX\"); "
        "printf '%%s' '%s' > \"$t\"; chmod 644 \"$t\"; mv -f \"$t\" '%s'; " % (_CONTENT, DROPIN)
      + "systemctl kill -s HUP systemd-logind.service")
```

Pourquoi `mv` : un renommage dans le même dossier est atomique. Un lecteur voit l'ancien fichier ou le nouveau, jamais un fichier à moitié écrit.

Le drop-in est le patron à préférer : désactiver la fonction revient à supprimer le fichier (`rm -f`), ce qui restitue exactement le comportement précédent. Il n'y a aucune copie de sauvegarde à restaurer, donc rien à corrompre (docstring de `lid_switch.py`).

Le bloc géré (marqueurs) rend l'écriture **idempotente** : on retire l'ancien bloc par expression régulière, puis on ajoute le nouveau. Rejouer l'opération dix fois donne le même fichier.

```python
# widgets/control_panel/system_network.py (GRUB)
content = re.sub(r"\n# === Mot de passe GRUB \(géré par Serena\) ===.*",
                 "", content, flags=re.DOTALL)
content = content.rstrip() + grub_block
```

## Leçon 7. Réseau : lire en JSON, écrire avec prudence

Lire la configuration : `ip -j` produit du JSON, qu'on analyse sans parser du texte.

```python
# widgets/control_panel/system_network.py
proc = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True)
parts = proc.stdout.split()
if "dev" in parts:
    iface = parts[parts.index("dev") + 1]            # interface de la route par défaut
proc_ip = subprocess.run(["ip", "-j", "addr", "show", iface], capture_output=True, text=True)
data = json.loads(proc_ip.stdout)
for addr in data[0]["addr_info"]:
    if addr["family"] == "inet":
        ip_addr = f"{addr['local']}/{addr['prefixlen']}"
        break
```

La bonne méthode pour trouver l'interface principale : demander la route par défaut, puis l'adresse de cette interface. Ne jamais supposer `eth0` (le projet ne s'en sert qu'en repli).

Écrire la configuration (mode statique) :

```python
script  = f"ip addr flush dev {iface}\n"
script += f"ip addr add {ip}/{mask} dev {iface}\n"
script += f"ip route add default via {gw}\n"
script += f"printf '%s\\n' '{dns_text}' > /etc/resolv.conf\n"
```

Ce code montre le mécanisme, mais il a des limites réelles, listées dans la dernière partie : la configuration est **temporaire** (perdue au redémarrage), `resolv.conf` est souvent réécrit par NetworkManager, et des valeurs saisies sont insérées dans un script shell.

Le réseau, c'est aussi la **double pile** IPv4 + IPv6, traitée à la leçon 10.

## Leçon 8. Pare-feu : firewalld

Le projet pilote `firewalld` (Fedora/RHEL), pas `ufw`, malgré le nom des méthodes (`_ufw_allow_port`, `_run_ufw_command` : nom hérité d'une version précédente).

```python
# widgets/control_panel/system_network.py
state = subprocess.run(["sudo", "firewall-cmd", "--state"], capture_output=True, text=True)
is_running = state.returncode == 0 and "running" in state.stdout.strip()
rules = subprocess.run(["sudo", "firewall-cmd", "--list-all"], capture_output=True, text=True)

# ouvrir un port, de façon permanente puis rechargement
proc = subprocess.run(["sudo", "firewall-cmd", "--permanent", "--add-port=8443/tcp"], ...)
if proc.returncode == 0:
    subprocess.run(["sudo", "firewall-cmd", "--reload"], ...)
```

- `--permanent` écrit dans la configuration disque mais ne change pas les règles actives ; `--reload` les applique. L'ordre « permanent puis reload » est celui du projet.
- Sans `--permanent`, la règle s'applique tout de suite mais disparaît au rechargement ou au redémarrage.
- Le port se compose en `PORT/PROTO` ; le protocole « any » est ramené à `tcp` (`_ufw_allow_port`).
- `servers.py` propose d'ouvrir le port dès qu'un serveur démarre (`_ufw_allow_dialog`) : une application serveur qui ne s'ouvre pas au réseau est la première cause de « ça marche chez moi ».

## Leçon 9. DNS, `/etc/hosts` et dnsmasq : générer une configuration depuis un formulaire

Le principe de `system_dns_hosts.py` : on ne laisse pas l'utilisateur éditer le fichier à la main. On **lit** le fichier réel pour remplir un formulaire, on **génère** le contenu entier depuis le formulaire, on **sauvegarde** l'ancien, puis on écrit.

Lecture de `/etc/hosts` (commentaires conservés dans leur champ) :

```python
for raw_line in content.splitlines():
    line = raw_line.strip()
    if not line or line.startswith("#"):
        continue
    comment = ""
    if "#" in line:
        line, _, comment = line.partition("#")
    parts = line.strip().split()
    if len(parts) < 2:
        continue
    ip, names = parts[0], " ".join(parts[1:])
```

Génération de la configuration dnsmasq (fichier dédié `/etc/dnsmasq.d/local.conf`) :

```python
for iface in interface.split(','):
    config_lines.append(f"interface={iface.strip()}")
config_lines.append("bind-interfaces")
for s in re.split(r'[,\s]+', upstream):
    config_lines.append(f"server={s.strip()}")                 # DNS amont
...
for d in re.split(r'[,\s]+', blocked):
    config_lines.append(f"address=/{d.strip()}/0.0.0.0")       # blocage IPv4
    config_lines.append(f"address=/{d.strip()}/::")            # blocage IPv6
```

Le commentaire du code donne la leçon : sans la seconde ligne (`::`), un client IPv6 contournerait le blocage. Tout filtrage réseau doit être pensé pour les deux familles d'adresses.

Rappels :
- `/etc/hosts` répond avant le DNS (ordre défini par `nsswitch.conf`) ; il sert aux noms locaux.
- `dnsmasq` fait à la fois cache DNS, DNS local et DHCP. Après modification : `systemctl restart dnsmasq`, puis `systemctl is-active dnsmasq` (le projet affiche cet état).
- `Restauration DHCP` : le projet supprime `/etc/resolv.conf` puis relance `NetworkManager`, qui le recrée.
- Le test de résolution (`nslookup` sur trois domaines avec `timeout=5`) se lance dans un thread : une résolution lente ne doit pas figer l'interface.

## Leçon 10. Sockets TCP : écrire un vrai serveur réseau en Python

Le projet n'utilise pas seulement des services existants : il contient un petit serveur de réplication de fichiers écrit avec le module `socket` (`widgets/control_panel/nfs_server.py`, côté client `nfs_replication.py`). C'est le meilleur exemple du dépôt pour apprendre la programmation réseau serveur.

### 10.1 Double pile IPv4 + IPv6

`net_dualstack.py` traduit les adresses historiques de la configuration en sockets d'écoute :

| Valeur de configuration | Socket(s) ouvert(s) |
|---|---|
| `0.0.0.0` (toutes les interfaces) | un seul socket `::` avec `IPV6_V6ONLY=0` : accepte IPv4 et IPv6 |
| `127.0.0.1` (local) | deux sockets : `127.0.0.1` et `::1` |
| IPv6 absent de la machine | retour automatique à l'IPv4 |

```python
def ipv6_available() -> bool:
    with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as s:
        s.bind(("::1", 0))        # port 0 : le système choisit un port libre
```

Sur un socket double pile, un client IPv4 apparaît sous la forme `::ffff:a.b.c.d`. Le serveur le ramène à `a.b.c.d` (`normalize_ip`) ; sinon le filtrage par réseau et les bannissements ne reconnaîtraient jamais le client.

Même idée dans nginx : la ligne `listen [::]:443` n'est ajoutée que si `ipv6_available()` (nginx refuse de démarrer sur une adresse qu'il ne peut pas lier).

### 10.2 La boucle d'écoute

```python
listeners = open_tcp_listeners(host, port, backlog=5, timeout=1.0)
while not stop_event.is_set():
    got = accept_any(listeners, 1.0)          # attend au plus 1 s
    if got is None:
        continue
    conn, addr = got
    peer_ip = normalize_ip(addr[0])
    if self._nfsd_is_banned(peer_ip):         # 1. déjà banni ?
        conn.close(); continue
    if allowed_network is not None and ipaddress.ip_address(peer_ip) not in allowed_network:
        conn.close(); continue                # 2. hors du réseau autorisé ?
    threading.Thread(target=self._nfsd_handle_client,
                     args=(conn, export_dir, password, peer_ip), daemon=True).start()   # 3. un thread par client
```

- `timeout=1.0` sur l'attente : la boucle se réveille chaque seconde pour vérifier `stop_event`. Un `accept()` sans délai ne s'arrêterait jamais proprement.
- Un thread par connexion : simple, suffisant pour peu de clients. (`asyncio` serait la voie pour des milliers.)
- Les contrôles bon marché (bannissement, réseau) passent **avant** de créer le thread.

### 10.3 Un protocole texte, par lignes

Le client et le serveur échangent des lignes terminées par `\n` : `AUTH <mot de passe>`, `LIST`, `GET <chemin>`, `HASH <chemin>`, `QUIT`. Les réponses sont `OK`, `OK <taille>` ou `ERR`. Pour les données variables, on annonce la **taille** d'abord :

```python
payload = json.dumps({"files": listing, "dirs": dirs}).encode("utf-8")
f.write((str(len(payload)) + "\n").encode("utf-8"))   # longueur
f.write(payload)                                      # puis contenu
f.flush()
```

Annoncer la longueur avant le contenu est la règle de base de tout protocole : le récepteur sait combien lire. Le projet va plus loin : un fichier est d'abord **copié dans un temporaire** (`tempfile.mkstemp`), et c'est la taille de la copie qui est annoncée. Si le fichier source change pendant l'envoi, la taille annoncée reste exacte et le protocole ne se désynchronise pas.

Deux timeouts : 30 s pour les commandes, 120 s seulement pendant un transfert (`conn.settimeout(120)`, rétabli à 30 ensuite).

### 10.4 Sécurité du serveur

**Authentification à temps constant.**
```python
if password and not hmac.compare_digest(client_password, password):
    f.write(b"ERR auth\n"); f.flush()
    self._nfsd_register_auth_failure(peer_ip)
    return
```
`!=` s'arrête au premier caractère différent ; mesurer le temps de réponse permettrait de deviner le mot de passe lettre par lettre. `hmac.compare_digest` prend le même temps quel que soit le contenu.

**Anti brute-force à bannissement progressif.**
- fenêtre de 60 s, 5 échecs maximum ;
- premier bannissement 300 s, puis le double à chaque récidive (600 s, 1200 s...), plafonné à 3600 s ;
- IPv6 regroupée par préfixe /64 (`ban_key`) : un attaquant IPv6 contrôle un bloc entier d'adresses, bannir une seule serait inutile ;
- nettoyage des tables au plus une fois par minute, pour qu'elles ne grossissent pas indéfiniment.

```python
ban_index = self._nfsd_ban_count.get(ip, 0)
ban_seconds = min(base_ban_seconds * (2 ** ban_index), max_ban_seconds)
```

**Protection contre la sortie du dossier exporté** (*path traversal*). Une commande `GET ../../etc/shadow` doit échouer :
```python
full = os.path.join(export_dir, rel.replace("/", os.sep))
if os.path.isfile(full) and os.path.commonpath(
        [os.path.abspath(full), os.path.abspath(export_dir)]) == os.path.abspath(export_dir):
```
`abspath` normalise les `..` ; `commonpath` vérifie que le dossier d'export est bien le préfixe commun.

**Filtrage par réseau** : `ipaddress.ip_address(peer_ip) in réseau` accepte un réseau IPv4 ou IPv6 (`parse_networks`).

### 10.5 Un serveur qui se relève seul : le chien de garde

```python
base_wait = min(5 * (2 ** min(attempt - 1, 4)), 60)     # 5, 10, 20, 40, 60, 60...
wait_s = base_wait * random.uniform(0.8, 1.2)           # ±20 %
stop_event.wait(wait_s)
```
- **Recul exponentiel** : on ne martèle pas un système déjà en difficulté.
- **Jitter** (±20 %) : après une coupure générale, dix serveurs ne retentent pas à la même seconde (« effet troupeau »).
- `stop_event.wait(n)` plutôt que `time.sleep(n)` : l'attente s'interrompt dès qu'on demande l'arrêt.
- `return` sur sortie propre, relance seulement sur exception imprévue.

## Leçon 11. Nginx : reverse proxy, load balancer et validation

Le moteur est dans `widgets/control_panel/nginx_shared.py` : un seul module pour deux usages (HTTPS classique sur 443, pont Tor en loopback), de façon que les deux utilisent **le même pool de backends**. Deux listes de serveurs finiraient par diverger sans bruit.

Le modèle de configuration (extrait raccourci) :

```nginx
# --- Upstream (pool de backends) ---
upstream gunicorn {
    least_conn;
    server 127.0.0.1:8001;
    server 127.0.0.1:8002;
    keepalive 32;
}
# --- Redirection HTTP vers HTTPS ---
server { listen 80; server_name exemple.fr; return 301 https://$host$request_uri; }

server {
    listen 443 ssl http2;
    ssl_certificate "/etc/pki/nginx/server.crt";
    ssl_certificate_key "/etc/pki/nginx/private/server.key";
    # --- Fichiers Statiques ---
    location /static/ { alias /chemin/static/; expires 30d; access_log off; }
    # --- Fichiers Media (Sécurisés) ---
    location /media/  { alias /chemin/media/;
                        location ~* \.(php|py|pl|sh|cgi|exe)$ { deny all; } }
    # --- Proxy vers Gunicorn ---
    location / {
        proxy_pass http://gunicorn;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 20M;
    }
}
```

Ce qu'il faut comprendre :
- `least_conn` envoie chaque requête au backend le moins occupé ; `keepalive 32` réutilise les connexions vers les backends.
- Les `proxy_set_header` transmettent à l'application le nom d'hôte, l'IP du client et le schéma d'origine. Sans eux, Django croit que tous les clients sont `127.0.0.1` et que tout est en HTTP.
- Le répertoire `media` interdit l'exécution de scripts (`deny all` pour `.php`, `.py`...) : un fichier envoyé par un utilisateur ne doit jamais être exécutable.

Les marqueurs (`MARK_UPSTREAM`, `MARK_PROXY`...) permettent de **réécrire uniquement la partie gérée** d'un `nginx.conf` qui héberge peut-être d'autres sites. Pour isoler le bloc, le projet compte les accolades :

```python
def _end_of_n_top_level_groups(text, start, n):
    depth = 0; groups_done = 0; i = start
    while i < len(text):
        c = text[i]
        if c == '{':   depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                groups_done += 1
                if groups_done >= n:
                    return i + 1
        i += 1
    return len(text)
```

Le pont Tor écoute **en loopback seulement** (`listen 127.0.0.1:8090`) et redistribue vers le même `upstream` : le service caché reçoit le trafic `.onion`, jamais exposé directement au réseau.

Côté application, `servers.py` lance autant de processus Gunicorn que de ports du pool (`--workers 2`) pour que chaque ligne `server` de l'upstream ait réellement quelque chose derrière. Les ports libres sont cherchés dans une plage (8000 à 8010 par défaut) via `find_free_port`.

**Attention, point à connaître** : la docstring du module dit que chaque écriture est vérifiée par `nginx -t` « avant d'être considérée comme appliquée ». Dans le code, l'écriture (`tee`) a lieu **avant** le test. En cas d'échec, la fonction renvoie `False` et `nginx_ssh.py` n'exécute alors ni `start` ni `restart` (c'est le rôle de ce booléen) : un nginx déjà en marche garde sa configuration chargée. Mais le fichier invalide reste sur le disque : au prochain redémarrage de la machine, nginx ne démarrerait pas. Voir « Correctifs à retenir », point 1.

## Leçon 12. Disques et montages : lire `/sys` et `/proc`

`block_devices.py` énumère les disques sans lancer `lsblk` : il lit directement le noyau.

```python
for entry in sorted(Path("/sys/block").iterdir()):
    name = entry.name
    if name.startswith(("loop", "ram", "zram", "dm-", "md")):   # périphériques virtuels
        continue
    sectors = int((entry / "size").read_text().strip())
    size_bytes = sectors * 512                                  # secteurs de 512 octets
    removable = (entry / "removable").read_text().strip() == "1"
```

- `/sys/block/<disque>/size` est exprimé en **secteurs de 512 octets**, quelle que soit la taille réelle des secteurs du disque.
- Les partitions sont des sous-dossiers `/sys/block/sda/sda1`.
- `/proc/mounts` donne ce qui est monté ; le projet teste `p?\d+` pour couvrir `sda1` (disques SATA) et `nvme0n1p1` (NVMe) :

```python
re.search(rf"^/dev/{re.escape(diskname)}(p?\d+)?\s", mounts, re.MULTILINE)
```

- `re.escape` protège le nom du disque dans l'expression régulière.
- Le module est pur (aucun GTK) et fournit `_list_block_devices_async` pour ne pas bloquer l'interface : sur une machine à nombreux disques, la lecture cumulée est mesurable.

Montage avant d'installer une base de données (`postgres.py`) :
```python
if subprocess.run(["mountpoint", "-q", mount_point]).returncode != 0:
    subprocess.run(["sudo", "mount", device, mount_point], check=True)
```
`mountpoint -q` répond par le code retour seul (0 = c'est un point de montage), idéal pour un script.

## Leçon 13. NFS : exporter un dossier

NFS partage un dossier à travers le réseau. Côté serveur, le projet suit la procédure classique, en Python :

```python
# widgets/control_panel/nfs_server.py
lines = [l for l in lines if not l.strip().startswith("# --- Gykhamine NFS ---")
                          and not l.strip().startswith(export_dir)]   # retire l'ancienne entrée
_clients = " ".join(f"{n}(rw,sync,no_subtree_check,no_root_squash)" for n in _v4)
lines.append(f"# --- Gykhamine NFS ---\n{export_dir} {_clients}\n")
subprocess.run(["sudo", "tee", "/etc/exports"], input="".join(lines), text=True)
subprocess.run(["sudo", "exportfs", "-ra"], check=True)
subprocess.run(["sudo", "systemctl", "restart", "nfs-server.service"], check=True)
```

Format de `/etc/exports` : `dossier réseau(options)`.

| Option | Sens |
|---|---|
| `rw` | lecture et écriture |
| `sync` | le serveur répond après écriture sur disque (plus sûr, plus lent) |
| `no_subtree_check` | évite des vérifications coûteuses de sous-arborescence |
| `no_root_squash` | root du client reste root sur le serveur (**dangereux**, voir correctifs) |

- Le mode « local » n'exporte qu'à `127.0.0.1`. Le mode « réseau » exige un réseau autorisé et annule le démarrage sinon.
- `exportfs -ra` recharge sans redémarrer ; le projet fait ensuite un `restart` complet.
- IPv6 : `/etc/exports` ne reçoit que les réseaux IPv4 ; les réseaux IPv6 sont signalés dans le journal, à déclarer à la main. Un choix prudent, assumé et affiché plutôt que silencieux.

Réplication (`nfs_replication.py`) : un nœud principal et des répliques qui se synchronisent par le protocole de la leçon 10. Un fichier marqueur (`.gykhamine_nfs_repl_last_sync`) mémorise la dernière synchronisation, et la commande `HASH` (SHA-256 par blocs de 256 Ko) vérifie l'intégrité après copie.

## Leçon 14. PostgreSQL : de l'initialisation à la réplication

`widgets/control_panel/postgres.py` couvre le cycle complet. Chaque étape suit le même schéma : `sudo -u postgres <outil>`. PostgreSQL refuse de tourner en root et ses fichiers appartiennent à l'utilisateur système `postgres`.

**Initialiser** (idempotent : on teste d'abord `PG_VERSION`) :
```python
if not (Path(mount_point) / "PG_VERSION").exists():
    subprocess.run(["sudo", "chown", "-R", "postgres:postgres", mount_point], check=True)
    subprocess.run(["sudo", "chmod", "700", mount_point], check=True)       # exigé par PostgreSQL
    subprocess.run(["sudo", "-u", "postgres", "initdb", "-D", mount_point], check=True)
status = subprocess.run(["sudo", "-u", "postgres", "pg_ctl", "-D", mount_point, "status"], capture_output=True)
if status.returncode != 0:
    subprocess.run(["sudo", "-u", "postgres", "pg_ctl", "-D", mount_point, "start"], check=True)
```
`check=True` lève `CalledProcessError` au premier échec : c'est le bon réglage pour une **séquence** où chaque étape dépend de la précédente. `pg_ctl status` renvoie un code non nul si le serveur est arrêté : on teste avant de démarrer.

**Sauvegarder** : `pg_dump`, horodatage, compression `.zip`, suppression du `.sql` brut.
```python
result = subprocess.run(["sudo", "-u", "postgres", "pg_dump", db_name], capture_output=True, text=True)
if result.returncode != 0:
    raise RuntimeError(result.stderr.strip() or "pg_dump a échoué")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.write(sql_path, arcname=sql_path.name)
```
Une sauvegarde automatique périodique est programmée dans l'application (`_pg_auto_backup_tick`).

**Réplication en continu** (streaming), en trois temps.

1. *Serveur principal* : `wal_level = replica`, `archive_mode = on`, `max_wal_senders`, un rôle `REPLICATION`, un **slot** de réplication (le principal conserve les journaux tant que le secours ne les a pas reçus), une règle `pg_hba.conf` si l'écoute dépasse la machine locale, puis un redémarrage (ces paramètres ne s'appliquent qu'au redémarrage).
```python
subprocess.run(["sudo", "-u", "postgres", "psql", "-c", "ALTER SYSTEM SET wal_level = 'replica';"], check=True)
subprocess.run(["sudo", "-u", "postgres", "psql", "-c", f"SELECT pg_create_physical_replication_slot('{repl_slot}');"], check=True)
rule = f"host    replication     {repl_user}     0.0.0.0/0               scram-sha-256\n"
```
Le rôle et le slot sont testés avant création (`SELECT 1 FROM pg_roles WHERE rolname=...`) : l'opération peut être rejouée sans erreur.

2. *Serveur de secours* : arrêt, nettoyage du dossier de données (`rm -rf`, après confirmation), copie complète depuis le principal, puis deux fichiers qui le placent en secours.
```python
subprocess.run(["sudo", "-u", "postgres", "env", f"PGPASSWORD={repl_password}",
                "pg_basebackup", "-h", primary_host, "-p", str(primary_port), "-U", repl_user,
                "-D", pgdata, "-Fp", "-Xs", "-P", "--slot", repl_slot], check=True, ...)
# puis : standby.signal (fichier vide) + primary_conninfo dans postgresql.auto.conf
```

3. *Vérification* : `SELECT pg_is_in_recovery();` renvoie `t` sur un secours. Le projet affiche ce résultat au lieu de supposer que tout a marché.

**Promotion** (bascule manuelle) : en cas de panne du principal, le secours devient principal. Le code vérifie d'abord que le serveur est bien en secours (`pg_is_in_recovery()` = `t`, sinon il annule), lance `pg_ctl promote`, puis interroge jusqu'à 20 s pour constater `f`. Il rappelle ensuite de repointer les autres secours et de traiter l'ancien principal.

À retenir : la réplication n'est pas une sauvegarde. Une erreur (un `DROP TABLE`) se réplique aussi. Les deux se complètent.

## Leçon 15. Redis, GRUB, Tor : trois services, trois idées

### Redis : la réplication se vérifie par interrogation

```python
subprocess.run(base + ["REPLICAOF", primary_host, primary_port], ...)
for _ in range(20):                                   # attend jusqu'à 20 s
    time.sleep(1)
    info = subprocess.run(base + ["INFO", "replication"], capture_output=True, text=True).stdout
    if "master_link_status:up" in info:
        link_up = True; break
```
Lancer la commande ne prouve pas le résultat : on **interroge jusqu'à constater** l'état attendu, avec une limite de temps, et on dit honnêtement « incertain » si on ne l'a pas obtenu.

Le `bind` s'adapte à la version : le préfixe `-` (adresse facultative, `-::1`) n'existe qu'à partir de Redis 6.2. Le code lit `redis-server --version` avec une expression régulière et choisit l'écriture compatible :
```python
m = re.search(r"v=(\d+)\.(\d+)", out)
return bool(m) and (int(m.group(1)), int(m.group(2))) >= (6, 2)
```
Les versions se comparent comme des **tuples d'entiers**, jamais comme des chaînes (`"6.10" < "6.2"` en texte).

### GRUB : protéger le démarrage

Un mot de passe GRUB empêche d'éditer les options de démarrage (par exemple `init=/bin/bash`, qui donne un shell root). Le projet : hash du mot de passe avec `grub-mkpasswd-pbkdf2`, puis bloc dans `/etc/grub.d/40_custom`, puis régénération de `grub.cfg`.

```python
proc = subprocess.run(["grub-mkpasswd-pbkdf2"], input=f"{pw}\n{pw}\n", capture_output=True, text=True)
...
grub_block = (f"set superusers=\"{user}\"\n"
              f"password_pbkdf2 {user} {hash_line}\n")
```
Le mot de passe est envoyé par l'entrée standard (jamais dans la liste d'arguments, qu'un autre utilisateur verrait avec `ps`). Seul le hash PBKDF2 est écrit sur le disque.

Point de portabilité : ce code appelle `update-grub` et `grub-mkpasswd-pbkdf2` (noms Debian/Ubuntu), alors que le reste du module cible Fedora, où ce sont `grub2-mkconfig -o /boot/grub2/grub.cfg` et `grub2-mkpasswd-pbkdf2`. Voir les correctifs.

### Tor : préparer l'environnement avant de lancer

`scripts/prepare_tor_env.py` corrige un échec réel de systemd (`Failed to set up mount namespacing: /var/log/tor`, code 226/NAMESPACE). Le service Tor sandboxé exige que ses dossiers existent avant le démarrage :

```python
REQUIRED_DIRS = {
    "/var/log/tor": 0o750,   # manquant : cause du NAMESPACE/226
    "/run/tor": 0o750,
    "/var/lib/tor": 0o700,
}
CANDIDATE_TOR_USERS = ["toranon", "debian-tor", "tor", "_tor"]
```
- Les droits sont des **octaux** (`0o750`) ; le préfixe `0o` est indispensable en Python.
- L'utilisateur du service porte un nom différent selon la distribution : le script teste une liste de candidats (avec `pwd`/`grp`) plutôt que d'en supposer un.
- Un script d'installation doit expliquer l'erreur qu'il corrige, dire s'il faut être root, et pouvoir être relancé sans dommage.

## Leçon 16. Paquets, tâches de fond et serveurs d'application

**Paquets** (`system_packages.py`). Le panneau gère `dnf` (paquets système) et `pip` (paquets Python). Le téléchargement « intelligent » d'un paquet avec ses dépendances, pour une installation hors ligne :

```python
resolve_cmd = f"dnf repoquery --requires --resolve {package_name} 2>/dev/null | sort -u"
download_cmd = f"dnf download --destdir='{dest}' {pkg_list}"
```
`repoquery --requires --resolve` liste les dépendances directes ; on y ajoute le paquet lui-même. Ce code passe par `shell=True` : voir les correctifs.

**Tâches de fond.** Un appel système peut durer des dizaines de secondes. Dans toutes les méthodes du panneau, le travail part dans un thread et le résultat revient à l'interface par `GLib.idle_add` (voir `COURS_GTK.md` pour le mécanisme). Côté serveur, retenir la règle : jamais d'appel long dans le fil principal.

```python
def _thread():
    proc = subprocess.run(["sudo", "systemctl", action, service_name], capture_output=True, text=True)
    GLib.idle_add(lambda: self.show_toast(...))
threading.Thread(target=_thread, daemon=True).start()
```
`daemon=True` : le thread ne retient pas la fermeture du programme.

**Suivi des serveurs lancés** (`servers.py`). Le projet garde la liste des serveurs de développement et Gunicorn démarrés (`_record_active_server`, `_list_tracked_servers`) et vérifie qu'ils tournent encore (`_still_up`) avant de les afficher. Même principe qu'à la leçon 3 : un enregistrement ancien ne prouve pas qu'un processus est vivant.

**Ports** : `_get_free_port` cherche un port libre dans une plage, `_check_ports` signale les ports occupés, `_kill_port_dialog` propose de libérer un port. Les ports inférieurs à 1024 (80, 443) exigent root : le code affiche un avertissement avant de lancer Gunicorn dessus.

---

## Correctifs à retenir : défauts relevés dans le code

Relevé de lecture, non exécuté. Ces points sont des occasions d'apprendre : chacun correspond à une règle générale d'administration.

| N° | Où | Constat | Règle à retenir |
|---|---|---|---|
| 1 | `nginx_shared.apply_nginx_config` | Le fichier est écrit puis testé (`nginx -t`) ; en cas d'échec, le fichier invalide reste sur le disque. Aucun retour en arrière. | Valider **avant** de remplacer : écrire dans un fichier temporaire, `nginx -t -c <temporaire>`, puis `mv`. À défaut, sauvegarder l'ancien et le restaurer si le test échoue. |
| 2 | `system_network._apply_network_config` | Interface, IP, passerelle et DNS saisis sont insérés dans un script lancé par `sudo bash -c`. Une saisie contenant `; commande` serait exécutée en root. | Valider chaque champ (`ipaddress.ip_address()`, nom d'interface par expression régulière stricte) et passer des listes d'arguments, pas un script en texte. |
| 3 | `system_network._apply_network_config` | Adresse posée par `ip addr add` : temporaire, perdue au redémarrage. `/etc/resolv.conf` est réécrit à la main alors que NetworkManager ou systemd-resolved le gèrent. | Rendre persistant par l'outil du système : `nmcli con mod <connexion> ipv4.addresses ... ipv4.method manual`, puis `nmcli con up`. |
| 4 | `system_packages._dnf_action` | `shell=True` avec le nom du paquet saisi interpolé dans la commande. | `["sudo", "dnf", "install", "-y", "--", nom]`, après validation du nom. Le `--` empêche qu'un nom soit pris pour une option. |
| 5 | `nfs_server._run_nfs_server_start` | `chmod 777` sur le dossier exporté et `no_root_squash` : tout utilisateur local écrit partout, et root d'un client est root sur le serveur. | Préférer `root_squash` (défaut), un utilisateur/groupe dédié, des droits 2770 ; réserver `no_root_squash` aux cas où il est indispensable et le réseau de confiance. |
| 6 | `postgres._run_pg_setup_standby` | Le mot de passe de réplication figure dans la ligne de commande (`env PGPASSWORD=...`, visible avec `ps`) et dans `primary_conninfo` écrit sur disque. | Fichier `~/.pgpass` (droits 600) ou variable d'environnement transmise sans passer par `argv` ; droits 600 sur `postgresql.auto.conf`. |
| 7 | `postgres._run_pg_setup_primary` | `pg_hba.conf` : règle de réplication `0.0.0.0/0` et `::/0` quand l'écoute est ouverte à tous. | Restreindre au réseau ou à l'adresse du secours (`192.168.1.20/32`) ; le mot de passe (`scram-sha-256`) est une seconde barrière, pas la première. |
| 8 | `postgres.py` | Les valeurs de configuration (nom de rôle, slot) sont insérées dans des requêtes SQL avec des f-strings ; seule la quote du mot de passe est doublée. | Valider les identifiants (`^[a-z_][a-z0-9_]*$`) ou utiliser `psql -v` / `format('%I', ...)`. |
| 9 | `system_network` (GRUB) | `update-grub` et `grub-mkpasswd-pbkdf2` sont des noms Debian ; le reste du module vise Fedora/RHEL. | Détecter la distribution (`/etc/os-release`) ou tester `shutil.which(...)` pour choisir `grub2-mkconfig -o /boot/grub2/grub.cfg` et `grub2-mkpasswd-pbkdf2`. |
| 10 | `system_network` (pare-feu) | Méthodes nommées `_ufw_*` alors qu'elles pilotent `firewalld`. | Nommer d'après ce que fait le code ; le nom trompeur coûte du temps à chaque relecture. |
| 11 | `system_network._create_service_row` | `self.lbl_state` est réaffecté à chaque ligne de la liste ; les boutons de bascule de toutes les lignes modifient donc le libellé de la dernière créée. | Une référence par ligne : passer le libellé en paramètre du rappel (`lambda b, lbl=lbl: ...`) plutôt qu'un attribut partagé. |
| 12 | Plusieurs fichiers | Des `except: return False` ou `except Exception` sans détail. | Intercepter l'exception précise ; journaliser au minimum son type et son message, comme le fait déjà `global_log`. |

Ce qui est **bien fait** et mérite d'être imité : état relu et non mémorisé (leçon 3), drop-in plutôt que modification (leçon 4), `enable` sans `start` (leçon 5), fichier-signal dans `/run` (leçon 6), `hmac.compare_digest` et bannissement progressif (leçon 10), `commonpath` contre le *path traversal* (leçon 10), recul exponentiel avec jitter (leçon 10), vérification de l'état obtenu par interrogation (leçon 15), IPv4 et IPv6 traités ensemble partout.

---

## Aide-mémoire : les patrons Python de l'administration système

| Besoin | Patron | Où le voir |
|---|---|---|
| Exécuter en root une fois | `pkexec bash -c "set -e; ..."` | `lid_switch.set_ignored` |
| Essayer sudo puis pkexec | `sudo -n` puis `pkexec` | `nginx_shared.run_privileged` |
| Écrire un fichier root | `sudo tee fichier` avec `input=` | `system_dns_hosts`, `nfs_server` |
| Écriture atomique | `mktemp` + `mv -f` dans le même dossier | `lid_switch` |
| Rejouable sans dégât | bloc entre marqueurs + remplacement par `re.sub` | GRUB, NFS, nginx |
| État fiable | relire `systemctl`, `/proc`, `/sys`, `ip -j` ; booléen à trois valeurs | `SystemdInstallStatus` |
| Comparer deux fichiers | `hashlib.sha256` | `_same_content` |
| Écouter en IPv4 + IPv6 | socket `::` avec `IPV6_V6ONLY=0` | `net_dualstack` |
| Comparer des secrets | `hmac.compare_digest` | `_nfsd_handle_client` |
| Rester dans un dossier | `os.path.commonpath([abspath(f), abspath(d)])` | `_nfsd_handle_client` |
| Attendre un état | boucle `for _ in range(N)` + `time.sleep(1)` + sortie dès que vrai | `redis_service` |
| Relancer sans emballement | `min(5 * 2**n, 60) * random.uniform(0.8, 1.2)` | `_nfsd_serve_loop_watchdog` |
| Ne pas bloquer l'interface | `threading.Thread(daemon=True)` + `GLib.idle_add` | tout le panneau |

## Commandes de contrôle (à lancer à la main pour vérifier ce que fait le code)

```bash
systemd-analyze cat-config systemd/logind.conf   # configuration fusionnée de logind
sudo nginx -t                                # valider la configuration
sudo firewall-cmd --list-all                 # règles actives
ip -j addr show | python3 -m json.tool       # réseau en JSON
cat /proc/mounts | grep -v tmpfs             # montages réels
ls /sys/block                                # disques vus par le noyau
sudo exportfs -v                             # exports NFS actifs
sudo -u postgres psql -tAc "SELECT pg_is_in_recovery();"   # t = secours
redis-cli INFO replication                   # état de la réplication Redis
ls -l /run/gykhamine/                        # fichier d'état et signal de déblocage
```

## Exercices proposés

1. Écrire `check_nginx_safe(conf_nouveau)` : écrit la configuration dans un temporaire, lance `nginx -t -c`, ne remplace le fichier qu'en cas de succès (correctif 1).
2. Remplacer le script de `_apply_network_config` par des appels `nmcli` avec validation `ipaddress` de chaque champ (correctifs 2 et 3).
3. Écrire un drop-in systemd pour limiter la mémoire d'un service (`/etc/systemd/system/<service>.d/limits.conf`, `MemoryMax=`), en reprenant le patron de `lid_switch.py`, avec lecture de l'état fusionné par `systemctl show -p MemoryMax`.
4. Ajouter à `net_dualstack` une fonction qui liste les ports en écoute par lecture de `/proc/net/tcp` et `/proc/net/tcp6`.
5. Étendre le protocole de la leçon 10 avec une commande `PUT` en reprenant la règle « longueur d'abord » et la protection `commonpath`.
