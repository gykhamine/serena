```text
========================================================================================
  BIBLE PYTHON DEV — INTROSPECTION · TYPES · TESTS · PARSING · OUTILS
  LÉGENDE : [meta] = métaprogrammation | [typ] = typing | [test] = tests
            [cli]  = ligne de commande  | [perf] = performance | [dbg]  = débogage
            [tok]  = tokenisation/AST   | [pkg]  = packaging
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [typ]  typing  —  Annotations de types                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Système d'annotations de types statiques pour Python
  POURQUOI     : Lisibilité, détection d'erreurs (mypy/pyright), IDE, documentation
  CONTEXTE     : Code de production, APIs, bibliothèques partagées

  IMPORTS :
    from typing import (
        Any, Union, Optional, Literal, Final, ClassVar,
        Callable, Iterator, Generator, AsyncGenerator,
        Awaitable, Coroutine, AsyncIterator,
        Type, TypeVar, Generic, Protocol, TypedDict,
        NamedTuple, overload, cast, no_type_check,
        get_type_hints, get_args, get_origin,
        TYPE_CHECKING, NewType, Annotated,
        ParamSpec, Concatenate, TypeAlias,
    )
    # Python 3.11+
    from typing import Self, Never, LiteralString, Unpack, TypeVarTuple, Required, NotRequired

  PRIMITIFS :
    x: int                                       Entier
    x: float                                     Flottant
    x: str                                       Chaîne
    x: bool                                      Booléen
    x: bytes                                     Octets
    x: None                                      None uniquement
    x: Any                                       N'importe quel type (désactive vérif)

  CONTENEURS :
    # Python 3.9+ : types natifs directement
    x: list[int]
    x: dict[str, int]
    x: tuple[int, str, float]                    Tuple hétérogène fixe
    x: tuple[int, ...]                           Tuple homogène de taille variable
    x: set[str]
    x: frozenset[int]
    x: list[dict[str, list[int]]]                Imbriqué

  OPTIONAL ET UNION :
    x: Optional[str]                             str | None (Python < 3.10)
    x: Union[int, str]                           (Python < 3.10)
    x: int | str | None                          Python 3.10+
    x: Literal['a', 'b', 'c']                    Valeurs exactes
    x: Final[int]                                Constante non réassignable
    x: ClassVar[int]                             Variable de classe (pas d'instance)

  CALLABLES :
    f: Callable[[int, str], bool]                (args) → retour
    f: Callable[..., bool]                       Args quelconques
    f: Callable[[], None]                        Pas d'args, retourne None

    P = ParamSpec('P')
    def décorateur(fn: Callable[P, int]) -> Callable[P, int]: ...

  SÉQUENCES GÉNÉRIQUES :
    x: Sequence[int]                             len + index
    x: Iterable[str]                             Tout itérable
    x: Iterator[int]
    x: Generator[int, None, None]                yield int, send None, return None
    x: AsyncIterator[int]
    x: AsyncGenerator[int, None]
    x: Awaitable[int]
    x: Coroutine[Any, Any, int]

  TYPEVAR :
    T = TypeVar('T')
    T = TypeVar('T', int, str)                   Contraint
    T = TypeVar('T', bound=int)                  Sous-type de int
    T_co  = TypeVar('T_co',  covariant=True)
    T_con = TypeVar('T_con', contravariant=True)

    def premier(lst: list[T]) -> T: ...

  GENERIC :
    from typing import Generic
    class Pile(Generic[T]):
        def __init__(self) -> None:
            self._items: list[T] = []
        def push(self, item: T) -> None: ...
        def pop(self) -> T: ...

  PROTOCOL (duck typing structurel) :
    from typing import Protocol, runtime_checkable

    class Sérialisable(Protocol):
        def to_dict(self) -> dict: ...

    @runtime_checkable
    class HasLen(Protocol):
        def __len__(self) -> int: ...

    isinstance(obj, HasLen)                      Fonctionne si @runtime_checkable

  TYPEDDICT :
    from typing import TypedDict

    class Utilisateur(TypedDict):
        nom: str
        age: int

    class Config(TypedDict, total=False):        Toutes clés optionnelles
        debug: bool
        port: int

    # Python 3.11+
    from typing import Required, NotRequired
    class Config(TypedDict, total=False):
        nom: Required[str]
        debug: NotRequired[bool]

  NAMEDTUPLE :
    from typing import NamedTuple
    class Point(NamedTuple):
        x: float
        y: float
        label: str = ''

    p = Point(1.0, 2.0)
    p._asdict()
    p._replace(x=3.0)

  NEWTYPE :
    UserId = NewType('UserId', int)
    user_id = UserId(42)                         int à l'exécution, distinct pour mypy

  ANNOTATED :
    from typing import Annotated
    x: Annotated[int, "min=0, max=100"]          Type + métadonnées arbitraires

  OVERLOAD :
    from typing import overload

    @overload
    def traiter(x: int) -> int: ...
    @overload
    def traiter(x: str) -> str: ...
    def traiter(x):                              Implémentation réelle
        return x * 2 if isinstance(x, int) else x.upper()

  SELF, NEVER, LITERALSTRING (Python 3.11+) :
    from typing import Self, Never, LiteralString, TypeAlias

    class Builder:
        def add(self, v: int) -> Self:           Retourne la même classe
            self.v = v
            return self

    def never() -> Never:                        Ne retourne jamais
        raise RuntimeError

    def safe_sql(q: LiteralString) -> None: ...  Seulement littéraux str

    Vecteur: TypeAlias = list[float]             Alias nommé (PEP 613)

  UTILITAIRES :
    get_type_hints(fn)                           Dict des annotations
    get_type_hints(fn, include_extras=True)      Avec Annotated
    get_args(Optional[int])                      (int, NoneType)
    get_args(list[int])                          (int,)
    get_origin(list[int])                        list
    get_origin(Union[int, str])                  typing.Union
    cast(int, valeur)                            Indication statique (no-op runtime)
    TYPE_CHECKING                                True uniquement pour mypy/pyright

    if TYPE_CHECKING:
        from module import ClasseLourde          Import uniquement pour annotations

  TYPING_EXTENSIONS :
    # pip install typing_extensions  → backport pour Python < 3.11
    from typing_extensions import (
        Self, Never, TypeAlias, ParamSpec, TypeGuard,
        dataclass_transform, override, final,
    )

    from typing_extensions import TypeGuard
    def est_str_list(lst: list) -> TypeGuard[list[str]]:
        return all(isinstance(x, str) for x in lst)

    from typing_extensions import override
    class Enfant(Parent):
        @override
        def méthode(self) -> None: ...          Signale explicitement une surcharge


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [typ]  dataclasses  —  Classes de données                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Génère __init__, __repr__, __eq__ et plus via décorateur
  POURQUOI     : Éliminer le boilerplate des classes de données
  CONTEXTE     : DTOs, configurations, value objects, modèles

    from dataclasses import (
        dataclass, field, fields, asdict, astuple,
        replace, make_dataclass, is_dataclass,
        KW_ONLY, InitVar, FrozenInstanceError, MISSING
    )

  DÉCORATEUR :
    @dataclass
    class Point:
        x: float
        y: float

    @dataclass(
        init=True,                               Générer __init__
        repr=True,                               Générer __repr__
        eq=True,                                 Générer __eq__
        order=False,                             Générer __lt__/__le__/__gt__/__ge__
        unsafe_hash=False,                       __hash__ même si eq=True
        frozen=False,                            Instances immuables
        match_args=True,                         Python 3.10+ : pattern matching
        kw_only=False,                           Python 3.10+ : keyword-only
        slots=False,                             Python 3.10+ : __slots__
        weakref_slot=False,                      Python 3.10+
    )
    class MaClasse: ...

  CHAMPS :
    @dataclass
    class Config:
        nom: str                                 Requis
        debug: bool = False                      Défaut scalaire
        tags: list[str] = field(default_factory=list)   Mutable (jamais list directement!)
        _cache: dict = field(default_factory=dict, repr=False)  Masqué dans repr
        id: int = field(default=0, compare=False)        Exclu de __eq__
        score: float = field(default=0.0, init=False)   Pas dans __init__
        password: str = field(repr=False)                Masqué dans repr

    field(
        default=MISSING,
        default_factory=MISSING,
        init=True,
        repr=True,
        hash=None,                               None = suivre eq
        compare=True,
        metadata=None,                           Dict arbitraire de métadonnées
        kw_only=False,                           Python 3.10+
    )

  POST-INIT :
    @dataclass
    class Rectangle:
        largeur: float
        hauteur: float
        aire: float = field(init=False)

        def __post_init__(self):
            self.aire = self.largeur * self.hauteur

    # InitVar : paramètre __init__ non stocké
    @dataclass
    class Nœud:
        valeur: int
        facteur: InitVar[float] = 1.0
        def __post_init__(self, facteur: float):
            self.valeur = int(self.valeur * facteur)

  KW_ONLY (Python 3.10+) :
    @dataclass
    class Requête:
        url: str
        _: KW_ONLY
        timeout: float = 30.0
        retry: int = 3

    Requête("https://ex.com", timeout=5.0)

  FROZEN :
    @dataclass(frozen=True)
    class Couleur:
        r: int; g: int; b: int

    hash(Couleur(255, 0, 0))                     Hashable → clé de dict, membre de set
    c.r = 0                                      → FrozenInstanceError

  UTILITAIRES :
    asdict(instance)                             → dict récursif
    asdict(instance, dict_factory=OrderedDict)
    astuple(instance)                            → tuple récursif
    replace(instance, x=10)                      Copie avec modifications
    fields(MaClasse)                             Tuple des Field
    fields(instance)                             Idem depuis instance
    is_dataclass(obj)                            True si dataclass ou instance
    make_dataclass('Point', ['x', 'y'])          Dynamique
    make_dataclass('Point', [('x', float), ('y', float, 0.0)])

  HÉRITAGE :
    @dataclass
    class Animal:
        nom: str
        âge: int = 0

    @dataclass
    class Chien(Animal):
        race: str = ''
    # Règle : champs sans défaut ne peuvent pas suivre ceux avec défaut


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [typ]  abc  —  Classes de base abstraites                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Définit des interfaces et méthodes abstraites
  POURQUOI     : Forcer l'implémentation dans les sous-classes, contrats explicites
  CONTEXTE     : Plugins, architectures hexagonales, frameworks

    from abc import ABC, ABCMeta, abstractmethod

    class Animal(ABC):
        @abstractmethod
        def parler(self) -> str: ...

        @property
        @abstractmethod
        def nom(self) -> str: ...

        @classmethod
        @abstractmethod
        def créer(cls) -> 'Animal': ...

        @staticmethod
        @abstractmethod
        def catégorie() -> str: ...

        def respirer(self) -> None:              Méthode concrète autorisée
            print("...")

    Animal()                                     → TypeError
    Animal.__abstractmethods__                   frozenset des méthodes abstraites

    # ABCMeta sans hériter de ABC
    class Interface(metaclass=ABCMeta):
        @abstractmethod
        def méthode(self): ...

    # register() : classe virtuelle (sans héritage)
    Animal.register(dict)
    isinstance({}, Animal)                       True

    # __subclasshook__ : personnaliser isinstance
    class Itérable(ABC):
        @classmethod
        def __subclasshook__(cls, C):
            if cls is Itérable:
                if any("__iter__" in B.__dict__ for B in C.__mro__):
                    return True
            return NotImplemented


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  functools  —  Outils fonctionnels                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
    import functools

  CACHE :
    @functools.lru_cache(maxsize=128)
    @functools.lru_cache(maxsize=None)
    @functools.cache                             Python 3.9+ (illimité)
    @functools.cached_property                  Propriété calculée une seule fois

    fn.cache_info()                              hits, misses, maxsize, currsize
    fn.cache_clear()
    fn.cache_parameters()
    fn.__wrapped__                               Fonction originale

    class Cercle:
        def __init__(self, r): self.r = r
        @functools.cached_property
        def aire(self):                          Stocké dans __dict__ à la 1ère lecture
            return 3.14159 * self.r ** 2

  PARTIAL :
    double = functools.partial(pow, exp=2)
    p = functools.partial(fn, arg1, kw=val)
    p.func, p.args, p.keywords               Accès aux composants
    functools.partialmethod(fn, arg)         Pour méthodes de classe

  WRAPS :
    @functools.wraps(fn)                         Préserver __name__, __doc__, __module__…
    functools.update_wrapper(wrapper, fn)        Manuel

  REDUCE :
    functools.reduce(lambda a, b: a + b, [1,2,3,4])   → 10
    functools.reduce(fn, itérable, valeur_initiale)

  COMPARAISON :
    @functools.total_ordering                    __eq__ + un → tous les comparateurs
    functools.cmp_to_key(cmp_fn)                 cmp(a,b) → key function

  SINGLEDISPATCH :
    @functools.singledispatch
    def traiter(x):
        return str(x)

    @traiter.register(int)
    def _(x): return x * 2

    @traiter.register(float)
    @traiter.register(complex)
    def _(x): return round(x, 2)

    traiter.dispatch(int)                        Implémentation pour int
    traiter.registry                             {type: fn}

    class Fmt:
        @functools.singledispatchmethod
        def fmt(self, x): return str(x)
        @fmt.register(int)
        def _(self, x): return f"{x:,}"


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  itertools  —  Itérateurs fonctionnels                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
    import itertools as it

  INFINIS :
    it.count(start=0, step=1)                    0, 1, 2… (infini)
    it.cycle([1,2,3])                            1,2,3,1,2,3… (infini)
    it.repeat(42)                                42,42,42… (infini)
    it.repeat(42, times=3)                       42,42,42 (fini)

  TERMINANTS :
    it.chain([1,2], [3,4])                       1,2,3,4
    it.chain.from_iterable([[1,2],[3,4]])         Aplatir un niveau
    it.islice(it_, stop)                         Premiers N éléments
    it.islice(it_, start, stop, step)
    it.compress([1,2,3], [1,0,1])                1,3 (filtre par booléen)
    it.filterfalse(pred, it_)                    Éléments où pred est False
    it.dropwhile(pred, it_)                      Sauter tant que pred=True
    it.takewhile(pred, it_)                      Prendre tant que pred=True
    it.starmap(fn, [(1,2),(3,4)])                fn(*args) pour chaque tuple
    it.accumulate([1,2,3,4])                     1,3,6,10 (somme cumulative)
    it.accumulate([1,2,3,4], op.mul)             1,2,6,24
    it.accumulate([1,2,3], initial=0)            0,1,3,6
    it.pairwise([1,2,3,4])                       (1,2),(2,3),(3,4)  Python 3.10+
    it.batched([1,2,3,4,5], 2)                   (1,2),(3,4),(5,)   Python 3.12+
    it.tee(it_, n=2)                             n copies indépendantes

  GROUPEMENT :
    it.groupby(données, key=lambda x: x['cat'])  Grouper par valeur consécutive
    for clé, groupe in it.groupby(données, key=fn):
        list(groupe)
    # Toujours trier avant groupby !

    it.zip_longest([1,2,3],[4,5], fillvalue=0)   (1,4),(2,5),(3,0)

  COMBINATOIRE :
    it.product([1,2],[3,4])                      (1,3),(1,4),(2,3),(2,4)
    it.product([1,2], repeat=3)
    it.permutations([1,2,3])                     Toutes les permutations
    it.permutations([1,2,3], r=2)
    it.combinations([1,2,3], r=2)                Sans répétition
    it.combinations_with_replacement([1,2,3], r=2)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  contextlib  —  Gestionnaires de contexte                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
    from contextlib import (
        contextmanager, asynccontextmanager,
        closing, nullcontext, suppress,
        redirect_stdout, redirect_stderr,
        ExitStack, AsyncExitStack,
        AbstractContextManager, chdir,
    )

    @contextmanager
    def géré(param):
        ressource = ouvrir(param)
        try:
            yield ressource
        finally:
            ressource.fermer()

    @asynccontextmanager
    async def géré_async(param):
        r = await ouvrir(param)
        try:
            yield r
        finally:
            await r.fermer()

    with closing(conn): ...                      Appelle .close()
    with nullcontext(): ...                      CM vide (placeholder)
    with nullcontext(val) as v: ...              Retourne val
    with suppress(FileNotFoundError, OSError):
        os.remove("fichier")

    import io
    with redirect_stdout(io.StringIO()) as buf:
        print("capturé")
    sortie = buf.getvalue()

    # ExitStack : empiler dynamiquement
    with ExitStack() as stack:
        fichiers = [stack.enter_context(open(f)) for f in liste]
        stack.callback(nettoyage)
        stack.push(cm)

    with chdir("/tmp"): ...                      Python 3.11+


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  weakref  —  Références faibles                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
    import weakref

    ref = weakref.ref(obj)
    obj_récupéré = ref()                         None si objet GCé
    weakref.proxy(obj)                           Proxy transparent
    weakref.proxy(obj, callback)                 Callback à la GC

    d = weakref.WeakValueDictionary()            Valeurs faibles (GC → suppression auto)
    d = weakref.WeakKeyDictionary()              Clés faibles
    s = weakref.WeakSet()

    fin = weakref.finalize(obj, callback, *args) Callback quand obj est GCé
    fin.alive                                    True si obj encore en vie
    fin()                                        Déclencher manuellement
    fin.detach()                                 Désactiver
    weakref.getweakrefcount(obj)
    weakref.getweakrefs(obj)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  inspect  —  Introspection Python                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
    import inspect

  TYPES :
    inspect.ismodule(obj)       inspect.isclass(obj)
    inspect.isfunction(obj)     inspect.ismethod(obj)
    inspect.isbuiltin(obj)      inspect.isgeneratorfunction(obj)
    inspect.iscoroutinefunction(obj)              inspect.isasyncgenfunction(obj)
    inspect.isgenerator(obj)    inspect.iscoroutine(obj)
    inspect.isawaitable(obj)    inspect.isframe(obj)
    inspect.iscode(obj)         inspect.isroutine(obj)
    inspect.isabstract(obj)

  SIGNATURE :
    sig = inspect.signature(fn)
    sig.parameters                               OrderedDict des paramètres
    sig.return_annotation
    sig.bind(*args, **kw)                        Lier des arguments
    sig.bind_partial(*args, **kw)

    for nom, p in sig.parameters.items():
        p.name, p.default, p.annotation, p.kind

    inspect.Parameter.POSITIONAL_ONLY            /
    inspect.Parameter.POSITIONAL_OR_KEYWORD      Normal
    inspect.Parameter.VAR_POSITIONAL             *args
    inspect.Parameter.KEYWORD_ONLY              Après *
    inspect.Parameter.VAR_KEYWORD                **kwargs
    inspect.Parameter.empty                      Pas de défaut

  SOURCE :
    inspect.getsource(obj)
    inspect.getsourcelines(obj)                  (lignes, n° première ligne)
    inspect.getsourcefile(obj)
    inspect.getfile(obj)
    inspect.getmodule(obj)

  MEMBRES :
    inspect.getmembers(obj)                      [(nom, val), …]
    inspect.getmembers(obj, inspect.isfunction)
    inspect.getmembers_static(obj)               Sans déclencher descripteurs
    inspect.getattr_static(obj, 'attr')
    inspect.getmro(cls)                          Method Resolution Order
    inspect.getdoc(obj)                          Docstring nettoyée
    inspect.getannotations(obj)                  Python 3.10+

  FRAMES :
    frame = inspect.currentframe()
    inspect.stack()                              Pile d'appels complète
    inspect.stack()[1]                           Appelant immédiat
    info = inspect.stack()[1]
    info.filename, info.lineno, info.function, info.code_context
    inspect.getouterframes(frame)
    inspect.getinnerframes(tb)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  types  —  Types Python dynamiques                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
    import types

    types.SimpleNamespace(x=1, y=2)              Objet avec attributs libres
    ns = types.SimpleNamespace()
    ns.a = 1
    ns.__dict__                                  {'a': 1}

    types.ModuleType('nom')                      Module dynamique
    types.FunctionType(code, globals_)           Fonction depuis objet code
    types.MethodType(fn, instance)               Lier fn à instance
    types.LambdaType                             Alias de FunctionType
    types.BuiltinFunctionType                    len, print…
    types.GeneratorType
    types.CoroutineType
    types.AsyncGeneratorType
    types.CodeType                               Objet code compilé
    types.FrameType                              Frame d'exécution
    types.TracebackType
    types.MappingProxyType({'a': 1})             Vue en lecture seule
    types.NoneType                               type(None)
    types.UnionType                              type(int | str)  Python 3.10+
    types.GenericAlias                           type(list[int])

    MaClasse = types.new_class(
        'MaClasse', (Base,), {'metaclass': Meta},
        lambda ns: ns.update({'attr': 42}))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  operator  —  Opérateurs comme fonctions                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
    import operator as op

    op.add(a,b)  op.sub(a,b)  op.mul(a,b)  op.truediv(a,b)
    op.floordiv(a,b)  op.mod(a,b)  op.pow(a,b)  op.matmul(a,b)
    op.neg(a)  op.pos(a)  op.abs(a)
    op.eq(a,b)  op.ne(a,b)  op.lt(a,b)  op.le(a,b)  op.gt(a,b)  op.ge(a,b)
    op.and_(a,b)  op.or_(a,b)  op.xor(a,b)  op.not_(a)
    op.lshift(a,b)  op.rshift(a,b)
    op.getitem(obj,k)  op.setitem(obj,k,v)  op.delitem(obj,k)
    op.contains(a,b)                             b in a
    op.concat(a,b)                               a + b pour séquences
    op.iadd(a,b)  op.isub(a,b)  op.imul(a,b)    +=, -=, *=

    # Key functions
    op.attrgetter('attr')                        obj.attr
    op.attrgetter('a.b.c')                       attribut imbriqué
    op.attrgetter('a','b')                       tuple (obj.a, obj.b)
    op.itemgetter(0)                             obj[0]
    op.itemgetter('clé')                         obj['clé']
    op.itemgetter(1,3)                           tuple (obj[1], obj[3])
    op.methodcaller('méthode')                   obj.méthode()
    op.methodcaller('méthode', arg)              obj.méthode(arg)

    sorted(données, key=op.itemgetter('score'))
    max(objets,   key=op.attrgetter('nom'))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tok]  ast  —  Arbre syntaxique abstrait                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Parser, inspecter et transformer du code Python
  POURQUOI     : Analyse statique, linters, transformations, génération de code
  CONTEXTE     : Outils de développement, macros, code generation

    import ast

  PARSING :
    tree = ast.parse(source)                     mode='exec' (défaut)
    tree = ast.parse(source, mode='eval')        Expression
    tree = ast.parse(source, mode='single')      Déclaration interactive
    tree = ast.parse(source, filename="f.py", type_comments=True)

  INSPECTION :
    ast.dump(tree, indent=2)                     Représentation texte
    ast.unparse(tree)                            AST → code source  Python 3.9+
    ast.fix_missing_locations(tree)              Remplir lineno/col_offset
    ast.copy_location(nouveau, ancien)
    ast.increment_lineno(tree, n=1)
    ast.walk(tree)                               Itérer sur tous les nœuds

  NOEUDS COURANTS :
    ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef
    ast.Return, ast.Assign, ast.AugAssign, ast.AnnAssign
    ast.For, ast.AsyncFor, ast.While, ast.If, ast.With, ast.AsyncWith
    ast.Try, ast.TryStar (Python 3.11+), ast.Raise, ast.Assert
    ast.Import, ast.ImportFrom
    ast.Expr, ast.Call, ast.Attribute, ast.Subscript
    ast.Name, ast.Constant, ast.Starred
    ast.List, ast.Tuple, ast.Set, ast.Dict
    ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare
    ast.Lambda, ast.IfExp, ast.JoinedStr (f-string)
    ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp
    ast.Yield, ast.YieldFrom, ast.Await
    ast.Match, ast.match_case (Python 3.10+)

  VISITEUR (lecture seule) :
    class Collecteur(ast.NodeVisitor):
        def __init__(self):
            self.fonctions = []
        def visit_FunctionDef(self, node):
            self.fonctions.append((node.name, node.lineno))
            self.generic_visit(node)             Continuer dans les enfants

    v = Collecteur()
    v.visit(tree)
    print(v.fonctions)

  TRANSFORMATEUR (modification) :
    class Transformateur(ast.NodeTransformer):
        def visit_Constant(self, node):
            if isinstance(node.value, str):
                return ast.Constant(value=node.value.upper())
            return node

        def visit_FunctionDef(self, node):
            self.generic_visit(node)
            node.name = "pfx_" + node.name
            return node

    nouveau = Transformateur().visit(tree)
    ast.fix_missing_locations(nouveau)
    code = compile(nouveau, "<ast>", "exec")
    exec(code)

  UTILITAIRES :
    ast.literal_eval("{'a':1,'b':[1,2]}")        Évaluer littéraux sûrement
    ast.get_docstring(node)                      Docstring d'un Module/Class/FunctionDef
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for alias in n.names:
                print(alias.name)

  ASTTOKENS (pip install asttokens) :
    import asttokens
    atok = asttokens.ASTTokens(source, parse=True)
    atok.get_text(node)                          Code source d'un nœud
    atok.get_text_range(node)                    (start, end) dans la source
    first_token, last_token = atok.get_tokens(node)

  EXECUTING (pip install executing) :
    import executing
    exec_obj = executing.Source.executing(frame)
    node = exec_obj.node                         Nœud AST en cours d'exécution
    source = exec_obj.source                     Objet Source
    # Utilisé par rich/devtools/pytest pour afficher des expressions
    # "assert x == 42" → "assert utilisateur.id == 42"


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tok]  tokenize & token  —  Tokenisation de code Python                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Découpe du code Python en tokens (niveau lexical)
  POURQUOI     : Formateurs, colorisation, outils de refactoring
  CONTEXTE     : Avant le parsing AST, travailler sur les commentaires/espaces blancs

    import tokenize, token, io

    source = "x = 1 + 2\n"
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    for tok in tokens:
        print(tok)
        tok.type                                 Code numérique du token
        tok.string                               Valeur du token
        tok.start                                (ligne, colonne) début
        tok.end                                  (ligne, colonne) fin
        tok.line                                 Ligne source complète
        token.tok_name[tok.type]                 Nom lisible ('NAME', 'NUMBER'…)

    tokenize.generate_tokens(readline)           Générateur de tokens (texte)
    tokenize.tokenize(readline)                  Générateur (bytes, détecte l'encodage)
    tokenize.detect_encoding(readline)           Retourne l'encodage déclaré

    # Types de tokens courants
    token.NAME                                   Identifiant ou mot-clé
    token.NUMBER                                 Littéral numérique
    token.STRING                                 Littéral chaîne
    token.OP                                     Opérateur/ponctuation
    token.COMMENT                                Commentaire (# ...)
    token.NEWLINE                                Fin de ligne logique
    token.NL                                     Fin de ligne non logique
    token.INDENT                                 Indentation
    token.DEDENT                                 Désindentation
    token.ENCODING                               Déclaration d'encodage
    token.ENDMARKER                              Fin du fichier
    token.ERRORTOKEN                             Token invalide

    # Reconstruire le source depuis les tokens
    tokenize.untokenize(tokens)                  bytes
    tokenize.untokenize([(type, string), ...])

    # keyword : liste des mots-clés Python
    import keyword
    keyword.kwlist                               Liste complète des mots-clés
    keyword.iskeyword('for')                     True
    keyword.issoftkeyword('match')               True  Python 3.12+
    keyword.softkwlist                           ['match', 'case', 'type', '_']


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tok]  dis & opcode  —  Bytecode Python                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
    import dis, opcode

    dis.dis(fn)                                  Désassembler une fonction
    dis.dis(code_source_str)
    dis.dis(MaClasse)                            Toutes les méthodes
    dis.code_info(fn)                            Informations code
    dis.show_code(fn)
    instructions = list(dis.get_instructions(fn))
    for i in dis.get_instructions(fn):
        i.opname, i.opcode, i.argval, i.offset, i.starts_line

    dis.stack_effect(opcode_num, oparg)          Effet net sur la pile
    dis.findlinestarts(code)                     (offset, lineno)
    dis.findlabels(code)                         Offsets des sauts

    # opcode
    opcode.opmap['LOAD_FAST']                    Nom → numéro
    opcode.opname[116]                           Numéro → nom
    opcode.HAVE_ARGUMENT                         Opcode à partir duquel il y a argument
    opcode.hasjrel                               Opcodes à saut relatif
    opcode.hasjabs                               Opcodes à saut absolu
    opcode.haslocal                              Opcodes accès variable locale
    opcode.hascompare                            Opcodes de comparaison

    # Opcodes fréquents
    # LOAD_FAST, LOAD_GLOBAL, LOAD_CONST, LOAD_ATTR
    # STORE_FAST, STORE_GLOBAL, STORE_ATTR
    # CALL (3.11+), RETURN_VALUE, RETURN_CONST (3.12+)
    # BINARY_OP (3.11+), COMPARE_OP
    # GET_ITER, FOR_ITER, JUMP_FORWARD
    # BUILD_LIST, BUILD_DICT, BUILD_TUPLE, BUILD_SET
    # MAKE_FUNCTION, RESUME


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tok]  linecache & symtable  —  Source et symboles                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  LINECACHE :
    import linecache
    linecache.getline("fichier.py", 42)          Ligne 42 (avec \n)
    linecache.getlines("fichier.py")             Toutes les lignes
    linecache.clearcache()                       Vider le cache
    linecache.checkcache("fichier.py")           Invalider si modifié
    linecache.updatecache("fichier.py")          Recharger

  SYMTABLE :
    import symtable
    table = symtable.symtable(source, "fichier.py", "exec")
    table.get_name()                             Nom ('top')
    table.get_type()                             'module', 'class', 'function'
    table.get_symbols()                          Liste des symboles
    table.get_children()                         Sous-tables (fonctions, classes)
    sym = table.lookup('variable')
    sym.get_name()
    sym.is_assigned()
    sym.is_referenced()
    sym.is_global()
    sym.is_local()
    sym.is_free()
    sym.is_imported()
    sym.is_parameter()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tok]  Parseurs tiers  —  lark, pyparsing, ply, parso, grako                      │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── LARK (pip install lark) ──────────────────────────────────────────────────────
  DESCRIPTION  : Parseur moderne avec grammaires EBNF, Earley ou LALR(1)
  POURQUOI     : DSLs, langages de configuration, protocoles texte
  CONTEXTE     : Alternative moderne à ply/pyparsing, syntaxe très lisible

    from lark import Lark, Transformer, v_args

    grammaire = """
        start: expr
        expr:  expr "+" term   -> add
             | expr "-" term   -> sub
             | term
        term:  term "*" atom   -> mul
             | atom
        atom:  NUMBER          -> num
             | "(" expr ")"
        %import common.NUMBER
        %import common.WS_INLINE
        %ignore WS_INLINE
    """

    parser = Lark(grammaire)
    parser = Lark(grammaire, parser='earley')    Earley (ambigu, lent)
    parser = Lark(grammaire, parser='lalr')      LALR(1) (rapide, défaut)
    parser = Lark(grammaire, parser='cyk')       CYK
    parser = Lark(grammaire, lexer='auto')
    parser = Lark(grammaire, ambiguity='resolve')
    parser = Lark.open("grammaire.lark")         Depuis fichier

    tree = parser.parse("1 + 2 * 3")
    print(tree.pretty())

    # Transformer : convertir l'arbre en valeur
    class Calc(Transformer):
        def num(self, args):   return int(args[0])
        def add(self, args):   return args[0] + args[1]
        def sub(self, args):   return args[0] - args[1]
        def mul(self, args):   return args[0] * args[1]

    résultat = Calc().transform(tree)

    # Directives grammaire courantes
    # %import common.NUMBER, SIGNED_NUMBER, FLOAT
    # %import common.CNAME (identifiant C)
    # %import common.ESCAPED_STRING
    # %import common.WS, WS_INLINE, NEWLINE
    # %ignore WS
    # ?règle : inline (ne pas créer de nœud)
    # !règle : garder les tokens
    # règle: alt1 | alt2   -> alias (renommer)
    # TOKEN: /regex/

  ── PYPARSING (pip install pyparsing) ────────────────────────────────────────────
  DESCRIPTION  : Parsing déclaratif en Python pur, sans grammaire séparée
  POURQUOI     : Grammaires simples à moyennes, prototypage rapide
  CONTEXTE     : Formats de fichiers, expressions, données structurées

    import pyparsing as pp

    # Tokens de base
    pp.Word(pp.alphas)                           Mot de lettres
    pp.Word(pp.alphanums + '_')                  Identifiant
    pp.Keyword("if")                             Mot-clé exact
    pp.Literal("(")                              Littéral exact
    pp.CaselessLiteral("HTTP")                   Insensible à la casse
    pp.Regex(r'\d+\.\d+')                        Expression régulière
    pp.QuotedString('"')                         Chaîne entre guillemets
    pp.QuotedString("'", escChar='\\')
    pp.restOfLine                                Reste de la ligne
    pp.Empty()                                   Correspond toujours (epsilon)
    pp.NoMatch()                                 Ne correspond jamais

    # Combinateurs
    a + b                                        Séquence (And)
    a | b                                        Prioritaire (Or)
    a ^ b                                        Le plus long (MatchFirst)
    ~a                                           Négation (NotAny)
    pp.Opt(a)                                    Optionnel (0 ou 1)
    pp.ZeroOrMore(a)                             0 ou N
    pp.OneOrMore(a)                              1 ou N
    pp.Group(a)                                  Regrouper en liste
    pp.Suppress(a)                               Parser mais ignorer
    pp.And([a, b, c])                            Séquence explicite
    pp.FollowedBy(a)                             Lookahead positif
    pp.NotAny(a)                                 Lookahead négatif
    pp.SkipTo(a)                                 Sauter jusqu'à a
    pp.Combine(a + b)                            Fusionner en une seule chaîne
    pp.delimitedList(expr, delim=',')            a, b, c

    # Nommage et actions
    expr('nom')                                  Nommer le résultat
    expr.set_results_name('nom')
    expr.set_parse_action(fn)                    Transformer le résultat
    expr.add_parse_action(fn)

    # Parsing
    résultat = expr.parseString(texte)           Depuis le début (+ fin ignorée)
    résultat = expr.parseString(texte, parseAll=True)  Doit consommer tout
    résultat = expr.searchString(texte)          Toutes les occurrences
    résultat = expr.scanString(texte)            Itérer (tokens, début, fin)
    résultat = expr.transformString(texte)       Remplacer les occurrences

    # Résultats
    résultat.asList()
    résultat.asDict()
    résultat['nom']                              Accès nommé

    # Récursion
    expr = pp.Forward()
    expr <<= valeur | (pp.Suppress('(') + expr + pp.Suppress(')'))

    # Exemple : expression arithmétique
    entier = pp.Word(pp.nums).setParseAction(lambda t: int(t[0]))
    op     = pp.oneOf('+ - * /')
    calcul = entier + pp.ZeroOrMore(op + entier)

  ── PLY (pip install ply) ────────────────────────────────────────────────────────
  DESCRIPTION  : Lex + Yacc Python (LALR(1))
  POURQUOI     : Parseurs haute performance, grammaires complexes
  CONTEXTE     : Compilateurs, interpréteurs, analyseurs de protocoles

    import ply.lex as lex
    import ply.yacc as yacc

    # Lexer
    tokens = ('NUMBER', 'PLUS', 'MINUS', 'TIMES', 'DIVIDE', 'LPAREN', 'RPAREN')

    t_PLUS   = r'\+'
    t_MINUS  = r'-'
    t_TIMES  = r'\*'
    t_DIVIDE = r'/'
    t_LPAREN = r'\('
    t_RPAREN = r'\)'
    t_ignore = ' \t'

    def t_NUMBER(t):
        r'\d+'
        t.value = int(t.value)
        return t

    def t_error(t):
        t.lexer.skip(1)

    lexer = lex.lex()
    lexer.input("1 + 2 * 3")
    for tok in lexer:
        print(tok.type, tok.value)

    # Parser
    precedence = (
        ('left', 'PLUS', 'MINUS'),
        ('left', 'TIMES', 'DIVIDE'),
    )

    def p_expr_binop(p):
        '''expr : expr PLUS expr
                | expr MINUS expr
                | expr TIMES expr
                | expr DIVIDE expr'''
        if   p[2] == '+': p[0] = p[1] + p[3]
        elif p[2] == '-': p[0] = p[1] - p[3]
        elif p[2] == '*': p[0] = p[1] * p[3]
        elif p[2] == '/': p[0] = p[1] / p[3]

    def p_expr_num(p):
        'expr : NUMBER'
        p[0] = p[1]

    def p_error(p):
        print(f"Erreur de syntaxe: {p}")

    parser = yacc.yacc()
    résultat = parser.parse("1 + 2 * 3")

  ── PARSO (pip install parso) ────────────────────────────────────────────────────
  DESCRIPTION  : Parseur Python robuste (base de jedi), tolère les erreurs
  POURQUOI     : Parser du code Python incomplet ou avec erreurs
  CONTEXTE     : IDEs, autocomplétion, refactoring en temps réel

    import parso

    module = parso.parse("def fn(x):\n    return x + 1\n")
    module = parso.parse(source, version="3.11")
    module.children                              Enfants du nœud
    module.type                                  Type du nœud
    tree = parso.parse(source, error_recovery=True)

    # Parcours
    for node in module.children:
        print(node.type, repr(node.value if hasattr(node,'value') else ''))

    # Utilisé par jedi
    import jedi
    script = jedi.Script("import os\nos.pa")
    completions = script.complete(1, 14)
    for c in completions:
        print(c.name, c.type, c.docstring())

    # Analyse statique
    names = script.goto(1, 10)
    refs  = script.get_references(1, 10)
    sigs  = script.get_signatures(1, 10)
    hover = script.infer(1, 10)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [cli]  argparse  —  Arguments en ligne de commande                                │
└────────────────────────────────────────────────────────────────────────────────────┘
    import argparse, pathlib

    parser = argparse.ArgumentParser(
        prog='outil',
        description='Description',
        epilog='Texte de fin',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        add_help=True,
        exit_on_error=False,                     Python 3.9+
    )

  ARGUMENTS POSITIONNELS :
    parser.add_argument('fichier')
    parser.add_argument('fichiers', nargs='+')   Un ou plusieurs
    parser.add_argument('fichiers', nargs='*')   Zéro ou plusieurs
    parser.add_argument('fichiers', nargs='?')   Zéro ou un
    parser.add_argument('fichiers', nargs=3)     Exactement 3
    parser.add_argument('fichiers', nargs=argparse.REMAINDER)

  OPTIONS :
    parser.add_argument('-v', '--verbose', action='store_true')
    parser.add_argument('-q', '--quiet',   action='store_false')
    parser.add_argument('-n', '--count',   action='count', default=0)
    parser.add_argument('--port',   type=int, default=8080)
    parser.add_argument('--host',   type=str, default='localhost')
    parser.add_argument('--fmt',    choices=['json','csv','xml'])
    parser.add_argument('--out', '-o', metavar='FICHIER')
    parser.add_argument('--flag',   action='store_const', const=42)
    parser.add_argument('--items',  nargs='+', type=int)
    parser.add_argument('--add',    action='append', default=[])
    parser.add_argument('--version', action='version', version='1.0')
    parser.add_argument('--debug',  action=argparse.BooleanOptionalAction)  # 3.9+
    parser.add_argument('--path',   type=pathlib.Path)
    parser.add_argument('--in',     type=argparse.FileType('r'))

  PARAMÈTRES :
    dest='nom'           required=True          help='...'
    metavar='N'          default=None           choices=[...]

  GROUPES :
    grp = parser.add_argument_group('Avancé')
    grp.add_argument('--timeout', type=int)

    mutex = parser.add_mutually_exclusive_group(required=True)
    mutex.add_argument('--verbose', action='store_true')
    mutex.add_argument('--quiet',   action='store_true')

  SOUS-COMMANDES :
    sub = parser.add_subparsers(dest='cmd', required=True)
    p_init = sub.add_parser('init', help='Initialiser')
    p_init.add_argument('nom')
    p_init.set_defaults(func=cmd_init)
    p_run  = sub.add_parser('run')
    p_run.set_defaults(func=cmd_run)

    args = parser.parse_args()
    args.func(args)

  PARSING :
    args = parser.parse_args()
    args = parser.parse_args(['--port','9090'])
    args, reste = parser.parse_known_args()
    vars(args)                                   Dict des arguments

  TYPES CUSTOM :
    def port_valide(val):
        n = int(val)
        if not 1 <= n <= 65535:
            raise argparse.ArgumentTypeError(f"Port invalide: {n}")
        return n
    parser.add_argument('--port', type=port_valide)

  ARGCOMPLETE :
    import argcomplete
    argcomplete.autocomplete(parser)             Avant parse_args()
    # eval "$(register-python-argcomplete mon_script)"


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [test]  unittest & mock  —  Tests unitaires                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
    import unittest

  STRUCTURE :
    class TestFn(unittest.TestCase):
        @classmethod
        def setUpClass(cls):    cls.conn = ouvrir()    Une fois
        @classmethod
        def tearDownClass(cls): cls.conn.fermer()
        def setUp(self):        self.data = [1,2,3]    Avant chaque test
        def tearDown(self):     pass
        def test_xxx(self): ... Doit commencer par test_

  ASSERTIONS :
    self.assertEqual(a, b)              self.assertNotEqual(a, b)
    self.assertTrue(x)                  self.assertFalse(x)
    self.assertIs(a, b)                 self.assertIsNot(a, b)
    self.assertIsNone(x)                self.assertIsNotNone(x)
    self.assertIn(a, b)                 self.assertNotIn(a, b)
    self.assertIsInstance(obj, cls)     self.assertNotIsInstance(obj, cls)
    self.assertRaises(Exc, fn, *args)
    self.assertRaisesRegex(Exc, regex, fn)
    self.assertWarns(Warning, fn, *args)
    self.assertAlmostEqual(a, b, places=7)
    self.assertAlmostEqual(a, b, delta=0.001)
    self.assertGreater(a,b)  self.assertLess(a,b)
    self.assertGreaterEqual(a,b)  self.assertLessEqual(a,b)
    self.assertMultiLineEqual(a, b)
    self.assertListEqual(a,b)  self.assertDictEqual(a,b)
    self.assertSetEqual(a,b)  self.assertCountEqual(a,b)
    self.assertRegex(text, re)  self.assertNotRegex(text, re)
    self.assertLogs(logger, level='INFO')        Context manager
    self.fail("message")

    with self.assertRaises(ValueError) as ctx:
        int('abc')
    print(ctx.exception)

  DÉCORATEURS :
    @unittest.skip("raison")
    @unittest.skipIf(condition, "raison")
    @unittest.skipUnless(condition, "raison")
    @unittest.expectedFailure

  MOCK :
    from unittest.mock import Mock, MagicMock, AsyncMock, patch, call, ANY, create_autospec

    m = Mock()
    m = Mock(return_value=42)
    m = Mock(side_effect=Exception("err"))
    m = Mock(side_effect=[1,2,3])                Valeurs successives
    m = MagicMock()                              Méthodes magiques (__len__…)
    m = AsyncMock()                              Coroutine

    m.méthode(1,2)
    m.méthode.assert_called()
    m.méthode.assert_called_once()
    m.méthode.assert_called_with(1,2)
    m.méthode.assert_called_once_with(1,2)
    m.méthode.assert_any_call(1,2)
    m.méthode.assert_not_called()
    m.méthode.call_count
    m.méthode.call_args
    m.méthode.call_args_list

    call(1,2)                                    Représenter un appel
    ANY                                          Correspond à n'importe quoi

    @patch('module.os.path.exists')
    def test_fn(self, mock_exists):
        mock_exists.return_value = True

    with patch('module.fn') as mock_fn:
        mock_fn.return_value = 42
        code_testé()
        mock_fn.assert_called_once()

    patch.object(obj, 'attr', nouvelle_val)
    patch.dict(dico, {'clé': 'val'})
    patch.dict(os.environ, {'VAR': 'val'})
    create_autospec(MaClasse)                    Mock avec la vraie signature

  EXÉCUTION :
    unittest.main()
    unittest.main(verbosity=2)
    loader = unittest.TestLoader()
    suite  = loader.loadTestsFromTestCase(TestFn)
    suite  = loader.discover('tests/')
    unittest.TextTestRunner(verbosity=2).run(suite)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [test]  doctest  —  Tests dans les docstrings                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
    import doctest

    def additionner(a, b):
        """
        >>> additionner(1, 2)
        3
        >>> additionner(-1, 1)
        0
        """
        return a + b

    doctest.testmod()
    doctest.testmod(verbose=True)
    doctest.testfile("tests.txt")
    doctest.run_docstring_examples(fn, globals())

    # Intégration unittest
    suite = doctest.DocTestSuite(module)
    suite = doctest.DocFileSuite("readme.txt")
    unittest.TextTestRunner().run(suite)

    # Directives dans les tests
    # >>> expr  # doctest: +NORMALIZE_WHITESPACE
    # >>> expr  # doctest: +SKIP
    # >>> expr  # doctest: +ELLIPSIS    (... correspond à n'importe quoi)
    # >>> expr  # doctest: +IGNORE_EXCEPTION_DETAIL


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [dbg]  traceback & warnings  —  Tracebacks et avertissements                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  TRACEBACK :
    import traceback

    traceback.print_exc()                        Traceback courant sur stderr
    traceback.print_exc(file=sys.stdout)
    traceback.format_exc()                       Traceback courant en str
    traceback.print_exception(type, val, tb)
    traceback.format_exception(type, val, tb)
    traceback.format_tb(tb)                      Formater seulement le tb
    traceback.extract_tb(tb)                     StackSummary
    traceback.extract_stack()                    Pile courante
    traceback.print_stack()
    traceback.walk_tb(tb)                        Itérer (frame, lineno)

    te = traceback.TracebackException.from_exception(exc)
    ''.join(te.format())
    te.exc_type
    te.__cause__                                 raise X from Y
    te.__context__                               raise X dans except
    te.__notes__                                 Python 3.11+ add_note()

  WARNINGS :
    import warnings

    warnings.warn("Message", DeprecationWarning)
    warnings.warn("Message", UserWarning, stacklevel=2)  Pointer vers l'appelant

    # Catégories
    UserWarning, DeprecationWarning, PendingDeprecationWarning
    SyntaxWarning, RuntimeWarning, FutureWarning
    ImportWarning, UnicodeWarning, ResourceWarning

    # Filtres
    warnings.filterwarnings('ignore')
    warnings.filterwarnings('error')             Convertir en exception
    warnings.filterwarnings('ignore', category=DeprecationWarning)
    warnings.filterwarnings('once')
    warnings.filterwarnings('always')
    warnings.simplefilter('ignore')
    warnings.resetwarnings()

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        code_avec_warnings()

    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        code_testé()
    print(w[0].category, w[0].message)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [perf]  cProfile · pstats · tracemalloc  —  Profilage                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  CPROFILE :
    import cProfile, pstats

    # CLI
    # python -m cProfile -s cumulative script.py
    # python -m cProfile -o sortie.prof script.py

    pr = cProfile.Profile()
    pr.enable()
    code_à_profiler()
    pr.disable()
    pr.print_stats(sort='cumulative')
    pr.dump_stats('sortie.prof')

    with cProfile.Profile() as pr:
        code()
    pr.print_stats(sort='cumulative')

    stats = pstats.Stats(pr)
    stats.strip_dirs()
    stats.sort_stats('cumulative')               Temps total (+ enfants)
    stats.sort_stats('tottime')                  Temps propre
    stats.sort_stats('calls')
    stats.print_stats()
    stats.print_stats(10)                        Top 10
    stats.print_stats('module')                  Filtré par nom
    stats.print_callers('fn')
    stats.print_callees('fn')
    stats.add('autre.prof')                      Fusionner

    # Colonnes : ncalls tottime percall cumtime percall

  TRACEMALLOC :
    import tracemalloc

    tracemalloc.start(25)                        25 frames de traceback (défaut 1)
    code_à_analyser()
    snapshot = tracemalloc.take_snapshot()
    tracemalloc.stop()

    top = snapshot.statistics('lineno')          Par ligne
    top = snapshot.statistics('filename')        Par fichier
    top = snapshot.statistics('traceback')       Traceback complet
    for stat in top[:10]:
        print(stat)                              fichier:ligne: taille blocs

    snap1 = tracemalloc.take_snapshot()
    code()
    snap2 = tracemalloc.take_snapshot()
    diff  = snap2.compare_to(snap1, 'lineno')
    for stat in diff[:5]:
        print(stat)

    tracemalloc.get_traced_memory()              (courant_octets, pic_octets)
    tracemalloc.get_peak()                       Pic depuis start()
    tracemalloc.reset_peak()
    tracemalloc.is_tracing()

  TRACE (exécution ligne par ligne) :
    import trace
    # python -m trace --trace script.py
    # python -m trace --count  script.py        Compter les exécutions
    # python -m trace --listfuncs script.py     Lister les fonctions appelées

    t = trace.Trace(count=True, trace=False)
    t.run('fn()')
    résultats = t.results()
    résultats.write_results(show_missing=True, coverdir='.')


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [dbg]  pdb · bdb · debugpy  —  Débogage                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  PDB :
    import pdb

    breakpoint()                                 Point d'arrêt (Python 3.7+, recommandé)
    pdb.set_trace()                              Ancien style
    pdb.run('fn()')
    pdb.runcall(fn, *args)
    pdb.pm()                                     Post-mortem
    # python -m pdb script.py

    # Commandes interactives :
    # h / help [cmd]      Aide
    # l / list            Afficher le source
    # ll / longlist       Tout le corps de la fonction
    # n / next            Ligne suivante (sans entrer)
    # s / step            Ligne suivante (avec entrée)
    # r / return          Jusqu'au return
    # c / continue        Jusqu'au prochain break
    # u / up              Remonter dans la pile
    # d / down            Descendre dans la pile
    # b [ligne|fn]        Breakpoint
    # b fichier:ligne
    # b fn, condition     Breakpoint conditionnel
    # cl [numéro]         Supprimer breakpoint
    # w / where           Pile courante
    # p expr              Afficher
    # pp expr             Afficher (pprint)
    # a / args            Arguments de la fonction
    # q / quit            Quitter
    # j / jump ligne      Sauter à la ligne
    # display expr        Surveiller une expression
    # interact            Shell interactif dans le contexte
    # retval              Valeur de retour

    # Variables d'environnement
    # PYTHONBREAKPOINT=0              Désactiver breakpoint()
    # PYTHONBREAKPOINT=module.fn      Breakpoint custom
    # PYTHONINSPECT=1                 Rester interactif après exécution

  BDB (base du débogueur) :
    import bdb

    class MonDébogueur(bdb.Bdb):
        def user_line(self, frame):              Appelé à chaque ligne
            print(f"Ligne {frame.f_lineno}")
        def user_call(self, frame, args):        Appelé à l'entrée d'une fonction
            pass
        def user_return(self, frame, valeur):    Appelé au return
            pass
        def user_exception(self, frame, exc):   Appelé sur exception
            pass

    db = MonDébogueur()
    db.run('fn()')

  DEBUGPY (pip install debugpy) :
    import debugpy
    # Attacher VS Code sur ce port
    debugpy.listen(5678)
    debugpy.wait_for_client()                    Bloquer jusqu'à connexion
    debugpy.breakpoint()                         Point d'arrêt VS Code
    # launch.json : { "request": "attach", "port": 5678 }


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  importlib & pkgutil  —  Import dynamique et packages                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  IMPORTLIB :
    import importlib

    module = importlib.import_module('os.path')
    module = importlib.import_module('.sous', package='mon_pkg')
    importlib.reload(module)
    importlib.invalidate_caches()

    spec = importlib.util.spec_from_file_location("nom", "/chemin/module.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    importlib.util.find_spec("numpy")            None si non installé

    # Ressources (Python 3.9+)
    from importlib.resources import files
    texte  = files('mon_pkg').joinpath('data.json').read_text()
    octets = files('mon_pkg').joinpath('img.png').read_bytes()

  PKGUTIL :
    import pkgutil

    pkgutil.iter_modules()                       Itérer sur tous les modules installés
    pkgutil.iter_modules(['chemin/'])            Dans un dossier spécifique
    for info in pkgutil.iter_modules():
        info.name, info.ispkg

    pkgutil.get_data('mon_pkg', 'data/fichier.txt')   Lire ressource d'un package

  RUNPY :
    import runpy
    runpy.run_module('mon_module')               Exécuter comme __main__
    runpy.run_module('mon_module', run_name='__main__', alter_sys=True)
    runpy.run_path('/chemin/script.py')
    runpy.run_path('/chemin/script.py', run_name='__main__')

  MODULEFINDER :
    import modulefinder
    finder = modulefinder.ModuleFinder()
    finder.run_script('script.py')
    for nom, mod in finder.modules.items():
        print(nom, mod.__file__)
    finder.report()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  builtins, atexit, copyreg  —  Bases Python                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  BUILTINS :
    import builtins
    builtins.print("remplacé")                   Accéder aux builtins explicitement
    # Surcharger un builtin (temporairement) :
    import builtins as __builtins__
    _original_print = print
    builtins.print = lambda *a, **kw: None       Silencieux
    # Restaurer :
    builtins.print = _original_print
    dir(builtins)                                Tous les noms builtin

  ATEXIT :
    import atexit

    atexit.register(fn)                          Appeler fn à la fin
    atexit.register(fn, arg1, arg2)
    atexit.register(fn, kw=val)
    atexit.unregister(fn)                        Supprimer
    # Les fonctions sont appelées dans l'ordre LIFO
    # Pas appelé si os._exit() ou signal fatal

    @atexit.register
    def nettoyage():
        print("Au revoir")

  COPYREG :
    import copyreg, pickle

    # Enregistrer une fonction de réduction pour pickle
    def réduire_objet(obj):
        return (type(obj), (obj.valeur,))

    copyreg.pickle(MonType, réduire_objet)
    copyreg.dispatch_table                       Dict {type: fn_réduction}

    # Constructor : pour les types créés avec reduce()
    copyreg.constructor(fn_constructeur)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  io & reprlib  —  Streams et représentations                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  IO :
    import io

    buf = io.StringIO()                          Buffer texte en mémoire
    buf = io.StringIO("contenu initial")
    buf.write("texte")
    buf.getvalue()                               Tout le contenu (indépendant du curseur)
    buf.seek(0)                                  Retour au début
    buf.read(), buf.readline()
    buf.tell(), buf.truncate()
    buf.close()

    buf = io.BytesIO()                           Buffer binaire
    buf = io.BytesIO(b"données")
    buf.write(b"\x00\x01")
    buf.getvalue()

    io.TextIOWrapper(bin_stream, encoding='utf-8')  Wrapper texte
    io.BufferedReader(raw), io.BufferedWriter(raw)
    io.BufferedRandom(raw)

    isinstance(f, io.IOBase)
    isinstance(f, io.TextIOBase)
    f.readable(), f.writable(), f.seekable()

  REPRLIB :
    import reprlib
    reprlib.repr([1]*1000)                       '[1, 1, 1, 1, 1, 1, ...]'
    r = reprlib.Repr()
    r.maxlist    = 6                             Max éléments dans liste
    r.maxstring  = 30                            Max chars dans str
    r.maxdict    = 4
    r.maxother   = 30
    r.repr(objet)                                Représentation tronquée


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pkg]  setuptools · venv · pip  —  Packaging et environnements                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  SETUPTOOLS (pyproject.toml recommandé) :
    # pyproject.toml
    # [build-system]
    # requires = ["setuptools>=68", "wheel"]
    # build-backend = "setuptools.backends.legacy:build"
    #
    # [project]
    # name = "mon-paquet"
    # version = "1.0.0"
    # description = "Description courte"
    # readme = "README.md"
    # requires-python = ">=3.10"
    # license = {text = "MIT"}
    # authors = [{name="Auteur", email="a@b.com"}]
    # dependencies = ["requests>=2.28", "numpy"]
    # [project.optional-dependencies]
    # dev = ["pytest", "mypy"]
    # [project.scripts]
    # mon-outil = "mon_paquet.cli:main"
    # [tool.setuptools.packages.find]
    # where = ["src"]

    import setuptools
    setuptools.find_packages(where='src')        Trouver les packages
    setuptools.find_namespace_packages()

    # Commandes
    # pip install -e .                           Installer en mode éditable
    # python -m build                            Construire wheel + sdist
    # twine upload dist/*                        Publier sur PyPI

  PKG_RESOURCES :
    import pkg_resources

    pkg_resources.get_distribution('requests')  Distribution object
    pkg_resources.get_distribution('requests').version
    pkg_resources.require('requests>=2.28')      Lever si version insuffisante
    pkg_resources.resource_string('pkg', 'data/f.txt')  Lire ressource
    pkg_resources.resource_stream('pkg', 'data/f.bin')  Stream
    pkg_resources.resource_filename('pkg', 'data/f.txt')  Chemin absolu
    # Préférer importlib.resources en Python 3.9+

  VENV :
    # python -m venv .venv                       Créer un environnement
    # python -m venv .venv --copies              Copier (pas de symlinks)
    # python -m venv .venv --system-site-packages  Accéder aux packages système
    # source .venv/bin/activate                  Activer (Unix)
    # .venv\Scripts\activate                     Activer (Windows)

    import venv
    venv.create('.venv', clear=True, with_pip=True)
    venv.create('.venv', symlinks=True, upgrade_deps=True)

  PIP (depuis Python) :
    import subprocess, sys
    subprocess.run([sys.executable, '-m', 'pip', 'install', 'requests'])
    # Éviter d'importer pip directement (API interne instable)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  readline · rlcompleter · code  —  Interactif                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  READLINE :
    import readline

    readline.set_completer(fn)                   Fonction de complétion
    readline.parse_and_bind('tab: complete')     Tab → complétion
    readline.read_history_file('.hist')          Charger l'historique
    readline.write_history_file('.hist')         Sauvegarder
    readline.get_history_length()
    readline.set_history_length(1000)
    readline.get_history_item(n)                 n-ième entrée
    readline.get_current_history_length()
    readline.clear_history()
    readline.add_history("commande")
    readline.set_startup_hook(fn)                Avant chaque ligne
    readline.set_pre_input_hook(fn)
    readline.get_line_buffer()                   Buffer courant

  RLCOMPLETER :
    import rlcompleter
    rlcompleter.Completer()                      Complétion Python dans le REPL
    # Activer :
    import readline, rlcompleter
    readline.set_completer(rlcompleter.Completer().complete)
    readline.parse_and_bind('tab: complete')

  CODE (interpréteur interactif) :
    import code

    code.interact(banner="Mon REPL", local={'x': 42})
    code.interact(exitmsg="Au revoir")

    console = code.InteractiveConsole(locals={'x': 42})
    console.interact()
    console.push("x + 1")                        Soumettre une ligne
    console.runsource("print(x)")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [meta]  pydoc · pygments  —  Documentation et colorisation                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  PYDOC :
    import pydoc

    pydoc.help(obj)                              Afficher l'aide interactive
    pydoc.render_doc(obj)                        Retourner la doc en texte
    pydoc.plain(pydoc.render_doc(fn))
    pydoc.HTMLDoc().document(module)             Générer du HTML
    # python -m pydoc -b                         Serveur web de doc
    # python -m pydoc -w module                  Générer HTML
    # python -m pydoc module                     Afficher dans le terminal

  PYGMENTS (pip install pygments) :
    from pygments import highlight
    from pygments.lexers import PythonLexer, get_lexer_by_name
    from pygments.formatters import TerminalFormatter, HtmlFormatter, Terminal256Formatter
    from pygments.styles import get_style_by_name

    code = "def fn(x):\n    return x + 1\n"
    print(highlight(code, PythonLexer(), TerminalFormatter()))
    print(highlight(code, PythonLexer(), Terminal256Formatter(style='monokai')))

    html = highlight(code, PythonLexer(), HtmlFormatter(
        full=True, style='friendly', linenos=True))

    lexer = get_lexer_by_name('python', stripall=True)
    lexer = get_lexer_by_name('sql')
    lexer = get_lexer_by_name('json')

    from pygments.lexers import guess_lexer
    lexer = guess_lexer(code)

    from pygments.formatters import get_formatter_by_name
    fmt = get_formatter_by_name('terminal256', style='monokai')

    HtmlFormatter().get_style_defs('.highlight')  CSS associé
    list(pygments.styles.get_all_styles())        Tous les thèmes


========================================================================================
  RÉCAPITULATIF — MODULES PYTHON DEV
========================================================================================

  ── PAR CATÉGORIE ────────────────────────────────────────────────────────────────
  BESOIN                              OUTIL(S)
  ─────────────────────────────────────────────────────────────────────────────────
  Annotations de types                typing, typing_extensions
  Classes de données                  @dataclass (dataclasses)
  Interfaces / contrats               abc (ABC, abstractmethod)
  Classe abstraite + duck typing      Protocol (typing)
  Outils fonctionnels                 functools (cache, partial, reduce, singledispatch)
  Itérateurs avancés                  itertools
  Gestionnaires de contexte           contextlib
  Références faibles                  weakref
  Introspection de code               inspect
  Types dynamiques                    types
  Opérateurs comme fonctions          operator
  AST : parser/transformer            ast
  Tokenisation                        tokenize, token, keyword
  Bytecode                            dis, opcode
  Lignes de source                    linecache
  Symboles Python                     symtable
  Parseurs DSL                        lark, pyparsing, ply, parso
  Autocomplétion Python               jedi, parso
  Arguments CLI                       argparse + argcomplete
  Tests unitaires                     unittest (stdlib) ou pytest (recommandé)
  Tests dans la doc                   doctest
  Mocking                             unittest.mock
  Tracebacks                          traceback
  Avertissements                      warnings
  Profilage CPU                       cProfile + pstats
  Profilage mémoire                   tracemalloc
  Exécution ligne par ligne           trace
  Débogueur interactif                pdb (breakpoint())
  Débogueur VS Code                   debugpy
  Débogueur base (framework)          bdb
  Import dynamique                    importlib
  Packages installés                  pkgutil, pkg_resources
  Exécuter un module                  runpy
  Dépendances d'un script             modulefinder
  Interpréteur embarqué               code + readline + rlcompleter
  Documentation Python                pydoc
  Colorisation syntaxique             pygments
  Packaging                           setuptools + pyproject.toml
  Environnements virtuels             venv
  Représentations courtes             reprlib
  Streams en mémoire                  io.StringIO, io.BytesIO
  Callbacks de fin de programme       atexit
  Sérialisation personnalisée         copyreg

  ── RÈGLES D'OR ───────────────────────────────────────────────────────────────────
  ✓  Annoter toutes les fonctions publiques (mypy --strict, pyright)
  ✓  from __future__ import annotations → évaluation différée (Python < 3.10)
  ✓  list[int] au lieu de List[int] (Python 3.9+)
  ✓  int | None au lieu de Optional[int] (Python 3.10+)
  ✓  Protocol pour interfaces duck-typed, ABC pour contrats stricts
  ✓  @dataclass(frozen=True) + __hash__ = True pour les value objects
  ✓  @functools.cache (Python 3.9+) plutôt que @lru_cache(maxsize=None)
  ✓  breakpoint() au lieu de pdb.set_trace()
  ✓  stacklevel=2 dans warnings.warn() pour pointer vers l'appelant
  ✓  Utiliser lark (LALR) pour les DSLs plutôt que pyparsing (lent sur gros volumes)
  ✓  importlib.util.find_spec() pour vérifier si un paquet est disponible
  ✓  pyproject.toml + setuptools pour tout nouveau paquet (pas setup.py)
  ✓  Préférer importlib.resources à pkg_resources (Python 3.9+)
  ✗  Ne jamais eval() du code non fiable
  ✗  Ne pas modifier sys.modules directement sauf cas avancé
  ✗  Ne pas avaler CancelledError dans les générateurs async
  ✗  Ne pas utiliser optparse (déprécié depuis Python 3.2)
  ✗  Ne pas importer pip programmatiquement (API interne instable)

========================================================================================
```
