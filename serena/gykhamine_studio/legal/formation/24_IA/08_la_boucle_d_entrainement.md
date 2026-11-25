```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 8 — LA BOUCLE D'ENTRAÎNEMENT
════════════════════════════════════════════════════════════════════

  « Tout ce qui précède tient dans une boucle de dix
    lignes. Le reste est du soin. »

── LE VOCABULAIRE ───────────────────────────────────────────────

  - Epoch : un passage complet sur tous les exemples
    d'entraînement.
  - Lot (batch) : un petit groupe d'exemples traités ensemble.
    Taille courante chez nous : 8 ou 32.
  - Itération : une mise à jour des paramètres. Une epoch
    compte N / taille_du_lot itérations.

── LES SIX ÉTAPES ───────────────────────────────────────────────

  1. Prendre un lot d'exemples (mélangés à chaque epoch).
  2. Propagation avant : obtenir les prédictions.
  3. Calculer la perte.
  4. Rétropropagation : calculer les gradients.
  5. Mettre à jour les paramètres.
  6. Après chaque epoch : mesurer la perte sur la validation.

── UN ENTRAÎNEMENT COMPLET, EN NUMPY ────────────────────────────

    import numpy as np
    rng = np.random.default_rng(0)
    w = rng.normal(0, 0.1, X.shape[1]); b = 0.0
    lr, epochs = 0.1, 500
    for epoch in range(epochs):
        z = X @ w + b
        p = 1 / (1 + np.exp(-z))                       # avant
        loss = -np.mean(y*np.log(p+1e-9) + (1-y)*np.log(1-p+1e-9))
        dz = p - y                                     # gradient
        w -= lr * (X.T @ dz) / len(y)                  # mise à jour
        b -= lr * dz.mean()
        if epoch % 50 == 0: print(epoch, round(loss, 4))

Ici X est un tableau (N, F) et y un tableau de 0 et de 1. Avec
un vrai réseau, seules les lignes « avant » et « gradient »
changent : il y a plus de couches, mais la boucle reste la
même.

── LIRE LA COURBE DE PERTE ──────────────────────────────────────

  - Descend régulièrement puis se stabilise : tout va bien.
  - Plate dès le début : taux trop petit, entrées mal
    préparées ou bug.
  - Explose ou devient NaN : taux trop grand.
  - Oscille beaucoup : lots trop petits ou taux trop grand.

── NOS RÉGLAGES DE DÉPART ───────────────────────────────────────

    CNN 2D       lr 0,01    1000 epochs    noyau 3×3
    RNN          lr 0,1     1000 epochs    état caché 4
    Transformer  lr 0,01    2000 epochs    embed 8, 2 têtes
    Vision       lr 0,01    100 epochs     lot 8, caché 64
    GAN          lr 0,001   2000 epochs    lot 32, latent 16
    SLM          lr 0,001   10 epochs      contexte 64, 2 couches

Ce sont des points de départ pour de petits jeux de données,
pas des vérités. On les ajuste en regardant la validation.

                             IA/08_la_boucle_d_entrainement — page 8/10
```
