```text
========================================================================================
  BIBLE decimal & fractions — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [d] = Decimal | [f] = Fraction | [ctx] = Context | [s] = scalaire
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  IMPORTS ET PRÉSENTATION
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : decimal fournit des nombres décimaux à précision arbitraire et
                 contrôlée, conformes à la norme IBM General Decimal Arithmetic.
                 fractions fournit des nombres rationnels exacts (p/q).
  POURQUOI     : Éviter les erreurs d'arrondi du binaire (float IEEE 754).
                 0.1 + 0.2 ≠ 0.3 en float, mais Decimal("0.1") + Decimal("0.2") == Decimal("0.3").
  CONTEXTE     : Finance, comptabilité, calcul scientifique précis, interfaces utilisateur.

  IMPORTS :
    from decimal import Decimal, getcontext, setcontext, localcontext
    from decimal import Context, ROUND_HALF_UP, ROUND_HALF_EVEN, ROUND_DOWN
    from decimal import Overflow, Underflow, InvalidOperation, DivisionByZero
    from decimal import ROUND_UP, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_DOWN
    from decimal import ROUND_05UP, DecimalException
    from fractions import Fraction

  LE PROBLÈME DES FLOTTANTS :
    0.1 + 0.2                                    → 0.30000000000000004
    0.1 + 0.2 == 0.3                             → False
    Decimal("0.1") + Decimal("0.2")              → Decimal("0.3")
    Decimal("0.1") + Decimal("0.2") == Decimal("0.3")  → True
    Fraction(1, 10) + Fraction(2, 10)            → Fraction(3, 10)
    float(Fraction(1, 10))                       → 0.1  (approx.)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [decimal]  Création de Decimal
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Instancie des nombres Decimal depuis diverses sources.
  POURQUOI     : Le type de l'argument d'entrée détermine la précision obtenue.
  CONTEXTE     : Toujours utiliser des chaînes pour construire des Decimal depuis
                 des littéraux décimaux (pas des floats).

  DEPUIS UNE CHAÎNE (RECOMMANDÉ) :
    Decimal("1")                                 → Decimal('1')
    Decimal("1.0")                               → Decimal('1.0')
    Decimal("1.00")                              → Decimal('1.00')  (précision conservée)
    Decimal("3.14159")                           → Decimal('3.14159')
    Decimal("0.1")                               → Decimal('0.1')  (exact !)
    Decimal("-4.5")                              → Decimal('-4.5')
    Decimal("1E+2")                              → Decimal('1E+2')  (= 100)
    Decimal("1e-3")                              → Decimal('0.001')
    Decimal("Infinity")                          → Decimal('Infinity')
    Decimal("-Infinity")                         → Decimal('-Infinity')
    Decimal("NaN")                               → Decimal('NaN')
    Decimal("sNaN")                              → Decimal('sNaN')  (signaling NaN)
    Decimal("NaN123")                            → Decimal('NaN123')  (NaN avec payload)
    Decimal("inf")                               → Decimal('Infinity')
    Decimal("-inf")                              → Decimal('-Infinity')

  DEPUIS UN ENTIER :
    Decimal(0)                                   → Decimal('0')
    Decimal(314)                                 → Decimal('314')
    Decimal(-7)                                  → Decimal('-7')
    Decimal(10**50)                              → Decimal exact (entiers arbitraires)

  DEPUIS UN TUPLE (signe, chiffres, exposant) :
    Decimal((0, (3, 1, 4), -2))                  → Decimal('3.14')
    Decimal((1, (3, 1, 4), -2))                  → Decimal('-3.14')
    # signe : 0 = positif, 1 = négatif
    # chiffres : tuple des chiffres significatifs
    # exposant : exposant (négatif = décimales)

  DEPUIS UN FLOAT (DÉCONSEILLÉ — héritage les erreurs binaires) :
    Decimal(0.1)                                 → Decimal('0.1000000000000000055511151...')
    Decimal(0.1) != Decimal("0.1")               → True  (PIÈGE !)
    Decimal.from_float(0.1)                      → même résultat que Decimal(float)
    Decimal.from_float(float("inf"))             → Decimal('Infinity')
    Decimal.from_float(float("nan"))             → Decimal('NaN')
    # Règle : TOUJOURS utiliser Decimal("0.1") jamais Decimal(0.1)

  EXEMPLES     :
    # Finance : toujours construire depuis des chaînes
    prix = Decimal("19.99")
    tva = Decimal("0.20")
    total = prix * (1 + tva)                     → Decimal('23.988')
    total_arrondi = total.quantize(Decimal("0.01"))  → Decimal('23.99')

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [decimal]  Opérations arithmétiques
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Toutes les opérations mathématiques sur Decimal.
  POURQUOI     : Arithmetic Decimal respecte la précision et le contexte actif.
  CONTEXTE     : Calculs financiers, scientifiques, tout ce qui requiert exactitude.

  OPÉRATEURS STANDARDS :
    Decimal("1.5") + Decimal("2.3")              → Decimal('3.8')
    Decimal("5.0") - Decimal("1.5")              → Decimal('3.5')
    Decimal("2.5") * Decimal("4.0")              → Decimal('10.0')
    Decimal("7.5") / Decimal("2.5")              → Decimal('3')
    Decimal("7") // Decimal("2")                 → Decimal('3')   (division entière)
    Decimal("7") % Decimal("2")                  → Decimal('1')   (modulo)
    Decimal("2") ** 10                           → Decimal('1024')
    Decimal("2") ** Decimal("0.5")               → Decimal('1.414213562373095...')
    -Decimal("3.5")                              → Decimal('-3.5')
    abs(Decimal("-3.5"))                         → Decimal('3.5')
    # Mélange int et Decimal : OK
    Decimal("1.5") + 1                           → Decimal('2.5')
    Decimal("1.5") * 3                           → Decimal('4.5')
    # Mélange float et Decimal : TypeError !
    Decimal("1.5") + 0.5                         → TypeError  (explicite, pas d'auto-conv.)

  MÉTHODES ARITHMÉTIQUES :
    d.fma(other, third)                          d*other + third (fusionné, plus précis)
    Decimal("2").fma(Decimal("3"), Decimal("1")) → Decimal('7')  (2*3+1)
    d.sqrt()                                     Racine carrée
    Decimal("2").sqrt()                          → Decimal('1.414213562373095048801688...')
    Decimal("4").sqrt()                          → Decimal('2')
    d.exp()                                      e^d
    Decimal("1").exp()                           → Decimal('2.718281828459045...')
    d.ln()                                       Logarithme naturel
    Decimal("1").ln()                            → Decimal('0')
    Decimal(10).ln()                             → Decimal('2.302585092994046...')
    d.log10()                                    Logarithme base 10
    Decimal("100").log10()                       → Decimal('2')
    Decimal("1000").log10()                      → Decimal('3')
    d.logb()                                     Exposant ajusté (= floor(log10(|d|)))
    Decimal("314").logb()                        → Decimal('2')  (log10(314) ≈ 2.49)
    d.scaleb(other)                              d * 10^other
    Decimal("3.14").scaleb(2)                    → Decimal('314')
    d.next_plus()                                Prochain Decimal vers +∞
    d.next_minus()                               Prochain Decimal vers -∞
    d.next_toward(other)                         Prochain vers other

  COMPARAISONS :
    Decimal("1.0") == Decimal("1")               → True  (valeur égale)
    Decimal("1.0") == Decimal("1.00")            → True  (valeur égale)
    Decimal("1.0") < Decimal("1.5")              → True
    Decimal("1.0") > Decimal("0.9")              → True
    d.compare(other)                             → Decimal('-1'), '0' ou '1'
    Decimal("1.0").compare(Decimal("1"))         → Decimal('0')
    d.compare_signal(other)                      Compare (lève sNaN si NaN)
    d.compare_total(other)                       Ordre total (distingue 1.0 de 1.00)
    Decimal("1.0").compare_total(Decimal("1.00"))  → Decimal('1')  (1.0 > 1.00 en ordre total)
    Decimal("1.00").compare_total(Decimal("1.0"))  → Decimal('-1')
    d.compare_total_mag(other)                   Ordre total des valeurs absolues
    d.same_quantum(other)                        Même exposant ?
    Decimal("1.0").same_quantum(Decimal("2.0"))  → True
    Decimal("1.0").same_quantum(Decimal("2.00")) → False

  EXEMPLES     :
    # Calcul de TVA précis
    ht = Decimal("100.00")
    taux = Decimal("0.196")
    ttc = ht * (1 + taux)                        → Decimal('119.600')
    ttc.quantize(Decimal("0.01"))                → Decimal('119.60')

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [decimal]  Arrondi et quantization
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôle précis de l'arrondi et du nombre de décimales.
  POURQUOI     : Finance, comptabilité : règles d'arrondi strictes et légales.
  CONTEXTE     : Calculs monétaires, affichage, conformité réglementaire.

  QUANTIZE (MISE EN FORME DÉCIMALE) :
    d.quantize(exp)                              Arrondit à l'exposant de exp
    Decimal("2.35678").quantize(Decimal("0.01")) → Decimal('2.36')  (arrondi par défaut)
    Decimal("2.35678").quantize(Decimal("0.1"))  → Decimal('2.4')
    Decimal("2.35678").quantize(Decimal("1"))    → Decimal('2')
    Decimal("2.35678").quantize(Decimal("10"))   → Decimal('0E+1')  (arrondi à la dizaine)
    Decimal("123").quantize(Decimal("1E+2"))     → Decimal('1E+2')
    d.quantize(exp, rounding=ROUND_HALF_UP)      Avec mode d'arrondi explicite
    Decimal("2.355").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)   → Decimal('2.36')
    Decimal("2.355").quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN) → Decimal('2.36')
    Decimal("2.345").quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN) → Decimal('2.34')  (banquier)
    Decimal("2.355").quantize(Decimal("0.01"), rounding=ROUND_DOWN)      → Decimal('2.35')
    Decimal("2.355").quantize(Decimal("0.01"), rounding=ROUND_UP)        → Decimal('2.36')
    Decimal("2.355").quantize(Decimal("0.01"), rounding=ROUND_CEILING)   → Decimal('2.36')
    Decimal("-2.355").quantize(Decimal("0.01"), rounding=ROUND_CEILING)  → Decimal('-2.35')
    Decimal("2.355").quantize(Decimal("0.01"), rounding=ROUND_FLOOR)     → Decimal('2.35')
    Decimal("-2.355").quantize(Decimal("0.01"), rounding=ROUND_FLOOR)    → Decimal('-2.36')
    Decimal("2.355").quantize(Decimal("0.01"), rounding=ROUND_HALF_DOWN) → Decimal('2.35')
    Decimal("2.35").quantize(Decimal("0.01"), rounding=ROUND_05UP)       → Decimal('2.35')
    Decimal("2.36").quantize(Decimal("0.01"), rounding=ROUND_05UP)       → Decimal('2.36')

  MODES D'ARRONDI — RÉSUMÉ :
    ROUND_HALF_UP       → arrondi au plus proche, 0.5 vers le haut   (usage courant)
    ROUND_HALF_EVEN     → arrondi bancaire / Banker's rounding (Python défaut)
    ROUND_HALF_DOWN     → arrondi au plus proche, 0.5 vers le bas
    ROUND_UP            → arrondi loin de zéro (toujours vers le haut en valeur abs)
    ROUND_DOWN          → troncature vers zéro (= int())
    ROUND_CEILING       → vers +∞ (plafond)
    ROUND_FLOOR         → vers -∞ (plancher)
    ROUND_05UP          → arrondi vers le haut si dernier chiffre est 0 ou 5

  AUTRES MÉTHODES D'ARRONDI :
    d.to_integral_value()                        Arrondit à l'entier le plus proche
    Decimal("2.7").to_integral_value()           → Decimal('3')
    Decimal("2.3").to_integral_value()           → Decimal('2')
    d.to_integral_value(rounding=ROUND_CEILING)  Avec mode
    d.to_integral_exact()                        Comme to_integral_value mais lève Inexact
    round(Decimal("2.7"))                        → 3  (int Python)
    round(Decimal("2.5"))                        → 2  (ROUND_HALF_EVEN)
    round(Decimal("3.5"))                        → 4
    round(Decimal("2.675"), 2)                   → Decimal('2.68')
    int(Decimal("3.7"))                          → 3  (troncature)

  EXEMPLES     :
    # Règle d'arrondi comptable française (demi au-dessus)
    def arrondi_comptable(montant, decimales=2):
        exp = Decimal(10) ** -decimales
        return montant.quantize(exp, rounding=ROUND_HALF_UP)
    arrondi_comptable(Decimal("2.345"))          → Decimal('2.35')
    arrondi_comptable(Decimal("2.355"))          → Decimal('2.36')
    # Arrondir au centime
    Decimal("1.234").quantize(Decimal("0.01"))   → Decimal('1.23')

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [decimal]  Contexte et précision
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôle la précision, le mode d'arrondi et les signaux d'erreur.
  POURQUOI     : Adapter la précision au problème ; gérer les cas limites.
  CONTEXTE     : Calculs scientifiques haute précision, finance, validation.

  CONTEXTE GLOBAL :
    from decimal import getcontext, setcontext, Context
    getcontext()                                 Retourne le contexte actuel (thread-local)
    ctx = getcontext()
    ctx.prec                                     Précision en chiffres significatifs (défaut 28)
    ctx.rounding                                 Mode d'arrondi (défaut ROUND_HALF_EVEN)
    ctx.Emax                                     Exposant maximum (défaut 999999999)
    ctx.Emin                                     Exposant minimum (défaut -999999999)
    ctx.capitals                                 1 = 'E', 0 = 'e' dans repr
    ctx.clamp                                    0 ou 1 (pour IEEE interchange)
    ctx.flags                                    Dict des signaux déclenchés
    ctx.traps                                    Dict des signaux convertis en exceptions
    # Modifier le contexte global
    getcontext().prec = 50                       Précision à 50 chiffres
    getcontext().rounding = ROUND_HALF_UP        Mode d'arrondi
    # Après modification :
    Decimal(1) / Decimal(7)                      → 0.14285714285714285714285714286... (50 chiffres)

  CONTEXTE LOCAL (RECOMMANDÉ) :
    from decimal import localcontext
    with localcontext() as ctx:                  Contexte local (thread-safe)
        ctx.prec = 100                           Précision à 100 chiffres
        ctx.rounding = ROUND_HALF_UP
        result = Decimal(1) / Decimal(7)
    # Hors du bloc : précision restaurée automatiquement
    with localcontext(Context(prec=10)):         Depuis un contexte pré-créé
        result = Decimal(1) / Decimal(7)

  CRÉER UN CONTEXTE :
    ctx = Context(prec=28, rounding=ROUND_HALF_EVEN)
    ctx = Context(prec=50, rounding=ROUND_HALF_UP,
                  Emax=999999999, Emin=-999999999)
    ctx = Context(prec=28, traps={DivisionByZero: True,
                                   InvalidOperation: True,
                                   Overflow: True})
    setcontext(ctx)                              Définit comme contexte global

  CONTEXTES PRÉDÉFINIS :
    from decimal import DefaultContext, BasicContext, ExtendedContext
    DefaultContext    prec=28, ROUND_HALF_EVEN, traps={DivisionByZero, InvalidOperation, Overflow}
    BasicContext      prec=9, ROUND_HALF_UP, tous les traps actifs
    ExtendedContext   prec=9, ROUND_HALF_EVEN, aucun trap

  SIGNAUX ET EXCEPTIONS :
    # Signaux (dans ctx.flags et ctx.traps)
    decimal.Clamped                              Exposant clampé
    decimal.DivisionByZero                       Division par zéro
    decimal.Inexact                              Résultat inexact (arrondi)
    decimal.InvalidOperation                     Opération invalide (NaN, 0/0...)
    decimal.Overflow                             Dépassement vers Infinity
    decimal.Rounded                              Résultat arrondi
    decimal.Subnormal                            Résultat sous-normal
    decimal.Underflow                            Dépassement vers 0
    decimal.FloatOperation                       Opération mêlant float et Decimal
    # Activer un trap (exception levée si signal déclenché)
    getcontext().traps[decimal.Inexact] = True
    with localcontext() as ctx:
        ctx.traps[decimal.FloatOperation] = True
        Decimal("1.5") + 1.5                     → DecimalException levée
    # Lire les flags (signaux déclenchés depuis la dernière réinitialisation)
    getcontext().flags[decimal.Inexact]          → True si un arrondi a eu lieu
    getcontext().clear_flags()                   Réinitialise tous les flags

  PRÉCISION ET PERFORMANCES :
    # Plus la précision est élevée, plus les calculs sont lents
    with localcontext() as ctx:
        ctx.prec = 1000
        pi = Decimal(1).atan() * 4               # Très lent !
    # Calcul de π avec haute précision
    with localcontext() as ctx:
        ctx.prec = 50
        # Formule de Machin : π/4 = 4*atan(1/5) - atan(1/239)
        one = Decimal(1)
        pi = 4 * (4 * (one/5).atan() - (one/239).atan())

  EXEMPLES     :
    # Précision 100 chiffres pour calcul scientifique
    with localcontext() as ctx:
        ctx.prec = 100
        e = Decimal(1).exp()
        print(e)  → 2.71828182845904523536028747135266249775724709369995...

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [decimal]  Méthodes d'inspection et conversion
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Inspecter, tester et convertir des nombres Decimal.
  POURQUOI     : Valider des données, convertir vers d'autres types, décomposer.
  CONTEXTE     : Validation, affichage, interfaçage avec d'autres systèmes.

  INSPECTION :
    d.is_finite()                                Vrai si fini (ni NaN ni Infinity)
    Decimal("1.5").is_finite()                   → True
    Decimal("Infinity").is_finite()              → False
    Decimal("NaN").is_finite()                   → False
    d.is_infinite()                              Vrai si ±Infinity
    d.is_nan()                                   Vrai si NaN (quiet ou signaling)
    d.is_qnan()                                  Vrai si quiet NaN
    d.is_snan()                                  Vrai si signaling NaN
    d.is_zero()                                  Vrai si zéro (positif ou négatif)
    Decimal("0").is_zero()                       → True
    Decimal("0.00").is_zero()                    → True
    Decimal("-0").is_zero()                      → True
    d.is_signed()                                Vrai si négatif (ou -0, -NaN)
    Decimal("-3").is_signed()                    → True
    Decimal("3").is_signed()                     → False
    d.is_normal()                                Vrai si normal (non-zéro, fini, non-subnormal)
    d.is_subnormal()                             Vrai si subnormal
    d.is_canonical()                             Vrai si représentation canonique
    d.is_integer()                               Vrai si entier (Python 3.12+)
    Decimal("1.0").is_integer()                  → True
    Decimal("1.5").is_integer()                  → False

  DÉCOMPOSITION :
    d.sign                                       0 (positif) ou 1 (négatif)
    d.as_tuple()                                 → DecimalTuple(sign, digits, exponent)
    Decimal("3.14").as_tuple()                   → DecimalTuple(sign=0, digits=(3,1,4), exponent=-2)
    sign, digits, exp = Decimal("3.14").as_tuple()
    d.as_integer_ratio()                         → (numérateur, dénominateur) int (Python 3.9+)
    Decimal("0.1").as_integer_ratio()            → (1, 10)
    Decimal("3.14").as_integer_ratio()           → (157, 50)
    d.adjusted()                                 Exposant ajusté = floor(log10(|d|))
    Decimal("314").adjusted()                    → 2
    Decimal("0.0031").adjusted()                 → -3
    d.number_class()                             Classe de d (sNaN, NaN, -Inf, -norm, ...)
    Decimal("3.14").number_class()               → '+Normal'
    Decimal("-0").number_class()                 → '-Zero'
    Decimal("Infinity").number_class()           → '+Infinity'
    d.canonical()                                Forme canonique de d
    d.copy_abs()                                 Copie avec valeur absolue (sans arrondi)
    d.copy_negate()                              Copie avec signe opposé
    d.copy_sign(other)                           Copie de d avec le signe de other

  CONVERSION :
    int(d)                                       → int (troncature vers zéro)
    int(Decimal("3.9"))                          → 3
    int(Decimal("-3.9"))                         → -3
    float(d)                                     → float (perd la précision exacte)
    float(Decimal("3.14"))                       → 3.14
    str(d)                                       → chaîne de caractères
    str(Decimal("3.14"))                         → '3.14'
    repr(d)                                      → "Decimal('3.14')"
    d.__format__("f")                            Format flottant fixe
    format(Decimal("3.14159"), ".2f")            → '3.14'
    f"{Decimal('3.14159'):.2f}"                  → '3.14'
    format(Decimal("1234.5"), ",.2f")            → '1,234.50'
    format(Decimal("0.75"), "%")                 → '75.000000%'
    format(Decimal("0.75"), ".1%")               → '75.0%'
    d.to_eng_string()                            Notation ingénieur (exposants multiples de 3)
    Decimal("1234567").to_eng_string()           → '1.234567E+6'
    Decimal("123456").to_eng_string()            → '123.456E+3'

  EXEMPLES     :
    d = Decimal("3.14159265358979323846")
    print(f"Valeur   : {d}")
    print(f"2 déc.   : {d:.2f}")
    print(f"Tuple    : {d.as_tuple()}")
    print(f"Fini ?   : {d.is_finite()}")
    print(f"Entier ? : {d.is_integer()}")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [decimal]  Fonctions mathématiques
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonctions mathématiques disponibles directement sur Decimal.
  POURQUOI     : Calculs transcendantaux avec précision arbitraire.
  CONTEXTE     : Calcul scientifique, haute précision, finance quantitative.

  MÉTHODES MATHÉMATIQUES :
    d.sqrt()                                     Racine carrée
    Decimal(2).sqrt()                            → Decimal('1.4142135623730950488...')
    Decimal("0").sqrt()                          → Decimal('0')
    Decimal("-1").sqrt()                         → Decimal('NaN')  (non défini sur réels)
    d.exp()                                      e^d
    Decimal("0").exp()                           → Decimal('1')
    Decimal("1").exp()                           → Decimal('2.718281828459045...')
    d.ln()                                       Logarithme naturel ln(d)
    Decimal("1").ln()                            → Decimal('0')
    Decimal("2").ln()                            → Decimal('0.6931471805599453094...')
    Decimal("0").ln()                            → Decimal('-Infinity')
    Decimal("-1").ln()                           → Decimal('NaN')
    d.log10()                                    Logarithme décimal log10(d)
    Decimal("1").log10()                         → Decimal('0')
    Decimal("10").log10()                        → Decimal('1')
    Decimal("100").log10()                       → Decimal('2')
    d.logb()                                     Exposant en base 10 (floor(log10(|d|)))
    d.fma(other, third)                          d*other + third (Fused Multiply-Add)
    d.scaleb(n)                                  d × 10^n
    Decimal("1.5").scaleb(3)                     → Decimal('1.5E+3')  (= 1500)
    d.shift(n)                                   Décale les chiffres de n positions
    Decimal("1234").shift(2)                     → Decimal('123400')
    Decimal("1234").shift(-2)                    → Decimal('12')
    d.rotate(n)                                  Rotation des chiffres
    Decimal("1234").rotate(2)                    → Decimal('3412')
    Decimal("1234").rotate(-1)                   → Decimal('4123')
    d.atan()                                     Arctangente (utile pour π)
    Decimal(1).atan()                            → Decimal('0.7853981633974483...')  (= π/4)
    # Note : atan() est une méthode contexte-dépendante
    # Pour π : 4 * Decimal(1).atan()

  FONCTIONS DU MODULE (via contexte) :
    import decimal
    decimal.getcontext().sqrt(Decimal("2"))      Racine via contexte
    decimal.getcontext().exp(Decimal("1"))       e via contexte
    decimal.getcontext().ln(Decimal("2"))        ln via contexte
    decimal.getcontext().log10(Decimal("100"))   log10 via contexte
    decimal.getcontext().power(Decimal("2"), Decimal("10"))  Puissance via contexte
    # Équivalent à d.sqrt(), d.exp() etc.

  EXEMPLES     :
    # Calcul de π avec 50 décimales
    with localcontext() as ctx:
        ctx.prec = 55  # un peu plus pour compenser les erreurs d'arrondi
        un = Decimal(1)
        pi = 4 * (4 * (un/5).atan() - (un/239).atan())
        print(str(pi)[:52])  # 50 décimales fiables

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [decimal]  Cas spéciaux : NaN, Infinity, zéro signé
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gestion des valeurs spéciales selon la norme IEEE / IBM.
  POURQUOI     : Arithmétique robuste avec propagation correcte des erreurs.
  CONTEXTE     : Calculs scientifiques, gestion d'erreurs numériques.

  INFINITY :
    Decimal("Infinity")                          → Decimal('Infinity')
    Decimal("-Infinity")                         → Decimal('-Infinity')
    Decimal("Infinity") + Decimal("1")           → Decimal('Infinity')
    Decimal("Infinity") + Decimal("-Infinity")   → Decimal('NaN')
    Decimal("Infinity") * Decimal("0")           → Decimal('NaN')
    Decimal("1") / Decimal("0")                  → DivisionByZero si trap, sinon Infinity
    Decimal("Infinity").is_infinite()            → True
    Decimal("Infinity") > Decimal("1E+1000")     → True

  NaN (Not a Number) :
    Decimal("NaN")                               → Decimal('NaN')  (quiet NaN)
    Decimal("sNaN")                              → Decimal('sNaN') (signaling NaN)
    Decimal("NaN") == Decimal("NaN")             → False  (NaN ≠ NaN !)
    Decimal("NaN").is_nan()                      → True
    Decimal("NaN").is_qnan()                     → True
    Decimal("sNaN").is_snan()                    → True
    Decimal("NaN") + Decimal("1")                → Decimal('NaN')  (propagation)
    Decimal("sNaN") + Decimal("1")               → lève InvalidOperation si trap actif
    # Tester NaN
    d.is_nan()                                   Méthode correcte
    d != d                                       → True si NaN (car NaN ≠ NaN)

  ZÉRO SIGNÉ :
    Decimal("0")                                 → Decimal('0')
    Decimal("-0")                                → Decimal('-0')
    Decimal("0") == Decimal("-0")                → True  (valeur égale)
    Decimal("0").compare_total(Decimal("-0"))    → Decimal('1')  (différents en ordre total)
    Decimal("-0").is_signed()                    → True
    Decimal("0").is_signed()                     → False
    Decimal("-0").is_zero()                      → True
    Decimal("1") / Decimal("-0")                 → Decimal('-Infinity')  (si trap inactif)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fractions]  Création et représentation de Fraction
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Nombres rationnels exacts p/q, automatiquement réduits.
  POURQUOI     : Calculs fractionnaires sans aucune erreur d'approximation.
  CONTEXTE     : Mathématiques, algorithmes exacts, intervalles, probabilités.

  CRÉATION :
    Fraction(numerateur, denominateur)           Fraction irréductible
    Fraction(1, 3)                               → Fraction(1, 3)   (1/3)
    Fraction(2, 4)                               → Fraction(1, 2)   (simplifié !)
    Fraction(6, 4)                               → Fraction(3, 2)
    Fraction(3, -4)                              → Fraction(-3, 4)  (signe au numérateur)
    Fraction(-3, -4)                             → Fraction(3, 4)
    Fraction(0, 5)                               → Fraction(0, 1)
    Fraction(7)                                  → Fraction(7, 1)   (entier comme fraction)
    Fraction(-3)                                 → Fraction(-3, 1)
    Fraction(0)                                  → Fraction(0, 1)
    Fraction("1/3")                              → Fraction(1, 3)   (depuis chaîne)
    Fraction("3/4")                              → Fraction(3, 4)
    Fraction("1.5")                              → Fraction(3, 2)   (depuis chaîne décimale)
    Fraction("0.1")                              → Fraction(1, 10)  (exact !)
    Fraction("1.25")                             → Fraction(5, 4)
    Fraction("-2.5")                             → Fraction(-5, 2)
    Fraction("1e-3")                             → Fraction(1, 1000)
    Fraction(1.5)                                → Fraction(3, 2)   (depuis float exact)
    Fraction(0.1)                                → Fraction(3602879701896397, 36028797018963968) !!!
    # 0.1 en binaire n'est pas exactement 0.1 → fraction énorme
    # Règle : utiliser Fraction("0.1") ou Fraction(1, 10) pour la valeur exacte 1/10
    Fraction(Decimal("0.1"))                     → Fraction(1, 10)  (depuis Decimal exact)
    Fraction(Decimal("3.14"))                    → Fraction(157, 50)
    # Limitation d'un float à n décimales
    Fraction(1.1).limit_denominator(10)          → Fraction(11, 10)  (= 1.1 exact)
    Fraction(math.pi).limit_denominator(100)     → Fraction(311, 99)
    Fraction(math.pi).limit_denominator(10000)   → Fraction(355, 113)  (≈ π très précis)
    Fraction(0.1).limit_denominator(10)          → Fraction(1, 10)

  ATTRIBUTS :
    f.numerator                                  Numérateur (toujours positif ou 0)
    Fraction(3, 4).numerator                     → 3
    Fraction(-3, 4).numerator                    → -3
    f.denominator                                Dénominateur (toujours positif > 0)
    Fraction(3, 4).denominator                   → 4
    Fraction(-3, 4).denominator                  → 4

  EXEMPLES     :
    f = Fraction(1, 3)
    print(f)                                     → 1/3
    print(float(f))                              → 0.3333333333333333
    print(f.numerator, f.denominator)            → 1 3

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fractions]  Opérations arithmétiques
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Toutes les opérations arithmétiques sur Fraction (exactes).
  POURQUOI     : Les résultats sont toujours des fractions réduites exactes.
  CONTEXTE     : Calculs symboliques, probabilités exactes, algèbre.

  OPÉRATEURS :
    Fraction(1,3) + Fraction(1,6)                → Fraction(1, 2)   (1/3 + 1/6 = 1/2)
    Fraction(1,2) + Fraction(1,3)                → Fraction(5, 6)
    Fraction(3,4) - Fraction(1,4)                → Fraction(1, 2)
    Fraction(2,3) * Fraction(3,4)                → Fraction(1, 2)   (automatiquement simplifié)
    Fraction(3,4) / Fraction(1,2)                → Fraction(3, 2)
    Fraction(1,2) ** 3                           → Fraction(1, 8)
    Fraction(4,1) ** Fraction(1,2)               → 2.0  (float car résultat irationnel potentiel)
    -Fraction(3,4)                               → Fraction(-3, 4)
    abs(Fraction(-3,4))                          → Fraction(3, 4)
    # Mélange avec int : OK, retourne Fraction
    Fraction(1,3) + 1                            → Fraction(4, 3)
    Fraction(1,3) * 3                            → Fraction(1, 1)  (= 1)
    Fraction(1,4) + 0.5                          → 0.75  (float ! mélange float → float)

  COMPARAISONS :
    Fraction(1,3) == Fraction(2,6)               → True  (même valeur)
    Fraction(1,3) < Fraction(1,2)                → True
    Fraction(1,3) > 0.3                          → True  (comparaison exacte avec float)
    Fraction(1,10) == 0.1                        → False  (0.1 float ≠ 1/10 exact !)
    Fraction(1,10) == Fraction(0.1)              → False  (Fraction(0.1) ≠ Fraction(1,10))
    Fraction(1,10) == Fraction("0.1")            → True   (chaîne → exact)

  CONVERSION :
    float(Fraction(1,3))                         → 0.3333333333333333
    int(Fraction(7,3))                           → 2  (troncature)
    int(Fraction(-7,3))                          → -2
    math.floor(Fraction(7,3))                    → 2
    math.ceil(Fraction(7,3))                     → 3
    round(Fraction(7,3))                         → 2
    round(Fraction(7,3), 2)                      → Fraction(7, 3)  (retourne Fraction si ndigits)
    Decimal(Fraction(1,3))                       → Decimal('0.333...')  (via str)
    # Conversion Fraction → Decimal exacte :
    Fraction(1, 3)                               # 1/3 n'est pas exactement représentable en Decimal
    # Pour convertir exactement quand possible :
    f = Fraction(1, 4)
    Decimal(f.numerator) / Decimal(f.denominator)  → Decimal('0.25')

  EXEMPLES     :
    # Calcul exact de probabilités combinatoires
    from fractions import Fraction
    import math
    n, k = 52, 5
    prob = Fraction(math.comb(n,k), math.comb(n,k))  → Fraction(1, 1)
    # Probabilité d'une quinte flush royale
    total = math.comb(52, 5)
    quinte_royale = 4
    p = Fraction(quinte_royale, total)           → Fraction(1, 649740)
    print(float(p))                              → 1.5390771693293...e-06
    # Suite de Farey
    farey = sorted(set(Fraction(p, q)
                       for q in range(1, 6)
                       for p in range(q+1)))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fractions]  Méthodes et fonctions avancées
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Méthodes spéciales et utilitaires de la classe Fraction.
  POURQUOI     : Approximation, conversion, interfaçage.
  CONTEXTE     : Approximation de réels, calcul symbolique, algorithmes d'intervalles.

  MÉTHODES :
    f.limit_denominator(max_denominator=10**6)   Meilleure approx. avec dénominateur ≤ max
    Fraction("3.141592653589793").limit_denominator(100)   → Fraction(311, 99)
    Fraction("3.141592653589793").limit_denominator(1000)  → Fraction(355, 113)
    Fraction(math.pi).limit_denominator(10)      → Fraction(22, 7)  (≈ 3.14286)
    Fraction(math.e).limit_denominator(100)      → Fraction(878, 323)
    Fraction(0.1).limit_denominator()            → Fraction(1, 10)  (max=10**6)
    f.as_integer_ratio()                         → (numérateur, dénominateur) — même que tuple
    Fraction(3, 4).as_integer_ratio()            → (3, 4)
    f.is_integer()                               Vrai si dénominateur == 1 (Python 3.12+)
    Fraction(4, 2).is_integer()                  → True  (= 2)
    Fraction(3, 2).is_integer()                  → False

  INTERFAÇAGE AVEC math :
    import math
    math.floor(Fraction(7, 3))                   → 2
    math.ceil(Fraction(7, 3))                    → 3
    math.trunc(Fraction(7, 3))                   → 2
    math.sqrt(Fraction(1, 4))                    → 0.5  (float)
    math.gcd(Fraction(3,4).numerator,
             Fraction(3,4).denominator)          → 1  (déjà réduit)
    # Pour obtenir un résultat Fraction de sqrt :
    Fraction(math.isqrt(f.numerator), math.isqrt(f.denominator))  # Si parfait carré

  EXEMPLES     :
    # Approximations rationnelles de constantes
    print(Fraction(math.pi).limit_denominator(1000))   → 355/113
    print(Fraction(math.e).limit_denominator(1000))    → 878/323
    print(Fraction(math.sqrt(2)).limit_denominator(100)) → 99/70
    # Calcul de moyenne exacte d'entiers
    from fractions import Fraction
    données = [1, 2, 3, 4, 5]
    moy_exacte = sum(Fraction(x) for x in données) / len(données)
    print(moy_exacte)                            → 3  (= Fraction(3, 1))
    données2 = [1, 2, 3, 4]
    moy2 = sum(Fraction(x) for x in données2) / len(données2)
    print(moy2)                                  → 5/2  (exact !)

========================================================================================
  RÉCAPITULATIF COMPLET
========================================================================================

  ── DECIMAL — CRÉATION ────────────────────────────────────────────────────────────
  Decimal("3.14")          Depuis chaîne (RECOMMANDÉ)
  Decimal(314)             Depuis entier
  Decimal((0,(3,1,4),-2))  Depuis tuple (signe, chiffres, exposant)
  Decimal(3.14)            Depuis float (DÉCONSEILLÉ — hérite les erreurs binaires)
  Decimal.from_float(f)    Idem
  Decimal("Infinity")      Infini positif
  Decimal("-Infinity")     Infini négatif
  Decimal("NaN")           Not a Number
  Decimal("sNaN")          Signaling NaN

  ── DECIMAL — OPÉRATIONS ──────────────────────────────────────────────────────────
  +  -  *  /  //  %  **                         Opérateurs standards
  d.fma(other, third)      Fused Multiply-Add (d*other + third)
  d.sqrt()                 Racine carrée
  d.exp()                  e^d
  d.ln()                   Logarithme naturel
  d.log10()                Logarithme décimal
  d.logb()                 Exposant (floor log10)
  d.atan()                 Arctangente
  d.scaleb(n)              d × 10^n
  d.shift(n)               Décalage des chiffres
  d.rotate(n)              Rotation des chiffres

  ── DECIMAL — ARRONDI ─────────────────────────────────────────────────────────────
  d.quantize(exp)          Arrondit à l'exposant donné
  d.quantize(exp, rounding=ROUND_HALF_UP)
  d.to_integral_value()    Arrondit à l'entier
  d.to_integral_exact()    Idem + lève Inexact si arrondi
  round(d, n)              Arrondi Python standard
  int(d)                   Troncature
  Modes : ROUND_HALF_UP  ROUND_HALF_EVEN  ROUND_HALF_DOWN
          ROUND_UP  ROUND_DOWN  ROUND_CEILING  ROUND_FLOOR  ROUND_05UP

  ── DECIMAL — CONTEXTE ────────────────────────────────────────────────────────────
  getcontext()             Contexte global (thread-local)
  setcontext(ctx)          Définit le contexte global
  localcontext()           Gestionnaire de contexte temporaire
  Context(prec, rounding, traps, ...)
  ctx.prec                 Précision (défaut 28)
  ctx.rounding             Mode d'arrondi
  ctx.flags                Signaux déclenchés
  ctx.traps                Signaux convertis en exceptions
  ctx.clear_flags()        Réinitialise les flags
  DefaultContext / BasicContext / ExtendedContext

  ── DECIMAL — INSPECTION ──────────────────────────────────────────────────────────
  d.is_finite()            d.is_infinite()        d.is_nan()
  d.is_qnan()              d.is_snan()            d.is_zero()
  d.is_signed()            d.is_normal()          d.is_integer()
  d.as_tuple()             d.as_integer_ratio()   d.adjusted()
  d.number_class()         d.compare_total(other)
  d.copy_abs()             d.copy_negate()        d.copy_sign(other)

  ── DECIMAL — CONVERSION ──────────────────────────────────────────────────────────
  int(d)   float(d)   str(d)   repr(d)
  format(d, ".2f")     f"{d:.2f}"
  d.to_eng_string()    Notation ingénieur

  ── FRACTION — CRÉATION ───────────────────────────────────────────────────────────
  Fraction(n, d)           Numérateur / dénominateur (auto-réduit)
  Fraction("1/3")          Depuis chaîne fraction
  Fraction("1.5")          Depuis chaîne décimale
  Fraction(1.5)            Depuis float (attention 0.1 → bizarre)
  Fraction(Decimal("0.1")) Depuis Decimal (exact)
  Fraction(7)              Depuis entier
  f.limit_denominator(n)   Meilleure approximation rationelle

  ── FRACTION — ATTRIBUTS ET MÉTHODES ─────────────────────────────────────────────
  f.numerator              Numérateur
  f.denominator            Dénominateur
  f.limit_denominator(n)   Meilleure approx. rationnelle
  f.as_integer_ratio()     (numérateur, dénominateur)
  f.is_integer()           Vrai si denominator == 1  [3.12+]

  ── FRACTION — OPÉRATIONS ─────────────────────────────────────────────────────────
  +  -  *  /  **                                Retourne Fraction (sauf ** float → float)
  mélange Fraction + int  → Fraction
  mélange Fraction + float → float  (PIÈGE)

  ── GUIDE DE CHOIX ────────────────────────────────────────────────────────────────
  BESOIN                                   TYPE RECOMMANDÉ
  ─────────────────────────────────────────────────────────────────────────────────
  Calculs monétaires (€, $)                Decimal avec précision 28+
  Arrondi contrôlé (ROUND_HALF_UP…)       Decimal.quantize()
  Précision arbitraire (π, e, constantes) Decimal avec localcontext(prec=N)
  Fractions exactes p/q                   Fraction
  Probabilités combinatoires exactes       Fraction
  Calculs symboliques                      Fraction ou sympy
  Performance sur tableaux                 numpy (float64 ou float128)
  Usage général sans précision critique    float (IEEE 754)
  Cryptographie                            secrets + int (entiers Python)

  ── PIÈGES COURANTS ───────────────────────────────────────────────────────────────
  Decimal(0.1)             → ERREUR ! Hérite la valeur binaire approchée de 0.1
  Decimal("0.1")           → CORRECT ! Valeur exacte 0.1
  Decimal("1.5") + 1.5     → TypeError (pas de conversion implicite float↔Decimal)
  Decimal("1.5") + 1       → OK (int est autorisé)
  Fraction(0.1)            → Fraction(3602..., 3602...) (énorme, pas 1/10 !)
  Fraction("0.1")          → Fraction(1, 10) (correct)
  Fraction(1,10) == 0.1    → False (float 0.1 ≠ Fraction 1/10)
  round(Decimal("2.5"))    → 2 (ROUND_HALF_EVEN, pas 3 !)
  round(Decimal("3.5"))    → 4 (ROUND_HALF_EVEN)
  getcontext().prec        Affecte TOUS les calculs Decimal du thread courant
  localcontext()           Toujours préférer pour les changements temporaires
  Decimal.from_float(0.1)  → Même résultat que Decimal(0.1), donc erroné
  NaN == NaN               → False (utiliser is_nan())
  Decimal("1.0").compare_total(Decimal("1.00")) → 1 (différents en ordre total !)

========================================================================================
```
