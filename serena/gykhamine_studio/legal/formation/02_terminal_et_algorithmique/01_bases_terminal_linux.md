# 01 — Les bases du terminal Linux

## L'idée
Le **terminal** est une fenêtre où l'on tape des ordres. Le **shell** (le plus courant : `bash`) lit chaque ligne, la comprend et lance le programme demandé. Tout se résume à : `commande  options  arguments`.

## Lire l'invite
```text
isac@fedora:~/projets$ 
```
- `isac` : l'utilisateur ; `fedora` : la machine ; `~/projets` : le dossier courant (`~` = dossier personnel).
- `$` : utilisateur normal ; `#` : administrateur (root).

## Se repérer et se déplacer
```bash
pwd              # affiche le dossier courant
ls               # liste le contenu
ls -la           # détails + fichiers cachés (commençant par un point)
cd projets       # entre dans un dossier
cd ..            # remonte d'un niveau
cd ~             # retourne au dossier personnel
cd -             # retourne au dossier précédent
```
Chemin **absolu** : commence par `/` (`/etc/hosts`). Chemin **relatif** : part du dossier courant (`../notes.txt`).

## Créer, copier, déplacer, supprimer
```bash
mkdir -p a/b/c       # crée les dossiers (et les parents)
touch fichier.txt    # crée un fichier vide
cp source.txt copie.txt
cp -r dossier sauvegarde/
mv ancien.txt nouveau.txt    # renomme ou déplace
rm fichier.txt
rm -r dossier        # supprime un dossier : sans corbeille, sans retour
```
Prudence : `rm` est définitif. Vérifier avec `ls` avant, ne jamais copier une commande `rm -rf` sans la comprendre.

## Lire un fichier
```bash
cat notes.txt        # tout le fichier
less notes.txt       # page par page (q pour quitter)
head -n 5 notes.txt  # 5 premières lignes
tail -n 5 notes.txt  # 5 dernières lignes
tail -f journal.log  # suit la fin du fichier en direct
```

## S'aider soi-même
```bash
man ls          # manuel complet (q pour quitter)
ls --help       # rappel court
type cd         # nature de la commande (programme, alias, interne au shell)
```

## Gestes qui font gagner du temps
- **Tab** : complète les noms ; deux fois Tab : liste les possibilités.
- **Flèche haut** / `Ctrl+R` : retrouve une commande passée.
- `Ctrl+C` : arrête la commande en cours ; `Ctrl+L` : efface l'écran ; `Ctrl+D` : ferme le shell.
- `history` : liste des commandes tapées.

## Erreurs fréquentes
- Espace dans un nom : écrire `"mon fichier.txt"` entre guillemets.
- Majuscules : `Notes.txt` et `notes.txt` sont deux fichiers différents.
- `Permission denied` : droits insuffisants (voir `ls -l`, `chmod`, `sudo`).
