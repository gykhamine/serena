"""Docker dans Configurations et Control Panel : chemins (exécutable, socket, daemon.json, config cliente) réglables et détectés,
boutons de commandes sur le modèle de django_commands.py. Corrige aussi le double REGISTRY.add de _run_cmd. i18n fr/en, documentation.
Idempotent : relançable sans effet."""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent


def patch(rel, old, new, count=1):
    p = R / rel
    s = p.read_text(encoding="utf-8")
    if new in s:
        return
    if s.count(old) != count:
        sys.exit(f"ancre introuvable ou multiple dans {rel} : {old[:70]!r}")
    p.write_text(s.replace(old, new), encoding="utf-8")


# 1. config.py : valeurs de départ (source unique : docker_support.DEFAULTS)
patch("config.py", "from datetime import datetime\n\n#  GLOBAL LOGGER SYSTEM",
      "from datetime import datetime\nfrom .docker_support import DEFAULTS as DOCKER_DEFAULTS\n\n#  GLOBAL LOGGER SYSTEM")
patch("config.py", '    # SSH\n    "ssh_server_mode": "local",',
      '    # Docker : chemins de départ (remplacés par ceux détectés s\'ils n\'existent pas, voir docker_support.py)\n'
      '    **DOCKER_DEFAULTS,\n\n    # SSH\n    "ssh_server_mode": "local",')

# 2. Page de configuration : groupe Docker (enregistré par la boucle générique de _do_save)
patch("widgets/settings_dialog.py", "from .. import i18n\n", "from .. import i18n\nfrom ..docker_support import resolve as docker_resolve\n")
S = "widgets/settings_dialog.py:docker:"
patch("widgets/settings_dialog.py",
      "self._rows[key] = row; grp_venv.add(row)\n",
      "self._rows[key] = row; grp_venv.add(row)\n"
      "\n"
      f"        grp_docker = Adw.PreferencesGroup(title=t(\"{S}group\"), description=t(\"{S}desc\")); page.add(grp_docker)\n"
      "        _docker_paths = docker_resolve(config)\n"
      f"        for key, title in ((\"docker_bin_path\", t(\"{S}bin\")), (\"docker_socket_path\", t(\"{S}socket\")),\n"
      f"                           (\"docker_daemon_json_path\", t(\"{S}daemon\")), (\"docker_client_config_path\", t(\"{S}client\"))):\n"
      "            path, found = _docker_paths[key]\n"
      "            row = Adw.EntryRow(title=title); row.set_text(path)\n"
      f"            row.set_tooltip_text(tf(\"{S}tip_ok\" if found else \"{S}tip_ko\", path))\n"
      "            self._rows[key] = row; grp_docker.add(row)\n")

# 3. Control Panel : mixin, section, tuile du tableau de bord
patch("widgets/control_panel/panel.py", "from .django_commands import DjangoCommandsMixin\n",
      "from .django_commands import DjangoCommandsMixin\nfrom .docker_commands import DockerCommandsMixin\n")
patch("widgets/control_panel/panel.py", "DjangoCommandsMixin, ServersMixin,", "DjangoCommandsMixin, DockerCommandsMixin, ServersMixin,")
patch("widgets/control_panel/panel.py", "        sep_db = Gtk.Separator(); sep_db.set_margin_top(8)",
      "        self._build_docker_section()  # carte « Docker » (widgets/control_panel/docker_commands.py)\n"
      "        sep_db = Gtk.Separator(); sep_db.set_margin_top(8)")
patch("widgets/control_panel/dashboard.py", '    ("venv", "package-x-generic-symbolic"),',
      '    ("docker", "package-x-generic-symbolic"),\n    ("venv", "package-x-generic-symbolic"),')

# 4. Bug trouvé : _run_cmd inscrivait chaque commande deux fois au gestionnaire de processus
dj = R / "widgets/control_panel/django_commands.py"
txt = dj.read_text(encoding="utf-8")
ligne = '                    REGISTRY.add(proc, str(cmd) if shell else " ".join(str(c) for c in run_cmd), "service" if name else "command", killer=self._kill_proc_tree)\n'
if txt.count(ligne) == 2:
    dj.write_text(txt.replace(ligne + ligne, ligne, 1), encoding="utf-8")
elif txt.count(ligne) != 1:
    sys.exit("REGISTRY.add : forme inattendue dans django_commands.py")

# 5. Catalogues i18n fr / en
P = "widgets/control_panel/docker_commands.py:"
TXT = {
    S + "group": ("Docker", "Docker"),
    S + "desc": ("Chemins de Docker sur ce système Linux. Un chemin introuvable est remplacé par celui détecté automatiquement ; vide = détection automatique.",
                 "Docker paths on this Linux system. A missing path is replaced by the one detected automatically; empty = automatic detection."),
    S + "bin": ("Exécutable Docker", "Docker executable"),
    S + "socket": ("Socket Docker", "Docker socket"),
    S + "daemon": ("Configuration du démon (daemon.json)", "Daemon configuration (daemon.json)"),
    S + "client": ("Configuration du client (config.json)", "Client configuration (config.json)"),
    S + "tip_ok": ("Chemin détecté sur ce système : {0}", "Path found on this system: {0}"),
    S + "tip_ko": ("Introuvable sur ce système : {0}", "Not found on this system: {0}"),
    P + "titre": ("Docker", "Docker"),
    P + "sub:inspect": ("Inspection", "Inspection"),
    P + "sub:containers": ("Conteneurs et images (nom demandé)", "Containers and images (name requested)"),
    P + "sub:compose": ("Compose (projet ouvert) et service", "Compose (open project) and service"),
    P + "absent": ("Docker est introuvable sur ce système : indiquez son chemin dans Configurations, section Docker.",
                   "Docker was not found on this system: set its path in Settings, Docker section."),
    P + "file_absent": ("Fichier introuvable : {0}", "File not found: {0}"),
    P + "ask_titre": ("Docker : {0}", "Docker: {0}"),
    P + "ask_label": ("Nom ou identifiant du conteneur (de l'image pour pull), sans espace :",
                      "Container name or ID (image for pull), without spaces:"),
    P + "tip:version": ("Version du client et du serveur Docker", "Docker client and server version"),
    P + "tip:info": ("Informations du démon : stockage, réseau, ressources", "Daemon information: storage, network, resources"),
    P + "tip:ps": ("Conteneurs en cours d'exécution", "Running containers"),
    P + "tip:ps_all": ("Tous les conteneurs, arrêtés compris", "All containers, including stopped ones"),
    P + "tip:images": ("Images locales", "Local images"),
    P + "tip:df": ("Espace disque utilisé par Docker", "Disk space used by Docker"),
    P + "tip:logs": ("200 dernières lignes du journal d'un conteneur", "Last 200 log lines of a container"),
    P + "tip:start": ("Démarrer un conteneur", "Start a container"),
    P + "tip:stop": ("Arrêter un conteneur", "Stop a container"),
    P + "tip:restart": ("Redémarrer un conteneur", "Restart a container"),
    P + "tip:rm": ("Supprimer un conteneur arrêté", "Remove a stopped container"),
    P + "tip:pull": ("Télécharger une image", "Download an image"),
    P + "tip:compose_ps": ("État des services du projet ouvert (docker-compose.yml à sa racine)", "Service status of the open project (docker-compose.yml at its root)"),
    P + "tip:compose_up": ("Démarrer en arrière-plan les services du projet ouvert", "Start the open project's services in the background"),
    P + "tip:compose_down": ("Arrêter et retirer les services du projet ouvert", "Stop and remove the open project's services"),
    P + "tip:daemon_status": ("État du service docker (systemd)", "State of the docker service (systemd)"),
    P + "tip:daemon_start": ("Démarrer le service docker", "Start the docker service"),
    P + "tip:daemon_stop": ("Arrêter le service docker", "Stop the docker service"),
    P + "tip:daemon_restart": ("Redémarrer le service docker", "Restart the docker service"),
    P + "tip:daemon_json": ("Afficher daemon.json (chemin réglé dans Configurations)", "Show daemon.json (path set in Settings)"),
}
for i, code in enumerate(("fr", "en")):
    f = R / "i18n_defaults" / f"{code}.json"
    cat = json.loads(f.read_text(encoding="utf-8"))
    if all(k in cat for k in TXT):
        continue
    cat.update({k: v[i] for k, v in TXT.items()})
    f.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK : Docker intégré (relancer scripts/verifier_noms_indefinis.py avant de rendre le ZIP)")
