```text
========================================================================================
  BIBLE SQLITE3 & PICKLE — RÉFÉRENCE EXHAUSTIVE DES MODULES PYTHON
  LÉGENDE : [sq] = sqlite3 | [pk] = pickle | [conn] = Connection
             [cur] = Cursor | [row] = Row
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  Installation et imports  —  sqlite3                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Module intégré Python pour interagir avec des bases SQLite
  POURQUOI     : SQLite est une base de données embarquée, sans serveur, idéale pour
                 les applications locales, les prototypes et les petits projets.
  CONTEXTE     : Stockage local, applications desktop, tests, caches, logs structurés.

  IMPORTS :
    import sqlite3                               Module standard, aucune installation
    from sqlite3 import Error                    Classe d'exception principale

  VÉRIFICATION :
    sqlite3.version                              Version du module Python sqlite3
    sqlite3.sqlite_version                       Version de la bibliothèque SQLite C
    sqlite3.sqlite_version_info                  Tuple (major, minor, patch)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  Connexion  —  sqlite3.connect                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Ouvre ou crée une base de données SQLite
  POURQUOI     : Point d'entrée obligatoire avant toute opération.
  CONTEXTE     : Fichier local, base en mémoire, connexions temporaires.

  FONCTIONS PRINCIPALES :
    sqlite3.connect("base.db")                   Ouvre/crée un fichier SQLite
    sqlite3.connect(":memory:")                  Base en mémoire (temporaire, très rapide)
    sqlite3.connect("base.db", timeout=10)       Attente max (s) si base verrouillée
    sqlite3.connect("base.db", check_same_thread=False)  Multi-thread (Flask/Django)
    sqlite3.connect("base.db", isolation_level=None)     Mode autocommit
    sqlite3.connect("base.db", isolation_level="DEFERRED")   Transaction différée (défaut)
    sqlite3.connect("base.db", isolation_level="IMMEDIATE")  Transaction immédiate
    sqlite3.connect("base.db", isolation_level="EXCLUSIVE")  Transaction exclusive
    sqlite3.connect("base.db", detect_types=sqlite3.PARSE_DECLTYPES)  Types déclarés
    sqlite3.connect("base.db", detect_types=sqlite3.PARSE_COLNAMES)   Types par alias
    sqlite3.connect("base.db", cached_statements=128)   Cache de requêtes compilées
    sqlite3.connect("file:base.db?mode=ro", uri=True)   URI mode lecture seule
    sqlite3.connect("file:base.db?mode=rwc", uri=True)  URI mode lecture/écriture/création

  ── FERMETURE ─────────────────────────────────────────────────────────────────────
    conn.close()                                 Ferme la connexion

  ── CONTEXT MANAGER (recommandé) ──────────────────────────────────────────────────
    with sqlite3.connect("base.db") as conn:     Commit auto si pas d'exception
        ...                                      Rollback auto en cas d'exception
                                                 ⚠ Ne ferme PAS la connexion

  EXEMPLES :
    conn = sqlite3.connect("ma_base.db")
    cur  = conn.cursor()
    # ... opérations ...
    conn.commit()
    conn.close()

    # Recommandé avec context manager
    with sqlite3.connect("ma_base.db") as conn:
        conn.execute("INSERT INTO t VALUES (1, 'a')")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  Curseur  —  conn.cursor / conn.execute                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Objet qui exécute les requêtes SQL et parcourt les résultats
  POURQUOI     : Interface principale pour envoyer du SQL et récupérer les résultats.
  CONTEXTE     : Toutes les opérations CRUD, DDL, transactions.

  CRÉATION :
    cur = conn.cursor()                          Crée un curseur standard
    cur = conn.cursor(sqlite3.Row)              Curseur avec Row factory (accès par nom)

  ── EXÉCUTION ─────────────────────────────────────────────────────────────────────
    cur.execute(sql)                             Exécute une requête SQL
    cur.execute(sql, params)                     Requête paramétrée (tuple ou dict)
    cur.executemany(sql, seq_params)             Exécute pour une séquence de paramètres
    cur.executescript(script_sql)               Exécute un script SQL multi-instructions
    conn.execute(sql)                            Raccourci sans créer de curseur explicite
    conn.execute(sql, params)                    Raccourci paramétré
    conn.executemany(sql, seq)                   Raccourci executemany
    conn.executescript(script)                   Raccourci executescript

  ── PARAMÈTRES (anti-injection SQL) ───────────────────────────────────────────────
    cur.execute("SELECT * FROM t WHERE id=?", (1,))         Positionnels (tuple)
    cur.execute("SELECT * FROM t WHERE id=?", [1])          Positionnels (liste)
    cur.execute("SELECT * FROM t WHERE id=:id", {"id": 1})  Nommés (dict)
    cur.execute("INSERT INTO t VALUES (?,?)", (1, "nom"))    Multi-colonnes positionnels
    cur.execute("INSERT INTO t VALUES (:id,:nom)", {"id":1,"nom":"a"})  Nommés

  ── LECTURE DES RÉSULTATS ─────────────────────────────────────────────────────────
    cur.fetchone()                               Retourne la prochaine ligne (tuple ou None)
    cur.fetchmany(size=5)                        Retourne N lignes (liste de tuples)
    cur.fetchall()                               Retourne toutes les lignes (liste)
    for row in cur:                              Itération ligne par ligne (efficace mémoire)
    cur.description                              Métadonnées des colonnes (nom, type...)
    cur.rowcount                                 Nombre de lignes affectées (INSERT/UPDATE/DELETE)
    cur.lastrowid                                ID de la dernière ligne insérée
    cur.arraysize                                Taille par défaut de fetchmany (défaut=1)

  ── PROPRIÉTÉS ────────────────────────────────────────────────────────────────────
    cur.connection                               Connexion parente du curseur
    cur.close()                                  Ferme le curseur

  EXEMPLES :
    cur = conn.cursor()
    cur.execute("SELECT * FROM utilisateurs WHERE actif=?", (1,))
    for row in cur:
        print(row)

    cur.executemany("INSERT INTO t(a,b) VALUES (?,?)", [(1,"x"),(2,"y"),(3,"z")])
    conn.commit()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  DDL — Création de tables  —  CREATE, DROP, ALTER                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Définit la structure de la base de données
  POURQUOI     : Créer, modifier ou supprimer des tables, index et vues.
  CONTEXTE     : Initialisation de la base, migrations de schéma.

  TYPES SQLite :
    INTEGER                                      Entier signé (1,2,3,4,6 ou 8 octets)
    REAL                                         Flottant 64 bits
    TEXT                                         Chaîne de caractères encodée UTF-8/16
    BLOB                                         Données binaires brutes
    NULL                                         Valeur nulle
    NUMERIC                                      Nombre (stocké comme INTEGER ou REAL si possible)

  CRÉATION :
    CREATE TABLE IF NOT EXISTS t (id INTEGER PRIMARY KEY, nom TEXT NOT NULL)
    CREATE TABLE t (id INTEGER PRIMARY KEY AUTOINCREMENT, ...)   Auto-incrément
    CREATE TABLE t (a INTEGER, b TEXT, PRIMARY KEY (a, b))       Clé primaire composée
    CREATE TABLE enfant (id INTEGER, parent_id INTEGER,
        FOREIGN KEY (parent_id) REFERENCES parent(id))           Clé étrangère
    CREATE TABLE t (val REAL DEFAULT 0.0)                        Valeur par défaut
    CREATE TABLE t (col TEXT UNIQUE)                             Contrainte UNIQUE
    CREATE TABLE t (col TEXT CHECK(length(col) > 0))             Contrainte CHECK
    CREATE TEMPORARY TABLE t (...)                               Table temporaire
    CREATE TABLE t2 AS SELECT * FROM t1                          Table depuis SELECT

  INDEX :
    CREATE INDEX idx ON t(col)                   Index simple
    CREATE UNIQUE INDEX idx ON t(col)            Index unique
    CREATE INDEX IF NOT EXISTS idx ON t(col)     Sans erreur si existe déjà
    CREATE INDEX idx ON t(a, b)                  Index composé
    DROP INDEX IF EXISTS idx                     Supprime un index

  VUES :
    CREATE VIEW v AS SELECT a,b FROM t WHERE ...  Crée une vue
    CREATE VIEW IF NOT EXISTS v AS SELECT ...
    DROP VIEW IF EXISTS v                        Supprime une vue

  MODIFICATION :
    ALTER TABLE t ADD COLUMN col TEXT DEFAULT ''  Ajoute une colonne
    ALTER TABLE t RENAME TO nouveau_nom          Renomme la table
    ALTER TABLE t RENAME COLUMN ancien TO nouveau Renomme une colonne (SQLite 3.25+)
    DROP TABLE IF EXISTS t                       Supprime une table

  EXEMPLES :
    conn.execute("""
        CREATE TABLE IF NOT EXISTS utilisateurs (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            nom   TEXT    NOT NULL,
            email TEXT    UNIQUE NOT NULL,
            age   INTEGER DEFAULT 0,
            actif INTEGER DEFAULT 1
        )
    """)
    conn.commit()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  DML — Manipulation de données  —  INSERT, UPDATE, DELETE, SELECT            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Insère, modifie, supprime et interroge les données
  POURQUOI     : Opérations CRUD quotidiennes sur la base de données.
  CONTEXTE     : Applications CRUD, rapports, analyses, gestion de données.

  ── INSERT ────────────────────────────────────────────────────────────────────────
    INSERT INTO t (a, b) VALUES (?, ?)           Insertion paramétrée
    INSERT INTO t VALUES (?, ?, ?)               Toutes les colonnes
    INSERT OR IGNORE INTO t (a) VALUES (?)       Ignore si contrainte violée
    INSERT OR REPLACE INTO t (a) VALUES (?)      Remplace si contrainte violée
    INSERT OR ROLLBACK INTO t (a) VALUES (?)     Rollback si contrainte violée
    INSERT INTO t SELECT * FROM t2               Insertion depuis SELECT
    INSERT INTO t (a,b) VALUES (?,?) RETURNING id  Retourne les colonnes insérées

  ── UPDATE ────────────────────────────────────────────────────────────────────────
    UPDATE t SET col=? WHERE id=?                Mise à jour paramétrée
    UPDATE t SET a=?, b=? WHERE c=?              Plusieurs colonnes
    UPDATE t SET col=col+1 WHERE id=?            Incrément
    UPDATE OR IGNORE t SET col=? WHERE id=?      Ignore si contrainte

  ── DELETE ────────────────────────────────────────────────────────────────────────
    DELETE FROM t WHERE id=?                     Suppression paramétrée
    DELETE FROM t                                Supprime toutes les lignes
    DELETE FROM t WHERE id IN (?,?,?)            Suppression multiple

  ── SELECT ────────────────────────────────────────────────────────────────────────
    SELECT * FROM t                              Toutes les colonnes
    SELECT a, b FROM t WHERE c=?                 Colonnes spécifiques
    SELECT * FROM t ORDER BY col ASC             Tri croissant
    SELECT * FROM t ORDER BY col DESC            Tri décroissant
    SELECT * FROM t LIMIT 10                     Limite les résultats
    SELECT * FROM t LIMIT 10 OFFSET 20           Pagination
    SELECT DISTINCT col FROM t                   Valeurs uniques
    SELECT COUNT(*) FROM t                       Nombre de lignes
    SELECT COUNT(*), AVG(age), MAX(age) FROM t   Agrégats
    SELECT a, COUNT(*) FROM t GROUP BY a         Groupement
    SELECT a, COUNT(*) FROM t GROUP BY a HAVING COUNT(*) > 1
    SELECT * FROM t WHERE col LIKE '%motif%'     Recherche partielle
    SELECT * FROM t WHERE col IN (?,?,?)         Filtre liste
    SELECT * FROM t WHERE col BETWEEN ? AND ?    Intervalle
    SELECT * FROM t WHERE col IS NULL            Valeurs nulles
    SELECT * FROM t WHERE col IS NOT NULL
    SELECT t1.a, t2.b FROM t1 JOIN t2 ON t1.id=t2.fk         INNER JOIN
    SELECT t1.a, t2.b FROM t1 LEFT JOIN t2 ON t1.id=t2.fk    LEFT JOIN
    SELECT * FROM t1 UNION SELECT * FROM t2      Union de résultats
    SELECT * FROM t1 UNION ALL SELECT * FROM t2  Union avec doublons
    WITH cte AS (SELECT ...) SELECT * FROM cte   CTE (requête nommée)

  EXEMPLES :
    conn.execute("INSERT INTO utilisateurs (nom, email) VALUES (?,?)", ("Alice","a@x.fr"))
    conn.execute("UPDATE utilisateurs SET actif=0 WHERE id=?", (3,))
    conn.execute("DELETE FROM utilisateurs WHERE age < ?", (18,))
    rows = conn.execute("SELECT * FROM utilisateurs WHERE actif=1").fetchall()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  Transactions  —  commit, rollback, isolation_level                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gère l'atomicité des opérations (tout ou rien)
  POURQUOI     : Garantir la cohérence des données en cas d'erreur.
  CONTEXTE     : Insertions en masse, opérations critiques, migrations.

  FONCTIONS PRINCIPALES :
    conn.commit()                                Valide toutes les opérations en attente
    conn.rollback()                              Annule toutes les opérations non commitées
    conn.in_transaction                          Vrai si une transaction est en cours

  ── MODES DE TRANSACTION ──────────────────────────────────────────────────────────
    isolation_level=None                         Autocommit (chaque opération est commitée)
    isolation_level="DEFERRED"                   Différée (défaut) — commence au 1er accès
    isolation_level="IMMEDIATE"                  Immédiate — verrou dès BEGIN
    isolation_level="EXCLUSIVE"                  Exclusive — verrou complet sur la base

  ── TRANSACTION EXPLICITE ─────────────────────────────────────────────────────────
    conn.execute("BEGIN")                        Commence explicitement une transaction
    conn.execute("BEGIN IMMEDIATE")
    conn.execute("SAVEPOINT nom")               Crée un point de sauvegarde
    conn.execute("RELEASE nom")                 Libère un savepoint
    conn.execute("ROLLBACK TO nom")             Rollback jusqu'au savepoint

  EXEMPLES :
    try:
        conn.execute("INSERT INTO comptes VALUES (1, 1000)")
        conn.execute("UPDATE comptes SET solde=solde-100 WHERE id=1")
        conn.execute("UPDATE comptes SET solde=solde+100 WHERE id=2")
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  Row Factory et types  —  row_factory / detect_types                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Personnalise le format des résultats retournés par les curseurs
  POURQUOI     : Accéder aux colonnes par nom plutôt que par index.
  CONTEXTE     : Code plus lisible, intégration avec des dataclasses ou des dicts.

  FONCTIONS PRINCIPALES :
    conn.row_factory = sqlite3.Row              Accès aux colonnes par nom et index
    row["nom"]                                  Accès par nom de colonne
    row[0]                                      Accès par index
    row.keys()                                  Liste des noms de colonnes
    dict(row)                                   Convertit en dictionnaire
    tuple(row)                                  Convertit en tuple

  ── ROW FACTORY CUSTOM ────────────────────────────────────────────────────────────
    conn.row_factory = lambda cur, row: dict(   Retourne des dicts directement
        zip([d[0] for d in cur.description], row))

    from dataclasses import dataclass
    @dataclass
    class User:
        id: int
        nom: str

    def user_factory(cur, row):
        fields = [d[0] for d in cur.description]
        return User(**dict(zip(fields, row)))
    conn.row_factory = user_factory

  ── TYPES PERSONNALISÉS ────────────────────────────────────────────────────────────
    sqlite3.register_adapter(type_python, func)  Enregistre un adapter Python→SQLite
    sqlite3.register_converter("NOM", func)      Enregistre un converter SQLite→Python

    import datetime
    sqlite3.register_adapter(datetime.date, lambda d: d.isoformat())
    sqlite3.register_converter("DATE", lambda s: datetime.date.fromisoformat(s.decode()))
    conn = sqlite3.connect("base.db", detect_types=sqlite3.PARSE_DECLTYPES)

  EXEMPLES :
    conn.row_factory = sqlite3.Row
    cur = conn.execute("SELECT * FROM utilisateurs")
    for row in cur:
        print(row["nom"], row["email"])          # Accès par nom

    rows_as_dicts = [dict(r) for r in conn.execute("SELECT * FROM t").fetchall()]


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  Fonctions utilitaires  —  backup, iterdump, pragma                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonctions avancées de la connexion SQLite
  POURQUOI     : Sauvegarde, introspection du schéma, optimisation des performances.
  CONTEXTE     : Maintenance de base, export, débogage, optimisation.

  ── BACKUP ────────────────────────────────────────────────────────────────────────
    conn.backup(dest_conn)                       Sauvegarde vers une autre connexion
    conn.backup(dest_conn, pages=0)              Copie en une seule passe
    conn.backup(dest_conn, pages=100, progress=cb)  Copie par pages avec callback
    conn.backup(sqlite3.connect("backup.db"))    Sauvegarde vers un fichier

  ── DUMP SQL ──────────────────────────────────────────────────────────────────────
    conn.iterdump()                              Itérateur de lignes SQL (dump complet)
    "\n".join(conn.iterdump())                  Dump complet en une chaîne

  ── PRAGMA ────────────────────────────────────────────────────────────────────────
    conn.execute("PRAGMA journal_mode=WAL")      Mode WAL (meilleures perfs concurrentes)
    conn.execute("PRAGMA synchronous=NORMAL")    Moins de fsync (plus rapide)
    conn.execute("PRAGMA cache_size=-64000")     Cache 64MB en mémoire
    conn.execute("PRAGMA foreign_keys=ON")       Active les contraintes FK (désactivé par défaut!)
    conn.execute("PRAGMA table_info('t')")       Colonnes d'une table
    conn.execute("PRAGMA index_list('t')")       Index d'une table
    conn.execute("PRAGMA database_list")         Bases attachées
    conn.execute("PRAGMA integrity_check")       Vérifie l'intégrité de la base
    conn.execute("PRAGMA quick_check")           Vérification rapide
    conn.execute("PRAGMA optimize")              Optimise les statistiques (SQLite 3.18+)
    conn.execute("PRAGMA auto_vacuum=FULL")      Récupère l'espace automatiquement
    conn.execute("VACUUM")                       Compacte la base

  ── INTROSPECTION ─────────────────────────────────────────────────────────────────
    conn.execute("SELECT name FROM sqlite_master WHERE type='table'")  Liste des tables
    conn.execute("SELECT name FROM sqlite_master WHERE type='view'")   Liste des vues
    conn.execute("SELECT sql FROM sqlite_master WHERE name='t'")       DDL d'une table

  ── FONCTIONS UTILISATEUR ─────────────────────────────────────────────────────────
    conn.create_function("nom", nb_args, func)   Crée une fonction SQL custom
    conn.create_aggregate("nom", nb_args, cls)   Crée une agrégation custom
    conn.create_collation("nom", func)           Crée une collation custom

  EXEMPLES :
    # Activer les clés étrangères (TOUJOURS faire ça au démarrage)
    conn.execute("PRAGMA foreign_keys=ON")

    # Sauvegarder la base
    with sqlite3.connect("sauvegarde.db") as backup_conn:
        conn.backup(backup_conn)

    # Dump SQL complet
    with open("dump.sql", "w") as f:
        for ligne in conn.iterdump():
            f.write(ligne + "\n")

    # Fonction SQL personnalisée
    conn.create_function("upper_fr", 1, lambda s: s.upper())
    conn.execute("SELECT upper_fr(nom) FROM t").fetchall()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sq]  Exceptions  —  sqlite3.Error                                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exceptions levées par le module sqlite3
  POURQUOI     : Distinguer les types d'erreurs SQL pour une gestion précise.
  CONTEXTE     : Contraintes violées, base verrouillée, SQL invalide.

  HIÉRARCHIE :
    sqlite3.Error                                Classe de base de toutes les exceptions
    sqlite3.DatabaseError                        Erreur liée à la base de données
    sqlite3.IntegrityError                       Contrainte violée (UNIQUE, FK, NOT NULL)
    sqlite3.OperationalError                     Erreur d'opération (table inexistante, verrou)
    sqlite3.ProgrammingError                     Erreur de programmation (mauvaise requête)
    sqlite3.InterfaceError                       Erreur d'interface (paramètres invalides)
    sqlite3.DataError                            Données hors plage ou invalides
    sqlite3.NotSupportedError                    Fonctionnalité non supportée
    sqlite3.Warning                              Avertissement non fatal

  EXEMPLES :
    try:
        conn.execute("INSERT INTO t (email) VALUES (?)", ("doublon@x.fr",))
        conn.commit()
    except sqlite3.IntegrityError as e:
        print(f"Contrainte violée : {e}")
        conn.rollback()
    except sqlite3.OperationalError as e:
        print(f"Erreur SQL : {e}")


════════════════════════════════════════════════════════════════════════════════════════
  PICKLE
════════════════════════════════════════════════════════════════════════════════════════

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  Introduction et imports  —  pickle                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Sérialise et désérialise des objets Python en format binaire
  POURQUOI     : Persister n'importe quel objet Python (modèles ML, caches, sessions).
  CONTEXTE     : Sauvegarde de modèles scikit-learn, cache de résultats, IPC, sessions.

  ⚠  SÉCURITÉ : Ne jamais désérialiser un fichier pickle provenant d'une source
                non fiable — risque d'exécution de code arbitraire.

  IMPORTS :
    import pickle                                Module standard (binaire, plus rapide)
    import pickletools                           Outils d'inspection des flux pickle
    import shelve                                Dictionnaire persistant basé sur pickle
    import copyreg                               Personnalisation de la sérialisation
    import io                                    Pour pickle en mémoire (BytesIO)

  PROTOCOLES :
    pickle.DEFAULT_PROTOCOL                      Protocole par défaut de la version Python
    pickle.HIGHEST_PROTOCOL                      Protocole le plus récent disponible
    pickle.DEFAULT_PROTOCOL                      0: texte, 1: binaire, 2-5: optimisés
    # Protocol 5 (Python 3.8+) : supporte les buffers out-of-band (numpy, etc.)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  Sérialisation  —  pickle.dump / pickle.dumps                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Convertit un objet Python en bytes (vers fichier ou en mémoire)
  POURQUOI     : Persister ou transmettre des objets Python complexes.
  CONTEXTE     : Sauvegarde de modèles, mise en cache, échanges inter-processus.

  FONCTIONS PRINCIPALES :
    pickle.dump(obj, fichier)                    Sérialise obj vers un fichier binaire
    pickle.dump(obj, fichier, protocol=5)        Avec protocole spécifique
    pickle.dump(obj, fichier, fix_imports=True)  Compatibilité Python 2 (legacy)
    pickle.dumps(obj)                            Retourne les bytes (sans fichier)
    pickle.dumps(obj, protocol=5)               Bytes avec protocole spécifique

  ── PICKLER (API orientée objet) ─────────────────────────────────────────────────
    p = pickle.Pickler(fichier)                  Crée un sérialiseur
    p = pickle.Pickler(fichier, protocol=5)      Avec protocole
    p.dump(obj)                                  Sérialise obj
    p.clear_memo()                               Vide le mémo (cache interne)
    p.memo                                       Dictionnaire mémo (optimisation)
    p.fast = True                                Désactive le mémo (objets sans cycles)

  EXEMPLES :
    donnees = {"nom": "Alice", "scores": [95, 87, 92], "actif": True}

    # Vers fichier
    with open("data.pkl", "wb") as f:
        pickle.dump(donnees, f, protocol=pickle.HIGHEST_PROTOCOL)

    # Vers bytes en mémoire
    octets = pickle.dumps(donnees)

    # Plusieurs objets dans un même fichier
    with open("multi.pkl", "wb") as f:
        pickle.dump(obj1, f)
        pickle.dump(obj2, f)
        pickle.dump(obj3, f)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  Désérialisation  —  pickle.load / pickle.loads                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Reconstruit un objet Python depuis des bytes pickle
  POURQUOI     : Recharger des objets précédemment sérialisés.
  CONTEXTE     : Chargement de modèles ML, restauration de sessions, caches.

  FONCTIONS PRINCIPALES :
    pickle.load(fichier)                         Désérialise depuis un fichier binaire
    pickle.load(fichier, fix_imports=True)       Compatibilité Python 2 (legacy)
    pickle.load(fichier, encoding="bytes")       Encodage des chaînes (legacy)
    pickle.loads(octets)                         Désérialise depuis des bytes
    pickle.loads(octets, fix_imports=True)

  ── UNPICKLER (API orientée objet) ────────────────────────────────────────────────
    u = pickle.Unpickler(fichier)                Crée un désérialiseur
    u.load()                                     Charge un objet
    u.persistent_load(pid)                       Gestion des IDs persistants (custom)

  ── LECTURE MULTIPLE ──────────────────────────────────────────────────────────────
    with open("multi.pkl", "rb") as f:
        while True:
            try:
                obj = pickle.load(f)
            except EOFError:
                break                            Fin du fichier

  EXEMPLES :
    # Depuis fichier
    with open("data.pkl", "rb") as f:
        donnees = pickle.load(f)

    # Depuis bytes
    obj = pickle.loads(octets)

    # Chargement de modèle scikit-learn
    with open("modele.pkl", "rb") as f:
        modele = pickle.load(f)
    predictions = modele.predict(X_test)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  Types sérialisables et non sérialisables                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Objets que pickle peut ou ne peut pas sérialiser
  POURQUOI     : Comprendre les limites pour éviter les erreurs à l'exécution.
  CONTEXTE     : Débogage, conception de classes, sérialisation de modèles complexes.

  SÉRIALISABLES (nativement) :
    None, True, False                            Singletons Python
    int, float, complex                          Numériques
    str, bytes, bytearray                        Chaînes et binaires
    list, tuple, set, frozenset, dict            Collections
    range, slice                                 Objets de séquence
    datetime.date, datetime.time, datetime.datetime, datetime.timedelta
    fonctions définies au niveau module          (pas les lambdas ni closures complexes)
    classes définies au niveau module
    instances de classes sérialisables
    numpy arrays (avec numpy installé)
    pandas DataFrame/Series (avec pandas installé)
    scikit-learn modèles

  NON SÉRIALISABLES (par défaut) :
    lambda                                       Fonction anonyme → utiliser def
    générateurs                                  Objets générateur actifs
    connexions réseau / fichiers ouverts         Ressources système
    threads, processus                           Objets de concurrence
    connexions de base de données                (sqlite3.Connection, etc.)
    frames de pile (traceback)                   Objets d'exécution


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  Personnalisation  —  __reduce__ / __getstate__ / __setstate__               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôle le comportement pickle pour les classes personnalisées
  POURQUOI     : Exclure des attributs non sérialisables ou optimiser la sérialisation.
  CONTEXTE     : Classes avec connexions DB, locks, sockets ou ressources externes.

  MÉTHODES SPÉCIALES :
    __getstate__(self)                           Retourne l'état à sérialiser (dict custom)
    __setstate__(self, state)                    Restaure l'objet depuis l'état
    __reduce__(self)                             Retourne (callable, args) pour reconstruction
    __reduce_ex__(self, protocol)               Version avec protocole

  EXEMPLES :
    class MonModele:
        def __init__(self, weights, connexion_db):
            self.weights      = weights
            self.connexion_db = connexion_db   # Non sérialisable

        def __getstate__(self):
            state = self.__dict__.copy()
            del state["connexion_db"]           # Exclut la connexion DB
            return state

        def __setstate__(self, state):
            self.__dict__.update(state)
            self.connexion_db = None            # Réinitialise après chargement

    # Classe avec copyreg (fonctions non-méthodes)
    import copyreg
    def pickler_custom(obj):
        return MonObjet, (obj.data,)
    copyreg.pickle(MonObjet, pickler_custom)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  pickle en mémoire  —  io.BytesIO                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Sérialise et désérialise sans passer par un fichier disque
  POURQUOI     : Performances (pas d'I/O disque), cache en RAM, transmission réseau.
  CONTEXTE     : Cache applicatif, copie profonde rapide, IPC via socket/pipe.

  FONCTIONS PRINCIPALES :
    buf = io.BytesIO()
    pickle.dump(obj, buf)                        Sérialise dans le buffer
    buf.seek(0)                                  Rembobine le buffer
    obj = pickle.load(buf)                       Désérialise depuis le buffer
    buf.getvalue()                               Récupère tous les bytes du buffer

  ── COPIE PROFONDE VIA PICKLE (alternative à copy.deepcopy) ──────────────────────
    def deep_copy_pickle(obj):
        return pickle.loads(pickle.dumps(obj, protocol=-1))

  EXEMPLES :
    import io, pickle

    obj = {"data": list(range(1000)), "meta": {"version": 2}}
    buf = io.BytesIO()
    pickle.dump(obj, buf, protocol=pickle.HIGHEST_PROTOCOL)
    buf.seek(0)
    obj2 = pickle.load(buf)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  shelve  —  dictionnaire persistant basé sur pickle                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Base de données clé-valeur persistante utilisant pickle en coulisse
  POURQUOI     : Interface dictionnaire simple pour persister des objets Python.
  CONTEXTE     : Cache simple, configuration persistante, petites bases de données.

  FONCTIONS PRINCIPALES :
    import shelve
    shelve.open("ma_base")                       Ouvre/crée une base shelve
    shelve.open("ma_base", flag="r")             Lecture seule
    shelve.open("ma_base", flag="n")             Toujours créer une nouvelle base
    shelve.open("ma_base", flag="c")             Créer si absent, sinon ouvrir (défaut)
    shelve.open("ma_base", writeback=False)      Pas de writeback (défaut, plus efficace)
    shelve.open("ma_base", writeback=True)       Writeback : les mutables sont auto-sync

  ── OPÉRATIONS (interface dict) ───────────────────────────────────────────────────
    db["cle"] = valeur                           Stocke un objet
    db["cle"]                                    Récupère un objet
    del db["cle"]                                Supprime une entrée
    "cle" in db                                  Teste l'existence
    db.keys()                                    Liste des clés
    db.values()                                  Liste des valeurs
    db.items()                                   Paires clé-valeur
    db.get("cle", defaut)                        Récupère avec valeur par défaut
    db.sync()                                    Écrit le cache sur disque (writeback=True)
    db.close()                                   Ferme la base (flush + fermeture)

  EXEMPLES :
    with shelve.open("cache") as db:
        db["resultats"] = {"score": 98, "items": list(range(100))}
        db["modele"]    = mon_modele_sklearn

    with shelve.open("cache", flag="r") as db:
        print(db["resultats"])


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  pickletools  —  inspection et débogage                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Inspecte le contenu d'un flux pickle au niveau des opcodes
  POURQUOI     : Débogage, analyse de taille, compréhension du format pickle.
  CONTEXTE     : Optimisation de la taille des pickles, débogage de sérialisation.

  FONCTIONS PRINCIPALES :
    import pickletools

    pickletools.dis(octets)                      Désassemble un flux pickle (stdout)
    pickletools.dis(octets, output=fichier)      Désassemble vers un fichier
    pickletools.dis(octets, indentlevel=2)       Avec indentation
    pickletools.genops(octets)                   Générateur d'opcodes (opcode, arg, pos)
    pickletools.optimize(octets)                 Retire les opcodes inutiles → bytes plus courts

  EXEMPLES :
    import pickle, pickletools

    octets = pickle.dumps({"a": 1, "b": [1, 2, 3]})
    pickletools.dis(octets)                      # Affiche les opcodes

    optimise = pickletools.optimize(octets)      # Bytes optimisés
    print(len(octets), "→", len(optimise))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pk]  Exceptions  —  pickle.PicklingError / UnpicklingError                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exceptions levées par le module pickle
  POURQUOI     : Gérer proprement les erreurs de sérialisation/désérialisation.
  CONTEXTE     : Objets non sérialisables, fichiers corrompus, incompatibilités.

  EXCEPTIONS :
    pickle.PickleError                           Classe de base
    pickle.PicklingError                         Erreur à la sérialisation
    pickle.UnpicklingError                       Erreur à la désérialisation
    EOFError                                     Fin de fichier inattendue (fichier vide/tronqué)
    AttributeError                               Classe introuvable au chargement
    ImportError                                  Module introuvable au chargement
    ModuleNotFoundError                          Module inexistant

  EXEMPLES :
    try:
        with open("data.pkl", "rb") as f:
            obj = pickle.load(f)
    except pickle.UnpicklingError as e:
        print(f"Fichier pickle corrompu : {e}")
    except (AttributeError, ImportError) as e:
        print(f"Classe ou module introuvable : {e}")
    except EOFError:
        print("Fichier vide ou tronqué")


========================================================================================
  RÉCAPITULATIF DES IMPORTS
========================================================================================

  ── SQLITE3 ───────────────────────────────────────────────────────────────────────
  import sqlite3
  from sqlite3 import Error, IntegrityError, OperationalError

  ── PICKLE ────────────────────────────────────────────────────────────────────────
  import pickle
  import pickletools                             Inspection de flux pickle
  import shelve                                  Dictionnaire persistant
  import copyreg                                 Personnalisation de sérialisation
  import io                                      Pickle en mémoire (io.BytesIO)

========================================================================================
```
