```text

================================================================================
         DOCUMENTATION DES COMMANDES LINUX — REGROUPÉES PAR DOMAINE
================================================================================
  Total : 2816 commandes  |  29 domaines fonctionnels
  Système : Gykhamine
================================================================================

TABLE DES MATIÈRES
------------------
  01. Shell & Commandes de Base
  02. Gestion des Fichiers & Archives
  03. Gestion des Processus & Système
  04. Réseau & Communication
  05. Sécurité & Cryptographie
  06. Gestion des Disques & Systèmes de Fichiers
  07. Gestion des Paquets & Mises à Jour
  08. Gestion des Utilisateurs & Permissions
  09. Journaux, Audit & Rapports d'Erreurs (ABRT)
  10. Environnement Graphique (GNOME & GTK)
  11. Multimédia — Audio & Vidéo
  12. Impression & Accessibilité
  13. LaTeX, TeX & Publication
  14. Outils de Développement & Débogage
  15. Bluetooth, USB & Périphériques
  16. Virtualisation & Conteneurs
  17. Services Système & Init (systemd)
  18. Pare-feu & Filtrage Réseau
  19. Wi-Fi & Sécurité Sans Fil (Aircrack-ng)
  20. NFS, Samba & Protocoles de Fichiers Réseau
  21. Bases de Données, Polices & Outils Spécialisés
  22. Outils Web & HTTP
  23. Téléphonie & SMS (Gammu / Gnokii)
  24. Embarqué, GPIO & Matériel Bas Niveau
  25. Utilitaires Divers & Outils Spéciaux
  26. Mtools — Accès Disques FAT
  27. InfiniBand & RDMA
  28. TPM2 — Trusted Platform Module
  29. TSS2 — TCG Software Stack


================================================================================
  DOMAINE 01 — SHELL & COMMANDES DE BASE
================================================================================
  Commandes fondamentales GNU coreutils, util-linux et bash.
  Navigation, manipulation de texte, gestion des fichiers de base.

  alias          - Définir ou afficher les alias de commandes shell
  arch           - Afficher l'architecture du processeur (x86_64, aarch64...)
  awk            - Traitement de texte structuré par colonnes et scripts
  b2sum          - Calculer une empreinte BLAKE2 d'un fichier
  base32         - Encodage/décodage Base32 de données
  base64         - Encodage/décodage Base64 de données
  basename       - Extraire le nom de fichier sans le chemin parent
  basenc         - Encodage générique (base2, base16, base64, z85...)
  bash           - Shell GNU Bourne-Again — interpréteur de commandes
  bashbug        - Signaler un bug dans GNU Bash
  bashbug-64     - Signaler un bug dans GNU Bash (version 64 bits)
  bc             - Calculatrice en ligne de commande à précision arbitraire
  bg             - Reprendre un job suspendu en arrière-plan
  cal            - Afficher un calendrier dans le terminal
  cat            - Concaténer et afficher le contenu de fichiers
  cd             - Changer le répertoire courant
  chgrp          - Changer le groupe propriétaire d'un fichier
  chmod          - Modifier les permissions d'accès d'un fichier
  chown          - Changer le propriétaire (et/ou groupe) d'un fichier
  cksum          - Calculer une somme de contrôle CRC d'un fichier
  clear          - Effacer l'affichage du terminal
  cmp            - Comparer deux fichiers octet par octet
  col            - Filtrer les séquences de retour arrière dans un flux texte
  colcrt         - Filtrer les séquences de soulignement pour terminaux CRT
  colrm          - Supprimer des colonnes d'un flux de texte
  column         - Formater la sortie en colonnes alignées
  comm           - Comparer deux fichiers triés ligne à ligne
  command        - Exécuter une commande en ignorant les alias/fonctions shell
  cp             - Copier des fichiers ou répertoires
  csplit         - Diviser un fichier selon des motifs regex
  cut            - Extraire des champs ou colonnes d'un texte
  date           - Afficher ou définir la date et l'heure système
  dc             - Calculatrice en notation polonaise inversée (RPN)
  dd             - Copie bas niveau de données par blocs
  df             - Afficher l'espace disque disponible sur les systèmes de fichiers
  diff           - Comparer deux fichiers ligne à ligne
  diff3          - Comparer trois fichiers simultanément
  dir            - Lister le contenu d'un répertoire (similaire à ls)
  dircolors      - Configurer les couleurs de la commande ls
  dirname        - Extraire le chemin du répertoire d'un chemin complet
  du             - Estimer l'espace disque utilisé par des fichiers/répertoires
  echo           - Afficher une ligne de texte sur la sortie standard
  egrep          - Rechercher des motifs étendus (équivalent à grep -E)
  enosys         - Tester les appels système non disponibles sur le noyau courant
  env            - Afficher ou modifier l'environnement d'exécution d'une commande
  envsubst       - Substituer des variables d'environnement dans un texte
  expand         - Convertir les tabulations en espaces
  expr           - Évaluer des expressions arithmétiques ou de chaînes
  factor         - Décomposer un entier en facteurs premiers
  false          - Retourner toujours un code d'erreur (code de sortie 1)
  fc             - Éditer et réexécuter des commandes de l'historique Bash
  fg             - Reprendre un job suspendu au premier plan
  fgrep          - Rechercher des chaînes fixes sans regex (équivalent à grep -F)
  find           - Rechercher des fichiers dans une arborescence selon des critères
  fmt            - Reformater des paragraphes de texte
  fold           - Couper les longues lignes à une largeur donnée
  gawk           - GNU Awk — version étendue de awk avec fonctionnalités avancées
  gawkbug        - Signaler un bug dans GNU Awk
  getopts        - Analyser les options d'un script shell (commande intégrée bash)
  grep           - Rechercher des motifs (expressions régulières) dans des fichiers
  groups         - Afficher les groupes auxquels appartient un utilisateur
  hash           - Mémoriser ou afficher les emplacements des commandes dans le PATH
  head           - Afficher les premières lignes d'un fichier
  i386           - Lancer un programme en mode 32 bits sur système 64 bits
  id             - Afficher l'identité (UID, GID, groupes) de l'utilisateur courant
  jobs           - Lister les jobs actifs du shell courant
  join           - Joindre deux fichiers sur un champ commun
  kill           - Envoyer un signal à un ou plusieurs processus
  link           - Créer un lien physique vers un fichier
  ln             - Créer des liens symboliques ou physiques
  logname        - Afficher le nom de connexion de l'utilisateur courant
  ls             - Lister les fichiers et répertoires
  md5sum         - Calculer et vérifier une empreinte MD5
  mkdir          - Créer un ou plusieurs répertoires
  mkfifo         - Créer un tube nommé (FIFO)
  mknod          - Créer des fichiers spéciaux (bloc, caractère, FIFO)
  mktemp         - Créer un fichier ou répertoire temporaire unique et sécurisé
  mv             - Déplacer ou renommer des fichiers et répertoires
  newgrp         - Changer le groupe primaire courant d'un utilisateur
  nice           - Lancer une commande avec une priorité d'ordonnancement modifiée
  nl             - Numéroter les lignes d'un fichier texte
  nohup          - Lancer une commande immunisée aux déconnexions (SIGHUP)
  nproc          - Afficher le nombre de processeurs disponibles
  numfmt         - Convertir des nombres vers/depuis des formats lisibles (K, M, G...)
  od             - Afficher le contenu d'un fichier en octal, hexa ou autre format
  paste          - Fusionner des lignes de plusieurs fichiers en colonnes
  pathchk        - Vérifier la validité et la portabilité d'un chemin de fichier
  pinky          - Afficher des informations légères sur les utilisateurs connectés
  pipesz         - Définir ou afficher la taille du buffer d'un tube (pipe)
  pr             - Mettre en page un fichier texte pour impression
  printenv       - Afficher les variables d'environnement
  printf         - Afficher du texte formaté (similaire à printf C)
  ptx            - Générer un index permuté (KWIC — KeyWord In Context)
  pwd            - Afficher le chemin absolu du répertoire courant
  read           - Lire une ligne depuis l'entrée standard (commande shell intégrée)
  readlink       - Afficher la cible d'un lien symbolique
  realpath       - Afficher le chemin absolu canonique résolu
  rev            - Inverser les caractères de chaque ligne
  rm             - Supprimer des fichiers ou répertoires
  rmdir          - Supprimer un répertoire vide
  runcon         - Lancer une commande avec un contexte SELinux donné
  sed            - Éditeur de flux pour filtrer et transformer du texte
  seq            - Générer une séquence de nombres
  sh             - Shell POSIX (interpréteur de commandes standard)
  sha1sum        - Calculer et vérifier une empreinte SHA-1
  sha224sum      - Calculer et vérifier une empreinte SHA-224
  sha256sum      - Calculer et vérifier une empreinte SHA-256
  sha384sum      - Calculer et vérifier une empreinte SHA-384
  sha512sum      - Calculer et vérifier une empreinte SHA-512
  shred          - Détruire définitivement un fichier par écrasement multiple
  shuf           - Mélanger aléatoirement les lignes d'un fichier
  sleep          - Mettre en pause l'exécution pour une durée donnée
  sort           - Trier les lignes d'un fichier texte selon divers critères
  split          - Diviser un fichier en morceaux de taille fixe
  stat           - Afficher les métadonnées détaillées d'un fichier
  stdbuf         - Modifier la bufférisation des flux d'une commande
  stty           - Modifier et afficher les paramètres du terminal
  sum            - Calculer la somme de contrôle et le nombre de blocs d'un fichier
  sync           - Synchroniser les caches disque vers les périphériques de stockage
  tac            - Afficher le contenu d'un fichier dans l'ordre inverse des lignes
  tail           - Afficher les dernières lignes d'un fichier
  tee            - Lire l'entrée standard et écrire vers la sortie et un fichier
  test           - Évaluer des expressions conditionnelles (commande intégrée)
  time           - Mesurer le temps d'exécution d'une commande
  timeout        - Lancer une commande avec un délai maximal d'exécution
  touch          - Créer un fichier vide ou mettre à jour les horodatages
  tr             - Traduire, supprimer ou compresser des caractères
  true           - Retourner toujours un code de succès (code de sortie 0)
  truncate       - Tronquer ou étendre un fichier à une taille donnée
  tsort          - Tri topologique d'un graphe de dépendances
  tty            - Afficher le nom du terminal associé à l'entrée standard
  type           - Indiquer comment un nom sera interprété (commande, alias, fonction...)
  ul             - Transformer les séquences de soulignement pour l'affichage terminal
  ulimit         - Afficher ou définir les limites de ressources du shell
  umask          - Afficher ou définir le masque de création de fichiers
  uname          - Afficher les informations sur le système (noyau, OS, architecture)
  uname26        - Forcer le retour de la version noyau 2.6 (compatibilité anciens programmes)
  unexpand       - Convertir les espaces en tabulations
  uniq           - Filtrer les lignes adjacentes identiques d'un fichier
  unlink         - Supprimer un fichier en appelant directement unlink(2)
  vdir           - Lister les fichiers en format détaillé (comme ls -l)
  wait           - Attendre la fin d'un processus enfant
  waitpid        - Attendre la fin d'un processus identifié par son PID
  wc             - Compter les lignes, mots et octets d'un fichier
  who            - Afficher les utilisateurs actuellement connectés
  whoami         - Afficher le nom de l'utilisateur effectif courant
  x86_64         - Lancer un programme en mode 64 bits (setarch x86_64)
  xargs          - Construire et exécuter des commandes depuis l'entrée standard
  yes            - Produire une répétition infinie d'une chaîne (par défaut "y")

================================================================================
  DOMAINE 02 — GESTION DES FICHIERS & ARCHIVES
================================================================================
  Compression, archivage, copie avancée, récupération de fichiers,
  gestion des liens, attributs étendus et métadonnées.

  applydeltarpm  - Appliquer un delta RPM pour reconstruire un paquet RPM
  ar             - Créer et gérer des archives statiques (.a)
  attr           - Manipuler les attributs étendus de fichiers (xattr)
  bunzip2        - Décompresser des fichiers .bz2
  bwrap          - Créer un espace de noms de conteneurisation léger (Bubblewrap)
  bzcat          - Afficher le contenu d'un fichier bzip2 sans le décompresser
  bzcmp          - Comparer des fichiers bzip2 compressés
  bzdiff         - Comparer et afficher les différences entre fichiers bzip2
  bzegrep        - Rechercher des motifs étendus dans des fichiers bzip2
  bzfgrep        - Rechercher des chaînes fixes dans des fichiers bzip2
  bzgrep         - Rechercher des motifs dans des fichiers bzip2
  bzip2          - Compresser ou décompresser des fichiers avec l'algorithme bzip2
  bzip2recover   - Récupérer des données depuis des fichiers bzip2 endommagés
  bzless         - Paginer des fichiers bzip2 compressés (version less)
  bzmore         - Paginer des fichiers bzip2 compressés (version more)
  c++filt        - Démêler les noms C++ ou Java (name demangling)
  combinedeltarpm - Combiner plusieurs deltas RPM en un seul
  compsize       - Afficher la taille réelle de fichiers compressés (btrfs)
  cpio           - Copier des fichiers vers/depuis des archives cpio
  dumpiso        - Afficher les informations d'une image ISO
  extundelete    - Récupérer des fichiers supprimés sur systèmes ext3/ext4
  file           - Déterminer le type MIME/format d'un fichier
  foremost       - Récupérer des fichiers par signature binaire (forensique)
  funzip         - Extraire la première entrée d'un fichier ZIP
  fuse-overlayfs - Système de fichiers overlay via FUSE (pour conteneurs)
  fuse2fs        - Monter un système de fichiers ext2/3/4 via FUSE
  fusermount     - Monter/démonter des systèmes de fichiers FUSE (v2)
  fusermount3    - Monter/démonter des systèmes de fichiers FUSE (v3)
  getfattr       - Lire les attributs étendus d'un fichier
  gzexe          - Compresser des exécutables avec gzip (auto-décompression)
  gzip           - Compresser ou décompresser des fichiers avec gzip
  gunzip         - Décompresser des fichiers .gz
  hardlink       - Consolider des fichiers dupliqués avec des liens physiques
  implantisomd5  - Implanter une somme MD5 dans une image ISO
  install        - Copier des fichiers en définissant leurs permissions
  lz             - Compresser des fichiers avec lzip
  makedeltarpm   - Créer un delta RPM entre deux versions d'un paquet
  mkcomposefs    - Créer une image composefs (système de fichiers composé)
  mkisofs        - Créer une image ISO 9660 (CD/DVD)
  mksquashfs     - Créer une image SquashFS compressée (lecture seule)
  mvxattr        - Déplacer les attributs étendus d'un fichier vers un autre
  pigz           - Compresser/décompresser en parallèle avec gzip (multi-thread)
  pzstd          - Compression Zstandard parallèle multi-thread
  rename         - Renommer des fichiers par substitution de motif
  rsync          - Synchroniser des fichiers et répertoires localement ou à distance
  rsync-ssl      - rsync sécurisé via tunnel SSL/TLS
  scalpel        - Récupération de fichiers par signatures (carving forensique)
  setfattr       - Écrire les attributs étendus d'un fichier
  sqfscat        - Afficher le contenu d'un fichier dans une image SquashFS
  sqfstar        - Créer une archive SquashFS depuis stdin
  symlinks       - Vérifier et corriger les liens symboliques d'une arborescence
  tar            - Créer, extraire et gérer des archives tar (.tar, .tar.gz...)
  tgz            - Créer une archive tar.gz compressée (alias)
  tree           - Afficher l'arborescence des répertoires en forme d'arbre
  unzip          - Extraire des fichiers d'une archive ZIP
  unzipsfx       - Extraire une archive ZIP auto-extractible
  unzstd         - Décompresser des fichiers .zst
  uz             - Décompresser automatiquement selon l'extension du fichier
  xz             - Compresser ou décompresser des fichiers avec XZ/LZMA2
  xzcat          - Afficher le contenu d'un fichier xz sans le décompresser
  xzcmp          - Comparer des fichiers xz compressés
  xzdec          - Décompresser des fichiers xz (petite empreinte mémoire)
  xzdiff         - Comparer des fichiers xz et afficher les différences
  xzegrep        - Rechercher des motifs étendus dans des fichiers xz
  xzfgrep        - Rechercher des chaînes fixes dans des fichiers xz
  xzgrep         - Rechercher des motifs dans des fichiers xz
  xzless         - Paginer des fichiers xz compressés
  xzmore         - Paginer des fichiers xz compressés (version more)
  unxz           - Décompresser des fichiers .xz
  zcat           - Afficher le contenu d'un fichier gzip sans le décompresser
  zcmp           - Comparer des fichiers gzip compressés
  zdiff          - Comparer des fichiers gzip et afficher les différences
  zegrep         - Rechercher des motifs étendus dans des fichiers gzip
  zfgrep         - Rechercher des chaînes fixes dans des fichiers gzip
  zforce         - Forcer l'extension .gz sur les fichiers gzip qui en manquent
  zgrep          - Rechercher des motifs dans des fichiers gzip
  zip            - Créer et gérer des archives ZIP
  zipcloak       - Chiffrer les entrées d'un fichier ZIP existant
  zipdetails     - Afficher les détails internes d'une archive ZIP
  zipgrep        - Rechercher des motifs dans les fichiers d'une archive ZIP
  zipinfo        - Afficher les informations d'une archive ZIP sans extraire
  zipnote        - Lire ou modifier les commentaires d'une archive ZIP
  zipsplit       - Diviser une archive ZIP en parties plus petites
  zless          - Paginer des fichiers compressés gzip
  zmore          - Paginer des fichiers compressés gzip (version more)
  znew           - Recompresser des fichiers .Z (compress) en .gz
  zsoelim        - Éliminer les directives .so dans des fichiers roff compressés
  zstd           - Compresser/décompresser avec l'algorithme Zstandard
  zstdcat        - Afficher le contenu d'un fichier zstd sans le décompresser
  zstdgrep       - Rechercher des motifs dans des fichiers zstd
  zstdless       - Paginer des fichiers zstd compressés
  zstdmt         - Compresser/décompresser avec Zstandard en multi-thread


================================================================================
  DOMAINE 03 — GESTION DES PROCESSUS & SYSTÈME
================================================================================
  Surveiller, contrôler et analyser les processus, la mémoire, le CPU
  et les ressources système. Profilage et diagnostic.

  choom          - Modifier le score OOM (Out-Of-Memory) d'un processus
  chrt           - Modifier ou afficher les attributs d'ordonnancement temps réel
  coredumpctl    - Gérer et analyser les core dumps via systemd-coredump
  cpupower       - Configurer les paramètres de fréquence et économie d'énergie CPU
  dmesg          - Afficher ou contrôler le tampon de messages du noyau
  fadvise        - Tester les conseils d'accès aux fichiers (posix_fadvise)
  fincore        - Afficher quelles pages d'un fichier sont présentes en cache mémoire
  free           - Afficher la quantité de mémoire libre et utilisée
  gcore          - Générer un core dump d'un processus en cours d'exécution
  ionice         - Définir la classe et la priorité d'E/S d'un processus
  ipcmk          - Créer des ressources IPC (mémoire partagée, sémaphores, files)
  ipcrm          - Supprimer des ressources IPC System V
  ipcs           - Afficher les ressources IPC actives (mémoire partagée, sémaphores)
  irqtop         - Afficher les interruptions matérielles en temps réel
  kdumpctl       - Contrôler le service kdump (capture de crash kernel) (sudo)
  kexec          - Charger et démarrer un nouveau noyau Linux directement (sudo)
  kstats         - Afficher les statistiques des modules du noyau
  kvm_stat       - Surveiller les statistiques du module KVM en temps réel
  last           - Afficher les dernières connexions utilisateurs
  lastb          - Afficher les tentatives de connexion échouées (sudo)
  lastcomm       - Afficher les dernières commandes exécutées (comptabilité processus)
  lastlog        - Afficher la dernière connexion de chaque utilisateur (sudo)
  logger         - Envoyer un message au journal système (syslog)
  login          - Ouvrir une session (authentification utilisateur)
  loginctl       - Gérer les sessions d'utilisateurs (systemd-logind)
  lsclocks       - Lister les horloges disponibles du système
  lscpu          - Afficher les informations sur l'architecture et les CPU
  lsfd           - Lister les descripteurs de fichiers ouverts par les processus
  lsipc          - Afficher les ressources IPC System V actives
  lsirq          - Afficher les statistiques des interruptions par CPU
  lslocks        - Afficher les verrous de fichiers actifs dans le système
  lslogins       - Afficher les informations de connexion de tous les utilisateurs
  lsmem          - Afficher les plages de mémoire et leur état
  lsns           - Lister les espaces de noms (namespaces) actifs
  lsof           - Lister les fichiers ouverts par les processus
  memstrack      - Tracer et analyser les allocations mémoire du noyau
  mesg           - Autoriser ou interdire les messages d'autres utilisateurs sur le terminal
  namei          - Afficher les permissions de chaque composant d'un chemin
  nsenter        - Entrer dans les espaces de noms (namespaces) d'un processus
  oomctl         - Gérer le comportement Out-of-Memory Killer de systemd
  pgrep          - Rechercher des processus par nom et afficher leur PID
  pidof          - Trouver le PID d'un programme en cours d'exécution
  pidwait        - Attendre la fin d'un processus identifié par son PID
  pkill          - Envoyer un signal à des processus identifiés par nom
  pldd           - Afficher les bibliothèques partagées chargées par un processus
  pmap           - Afficher la carte mémoire d'un processus
  prlimit        - Afficher ou définir les limites de ressources d'un processus
  ps             - Afficher un instantané des processus actifs
  pslog          - Afficher les fichiers journaux ouverts par un processus
  pstack         - Afficher la pile d'appels d'un processus en cours
  pstree         - Afficher les processus sous forme d'arborescence hiérarchique
  pstree.x11     - Afficher les processus en arbre dans un terminal X11
  pwdx           - Afficher le répertoire de travail courant d'un processus
  renice         - Modifier la priorité (nice) d'un processus en cours d'exécution
  rtcwake        - Programmer un réveil depuis l'état de veille (sudo)
  sa             - Rapports de comptabilité des processus (sudo)
  skill          - Envoyer des signaux ou régler la priorité de processus
  slabinfo       - Afficher les statistiques du cache slab du noyau
  slabtop        - Afficher les informations du cache slab en temps réel
  snice          - Modifier la priorité nice de processus par nom
  sotruss        - Tracer les appels de bibliothèques partagées d'un processus
  sprof          - Afficher le profil d'une bibliothèque partagée
  strace         - Tracer les appels système et signaux d'un processus
  strace-log-merge - Fusionner des fichiers de traces strace multi-processus
  su             - Changer d'identité utilisateur (switch user)
  taskset        - Définir ou afficher l'affinité CPU d'un processus
  tload          - Afficher la charge système en ASCII temps réel
  top            - Afficher les processus Linux en temps réel
  turbostat      - Afficher les fréquences CPU, puissance et états C Intel (sudo)
  uclampset      - Modifier les paramètres d'utilisation CPU (utilization clamping)
  unshare        - Exécuter un programme dans des espaces de noms séparés
  uptime         - Afficher depuis combien de temps le système fonctionne
  upower         - Interroger le daemon UPower pour les informations de batterie
  vmstat         - Afficher les statistiques de mémoire virtuelle et activité système
  w              - Afficher les utilisateurs connectés et leurs activités en cours
  wall           - Envoyer un message à tous les terminaux connectés
  watch          - Exécuter périodiquement une commande et afficher le résultat
  x86_energy_perf_policy - Définir la politique de performance énergétique CPU x86 (sudo)

================================================================================
  DOMAINE 04 — RÉSEAU & COMMUNICATION
================================================================================
  Diagnostic, transfert, analyse et configuration réseau.
  TCP/IP, DNS, SSH, HTTP, scan de ports, interfaces réseau.

  arpaname       - Convertir une adresse IP en nom de domaine inversé ARPA
  arping         - Envoyer des requêtes ARP à un hôte réseau
  clockdiff      - Mesurer la différence d'horloge entre deux hôtes réseau
  curl           - Transférer des données via URL (HTTP, HTTPS, FTP, SFTP, SCP...)
  delv           - Outil de validation DNS et de recherche DNSSEC
  dig            - Interroger les serveurs DNS (Domain Information Groper)
  dnsdomainname  - Afficher le nom de domaine DNS du système
  dnstap-read    - Lire et afficher les fichiers de trace dnstap
  domainname     - Afficher ou définir le nom de domaine NIS
  GET            - Effectuer une requête HTTP GET (outil LWP/libwww-perl)
  HEAD           - Effectuer une requête HTTP HEAD — récupérer seulement les headers
  host           - Effectuer des recherches DNS simples
  hostid         - Afficher l'identifiant numérique unique de l'hôte
  hostname       - Afficher ou modifier le nom d'hôte du système
  hostnamectl    - Gérer le nom d'hôte et les informations machine (systemd)
  idn            - Encoder/décoder des noms de domaine internationalisés (Punycode)
  ipcalc         - Calculer les adresses IP, masques de sous-réseau et plages réseau
  ipmaddr        - Afficher et gérer les adresses multicast des interfaces
  ip             - Configurer les interfaces réseau, routes, tunnels (suite iproute2)
  iptunnel       - Configurer les tunnels IP (ancien outil, remplacé par ip tunnel)
  lwp-download   - Télécharger un fichier via LWP (HTTP/FTP)
  lwp-dump       - Afficher les headers et contenu d'une URL via LWP
  lwp-mirror     - Miroir d'un document web avec LWP (libwww-perl)
  lwp-request    - Effectuer des requêtes HTTP/FTP avec LWP
  ModemManager   - Daemon de gestion des modems (3G/4G/LTE) (sudo)
  mtr            - Outil de diagnostic réseau combinant ping et traceroute
  mtr-packet     - Sous-programme de sondage réseau pour mtr
  nc             - Netcat — utilitaire TCP/UDP polyvalent (lecture/écriture réseau)
  ncat           - Netcat amélioré (outil de réseau Nmap)
  ndptool        - Outil pour les messages NDP (Neighbor Discovery Protocol IPv6)
  netcat         - Outil réseau TCP/UDP (alias de nc)
  netstat        - Afficher les connexions réseau, tables de routage et statistiques
  NetworkManager - Daemon de gestion automatique des connexions réseau (sudo)
  networkctl     - Interroger l'état du réseau (systemd-networkd)
  nmap           - Scanner de ports et de sécurité réseau
  nmblookup      - Rechercher des noms NetBIOS sur le réseau
  nmcli          - Interface en ligne de commande pour NetworkManager
  nm-connection-editor - Éditeur graphique de connexions réseau (NetworkManager GTK)
  nm-online      - Attendre que NetworkManager soit en ligne
  nping          - Outil de génération de paquets réseau (Nmap Project)
  nsec3hash      - Calculer un hachage NSEC3 pour DNSSEC
  nslookup       - Interroger les serveurs DNS (mode interactif ou non-interactif)
  nstat          - Afficher les statistiques réseau (remplace netstat -s)
  nsupdate       - Mettre à jour dynamiquement les enregistrements DNS (RFC 2136)
  ping           - Envoyer des requêtes ICMP ECHO à un hôte réseau
  ping6          - Envoyer des requêtes ICMP ECHO à un hôte IPv6
  POST           - Effectuer une requête HTTP POST (outil LWP/libwww-perl)
  resolvectl     - Résoudre des noms de domaine et gérer la résolution DNS (systemd)
  scp            - Copier des fichiers de manière sécurisée entre hôtes (SSH)
  sftp           - Transfert de fichiers sécurisé interactif via SSH
  ssh            - Client SSH pour connexions distantes sécurisées
  ssh-add        - Ajouter des identités SSH à l'agent d'authentification SSH
  ssh-agent      - Agent d'authentification SSH stockant les clés en mémoire
  ssh-copy-id    - Copier une clé publique SSH sur un serveur distant
  sshfs          - Monter un répertoire distant via SSH/SFTP (FUSE)
  ssh-keygen     - Générer, gérer et convertir des clés d'authentification SSH
  ssh-keyscan    - Collecter les clés publiques SSH d'hôtes distants
  sshpass        - Fournir un mot de passe SSH de manière non-interactive (scripts)
  tcpdump        - Capturer et analyser les paquets réseau (sudo)
  tcpslice       - Extraire des portions de fichiers de capture tcpdump
  tcptraceroute  - Traceroute utilisant des paquets TCP SYN
  telnet         - Protocole de terminal réseau interactif (non chiffré)
  tracepath      - Tracer le chemin réseau vers un hôte en découvrant le MTU
  tracepath6     - Tracer le chemin réseau IPv6 vers un hôte
  traceroute     - Tracer la route réseau (UDP/ICMP) vers un hôte distant
  traceroute6    - Tracer la route réseau IPv6 vers un hôte
  wget           - Télécharger des fichiers non-interactivement (HTTP, HTTPS, FTP)
  wget2          - Wget amélioré avec support HTTP/2 et téléchargements parallèles
  whois          - Interroger les bases de données WHOIS (informations de domaine)
  whois.md       - Variante de whois pour les domaines .md
  ypdomainname   - Afficher le nom de domaine NIS/YP du système

================================================================================
  DOMAINE 05 — SÉCURITÉ & CRYPTOGRAPHIE
================================================================================
  Chiffrement, gestion de clés GPG, certificats SSL/TLS, SELinux,
  audits, mots de passe, pare-feu applicatif et tests de sécurité.

  audit2allow    - Générer des règles SELinux depuis les refus d'audit
  audit2why      - Expliquer pourquoi un accès SELinux a été refusé
  auditctl       - Contrôler le sous-système d'audit Linux (sudo)
  auditd         - Daemon du système d'audit Linux (sudo)
  augenrules     - Compiler les règles d'audit depuis /etc/audit/rules.d (sudo)
  aureport       - Générer des rapports depuis les logs d'audit
  ausearch       - Rechercher dans les logs du système d'audit
  ausyscall      - Faire correspondre un numéro d'appel système à son nom
  avcstat        - Afficher les statistiques du cache AVC SELinux
  capsh          - Shell avec manipulation des capabilities Linux
  cardos-tool    - Outil pour les cartes à puce CardOS (OpenSC)
  chcat          - Modifier les catégories MLS/MCS SELinux d'un fichier
  chcon          - Modifier le contexte SELinux d'un fichier
  checkmodule    - Compiler un module de politique SELinux
  checkpolicy    - Compiler une politique SELinux complète
  cifscreds      - Gérer les identifiants CIFS dans le trousseau noyau
  cisco-decrypt  - Décrypter les mots de passe de type 7 Cisco
  cracklib-check   - Vérifier la robustesse d'un mot de passe via cracklib
  cracklib-format  - Formater un dictionnaire pour cracklib
  cracklib-packer  - Empaqueter un dictionnaire formaté pour cracklib
  cracklib-unpacker - Dépaqueter un dictionnaire cracklib en texte
  cracklib-update  - Mettre à jour la base de données de dictionnaire cracklib
  create-cracklib-dict - Créer un dictionnaire cracklib depuis une liste de mots
  cryptoflex-tool  - Outil pour les cartes à puce CryptoFlex (OpenSC)
  cryptsetup     - Gérer les volumes chiffrés LUKS et dm-crypt (sudo)
  curve_keygen   - Générer des clés pour la cryptographie sur courbes elliptiques
  cvtsudoers     - Convertir des fichiers sudoers vers différents formats
  dbxtool        - Gérer la liste noire EFI Secure Boot (DBX)
  dirmngr        - Daemon de gestion des certificats et CRL pour GnuPG
  dirmngr-client - Client pour interagir avec le daemon dirmngr de GnuPG
  dnie-tool      - Outil pour la carte d'identité électronique espagnole DNIe
  dtrust-tool    - Outil pour les tokens D-Trust (OpenSC)
  eapol_test     - Tester l'authentification EAP/RADIUS (wpa_supplicant)
  egk-tool       - Outil pour la carte de santé électronique allemande (eGK)
  eidenv         - Lire les variables d'environnement d'une carte eID belge
  fail2ban-client  - Contrôler le daemon fail2ban (bannissement d'IP)
  fail2ban-python  - Interpréteur Python intégré à fail2ban
  fail2ban-regex   - Tester les expressions régulières de fail2ban
  fail2ban-server  - Daemon fail2ban de bannissement automatique d'IP (sudo)
  faillock       - Gérer les verrouillages de comptes après échecs d'authentification
  fips-finish-install - Finaliser l'installation du mode FIPS sur Fedora/RHEL (sudo)
  fips-mode-setup - Activer ou désactiver le mode FIPS sur le système (sudo)
  fixfiles       - Restaurer les contextes SELinux selon la politique (sudo)
  getcap         - Afficher les capabilities Linux d'un exécutable
  getenforce     - Afficher le mode d'application SELinux (Enforcing/Permissive/Disabled)
  getpcaps       - Afficher les capabilities Linux d'un processus
  getpidprevcon  - Afficher le contexte SELinux précédent d'un processus
  getpolicyload  - Afficher le compteur de chargement de politique SELinux
  getsebool      - Afficher la valeur des booléens SELinux
  gids-tool      - Outil pour les tokens GIDS (OpenSC)
  gpg            - GNU Privacy Guard — chiffrer, déchiffrer, signer des données
  gpg-agent      - Agent de clés GPG stockant les clés en mémoire
  gpg-card       - Gérer une carte à puce OpenPGP via GnuPG
  gpg-connect-agent - Se connecter à l'agent GPG pour envoyer des commandes
  gpg-error      - Afficher le texte d'une erreur libgpg-error
  gpg-wks-client - Client Web Key Service pour la publication de clés OpenPGP
  gpg-wks-server - Serveur Web Key Service pour GnuPG
  gpg2           - GnuPG version 2 (alias moderne de gpg)
  gpgconf        - Modifier la configuration des composants GnuPG
  gpgme-json     - Interface JSON pour la bibliothèque GPGME
  gpgparsemail   - Analyser un message email pour les informations OpenPGP
  gpgsm          - Gestionnaire de certificats S/MIME pour GnuPG
  gpgsplit       - Diviser un fichier de trousseaux OpenPGP en packets
  gpgtar         - Chiffrer/déchiffrer des archives tar avec GnuPG
  gpgv           - Vérifier des signatures OpenPGP sans keyring de confiance
  gpgv2          - gpgv version 2 (alias)
  gssproxy       - Proxy pour les credentials GSS-API/Kerberos (sudo)
  hydra          - Outil de force brute pour l'authentification réseau
  hydra-wizard.sh - Assistant interactif pour configurer une attaque Hydra
  iasecc-tool    - Outil pour les cartes IAS/ECC (OpenSC)
  john           - John the Ripper — casseur de mots de passe
  jcat-tool      - Outil pour les tokens JCOP (OpenSC)
  kcapi-hasher   - Calculer des hachages via l'API cryptographique du noyau (kcapi)
  keyctl         - Gérer le trousseau de clés du noyau Linux
  kbxutil        - Inspecter et exporter les trousseaux de clés KBX GnuPG
  load_policy    - Charger une politique SELinux dans le noyau (sudo)
  make-dummy-cert  - Créer un certificat SSL auto-signé factice
  matchpathcon   - Afficher le contexte SELinux attendu d'un chemin de fichier
  mokutil        - Gérer les clés MOK (Machine Owner Key) pour Secure Boot
  netkey-tool    - Outil pour les tokens NetKey (OpenSC)
  nikto          - Scanner de vulnérabilités de serveurs web
  nikto-replay   - Rejouer des scans Nikto précédents
  openpgp-tool   - Outil pour les cartes à puce OpenPGP (OpenSC)
  opensc-asn1    - Afficher des structures ASN.1 (OpenSC)
  opensc-explorer - Explorateur interactif de cartes à puce (OpenSC)
  opensc-tool    - Outil de ligne de commande pour cartes à puce (OpenSC)
  openssl        - Boîte à outils SSL/TLS et cryptographie
  openconnect    - Client VPN SSL compatible Cisco AnyConnect et GlobalProtect
  openvpn        - Client/serveur VPN open source (sudo)
  p11-kit        - Gérer les modules PKCS#11 et les certificats de confiance
  pkcs11-tool    - Accéder aux tokens PKCS#11 (cartes à puce, HSM)
  pkcs15-crypt   - Effectuer des opérations cryptographiques PKCS#15
  pkcs15-init    - Initialiser et personnaliser des cartes PKCS#15
  pkcs15-tool    - Accéder aux objets PKCS#15 sur des cartes à puce
  piv-tool       - Outil pour les cartes PIV (Personal Identity Verification)
  pyrsa-decrypt    - Déchiffrer des données avec une clé RSA (Python)
  pyrsa-decrypt-3  - Déchiffrer des données RSA (Python 3)
  pyrsa-encrypt    - Chiffrer des données avec une clé RSA (Python)
  pyrsa-encrypt-3  - Chiffrer des données RSA (Python 3)
  pyrsa-keygen     - Générer une paire de clés RSA (Python)
  pyrsa-keygen-3   - Générer une paire de clés RSA (Python 3)
  pyrsa-priv2pub   - Extraire la clé publique d'une clé privée RSA (Python)
  pyrsa-priv2pub-3 - Extraire la clé publique RSA (Python 3)
  pyrsa-sign       - Signer des données avec une clé RSA (Python)
  pyrsa-sign-3     - Signer des données RSA (Python 3)
  pyrsa-verify     - Vérifier une signature RSA (Python)
  pyrsa-verify-3   - Vérifier une signature RSA (Python 3)
  sc-hsm-tool    - Outil pour les modules SmartCard-HSM (OpenSC)
  secret-tool    - Stocker et récupérer des secrets dans le trousseau GNOME
  sefcontext_compile - Compiler un fichier de contextes SELinux en format binaire
  selabel_digest   - Calculer le condensat d'un fichier de labels SELinux
  selabel_get_digests_all_partial_matches - Obtenir tous les condensats partiels SELinux
  selabel_lookup   - Chercher le contexte SELinux d'un chemin
  selabel_lookup_best_match - Trouver la meilleure correspondance de contexte SELinux
  selabel_partial_match - Vérifier une correspondance partielle de label SELinux
  selinux_check_access - Vérifier si SELinux autorise un accès donné
  selinuxconlist   - Lister les contextes SELinux disponibles pour un utilisateur
  selinuxdefcon    - Afficher le contexte SELinux par défaut d'un utilisateur
  selinuxenabled   - Vérifier si SELinux est activé (retourne 0 si oui)
  selinuxexeccon   - Afficher le contexte SELinux d'exécution d'un programme
  semanage       - Gérer la politique SELinux (utilisateurs, ports, contextes...)
  semodule       - Gérer les modules de politique SELinux (sudo)
  semodule_expand  - Développer un paquet de module SELinux binaire
  semodule_link    - Lier des modules SELinux en un fichier de politique
  semodule_package - Créer un paquet de module SELinux
  semodule_unpackage - Extraire les composants d'un paquet de module SELinux
  sestatus       - Afficher l'état de SELinux et ses paramètres principaux
  setcap         - Définir les capabilities Linux d'un exécutable (sudo)
  setenforce     - Modifier le mode d'application SELinux (sudo)
  setfiles       - Initialiser les contextes SELinux d'une arborescence (sudo)
  setsebool      - Définir la valeur d'un booléen SELinux (sudo)
  sha1hmac       - Calculer un HMAC-SHA1 d'un fichier
  sha224hmac     - Calculer un HMAC-SHA224 d'un fichier
  sha256hmac     - Calculer un HMAC-SHA256 d'un fichier
  sha384hmac     - Calculer un HMAC-SHA384 d'un fichier
  sha512hmac     - Calculer un HMAC-SHA512 d'un fichier
  shasum         - Calculer et vérifier des empreintes SHA (Perl)
  sm3hmac        - Calculer un HMAC-SM3 d'un fichier (algorithme chinois SM3)
  sudo           - Exécuter une commande en tant que superutilisateur
  sudoedit       - Éditer un fichier de manière sécurisée via sudo
  sudoreplay     - Rejouer une session sudo enregistrée
  trust          - Gérer les certificats de confiance système (p11-kit)
  unbound-anchor - Mettre à jour l'ancre de confiance DNSSEC pour Unbound
  unshadow       - Combiner /etc/passwd et /etc/shadow pour John the Ripper
  update-ca-trust  - Mettre à jour les certificats CA de confiance du système (sudo)
  update-crypto-policies - Gérer les politiques cryptographiques système (sudo)
  validatetrans  - Valider les transitions de type SELinux
  vpnc           - Client VPN IPSec compatible Cisco (sudo)
  vpnc-disconnect - Déconnecter un tunnel VPN vpnc
  watchgnupg     - Surveiller le socket de log de GnuPG
  westcos-tool   - Outil pour les cartes WestCOS (OpenSC)


================================================================================
  DOMAINE 06 — GESTION DES DISQUES & SYSTÈMES DE FICHIERS
================================================================================
  Partitionnement, formatage, vérification, montage, LVM, RAID, quotas,
  systèmes de fichiers ext2/3/4, XFS, Btrfs, NTFS, FAT, F2FS, NILFS2...

  badblocks      - Chercher les blocs défectueux sur un périphérique bloc (sudo)
  blkdeactivate  - Désactiver les périphériques blocs actifs (sudo)
  blkdiscard     - Libérer des plages de blocs (TRIM/DISCARD) sur un SSD (sudo)
  blkid          - Afficher les identifiants (UUID, type) des périphériques blocs (sudo)
  blkmapd        - Daemon de mapping des blocs NFSv4 (sudo)
  blkpr          - Envoyer des commandes de réservation persistante à un disque (sudo)
  blkzone        - Gérer les zones d'un périphérique de zone (ZNS, SMR) (sudo)
  blockdev       - Lire ou définir les paramètres d'un périphérique bloc (sudo)
  btrfs          - Gérer des volumes et sous-volumes Btrfs (sudo)
  btrfs-convert  - Convertir un système de fichiers ext2/3/4 en Btrfs (sudo)
  btrfs-find-root  - Trouver la racine d'un système de fichiers Btrfs (sudo)
  btrfs-image    - Créer ou restaurer une image d'un système Btrfs (sudo)
  btrfs-map-logical - Afficher le mappage logique à physique de Btrfs (sudo)
  btrfs-select-super - Sélectionner un superbloc Btrfs alternatif (sudo)
  btrfsck        - Vérifier et réparer un système de fichiers Btrfs (sudo)
  btrfstune      - Modifier les paramètres d'un système de fichiers Btrfs (sudo)
  cache_check    - Vérifier les métadonnées d'un cache dm-cache (sudo)
  cache_dump     - Afficher les métadonnées d'un cache dm-cache (sudo)
  cache_metadata_size - Calculer la taille des métadonnées d'un cache dm-cache
  cache_repair   - Réparer les métadonnées d'un cache dm-cache (sudo)
  cache_restore  - Restaurer les métadonnées d'un cache dm-cache (sudo)
  cache_writeback - Vider les données d'un cache dm-cache vers l'origine (sudo)
  cfdisk         - Partitionner un disque avec une interface ncurses (sudo)
  chattr         - Modifier les attributs étendus ext2/3/4 d'un fichier
  compsize       - Afficher la taille réelle compressée de fichiers Btrfs
  composefs-info - Inspecter une image composefs
  convertquota   - Convertir les fichiers de quotas ancien vers nouveau format
  criu           - Checkpoint/Restore In Userspace (sauvegarder/restaurer processus) (sudo)
  cryptsetup     - Gérer les volumes chiffrés LUKS et dm-crypt (sudo)
  dcb            - Gérer Data Center Bridging (DCB/QoS réseau) (sudo)
  dd             - Copie bas niveau de données par blocs (lecture/écriture brute)
  ddrescue       - Copier des données depuis des disques endommagés (sudo)
  ddrescuelog    - Gérer les fichiers journaux de ddrescue
  debugfs        - Déboguer et modifier directement un système ext2/3/4 (sudo)
  defrag.f2fs    - Défragmenter un système de fichiers F2FS (sudo)
  delpart        - Supprimer la table d'une partition du noyau (sudo)
  devlink        - Gérer les instances et ports devlink (sudo)
  diskscan       - Scanner un disque pour détecter les secteurs défectueux
  dm_date        - Afficher la date de compilation de Device Mapper
  dm_zdump       - Afficher les informations de zones Device Mapper
  dmeventd       - Daemon d'événements Device Mapper (sudo)
  dmfilemapd     - Daemon de mappage de fichiers Device Mapper (sudo)
  dmidecode      - Afficher les informations DMI/SMBIOS du matériel (sudo)
  dmsetup        - Configurer les périphériques Device Mapper (sudo)
  dmstats        - Gérer les statistiques Device Mapper (sudo)
  dosfsck        - Vérifier et réparer un système de fichiers FAT (sudo)
  dosfslabel     - Lire ou définir l'étiquette d'un système FAT (sudo)
  dump-acct      - Afficher les fichiers de comptabilité de processus
  dump-utmp      - Afficher le contenu d'un fichier utmp/wtmp binaire
  dump.exfat     - Afficher les métadonnées d'un système de fichiers exFAT
  dump.f2fs      - Afficher les métadonnées d'un système de fichiers F2FS
  dumpe2fs       - Afficher les informations du superbloc ext2/3/4 (sudo)
  e2freefrag     - Afficher la fragmentation libre d'un système ext2/3/4
  e2fsck         - Vérifier et réparer un système de fichiers ext2/3/4 (sudo)
  e2image        - Créer une image d'un système de fichiers ext2/3/4 (sudo)
  e2label        - Lire ou définir l'étiquette d'un système ext2/3/4 (sudo)
  e2mmpstatus    - Afficher l'état MMP (Multiple Mount Protection) ext4
  e2undo         - Annuler la dernière opération sur un système ext2/3/4 (sudo)
  e4crypt        - Gérer le chiffrement natif ext4 (sudo)
  e4defrag       - Défragmenter un système de fichiers ext4 (sudo)
  efibootdump    - Afficher les variables de démarrage EFI
  efibootmgr     - Gérer les entrées de démarrage EFI (sudo)
  era_check      - Vérifier les métadonnées d'un dm-era (sudo)
  era_dump       - Afficher les métadonnées d'un dm-era (sudo)
  era_invalidate - Invalider les données d'un dm-era (sudo)
  era_restore    - Restaurer les métadonnées d'un dm-era (sudo)
  exfat2img      - Créer une image d'un système exFAT
  exfatlabel     - Lire ou définir l'étiquette d'un volume exFAT (sudo)
  f2fscrypt      - Gérer le chiffrement F2FS (sudo)
  f2fs_io        - Outil d'E/S pour le système de fichiers F2FS
  f2fslabel      - Lire ou définir l'étiquette d'un volume F2FS (sudo)
  fallocate      - Préallouer ou libérer de l'espace disque pour un fichier
  fatlabel       - Lire ou définir l'étiquette d'un volume FAT/exFAT (sudo)
  fdformat       - Formater à bas niveau une disquette (sudo)
  fdisk          - Partitionner un disque en mode texte (sudo)
  fibmap.f2fs    - Afficher la carte des blocs d'un fichier sur F2FS
  filefrag       - Afficher la fragmentation d'un fichier
  findfs         - Trouver un système de fichiers par étiquette ou UUID (sudo)
  findmnt        - Afficher les systèmes de fichiers montés
  flashrom       - Lire, écrire et vérifier des puces flash (BIOS/firmware) (sudo)
  fsadm          - Utilitaire de gestion des systèmes de fichiers pour LVM (sudo)
  fsck           - Vérifier et réparer un système de fichiers (générique) (sudo)
  fsck.btrfs     - Alias de vérification pour Btrfs (sudo)
  fsck.cramfs    - Vérifier un système de fichiers cramfs (sudo)
  fsck.exfat     - Vérifier et réparer un système exFAT (sudo)
  fsck.ext2      - Vérifier et réparer un système ext2 (sudo)
  fsck.ext3      - Vérifier et réparer un système ext3 (sudo)
  fsck.ext4      - Vérifier et réparer un système ext4 (sudo)
  fsck.f2fs      - Vérifier et réparer un système F2FS (sudo)
  fsck.fat       - Vérifier et réparer un système FAT (sudo)
  fsck.hfs       - Vérifier un système de fichiers HFS (sudo)
  fsck.hfsplus   - Vérifier un système de fichiers HFS+ (sudo)
  fsck.minix     - Vérifier et réparer un système de fichiers Minix (sudo)
  fsck.msdos     - Vérifier et réparer un système FAT (alias) (sudo)
  fsck.ntfs      - Vérifier un système de fichiers NTFS (sudo)
  fsck.vfat      - Vérifier et réparer un système VFAT (sudo)
  fsck.xfs       - Vérifier et réparer un système de fichiers XFS (sudo)
  fsfreeze       - Geler/dégeler un système de fichiers monté (sudo)
  fsidd          - Daemon de gestion des identifiants de systèmes de fichiers (sudo)
  fstrim         - Libérer les blocs inutilisés d'un SSD (TRIM) (sudo)
  fuser          - Identifier les processus utilisant un fichier ou socket
  getfacl        - Afficher les listes de contrôle d'accès (ACL)
  hdparm         - Configurer les paramètres des disques ATA/SATA (sudo)
  isosize        - Afficher la taille d'une image ISO 9660
  kpartx         - Créer des mappings de périphériques pour les partitions (sudo)
  ldattach       - Attacher une discipline de ligne à un port série (sudo)
  losetup        - Configurer et gérer les périphériques loopback (sudo)
  lsattr         - Afficher les attributs étendus ext2/3/4 d'un fichier
  lsblk          - Afficher les périphériques blocs sous forme d'arborescence
  lssu           - Afficher les superblocs NILFS2 en cours d'utilisation
  lvchange       - Modifier les attributs d'un volume logique LVM (sudo)
  lvconvert      - Convertir un volume logique LVM (thin, mirror, RAID) (sudo)
  lvcreate       - Créer un volume logique LVM (sudo)
  lvdisplay      - Afficher les informations d'un volume logique LVM
  lvextend       - Étendre un volume logique LVM (sudo)
  lvm            - Outil principal de gestion LVM (sudo)
  lvm_import_vdo - Importer un volume VDO dans LVM (sudo)
  lvmconfig      - Afficher ou modifier la configuration LVM
  lvmdbusd       - Daemon D-Bus pour LVM (sudo)
  lvmdevices     - Gérer le fichier de périphériques LVM (sudo)
  lvmdiskscan    - Scanner les disques pour détecter les volumes LVM (sudo)
  lvmdump        - Créer un rapport de diagnostic LVM (sudo)
  lvmpolld       - Daemon de sondage LVM pour les opérations longues (sudo)
  lvmsadc        - Collecteur de données de comptabilité LVM (sudo)
  lvmsar         - Rapport d'activité de comptabilité LVM
  lvreduce       - Réduire la taille d'un volume logique LVM (sudo)
  lvremove       - Supprimer un volume logique LVM (sudo)
  lvrename       - Renommer un volume logique LVM (sudo)
  lvresize       - Redimensionner un volume logique LVM (sudo)
  lvs            - Afficher les informations des volumes logiques LVM
  lvscan         - Scanner les volumes logiques LVM actifs (sudo)
  makedumpfile   - Créer un fichier de vidage mémoire (sudo)
  mdadm          - Gérer les arrays RAID logiciels Linux (sudo)
  mdmon          - Monitorer les arrays RAID md (sudo)
  mke2fs         - Créer un système de fichiers ext2/3/4 (sudo)
  mkdosfs        - Créer un système de fichiers FAT (sudo)
  mkdumprd       - Créer un initramfs pour kdump (sudo)
  mkfs           - Créer un système de fichiers (générique) (sudo)
  mkfs.btrfs     - Créer un système de fichiers Btrfs (sudo)
  mkfs.cramfs    - Créer un système de fichiers cramfs (sudo)
  mkfs.exfat     - Créer un système de fichiers exFAT (sudo)
  mkfs.ext2      - Créer un système de fichiers ext2 (sudo)
  mkfs.ext3      - Créer un système de fichiers ext3 (sudo)
  mkfs.ext4      - Créer un système de fichiers ext4 (sudo)
  mkfs.f2fs      - Créer un système de fichiers F2FS (sudo)
  mkfs.fat       - Créer un système de fichiers FAT (sudo)
  mkfs.hfsplus   - Créer un système de fichiers HFS+ (sudo)
  mkfs.minix     - Créer un système de fichiers Minix (sudo)
  mkfs.msdos     - Créer un système de fichiers FAT (alias) (sudo)
  mkfs.nilfs2    - Créer un système de fichiers NILFS2 (sudo)
  mkfs.ntfs      - Créer un système de fichiers NTFS (sudo)
  mkfs.udf       - Créer un système de fichiers UDF (sudo)
  mkfs.vfat      - Créer un système de fichiers VFAT (sudo)
  mkfs.xfs       - Créer un système de fichiers XFS (sudo)
  mkhomedir_helper - Créer le répertoire personnel d'un utilisateur (sudo)
  mklost+found   - Créer le répertoire lost+found d'un système ext2/3/4 (sudo)
  mkntfs         - Créer un système de fichiers NTFS (alias de mkfs.ntfs) (sudo)
  mksquashfs     - Créer une image SquashFS compressée en lecture seule (sudo)
  mkswap         - Configurer une partition ou un fichier comme espace swap (sudo)
  mkudffs        - Créer un système de fichiers UDF (sudo)
  mount          - Monter un système de fichiers (sudo)
  mount.cifs     - Monter un partage réseau CIFS/SMB (sudo)
  mount.composefs - Monter une image composefs (sudo)
  mount.ddi      - Monter une image de disque portable DDI (sudo)
  mount.fuse     - Monter un système de fichiers FUSE (sudo)
  mount.fuse.sshfs - Monter un répertoire distant via SSHFS (sudo)
  mount.fuse3    - Monter un système de fichiers FUSE v3 (sudo)
  mount.lowntfs-3g - Monter un volume NTFS avec droits restreints (sudo)
  mount.nfs      - Monter un partage NFS (sudo)
  mount.nfs4     - Monter un partage NFS version 4 (sudo)
  mount.nilfs2   - Monter un système de fichiers NILFS2 (sudo)
  mount.ntfs     - Monter un volume NTFS via ntfs-3g (sudo)
  mount.ntfs-3g  - Monter un volume NTFS avec ntfs-3g (sudo)
  mount.ntfs-fuse - Monter un volume NTFS via FUSE (sudo)
  mount.smb3     - Monter un partage SMB3 (sudo)
  mount.sshfs    - Monter un répertoire via SSH/SFTP (sudo)
  mount.vboxsf   - Monter un dossier partagé VirtualBox (sudo)
  mountpoint     - Vérifier si un répertoire est un point de montage
  mountstats     - Afficher les statistiques de montage NFS
  nilfs-clean    - Nettoyer les segments inutilisés d'un volume NILFS2 (sudo)
  nilfs-resize   - Redimensionner un système de fichiers NILFS2 (sudo)
  nilfs-tune     - Ajuster les paramètres d'un système NILFS2 (sudo)
  nilfs_cleanerd - Daemon de nettoyage NILFS2 (sudo)
  ntfs-3g        - Pilote NTFS en espace utilisateur (sudo)
  ntfs-3g.probe  - Tester si un périphérique contient un volume NTFS
  ntfscat        - Afficher le contenu d'un fichier sur un volume NTFS
  ntfsck         - Vérifier un volume NTFS (sudo)
  ntfsclone      - Cloner ou sauvegarder un volume NTFS (sudo)
  ntfscluster    - Trouver à qui appartient un cluster NTFS
  ntfscmp        - Comparer deux volumes NTFS
  ntfscp         - Copier un fichier vers un volume NTFS (sudo)
  ntfsdecrypt    - Déchiffrer des fichiers EFS sur un volume NTFS (sudo)
  ntfsdump_logfile - Afficher le journal de transactions NTFS
  ntfsfallocate  - Préallouer de l'espace sur un volume NTFS
  ntfsfix        - Corriger les erreurs de base d'un volume NTFS (sudo)
  ntfsinfo       - Afficher les informations d'un inode NTFS
  ntfslabel      - Lire ou modifier l'étiquette d'un volume NTFS (sudo)
  ntfsls         - Lister les fichiers d'un répertoire NTFS
  ntfsmftalloc   - Allouer des entrées MFT sur un volume NTFS
  ntfsmount      - Monter un volume NTFS (alias)
  ntfsmove       - Déplacer des fichiers sur un volume NTFS
  ntfsrecover    - Récupérer des données supprimées d'un volume NTFS
  ntfsresize     - Redimensionner un système de fichiers NTFS (sudo)
  ntfssecaudit   - Auditer la sécurité des fichiers sur un volume NTFS
  ntfstruncate   - Tronquer un fichier sur un volume NTFS
  ntfsundelete   - Récupérer des fichiers supprimés d'un volume NTFS
  ntfsusermap    - Créer un fichier de mappage utilisateur NTFS
  ntfswipe       - Effacer définitivement les données inutilisées d'un volume NTFS (sudo)
  nvme           - Gérer les disques NVMe (liste, info, santé) (sudo)
  parse.f2fs     - Analyser les structures internes d'un système F2FS
  parted         - Partitionner des disques (interface en ligne de commande) (sudo)
  partprobe      - Informer le noyau des changements de table de partitions (sudo)
  partx          - Lire ou modifier la table de partitions d'un disque (sudo)
  pdata_tools    - Outils pour les métadonnées dm-thin et dm-cache (sudo)
  pvchange       - Modifier les attributs d'un volume physique LVM (sudo)
  pvck           - Vérifier les métadonnées d'un volume physique LVM (sudo)
  pvcreate       - Initialiser un disque comme volume physique LVM (sudo)
  pvdisplay      - Afficher les informations d'un volume physique LVM
  pvmove         - Déplacer les données entre volumes physiques LVM (sudo)
  pvremove       - Supprimer un volume physique LVM (sudo)
  pvresize       - Redimensionner un volume physique LVM (sudo)
  pvs            - Afficher un résumé des volumes physiques LVM
  pvscan         - Scanner les volumes physiques LVM (sudo)
  quotacheck     - Vérifier l'utilisation des quotas disque (sudo)
  quotaoff       - Désactiver les quotas disque (sudo)
  quotaon        - Activer les quotas disque (sudo)
  quotastats     - Afficher les statistiques du sous-système de quotas
  quotasync      - Synchroniser les caches de quotas disque (sudo)
  raid-check     - Vérifier périodiquement l'intégrité des arrays RAID (sudo)
  raid6check     - Vérifier la parité d'un array RAID6 (sudo)
  readprofile    - Lire et afficher les données de profilage du noyau
  repquota       - Afficher un résumé des quotas disque par utilisateur (sudo)
  request-key    - Traiter les demandes de clés du noyau (sudo)
  resize.f2fs    - Redimensionner un système de fichiers F2FS (sudo)
  resize2fs      - Redimensionner un système de fichiers ext2/3/4 (sudo)
  resizepart     - Redimensionner une partition dans la table du noyau (sudo)
  sfdisk         - Partitionner un disque (mode script, non-interactif) (sudo)
  setfacl        - Définir les listes de contrôle d'accès (ACL) d'un fichier
  setquota       - Définir les quotas disque d'un utilisateur/groupe (sudo)
  skdump         - Afficher les données S.M.A.R.T. d'un disque (sudo)
  sktest         - Tester les capacités S.M.A.R.T. d'un disque (sudo)
  sload.f2fs     - Charger des données sur un volume F2FS (sudo)
  smartctl       - Contrôle S.M.A.R.T. et diagnostic des disques durs (sudo)
  smartd         - Daemon de surveillance S.M.A.R.T. des disques (sudo)
  swaplabel      - Lire ou modifier l'étiquette d'un espace swap (sudo)
  swapoff        - Désactiver un espace swap (sudo)
  swapon         - Activer un espace swap (sudo)
  thin_check     - Vérifier les métadonnées d'un pool dm-thin (sudo)
  thin_delta     - Afficher les blocs modifiés entre deux snapshots thin (sudo)
  thin_dump      - Afficher les métadonnées d'un pool dm-thin (sudo)
  thin_ls        - Lister les volumes thin dans un pool dm-thin (sudo)
  thin_metadata_pack   - Compresser les métadonnées d'un pool dm-thin (sudo)
  thin_metadata_size   - Calculer la taille des métadonnées d'un pool dm-thin
  thin_metadata_unpack - Décompresser les métadonnées d'un pool dm-thin (sudo)
  thin_repair    - Réparer les métadonnées d'un pool dm-thin (sudo)
  thin_restore   - Restaurer les métadonnées d'un pool dm-thin (sudo)
  thin_rmap      - Afficher la carte inverse d'un volume thin (sudo)
  thin_trim      - Envoyer des commandes TRIM aux blocs libres d'un pool thin (sudo)
  tune.exfat     - Modifier les paramètres d'un système de fichiers exFAT (sudo)
  tune2fs        - Ajuster les paramètres d'un système ext2/3/4 (sudo)
  udfinfo        - Afficher les informations d'un système de fichiers UDF
  udflabel       - Lire ou modifier l'étiquette d'un volume UDF (sudo)
  udisksctl      - Contrôler les périphériques de stockage via UDisks2
  umount         - Démonter un système de fichiers (sudo)
  umount.nfs     - Démonter un partage NFS (sudo)
  umount.nfs4    - Démonter un partage NFS4 (sudo)
  umount.nilfs2  - Démonter un système NILFS2 (sudo)
  umount.udisks2 - Démonter via UDisks2 (sudo)
  vgcfgbackup    - Sauvegarder la configuration des groupes de volumes LVM (sudo)
  vgcfgrestore   - Restaurer la configuration des groupes de volumes LVM (sudo)
  vgchange       - Modifier les attributs d'un groupe de volumes LVM (sudo)
  vgck           - Vérifier la cohérence d'un groupe de volumes LVM (sudo)
  vgconvert      - Convertir le format de métadonnées LVM (sudo)
  vgcreate       - Créer un groupe de volumes LVM (sudo)
  vgdisplay      - Afficher les informations d'un groupe de volumes LVM
  vgexport       - Exporter un groupe de volumes LVM (sudo)
  vgextend       - Ajouter des volumes physiques à un groupe LVM (sudo)
  vgimport       - Importer un groupe de volumes LVM exporté (sudo)
  vgimportclone  - Importer un clone d'un groupe de volumes LVM (sudo)
  vgimportdevices - Ajouter des PV d'un VG au fichier de périphériques LVM (sudo)
  vgmerge        - Fusionner deux groupes de volumes LVM (sudo)
  vgmknodes      - Créer les fichiers de périphériques pour un VG LVM (sudo)
  vgreduce       - Retirer des volumes physiques d'un groupe LVM (sudo)
  vgremove       - Supprimer un groupe de volumes LVM (sudo)
  vgrename       - Renommer un groupe de volumes LVM (sudo)
  vgs            - Afficher un résumé des groupes de volumes LVM
  vgscan         - Scanner les groupes de volumes LVM (sudo)
  vgsplit        - Diviser un groupe de volumes LVM en deux (sudo)
  wipefs         - Effacer les signatures de système de fichiers sur un périphérique (sudo)
  wrudf          - Écrire sur un disque UDF (sudo)
  xfs_admin      - Modifier les paramètres d'un système de fichiers XFS (sudo)
  xfs_bmap       - Afficher la carte des blocs d'un fichier XFS
  xfs_copy       - Copier un système de fichiers XFS (sudo)
  xfs_db         - Déboguer un système de fichiers XFS (sudo)
  xfs_estimate   - Estimer l'espace disque nécessaire pour une arborescence XFS
  xfs_freeze     - Geler/dégeler un système de fichiers XFS (sudo)
  xfs_fsr        - Réorganiser les fichiers d'un système XFS (sudo)
  xfs_growfs     - Étendre un système de fichiers XFS (sudo)
  xfs_info       - Afficher les informations d'un système de fichiers XFS
  xfs_io         - Effectuer des E/S sur un fichier ou système XFS
  xfs_logprint   - Afficher le journal d'un système de fichiers XFS (sudo)
  xfs_mdrestore  - Restaurer les métadonnées d'un système XFS depuis une image (sudo)
  xfs_metadump  - Créer une image des métadonnées d'un système XFS (sudo)
  xfs_mkfile     - Créer des fichiers de test pour XFS
  xfs_ncheck     - Lister les inodes et leurs chemins dans un système XFS
  xfs_quota      - Gérer les quotas sur un système de fichiers XFS (sudo)
  xfs_repair     - Réparer un système de fichiers XFS (sudo)
  xfs_rtcp       - Copier des fichiers vers la partition temps-réel XFS (sudo)
  xfs_spaceman   - Afficher et gérer l'espace libre d'un système XFS (sudo)
  xqmstats       - Afficher les statistiques des quotas XFS
  zramctl        - Configurer et gérer les périphériques zram (sudo)

================================================================================
  DOMAINE 07 — GESTION DES PAQUETS & MISES À JOUR
================================================================================
  Installation, mise à jour, suppression et interrogation de paquets RPM/DNF.

  appstreamcli   - Interroger la base de données AppStream (métadonnées logicielles)
  applydeltarpm  - Appliquer un delta RPM pour reconstruire un paquet RPM
  combinedeltarpm - Combiner plusieurs deltas RPM en un seul
  dnf            - Gestionnaire de paquets DNF (Dandified YUM)
  dnf-3          - DNF version 3 (compatibilité)
  dnf4           - DNF version 4
  dnf5           - DNF version 5 (nouvelle génération)
  fedora-third-party - Gérer les dépôts tiers sur Fedora
  makedeltarpm   - Créer un delta RPM entre deux versions d'un paquet RPM
  microdnf       - Version légère de DNF pour les conteneurs
  modulemd-validator - Valider un fichier modulemd (modules DNF)
  osinfo-db-export  - Exporter la base de données osinfo
  osinfo-db-import  - Importer une base de données osinfo
  osinfo-db-path    - Afficher le chemin de la base osinfo
  osinfo-db-validate - Valider une base de données osinfo
  osinfo-detect     - Détecter le système d'exploitation d'une image disque
  osinfo-install-script - Générer un script d'installation pour un OS
  osinfo-query      - Interroger la base de données osinfo
  pkcon          - Interface en ligne de commande pour PackageKit
  rpm            - Gestionnaire de paquets RPM (bas niveau)
  rpm2archive    - Convertir un paquet RPM en archive tar
  rpm2cpio       - Convertir un paquet RPM en archive cpio
  rpmdb          - Gérer la base de données RPM (sudo)
  rpmdumpheader  - Afficher les en-têtes d'un paquet RPM
  rpmkeys        - Gérer les clés GPG pour la vérification RPM
  rpmquery       - Interroger les paquets RPM (alias de rpm -q)
  rpmsort        - Trier des noms de paquets RPM par version
  rpmverify      - Vérifier l'intégrité des paquets RPM installés
  upgrade_get_document - Télécharger la documentation de mise à niveau Fedora
  yum            - Gestionnaire de paquets YUM (compatibilité avec dnf)

================================================================================
  DOMAINE 08 — GESTION DES UTILISATEURS & PERMISSIONS
================================================================================
  Création et gestion des comptes utilisateurs et groupes, contrôle
  d'accès (ACL, capabilities, sudo), gestion des mots de passe.

  addgnupghome   - Créer le répertoire .gnupg pour les utilisateurs existants
  adduser        - Créer un compte utilisateur (interface conviviale)
  authselect     - Sélectionner et configurer la source d'authentification système
  capsh          - Shell avec manipulation des capabilities Linux
  chage          - Modifier les informations d'expiration du mot de passe
  chfn           - Modifier les informations personnelles d'un utilisateur (GECOS)
  chgpasswd      - Changer les mots de passe de groupe en lot (sudo)
  chpasswd       - Changer les mots de passe de comptes en lot (sudo)
  chroot         - Exécuter une commande dans un répertoire racine différent (sudo)
  chsh           - Modifier le shell de connexion d'un utilisateur
  cvtsudoers     - Convertir des fichiers sudoers vers différents formats
  faillock       - Gérer les verrouillages de comptes après échecs d'authentification
  getcap         - Afficher les capabilities Linux d'un exécutable
  getfacl        - Afficher les listes de contrôle d'accès (ACL) d'un fichier
  getpcaps       - Afficher les capabilities Linux d'un processus
  getsubids      - Afficher les plages de sous-UID/GID d'un utilisateur
  gpasswd        - Administrer /etc/group (mots de passe de groupe)
  groupadd       - Créer un nouveau groupe (sudo)
  groupdel       - Supprimer un groupe (sudo)
  groupmems      - Gérer les membres d'un groupe (sudo)
  groupmod       - Modifier les attributs d'un groupe (sudo)
  grpck          - Vérifier la cohérence de /etc/group et /etc/gshadow (sudo)
  grpconv        - Convertir /etc/group vers /etc/gshadow (sudo)
  grpunconv      - Fusionner /etc/gshadow dans /etc/group (sudo)
  homectl        - Créer et gérer les répertoires personnels portables (systemd-homed)
  login          - Ouvrir une session utilisateur (authentification)
  mkhomedir_helper - Créer le répertoire personnel d'un utilisateur (sudo)
  newgidmap      - Configurer le mappage de GID pour les user namespaces
  newuidmap      - Configurer le mappage d'UID pour les user namespaces
  newusers       - Créer plusieurs utilisateurs depuis un fichier (sudo)
  nologin        - Shell de remplacement refusant toute connexion
  ownership      - Vérifier l'appartenance des fichiers aux paquets RPM
  pam_namespace_helper - Helper PAM pour les namespaces de répertoires
  pam_timestamp_check  - Vérifier ou effacer le timestamp d'authentification PAM
  passwd         - Modifier le mot de passe d'un compte utilisateur
  pwck           - Vérifier la cohérence de /etc/passwd et /etc/shadow (sudo)
  pwconv         - Convertir /etc/passwd vers /etc/shadow (sudo)
  pwhistory_helper - Helper pour l'historique des mots de passe PAM
  pwmake         - Générer un mot de passe aléatoire selon une politique
  pwqcheck       - Vérifier la qualité d'un mot de passe selon libpwquality
  pwqfilter      - Filtrer les mots de passe selon les critères de qualité
  pwqgen         - Générer un mot de passe respectant les critères de qualité
  pwscore        - Calculer le score de qualité d'un mot de passe
  pwunconv       - Fusionner /etc/shadow dans /etc/passwd (sudo)
  realm          - Gérer l'appartenance à un domaine Kerberos/LDAP
  runuser        - Exécuter une commande en tant qu'un autre utilisateur (sudo)
  setcap         - Définir les capabilities Linux d'un exécutable (sudo)
  setfacl        - Définir les listes de contrôle d'accès (ACL) d'un fichier
  sg             - Exécuter une commande avec un groupe différent
  sudo           - Exécuter une commande en tant que superutilisateur
  sudoedit       - Éditer un fichier de manière sécurisée via sudo
  sudoreplay     - Rejouer une session sudo enregistrée
  unix_chkpwd    - Vérifier le mot de passe Unix (helper PAM) (sudo)
  unix_update    - Mettre à jour le mot de passe Unix (helper PAM) (sudo)
  useradd        - Créer un nouveau compte utilisateur (sudo)
  userdbctl      - Interroger les bases de données utilisateurs (systemd)
  userdel        - Supprimer un compte utilisateur (sudo)
  usermod        - Modifier les attributs d'un compte utilisateur (sudo)
  users          - Afficher les noms des utilisateurs actuellement connectés
  vigr           - Éditer /etc/group et /etc/gshadow de manière sécurisée
  vipw           - Éditer /etc/passwd et /etc/shadow de manière sécurisée
  visudo         - Éditer /etc/sudoers de manière sécurisée


================================================================================
  DOMAINE 09 — JOURNAUX, AUDIT & RAPPORTS D'ERREURS (ABRT)
================================================================================
  Collecte et analyse des journaux système, gestion des crashs applicatifs
  via ABRT, audit Linux et journaux systemd.

  abrt                          - Interface principale ABRT (Automatic Bug Reporting Tool)
  abrt-action-analyze-backtrace - Analyser un backtrace de crash ABRT
  abrt-action-analyze-c         - Analyser un crash C/C++ avec ABRT
  abrt-action-analyze-ccpp-local - Analyser localement un crash C/C++ ABRT
  abrt-action-analyze-oops      - Analyser un oops noyau avec ABRT
  abrt-action-analyze-python    - Analyser un crash Python avec ABRT
  abrt-action-analyze-vmcore    - Analyser un vmcore (crash noyau) avec ABRT
  abrt-action-analyze-vulnerability - Analyser les vulnérabilités détectées par ABRT
  abrt-action-analyze-xorg      - Analyser un crash Xorg avec ABRT
  abrt-action-check-oops-for-alt-component - Vérifier l'oops noyau pour le composant alternatif
  abrt-action-check-oops-for-hw-error      - Vérifier si un oops est dû à une erreur matérielle
  abrt-action-find-bodhi-update  - Chercher une mise à jour Bodhi pour un bug ABRT
  abrt-action-generate-backtrace - Générer un backtrace depuis un core dump ABRT
  abrt-action-generate-core-backtrace - Générer un backtrace de core complet ABRT
  abrt-action-list-dsos          - Lister les bibliothèques partagées d'un crash ABRT
  abrt-action-notify             - Envoyer une notification pour un problème ABRT
  abrt-action-save-package-data  - Enregistrer les données du paquet pour ABRT
  abrt-action-trim-files         - Supprimer les fichiers inutiles d'un rapport ABRT
  abrt-auto-reporting            - Activer/désactiver le rapport automatique ABRT (sudo)
  abrt-bodhi                     - Interroger Bodhi pour les informations ABRT
  abrt-cli                       - Interface en ligne de commande pour ABRT
  abrt-dbus                      - Service D-Bus d'ABRT (sudo)
  abrt-dump-journal-core         - Extraire les core dumps du journal systemd
  abrt-dump-journal-oops         - Extraire les oops noyau du journal systemd
  abrt-dump-journal-xorg         - Extraire les crashs Xorg du journal systemd
  abrt-dump-oops                 - Extraire les oops noyau depuis /var/log/messages
  abrt-dump-xorg                 - Extraire les crashs depuis le log Xorg
  abrt-handle-upload             - Traiter les rapports ABRT uploadés (sudo)
  abrt-harvest-pstoreoops        - Collecter les oops depuis la mémoire persistante (sudo)
  abrt-harvest-vmcore            - Collecter les core dumps noyau (sudo)
  abrt-merge-pstoreoops          - Fusionner les oops pstore avec les rapports ABRT
  abrt-server                    - Serveur de traitement des rapports ABRT (sudo)
  abrt-watch-log                 - Surveiller un fichier de log pour les crashs ABRT
  abrtd                          - Daemon principal ABRT (sudo)
  aulast                         - Afficher l'historique des connexions depuis les logs d'audit
  aulastlog                      - Afficher la dernière connexion depuis les logs d'audit
  coredumpctl                    - Gérer et analyser les core dumps via systemd-coredump
  gnome-abrt                     - Interface graphique ABRT pour GNOME
  journalctl                     - Interroger et afficher le journal systemd
  logger                         - Envoyer un message au journal système (syslog)
  report-cli                     - Reporter un problème ABRT en ligne de commande
  report-gtk                     - Reporter un problème ABRT avec interface graphique
  reporter-bugzilla              - Envoyer un rapport de bug à Bugzilla depuis ABRT
  reporter-kerneloops            - Envoyer un rapport d'oops noyau depuis ABRT
  reporter-print                 - Afficher un rapport ABRT dans le terminal
  reporter-systemd-journal       - Enregistrer un rapport ABRT dans le journal systemd
  reporter-upload                - Uploader un rapport ABRT vers un serveur distant
  reporter-ureport               - Envoyer un micro-rapport ABRT à retrace.fedoraproject.org
  satyr                          - Bibliothèque et outil d'analyse de tracebacks (ABRT)

================================================================================
  DOMAINE 10 — ENVIRONNEMENT GRAPHIQUE (GNOME & GTK)
================================================================================
  Applications GNOME, outils GTK, D-Bus, sessions graphiques,
  extensions, configuration du bureau et affichage.

  adwaita-1-demo    - Démonstration des widgets Adwaita (libadwaita)
  broadwayd          - Serveur d'affichage Broadway (GTK via HTML5/WebSocket)
  chatty             - Client de messagerie instantanée (SMS, XMPP) GNOME
  colormgr           - Gérer les profils de couleurs (colord)
  dbus-binding-tool  - Générer des liaisons D-Bus depuis un XML de définition
  dbus-broker         - Implémentation haute performance du bus D-Bus (sudo)
  dbus-broker-launch  - Lanceur du broker D-Bus (sudo)
  dbus-cleanup-sockets - Nettoyer les sockets D-Bus orphelins
  dbus-daemon         - Daemon du bus de messages D-Bus (sudo)
  dbus-monitor        - Surveiller les messages D-Bus en temps réel
  dbus-run-session    - Démarrer une session D-Bus temporaire pour un processus
  dbus-send           - Envoyer un message D-Bus à un service
  dbus-test-tool      - Outil de test pour les services D-Bus
  dbus-update-activation-environment - Mettre à jour l'environnement d'activation D-Bus
  dbus-uuidgen        - Générer un UUID pour l'identifiant machine D-Bus
  desktop-file-edit   - Modifier un fichier .desktop
  desktop-file-install - Installer un fichier .desktop dans le répertoire système
  desktop-file-validate - Valider la syntaxe d'un fichier .desktop
  evince              - Lecteur de documents PDF, PostScript, DVI (GNOME)
  evince-previewer    - Prévisualisateur de documents pour GNOME
  evince-thumbnailer  - Générer des miniatures de documents pour GNOME
  gapplication        - Interagir avec les applications GApplication via D-Bus
  gcalccmd            - Calculatrice GNOME en mode ligne de commande
  gcm-import          - Importer un profil ICC dans colord
  gcm-inspect         - Inspecter les profils de couleurs du système
  gcm-picker          - Choisir une couleur avec le colour picker GNOME
  gcm-viewer          - Visualiser les profils de couleurs ICC
  gcr-viewer          - Afficher les certificats et clés cryptographiques (GCR)
  gcr-viewer-gtk4     - Afficher les certificats et clés cryptographiques (GTK4)
  gdbus               - Outil de ligne de commande D-Bus (GLib)
  gdbus-codegen       - Générer du code C depuis des définitions D-Bus XML
  gdk-pixbuf-query-loaders-64 - Reconstruire le cache des loaders GdkPixbuf 64 bits
  gdk-pixbuf-thumbnailer - Générer des miniatures d'images via GdkPixbuf
  gdm                 - Gestionnaire d'affichage GNOME (sudo)
  gdm-config          - Configurer les paramètres de GDM
  gdm-screenshot      - Prendre une capture d'écran via GDM
  gdmflexiserver      - Démarrer une nouvelle session GDM
  gio                 - Accéder aux fonctionnalités de GIO (fichiers, apps, montages...)
  gio-querymodules-64 - Reconstruire le cache des modules GIO 64 bits
  gjs                 - Interpréteur JavaScript avec liaisons GNOME
  gjs-console         - Console interactive JavaScript GNOME
  glib-compile-resources - Compiler des ressources GLib en binaire
  glib-compile-schemas   - Compiler les schémas GSettings d'une application
  glib-genmarshal        - Générer du code C pour les marshals GLib
  glib-gettextize        - Préparer un projet GLib pour la localisation gettext
  glib-mkenums           - Générer des fonctions d'énumération GLib
  glxgears            - Test de performance OpenGL (engrenages tournants)
  glxinfo             - Afficher les capacités OpenGL du système graphique
  glxinfo64           - Afficher les capacités OpenGL 64 bits
  gnome-abrt          - Interface graphique ABRT pour le bureau GNOME
  gnome-browser-connector      - Connecteur GNOME Shell pour les extensions navigateur
  gnome-browser-connector-host - Host natif du connecteur GNOME Shell
  gnome-calculator     - Calculatrice GNOME (interface graphique)
  gnome-calls          - Application d'appels téléphoniques GNOME
  gnome-characters     - Application de sélection de caractères Unicode GNOME
  gnome-chess          - Jeu d'échecs GNOME
  gnome-clocks         - Horloge mondiale, alarmes et minuteries GNOME
  gnome-connections    - Client de connexion à distance GNOME (RDP, VNC)
  gnome-contacts       - Gestionnaire de contacts GNOME
  gnome-control-center - Centre de contrôle des paramètres GNOME
  gnome-disk-image-mounter - Monter des images disque depuis GNOME
  gnome-disks          - Gestionnaire graphique de disques et partitions GNOME
  gnome-epub-thumbnailer  - Générer des miniatures d'ebooks EPUB pour GNOME
  gnome-extensions        - Gérer les extensions GNOME Shell en ligne de commande
  gnome-extensions-app    - Gestionnaire graphique des extensions GNOME Shell
  gnome-font-viewer       - Visualiser les polices de caractères installées
  gnome-help              - Documentation d'aide de GNOME
  gnome-keyring           - Daemon du trousseau de clés GNOME
  gnome-keyring-3         - Daemon du trousseau de clés GNOME (version 3)
  gnome-keyring-daemon    - Daemon principal du trousseau de clés GNOME
  gnome-logs              - Visionneuse graphique des journaux système GNOME
  gnome-mobi-thumbnailer  - Générer des miniatures d'ebooks MOBI pour GNOME
  gnome-session           - Gérer une session GNOME
  gnome-session-inhibit   - Inhiber la suspension ou l'économiseur d'écran GNOME
  gnome-session-quit      - Fermer ou redémarrer la session GNOME
  gnome-shell             - Interface principale du bureau GNOME
  gnome-shell-extension-tool  - Outil de gestion des extensions GNOME Shell
  gnome-shell-test-tool   - Outil de test interne de GNOME Shell
  gnome-sound-recorder    - Enregistreur audio GNOME
  gnome-system-monitor    - Moniteur système graphique GNOME
  gnome-text-editor       - Éditeur de texte GNOME (successeur de gedit)
  gnome-thumbnail-font    - Générer des miniatures de polices pour GNOME
  gnome-tweaks            - Modifier les paramètres avancés du bureau GNOME
  gobject-query           - Interroger la hiérarchie des types GObject
  google-oauthlib-tool    - Outil d'authentification Google OAuth (Python)
  gparted                 - Éditeur graphique de partitions (GParted)
  grdctl                  - Contrôler le serveur de bureau à distance GNOME (RDP/VNC)
  gresource               - Accéder aux ressources GLib intégrées dans les binaires
  grilo-test-ui-0.3       - Interface de test de la bibliothèque Grilo (médias)
  grl-inspect-0.3         - Inspecter les sources Grilo disponibles
  grl-launch-0.3          - Lancer des requêtes sur les sources Grilo
  gsettings               - Lire/modifier les paramètres GSettings des applications
  gsf-office-thumbnailer  - Générer des miniatures de fichiers Office (GTK)
  gsound-play             - Jouer un son système via GSound
  gst-inspect-1.0         - Inspecter les plugins et éléments GStreamer
  gst-launch-1.0          - Créer et exécuter des pipelines GStreamer
  gst-stats-1.0           - Afficher les statistiques d'un pipeline GStreamer
  gst-transcoder-1.0      - Transcoder des fichiers multimédia avec GStreamer
  gst-typefind-1.0        - Détecter le type d'un flux multimédia avec GStreamer
  gtk-launch              - Lancer une application GTK depuis la ligne de commande
  gtk-query-immodules-3.0-64 - Reconstruire le cache des méthodes d'entrée GTK3 64 bits
  gtk-update-icon-cache   - Mettre à jour le cache d'icônes GTK
  gtk4-broadwayd          - Serveur d'affichage Broadway pour GTK4 (HTML5)
  gtk4-launch             - Lancer une application GTK4 depuis la ligne de commande
  gtk4-update-icon-cache  - Mettre à jour le cache d'icônes GTK4
  inkscape                - Éditeur de graphiques vectoriels SVG (Inkscape)
  jami                    - Client de communication sécurisé et décentralisé
  loupe                   - Visionneuse d'images GNOME (successeur de Eye of GNOME)
  malcontent-control      - Contrôle parental pour les comptes GNOME
  mutter                  - Gestionnaire de fenêtres et compositeur de GNOME Shell
  nautilus                - Gestionnaire de fichiers GNOME (Files)
  nautilus-autorun-software - Gérer l'exécution automatique de logiciels (GNOME)
  notify-send             - Envoyer une notification du bureau
  orca                    - Lecteur d'écran pour les personnes malvoyantes (GNOME)
  ptyxis                  - Émulateur de terminal moderne pour GNOME
  purple-client-example   - Exemple de client pour libpurple (Pidgin)
  purple-remote           - Contrôler Pidgin/libpurple à distance via D-Bus
  purple-send             - Envoyer un message via Pidgin/libpurple
  purple-send-async       - Envoyer un message asynchrone via libpurple
  purple-url-handler      - Gérer les URLs de protocoles de messagerie (libpurple)
  scp-dbus-service        - Service D-Bus pour le daemon SCP (Screen Cast Protocol)
  startx                  - Démarrer une session X Window System
  sushi                   - Prévisualisateur rapide de fichiers pour GNOME
  switcherooctl           - Contrôler la sélection de GPU pour les systèmes dual-GPU
  toolbox                 - Gérer des environnements de développement en conteneurs
  tracker3                - Indexeur de fichiers et moteur de recherche GNOME
  tracker3-daemon         - Daemon principal de l'indexeur Tracker3
  tracker3-endpoint       - Créer un endpoint SPARQL Tracker3
  tracker3-export         - Exporter les données de Tracker3 en RDF/Turtle
  tracker3-extract        - Extraire les métadonnées d'un fichier avec Tracker3
  tracker3-help           - Afficher l'aide de Tracker3
  tracker3-import         - Importer des données RDF dans Tracker3
  tracker3-index          - Indexer manuellement des fichiers avec Tracker3
  tracker3-info           - Afficher les métadonnées indexées d'un fichier
  tracker3-reset          - Réinitialiser la base de données Tracker3
  tracker3-search         - Rechercher des fichiers via l'index Tracker3
  tracker3-sparql         - Exécuter des requêtes SPARQL sur la base Tracker3
  tracker3-sql            - Exécuter des requêtes SQL sur la base Tracker3
  tracker3-status         - Afficher le statut d'indexation de Tracker3
  tracker3-tag            - Gérer les tags des fichiers dans Tracker3
  update-desktop-database - Mettre à jour la base de données des types MIME des applications
  update-mime-database    - Mettre à jour la base de données des types MIME
  vlock                   - Verrouiller la console ou le terminal courant
  WebKitWebDriver         - Driver WebKit pour l'automatisation de navigateur
  wnck-urgency-monitor    - Surveiller les fenêtres urgentes avec libwnck
  xdg-dbus-proxy          - Proxy D-Bus pour les applications sandboxées (Flatpak)
  xdg-desktop-icon        - Gérer les icônes du bureau (XDG)
  xdg-desktop-menu        - Gérer les entrées du menu d'applications (XDG)
  xdg-email               - Ouvrir le client email avec un destinataire ou sujet
  xdg-icon-resource       - Installer des icônes dans le thème d'icônes (XDG)
  xdg-mime                - Gérer les associations de types MIME (XDG)
  xdg-open                - Ouvrir un fichier ou URL avec l'application par défaut
  xdg-screensaver         - Contrôler l'économiseur d'écran (XDG)
  xdg-settings            - Gérer les paramètres XDG (navigateur, email par défaut...)
  xdg-user-dir            - Afficher un répertoire utilisateur XDG
  xdg-user-dirs-gtk-update - Mettre à jour les répertoires utilisateur XDG (GTK)
  xdg-user-dirs-update    - Mettre à jour les répertoires utilisateur XDG
  xdriinfo                - Afficher les informations du driver DRI OpenGL
  xhost                   - Contrôler l'accès au serveur X
  xinit                   - Initialiser une session X Window System
  xkbcomp                 - Compiler les descriptions clavier XKB
  xmodmap                 - Modifier les mappings de touches X
  xprop                   - Afficher les propriétés des fenêtres X
  xrdb                    - Gérer la base de données de ressources X (Xresources)
  xsel                    - Manipuler le presse-papiers X en ligne de commande
  Xwayland                - Serveur X sous Wayland (compatibilité applications X11)
  yelp                    - Visionneuse d'aide GNOME (documentation)


================================================================================
  DOMAINE 11 — MULTIMÉDIA — AUDIO & VIDÉO
================================================================================
  Lecture, enregistrement, conversion de fichiers audio/vidéo.
  Serveurs de son (PipeWire, ALSA, JACK), codecs, MIDI.

  aconnect       - Connecter/déconnecter des ports ALSA MIDI
  alsa-info.sh   - Collecter les informations ALSA pour le débogage
  alsactl        - Contrôler le daemon ALSA (sudo)
  alsaloop       - Créer une boucle audio ALSA entre une entrée et une sortie
  alsamixer      - Mélangeur audio ALSA en mode texte interactif (ncurses)
  alsaunmute     - Désactiver le muet sur tous les canaux ALSA
  amidi          - Envoyer et recevoir des messages MIDI via ALSA
  amixer         - Contrôler le mélangeur ALSA en ligne de commande
  amuFormat.sh   - Formater les unités AMU pour les tests ALSA
  aplay          - Lire des fichiers audio WAV/PCM avec ALSA
  aplaymidi      - Lire des fichiers MIDI avec ALSA
  arecord        - Enregistrer de l'audio avec ALSA (WAV/PCM)
  arecordmidi    - Enregistrer des données MIDI avec ALSA
  aseqdump       - Afficher les événements ALSA MIDI en temps réel
  aseqnet        - Client/serveur ALSA MIDI sur réseau TCP
  aseqsend       - Envoyer des événements MIDI via ALSA Sequencer
  aserver        - Serveur de son ALSA
  avinfo         - Afficher les informations d'un fichier AV (libavformat)
  axfer          - Transfert de données audio ALSA (remplace aplay/arecord)
  bs2bconvert    - Convertir des fichiers audio avec le filtre BS2B (crossfeed)
  bs2bstream     - Appliquer le filtre BS2B en flux continu
  callaudiocli   - Contrôler le daemon callaudio (appels GNOME)
  callaudiod     - Daemon de gestion audio pour les appels téléphoniques GNOME
  cdda-player    - Lire des CD audio en ligne de commande
  cd-paranoia    - Extraire les pistes d'un CD audio avec correction d'erreurs
  dvcont         - Contrôler un caméscope DV via FireWire
  espeak-ng      - Synthétiseur vocal (Text-to-Speech) en ligne de commande
  ffmpeg         - Convertir, enregistrer et diffuser des fichiers audio/vidéo
  ffplay         - Lecteur multimédia en ligne de commande (FFmpeg)
  ffprobe        - Analyser et afficher les informations d'un fichier multimédia
  fidentify      - Identifier le format d'un fichier image/vidéo
  flite          - Synthétiseur vocal léger (Festival Lite TTS)
  flite_cmu_time_awb  - Voix CMU Time AWB pour flite
  flite_cmu_us_awb    - Voix CMU US AWB pour flite
  flite_cmu_us_kal    - Voix CMU US KAL pour flite
  flite_cmu_us_kal16  - Voix CMU US KAL16 pour flite
  flite_cmu_us_rms    - Voix CMU US RMS pour flite
  flite_cmu_us_slt    - Voix CMU US SLT pour flite
  flite_time          - Dire l'heure avec flite
  ges-launch-1.0      - Lancer des projets GES (GStreamer Editing Services)
  gupnp-dlna-info-2.0     - Analyser les profils DLNA d'un fichier multimédia
  gupnp-dlna-ls-profiles-2.0 - Lister les profils DLNA disponibles
  jackd          - Daemon JACK Audio Connection Kit (son temps-réel faible latence)
  moggsplit      - Diviser un flux Ogg en pistes séparées
  mpris-proxy    - Proxy MPRIS pour les lecteurs sans support MPRIS natif
  mupdf          - Visionneuse légère de PDF, XPS et ebooks
  mupdf-gl       - Visionneuse MuPDF avec accélération OpenGL
  mupdf-x11      - Visionneuse MuPDF pour X11
  mupdf-x11-curl - Visionneuse MuPDF X11 avec support réseau curl
  muraster        - Rastériser des documents PDF avec MuPDF en ligne de commande
  mutagen-inspect - Inspecter les tags/métadonnées d'un fichier audio
  mutagen-pony    - Outil de test pour Mutagen (bibliothèque de tags audio)
  mutool          - Outil ligne de commande MuPDF (clean, info, merge, pages...)
  nhlt-dmic-info  - Afficher les informations du DMIC défini dans NHLT (ACPI)
  openal-info     - Afficher les informations et extensions OpenAL disponibles
  orc-bugreport   - Générer un rapport de bug pour la bibliothèque ORC
  pipewire        - Serveur de son et de vidéo PipeWire
  pipewire-aes67  - Module PipeWire pour le transport audio AES67 (réseau)
  pipewire-avb    - Module PipeWire pour AVB (Audio Video Bridging)
  pipewire-pulse  - Couche de compatibilité PulseAudio pour PipeWire
  pipewire-vulkan - Module PipeWire pour le traitement audio via Vulkan
  pw-cat         - Lire ou enregistrer des fichiers audio avec PipeWire
  pw-cli         - Interface en ligne de commande pour PipeWire
  pw-config      - Afficher la configuration de PipeWire
  pw-container   - Créer des conteneurs de nœuds PipeWire
  pw-dot         - Générer un graphe DOT de la topologie PipeWire
  pw-dsdplay     - Lire des fichiers DSD (audio haute résolution) avec PipeWire
  pw-dump        - Afficher l'état interne de PipeWire en JSON
  pw-encplay     - Lire des fichiers audio encodés avec PipeWire
  pw-inspector   - Inspecter les nœuds et ports PipeWire
  pw-link        - Créer ou supprimer des liens entre ports PipeWire
  pw-loopback    - Créer une boucle audio dans PipeWire
  pw-metadata    - Gérer les métadonnées des objets PipeWire
  pw-mididump    - Afficher les événements MIDI traités par PipeWire
  pw-midiplay    - Lire des fichiers MIDI avec PipeWire
  pw-midirecord  - Enregistrer des données MIDI avec PipeWire
  pw-mon         - Surveiller les événements PipeWire en temps réel
  pw-play        - Lire un fichier audio avec PipeWire
  pw-profiler    - Profiler les performances du graphe PipeWire
  pw-record      - Enregistrer de l'audio avec PipeWire
  pw-reserve     - Réserver un périphérique audio D-Bus pour PipeWire
  pw-top         - Moniteur de performance PipeWire en temps réel
  rhythmbox      - Lecteur de musique GNOME (bibliothèque, podcasts, radio)
  rhythmbox-client - Contrôler Rhythmbox depuis la ligne de commande
  rubberband     - Modifier le tempo ou la hauteur d'un fichier audio
  rubberband-r3  - Modifier tempo/hauteur audio avec le moteur R3 (qualité supérieure)
  soundstretch   - Modifier la vitesse, le tempo et la hauteur d'un fichier audio
  spa-acp-tool   - Configurer les profils ACP/UCM ALSA via SPA (PipeWire)
  spa-inspect    - Inspecter les plugins et objets SPA (PipeWire)
  spa-json-dump  - Afficher les propriétés SPA en format JSON
  spa-monitor    - Surveiller les événements d'un plugin SPA
  spa-resample   - Convertir la fréquence d'échantillonnage d'un fichier audio
  speak-ng       - Alias de espeak-ng (synthèse vocale)
  speaker-test   - Tester les haut-parleurs avec un signal de test ALSA
  speech-dispatcher - Dispatcher de synthèse vocale (interface universelle TTS)
  wavpack        - Compresser des fichiers audio en format WavPack
  wireplumber    - Gestionnaire de sessions et de politiques pour PipeWire
  wpctl          - Contrôler WirePlumber (volume, périphériques, profils)
  wpexec         - Exécuter un script Lua dans WirePlumber
  wvgain         - Analyser et appliquer ReplayGain aux fichiers WavPack
  wvtag          - Lire/modifier les tags d'un fichier WavPack
  wvunpack       - Décompresser des fichiers WavPack
  yt-dlp         - Télécharger des vidéos depuis YouTube et de nombreux sites

================================================================================
  DOMAINE 12 — IMPRESSION & ACCESSIBILITÉ
================================================================================
  Gestion des imprimantes (CUPS), braille (brltty), lecteurs d'écran.

  brltty         - Daemon de support des afficheurs braille
  brltty-atb     - Analyser les tables d'affichage ATB de BRLTTY
  brltty-cldr    - Outil de données de locale CLDR pour BRLTTY
  brltty-clip    - Accéder au presse-papiers de BRLTTY
  brltty-config.sh - Script de configuration de BRLTTY
  brltty-ctb     - Analyser les tables de contraction braille de BRLTTY
  brltty-genkey  - Générer des clés d'authentification pour BRLTTY
  brltty-hid     - Interagir avec les périphériques HID braille de BRLTTY
  brltty-ktb     - Analyser les tables de touches de BRLTTY
  brltty-lscmds  - Lister les commandes BRLTTY disponibles
  brltty-lsinc   - Lister les fichiers inclus dans une table BRLTTY
  brltty-mkuser  - Créer un compte utilisateur BRLTTY (sudo)
  brltty-morse   - Produire un signal Morse via BRLTTY
  brltty-prologue.bash - Script d'initialisation bash pour BRLTTY
  brltty-prologue.lua  - Script d'initialisation Lua pour BRLTTY
  brltty-prologue.sh   - Script d'initialisation sh pour BRLTTY
  brltty-prologue.tcl  - Script d'initialisation Tcl pour BRLTTY
  brltty-setcaps - Définir les capabilities Linux pour BRLTTY
  brltty-term    - Afficher les informations de terminal pour BRLTTY
  brltty-trtxt   - Translittérer du texte avec les tables BRLTTY
  brltty-ttb     - Analyser les tables de texte braille de BRLTTY
  brltty-ttysize - Afficher la taille du terminal pour BRLTTY
  brltty-tune    - Jouer des mélodies avec BRLTTY
  cancel         - Annuler un travail d'impression (générique)
  cancel.cups    - Annuler un travail d'impression CUPS
  cups-browsed   - Daemon CUPS de découverte des imprimantes réseau (sudo)
  cups-calibrate - Calibrer une imprimante (outil CUPS)
  cups-genppd.5.3 - Générer des fichiers PPD pour Gutenprint
  cups-genppdupdate - Mettre à jour les fichiers PPD Gutenprint
  cupsaccept     - Accepter les travaux d'une imprimante CUPS (sudo)
  cupsctl        - Afficher ou modifier la configuration de CUPS (sudo)
  cupsd          - Daemon du serveur d'impression CUPS (sudo)
  cupsdisable    - Désactiver une imprimante CUPS (sudo)
  cupsenable     - Activer une imprimante CUPS (sudo)
  cupsfilter     - Convertir un fichier via les filtres CUPS
  cupsreject     - Rejeter les nouveaux travaux d'une imprimante CUPS (sudo)
  cupstestppd    - Valider la syntaxe d'un fichier PPD CUPS
  driverless     - Découvrir les imprimantes IPP Everywhere sans pilote
  driverless-fax - Découvrir les périphériques de fax sans pilote
  escputil       - Utilitaire pour les imprimantes Epson (entretien, nettoyage)
  file2brl       - Convertir un fichier en braille (liblouis)
  foomatic-hash  - Calculer l'empreinte d'un fichier PPD pour foomatic
  foomatic-rip   - Filtrer d'impression universel pour foomatic-db
  ipp-usb        - Daemon IPP-over-USB pour imprimantes sans pilote (sudo)
  ippfind        - Découvrir les imprimantes et services IPP/DNS-SD sur le réseau
  ipptool        - Envoyer des requêtes IPP et tester des imprimantes réseau
  lp             - Imprimer des fichiers ou modifier des travaux d'impression
  lp.cups        - Imprimer des fichiers (version CUPS)
  lpadmin        - Configurer les imprimantes et classes CUPS (sudo)
  lpc            - Contrôler la file d'impression (générique)
  lpc.cups       - Contrôler la file d'impression CUPS
  lpinfo         - Lister les pilotes et périphériques disponibles dans CUPS (sudo)
  lpmove         - Déplacer un travail d'impression vers une autre imprimante (sudo)
  lpoptions      - Afficher ou modifier les options d'impression par défaut
  lpq            - Afficher l'état de la file d'impression
  lpq.cups       - Afficher l'état de la file d'impression CUPS
  lpr            - Envoyer un fichier à l'impression
  lpr.cups       - Envoyer un fichier à l'impression (CUPS)
  lprm           - Supprimer un travail de la file d'impression
  lprm.cups      - Supprimer un travail de la file d'impression CUPS
  lpstat         - Afficher le statut des imprimantes et travaux
  lpstat.cups    - Afficher le statut des imprimantes et travaux CUPS
  mpage          - Imprimer plusieurs pages sur une feuille (N-up)
  orca           - Lecteur d'écran pour les personnes malvoyantes (GNOME)
  paps           - Convertir du texte UTF-8 en PostScript (impression Unicode)
  speech-dispatcher - Dispatcher universel de synthèse vocale
  umax_pp        - Communiquer avec les scanners Umax Astra via port parallèle

================================================================================
  DOMAINE 13 — LaTeX, TeX & PUBLICATION
================================================================================
  Compilation LaTeX/TeX, conversion de formats, gestion des fontes TeX,
  outils de publication, prévisualisation PDF.

  afm2tfm        - Convertir une fonte AFM en fonte TFM pour TeX
  authorindex    - Créer un index d'auteurs pour LaTeX
  biber          - Processeur de bibliographie BibLaTeX (moderne)
  biblex         - Analyseur lexical pour les fichiers BibTeX
  bibparse       - Analyser les fichiers BibTeX
  bibtex         - Processeur de bibliographie traditionnel BibTeX
  cachepic       - Mettre en cache les images incluses dans un document LaTeX
  chartex        - Extraire les caractères spéciaux d'un fichier LaTeX
  depythontex    - Supprimer les dépendances PythonTeX d'un document LaTeX
  dvilualatex    - Compiler LaTeX vers DVI avec LuaTeX
  dvilualatex-dev - Version de développement de dvilualatex
  dviluatex      - Compiler TeX vers DVI avec LuaTeX (bas niveau)
  dvigif         - Convertir un fichier DVI en GIF animé
  dvipdfm        - Convertir un fichier DVI en PDF (ancienne version)
  dvipdfmx       - Convertir un fichier DVI en PDF (version étendue)
  dvipdft        - Convertir DVI en PDF avec thumbnails
  dvipng         - Convertir des pages DVI en images PNG
  dvips          - Convertir un fichier DVI en PostScript
  dvisvgm        - Convertir un fichier DVI en SVG
  ebb            - Extraire le bounding box d'une image (LaTeX)
  eps2eps        - Normaliser un fichier EPS avec Ghostscript
  epspdf         - Convertir entre EPS, PS et PDF
  epspdftk       - Interface graphique Tcl/Tk pour epspdf
  epstopdf       - Convertir un fichier EPS en PDF
  etex           - Compilateur e-TeX (extension de TeX original)
  exceltex       - Inclure des données Excel dans des documents LaTeX
  extractbb      - Extraire le bounding box d'une image pour LaTeX
  fig4latex      - Inclure des figures XFig dans des documents LaTeX
  fmtutil        - Gérer les formats TeX (créer, recréer)
  fmtutil-sys    - Gérer les formats TeX au niveau système (sudo)
  fmtutil-user   - Gérer les formats TeX au niveau utilisateur
  generate-fmtutilcnf - Générer le fichier fmtutil.cnf (sudo)
  gftodvi        - Convertir une fonte GF en fichier DVI pour prévisualisation
  gftopk         - Convertir une fonte GF en fonte PK compressée
  gftype         - Afficher le contenu d'un fichier de fonte GF
  ghostscript    - Interpréteur PostScript/PDF Ghostscript
  groff          - Formater des documents troff/groff vers PS, PDF, texte...
  grops          - Pilote PostScript pour groff
  grotty         - Pilote terminal pour groff (sortie texte)
  gneqn          - Préprocesseur d'équations GNU (version groff)
  gnroff         - Formatter de texte GNU (version groff de nroff)
  gs             - Interpréteur Ghostscript (alias)
  gsbj           - Ghostscript pour imprimantes BubbleJet
  gsdj           - Ghostscript pour imprimantes DeskJet
  gsdj500        - Ghostscript pour imprimantes DeskJet 500
  gslj           - Ghostscript pour imprimantes LaserJet
  gslp           - Ghostscript pour impression générique
  gsftopk        - Convertir une fonte Ghostscript en fonte PK pour TeX
  gsnd           - Ghostscript sans pilote de fenêtrage
  gsoelim        - Préprocesseur .so pour groff
  gtroff         - Formater des documents troff (version GNU)
  htlatex        - Convertir un document LaTeX en HTML (tex4ht)
  htmex          - Convertir un document TeX en HTML avec MathJax
  httex          - Convertir un document TeX en HTML (tex4ht)
  httexi         - Convertir un document Texinfo en HTML (tex4ht)
  htxelatex      - Convertir un document XeLaTeX en HTML (tex4ht)
  htxetex        - Convertir un document XeTeX en HTML (tex4ht)
  hyperxmp-add-bytecount - Ajouter le compteur d'octets XMP aux fichiers PDF
  inimf          - Initialiser METAFONT (créer le format initial)
  initex         - Initialiser TeX (créer le format initial)
  kpseaccess     - Vérifier les permissions d'accès aux fichiers kpathsea
  kpsereadlink   - Lire un lien symbolique via kpathsea
  kpsestat       - Afficher les informations stat via kpathsea
  kpsewhich      - Trouver un fichier dans l'arborescence TeX (kpathsea)
  l3build        - Système de build pour les paquets LaTeX3
  l4p-tmpl       - Template LaTeX pour l'outil l4p
  latex          - Compilateur LaTeX (génère DVI)
  latex-dev      - Version de développement de LaTeX
  luacsplain     - Plain TeX avec extensions LuaTeX (csplain)
  luahbtex       - Compilateur LuaTeX avec support HarfBuzz
  lualatex       - Compilateur LuaLaTeX (LaTeX avec moteur LuaTeX)
  lualatex-dev   - Version de développement de LuaLaTeX
  luaotfload-tool - Gérer la base de données des fontes OTF pour LuaLaTeX
  luatex         - Compilateur LuaTeX (TeX avec interpréteur Lua intégré)
  lwarpmk        - Convertir des documents LaTeX en HTML/EPUB
  make4ht        - Système de build pour tex4ht (conversion LaTeX vers HTML)
  makeglossaries - Créer un glossaire dans un document LaTeX
  makeglossaries-lite - Version légère de makeglossaries
  makeindex      - Créer un index dans un document LaTeX
  mathspic       - Créer des images mathématiques pour LaTeX
  mf             - Compilateur METAFONT (création de fontes TeX)
  mf-nowin       - METAFONT sans interface graphique
  mft            - Afficher un source METAFONT de manière formatée
  mk4ht          - Lancer tex4ht pour la conversion LaTeX vers HTML
  mktexfmt       - Créer un format TeX (pdflatex, lualatex...)
  mktexlsr       - Mettre à jour la base de données ls-R de kpathsea
  mktexmf        - Créer un fichier source METAFONT manquant
  mktexpk        - Créer une fonte bitmap PK pour TeX
  mktextfm       - Créer une fonte TFM manquante pour TeX
  mptopdf        - Convertir une sortie MetaPost en PDF
  neqn           - Formater des équations pour les terminaux (troff)
  nroff          - Formater des documents troff pour les terminaux
  pagelayoutapi  - Outil d'API de mise en page (TeX/LaTeX)
  pandoc         - Convertir des documents entre différents formats
  pandoc-lua     - Exécuter un script Lua dans l'environnement Pandoc
  pdf2dsc        - Convertir un PDF en fichier DSC (description structurée)
  pdf2ps         - Convertir un PDF en PostScript avec Ghostscript
  pdfannotextractor - Extraire les annotations d'un fichier PDF (LaTeX)
  pdfatfi        - Archiver et inclure des fichiers PDF (LaTeX)
  pdfattach      - Attacher des fichiers à un PDF (poppler)
  pdfcrop        - Rogner les marges d'un fichier PDF
  pdfdetach      - Extraire les pièces jointes d'un PDF (poppler)
  pdfetex        - Compilateur pdfTeX (ancien alias)
  pdffonts       - Lister les fontes d'un fichier PDF (poppler)
  pdfimages      - Extraire les images d'un fichier PDF (poppler)
  pdfinfo        - Afficher les métadonnées d'un fichier PDF (poppler)
  pdflatex       - Compilateur PDFLaTeX (LaTeX générant directement du PDF)
  pdflatex-dev   - Version de développement de PDFLaTeX
  pdfpc          - Présentateur de fichiers PDF avec notes et minuterie
  pdfseparate    - Séparer les pages d'un PDF en fichiers individuels (poppler)
  pdfsig         - Signer ou vérifier les signatures numériques d'un PDF
  pdftex         - Compilateur pdfTeX (TeX générant directement du PDF)
  pdftocairo     - Convertir des PDF en PNG, PS, EPS, SVG via Cairo (poppler)
  pdftohtml      - Convertir un PDF en HTML (poppler)
  pdftoppm       - Convertir des pages PDF en images PPM/PNG/JPEG (poppler)
  pdftops        - Convertir un PDF en PostScript (poppler)
  pdftotext      - Extraire le texte d'un fichier PDF (poppler)
  pdfunite       - Fusionner plusieurs fichiers PDF en un seul (poppler)
  perltex        - Utiliser Perl dans les documents LaTeX
  pf2afm         - Convertir une fonte PFB en AFM (Ghostscript)
  pfbtopfa       - Convertir une fonte PFB en PFA (ASCII)
  pktogf         - Convertir une fonte PK en fonte GF (TeX)
  pktype         - Afficher le contenu d'un fichier de fonte PK (TeX)
  pn2pdf         - Convertir un fichier PN en PDF
  potrace        - Convertir des images bitmap en vecteurs SVG/EPS/PDF
  pphs           - Préprocesseur de macro pour TeX
  printafm       - Afficher les métriques AFM d'une fonte Ghostscript
  ps2ascii       - Extraire le texte d'un fichier PostScript ou PDF
  ps2epsi        - Convertir un PS en EPS avec aperçu EPSI (Ghostscript)
  ps2pdf         - Convertir un fichier PostScript en PDF (Ghostscript)
  ps2pdf12       - Convertir un PS en PDF 1.2 (Acrobat 3)
  ps2pdf13       - Convertir un PS en PDF 1.3 (Acrobat 4)
  ps2pdf14       - Convertir un PS en PDF 1.4 (Acrobat 5)
  ps2pdfwr       - Convertir un PS en PDF sans compresser (pour édition)
  ps2ps          - Normaliser un fichier PostScript avec Ghostscript
  ps2ps2         - Normaliser un PS vers PS niveau 2
  repstopdf      - Convertir un fichier EPS en PDF (alias de epstopdf)
  rpdfcrop       - Rogner les marges d'un PDF (variante Ruby)
  rungs          - Lancer Ghostscript avec des arguments adaptés
  simpdftex      - Simplifier la compilation PDFTeX
  splitindex     - Diviser un index LaTeX en plusieurs sous-index
  svn-multi      - Intégrer les informations SVN dans un document LaTeX
  t4ht           - Post-processeur tex4ht pour les fichiers HTML
  tex            - Compilateur TeX original (Knuth)
  tex4ht         - Convertir LaTeX en HTML/XML/ODF
  texhash        - Mettre à jour la base de données kpathsea (alias de mktexlsr)
  texlua         - Interpréteur Lua intégré à LuaTeX
  texluac        - Compilateur de bytecode Lua pour LuaTeX
  textestvis     - Visualiser les résultats des tests LaTeX
  thumbpdf       - Créer des miniatures PDF pour pdftex
  tikztosvg      - Convertir du code TikZ en SVG
  tlmgr          - Gestionnaire de paquets TeX Live
  troff          - Formatateur de documents troff (bas niveau)
  updmap         - Mettre à jour les maps de fontes TeX (utilisateur)
  updmap-sys     - Mettre à jour les maps de fontes TeX (système, sudo)
  updmap-user    - Mettre à jour les maps de fontes TeX (utilisateur)
  webquiz        - Créer des quiz web interactifs depuis LaTeX
  xdvi           - Visualiser des fichiers DVI sous X11
  xdvi-xaw       - Visualiser des fichiers DVI sous X11 (version Xaw)
  xdvipdfmx      - Convertir XeTeX DVI en PDF
  xelatex        - Compilateur XeLaTeX (support Unicode et fontes système)
  xelatex-dev    - Version de développement de XeLaTeX
  xelatex-unsafe - XeLaTeX sans restrictions de sécurité shell-escape
  xetex          - Compilateur XeTeX (TeX avec support Unicode/OTF natif)
  xetex-unsafe   - XeTeX sans restrictions de sécurité shell-escape
  xhlatex        - Convertir XeLaTeX en HTML via tex4ht


================================================================================
  DOMAINE 14 — OUTILS DE DÉVELOPPEMENT & DÉBOGAGE
================================================================================
  Compilateurs, débogueurs, profileurs, outils binaires, langages de script.

  addr2line      - Convertir une adresse de code en nom de fichier et numéro de ligne
  analyseplugin  - Analyser un plugin LADSPA (architecture et interfaces)
  animate        - Créer des animations depuis des images (ImageMagick)
  applyplugin    - Appliquer un plugin LADSPA à un fichier audio
  as             - Assembleur GNU (GNU Assembler)
  callgrind_annotate - Annoter les résultats de profilage Callgrind (Valgrind)
  callgrind_control  - Contrôler un programme profileé par Callgrind
  c++filt        - Démêler les noms C++ ou Java (name demangling)
  cg_annotate    - Annoter les résultats de profilage Cachegrind (Valgrind)
  cg_diff        - Comparer deux fichiers de résultats Cachegrind
  cg_merge       - Fusionner plusieurs fichiers de résultats Cachegrind
  code           - Éditeur de code Visual Studio Code
  compare        - Comparer deux images et afficher les différences (ImageMagick)
  composite      - Combiner des images en les superposant (ImageMagick)
  conjure        - Interpréter et exécuter des scripts MSL ImageMagick
  convert        - Convertir et manipuler des images (ImageMagick)
  cpp            - Préprocesseur C (GNU CPP)
  cpp2html       - Convertir du code C/C++ en HTML coloré
  ctags          - Générer un fichier de tags pour naviguer dans le code source
  cutter-re      - Décompilateur et désassembleur graphique (Cutter/Rizin)
  debuginfod-find  - Trouver les informations de debug via debuginfod
  display        - Afficher une image dans une fenêtre X11 (ImageMagick)
  dltest         - Tester le chargement de bibliothèques dynamiques
  dwp            - Outil DWARF Package (combiner des fichiers .dwo)
  elfedit        - Modifier les en-têtes d'un fichier ELF
  eu-addr2line   - Convertir une adresse en fichier/ligne (elfutils)
  eu-ar          - Gestionnaire d'archives statiques (elfutils)
  eu-elfclassify - Classifier un fichier ELF (elfutils)
  eu-elfcmp      - Comparer deux fichiers ELF (elfutils)
  eu-elfcompress - Compresser/décompresser les sections ELF (elfutils)
  eu-elflint     - Vérifier la conformité d'un fichier ELF (elfutils)
  eu-findtextrel - Trouver les relocalisations de texte dans un ELF (elfutils)
  eu-make-debug-archive - Créer une archive de debug (elfutils)
  eu-nm          - Lister les symboles d'un fichier objet (elfutils)
  eu-objdump     - Désassembler et afficher les informations ELF (elfutils)
  eu-ranlib      - Mettre à jour l'index d'une archive statique (elfutils)
  eu-readelf     - Afficher les informations d'un fichier ELF (elfutils)
  eu-size        - Afficher les tailles des sections ELF (elfutils)
  eu-srcfiles    - Lister les fichiers sources d'un fichier ELF (elfutils)
  eu-stack       - Afficher les traces de pile des threads (elfutils)
  eu-stacktrace  - Générer les traces de pile (elfutils)
  eu-strings     - Afficher les chaînes de caractères d'un binaire (elfutils)
  eu-strip       - Supprimer les informations de debug d'un ELF (elfutils)
  eu-unstrip     - Ajouter les informations de debug dans un ELF (elfutils)
  eutp           - Extraire/insérer du code dans des fichiers ELF (elfutils)
  exempi         - Manipuler les métadonnées XMP des fichiers
  exiv2          - Lire et modifier les métadonnées EXIF, IPTC, XMP des images
  f2py           - Générer des extensions Python depuis du code Fortran
  f2py.numpy     - f2py via NumPy
  f2py3          - Générer des extensions Python 3 depuis du code Fortran
  f2py3.13       - f2py pour Python 3.13
  gdb            - Débogueur GNU (debugger interactif pour C/C++/etc.)
  gdb-add-index  - Ajouter un index GDB à un fichier ELF
  gdbm_dump      - Exporter une base de données GDBM en texte
  gdbm_load      - Importer une base de données GDBM depuis un texte
  gdbmtool       - Outil interactif de gestion des bases de données GDBM
  gi-compile-repository - Compiler un fichier typelib GObject Introspection
  gi-decompile-typelib  - Décompiler un fichier typelib en IDL
  gi-inspect-typelib    - Inspecter un fichier typelib GObject Introspection
  git            - Système de contrôle de version distribué Git
  git-receive-pack     - Recevoir des objets poussés via Git
  git-shell            - Shell restreint pour accès Git seulement
  git-upload-archive   - Envoyer une archive de dépôt Git
  git-upload-pack      - Envoyer les objets Git demandés par pull
  gm             - GraphicsMagick — traitement d'images en ligne de commande
  gmake          - GNU Make — construire des projets depuis un Makefile
  gobject-query  - Interroger la hiérarchie des types GObject
  gprof          - Afficher le profil d'exécution d'un programme (GNU profiler)
  gsl-histogram  - Calculer et afficher des histogrammes avec la GSL
  gsl-randist    - Générer des nombres aléatoires selon différentes distributions
  gstack         - Afficher les traces de pile de tous les threads d'un processus
  gtester        - Outil de test unitaire GLib
  gtester-report - Générer un rapport HTML depuis les résultats de gtester
  hunspell       - Vérificateur orthographique et d'analyse morphologique
  identify       - Afficher les informations d'une image (ImageMagick)
  idle           - IDE Python IDLE (Integrated DeveLopment Environment)
  idle3          - IDLE pour Python 3
  idle3.13       - IDLE pour Python 3.13
  import         - Capturer une image d'écran X11 (ImageMagick)
  ipython        - Shell Python interactif amélioré (IPython)
  ipython3       - Shell Python 3 interactif amélioré (IPython)
  java2html      - Convertir du code Java en HTML avec coloration syntaxique
  jemalloc.sh    - Script de configuration de jemalloc (allocateur mémoire)
  jlpm           - Gestionnaire de paquets JupyterLab
  jq             - Processeur de JSON en ligne de commande
  json_pp        - Formater et valider du JSON (Perl)
  json_reformat  - Reformater du JSON (libyajl)
  json_verify    - Vérifier la syntaxe d'un fichier JSON (libyajl)
  jsonpointer    - Accéder à des valeurs JSON via pointeurs JSON (Python)
  jsonschema     - Valider des fichiers JSON contre un schéma JSON (Python)
  jupyter        - Interface de gestion de Jupyter (notebooks, kernels...)
  jupyter-dejavu - Suppression des cellules redondantes dans les notebooks Jupyter
  jupyter-events - Journalisation des événements Jupyter
  jupyter-execute - Exécuter un notebook Jupyter en ligne de commande
  jupyter-kernel - Gérer les kernels Jupyter
  jupyter-kernelspec    - Gérer les spécifications de kernels Jupyter
  jupyter-lab           - Lancer JupyterLab (interface web avancée)
  jupyter-labextension  - Gérer les extensions JupyterLab
  jupyter-labhub        - Intégrer JupyterLab avec JupyterHub
  jupyter-migrate       - Migrer des notebooks Jupyter vers une nouvelle version
  jupyter-nbconvert     - Convertir des notebooks Jupyter en HTML, PDF, script...
  jupyter-notebook      - Lancer le serveur de notebooks Jupyter
  jupyter-run           - Exécuter un notebook Jupyter
  jupyter-server        - Démarrer le serveur Jupyter
  jupyter-troubleshoot  - Diagnostiquer les problèmes d'installation Jupyter
  jupyter-trust         - Signer un notebook Jupyter pour lui faire confiance
  kate-syntax-highlighter - Colorisation syntaxique Kate depuis la ligne de commande
  ld             - Éditeur de liens GNU (linker)
  ld.bfd         - Éditeur de liens GNU BFD (binutils)
  ld.lld         - Éditeur de liens LLVM LLD
  ld.so          - Chargeur de bibliothèques dynamiques Linux
  ld64.lld       - Éditeur de liens LLVM LLD pour macOS (compatibilité)
  ldd            - Afficher les bibliothèques partagées nécessaires à un programme
  libieee1284_test - Tester l'interface IEEE 1284 (port parallèle)
  libinput       - Déboguer et gérer les périphériques d'entrée libinput
  libscalpel_test - Tester la bibliothèque libscalpel (forensique)
  libwacom-list-local-devices - Lister les tablettes Wacom détectées
  libwacom-update-db  - Mettre à jour la base de données libwacom
  listplugins    - Lister les plugins LADSPA disponibles
  lld            - Éditeur de liens LLVM LLD
  lld-link       - Éditeur de liens LLVM LLD compatible Microsoft LINK
  ltrace         - Tracer les appels de bibliothèques partagées d'un programme
  magick         - Convertir et manipuler des images (ImageMagick 7)
  magick-script  - Exécuter un script de traitement d'images ImageMagick
  make           - Construire des projets selon les règles d'un Makefile
  mogrify        - Modifier des images en lot (ImageMagick)
  montage        - Créer une planche de miniatures d'images (ImageMagick)
  ms_print       - Formater les résultats Massif (Valgrind) en texte
  mysql_config   - Afficher les options de compilation pour MySQL
  mysql_config-64 - Afficher les options de compilation pour MySQL 64 bits
  nm             - Lister les symboles d'un fichier objet ou binaire
  node           - Environnement d'exécution JavaScript Node.js
  node-22        - Node.js version 22
  npm            - Gestionnaire de paquets Node.js (Node Package Manager)
  npm-22         - NPM pour Node.js 22
  npx            - Exécuter des paquets npm sans les installer globalement
  npx-22         - NPX pour Node.js 22
  objcopy        - Copier et convertir des fichiers objets (binutils)
  objdump        - Afficher les informations d'un fichier objet (binutils)
  odbc_config    - Afficher les paramètres de configuration ODBC
  odbcinst       - Configurer les drivers ODBC
  peekfd         - Afficher les données passant dans les descripteurs de fichiers
  perf           - Outil de profilage et d'analyse de performances Linux
  perl           - Interpréteur du langage de script Perl
  perl5.40.0     - Interpréteur Perl version 5.40.0
  perldoc        - Lire la documentation Perl (pages man, modules, fonctions)
  perltidy       - Formater et indenter du code Perl
  pip            - Installateur de paquets Python
  pip-3          - pip pour Python 3
  pip-3.13       - pip pour Python 3.13
  pip3           - pip pour Python 3 (alias)
  pip3.13        - pip pour Python 3.13 (alias)
  pldd           - Afficher les bibliothèques partagées chargées par un processus
  protoc         - Compilateur Protocol Buffers (sérialisation de données)
  pt2to3         - Convertir des scripts Python 2 en Python 3
  ptdump         - Afficher le contenu d'un fichier HDF5 (PyTables)
  ptrepack       - Recompresser et restructurer des fichiers HDF5 (PyTables)
  pttree         - Afficher l'arborescence d'un fichier HDF5 (PyTables)
  pydoc          - Accéder à la documentation Python depuis le terminal
  pydoc3         - Documentation Python 3
  pydoc3.13      - Documentation Python 3.13
  pygettext.py   - Extraire les chaînes traduisibles d'un script Python
  pygettext3.13.py - Extraire les chaînes traduisibles (Python 3.13)
  pygettext3.py  - Extraire les chaînes traduisibles (Python 3)
  pygmentex      - Colorisation syntaxique dans LaTeX avec Pygments
  pygmentize     - Coloriser du code source avec Pygments (terminal ou HTML)
  pylupdate5     - Mettre à jour les fichiers .ts pour PyQt5 (traduction)
  pyrcc5         - Compiler les fichiers de ressources Qt5 pour Python
  pyserial-miniterm - Terminal série minimaliste Python (pyserial)
  pyserial-ports - Lister les ports série disponibles (pyserial)
  python         - Interpréteur Python (version par défaut)
  python-argcomplete-check-easy-install-script - Vérifier argcomplete pour easy_install
  python-config  - Afficher les options de compilation pour Python
  python3        - Interpréteur Python 3
  python3-config - Afficher les options de compilation pour Python 3
  python3.13     - Interpréteur Python 3.13
  python3.13-config - Afficher les options de compilation pour Python 3.13
  python3.13-x86_64-config - Options de compilation Python 3.13 64 bits
  pythontex      - Exécuter du code Python dans des documents LaTeX
  pyuic5         - Convertir des fichiers .ui Qt Designer en Python (PyQt5)
  qtpaths-qt6    - Afficher les chemins Qt6 pour le développement
  qtpaths6       - Afficher les chemins Qt6 (alias)
  qtpy           - Couche d'abstraction Python pour Qt (PyQt/PySide)
  ranlib         - Mettre à jour l'index d'une archive statique (binutils)
  rb             - Interpréteur Ruby (alias)
  readelf        - Afficher les informations détaillées d'un fichier ELF
  readtags       - Lire les fichiers de tags (ctags)
  register-python-argcomplete - Activer l'autocomplétion argcomplete pour bash/zsh
  rizin          - Framework d'analyse de binaires et de reverse engineering
  rz-asm         - Assembleur/désassembleur multi-architecture (Rizin)
  rz-ax          - Convertisseur de bases numériques et formats (Rizin)
  rz-bin         - Analyser les fichiers binaires (ELF, PE, Mach-O...) (Rizin)
  rz-diff        - Comparer deux binaires (Rizin)
  rz-find        - Chercher des motifs dans des fichiers binaires (Rizin)
  rz-gg          - Compiler de petits shellcodes ou payloads (Rizin)
  rz-hash        - Calculer des hachages cryptographiques de fichiers (Rizin)
  rz-run         - Configurer l'environnement d'exécution d'un programme (Rizin)
  rz-sign        - Gérer les signatures de fonctions dans Rizin
  scalar         - Optimiser les dépôts Git volumineux (Git Scalar)
  size           - Afficher les tailles des sections d'un fichier objet (binutils)
  skopeo         - Gérer les images de conteneurs (inspecter, copier, signer)
  source-highlight - Coloriser le code source en HTML/LaTeX/etc.
  source-highlight-esc.sh - Coloriser pour affichage terminal ANSI
  source-highlight-settings - Configurer les paramètres de source-highlight
  sqlite3        - Interface en ligne de commande pour SQLite3
  sqlitebrowser  - Gestionnaire graphique de bases de données SQLite
  strace         - Tracer les appels système et signaux d'un processus
  strace-log-merge - Fusionner des fichiers de traces strace multi-processus
  stream         - Lire les données brutes d'une image (ImageMagick)
  streamzip      - Créer une archive ZIP en flux continu (streaming)
  strings        - Afficher les chaînes de caractères imprimables d'un fichier binaire
  strip          - Supprimer les informations de debug/symboles d'un exécutable
  tabulate       - Formater des données en tableaux (Python)
  thrift         - Compilateur Apache Thrift (génération de code RPC multi-langage)
  tmux           - Multiplexeur de terminaux (sessions persistantes, fenêtres, panneaux)
  uriparse       - Analyser et valider des URI (Python)
  valgrind       - Détecteur de fuites mémoire et profileur de code
  valgrind-di-server - Serveur d'informations de debug pour Valgrind
  valgrind-listener  - Recevoir les sorties Valgrind via réseau
  vba_extract.py - Extraire les macros VBA de fichiers Office (Python)
  vgdb           - Proxy entre GDB et Valgrind
  wasm-ld        - Éditeur de liens LLVM pour WebAssembly
  wordcount      - Compter les mots d'un document (TeX/LaTeX)

================================================================================
  DOMAINE 15 — BLUETOOTH, USB & PÉRIPHÉRIQUES
================================================================================
  Gestion des connexions Bluetooth, USB, gamepads, scanners et périphériques.

  antimicrox     - Mapper les boutons de gamepad/joystick sur des touches clavier
  b43-fwcutter   - Extraire le firmware pour les cartes Wi-Fi Broadcom b43
  bluemoon       - Outil de débogage pour les contrôleurs Bluetooth
  bluetooth-sendto - Envoyer des fichiers via Bluetooth (GNOME)
  bluetoothctl   - Interface en ligne de commande pour BlueZ (Bluetooth)
  boltctl        - Gérer les périphériques Thunderbolt (autorisation, pairage)
  btattach       - Attacher un port série à un contrôleur Bluetooth (sudo)
  btmgmt         - Interface de bas niveau pour la gestion Bluetooth (sudo)
  btmon          - Surveiller le trafic HCI Bluetooth en temps réel (sudo)
  hex2hcd        - Convertir un firmware Intel Bluetooth en format HCD
  iio_event_monitor  - Surveiller les événements IIO (capteurs industriels)
  iio_generic_buffer - Lire les données d'un buffer IIO (capteurs)
  libieee1284_test   - Tester l'interface IEEE 1284 (port parallèle)
  libinput           - Déboguer et inspecter les périphériques d'entrée libinput
  libwacom-list-local-devices - Lister les tablettes graphiques Wacom détectées
  libwacom-update-db  - Mettre à jour la base de données libwacom
  lsgpio         - Lister les lignes GPIO disponibles sur le système
  lsusb          - Lister les périphériques USB connectés
  lsusb.py       - Lister les périphériques USB (version Python)
  mbimcli        - Contrôler les modems via l'interface MBIM
  mbim-network   - Gérer une connexion réseau via MBIM
  mmcli          - Contrôler les modems via ModemManager
  mmc-tool       - Outil de commandes SCSI MMC pour CD/DVD (sudo)
  monitor-sensor - Surveiller les événements des capteurs IIO
  ndctl          - Gérer les périphériques NVDIMM (mémoire non-volatile) (sudo)
  panelctl       - Contrôler un panneau de leds/boutons
  qrencode       - Générer des codes QR depuis la ligne de commande
  usb-devices    - Afficher les informations détaillées des périphériques USB
  usb_modeswitch - Basculer les modems USB vers le mode modem (sudo)
  usb_modeswitch_dispatcher - Dispatcher pour usb_modeswitch (sudo)
  usbhid-dump    - Afficher les rapports HID bruts des périphériques USB
  usbmuxd        - Daemon de multiplexage USB pour appareils Apple iOS (sudo)
  wdctl          - Afficher les informations du watchdog timer
  zbarcam-gtk    - Scanner des codes-barres avec la webcam (ZBar, interface GTK)

================================================================================
  DOMAINE 16 — VIRTUALISATION & CONTENEURS
================================================================================
  Conteneurs (Podman), machines virtuelles (VirtualBox, VMware, KVM),
  outils bas niveau de conteneurisation (crun, bwrap, conmon).

  bwrap          - Créer un espace de noms isolé léger (Bubblewrap sandbox)
  conmon         - Moniteur de conteneur pour Podman/CRI-O
  criu           - Checkpoint/Restore In Userspace (sauvegarder/restaurer processus)
  crun           - Runtime de conteneurs OCI léger (remplaçant de runc)
  g13            - Outil pour le clavier gaming Logitech G13
  g13-syshelp    - Helper système pour le clavier Logitech G13 (sudo)
  gamemode-simulate-game - Simuler un jeu pour tester GameMode
  gamemoded      - Daemon GameMode (optimisations CPU/GPU pour le gaming)
  gamemodelist   - Lister les processus bénéficiant de GameMode
  gamemoderun    - Lancer un programme avec les optimisations GameMode
  hv_fcopy_uio_daemon  - Daemon de copie de fichiers Hyper-V (sudo)
  hv_kvp_daemon        - Daemon Key-Value Pair pour Hyper-V (sudo)
  hv_vss_daemon        - Daemon Volume Shadow Service pour Hyper-V (sudo)
  kvm_stat       - Surveiller les statistiques du module KVM en temps réel
  podman         - Gestionnaire de conteneurs sans daemon (Podman)
  qrap           - Wrapper QRAP pour qemu
  skopeo         - Copier et inspecter des images de conteneurs OCI
  spice-vdagent  - Agent SPICE pour les VM (copier-coller, redirection d'écran)
  spice-vdagentd - Daemon de l'agent SPICE (sudo)
  spice-webdavd  - Serveur WebDAV SPICE pour le partage de fichiers VM (sudo)
  VBoxClient     - Client VirtualBox pour les fonctionnalités invité
  VBoxClient-all - Lancer tous les services clients VirtualBox
  VBoxControl    - Interface de contrôle des Guest Additions VirtualBox
  VBoxDRMClient  - Client DRM VirtualBox pour le redimensionnement d'écran
  VBoxService    - Service VirtualBox Guest Additions (sudo)
  VGAuthService  - Service d'authentification VMware VGAuth (sudo)
  vboxwl         - Client Wayland VirtualBox
  virt-what      - Détecter si le système tourne dans une VM et laquelle
  virt-what-cvm  - Détecter si l'environnement est une VM confidentielle
  vm-support     - Collecter les informations de support VMware (sudo)
  vmhgfs-fuse    - Monter les dossiers partagés VMware via FUSE (sudo)
  vmtoolsd       - Daemon principal VMware Tools (sudo)
  vmware-alias-import  - Importer des alias VMware VGAuth
  vmware-checkvm       - Vérifier si le système tourne dans VMware
  vmware-hgfsclient    - Lister les dossiers partagés VMware
  vmware-namespace-cmd - Gérer les namespaces VMware
  vmware-rpctool       - Envoyer des commandes RPC à l'hôte VMware
  vmware-toolbox-cmd   - Interface en ligne de commande pour VMware Tools
  vmware-user          - Daemon utilisateur des VMware Tools
  vmware-user-suid-wrapper - Wrapper SUID pour vmware-user
  vmware-vgauth-cmd    - Gérer l'authentification VGAuth VMware
  vmware-vmblock-fuse  - Monter le système de fichiers vmblock via FUSE (sudo)
  vmware-xferlogs      - Exporter les logs VMware Tools vers l'hôte
  vmwgfxctrl           - Contrôler le pilote graphique vmwgfx VMware

================================================================================
  DOMAINE 17 — SERVICES SYSTÈME & INIT (systemd)
================================================================================
  Gestion des services, démons, cibles systemd, outils d'initialisation.

  bootctl        - Gérer le bootloader EFI systemd-boot (sudo)
  busctl         - Inspecter et interagir avec le bus D-Bus (systemd)
  chkconfig      - Activer/désactiver les services au démarrage (compat. SysV, sudo)
  coredumpctl    - Gérer et analyser les core dumps via systemd-coredump
  halt           - Arrêter le système immédiatement (sudo)
  homectl        - Créer et gérer les répertoires personnels portables (systemd-homed)
  init           - Processus d'initialisation (PID 1) — systemd ou SysV (sudo)
  journalctl     - Interroger et afficher le journal systemd
  loginctl       - Gérer les sessions d'utilisateurs (systemd-logind)
  networkctl     - Interroger l'état du réseau (systemd-networkd)
  oomctl         - Gérer le comportement Out-of-Memory Killer de systemd
  poweroff       - Éteindre le système (sudo)
  reboot         - Redémarrer le système (sudo)
  resolvectl     - Résoudre des noms de domaine et gérer la résolution DNS (systemd)
  run0           - Exécuter une commande comme root via systemd (remplace sudo)
  runlevel       - Afficher le niveau d'exécution SysV courant
  service        - Gérer les services SysV/systemd (compatibilité)
  shutdown       - Arrêter ou redémarrer le système (sudo)
  sulogin        - Shell de secours pour la maintenance système (sudo)
  switch_root    - Changer de répertoire racine pour l'init (sudo)
  systemctl      - Gérer les services, unités et états systemd (sudo)
  systemd-ac-power - Vérifier si le système est alimenté sur secteur
  systemd-analyze  - Analyser les performances de démarrage systemd
  systemd-ask-password - Demander un mot de passe via l'infrastructure systemd
  systemd-cat      - Connecter une commande au journal systemd
  systemd-cgls     - Afficher l'arborescence des cgroups systemd
  systemd-cgtop    - Afficher les cgroups systemd par utilisation des ressources
  systemd-confext  - Gérer les extensions de configuration système
  systemd-creds    - Gérer les identifiants chiffrés pour les services systemd
  systemd-cryptenroll - Enregistrer des facteurs d'authentification LUKS2
  systemd-cryptsetup  - Activer les volumes chiffrés LUKS via systemd (sudo)
  systemd-delta    - Afficher les fichiers de configuration qui remplacent d'autres
  systemd-detect-virt - Détecter si le système tourne dans une virtualisation
  systemd-escape   - Échapper des chaînes pour les noms d'unités systemd
  systemd-firstboot - Initialiser les paramètres de base d'un nouveau système (sudo)
  systemd-home-fallback-shell - Shell de secours pour les répertoires home systemd
  systemd-hwdb     - Gérer la base de données matérielle systemd (sudo)
  systemd-id128    - Générer ou afficher des identifiants sd-id128
  systemd-inhibit  - Exécuter une commande en inhibant la suspension/l'extinction
  systemd-machine-id-setup - Initialiser l'identifiant machine systemd (sudo)
  systemd-mount    - Monter des systèmes de fichiers via systemd (sudo)
  systemd-notify   - Notifier systemd de l'état d'un service
  systemd-path     - Afficher les chemins système connus de systemd
  systemd-repart   - Créer et modifier les partitions automatiquement (sudo)
  systemd-resolve  - Résoudre des noms de domaine (ancienne interface)
  systemd-run      - Exécuter une commande dans une unité systemd temporaire
  systemd-socket-activate - Activer des sockets pour les services systemd
  systemd-stdio-bridge  - Connecter stdin/stdout au bus D-Bus
  systemd-sysext   - Activer des extensions système (overlays /usr) (sudo)
  systemd-sysusers - Créer des utilisateurs et groupes système (sudo)
  systemd-tmpfiles - Créer, nettoyer et supprimer les fichiers temporaires (sudo)
  systemd-tty-ask-password-agent - Agent systemd de demande de mots de passe TTY
  systemd-umount   - Démonter des systèmes de fichiers via systemd (sudo)
  systemd-vpick    - Sélectionner les meilleures versions de fichiers systemd
  telinit          - Changer le niveau d'exécution SysV (sudo)
  timedatectl      - Gérer la date, l'heure et la synchronisation NTP (systemd)
  udevadm          - Outil d'administration d'udev (règles, événements, info) (sudo)
  userdbctl        - Interroger les bases de données utilisateurs systemd

================================================================================
  DOMAINE 18 — PARE-FEU & FILTRAGE RÉSEAU
================================================================================
  Configuration des pare-feux : nftables, iptables, ip6tables, ebtables,
  arptables et firewalld.

  arptables        - Gérer les règles de filtrage ARP (sudo)
  arptables-nft    - Gérer les règles ARP via nf_tables (sudo)
  arptables-nft-restore - Restaurer les règles ARP nf_tables depuis un fichier (sudo)
  arptables-nft-save    - Sauvegarder les règles ARP nf_tables dans un fichier (sudo)
  arptables-restore     - Restaurer les règles arptables depuis un fichier (sudo)
  arptables-save        - Sauvegarder les règles arptables dans un fichier (sudo)
  ebtables         - Gérer les règles de filtrage Ethernet au niveau bridge (sudo)
  ebtables-nft     - Gérer les règles Ethernet via nf_tables (sudo)
  ebtables-nft-restore - Restaurer les règles Ethernet nf_tables (sudo)
  ebtables-nft-save    - Sauvegarder les règles Ethernet nf_tables (sudo)
  ebtables-restore     - Restaurer les règles ebtables depuis un fichier (sudo)
  ebtables-save        - Sauvegarder les règles ebtables dans un fichier (sudo)
  ebtables-translate   - Traduire les règles ebtables en nft
  firewall-cmd     - Interface en ligne de commande pour firewalld (sudo)
  firewall-config  - Interface graphique pour firewalld
  firewall-offline-cmd - Configurer firewalld hors ligne (sans daemon actif)
  firewalld        - Daemon de gestion dynamique du pare-feu (sudo)
  ip6tables        - Gérer les règles netfilter IPv6 (sudo)
  ip6tables-nft    - Gérer les règles IPv6 via nf_tables (sudo)
  ip6tables-nft-restore - Restaurer les règles IPv6 nf_tables (sudo)
  ip6tables-nft-save    - Sauvegarder les règles IPv6 nf_tables (sudo)
  ip6tables-restore     - Restaurer les règles ip6tables depuis un fichier (sudo)
  ip6tables-restore-translate - Traduire un fichier de règles ip6tables en nft
  ip6tables-save        - Sauvegarder les règles ip6tables dans un fichier (sudo)
  ip6tables-translate   - Traduire des règles ip6tables en nft (sudo)
  ipset            - Gérer des ensembles d'adresses IP, ports ou MACs (sudo)
  ipset-translate  - Traduire des commandes ipset en nft
  iptables         - Gérer les règles netfilter IPv4 (sudo)
  iptables-nft     - Gérer les règles IPv4 via nf_tables (sudo)
  iptables-nft-restore - Restaurer les règles IPv4 nf_tables (sudo)
  iptables-nft-save    - Sauvegarder les règles IPv4 nf_tables (sudo)
  iptables-restore     - Restaurer les règles iptables depuis un fichier (sudo)
  iptables-restore-translate - Traduire un fichier de règles iptables en nft
  iptables-save        - Sauvegarder les règles iptables dans un fichier (sudo)
  iptables-translate   - Traduire des règles iptables en nft (sudo)
  iptstate         - Afficher les connexions netfilter en temps réel (sudo)
  nf-ct-add        - Ajouter une entrée à la table de suivi des connexions netfilter
  nf-ct-events     - Surveiller les événements du suivi des connexions netfilter
  nf-ct-list       - Lister les connexions suivies par netfilter
  nf-exp-add       - Ajouter une entrée d'attente (expectation) netfilter
  nf-exp-delete    - Supprimer une entrée d'attente netfilter
  nf-exp-list      - Lister les attentes netfilter (conntrack expectations)
  nf-log           - Journaliser les paquets netfilter via nflog
  nf-monitor       - Surveiller les événements netfilter en temps réel
  nf-queue         - Gérer les files d'attente de paquets netfilter (NFQUEUE)
  nft              - Gérer les règles nftables (pare-feu nouvelle génération) (sudo)
  tipc             - Configurer et gérer les sockets TIPC (sudo)
  xtables-monitor  - Surveiller les événements xtables/netfilter
  xtables-nft-multi - Outil multi-appel pour les commandes xtables nftables

================================================================================
  DOMAINE 19 — WI-FI & SÉCURITÉ SANS FIL (Aircrack-ng)
================================================================================
  Outils Wi-Fi, suite Aircrack-ng pour l'audit de sécurité sans fil,
  gestion WPA/WPA2.

  airbase-ng       - Créer un faux point d'accès Wi-Fi (sudo)
  aircrack-ng      - Casser les clés WEP/WPA2 par force brute ou dictionnaire (sudo)
  airdecap-ng      - Déchiffrer des captures WEP/WPA2 (sudo)
  airdecloak-ng    - Supprimer le masquage WEP d'une capture (sudo)
  aireplay-ng      - Injecter des paquets dans un réseau Wi-Fi (sudo)
  airmon-ng        - Gérer le mode moniteur des interfaces Wi-Fi (sudo)
  airodump-ng      - Capturer les paquets d'un réseau Wi-Fi (sudo)
  airodump-ng-oui-update - Mettre à jour la base OUI pour airodump-ng
  airolib-ng       - Gérer les bases de dictionnaires de mots de passe Wi-Fi
  airscan-discover - Découvrir les scanners via AirScan (eSCL)
  airserv-ng       - Serveur réseau pour partager une interface Wi-Fi (sudo)
  airtun-ng        - Créer un tunnel virtuel via Wi-Fi (sudo)
  airventriloquist-ng - Injecter des contenus dans des connexions Wi-Fi déchiffrées (sudo)
  besside-ng       - Casser automatiquement les réseaux WEP/WPA à portée (sudo)
  besside-ng-crawler - Analyser les captures besside-ng
  buddy-ng         - Helper réseau pour easside-ng (sudo)
  easside-ng       - Communiquer avec un point d'accès WEP sans clé (sudo)
  iw               - Configurer les interfaces et réseaux Wi-Fi (sudo)
  makeivs-ng       - Créer des fichiers IVS (Initial Vectors) pour Aircrack
  packetforge-ng   - Créer des paquets personnalisés pour l'injection Wi-Fi (sudo)
  setregdomain     - Configurer le domaine réglementaire Wi-Fi (sudo)
  tkiptun-ng       - Injecter des paquets chiffrés TKIP (sudo)
  wesside-ng       - Réaliser automatiquement des attaques WEP (sudo)
  wpa_cli          - Interface en ligne de commande pour wpa_supplicant
  wpa_passphrase   - Générer la configuration WPA PSK depuis un SSID et une phrase
  wpa_supplicant   - Daemon d'authentification Wi-Fi WPA/WPA2/WPA3 (sudo)
  wpaclean         - Nettoyer les doublons d'une capture wpa

================================================================================
  DOMAINE 20 — NFS, SAMBA & PROTOCOLES DE FICHIERS RÉSEAU
================================================================================
  Partage de fichiers sur le réseau via NFS, Samba/SMB, AFP, iSCSI.

  afpcmd          - Outil en ligne de commande pour les partages AFP
  afpgetstatus    - Afficher le statut d'un serveur AFP
  cifs.idmap      - Mapper les identifiants utilisateurs CIFS/SMB
  cifs.upcall     - Helper Kerberos pour CIFS/SMB
  cifscreds       - Gérer les identifiants CIFS dans le trousseau noyau
  cifsdd          - Copier des fichiers depuis un partage CIFS/SMB
  dbwrap_tool     - Accéder aux bases de données Samba (TDB/CTDB)
  exportfs        - Maintenir les listes d'exports NFS (sudo)
  getcifsacl      - Afficher les ACL Windows d'un fichier sur partage CIFS/SMB
  iscsiadm        - Gérer les sessions iSCSI et les cibles (sudo)
  iscsid          - Daemon iSCSI pour la gestion des connexions (sudo)
  iscsi-iname     - Générer un nom d'initiateur iSCSI (IQN)
  iscsistart      - Démarrer une session iSCSI lors du boot (sudo)
  iscsiuio        - Daemon E/S userspace pour les cartes iSCSI (sudo)
  mount.cifs      - Monter un partage CIFS/SMB (sudo)
  mount.nfs       - Monter un partage NFS (sudo)
  mount.nfs4      - Monter un partage NFS version 4 (sudo)
  mount.smb3      - Monter un partage SMB3 (sudo)
  mount.sshfs     - Monter un répertoire distant via SSHFS (sudo)
  mountstats      - Afficher les statistiques de montage NFS
  nfsconf         - Lire ou modifier la configuration NFS
  nfsdcld         - Daemon de gestion des baux NFSv4 (sudo)
  nfsdclddb       - Gérer la base de données du daemon nfsdcld
  nfsdclnts       - Afficher les clients NFSv4 connectés
  nfsdcltrack     - Tracker les clients NFSv4 (sudo)
  nfsidmap        - Mapper les noms/UIDs pour NFSv4
  nfsiostat       - Afficher les statistiques d'E/S NFS
  nfsref          - Gérer les références NFS (referrals)
  nfsstat         - Afficher les statistiques du client/serveur NFS
  rpc.gssd        - Daemon d'authentification GSS/Kerberos pour NFS (sudo)
  rpc.idmapd      - Daemon de mapping identité pour NFSv4 (sudo)
  rpc.mountd      - Daemon de montage NFS côté serveur (sudo)
  rpc.nfsd        - Daemon serveur NFS (sudo)
  rpc.statd       - Daemon de statut NSM pour NFS (sudo)
  rpcbind         - Daemon de correspondance port/programme RPC (sudo)
  rpcctl          - Contrôler les transports RPC
  rpcdebug        - Activer/désactiver le débogage RPC/NFS (sudo)
  samba-regedit   - Éditeur du registre Samba (ncurses)
  setcifsacl      - Définir les ACL Windows sur un fichier CIFS/SMB
  sharesec        - Gérer les permissions de partages Samba
  showmount       - Afficher les montages NFS actifs d'un serveur
  smb2-quota      - Gérer les quotas SMB2 sur un partage Samba
  smbcacls        - Gérer les ACL Windows d'un fichier via SMB
  smbclient       - Client SMB/CIFS interactif (accès aux partages Samba)
  smbcquotas      - Gérer les quotas CIFS sur un partage Samba
  smbget          - Télécharger des fichiers depuis un partage SMB
  smbinfo         - Afficher les informations des fichiers sur partage SMB
  smbprint        - Imprimer vers une imprimante partagée Samba
  smbspool        - Outil d'impression pour CUPS via Samba
  smbtar          - Sauvegarder un partage Samba dans une archive tar
  smbtree         - Afficher l'arborescence des partages Samba disponibles
  start-statd     - Démarrer le daemon rpc.statd pour NFS
  umount.nfs      - Démonter un partage NFS (sudo)
  umount.nfs4     - Démonter un partage NFS4 (sudo)
  wsdd            - Daemon de découverte WS-Discovery (compatibilité Windows Network)
  wsdump          - Afficher les messages WS-Discovery
  wspsearch       - Rechercher des services via WS-Discovery


================================================================================
  DOMAINE 21 — BASES DE DONNÉES, POLICES & OUTILS SPÉCIALISÉS
================================================================================
  Gestion des polices de caractères, bases de données (SQLite, GDBM, ODBC),
  ODF/XML, HDF5, outils de données et formats divers.

  appstreamcli   - Interroger la base de données AppStream
  bdf2gdfont.pl  - Convertir une fonte BDF en fonte GD (Perl)
  csv2ods        - Convertir un fichier CSV en document ODS
  dbilogstrip    - Nettoyer les logs DBI (Perl Database Interface)
  dbiprof        - Afficher les statistiques de profil DBI (Perl)
  exempi         - Manipuler les métadonnées XMP des fichiers
  exiv2          - Lire et modifier les métadonnées EXIF, IPTC, XMP
  fc-cache       - Construire le cache des polices de caractères installées
  fc-cache-64    - Construire le cache des polices 64 bits
  fc-cat         - Afficher le contenu des fichiers de cache fontconfig
  fc-conflist    - Lister les fichiers de configuration fontconfig
  fc-list        - Lister les polices installées
  fc-match       - Trouver la meilleure correspondance pour une police
  fc-pattern     - Analyser un motif fontconfig
  fc-query       - Interroger les informations d'un fichier de police
  fc-scan        - Scanner un répertoire pour les polices (sans mise en cache)
  fc-validate    - Valider un fichier de police selon fontconfig
  gdbm_dump      - Exporter une base de données GDBM en texte
  gdbm_load      - Importer une base de données GDBM depuis un texte
  gdbmtool       - Outil interactif de gestion des bases de données GDBM
  gif2h5         - Convertir un fichier GIF en fichier HDF5
  gnumeric       - Tableur Gnumeric (interface graphique)
  gnumeric-1.12.57 - Tableur Gnumeric version 1.12.57
  h52gif         - Convertir un fichier HDF5 en fichier GIF
  h5clear        - Effacer les indicateurs d'état d'un fichier HDF5
  h5copy         - Copier des objets entre fichiers HDF5
  h5debug        - Déboguer la structure interne d'un fichier HDF5
  h5diff         - Comparer deux fichiers HDF5
  h5dump         - Afficher le contenu d'un fichier HDF5
  h5format_convert  - Convertir le format interne d'un fichier HDF5
  h5import       - Importer des données brutes dans un fichier HDF5
  h5jam          - Ajouter un message utilisateur à un fichier HDF5
  h5ls           - Lister les objets d'un fichier HDF5
  h5mkgrp        - Créer des groupes dans un fichier HDF5
  h5perf_serial  - Mesurer les performances d'accès HDF5 en série
  h5repack       - Recompresser ou reformater un fichier HDF5
  h5repart       - Repartitionner un fichier HDF5 multi-parties
  h5stat         - Afficher les statistiques d'un fichier HDF5
  h5unjam        - Supprimer le message utilisateur d'un fichier HDF5
  h5watch        - Surveiller les modifications d'un fichier HDF5 en temps réel
  iptc           - Lire et modifier les métadonnées IPTC des images
  isql           - Exécuter des requêtes SQL via ODBC (interactif)
  iusql          - Exécuter des requêtes SQL via ODBC (Unicode)
  m17n-conv      - Convertir l'encodage de texte avec la bibliothèque m17n
  mailodf        - Envoyer un document ODF par email
  mkfontdir      - Créer le fichier fonts.dir pour un répertoire de polices X
  mkfontscale    - Créer les fichiers d'index de polices pour X (fonts.scale)
  mmdblookup     - Interroger une base de données MaxMind GeoIP2
  mysql_config   - Afficher les options de compilation pour MySQL
  mysql_config-64 - Afficher les options de compilation pour MySQL 64 bits
  odf2mht        - Convertir un document ODF en format MHT (archive web)
  odf2xhtml      - Convertir un document ODF en XHTML
  odf2xml        - Extraire le XML d'un document ODF
  odfimgimport   - Importer des images dans un document ODF
  odflint        - Valider la conformité ODF d'un document
  odfmeta        - Lire ou modifier les métadonnées d'un document ODF
  odfoutline     - Afficher l'outline (plan) d'un document ODF
  odfuserfield   - Lire ou modifier les champs utilisateur d'un document ODF
  oLschema2ldif  - Convertir un schéma OpenLDAP en LDIF
  odbc_config    - Afficher les paramètres de configuration ODBC
  odbcinst       - Configurer les drivers ODBC (sudo)
  pango-list     - Lister les familles de polices disponibles via Pango
  pango-segmentation - Segmenter du texte selon les règles Unicode
  pango-view     - Afficher du texte rendu par Pango
  passim         - Daemon de partage local de fichiers en cache (sudo)
  pcre2-config   - Afficher les options de compilation de PCRE2
  regdiff        - Comparer deux ruches de registre Windows (Samba)
  regpatch       - Appliquer un patch à une ruche de registre Windows (Samba)
  regshell       - Shell interactif pour les ruches de registre Windows (Samba)
  regtree        - Afficher l'arborescence d'une ruche de registre Windows
  recode-sr-latin - Translittérer le serbe cyrillique en latin
  sasldblistusers2 - Lister les utilisateurs d'une base de données SASL
  saslpasswd2    - Gérer les mots de passe de la base de données SASL
  serdi          - Lire/écrire des données RDF Serd (Turtle, N-Triples)
  sord_validate  - Valider des données RDF avec Sord
  sordi          - Convertir des données RDF entre formats (Sord)
  sqlite3        - Interface en ligne de commande pour SQLite3
  sqlitebrowser  - Gestionnaire graphique de bases de données SQLite
  ssconvert      - Convertir des fichiers tableurs (Gnumeric)
  ssdiff         - Comparer deux fichiers tableurs (Gnumeric)
  ssgrep         - Rechercher dans les fichiers tableurs (Gnumeric)
  ssindex        - Indexer un fichier tableur (Gnumeric)
  uchardet       - Détecter l'encodage de caractères d'un fichier
  udfinfo        - Afficher les informations d'un système de fichiers UDF
  update-desktop-database - Mettre à jour la base des types MIME des applications
  update-mime-database    - Mettre à jour la base de données des types MIME
  xml2odf        - Convertir du XML en document ODF
  xmlcatalog     - Gérer les catalogues XML/SGML
  xmllint        - Valider et manipuler des fichiers XML
  xmlsec1        - Signer, vérifier et chiffrer des documents XML
  xmlwf          - Vérifier qu'un fichier XML est bien formé
  xb-tool        - Interroger les bases de données AppStream (xb-builder)
  xpath          - Évaluer des expressions XPath sur des fichiers XML
  xsltproc       - Appliquer une transformation XSLT sur un document XML

================================================================================
  DOMAINE 22 — OUTILS WEB & HTTP
================================================================================
  Serveurs web, clients HTTP, outils de test et de débogage HTTP.

  ab             - Apache Benchmark — tester les performances HTTP
  apachectl      - Contrôler le serveur Apache (start, stop, restart) (sudo)
  caddy          - Serveur web moderne avec HTTPS automatique
  curl           - Transférer des données via URL (HTTP, HTTPS, FTP, SFTP...)
  fcgistarter    - Démarrer une application FastCGI sous Apache (sudo)
  fpaste         - Coller du texte sur paste.fedoraproject.org
  fros           - Interface pour les services Fedora en ligne
  htcacheclean   - Nettoyer le cache disque du serveur Apache (sudo)
  htcontext      - Convertir un contexte Apache en fichier .htaccess
  htdbm          - Gérer des bases de données de mots de passe DBM pour Apache
  htdigest       - Gérer les fichiers d'authentification HTTP Digest
  htpasswd       - Gérer les fichiers de mots de passe pour l'authentification HTTP Basic
  httpd          - Daemon du serveur HTTP Apache (sudo)
  httxt2dbm      - Créer des fichiers DBM pour les directives RewriteMap Apache
  logresolve     - Résoudre les adresses IP dans les logs Apache
  nginx          - Serveur HTTP haute performance, proxy inverse et load balancer
  nginx-upgrade  - Script de mise à jour de la configuration nginx (sudo)
  rotatelogs     - Rotation automatique des logs piped pour Apache
  suexec         - Exécuter des CGI sous un autre utilisateur (Apache) (sudo)
  turnadmin      - Gérer les utilisateurs du serveur TURN/STUN
  turnserver     - Serveur TURN/STUN pour la traversée NAT (WebRTC)
  wget           - Télécharger des fichiers non-interactivement (HTTP, HTTPS, FTP)
  wget2          - Wget amélioré avec support HTTP/2 et téléchargements parallèles

================================================================================
  DOMAINE 23 — TÉLÉPHONIE & SMS (Gammu / Gnokii)
================================================================================
  Communication avec les téléphones mobiles et modems GSM :
  envoi/réception de SMS, contacts, agenda.

  gammu          - Interface principale de Gammu (accès au téléphone)
  gammu-config   - Configurer les paramètres de connexion Gammu
  gammu-detect   - Détecter automatiquement les téléphones connectés
  gammu-smsd     - Daemon Gammu pour la gestion des SMS (sudo)
  gammu-smsd-inject - Injecter un SMS dans la file du daemon Gammu SMSD
  gammu-smsd-monitor - Surveiller l'état du daemon Gammu SMSD
  gnokii         - Interface de Gnokii pour les téléphones Nokia et compatibles
  gnokiid        - Daemon Gnokii pour accès partagé au téléphone (sudo)
  mgnokiidev     - Créer les fichiers de périphériques pour Gnokii (sudo)
  sendiso        - Envoyer un message ISO (données) via Gammu
  sendsms        - Envoyer un SMS via Gammu

================================================================================
  DOMAINE 24 — EMBARQUÉ, GPIO & MATÉRIEL BAS NIVEAU
================================================================================
  Accès et contrôle du matériel bas niveau : GPIO, firmware, capteurs,
  mémoire flash, ports série, périphériques embarqués.

  acpibin        - Outil binaire ACPI — assembler/désassembler des tables ACPI
  acpidump       - Afficher les tables ACPI du système (sudo)
  acpiexamples   - Exemples d'utilisation de l'AML interpreter ACPI
  acpiexec       - Exécuter des méthodes ACPI en espace utilisateur
  acpihelp       - Afficher l'aide sur les opcodes et noms ACPI
  acpisrc        - Convertir les sources ACPI vers différents formats
  acpixtract     - Extraire les tables ACPI d'un fichier de dump
  biosdecode     - Décoder les informations BIOS de la mémoire système (sudo)
  biosdevname    - Suggérer des noms prévisibles pour les interfaces réseau (sudo)
  centrino-decode - Décoder les informations des processeurs Centrino Intel
  chcpu          - Activer ou désactiver des processeurs à chaud (sudo)
  cpu-info       - Afficher les informations détaillées sur les CPU (cpuid)
  cpuid-dump     - Afficher les informations CPUID brutes des processeurs
  cpupower       - Configurer les paramètres de fréquence et économie d'énergie CPU
  fwupdmgr       - Gérer les mises à jour de firmware via LVFS
  fwupdtool      - Outil bas niveau pour les mises à jour de firmware (sudo)
  gpio-event-mon - Surveiller les événements sur une ligne GPIO
  gpio-hammer    - Tester des lignes GPIO par toggling rapide
  gpio-watch     - Surveiller les changements d'état d'une ligne GPIO
  hdparm         - Configurer les paramètres des disques ATA/SATA (sudo)
  iasl           - Compilateur/décompilateur ASL pour les tables ACPI
  intel-speed-select - Configurer les priorités de fréquence Intel SST (sudo)
  intel_sdsi     - Gérer les licences Intel Software Defined Silicon (sudo)
  isa-info       - Afficher les informations ISA disponibles sur le processeur
  lspci          - Lister les périphériques PCI connectés
  lsusb          - Lister les périphériques USB connectés
  nvme           - Gérer les disques NVMe (liste, santé, firmware) (sudo)
  pcscd          - Daemon PC/SC pour les lecteurs de cartes à puce (sudo)
  powernow-k8-decode - Décoder les informations de fréquence AMD PowerNow! K8
  setpci         - Lire ou écrire les registres de configuration PCI (sudo)
  smartctl       - Diagnostic S.M.A.R.T. des disques durs et SSD (sudo)
  thermald       - Daemon de gestion thermique Intel (sudo)
  thermald-set-pref - Définir les préférences thermiques thermald
  turbostat      - Afficher les fréquences CPU, puissance et états C Intel (sudo)
  update-pciids  - Mettre à jour la base de données des ID PCI (sudo)
  vendstat       - Afficher les statistiques de vendeur pour les nœuds IB
  vpddecode      - Décoder les données VPD IBM (Vital Product Data) (sudo)
  x86_energy_perf_policy - Définir la politique de performance énergétique x86 (sudo)

================================================================================
  DOMAINE 25 — UTILITAIRES DIVERS & OUTILS SPÉCIAUX
================================================================================
  Commandes diverses : documentation, conversion de texte, outils interactifs,
  utilitaires de terminal, gestion des fuseaux horaires, etc.

  accessdb       - Interroger la base de données whatis (pages man)
  accton         - Activer/désactiver la comptabilité des processus (sudo)
  activate-global-python-argcomplete - Activer argcomplete globalement pour bash
  addpart        - Informer le noyau d'une nouvelle partition (sudo)
  agetty         - Alternative à getty pour les terminaux série (sudo)
  alternatives   - Gérer les alternatives de commandes (sudo)
  antiword       - Convertir des fichiers Word .doc en texte ou PostScript
  antiword.bin   - Binaire antiword (alias)
  apropos        - Chercher des commandes dans les descriptions des pages man
  apropos.man-db - Version man-db de apropos
  ascii-xfr      - Transfert de fichiers en protocole ASCII (xmodem)
  authselect     - Sélectionner la source d'authentification système (sudo)
  bond2team      - Convertir une configuration bonding en configuration Team
  bootloaderspecification.sh - Script de spécification du bootloader
  ca-legacy      - Gérer les certificats CA legacy sur Fedora/RHEL (sudo)
  captoinfo      - Convertir une termcap en format terminfo
  catman         - Préformater les pages de manuel (sudo)
  chcp           - Changer la page de code du terminal
  chewing-cli    - Méthode de saisie phonétique chinoise en ligne de commande
  chvt           - Changer de terminal virtuel (sudo)
  chronyc        - Interface CLI pour le daemon de synchronisation NTP chronyd
  chronyd        - Daemon NTP (synchronisation de l'heure réseau) (sudo)
  consoletype    - Afficher le type de console courant
  cstool         - Outil de désassemblage multi-architecture (Capstone)
  deallocvt      - Libérer un terminal virtuel inutilisé (sudo)
  dialog         - Créer des boîtes de dialogue en mode texte (ncurses)
  distro         - Afficher les informations de la distribution Linux courante
  dos2unix       - Convertir les fins de ligne DOS (CRLF) en Unix (LF)
  dotlockfile    - Créer un fichier de verrouillage (dot lock)
  dpl4hydra.sh   - Script d'aide pour les attaques Hydra
  dump_fts       - Afficher les tables de fontes de la console
  dump_lfts.sh   - Afficher les tables de fontes linéaires (script)
  dump_mfts.sh   - Afficher les tables de fontes de la console (script)
  dumpkeys       - Afficher la table de translation du clavier (sudo)
  dumpmscat      - Afficher le catalogue de messages
  dumpnames      - Afficher les noms de fichiers d'une base TeX
  dumpseg        - Afficher les segments d'un fichier
  enchant-2      - Vérificateur orthographique multi-backend
  enchant-lsmod-2 - Lister les modules du vérificateur Enchant
  epiphany       - Navigateur web GNOME (GNOME Web)
  ex             - Éditeur de texte ex (mode ligne de vi)
  fastfetch      - Afficher les informations système de manière rapide et colorée
  fgconsole      - Afficher le numéro du terminal virtuel actif
  flexiblas      - Configurer la bibliothèque BLAS flexible (FlexiBLAS)
  fm             - Outil de gestion de fichiers léger en ligne de commande
  fribidi        - Implémenter l'algorithme bidirectionnel Unicode (RTL/LTR)
  gencat         - Générer des catalogues de messages NLS
  genhostid      - Générer un identifiant d'hôte unique (sudo)
  genl           - Outil de contrôle Generic Netlink (sudo)
  genl-ctrl-list - Lister les familles Generic Netlink
  getconf        - Afficher les valeurs de configuration du système POSIX
  getent         - Interroger les bases de données NSS (passwd, hosts, groups...)
  getkeycodes    - Afficher la carte de codes de touches du noyau (sudo)
  getmapdl       - Télécharger une carte de claviers
  getopt         - Analyser les options de scripts shell (GNU, version externe)
  gettext        - Obtenir une chaîne traduite (GNU gettext)
  gettext.sh     - Script shell pour l'internationalisation GNU gettext
  gpic           - Préprocesseur de graphiques PIC pour groff
  gr2fonttest    - Tester les polices Graphite2
  gtbl           - Préprocesseur de tableaux TBL pour groff
  hangul         - Saisir et traiter du texte coréen hangul
  hexdump        - Afficher le contenu binaire d'un fichier en hexadécimal
  hwclock        - Lire ou régler l'horloge matérielle (RTC) (sudo)
  iconv          - Convertir l'encodage de caractères d'un fichier
  iconvconfig    - Créer le cache des modules de conversion iconv (sudo)
  info           - Lire les pages Info (documentation GNU)
  infocmp        - Comparer ou afficher les descriptions terminfo
  infotocap      - Convertir une description terminfo en termcap
  ivstools       - Outils pour les fichiers de vecteurs initiaux (IVS)
  kasumi-unicode - Dictionnaire Anthy pour la saisie japonaise
  kbd_mode       - Afficher ou modifier le mode du clavier console (sudo)
  kbdinfo        - Afficher les informations du clavier actif
  kbdrate        - Modifier le taux de répétition et le délai du clavier (sudo)
  kdumpctl       - Contrôler le service kdump (capture de crash kernel) (sudo)
  kernel-install - Installer ou désinstaller un noyau Linux (sudo)
  kmod           - Gérer les modules du noyau (insmod, rmmod, modinfo, lsmod)
  less           - Paginer un fichier texte (interactif, avec recherche)
  lessecho       - Afficher les caractères spéciaux pour less
  lesskey        - Compiler les définitions de touches pour less
  lesspipe.sh    - Préprocesseur de less pour les fichiers compressés
  lexgrog        - Analyser les en-têtes de pages man
  lnstat         - Afficher les statistiques des tables de routage Linux
  loadkeys       - Charger une table de translation du clavier (sudo)
  loadunimap     - Charger la table Unicode pour la console (sudo)
  locale         - Afficher les paramètres de locale actuels
  localectl      - Gérer la locale et la disposition du clavier (systemd)
  localedef      - Compiler les définitions de locale
  locate         - Trouver des fichiers rapidement via la base de données locate
  look           - Trouver des mots commençant par une chaîne dans un dictionnaire
  mac2unix       - Convertir les fins de ligne Mac (CR) en Unix (LF)
  mailq          - Afficher la file d'attente des emails
  mailer         - Envoyer un email simple en ligne de commande
  man            - Afficher les pages de manuel
  man-recode     - Recoder les pages de manuel dans un autre encodage
  man.man-db     - Version man-db de la commande man
  mandb          - Construire ou mettre à jour la base de données man (sudo)
  manpath        - Afficher les répertoires de recherche des pages man
  mapscrn        - Charger une carte de translation de console (sudo)
  mediawriter    - Créer des clés USB bootables Fedora Media Writer
  minicom        - Émulateur de terminal pour ports série
  mirrorMappings - Afficher les mappings de miroirs de dépôts
  mirror_server  - Serveur de miroir de dépôts
  mirror_server_stop - Arrêter le serveur de miroir de dépôts
  modinfo        - Afficher les informations d'un module du noyau
  modprobe       - Charger ou décharger des modules du noyau (sudo)
  more           - Paginer un fichier texte (version simple)
  msgattrib      - Filtrer les messages d'un fichier .po selon leurs attributs
  msgcat         - Combiner plusieurs fichiers de catalogue de messages
  msgcmp         - Comparer un fichier .po avec son modèle .pot
  msgcomm        - Trouver les messages communs à deux fichiers .po
  msgconv        - Convertir l'encodage d'un fichier de catalogue de messages
  msgen          - Créer un catalogue anglais depuis un fichier .pot
  msgexec        - Exécuter une commande pour chaque message traduit
  msgfilter      - Appliquer un filtre à tous les messages d'un fichier .po
  msgfmt         - Compiler un fichier .po en fichier .mo binaire
  msgfmt.py      - Version Python de msgfmt
  msgfmt3.13.py  - msgfmt pour Python 3.13
  msgfmt3.py     - msgfmt pour Python 3
  msggrep        - Extraire les messages d'un fichier .po selon des critères
  msginit        - Initialiser un fichier .po pour une nouvelle locale
  msgmerge       - Fusionner un fichier .po avec un nouveau .pot
  msgunfmt       - Décompiler un fichier .mo en fichier .po lisible
  msguniq        - Supprimer les messages dupliqués d'un fichier .po
  nano           - Éditeur de texte simple pour le terminal
  ngettext       - Afficher une chaîne traduite au singulier ou pluriel
  nisdomainname  - Afficher ou définir le nom de domaine NIS
  normalizer     - Normaliser des chaînes Unicode (Python)
  orc-bugreport  - Générer un rapport de bug pour la bibliothèque ORC
  os-prober      - Détecter les autres systèmes d'exploitation installés (sudo)
  package-stash-conflicts - Détecter les conflits de paquets Perl
  page_owner_sort - Trier les informations de page_owner du noyau
  passim         - Partager des fichiers en cache via mDNS/HTTP local (sudo)
  passt          - Réseau user-mode pour les VM et conteneurs (sudo)
  passt.avx2     - passt optimisé pour les processeurs AVX2 (sudo)
  pasta          - Alias de passt pour les namespaces réseau (sudo)
  pasta.avx2     - pasta optimisé AVX2 (sudo)
  piconv         - Convertir l'encodage de fichiers (Perl)
  pinfo          - Visionneuse de pages Info avec navigation Lynx
  pktcdvd-check  - Vérifier les périphériques pktcdvd (CD/DVD en écriture par paquets)
  pktsetup       - Configurer un périphérique pktcdvd (CD/DVD)
  plistutil      - Convertir des fichiers plist entre XML et binaire
  plocate        - Trouver des fichiers très rapidement (base de données plocate)
  plocate-build  - Construire la base de données plocate (sudo)
  plymouth       - Contrôler le système de démarrage graphique Plymouth
  plymouth-set-default-theme - Définir le thème Plymouth par défaut (sudo)
  plymouthd      - Daemon du système de démarrage graphique Plymouth (sudo)
  preconv        - Convertir l'encodage d'un fichier pour groff
  prtstat        - Afficher les statistiques d'un processus (depuis /proc)
  qmi-firmware-update - Mettre à jour le firmware d'un modem QMI (sudo)
  qmi-network    - Gérer une connexion réseau via QMI
  qmicli         - Contrôler les modems via QMI en ligne de commande
  qphotorec      - Récupérer des fichiers supprimés (interface graphique Qt de photorec)
  quotacheck     - Vérifier l'utilisation des quotas disque (sudo)
  read           - Lire une ligne depuis l'entrée standard
  recode-sr-latin - Translittérer le serbe cyrillique en caractères latins
  register-python-argcomplete - Activer l'autocomplétion argcomplete
  renew-dummy-cert - Renouveler un certificat SSL auto-signé factice
  resizecons     - Redimensionner la console virtuelle (sudo)
  rfkill         - Activer/désactiver les interfaces sans fil (Wi-Fi, Bluetooth) (sudo)
  rnano          - Éditeur nano restreint (pour les comptes limités)
  rpcbind        - Daemon de correspondance ports/programmes RPC (sudo)
  rtacct         - Afficher les statistiques des tables de routage
  rtkitctl       - Contrôler le daemon RealtimeKit (sudo)
  rtmon          - Surveiller les événements de routage en temps réel (sudo)
  rtstat         - Afficher les statistiques de la table de routage
  runscript      - Exécuter un script de connexion pour minicom
  rx             - Recevoir un fichier via protocole xmodem
  rz             - Recevoir un fichier via protocole zmodem
  sane-find-scanner - Détecter les scanners SANE connectés
  scanimage      - Scanner une image avec un périphérique SANE
  scmp_sys_resolver - Résoudre les numéros d'appels système libseccomp
  script         - Enregistrer une session de terminal dans un fichier
  scriptlive     - Relire une session enregistrée par script en temps réel
  scriptreplay   - Rejouer une session enregistrée par script
  sdiff          - Comparer deux fichiers côte à côte
  secon          - Afficher les informations SELinux d'un contexte
  send2trash     - Déplacer des fichiers dans la corbeille (Python)
  setarch        - Modifier l'architecture rapportée par uname (sudo)
  setfont        - Charger une police dans la console virtuelle (sudo)
  setkeycodes    - Assigner des keycodes aux scancodes du clavier (sudo)
  setleds        - Afficher ou modifier l'état des LEDs du clavier (sudo)
  setmetamode    - Définir le comportement de la touche Meta du clavier (sudo)
  setpgid        - Définir le groupe de processus d'une commande
  setpriv        - Exécuter un programme avec des privilèges modifiés
  setsid         - Exécuter un programme dans une nouvelle session
  setterm        - Définir les attributs du terminal (couleurs, effets...)
  setup-nsssysinit     - Configurer NSS pour l'initialisation système
  setup-nsssysinit.sh  - Script de configuration NSS système
  setvtrgb       - Définir la palette de couleurs d'un terminal virtuel (sudo)
  setxkbmap      - Définir la disposition clavier X (XKB)
  sfconv         - Convertir des fichiers SoundFont
  showconsolefont - Afficher la police active de la console (sudo)
  showkey        - Afficher les codes de touches du clavier (sudo)
  showtime       - Afficher l'heure avec un format spécial
  slattach       - Attacher un protocole série à une interface réseau (sudo)
  slencheck      - Vérifier la longueur des chaînes dans un fichier de ressources
  sm-notify      - Envoyer les notifications NSM de redémarrage NFS (sudo)
  soelim         - Préprocesseur .so pour groff (incorporer des fichiers)
  soelim.groff   - Version groff de soelim
  sos            - Collecter les informations système pour le support technique
  sos-collector  - Collecter les informations depuis plusieurs nœuds (sos)
  sosreport      - Générer un rapport de diagnostic système complet (sudo)
  src-hilite-lesspipe.sh - Colorisation pour less avec source-highlight
  src-to-paps    - Convertir du code source en PostScript avec source-highlight
  stunbdc        - Outil STUN pour la traversée NAT
  stund          - Daemon STUN pour la traversée NAT (sudo)
  sx             - Envoyer un fichier via protocole xmodem
  sysctl         - Lire ou modifier les paramètres du noyau (sudo)
  sz             - Envoyer un fichier via protocole zmodem
  tabs           - Configurer les positions des tabulations du terminal
  tclsh          - Interpréteur de script Tcl
  tclsh8.6       - Interpréteur Tcl version 8.6
  teckit_compile - Compiler un fichier de mappage TECkit pour l'encodage
  tecla          - Bibliothèque d'édition de ligne de commande (test)
  testdisk       - Outil de récupération de partitions perdues
  testlibraw     - Tester la bibliothèque LibRaw (traitement RAW photo)
  tmon           - Outil de surveillance thermique du noyau Linux
  toe            - Lister tous les terminaux terminfo disponibles
  tor            - Réseau d'anonymisation Tor (routage en oignon) (sudo)
  tor-gencert    - Générer des certificats pour un nœud Tor (sudo)
  tor-print-ed-signing-cert - Afficher un certificat de signature Ed25519 Tor
  tor-resolve    - Résoudre un nom de domaine via le réseau Tor
  torify         - Rediriger les connexions d'un programme via Tor
  torsocks       - Bibliothèque pour rediriger les connexions via Tor
  translit       - Translittérer du texte (Unicode)
  trust          - Gérer les certificats de confiance p11-kit
  ts_calibrate   - Calibrer un écran tactile (tslib) (sudo)
  ts_conf        - Afficher la configuration tslib
  ts_finddev     - Trouver le périphérique d'écran tactile
  ts_print       - Afficher les événements de l'écran tactile
  ts_print_mt    - Afficher les événements multi-touch de l'écran tactile
  ts_print_raw   - Afficher les données brutes de l'écran tactile
  ts_test_mt     - Tester un écran tactile multi-touch
  ts_uinput      - Convertir les événements tslib en événements uinput
  ts_verify      - Vérifier la calibration de l'écran tactile
  tset           - Initialiser le terminal selon le type détecté
  tsig-keygen    - Générer des clés TSIG pour BIND/DNSSEC
  txtconv        - Convertir l'encodage d'un fichier texte
  tzselect       - Sélectionner un fuseau horaire de manière interactive
  ulockmgr_server - Serveur de gestion des verrous FUSE (sudo)
  unalias        - Supprimer un alias précédemment défini
  unique         - Filtrer ou identifier les lignes uniques (variante)
  unicode_start  - Activer le mode Unicode sur la console (sudo)
  unicode_stop   - Désactiver le mode Unicode sur la console (sudo)
  unix2dos       - Convertir les fins de ligne Unix (LF) en DOS (CRLF)
  unix2mac       - Convertir les fins de ligne Unix (LF) en Mac (CR)
  update-alternatives - Gérer les alternatives de commandes (sudo)
  update-pciids  - Mettre à jour la base de données des ID PCI (sudo)
  update-smart-drivedb - Mettre à jour la base de données smartmontools (sudo)
  updatedb       - Mettre à jour la base de données de plocate/locate (sudo)
  usleep         - Mettre en pause pour un nombre de microsecondes
  utmpdump       - Afficher le contenu des fichiers utmp/wtmp en texte
  uuidgen        - Générer un identifiant unique universel (UUID)
  uuidparse      - Analyser et afficher des informations sur un UUID
  vi             - Éditeur de texte vi (interface classique)
  video-downloader - Télécharger des vidéos depuis Internet (interface graphique)
  view           - Ouvrir vi en mode lecture seule
  vmcore-dmesg   - Extraire le journal dmesg d'un fichier vmcore (sudo)
  vstp           - Afficher les informations de protocole VSTP (Samba)
  warp           - Transférer des fichiers en pair-à-pair local (GNOME)
  whatis         - Afficher la description courte d'une commande (pages man)
  whatis.man-db  - Version man-db de whatis
  whereis        - Localiser les fichiers binaire, source et man d'une commande
  which          - Afficher le chemin complet d'une commande
  wish           - Interpréteur Tcl/Tk avec interface graphique
  wish8.6        - Interpréteur Tcl/Tk version 8.6
  write          - Envoyer un message à un utilisateur connecté
  xclip          - Copier/coller depuis le presse-papiers X en ligne de commande
  xclip-copyfile - Copier un fichier dans le presse-papiers X
  xclip-cutfile  - Couper un fichier dans le presse-papiers X
  xclip-pastefile - Coller le presse-papiers X dans un fichier
  xminicom       - Émulateur de terminal pour ports série (interface graphique)
  xorrecord      - Enregistrer des données sur CD/DVD (xorriso, mode record)
  xorriso        - Créer et modifier des images ISO 9660 et EL Torito
  xorriso-dd-target - Identifier la cible pour écrire une image ISO
  xorrisofs      - Créer des images ISO avec xorriso (mode mkisofs compatible)
  yplan          - Planificateur de tâches en ligne de commande
  zdump          - Afficher les informations de fuseau horaire
  zic            - Compiler une base de données de fuseaux horaires (sudo)
  zvbi-atsc-cc   - Décoder les sous-titres ATSC/CC depuis un flux numérique
  zvbi-chains    - Outil de débogage pour la bibliothèque VBI
  zvbi-ntsc-cc   - Décoder les sous-titres NTSC/CC depuis un flux analogique
  zvbid          - Daemon VBI pour la réception de télétexte (sudo)

================================================================================
  DOMAINE 26 — MTOOLS — ACCÈS DISQUES FAT
================================================================================
  Accès aux disques FAT (disquettes, partitions DOS) sans montage.

  mattrib        - Modifier les attributs d'un fichier FAT (lecture seule, caché...)
  mbadblocks     - Tester les blocs défectueux d'une disquette
  mcat           - Copier les données brutes d'un périphérique FAT
  mcd            - Changer de répertoire sur un lecteur FAT
  mcheck         - Vérifier la cohérence d'un disque FAT
  mcomp          - Comparer un fichier local avec un fichier FAT
  mcopy          - Copier des fichiers vers/depuis un disque FAT
  mdel           - Supprimer un fichier sur un disque FAT
  mdeltree       - Supprimer récursivement un répertoire FAT
  mdir           - Lister les fichiers d'un répertoire FAT
  mdu            - Afficher l'espace utilisé sur un disque FAT
  mformat        - Formater un disque FAT (disquette ou image)
  minfo          - Afficher les paramètres d'un lecteur FAT
  mkcp           - Copier un fichier et créer les répertoires FAT nécessaires
  mlabel         - Lire ou modifier l'étiquette de volume FAT
  mmd            - Créer un répertoire sur un disque FAT
  mmount         - Monter un disque FAT pour mtools
  mmove          - Déplacer ou renommer des fichiers sur un disque FAT
  mrd            - Supprimer un répertoire FAT
  mren           - Renommer un fichier ou répertoire FAT
  mshortname     - Afficher le nom court 8.3 d'un fichier FAT
  mshowfat       - Afficher les entrées FAT d'un fichier
  mtools         - Accéder aux disques FAT sans montage (commande principale)
  mtoolstest     - Tester la configuration de mtools
  mtype          - Afficher le contenu d'un fichier FAT
  mxtar          - Utiliser une disquette comme archive tar avec mtools
  mzip           - Gérer les disques ZIP Iomega avec mtools
  mkmanifest     - Créer un fichier manifeste pour mtools

================================================================================
  DOMAINE 27 — InfiniBand & RDMA
================================================================================
  Administration des réseaux InfiniBand et RDMA (Remote Direct Memory Access).

  ibaddr         - Afficher les adresses des ports InfiniBand
  ibcacheedit    - Modifier le cache de topologie InfiniBand
  ibccconfig     - Configurer le congestion control InfiniBand
  ibccquery      - Interroger la configuration de congestion InfiniBand
  ibclearcounters - Effacer les compteurs de ports InfiniBand
  ibclearerrors  - Effacer les erreurs de ports InfiniBand
  ibfindnodesusing.pl - Trouver les nœuds utilisant un port InfiniBand
  ibhosts        - Lister les hôtes du réseau InfiniBand
  ibidsverify.pl - Vérifier les identifiants InfiniBand
  iblinkinfo     - Afficher les informations des liens InfiniBand
  ibnetdiscover  - Découvrir la topologie d'un réseau InfiniBand
  ibnodes        - Lister tous les nœuds InfiniBand
  ibping         - Tester la connectivité InfiniBand
  ibportstate    - Afficher ou modifier l'état d'un port InfiniBand
  ibqueryerrors  - Afficher les erreurs des ports InfiniBand
  ibroute        - Afficher les tables de routage InfiniBand
  ibrouters      - Lister les routeurs InfiniBand
  ibstat         - Afficher les informations des contrôleurs InfiniBand
  ibstatus       - Afficher l'état des ports InfiniBand
  ibswitches     - Lister les commutateurs InfiniBand
  ibsysstat      - Afficher les statistiques système via InfiniBand
  ibtracert      - Tracer la route InfiniBand entre deux nœuds
  perfquery      - Interroger les compteurs de performance InfiniBand
  rdma           - Gérer les périphériques et ressources RDMA (sudo)
  saquery        - Interroger le SA (Subnet Administrator) InfiniBand
  sminfo         - Afficher les informations du gestionnaire de sous-réseau IB
  smpdump        - Capturer les paquets SMP InfiniBand
  smpquery       - Envoyer des requêtes SMP au gestionnaire InfiniBand
  vendstat       - Afficher les statistiques de vendeur pour les nœuds IB

================================================================================
  DOMAINE 28 — TPM2 — TRUSTED PLATFORM MODULE
================================================================================
  Outils tpm2-tools pour interagir avec le TPM2 (puce de sécurité hardware).
  Ces commandes nécessitent généralement des droits sudo ou le groupe tss.

  tpm2                    - Interface principale des outils tpm2-tools
  tpm2_activatecredential - Activer une credential sur le TPM2
  tpm2_certify            - Certifier la valeur courante d'un objet TPM2
  tpm2_certifyX509certutil - Générer un certificat X.509 depuis le TPM2
  tpm2_certifycreation    - Certifier la création d'un objet TPM2
  tpm2_changeauth         - Changer la valeur d'autorisation d'un objet TPM2
  tpm2_changeeps          - Changer la graine de provisionnement d'endossement
  tpm2_changepps          - Changer la graine de provisionnement de plateforme
  tpm2_checkquote         - Vérifier une citation TPM2
  tpm2_clear              - Effacer les hiérarchies TPM2 (sudo)
  tpm2_clearcontrol       - Contrôler la capacité d'effacement du TPM2 (sudo)
  tpm2_clockrateadjust    - Ajuster la fréquence de l'horloge TPM2
  tpm2_commit             - Exécuter une opération commit ECC sur le TPM2
  tpm2_create             - Créer un objet TPM2 (clé, données...)
  tpm2_createak           - Créer une clé d'attestation TPM2
  tpm2_createek           - Créer une clé d'endossement TPM2
  tpm2_createpolicy       - Créer une politique d'autorisation TPM2
  tpm2_createprimary      - Créer un objet primaire dans une hiérarchie TPM2
  tpm2_dictionarylockout  - Gérer le verrouillage dictionnaire TPM2 (sudo)
  tpm2_duplicate          - Dupliquer un objet TPM2 vers un autre TPM
  tpm2_ecdhkeygen         - Générer une clé éphémère ECDH sur le TPM2
  tpm2_ecdhzgen           - Calculer la clé partagée ECDH sur le TPM2
  tpm2_ecephemeral        - Générer une paire de clés éphémères EC TPM2
  tpm2_encodeobject       - Encoder un objet TPM2 en format PEM/DER
  tpm2_encryptdecrypt     - Chiffrer/déchiffrer des données avec le TPM2
  tpm2_eventlog           - Afficher le journal d'événements TPM2
  tpm2_evictcontrol       - Rendre un objet TPM2 persistant ou le supprimer
  tpm2_flushcontext       - Libérer des contextes TPM2 chargés
  tpm2_getcap             - Afficher les capacités du TPM2
  tpm2_getcommandauditdigest - Obtenir le condensat d'audit des commandes TPM2
  tpm2_geteccparameters   - Obtenir les paramètres ECC d'une courbe TPM2
  tpm2_getekcertificate   - Obtenir le certificat EK du TPM2
  tpm2_getpolicydigest    - Obtenir le condensat d'une politique TPM2
  tpm2_getrandom          - Générer des octets aléatoires depuis le TPM2
  tpm2_getsessionauditdigest - Obtenir le condensat d'audit d'une session TPM2
  tpm2_gettestresult      - Obtenir les résultats des tests auto du TPM2
  tpm2_gettime            - Obtenir l'horodatage signé du TPM2
  tpm2_hash               - Calculer un hachage cryptographique via le TPM2
  tpm2_hierarchycontrol   - Activer ou désactiver une hiérarchie TPM2 (sudo)
  tpm2_hmac               - Calculer un HMAC via le TPM2
  tpm2_import             - Importer un objet externe dans le TPM2
  tpm2_incrementalselftest - Lancer les tests auto incrémentaux du TPM2
  tpm2_load               - Charger un objet TPM2 depuis un fichier
  tpm2_loadexternal       - Charger un objet externe dans le TPM2
  tpm2_makecredential     - Créer une credential chiffrée pour le TPM2
  tpm2_nvcertify          - Certifier le contenu d'un index NV TPM2
  tpm2_nvdefine           - Créer un index de mémoire non-volatile TPM2
  tpm2_nvextend           - Étendre un index NV TPM2 avec des données
  tpm2_nvincrement        - Incrémenter un compteur NV TPM2
  tpm2_nvread             - Lire les données d'un index NV TPM2
  tpm2_nvreadlock         - Verrouiller en lecture un index NV TPM2
  tpm2_nvreadpublic       - Lire les attributs publics d'un index NV TPM2
  tpm2_nvsetbits          - Définir des bits dans un index NV TPM2 de type bitfield
  tpm2_nvundefine         - Supprimer un index NV TPM2
  tpm2_nvwrite            - Écrire des données dans un index NV TPM2
  tpm2_nvwritelock        - Verrouiller en écriture un index NV TPM2
  tpm2_pcrallocate        - Configurer l'allocation des PCR du TPM2
  tpm2_pcrevent           - Étendre un PCR avec les données d'un fichier haché
  tpm2_pcrextend          - Étendre un PCR TPM2 avec des données brutes
  tpm2_pcrread            - Lire les valeurs des PCR du TPM2
  tpm2_pcrreset           - Réinitialiser un PCR TPM2 (sudo)
  tpm2_policyauthorize    - Autoriser une politique TPM2 signée
  tpm2_policyauthorizenv  - Autoriser une politique depuis un index NV TPM2
  tpm2_policyauthvalue    - Exiger une valeur d'authentification dans la politique TPM2
  tpm2_policycommandcode  - Restreindre une politique TPM2 à une commande spécifique
  tpm2_policycountertimer - Politique TPM2 basée sur un compteur ou une horloge
  tpm2_policycphash       - Politique TPM2 basée sur le hachage des paramètres de commande
  tpm2_policyduplicationselect - Politique TPM2 pour la duplication d'objets
  tpm2_policylocality     - Restreindre une politique TPM2 à une localité spécifique
  tpm2_policynamehash     - Politique TPM2 basée sur le hachage du nom d'un objet
  tpm2_policynv           - Politique TPM2 basée sur le contenu d'un index NV
  tpm2_policynvwritten    - Politique TPM2 basée sur l'état d'écriture d'un NV
  tpm2_policyor           - Combiner plusieurs politiques TPM2 avec un OU logique
  tpm2_policypassword     - Exiger un mot de passe dans la politique TPM2
  tpm2_policypcr          - Politique TPM2 basée sur la valeur des PCR
  tpm2_policyrestart      - Réinitialiser une session de politique TPM2
  tpm2_policysecret       - Politique TPM2 basée sur un secret externe
  tpm2_policysigned       - Politique TPM2 basée sur une signature cryptographique
  tpm2_policytemplate     - Politique TPM2 basée sur un template d'objet
  tpm2_policyticket       - Utiliser un ticket dans une politique TPM2
  tpm2_print              - Analyser et afficher des structures de données TPM2
  tpm2_quote              - Créer une citation signée par le TPM2 (attestation)
  tpm2_rc_decode          - Décoder les codes de retour TPM2 en texte lisible
  tpm2_readclock          - Lire l'horloge interne du TPM2
  tpm2_readpublic         - Lire la partie publique d'un objet TPM2 chargé
  tpm2_rsadecrypt         - Déchiffrer des données RSA via le TPM2
  tpm2_rsaencrypt         - Chiffrer des données RSA via le TPM2
  tpm2_selftest           - Lancer les tests auto du TPM2
  tpm2_send               - Envoyer une commande brute au TPM2
  tpm2_sessionconfig      - Configurer les attributs d'une session TPM2
  tpm2_setclock           - Définir l'horloge interne du TPM2 (sudo)
  tpm2_setcommandauditstatus - Activer/désactiver l'audit d'une commande TPM2 (sudo)
  tpm2_setprimarypolicy   - Définir la politique d'une hiérarchie TPM2 primaire (sudo)
  tpm2_shutdown           - Arrêter le TPM2 proprement (sudo)
  tpm2_sign               - Signer des données avec une clé TPM2
  tpm2_startauthsession   - Démarrer une session d'authentification TPM2
  tpm2_startup            - Initialiser le TPM2 après un redémarrage (sudo)
  tpm2_stirrandom         - Ajouter de l'entropie au générateur aléatoire du TPM2
  tpm2_testparms          - Tester si le TPM2 supporte des paramètres cryptographiques
  tpm2_tr_encode          - Encoder un handle de référence transiente TPM2
  tpm2_unseal             - Extraire des données scellées par le TPM2
  tpm2_verifysignature    - Vérifier une signature cryptographique via le TPM2
  tpm2_zgen2phase         - Générer des clés Zegen en deux phases pour ECC sur le TPM2

================================================================================
  DOMAINE 29 — TSS2 — TCG SOFTWARE STACK (FAPI)
================================================================================
  Outils de haut niveau pour le TPM2 via l'API FAPI (Feature API) TSS2.
  Interface simplifiée pour les opérations courantes du TPM2.

  tss2                    - Interface principale TSS2 (TCG Software Stack FAPI)
  tss2_authorizepolicy    - Autoriser une politique FAPI
  tss2_changeauth         - Changer le mot de passe d'un objet FAPI
  tss2_createkey          - Créer une clé cryptographique via FAPI
  tss2_createnv           - Créer un index NV via FAPI
  tss2_createseal         - Créer un objet scellé via FAPI
  tss2_decrypt            - Déchiffrer des données via FAPI
  tss2_delete             - Supprimer un objet du magasin de clés FAPI
  tss2_encrypt            - Chiffrer des données via FAPI
  tss2_exportkey          - Exporter une clé depuis le magasin FAPI
  tss2_exportpolicy       - Exporter une politique FAPI
  tss2_getappdata         - Lire les données applicatives d'un objet FAPI
  tss2_getcertificate     - Obtenir le certificat d'un objet FAPI
  tss2_getdescription     - Lire la description d'un objet FAPI
  tss2_getinfo            - Afficher les informations du système FAPI
  tss2_getplatformcertificates - Obtenir les certificats de plateforme FAPI
  tss2_getrandom          - Générer des octets aléatoires via FAPI
  tss2_gettpm2object      - Obtenir les données brutes d'un objet TPM2 via FAPI
  tss2_gettpmblobs        - Obtenir les blobs binaires d'un objet TPM2 via FAPI
  tss2_import             - Importer une clé dans le magasin FAPI
  tss2_list               - Lister les objets du magasin de clés FAPI
  tss2_nvextend           - Étendre un index NV via FAPI
  tss2_nvincrement        - Incrémenter un compteur NV via FAPI
  tss2_nvread             - Lire un index NV via FAPI
  tss2_nvsetbits          - Définir des bits dans un index NV bitfield via FAPI
  tss2_nvwrite            - Écrire dans un index NV via FAPI
  tss2_pcrextend          - Étendre un PCR via FAPI
  tss2_pcrread            - Lire les valeurs des PCR via FAPI
  tss2_provision          - Provisionner le TPM2 via FAPI (sudo)
  tss2_quote              - Créer une citation signée (attestation) via FAPI
  tss2_setappdata         - Écrire les données applicatives d'un objet FAPI
  tss2_setcertificate     - Définir le certificat d'un objet FAPI
  tss2_setdescription     - Définir la description d'un objet FAPI
  tss2_sign               - Signer des données via FAPI
  tss2_unseal             - Extraire des données scellées via FAPI
  tss2_verifyquote        - Vérifier une citation (attestation) via FAPI
  tss2_verifysignature    - Vérifier une signature via FAPI
  tss2_writeauthorizenv   - Écrire une politique d'autorisation dans un NV via FAPI

================================================================================
  FIN DE LA DOCUMENTATION
================================================================================
  2816 commandes documentées | 29 domaines 
================================================================================
```
