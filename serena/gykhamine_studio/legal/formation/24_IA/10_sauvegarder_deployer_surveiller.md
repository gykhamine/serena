```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 10 — SAUVEGARDER, DÉPLOYER, SURVEILLER
════════════════════════════════════════════════════════════════════

  « Un modèle entraîné n'est pas une fin. C'est un objet
    qu'il faut ranger, utiliser, et surveiller. »

── CE QU'ON SAUVEGARDE ──────────────────────────────────────────

Un modèle entraîné, c'est ses paramètres plus tout ce qu'il
faut pour s'en servir sans rien reconfigurer : hyperparamètres
d'architecture, formes des entrées, noms des classes,
vocabulaire, bornes de normalisation. Chez nous, tout cela est
rangé dans un fichier .gy, un dictionnaire Python enregistré
avec pickle.

Attention : ne charge jamais un fichier pickle dont tu ne
connais pas l'origine. Ce format peut exécuter du code au
chargement, comme n'importe quel programme.

── L'INFÉRENCE ──────────────────────────────────────────────────

Utiliser le modèle, c'est faire seulement la propagation
avant : pas de perte, pas de gradient, pas de mise à jour. Les
entrées reçoivent exactement la même préparation qu'à
l'entraînement (page 4). C'est pour cela que cette préparation
est rangée avec le modèle.

── GARDER LA TRACE ──────────────────────────────────────────────

Pour chaque modèle, note : la version du jeu de données, la
graine du hasard, les hyperparamètres, les scores de
validation et de test, la date. Six mois plus tard, c'est ce
qui te permet de refaire, de comparer, ou de comprendre une
régression.

── LA DÉRIVE ────────────────────────────────────────────────────

Le monde change : les clients, les images, les sons et les
mots de demain ne ressemblent pas tout à fait à ceux d'hier.
Un modèle correct à la livraison peut perdre en qualité sans
qu'aucune erreur ne s'affiche. Surveille ses résultats sur des
cas réels, et réentraîne-le avec des données récentes.

── LES LIMITES ──────────────────────────────────────────────────

  - Un modèle donne une réponse même quand il ne sait pas : sa
    confiance n'est pas la vérité.
  - Il ne sait que ce que ses données contenaient, avec leurs
    défauts et leurs biais.
  - Pour une décision qui touche des personnes, un humain
    décide.

── CHECKLIST DE L'ENTRAÎNEMENT ──────────────────────────────────

  1. Données propres, copie des données brutes gardée.
  2. Classes comptées, équilibre vérifié.
  3. Découpe train / validation / test, sans fuite.
  4. Préparation calculée sur le train, conservée avec le
  modèle.
  5. Perte adaptée à la tâche.
  6. Taux d'apprentissage vérifié sur la courbe.
  7. Perte de validation surveillée à chaque epoch.
  8. Test regardé une seule fois.
  9. Modèle sauvegardé avec tout son contexte.
  10. Résultats suivis après la mise en service.

Reprends maintenant les pages 2 à 9 dans l'ordre sur un petit
jeu de données à toi : c'est en entraînant qu'on apprend.

                     IA/10_sauvegarder_deployer_surveiller — page 10/10
```
