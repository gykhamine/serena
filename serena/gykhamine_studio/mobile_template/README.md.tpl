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

## Test
`python -m unittest discover -s tests`
