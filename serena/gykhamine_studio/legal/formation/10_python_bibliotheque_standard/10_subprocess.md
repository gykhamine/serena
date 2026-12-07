```text
========================================================================================
  BIBLE SUBPROCESS — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [sp] = subprocess module | [p] = Popen objet | [r] = CompletedProcess
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Lancer une commande simple  —  subprocess.run()                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lance une commande, attend sa fin, retourne un CompletedProcess
  POURQUOI     : Fonction principale depuis Python 3.5. Remplace call(), check_call(), check_output().
  CONTEXTE     : Automatisation, scripts système, pipelines, appels à des outils externes.

  ── APPELS DE BASE ────────────────────────────────────────────────────────────────
  FONCTIONS PRINCIPALES :
    subprocess.run(["ls", "-l"])                 Lance une commande (liste = recommandé)
    subprocess.run("ls -l", shell=True)          Lance via le shell (chaîne acceptée)
    subprocess.run(["cmd", "arg1", "arg2"])      Commande avec arguments positionnels
    subprocess.run(["python", "-c", "print(1)"]) Interpréteur Python en sous-process
    subprocess.run(["script.sh"])                Lance un script shell
    subprocess.run(["./mon_programme"])          Lance un exécutable local

  ── CAPTURE DE LA SORTIE ──────────────────────────────────────────────────────────
    subprocess.run([...], capture_output=True)   Capture stdout ET stderr (Python 3.7+)
    subprocess.run([...], stdout=PIPE)           Capture uniquement stdout
    subprocess.run([...], stderr=PIPE)           Capture uniquement stderr
    subprocess.run([...], stdout=PIPE,           Capture stdout et stderr séparément
                          stderr=PIPE)
    subprocess.run([...], stderr=STDOUT)         Redirige stderr vers stdout
    subprocess.run([...], stdout=DEVNULL)        Supprime stdout (silencieux)
    subprocess.run([...], stderr=DEVNULL)        Supprime stderr
    subprocess.run([...], stdout=DEVNULL,        Silencieux total
                          stderr=DEVNULL)
    subprocess.run([...], stdout=open("f","w"))  Redirige stdout vers un fichier

  ── ENCODAGE / DÉCODAGE ───────────────────────────────────────────────────────────
    subprocess.run([...], text=True)             Décode en str (utf-8 par défaut)
    subprocess.run([...], encoding="utf-8")      Encodage explicite (implique text=True)
    subprocess.run([...], encoding="latin-1")    Encodage latin-1
    subprocess.run([...], errors="replace")      Remplace les erreurs d'encodage
    subprocess.run([...], universal_newlines=True) Alias de text=True (compatibilité)

  ── CONTRÔLE DES ERREURS ──────────────────────────────────────────────────────────
    subprocess.run([...], check=True)            Lève CalledProcessError si code != 0
    subprocess.run([...], check=False)           N'intervient pas sur le code retour (défaut)

  ── ENTRÉE STANDARD ───────────────────────────────────────────────────────────────
    subprocess.run([...], input="données\n")     Envoie des données sur stdin (text=True)
    subprocess.run([...], input=b"données\n")    Envoie des bytes sur stdin
    subprocess.run([...], stdin=PIPE)            Ouvre stdin sans données (Popen recommandé)
    subprocess.run([...], stdin=open("f"))       Redirige stdin depuis un fichier

  ── ENVIRONNEMENT / RÉPERTOIRE ────────────────────────────────────────────────────
    subprocess.run([...], cwd="/chemin")         Répertoire de travail du sous-process
    subprocess.run([...], env={"VAR": "val"})    Environnement complet remplacé
    subprocess.run([...], env={**os.environ,     Environnement hérité + variable ajoutée
                               "MA_VAR": "1"})

  ── DÉLAI D'EXPIRATION ────────────────────────────────────────────────────────────
    subprocess.run([...], timeout=5)             Lève TimeoutExpired après N secondes
    subprocess.run([...], timeout=0.5)           Timeout en fractions de seconde

  ── RÉSULTAT CompletedProcess ─────────────────────────────────────────────────────
    r = subprocess.run([...], capture_output=True, text=True)
    r.returncode                                 Code de retour (0 = succès)
    r.stdout                                     Sortie standard (str ou bytes)
    r.stderr                                     Sortie d'erreur (str ou bytes)
    r.args                                       Commande utilisée
    r.check_returncode()                         Lève une erreur si returncode != 0

  EXEMPLES     :
    r = subprocess.run(["git", "status"], capture_output=True, text=True)
    print(r.stdout)

    r = subprocess.run(["ls", "-la"], capture_output=True, text=True, cwd="/tmp")
    lines = r.stdout.strip().split("\n")

    r = subprocess.run(["cat"], input="bonjour\n", capture_output=True, text=True)
    print(r.stdout)  # "bonjour\n"

    try:
        subprocess.run(["false"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Erreur code {e.returncode}")

    try:
        subprocess.run(["sleep", "10"], timeout=3)
    except subprocess.TimeoutExpired:
        print("Délai dépassé")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Fonctions utilitaires héritées  —  call / check_call / check_output        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonctions de haut niveau pré-Python 3.5. Toujours disponibles.
  POURQUOI     : Code legacy, cas simples, compatibilité Python 2/3.
  CONTEXTE     : Préférer subprocess.run() pour du nouveau code.

  FONCTIONS PRINCIPALES :
    subprocess.call(["ls"])                      Lance et retourne le code retour
    subprocess.call(["ls"], shell=True)          Via le shell
    subprocess.check_call(["ls"])                Lance, lève CalledProcessError si != 0
    subprocess.check_output(["ls"])              Retourne stdout (bytes)
    subprocess.check_output(["ls"], text=True)  Retourne stdout (str)
    subprocess.check_output(["ls"],             Capture aussi stderr
                             stderr=STDOUT)
    subprocess.getoutput("ls -l")               Retourne stdout+stderr en str (shell=True)
    subprocess.getstatusoutput("ls")            Retourne (code, stdout+stderr) en str

  EXEMPLES     :
    code = subprocess.call(["ping", "-c", "1", "google.com"])
    sortie = subprocess.check_output(["git", "log", "--oneline"], text=True)
    code, out = subprocess.getstatusoutput("ls /fichier_inexistant")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Contrôle fin de processus  —  subprocess.Popen                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Interface bas niveau. Lance un processus sans bloquer.
  POURQUOI     : Nécessaire pour : interaction en temps réel, pipes entre processus,
                 lecture ligne à ligne, processus longs, communication bidirectionnelle.
  CONTEXTE     : Streaming, pipelines complexes, démons, interactions avancées.

  ── CRÉATION DE L'OBJET POPEN ─────────────────────────────────────────────────────
  FONCTIONS PRINCIPALES :
    p = Popen(["cmd"])                           Lance le processus (non bloquant)
    p = Popen(["cmd"], stdout=PIPE)              Capture stdout
    p = Popen(["cmd"], stderr=PIPE)              Capture stderr
    p = Popen(["cmd"], stdin=PIPE)              Ouvre stdin pour écriture
    p = Popen(["cmd"], stdout=PIPE,             Capture les deux flux
                       stderr=PIPE)
    p = Popen(["cmd"], stderr=STDOUT)           Redirige stderr vers stdout
    p = Popen(["cmd"], text=True)               Mode texte (décode automatiquement)
    p = Popen(["cmd"], encoding="utf-8")        Encodage explicite
    p = Popen(["cmd"], cwd="/chemin")           Répertoire de travail
    p = Popen(["cmd"], env={"VAR": "val"})      Environnement personnalisé
    p = Popen(["cmd"], shell=True)              Via le shell système
    p = Popen("cmd1 | cmd2", shell=True)        Pipe natif via le shell

  ── MÉTHODES DE L'OBJET POPEN ─────────────────────────────────────────────────────
    p.communicate()                              Envoie/reçoit tout, attend la fin → (out, err)
    p.communicate(input="données\n")             Envoie sur stdin, attend la fin
    p.communicate(timeout=5)                     Avec délai d'expiration
    p.wait()                                     Attend la fin → code retour
    p.wait(timeout=5)                            Attend avec délai
    p.poll()                                     Teste si terminé → code ou None
    p.send_signal(signal.SIGTERM)               Envoie un signal au processus
    p.terminate()                                Envoie SIGTERM (arrêt propre)
    p.kill()                                     Envoie SIGKILL (arrêt forcé)

  ── ATTRIBUTS DE L'OBJET POPEN ────────────────────────────────────────────────────
    p.pid                                        PID du processus fils
    p.returncode                                 Code retour (None si pas encore terminé)
    p.stdin                                      Objet fichier stdin (si PIPE)
    p.stdout                                     Objet fichier stdout (si PIPE)
    p.stderr                                     Objet fichier stderr (si PIPE)
    p.args                                       Commande lancée

  ── LECTURE LIGNE À LIGNE (STREAMING) ─────────────────────────────────────────────
    for line in p.stdout:                        Itère ligne par ligne (bloquant)
        print(line.strip())
    for line in iter(p.stdout.readline, ""):     Lecture ligne à ligne explicite
        print(line, end="")
    p.stdout.read()                              Lit tout le stdout d'un coup
    p.stdout.read(1024)                          Lit N octets
    p.stderr.read()                              Lit tout le stderr d'un coup

  ── GESTIONNAIRE DE CONTEXTE ──────────────────────────────────────────────────────
    with Popen([...], stdout=PIPE) as p:         Ferme automatiquement les flux
        out, _ = p.communicate()

  ── ÉCRITURE SUR STDIN ────────────────────────────────────────────────────────────
    p.stdin.write("données\n")                   Écrit sur stdin (text=True)
    p.stdin.write(b"données\n")                  Écrit des bytes sur stdin
    p.stdin.flush()                              Force l'envoi du buffer
    p.stdin.close()                              Ferme stdin (signale EOF au process)

  EXEMPLES     :
    # Lecture en streaming
    p = Popen(["tail", "-f", "log.txt"], stdout=PIPE, text=True)
    for line in p.stdout:
        print(line, end="")

    # Communication bidirectionnelle
    p = Popen(["cat"], stdin=PIPE, stdout=PIPE, text=True)
    out, err = p.communicate(input="bonjour\n")
    print(out)  # "bonjour\n"

    # Vérification non bloquante
    p = Popen(["sleep", "5"])
    while p.poll() is None:
        print("Toujours en cours...")
        time.sleep(1)

    # Arrêt propre
    p = Popen(["sleep", "100"])
    time.sleep(2)
    p.terminate()
    p.wait()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Constantes et redirections  —  PIPE / STDOUT / DEVNULL                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Valeurs spéciales passées aux paramètres stdin/stdout/stderr.
  POURQUOI     : Contrôler précisément la destination des flux d'E/S.

  CONSTANTES :
    subprocess.PIPE                              Crée un pipe (pour capture ou écriture)
    subprocess.STDOUT                            Redirige stderr vers stdout existant
    subprocess.DEVNULL                           Redirige vers /dev/null (silencieux)

  EXEMPLES     :
    r = subprocess.run(["cmd"], stdout=PIPE, stderr=DEVNULL)
    r = subprocess.run(["cmd"], stdout=PIPE, stderr=STDOUT)  # stderr fusionné dans stdout
    r = subprocess.run(["cmd"], stdout=DEVNULL, stderr=DEVNULL)  # totalement silencieux


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Pipes entre processus  —  chaîner des commandes                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Connecter la sortie d'un processus à l'entrée d'un autre.
  POURQUOI     : Équivalent Python de "cmd1 | cmd2" en shell.
  CONTEXTE     : Traitement de flux, filtres, transformations en pipeline.

  APPROCHES :
    # Via le shell (simple mais moins sûr)
    r = subprocess.run("ls | grep .py", shell=True, capture_output=True, text=True)

    # Pipe manuel entre deux Popen (recommandé)
    p1 = Popen(["ls", "-la"], stdout=PIPE)
    p2 = Popen(["grep", ".py"], stdin=p1.stdout, stdout=PIPE, text=True)
    p1.stdout.close()                            # Permet à p1 de recevoir SIGPIPE
    out, _ = p2.communicate()

    # Pipe en trois étapes
    p1 = Popen(["cat", "fichier.txt"], stdout=PIPE)
    p2 = Popen(["sort"], stdin=p1.stdout, stdout=PIPE)
    p3 = Popen(["uniq", "-c"], stdin=p2.stdout, stdout=PIPE, text=True)
    p1.stdout.close()
    p2.stdout.close()
    out, _ = p3.communicate()

    # Via communicate() et input (si données en mémoire)
    r1 = subprocess.run(["ls"], capture_output=True)
    r2 = subprocess.run(["grep", ".py"], input=r1.stdout, capture_output=True, text=True)

  IMPORTANT    :
    Toujours appeler p1.stdout.close() après avoir passé stdout à p2.stdin
    Sinon p1 ne reçoit pas le signal SIGPIPE si p2 se termine en premier


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Gestion des exceptions  —  erreurs et cas limites                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exceptions levées par subprocess selon les erreurs rencontrées.
  POURQUOI     : Robustesse, gestion des processus défaillants ou lents.

  EXCEPTIONS :
    subprocess.CalledProcessError                Levée par check=True si code retour != 0
    subprocess.TimeoutExpired                    Levée si le délai timeout est dépassé
    FileNotFoundError                            Commande introuvable (pas dans PATH)
    PermissionError                              Pas les droits d'exécution
    OSError                                      Erreur système générique

  ATTRIBUTS DES EXCEPTIONS :
    e.returncode                                 Code de retour (CalledProcessError)
    e.cmd                                        Commande exécutée
    e.stdout                                     Sortie capturée (si disponible)
    e.stderr                                     Erreurs capturées (si disponible)
    e.timeout                                    Délai configuré (TimeoutExpired)

  EXEMPLES     :
    try:
        r = subprocess.run(["cmd_inexistante"], check=True)
    except FileNotFoundError:
        print("Commande introuvable")
    except subprocess.CalledProcessError as e:
        print(f"Erreur {e.returncode}: {e.stderr}")
    except subprocess.TimeoutExpired as e:
        print(f"Timeout après {e.timeout}s")

    # Arrêt propre en cas de timeout avec Popen
    p = Popen(["long_process"])
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.terminate()
        try:
            p.wait(timeout=3)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Sécurité et shell=True  —  bonnes pratiques                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Risques liés à shell=True et comment les éviter.
  POURQUOI     : Prévenir les injections de commandes shell.
  CONTEXTE     : Toute entrée utilisateur passée à subprocess.

  RÈGLES DE SÉCURITÉ :
    subprocess.run(["ls", nom_fichier])          ✅ Liste = sûr, pas d'injection possible
    subprocess.run(f"ls {nom_fichier}",          ❌ DANGEREUX si nom_fichier non contrôlé
                   shell=True)
    subprocess.run(["ls", shlex.quote(f)])       ✅ Quote explicite si shell=True nécessaire
    shlex.split("ls -la /tmp")                   Convertit une chaîne en liste sûre
    shlex.quote(valeur)                          Échappe une valeur pour usage shell

  QUAND shell=True EST ACCEPTABLE :
    - Commandes fixes sans données utilisateur
    - Pipes natifs simples  ("cmd1 | cmd2")
    - Expansion de globs    ("ls *.txt")
    - Variables d'env shell ("echo $HOME")
    - Scripts one-liner complexes

  EXEMPLES     :
    import shlex
    # Conversion sécurisée d'une chaîne en liste
    args = shlex.split("ls -la /tmp")            # ["ls", "-la", "/tmp"]

    # Échapper un argument avec des espaces
    fichier = "mon fichier avec espaces.txt"
    subprocess.run(f"cat {shlex.quote(fichier)}", shell=True)

    # Toujours préférer la liste quand possible
    subprocess.run(["cat", fichier])             # Plus simple et plus sûr


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Variables d'environnement  —  env et os.environ                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôler l'environnement d'exécution du sous-processus.
  POURQUOI     : Injecter des secrets, modifier PATH, isoler l'environnement.

  FONCTIONS PRINCIPALES :
    subprocess.run([...], env=None)              Hérite de l'environnement parent (défaut)
    subprocess.run([...], env={})               Environnement vide (rien hérité)
    subprocess.run([...], env={"PATH": "/usr/bin"}) Environnement minimal explicite
    subprocess.run([...],                        Héritage + ajout/modification
        env={**os.environ, "MA_VAR": "valeur"})
    subprocess.run([...],                        Supprimer une variable
        env={k: v for k, v in os.environ.items()
             if k != "VARIABLE_A_SUPPRIMER"})

  EXEMPLES     :
    import os
    # Ajouter une variable sans toucher aux autres
    env = {**os.environ, "API_KEY": "secret123", "DEBUG": "1"}
    subprocess.run(["mon_script.py"], env=env)

    # Modifier le PATH pour trouver un exécutable spécifique
    env = {**os.environ, "PATH": "/opt/mon_outil/bin:" + os.environ["PATH"]}
    subprocess.run(["mon_outil", "--version"], env=env)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Processus asynchrones  —  asyncio.create_subprocess_*                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lancer des sous-processus dans un contexte asyncio (non bloquant).
  POURQUOI     : Paralléliser des commandes sans threads, intégration asyncio.
  CONTEXTE     : Serveurs web async, pipelines concurrents, outils CLI async.

  FONCTIONS PRINCIPALES :
    asyncio.create_subprocess_exec(*args)        Lance une commande (liste)
    asyncio.create_subprocess_shell(cmd)         Lance via le shell (chaîne)
    await proc.communicate()                     Envoie/reçoit, attend la fin
    await proc.communicate(input=b"données")     Avec données sur stdin
    await proc.wait()                            Attend la fin du processus
    proc.terminate()                             Envoie SIGTERM
    proc.kill()                                  Envoie SIGKILL
    proc.returncode                              Code retour (None si en cours)
    proc.pid                                     PID du processus

  CONSTANTES ASYNCIO :
    asyncio.subprocess.PIPE                      Équivalent de subprocess.PIPE
    asyncio.subprocess.STDOUT                    Équivalent de subprocess.STDOUT
    asyncio.subprocess.DEVNULL                   Équivalent de subprocess.DEVNULL

  EXEMPLES     :
    import asyncio

    async def lancer():
        proc = await asyncio.create_subprocess_exec(
            "ls", "-la",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        out, err = await proc.communicate()
        print(out.decode())

    asyncio.run(lancer())

    # Lancer plusieurs processus en parallèle
    async def lancer_tous():
        taches = [
            asyncio.create_subprocess_exec("sleep", str(i))
            for i in range(5)
        ]
        procs = await asyncio.gather(*taches)
        await asyncio.gather(*[p.wait() for p in procs])

    asyncio.run(lancer_tous())


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Signaux et contrôle de processus  —  signal / os                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Envoyer des signaux Unix à un sous-processus.
  POURQUOI     : Arrêt propre, pause, reprise, interruption d'un processus long.
  CONTEXTE     : Unix/Linux/macOS uniquement pour la plupart des signaux.

  SIGNAUX COURANTS :
    import signal
    p.send_signal(signal.SIGTERM)               Arrêt propre (peut être intercepté)
    p.send_signal(signal.SIGKILL)               Arrêt forcé immédiat (non interceptable)
    p.send_signal(signal.SIGINT)                Interruption (Ctrl+C)
    p.send_signal(signal.SIGHUP)                Raccrochage (recharger config souvent)
    p.send_signal(signal.SIGSTOP)               Pause du processus
    p.send_signal(signal.SIGCONT)               Reprise du processus
    p.terminate()                               Alias de send_signal(SIGTERM)
    p.kill()                                    Alias de send_signal(SIGKILL)

  EXEMPLES     :
    import signal, time
    p = Popen(["sleep", "100"])
    time.sleep(2)
    p.send_signal(signal.SIGTERM)   # Demande d'arrêt propre
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()                    # Force si le processus ne répond pas
        p.wait()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Processus en arrière-plan  —  démarrage de démons                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lancer un processus détaché du processus Python parent.
  POURQUOI     : Démons, services, processus survivant à la fermeture du script.
  CONTEXTE     : Linux/macOS principalement (comportement différent sur Windows).

  FONCTIONS PRINCIPALES :
    Popen([...], start_new_session=True)         Détache du groupe de processus (Unix)
    Popen([...], close_fds=True)                 Ferme les fds hérités (Linux)
    Popen([...], stdout=DEVNULL,                Lancement silencieux en arrière-plan
                 stderr=DEVNULL,
                 stdin=DEVNULL)

  WINDOWS UNIQUEMENT :
    Popen([...], creationflags=                  Nouveau processus détaché
        subprocess.DETACHED_PROCESS)
    Popen([...], creationflags=                  Nouvelle fenêtre console
        subprocess.CREATE_NEW_CONSOLE)
    Popen([...], creationflags=                  Nouveau groupe de processus
        subprocess.CREATE_NEW_PROCESS_GROUP)

  EXEMPLES     :
    # Démon Unix
    p = Popen(["mon_service"], start_new_session=True,
              stdout=DEVNULL, stderr=DEVNULL, stdin=DEVNULL)
    print(f"Service lancé avec PID {p.pid}")

    # Windows : lancement silencieux
    p = Popen(["notepad.exe"], creationflags=subprocess.CREATE_NEW_CONSOLE)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Lecture de sortie en temps réel  —  streaming output                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lire la sortie d'un processus au fur et à mesure (sans attendre la fin).
  POURQUOI     : Affichage progressif, barre de progression, monitoring, logs live.
  CONTEXTE     : Processus longs, compilations, téléchargements, scrips de déploiement.

  PATTERN RECOMMANDÉ :
    p = Popen(["cmd"], stdout=PIPE, stderr=PIPE, text=True,
              bufsize=1)                         bufsize=1 = ligne par ligne (text=True)

    for line in p.stdout:
        print(line, end="", flush=True)
    p.wait()

  LECTURE STDOUT ET STDERR SIMULTANÉMENT :
    import threading

    def lire_flux(flux, label):
        for line in flux:
            print(f"[{label}] {line}", end="")

    p = Popen(["cmd"], stdout=PIPE, stderr=PIPE, text=True)
    t1 = threading.Thread(target=lire_flux, args=(p.stdout, "OUT"))
    t2 = threading.Thread(target=lire_flux, args=(p.stderr, "ERR"))
    t1.start(); t2.start()
    t1.join(); t2.join()
    p.wait()

  AVEC select (Unix, évite le blocage) :
    import select
    p = Popen(["cmd"], stdout=PIPE, stderr=PIPE)
    while p.poll() is None:
        readable, _, _ = select.select([p.stdout, p.stderr], [], [], 0.1)
        for flux in readable:
            print(flux.read(1024).decode(), end="")

  BUFSIZE :
    bufsize=0                                    Non bufferisé (bytes uniquement)
    bufsize=1                                    Ligne par ligne (text=True seulement)
    bufsize=-1                                   Bufferisé système (défaut)
    bufsize=N                                    Buffer de N octets


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Compatibilité multiplateforme  —  Windows / Linux / macOS                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Différences de comportement selon l'OS.
  POURQUOI     : Écrire du code portable et éviter les pièges cross-platform.

  DIFFÉRENCES CLÉS :
    shell=True         Linux/macOS: /bin/sh -c "cmd"    Windows: cmd.exe /c "cmd"
    SIGTERM/SIGKILL    Unix uniquement (p.terminate() sur Windows = TerminateProcess)
    start_new_session  Unix uniquement
    creationflags      Windows uniquement
    close_fds          Défaut True sur Unix, False sur Windows (Python < 3.9)
    Chemin exécutable  Unix: "ls"    Windows: "dir" (shell) ou ["dir"] non disponible

  PORTABILITÉ :
    sys.executable                               Chemin de l'interpréteur Python courant
    subprocess.run([sys.executable, "script.py"]) Lance un script Python portablement

  EXEMPLES     :
    import sys, subprocess
    # Lancer un script Python de manière portable
    subprocess.run([sys.executable, "mon_script.py", "--arg", "val"])

    # Commandes différentes selon l'OS
    import platform
    if platform.system() == "Windows":
        subprocess.run(["dir"], shell=True)
    else:
        subprocess.run(["ls", "-la"])


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Fonctions utilitaires avancées  —  shlex / os / signal                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Modules complémentaires utiles avec subprocess.
  POURQUOI     : Construire des commandes robustes, gérer les processus système.

  SHLEX :
    import shlex
    shlex.split("ls -la /tmp")                  → ["ls", "-la", "/tmp"]
    shlex.split("cat 'mon fichier.txt'")        → ["cat", "mon fichier.txt"]
    shlex.quote("valeur avec espaces")          → "'valeur avec espaces'"
    shlex.join(["ls", "-la", "/tmp"])           → "ls -la /tmp"  (Python 3.8+)

  OS / OS.PATH :
    os.getpid()                                  PID du processus Python courant
    os.getppid()                                 PID du processus parent
    os.kill(pid, signal.SIGTERM)                 Envoie un signal à un PID quelconque
    os.waitpid(pid, 0)                           Attend un PID (bas niveau)
    os.system("cmd")                             Lance et retourne le code retour (simple)
    os.popen("cmd")                              Lance et retourne un flux (legacy)

  PATHLIB :
    from pathlib import Path
    subprocess.run([str(Path("/usr/bin/ls"))])   Utiliser Path avec subprocess
    subprocess.run(["ls"], cwd=Path("/tmp"))     cwd accepte un Path (Python 3.6+)

  EXEMPLES     :
    import shlex
    commande = 'grep -r "mot clé" /chemin/avec espaces'
    args = shlex.split(commande)
    subprocess.run(args)


========================================================================================
  RÉCAPITULATIF DES CAS D'USAGE SUBPROCESS
========================================================================================

  CAS D'USAGE                              SOLUTION RECOMMANDÉE
  ─────────────────────────────────────────────────────────────────────────────────
  Lancer une commande simple               subprocess.run(["cmd"])
  Récupérer la sortie                      subprocess.run([...], capture_output=True, text=True)
  Lancer et ignorer la sortie              subprocess.run([...], stdout=DEVNULL, stderr=DEVNULL)
  Lancer et vérifier le succès             subprocess.run([...], check=True)
  Envoyer des données sur stdin            subprocess.run([...], input="données\n", text=True)
  Pipe entre deux commandes                Popen p1 → p2 via stdout/stdin
  Pipe shell simple                        subprocess.run("cmd1 | cmd2", shell=True, ...)
  Lecture ligne à ligne (streaming)        Popen([...], stdout=PIPE, text=True, bufsize=1)
  Lancer sans bloquer                      Popen([...])  puis p.poll() / p.wait()
  Délai d'expiration                       subprocess.run([...], timeout=N)
  Processus en arrière-plan                Popen([...], start_new_session=True)
  Modifier l'environnement                 subprocess.run([...], env={**os.environ, "K":"V"})
  Changer le répertoire de travail         subprocess.run([...], cwd="/chemin")
  Récupérer code retour                    r = subprocess.run([...]); r.returncode
  Tuer un processus                        p.terminate() puis p.kill() si nécessaire
  Communication bidirectionnelle           Popen([...], stdin=PIPE, stdout=PIPE) + communicate()
  Lancer un script Python                  subprocess.run([sys.executable, "script.py"])
  Concurrence / async                      asyncio.create_subprocess_exec(...)
  Construire une commande depuis str       shlex.split("cmd arg1 arg2")
  Sécuriser un argument shell              shlex.quote(valeur)

  ── RÉCAPITULATIF : run() vs Popen() ─────────────────────────────────────────────
  BESOIN                                    UTILISER
  ─────────────────────────────────────────────────────────────────────────────────
  Commande simple, résultat final          subprocess.run()     ← toujours préférer
  Streaming ligne à ligne                  Popen()
  Interaction dynamique stdin/stdout       Popen()
  Pipe manuel entre processus              Popen()
  Vérification périodique (poll)           Popen()
  PID du processus fils                    Popen()
  Envoi de signaux                         Popen()

========================================================================================
```
