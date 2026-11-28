```text
========================================================================================
  BIBLE subprocess & os & sys — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [sp] = subprocess | [os] = os | [sy] = sys
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  IMPORTS ET PRÉSENTATION
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : subprocess — lancer et contrôler des processus externes.
                 os         — interface avec le système d'exploitation (fichiers, env,
                              processus, chemins, permissions...).
                 sys        — accès à l'interpréteur Python lui-même (argv, path,
                              stdin/stdout/stderr, hooks, version...).
  POURQUOI     : subprocess → remplace os.system(), os.popen(), commands.
                 os         → opérations bas niveau sur le système de fichiers et l'OS.
                 sys        → introspection et contrôle de l'interpréteur Python.
  CONTEXTE     : Scripts d'automatisation, outils DevOps, CLI, gestion de processus.

  IMPORTS :
    import subprocess                            Lancer des processus externes
    import os                                    Interface OS
    import sys                                   Interface interpréteur Python
    from subprocess import run, Popen, PIPE, STDOUT, DEVNULL, CalledProcessError
    from pathlib import Path                     Complémentaire à os.path

  VUE D'ENSEMBLE :
    subprocess.run(cmd)                          Lance une commande, attend la fin
    subprocess.Popen(cmd)                        Lance sans attendre (contrôle fin)
    os.getcwd()                                  Répertoire courant
    os.environ                                   Variables d'environnement
    os.path.join(a, b)                           Construire un chemin
    os.listdir(path)                             Lister un répertoire
    os.walk(path)                                Parcourir récursivement
    sys.argv                                     Arguments de la ligne de commande
    sys.path                                     Chemin de recherche des modules
    sys.exit(code)                               Quitter Python
    sys.stdin / sys.stdout / sys.stderr          Flux standard

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [subprocess]  subprocess.run() — Interface haut niveau
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lancer une commande, attendre sa fin, récupérer le résultat.
  POURQUOI     : API simple et sûre pour 90% des cas d'usage.
  CONTEXTE     : Scripts d'automatisation, appels à des outils externes.

  SYNTAXE DE BASE :
    result = subprocess.run(args, **kwargs)      → CompletedProcess
    result.returncode                            Code de retour (0 = succès)
    result.stdout                                Sortie standard (bytes ou str)
    result.stderr                                Sortie d'erreur (bytes ou str)
    result.args                                  Commande passée

  FORMES D'APPEL :
    subprocess.run(["ls", "-la"])                Liste (recommandée, sûre)
    subprocess.run("ls -la", shell=True)         Chaîne avec shell (risque injection)
    subprocess.run(["git", "commit", "-m", "fix: bug"])

  PARAMÈTRES PRINCIPAUX :
    capture_output=True                          Équivaut à stdout=PIPE, stderr=PIPE
    stdout=subprocess.PIPE                       Capturer la sortie standard
    stderr=subprocess.PIPE                       Capturer la sortie d'erreur
    stderr=subprocess.STDOUT                     Fusionner stderr dans stdout
    stdout=subprocess.DEVNULL                    Ignorer la sortie
    stderr=subprocess.DEVNULL                    Ignorer les erreurs
    stdin=subprocess.PIPE                        Fournir des données en entrée
    input=b"data"                                Données à envoyer sur stdin (bytes)
    input="data"                                 Données texte (avec text=True)
    text=True                                    stdout/stderr en str (défaut : bytes)
    encoding="utf-8"                             Encodage (implique text=True)
    errors="replace"                             Gestion des erreurs d'encodage
    check=True                                   Lève CalledProcessError si rc != 0
    timeout=30                                   Timeout en secondes (lève TimeoutExpired)
    cwd="/tmp"                                   Répertoire de travail du processus
    env={"PATH": "/usr/bin"}                     Variables d'environnement custom
    env={**os.environ, "MY_VAR": "val"}          Étendre l'environnement existant
    shell=True                                   Passer par /bin/sh (Linux) ou cmd.exe
    executable="/bin/bash"                       Shell alternatif (avec shell=True)

  EXEMPLES COURANTS :
    # Capturer la sortie
    result = subprocess.run(["ls", "-la"], capture_output=True, text=True)
    print(result.stdout)
    print(result.stderr)

    # Vérifier le code de retour
    result = subprocess.run(["git", "status"], capture_output=True, text=True)
    if result.returncode != 0:
        print("Erreur :", result.stderr)

    # Lever une exception si échec
    try:
        subprocess.run(["false"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Échec : code {e.returncode}")

    # Passer des données sur stdin
    result = subprocess.run(
        ["grep", "pattern"],
        input="ligne1\npattern ici\nligne3\n",
        capture_output=True, text=True
    )

    # Avec timeout
    try:
        subprocess.run(["sleep", "100"], timeout=5)
    except subprocess.TimeoutExpired:
        print("Processus tué après timeout")

    # Variable d'environnement
    subprocess.run(["printenv", "MA_VAR"],
        env={**os.environ, "MA_VAR": "hello"},
        text=True)

    # Shell pour redirections et pipes
    subprocess.run("ls -la | grep .py > out.txt", shell=True)

  SHELL=TRUE — AVERTISSEMENT :
    # DANGEREUX si user_input non validé
    subprocess.run(f"echo {user_input}", shell=True)    # Injection possible !
    # SÛRE : toujours préférer la liste
    subprocess.run(["echo", user_input])                # Pas d'injection possible

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [subprocess]  subprocess.Popen() — Contrôle fin des processus
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lance un processus sans attendre, permet interaction en temps réel.
  POURQUOI     : Processus longue durée, communication stdin/stdout interactive.
  CONTEXTE     : Serveurs, pipelines de données, processus à surveiller.

  CRÉATION :
    proc = subprocess.Popen(args, **kwargs)      → objet Popen
    # Mêmes paramètres que run() sauf check, capture_output, input, timeout

  MÉTHODES :
    proc.wait(timeout=None)                      Attendre la fin → returncode
    proc.poll()                                  Vérifier si fini → None ou returncode
    stdout, stderr = proc.communicate(input=None, timeout=None)
                                                 Envoyer/recevoir tout puis attendre
    proc.send_signal(signal.SIGTERM)             Envoyer un signal
    proc.terminate()                             SIGTERM (arrêt propre)
    proc.kill()                                  SIGKILL (arrêt immédiat)
    proc.stdin.write(b"data")                    Écrire sur stdin
    proc.stdin.flush()                           Vider le buffer
    proc.stdin.close()                           Fermer stdin (EOF)
    line = proc.stdout.readline()                Lire une ligne
    data = proc.stdout.read()                    Lire tout

  ATTRIBUTS :
    proc.pid                                     PID du processus
    proc.returncode                              None si en cours, sinon code
    proc.stdin                                   Flux stdin (si PIPE)
    proc.stdout                                  Flux stdout (si PIPE)
    proc.stderr                                  Flux stderr (si PIPE)
    proc.args                                    Commande

  GESTIONNAIRE DE CONTEXTE :
    with subprocess.Popen(["cmd"], stdout=PIPE) as proc:
        for line in proc.stdout:
            print(line.decode(), end="")
    # proc.wait() appelé automatiquement

  LECTURE EN TEMPS RÉEL :
    proc = subprocess.Popen(
        ["ping", "-c", "4", "8.8.8.8"],
        stdout=subprocess.PIPE, text=True
    )
    for line in proc.stdout:
        print(line, end="")           # Affichage ligne par ligne
    proc.wait()

  PIPE ENTRE DEUX PROCESSUS :
    p1 = subprocess.Popen(["ls", "-la"], stdout=subprocess.PIPE)
    p2 = subprocess.Popen(["grep", ".py"],
        stdin=p1.stdout, stdout=subprocess.PIPE)
    p1.stdout.close()                 # Permet à p1 de recevoir SIGPIPE si p2 quitte
    output = p2.communicate()[0]
    # Équivalent à : ls -la | grep .py

  COMMUNICATION BIDIRECTIONNELLE :
    proc = subprocess.Popen(
        ["python3", "-c", "import sys; print(sys.stdin.read().upper())"],
        stdin=PIPE, stdout=PIPE, text=True
    )
    stdout, _ = proc.communicate("hello world\n")
    print(stdout)                     → "HELLO WORLD\n"

  PATTERN ARRÊT PROPRE :
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [subprocess]  Fonctions utilitaires et exceptions
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonctions raccourcis et hiérarchie des exceptions.
  POURQUOI     : Accès rapide aux résultats, gestion des erreurs.

  FONCTIONS RACCOURCIS :
    subprocess.call(args, **kwargs)              → returncode (comme run sans capture)
    subprocess.check_call(args, **kwargs)        → 0 ou lève CalledProcessError
    subprocess.check_output(args, **kwargs)      → stdout bytes ou lève exception
    subprocess.check_output(["ls"], text=True)   → str de la sortie
    subprocess.getoutput("ls -la")               → str (stdout+stderr, shell=True)
    subprocess.getstatusoutput("ls")             → (returncode, output)

  CONSTANTES :
    subprocess.PIPE                              -1 — capturer flux
    subprocess.STDOUT                            -2 — rediriger stderr → stdout
    subprocess.DEVNULL                           → /dev/null (ignorer)

  EXCEPTIONS :
    subprocess.CalledProcessError               check=True et rc != 0
      e.returncode                               Code de retour
      e.cmd                                      Commande exécutée
      e.output                                   stdout capturé (si disponible)
      e.stderr                                   stderr capturé (si disponible)
    subprocess.TimeoutExpired                    timeout= dépassé
      e.timeout                                  Valeur du timeout
      e.cmd                                      Commande
      e.output                                   Ce qui a été capturé
    FileNotFoundError                            Exécutable introuvable
    PermissionError                              Pas les droits d'exécution

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [os]  Répertoires et navigation
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Opérations sur le système de fichiers : navigation, création, suppression.
  POURQUOI     : Manipuler l'arborescence de fichiers de façon portable.
  CONTEXTE     : Scripts, outils de build, gestion de fichiers temporaires.

  RÉPERTOIRE COURANT :
    os.getcwd()                                  → "/home/user/projet" (str)
    os.chdir(path)                               Changer le répertoire courant
    os.chdir("/tmp")
    os.chdir("..")

  LISTER UN RÉPERTOIRE :
    os.listdir(path=".")                         → ["file.py", "dir", ...] (non trié)
    os.listdir("/tmp")                           → liste des noms (pas chemins complets)
    os.scandir(path=".")                         → itérateur de DirEntry (plus riche)
    with os.scandir(".") as it:
        for entry in it:
            entry.name                           Nom du fichier/dossier
            entry.path                           Chemin complet
            entry.is_file()                      → bool
            entry.is_dir()                       → bool
            entry.is_symlink()                   → bool
            entry.stat()                         → os.stat_result

  CRÉER DES RÉPERTOIRES :
    os.mkdir(path, mode=0o777)                   Créer un répertoire (parent doit exister)
    os.mkdir("nouveau_dossier")
    os.mkdir("dossier", mode=0o755)
    os.makedirs(path, mode=0o777, exist_ok=False)  Créer récursivement
    os.makedirs("a/b/c", exist_ok=True)          Crée a, a/b, a/b/c sans erreur si existe

  SUPPRIMER :
    os.remove(path)                              Supprimer un fichier
    os.unlink(path)                              Alias de remove
    os.rmdir(path)                               Supprimer un répertoire vide
    os.removedirs(path)                          Supprimer répertoires vides en cascade
    # Pour supprimer récursivement (non vide) :
    import shutil
    shutil.rmtree(path)                          Supprimer arborescence entière

  RENOMMER / DÉPLACER :
    os.rename(src, dst)                          Renommer ou déplacer
    os.rename("ancien.txt", "nouveau.txt")
    os.rename("/tmp/a.txt", "/home/user/a.txt")  Déplacer (même filesystem)
    os.replace(src, dst)                         Comme rename mais écrase dst si existe
    os.renames(old, new)                         Rename avec création des dossiers manquants

  PARCOURIR RÉCURSIVEMENT :
    for root, dirs, files in os.walk(top, topdown=True):
        # root  = chemin du répertoire courant (str)
        # dirs  = liste des sous-dossiers dans root
        # files = liste des fichiers dans root
        for f in files:
            full_path = os.path.join(root, f)

    # Top-down : modifier dirs pour élaguer
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d != ".git"]   # Ignorer .git

    # Bottom-up
    for root, dirs, files in os.walk(".", topdown=False):
        for f in files:
            os.remove(os.path.join(root, f))

  LIENS :
    os.symlink(src, dst)                         Créer un lien symbolique
    os.symlink("/etc/hosts", "/tmp/hosts_link")
    os.link(src, dst)                            Créer un lien dur
    os.readlink(path)                            → cible du lien symbolique
    os.readlink("/tmp/hosts_link")               → "/etc/hosts"

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [os]  os.path — Manipulation de chemins
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonctions pour construire, décomposer et tester des chemins.
  POURQUOI     : Portabilité entre OS (séparateurs différents).
  CONTEXTE     : Tout script manipulant des fichiers.

  CONSTRUCTION :
    os.path.join(a, b, ...)                      Joindre des composants de chemin
    os.path.join("/home", "user", "file.txt")    → "/home/user/file.txt"
    os.path.join("/home/", "user")               → "/home/user"
    os.path.join("/a", "/b")                     → "/b"  (absolu écrase)
    os.path.abspath(path)                        → chemin absolu normalisé
    os.path.abspath("../dir")                    → "/home/user/dir"
    os.path.realpath(path)                       → chemin absolu, résout les symlinks
    os.path.normpath(path)                       → normaliser (.. et // et .)
    os.path.normpath("/a/b/../c")                → "/a/c"
    os.path.expanduser(path)                     → remplacer ~ par le dossier home
    os.path.expanduser("~/docs")                 → "/home/user/docs"
    os.path.expandvars(path)                     → remplacer $VAR ou %VAR%
    os.path.expandvars("$HOME/file")             → "/home/user/file"

  DÉCOMPOSITION :
    os.path.dirname(path)                        → répertoire parent
    os.path.dirname("/a/b/file.txt")             → "/a/b"
    os.path.basename(path)                       → nom du fichier/dossier
    os.path.basename("/a/b/file.txt")            → "file.txt"
    os.path.split(path)                          → (dirname, basename)
    os.path.split("/a/b/file.txt")               → ("/a/b", "file.txt")
    os.path.splitext(path)                       → (racine, extension)
    os.path.splitext("file.tar.gz")              → ("file.tar", ".gz")
    os.path.splitdrive(path)                     → ("C:", "\\Users\\...") Windows
    # Plusieurs niveaux de décomposition
    parent = os.path.dirname(os.path.dirname("/a/b/c"))   → "/a"

  TESTS D'EXISTENCE :
    os.path.exists(path)                         → bool (fichier ou dossier)
    os.path.isfile(path)                         → bool (fichier régulier, suit symlinks)
    os.path.isdir(path)                          → bool (dossier, suit symlinks)
    os.path.islink(path)                         → bool (lien symbolique)
    os.path.isabs(path)                          → bool (chemin absolu)
    os.path.ismount(path)                        → bool (point de montage)
    os.path.lexists(path)                        → bool (existe même si lien cassé)

  INFORMATIONS :
    os.path.getsize(path)                        → taille en octets
    os.path.getmtime(path)                       → timestamp modification (float)
    os.path.getatime(path)                       → timestamp accès
    os.path.getctime(path)                       → timestamp création (Windows) / inode (Unix)
    import datetime
    t = os.path.getmtime("file.txt")
    dt = datetime.datetime.fromtimestamp(t)      → datetime Python

  EXEMPLES :
    # Trouver tous les .py récursivement
    py_files = [
        os.path.join(root, f)
        for root, dirs, files in os.walk(".")
        for f in files
        if f.endswith(".py")
    ]

    # Construire chemin absolu depuis __file__
    BASE = os.path.dirname(os.path.abspath(__file__))
    CONFIG = os.path.join(BASE, "config", "settings.json")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [os]  Variables d'environnement
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lire, écrire et supprimer les variables d'environnement.
  POURQUOI     : Configuration sans hardcoding, secrets, paramétrage par l'environnement.
  CONTEXTE     : Applications 12-factor, CI/CD, configuration de déploiement.

  LECTURE :
    os.environ                                   Mapping des variables d'env (modifiable)
    os.environ["HOME"]                           → "/home/user" (KeyError si absent)
    os.environ.get("HOME")                       → "/home/user" ou None
    os.environ.get("MISSING", "défaut")          → "défaut"
    os.getenv("HOME")                            → "/home/user" ou None
    os.getenv("MISSING", "défaut")               → "défaut"
    list(os.environ.keys())                      → toutes les variables
    dict(os.environ)                             → copie en dict classique

  ÉCRITURE / SUPPRESSION :
    os.environ["MA_VAR"] = "valeur"              Définir (affecte le processus courant)
    os.environ["PATH"] += ":/nouveau/bin"        Ajouter au PATH
    del os.environ["MA_VAR"]                     Supprimer
    os.unsetenv("MA_VAR")                        Supprimer (bas niveau, préférer del)
    os.putenv("MA_VAR", "val")                   Définir (bas niveau, préférer os.environ)
    # IMPORTANT : os.putenv/unsetenv n'affecte PAS os.environ
    # Toujours utiliser os.environ["X"] = "val" et del os.environ["X"]

  EXEMPLES :
    # Variables obligatoires
    DATABASE_URL = os.environ["DATABASE_URL"]    # Lève KeyError si absent

    # Variables optionnelles avec défaut
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    PORT = int(os.getenv("PORT", "8080"))
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # Passer env à subprocess
    child_env = {**os.environ, "PYTHONPATH": "/extra/lib"}
    subprocess.run(["python3", "script.py"], env=child_env)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [os]  Informations sur les fichiers — os.stat
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Métadonnées détaillées d'un fichier : taille, permissions, timestamps.
  POURQUOI     : Vérifier les permissions, surveiller les modifications.
  CONTEXTE     : Outils de synchronisation, surveillance de fichiers, audit.

  OS.STAT :
    st = os.stat(path)                           → os.stat_result
    st = os.stat(path, follow_symlinks=True)     Suivre les symlinks (défaut)
    st = os.lstat(path)                          Stat du lien lui-même (pas cible)
    st.st_size                                   Taille en octets
    st.st_mtime                                  Timestamp modification (float)
    st.st_atime                                  Timestamp accès
    st.st_ctime                                  Timestamp changement inode (Unix)
    st.st_mode                                   Mode (type + permissions)
    st.st_uid                                    UID propriétaire
    st.st_gid                                    GID groupe
    st.st_nlink                                  Nombre de liens durs
    st.st_ino                                    Numéro d'inode
    st.st_dev                                    Identifiant du device

  PERMISSIONS :
    import stat
    st = os.stat("file.txt")
    stat.S_ISREG(st.st_mode)                     → bool (fichier régulier)
    stat.S_ISDIR(st.st_mode)                     → bool (dossier)
    stat.S_ISLNK(st.st_mode)                     → bool (lien symbolique)
    oct(st.st_mode)                              → "0o100644" (affichage)
    bool(st.st_mode & stat.S_IRUSR)              → lecture propriétaire
    bool(st.st_mode & stat.S_IWUSR)              → écriture propriétaire
    bool(st.st_mode & stat.S_IXUSR)              → exécution propriétaire

  MODIFIER PERMISSIONS :
    os.chmod(path, mode)                         Changer les permissions
    os.chmod("script.sh", 0o755)                 rwxr-xr-x
    os.chmod("secret.txt", 0o600)                rw-------
    os.chmod("public.txt", 0o644)                rw-r--r--
    os.chown(path, uid, gid)                     Changer propriétaire (root requis)
    os.chown("file.txt", 1000, 1000)
    os.chown("file.txt", -1, 1000)               Ne pas changer l'UID

  TIMESTAMPS :
    os.utime(path, (atime, mtime))               Modifier les timestamps
    os.utime("file.txt", (time.time(), time.time()))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [os]  Processus et PID
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gestion des processus : PID, fork, exec, signaux, zombies.
  POURQUOI     : Daemons, workers, gestion avancée de processus.
  CONTEXTE     : Serveurs, outils systèmes, gestion de processus enfants.

  INFORMATIONS PROCESSUS :
    os.getpid()                                  PID du processus courant
    os.getppid()                                 PID du processus parent
    os.getuid()                                  UID de l'utilisateur effectif
    os.getgid()                                  GID du groupe effectif
    os.geteuid()                                 UID effectif (peut différer si setuid)
    os.getegid()                                 GID effectif
    os.getgroups()                               → liste des GIDs supplémentaires
    os.getlogin()                                → nom d'utilisateur connecté

  FORK (Unix uniquement) :
    pid = os.fork()                              Créer un processus enfant
    if pid == 0:
        # Code du fils
        os._exit(0)                              # Toujours utiliser _exit dans le fils
    else:
        # Code du père, pid = PID du fils
        os.waitpid(pid, 0)                       # Attendre le fils

  EXEC (remplacer le processus) :
    os.execv(path, args)                         Remplacer par un nouvel exécutable
    os.execve(path, args, env)                   Avec environnement custom
    os.execvp(file, args)                        Cherche dans PATH
    os.execvpe(file, args, env)                  Cherche dans PATH + env custom
    # Après exec, le code suivant N'EST PAS exécuté
    os.execvp("python3", ["python3", "script.py"])

  ATTENDRE LES ENFANTS :
    pid, status = os.wait()                      Attendre n'importe quel enfant
    pid, status = os.waitpid(pid, flags)         Attendre un enfant spécifique
    os.waitpid(pid, 0)                           Bloquant
    os.waitpid(pid, os.WNOHANG)                  Non bloquant (0, 0 si pas fini)
    os.WIFEXITED(status)                         Terminé normalement
    os.WEXITSTATUS(status)                       Code de sortie
    os.WIFSIGNALED(status)                       Tué par un signal
    os.WTERMSIG(status)                          Numéro du signal

  SIGNAUX :
    import signal
    os.kill(pid, signal.SIGTERM)                 Envoyer SIGTERM
    os.kill(pid, signal.SIGKILL)                 Envoyer SIGKILL (irrésistible)
    os.kill(pid, signal.SIGUSR1)                 Signal utilisateur 1
    os.kill(os.getpid(), signal.SIGTERM)         Se signaler soi-même
    os.killpg(pgid, signal.SIGTERM)              Signaler tout le groupe de processus

  PRIORITÉ :
    os.nice(increment)                           Modifier la priorité (nice value)
    os.nice(10)                                  Réduire la priorité (être plus gentil)
    os.getpriority(os.PRIO_PROCESS, os.getpid())  Lire la priorité

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [os]  Utilitaires système
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Informations système, fichiers temporaires, descripteurs de fichiers.
  POURQUOI     : Portabilité, gestion de ressources système.

  INFORMATIONS SYSTÈME :
    os.name                                      → "posix" (Linux/Mac) ou "nt" (Windows)
    os.sep                                       → "/" ou "\\"
    os.pathsep                                   → ":" ou ";"
    os.linesep                                   → "\n" ou "\r\n"
    os.devnull                                   → "/dev/null" ou "nul"
    os.curdir                                    → "."
    os.pardir                                    → ".."
    os.cpu_count()                               → nombre de CPUs logiques
    os.get_terminal_size()                       → os.terminal_size(columns=80, lines=24)
    os.urandom(n)                                → n octets aléatoires cryptographiques
    os.urandom(16).hex()                         → "a3f2..." (32 chars hex)

  DESCRIPTEURS DE FICHIERS (bas niveau) :
    fd = os.open(path, flags, mode=0o777)        Ouvrir → descripteur int
    os.open("file.txt", os.O_RDONLY)             Lecture seule
    os.open("file.txt", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.read(fd, n)                               Lire n octets → bytes
    os.write(fd, data)                           Écrire bytes → nb écrits
    os.close(fd)                                 Fermer le descripteur
    os.dup(fd)                                   Dupliquer un descripteur
    os.dup2(fd, fd2)                             Dupliquer vers fd2 (redirection)
    os.pipe()                                    → (fd_lecture, fd_écriture)

  FICHIERS TEMPORAIRES :
    import tempfile
    tempfile.mkstemp(suffix=".txt", dir="/tmp")  → (fd, path) fichier temporaire
    tempfile.mkdtemp(prefix="myapp_")            → path dossier temporaire
    with tempfile.NamedTemporaryFile(delete=True) as f:
        f.write(b"data")
        f.name                                   → "/tmp/tmpXXXXXX"
    with tempfile.TemporaryDirectory() as tmpdir:
        # tmpdir supprimé automatiquement

  CHEMINS SPÉCIAUX :
    os.path.expanduser("~")                      → "/home/user"
    os.path.expanduser("~root")                  → "/root"

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sys]  Arguments et environnement d'exécution
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accès aux arguments de la ligne de commande et à l'environnement Python.
  POURQUOI     : Écrire des scripts paramétrables, des outils CLI.
  CONTEXTE     : Scripts, outils CLI, configuration au démarrage.

  ARGUMENTS :
    sys.argv                                     Liste des arguments [script, arg1, ...]
    sys.argv[0]                                  → "mon_script.py" (nom du script)
    sys.argv[1:]                                 → arguments utilisateur
    len(sys.argv)                                → nombre d'arguments + 1
    # python3 script.py foo bar
    sys.argv                                     → ["script.py", "foo", "bar"]

  EXEMPLE PARSING BASIQUE :
    import sys
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <nom>", file=sys.stderr)
        sys.exit(1)
    nom = sys.argv[1]

  CHEMIN DE RECHERCHE DES MODULES :
    sys.path                                     Liste des dossiers de recherche
    sys.path[0]                                  → dossier du script (ou "")
    sys.path.append("/extra/lib")                Ajouter un dossier
    sys.path.insert(0, "/priority/lib")          Priorité maximale
    sys.path.remove("/extra/lib")                Retirer un dossier
    # PYTHONPATH env var est ajouté à sys.path au démarrage
    # site-packages est dans sys.path automatiquement

  INFOS SUR L'INTERPRÉTEUR :
    sys.version                                  → "3.12.0 (main, Oct 2 2023, ...)"
    sys.version_info                             → sys.version_info(major=3, minor=12, ...)
    sys.version_info >= (3, 10)                  → bool (comparaison de version)
    sys.version_info.major                       → 3
    sys.version_info.minor                       → 12
    sys.platform                                 → "linux", "darwin", "win32"
    sys.platform.startswith("linux")             → bool
    sys.executable                               → "/usr/bin/python3"
    sys.prefix                                   → "/usr" (répertoire d'installation)
    sys.base_prefix                              → préfixe hors virtualenv
    sys.exec_prefix                              → préfixe des bibliothèques compilées
    sys.byteorder                                → "little" ou "big"
    sys.maxsize                                  → 9223372036854775807 (2^63-1 sur 64-bit)
    sys.float_info                               → précision float, max, min...
    sys.int_info                                 → infos sur les entiers Python
    sys.hash_info                                → paramètres du hash

  VIRTUALENV / VENV :
    # Détecter si dans un virtualenv
    in_venv = sys.prefix != sys.base_prefix
    # ou
    in_venv = hasattr(sys, "real_prefix")        # Pour virtualenv (pas venv)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sys]  Flux standard et redirection
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : stdin, stdout, stderr — lire, écrire, rediriger.
  POURQUOI     : Interaction avec l'utilisateur, redirection de sorties, logging.
  CONTEXTE     : Scripts interactifs, filtres Unix, capture de sorties.

  FLUX STANDARD :
    sys.stdin                                    Flux d'entrée standard (TextIOWrapper)
    sys.stdout                                   Flux de sortie standard
    sys.stderr                                   Flux d'erreur standard
    sys.__stdin__                                Référence originale (avant redirection)
    sys.__stdout__                               Référence originale de stdout
    sys.__stderr__                               Référence originale de stderr

  LIRE SUR STDIN :
    line = sys.stdin.readline()                  Lire une ligne (avec \n)
    line = sys.stdin.readline().rstrip("\n")     Sans le \n
    text = sys.stdin.read()                      Lire tout jusqu'à EOF
    for line in sys.stdin:                       Lire ligne par ligne
    # Équivalent à : for line in sys.stdin:
    for line in sys.stdin:
        process(line.rstrip("\n"))

    # Détecter si stdin est un pipe (pas un terminal)
    if not sys.stdin.isatty():
        data = sys.stdin.read()

  ÉCRIRE SUR STDOUT / STDERR :
    print("message", file=sys.stdout)            Explicite (défaut de print)
    print("erreur", file=sys.stderr)             Sur stderr
    sys.stdout.write("message\n")                Sans print
    sys.stderr.write("ERREUR: ...\n")
    sys.stdout.flush()                           Vider le buffer (utile en pipe)
    sys.stderr.flush()

  REDIRECTION (capture) :
    import io
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()                   Capturer toutes les sorties
    print("capturé")
    output = sys.stdout.getvalue()               → "capturé\n"
    sys.stdout = old_stdout                      Restaurer

    # Avec gestionnaire de contexte (pattern robuste)
    from contextlib import redirect_stdout, redirect_stderr
    with redirect_stdout(io.StringIO()) as f:
        print("invisible")
    output = f.getvalue()

  STDOUT EN MODE BINAIRE :
    sys.stdout.buffer.write(b"\x00\xff")         Mode binaire de stdout
    sys.stdin.buffer.read()                      Mode binaire de stdin

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sys]  Quitter Python
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Terminer l'interpréteur Python proprement ou en urgence.
  POURQUOI     : Sorties d'erreur avec code de retour, arrêt d'urgence.
  CONTEXTE     : Scripts CLI, gestionnaires d'erreurs fatales.

  SORTIES :
    sys.exit()                                   Quitter avec code 0 (succès)
    sys.exit(0)                                  Code 0 = succès
    sys.exit(1)                                  Code 1 = erreur générique
    sys.exit("message d'erreur")                 Affiche sur stderr + code 1
    sys.exit(42)                                 Code personnalisé
    # sys.exit() lève SystemExit (peut être intercepté par try/except)
    try:
        sys.exit(1)
    except SystemExit as e:
        print(f"Code : {e.code}")               # e.code = 1

    os._exit(code)                               Quitter SANS nettoyage (atexit, finally)
    # Utiliser dans les fork() enfants uniquement

  HOOKS DE SORTIE :
    import atexit
    atexit.register(fonction)                    Appeler à la sortie
    atexit.register(cleanup, arg1, arg2)         Avec arguments
    atexit.unregister(fonction)                  Désenregistrer

  HOOK D'EXCEPTION NON GÉRÉE :
    def mon_excepthook(exc_type, exc_value, exc_traceback):
        print(f"Erreur fatale : {exc_value}", file=sys.stderr)
        sys.__excepthook__(exc_type, exc_value, exc_traceback)

    sys.excepthook = mon_excepthook              Remplacer le handler par défaut

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sys]  Modules et imports
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Introspection et manipulation des modules chargés.
  POURQUOI     : Rechargement de modules, détection de modules, mocking.
  CONTEXTE     : Outils de développement, tests, hot-reload.

  MODULES CHARGÉS :
    sys.modules                                  Dict des modules importés {nom: module}
    sys.modules["os"]                            → module os
    sys.modules.get("numpy")                     → module ou None
    "numpy" in sys.modules                       → bool (déjà importé)
    del sys.modules["mon_module"]                Forcer re-import au prochain import
    sys.modules["os"] = None                     Bloquer l'import de os (None = interdit)

  RECHARGEMENT :
    import importlib
    importlib.reload(module)                     Recharger un module déjà importé

  FINDER ET LOADER :
    sys.meta_path                                Liste des finders de modules
    sys.path_hooks                               Hooks pour les finders de chemin
    sys.path_importer_cache                      Cache des importeurs par chemin

  BUILTINS :
    sys.builtin_module_names                     → tuple des modules compilés en C
    "math" in sys.builtin_module_names           → True (sur certaines plateformes)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sys]  Mémoire, récursion et introspection
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Limites de l'interpréteur, taille des objets, profiling.
  POURQUOI     : Optimisation, débogage de fuites mémoire, ajuster les limites.
  CONTEXTE     : Applications avec structures profondes, profiling, benchmarks.

  MÉMOIRE :
    sys.getsizeof(obj)                           → taille en octets de l'objet Python
    sys.getsizeof([])                            → 56 (liste vide)
    sys.getsizeof([1, 2, 3])                     → 88 (liste à 3 éléments)
    sys.getsizeof("hello")                       → 54
    # Attention : ne compte pas les objets référencés
    # Pour taille récursive : utiliser tracemalloc ou objgraph

  RÉCURSION :
    sys.getrecursionlimit()                      → 1000 (défaut)
    sys.setrecursionlimit(5000)                  Augmenter la limite
    # Attention : dépasser cause RuntimeError: maximum recursion depth exceeded

  APPELS DE FONCTION :
    sys.getrefcount(obj)                         → nombre de références à obj
    sys.getrefcount(a)                           → +1 (ref de getrefcount lui-même)

  FRAME D'EXÉCUTION :
    frame = sys._getframe(depth=0)               Frame courante (0=actuelle, 1=appelant)
    frame.f_code.co_filename                     → nom du fichier source
    frame.f_code.co_name                         → nom de la fonction
    frame.f_lineno                               → numéro de ligne courant
    frame.f_locals                               → variables locales
    frame.f_globals                              → variables globales

  PROFILING ET TRACING :
    sys.settrace(func)                           Installer un traceur (ligne par ligne)
    sys.gettrace()                               → traceur courant ou None
    sys.setprofile(func)                         Installer un profileur (appels)
    sys.getprofile()                             → profileur courant ou None

  AUDIT :
    sys.audit(event, *args)                      Déclencher un événement d'audit
    sys.addaudithook(hook)                       Ajouter un hook d'audit permanent

  DIVERS :
    sys.flags                                    Flags de ligne de commande Python
    sys.flags.optimize                           → niveau d'optimisation (-O)
    sys.flags.debug                              → mode debug (-d)
    sys.flags.interactive                        → mode interactif (-i)
    sys.dont_write_bytecode                      → True si -B ou PYTHONDONTWRITEBYTECODE
    sys.implementation                           → infos sur l'impl (CPython, PyPy...)
    sys.implementation.name                      → "cpython"
    sys.implementation.version                   → version
    sys.ps1                                      → ">>> " (prompt interactif)
    sys.ps2                                      → "... " (prompt continuation)

========================================================================================
  COMPARATIF subprocess vs os vs sys
========================================================================================

  MODULE       RESPONSABILITÉ                          EXEMPLE TYPIQUE
  ─────────────────────────────────────────────────────────────────────────────────────
  subprocess   Lancer des processus externes           subprocess.run(["git", "pull"])
  os           Interface bas niveau avec l'OS          os.getcwd(), os.environ, os.stat
  sys          Interface avec l'interpréteur Python    sys.argv, sys.exit, sys.path

  ── TÂCHE → MODULE ────────────────────────────────────────────────────────────────
  Lancer une commande externe          → subprocess.run()
  Capturer la sortie d'une commande    → subprocess.run(capture_output=True)
  Processus interactif / pipe          → subprocess.Popen()
  Lire une variable d'environnement    → os.getenv() / os.environ
  Lister les fichiers d'un dossier     → os.listdir() / os.scandir()
  Créer / supprimer des dossiers       → os.makedirs() / shutil.rmtree()
  Construire un chemin de fichier      → os.path.join()
  Obtenir les arguments CLI            → sys.argv
  Quitter avec un code de retour       → sys.exit(code)
  Modifier le chemin des imports       → sys.path.append()
  Écrire sur stderr                    → print(..., file=sys.stderr)
  Version de Python                    → sys.version_info
  Copier / déplacer des fichiers       → shutil.copy(), shutil.move()
  Permissions d'un fichier             → os.stat(), os.chmod()
  PID du processus courant             → os.getpid()
  Rediriger stdout                     → contextlib.redirect_stdout()

  ── ALTERNATIVES MODERNES ─────────────────────────────────────────────────────────
  os.path.*              → pathlib.Path (API objet, plus lisible)
  os.walk + os.path      → pathlib.Path.rglob("*.py")
  os.makedirs            → pathlib.Path.mkdir(parents=True, exist_ok=True)
  os.path.exists         → pathlib.Path.exists()
  os.remove              → pathlib.Path.unlink()
  os.rename              → pathlib.Path.rename()

  ── PIÈGES COURANTS ───────────────────────────────────────────────────────────────
  subprocess.run(cmd, shell=True)     Risque d'injection si cmd contient des données user
  os.putenv("X", "v")                 N'affecte PAS os.environ — utiliser os.environ["X"]
  sys.exit() dans un thread           Ne termine que le thread, pas le processus entier
  os._exit() dans le processus main   Contourne atexit et finally — réservé aux forks
  subprocess.Popen sans wait()        Processus zombie si on ne récupère pas le code retour
  sys.path.append() en production     Préférer PYTHONPATH ou packages installés
  os.path.join("/a", "/b")            → "/b" (chemin absolu écrase le précédent)
  recv() sur Popen.stdout sans PIPE   AttributeError (stdout est None si pas PIPE)
  subprocess.run(timeout=5)           Ne kill pas automatiquement → utiliser try/except
  sys.getsizeof(liste_imbriquée)      Ne compte que la surface, pas les éléments

========================================================================================
```
