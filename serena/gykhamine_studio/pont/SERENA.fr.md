# Module serena : documentation complète

## 1. À quoi il sert
`serena` est un pont entre ton script et Serena en marche. Au lieu de réécrire une fonction de Serena, le script l'appelle.
L'appel s'exécute DANS Serena, sur sa boucle graphique (GTK), et le résultat revient au script.

    import serena
    print(serena.app.project_root.lire())

## 2. Où il se trouve et quand il marche
Le fichier est `pont/serena.py`. Rien n'est installé par pip.
Il marche dans un script lancé par Serena : compétence, application mobile, fichier exécuté depuis la page du serveur de fichiers.
Lancé ailleurs (terminal ordinaire), l'import réussit mais le premier appel lève `RuntimeError`.
Serena donne au script `SERENA_API_URL` et `SERENA_API_TOKEN` et ajoute le dossier `pont` à `PYTHONPATH`.
Le pont passe par l'API interne (127.0.0.1) ; l'API réseau n'y a pas accès.
Un script qui importe `serena` est reconnu comme une compétence.

## 3. Les points d'entrée
- `serena.app` : l'application (app.config, app.project_root, app.win, app.extensions…).
- `serena.panneau` : le Control Panel (serveurs, bases, venv, git…).
- `serena.fichiers` : le gestionnaire de fichiers.
- `serena.<module>` : n'importe quel module du paquet, par exemple `serena.canal`, `serena.i18n`, `serena.serena_hub`.
- Sous-module : `serena.widgets.doc_blocs`, comme un import pointé.

Un nom de module qui commence par `_` est refusé.

## 4. Construire un chemin, puis agir
Écrire `serena.app.config` n'exécute rien : cela décrit un chemin. Seules trois opérations envoient une demande.

### 4.1 Appeler : objet(...)
    serena.i18n.current_language()
    serena.serena_hub.readme("depot")

Arguments positionnels et nommés sont acceptés.

### 4.2 Lire : objet.lire()
    config = serena.app.config.lire()      # copie du dictionnaire
    racine = serena.app.project_root.lire()

### 4.3 Lister : objet.liste()
    print(serena.panneau.liste())
    print(serena.canal.liste())

`liste()` rend les noms disponibles (sans les noms en double soulignés).

## 5. Ce qui est copié et ce qui reste dans Serena
Copiés dans le script : `None`, booléens, nombres, textes, listes, dictionnaires à clés texte.
Les tuples et les ensembles arrivent en listes.
Tout autre objet (fenêtre, chemin `Path`, instance d'une classe…) reste dans Serena : tu reçois un pont vers lui.

    racine = serena.app.project_root.lire()      # un pont vers un Path
    print(racine.as_posix())                      # son texte
    print(racine.name.lire())                     # un attribut se lit avec .lire()
    readme = racine.joinpath("README.md")         # encore un pont vers un Path
    if readme.is_file():
        print(readme.read_text(encoding="utf-8"))

Serena garde les 1000 derniers objets. Un pont plus ancien ne fonctionne plus (`KeyError`).

## 6. Passer des arguments
Accepté : valeurs simples, listes, dictionnaires, et objets rendus par Serena.
Un chemin créé par ton script (`pathlib.Path`) arrive en TEXTE. Si la fonction exige un `Path`, construis-le à partir d'un objet de Serena :

    cible = serena.app.project_root.lire().joinpath("src")

Pour passer une valeur de Serena désignée par un chemin, lis-la d'abord :

    serena.fichiers.load_project(serena.app.project_root.lire(), serena.app.config.lire())

`f(serena.app.config)` lève `TypeError` : il manque `.lire()`.
Une fonction Python (rappel) ne peut pas être passée en argument.

## 7. Pièges
- `if serena.app.project_root:` est toujours vrai, car c'est un pont. Écris `if serena.app.project_root.lire() is None:`.
- `serena.app.x = 5` ne change rien dans Serena. Appelle une méthode.
- On ne peut ni parcourir un pont avec `for`, ni lui appliquer `len()`. Utilise une copie obtenue par `lire()`.
- Un dictionnaire lu est une copie : le modifier dans le script ne modifie pas Serena.
  `serena.app.config.update({"cle": "valeur"})` modifie la configuration en mémoire.
- Les noms entre doubles soulignés (`__nom__`) sont refusés.
- `lire` et `liste` sont pris par le pont. Pour une fonction de Serena qui porte ce nom :

      serena.Pont("module:etat_session", ("lire",))()

## 8. Erreurs
Un échec dans Serena lève `RuntimeError` avec le type et le message d'origine.

    try:
        serena.app.fonction_absente()
    except RuntimeError as e:
        print(e)          # AttributeError : …

## 9. Durée et interface
Les dialogues s'ouvrent sur l'ordinateur de Serena, pas sur le téléphone ou le navigateur.
Un appel long fige la fenêtre de Serena. Après 300 s le pont abandonne, mais l'action continue peut-être.
Pour un long travail, fais-le dans ton script ou appelle une fonction qui lance une tâche de fond.

## 10. Sécurité
Aucun bac à sable : le script a les droits de Serena. Ne lance que des scripts que tu as lus.

## 11. Exemples complets
### Afficher le projet ouvert
    # projet.py — COMPÉTENCE
    import serena

    racine = serena.app.project_root.lire()
    if racine is None:
        raise SystemExit("Aucun projet ouvert")
    print("Projet :", racine.as_posix())

### Explorer le Control Panel
    # panneau.py — COMPÉTENCE
    import serena

    for nom in serena.panneau.liste():
        print(nom)

### Démarrer PostgreSQL comme avec le bouton
    serena.panneau._run_pg_rundb()

## 12. Trouver une fonction
La référence qui suit ce guide liste chaque module avec ses classes et ses fonctions, lues dans le code.
Les méthodes du Control Panel, du gestionnaire de fichiers et de l'application sont dans les classes des modules
`widgets.control_panel.*`, `widgets.file_panel*` et `app.*` ; elles s'appellent avec `serena.panneau`, `serena.fichiers` et `serena.app`.
