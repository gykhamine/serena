# @NAME@

@DESC@

Application mobile Serena : chaque script de `actions/` est un bouton (« Compétences ») sur la page du serveur de fichiers.

## Contrat (à donner à une IA pour ajouter un bouton)
- Un bouton = un fichier `actions/nom.py`, lancé depuis la racine du projet. `skill/skill.json` liste les scripts exposés.
- Fiche facultative : `skill/actions/nom.txt` (description) et `skill/actions/nom.png` (logo).
- Saisies : `input()` et `getpass.getpass()` ouvrent un formulaire. « (o/n) » donne les boutons Oui / Non ; « fichier » ou « chemin » dans la question ouvre le choix de fichier. Ne pas lire `sys.stdin` directement.
- `commun.py` : `envoyer_au_canal(source)`, `etape(nom, etat)`, `api(route, corps)`, `projet_ouvert()`.
- `import serena` : piloter Serena (`serena.app`, `serena.panneau`, `serena.fichiers`, `serena.<module>`).

- Page: `envoyer_page("pages/accueil.html", "Title")` opens a self-contained HTML page in place of the Serena page, with a "Back to Serena" bar.

## Boutons dans la page
`pages/accueil.html` contient des boutons qui lancent les scripts de `actions/`. Pour en ajouter un : créer `actions/nom.py`, puis `<button data-script="actions/nom.py">Texte</button>`. Les questions `input()`, le journal et l'arrêt sont gérés dans la page. Ouvrez-la avec le bouton « page » ; seuls les scripts listés par `skill/skill.json` sont autorisés.

## Échanger des données entre la page et un script
- Page vers script : `parent.postMessage({serena: "lancer", script: "actions/x.py", donnees: {...}}, "*")`, puis `donnees({})` dans le script.
- Script vers page : `repondre_page({...})` ; la page le lit dans `e.data.resultat`.
- Fichiers : ajoutez `fichiers: [...input.files]` au message « lancer » ; le script reçoit leurs chemins dans `donnees()["fichiers"]` (50 Mo au plus par fichier). Au retour, `envoyer_au_canal()` ; la page demande `{serena: "fichier", nom}` et reçoit `e.data.blob`.
- Exemple complet : `actions/echange.py` et le formulaire de `pages/accueil.html`. JSON uniquement, 1 Mo au plus à l'envoi.

## Module Serena (le pont `import serena`)
Un bouton peut piloter Serena : l'appel s'exécute dans Serena, sur son ordinateur, pas sur le téléphone.

```python
import serena

print(serena.panneau.liste())              # ce que le Control Panel offre
serena.panneau._run_pg_rundb()             # comme un clic
print(serena.app.project_root.as_posix())      # lire une valeur
```

- Seulement dans un script lancé par Serena ; un échec lève `RuntimeError`.
- Fonctions en argument, puis `serena.attendre()` pour les signaux ; aucun délai limite (un appel long fige la fenêtre : `serena.en_fond`).
- Documentation complète : page du serveur de fichiers, « Documentation API », section 8.

## Test
`python -m unittest discover -s tests`

Le style est dans `pages/style.css` (le même que la page principale du serveur de fichiers) ; le bouton « page » l'intègre à l'envoi.
