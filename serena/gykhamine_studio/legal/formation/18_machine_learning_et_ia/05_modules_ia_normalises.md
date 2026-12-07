```text
================================================================================
                     DOCUMENTATION — IA MODULES NORMALISÉS
================================================================================

Version : 1.0
Standard de référence : CNN 2D
Format modèle : .gy (pickle Python)

================================================================================
STRUCTURE DES DOSSIERS
================================================================================

IA_new/
├── calcul/
│   ├── cnn/
│   │   ├── train/   cnn2d_train.py   cnnnd_train.py
│   │   └── infer/   cnn2d_infer.py   cnnnd_infer.py
│   ├── rnn/
│   │   ├── train/   rnn_train.py
│   │   └── infer/   rnn_infer.py
│   └── trans/
│       ├── train/   trans_train.py
│       └── infer/   trans_infer.py
├── communication/
│   ├── vision/
│   │   ├── train/   vision_train.py
│   │   └── infer/   vision_infer.py
│   └── voice/
│       ├── train/   voice_train.py
│       └── infer/   voice_infer.py
└── generer/
    ├── gan/
    │   ├── train/   gan_train.py
    │   └── infer/   gan_infer.py
    ├── ldm/
    │   ├── train/   ldm_train.py
    │   └── infer/   ldm_infer.py
    └── slm/
        ├── train/   slm_train.py
        └── infer/   slm_infer.py

================================================================================
CONVENTIONS COMMUNES (toutes les normes appliquées partout)
================================================================================

FONCTIONS NORMALISÉES — même nom dans tous les modules :

  load_dataset(path)        Charge le dataset depuis le fichier/dossier
  train(X, y, ...)          Entraîne le modèle, retourne le modèle entraîné
  save_model(model, path)   Sauvegarde le modèle en .gy
  load_model(path)          Charge un modèle .gy
  predict(input, model)     Inférence sur un exemple
  run_interactive(model)    Boucle interactive en terminal

FORMATS DE DATASET ACCEPTÉS (tous les scripts) :

  .npz    NumPy archive  — clés 'X' (données) et 'y' (labels)
  .npy    NumPy dict     — dict avec clés 'X' et 'y'
  .csv    Tableau texte  — colonne 0 = label, colonnes suivantes = données
  dossier Structure par classe (vision, voice) ou fichiers bruts (ldm, gan)

FORMAT MODÈLE :

  Tous les modèles sont sauvegardés en .gy (pickle Python standard).
  Chaque .gy contient les poids, les hyperparamètres, et les métadonnées
  nécessaires à l'inférence sans reconfiguration manuelle.

================================================================================
MODULES — DÉTAIL PAR MODULE
================================================================================

────────────────────────────────────────────────────────────────────────────────
1. CNN 2D   (standard de référence)
   calcul/cnn/train/cnn2d_train.py
   calcul/cnn/infer/cnn2d_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  Réseau convolutif 2D pour la classification d'images binaires.
  Convolution 2D manuelle + ReLU + couche fully-connected.

ENTRAÎNEMENT
  python cnn2d_train.py <dataset_path>

  Dataset attendu :
    .npz  — clés 'X' (N, H, W) float, 'y' (N,) int {0, 1}
    .npy  — dict avec 'X' et 'y'
    .csv  — col 0 = label, cols suivantes = pixels aplatis (H*W)

  Modèle sauvegardé : cnn2d.gy
  Contenu .gy : kernel, bias, w_fc, b_fc, input_shape,
                kernel_shape, conv_shape, accuracy

INFÉRENCE
  python cnn2d_infer.py [model_path]

  Mode interactif : saisir les valeurs pixel (0/1) séparées par des espaces.
  Commandes : 'q' pour quitter, 'ex' pour afficher un exemple.
  Sortie : probabilité, classe (STRUCTURÉ / ALÉATOIRE), confiance, stats.

HYPERPARAMÈTRES PAR DÉFAUT
  kernel_shape = (3, 3)
  lr           = 0.01
  epochs       = 1000

────────────────────────────────────────────────────────────────────────────────
2. CNN ND
   calcul/cnn/train/cnnnd_train.py
   calcul/cnn/infer/cnnnd_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  Extension du CNN 2D à N dimensions (2D, 3D, 4D, etc.).
  Convolution ND générique via itertools.product.

ENTRAÎNEMENT
  python cnnnd_train.py <dataset_path> [dimensions]

  Dataset attendu :
    .npz  — clés 'X' (N, *vol_shape) float, 'y' (N,) int
    .npy  — dict avec 'X' et 'y'
    .csv  — col 0 = label, reste = voxels aplatis (forme déduite automatiquement)

  La forme du volume (vol_shape) est lue depuis X.shape[1:].
  Le kernel est de taille min(2, dim) par défaut dans chaque dimension.
  Modèle sauvegardé : cnnnd.gy
  Contenu .gy : kernel, bias, w_fc, b_fc, vol_shape, kernel_shape,
                dimensions, conv_shape

INFÉRENCE
  python cnnnd_infer.py [model_path]

  Mode interactif : saisir les valeurs du volume (0/1).
  Sortie : probabilité, classe, activation moyenne, zones actives.

HYPERPARAMÈTRES PAR DÉFAUT
  kernel_shape = déduit de vol_shape (taille 2 par dim)
  lr           = 0.01
  epochs       = 1000

────────────────────────────────────────────────────────────────────────────────
3. RNN
   calcul/rnn/train/rnn_train.py
   calcul/rnn/infer/rnn_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  Réseau récurrent simple (Elman) pour la classification de séquences.
  Backpropagation through time (BPTT), activation tanh + sigmoid en sortie.

ENTRAÎNEMENT
  python rnn_train.py <dataset_path>

  Dataset attendu :
    .npz  — clés 'X' (N, T, F) float, 'y' (N,) int
    .npy  — dict avec 'X' et 'y'
    .csv  — col 0 = label, reste = T*F valeurs
            (T et F optionnellement en entête : "label,T,F")

  Modèle sauvegardé : rnn.gy
  Contenu .gy : W_xh, W_hh, b_h, W_hy, b_y,
                hidden_size, seq_len, input_size

INFÉRENCE
  python rnn_infer.py [model_path]

  Mode interactif : saisir T×F valeurs (0/1).
  Sortie : probabilité, classe (0 ou 1), confiance.

HYPERPARAMÈTRES PAR DÉFAUT
  hidden_size = 4
  lr          = 0.1
  epochs      = 1000

────────────────────────────────────────────────────────────────────────────────
4. TRANSFORMER
   calcul/trans/train/trans_train.py
   calcul/trans/infer/trans_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  Mini Transformer encodeur avec multi-head attention, layer norm, FFN.
  Classification binaire de séquences de tokens entiers.

ENTRAÎNEMENT
  python trans_train.py <dataset_path>

  Dataset attendu :
    .npz  — clés 'X' (N, T) int, 'y' (N,) int, 'vocab_size' int (optionnel)
    .npy  — dict avec 'X', 'y', 'vocab_size' optionnel
    .csv  — col 0 = label, cols suivantes = token ids entiers

  vocab_size est déduit de X.max()+1 si absent.
  Modèle sauvegardé : trans.gy
  Contenu .gy : embedding, W_q, W_k, W_v, W_o, gamma/beta attn+ff,
                W_ff1/2, b_ff1/2, W_cls, b_cls, hyperparamètres

INFÉRENCE
  python trans_infer.py [model_path]

  Mode interactif : saisir T tokens entiers séparés par des espaces.
  Sortie : probabilité, classe, score d'attention maximum.

HYPERPARAMÈTRES PAR DÉFAUT
  embed_dim  = 8
  ff_dim     = 16
  num_heads  = 2
  lr         = 0.01
  epochs     = 2000

────────────────────────────────────────────────────────────────────────────────
5. VISION
   communication/vision/train/vision_train.py
   communication/vision/infer/vision_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  Classifieur d'images multi-classes. Extraction de features manuelles
  (moments statistiques, blocs 4×4, gradients) + réseau FC 2 couches.

ENTRAÎNEMENT
  python vision_train.py <dataset_path> [epochs]

  Dataset attendu :
    dossier/  — sous-dossiers = noms de classes, images dedans
                Formats image : .jpg .jpeg .png .bmp .tiff .tif .webp
                Dépendance : opencv-python ou Pillow
    .npz      — clés 'X' (N, H, W, C) float32, 'y' (N,) int
    .npy      — dict avec 'X', 'y', 'classes' optionnel
    .csv      — col 0 = label, reste = pixels aplatis (RGB ou gris)

  Modèle sauvegardé : vision.gy
  Contenu .gy : W1, b1, W2, b2, input_dim, hidden_dim, num_classes, classes

INFÉRENCE
  python vision_infer.py [model_path]
  python vision_infer.py vision.gy image.jpg    (fichier direct)

  Mode interactif : saisir le chemin d'un fichier image.
  Dépendance : opencv-python ou Pillow pour charger les images.
  Sortie : classe prédite, nom de classe, confiance.

FEATURE EXTRACTION (128 dims)
  - 4 statistiques globales (mean, std, min, max)
  - 32 statistiques de blocs 4×4 (mean, std par bloc)
  - 2 gradients (|dx| et |dy| moyens)

HYPERPARAMÈTRES PAR DÉFAUT
  hidden_dim  = 64
  epochs      = 100
  batch_size  = 8
  lr          = 0.01

────────────────────────────────────────────────────────────────────────────────
6. VOICE
   communication/voice/train/voice_train.py
   communication/voice/infer/voice_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  Classifieur audio multi-classes. Features pseudo-MFCC (40 mel-bins)
  + convolutions temporelles dilatées (TCN) + pooling global.

ENTRAÎNEMENT
  python voice_train.py <dataset_path> [epochs]

  Dataset attendu :
    dossier/  — sous-dossiers = classes, fichiers audio dedans
                Formats audio : .wav .mp3 .flac .ogg .aiff .aif
                .wav : chargé nativement (module wave)
                Autres : nécessite soundfile ou librosa
    .npz      — clés 'X' (N, T, F) float32, 'y' (N,) int
    .npy      — dict avec 'X', 'y', 'classes' optionnel
    .csv      — col 0 = label, reste = T*F features (T*N_MELS valeurs)

  Modèle sauvegardé : voice.gy
  Contenu .gy : Wf, bf, Wc, bc, conv_data (liste), classes,
                input_dim, seq_len, hidden_dim, num_classes

INFÉRENCE
  python voice_infer.py [model_path]
  python voice_infer.py voice.gy audio.wav    (fichier direct)

  Mode interactif : saisir le chemin d'un fichier audio.
  Sortie : classe prédite, nom de classe, confiance.

PARAMÈTRES AUDIO FIXES
  sample_rate   = 16000 Hz
  n_mels        = 40
  frame_size    = 25 ms
  hop_size      = 10 ms
  max_seq_len   = 100 frames

HYPERPARAMÈTRES PAR DÉFAUT
  hidden_dim    = 128
  num_conv_layers = 4  (dilations 1, 2, 4, 8)
  epochs        = 100
  batch_size    = 8
  lr            = 0.01

────────────────────────────────────────────────────────────────────────────────
7. GAN
   generer/gan/train/gan_train.py
   generer/gan/infer/gan_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  GAN générique fully-connected. Un seul script couvre tous les types de
  données : 1D, ND, RGB, 3D. Le générateur (G) et le discriminateur (D)
  sont des réseaux FC avec LeakyReLU.

ENTRAÎNEMENT
  python gan_train.py <dataset_path> [--dim auto|1|nd|rgb|3d]
                                     [--latent 16] [--hidden 64]
                                     [--epochs 2000]

  Dataset attendu :
    dossier/  — images pour --dim rgb (opencv ou Pillow requis)
    .npz      — clé 'X' (N, *data_shape) float
    .npy      — dict avec 'X' ou tableau brut
    .csv      — lignes = exemples aplatis (sans label)

  --dim auto  : déduit depuis X.shape (image si ndim=4 ou 3+canal RGB/1)
  --dim rgb   : images couleur H×W×3, redimensionnées à 32×32
  --dim 3d    : volumes 3D

  Modèle sauvegardé : gan.gy
  Contenu .gy : G_layers, D_layers, G_out_act, D_out_act,
                data_shape, latent_dim, X_min, X_max

INFÉRENCE
  python gan_infer.py [model_path] [--n N]

  Mode interactif : commande 'g N' pour générer N exemples.
  Mode batch     : --n N génère N exemples et affiche les stats.
  Sortie : score discriminateur, min/max/mean de chaque échantillon.

HYPERPARAMÈTRES PAR DÉFAUT
  latent_dim  = 16
  hidden_dim  = 64
  epochs      = 2000
  batch_size  = 32
  lr          = 0.001

────────────────────────────────────────────────────────────────────────────────
8. LDM (Latent Diffusion Model)
   generer/ldm/train/ldm_train.py
   generer/ldm/infer/ldm_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  Modèle de diffusion latente simplifié. Encodeur linéaire → espace latent,
  débruiteur itératif (schedule bêta linéaire), décodeur linéaire.
  Supporte images et audio dans le même script.

ENTRAÎNEMENT
  python ldm_train.py <dataset_path> [--mode auto|image|audio]
                                     [--latent 64] [--timesteps 500]
                                     [--epochs 200]

  Dataset attendu :
    dossier/  — images (.jpg/.png/etc.) ou audio (.wav/.mp3/etc.)
    .npz      — clé 'X' (N, *data_shape)
    .npy      — dict avec 'X' ou tableau brut
    .csv      — lignes = exemples aplatis

  --mode auto : détecte le type (image si ndim=4 ou 3+canal, sinon audio)
  --mode image : images, redimensionnées à 32×32
  --mode audio : clips audio de 1s à 16000 Hz

  Modèle sauvegardé : ldm_image.gy ou ldm_audio.gy
  Contenu .gy : W_enc, b_enc, W_denoise, b_denoise, W_dec, b_dec,
                alpha_hat, data_shape, latent_dim, timesteps

INFÉRENCE
  python ldm_infer.py [model_path] [--n N]

  Détection automatique du modèle si aucun chemin fourni
  (cherche ldm_image.gy, ldm_audio.gy, ldm.gy).
  Mode interactif : 'g N' pour générer N échantillons.
  Sortie : stats min/max/mean de chaque échantillon généré.

HYPERPARAMÈTRES PAR DÉFAUT
  latent_dim  = 64
  timesteps   = 500
  epochs      = 200
  batch_size  = 8
  lr          = 0.001
  beta        = linspace(1e-4, 0.02, timesteps)

────────────────────────────────────────────────────────────────────────────────
9. SLM (Small Language Model)
   generer/slm/train/slm_train.py
   generer/slm/infer/slm_infer.py
────────────────────────────────────────────────────────────────────────────────

DESCRIPTION
  Mini GPT (transformer décodeur, character-level). Un seul script couvre
  cinq modes : lm, chat, code, qa, instruct.
  Tokenisation caractère automatique depuis les fichiers texte.
  Génération avec température et top-k sampling.

ENTRAÎNEMENT
  python slm_train.py <dataset_path> [--mode lm|chat|code|qa|instruct]
                                     [--ctx 64]   [--embed 32]
                                     [--heads 2]  [--layers 2]
                                     [--epochs 10] [--lr 0.001]

  Dataset attendu selon le mode :

    mode lm / code :
      .txt  — corpus brut (tokenisation caractère automatique)
      .npz  — clés 'tokens' (N, T) int, 'vocab_size' int
      .npy  — dict avec 'tokens' et 'vocab_size'

    mode chat / qa / instruct :
      .json   — liste de {"prompt": "...", "response": "..."}
      .jsonl  — une entrée JSON par ligne
      .csv    — col 0 = prompt, col 1 = response

  Le prompt et la réponse sont concaténés avec "### Response:" comme
  séparateur (modes chat/instruct) ou "\n" (autres modes).

  Modèle sauvegardé : slm_<mode>.gy
  Contenu .gy : tok_emb, pos_emb, blocks (liste de couches), W_out,
                idx_to_char, char_to_idx, vocab_size, ctx_len,
                embed_dim, num_heads, ff_dim, num_layers, mode

INFÉRENCE
  python slm_infer.py [model_path]
  python slm_infer.py slm_chat.gy --prompt "Bonjour" --max 100

  Détection automatique du modèle si aucun chemin fourni.
  Mode interactif avec commandes inline :
    :t 0.7   — changer la température (défaut 0.8)
    :k 20    — changer le top-k (défaut 10)
    :n 200   — changer le nombre max de tokens générés (défaut 150)
    q        — quitter

  Pour les modèles entraînés sur tokens numériques (sans char_to_idx),
  saisir les tokens séparés par des espaces.

HYPERPARAMÈTRES PAR DÉFAUT
  ctx_len    = 64
  embed_dim  = 32
  num_heads  = 2
  ff_dim     = 64
  num_layers = 2
  epochs     = 10
  lr         = 0.001

================================================================================
DÉPENDANCES PYTHON
================================================================================

STANDARD (aucune installation requise) :
  numpy, pickle, os, sys, argparse, json, csv, wave, itertools

OPTIONNELLES selon l'usage :

  Vision (chargement images depuis dossier) :
    pip install opencv-python      # recommandé
    pip install Pillow             # alternative

  Voice (formats audio non-WAV) :
    pip install soundfile          # recommandé (.flac, .ogg, .mp3)
    pip install librosa            # alternative complète

  Note : les fichiers .wav sont chargés nativement sans dépendance.

================================================================================
UTILISATION RAPIDE — EXEMPLES
================================================================================

1. Entraîner un CNN 2D sur un fichier npz :
   python cnn2d_train.py dataset.npz

2. Inférence interactive CNN 2D :
   python cnn2d_infer.py cnn2d.gy

3. Entraîner un classifieur vision depuis un dossier d'images :
   python vision_train.py ./mes_images/

4. Classifier une image :
   python vision_infer.py vision.gy photo.jpg

5. Entraîner un classifieur audio depuis un dossier :
   python voice_train.py ./mes_audios/

6. Classifier un fichier audio :
   python voice_infer.py voice.gy enregistrement.wav

7. Entraîner un GAN sur des images :
   python gan_train.py ./images/ --dim rgb --latent 32 --epochs 5000

8. Générer 10 échantillons GAN :
   python gan_infer.py gan.gy --n 10

9. Entraîner un SLM sur un corpus texte :
   python slm_train.py corpus.txt --mode lm --epochs 20

10. Entraîner un SLM chat sur des paires JSON :
    python slm_train.py dialogues.json --mode chat

11. Générer du texte :
    python slm_infer.py slm_lm.gy --prompt "Il était une fois"

================================================================================
FORMAT .GY — STRUCTURE INTERNE
================================================================================

Tous les .gy sont des fichiers pickle Python contenant un dict.
Ils peuvent être lus directement :

    import pickle
    with open("modele.gy", "rb") as f:
        model = pickle.load(f)
    print(model.keys())

Clés communes à tous les modèles :
  - Les poids du réseau (matrices numpy)
  - Les hyperparamètres d'architecture
  - Les métadonnées de forme (input_shape, data_shape, etc.)

Clés spécifiques :
  - vision.gy / voice.gy : 'classes' (dict nom→id)
  - slm_*.gy             : 'idx_to_char', 'char_to_idx', 'mode'
  - gan.gy               : 'X_min', 'X_max' (pour dénormalisation)
  - ldm_*.gy             : 'alpha_hat' (schedule de diffusion)

================================================================================
FIN DE DOCUMENTATION
================================================================================
```
