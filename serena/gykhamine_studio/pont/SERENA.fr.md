# Module serena : documentation complète

## 1. À quoi il sert
`serena` est un pont entre ton script et Serena en marche. Au lieu de réécrire une fonction de Serena, le script l'appelle.
L'appel s'exécute DANS Serena, sur sa boucle graphique (GTK), et le résultat revient au script.

    import serena
    print(serena.app.project_root.lire())

## 2. Où il se trouve et quand il marche
Le fichier est `pont/serena.py`. Rien n'est installé par pip. Il suffit que Serena soit lancé.

- Script lancé par Serena (compétence, application mobile, fichier exécuté depuis la page) : rien à faire.
- Script lancé à la main sur le même poste : mets le dossier `pont` dans `PYTHONPATH`. L'adresse et le jeton sont lus
  dans `~/.gykhamine_studio_pont.json` (lisible par ton seul utilisateur, réécrit à chaque démarrage de Serena).
- Autre machine, par l'API réseau : définis `SERENA_API_URL` (`https://adresse:port/api/v1`), `SERENA_API_TOKEN`
  (jeton de l'API plugins) et `SERENA_API_CA` (copie du certificat de Serena).

Un script qui importe `serena` est reconnu comme une compétence.

## 3. Les points d'entrée
- `serena.app` : l'application (app.config, app.project_root, app.win, app.extensions…).
- `serena.panneau` : le Control Panel (serveurs, bases, venv, git…).
- `serena.fichiers` : le gestionnaire de fichiers.
- `serena.<module>` : n'importe quel module du paquet, par exemple `serena.canal`, `serena.i18n`, `serena.serena_hub`.
- Sous-module : `serena.widgets.doc_blocs`, comme un import pointé.

- `serena.module("os")` : n'importe quel module Python, chargé dans Serena. `serena.module(".app")` : le sous-paquet
  `app` de Serena (`serena.app` désigne l'application).
- Les noms qui commencent par `_` ou `__` sont accessibles.

## 4. Construire un chemin, puis agir
Écrire `serena.app.config` n'exécute rien : cela décrit un chemin. La demande part quand on agit dessus.

| Action | Écriture |
| --- | --- |
| appeler | `serena.i18n.current_language()` |
| lire une valeur | `serena.app.config.lire()` |
| lister les noms | `serena.panneau.liste()` |
| écrire un attribut | `serena.app.x = 5` |
| supprimer un attribut | `del serena.app.x` |
| élément | `serena.app.config["language"]`, lecture, écriture, `del` |
| collection | `len(o)`, `for x in o`, `x in o`, `if o:` |
| texte ou chemin | `str(o)`, `open(chemin)` |
| contexte | `with serena.module("threading").Lock():` |

`lire` et `liste` sont pris par le pont, et quelques noms servent au pont lui-même (`_ref`, `__class__`…).
`serena.attr(objet, "nom")` atteint n'importe lequel :

    serena.attr(serena.etat_session, "lire")()
    serena.attr(serena.app, "__class__").__name__.lire()

## 5. Ce qui est copié et ce qui reste dans Serena
Copiés avec leur type : `None`, booléens, nombres, textes, listes, tuples, ensembles, dictionnaires (clés de tout type
transmissible), `bytes` et `bytearray`.
Tout autre objet (fenêtre, `Path`, instance…) reste dans Serena : tu reçois un pont vers lui.

    racine = serena.app.project_root.lire()      # un pont vers un Path
    print(racine)                                 # son texte
    readme = racine.joinpath("README.md")
    if readme.is_file():
        print(readme.read_text(encoding="utf-8"))

Il n'y a pas de limite au nombre d'objets gardés. `serena.oublier()` les libère quand un script tourne longtemps.

## 6. Passer des arguments
Toutes les valeurs ci-dessus, les ponts, les chemins et les fonctions.

- Un `pathlib.Path` de ton script arrive dans Serena comme un `Path`.
- Un pont passé en argument est l'objet réel : `f(serena.app.config)` donne le dictionnaire de Serena lui-même.

## 7. Rappels
Une fonction de ton script peut être passée à Serena. Elle s'exécute dans TON script, et peut rappeler Serena.

    print(serena.module("builtins").sorted([3, 1, 2], key=lambda x: -x))

Pour les signaux et événements qui arrivent plus tard, le script doit rester en vie :

    def clic(bouton):
        print("clic")
        serena.arreter()

    serena.app.win.connect("close-request", clic)
    serena.attendre()          # ou serena.attendre(60) : 60 secondes au plus

- Pendant un rappel, la boucle de Serena attend sa réponse : un rappel long fige la fenêtre.
- Un rappel tardif que le script ne vient pas chercher en 10 s est ignoré (rend `None`) jusqu'au prochain `attendre()`.
  Cela évite qu'un script terminé fige Serena.

## 7 bis. Pièges
- Un dictionnaire obtenu par `lire()` est une copie. Pour modifier Serena : `serena.app.config["cle"] = valeur`.
- `serena.app.d["a"]["b"] = 1` modifie une copie de `d["a"]` si c'est un dictionnaire ; utilise `update`.

## 8. Erreurs
Un échec dans Serena lève `RuntimeError` avec le type et le message d'origine.

    try:
        serena.app.fonction_absente()
    except RuntimeError as e:
        print(e)          # AttributeError : …

## 9. Durée et interface
Il n'y a aucun délai limite. Les dialogues s'ouvrent sur l'ordinateur de Serena.
Un appel s'exécute sur la boucle graphique : un appel long fige la fenêtre. Pour l'éviter (sauf sur des widgets) :

    serena.en_fond(serena.module("time").sleep, 600)

## 10. Sécurité
Aucune restriction : tout Python est accessible avec les droits de Serena, y compris par l'API réseau.
La seule barrière est le jeton. Toute personne qui l'obtient, ou qui lit `~/.gykhamine_studio_pont.json`, contrôle
la machine avec tes droits. Au moindre doute, change le jeton et redémarre Serena.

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
