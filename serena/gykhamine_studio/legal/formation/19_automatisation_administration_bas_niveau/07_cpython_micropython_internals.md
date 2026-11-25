```text
CPython & MicroPython — Internals
Comprendre l'interpréteur pour mieux coder

================================================================================

INTRODUCTION

Ce cours vous emmène dans les entrailles de Python.
Vous comprendrez pourquoi votre code fait ce qu'il fait
— pas seulement comment l'écrire.

================================================================================


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. VUE D'ENSEMBLE : QU'EST-CE QU'UN INTERPRÉTEUR PYTHON ?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Un interpréteur Python ne "lit" pas votre code comme vous le lisez. Il traverse
plusieurs couches de transformation avant d'exécuter quoi que ce soit.
Comprendre ces couches change radicalement la façon dont vous écrivez du code.


1.1 Les grandes étapes de l'exécution
──────────────────────────────────────

Pipeline complet d'exécution Python :

  Source (.py) → Lexer → Parser → AST → Compilateur → Bytecode (.pyc) → VM → Résultat

Chacune de ces étapes a un rôle précis :
  - Lexer (tokenizer) : découpe le texte en tokens (mots-clés, opérateurs, nombres...)
  - Parser           : vérifie la grammaire et construit un arbre (AST)
  - Compilateur      : transforme l'AST en bytecode
  - Machine virtuelle: exécute le bytecode instruction par instruction


1.2 CPython vs MicroPython : positionnement
─────────────────────────────────────────────

  CPython                              MicroPython
  ─────────────────────────────────    ──────────────────────────────────
  Implémentation de référence          Implémentation allégée
  Utilisé sur desktop/serveur          Microcontrôleurs (ESP32, RP2040...)
  Riche en fonctionnalités             Subset de Python 3
  Mémoire disponible : plusieurs Go    RAM : quelques Ko à quelques Mo
  GIL présent (threads limités)        Pas de GIL (single-thread souvent)
  Full stdlib Python 3.x               Stdlib réduite et adaptée


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
2. CPYTHON EN PROFONDEUR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


2.1 Le lexer et le parser
──────────────────────────

CPython utilise un lexer manuel en C (Objects/unicodeobject.c, Parser/tokenize.c).
Depuis Python 3.9, le parser PEG a remplacé l'ancien parser LL(1).

Comment fonctionne la tokenisation ?

  Prenez ce code :   x = 42 + y

  Le lexer produit :
    NAME('x')  OP('=')  NUMBER('42')  OP('+')  NAME('y')  NEWLINE  ENDMARKER

  Vous pouvez voir cela vous-même :
    import tokenize, io
    src = 'x = 42 + y'
    tokens = list(tokenize.generate_tokens(io.StringIO(src).readline))
    for tok in tokens: print(tok)

L'AST (Abstract Syntax Tree)

  Après le parser, CPython construit un AST — une représentation en arbre
  du programme, indépendante du texte source.

    import ast
    tree = ast.parse('x = 42 + y')
    print(ast.dump(tree, indent=2))

  Résultat (simplifié) :
    Module(body=[
      Assign(
        targets=[Name(id='x')],
        value=BinOp(
          left=Constant(value=42),
          op=Add(),
          right=Name(id='y')))],
      type_ignores=[])

  NOTE : Les décorateurs, métaclasses, mypy, black, pylint travaillent tous
  sur l'AST. Comprendre l'AST = comprendre les limites et capacités de ces outils.


2.2 La compilation vers le bytecode
─────────────────────────────────────

Le compilateur CPython transforme l'AST en bytecode : une séquence d'instructions
pour la machine virtuelle. Ce bytecode est stocké dans les fichiers .pyc dans
le dossier __pycache__.

Inspecter le bytecode avec dis :

    import dis

    def add(a, b):
        return a + b

    dis.dis(add)

  Sortie typique :
    2           0 RESUME                   0
    3           2 LOAD_FAST                0 (a)
                4 LOAD_FAST                1 (b)
                6 BINARY_OP               0 (+)
               10 RETURN_VALUE

Structure d'un objet code (code object) :

  Chaque fonction Python est représentée par un code object qui contient :
    - co_code       : le bytecode brut (bytes)
    - co_consts     : les constantes (nombres, strings...)
    - co_varnames   : noms des variables locales
    - co_names      : noms des variables globales/attributs
    - co_filename, co_firstlineno : infos de débogage
    - co_stacksize  : taille maximale de la pile nécessaire

    def f(x): return x * 2 + 1
    print(f.__code__.co_consts)    # (None, 2, 1)
    print(f.__code__.co_varnames)  # ('x',)
    print(f.__code__.co_stacksize) # 2


2.3 La machine virtuelle CPython
──────────────────────────────────

La VM CPython est une machine à pile (stack-based). Elle maintient une pile
d'évaluation et exécute les instructions une par une dans une boucle principale : ceval.c.

Comment fonctionne la stack machine ?

  Exemple : a + b
    1. LOAD_FAST a   → pile: [a]
    2. LOAD_FAST b   → pile: [a, b]
    3. BINARY_OP +   → pile: [a+b]  (dépile a et b, empile le résultat)
    4. RETURN_VALUE  → retourne le sommet de la pile

  La boucle principale de la VM (pseudocode C de ceval.c) :
    while (1) {
        opcode = *next_instr++;
        switch (opcode) {
            case LOAD_FAST:
                PUSH(fastlocals[oparg]); break;
            case BINARY_OP:
                right = POP(); left = POP();
                PUSH(left + right); break;
            // ... 100+ autres opcodes
        }
    }

Le GIL (Global Interpreter Lock)

  Le GIL est un verrou qui garantit qu'un seul thread Python exécute du
  bytecode à la fois. Il simplifie la gestion mémoire (reference counting)
  mais limite le parallélisme CPU.

  Impact concret du GIL sur votre code :
    ✓ Threads OK pour I/O bound (réseau, fichiers) : le GIL est relâché
      pendant les appels systèmes
    ✗ Threads KO pour CPU bound (calcul) : un seul thread tourne à la fois
    → Solution CPU bound : multiprocessing, ou extensions C/C++ qui relâchent le GIL
    → Python 3.13+ : GIL optionnel (--disable-gil, expérimental)

Depuis Python 3.11-3.13 : les optimisations Specializing

  CPython 3.11+ introduit l'adaptive interpreter : les opcodes se "spécialisent"
  après plusieurs exécutions. Par exemple :
    - LOAD_ATTR     → LOAD_ATTR_MODULE  (accès direct en mémoire)
    - BINARY_OP     → BINARY_OP_ADD_INT (addition d'entiers en C direct)

  C'est pourquoi le code chaud (hot code) est 10-60% plus rapide en Python 3.12 vs 3.10.


2.4 Gestion mémoire : reference counting + GC
───────────────────────────────────────────────

Reference counting :

  Chaque objet Python a un compteur de références (ob_refcnt). Quand ce
  compteur tombe à 0, l'objet est libéré immédiatement (pas de pause).

    import sys
    x = [1, 2, 3]
    print(sys.getrefcount(x))  # 2 (x + arg de getrefcount)
    y = x
    print(sys.getrefcount(x))  # 3

Garbage Collector cyclique :

  Le reference counting seul ne peut pas gérer les cycles (A → B → A).
  Le GC de CPython détecte et brise ces cycles. Il fonctionne par
  générations (0, 1, 2) : les objets qui survivent sont promus.

    import gc
    gc.collect()           # force un cycle GC
    print(gc.get_stats())  # stats par génération
    gc.disable()           # désactiver (dangereux !)

  ASTUCE : Si votre programme utilise beaucoup d'objets à courte durée de vie
  (ex: traitements de données), désactiver le GC pendant les boucles critiques
  et forcer un gc.collect() après peut améliorer les performances de 10-30%
  (technique utilisée par Instagram).


2.5 Le système d'objets Python
────────────────────────────────

Tout est objet... concrètement :

  En CPython, tout objet commence par PyObject_HEAD qui contient deux champs :
  le compteur de références et le pointeur vers le type.

    // Structure de base en C (Include/object.h)
    typedef struct _object {
        Py_ssize_t ob_refcnt;    // compteur de références
        PyTypeObject *ob_type;   // pointeur vers le type
    } PyObject;

  Un entier Python (int) occupe 28 octets en mémoire — contre 4 ou 8 pour un int C !

    import sys
    print(sys.getsizeof(0))     # 24 bytes
    print(sys.getsizeof(1000))  # 28 bytes
    print(sys.getsizeof('a'))   # 50 bytes

Interning et cache d'objets :

  CPython met en cache les petits entiers (-5 à 256) et les strings courtes.
  Cela a des effets surprenants :

    a = 256; b = 256
    print(a is b)   # True  → même objet (cache)

    a = 257; b = 257
    print(a is b)   # False → objets différents

    # Toujours utiliser == pour comparer des valeurs !
    # 'is' compare les identités (adresses mémoire)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3. MICROPYTHON EN PROFONDEUR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MicroPython est une réécriture complète de Python 3 en C, optimisée pour les
microcontrôleurs. Contrairement à CPython, tout y est conçu pour être minimal
et prévisible en mémoire.


3.1 Architecture générale de MicroPython
──────────────────────────────────────────

Pipeline MicroPython :

  Source Python → Lexer (custom, 1 passe) → Parser (recursive descent)
  → Compiler → Bytecode compressé → VM MicroPython (qstr-based)

Différences clés vs CPython :
  - Pas d'AST séparé : le compilateur génère le bytecode directement pendant le parsing
  - QSTR (Quoted Strings) : système de déduplication des strings en ROM
  - Pas de GC par génération : mark-and-sweep simple
  - Taille du bytecode : ~2-4x plus petit que CPython


3.2 Le système QSTR
─────────────────────

Les QSTR (Quoted Strings) sont l'une des innovations clés de MicroPython.
Toutes les chaînes connues à la compilation (noms de fonctions, attributs,
mots-clés...) sont stockées dans une table en ROM.

Pourquoi c'est important ?

  # En CPython    : 'print' est créé en heap à chaque import
  # En MicroPython: 'print' est un QSTR → adresse constante en ROM
  # Conséquence pratique : nommer vos identifiants de façon courte
  # réduit la mémoire dynamique, surtout les noms répétés

Les QSTR sont générés à la compilation du firmware. Quand vous compilez votre
propre firmware, vous pouvez ajouter vos propres QSTR pour optimiser
votre application.


3.3 La machine virtuelle MicroPython
──────────────────────────────────────

Similitudes et différences avec CPython :

  CPython VM                       MicroPython VM
  ──────────────────────────────   ─────────────────────────────────
  Stack-based (à pile)             Opcodes différents (format 1 ou 2 bytes)
  Bytecode similaire               Pas d'adaptive interpreter
  Boucle while + switch(opcode)    Moins d'opcodes (~60 vs ~130)
  Code objects (structures sim.)   Optimisé pour faible RAM

Inspecter le bytecode MicroPython :

  # Sur ESP32/RP2040 :
  import micropython

  def add(a, b):
      return a + b

  micropython.bytecode(add)
  # Affiche la représentation du bytecode


3.4 Gestion mémoire en MicroPython
─────────────────────────────────────

La gestion mémoire est le défi principal sur microcontrôleur.
MicroPython utilise un allocateur personnalisé et un GC mark-and-sweep.

Heap vs Stack sur microcontrôleur :

  Répartition mémoire typique sur ESP32 (520 Ko RAM) :
    Stack C / VM :      ~8 Ko       (pile d'appels C et Python)
    Code MicroPython :  ~50-100 Ko  (selon le firmware)
    Heap disponible :   ~100-300 Ko (vos objets Python)
    Réseau / périph :   reste

Le GC mark-and-sweep :

  Contrairement à CPython (reference counting), MicroPython utilise un mark-and-sweep :
    - Phase MARK  : parcourt tous les pointeurs depuis les racines
                    (variables locales, globales, registres)
    - Phase SWEEP : libère tous les blocs non marqués

  Conséquence : les objets ne sont pas libérés immédiatement → des pauses GC
  peuvent survenir au mauvais moment (ex: milieu d'une routine critique).

    import gc
    gc.collect()         # Forcer un GC AVANT une section critique
    print(gc.mem_free())   # mémoire libre disponible
    print(gc.mem_alloc())  # mémoire allouée

    # Dans une ISR ou routine temps-réel : éviter les allocations
    # = éviter les listes, strings, dicts créés dynamiquement

Techniques pour éviter la fragmentation :
  - Pré-allouer les buffers avant les boucles
  - Utiliser memoryview pour accéder aux buffers sans copie
  - Éviter les string concatenations en boucle (créent de nouveaux objets)
  - Préférer les générateurs aux listes quand possible

    # Mauvais : crée une nouvelle string à chaque tour
    result = ''
    for i in range(100):
        result += str(i)   # 100 allocations !

    # Bon : une seule allocation
    result = ''.join(str(i) for i in range(100))


3.5 Frozen modules et ROM
───────────────────────────

MicroPython permet de "geler" (freeze) des modules Python directement dans le
firmware, en ROM. Ces modules n'utilisent pas de RAM heap.

Pourquoi c'est puissant ?

  # Module classique (chargé en RAM) : coûte de la RAM
  import my_lib   # ~5-20 Ko selon la taille

  # Module frozen (en ROM) : 0 octet de RAM heap !
  # Compilé en bytecode dans le firmware

Pour créer un frozen module, mettez votre fichier .py dans le dossier
ports/esp32/modules/ et recompilez le firmware.

Quand frozen vos modules ?
  ✓ Librairies stables que vous ne modifiez pas souvent
  ✓ Code critique appelé fréquemment (drivers, protocoles)
  ✓ Quand la RAM est le goulot d'étranglement
  ✗ Pas pour le code en développement (recompilation nécessaire)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
4. IMPLICATIONS PRATIQUES POUR VOTRE CODE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


4.1 Comprendre la portée des variables (LEGB)
───────────────────────────────────────────────

La résolution des noms suit la règle LEGB : Local → Enclosing → Global → Built-in.
La VM CPython a des opcodes différents selon la portée :

  Opcode                  Mécanisme
  ──────────────────────  ───────────────────────────────
  LOAD_FAST / STORE_FAST  Variable locale (tableau direct)
  LOAD_DEREF (closure)    Variable capturée (cell object)
  LOAD_GLOBAL             Dictionnaire du module
  LOAD_ATTR (objet)       Lookup dans __dict__

  import timeit

  x = 42  # globale

  def acces_global():
      return x           # LOAD_GLOBAL → dictionnaire

  def acces_local():
      y = 42
      return y           # LOAD_FAST → tableau direct

  # acces_local() est ~2x plus rapide

OPTIMISATION CLASSIQUE :
  Si vous appelez une fonction globale/module en boucle serrée, faites un
  alias local avant la boucle :

    append = my_list.append  # LOAD_FAST au lieu de LOAD_ATTR
    for x in data: append(x)  # 30-50% plus rapide


4.2 Pourquoi les fonctions built-in sont plus rapides
────────────────────────────────────────────────────────

Les fonctions built-in comme len(), map(), sum() sont implémentées directement
en C. Elles court-circuitent la VM Python et s'exécutent nativement.

  data = list(range(10000))

  # Version Python pure (~3ms)
  def sum_python(lst):
      total = 0
      for x in lst: total += x
      return total

  # Built-in sum() (~0.1ms) : 30x plus rapide
  result = sum(data)


4.3 Attributs, __dict__ et __slots__
──────────────────────────────────────

Chaque instance Python stocke ses attributs dans un dictionnaire __dict__.
C'est flexible mais coûteux en mémoire.

  class Point:
      def __init__(self, x, y):
          self.x = x  # stocké dans self.__dict__
          self.y = y

  p = Point(1, 2)
  print(p.__dict__)            # {'x': 1, 'y': 2}
  print(sys.getsizeof(p.__dict__))  # ~232 bytes !

Avec __slots__, les attributs sont stockés dans un tableau C, pas un dict :

  class PointSlots:
      __slots__ = ('x', 'y')  # pas de __dict__

      def __init__(self, x, y):
          self.x = x
          self.y = y

  # ~50-60% moins de mémoire par instance
  # Accès ~20% plus rapide
  # Crucial sur MicroPython !


4.4 Iterateurs, générateurs et la VM
──────────────────────────────────────

Les générateurs sont des coroutines légères. La VM CPython sauvegarde et
restaure leur état complet (variables locales, pile, instruction courante).

  def counter(n):
      for i in range(n):
          yield i          # YIELD_VALUE + sauvegarde état

  # À chaque next() :
  # 1. Restaurer l'état du générateur
  # 2. Exécuter jusqu'au prochain yield
  # 3. Sauvegarder l'état
  # 4. Retourner la valeur

Générateurs vs listes : quand choisir ?
  Liste      : accès aléatoire nécessaire, petite taille, réutilisation multiple
  Générateur : traitement séquentiel, grande ou infinie quantité, mémoire limitée
  Sur MicroPython : toujours préférer les générateurs pour les larges données !


4.5 Décorateurs et wrapping au niveau bytecode
────────────────────────────────────────────────

Comprendre ce que fait un décorateur au niveau de la VM vous aide à évaluer
son coût :

  @my_decorator
  def f(): pass

  # Équivalent exact pour la VM :
  def f(): pass
  f = my_decorator(f)   # appel de fonction supplémentaire

  # Coût : 1 appel de fonction au moment de la définition
  # Puis le wrapper est appelé à chaque invocation de f()

Si votre décorateur ajoute un wrapper (functools.wraps), chaque appel traverse
une couche supplémentaire. Sur MicroPython avec des fonctions appelées des
milliers de fois par seconde, cela peut être significatif.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
5. OUTILS DE DIAGNOSTIC ET DE PROFILING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


5.1 CPython : outils essentiels
─────────────────────────────────

dis — Désassembleur de bytecode :

  import dis
  dis.dis(ma_fonction)           # désassembler une fonction
  dis.show_code(ma_fonction)     # détails du code object
  dis.dis('x = [i for i in range(10)]')   # comparer deux implémentations
  dis.dis('x = list(range(10))')

sys — Informations runtime :

  import sys
  sys.getsizeof(obj)       # taille en mémoire
  sys.getrefcount(obj)     # compteur de références
  sys._getframe()          # frame courante (stack trace)
  sys.settrace(func)       # hook d'exécution ligne par ligne

cProfile — Profiling CPU :

  import cProfile
  cProfile.run('ma_fonction()', sort='cumulative')

  # Ou pour plus de contrôle :
  profiler = cProfile.Profile()
  profiler.enable()
  # ... votre code ...
  profiler.disable()
  profiler.print_stats(sort='tottime')

tracemalloc — Profiling mémoire :

  import tracemalloc
  tracemalloc.start()
  # ... votre code ...
  snapshot = tracemalloc.take_snapshot()
  top_stats = snapshot.statistics('lineno')
  for stat in top_stats[:10]:
      print(stat)


5.2 MicroPython : outils embarqués
─────────────────────────────────────

micropython.mem_info() — Vue mémoire complète :

  import micropython
  micropython.mem_info()     # Affiche : stack, heap, fragmentation
  micropython.mem_info(1)    # verbose : liste tous les blocs

micropython.stack_use() — Profondeur de pile :

  # Utile pour éviter les stack overflows
  # (danger sur MCU avec stack limité à 8-16 Ko)
  def deeply_recursive(n):
      print(micropython.stack_use())
      if n > 0: deeply_recursive(n - 1)

Compilation native et viper :

  # @micropython.native : compile en code machine direct
  @micropython.native
  def fast_loop(n):
      x = 0
      for i in range(n):
          x += i
      return x

  # @micropython.viper : mode 'unsafe' ultra-rapide
  # Types doivent être explicites (int, ptr)
  @micropython.viper
  def fast_sum(n: int) -> int:
      total = 0
      for i in range(n):
          total += i
      return total

Performance : facteurs d'accélération typiques :
  Python standard         : 1x (référence)
  @micropython.native     : 1.5-2x
  @micropython.viper      : 5-10x
  Inline assembler (asm)  : 10-50x
  Extension C             : 50-200x


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
6. PATTERNS AVANCÉS GUIDÉS PAR LES INTERNALS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


6.1 Protocoles et dunder methods
──────────────────────────────────

Les dunder methods (__add__, __iter__...) sont des hooks dans la VM.
Quand CPython exécute a + b, il cherche type(a).__add__ — pas a.__add__.

  # La VM appelle type(obj).__method__, pas obj.__method__
  # C'est pourquoi vous pouvez surcharger les opérateurs

  class Vector:
      def __init__(self, x, y): self.x, self.y = x, y
      def __add__(self, other): return Vector(self.x+other.x, self.y+other.y)
      def __repr__(self): return f'V({self.x}, {self.y})'

  v1 = Vector(1, 2)
  v2 = Vector(3, 4)
  print(v1 + v2)   # La VM appelle Vector.__add__(v1, v2)


6.2 Context managers et la VM
───────────────────────────────

Le bloc with se traduit en bytecode précis qui garantit l'appel de __exit__
même en cas d'exception :

  # Ce que fait la VM avec 'with open(f) as fh:'
  # 1. BEFORE_WITH : appelle __enter__, push le context
  # 2. [corps du with]
  # 3. WITH_EXCEPT_START : si exception
  #    → appelle __exit__(exc_type, exc_val, exc_tb)
  # 4. Sans exception : appelle __exit__(None, None, None)

  # Implémenter un context manager :
  class Timer:
      def __enter__(self):
          import time; self.start = time.time()
          return self

      def __exit__(self, *args):
          print(f'Durée: {time.time()-self.start:.3f}s')

  with Timer():
      sum(range(1_000_000))


6.3 Métaclasses : modifier la création de classes
───────────────────────────────────────────────────

Quand Python exécute class Foo:, il appelle la métaclasse (par défaut type)
pour créer l'objet classe.

  # type(name, bases, namespace) est appelé par la VM
  # pour créer chaque classe

  class Singleton(type):
      _instances = {}
      def __call__(cls, *args, **kwargs):
          if cls not in cls._instances:
              cls._instances[cls] = super().__call__(*args, **kwargs)
          return cls._instances[cls]

  class Config(metaclass=Singleton):
      def __init__(self): self.debug = False

  a = Config(); b = Config()
  print(a is b)  # True


6.4 Optimisation mémoire sur MicroPython : pattern complet
────────────────────────────────────────────────────────────

Pattern recommandé pour code embarqué critique :
  1. Pré-allouer tous les buffers en dehors des boucles
  2. Utiliser __slots__ pour toutes les classes utilisées fréquemment
  3. gc.collect() avant les sections critiques temps-réel
  4. Utiliser const() pour les constantes (optimisation du compilateur)
  5. @micropython.viper pour les boucles CPU-intensives

  from micropython import const
  import gc

  MAX_SAMPLES = const(256)   # → remplacé par la valeur au compile

  class Sensor:
      __slots__ = ('_buf', '_idx', '_ready')

      def __init__(self):
          self._buf = bytearray(MAX_SAMPLES)  # pré-alloué
          self._idx = 0
          self._ready = False

      @micropython.viper
      def process(self, data: int) -> int:
          buf = ptr8(self._buf)
          idx = int(self._idx)
          buf[idx] = data & 0xFF
          self._idx = (idx + 1) % MAX_SAMPLES
          return data

  gc.collect()           # nettoyage avant usage
  sensor = Sensor()


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
7. TABLEAU RÉCAPITULATIF : CPYTHON vs MICROPYTHON
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Aspect            CPython                        MicroPython
  ────────────────  ─────────────────────────────  ──────────────────────────────
  Parser            PEG Parser (3.9+), AST séparé  Recursive descent, bytecode direct
  VM                Stack machine, 100+ opcodes    Stack machine, ~60 opcodes
  GC                Reference counting + cyclic GC Mark-and-sweep simple
  Mémoire objet     28+ octets par int             Optimisé, small int pool
  Strings           Intern pool flexible           QSTR en ROM
  Modules           Chargés en heap RAM            Frozen → ROM, 0 RAM
  Optimisation      Adaptive interpreter (3.11+)   @native, @viper, asm inline
  Débogage          dis, cProfile, tracemalloc     mem_info(), stack_use()
  GIL               Oui (3.13+ optionnel)          Non (single thread usuel)
  Cible             Desktop, serveur, cloud        MCU : ESP32, RP2040, STM32


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CE QUE VOUS DEVEZ RETENIR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  1. Votre code Python n'est pas "lu" : il est compilé en bytecode et exécuté
     par une VM à pile.

  2. Les variables locales (LOAD_FAST) sont toujours plus rapides que globales
     ou attributs.

  3. Sur CPython, le GIL bloque le vrai parallélisme CPU — utilisez multiprocessing.

  4. Sur MicroPython, la mémoire est votre ressource la plus précieuse
     — pré-allouez tout.

  5. dis, cProfile, mem_info() sont vos meilleurs amis pour optimiser
     en connaissance de cause.

================================================================================
```
