```text
════════════════════════════════════════════════════════════════════
    COMMENT S'ENTRAÎNENT NOS MODÈLES D'INTELLIGENCE ARTIFICIELLE
          Le machine learning en 10 pages
          Page 5 — LE MODÈLE ET LA PROPAGATION AVANT
════════════════════════════════════════════════════════════════════

  « Avant d'apprendre à corriger, il faut comprendre ce
    qu'un modèle calcule quand il répond. »

── UNE COUCHE ───────────────────────────────────────────────────

Une couche fait deux choses. D'abord un calcul linéaire : z =
W · x + b, où x est l'entrée, W la matrice des poids et b le
vecteur des biais. Ensuite une activation, une petite fonction
non linéaire appliquée au résultat. Un modèle est un
empilement de couches : la sortie de l'une est l'entrée de la
suivante.

Sans activation, empiler cent couches reviendrait à une seule.
C'est l'activation qui permet au modèle d'apprendre des formes
compliquées.

── LES ACTIVATIONS COURANTES ────────────────────────────────────

  - ReLU : max(0, x). Simple et rapide, très utilisée dans les
    couches cachées.
  - LeakyReLU : comme ReLU mais laisse passer un petit signal
    négatif (utilisée dans nos GAN).
  - tanh : sort entre −1 et 1. Classique dans les réseaux
    récurrents.
  - Sigmoïde : sort entre 0 et 1, lue comme une probabilité.
    Sortie des classifieurs à deux classes.
  - Softmax : transforme une liste de scores en probabilités
    dont la somme vaut 1. Sortie des classifieurs à plusieurs
    classes.

── L'INITIALISATION ─────────────────────────────────────────────

Les poids de départ sont de petits nombres aléatoires. Jamais
tous à zéro : deux neurones identiques recevraient les mêmes
corrections pour toujours et resteraient identiques. Fixer la
graine du hasard rend l'entraînement reproductible.

── NOS FAMILLES DE MODÈLES EN UNE LIGNE ─────────────────────────

  - CNN : un petit filtre (kernel) glisse sur l'image et
    repère des motifs, puis une couche complète décide.
  - RNN : un état caché garde une mémoire de la séquence au
    fil du temps.
  - Transformer : par attention, chaque position de la
    séquence regarde les autres pour décider de ce qui compte.
  - GAN : un générateur fabrique, un discriminateur juge.
  - LDM : un encodeur résume les données, un débruiteur
    travaille dans cet espace résumé, un décodeur reconstruit.
  - SLM : un petit GPT qui prédit le caractère suivant.

── PROPAGATION AVANT ────────────────────────────────────────────

Faire passer une entrée à travers toutes les couches pour
obtenir une sortie s'appelle la propagation avant (forward).
C'est exactement ce qui se passe quand le modèle répond.
Pendant l'entraînement on conserve les valeurs intermédiaires
de chaque couche : la page 7 en a besoin pour calculer les
corrections.

                          IA/05_le_modele_propagation_avant — page 5/10
```
