```text
========================================================================================
  BIBLE TOKENS & TOKENIZERS — RÉFÉRENCE EXHAUSTIVE
  LÉGENDE : [tok] = concept token | [tiktoken] = tiktoken (OpenAI) | [hf] = HuggingFace
            [sp] = SentencePiece | [nltk] = NLTK | [spacy] = spaCy
            [enc] = encodage/décodage | [api] = usage en contexte API LLM
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tok]  Concepts fondamentaux — qu'est-ce qu'un token ?                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Comprendre ce qu'est un token, pourquoi ça compte, et comment
                 les différents modèles tokenisent le texte.
  POURQUOI     : Calculer les coûts d'API, gérer les fenêtres de contexte,
                 comprendre les anomalies de comportement des LLMs.

  ── DÉFINITION ────────────────────────────────────────────────────────────────────
    Un token est l'unité minimale de traitement d'un LLM.
    Ce n'est ni forcément un mot, ni une lettre : c'est un segment de texte
    appris statistiquement par l'algorithme de tokenisation (BPE, WordPiece…).

    "tokenization"   → ["token", "ization"]         2 tokens
    "hello"          → ["hello"]                     1 token
    "ChatGPT"        → ["Chat", "G", "PT"]           3 tokens (GPT-3)
    " the"           → [" the"]                      1 token (espace inclus)
    "\n\n"           → ["\n\n"]                      1 token
    "🐍"             → ["🐍"]                        1 à 3 tokens selon modèle

  ── RÈGLES APPROXIMATIVES (GPT-4 / Claude / LLaMA) ───────────────────────────────
    ~1 token  ≈ 4 caractères en anglais
    ~1 token  ≈ ¾ de mot anglais
    100 tokens ≈ 75 mots anglais
    ~1 token  ≈ 2–3 caractères en français (mots + morphologie)
    ~1 token  ≈ 1–2 caractères en chinois/japonais
    Code source : ~1 token ≈ 3–5 caractères (mots-clés souvent 1 token)
    JSON/YAML  : verbeux, ~1 token ≈ 3 caractères

  ── ALGORITHMES DE TOKENISATION ──────────────────────────────────────────────────
    BPE (Byte Pair Encoding)
        Fusionne itérativement les paires de bytes/caractères les plus fréquentes.
        Utilisé par : GPT-2, GPT-3, GPT-4, Claude, LLaMA, Mistral, Falcon.
        Déterministe, vocabulaire fixe (ex: 100k tokens pour GPT-4).

    WordPiece
        Variante de BPE maximisant la vraisemblance du corpus.
        Utilisé par : BERT, DistilBERT, ELECTRA.
        Les sous-mots sont préfixés par "##" (ex: "playing" → ["play","##ing"]).

    Unigram Language Model
        Sélectionne les sous-mots maximisant la probabilité du corpus.
        Utilisé par : XLNet, ALBERT, T5.

    SentencePiece
        BPE ou Unigram opérant sur le flux de bytes bruts (pas de pré-tokenisation).
        Utilisé par : T5, LLaMA, Mistral, mT5, PaLM.
        Traite l'espace comme un caractère spécial (▁ = début de mot).

    Byte-level BPE
        BPE opérant sur les bytes UTF-8 (256 bytes = vocabulaire de base).
        Tous les textes sont encodables sans token <UNK>.
        Utilisé par : GPT-2, GPT-4 (via tiktoken), RoBERTa.

  ── TOKENS SPÉCIAUX ───────────────────────────────────────────────────────────────
    <|endoftext|>     Fin de texte / séparateur de documents (GPT-2/GPT-4)
    <|im_start|>      Début de message (ChatML, GPT-4)
    <|im_end|>        Fin de message (ChatML, GPT-4)
    [BOS] / <s>       Beginning Of Sequence (LLaMA, Mistral)
    [EOS] / </s>      End Of Sequence
    [PAD]             Token de remplissage (padding)
    [UNK]             Token inconnu
    [CLS]             Classification token (BERT)
    [SEP]             Séparateur (BERT)
    [MASK]            Token masqué (BERT, entraînement)
    <|user|>          Début du tour utilisateur (Phi-3, ChatML)
    <|assistant|>     Début du tour assistant
    <|system|>        Début du prompt système

  ── FENÊTRE DE CONTEXTE (context window) ─────────────────────────────────────────
    GPT-3.5-turbo      16 385 tokens   (~12 000 mots)
    GPT-4              8 192 tokens    (version de base)
    GPT-4-turbo        128 000 tokens  (~96 000 mots)
    GPT-4o             128 000 tokens
    Claude 3 Haiku     200 000 tokens
    Claude 3.5 Sonnet  200 000 tokens
    Claude 3 Opus      200 000 tokens
    Gemini 1.5 Pro     1 000 000 tokens
    LLaMA 3 8B/70B     8 192 tokens (fine-tune : jusqu'à 128k)
    Mistral 7B         32 768 tokens
    Mixtral 8x7B       32 768 tokens
    Command R+         128 000 tokens


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tiktoken]  tiktoken — tokenizer OpenAI                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Bibliothèque officielle OpenAI pour compter et encoder les tokens.
  POURQUOI     : Calculer les coûts, gérer la fenêtre de contexte, préparer les inputs.
  CONTEXTE     : pip install tiktoken — utilisé pour GPT-2, GPT-3, GPT-4, GPT-4o.

  ── INSTALLATION ET IMPORT ────────────────────────────────────────────────────────
    # pip install tiktoken
    import tiktoken

  ── CHARGER UN ENCODAGE ───────────────────────────────────────────────────────────
    enc = tiktoken.get_encoding("cl100k_base")     GPT-4, GPT-3.5-turbo, text-embedding-ada-002
    enc = tiktoken.get_encoding("o200k_base")      GPT-4o, GPT-4o-mini (200k vocab)
    enc = tiktoken.get_encoding("p50k_base")       text-davinci-002, text-davinci-003
    enc = tiktoken.get_encoding("p50k_edit")       text-davinci-edit-001
    enc = tiktoken.get_encoding("r50k_base")       GPT-3 (davinci, curie, babbage, ada)
    enc = tiktoken.get_encoding("gpt2")            GPT-2

    # Encodage par nom de modèle (recommandé)
    enc = tiktoken.encoding_for_model("gpt-4")
    enc = tiktoken.encoding_for_model("gpt-4o")
    enc = tiktoken.encoding_for_model("gpt-4o-mini")
    enc = tiktoken.encoding_for_model("gpt-3.5-turbo")
    enc = tiktoken.encoding_for_model("text-embedding-ada-002")
    enc = tiktoken.encoding_for_model("text-embedding-3-small")
    enc = tiktoken.encoding_for_model("text-embedding-3-large")

  ── ENCODAGE (texte → tokens) ────────────────────────────────────────────────────
    enc.encode("Hello world!")                     → [9906, 1917, 0]     liste d'int
    enc.encode("Bonjour le monde")                 → liste d'int
    enc.encode("")                                 → []

    # allowed_special : tokens spéciaux autorisés dans l'input
    enc.encode("<|endoftext|>",
        allowed_special={"<|endoftext|>"})         → [100257]
    enc.encode("texte", allowed_special="all")     Autorise tous les tokens spéciaux
    enc.encode("texte",
        disallowed_special=())                     Désactive les erreurs sur spéciaux

    # Encodage par lots (batch)
    enc.encode_batch(["Hello", "World"])           → [[9906], [14957]]
    enc.encode_batch(["a", "b"], num_threads=8)    Avec parallélisme

    # Encodage ordinaire (sans tokens spéciaux)
    enc.encode_ordinary("Hello <|endoftext|>")     Tokens spéciaux traités comme texte

    # Encode + retourne les offsets de bytes
    ids, offsets = enc.encode_with_unstable(texte) Encodage partiel (streaming)

  ── DÉCODAGE (tokens → texte) ─────────────────────────────────────────────────────
    enc.decode([9906, 1917, 0])                    → "Hello world!"
    enc.decode([9906])                             → "Hello"
    enc.decode_bytes([9906, 1917, 0])              → b"Hello world!"  (bytes bruts)

    # Décodage par lots
    enc.decode_batch([[9906, 1917], [0]])           → ["Hello world", "!"]
    enc.decode_bytes_batch([[9906], [1917]])        → [b"Hello", b" world"]

    # Décodage partiel (pour les tokens incomplets en streaming)
    enc.decode_single_token_bytes(9906)            → b"Hello"

  ── INSPECTION DU VOCABULAIRE ─────────────────────────────────────────────────────
    enc.n_vocab                                    Taille du vocabulaire (ex: 100277)
    enc.name                                       Nom de l'encodage ("cl100k_base")
    enc.max_token_value                            Plus grand ID de token
    enc.special_tokens_set                         Ensemble des tokens spéciaux (str)
    enc.encode_single_token("Hello")               → 9906 (ID du token exact)
    enc.decode_single_token_bytes(9906)            → b"Hello"
    enc.token_byte_values()                        → liste de bytes pour chaque token
    enc.eot_token                                  ID du token de fin de texte

  ── COMPTER LES TOKENS ────────────────────────────────────────────────────────────
    def compter_tokens(texte: str, modele: str = "gpt-4") -> int:
        enc = tiktoken.encoding_for_model(modele)
        return len(enc.encode(texte))

    compter_tokens("Hello world!")                 → 3
    compter_tokens("Bonjour le monde !", "gpt-4")  → 5

  ── COMPTER LES TOKENS D'UNE CONVERSATION (API Chat) ────────────────────────────
    def compter_tokens_messages(messages, modele="gpt-4"):
        """Compte les tokens pour l'API chat/completions d'OpenAI."""
        enc = tiktoken.encoding_for_model(modele)
        # GPT-4 / GPT-3.5-turbo : overhead par message
        tokens_par_message = 3        # <|im_start|> + role + \n
        tokens_par_nom     = 1        # si "name" présent dans le message
        tokens_reponse     = 3        # <|im_start|>assistant<|im_sep|>
        total = tokens_reponse
        for msg in messages:
            total += tokens_par_message
            for k, v in msg.items():
                total += len(enc.encode(str(v)))
                if k == "name":
                    total += tokens_par_nom
        return total

    messages = [
        {"role": "system",    "content": "Tu es un assistant."},
        {"role": "user",      "content": "Explique les tokens."},
        {"role": "assistant", "content": "Un token est..."},
    ]
    compter_tokens_messages(messages)              → ~25

  ── TRONCATURE À N TOKENS ─────────────────────────────────────────────────────────
    def tronquer(texte: str, max_tokens: int, modele: str = "gpt-4") -> str:
        enc = tiktoken.encoding_for_model(modele)
        ids = enc.encode(texte)
        return enc.decode(ids[:max_tokens])

    tronquer("Un texte très long...", max_tokens=10)

  ── DÉCOUPAGE EN CHUNKS ───────────────────────────────────────────────────────────
    def chunker(texte: str, taille: int, chevauchement: int = 0,
                modele: str = "gpt-4"):
        enc = tiktoken.encoding_for_model(modele)
        ids = enc.encode(texte)
        pas = taille - chevauchement
        for i in range(0, len(ids), pas):
            yield enc.decode(ids[i:i + taille])

    for chunk in chunker(long_texte, taille=2000, chevauchement=200):
        # Chaque chunk fait au plus 2000 tokens avec 200 tokens de chevauchement
        traiter(chunk)

  ── ENCODAGES PAR MODÈLE (référence) ─────────────────────────────────────────────
    "gpt-4"                    → cl100k_base   (100 277 tokens)
    "gpt-4o"                   → o200k_base    (200 019 tokens)
    "gpt-4o-mini"              → o200k_base
    "gpt-3.5-turbo"            → cl100k_base
    "text-embedding-ada-002"   → cl100k_base
    "text-embedding-3-small"   → cl100k_base
    "text-embedding-3-large"   → cl100k_base
    "text-davinci-003"         → p50k_base     (50 281 tokens)
    "davinci"                  → r50k_base     (50 257 tokens)
    "gpt2"                     → gpt2          (50 257 tokens)

  EXEMPLES     :
    import tiktoken

    enc = tiktoken.encoding_for_model("gpt-4")
    texte = "La tokenisation est fascinante."
    ids   = enc.encode(texte)
    print(f"{len(ids)} tokens : {ids}")
    print(f"Tokens : {[enc.decode([i]) for i in ids]}")
    # 6 tokens : [4907, 6462, 367, 1826, 99064, 13]
    # ['La', ' token', 'isation', ' est', ' fascin', 'ante.']


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hf]  HuggingFace Tokenizers — AutoTokenizer et tokenizers rapides               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Tokenizers des modèles HuggingFace (BERT, GPT-2, LLaMA, T5…).
  POURQUOI     : Préparer les inputs pour l'inférence et le fine-tuning.
  CONTEXTE     : pip install transformers tokenizers

  ── INSTALLATION ET IMPORT ────────────────────────────────────────────────────────
    # pip install transformers tokenizers
    from transformers import AutoTokenizer, PreTrainedTokenizer
    from tokenizers import Tokenizer

  ── CHARGER UN TOKENIZER ──────────────────────────────────────────────────────────
    tok = AutoTokenizer.from_pretrained("bert-base-uncased")
    tok = AutoTokenizer.from_pretrained("gpt2")
    tok = AutoTokenizer.from_pretrained("meta-llama/Llama-3-8b-hf")
    tok = AutoTokenizer.from_pretrained("mistralai/Mistral-7B-v0.1")
    tok = AutoTokenizer.from_pretrained("google/flan-t5-base")
    tok = AutoTokenizer.from_pretrained("openai-community/gpt2-xl")
    tok = AutoTokenizer.from_pretrained("CamemBERT-base")             # Français BERT
    tok = AutoTokenizer.from_pretrained("camembert-base")             # Français
    tok = AutoTokenizer.from_pretrained("/chemin/local/modele")       # Depuis disque

    # Options de chargement
    tok = AutoTokenizer.from_pretrained("bert-base-uncased",
        use_fast=True)                             Tokenizer Rust (défaut si dispo)
    tok = AutoTokenizer.from_pretrained("bert-base-uncased",
        use_fast=False)                            Tokenizer Python pur
    tok = AutoTokenizer.from_pretrained("llama-3",
        token="hf_xxx")                            Avec token HuggingFace (modèles privés)
    tok = AutoTokenizer.from_pretrained("modele",
        trust_remote_code=True)                    Code custom autorisé

  ── ENCODAGE (texte → tenseurs) ──────────────────────────────────────────────────
    ids = tok.encode("Hello world")                → [101, 7592, 2088, 102] (liste d'int)
    ids = tok.encode("Hello", add_special_tokens=True)   Avec [CLS] et [SEP] (BERT)
    ids = tok.encode("Hello", add_special_tokens=False)  Sans tokens spéciaux

    # Encodage retournant un dict (pour l'inférence)
    out = tok("Hello world")
    out["input_ids"]                               Liste des IDs de tokens
    out["attention_mask"]                          1=token réel, 0=padding
    out["token_type_ids"]                          Segment A/B (BERT)

    # Troncature et padding
    out = tok("Texte très long...",
        max_length=512,
        truncation=True)                           Tronque si trop long
    out = tok("Texte",
        max_length=128,
        padding="max_length")                      Pad jusqu'à 128
    out = tok("Texte",
        padding=True,
        truncation=True,
        max_length=512)                            Les deux ensemble
    out = tok("Texte",
        return_tensors="pt")                       Tenseurs PyTorch
    out = tok("Texte",
        return_tensors="tf")                       Tenseurs TensorFlow
    out = tok("Texte",
        return_tensors="np")                       Arrays numpy

    # Batch d'exemples
    out = tok(["Phrase 1", "Phrase 2", "Phrase 3"],
        padding=True,
        truncation=True,
        max_length=256,
        return_tensors="pt")
    out["input_ids"]                               Tenseur (batch_size, seq_len)
    out["attention_mask"]                          Tenseur (batch_size, seq_len)

    # Paires de phrases (BERT : question/contexte, entailment…)
    out = tok("Question ?", "Le contexte qui contient la réponse.",
        max_length=512, truncation=True)
    out = tok(["Q1", "Q2"], ["Ctx1", "Ctx2"],
        padding=True, truncation=True)

  ── DÉCODAGE (tokens → texte) ────────────────────────────────────────────────────
    tok.decode([101, 7592, 2088, 102])             → "[CLS] hello world [SEP]"
    tok.decode([7592, 2088])                       → "hello world"
    tok.decode(ids, skip_special_tokens=True)      Sans tokens spéciaux
    tok.decode(ids, skip_special_tokens=False)     Avec tokens spéciaux
    tok.decode(ids, clean_up_tokenization_spaces=True)  Nettoie les espaces

    # Décodage batch
    tok.batch_decode([[101, 7592], [2088, 102]])   → ["[CLS] hello", "world [SEP]"]
    tok.batch_decode(out["input_ids"],
        skip_special_tokens=True)

  ── TOKENISATION SIMPLE ───────────────────────────────────────────────────────────
    tok.tokenize("Hello world")                    → ["hello", "world"]  (str)
    tok.tokenize("unaffable")                      → ["un", "##aff", "##able"] (BERT)
    tok.convert_tokens_to_ids(["hello", "world"])  → [7592, 2088]
    tok.convert_ids_to_tokens([7592, 2088])        → ["hello", "world"]
    tok.convert_tokens_to_string(["hello","world"]) → "hello world"

  ── PROPRIÉTÉS DU TOKENIZER ──────────────────────────────────────────────────────
    tok.vocab_size                                 Taille du vocabulaire de base
    len(tok)                                       Taille totale (base + tokens ajoutés)
    tok.model_max_length                           Longueur maximale supportée
    tok.all_special_tokens                         Liste des tokens spéciaux
    tok.all_special_ids                            IDs des tokens spéciaux
    tok.bos_token                                  Token de début de séquence
    tok.eos_token                                  Token de fin de séquence
    tok.unk_token                                  Token inconnu
    tok.sep_token                                  Token séparateur
    tok.pad_token                                  Token de padding
    tok.cls_token                                  Token de classification
    tok.mask_token                                 Token de masque
    tok.bos_token_id                               ID numérique du BOS
    tok.eos_token_id                               ID numérique du EOS
    tok.pad_token_id                               ID numérique du PAD
    tok.vocab                                      Dict {token: id}
    tok.get_vocab()                                Dict complet {token: id}
    tok.is_fast                                    True si tokenizer Rust

  ── AJOUTER DES TOKENS PERSONNALISÉS ─────────────────────────────────────────────
    nb = tok.add_tokens(["<mon_token>", "<autre>"])    Ajoute N tokens
    nb = tok.add_tokens(["<special>"],
        special_tokens=True)                           Ajoute comme token spécial
    nb = tok.add_special_tokens({
        "additional_special_tokens": ["<début>", "<fin>"]
    })                                                 Ajoute aux tokens spéciaux
    nb = tok.add_special_tokens({"pad_token": "[PAD]"}) Définit le token de padding
    # Après add_tokens, redimensionner le modèle :
    model.resize_token_embeddings(len(tok))

  ── SAUVEGARDER ET CHARGER ────────────────────────────────────────────────────────
    tok.save_pretrained("./mon_tokenizer")         Sauvegarde (tokenizer.json + config)
    tok = AutoTokenizer.from_pretrained("./mon_tokenizer")  Recharge

  ── TOKENIZER RAPIDE (tokenizers library) ────────────────────────────────────────
    from tokenizers import Tokenizer
    from tokenizers.models import BPE, WordPiece, Unigram
    from tokenizers.trainers import BpeTrainer, WordPieceTrainer
    from tokenizers.pre_tokenizers import Whitespace, ByteLevel
    from tokenizers.processors import TemplateProcessing
    from tokenizers.decoders import ByteLevel as ByteLevelDecoder
    from tokenizers.normalizers import NFD, Lowercase, StripAccents, Sequence

    # Créer un tokenizer BPE from scratch
    tokenizer = Tokenizer(BPE(unk_token="[UNK]"))
    tokenizer.normalizer = Sequence([NFD(), Lowercase(), StripAccents()])
    tokenizer.pre_tokenizer = Whitespace()

    trainer = BpeTrainer(
        vocab_size=30000,
        special_tokens=["[UNK]", "[CLS]", "[SEP]", "[PAD]", "[MASK]"],
        min_frequency=2,
        show_progress=True
    )
    tokenizer.train(files=["corpus.txt"], trainer=trainer)
    tokenizer.save("mon_tokenizer.json")

    # Charger un tokenizer sauvegardé
    tokenizer = Tokenizer.from_file("mon_tokenizer.json")
    tokenizer = Tokenizer.from_pretrained("bert-base-uncased")

    # Encoder avec le tokenizer bas niveau
    output = tokenizer.encode("Hello world")
    output.ids                                     → [101, 7592, 2088, 102]
    output.tokens                                  → ["[CLS]", "hello", "world", "[SEP]"]
    output.attention_mask                          → [1, 1, 1, 1]
    output.type_ids                                → [0, 0, 0, 0]
    output.offsets                                 → [(0,0),(0,5),(6,11),(0,0)]

    # Batch encode
    outputs = tokenizer.encode_batch(["Hello", "World"])

    # Activer le padding et la troncature
    tokenizer.enable_padding(pad_id=0, pad_token="[PAD]", length=128)
    tokenizer.enable_truncation(max_length=512)
    tokenizer.no_padding()
    tokenizer.no_truncation()

  EXEMPLES     :
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained("bert-base-uncased")
    texte = "HuggingFace tokenizers are fast!"
    tokens = tok.tokenize(texte)
    ids    = tok.encode(texte, add_special_tokens=True)
    print(tokens)   # ["hugging", "##face", "token", "##izers", "are", "fast", "!"]
    print(ids)      # [101, 17662, 12172, 19204, 17629, 2024, 3435, 999, 102]
    print(tok.decode(ids, skip_special_tokens=True))  # "huggingface tokenizers are fast!"


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  SentencePiece — tokenizer de bas niveau                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Bibliothèque de tokenisation indépendante de la langue, opérant
                 directement sur les bytes. Utilisée par LLaMA, T5, mT5, PaLM.
  POURQUOI     : Entraîner un tokenizer custom, inspecter les modèles LLaMA/T5.
  CONTEXTE     : pip install sentencepiece

  ── INSTALLATION ET IMPORT ────────────────────────────────────────────────────────
    # pip install sentencepiece
    import sentencepiece as spm

  ── ENTRAÎNER UN MODÈLE ───────────────────────────────────────────────────────────
    spm.SentencePieceTrainer.train(
        input="corpus.txt",                        Fichier texte (une phrase/ligne)
        model_prefix="mon_sp",                     Préfixe de sortie (mon_sp.model + mon_sp.vocab)
        vocab_size=32000,                          Taille du vocabulaire
        model_type="bpe",                          "bpe", "unigram", "char", "word"
        character_coverage=0.9995,                 Couverture des caractères (1.0 pour ASCII)
        pad_id=0,                                  ID du token PAD
        unk_id=1,                                  ID du token UNK
        bos_id=2,                                  ID du token BOS (<s>)
        eos_id=3,                                  ID du token EOS (</s>)
        pad_piece="[PAD]",                         Représentation textuelle du PAD
        unk_piece="[UNK]",
        bos_piece="<s>",
        eos_piece="</s>",
        user_defined_symbols=["<sep>","<cls>"],    Tokens spéciaux supplémentaires
        byte_fallback=True,                        Encode les bytes inconnus
        split_digits=True,                         Chaque chiffre = 1 token
        normalization_rule_name="nmt_nfkc",        Normalisation Unicode
        num_threads=16,                            Parallélisme
        input_sentence_size=10000000,              Nombre max de phrases à utiliser
        shuffle_input_sentence=True,               Mélange les phrases
        train_extremely_large_corpus=False,        Corpus > 1 Go
    )
    # Produit : mon_sp.model (binaire) et mon_sp.vocab (texte)

  ── CHARGER ET UTILISER ───────────────────────────────────────────────────────────
    sp = spm.SentencePieceProcessor()
    sp.load("mon_sp.model")                        Charge le modèle
    sp.load(model_file="mon_sp.model")             Alias

    sp = spm.SentencePieceProcessor(
        model_file="mon_sp.model")                 Constructeur direct

    # Depuis bytes (modèle en mémoire)
    with open("mon_sp.model", "rb") as f:
        model_bytes = f.read()
    sp.load_from_serialized_proto(model_bytes)

  ── ENCODAGE ──────────────────────────────────────────────────────────────────────
    sp.encode("Hello world")                       → [1, 7592, 2088, 2]  (ids avec BOS/EOS)
    sp.encode("Hello world", out_type=int)         → liste d'ints (IDs)
    sp.encode("Hello world", out_type=str)         → ["▁Hello", "▁world"]  (tokens string)
    sp.encode_as_ids("Hello world")                → liste d'ints
    sp.encode_as_pieces("Hello world")             → liste de strings
    sp.EncodeAsIds("Hello world")                  Alias (ancienne API)
    sp.EncodeAsPieces("Hello world")               Alias

    # Batch
    sp.encode(["Hello", "World"])                  → [[ids...], [ids...]]
    sp.encode(["Hello", "World"], out_type=str)    → [["▁Hello"], ["▁World"]]

    # Ajouter BOS/EOS
    sp.encode("Hello", add_bos=True, add_eos=True) → [2, ..., 3]
    sp.encode("Hello", add_bos=False, add_eos=False) → [...] sans BOS/EOS

  ── DÉCODAGE ──────────────────────────────────────────────────────────────────────
    sp.decode([7592, 2088])                        → "Hello world"
    sp.decode_ids([7592, 2088])                    Alias
    sp.decode_pieces(["▁Hello", "▁world"])         → "Hello world"
    sp.DecodeIds([7592, 2088])                     Alias (ancienne API)
    sp.DecodePieces(["▁Hello"])                    Alias

    # Batch
    sp.decode([[7592, 2088], [2024]])              → ["Hello world", "are"]

  ── PROPRIÉTÉS ────────────────────────────────────────────────────────────────────
    sp.vocab_size()                                Taille du vocabulaire
    sp.get_piece_size()                            Alias
    sp.piece_to_id("▁Hello")                       → ID du token
    sp.id_to_piece(7592)                           → "▁Hello"
    sp.unk_id()                                    ID du token UNK
    sp.bos_id()                                    ID du token BOS
    sp.eos_id()                                    ID du token EOS
    sp.pad_id()                                    ID du token PAD
    sp.is_unknown(id)                              True si token UNK
    sp.is_control(id)                              True si token de contrôle
    sp.is_byte(id)                                 True si token byte
    sp.is_unused(id)                               True si token non utilisé
    sp.get_score(id)                               Score log-prob du token (Unigram)
    sp.serialized_model_proto()                    Modèle sérialisé en bytes


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [nltk]  NLTK — tokenizers classiques NLP                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Tokenizers basés sur des règles linguistiques pour le NLP classique.
  POURQUOI     : Tokenisation par mot, phrase, regex sans deep learning.
  CONTEXTE     : pip install nltk — usage NLP traditionnel, prétraitement.

  ── INSTALLATION ET DONNÉES ──────────────────────────────────────────────────────
    # pip install nltk
    import nltk
    nltk.download("punkt")                         Tokenizer punkt (nécessaire)
    nltk.download("punkt_tab")                     Données punkt (NLTK >= 3.9)
    nltk.download("stopwords")                     Mots vides
    nltk.download("averaged_perceptron_tagger")    POS tagger

  ── TOKENISATION PAR MOT ─────────────────────────────────────────────────────────
    from nltk.tokenize import (
        word_tokenize, wordpunct_tokenize,
        TweetTokenizer, MWETokenizer,
        RegexpTokenizer, ToktokTokenizer,
        TreebankWordTokenizer, TreebankWordDetokenizer
    )

    word_tokenize("Hello, world! How are you?")
    # → ["Hello", ",", "world", "!", "How", "are", "you", "?"]
    word_tokenize("Bonjour, monde!", language="french")  Avec langue
    word_tokenize(texte, preserve_line=True)             Préserve les sauts de ligne

    wordpunct_tokenize("Hello, world!")            Sépare sur ponctuation
    # → ["Hello", ",", "world", "!"]

    # TweetTokenizer : adapté aux réseaux sociaux
    tw = TweetTokenizer()
    tw.tokenize("I love #Python @world :-)")
    # → ["I", "love", "#Python", "@world", ":-)"]
    tw = TweetTokenizer(strip_handles=True)        Supprime @mentions
    tw = TweetTokenizer(reduce_len=True)           "loooove" → "looove"
    tw = TweetTokenizer(preserve_case=False)       Met en minuscules

    # RegexpTokenizer : tokenisation par expression régulière
    from nltk.tokenize import RegexpTokenizer
    rt = RegexpTokenizer(r"\w+")                   Mots seulement
    rt.tokenize("Hello, world! Test.")             → ["Hello", "world", "Test"]
    rt = RegexpTokenizer(r"\w+|\$[\d\.]+|\S+")    Mots, prix ou non-espaces

    # Tokenizer Treebank (Penn Treebank)
    tb = TreebankWordTokenizer()
    tb.tokenize("Hello, world!")                   → ["Hello", ",", "world", "!"]
    # Detokenizer
    dt = TreebankWordDetokenizer()
    dt.detokenize(["Hello", ",", "world", "!"])    → "Hello, world!"

    # MWETokenizer : expressions multi-mots
    mwe = MWETokenizer([("New", "York"), ("San", "Francisco")])
    mwe.tokenize(["I", "live", "in", "New", "York"])
    # → ["I", "live", "in", "New_York"]

  ── TOKENISATION PAR PHRASE ──────────────────────────────────────────────────────
    from nltk.tokenize import sent_tokenize, PunktSentenceTokenizer

    sent_tokenize("Hello world. How are you? Fine!")
    # → ["Hello world.", "How are you?", "Fine!"]
    sent_tokenize(texte, language="french")        En français

    # PunktSentenceTokenizer : entraînable
    from nltk.tokenize.punkt import PunktSentenceTokenizer, PunktTrainer
    trainer = PunktTrainer()
    trainer.train(corpus_texte)
    tokenizer = PunktSentenceTokenizer(trainer.get_params())
    tokenizer.tokenize(texte)

  ── TOKENISATION PAR SPAN ─────────────────────────────────────────────────────────
    from nltk.tokenize import PunktTokenizer
    tok = PunktTokenizer(language="english")
    tok.span_tokenize(texte)                       → [(start, end), ...]
    tok.tokenize(texte)                            → liste de mots

  EXEMPLES     :
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize

    texte = "Dr. Smith went to Washington D.C. He met with the president."
    phrases = sent_tokenize(texte)
    # → ["Dr. Smith went to Washington D.C.", "He met with the president."]
    mots = word_tokenize(phrases[0])
    # → ["Dr.", "Smith", "went", "to", "Washington", "D.C", "."]


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [spacy]  spaCy — tokenizer linguistique intégré                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Tokenizer industriel avec pipeline NLP complet.
  POURQUOI     : Tokenisation linguistiquement correcte (contractions, élisions…),
                 intégrée avec POS, NER, dépendances.
  CONTEXTE     : pip install spacy + python -m spacy download fr_core_news_sm

  ── INSTALLATION ──────────────────────────────────────────────────────────────────
    # pip install spacy
    # python -m spacy download en_core_web_sm     Modèle anglais léger
    # python -m spacy download fr_core_news_sm    Modèle français léger
    # python -m spacy download en_core_web_trf    Modèle anglais transformer
    import spacy

  ── CHARGER UN MODÈLE ─────────────────────────────────────────────────────────────
    nlp = spacy.load("en_core_web_sm")             Anglais (petit)
    nlp = spacy.load("fr_core_news_sm")            Français (petit)
    nlp = spacy.load("en_core_web_lg")             Anglais (large, avec vecteurs)
    nlp = spacy.load("fr_core_news_lg")            Français (large)
    nlp = spacy.blank("fr")                        Tokenizer seulement, sans modèle ML

  ── TRAITEMENT D'UN TEXTE ─────────────────────────────────────────────────────────
    doc = nlp("Bonjour le monde ! C'est un test.")
    for token in doc:
        token.text                                 Texte du token
        token.lemma_                               Lemme
        token.pos_                                 POS tag (NOUN, VERB, ADJ…)
        token.tag_                                 POS tag détaillé
        token.dep_                                 Relation de dépendance
        token.shape_                               Forme (Xxxxx, dd…)
        token.is_alpha                             True si alphabétique
        token.is_stop                              True si mot vide
        token.is_punct                             True si ponctuation
        token.is_space                             True si espace
        token.is_digit                             True si numérique
        token.like_email                           True si ressemble à email
        token.like_url                             True si ressemble à URL
        token.like_num                             True si ressemble à nombre
        token.idx                                  Offset dans la chaîne originale
        token.i                                    Index dans le doc
        token.ent_type_                            Type d'entité nommée
        token.ent_iob_                             Tag IOB pour NER

  ── TOKENISATION SEULE ────────────────────────────────────────────────────────────
    # Sans pipeline ML (plus rapide)
    nlp = spacy.blank("fr")
    doc = nlp("Bonjour, monde !")
    [token.text for token in doc]                  → ["Bonjour", ",", "monde", "!"]

    # Désactiver les composants inutiles
    with nlp.select_pipes(disable=["ner", "parser"]):
        doc = nlp(texte)

  ── PERSONNALISATION DU TOKENIZER ─────────────────────────────────────────────────
    from spacy.tokenizer import Tokenizer
    from spacy.util import compile_infix_regex
    import re

    # Ajouter des règles de tokenisation
    nlp.tokenizer.add_special_case("don't", [
        {"ORTH": "do"}, {"ORTH": "n't"}
    ])
    nlp.tokenizer.add_special_case("U.S.A.", [{"ORTH": "U.S.A."}])

    # Modifier les préfixes/suffixes/infixes
    prefixes = list(nlp.Defaults.prefixes) + [r"\$"]
    prefix_regex = spacy.util.compile_prefix_regex(prefixes)
    nlp.tokenizer.prefix_search = prefix_regex.search

  ── PHRASES ET ENTITÉS ────────────────────────────────────────────────────────────
    [sent.text for sent in doc.sents]              Liste des phrases
    [ent.text for ent in doc.ents]                 Entités nommées
    [ent.label_ for ent in doc.ents]               Types (PER, LOC, ORG…)
    doc.noun_chunks                                Groupes nominaux

  ── BATCH PROCESSING ─────────────────────────────────────────────────────────────
    textes = ["Phrase 1.", "Phrase 2.", "Phrase 3."]
    docs = list(nlp.pipe(textes))                  Traitement par lot
    docs = list(nlp.pipe(textes, batch_size=64))   Avec taille de batch
    docs = list(nlp.pipe(textes,
        disable=["ner", "parser"]))                Composants désactivés

  EXEMPLES     :
    import spacy
    nlp = spacy.load("fr_core_news_sm")
    doc = nlp("Emmanuel Macron est le président de la France.")
    for ent in doc.ents:
        print(ent.text, ent.label_)
    # Emmanuel Macron PER | France LOC


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [api]  Tokens en contexte API — calcul de coûts et gestion du contexte            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gérer les tokens dans le contexte des APIs LLM (OpenAI, Anthropic…).
  POURQUOI     : Maîtriser les coûts, éviter les erreurs de dépassement de contexte.
  CONTEXTE     : Production, pipelines RAG, chatbots, extraction.

  ── COÛTS INDICATIFS (mars 2026) ─────────────────────────────────────────────────
    GPT-4o              $2.50 / 1M tokens input   |  $10.00 / 1M tokens output
    GPT-4o-mini         $0.15 / 1M tokens input   |  $0.60  / 1M tokens output
    GPT-4-turbo         $10   / 1M tokens input   |  $30    / 1M tokens output
    o1                  $15   / 1M tokens input   |  $60    / 1M tokens output
    o3-mini             $1.10 / 1M tokens input   |  $4.40  / 1M tokens output
    Claude 3.5 Sonnet   $3    / 1M tokens input   |  $15    / 1M tokens output
    Claude 3 Haiku      $0.25 / 1M tokens input   |  $1.25  / 1M tokens output
    text-embedding-3-small $0.02 / 1M tokens
    text-embedding-3-large $0.13 / 1M tokens

  ── CALCULER LE COÛT D'UNE REQUÊTE ──────────────────────────────────────────────
    import tiktoken

    def calculer_coût(
        messages: list,
        modele: str = "gpt-4o",
        coût_input_par_million: float = 2.50,
        coût_output_par_million: float = 10.00,
        tokens_output_estimés: int = 500
    ) -> dict:
        enc = tiktoken.encoding_for_model(modele)
        tokens_input = sum(
            len(enc.encode(msg["content"])) + 4    # overhead par message
            for msg in messages
        ) + 3                                      # overhead global
        coût_in  = tokens_input  * coût_input_par_million  / 1_000_000
        coût_out = tokens_output_estimés * coût_output_par_million / 1_000_000
        return {
            "tokens_input": tokens_input,
            "tokens_output_estimés": tokens_output_estimés,
            "coût_estimé_usd": round(coût_in + coût_out, 6)
        }

  ── GÉRER LA FENÊTRE DE CONTEXTE ─────────────────────────────────────────────────
    MAX_TOKENS = {
        "gpt-4o":           128_000,
        "gpt-4o-mini":      128_000,
        "gpt-3.5-turbo":     16_385,
        "claude-3-5-sonnet": 200_000,
        "claude-3-haiku":    200_000,
    }

    def messages_dans_contexte(messages, modele="gpt-4o",
                                réserve_output=2000):
        """Conserve les N derniers messages tenant dans la fenêtre."""
        import tiktoken
        enc    = tiktoken.encoding_for_model(modele)
        limite = MAX_TOKENS[modele] - réserve_output
        total  = 0
        result = []
        for msg in reversed(messages):
            n = len(enc.encode(msg["content"])) + 4
            if total + n > limite:
                break
            total += n
            result.append(msg)
        return list(reversed(result))

  ── RÉPONSE DE L'API OPENAI — USAGE DES TOKENS ────────────────────────────────────
    from openai import OpenAI
    client = OpenAI()

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": "Bonjour"}],
        max_tokens=100,
    )
    response.usage.prompt_tokens                   Tokens du prompt
    response.usage.completion_tokens               Tokens de la complétion
    response.usage.total_tokens                    Total
    response.choices[0].message.content            Texte de la réponse
    response.choices[0].finish_reason              "stop", "length", "content_filter"
    # finish_reason == "length" → réponse tronquée (max_tokens atteint)

  ── STREAMING — COMPTER LES TOKENS EN TEMPS RÉEL ─────────────────────────────────
    stream = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": "Raconte une histoire."}],
        stream=True,
    )
    tokens_reçus = 0
    enc = tiktoken.encoding_for_model("gpt-4o")
    for chunk in stream:
        delta = chunk.choices[0].delta.content or ""
        tokens_reçus += len(enc.encode(delta))
        print(delta, end="", flush=True)

  ── CHUNKING POUR RAG ─────────────────────────────────────────────────────────────
    def chunk_document(texte: str,
                       taille_chunk: int = 512,
                       chevauchement: int = 50,
                       modele: str = "gpt-4o") -> list[str]:
        """Découpe un document en chunks de N tokens avec chevauchement."""
        import tiktoken
        enc  = tiktoken.encoding_for_model(modele)
        ids  = enc.encode(texte)
        pas  = taille_chunk - chevauchement
        chunks = []
        for i in range(0, len(ids), pas):
            chunk_ids = ids[i:i + taille_chunk]
            chunks.append(enc.decode(chunk_ids))
            if i + taille_chunk >= len(ids):
                break
        return chunks

  ── PROMPT ENGINEERING : RÉDUIRE LES TOKENS ─────────────────────────────────────
    # Supprimer les espaces inutiles
    texte = " ".join(texte.split())

    # Abbreviations dans le prompt système
    # Au lieu de : "You are a helpful assistant that answers questions about..."
    # Utiliser :   "Respond concisely. Answer:"

    # Compresser les exemples few-shot
    # Supprimer les commentaires des extraits de code avant de les envoyer

    # Préférer les formats denses (CSV vs JSON verbose)
    # JSON: {"name": "Alice", "age": 30}  → ~12 tokens
    # CSV:  Alice,30                       →  ~4 tokens

  EXEMPLES COMPLETS :
    import tiktoken

    # Pipeline complet : estimer avant d'envoyer
    enc = tiktoken.encoding_for_model("gpt-4o")
    LIMITE = 128_000 - 4_000                       # 4k réservés pour la réponse

    prompt = construire_prompt(données)
    n = len(enc.encode(prompt))
    if n > LIMITE:
        prompt = enc.decode(enc.encode(prompt)[:LIMITE])
        print(f"Prompt tronqué : {LIMITE} tokens")
    else:
        print(f"Prompt : {n} tokens")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  Patterns et bonnes pratiques                                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Recettes, outils et conseils transversaux.
  POURQUOI     : Éviter les erreurs courantes et accélérer le développement.

  ── QUEL TOKENIZER POUR QUEL MODÈLE ─────────────────────────────────────────────
    GPT-4, GPT-4o, GPT-3.5         → tiktoken (cl100k_base / o200k_base)
    GPT-4o, GPT-4o-mini            → tiktoken (o200k_base)
    BERT, DistilBERT, CamemBERT    → AutoTokenizer HuggingFace (WordPiece)
    LLaMA 2 / LLaMA 3              → AutoTokenizer HuggingFace (SentencePiece BPE)
    Mistral, Mixtral               → AutoTokenizer HuggingFace (SentencePiece BPE)
    T5, mT5, Flan-T5               → AutoTokenizer HuggingFace (SentencePiece Unigram)
    Claude (Anthropic)             → tiktoken (cl100k_base est une approximation)
    GPT-2                          → tiktoken ("gpt2") ou AutoTokenizer HuggingFace
    Modèle custom                  → SentencePiece ou tokenizers (HuggingFace)
    NLP classique (règles)         → NLTK ou spaCy

  ── COMPTER LES TOKENS SANS TIKTOKEN (approximation) ────────────────────────────
    # Approximation rapide (±10%) pour n'importe quel modèle
    def estimer_tokens(texte: str) -> int:
        return len(texte) // 4                     # ~4 chars/token en anglais

    def estimer_tokens_fr(texte: str) -> int:
        return len(texte.split()) * 1.3            # ~1.3 tokens/mot en français

  ── DÉTECTER LE DÉPASSEMENT DE CONTEXTE ─────────────────────────────────────────
    def vérifier_contexte(texte, modele="gpt-4o", marge=1000):
        import tiktoken
        enc = tiktoken.encoding_for_model(modele)
        n   = len(enc.encode(texte))
        max_t = MAX_TOKENS.get(modele, 8192)
        if n > max_t - marge:
            raise ValueError(f"Trop de tokens : {n} > {max_t - marge}")
        return n

  ── TOKENISATION MULTILINGUE ─────────────────────────────────────────────────────
    # Les textes non-ASCII utilisent plus de tokens
    # Anglais :   ~1 token / 4 chars
    # Français :  ~1 token / 3 chars
    # Espagnol :  ~1 token / 3 chars
    # Allemand :  ~1 token / 3 chars
    # Chinois :   ~1 token / 1-2 chars
    # Japonais :  ~1 token / 1-2 chars (kanji = 1-2, hiragana = 1-2)
    # Arabe :     ~1 token / 2 chars
    # Coréen :    ~1 token / 2-3 chars
    # Emoji :     1-3 tokens selon modèle

    # tiktoken pour comparer
    enc = tiktoken.get_encoding("cl100k_base")
    for langue, texte in [
        ("EN", "Hello world"),
        ("FR", "Bonjour le monde"),
        ("ZH", "你好世界"),
        ("AR", "مرحبا بالعالم"),
    ]:
        print(langue, len(enc.encode(texte)), texte)

  ── TOKENISATION DU CODE SOURCE ──────────────────────────────────────────────────
    # Le code Python est relativement dense en tokens
    # Mots-clés (def, if, for, return) = 1 token chacun
    # Noms de variables courts = 1 token
    # Noms longs = 2-3 tokens
    # Indentation (4 espaces) = 1 token
    # Commentaires = verbeux (autant que du texte)

    # Optimisation : supprimer commentaires et docstrings pour réduire les tokens
    import ast, re

    def strip_comments(code: str) -> str:
        """Supprime les commentaires et docstrings Python (approximatif)."""
        code = re.sub(r"#[^\n]*", "", code)
        code = re.sub(r'""".*?"""', "", code, flags=re.DOTALL)
        code = re.sub(r"'''.*?'''", "", code, flags=re.DOTALL)
        return re.sub(r"\n\s*\n", "\n", code)

  ── IMPORTS COMPLETS ─────────────────────────────────────────────────────────────
    # tiktoken
    import tiktoken

    # HuggingFace
    from transformers import AutoTokenizer
    from tokenizers import Tokenizer
    from tokenizers.models import BPE, WordPiece, Unigram
    from tokenizers.trainers import BpeTrainer, WordPieceTrainer
    from tokenizers.pre_tokenizers import Whitespace, ByteLevel
    from tokenizers.normalizers import NFD, Lowercase, StripAccents, Sequence

    # SentencePiece
    import sentencepiece as spm

    # NLTK
    import nltk
    from nltk.tokenize import (word_tokenize, sent_tokenize,
        RegexpTokenizer, TweetTokenizer, TreebankWordTokenizer)

    # spaCy
    import spacy

========================================================================================
  FIN DU DOCUMENT
========================================================================================
  Modules couverts : tiktoken, transformers (AutoTokenizer), tokenizers (HuggingFace),
                     sentencepiece, nltk, spacy
  Sections : concepts fondamentaux (BPE, WordPiece, SentencePiece, tokens spéciaux,
             fenêtres de contexte), tiktoken (encode/decode/batch/compter/tronquer/
             chunker), HuggingFace AutoTokenizer (encode/decode/padding/truncation/
             tenseurs/batch/ajout de tokens), tokenizers low-level (entraînement BPE),
             SentencePiece (entraîner/encoder/décoder), NLTK (word/sent/tweet/regexp),
             spaCy (pipeline NLP, tokenisation, NER), API LLM (coûts, gestion contexte,
             streaming, RAG chunking), bonnes pratiques et sélection du bon tokenizer.
  Mars 2026
========================================================================================
```
