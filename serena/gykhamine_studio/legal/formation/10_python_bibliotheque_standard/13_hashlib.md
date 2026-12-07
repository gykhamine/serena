```text
========================================================================================
  BIBLE HASHLIB — RÉFÉRENCE EXHAUSTIVE DU MODULE PYTHON
  LÉGENDE : [h] = hash object | [hm] = hmac | [util] = utilitaires
             [algo] = algorithmes | [sec] = sécurité
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Installation et imports                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Module standard Python pour le hachage cryptographique
  POURQUOI     : Intégrité des données, stockage de mots de passe, signatures, checksums.
  CONTEXTE     : Vérification de fichiers, authentification, blockchain, déduplication.

  IMPORTS :
    import hashlib                               Module principal (standard, sans installation)
    import hmac                                  HMAC — codes d'authentification à clé
    import secrets                               Génération sécurisée + comparaison constante
    import binascii                              Conversion hex/bytes utilitaire

  VÉRIFICATION DE L'ENVIRONNEMENT :
    hashlib.algorithms_available                 Ensemble de tous les algos disponibles (système)
    hashlib.algorithms_guaranteed               Ensemble des algos garantis sur toutes plateformes


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [algo]  Algorithmes disponibles                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Liste des algorithmes de hachage accessibles via hashlib
  POURQUOI     : Choisir le bon algorithme selon le besoin (vitesse vs sécurité).
  CONTEXTE     : Sécurité (SHA-2, SHA-3, BLAKE2), checksums (MD5, SHA-1), mots de passe.

  ── GARANTIS SUR TOUTES LES PLATEFORMES ──────────────────────────────────────────
    "md5"                                        MD5 — 128 bits — ⚠ déprécié (collisions)
    "sha1"                                       SHA-1 — 160 bits — ⚠ déprécié (collisions)
    "sha224"                                     SHA-224 — 224 bits
    "sha256"                                     SHA-256 — 256 bits — ✅ recommandé
    "sha384"                                     SHA-384 — 384 bits
    "sha512"                                     SHA-512 — 512 bits — ✅ recommandé
    "sha512_224"                                 SHA-512/224 — tronqué
    "sha512_256"                                 SHA-512/256 — tronqué
    "blake2b"                                    BLAKE2b — jusqu'à 512 bits — ✅ très rapide
    "blake2s"                                    BLAKE2s — jusqu'à 256 bits — ✅ très rapide

  ── DISPONIBLES SELON LA PLATEFORME (OpenSSL) ────────────────────────────────────
    "sha3_224"                                   SHA3-224 — 224 bits
    "sha3_256"                                   SHA3-256 — 256 bits — ✅ recommandé
    "sha3_384"                                   SHA3-384 — 384 bits
    "sha3_512"                                   SHA3-512 — 512 bits
    "shake_128"                                  SHAKE-128 — longueur variable (XOF)
    "shake_256"                                  SHAKE-256 — longueur variable (XOF)
    "md5-sha1"                                   Combinaison MD5+SHA1 — legacy TLS
    "ripemd160"                                  RIPEMD-160 — 160 bits (Bitcoin)
    "whirlpool"                                  Whirlpool — 512 bits
    "sm3"                                        SM3 — standard chinois — 256 bits

  ── ALGORITHMES KDF (dérivation de clé) ──────────────────────────────────────────
    hashlib.pbkdf2_hmac(...)                     PBKDF2 — dérivation depuis mot de passe
    hashlib.scrypt(...)                          Scrypt — résistant au matériel spécialisé

  EXEMPLES :
    print(hashlib.algorithms_guaranteed)
    # {'blake2b', 'blake2s', 'md5', 'sha1', 'sha224', 'sha256', 'sha384',
    #  'sha512', 'sha3_256', ...}
    print("sha256" in hashlib.algorithms_available)   # True


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [h]  Création d'un objet de hachage  —  hashlib.new / hashlib.<algo>             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Instancie un objet de hachage pour calculer une empreinte
  POURQUOI     : Point d'entrée de tout calcul de hash.
  CONTEXTE     : Toutes les opérations de hachage de données.

  FONCTIONS PRINCIPALES :
    hashlib.new("sha256")                        Crée un hash SHA-256 (nom dynamique)
    hashlib.new("sha256", data=b"msg")           Avec données initiales
    hashlib.new("sha256", usedforsecurity=True)  Explicitement sécuritaire (Python 3.9+)
    hashlib.new("md5", usedforsecurity=False)    MD5 pour usage non sécuritaire (checksum)

  ── CONSTRUCTEURS DIRECTS (plus rapides) ─────────────────────────────────────────
    hashlib.md5()                                Hash MD5
    hashlib.md5(b"données")                     MD5 avec données initiales
    hashlib.sha1()                               Hash SHA-1
    hashlib.sha224()                             Hash SHA-224
    hashlib.sha256()                             Hash SHA-256
    hashlib.sha256(b"données")                  SHA-256 avec données initiales
    hashlib.sha384()                             Hash SHA-384
    hashlib.sha512()                             Hash SHA-512
    hashlib.sha3_224()                           Hash SHA3-224
    hashlib.sha3_256()                           Hash SHA3-256
    hashlib.sha3_384()                           Hash SHA3-384
    hashlib.sha3_512()                           Hash SHA3-512
    hashlib.blake2b()                            BLAKE2b (paramètres avancés disponibles)
    hashlib.blake2s()                            BLAKE2s

  ── SHAKE (longueur variable — XOF) ──────────────────────────────────────────────
    hashlib.shake_128()                          SHAKE-128 (longueur au digest)
    hashlib.shake_256()                          SHAKE-256 (longueur au digest)

  EXEMPLES :
    h = hashlib.sha256()
    h = hashlib.new("sha256")
    h = hashlib.sha256(b"données initiales")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [h]  Méthodes de l'objet hash  —  update / digest / hexdigest / copy             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Opérations sur un objet de hachage instancié
  POURQUOI     : Alimenter l'objet en données et récupérer l'empreinte finale.
  CONTEXTE     : Hachage de fichiers volumineux (chunk par chunk), calculs incrémentaux.

  FONCTIONS PRINCIPALES :
    h.update(b"données")                         Ajoute des données au hash (bytes)
    h.update(b"suite")                           Peut être appelé plusieurs fois
    h.digest()                                   Retourne le hash en bytes bruts
    h.hexdigest()                                Retourne le hash en hexadécimal (str)
    h.copy()                                     Copie l'état courant du hash
    h.name                                       Nom de l'algorithme (str)
    h.digest_size                                Taille du hash en octets (int)
    h.block_size                                 Taille du bloc interne en octets (int)

  ── SHAKE (longueur variable) ─────────────────────────────────────────────────────
    h.digest(length)                             Hash de N octets (SHAKE uniquement)
    h.hexdigest(length)                          Hash hex de N octets (SHAKE uniquement)

  ── ÉQUIVALENCE update() ──────────────────────────────────────────────────────────
    h = hashlib.sha256()                         Ces deux écritures sont équivalentes :
    h.update(b"bonjour")
    h.update(b" monde")
    # ≡
    h = hashlib.sha256(b"bonjour monde")

  EXEMPLES :
    h = hashlib.sha256()
    h.update(b"bonjour")
    h.update(b" monde")
    print(h.hexdigest())     # empreinte SHA-256 en hex
    print(h.digest())        # empreinte en bytes bruts
    print(h.digest_size)     # 32
    print(h.block_size)      # 64
    print(h.name)            # 'sha256'

    # Copie pour obtenir deux hash depuis un même état intermédiaire
    h = hashlib.sha256(b"préfixe commun")
    h1 = h.copy()
    h2 = h.copy()
    h1.update(b"_branche_A")
    h2.update(b"_branche_B")
    print(h1.hexdigest(), h2.hexdigest())        # Deux hash distincts


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [h]  Hachage en une ligne  —  one-shot                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Calcule une empreinte directement sans créer d'objet intermédiaire
  POURQUOI     : Syntaxe concise pour des données déjà disponibles en mémoire.
  CONTEXTE     : Hachage de chaînes, tokens, identifiants courts.

  FONCTIONS PRINCIPALES :
    hashlib.sha256(b"données").hexdigest()       SHA-256 en hex (one-shot)
    hashlib.sha256(b"données").digest()          SHA-256 en bytes (one-shot)
    hashlib.sha512(b"données").hexdigest()       SHA-512 en hex
    hashlib.sha3_256(b"données").hexdigest()     SHA3-256 en hex
    hashlib.blake2b(b"données").hexdigest()      BLAKE2b en hex
    hashlib.md5(b"données").hexdigest()          MD5 en hex
    hashlib.new("sha256", b"données").hexdigest() Via new() en une ligne

  EXEMPLES :
    empreinte = hashlib.sha256(b"mon message").hexdigest()
    print(empreinte)
    # "...64 caractères hex..."

    # Hacher une chaîne Python (encode d'abord)
    texte = "Bonjour le monde"
    hash_str = hashlib.sha256(texte.encode("utf-8")).hexdigest()

    # Hacher un nombre
    val = 42
    hash_int = hashlib.sha256(str(val).encode()).hexdigest()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [h]  Hachage de fichiers  —  lecture par chunks                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Calcule l'empreinte d'un fichier potentiellement volumineux
  POURQUOI     : Charger un fichier entier en mémoire est inefficace pour les gros fichiers.
  CONTEXTE     : Vérification d'intégrité, déduplication, comparaison de fichiers.

  PATTERN RECOMMANDÉ :
    def hash_fichier(chemin, algo="sha256", chunk_size=65536):
        h = hashlib.new(algo)
        with open(chemin, "rb") as f:
            while chunk := f.read(chunk_size):
                h.update(chunk)
        return h.hexdigest()

  ── AVEC hashlib.file_digest (Python 3.11+) ──────────────────────────────────────
    hashlib.file_digest(fileobj, digest)         Hash d'un fichier en une ligne
    hashlib.file_digest(f, "sha256")             Retourne l'objet hash
    hashlib.file_digest(f, "sha256").hexdigest() Empreinte en hex

  EXEMPLES :
    # Python 3.11+
    with open("gros_fichier.iso", "rb") as f:
        h = hashlib.file_digest(f, "sha256")
    print(h.hexdigest())

    # Compatible toutes versions
    def sha256_fichier(chemin):
        h = hashlib.sha256()
        with open(chemin, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    print(sha256_fichier("mon_fichier.zip"))

    # Vérification d'intégrité (checksum téléchargement)
    hash_attendu = "abc123..."
    hash_calcule = sha256_fichier("fichier_telecharge.tar.gz")
    if hash_calcule == hash_attendu:
        print("✅ Intégrité vérifiée")
    else:
        print("❌ Fichier corrompu ou altéré")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [algo]  BLAKE2  —  blake2b / blake2s                                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Algorithme moderne, très rapide, avec fonctionnalités avancées
  POURQUOI     : Plus rapide que SHA-2 et SHA-3, sécurité comparable, supporte clé et sel.
  CONTEXTE     : Hachage haute performance, MAC sans HMAC, hash personnalisé.

  FONCTIONS PRINCIPALES :
    hashlib.blake2b()                            BLAKE2b — digest 1 à 64 octets (défaut 64)
    hashlib.blake2s()                            BLAKE2s — digest 1 à 32 octets (défaut 32)

  ── PARAMÈTRES BLAKE2b ────────────────────────────────────────────────────────────
    hashlib.blake2b(digest_size=32)              Taille de l'empreinte en octets (1-64)
    hashlib.blake2b(key=b"cle_secrete")         Clé (0-64 octets) — mode MAC
    hashlib.blake2b(salt=b"sel12345678901234")  Sel (0-16 octets) — personnalisation
    hashlib.blake2b(person=b"monappli00000000")  Personnalisation (0-16 octets)
    hashlib.blake2b(fanout=1)                    Fanout pour mode arbre (défaut=1)
    hashlib.blake2b(depth=1)                     Profondeur arbre (défaut=1)
    hashlib.blake2b(leaf_size=0)                 Taille feuille arbre
    hashlib.blake2b(node_offset=0)              Offset nœud arbre
    hashlib.blake2b(node_depth=0)              Profondeur nœud arbre
    hashlib.blake2b(inner_size=0)              Taille hash interne arbre
    hashlib.blake2b(last_node=False)            Dernier nœud arbre

  ── PARAMÈTRES BLAKE2s ────────────────────────────────────────────────────────────
    hashlib.blake2s(digest_size=16)             Taille empreinte (1-32 octets)
    hashlib.blake2s(key=b"cle")                 Clé (0-32 octets)
    hashlib.blake2s(salt=b"sel12345678")        Sel (0-8 octets)
    hashlib.blake2s(person=b"monapp00")         Personnalisation (0-8 octets)

  EXEMPLES :
    # Hash rapide 32 octets
    h = hashlib.blake2b(b"données", digest_size=32).hexdigest()

    # MAC avec clé (sans HMAC)
    mac = hashlib.blake2b(b"message", key=b"ma_cle_secrete").hexdigest()

    # Hash personnalisé par application (évite les collisions inter-contextes)
    h = hashlib.blake2b(
        b"données",
        digest_size=32,
        person=b"monapp_v1\x00\x00\x00\x00\x00\x00\x00"
    ).hexdigest()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [h]  SHA-3 et SHAKE  —  sha3_* / shake_*                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Famille SHA-3 (Keccak) et fonctions à longueur variable (XOF)
  POURQUOI     : Alternative à SHA-2 basée sur une construction différente (résistance post-SHA2).
  CONTEXTE     : Systèmes nécessitant diversification des algorithmes, tokens variables.

  FONCTIONS PRINCIPALES :
    hashlib.sha3_224(b"data").hexdigest()        SHA3-224 — 56 chars hex
    hashlib.sha3_256(b"data").hexdigest()        SHA3-256 — 64 chars hex
    hashlib.sha3_384(b"data").hexdigest()        SHA3-384 — 96 chars hex
    hashlib.sha3_512(b"data").hexdigest()        SHA3-512 — 128 chars hex

  ── SHAKE (Extendable Output Function — XOF) ─────────────────────────────────────
    hashlib.shake_128(b"data").digest(32)        32 octets de sortie
    hashlib.shake_128(b"data").digest(64)        64 octets de sortie
    hashlib.shake_256(b"data").digest(32)        32 octets depuis SHAKE-256
    hashlib.shake_256(b"data").hexdigest(32)     En hexadécimal
    # ⚠ digest(N) et hexdigest(N) sont obligatoires pour SHAKE (longueur requise)

  EXEMPLES :
    # SHA3-256
    print(hashlib.sha3_256(b"bonjour").hexdigest())

    # Token de longueur personnalisée avec SHAKE-256
    token = hashlib.shake_256(b"seed_aleatoire").hexdigest(20)  # 40 chars hex = 20 octets


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [h]  Dérivation de clé — PBKDF2  —  hashlib.pbkdf2_hmac                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Dérive une clé cryptographique depuis un mot de passe (PBKDF2-HMAC)
  POURQUOI     : Un mot de passe brut ne peut pas être stocké ou utilisé directement comme clé.
  CONTEXTE     : Stockage de mots de passe, dérivation de clés AES depuis passphrase.

  FONCTIONS PRINCIPALES :
    hashlib.pbkdf2_hmac(
        hash_name,                               Algorithme HMAC ("sha256", "sha512"...)
        password,                                Mot de passe en bytes
        salt,                                    Sel aléatoire en bytes (min 16 octets)
        iterations,                              Nombre d'itérations (min 600 000 NIST 2023)
        dklen=None                               Longueur dérivée (None = digest_size)
    )                                            Retourne des bytes

  PARAMÈTRES DÉTAILLÉS :
    hashlib.pbkdf2_hmac("sha256", pwd, salt, 480000)         32 octets (SHA-256 digest)
    hashlib.pbkdf2_hmac("sha256", pwd, salt, 480000, dklen=16)  16 octets (AES-128)
    hashlib.pbkdf2_hmac("sha256", pwd, salt, 480000, dklen=32)  32 octets (AES-256)
    hashlib.pbkdf2_hmac("sha512", pwd, salt, 210000)         64 octets (SHA-512 digest)
    hashlib.pbkdf2_hmac("sha256", pwd, salt, 600000)         Recommandation NIST 2023

  EXEMPLES :
    import os, hashlib, binascii

    password = b"mon_mot_de_passe_secret"
    salt     = os.urandom(16)                    # Sel aléatoire unique par utilisateur
    cle      = hashlib.pbkdf2_hmac("sha256", password, salt, 480000)
    print(binascii.hexlify(cle).decode())        # Clé dérivée en hex

    # Stockage : sauvegarder salt + cle ensemble
    # Vérification : recalculer avec même salt et comparer
    def verifier_mdp(mdp_entre, salt_stocke, cle_stockee):
        cle_calculee = hashlib.pbkdf2_hmac("sha256", mdp_entre, salt_stocke, 480000)
        return secrets.compare_digest(cle_calculee, cle_stockee)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [h]  Dérivation de clé — Scrypt  —  hashlib.scrypt                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Dérivation de clé résistante au matériel spécialisé (ASICs, GPUs)
  POURQUOI     : Plus résistant que PBKDF2 grâce à sa forte consommation mémoire.
  CONTEXTE     : Stockage de mots de passe haute sécurité, chiffrement de disque.

  FONCTIONS PRINCIPALES :
    hashlib.scrypt(
        password,                                Mot de passe (bytes)
        salt=salt,                               Sel (bytes, min 16 octets)
        n=2**14,                                 Coût CPU/mémoire (puissance de 2, min 2**14)
        r=8,                                     Taille de bloc (recommandé: 8)
        p=1,                                     Parallélisme (recommandé: 1)
        dklen=32                                 Longueur de la clé dérivée
    )

  PARAMÈTRES RECOMMANDÉS :
    n=2**14, r=8, p=1                            Interactif (login) — ~100ms
    n=2**20, r=8, p=1                            Sensible — ~1s, ~1GB RAM
    n=2**14, r=8, p=16                           CPU-bound (parallélisme accru)

  EXEMPLES :
    import hashlib, os

    salt = os.urandom(16)
    cle  = hashlib.scrypt(b"mot_de_passe", salt=salt, n=2**14, r=8, p=1, dklen=32)
    print(cle.hex())


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hm]  HMAC — codes d'authentification  —  module hmac                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Calcule un MAC (Message Authentication Code) à partir d'une clé secrète
  POURQUOI     : Authentifie l'origine et l'intégrité d'un message sans chiffrement.
  CONTEXTE     : Signatures d'API, webhooks, cookies signés, vérification de tokens.

  FONCTIONS PRINCIPALES :
    import hmac

    hmac.new(key, msg=None, digestmod="")        Crée un objet HMAC
    hmac.new(key, msg, digestmod="sha256")       HMAC-SHA256 avec données initiales
    hmac.new(key, msg, digestmod=hashlib.sha256) Avec objet hashlib (ou callable)
    hmac.digest(key, msg, digest)               HMAC one-shot (Python 3.7+) — plus rapide
    hmac.digest(key, msg, "sha256")             Retourne bytes directement
    hmac.compare_digest(a, b)                   Comparaison à temps constant (anti-timing)

  ── MÉTHODES DE L'OBJET HMAC ──────────────────────────────────────────────────────
    h = hmac.new(key, digestmod="sha256")
    h.update(b"données")                        Ajoute des données
    h.digest()                                  MAC en bytes
    h.hexdigest()                               MAC en hexadécimal
    h.copy()                                    Copie l'état courant
    h.name                                      "hmac-sha256" (str)
    h.digest_size                               Taille du MAC en octets

  EXEMPLES :
    import hmac, hashlib, os

    cle = os.urandom(32)
    msg = b"données à authentifier"

    # Calcul du MAC
    mac = hmac.digest(cle, msg, "sha256")
    print(mac.hex())

    # Vérification sécurisée (temps constant — anti-timing attack)
    mac_recu = recuperer_mac_depuis_requete()
    if hmac.compare_digest(mac, mac_recu):
        print("✅ Authentifié")
    else:
        print("❌ MAC invalide")

    # API webhooks (ex: GitHub, Stripe)
    def verifier_webhook(payload, signature_recue, secret):
        mac_attendu = hmac.digest(secret.encode(), payload, "sha256")
        return hmac.compare_digest(mac_attendu, bytes.fromhex(signature_recue))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sec]  Comparaison sécurisée  —  secrets.compare_digest / hmac.compare_digest    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Compare deux valeurs en temps constant pour éviter les attaques temporelles
  POURQUOI     : Une comparaison == s'arrête au premier octet différent → fuite d'information.
  CONTEXTE     : Vérification de MACs, tokens, mots de passe hachés, signatures.

  FONCTIONS PRINCIPALES :
    hmac.compare_digest(a, b)                    Comparaison à temps constant (bytes ou str)
    secrets.compare_digest(a, b)                Alias de hmac.compare_digest (Python 3.6+)

  ⚠  RÈGLES D'USAGE :
    # TOUJOURS utiliser compare_digest pour comparer des secrets
    # NE JAMAIS utiliser ==, !=, ou d'autres comparaisons directes
    # Les deux arguments doivent être du même type (bytes ou str)

  EXEMPLES :
    import hmac, secrets

    # Correct ✅
    if hmac.compare_digest(hash_calcule, hash_attendu):
        pass

    # Incorrect ❌ (vulnérable aux timing attacks)
    if hash_calcule == hash_attendu:
        pass


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Conversions et encodages  —  hex / bytes / binascii                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Convertit les empreintes entre formats bytes, hex, base64, int
  POURQUOI     : Les hash sont des bytes bruts — souvent nécessaire de les formater.
  CONTEXTE     : Stockage en base de données, affichage, comparaison, transmission.

  CONVERSIONS BYTES → HEX :
    h.hexdigest()                                Hex directement depuis l'objet hash
    h.digest().hex()                             Via méthode .hex() des bytes
    binascii.hexlify(h.digest())                Via binascii (retourne bytes)
    binascii.hexlify(h.digest()).decode()        Hex en str
    h.digest().hex().upper()                     Hex en majuscules

  CONVERSIONS HEX → BYTES :
    bytes.fromhex("a3f1...")                     Hex str → bytes
    binascii.unhexlify("a3f1...")               Hex str → bytes (alias)

  CONVERSIONS BYTES → BASE64 :
    import base64
    base64.b64encode(h.digest())                Encodage Base64 standard (bytes)
    base64.b64encode(h.digest()).decode()        Base64 en str
    base64.urlsafe_b64encode(h.digest())        Base64 URL-safe (pour tokens)
    base64.urlsafe_b64encode(h.digest()).decode().rstrip("=")  Sans padding

  CONVERSIONS BYTES → INT :
    int.from_bytes(h.digest(), "big")           Hash comme entier (big-endian)
    int.from_bytes(h.digest(), "little")        Hash comme entier (little-endian)

  EXEMPLES :
    h = hashlib.sha256(b"test")

    print(h.hexdigest())                         # "9f86d081..."
    print(h.digest().hex())                      # idem
    print(h.digest().hex().upper())              # "9F86D081..."
    print(base64.b64encode(h.digest()).decode()) # "n4bQgYhM..."
    print(int.from_bytes(h.digest(), "big"))     # grand entier


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sec]  Bonnes pratiques et cas d'usage                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Patterns recommandés selon les différents cas d'usage
  POURQUOI     : Un mauvais choix d'algorithme ou d'usage peut créer des vulnérabilités.
  CONTEXTE     : Guide de décision pour choisir le bon outil selon le besoin.

  ── INTÉGRITÉ DE FICHIER (checksum) ──────────────────────────────────────────────
    ✅ SHA-256 ou SHA-512                        Sécurisé et largement supporté
    ✅ BLAKE2b                                   Plus rapide que SHA-2
    ⚠  MD5 / SHA-1                              Non sécurisés — collisions connues
                                                 (acceptable UNIQUEMENT pour checksum non sécuritaire)

  ── STOCKAGE DE MOTS DE PASSE ─────────────────────────────────────────────────────
    ✅ hashlib.scrypt()                          Meilleur choix (résistant GPU/ASIC)
    ✅ hashlib.pbkdf2_hmac("sha256", ..., 600000) NIST recommandé
    ✅ bcrypt (module externe)                   Très répandu
    ✅ argon2 (module externe)                   Champion Password Hashing Competition
    ❌ SHA-256(mot_de_passe)                    JAMAIS sans sel ni itérations
    ❌ MD5, SHA-1                               JAMAIS pour les mots de passe

  ── AUTHENTICATION DE MESSAGE (MAC) ──────────────────────────────────────────────
    ✅ hmac.digest(cle, msg, "sha256")           Standard, rapide
    ✅ BLAKE2b avec key=                         Plus rapide que HMAC-SHA256
    ❌ hash(cle + msg)                           Vulnérable à l'attaque par extension

  ── IDENTIFIANTS / TOKENS ─────────────────────────────────────────────────────────
    ✅ secrets.token_hex(32)                     Token aléatoire 64 chars hex
    ✅ secrets.token_urlsafe(32)                 Token URL-safe Base64
    ✅ hashlib.sha256(id.encode()).hexdigest()   Hash d'identifiant (non-secret)

  ── DÉDUPLICATION / FINGERPRINT ───────────────────────────────────────────────────
    ✅ SHA-256 ou BLAKE2b                        Empreinte de contenu
    ✅ hashlib.sha256(contenu).hexdigest()       Détection de doublons

  EXEMPLES COMPLETS :

    # ── Stockage sécurisé de mot de passe ──
    import hashlib, os, secrets

    def hasher_mdp(mdp: str) -> tuple[bytes, bytes]:
        salt = os.urandom(16)
        cle  = hashlib.scrypt(mdp.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
        return salt, cle

    def verifier_mdp(mdp: str, salt: bytes, cle_stockee: bytes) -> bool:
        cle = hashlib.scrypt(mdp.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
        return secrets.compare_digest(cle, cle_stockee)

    salt, cle = hasher_mdp("MonMotDePasse!")
    print(verifier_mdp("MonMotDePasse!", salt, cle))     # True
    print(verifier_mdp("MauvaisMdp", salt, cle))         # False

    # ── Vérification d'intégrité de fichier ──
    def verifier_fichier(chemin: str, sha256_attendu: str) -> bool:
        h = hashlib.sha256()
        with open(chemin, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return secrets.compare_digest(h.hexdigest(), sha256_attendu)

    # ── Signature de webhook ──
    def signer_payload(payload: bytes, secret: bytes) -> str:
        return "sha256=" + hmac.digest(secret, payload, "sha256").hex()

    def verifier_webhook(payload: bytes, sig_recue: str, secret: bytes) -> bool:
        sig_attendue = "sha256=" + hmac.digest(secret, payload, "sha256").hex()
        return hmac.compare_digest(sig_attendue, sig_recue)


========================================================================================
  RÉCAPITULATIF DES IMPORTS
========================================================================================

  import hashlib                               Hachage principal
  import hmac                                  HMAC (authentification de message)
  import secrets                               compare_digest + génération de tokens
  import binascii                              Conversion hex ↔ bytes
  import base64                                Conversion bytes ↔ Base64
  import os                                    os.urandom() pour les sels

  # Tailles des empreintes (digest_size en octets) :
  # MD5       → 16 oct  (32 hex)    ⚠ déprécié
  # SHA-1     → 20 oct  (40 hex)    ⚠ déprécié
  # SHA-224   → 28 oct  (56 hex)
  # SHA-256   → 32 oct  (64 hex)    ✅ recommandé
  # SHA-384   → 48 oct  (96 hex)
  # SHA-512   → 64 oct  (128 hex)   ✅ recommandé
  # SHA3-256  → 32 oct  (64 hex)    ✅ recommandé
  # SHA3-512  → 64 oct  (128 hex)
  # BLAKE2b   → 1-64 oct (variable) ✅ très rapide
  # BLAKE2s   → 1-32 oct (variable) ✅ très rapide

========================================================================================
```
