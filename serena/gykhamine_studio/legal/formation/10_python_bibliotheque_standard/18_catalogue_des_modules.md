```text

================================================================================
         DOCUMENTATION DES MODULES PYTHON — REGROUPÉS PAR DOMAINE
================================================================================
  Total : ~570 modules  |  21 domaines fonctionnels  |  Mars 2026
================================================================================


TABLE DES MATIÈRES
------------------
  01. Science des Données & Calcul Numérique
  02. Intelligence Artificielle & Machine Learning
  03. Jupyter & Notebooks Interactifs
  04. Web & Réseau
  05. Sécurité & Cryptographie
  06. Base de Données & ORM
  07. Audio, Vidéo & Multimédia
  08. Traitement d'Images & Vision
  09. Interface Graphique (GUI)
  10. Sérialisation & Formats de Données
  11. Asynchrone & Concurrence
  12. Outils de Développement & Debug
  13. Système & OS
  14. Protocoles & Communication Réseau
  15. Texte, NLP & Encodage
  16. Embarqué & Électronique
  17. Téléphonie & SMS
  18. Compression & Archivage
  19. Accessibilité & Systèmes Spéciaux
  20. Cloud & Stockage Distribué
  21. Utilitaires Généraux


================================================================================
  DOMAINE 01 — SCIENCE DES DONNÉES & CALCUL NUMÉRIQUE
================================================================================

  DESCRIPTION
  -----------
  Modules dédiés au traitement mathématique, statistique et à la manipulation
  de données structurées. Ils couvrent les calculs scientifiques, la création
  de graphiques, et la gestion de données tabulaires ou multidimensionnelles.

  QUAND LES UTILISER
  ------------------
  - Analyse statistique ou exploration de données
  - Visualisation de graphiques et courbes
  - Manipulation de tableaux, séries temporelles ou matrices
  - Lecture/écriture de fichiers Excel ou formats de données scientifiques

  MODULES (38)
  ------------
  array           - Tableaux typés efficaces (entiers, flottants)
  bisect          - Recherche binaire et insertion triée dans des listes
  blosc2          - Compression ultra-rapide pour tableaux numériques
  bottleneck      - Fonctions NumPy accélérées (nan, rolling, etc.)
  cmath           - Mathématiques pour nombres complexes
  contourpy       - Calcul de contours pour Matplotlib
  cycler          - Itération cyclique sur des propriétés (couleurs, styles)
  decimal         - Arithmétique décimale haute précision
  fractions       - Fractions exactes (numérateur / dénominateur)
  h5py            - Lecture/écriture de fichiers HDF5
  heapq           - File de priorité (tas binaire)
  joblib          - Parallélisation et mise en cache de calculs lourds
  kiwisolver      - Solveur de contraintes (utilisé par Matplotlib)
  math            - Fonctions mathématiques de base (sqrt, log, pi...)
  matplotlib      - Bibliothèque principale de visualisation 2D
  matplotlib_inline - Affichage inline des graphiques dans Jupyter
  ml_dtypes       - Types de données pour le ML (bfloat16, float8...)
  ndindex         - Indexation N-dimensionnelle
  numexpr         - Évaluation rapide d'expressions sur tableaux NumPy
  numbers         - Classes abstraites pour les types numériques
  numpy           - Tableaux N-dim, algèbre linéaire, FFT
  pandas          - DataFrames, séries temporelles, analyse tabulaire
  patsy           - Formules statistiques (style R)
  pyarrow         - Format columnar Apache Arrow, interopérabilité Parquet
  pylab           - Interface combinée NumPy + Matplotlib
  random          - Génération de nombres aléatoires
  scipy           - Algorithmes scientifiques (intégration, optimisation, signal)
  seaborn         - Visualisation statistique basée sur Matplotlib
  sklearn         - Machine learning classique (scikit-learn)
  statistics      - Statistiques descriptives (moyenne, médiane, écart-type)
  statsmodels     - Modèles statistiques et tests d'hypothèses
  struct          - Encodage/décodage de données binaires structurées
  tables          - Stockage de données tabulaires (format HDF5 via PyTables)
  threadpoolctl   - Contrôle du nombre de threads dans les bibliothèques BLAS
  xarray          - Tableaux N-dim étiquetés (extension de NumPy/Pandas)
  xlrd            - Lecture de fichiers Excel (.xls)
  xlsxwriter      - Écriture de fichiers Excel (.xlsx) avec mise en forme


================================================================================
  DOMAINE 02 — INTELLIGENCE ARTIFICIELLE & MACHINE LEARNING
================================================================================

  DESCRIPTION
  -----------
  Bibliothèques pour la construction, l'entraînement et le déploiement de
  modèles d'apprentissage profond et de ML avancé.

  QUAND LES UTILISER
  ------------------
  - Construire des réseaux de neurones (CNN, RNN, Transformer...)
  - Entraîner et sauvegarder des modèles deep learning
  - Optimiser les graphes de calcul TensorFlow/Keras

  MODULES (4)
  -----------
  keras       - API haut niveau pour réseaux de neurones (backend TF/JAX)
  ml_dtypes   - Types numériques spécialisés ML (bfloat16, float8, int4)
  namex       - Gestion des espaces de noms publics de packages Keras/TF
  optree      - Manipulation de structures pytree (arbres de tenseurs)


================================================================================
  DOMAINE 03 — JUPYTER & NOTEBOOKS INTERACTIFS
================================================================================

  DESCRIPTION
  -----------
  Écosystème complet pour les environnements de calcul interactif. Ces modules
  permettent de créer, exécuter, convertir et partager des notebooks Jupyter,
  aussi bien en local qu'en environnement serveur.

  QUAND LES UTILISER
  ------------------
  - Développement exploratoire et data science interactive
  - Création de rapports reproductibles avec code + résultats
  - Déploiement d'un serveur JupyterLab ou Notebook

  MODULES (25)
  ------------
  IPython                - Shell Python interactif amélioré
  comm                   - Communication entre noyau et frontend Jupyter
  ipykernel              - Noyau Python pour Jupyter
  ipykernel_launcher     - Point d'entrée du lancement du noyau
  ipython_pygments_lexers - Colorisation syntaxique IPython
  ipywidgets             - Widgets interactifs dans les notebooks
  jupyter                - Méta-paquet Jupyter
  jupyter_client         - Client pour communication avec les noyaux
  jupyter_console        - Console Jupyter en ligne de commande
  jupyter_core           - Base commune à tous les composants Jupyter
  jupyter_events         - Système d'événements pour Jupyter Server
  jupyter_lsp            - Support Language Server Protocol dans JupyterLab
  jupyter_server         - Serveur backend de JupyterLab
  jupyter_server_terminals - Terminaux dans Jupyter Server
  jupyterlab             - Interface web avancée pour Jupyter
  jupyterlab_pygments    - Thèmes de colorisation pour JupyterLab
  jupyterlab_server      - Serveur dédié JupyterLab
  jupyterlab_widgets     - Widgets ipywidgets dans JupyterLab
  nbclient               - Exécution de notebooks programmatiquement
  nbconvert              - Conversion de notebooks (PDF, HTML, script...)
  nbformat               - Format de fichier .ipynb (lecture/écriture)
  notebook               - Interface classique Jupyter Notebook
  notebook_shim          - Compatibilité entre Notebook et JupyterLab
  traitlets              - Système de configuration et observateurs (traits)
  widgetsnbextension     - Extension widgets pour Notebook classique


================================================================================
  DOMAINE 04 — WEB & RÉSEAU
================================================================================

  DESCRIPTION
  -----------
  Frameworks web, clients HTTP, parseurs HTML et outils de scraping. Ces
  modules couvrent le développement backend, la consommation d'API REST,
  l'automatisation de navigateurs et le crawling de sites web.

  QUAND LES UTILISER
  ------------------
  - Créer une application web (Flask, Django)
  - Faire des requêtes HTTP vers des API
  - Scraper des sites web (Scrapy, Selenium, BeautifulSoup)
  - Gérer l'authentification OAuth

  MODULES (62)
  ------------
  aiohttp           - Client/serveur HTTP asynchrone
  aiodns            - Résolution DNS asynchrone
  aiohappyeyeballs  - Connexion TCP optimisée (RFC 6555)
  aiosignal         - Signaux asynchrones pour aiohttp
  anyio             - Abstraction async (asyncio / trio)
  asgiref           - Interface ASGI (Django)
  cachetools        - Décorateurs et caches (LRU, TTL...)
  certifi           - Certificats CA racines Mozilla
  charset_normalizer - Détection d'encodage (alternative à chardet)
  click             - CLI élégante par décorateurs
  cssselect         - Sélecteurs CSS vers XPath
  defusedxml        - Parseur XML sécurisé (protection XXE)
  django            - Framework web complet (ORM, admin, auth...)
  dns               - Résolution et manipulation DNS
  flask             - Micro-framework web léger
  frozenlist        - Liste immuable compatible aiohttp
  fqdn              - Validation de noms de domaine pleinement qualifiés
  gunicorn          - Serveur WSGI production pour Flask/Django
  h11               - Implémentation HTTP/1.1 bas niveau
  html              - Échappement HTML (escape/unescape)
  html5lib          - Parseur HTML5 conforme aux specs
  http              - Primitives HTTP (codes, cookies, client)
  httpcore          - Transport HTTP bas niveau (used by httpx)
  httpx             - Client HTTP moderne avec support async
  hyperlink         - Manipulation d'URLs strictement conformes
  idna              - Encodage de noms de domaine internationalisés
  itsdangerous      - Signatures cryptographiques de données (Flask)
  jinja2            - Moteur de templates (Flask, Ansible...)
  lxml              - Parseur XML/HTML rapide
  markupsafe        - Échappement sécurisé pour Jinja2
  multidict         - Dictionnaires à clés multiples (aiohttp)
  nturl2path        - Conversion URL/chemin Windows
  oauthlib          - Implémentation OAuth 1 & 2
  parsel            - Extraction de données HTML/XML (XPath, CSS)
  requests          - Client HTTP simple et populaire
  requests_file     - Adapter file:// pour requests
  requests_oauthlib - OAuth pour requests
  responses         - Mock de requêtes requests pour tests
  scrapy            - Framework de scraping web complet
  selenium          - Automatisation de navigateur web
  service_identity  - Vérification d'identité TLS pour Twisted
  six               - Compatibilité Python 2/3
  socks             - Support proxy SOCKS4/5
  sockshandler      - Handler SOCKS pour urllib
  soupsieve         - Sélecteurs CSS pour BeautifulSoup
  tldextract        - Extraction TLD, domaine, sous-domaine depuis une URL
  tornado           - Framework web asynchrone
  twisted           - Framework réseau événementiel
  urllib            - Gestion d'URLs (parse, request, error)
  urllib3           - Client HTTP robuste (pooling, retry, SSL)
  w3lib             - Utilitaires web (URLs, HTML, encodages)
  webbrowser        - Ouverture d'URLs dans le navigateur système
  webencodings      - Encodages selon la spec HTML5
  werkzeug          - Boîte à outils WSGI (base de Flask)
  wsproto           - Implémentation WebSocket bas niveau
  yarl              - URLs mutables pour aiohttp
  itemadapter       - Interface uniforme pour items Scrapy
  itemloaders       - Chargement et nettoyage d'items Scrapy


================================================================================
  DOMAINE 05 — SÉCURITÉ & CRYPTOGRAPHIE
================================================================================

  DESCRIPTION
  -----------
  Outils de chiffrement, hachage, gestion de certificats, authentification
  et contrôle d'accès. Couvre aussi SELinux pour la sécurité système Linux.

  QUAND LES UTILISER
  ------------------
  - Chiffrer/déchiffrer des données (AES, RSA...)
  - Hacher des mots de passe (argon2, hashlib)
  - Gérer des certificats TLS/SSL
  - Configurer les politiques SELinux

  MODULES (18)
  ------------
  Crypto          - Algorithmes cryptographiques (PyCrypto)
  Cryptodome      - Fork actif de PyCrypto (AES, RSA, SHA...)
  OpenSSL         - Bindings Python pour OpenSSL
  argon2          - Hachage de mots de passe Argon2 (recommandé)
  cryptography    - Bibliothèque cryptographique moderne et sûre
  hashlib         - Fonctions de hachage (SHA-256, MD5, SHA-3...)
  hmac            - Codes d'authentification de messages (HMAC)
  pyasn1          - Encodage/décodage ASN.1 (certificats X.509)
  pyasn1_modules  - Modules ASN.1 prêts à l'emploi
  rsa             - Chiffrement RSA pur Python
  secrets         - Génération de tokens et secrets cryptographiques
  selinux         - Interface Python pour SELinux
  semanage        - Gestion de la politique SELinux
  seobject        - Objets de politique SELinux
  sepolgen        - Génération de politiques SELinux
  sepolicy        - Analyse de politiques SELinux
  setools         - Outils d'analyse de politique SELinux
  ssl             - Sockets SSL/TLS (wrapping, certificats)


================================================================================
  DOMAINE 06 — BASE DE DONNÉES & ORM
================================================================================

  DESCRIPTION
  -----------
  Connecteurs de bases de données relationnelles, ORM (Object-Relational
  Mapping) et outils de manipulation de fichiers de données tabulaires
  (Excel, ODF, etc.).

  QUAND LES UTILISER
  ------------------
  - Interagir avec MySQL, PostgreSQL, SQLite
  - Utiliser un ORM pour abstraire les requêtes SQL
  - Lire/écrire des fichiers Excel ou ODF

  MODULES (11)
  ------------
  dbm         - Bases de données clé/valeur simples (gdbm, ndbm)
  mysql       - Connecteur MySQL
  odf         - Lecture/écriture de fichiers OpenDocument (ODF)
  olefile     - Lecture de fichiers OLE2 (vieux formats Office)
  openpyxl    - Lecture/écriture de fichiers Excel .xlsx
  psycopg2    - Connecteur PostgreSQL (le plus utilisé)
  pymysql     - Connecteur MySQL pur Python
  shelve      - Persistance d'objets Python (dictionnaire persistant)
  sqlalchemy  - ORM et toolkit SQL complet
  sqlite3     - Interface SQLite intégrée à Python
  sqlparse    - Parseur et formateur de requêtes SQL


================================================================================
  DOMAINE 07 — AUDIO, VIDÉO & MULTIMÉDIA
================================================================================

  DESCRIPTION
  -----------
  Lecture, édition, conversion et traitement de flux audio et vidéo.
  Couvre la synthèse audio, les métadonnées, les jeux et le téléchargement
  de vidéos en ligne.

  QUAND LES UTILISER
  ------------------
  - Lire ou modifier des fichiers audio/vidéo
  - Créer des jeux avec son et image
  - Télécharger des vidéos YouTube ou autres plateformes
  - Éditer des métadonnées de fichiers musicaux

  MODULES (15)
  ------------
  av              - Bindings FFmpeg (lecture/écriture audio/vidéo)
  colorsys        - Conversions entre espaces de couleurs (RGB, HSV, HLS)
  imageio         - Lecture/écriture d'images et vidéos multi-formats
  imageio_ffmpeg  - Backend FFmpeg pour imageio
  mido            - Manipulation de fichiers et messages MIDI
  moviepy         - Édition vidéo programmatique
  mutagen         - Lecture/écriture de métadonnées audio (MP3, FLAC...)
  proglog         - Barre de progression pour MoviePy
  pyaudio         - Capture et lecture audio via PortAudio
  pydub           - Manipulation audio simple (couper, mixer, convertir)
  pygame          - Jeux 2D : fenêtre, son, clavier, sprites
  simpleaudio     - Lecture audio simple (WAV, cross-platform)
  sounddevice     - Enregistrement et lecture audio via PortAudio
  wave            - Lecture/écriture de fichiers audio WAV
  yt_dlp          - Téléchargement de vidéos (YouTube, etc.)


================================================================================
  DOMAINE 08 — TRAITEMENT D'IMAGES & VISION
================================================================================

  DESCRIPTION
  -----------
  Analyse, manipulation et génération d'images, lecture de PDF, vision par
  ordinateur, codes QR et maillages 3D.

  QUAND LES UTILISER
  ------------------
  - Traiter ou transformer des images (recadrer, filtrer, convertir)
  - Lire ou annoter des PDFs
  - Détecter/générer des QR codes ou codes-barres
  - Travailler avec des maillages 3D

  MODULES (10)
  ------------
  cv2 (OpenCV)  - Vision par ordinateur (détection, filtres, caméra)
  fitz          - Interface PyMuPDF pour manipulation de PDF
  imageio       - Lecture/écriture multi-formats d'images
  PIL (Pillow)  - Traitement d'images (redimensionner, convertir, filtrer)
  pymupdf       - Manipulation avancée de PDF et XPS
  pyzbar        - Décodage de codes-barres et QR codes
  qrcode        - Génération de QR codes
  scour         - Optimisation de fichiers SVG
  trimesh       - Chargement et traitement de maillages 3D
  inkex         - Extension API pour Inkscape (SVG)


================================================================================
  DOMAINE 09 — INTERFACE GRAPHIQUE (GUI)
================================================================================

  DESCRIPTION
  -----------
  Frameworks et outils pour la création d'interfaces utilisateur graphiques
  natives, incluant les fenêtres, boutons, menus, jeux 3D et accessibilité.

  QUAND LES UTILISER
  ------------------
  - Créer une application de bureau avec fenêtre et widgets
  - Développer un jeu ou une simulation 3D
  - Capturer les événements clavier/souris
  - Intégrer des composants GTK ou Qt

  MODULES (18)
  ------------
  PyQt5       - Bindings Qt5 pour Python (GUI complète)
  Xlib        - Interface bas niveau avec le serveur X11
  cairo       - Dessin vectoriel 2D (surface, contexte graphique)
  calligra    - Suite bureautique KDE (bindings Python)
  customtkinter - Widgets modernes pour tkinter
  darkdetect  - Détection du thème sombre/clair du système
  gi          - Bindings GObject Introspection (GTK, GLib...)
  idlelib     - IDE IDLE intégré à Python
  orca        - Lecteur d'écran GNOME (accessibilité)
  panda3d     - Moteur de jeu 3D open source
  panda3d_tools - Outils CLI pour Panda3D
  pandac      - Composants C++ de Panda3D
  pynput      - Capture et contrôle clavier/souris
  pygtkcompat - Compatibilité PyGTK vers GI
  qtpy        - Abstraction multi-backend Qt (PyQt5, PySide2...)
  tkinter     - GUI standard Python (Tk)
  turtle      - Dessin graphique pédagogique (tortue)
  turtledemo  - Démonstrations du module turtle


================================================================================
  DOMAINE 10 — SÉRIALISATION & FORMATS DE DONNÉES
================================================================================

  DESCRIPTION
  -----------
  Encodage, décodage et validation de données dans de nombreux formats :
  JSON, XML, YAML, binaire, archives, TOML, MessagePack, etc.

  QUAND LES UTILISER
  ------------------
  - Sérialiser/désérialiser des objets Python
  - Valider des données JSON (jsonschema)
  - Lire des fichiers de configuration (TOML, YAML, INI)
  - Travailler avec des formats binaires ou archives

  MODULES (34)
  ------------
  binascii                - Conversions binaire/ASCII (hex, base64 bas niveau)
  bz2                     - Compression bzip2
  csv                     - Lecture/écriture de fichiers CSV
  et_xmlfile              - Écriture XML incrémentale (utilisé par openpyxl)
  fastjsonschema          - Validation JSON Schema ultra-rapide
  gzip                    - Compression gzip
  jdcal                   - Conversion de dates julienne/calendrier
  json                    - Encodage/décodage JSON
  json5                   - JSON étendu (commentaires, virgules finales)
  jsonpointer             - Pointeurs JSON (RFC 6901)
  jsonschema              - Validation de schémas JSON
  jsonschema_specifications - Spécifications JSON Schema
  lzma                    - Compression LZMA/XZ
  marshal                 - Sérialisation interne Python (bytecode)
  msgpack                 - Sérialisation binaire compacte (MessagePack)
  olefile                 - Lecture de fichiers OLE2
  pickle                  - Sérialisation d'objets Python
  pickletools             - Analyse et optimisation de flux pickle
  plistlib                - Lecture/écriture de fichiers .plist (Apple)
  pyexpat                 - Parseur XML Expat rapide
  rfc3339_validator       - Validation de dates RFC 3339
  rfc3986_validator       - Validation d'URIs RFC 3986
  rfc3987_syntax          - Syntaxe IRI selon RFC 3987
  rpds                    - Structures de données persistantes (Rust)
  tarfile                 - Lecture/écriture d'archives .tar
  tomllib                 - Lecture de fichiers TOML (Python 3.11+)
  xml                     - Parseurs XML (DOM, SAX, ElementTree)
  xmlrpc                  - Client/serveur XML-RPC
  yaml                    - Lecture/écriture YAML (PyYAML)
  zipapp                  - Création d'applications ZIP exécutables
  zipfile                 - Lecture/écriture d'archives ZIP
  zipimport               - Import de modules depuis des fichiers ZIP
  zstandard               - Compression Zstandard (rapide et efficace)


================================================================================
  DOMAINE 11 — ASYNCHRONE & CONCURRENCE
================================================================================

  DESCRIPTION
  -----------
  Programmation asynchrone, gestion de threads, processus parallèles et
  primitives de synchronisation. Couvre asyncio, trio et leurs extensions.

  QUAND LES UTILISER
  ------------------
  - Écrire du code I/O non-bloquant (réseau, fichiers)
  - Paralléliser des tâches CPU ou I/O
  - Gérer des connexions WebRTC ou WebSocket en temps réel

  MODULES (20)
  ------------
  aiortc          - WebRTC et ORTC pour Python (async)
  anyio           - Abstraction async portables (asyncio/trio)
  async_lru       - Cache LRU pour fonctions async
  async_timeout   - Timeout pour coroutines async
  asynchat        - Gestion asynchrone de protocoles (obsolète)
  asyncio         - Boucle événementielle et coroutines (standard)
  asyncore        - Dispatcher réseau asynchrone (obsolète)
  concurrent      - Exécution parallèle (ThreadPoolExecutor...)
  contextvars     - Variables de contexte pour coroutines
  greenlet        - Microthreads (coroutines C)
  multiprocessing - Processus parallèles avec mémoire partagée
  nest_asyncio    - Imbrication de boucles asyncio (utile en notebook)
  outcome         - Résultats de coroutines (valeur ou exception)
  queue           - Files thread-safe (FIFO, LIFO, prioritaire)
  sched           - Planificateur d'événements temporels
  selectors       - Multiplexage I/O (select, poll, epoll)
  sniffio         - Détection de la bibliothèque async en cours
  threading       - Threads natifs Python
  trio            - Framework async moderne, structuré et sûr
  trio_websocket  - WebSocket pour trio


================================================================================
  DOMAINE 12 — OUTILS DE DÉVELOPPEMENT & DEBUG
================================================================================

  DESCRIPTION
  -----------
  Modules internes Python (_abc, _io...), outils d'analyse de code, de
  débogage, de test, de packaging et d'introspection. C'est le socle
  technique sur lequel repose l'interpréteur Python lui-même.

  QUAND LES UTILISER
  ------------------
  - Déboguer du code (pdb, debugpy)
  - Analyser ou transformer l'AST d'un programme
  - Écrire et exécuter des tests unitaires
  - Créer ou distribuer des packages Python

  MODULES (80)
  ------------
  MODULES INTERNES (C/Cython) :
  _abc, _ast, _codecs, _collections, _datetime, _functools, _imp,
  _io, _locale, _operator, _signal, _sre, _stat, _string,
  _suggestions, _symtable, _sysconfig, _thread, _tokenize,
  _tracemalloc, _typing, _warnings, _weakref

  MODULES STANDARD :
  abc             - Classes de base abstraites
  altgraph        - Graphes orientés (utilisé par PyInstaller)
  argcomplete     - Autocomplétion pour argparse
  argparse        - Parsing d'arguments en ligne de commande
  ast             - Arbre syntaxique abstrait Python
  asttokens       - Mapping AST vers tokens source
  atexit          - Enregistrement de fonctions de sortie
  bdb             - Débogueur de base Python
  builtins        - Fonctions et types Python natifs
  cProfile        - Profilage de performance
  code            - Interpréteur interactif Python
  codeop          - Compilation de code interactif
  compileall      - Compilation en .pyc de modules
  contextlib      - Utilitaires pour gestionnaires de contexte
  copyreg         - Enregistrement pour pickle
  dataclasses     - Décorateur @dataclass pour classes de données
  debugpy         - Débogueur pour VS Code / DAP
  decorator       - Utilitaires pour décorateurs Python
  dis             - Désassembleur de bytecode Python
  doctest         - Tests dans les docstrings
  executing       - Inspection de l'expression en cours d'exécution
  functools       - Outils fonctionnels (lru_cache, partial, reduce...)
  grako           - Générateur de parseurs PEG
  importlib       - Import dynamique de modules
  inspect         - Introspection d'objets Python
  io              - Streams I/O (binaire, texte, tampon)
  itertools       - Itérateurs fonctionnels (chain, product, groupby...)
  jedi            - Autocomplétion et analyse statique Python
  keyword         - Liste des mots-clés Python
  lark            - Parseur avec grammaires EBNF
  linecache       - Accès rapide aux lignes de fichiers source
  modulefinder    - Détection des dépendances d'un module
  opcode          - Opcodes du bytecode Python
  operator        - Opérateurs Python sous forme de fonctions
  optparse        - Parsing d'options CLI (ancien, préférer argparse)
  parso           - Parseur Python (base de jedi)
  pdb             - Débogueur interactif Python
  perf            - Interfaces perf Linux
  pip             - Gestionnaire de paquets Python
  pkg_resources   - Gestion des ressources et métadonnées de paquets
  pkgutil         - Utilitaires pour packages Python
  ply             - Parser LALR(1) (Lex + Yacc Python)
  profile         - Profilage pur Python
  pstats          - Analyse des résultats de profilage
  pure_eval       - Évaluation sûre d'expressions Python
  py_compile      - Compilation de fichiers .py en .pyc
  pyclbr          - Exploration de classes dans les modules
  pydoc           - Génération de documentation Python
  pydoc_data      - Données pour pydoc
  pygments        - Colorisation syntaxique multi-langages
  pyparsing       - Parsing déclaratif de texte structuré
  readline        - Édition de ligne (historique, complétion)
  reprlib         - Représentations limitées d'objets
  rlcompleter     - Complétion pour readline
  runpy           - Exécution de modules Python
  setuptools      - Construction et distribution de paquets
  stack_data      - Données de pile pour tracebacks
  symtable        - Inspection de la table des symboles
  tabnanny        - Vérification de l'indentation
  this            - L'easter egg "The Zen of Python"
  token           - Tokens du parseur Python
  tokenize        - Tokenisation de code Python
  trace           - Traçage d'exécution ligne par ligne
  traceback       - Formatage et affichage des tracebacks
  tracemalloc     - Traçage des allocations mémoire
  types           - Types Python dynamiques (SimpleNamespace...)
  typing          - Annotations de types
  typing_extensions - Extensions de typing pour anciennes versions
  unittest        - Framework de tests unitaires
  venv            - Création d'environnements virtuels
  warnings        - Contrôle des avertissements Python
  weakref         - Références faibles (garbage collector friendly)


================================================================================
  DOMAINE 13 — SYSTÈME & OS
================================================================================

  DESCRIPTION
  -----------
  Interaction avec le système d'exploitation Linux/Unix : gestion des
  processus, fichiers, services système, paquets RPM, pare-feu, journaux
  et variables d'environnement.

  QUAND LES UTILISER
  ------------------
  - Interagir avec le système de fichiers ou les processus
  - Surveiller les ressources (CPU, mémoire, disque)
  - Gérer des services systemd, DNF (Fedora), pare-feu
  - Obtenir des informations sur la plateforme

  MODULES (70)
  ------------
  appdirs         - Dossiers de données applicatives multi-OS
  audit           - Interface Linux Audit
  augeas          - Édition de fichiers de configuration Linux
  auparse         - Parseur de logs d'audit Linux
  capng           - Gestion des capacités Linux (capabilities)
  calendar         - Opérations sur les calendriers et dates
  cmd             - Framework pour interpréteurs de commandes
  cmd-4-1         - Variante de cmd
  cpuinfo         - Informations détaillées sur le CPU
  dbus            - Communication inter-processus via D-Bus
  distro          - Identification de la distribution Linux
  dnf             - Gestionnaire de paquets DNF (Fedora/RHEL)
  dnfpluginscore  - Plugins core pour DNF
  enum            - Énumérations Python
  errno           - Codes d'erreur système POSIX
  evdev           - Lecture d'événements de périphériques Linux
  fail2ban        - Protection contre les attaques par force brute
  faulthandler    - Gestion des erreurs fatales (segfault, etc.)
  fcntl           - Contrôle de fichiers et I/O (ioctl, fnctl)
  fedora_third_party - Gestion des dépôts tiers Fedora
  filelock        - Verrous de fichiers multi-processus
  filecmp         - Comparaison de fichiers et répertoires
  fileinput       - Itération sur plusieurs fichiers en entrée
  firewall        - Interface firewalld (pare-feu Linux)
  fnmatch         - Correspondance de motifs de noms de fichiers
  gc              - Contrôle du ramasse-miettes Python
  genericpath     - Opérations génériques sur les chemins
  getopt          - Parsing d'options de ligne de commande (ancien)
  getpass         - Saisie sécurisée de mots de passe
  glob            - Expansion de motifs de fichiers (wildcards)
  grp             - Base de données des groupes Unix
  hawkey          - Résolution de dépendances DNF
  libcomps        - Gestion des groupes de paquets RPM
  libdnf          - Bibliothèque core DNF
  libmount        - Gestion des systèmes de fichiers montés
  locale          - Internationalisation et localisation
  logging         - Journal d'événements configurable
  lvmdbusd        - Démon D-Bus pour LVM
  mmap            - Fichiers mappés en mémoire
  netifaces       - Interfaces réseau et adresses IP
  nftables        - Interface nftables (pare-feu Linux)
  ntpath          - Manipulation de chemins Windows
  os              - Interface système d'exploitation
  pathlib         - Chemins orientés objet
  platform        - Informations sur la plateforme
  platformdirs    - Dossiers standards selon la plateforme
  posix           - Interface POSIX bas niveau
  posixpath       - Manipulation de chemins POSIX
  procfs          - Lecture du système de fichiers /proc
  psutil          - Informations processus et système
  pty             - Pseudo-terminaux
  ptyprocess      - Processus dans un pseudo-terminal
  pyudev          - Interface udev (gestion de périphériques)
  resource        - Limites de ressources processus
  rpm             - Interface RPM (gestion de paquets)
  satyr           - Analyse de rapports de plantage (ABRT)
  shutil          - Opérations haut niveau sur fichiers
  signal          - Gestion des signaux Unix
  site            - Initialisation de l'environnement Python
  sos             - Collecte d'informations système (rapport diagnostic)
  stat            - Interprétation des résultats de os.stat()
  subprocess      - Exécution de sous-processus
  sys             - Paramètres et fonctions système Python
  sysconfig       - Configuration de l'installation Python
  syslog          - Journal système Unix (syslog)
  systemd         - Interface systemd (journald, services...)
  tempfile        - Fichiers et répertoires temporaires
  termios         - Contrôle du terminal POSIX
  tuned           - Démon de tuning des performances Linux
  tty             - Fonctions de terminal tty
  unbound         - Interface résolveur DNS Unbound
  unboundmodule   - Module C pour Unbound
  xdg             - Spécifications XDG Base Directory


================================================================================
  DOMAINE 14 — PROTOCOLES & COMMUNICATION RÉSEAU
================================================================================

  DESCRIPTION
  -----------
  Implémentation de protocoles réseau standards : courrier électronique,
  FTP, WebSocket, gRPC, MQTT et gestion des adresses réseau.

  QUAND LES UTILISER
  ------------------
  - Envoyer/recevoir des emails (SMTP, IMAP, POP3)
  - Transférer des fichiers (FTP)
  - Communiquer via WebSocket ou gRPC
  - Travailler avec des adresses IP et UUID

  MODULES (22)
  ------------
  aioice          - Protocole ICE asynchrone (WebRTC)
  email           - Construction et parsage de messages email
  ftplib          - Client FTP
  gettext         - Internationalisation (messages traduits)
  ifaddr          - Listing des interfaces réseau et adresses
  imaplib         - Client IMAP4
  ipaddress       - Manipulation d'adresses IPv4/IPv6
  mailbox         - Lecture de boîtes mail (Maildir, mbox...)
  mimetypes       - Correspondance extension <-> type MIME
  netrc           - Lecture de fichiers .netrc (authentification)
  poplib          - Client POP3
  serial          - Communication série (RS-232, USB)
  serial_asyncio  - Communication série asynchrone
  smtplib         - Client SMTP (envoi d'emails)
  socket          - Sockets réseau bas niveau
  socketserver    - Serveurs réseau TCP/UDP
  uuid            - Génération d'identifiants UUID
  websocket       - Client WebSocket
  websockets      - Client/serveur WebSocket asynchrone
  zmq             - Messagerie ZeroMQ (pub/sub, req/rep...)
  grpc            - Appels de procédures distantes gRPC
  grpc_status     - Codes de statut gRPC


================================================================================
  DOMAINE 15 — TEXTE, NLP & ENCODAGE
================================================================================

  DESCRIPTION
  -----------
  Traitement du langage naturel, manipulation de chaînes, détection
  d'encodages, rendu de texte enrichi (Markdown, Rich) et correction
  orthographique.

  QUAND LES UTILISER
  ------------------
  - Traiter ou analyser du texte (regex, NLP)
  - Convertir du Markdown en HTML
  - Afficher du texte coloré et structuré dans le terminal
  - Détecter ou convertir des encodages de caractères

  MODULES (30)
  ------------
  babel               - Internationalisation (dates, monnaies, langues)
  base64              - Encodage/décodage Base64
  bitarray            - Tableaux de bits efficaces
  bitstring           - Manipulation de chaînes de bits
  bleach              - Nettoyage et sanitisation HTML
  bs4 (BeautifulSoup) - Parseur HTML/XML pour l'extraction de données
  charset_normalizer  - Détection automatique d'encodage
  codecs              - Encodeurs/décodeurs de caractères
  copy                - Copie superficielle et profonde d'objets
  difflib             - Comparaison de séquences et diff de textes
  enchant             - Vérification orthographique
  encodings           - Mappings d'encodages Python
  humanize            - Représentations lisibles (taille, durée...)
  lark                - Parseur avec grammaires EBNF
  markdown_it         - Parseur Markdown rapide et extensible
  mdurl               - Gestion d'URLs pour markdown-it
  mistune             - Parseur Markdown en HTML
  pygments            - Colorisation syntaxique multi-langages
  re                  - Expressions régulières
  regex               - Expressions régulières avancées (Unicode...)
  rich                - Texte enrichi, tableaux et couleurs dans le terminal
  rich_click          - Click avec aide colorée via Rich
  string              - Constantes et templates de chaînes
  stringprep          - Préparation de chaînes (RFC 3454)
  textwrap            - Retour à la ligne et indentation de texte
  unicodedata         - Base de données Unicode (catégorie, nom...)
  webencodings        - Encodages selon la spec HTML5
  yaml                - Lecture/écriture YAML


================================================================================
  DOMAINE 16 — EMBARQUÉ & ÉLECTRONIQUE
================================================================================

  DESCRIPTION
  -----------
  Outils pour la programmation de microcontrôleurs ESP (Espressif),
  gestion de firmwares, communication série et codes correcteurs d'erreurs.

  QUAND LES UTILISER
  ------------------
  - Flasher un firmware sur ESP32/ESP8266
  - Gérer les clés de sécurité efuse d'un ESP
  - Convertir des fichiers binaires au format Intel HEX
  - Implémenter la correction d'erreurs Reed-Solomon

  MODULES (8)
  -----------
  esp_rfc2217_server  - Serveur RFC2217 pour accès série distant (ESP)
  espefuse            - Gestion des eFuses des puces ESP
  espsecure           - Opérations de sécurité pour ESP (signature, chiffrement)
  esptool             - Outil de flash pour microcontrôleurs ESP
  intelhex            - Manipulation de fichiers Intel HEX
  reedsolo            - Codes correcteurs d'erreurs Reed-Solomon
  serial              - Communication série RS-232/USB
  serial_asyncio      - Communication série asynchrone


================================================================================
  DOMAINE 17 — TÉLÉPHONIE & SMS
================================================================================

  DESCRIPTION
  -----------
  Interfaces avec les API de téléphonie cloud, modems GSM et envoi de
  messages SMS depuis Python.

  QUAND LES UTILISER
  ------------------
  - Envoyer des SMS via Africa's Talking ou un modem GSM
  - Interagir avec un modem GSM en AT commands
  - Intégrer la téléphonie dans une application

  MODULES (3)
  -----------
  africastalking  - API Africa's Talking (SMS, voix, USSD, Airtime)
  gsmmodem        - Contrôle de modems GSM via commandes AT
  gsmtermlib      - Bibliothèque terminale GSM


================================================================================
  DOMAINE 18 — COMPRESSION & ARCHIVAGE
================================================================================

  DESCRIPTION
  -----------
  Algorithmes de compression de données et gestion d'archives dans
  différents formats (ZIP, TAR, GZIP, BZIP2, LZMA, Zstandard...).

  QUAND LES UTILISER
  ------------------
  - Compresser des fichiers ou flux de données
  - Créer ou extraire des archives
  - Optimiser le stockage ou le transfert de données

  MODULES (11)
  ------------
  blosc2      - Compression ultra-rapide pour tableaux numériques
  brotli      - Compression Brotli (web, HTTP)
  bz2         - Compression bzip2
  gzip        - Compression gzip
  lzma        - Compression LZMA/XZ
  tarfile     - Lecture/écriture d'archives .tar (+ .tar.gz, .tar.bz2)
  zlib        - Compression zlib/DEFLATE (base du gzip)
  zipapp      - Création d'applications Python exécutables en ZIP
  zipfile     - Lecture/écriture d'archives ZIP
  zipimport   - Import de modules depuis des archives ZIP
  zstandard   - Compression Zstandard (rapide, bon ratio)


================================================================================
  DOMAINE 19 — ACCESSIBILITÉ & SYSTÈMES SPÉCIAUX
================================================================================

  DESCRIPTION
  -----------
  Support des technologies d'assistance pour les personnes handicapées :
  affichage braille, synthèse vocale, impression, scanners et
  accessibilité des applications graphiques.

  QUAND LES UTILISER
  ------------------
  - Intégrer la synthèse vocale ou l'affichage braille
  - Gérer des imprimantes via CUPS
  - Rendre une application accessible (AT-SPI)

  MODULES (10)
  ------------
  brlapi          - Interface braille (BrlTTY)
  cups            - Interface CUPS (système d'impression Unix)
  cupsext         - Extensions C pour CUPS
  cupshelpers     - Helpers Python pour CUPS
  hpmudext        - Extension HP Multi-function Device
  louis           - Traduction braille (liblouis)
  pyatspi         - Interface AT-SPI2 (accessibilité Linux)
  scanext         - Extension scanner SANE
  speechd         - Interface Speech Dispatcher (synthèse vocale)
  speechd_config  - Configuration de Speech Dispatcher


================================================================================
  DOMAINE 20 — CLOUD & STOCKAGE DISTRIBUÉ
================================================================================

  DESCRIPTION
  -----------
  Abstraction de systèmes de fichiers cloud et intégration avec les
  services Google Cloud (authentification, stockage GCS).

  QUAND LES UTILISER
  ------------------
  - Accéder à des fichiers sur Google Cloud Storage
  - Abstraire des systèmes de fichiers locaux ou cloud
  - Authentifier des applications Google via OAuth2

  MODULES (4)
  -----------
  fsspec              - Interface unififiée pour systèmes de fichiers (local, S3, GCS...)
  gcsfs               - Système de fichiers Google Cloud Storage
  google_auth_oauthlib - Authentification Google via OAuth 2.0
  google_crc32c       - Calcul CRC32C pour Google Cloud


================================================================================
  DOMAINE 21 — UTILITAIRES GÉNÉRAUX
================================================================================

  DESCRIPTION
  -----------
  Bibliothèques utilitaires transversales : gestion du temps, validation,
  structures de données, logging structuré, progression, compatibilité
  et outils projet spécifiques.

  QUAND LES UTILISER
  ------------------
  - Gérer les fuseaux horaires (pytz, tzdata, zoneinfo)
  - Afficher des barres de progression (tqdm)
  - Valider des structures de données (schema, attrs)
  - Utiliser des structures de données avancées (sortedcontainers)

  MODULES (51)
  ------------
  antigravity     - Easter egg Python ("import antigravity")
  assembler_gui   - Interface graphique pour assembleur
  attr            - Attributs de classe déclaratifs (attrs)
  attrs           - Classes Python avec attributs automatiques
  automat         - Machines à états finis
  constantly      - Constantes symboliques (utilisé par Twisted)
  cubes           - OLAP et analyse multidimensionnelle
  direct          - Accès direct à des ressources
  epson_projector - Contrôle de projecteurs Epson
  expressions     - Évaluation d'expressions
  fs              - Système de fichiers abstrait (PyFilesystem)
  graphlib        - Tri topologique de graphes (Python 3.9+)
  incremental     - Gestion de versions de projets
  isoduration     - Parsing de durées ISO 8601
  jmespath        - Requêtes JMESPath sur structures JSON
  langtable       - Correspondance langues/pays/encodages
  magic           - Détection de type de fichier par signature
  packaging       - Outils de versioning et gestion de paquets
  pam             - Authentification PAM (Linux)
  pandocfilters   - Filtres pour Pandoc (conversion de documents)
  pexpect         - Automatisation d'interactions avec des processus
  platformdirs    - Dossiers standards selon la plateforme
  pooch           - Téléchargement et mise en cache de fichiers de données
  problem         - Gestion de rapports de problèmes (ABRT)
  pyfros          - Utilitaires projet spécifiques
  py-extract-2    - Extraction de données (outil projet)
  pyee            - EventEmitter Python (style Node.js)
  pythonjsonlogger - Logging JSON structuré
  pytz            - Fuseaux horaires (IANA timezone database)
  queuelib        - Files de priorité pour Scrapy
  referencing     - Résolution de références JSON Schema
  report          - Génération de rapports
  reportclient    - Client de rapport (ABRT)
  schema          - Validation de schémas de données Python
  send2trash      - Envoi de fichiers dans la corbeille
  showtime        - Utilitaire de timing
  sortedcontainers - Listes, dictionnaires et ensembles triés
  tabulate        - Affichage de tableaux en texte
  tqdm            - Barres de progression pour boucles
  terminado       - Terminaux dans Tornado/Jupyter
  tests           - Suite de tests du projet
  tinycss2        - Parseur CSS léger
  torpy           - Client Tor pur Python
  train-gen       - Générateur d'entraînement (outil projet)
  tzdata          - Données de fuseaux horaires IANA
  uri_template    - Expansion de templates URI (RFC 6570)
  wcwidth         - Largeur de caractères Unicode en terminal
  webcolors       - Noms de couleurs CSS vers RGB
  zoneinfo        - Fuseaux horaires IANA (Python 3.9+)


================================================================================
  RÉCAPITULATIF
================================================================================

  N°   Domaine                                  Modules
  ---  ---------------------------------------  -------
  01   Science des Données & Calcul Numérique      38
  02   Intelligence Artificielle & ML               4
  03   Jupyter & Notebooks Interactifs             25
  04   Web & Réseau                                62
  05   Sécurité & Cryptographie                    18
  06   Base de Données & ORM                       11
  07   Audio, Vidéo & Multimédia                   15
  08   Traitement d'Images & Vision                10
  09   Interface Graphique (GUI)                   18
  10   Sérialisation & Formats de Données          34
  11   Asynchrone & Concurrence                    20
  12   Outils de Développement & Debug             80
  13   Système & OS                                70
  14   Protocoles & Communication Réseau           22
  15   Texte, NLP & Encodage                       30
  16   Embarqué & Électronique                      8
  17   Téléphonie & SMS                             3
  18   Compression & Archivage                     11
  19   Accessibilité & Systèmes Spéciaux           10
  20   Cloud & Stockage Distribué                   4
  21   Utilitaires Généraux                        51
  ---  ---------------------------------------  -------
       TOTAL                                      ~574

================================================================================
  FIN DE LA DOCUMENTATION
================================================================================
```
