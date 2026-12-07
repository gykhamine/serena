```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 7 — DESCENTE DE GRADIENT ET RÉTROPROPAGATION
════════════════════════════════════════════════════════════════════

  « Tu es dans le brouillard, au flanc d'une montagne,
    et tu veux atteindre la vallée : tu sens la pente
    sous tes pieds et tu descends d'un pas. »

── LE GRADIENT ──────────────────────────────────────────────────

Pour chaque paramètre, le gradient indique de combien la perte
change si on bouge ce paramètre un tout petit peu. Son signe
donne la direction qui fait monter la perte, sa taille donne
la raideur de la pente. Pour descendre, on va dans le sens
opposé.

── LA RÈGLE DE MISE À JOUR ──────────────────────────────────────

    paramètre  ←  paramètre  −  taux_apprentissage × gradient

Le taux d'apprentissage (learning rate, noté lr) est la taille
du pas. C'est l'hyperparamètre le plus sensible :

  - Trop grand : on enjambe la vallée, la perte oscille ou
    explose.
  - Trop petit : on avance si lentement que l'entraînement
    semble bloqué.
  - Nos scripts partent de valeurs comme 0,1 (RNN), 0,01 (CNN,
    Transformer, vision) ou 0,001 (GAN, LDM, SLM), à ajuster
    selon la courbe de perte.

── LA RÉTROPROPAGATION ──────────────────────────────────────────

Un modèle a des milliers de paramètres répartis sur plusieurs
couches. Pour calculer tous les gradients, on applique la
règle de la chaîne en partant de la perte et en remontant
couche après couche vers l'entrée, en réutilisant les valeurs
gardées pendant la propagation avant. C'est la
rétropropagation (backpropagation).

Cas simple à retenir : avec une sortie sigmoïde et l'entropie
croisée, le gradient au niveau de la sortie vaut simplement p
− y, c'est-à-dire la probabilité prédite moins la bonne
réponse. L'erreur elle-même sert de signal de correction.

── DANS UN RÉSEAU RÉCURRENT ─────────────────────────────────────

Un RNN traite une séquence pas à pas avec le même jeu de
poids. Pour l'entraîner, on « déroule » la séquence dans le
temps et on rétropropage à travers tous les pas : c'est la
rétropropagation à travers le temps (BPTT). Sur de longues
séquences, les gradients peuvent s'affaiblir jusqu'à zéro ou
grossir sans fin, ce qui est une des raisons de l'arrivée des
Transformers.

── LES OPTIMISEURS ──────────────────────────────────────────────

La règle ci-dessus est la descente de gradient simple. Les
variantes courantes ajoutent de l'inertie (momentum) ou
adaptent le pas à chaque paramètre (Adam). Aucune ne garantit
de trouver la meilleure solution possible ; elles trouvent une
bonne vallée, ce qui suffit presque toujours.

                IA/07_descente_de_gradient_retropropagation — page 7/10
```
