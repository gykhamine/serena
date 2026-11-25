```text
========================================================================================
  BIBLE SYS — RÉFÉRENCE EXHAUSTIVE DU MODULE
  LÉGENDE : [sys] = module sys | [attr] = attribut | [fn] = fonction
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [attr]  Arguments de ligne de commande  —  sys.argv                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Liste des arguments passés au script Python à son lancement.
  POURQUOI     : Récupérer les paramètres CLI sans bibliothèque tierce.
  CONTEXTE     : Scripts, outils en ligne de commande, mini-CLI.

  ATTRIBUTS :
    sys.argv                                     Liste complète des arguments (strings)
    sys.argv[0]                                  Nom / chemin du script lui-même
    sys.argv[1]                                  Premier argument utilisateur
    sys.argv[1:]                                 Tous les arguments sans le nom du script
    len(sys.argv)                                Nombre total d'arguments (script inclus)

  EXEMPLES     :
    # Lancement : python script.py fichier.txt --verbose
    import sys
    script = sys.argv[0]          # "script.py"
    args   = sys.argv[1:]         # ["fichier.txt", "--verbose"]

    if len(sys.argv) < 2:
        print("Usage : script.py <fichier>")
        sys.exit(1)

    fichier = sys.argv[1]


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fn]   Quitter le programme  —  sys.exit()                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Arrête l'interpréteur Python en levant SystemExit.
  POURQUOI     : Sortie contrôlée avec code retour, gestion des erreurs fatales.
  CONTEXTE     : Scripts CLI, conditions d'erreur, fins de programme.

  FONCTIONS PRINCIPALES :
    sys.exit()                                   Quitte avec code 0 (succès)
    sys.exit(0)                                  Quitte avec code 0 (succès explicite)
    sys.exit(1)                                  Quitte avec code 1 (erreur générique)
    sys.exit(N)                                  Quitte avec code N (0-255 conventionnel)
    sys.exit("message d'erreur")                 Affiche le message sur stderr, code 1
    sys.exit(None)                               Équivalent de sys.exit(0)
    raise SystemExit(1)                          Équivalent direct (peut être intercepté)

  INTERCEPTER SystemExit :
    try:
        sys.exit(1)
    except SystemExit as e:
        print(f"Exit intercepté : code {e.code}")
        # Ne pas re-lever = programme continue

  EXEMPLES     :
    if not os.path.exists(fichier):
        sys.exit(f"Erreur : fichier '{fichier}' introuvable")

    try:
        resultat = traitement()
    except Exception as e:
        print(f"Erreur fatale : {e}", file=sys.stderr)
        sys.exit(1)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [attr]  Flux standard  —  sys.stdin / sys.stdout / sys.stderr                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Objets fichiers représentant les entrées/sorties standard.
  POURQUOI     : Lire depuis stdin, écrire sur stdout/stderr, rediriger les flux.
  CONTEXTE     : Pipes, outils CLI, journalisation, tests.

  ATTRIBUTS :
    sys.stdin                                    Entrée standard (lecture)
    sys.stdout                                   Sortie standard (écriture)
    sys.stderr                                   Sortie d'erreur (écriture)
    sys.stdin.fileno()                           Descripteur de fichier (0)
    sys.stdout.fileno()                          Descripteur de fichier (1)
    sys.stderr.fileno()                          Descripteur de fichier (2)
    sys.__stdin__                                Référence originale de stdin (avant redirect.)
    sys.__stdout__                               Référence originale de stdout
    sys.__stderr__                               Référence originale de stderr

  LECTURE DEPUIS STDIN :
    sys.stdin.read()                             Lit tout stdin (jusqu'à EOF)
    sys.stdin.readline()                         Lit une ligne
    sys.stdin.readlines()                        Lit toutes les lignes en liste
    for line in sys.stdin:                       Itère ligne à ligne
    sys.stdin.encoding                           Encodage du flux (ex: "utf-8")

  ÉCRITURE :
    sys.stdout.write("texte\n")                  Écrit sans print (pas de retour auto)
    sys.stdout.flush()                           Force le vidage du buffer
    sys.stderr.write("erreur\n")                 Écrit sur stderr
    print("msg", file=sys.stderr)               Écriture stderr via print

  REDIRECTION DES FLUX :
    import io
    sys.stdout = io.StringIO()                   Capture stdout dans une string
    contenu = sys.stdout.getvalue()
    sys.stdout = sys.__stdout__                  Restaure stdout original

    # Rediriger stdout vers un fichier
    with open("log.txt", "w") as f:
        sys.stdout = f
        print("ceci va dans le fichier")
        sys.stdout = sys.__stdout__

  EXEMPLES     :
    # Lire depuis un pipe
    for ligne in sys.stdin:
        print(ligne.upper(), end="")

    # Écrire une erreur et quitter
    print("Erreur critique", file=sys.stderr)
    sys.exit(1)

    # Capturer print() dans une variable
    import io
    ancien = sys.stdout
    sys.stdout = tampon = io.StringIO()
    print("capturé")
    sys.stdout = ancien
    texte = tampon.getvalue()   # "capturé\n"


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [attr]  Informations sur l'interpréteur  —  version / platform / executable      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Métadonnées sur l'interpréteur Python en cours d'exécution.
  POURQUOI     : Compatibilité, débogage, portabilité, garde-fous de version.
  CONTEXTE     : Scripts multi-versions, CI/CD, documentation automatique.

  ATTRIBUTS :
    sys.version                                  Version complète (str)  ex: "3.11.2 ..."
    sys.version_info                             Tuple nommé (major, minor, micro, ...)
    sys.version_info.major                       Numéro majeur (ex: 3)
    sys.version_info.minor                       Numéro mineur (ex: 11)
    sys.version_info.micro                       Numéro micro  (ex: 2)
    sys.version_info >= (3, 8)                   Comparaison de version
    sys.hexversion                               Version en entier hexadécimal
    sys.executable                               Chemin absolu de l'interpréteur Python
    sys.implementation                           Infos sur l'implémentation (CPython, PyPy…)
    sys.implementation.name                      Nom : "cpython", "pypy", "jython"…
    sys.implementation.version                  Version de l'implémentation
    sys.platform                                 Plateforme : "linux", "darwin", "win32"
    sys.byteorder                                Ordre des octets : "little" ou "big"
    sys.maxsize                                  Entier max natif (2^63-1 sur 64 bits)
    sys.maxunicode                               Point de code Unicode max (1114111)
    sys.float_info                               Infos sur les flottants (min, max, epsilon…)
    sys.int_info                                 Infos sur les entiers
    sys.hash_info                                Infos sur l'algorithme de hash
    sys.thread_info                              Infos sur l'implémentation des threads
    sys.api_version                              Version de l'API C de Python
    sys.copyright                               Texte de copyright Python
    sys.builtin_module_names                     Tuple des modules compilés en dur
    sys.stdlib_module_names                      Ensemble des noms de modules stdlib (3.10+)

  EXEMPLES     :
    if sys.version_info < (3, 8):
        raise RuntimeError("Python 3.8+ requis")

    if sys.platform == "win32":
        chemin_config = Path(os.environ["APPDATA"]) / "monapp"
    else:
        chemin_config = Path.home() / ".config" / "monapp"

    print(f"Python {sys.version_info.major}.{sys.version_info.minor}")
    print(f"Exécutable : {sys.executable}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [attr]  Chemin de recherche des modules  —  sys.path                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Liste des répertoires dans lesquels Python cherche les modules.
  POURQUOI     : Ajouter des chemins d'import, structurer des projets non-packagés.
  CONTEXTE     : Scripts locaux, développement, imports relatifs, monorepos.

  ATTRIBUTS :
    sys.path                                     Liste ordonnée des répertoires d'import
    sys.path[0]                                  Répertoire du script ou "" (interactif)
    sys.path.append("/chemin/vers/module")       Ajoute en fin de liste
    sys.path.insert(0, "/chemin/prioritaire")    Ajoute en début (priorité max)
    sys.path.remove("/chemin")                   Supprime un chemin
    sys.path_hooks                               Hooks personnalisés pour sys.path
    sys.path_importer_cache                      Cache des importeurs par répertoire
    sys.meta_path                                Liste des méta-importeurs

  EXEMPLES     :
    import sys, os
    # Ajouter le répertoire parent au path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    # Ajouter un répertoire de manière idempotente
    chemin = "/opt/mes_modules"
    if chemin not in sys.path:
        sys.path.insert(0, chemin)

    # Afficher le path complet
    for p in sys.path:
        print(p)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [attr]  Modules importés  —  sys.modules                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Dictionnaire de tous les modules actuellement importés.
  POURQUOI     : Inspecter les imports, forcer le rechargement, mock en tests.
  CONTEXTE     : Débogage, tests unitaires, plugins, import dynamique.

  ATTRIBUTS :
    sys.modules                                  Dict {nom: module} de tous les imports
    sys.modules["os"]                            Accès au module os déjà importé
    sys.modules.get("numpy")                     None si numpy non importé
    "pandas" in sys.modules                      Teste si pandas est importé
    del sys.modules["module"]                    Force le rechargement au prochain import
    sys.modules["faux"] = objet                  Injecte un faux module (mock)

  EXEMPLES     :
    # Tester si un module est disponible sans l'importer
    if "numpy" not in sys.modules:
        try:
            import numpy
        except ImportError:
            print("numpy non disponible")

    # Forcer le rechargement d'un module
    del sys.modules["mon_module"]
    import mon_module   # rechargé depuis le disque

    # Mock d'un module en test
    import sys, types
    faux_module = types.ModuleType("mon_module")
    faux_module.ma_fonction = lambda: 42
    sys.modules["mon_module"] = faux_module


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fn]   Taille mémoire des objets  —  sys.getsizeof()                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Retourne la taille en octets d'un objet Python.
  POURQUOI     : Profiling mémoire, optimisation, détection de fuites.
  CONTEXTE     : Optimisation de structures de données, analyse de consommation RAM.

  FONCTIONS PRINCIPALES :
    sys.getsizeof(objet)                         Taille en octets (objet seul, sans contenu)
    sys.getsizeof(objet, défaut)                 Retourne défaut si TypeError (sans exception)
    sys.getsizeof([])                            28 octets (liste vide)
    sys.getsizeof([1, 2, 3])                     88 octets (liste de 3 éléments)
    sys.getsizeof("")                            49 octets (chaîne vide)
    sys.getsizeof("abc")                         52 octets

  ATTENTION    :
    getsizeof ne compte PAS récursivement le contenu des conteneurs.
    Pour une mesure récursive, utiliser une fonction récursive ou la lib pympler.

  EXEMPLES     :
    import sys
    print(sys.getsizeof([]))          # 56
    print(sys.getsizeof({}))          # 64
    print(sys.getsizeof(set()))       # 216

    # Mesure récursive approximative
    def taille_totale(obj, vu=None):
        if vu is None: vu = set()
        obj_id = id(obj)
        if obj_id in vu: return 0
        vu.add(obj_id)
        taille = sys.getsizeof(obj)
        if isinstance(obj, dict):
            taille += sum(taille_totale(k, vu) + taille_totale(v, vu)
                          for k, v in obj.items())
        elif hasattr(obj, '__iter__') and not isinstance(obj, (str, bytes)):
            taille += sum(taille_totale(i, vu) for i in obj)
        return taille


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fn]   Introspection de la pile d'appels  —  sys._getframe() / sys.exc_info()    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accéder aux frames d'exécution et aux informations d'exception.
  POURQUOI     : Débogage avancé, logging contextuel, frameworks, traceback.
  CONTEXTE     : Bibliothèques, outils de test, loggers personnalisés.

  FONCTIONS PRINCIPALES :
    sys.exc_info()                               Retourne (type, valeur, traceback) de l'exception courante
    sys.exc_info()[0]                            Type de l'exception (classe)
    sys.exc_info()[1]                            Instance de l'exception
    sys.exc_info()[2]                            Objet traceback
    sys.last_type                                Type de la dernière exception non gérée
    sys.last_value                               Valeur de la dernière exception non gérée
    sys.last_traceback                           Traceback de la dernière exception

    sys._getframe()                              Frame courante (usage interne, non public)
    sys._getframe(0)                             Frame courante
    sys._getframe(1)                             Frame appelante
    sys._getframe(N)                             N niveaux au-dessus

  FRAME ATTRIBUTES :
    f = sys._getframe(0)
    f.f_code.co_filename                         Fichier source
    f.f_code.co_name                             Nom de la fonction
    f.f_lineno                                   Numéro de ligne courant
    f.f_locals                                   Variables locales (dict)
    f.f_globals                                  Variables globales (dict)
    f.f_back                                     Frame parente

  EXEMPLES     :
    import sys, traceback

    try:
        1 / 0
    except ZeroDivisionError:
        typ, val, tb = sys.exc_info()
        print(f"Exception : {typ.__name__}: {val}")
        traceback.print_tb(tb)

    # Nom de la fonction appelante dans un logger
    def nom_appelant():
        return sys._getframe(1).f_code.co_name

    def ma_fonction():
        print(nom_appelant())   # "ma_fonction"


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fn]   Hooks et callbacks système  —  sys.settrace / sys.setprofile / hooks       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Installer des callbacks exécutés à chaque événement Python.
  POURQUOI     : Profiling, débogage, couverture de code, monitoring.
  CONTEXTE     : Débogueurs (pdb), profilers (cProfile), coverage.py.

  FONCTIONS PRINCIPALES :
    sys.settrace(fonction)                       Installe un traceur (appelé à chaque ligne/appel)
    sys.settrace(None)                           Désactive le traceur
    sys.gettrace()                               Retourne le traceur courant
    sys.setprofile(fonction)                     Installe un profileur (appels/retours)
    sys.setprofile(None)                         Désactive le profileur
    sys.getprofile()                             Retourne le profileur courant
    sys.monitoring                               API de monitoring moderne (Python 3.12+)
    sys.addaudithook(hook)                       Ajoute un hook d'audit (irréversible, 3.8+)

  CALLBACK SETTRACE :
    # La fonction reçoit (frame, event, arg)
    # event : "call", "line", "return", "exception"
    def traceur(frame, event, arg):
        if event == "call":
            print(f"Appel : {frame.f_code.co_name}")
        return traceur   # Doit retourner lui-même pour continuer le traçage

    sys.settrace(traceur)
    ma_fonction()
    sys.settrace(None)

  EXEMPLES     :
    # Compter les appels de fonctions
    compteur = {}
    def profileur(frame, event, arg):
        if event == "call":
            nom = frame.f_code.co_name
            compteur[nom] = compteur.get(nom, 0) + 1
    sys.setprofile(profileur)
    # ... code à profiler ...
    sys.setprofile(None)
    print(compteur)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fn]   Gestion des exceptions non gérées  —  sys.excepthook                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Callback appelé pour toute exception non interceptée.
  POURQUOI     : Logger les crashes, afficher des messages d'erreur personnalisés.
  CONTEXTE     : Applications, CLI, systèmes de log centralisé.

  FONCTIONS PRINCIPALES :
    sys.excepthook                               Fonction appelée sur exception non gérée
    sys.excepthook(type, valeur, traceback)      Signature attendue
    sys.__excepthook__                           Handler original (avant remplacement)
    sys.unraisablehook                           Hook pour exceptions "non levables" (3.8+)
    sys.threading.excepthook                     Hook pour exceptions dans les threads (3.8+)

  EXEMPLES     :
    import sys, logging, traceback

    def mon_excepthook(typ, val, tb):
        logging.error("Exception non gérée", exc_info=(typ, val, tb))
        # Affiche aussi le traceback standard
        sys.__excepthook__(typ, val, tb)

    sys.excepthook = mon_excepthook

    # Restaurer l'original
    sys.excepthook = sys.__excepthook__


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fn]   Limites et configuration de l'interpréteur  —  setrecursionlimit / flags  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lire et modifier les paramètres internes de l'interpréteur.
  POURQUOI     : Ajuster la récursion, vérifier les options de démarrage.
  CONTEXTE     : Algorithmes récursifs profonds, introspection, optimisation.

  FONCTIONS PRINCIPALES :
    sys.getrecursionlimit()                      Limite de récursion courante (défaut 1000)
    sys.setrecursionlimit(N)                     Modifie la limite de récursion
    sys.getrecursionlimit()                      Retourne la limite courante
    sys.getswitchinterval()                      Intervalle de commutation de threads (s)
    sys.setswitchinterval(0.005)                 Modifie l'intervalle (défaut 5ms)
    sys.getdefaultencoding()                     Encodage par défaut ("utf-8")
    sys.getfilesystemencoding()                  Encodage du système de fichiers
    sys.getfilesystemencodeerrors()              Gestion des erreurs FS ("surrogateescape")
    sys.flags                                    Drapeaux de démarrage (namedtuple)
    sys.flags.optimize                           Niveau d'optimisation (-O, -OO)
    sys.flags.debug                              Mode debug (-d)
    sys.flags.verbose                            Mode verbeux (-v)
    sys.flags.interactive                        Mode interactif (-i)
    sys.flags.isolated                           Mode isolé (-I)
    sys.flags.utf8_mode                          Mode UTF-8 forcé (-X utf8)
    sys.flags.inspect                            Inspecter après run (-i)
    sys.dont_write_bytecode                      True si -B (pas de .pyc)
    sys.warnoptions                              Liste des options -W
    sys.pycache_prefix                           Préfixe pour __pycache__ (3.8+)

  EXEMPLES     :
    sys.setrecursionlimit(10000)   # Pour algorithmes récursifs profonds

    def fibonacci(n):
        if n <= 1: return n
        return fibonacci(n-1) + fibonacci(n-2)

    # Vérifier le mode d'exécution
    if sys.flags.optimize:
        print("Mode optimisé, assertions désactivées")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [attr]  Informations sur le garbage collector  —  sys.getrefcount()              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accéder au compteur de références des objets Python.
  POURQUOI     : Débogage de fuites mémoire, compréhension du GC.
  CONTEXTE     : Profiling avancé, développement de bibliothèques C.

  FONCTIONS PRINCIPALES :
    sys.getrefcount(objet)                       Nombre de références à l'objet (+1 pour l'appel)
    sys.gettotalrefcount()                       Total des références (debug build uniquement)
    sys.getobjects(N)                            Retourne N objets alloués (debug build)
    sys.intern(chaîne)                           Interne une chaîne (optimise les comparaisons)

  EXEMPLES     :
    a = []
    print(sys.getrefcount(a))    # 2 (a + l'argument de getrefcount)
    b = a
    print(sys.getrefcount(a))    # 3 (a, b, argument)

    # Internalisation de chaînes pour optimiser les dictionnaires
    cle = sys.intern("ma_cle_frequente")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [attr]  Chemins et préfixes d'installation  —  sys.prefix / sys.exec_prefix      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Répertoires d'installation de Python et des bibliothèques.
  POURQUOI     : Localiser les ressources, détecter les environnements virtuels.
  CONTEXTE     : Packaging, virtualenv, déploiement, chemins dynamiques.

  ATTRIBUTS :
    sys.prefix                                   Préfixe d'installation Python (/usr, .venv…)
    sys.exec_prefix                              Préfixe des libs spécifiques à la plateforme
    sys.base_prefix                              Préfixe de base (avant virtualenv, 3.3+)
    sys.base_exec_prefix                         Base exec_prefix (avant virtualenv, 3.3+)
    sys.platlibdir                               Nom du répertoire lib plateforme (3.9+)

  DÉTECTER UN ENVIRONNEMENT VIRTUEL :
    dans_venv = sys.prefix != sys.base_prefix

  EXEMPLES     :
    from pathlib import Path
    # Chemin vers site-packages
    site_packages = Path(sys.prefix) / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"

    # Détection de virtualenv
    if sys.prefix != sys.base_prefix:
        print(f"Environnement virtuel actif : {sys.prefix}")
    else:
        print("Python système")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [attr]  Mode interactif et REPL  —  sys.ps1 / sys.ps2 / sys.displayhook          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Personnaliser le comportement de la console interactive Python.
  POURQUOI     : Personnaliser le REPL, modifier l'affichage des résultats.
  CONTEXTE     : Sessions interactives, notebooks, shells personnalisés.

  ATTRIBUTS :
    sys.ps1                                      Prompt principal  (défaut ">>> ")
    sys.ps2                                      Prompt secondaire (défaut "... ")
    sys.displayhook                              Fonction appelée pour afficher les résultats
    sys.displayhook(valeur)                      Affiche valeur et la stocke dans _
    sys.__displayhook__                          displayhook original
    sys.interactive                              True si mode interactif

  EXEMPLES     :
    import sys
    sys.ps1 = "Python> "
    sys.ps2 = "   ... "

    # Affichage personnalisé dans le REPL
    def mon_displayhook(valeur):
        if valeur is not None:
            print(f"→ {repr(valeur)}")
            builtins._ = valeur
    sys.displayhook = mon_displayhook


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fn]   Audit et sécurité  —  sys.addaudithook()                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Enregistrer un hook appelé sur des événements d'audit Python.
  POURQUOI     : Surveillance, sécurité, logging des opérations sensibles.
  CONTEXTE     : Applications sécurisées, sandboxing, forensics.
  NOTE         : Un hook ajouté ne peut PAS être retiré.

  FONCTIONS PRINCIPALES :
    sys.addaudithook(hook)                       Ajoute un hook d'audit (irréversible)
    sys.audit(event, *args)                      Déclenche manuellement un événement

  ÉVÉNEMENTS COURANTS :
    "import"                                     Import d'un module
    "open"                                       Ouverture d'un fichier
    "os.system"                                  Appel os.system()
    "subprocess.Popen"                           Lancement d'un sous-processus
    "socket.connect"                             Connexion réseau
    "compile"                                    Compilation de code
    "exec"                                       Exécution via exec()

  EXEMPLES     :
    def mon_hook(event, args):
        if event == "open":
            print(f"Ouverture de fichier : {args[0]}")
        elif event == "subprocess.Popen":
            print(f"Sous-processus lancé : {args[0]}")

    sys.addaudithook(mon_hook)


========================================================================================
  RÉCAPITULATIF DES ATTRIBUTS ET FONCTIONS SYS
========================================================================================

  CATÉGORIE              ATTRIBUT / FONCTION              USAGE
  ─────────────────────────────────────────────────────────────────────────────────
  Arguments CLI          sys.argv                         Liste des args du script
  Quitter                sys.exit(code)                   Arrêt avec code retour
  Flux E/S               sys.stdin / stdout / stderr      Lire/écrire les flux standard
  Version Python         sys.version_info                 Tuple (major, minor, micro…)
  Plateforme             sys.platform                     "linux" / "darwin" / "win32"
  Exécutable             sys.executable                   Chemin de l'interpréteur
  Chemin d'import        sys.path                         Liste des répertoires de recherche
  Modules importés       sys.modules                      Dict des modules chargés
  Taille mémoire         sys.getsizeof(obj)               Taille en octets d'un objet
  Récursion              sys.setrecursionlimit(N)         Limite de récursion
  Compteur de refs       sys.getrefcount(obj)             Nombre de références à un objet
  Encodage               sys.getdefaultencoding()         Encodage par défaut
  Encodage FS            sys.getfilesystemencoding()      Encodage système de fichiers
  Pile d'appels          sys._getframe(N)                 Frame N niveaux au-dessus
  Exception courante     sys.exc_info()                   (type, val, traceback)
  Hook crash             sys.excepthook                   Callback sur exception non gérée
  Traceur                sys.settrace(fn)                 Hook sur chaque ligne/appel
  Profileur              sys.setprofile(fn)               Hook sur appels/retours
  Audit                  sys.addaudithook(fn)             Surveillance des opérations
  Drapeaux               sys.flags                        Options de démarrage Python
  Virtualenv             sys.prefix / sys.base_prefix     Détecter un environnement virtuel
  Ordre octets           sys.byteorder                    "little" ou "big"
  Entier max             sys.maxsize                      2^63-1 sur 64 bits
  Bytecode               sys.dont_write_bytecode          True si -B
  Prompt REPL            sys.ps1 / sys.ps2                Personnaliser >>> et ...

========================================================================================
```
