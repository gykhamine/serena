```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 2 — LES DONNÉES, MATIÈRE PREMIÈRE
════════════════════════════════════════════════════════════════════

  « Un modèle vaut ce que valent ses exemples. Aucun
    réglage ne rattrape des données fausses. »

── UN EXEMPLE = UNE ENTRÉE + UNE RÉPONSE ────────────────────────

Un jeu de données (dataset) est une liste d'exemples. On note
X l'ensemble des entrées et y l'ensemble des réponses
attendues. Avec N exemples, X contient N entrées et y contient
N réponses.

La forme de X dépend de la nature des données : un tableau (N,
F) pour F mesures par exemple, des images (N, hauteur,
largeur), des séquences (N, T, F) pour T instants de F
mesures, des textes convertis en entiers.

── LES FORMATS QUE NOS SCRIPTS ACCEPTENT ────────────────────────

  - .npz : archive NumPy avec les clés X et y.
  - .npy : un dictionnaire NumPy avec les clés X et y.
  - .csv : colonne 0 = label, colonnes suivantes = valeurs de
    l'exemple.
  - Dossier : un sous-dossier par classe, avec les images ou
    les sons dedans. Le nom du sous-dossier est le nom de la
    classe.
  - .txt, .json, .jsonl : corpus de texte brut, ou paires
    question/réponse pour les modèles de langage.

La même convention partout permet de changer de modèle sans
réécrire le chargement des données.

── COMBIEN D'EXEMPLES ? ─────────────────────────────────────────

Il n'existe pas de nombre magique. Quelques dizaines
d'exemples par classe suffisent pour comprendre le principe
sur un petit modèle ; un usage réel en demande bien plus,
d'autant plus que le modèle est gros. Retiens deux idées : la
variété compte plus que la quantité brute, et dix mille copies
du même cas n'apprennent pas plus qu'un seul exemplaire.

── LA QUALITÉ AVANT TOUT ────────────────────────────────────────

Ce qui abîme un entraînement, dans l'ordre où on le rencontre
le plus souvent :

  - des labels faux (une photo de chien étiquetée chat) ;
  - des doublons, qui donnent un poids excessif à certains
    cas ;
  - des valeurs manquantes ou des unités mélangées ;
  - un biais de collecte : les exemples ne ressemblent pas à
    la réalité où le modèle servira.

── L'ÉQUILIBRE DES CLASSES ──────────────────────────────────────

Si 95 exemples sur 100 sont de la classe 0, un modèle qui
répond toujours 0 obtient déjà 95 % de bonnes réponses sans
rien avoir appris. Compte toujours les exemples par classe
avant d'entraîner. Remède : collecter plus d'exemples rares,
ou donner plus de poids aux classes rares.

── RÈGLE D'OR ───────────────────────────────────────────────────

Ne touche jamais aux données brutes. Travaille sur une copie :
si ta transformation est mauvaise, tu dois pouvoir revenir en
arrière sans tout recollecter. Le nettoyage est détaillé dans
la leçon 26.

                         IA/02_les_donnees_matiere_premiere — page 2/10
```
