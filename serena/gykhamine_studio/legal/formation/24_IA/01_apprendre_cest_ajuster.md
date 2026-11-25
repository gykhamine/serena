```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 1 — APPRENDRE, C'EST AJUSTER
════════════════════════════════════════════════════════════════════

  « Un modèle ne sait rien au départ. Il ne comprend
    pas : il ajuste. Entraîner, c'est lui montrer des
    exemples jusqu'à ce que ses réglages internes
    donnent de bonnes réponses. »

── UN MODÈLE EST UNE FONCTION RÉGLABLE ──────────────────────────

Un modèle d'intelligence artificielle est une fonction
mathématique. Il reçoit une entrée (une image, un son, une
phrase, une série de chiffres) et il rend une sortie (une
classe, une probabilité, un texte).

Cette fonction contient des nombres que l'on peut régler : les
poids et les biais. Au départ ils sont choisis au hasard, donc
les réponses sont fausses. L'entraînement est le travail qui
corrige ces nombres, petit à petit, à partir d'exemples.

── PARAMÈTRES ET HYPERPARAMÈTRES ────────────────────────────────

Deux familles de réglages, à ne jamais confondre :

  - Les paramètres (poids, biais) sont appris par le modèle
    lui-même pendant l'entraînement. Tu ne les écris pas.
  - Les hyperparamètres sont choisis par toi avant
    l'entraînement : taux d'apprentissage, nombre d'epochs,
    taille des couches, taille des lots. Le modèle ne les
    apprend pas.

Règle simple : le modèle apprend les paramètres, toi tu
choisis les hyperparamètres, et tu les ajustes en regardant
les résultats.

── TROIS FAMILLES D'APPRENTISSAGE ───────────────────────────────

  - Supervisé : chaque exemple arrive avec la bonne réponse,
    appelée label (une image et le mot « chat »). C'est le cas
    de la classification et de la régression. Nos classifieurs
    CNN, RNN, Transformer, vision et voice sont supervisés.
  - Non supervisé : aucune réponse n'est donnée. Le modèle
    cherche seul une structure : des groupes, des
    ressemblances.
  - Génératif : le modèle apprend à produire des données qui
    ressemblent à celles qu'il a vues (GAN, diffusion, petit
    modèle de langage). Pour le langage, la réponse attendue
    est simplement le caractère ou le mot suivant du texte.

── LA BOUCLE EN UNE PHRASE ──────────────────────────────────────

Montrer un exemple, laisser le modèle répondre, mesurer
l'erreur, corriger les paramètres, recommencer. Tout
l'entraînement tient dans cette boucle ; les neuf pages
suivantes la détaillent.

── LE PLAN DES 10 PAGES ─────────────────────────────────────────

  1. Apprendre, c'est ajuster (cette page)
  2. Les données, matière première
  3. Séparer pour ne pas se mentir
  4. Préparer les entrées
  5. Le modèle et la propagation avant
  6. La fonction de perte
  7. Descente de gradient et rétropropagation
  8. La boucle d'entraînement
  9. Surapprentissage et évaluation
  10. Sauvegarder, déployer, surveiller

                               IA/01_apprendre_cest_ajuster — page 1/10
```
