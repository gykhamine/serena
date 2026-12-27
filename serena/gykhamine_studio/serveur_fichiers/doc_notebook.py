"""Documentation du Notebook affichée par la page (français par défaut ; les autres langues viennent de i18n_defaults/)."""

TEXTES = {
    'fp_doc_nb': 'Documentation',
    'fp_doc_nb_tout': 'Tout copier',
    'fp_doc_nb_sommaire': 'Sommaire',
    'fp_doc_nb_t1': 'Les cellules',
    'fp_doc_nb_p1': "Choisissez le projet en haut du Notebook. Chaque projet a son propre noyau Python : les variables restent d'une cellule à l'autre.\n- Chaque cellule a un type, choisi dans sa liste : Script Python, Commande (shell) ou Markdown.\n- Une commande s'exécute dans un nouveau shell : un cd ne vaut que pour sa cellule.\n- ▶ Exécuter, ou Maj+Entrée / Ctrl+Entrée. Sur la dernière cellule, une nouvelle est ajoutée.\n- ■ arrête l'exécution (sans ipykernel, les variables sont alors perdues).\n- La valeur de la dernière ligne est affichée, comme print().\n- + Cellule et + Markdown ajoutent une cellule ; ▲ ▼ la déplacent ; Supprimer la retire.\n- ☰ Actions : Tout exécuter, Redémarrer le noyau, Effacer les retours.\n- Dans une cellule Script Python, les lignes % ou ! demandent ipykernel ; une cellule Commande n'en a pas besoin.",
    'fp_doc_nb_t2': 'Chercher et copier',
    'fp_doc_nb_p2': "- La barre Rechercher trouve une cellule par son code ou ses résultats ; ◀ ▶ ou Entrée passent d'une occurrence à l'autre.\n- Copier le contexte copie le code de toutes les cellules Python, pour le donner ailleurs (à une IA par exemple).",
    'fp_doc_nb_t3': 'Rendre un fichier',
    'fp_doc_nb_p3': 'Dans une cellule, envoyer_au_canal() est déjà disponible : rien à importer. Un lien de téléchargement apparaît sous la cellule, et l\'exécution est visible dans le canal.\n\nwith open("resultats.csv", "w", encoding="utf-8") as f:\n    f.write("nom;note\\nAwa;15\\n")\nenvoyer_au_canal("resultats.csv")',
    'fp_doc_nb_t4': 'Rendre un dossier (ZIP)',
    'fp_doc_nb_p4': 'Un dossier est compressé en ZIP. Le second argument, facultatif, donne le nom.\n\nimport os\nos.makedirs("export", exist_ok=True)\nwith open("export/a.txt", "w", encoding="utf-8") as f:\n    f.write("A")\nenvoyer_au_canal("export", "mon_export")   # mon_export.zip',
    'fp_doc_nb_t5': 'Où vont les fichiers',
    'fp_doc_nb_p5': 'Une cellule travaille dans le dossier notebook_script/ du projet : un chemin relatif y est créé. La racine du projet est dans SERENA_PROJET.\nUn fichier du projet dont le chemin est affiché par print() reçoit aussi un lien de téléchargement.\n\nimport os\nracine = os.environ["SERENA_PROJET"]\nwith open(os.path.join(racine, "README.md"), encoding="utf-8") as f:\n    print(f.read()[:500])',
    'fp_doc_nb_t6': 'Images, tableaux et pages',
    'fp_doc_nb_p6': 'Les images (par exemple matplotlib) s\'affichent sous la cellule avec un bouton de téléchargement. Sans ipykernel sur le serveur, seules les commandes ! , %cd, %pip, %%bash, %%sh et %%writefile sont comprises. Les tableaux HTML (DataFrame) sont mis en forme.\nenvoyer_page() rend une page web, ouverte avec « Ouvrir la page ». Donnez le HTML ou un fichier .html qui tient en un seul fichier.\n\nenvoyer_page("<h1>Bonjour</h1>", "Accueil")',
    'fp_doc_nb_t7': 'Poser une question',
    'fp_doc_nb_p7': 'input() et getpass.getpass() affichent la question dans la cellule. « (y/n) » donne les boutons Oui / Non ; une question contenant « file » ou « path » ouvre le choix de fichier.\n\nnom = input("Votre nom : ")\nprint("Bonjour", nom)',
    'fp_doc_nb_t8': 'Enregistrer et exporter',
    'fp_doc_nb_p8': "- Chaque exécution enregistre le .ipynb à la racine du projet (notebook.ipynb si aucun nom n'est saisi) et son script dans notebook_script/.\n- Un .ipynb choisi dans les fichiers du projet s'ouvre dans le Notebook ; « Ouvrir en notebook » convertit un fichier .py.\n- Exports : .ipynb, PDF, Word et Script .py. Le bouton Page de garde remplit l'en-tête du document.\n- Le script (.py) ne contient que les cellules Script Python : les commandes et le Markdown sont ignorés.",
}
