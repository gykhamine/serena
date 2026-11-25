```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 6 — LA FONCTION DE PERTE
════════════════════════════════════════════════════════════════════

  « Ce que tu mesures, le modèle l'optimise. Et il
    n'optimise que ça. »

── MESURER L'ERREUR ─────────────────────────────────────────────

La perte (loss) est un nombre qui mesure à quel point le
modèle se trompe, sur un exemple ou sur un lot d'exemples.
Plus elle est grande, plus l'erreur est grande. Entraîner un
modèle, c'est faire descendre cette perte.

── RÉGRESSION : L'ERREUR QUADRATIQUE ────────────────────────────

Quand le modèle prédit un nombre (un prix, une température),
on prend la moyenne des carrés des écarts : MSE = moyenne de
(prédit − réel)². Le carré rend toute erreur positive et punit
fortement les grosses erreurs.

── CLASSIFICATION : L'ENTROPIE CROISÉE ──────────────────────────

Pour deux classes, le modèle sort une probabilité p que
l'exemple soit de la classe 1. La perte vaut :

    perte = −[ y · log(p) + (1 − y) · log(1 − p) ]

Si la bonne réponse est y = 1 : avec p = 0,9 la perte est
d'environ 0,11 (le modèle a presque raison) ; avec p = 0,1
elle monte à environ 2,30 (il se trompe avec assurance). Plus
il est sûr de lui et faux, plus il paie cher.

Pour plusieurs classes, avec softmax, la perte est moins le
logarithme de la probabilité donnée à la bonne classe.

── LANGAGE : PRÉDIRE LA SUITE ───────────────────────────────────

Un modèle de langage lit un morceau de texte et doit deviner
le caractère suivant. La perte est l'entropie croisée,
calculée à chaque position du texte. Le corpus fournit lui-
même les réponses : personne n'a besoin d'étiqueter.

── GÉNÉRATIF : DES PERTES QUI SE FONT FACE ──────────────────────

  - GAN : deux pertes opposées. Le discriminateur apprend à
    distinguer le vrai du faux, le générateur apprend à le
    tromper. Chacun progresse grâce à l'autre.
  - Diffusion : on ajoute du bruit aux données, et le
    débruiteur apprend à retrouver ce bruit. La perte mesure
    l'écart entre le bruit ajouté et le bruit estimé.

── PERTE ET MÉTRIQUE NE SONT PAS LA MÊME CHOSE ──────────────────

La perte guide l'entraînement : elle doit varier de façon fine
et continue pour qu'on puisse la dériver. La métrique
(exactitude, rappel…) juge le résultat final pour un humain.
Une exactitude passe de 80 % à 81 % par marches ; une perte
descend en douceur. On entraîne sur la perte et on juge sur
les métriques (page 9).

                                 IA/06_la_fonction_de_perte — page 6/10
```
