```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 4 — PRÉPARER LES ENTRÉES
════════════════════════════════════════════════════════════════════

  « Un modèle ne lit que des nombres, et il les lit
    mieux quand ils sont rangés à la même échelle. »

── TOUT DEVIENT NOMBRE ──────────────────────────────────────────

Image, son, texte, date, catégorie : avant d'entrer dans un
modèle, tout doit être converti en nombres. Cette conversion
s'appelle la préparation des entrées, et elle fait souvent
plus pour le résultat que le choix du modèle.

── NORMALISER ───────────────────────────────────────────────────

Si une entrée vaut 0,5 et une autre 80 000, la grande écrase
la petite pendant le calcul. On ramène donc les valeurs à une
échelle comparable :

  - Standardisation : (x − moyenne) / écart-type. Les valeurs
    sont centrées autour de 0.
  - Min-max : (x − min) / (max − min). Les valeurs tiennent
    entre 0 et 1.

La moyenne, l'écart-type, le min et le max se calculent sur le
lot d'entraînement seulement, puis se conservent avec le
modèle. À l'inférence on applique exactement les mêmes
nombres. C'est pourquoi notre GAN garde X_min et X_max dans
son fichier : sans eux, on ne sait plus revenir à l'échelle
d'origine.

── IMAGES ───────────────────────────────────────────────────────

Les pixels de 0 à 255 sont ramenés entre 0 et 1, et toutes les
images reçoivent la même taille (nos GAN et LDM
redimensionnent en 32×32). Notre classifieur vision calcule en
plus 128 caractéristiques : quatre statistiques globales
(moyenne, écart-type, minimum, maximum), des statistiques par
blocs de 4×4 pixels et deux gradients moyens (horizontal et
vertical).

── SONS ─────────────────────────────────────────────────────────

Un son est découpé en petites trames, puis chaque trame est
résumée par l'énergie dans des bandes de fréquences (échelle
mel). Chez nous : 16 000 échantillons par seconde, 40 bandes
mel, trames de 25 ms avec un pas de 10 ms, et au plus 100
trames par son.

── TEXTE ────────────────────────────────────────────────────────

Le texte est découpé en unités (tokens) puis chaque unité
reçoit un numéro. Notre petit modèle de langage travaille au
niveau du caractère : le vocabulaire est la liste des
caractères trouvés dans le corpus, avec deux tables,
idx_to_char et char_to_idx, rangées dans le fichier du modèle.

── SÉQUENCES ET CLASSES ─────────────────────────────────────────

  - Séquences : longueur fixe. On coupe ce qui dépasse et on
    complète ce qui manque (padding).
  - Classes : numérotées 0, 1, 2… Pour plusieurs classes, on
    utilise souvent le one-hot : un vecteur de zéros avec un 1
    à la place de la bonne classe.
  - Règle : la préparation à l'inférence doit être identique à
    celle de l'entraînement, étape par étape.

                                 IA/04_preparer_les_entrees — page 4/10
```
