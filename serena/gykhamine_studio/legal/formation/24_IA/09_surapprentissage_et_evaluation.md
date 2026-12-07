```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 9 — SURAPPRENTISSAGE ET ÉVALUATION
════════════════════════════════════════════════════════════════════

  « Un modèle qui réussit tous ses exercices et rate
    tous ses examens n'a pas appris : il a mémorisé. »

── SOUS-APPRENTISSAGE ───────────────────────────────────────────

Le modèle se trompe partout, y compris sur ses propres
exemples d'entraînement. Causes : modèle trop simple, trop peu
d'epochs, taux d'apprentissage trop petit, entrées mal
préparées. Remèdes : un modèle plus riche, plus d'epochs, un
meilleur taux, de meilleures entrées.

── SURAPPRENTISSAGE ─────────────────────────────────────────────

La perte d'entraînement continue de descendre pendant que la
perte de validation, après avoir baissé, remonte. Le modèle
apprend le bruit et les particularités de ses exemples au lieu
de la règle générale. C'est le défaut le plus fréquent.

    epoch    perte train    perte validation
      10       0,60           0,62
      50       0,25           0,30
     150       0,05           0,45     <- il mémorise : stop vers 50

── LES REMÈDES ──────────────────────────────────────────────────

  - Plus de données, et surtout plus variées.
  - Augmentation de données : retourner, recadrer, bruiter
    légèrement les images et les sons pour créer des
    variantes.
  - Un modèle plus petit.
  - Régularisation L2 : ajouter à la perte une pénalité sur
    les grands poids.
  - Dropout : éteindre au hasard une part des neurones à
    chaque pas, pour que le modèle ne dépende pas d'un seul.
  - Arrêt précoce (early stopping) : garder le modèle de la
    meilleure epoch de validation.

── RÉGLER LES HYPERPARAMÈTRES ───────────────────────────────────

Change un seul réglage à la fois, regarde la validation, note
le résultat. Ne regarde jamais le lot de test pour choisir.

── LES MÉTRIQUES DE CLASSIFICATION ──────────────────────────────

  - Exactitude : part des réponses justes. Trompeuse quand les
    classes sont déséquilibrées.
  - Précision = VP / (VP + FP) : quand le modèle dit
    « positif », a-t-il raison ?
  - Rappel = VP / (VP + FN) : parmi les vrais positifs,
    combien le modèle en trouve-t-il ?
  - F1 : moyenne harmonique de la précision et du rappel.

VP = vrais positifs, FP = faux positifs, FN = faux négatifs.
La matrice de confusion les met en tableau. Exemple : sur 100
personnes dont 5 malades, un modèle qui répond toujours
« sain » a 95 % d'exactitude et 0 % de rappel : il ne trouve
aucun malade.

Pour un modèle génératif il n'y a pas de bonne réponse
unique : on regarde des échantillons, des statistiques, et on
juge avec des humains.

                       IA/09_surapprentissage_et_evaluation — page 9/10
```
