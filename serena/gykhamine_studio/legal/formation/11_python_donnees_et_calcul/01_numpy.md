```text
========================================================================================
  BIBLE NUMPY — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [np] = numpy | [arr] = ndarray | [s] = scalaire
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│ IMPORTS ET CONFIGURATION DE BASE
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Imports standards et configuration initiale de numpy
  POURQUOI     : Nécessaire avant toute utilisation de numpy.
  CONTEXTE     : Début de tout script scientifique ou analytique.

 IMPORTS STANDARDS :
   import numpy as np                            Import principal
   import numpy.linalg as la                     Algèbre linéaire
   import numpy.fft as fft                       Transformées de Fourier
   import numpy.random as rng                    Génération aléatoire (ancienne API)
   from numpy.random import default_rng          Générateur moderne (recommandé)
   import numpy.ma as ma                         Tableaux masqués
   import numpy.polynomial as poly              Polynômes
   import numpy.testing as npt                  Tests unitaires numpy

 INFORMATIONS :
   np.__version__                                Version de numpy
   np.show_config()                              Affiche la configuration de compilation
   np.get_include()                              Chemin des headers C numpy

 OPTIONS D'AFFICHAGE :
   np.set_printoptions(precision=4)             Nombre de décimales affichées
   np.set_printoptions(suppress=True)           Supprime la notation scientifique
   np.set_printoptions(threshold=100)           Nb d'éléments avant troncature
   np.set_printoptions(threshold=np.inf)        Affiche tout (pas de troncature)
   np.set_printoptions(linewidth=120)           Largeur de ligne
   np.set_printoptions(edgeitems=5)             Éléments affichés aux bords
   np.set_printoptions(formatter={"float": "{:.2f}".format}) Format personnalisé
   np.get_printoptions()                        Retourne les options courantes
   with np.printoptions(precision=2):           Options temporaires
       print(arr)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Création de tableaux — array, zeros, ones, arange, linspace...
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Crée des tableaux numpy depuis diverses sources
  POURQUOI     : Point de départ de tout calcul numérique avec numpy.
  CONTEXTE     : Initialisation de données, génération de grilles, tests.

 ── DEPUIS DES DONNÉES EXISTANTES ────────────────────────────────────────────────
   np.array([1, 2, 3])                          Depuis une liste Python
   np.array([[1,2],[3,4]])                      Depuis une liste 2D (matrice)
   np.array([1,2,3], dtype=float)               Type forcé
   np.array([1,2,3], dtype=np.float64)          Type numpy explicite
   np.array([1,2,3], dtype=np.int32)            Entier 32 bits
   np.array([1,2,3], dtype=np.complex128)       Complexe
   np.array([1,2,3], dtype="U10")               Chaîne unicode 10 chars
   np.array([1,2,3], copy=True)                 Copie explicite (défaut)
   np.array([1,2,3], copy=False)                Pas de copie si possible
   np.array([1,2,3], ndmin=2)                   Dimension minimale
   np.array([1,2,3], order="C")                 Ordre ligne (C-contiguous)
   np.array([1,2,3], order="F")                 Ordre colonne (Fortran-contiguous)
   np.asarray([1,2,3])                          Convertit sans copier si possible
   np.asarray(liste, dtype=float)               Convertit en float
   np.ascontiguousarray(arr)                    Rend C-contiguous
   np.asfortranarray(arr)                       Rend F-contiguous
   np.frombuffer(buffer, dtype=float)           Depuis un buffer mémoire
   np.fromstring("1 2 3", sep=" ")              Depuis une chaîne
   np.fromiter(iterable, dtype=float)           Depuis un itérateur
   np.fromfile("data.bin", dtype=float)         Depuis un fichier binaire
   np.loadtxt("data.txt")                       Depuis un fichier texte
   np.loadtxt("data.txt", delimiter=",")        Avec délimiteur
   np.loadtxt("data.txt", usecols=(0,2))        Colonnes spécifiques
   np.loadtxt("data.txt", skiprows=1)           Saute la première ligne
   np.loadtxt("data.txt", dtype=str)            En chaînes
   np.genfromtxt("data.csv", delimiter=",")     Gère les valeurs manquantes
   np.genfromtxt("data.csv", names=True)        Utilise la première ligne comme noms
   np.genfromtxt("data.csv", filling_values=0) Remplace les NaN


                                                                                           bible_numpy — page 1/17

 np.genfromtxt("data.csv", dtype=None)         Inférence automatique des types
 np.genfromtxt("data.csv", encoding="utf-8")   Encodage spécifique

── TABLEAUX CONSTANTS ────────────────────────────────────────────────────────────
  np.zeros(5)                                  Vecteur de 5 zéros
  np.zeros((3, 4))                             Matrice 3×4 de zéros
  np.zeros((2, 3, 4))                          Tenseur 3D
  np.zeros(5, dtype=int)                       Zéros entiers
  np.zeros_like(arr)                           Zéros de même shape/dtype que arr
  np.ones(5)                                   Vecteur de uns
  np.ones((3, 4))                              Matrice de uns
  np.ones_like(arr)                            Uns de même shape/dtype
  np.full(5, 7.0)                              Vecteur rempli de 7.0
  np.full((3, 4), np.pi)                       Matrice remplie de π
  np.full_like(arr, 42)                        Rempli de même shape/dtype
  np.empty(5)                                  Tableau non initialisé (rapide)
  np.empty((3, 4))                             Matrice non initialisée
  np.empty_like(arr)                           Non initialisé de même shape/dtype

── TABLEAUX IDENTITÉ ET DIAGONAUX ───────────────────────────────────────────────
  np.eye(3)                                    Matrice identité 3×3
  np.eye(3, 4)                                 Matrice identité 3×4
  np.eye(3, k=1)                               Diagonale décalée de 1
  np.eye(3, dtype=int)                         En entiers
  np.identity(3)                               Matrice identité carrée
  np.diag([1, 2, 3])                           Matrice diagonale depuis un vecteur
  np.diag(matrice)                             Extrait la diagonale d'une matrice
  np.diag(matrice, k=1)                        Diagonale décalée
  np.diagflat([1,2,3])                         Diagonale depuis un tableau aplati
  np.tri(3)                                    Matrice triangulaire inférieure
  np.tri(3, k=0)                               Avec décalage
  np.tril(matrice)                             Triangulaire inférieure
  np.triu(matrice)                             Triangulaire supérieure
  np.tril(matrice, k=-1)                       Sans la diagonale principale

── TABLEAUX DE SÉQUENCES ────────────────────────────────────────────────────────
  np.arange(10)                                [0, 1, ..., 9]
  np.arange(2, 10)                             [2, 3, ..., 9]
  np.arange(0, 1, 0.1)                         [0.0, 0.1, ..., 0.9]
  np.arange(10, dtype=float)                   En flottants
  np.linspace(0, 1, 100)                       100 points entre 0 et 1 (inclus)
  np.linspace(0, 1, 100, endpoint=False)       Sans inclure 1
  np.linspace(0, 1, 100, retstep=True)         Retourne aussi le pas
  np.logspace(0, 3, 4)                         [1, 10, 100, 1000] (base 10)
  np.logspace(0, 3, 4, base=2)                 Base 2
  np.logspace(0, 3, 4, endpoint=False)         Sans inclure la dernière
  np.geomspace(1, 1000, 4)                     Progression géométrique
  np.geomspace(1, 1000, 4, endpoint=False)     Sans inclure la dernière

── GRILLES ET MESHGRID ───────────────────────────────────────────────────────────
  np.meshgrid(x, y)                            Grille 2D depuis deux vecteurs
  np.meshgrid(x, y, z)                         Grille 3D
  np.meshgrid(x, y, indexing="ij")             Indexation matricielle (i,j)
  np.meshgrid(x, y, indexing="xy")             Indexation cartésienne (défaut)
  np.meshgrid(x, y, sparse=True)               Matrices creuses (économie mémoire)
  np.mgrid[0:5, 0:5]                           Grille complète via slice
  np.mgrid[0:1:10j, 0:1:10j]                  Grille 10×10 entre 0 et 1
  np.ogrid[0:5, 0:5]                           Grille ouverte (sparse)
  np.indices((3, 4))                           Indices de chaque position
  np.ix_([0,1,2], [0,1])                       Indices ouverts pour broadcasting

── TABLEAUX SPÉCIAUX ────────────────────────────────────────────────────────────
  np.nan                                       Valeur Not a Number (float)
  np.inf                                       Infini positif
  np.NINF                                      Infini négatif
  np.PZERO                                     Zéro positif
  np.NZERO                                     Zéro négatif
  np.pi                                        π = 3.14159...
  np.e                                         e = 2.71828...
  np.euler_gamma                               Constante d'Euler γ ≈ 0.5772
  np.newaxis                                   Alias de None (ajout de dimension)

EXEMPLES     :
  x = np.linspace(-np.pi, np.pi, 1000)
  X, Y = np.meshgrid(np.linspace(-5,5,100), np.linspace(-5,5,100))


                                                                                     bible_numpy — page 2/17

   Z = np.sin(np.sqrt(X**2 + Y**2))

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [arr] Attributs et inspection
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Inspecte la structure et les métadonnées d'un tableau
  POURQUOI     : Comprendre la forme, le type et la taille des données.
  CONTEXTE     : Débogage, vérification, EDA.

 ATTRIBUTS FONDAMENTAUX :
   arr.shape                                    Tuple des dimensions (n, m, ...)
   arr.ndim                                     Nombre de dimensions
   arr.size                                     Nombre total d'éléments
   arr.dtype                                    Type des éléments
   arr.itemsize                                 Taille en octets d'un élément
   arr.nbytes                                   Taille totale en octets
   arr.T                                        Transposée
   arr.real                                     Partie réelle (complexes)
   arr.imag                                     Partie imaginaire (complexes)
   arr.flat                                     Itérateur aplati
   arr.flags                                    Informations de mémoire (C_CONTIGUOUS, etc.)
   arr.strides                                  Pas en octets pour chaque dimension
   arr.base                                     Tableau de base (si vue)
   arr.data                                     Buffer mémoire des données

 INSPECTION :
   arr.dtype.name                               Nom du type ("float64", "int32"...)
   arr.dtype.kind                               Catégorie ("f"=float, "i"=int, "U"=str...)
   arr.dtype.itemsize                           Taille en octets du dtype
   arr.dtype.byteorder                          Ordre des octets ("=" natif)
   np.isscalar(val)                             Vrai si scalaire
   np.ndim(arr)                                 Nombre de dimensions
   np.shape(arr)                                Forme du tableau
   np.size(arr)                                 Nombre d'éléments
   arr.nbytes / 1024**2                         Taille en Mo

 EXEMPLES     :
   print(f"Shape: {arr.shape}, dtype: {arr.dtype}, size: {arr.nbytes/1024:.1f} KB")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [arr] Types de données — dtype, astype, casting
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Gère les types numériques de numpy
  POURQUOI     : Contrôler la précision, l'utilisation mémoire et la compatibilité.
  CONTEXTE     : Optimisation mémoire, interfaçage avec d'autres bibliothèques.

 TYPES ENTIERS :
   np.int8                                      Entier signé 8 bits (-128 à 127)
   np.int16                                     Entier signé 16 bits
   np.int32                                     Entier signé 32 bits
   np.int64                                     Entier signé 64 bits (défaut)
   np.uint8                                     Entier non signé 8 bits (0-255)
   np.uint16                                    Entier non signé 16 bits
   np.uint32                                    Entier non signé 32 bits
   np.uint64                                    Entier non signé 64 bits
   np.intp                                      Entier pour indexation (ptr size)

 TYPES FLOTTANTS :
   np.float16                                   Demi-précision (16 bits)
   np.float32                                   Précision simple (32 bits)
   np.float64                                   Double précision (64 bits, défaut)
   np.float128                                  Précision étendue (si disponible)
   np.longdouble                                Long double (platform-dependent)

 TYPES COMPLEXES :
   np.complex64                                 Complexe 2×float32
   np.complex128                                Complexe 2×float64 (défaut)
   np.complex256                                Complexe 2×float128 (si disponible)

 AUTRES TYPES :
   np.bool_                                     Booléen numpy
   np.str_                                      Chaîne unicode numpy
   np.bytes_                                    Bytes numpy
   np.object_                                   Objet Python arbitraire
   np.void                                      Type vide (pour structured arrays)


                                                                                               bible_numpy — page 3/17

 LIMITES DES TYPES :
   np.iinfo(np.int32).max                        Valeur max d'un int32
   np.iinfo(np.int32).min                        Valeur min d'un int32
   np.finfo(np.float64).max                      Valeur max d'un float64
   np.finfo(np.float64).min                      Valeur min positive d'un float64
   np.finfo(np.float64).eps                      Epsilon machine (précision)
   np.finfo(np.float64).resolution               Résolution décimale

 CONVERSION DE TYPE :
   arr.astype(float)                             Convertit en float64
   arr.astype(np.int32)                          Convertit en int32
   arr.astype("U10")                             Convertit en chaîne unicode
   arr.astype(float, copy=False)                 Sans copie si déjà le bon type
   arr.astype(float, casting="safe")             Conversion sûre seulement
   arr.astype(float, casting="same_kind")        Même famille de type
   arr.view(np.float32)                          Vue avec un autre type (sans copie)
   np.can_cast(np.int32, np.float64)             Teste si la conversion est possible
   np.result_type(np.int32, np.float64)          Type résultant d'une opération mixte
   np.common_type(arr1, arr2)                    Type commun minimal

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [arr] Manipulation de forme — reshape, resize, flatten, ravel, transpose
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Modifie la forme d'un tableau sans changer ses données
  POURQUOI     : Adapter la structure des données aux opérations requises.
  CONTEXTE     : Algèbre linéaire, deep learning, traitement d'images.

 RESHAPE ET RESIZE :
   arr.reshape(3, 4)                             Redéfinit la forme (retourne une vue)
   arr.reshape(3, -1)                            -1 = dimension inférée automatiquement
   arr.reshape(-1)                               Aplatit en vecteur (comme ravel)
   arr.reshape((2, 3, 4))                        Tenseur 3D
   arr.reshape(3, 4, order="C")                  Ordre ligne (défaut)
   arr.reshape(3, 4, order="F")                  Ordre colonne (Fortran)
   np.reshape(arr, (3, 4))                       Fonction top-level
   arr.resize((3, 4))                            Modifie en place (peut copier)
   np.resize(arr, (3, 4))                        Copie avec répétition si nécessaire

 APLATISSEMENT :
   arr.flatten()                                 Copie aplatie en vecteur 1D
   arr.flatten(order="C")                        Ordre ligne (défaut)
   arr.flatten(order="F")                        Ordre colonne
   arr.ravel()                                   Vue aplatie (pas de copie si possible)
   arr.ravel(order="C")                          Ordre ligne
   arr.ravel(order="F")                          Ordre colonne
   np.ravel(arr)                                 Fonction top-level

 TRANSPOSITION :
   arr.T                                         Transposée (vue)
   arr.transpose()                               Inverse toutes les dimensions
   arr.transpose(1, 0, 2)                        Permute les dimensions (axe 1→0, 0→1...)
   np.transpose(arr)                             Fonction top-level
   np.transpose(arr, axes=(1, 0, 2))             Avec permutation
   np.swapaxes(arr, 0, 1)                        Échange deux axes
   np.moveaxis(arr, 0, -1)                       Déplace l'axe 0 en dernier
   np.moveaxis(arr, [0,1], [-1,-2])             Déplace plusieurs axes
   np.rollaxis(arr, 2, 0)                        Roule l'axe 2 vers la position 0

 AJOUT / SUPPRESSION DE DIMENSIONS :
   arr[np.newaxis, :]                            Ajoute dimension en position 0
   arr[:, np.newaxis]                            Ajoute dimension en position 1
   arr[None, :]                                  Identique à np.newaxis
   np.expand_dims(arr, axis=0)                   Ajoute une dimension en 0
   np.expand_dims(arr, axis=(0, 2))              Ajoute plusieurs dimensions
   np.squeeze(arr)                               Supprime les dimensions de taille 1
   np.squeeze(arr, axis=0)                       Supprime seulement l'axe 0
   arr.squeeze()                                 Méthode équivalente

 EXEMPLES     :
   # Vecteur → matrice
   v = np.arange(12)
   m = v.reshape(3, 4)
   # Batch de vecteurs → batch de matrices
   X = X.reshape(X.shape[0], -1)      # (N, H, W) → (N, H*W)


                                                                                            bible_numpy — page 4/17

   # Ajouter dimension batch
   img = img[np.newaxis, ...]          # (H, W, C) → (1, H, W, C)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [arr] Indexation et slicing
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Accède à des sous-ensembles d'un tableau
  POURQUOI     : Extraire, modifier et analyser des parties spécifiques des données.
  CONTEXTE     : Filtrage, extraction de features, fenêtres glissantes.

 ── INDEXATION BASIQUE ────────────────────────────────────────────────────────────
   arr[0]                                       Premier élément
   arr[-1]                                      Dernier élément
   arr[2, 3]                                    Élément à la ligne 2, colonne 3
   arr[2][3]                                    Identique (moins efficace)
   arr[0, 0, 0]                                 Tenseur 3D
   arr[-1, -1]                                  Dernier élément en 2D

 ── SLICING ───────────────────────────────────────────────────────────────────────
   arr[1:5]                                     Éléments 1 à 4
   arr[::2]                                     Un élément sur deux
   arr[::-1]                                    Tableau inversé
   arr[1:7:2]                                   Éléments 1, 3, 5
   arr[1:5, 2:6]                                Sous-matrice (vue)
   arr[:, 0]                                    Première colonne (vecteur)
   arr[0, :]                                    Première ligne (vecteur)
   arr[0:3, 0:3]                                Sous-matrice 3×3
   arr[..., 0]                                  Première valeur de la dernière dim
   arr[0, ..., -1]                              Ellipsis pour dimensions intermédiaires
   arr[:, :, np.newaxis]                        Ajoute dimension avec slicing

 ── INDEXATION AVANCÉE (FANCY INDEXING) ──────────────────────────────────────────
   arr[[0, 2, 4]]                               Éléments aux indices 0, 2, 4
   arr[[0, 2], [1, 3]]                          Éléments (0,1) et (2,3)
   arr[[0, 1, 2], :]                            Lignes 0, 1, 2
   arr[:, [0, 2]]                               Colonnes 0 et 2
   arr[np.array([0, 2, 4])]                     Fancy indexing avec array
   # Indexation booléenne
   arr[arr > 5]                                 Éléments > 5 (retourne un vecteur)
   arr[arr > 5] = 0                             Met à zéro les éléments > 5
   mask = (arr > 2) & (arr < 8)                 Masque combiné
   arr[mask]                                    Éléments dans l'intervalle
   arr[~mask]                                   Éléments hors de l'intervalle
   np.where(arr > 0, arr, 0)                    Remplace négatives par 0
   np.where(arr > 0, arr, -arr)                 Valeur absolue via where
   np.nonzero(arr)                              Indices des éléments non-nuls
   arr[np.nonzero(arr)]                         Éléments non-nuls
   np.argwhere(arr > 5)                         Indices (array 2D) des vrais
   np.flatnonzero(arr)                          Indices aplatis des non-nuls

 ── SÉLECTION ET EXTRACTION ───────────────────────────────────────────────────────
   np.take(arr, [0, 2, 4])                      Prend des éléments par indices
   np.take(arr, [0, 2], axis=0)                 Sur un axe spécifique
   np.take_along_axis(arr, indices, axis=0)     Indices le long d'un axe
   np.compress(condition, arr)                  Compression par masque booléen
   np.compress([1,0,1], arr, axis=0)            Sélectionne des lignes
   np.choose(indices, [a0, a1, a2])             Sélectionne depuis plusieurs arrays
   np.select([c1, c2, c3], [a1, a2, a3], default=0) Sélection conditionnelle multiple
   np.extract(condition, arr)                   Équivalent de arr[condition]
   np.diag(arr)                                 Diagonale principale
   np.diagonal(arr, offset=1)                   Diagonale avec décalage
   np.trace(arr)                                Somme de la diagonale

 ── VUES ET COPIES ────────────────────────────────────────────────────────────────
   arr[:]                                       Vue (pas de copie)
   arr.copy()                                   Copie complète
   arr.view()                                   Vue avec même données
   np.shares_memory(arr1, arr2)                 Vrai si partagent la mémoire
   np.may_share_memory(arr1, arr2)              Version prudente

 EXEMPLES     :
   # Top-k indices
   top5 = np.argsort(arr)[-5:][::-1]
   # Extraction diagonale → vecteur
   diag = arr[np.arange(n), np.arange(n)]


                                                                                          bible_numpy — page 5/17

   # Masque sur matrice
   arr[arr < 0] = 0                             # ReLU

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [arr] Manipulation de tableaux — concatenate, stack, split, tile, repeat
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Combine, divise et répète des tableaux
  POURQUOI     : Construire des datasets, combiner des résultats, créer des batches.
  CONTEXTE     : Preprocessing, augmentation de données, assemblage.

 ── CONCATÉNATION ET EMPILEMENT ──────────────────────────────────────────────────
   np.concatenate([a, b])                       Concatène sur l'axe 0 (défaut)
   np.concatenate([a, b], axis=1)               Concatène sur l'axe 1
   np.concatenate([a, b], axis=None)            Aplatit puis concatène
   np.vstack([a, b])                            Empile verticalement (axe 0)
   np.vstack([a, b, c])                         Plusieurs tableaux
   np.hstack([a, b])                            Empile horizontalement (axe 1)
   np.dstack([a, b])                            Empile en profondeur (axe 2)
   np.column_stack([a, b])                      Empile comme colonnes (1D→2D)
   np.row_stack([a, b])                         Identique à vstack
   np.stack([a, b])                             Crée un nouvel axe (axe 0)
   np.stack([a, b], axis=0)                     Nouvel axe en 0
   np.stack([a, b], axis=1)                     Nouvel axe en 1
   np.stack([a, b], axis=-1)                    Nouvel axe en dernier
   np.block([[a, b],[c, d]])                    Assemblage matriciel par blocs

 ── DIVISION ──────────────────────────────────────────────────────────────────────
   np.split(arr, 3)                             Divise en 3 parties égales
   np.split(arr, [3, 7])                        Divise aux indices 3 et 7
   np.split(arr, 3, axis=1)                     Divise sur l'axe 1
   np.vsplit(arr, 3)                            Divise verticalement (axe 0)
   np.hsplit(arr, 3)                            Divise horizontalement (axe 1)
   np.dsplit(arr, 3)                            Divise en profondeur (axe 2)
   np.array_split(arr, 3)                       Divise même inégalement (pas d'erreur)
   np.array_split(arr, [3, 7])                  Divise aux indices 3 et 7

 ── RÉPÉTITION ET TUILE ──────────────────────────────────────────────────────────
   np.tile(arr, 3)                              Répète 3 fois (vecteur)
   np.tile(arr, (2, 3))                         Répète 2× vertically, 3× horizontally
   np.tile(arr, (1, 1, 3))                      Ajoute une dimension et répète
   np.repeat(arr, 3)                            Répète chaque élément 3 fois
   np.repeat(arr, 3, axis=0)                    Répète chaque ligne 3 fois
   np.repeat(arr, [1,2,3], axis=0)              Répétitions différentes par ligne
   arr.repeat(3)                                Méthode équivalente

 ── ROTATION ET FLIP ──────────────────────────────────────────────────────────────
   np.flip(arr)                                 Inverse tous les axes
   np.flip(arr, axis=0)                         Inverse l'axe 0
   np.flip(arr, axis=(0, 1))                    Inverse plusieurs axes
   np.fliplr(arr)                               Inverse gauche-droite (axe 1)
   np.flipud(arr)                               Inverse haut-bas (axe 0)
   np.rot90(arr)                                Rotation 90° antihoraire
   np.rot90(arr, k=2)                           Rotation 180°
   np.rot90(arr, k=-1)                          Rotation 90° horaire
   np.rot90(arr, axes=(1, 2))                   Rotation dans un plan 3D
   np.roll(arr, 2)                              Décale les éléments de 2 positions
   np.roll(arr, 2, axis=0)                      Décale les lignes
   np.roll(arr, -1, axis=1)                     Décale les colonnes vers la gauche

 ── REMBOURRAGE ───────────────────────────────────────────────────────────────────
   np.pad(arr, 1)                               Rembourrage de 1 de chaque côté
   np.pad(arr, (2, 3))                          2 avant, 3 après
   np.pad(arr, ((1,2),(3,4)))                   Rembourrage par axe
   np.pad(arr, 1, mode="constant")              Avec une constante (0 par défaut)
   np.pad(arr, 1, constant_values=0)            Valeur constante
   np.pad(arr, 1, mode="edge")                  Reproduit les bords
   np.pad(arr, 1, mode="reflect")               Réflexion symétrique
   np.pad(arr, 1, mode="wrap")                  Rembourrage cyclique
   np.pad(arr, 1, mode="linear_ramp")           Rampe linéaire vers 0

 ── INSERTION ET SUPPRESSION ──────────────────────────────────────────────────────
   np.insert(arr, 2, 99)                        Insère 99 à l'indice 2
   np.insert(arr, [2,4], [99,100])              Insère plusieurs valeurs
   np.insert(arr, 2, 99, axis=0)                Insère une ligne
   np.delete(arr, 2)                            Supprime l'élément à l'indice 2


                                                                                         bible_numpy — page 6/17

   np.delete(arr, [0, 2])                       Supprime plusieurs éléments
   np.delete(arr, 2, axis=0)                    Supprime une ligne
   np.append(arr, [7, 8])                       Ajoute à la fin (retourne copie)
   np.append(arr, [[7],[8]], axis=1)            Ajoute une colonne

 EXEMPLES     :
   # Assembler des batches
   X = np.stack([img1, img2, img3], axis=0)     # (3, H, W)
   # Découper en mini-batches de 32
   batches = np.array_split(X, len(X)//32)
   # Rembourrage pour convolution
   X_padded = np.pad(X, ((0,0),(1,1),(1,1)), mode="constant")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Opérations arithmétiques et mathématiques
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Opérations mathématiques élément par élément et réductions
  POURQUOI     : Calculs numériques vectorisés, rapides et concis.
  CONTEXTE     : Tout calcul scientifique, ML, finance, signal.

 ── OPÉRATEURS ARITHMÉTIQUES (ELEMENT-WISE) ──────────────────────────────────────
   a + b                                        Addition
   a - b                                        Soustraction
   a * b                                        Multiplication élément par élément
   a / b                                        Division réelle
   a // b                                       Division entière
   a % b                                        Modulo
   a ** b                                       Puissance
   -a                                           Négation
   np.add(a, b)                                 Addition (ufunc)
   np.subtract(a, b)                            Soustraction (ufunc)
   np.multiply(a, b)                            Multiplication (ufunc)
   np.divide(a, b)                              Division réelle (ufunc)
   np.floor_divide(a, b)                        Division entière (ufunc)
   np.mod(a, b)                                 Modulo (ufunc)
   np.power(a, b)                               Puissance (ufunc)
   np.negative(a)                               Négation (ufunc)
   np.positive(a)                               Identité (ufunc)
   np.reciprocal(a)                             1/a
   np.absolute(a)                               Valeur absolue
   np.abs(a)                                    Alias
   np.fabs(a)                                   Valeur absolue (float seulement)
   np.sign(a)                                   Signe (-1, 0, +1)
   np.copysign(a, b)                            Signe de b, magnitude de a
   # Opérations in-place
   np.add(a, b, out=a)                          Stocke dans a (sans copie)
   np.multiply(a, b, out=c)                     Stocke dans c

 ── FONCTIONS MATHÉMATIQUES ───────────────────────────────────────────────────────
   np.sqrt(arr)                                 Racine carrée
   np.cbrt(arr)                                 Racine cubique
   np.square(arr)                               Carré (arr**2)
   np.exp(arr)                                  Exponentielle e^x
   np.exp2(arr)                                 2^x
   np.expm1(arr)                                e^x - 1 (précis pour x ≈ 0)
   np.log(arr)                                  Logarithme naturel (ln)
   np.log2(arr)                                 Logarithme base 2
   np.log10(arr)                                Logarithme base 10
   np.log1p(arr)                                ln(1+x) (précis pour x ≈ 0)
   np.logaddexp(a, b)                           log(e^a + e^b) (stabilité numérique)
   np.logaddexp2(a, b)                          log2(2^a + 2^b)

 ── TRIGONOMÉTRIE ─────────────────────────────────────────────────────────────────
   np.sin(arr)                                  Sinus (radians)
   np.cos(arr)                                  Cosinus (radians)
   np.tan(arr)                                  Tangente (radians)
   np.arcsin(arr)                               Arc sinus
   np.arccos(arr)                               Arc cosinus
   np.arctan(arr)                               Arc tangente
   np.arctan2(y, x)                             Arc tangente de y/x (4 quadrants)
   np.hypot(a, b)                               √(a² + b²)
   np.degrees(arr)                              Radians → degrés
   np.radians(arr)                              Degrés → radians
   np.deg2rad(arr)                              Alias de radians
   np.rad2deg(arr)                              Alias de degrees


                                                                                         bible_numpy — page 7/17

 np.unwrap(arr)                               Dépliage de phase
 # Hyperboliques
 np.sinh(arr)                                 Sinus hyperbolique
 np.cosh(arr)                                 Cosinus hyperbolique
 np.tanh(arr)                                 Tangente hyperbolique
 np.arcsinh(arr)                              Arc sinus hyperbolique
 np.arccosh(arr)                              Arc cosinus hyperbolique
 np.arctanh(arr)                              Arc tangente hyperbolique

── ARRONDI ───────────────────────────────────────────────────────────────────────
  np.round(arr, 2)                             Arrondi à 2 décimales
  np.round_(arr, 2)                            Arrondi in-place
  arr.round(2)                                 Méthode équivalente
  np.floor(arr)                                Arrondi inférieur (⌊x⌋)
  np.ceil(arr)                                 Arrondi supérieur (⌈x⌉)
  np.trunc(arr)                                Troncature vers zéro
  np.fix(arr)                                  Troncature vers zéro (alias)
  np.rint(arr)                                 Arrondi à l'entier le plus proche
  np.around(arr, 3)                            Alias de round
  np.spacing(arr)                              Plus petit incrément depuis arr

── OPÉRATIONS BIT À BIT ─────────────────────────────────────────────────────────
  np.bitwise_and(a, b)                         ET bit à bit
  np.bitwise_or(a, b)                          OU bit à bit
  np.bitwise_xor(a, b)                         XOR bit à bit
  np.bitwise_not(a)                            NON bit à bit
  np.invert(a)                                 Alias de bitwise_not
  np.left_shift(a, n)                          Décalage à gauche de n bits
  np.right_shift(a, n)                         Décalage à droite de n bits
  a & b                                        ET bit à bit (opérateur)
  a | b                                        OU bit à bit (opérateur)
  a ^ b                                        XOR bit à bit (opérateur)
  ~a                                           NON bit à bit (opérateur)

── OPÉRATIONS LOGIQUES ───────────────────────────────────────────────────────────
  np.logical_and(a, b)                         ET logique élément par élément
  np.logical_or(a, b)                          OU logique
  np.logical_xor(a, b)                         XOR logique
  np.logical_not(a)                            NON logique
  np.all(arr)                                  Vrai si tous les éléments vrais
  np.all(arr, axis=0)                          Sur l'axe 0
  np.any(arr)                                  Vrai si au moins un élément vrai
  np.any(arr, axis=1)                          Sur l'axe 1

── COMPARAISONS ──────────────────────────────────────────────────────────────────
  np.equal(a, b)                               a == b (ufunc)
  np.not_equal(a, b)                           a != b (ufunc)
  np.less(a, b)                                a < b (ufunc)
  np.less_equal(a, b)                          a <= b (ufunc)
  np.greater(a, b)                             a > b (ufunc)
  np.greater_equal(a, b)                       a >= b (ufunc)
  np.array_equal(a, b)                         Vrai si même shape et valeurs
  np.array_equiv(a, b)                         Vrai si équivalents via broadcast
  np.allclose(a, b)                            Vrai si tous les éléments proches
  np.allclose(a, b, rtol=1e-5, atol=1e-8)     Avec tolérances
  np.isclose(a, b)                             Tableau booléen élément par élément
  np.isclose(a, b, rtol=1e-5, equal_nan=True) Considère NaN comme égaux

── FONCTIONS SPÉCIALES ───────────────────────────────────────────────────────────
  np.clip(arr, a_min, a_max)                   Borne les valeurs
  np.clip(arr, 0, None)                        Borne seulement par le bas
  arr.clip(0, 1)                               Méthode équivalente
  np.where(condition, x, y)                    Ternaire élément par élément
  np.where(condition)                          Indices des éléments vrais
  np.piecewise(arr, [c1,c2], [f1,f2])         Fonctions par morceaux
  np.interp(x, xp, fp)                         Interpolation linéaire 1D
  np.interp(x, xp, fp, left=0, right=1)       Avec valeurs aux bords
  np.gradient(arr)                             Gradient numérique
  np.gradient(arr, dx)                         Avec pas de discrétisation
  np.gradient(arr, axis=0)                     Sur l'axe 0
  np.diff(arr)                                 Différences consécutives
  np.diff(arr, n=2)                            Différences secondes
  np.diff(arr, axis=0)                         Sur l'axe 0
  np.ediff1d(arr)                              Différences 1D
  np.cumsum(arr)                               Somme cumulée


                                                                                     bible_numpy — page 8/17

   np.cumsum(arr, axis=0)                       Sur l'axe 0
   np.cumprod(arr)                              Produit cumulé
   np.nancumsum(arr)                            Somme cumulée (ignore NaN)
   np.nancumprod(arr)                           Produit cumulé (ignore NaN)
   np.convolve(a, b)                            Convolution 1D
   np.convolve(a, b, mode="full")               Mode : full, valid, same
   np.correlate(a, b)                           Corrélation croisée 1D
   np.cross(a, b)                               Produit vectoriel

 EXEMPLES     :
   # Fonction sigmoïde
   def sigmoid(x): return 1 / (1 + np.exp(-x))
   # Normalisation
   arr_norm = (arr - arr.min()) / (arr.max() - arr.min())
   # Softmax
   def softmax(x): e = np.exp(x - x.max()); return e / e.sum()

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Statistiques et réductions
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Calcule des statistiques descriptives sur les tableaux
  POURQUOI     : Analyser et résumer les données numériques.
  CONTEXTE     : Analyse exploratoire, normalisation, évaluation de modèles.

 RÉDUCTIONS PRINCIPALES :
   np.sum(arr)                                  Somme de tous les éléments
   np.sum(arr, axis=0)                          Somme par colonne
   np.sum(arr, axis=1)                          Somme par ligne
   np.sum(arr, axis=(0,1))                      Somme sur plusieurs axes
   np.sum(arr, keepdims=True)                   Conserve les dimensions
   arr.sum()                                    Méthode équivalente
   np.prod(arr)                                 Produit de tous les éléments
   np.prod(arr, axis=0)                         Produit par colonne
   np.mean(arr)                                 Moyenne
   np.mean(arr, axis=0)                         Moyenne par colonne
   np.mean(arr, axis=1, keepdims=True)          Moyenne par ligne (avec dim.)
   arr.mean()                                   Méthode équivalente
   np.median(arr)                               Médiane
   np.median(arr, axis=0)                       Médiane par colonne
   np.percentile(arr, 50)                       Percentile 50 (= médiane)
   np.percentile(arr, [25, 50, 75])             Quartiles
   np.percentile(arr, 95, axis=0)               Sur l'axe 0
   np.percentile(arr, 50, interpolation="linear") Méthode d'interpolation
   np.quantile(arr, 0.5)                        Quantile (0-1 au lieu de 0-100)
   np.quantile(arr, [0.25, 0.75])               Quartiles (0-1)
   np.std(arr)                                  Écart-type (population, ddof=0)
   np.std(arr, ddof=1)                          Écart-type échantillon
   np.std(arr, axis=0)                          Par colonne
   arr.std()                                    Méthode équivalente
   np.var(arr)                                  Variance
   np.var(arr, ddof=1)                          Variance échantillon
   np.min(arr)                                  Minimum
   np.min(arr, axis=0)                          Minimum par colonne
   arr.min()                                    Méthode équivalente
   np.max(arr)                                  Maximum
   np.max(arr, axis=0)                          Maximum par colonne
   np.ptp(arr)                                  Étendue (max - min)
   np.ptp(arr, axis=0)                          Étendue par colonne
   np.argmin(arr)                               Indice du minimum
   np.argmin(arr, axis=0)                       Indice du min par colonne
   arr.argmin()                                 Méthode équivalente
   np.argmax(arr)                               Indice du maximum
   np.argmax(arr, axis=0)                       Indice du max par colonne
   np.nansum(arr)                               Somme (ignore NaN)
   np.nanmean(arr)                              Moyenne (ignore NaN)
   np.nanmedian(arr)                            Médiane (ignore NaN)
   np.nanstd(arr)                               Écart-type (ignore NaN)
   np.nanvar(arr)                               Variance (ignore NaN)
   np.nanmin(arr)                               Minimum (ignore NaN)
   np.nanmax(arr)                               Maximum (ignore NaN)
   np.nanargmin(arr)                            Indice du min (ignore NaN)
   np.nanargmax(arr)                            Indice du max (ignore NaN)
   np.nanpercentile(arr, 50)                    Percentile (ignore NaN)
   np.nanquantile(arr, 0.5)                     Quantile (ignore NaN)



                                                                                         bible_numpy — page 9/17

 CORRÉLATIONS ET COVARIANCES :
   np.corrcoef(x, y)                             Matrice de corrélation de Pearson
   np.corrcoef(matrice)                          Corrélation des lignes
   np.corrcoef(matrice, rowvar=False)            Corrélation des colonnes
   np.cov(x, y)                                  Matrice de covariance
   np.cov(matrice, rowvar=True)                  Covariance des lignes (défaut)
   np.cov(matrice, rowvar=False)                 Covariance des colonnes
   np.cov(x, aweights=poids)                     Covariance pondérée
   np.histogram(arr, bins=10)                    Histogramme 1D → (counts, edges)
   np.histogram(arr, bins=[0,5,10,20])           Avec bins personnalisés
   np.histogram(arr, density=True)               Densité normalisée
   np.histogram2d(x, y, bins=10)                Histogramme 2D
   np.histogramdd(données, bins=5)               Histogramme N-D
   np.bincount(arr)                              Compte les entiers (arr doit être int)
   np.bincount(arr, weights=w)                   Compte pondéré
   np.digitize(arr, bins)                        Indices des classes pour chaque élément
   np.digitize(arr, bins, right=True)            Bords à droite

 EXEMPLES     :
   # Z-score normalisation
   z = (arr - np.mean(arr)) / np.std(arr)
   # Statistiques par groupe (broadcasting)
   moyennes = arr.mean(axis=1, keepdims=True)
   arr_centré = arr - moyennes

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Tri, recherche et valeurs uniques
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Trie, cherche et identifie les valeurs uniques
  POURQUOI     : Ordonner les données, trouver des éléments, dédupliquer.
  CONTEXTE     : Classement, recherche, préparation de données.

 TRI :
   np.sort(arr)                                  Retourne un tableau trié (copie)
   np.sort(arr, axis=0)                          Tri sur l'axe 0 (par colonne)
   np.sort(arr, axis=1)                          Tri sur l'axe 1 (par ligne)
   np.sort(arr, kind="quicksort")                Algorithme : quicksort (défaut)
   np.sort(arr, kind="mergesort")                Tri stable (mergesort)
   np.sort(arr, kind="heapsort")                 Heapsort
   np.sort(arr, kind="stable")                   Tri stable (mergesort/timsort)
   arr.sort()                                    Tri in-place
   arr.sort(axis=0)                              Tri in-place sur l'axe 0
   np.argsort(arr)                               Indices qui trieraient arr
   np.argsort(arr, axis=0)                       Indices par colonne
   np.argsort(arr)[::-1]                         Indices du plus grand au plus petit
   np.argsort(arr, kind="stable")                Tri stable
   np.lexsort((clé2, clé1))                      Tri multi-clés (clé1 primaire)
   np.msort(arr)                                 Tri sur l'axe 0 (déprécié)
   np.partition(arr, kth=3)                      Partition (élément kth à sa place)
   np.partition(arr, kth=-5)                     5 plus grands à la fin
   np.argpartition(arr, kth=3)                   Indices de la partition

 RECHERCHE :
   np.searchsorted(arr_trié, valeur)            Indice d'insertion (bin. search)
   np.searchsorted(arr_trié, valeur, side="left") Côté gauche (défaut)
   np.searchsorted(arr_trié, valeur, side="right") Côté droit
   np.searchsorted(arr_trié, [v1,v2])           Plusieurs valeurs
   np.where(arr == valeur)                      Indices des occurrences
   np.argwhere(arr == valeur)                   Indices en format 2D
   np.nonzero(arr)                              Indices des non-nuls

 VALEURS UNIQUES :
   np.unique(arr)                                Valeurs uniques (triées)
   np.unique(arr, return_index=True)             + indices première occurrence
   np.unique(arr, return_inverse=True)           + indices de reconstruction
   np.unique(arr, return_counts=True)            + comptage de chaque valeur
   np.unique(arr, axis=0)                        Lignes uniques
   np.in1d(arr, valeurs)                         Masque booléen d'appartenance
   np.in1d(arr, valeurs, invert=True)            Négation
   np.isin(arr, valeurs)                         Identique à in1d (N-D)
   np.isin(arr, valeurs, invert=True)            Négation
   np.intersect1d(a, b)                          Intersection
   np.intersect1d(a, b, assume_unique=True)      Plus rapide si déjà uniques
   np.union1d(a, b)                              Union
   np.setdiff1d(a, b)                            Différence a \ b


                                                                                           bible_numpy — page 10/17

   np.setxor1d(a, b)                             Différence symétrique

 EXEMPLES     :
   # Top-k éléments
   top_k = arr[np.argpartition(arr, -k)[-k:]]
   # Rang de chaque élément
   rangs = np.argsort(np.argsort(arr))
   # Encodage label
   uniques, indices = np.unique(labels, return_inverse=True)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Broadcasting et vectorisation
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Applique des opérations à des tableaux de formes différentes
  POURQUOI     : Éviter les boucles Python, performances maximales.
  CONTEXTE     : Normalisation, distances, opérations batch.

 RÈGLES DU BROADCASTING :
   # Les formes sont alignées depuis la droite
   # Une dimension de taille 1 est étirée pour correspondre
   (3, 4) + (4,)     → (3, 4)          # Vecteur ajouté à chaque ligne
   (3, 1) + (1, 4)   → (3, 4)          # Produit extérieur
   (3,) + (3, 1)     → (3, 3)          # Vecteur ligne × vecteur colonne
   (1, 3, 4) * (2, 1, 4) → (2, 3, 4) # Tenseurs

 FONCTIONS DE BROADCASTING :
   np.broadcast_to(arr, shape)                   Étire arr vers shape (vue)
   np.broadcast_shapes(s1, s2)                  Calcule la shape résultante
   np.broadcast_arrays(a, b)                    Étire a et b pour correspondre
   np.broadcast(a, b)                            Objet d'itération broadcast

 VECTORISATION :
   np.vectorize(func)                            Vectorise une fonction Python
   np.vectorize(func, otypes=[float])            Avec type de retour explicite
   np.vectorize(func, excluded=[0])              Argument exclu du vectorize
   vfunc = np.vectorize(func)
   vfunc(arr1, arr2)                             Applique func élément par élément
   np.frompyfunc(func, nin, nout)                Crée une ufunc depuis une fonction
   # Produit extérieur
   np.outer(a, b)                                Produit extérieur a ⊗ b
   np.outer(a, b) == a[:, None] * b[None, :]    Équivalent par broadcasting
   np.kron(a, b)                                 Produit de Kronecker
   np.einsum("ij,jk->ik", A, B)                 Notation einsum (produit matriciel)
   np.einsum("ii->i", A)                         Extraction diagonale
   np.einsum("ij->i", A)                         Somme par ligne
   np.einsum("ij->", A)                          Somme totale
   np.einsum("ij,ij->", A, B)                    Produit scalaire de matrices aplaties
   np.einsum("ijk,ikl->ijl", A, B)               Batch matrix multiply
   np.einsum("ij,ij->i", A, B)                   Norme au carré par ligne
   np.einsum_path("ij,jk,kl->il", A,B,C)         Chemin d'optimisation einsum

 EXEMPLES     :
   # Normalisation de chaque ligne
   arr_norm = arr / arr.sum(axis=1, keepdims=True)
   # Distance euclidienne entre tous les points
   diff = X[:, None, :] - X[None, :, :]   # (N, N, D)
   dist = np.sqrt((diff**2).sum(axis=-1)) # (N, N)
   # Softmax stable
   e = np.exp(arr - arr.max(axis=-1, keepdims=True))
   softmax = e / e.sum(axis=-1, keepdims=True)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Algèbre linéaire — np.linalg
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Opérations d'algèbre linéaire sur matrices et vecteurs
  POURQUOI     : Résolution de systèmes, décompositions, calcul de normes.
  CONTEXTE     : Machine learning, optimisation, traitement du signal, statistiques.

 PRODUITS MATRICIELS :
   np.dot(a, b)                                  Produit scalaire / matriciel
   a @ b                                         Opérateur de produit matriciel
   np.matmul(a, b)                               Produit matriciel (pas de scalaire)
   np.inner(a, b)                                Produit intérieur
   np.outer(a, b)                                Produit extérieur
   np.tensordot(a, b, axes=1)                    Produit tensoriel


                                                                                         bible_numpy — page 11/17

   np.tensordot(a, b, axes=([1],[0]))            Axes spécifiés
   np.einsum("ij,jk->ik", a, b)                 Produit matriciel via einsum
   np.cross(a, b)                                Produit vectoriel

 DÉCOMPOSITIONS :
   np.linalg.eig(A)                              Valeurs et vecteurs propres
   np.linalg.eig(A)                              → (valeurs, vecteurs)
   np.linalg.eigh(A)                             Matrices hermitiennes / symétriques
   np.linalg.eigvals(A)                          Valeurs propres seulement
   np.linalg.eigvalsh(A)                         Valeurs propres (symétrique)
   np.linalg.svd(A)                              Décomposition SVD
   np.linalg.svd(A)                              → (U, S, Vt)
   np.linalg.svd(A, full_matrices=False)         SVD compacte (économique)
   np.linalg.svd(A, compute_uv=False)            Valeurs singulières seulement
   np.linalg.qr(A)                               Décomposition QR → (Q, R)
   np.linalg.qr(A, mode="complete")              QR complète
   np.linalg.qr(A, mode="reduced")              QR réduite (défaut)
   np.linalg.cholesky(A)                         Décomposition de Cholesky → L
   np.linalg.lu_factor(A)                        Factorisation LU (via scipy)

 RÉSOLUTION DE SYSTÈMES :
   np.linalg.solve(A, b)                         Résout Ax = b
   np.linalg.lstsq(A, b)                         Moindres carrés Ax ≈ b
   np.linalg.lstsq(A, b, rcond=None)             Avec seuil de coupure
   np.linalg.lstsq(A, b)                         → (x, résidus, rang, valeurs_s)
   np.linalg.inv(A)                              Matrice inverse
   np.linalg.pinv(A)                             Pseudo-inverse (Moore-Penrose)
   np.linalg.pinv(A, rcond=1e-15)               Avec seuil de coupure

 NORMES ET PROPRIÉTÉS :
   np.linalg.norm(v)                             Norme L2 d'un vecteur
   np.linalg.norm(v, ord=1)                      Norme L1
   np.linalg.norm(v, ord=np.inf)                Norme L∞
   np.linalg.norm(A)                             Norme de Frobenius d'une matrice
   np.linalg.norm(A, ord=2)                      Norme spectrale (max valeur sing.)
   np.linalg.norm(A, ord="fro")                  Norme de Frobenius explicite
   np.linalg.norm(A, axis=0)                     Norme de chaque colonne
   np.linalg.norm(A, axis=1)                     Norme de chaque ligne
   np.linalg.det(A)                              Déterminant
   np.linalg.slogdet(A)                          Signe et log du déterminant
   np.linalg.matrix_rank(A)                      Rang de la matrice
   np.linalg.matrix_rank(A, tol=1e-10)          Avec tolérance
   np.linalg.cond(A)                             Nombre de conditionnement
   np.linalg.cond(A, p=2)                        Norm L2
   np.linalg.trace(A)                            Trace (identique à np.trace)
   np.linalg.matrix_power(A, n)                  Puissance matricielle A^n
   np.linalg.multi_dot([A, B, C, D])             Produit multiple optimisé

 EXEMPLES     :
   # Régression linéaire (moindres carrés)
   coeffs, _, _, _ = np.linalg.lstsq(X_aug, y, rcond=None)
   # PCA manuelle
   U, S, Vt = np.linalg.svd(X - X.mean(axis=0), full_matrices=False)
   composantes = Vt[:k]
   # Résolution système linéaire
   x = np.linalg.solve(A, b)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Nombres aléatoires — np.random / default_rng
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Génère des nombres et tableaux aléatoires
  POURQUOI     : Simulations, initialisation de modèles, bootstrap, tests.
  CONTEXTE     : Machine learning, statistiques, simulations Monte-Carlo.

 ── API MODERNE (RECOMMANDÉE depuis NumPy 1.17) ───────────────────────────────────
   rng = np.random.default_rng()                Générateur par défaut
   rng = np.random.default_rng(seed=42)         Avec graine reproductible
   rng = np.random.default_rng(seed=None)       Graine aléatoire (défaut)
   # Distributions uniformes
   rng.random()                                 Flottant uniforme [0, 1)
   rng.random(size=100)                         100 flottants [0, 1)
   rng.random(size=(3, 4))                      Matrice 3×4
   rng.integers(0, 10)                          Entier uniforme [0, 10)
   rng.integers(0, 10, size=100)                100 entiers
   rng.integers(0, 10, size=(3,4))              Matrice d'entiers


                                                                                         bible_numpy — page 12/17

   rng.integers(0, 10, endpoint=True)           [0, 10] inclus
   rng.uniform(low=0, high=1)                   Uniforme [0, 1)
   rng.uniform(low=-1, high=1, size=(100,))     Vecteur uniforme [-1, 1)
   # Distributions gaussiennes
   rng.normal()                                 N(0, 1)
   rng.normal(loc=0, scale=1, size=100)         N(μ, σ) avec 100 échantillons
   rng.normal(loc=5, scale=2, size=(3,4))       Matrice 3×4
   rng.standard_normal(size=100)                N(0, 1) standard
   rng.multivariate_normal(mean, cov, size=100) Distribution multivariée
   # Autres distributions
   rng.exponential(scale=1, size=100)           Distribution exponentielle
   rng.poisson(lam=5, size=100)                 Distribution de Poisson
   rng.binomial(n=10, p=0.5, size=100)          Distribution binomiale
   rng.multinomial(n=10, pvals=[.2,.3,.5])      Distribution multinomiale
   rng.geometric(p=0.5, size=100)               Distribution géométrique
   rng.hypergeometric(ngood=10, nbad=5, nsample=8) Distribution hypergéométrique
   rng.beta(a=2, b=5, size=100)                 Distribution beta
   rng.gamma(shape=2, scale=1, size=100)        Distribution gamma
   rng.chi_square(df=5, size=100)               Distribution chi-deux
   rng.f(dfnum=5, dfden=2, size=100)            Distribution F
   rng.lognormal(mean=0, sigma=1, size=100)     Distribution log-normale
   rng.logistic(loc=0, scale=1, size=100)       Distribution logistique
   rng.laplace(loc=0, scale=1, size=100)        Distribution de Laplace
   rng.rayleigh(scale=1, size=100)              Distribution de Rayleigh
   rng.vonmises(mu=0, kappa=1, size=100)        Distribution de Von Mises
   rng.wald(mean=1, scale=1, size=100)          Distribution de Wald
   rng.weibull(a=1.5, size=100)                 Distribution de Weibull
   rng.dirichlet(alpha=[1,2,3], size=100)       Distribution de Dirichlet
   rng.standard_cauchy(size=100)               Distribution de Cauchy
   rng.standard_t(df=5, size=100)              Distribution de Student
   # Permutations et tirages
   rng.shuffle(arr)                             Mélange in-place
   rng.permutation(arr)                         Retourne une permutation (copie)
   rng.permutation(10)                          Permutation de np.arange(10)
   rng.choice(arr, size=10)                     Tirage avec remise
   rng.choice(arr, size=10, replace=False)      Tirage sans remise
   rng.choice(arr, size=10, p=proba)            Tirage pondéré
   rng.choice(5, size=10)                       Tirage depuis range(5)
   rng.bytes(10)                                10 bytes aléatoires

 ── ANCIENNE API (np.random.*) ────────────────────────────────────────────────────
   np.random.seed(42)                           Graine globale
   np.random.rand(3, 4)                         Uniforme [0, 1), shape (3,4)
   np.random.randn(3, 4)                        Normal standard N(0,1), shape (3,4)
   np.random.randint(0, 10, size=100)           Entiers [0, 10)
   np.random.random(size=100)                   Uniforme [0, 1)
   np.random.normal(0, 1, size=100)             Normal
   np.random.uniform(0, 1, size=100)            Uniforme [0, 1)
   np.random.choice(arr, size=10)               Tirage
   np.random.shuffle(arr)                       Mélange in-place
   np.random.permutation(arr)                   Permutation (copie)

 EXEMPLES      :
   rng = np.random.default_rng(seed=42)
   # Monte-Carlo π
   x, y = rng.random(1_000_000), rng.random(1_000_000)
   pi_approx = 4 * np.mean(x**2 + y**2 < 1)
   # Initialisation Xavier
   W = rng.normal(0, np.sqrt(2/n_in), size=(n_in, n_out))
   # Bootstrap
   indices = rng.integers(0, len(X), size=(B, len(X)))
   bootstrap_means = X[indices].mean(axis=1)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Transformées de Fourier — np.fft
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Transformées de Fourier discrètes
  POURQUOI     : Analyse fréquentielle de signaux, filtrage, convolution rapide.
  CONTEXTE     : Traitement du signal, audio, images, séries temporelles.

 FONCTIONS PRINCIPALES :
   np.fft.fft(arr)                              DFT 1D complexe
   np.fft.fft(arr, n=512)                       Avec zero-padding à n points
   np.fft.fft(arr, axis=0)                      Sur l'axe 0
   np.fft.ifft(spectre)                         DFT inverse 1D


                                                                                         bible_numpy — page 13/17

   np.fft.rfft(arr)                              DFT réelle 1D (spectre positif)
   np.fft.irfft(spectre)                         DFT réelle inverse
   np.fft.irfft(spectre, n=len(arr))             Avec taille de sortie explicite
   np.fft.fft2(image)                            DFT 2D
   np.fft.ifft2(spectre)                         DFT 2D inverse
   np.fft.rfft2(image)                           DFT 2D réelle
   np.fft.irfft2(spectre)                        DFT 2D réelle inverse
   np.fft.fftn(arr)                              DFT N-dimensionnelle
   np.fft.ifftn(spectre)                         DFT N-D inverse
   np.fft.rfftn(arr)                             DFT N-D réelle
   np.fft.irfftn(spectre)                        DFT N-D réelle inverse
   np.fft.fftshift(spectre)                      Déplace la fréquence 0 au centre
   np.fft.ifftshift(spectre)                     Inverse du fftshift
   np.fft.fftfreq(n, d=1)                        Fréquences associées (axe fft)
   np.fft.fftfreq(n, d=1/Fs)                    Fréquences en Hz (Fs = fréq. d'ech.)
   np.fft.rfftfreq(n, d=1)                       Fréquences pour rfft
 EXEMPLES     :
   Fs = 1000                                     # Fréquence d'échantillonnage
   spectre = np.fft.rfft(signal)
   freqs = np.fft.rfftfreq(len(signal), d=1/Fs)
   amplitude = np.abs(spectre)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Gestion des NaN et valeurs spéciales
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Détection et traitement des valeurs manquantes et spéciales
  POURQUOI     : Les données réelles contiennent souvent des NaN ou des infinis.
  CONTEXTE     : Nettoyage de données, calculs robustes.

 DÉTECTION :
   np.isnan(arr)                                 Masque des NaN
   np.isinf(arr)                                 Masque des ±infinis
   np.isposinf(arr)                              Masque des +infinis
   np.isneginf(arr)                              Masque des -infinis
   np.isfinite(arr)                              Masque des valeurs finies
   np.isnan(arr).any()                           Vrai si au moins un NaN
   np.isnan(arr).sum()                           Nombre de NaN
   np.count_nonzero(np.isnan(arr))               Identique
   np.isnan(arr).mean()                          Proportion de NaN

 TRAITEMENT :
   arr[np.isnan(arr)] = 0                       Remplace NaN par 0
   arr[np.isnan(arr)] = np.nanmean(arr)         Remplace par la moyenne
   np.nan_to_num(arr)                           NaN→0, +inf→max, -inf→min
   np.nan_to_num(arr, nan=0, posinf=999, neginf=-999) Valeurs custom
   np.where(np.isnan(arr), 0, arr)              Remplacement conditionnel
   arr_propre = arr[~np.isnan(arr)]             Supprime les NaN

 FONCTIONS NAN-SAFE :
   np.nansum, np.nanmean, np.nanmedian           (voir section statistiques)
   np.nanstd, np.nanvar                          (voir section statistiques)
   np.nanmin, np.nanmax                          (voir section statistiques)
   np.nanquantile, np.nanpercentile              (voir section statistiques)
   np.nanargmin, np.nanargmax                    (voir section statistiques)
   np.nancumsum, np.nancumprod                   (voir section mathématiques)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Sauvegarde et chargement
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Sauvegarde et charge des tableaux numpy dans des fichiers
  POURQUOI     : Persister des données, partager des résultats, caching.
  CONTEXTE     : Pipelines ML, expériences scientifiques, échange de données.

 FORMATS BINAIRES NUMPY :
   np.save("fichier.npy", arr)                   Sauvegarde un tableau en .npy
   arr = np.load("fichier.npy")                  Charge un fichier .npy
   np.savez("fichier.npz", a=arr1, b=arr2)       Sauvegarde plusieurs tableaux
   np.savez("fichier.npz", arr1, arr2)           Sans noms (arr_0, arr_1...)
   np.savez_compressed("fichier.npz", a=arr1)    Compressé (zlib)
   data = np.load("fichier.npz")                Charge un .npz → NpzFile
   data["a"]                                     Accède au tableau "a"
   data.files                                    Liste des tableaux dans le .npz
   data.close()                                  Ferme le fichier

 FORMATS TEXTE :


                                                                                         bible_numpy — page 14/17

   np.savetxt("data.txt", arr)                 Sauvegarde en texte
   np.savetxt("data.csv", arr, delimiter=",")  En CSV
   np.savetxt("data.txt", arr, fmt="%.4f")     Format numérique
   np.savetxt("data.txt", arr, fmt="%d")       En entiers
   np.savetxt("data.txt", arr, header="a b c") En-tête
   np.savetxt("data.txt", arr, comments="# ") Préfixe des commentaires
   arr = np.loadtxt("data.txt")                Charge en texte
   arr = np.loadtxt("data.csv", delimiter=",") Depuis CSV
   arr = np.loadtxt("data.txt", skiprows=1)    Saute la première ligne
   arr = np.loadtxt("data.txt", usecols=(0,2)) Colonnes spécifiques
   arr = np.loadtxt("data.txt", dtype=int)     En entiers
   # Fichiers binaires bruts
   arr.tofile("data.bin")                      Sauvegarde binaire brute
   arr = np.fromfile("data.bin", dtype=float)  Charge binaire brut

 EXEMPLES     :
   # Sauvegarder un dataset
   np.savez_compressed("dataset.npz", X=X_train, y=y_train)
   data = np.load("dataset.npz")
   X, y = data["X"], data["y"]

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Tableaux masqués — numpy.ma
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Tableaux avec masque pour ignorer certaines valeurs
  POURQUOI     : Traiter des données incomplètes sans modifier les valeurs.
  CONTEXTE     : Données manquantes, valeurs aberrantes, mesures invalides.

 CRÉATION :
   ma.array([1,2,3,4], mask=[0,1,0,0])          Masque manuel (1=masqué)
   ma.masked_array(arr, mask=arr<0)              Masque conditionnel
   ma.masked_where(arr < 0, arr)                 Masque où condition vraie
   ma.masked_where(np.isnan(arr), arr)           Masque les NaN
   ma.masked_greater(arr, 100)                   Masque les valeurs > 100
   ma.masked_less(arr, 0)                        Masque les valeurs < 0
   ma.masked_equal(arr, -9999)                   Masque les sentinelles
   ma.masked_outside(arr, 0, 100)               Masque hors intervalle
   ma.masked_inside(arr, 0, 100)                Masque dans l'intervalle
   ma.masked_invalid(arr)                        Masque NaN et infinis
   ma.filled(arr_masqué, fill_value=0)          Remplace masqués par fill_value

 OPÉRATIONS :
   arr_ma.mask                                   Masque booléen
   arr_ma.data                                   Données brutes (sans masque)
   arr_ma.fill_value                             Valeur de remplissage
   arr_ma.compressed()                           Données non-masquées (1D)
   arr_ma.count()                                Nombre de valeurs non-masquées
   ma.mean(arr_ma)                               Moyenne (ignore les masqués)
   ma.sum(arr_ma)                                Somme (ignore les masqués)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Polynômes — numpy.polynomial
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Manipulation et ajustement de polynômes
  POURQUOI     : Interpolation, régression polynomiale, analyse de signaux.
  CONTEXTE     : Modélisation, lissage, calibration.

 ANCIENNE API :
   np.polyfit(x, y, deg=3)                       Ajustement polynomiale degré 3
   np.polyval(coeffs, x)                         Évalue un polynôme
   np.poly1d(coeffs)                             Objet polynôme
   p = np.poly1d(coeffs)
   p(x)                                          Évalue p en x
   p.roots                                       Racines du polynôme
   p.deriv()                                     Dérivée
   p.integ()                                     Intégrale
   np.roots(coeffs)                              Racines du polynôme
   np.polyder(coeffs)                            Dérivée des coefficients
   np.polyint(coeffs)                            Intégrale des coefficients
   np.polymul(p1, p2)                            Produit de deux polynômes
   np.polyadd(p1, p2)                            Somme de deux polynômes
   np.polysub(p1, p2)                            Différence de deux polynômes
   np.polydiv(p1, p2)                            Division de deux polynômes

 NOUVELLE API (polynomial.polynomial) :


                                                                                         bible_numpy — page 15/17

   from numpy.polynomial import polynomial as P
   P.polyfit(x, y, deg=3)                       Ajustement
   P.polyval(x, coeffs)                         Évaluation
   # Polynômes de Legendre, Chebyshev, etc.
   from numpy.polynomial import Chebyshev, Legendre, Hermite, Laguerre

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [np] Tests et assertions — numpy.testing
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Fonctions de tests unitaires pour tableaux numpy
  POURQUOI     : Vérifier la correction des calculs numériques.
  CONTEXTE     : Tests unitaires, validation de refactoring.

 FONCTIONS PRINCIPALES :
   np.testing.assert_array_equal(a, b)          Égalité exacte élément par élément
   np.testing.assert_array_almost_equal(a, b)   Égalité approchée (6 décimales)
   np.testing.assert_array_almost_equal(a, b, decimal=4) N décimales
   np.testing.assert_allclose(a, b)             Égalité avec tolérance relative
   np.testing.assert_allclose(a, b, rtol=1e-5, atol=1e-8)
   np.testing.assert_array_less(a, b)           a < b élément par élément
   np.testing.assert_equal(a, b)                Égalité scalaire ou tableau
   np.testing.assert_raises(Exception, func)    Vérification d'exception
   np.testing.assert_warns(Warning, func)       Vérification d'avertissement
   np.testing.assert_string_equal(a, b)         Égalité de chaînes

========================================================================================
  RÉCAPITULATIF DES FONCTIONS CLÉS PAR USAGE
========================================================================================

 USAGE                            FONCTIONS PRINCIPALES
 ─────────────────────────────────────────────────────────────────────────────────
 Créer un tableau                 np.array, np.zeros, np.ones, np.arange, np.linspace
 Forme / dimension                arr.shape, arr.ndim, arr.size, arr.dtype
 Redimensionner                   arr.reshape, arr.ravel, arr.flatten, np.squeeze
 Ajouter une dimension            arr[np.newaxis], np.expand_dims
 Transposer                       arr.T, np.transpose, np.swapaxes, np.moveaxis
 Concaténer                       np.concatenate, np.vstack, np.hstack, np.stack
 Diviser                          np.split, np.array_split, np.vsplit, np.hsplit
 Trier                            np.sort, np.argsort, np.lexsort
 Indexation avancée               arr[mask], arr[[i,j]], np.where, np.nonzero
 Statistiques                     np.mean, np.std, np.sum, np.min, np.max, np.median
 NaN-safe                         np.nanmean, np.nanstd, np.nansum, np.isnan
 Algèbre linéaire                 np.dot, @, np.linalg.solve, np.linalg.svd
 Nombres aléatoires               default_rng, rng.normal, rng.integers, rng.choice
 Maths élém.                      np.sin, np.exp, np.log, np.sqrt, np.abs, np.clip
 Arrondi                          np.round, np.floor, np.ceil, np.trunc
 Comparaison                      np.allclose, np.isclose, np.array_equal
 Valeurs uniques                  np.unique, np.isin, np.intersect1d
 Fourier                          np.fft.rfft, np.fft.rfftfreq, np.fft.fftshift
 Sauvegarde                       np.save, np.load, np.savez, np.savetxt, np.loadtxt
 Broadcasting                     np.broadcast_to, np.einsum, np.outer
 Polynômes                        np.polyfit, np.polyval, np.poly1d

 ── DTYPE QUICKREF ────────────────────────────────────────────────────────────────
 TYPE          BITS    PLAGE / PRÉCISION                USAGE TYPIQUE
 int8           8      -128 à 127                       Images (si signé)
 uint8          8      0 à 255                          Images, pixels
 int16         16      -32 768 à 32 767                 Audio
 int32         32      ±2.1 milliards                   Entiers généraux
 int64         64      ±9.2 × 10¹⁸                     Grands entiers (défaut)
 float16       16      ~3 décimales                     Deep learning (GPU)
 float32       32      ~7 décimales                     ML, GPU
 float64       64      ~15 décimales (défaut)           Calcul scientifique
 complex64     64      2 × float32                      Signal
 complex128   128      2 × float64 (défaut)             Calcul complexe
 bool_          8      True / False                     Masques

 ── NOTATION DES AXES ─────────────────────────────────────────────────────────────
 Pour un tableau 2D (matrice) :
   axis=0 → opération par colonne (dans le sens des lignes, ↓)
   axis=1 → opération par ligne     (dans le sens des colonnes, →)
 Pour un tableau 3D (batch d'images) (N, H, W) :
   axis=0 → dans le sens des échantillons (N)
   axis=1 → dans le sens des hauteurs (H)
   axis=2 → dans le sens des largeurs (W)


                                                                                           bible_numpy — page 16/17

   axis=-1 →   dernier axe (W ici)

========================================================================================




                                                                                           bible_numpy — page 17/17
```
