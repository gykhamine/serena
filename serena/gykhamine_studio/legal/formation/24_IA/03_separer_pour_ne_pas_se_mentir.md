```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 3 — SÉPARER POUR NE PAS SE MENTIR
════════════════════════════════════════════════════════════════════

  « Un élève qui connaît les corrigés par cœur n'a rien
    compris. Pour le savoir, on l'interroge sur des
    questions qu'il n'a jamais vues. »

── POURQUOI SÉPARER LES DONNÉES ─────────────────────────────────

Un modèle assez grand peut apprendre ses exemples par cœur.
Son score sur ces exemples ne prouve donc rien. Ce qui compte,
c'est sa réponse sur des exemples qu'il n'a jamais rencontrés.
D'où la séparation en trois lots.

── LES TROIS LOTS ───────────────────────────────────────────────

  - Entraînement (train) : les exemples sur lesquels le modèle
    apprend. Environ 70 à 80 % des données.
  - Validation : des exemples mis de côté pour suivre
    l'entraînement et régler les hyperparamètres. Environ 10 à
    15 %.
  - Test : des exemples gardés secrets pour la note finale.
    Environ 10 à 15 %.

Ces proportions sont des habitudes, pas une loi. Avec très peu
de données, on utilise la validation croisée : on refait
plusieurs fois la découpe en changeant le lot de validation.

── COMMENT COUPER ───────────────────────────────────────────────

  - Mélanger avant de couper, pour que chaque lot contienne un
    peu de tout.
  - Stratifier : garder dans chaque lot les mêmes proportions
    de classes que dans l'ensemble.
  - Pour une série dans le temps (ventes, capteurs), ne pas
    mélanger : on entraîne sur le passé et on teste sur la
    période suivante.
  - Fixer la graine du hasard, pour retrouver exactement la
    même découpe plus tard.

── LA FUITE DE DONNÉES ──────────────────────────────────────────

La fuite de données (data leakage) est l'erreur la plus
coûteuse : de l'information du lot de test passe, sans que tu
le voies, dans l'entraînement. Le score devient magnifique,
puis le modèle échoue dans la réalité. Les causes courantes :

  - calculer la normalisation sur tout le jeu de données avant
    de couper ;
  - avoir les mêmes images, ou la même personne, dans le train
    et dans le test ;
  - des doublons répartis dans plusieurs lots ;
  - utiliser comme entrée une information qui n'existe
    qu'après l'événement à prédire.

── QUI SERT À QUOI ──────────────────────────────────────────────

  - Le train sert à calculer les corrections.
  - La validation sert à décider : arrêter, changer le taux
    d'apprentissage, choisir entre deux modèles.
  - Le test se regarde une seule fois, à la fin. Si tu changes
    ton modèle après avoir vu le test, ce lot devient un
    deuxième lot de validation et plus personne ne peut te
    dire la vraie qualité.

                        IA/03_separer_pour_ne_pas_se_mentir — page 3/10
```
