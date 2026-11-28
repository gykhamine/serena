```text
========================================================================================
  BIBLE RE & REGEX — RÉFÉRENCE EXHAUSTIVE
  LÉGENDE : [re] = module re | [rx] = regex (tiers) | [pat] = pattern compilé
            [m] = Match object | [syn] = syntaxe regex | [flag] = flag/option
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [syn]  Syntaxe des expressions régulières — métacaractères et classes             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Les briques fondamentales pour construire un pattern.
  POURQUOI     : Maîtriser la syntaxe avant de coder les appels de fonction.
  CONTEXTE     : Valide pour re, regex, et tout moteur compatible PCRE/Python.

  ── CARACTÈRES SPÉCIAUX ──────────────────────────────────────────────────────────
    .          N'importe quel caractère sauf \n (avec re.DOTALL : y compris \n)
    ^          Début de chaîne (ou début de ligne avec re.MULTILINE)
    $          Fin de chaîne (ou fin de ligne avec re.MULTILINE)
    *          0 ou plusieurs fois (greedy)
    +          1 ou plusieurs fois (greedy)
    ?          0 ou 1 fois (greedy) — ou rend le quantifieur non-greedy
    {n}        Exactement n fois
    {n,}       Au moins n fois
    {n,m}      Entre n et m fois (inclus)
    {,m}       Au plus m fois
    \          Échappe le caractère suivant
    |          OU logique entre deux alternatives
    ()         Groupe capturant
    (?:)       Groupe non capturant
    []         Classe de caractères
    [^]        Classe de caractères niée

  ── CLASSES DE CARACTÈRES PRÉDÉFINIES ────────────────────────────────────────────
    \d         Chiffre [0-9]
    \D         Non-chiffre [^0-9]
    \w         Mot [a-zA-Z0-9_] (avec UNICODE : lettres unicode aussi)
    \W         Non-mot [^\w]
    \s         Espace blanc [ \t\n\r\f\v]
    \S         Non-espace [^\s]
    \b         Frontière de mot (entre \w et \W)
    \B         Non-frontière de mot
    \A         Début absolu de chaîne (ignore MULTILINE)
    \Z         Fin absolue de chaîne (ignore MULTILINE)
    \n         Saut de ligne
    \t         Tabulation
    \r         Retour chariot
    \f         Saut de page
    \v         Tabulation verticale
    \xNN       Caractère hexadécimal (ex: \x41 = 'A')
    \uNNNN     Caractère Unicode (ex: \u00e9 = 'é')
    \UNNNNNNNN Caractère Unicode long
    \N{name}   Caractère par son nom Unicode (ex: \N{SNOWMAN})
    \0         Caractère nul
    \NNN       Référence arrière au groupe N (dans le pattern)

  ── CLASSES PERSONNALISÉES ────────────────────────────────────────────────────────
    [abc]      a, b ou c
    [a-z]      Toute lettre minuscule
    [A-Z]      Toute lettre majuscule
    [0-9]      Tout chiffre
    [a-zA-Z]   Toute lettre
    [a-zA-Z0-9_] Tout caractère de mot (équiv. \w ASCII)
    [^abc]     Tout sauf a, b, c
    [^0-9]     Tout sauf un chiffre (équiv. \D)
    [.]        Le point littéral (dans [] les métacaractères perdent leur sens)
    [\w\s]     Mot OU espace
    [\u00C0-\u024F] Lettres latines étendues (accentuées)
    [^\x00-\x7F]   Caractères non-ASCII

  ── QUANTIFIEURS ─────────────────────────────────────────────────────────────────
    *          Greedy : 0 ou plus (prend le maximum)
    +          Greedy : 1 ou plus
    ?          Greedy : 0 ou 1
    {n,m}      Greedy : entre n et m
    *?         Non-greedy (lazy) : 0 ou plus (prend le minimum)
    +?         Non-greedy : 1 ou plus
    ??         Non-greedy : 0 ou 1
    {n,m}?     Non-greedy : entre n et m
    *+         Possessif (regex) : 0 ou plus, ne rend jamais (pas de backtrack)
    ++         Possessif (regex) : 1 ou plus
    ?+         Possessif (regex) : 0 ou 1
    {n,m}+     Possessif (regex)

  ── GROUPES ET CAPTURES ──────────────────────────────────────────────────────────
    (abc)          Groupe capturant (numéroté à partir de 1)
    (?:abc)        Groupe non capturant
    (?P<nom>abc)   Groupe nommé "nom"
    (?P=nom)       Référence arrière au groupe nommé "nom" (dans le pattern)
    \1             Référence arrière au groupe 1 (dans le pattern)
    \2             Référence arrière au groupe 2
    (?(1)oui|non)  Conditionnel : si groupe 1 matche → "oui", sinon "non"
    (?(nom)oui|non) Conditionnel sur groupe nommé

  ── ASSERTIONS (LOOKAHEAD / LOOKBEHIND) ─────────────────────────────────────────
    (?=abc)        Lookahead positif  : suivi de "abc" (ne consomme pas)
    (?!abc)        Lookahead négatif  : non suivi de "abc"
    (?<=abc)       Lookbehind positif : précédé de "abc" (largeur fixe en re)
    (?<!abc)       Lookbehind négatif : non précédé de "abc"
    # regex supporte les lookbehind de largeur variable

  ── AUTRES CONSTRUCTIONS ─────────────────────────────────────────────────────────
    (?#commentaire)   Commentaire dans le pattern (ignoré)
    (?aiLmsux)        Flags inline dans le pattern
    (?i:abc)          Flags locaux à un groupe (Python 3.6+)
    \K                Réinitialise le début du match (regex seulement)
    (?|abc|def)       Branche reset (groupe partagé, regex seulement)
    (?>abc)           Groupe atomique (regex seulement)

  ── EXEMPLES DE PATTERNS COURANTS ────────────────────────────────────────────────
    r"\d+"                         Un ou plusieurs chiffres
    r"\d{4}-\d{2}-\d{2}"          Date ISO  AAAA-MM-JJ
    r"\d{2}/\d{2}/\d{4}"          Date FR   JJ/MM/AAAA
    r"\d{2}:\d{2}(:\d{2})?"       Heure HH:MM ou HH:MM:SS
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}" Email
    r"https?://[^\s]+"             URL http ou https
    r"^(\+33|0)[1-9](\d{8})$"     Téléphone français
    r"\b[A-Z]{2,3}\d{4,6}\b"      Code produit ex: AB1234
    r"^\s*$"                       Ligne vide ou que des espaces
    r"\b\w{3}\b"                   Mots de exactement 3 lettres
    r"(?i)bonjour"                 "bonjour" insensible à la casse (flag inline)
    r"^\d{5}(?:-\d{4})?$"         Code postal US (ZIP ou ZIP+4)
    r"<[^>]+>"                     Balise HTML quelconque
    r"<!--.*?-->"                  Commentaire HTML (lazy)
    r"\"((?:[^\"\\]|\\.)*)\""      Chaîne entre guillemets (avec échappements)
    r"(?P<annee>\d{4})-(?P<mois>\d{2})-(?P<jour>\d{2})" Date ISO nommée


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [re]  Module re — fonctions principales                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Les fonctions de haut niveau du module standard re.
  POURQUOI     : Recherche, extraction, substitution et découpage de chaînes.
  CONTEXTE     : Disponible dans la bibliothèque standard Python, sans installation.

  ── IMPORTATION ───────────────────────────────────────────────────────────────────
    import re

  ── re.match — correspond au début ───────────────────────────────────────────────
    re.match(pattern, string)                      Match en début de chaîne ou None
    re.match(pattern, string, flags=0)             Avec flags
    re.match(r"\d+", "123abc")                     → Match("123")
    re.match(r"\d+", "abc123")                     → None (pas en début)
    re.match(r"(?i)hello", "HELLO World")          → Match("HELLO")

    m = re.match(r"(\d+)-(\w+)", "42-abc")
    if m:
        m.group(0)                                 "42-abc"  (match complet)
        m.group(1)                                 "42"      (groupe 1)
        m.group(2)                                 "abc"     (groupe 2)

  ── re.fullmatch — correspond à toute la chaîne ──────────────────────────────────
    re.fullmatch(pattern, string)                  Match sur toute la chaîne ou None
    re.fullmatch(r"\d{4}", "2024")                 → Match("2024")
    re.fullmatch(r"\d{4}", "20245")                → None
    re.fullmatch(r"[a-z]+", "hello")               → Match("hello")
    re.fullmatch(r"[a-z]+", "Hello")               → None

  ── re.search — cherche dans la chaîne ───────────────────────────────────────────
    re.search(pattern, string)                     Premier match n'importe où ou None
    re.search(pattern, string, flags=0)            Avec flags
    re.search(r"\d+", "abc 123 def")               → Match("123")
    re.search(r"\d+", "abc def")                   → None
    re.search(r"(\d{4})-(\d{2})", "Date: 2024-03") → Match groups ("2024","03")

  ── re.findall — retourne toutes les correspondances ─────────────────────────────
    re.findall(pattern, string)                    Liste de chaînes ou tuples
    re.findall(pattern, string, flags=0)           Avec flags
    re.findall(r"\d+", "1 chat, 2 chiens, 10 poissons") → ["1", "2", "10"]
    re.findall(r"\d+", "aucun chiffre")            → []
    re.findall(r"[A-Z]\w+", "Alice et Bob")        → ["Alice", "Bob"]
    # Avec un groupe capturant : retourne le contenu du groupe
    re.findall(r"(\d+)", "a1b2c3")                 → ["1", "2", "3"]
    # Avec plusieurs groupes : retourne une liste de tuples
    re.findall(r"(\d+)-(\w+)", "1-a 2-b 3-c")     → [("1","a"),("2","b"),("3","c")]

  ── re.finditer — itérateur de Match objects ─────────────────────────────────────
    re.finditer(pattern, string)                   Itérateur de Match objects
    re.finditer(pattern, string, flags=0)          Avec flags
    for m in re.finditer(r"\d+", "a1b22c333"):
        print(m.group(), m.start(), m.end())
    # → "1" 1 2 | "22" 3 5 | "333" 6 9
    # Préférer finditer à findall pour les grandes chaînes (lazy)

  ── re.sub — substitution ────────────────────────────────────────────────────────
    re.sub(pattern, repl, string)                  Remplace toutes les occurrences
    re.sub(pattern, repl, string, count=0)         count=N : au plus N remplacements
    re.sub(pattern, repl, string, flags=0)         Avec flags
    re.sub(r"\s+", " ", "trop   d'espaces")        → "trop d'espaces"
    re.sub(r"\d+", "N", "j'ai 3 chats et 12 chiens") → "j'ai N chats et N chiens"
    re.sub(r"\d+", "N", "1 2 3", count=2)         → "N N 3"

    # Référence arrière dans repl : \1, \2, \g<nom>
    re.sub(r"(\w+) (\w+)", r"\2 \1", "Alice Bob")  → "Bob Alice"
    re.sub(r"(?P<prenom>\w+) (?P<nom>\w+)",
           r"\g<nom> \g<prenom>", "Alice Martin")   → "Martin Alice"

    # repl peut être une fonction
    re.sub(r"\d+", lambda m: str(int(m.group())*2), "a1b2c3")  → "a2b4c6"
    re.sub(r"\b\w+\b", str.upper, "hello world")   → "HELLO WORLD"
    re.sub(r"(\w+)", lambda m: m.group().title(), "hello world") → "Hello World"

  ── re.subn — substitution avec comptage ─────────────────────────────────────────
    re.subn(pattern, repl, string)                 → (nouvelle_chaîne, nb_remplacements)
    re.subn(r"\d+", "N", "1 et 2 et 3")           → ("N et N et N", 3)
    result, n = re.subn(r"\s+", "_", "a b  c")
    # result = "a_b__c", n = 3  # NB: \s+ greedy mais plusieurs matchs distincts

  ── re.split — découpage ─────────────────────────────────────────────────────────
    re.split(pattern, string)                      Découpe la chaîne
    re.split(pattern, string, maxsplit=0)          maxsplit : nombre max de coupures
    re.split(pattern, string, flags=0)
    re.split(r"\s+", "un deux  trois")             → ["un", "deux", "trois"]
    re.split(r"\s+", " un deux  trois ")           → ["", "un", "deux", "trois", ""]
    re.split(r"[,;]\s*", "a, b; c,d")             → ["a", "b", "c", "d"]
    re.split(r"\d+", "a1b22c333d")                 → ["a", "b", "c", "d"]
    re.split(r"\s+", "a b c d", maxsplit=2)        → ["a", "b", "c d"]
    # Avec groupe capturant : le délimiteur est inclus dans le résultat
    re.split(r"(\s+)", "un deux")                  → ["un", " ", "deux"]
    re.split(r"([,;])\s*", "a, b; c")             → ["a", ",", "b", ";", "c"]

  ── re.compile — compilation du pattern ──────────────────────────────────────────
    pat = re.compile(r"\d+")                       Compile le pattern (optimisation)
    pat = re.compile(r"\d+", re.IGNORECASE)        Avec flags
    pat = re.compile(r"\d+", re.I | re.M)          Plusieurs flags
    pat.match(string)                              Même interface que re.match
    pat.fullmatch(string)
    pat.search(string)
    pat.findall(string)
    pat.finditer(string)
    pat.sub(repl, string)
    pat.subn(repl, string)
    pat.split(string)
    pat.pattern                                    Pattern source (chaîne)
    pat.flags                                      Flags compilés
    pat.groups                                     Nombre de groupes capturants
    pat.groupindex                                 Dict {nom: numéro} des groupes nommés

  ── re.escape ─────────────────────────────────────────────────────────────────────
    re.escape(string)                              Échappe tous les métacaractères
    re.escape("prix: 1+2=3?")                      → "prix:\\ 1\\+2\\=3\\?"
    re.escape("fichier.txt")                       → "fichier\\.txt"
    # Utile pour construire des patterns depuis des chaînes utilisateur
    mots = ["a.b", "c+d"]
    pattern = "|".join(re.escape(m) for m in mots)

  ── re.purge ──────────────────────────────────────────────────────────────────────
    re.purge()                                     Vide le cache de patterns compilés

  ── re.error ──────────────────────────────────────────────────────────────────────
    try:
        re.compile(r"[invalide")
    except re.error as e:
        print(e.msg, e.pos, e.pattern)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [flag]  Flags — modificateurs de comportement                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Modifier le comportement du moteur regex.
  POURQUOI     : Insensibilité à la casse, mode multilignes, Unicode, etc.
  CONTEXTE     : Passés à re.compile() ou aux fonctions, ou en inline (?flag).

  ── FLAGS DU MODULE re ────────────────────────────────────────────────────────────
    re.IGNORECASE   re.I    Insensible à la casse (a ≡ A)
    re.MULTILINE    re.M    ^ et $ matchent début/fin de chaque ligne
    re.DOTALL       re.S    . inclut \n
    re.VERBOSE      re.X    Permet les commentaires et espaces dans le pattern
    re.UNICODE      re.U    \w, \d, \s en mode Unicode (défaut Python 3)
    re.ASCII        re.A    \w, \d, \s en mode ASCII uniquement
    re.LOCALE       re.L    \w, \d, \s dépendent de la locale (déconseillé)
    re.NOFLAG       re.NOFLAG Aucun flag (valeur 0)

    # Combinaison de flags
    re.compile(r"pattern", re.I | re.M | re.S)

    # Flags inline dans le pattern (valables jusqu'à la fin du pattern)
    r"(?i)pattern"            Insensible à la casse
    r"(?m)^début"             Multiline
    r"(?s).*"                 DOTALL
    r"(?x)pattern"            VERBOSE
    r"(?im)pattern"           Plusieurs flags inline
    r"(?i:abc)"               Flag local au groupe uniquement (Python 3.6+)

  ── re.VERBOSE — patterns lisibles ───────────────────────────────────────────────
    pat = re.compile(r"""
        (?P<annee>  \d{4}  )   # 4 chiffres pour l'année
        -                      # séparateur
        (?P<mois>   \d{2}  )   # 2 chiffres pour le mois
        -                      # séparateur
        (?P<jour>   \d{2}  )   # 2 chiffres pour le jour
    """, re.VERBOSE)

    # Les espaces et commentaires (#...) sont ignorés
    # Pour un espace littéral en mode VERBOSE : utiliser \s ou [ ]

  ── FLAGS DU MODULE regex (supplémentaires) ───────────────────────────────────────
    regex.VERSION0              Mode de compatibilité re
    regex.VERSION1              Mode amélioré (défaut regex)
    regex.BESTMATCH  regex.B    Priorité au meilleur match (fuzzy)
    regex.ENHANCEMATCH regex.E  Améliorations diverses
    regex.FULLCASE   regex.F    Correspondance complète de casse Unicode
    regex.WORD       regex.W    Frontières de mots Unicode


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [m]  Objet Match — exploitation des résultats                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : L'objet retourné par match(), search(), finditer().
  POURQUOI     : Extraire les captures, positions, groupes nommés.
  CONTEXTE     : Toujours vérifier if m: avant d'appeler les méthodes.

  ── CONTENU DU MATCH ──────────────────────────────────────────────────────────────
    m.group()                                      Match complet (groupe 0)
    m.group(0)                                     Identique à m.group()
    m.group(1)                                     Groupe 1
    m.group(2)                                     Groupe 2
    m.group("nom")                                 Groupe nommé
    m.group(1, 2)                                  Tuple (groupe1, groupe2)
    m.groups()                                     Tuple de tous les groupes
    m.groups(default=None)                         Groupes avec valeur par défaut si None
    m.groupdict()                                  Dict {nom: valeur} des groupes nommés
    m.groupdict(default="")                        Avec valeur par défaut
    m.lastgroup                                    Nom du dernier groupe capturé ou None
    m.lastindex                                    Numéro du dernier groupe capturé ou None

  ── POSITIONS ─────────────────────────────────────────────────────────────────────
    m.start()                                      Position de début du match
    m.start(1)                                     Début du groupe 1
    m.start("nom")                                 Début du groupe nommé
    m.end()                                        Position de fin du match (exclusive)
    m.end(1)                                       Fin du groupe 1
    m.span()                                       (start, end) du match
    m.span(1)                                      (start, end) du groupe 1
    m.span("nom")                                  (start, end) du groupe nommé

  ── CONTEXTE ──────────────────────────────────────────────────────────────────────
    m.string                                       Chaîne sur laquelle le match a eu lieu
    m.re                                           Pattern compilé utilisé
    m.pos                                          Position de départ de la recherche
    m.endpos                                       Position de fin de la recherche
    m.expand(template)                             Substitution dans un template (\1, \g<nom>)
    # Exemple : m.expand(r"\2-\1") pour inverser deux groupes

  ── UNPACKING (Python 3.8+) ──────────────────────────────────────────────────────
    if m := re.search(r"(\d+)", texte):            Walrus operator (affectation conditionnelle)
        print(m.group(1))

  EXEMPLES     :
    m = re.search(r"(?P<annee>\d{4})-(?P<mois>\d{2})-(?P<jour>\d{2})",
                  "Rapport du 2024-03-15.")
    if m:
        print(m.group("annee"))                    # "2024"
        print(m.group("mois"))                     # "03"
        print(m.groupdict())                       # {"annee": "2024", "mois": "03", "jour": "15"}
        print(m.span())                            # (11, 21)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [re]  Techniques avancées — re standard                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonctionnalités avancées du module re intégré.
  POURQUOI     : Résoudre des cas complexes : overlapping, lookahead, substitutions.
  CONTEXTE     : Parsing de texte structuré, extraction, validation avancée.

  ── LOOKAHEAD ET LOOKBEHIND ──────────────────────────────────────────────────────
    # Trouver des mots suivis de ":"
    re.findall(r"\w+(?=:)", "nom: Alice, age: 30")  → ["nom", "age"]

    # Trouver des chiffres précédés de "$"
    re.findall(r"(?<=\$)\d+", "$100 et $250")       → ["100", "250"]

    # Trouver des mots non suivis de "s"
    re.findall(r"\b\w+\b(?!s)", "chats et chien")   → peut varier selon contexte

    # Lookahead pour validation de mot de passe
    # (au moins 8 chars, au moins 1 chiffre, 1 majuscule)
    pat = re.compile(
        r"(?=.{8,})"       # longueur minimale
        r"(?=.*\d)"        # au moins un chiffre
        r"(?=.*[A-Z])"     # au moins une majuscule
        r".*"              # la chaîne elle-même
    )
    bool(pat.fullmatch("Bonjour1"))                  # True

  ── MATCHES NON CHEVAUCHANTS VS CHEVAUCHANTS ─────────────────────────────────────
    # re.findall : non chevauchants (défaut)
    re.findall(r"\d\d", "123456")                   → ["12", "34", "56"]

    # Simulation chevauchant via lookahead en re
    re.findall(r"(?=(\d\d))", "123456")             → ["12", "23", "34", "45", "56"]

    # regex.findall avec overlapped=True (plus simple, voir section regex)

  ── SPLIT AVEC LIMITE ─────────────────────────────────────────────────────────────
    re.split(r":", "a:b:c:d", maxsplit=2)           → ["a", "b", "c:d"]

  ── SUBSTITUTION MULTIPASSAGES ────────────────────────────────────────────────────
    # Substitution itérative jusqu'à stabilisation
    texte = "aab"
    while True:
        nouveau = re.sub(r"aa", "a", texte)
        if nouveau == texte:
            break
        texte = nouveau

  ── PATTERN CONDITIONNEL ─────────────────────────────────────────────────────────
    # Match "(123)" ou "123" (parenthèses optionnelles mais cohérentes)
    pat = re.compile(r"(\()?(\d+)(?(1)\))")
    pat.fullmatch("(123)")                          → Match
    pat.fullmatch("123")                            → Match
    pat.fullmatch("(123")                           → None (parenthèse ouvrante sans fermante)

  ── RÉUTILISATION D'UN PATTERN COMPILÉ ───────────────────────────────────────────
    import re
    EMAIL_RE = re.compile(
        r"[a-zA-Z0-9._%+-]+"
        r"@"
        r"[a-zA-Z0-9.-]+"
        r"\.[a-zA-Z]{2,}",
        re.ASCII
    )
    # Réutiliser EMAIL_RE.search(), .findall(), .sub() partout

  ── PERFORMANCE : ÉVITER LES PIÈGES ─────────────────────────────────────────────
    # Catastrophic backtracking : éviter (a+)+ ou (a*)*
    # Préférer les groupes atomiques (regex) ou les quantifieurs possessifs

    # Toujours compiler les patterns réutilisés
    pat = re.compile(r"\d+")     # compile une fois
    for ligne in fichier:
        pat.findall(ligne)       # réutilise

    # Utiliser re.fullmatch() plutôt que re.match(r"pattern$", s)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [rx]  Module regex — fonctionnalités supplémentaires                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Module tiers compatible re avec de nombreuses extensions.
  POURQUOI     : Unicode avancé, lookbehind variable, fuzzy matching, overlapping.
  CONTEXTE     : pip install regex — import regex (drop-in replacement pour re).

  ── INSTALLATION ET IMPORT ────────────────────────────────────────────────────────
    # pip install regex
    import regex                                   Drop-in replacement de re
    # Toutes les fonctions de re sont disponibles (match, search, findall, etc.)

  ── UNICODE AVANCÉ ────────────────────────────────────────────────────────────────
    \p{L}          Toute lettre Unicode (Letter)
    \p{Lu}         Lettre majuscule Unicode
    \p{Ll}         Lettre minuscule Unicode
    \p{N}          Tout chiffre Unicode (Number)
    \p{Nd}         Chiffre décimal Unicode
    \p{P}          Ponctuation Unicode
    \p{S}          Symbole Unicode
    \p{Z}          Séparateur Unicode (espace, ligne, paragraphe)
    \p{C}          Caractère de contrôle
    \p{M}          Marque (accent, etc.)
    \P{L}          Tout sauf lettre Unicode (négation de \p{L})
    \p{Latin}      Script latin
    \p{Arabic}     Script arabe
    \p{Greek}      Script grec
    \p{Cyrillic}   Script cyrillique
    \p{Han}        Idéogrammes chinois/japonais/coréens
    \p{Hiragana}   Hiragana
    \p{Katakana}   Katakana
    \p{IsAlpha}    Lettre (alias Unicode)

    # Exemples
    regex.findall(r"\p{L}+", "Héllo Wörld 123")   → ["Héllo", "Wörld"]
    regex.findall(r"\p{N}+", "②③ deux 3")         → ["②", "③", "3"]
    regex.sub(r"\p{P}+", "", "Bonjour, monde!")    → "Bonjour monde"

  ── LOOKBEHIND DE LARGEUR VARIABLE ───────────────────────────────────────────────
    # re : lookbehind doit avoir une largeur fixe → erreur si variable
    # regex : lookbehind de largeur variable autorisé
    regex.findall(r"(?<=\d+\.)\d+", "1.23 12.456")  → ["23", "456"]
    regex.findall(r"(?<=ab+)c", "abc abbc abbbc")    → ["c", "c", "c"]

  ── OVERLAPPING (chevauchement) ───────────────────────────────────────────────────
    regex.findall(r"\d\d", "12345", overlapped=True)      → ["12","23","34","45"]
    list(regex.finditer(r"\d\d", "12345", overlapped=True))

  ── FUZZY MATCHING (correspondance approximative) ────────────────────────────────
    # Syntaxe : (?:pattern){e<=N}  ou  {i<=N,d<=N,s<=N,e<=N}
    # e = erreurs totales, i = insertions, d = suppressions, s = substitutions

    regex.search(r"(?:bonjour){e<=1}", "bonjuur")    → Match (1 erreur)
    regex.search(r"(?:bonjour){e<=2}", "bnjour!")    → Match (2 erreurs)
    regex.search(r"(?:hello){s<=1}", "helo")         → Match (1 substitution)
    regex.search(r"(?:hello){i<=1}", "heello")       → Match (1 insertion)
    regex.search(r"(?:hello){d<=1}", "hllo")         → Match (1 suppression)
    regex.search(r"(?:bonjour){i<=1,d<=1,s<=1}", "bnjour!") → Match

    # Accéder aux détails de l'erreur
    m = regex.search(r"(?:bonjour){e<=2}", "bnjour!")
    m.fuzzy_counts                                   → (substitutions, insertions, suppressions)
    m.fuzzy_changes                                  → liste des changements

  ── GROUPES ATOMIQUES ─────────────────────────────────────────────────────────────
    # Empêche le backtracking dans le groupe → performance + prévention de backtrack catastrophique
    regex.match(r"(?>a+)b", "aaab")                 → None (pas de backtrack)
    regex.match(r"(?>a+)b", "aaab")                 vs re.match(r"a+b", "aaab") → Match

  ── QUANTIFIEURS POSSESSIFS ───────────────────────────────────────────────────────
    regex.match(r"a++b", "aaab")                    → None (possessif, pas de backtrack)
    regex.match(r"a*+b", "aaab")                    → None
    regex.match(r"\w*+:", "hello:")                 → Match("hello:")

  ── BRANCH RESET ─────────────────────────────────────────────────────────────────
    # (?|...|...) : les alternatives partagent les numéros de groupes
    m = regex.match(r"(?|(a)|(b))", "a")
    m.group(1)                                       → "a"
    m = regex.match(r"(?|(a)|(b))", "b")
    m.group(1)                                       → "b"

  ── \K — RÉINITIALISATION DU DÉBUT DU MATCH ──────────────────────────────────────
    # Tout ce qui précède \K n'est pas inclus dans le match
    regex.findall(r"\d+\K\.\d+", "3.14 et 2.71")   → [".14", ".71"]
    regex.sub(r"(?<=\d)\K\s(?=\d)", "_", "3 14")    → "3_14"

  ── SETS DE CARACTÈRES ÉTENDUS ────────────────────────────────────────────────────
    # Opérations ensemblistes sur les classes
    regex.findall(r"[\p{L}--[aeiou]]", "hello")     Consonnes (soustraction)
    regex.findall(r"[\p{Letter}&&\p{ASCII}]", "hé") Intersection

  ── SUBSTRING SEARCH ──────────────────────────────────────────────────────────────
    regex.findall(r"\b\w+\b", texte, pos=10)         Recherche à partir de pos=10
    regex.findall(r"\b\w+\b", texte, pos=5, endpos=50) Dans [5, 50)

  ── VERSION0 vs VERSION1 ─────────────────────────────────────────────────────────
    regex.compile(r"\w+", regex.VERSION1)            Mode amélioré (recommandé)
    regex.compile(r"\w+", regex.VERSION0)            Mode compatible re

  EXEMPLES (regex) :
    import regex

    # Extraction de mots Unicode
    mots = regex.findall(r"\p{L}+", "Résumé: café, naïf, être.")
    # → ["Résumé", "café", "naïf", "être"]

    # Fuzzy : trouver "Python" avec 1 erreur max
    for m in regex.finditer(r"(?:Python){e<=1}", "Pythn est génial"):
        print(m.group(), m.fuzzy_counts)

    # Overlapping : toutes les sous-chaînes de 3 chiffres
    regex.findall(r"\d{3}", "123456", overlapped=True)
    # → ["123", "234", "345", "456"]


┌────────────────────────────────────────────────────────────────────────────────────┐
│  Patterns courants — bibliothèque prête à l'emploi                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Patterns fréquemment utilisés, testés et commentés.
  POURQUOI     : Gagner du temps sur les cas standard.
  CONTEXTE     : Validation, extraction, nettoyage, parsing.

  ── VALIDATION ────────────────────────────────────────────────────────────────────
    # Email (RFC 5321 simplifié)
    EMAIL = re.compile(
        r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$",
        re.ASCII
    )

    # URL HTTP/HTTPS
    URL = re.compile(
        r"https?://"
        r"(?:(?:[A-Z0-9](?:[A-Z0-9\-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"
        r"localhost|"
        r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
        r"(?::\d+)?"
        r"(?:/?|[/?]\S+)$",
        re.IGNORECASE
    )

    # Adresse IPv4
    IPV4 = re.compile(
        r"^(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}"
        r"(?:25[0-5]|2[0-4]\d|[01]?\d\d?)$"
    )

    # Téléphone français
    TEL_FR = re.compile(r"^(?:\+33|0033|0)[1-9](?:\d{8})$")

    # Code postal français
    CP_FR = re.compile(r"^\d{5}$")

    # SIRET
    SIRET = re.compile(r"^\d{14}$")

    # IBAN français simplifié
    IBAN_FR = re.compile(r"^FR\d{2}[A-Z0-9]{23}$", re.I)

    # Date ISO
    DATE_ISO = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$")

    # Date française
    DATE_FR = re.compile(r"^(?:0[1-9]|[12]\d|3[01])/(?:0[1-9]|1[0-2])/\d{4}$")

    # Heure HH:MM:SS ou HH:MM
    HEURE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")

    # Identifiant UUID v4
    UUID4 = re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
        re.IGNORECASE
    )

    # Slug (URL-friendly)
    SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

    # Numéro de carte bancaire (simplifié)
    CARTE = re.compile(r"^\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}$")

    # Mot de passe fort (8+ chars, 1 maj, 1 min, 1 chiffre, 1 spécial)
    MOT_DE_PASSE = re.compile(
        r"^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[!@#$%^&*(),.?\":{}|<>]).{8,}$"
    )

    # Nom de fichier valide (pas de / \ : * ? " < > |)
    FILENAME = re.compile(r'^[^/\\:*?"<>|]+$')

    # Identifiant Python valide
    PYTHON_IDENT = re.compile(r"^[a-zA-Z_]\w*$")

    # Version sémantique (semver)
    SEMVER = re.compile(
        r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
        r"(?:-(?P<prerelease>[0-9A-Za-z\-]+(?:\.[0-9A-Za-z\-]+)*))?"
        r"(?:\+(?P<buildmeta>[0-9A-Za-z\-]+(?:\.[0-9A-Za-z\-]+)*))?$"
    )

    # Balise HTML
    HTML_TAG = re.compile(r"<(?P<tag>[a-zA-Z][a-zA-Z0-9]*)(?:\s[^>]*)?>")

    # Commentaire HTML
    HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)

  ── EXTRACTION ────────────────────────────────────────────────────────────────────
    # Tous les emails d'un texte
    def extraire_emails(texte):
        return re.findall(
            r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", texte)

    # Tous les nombres (entiers et décimaux)
    def extraire_nombres(texte):
        return re.findall(r"\d+(?:[.,]\d+)?", texte)

    # Tous les liens d'un HTML
    def extraire_liens(html):
        return re.findall(r'href=["\']([^"\']+)["\']', html, re.IGNORECASE)

    # Balises HTML et leur contenu
    def extraire_contenu_balise(html, balise):
        pat = re.compile(
            rf"<{balise}(?:\s[^>]*)?>(?P<contenu>.*?)</{balise}>",
            re.IGNORECASE | re.DOTALL)
        return [m.group("contenu") for m in pat.finditer(html)]

    # Chaînes entre guillemets (simples ou doubles)
    def extraire_guillemets(texte):
        return re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"'
                          r"|'([^'\\]*(?:\\.[^'\\]*)*)'", texte)

    # Mots d'une ligne (sans ponctuation)
    def extraire_mots(texte):
        return re.findall(r"\b[a-zA-ZÀ-ÿ''\-]+\b", texte)

  ── NETTOYAGE ET TRANSFORMATION ──────────────────────────────────────────────────
    # Supprimer les balises HTML
    def strip_html(texte):
        return re.sub(r"<[^>]+>", "", texte)

    # Normaliser les espaces multiples
    def normaliser_espaces(texte):
        return re.sub(r"\s+", " ", texte).strip()

    # Supprimer les accents (via unicode + regex)
    import unicodedata
    def supprimer_accents(texte):
        nfkd = unicodedata.normalize("NFKD", texte)
        return re.sub(r"[\u0300-\u036f]", "", nfkd)

    # Convertir camelCase en snake_case
    def camel_to_snake(nom):
        s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", nom)
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()

    # Convertir snake_case en camelCase
    def snake_to_camel(nom):
        return re.sub(r"_([a-z])", lambda m: m.group(1).upper(), nom)

    # Tronquer les espaces en début/fin de chaque ligne
    def strip_lignes(texte):
        return re.sub(r"[ \t]+$", "", texte, flags=re.MULTILINE)
        # puis : re.sub(r"^[ \t]+", "", texte, flags=re.MULTILINE)

    # Remplacer les caractères non-ASCII
    def ascii_only(texte):
        return re.sub(r"[^\x00-\x7F]+", "?", texte)

    # Slugifier un titre
    def slugify(texte):
        texte = supprimer_accents(texte.lower())
        texte = re.sub(r"[^\w\s-]", "", texte)
        return re.sub(r"[\s_-]+", "-", texte).strip("-")

  ── PARSING ───────────────────────────────────────────────────────────────────────
    # Parser un log Apache simplifié
    LOG_APACHE = re.compile(
        r'(?P<ip>\S+) \S+ \S+ \[(?P<date>[^\]]+)\] '
        r'"(?P<methode>\w+) (?P<url>\S+) \S+" '
        r'(?P<code>\d{3}) (?P<taille>\d+|-)'
    )
    for m in LOG_APACHE.finditer(log_texte):
        print(m.group("ip"), m.group("code"), m.group("url"))

    # Parser un fichier INI simplifié
    INI = re.compile(
        r"^\[(?P<section>[^\]]+)\]$"
        r"|^(?P<cle>[^=\s][^=]*?)\s*=\s*(?P<valeur>.+)$",
        re.MULTILINE
    )

    # Parser des arguments CLI depuis une chaîne
    ARGS = re.compile(r'(?:"[^"]*"|\'[^\']*\'|\S)+')

    # Parser une expression mathématique simple
    NOMBRE = re.compile(r"-?\d+(?:\.\d+)?")
    OPERATEUR = re.compile(r"[+\-*/]")

  ── PIÈGES ET BONNES PRATIQUES ───────────────────────────────────────────────────
    # Toujours utiliser des raw strings r"..." pour les patterns
    re.compile(r"\n")                              # Correct
    re.compile("\\n")                              # Équivalent mais moins lisible

    # re.match ne cherche qu'en début de chaîne, pas partout
    # Utiliser re.search pour chercher n'importe où

    # re.fullmatch pour valider une chaîne entière
    # (évite d'ajouter ^ et $ manuellement)

    # Compiler les patterns réutilisés (cache interne de re limité à 512)
    PAT = re.compile(r"\d+")
    # réutiliser PAT.findall(), .search(), etc.

    # Éviter les patterns catastrophiques :
    # (a+)+, (a|a)*, (a|b)*c où c ne peut pas matcher → backtrack exponentiel
    # Utiliser regex avec groupes atomiques : (?>a+)

    # Attention à re.MULTILINE : ^ et $ matchent début/fin de chaque LIGNE
    # re.DOTALL : . inclut \n
    # Les deux sont souvent nécessaires ensemble pour parser du HTML/XML

    # Préférer finditer à findall pour les grandes chaînes (memory-efficient)

    # Pour les lookbehind de largeur variable : utiliser regex (pas re)

  ── IMPORTS COMPLETS ─────────────────────────────────────────────────────────────
    import re
    # ou drop-in replacement :
    import regex as re                             # pip install regex

    # Flags re
    from re import (
        IGNORECASE, I,
        MULTILINE, M,
        DOTALL, S,
        VERBOSE, X,
        UNICODE, U,
        ASCII, A,
        LOCALE, L,
        NOFLAG,
        error
    )

========================================================================================
  FIN DU DOCUMENT
========================================================================================
  Modules couverts : re (stdlib), regex (tiers)
  Sections : syntaxe regex complète, fonctions re (match/fullmatch/search/findall/
             finditer/sub/subn/split/compile/escape), objet Match, flags,
             techniques avancées (lookahead, lookbehind, conditionnel, backtrack),
             regex (Unicode \p{}, lookbehind variable, overlapping, fuzzy matching,
             groupes atomiques, quantifieurs possessifs, \K, branch reset),
             bibliothèque de patterns prêts à l'emploi (email, URL, IP, date,
             téléphone, UUID, semver, HTML), helpers d'extraction et de nettoyage.
  Mars 2026
========================================================================================
```
