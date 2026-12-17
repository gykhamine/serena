"""Analyseur de patterns C/C++ dangereux — détection passive, aucun blocage.

À chaque ouverture d'un fichier .c / .cpp / .h / .cc / .cxx / .hpp / .hxx,
scan le contenu à la recherche des patterns les plus connus et documentés
(buffer overflows, use-after-free, pointeurs non initialisés, etc.).

Si des patterns sont trouvés, un bandeau d'avertissement (Adw.Banner) s'affiche
sous la barre de fichier avec le nombre de patterns et une liste consultable —
l'édition n'est PAS bloquée, l'utilisateur est seulement informé.

Usage :
    from .c_danger_scanner import CDangerScanner
    scanner = CDangerScanner()
    hits = scanner.scan(content, filename)  # → liste de CDangerHit
"""
from __future__ import annotations

from ..i18n import t, tf
import re
from dataclasses import dataclass, field
from typing import List, Optional
from ..i18n import t_const

# ── Extensions C/C++ couvertes ────────────────────────────────────────────────
C_EXTENSIONS = frozenset({"c", "cpp", "h", "cc", "cxx", "hpp", "hxx"})


@dataclass
class CDangerHit:
    """Un pattern dangereux détecté."""
    category: str        # catégorie courte (ex. "Buffer overflow")
    pattern_name: str    # nom du pattern (ex. "gets()")
    line: int            # numéro de ligne (1-based)
    excerpt: str         # extrait de la ligne (tronqué à 80 chars)
    explanation: str     # explication courte du risque


@dataclass
class _Rule:
    """Règle de détection."""
    category: str
    name: str
    regex: re.Pattern
    explanation: str
    # Si True : la règle est ignorée quand la ligne contient un commentaire
    # qui la précède immédiatement (heuristique légère, pas parfaite)
    skip_in_comment: bool = True


def _r(category: str, name: str, pattern: str, explanation: str, flags=re.IGNORECASE) -> _Rule:
    return _Rule(category, name, re.compile(pattern, flags), explanation)


# ── Catalogue des patterns ────────────────────────────────────────────────────
# Couverture : les 25+ classes de bugs les plus documentées en C/C++
# (CWE Top-25, SEI CERT C/C++, OWASP, MISRA C guidelines).
_RULES: List[_Rule] = [

    # ── 1. Fonctions de chaînes non bornées (Buffer Overflow) ────────────────
    _r("Buffer overflow", "gets()",
       r'\bgets\s*\(',
       "gets() ne limite pas la taille — remplacer par fgets(buf, sizeof(buf), stdin)"),
    _r("Buffer overflow", "strcpy()",
       r'\bstrcpy\s*\(',
       t("ui3.121")),
    _r("Buffer overflow", "strcat()",
       r'\bstrcat\s*\(',
       t("ui3.122")),
    _r("Buffer overflow", "sprintf()",
       r'\bsprintf\s*\(',
       "sprintf() sans limite de taille — utiliser snprintf() avec la taille du buffer"),
    _r("Buffer overflow", "vsprintf()",
       r'\bvsprintf\s*\(',
       "vsprintf() sans limite — utiliser vsnprintf()"),
    _r("Buffer overflow", "scanf() sans largeur",
       r'\bscanf\s*\(\s*"[^"]*%s[^"]*"',
       "%s dans scanf sans largeur max (ex. %255s) — buffer overflow possible"),
    _r("Buffer overflow", "strlen() comme borne de strncpy",
       r'\bstrncpy\s*\([^,]+,[^,]+,\s*strlen\s*\(',
       "strncpy avec strlen() comme borne ne garantit pas le NUL final — +1 ou strlcpy()"),

    # ── 2. Gestion mémoire (Use-After-Free, Double-Free, Leaks) ─────────────
    _r("Use-after-free", t("ui3.123"),
       r'\bfree\s*\(\s*(\w+)\s*\)',
       t("ui3.124")),
    _r("Double-free", t("ui3.125"),
       r'\bfree\s*\(\s*[^)]+\)\s*;(?!\s*\w+\s*=\s*NULL)',
       t("ui3.126")),
    _r("Memory leak", "malloc() sans free()",
       r'\bmalloc\s*\(\s*[^)]+\)\s*;',
       t("ui3.127")),
    _r("Memory leak", "calloc() sans free()",
       r'\bcalloc\s*\(\s*[^)]+\)\s*;',
       "Chaque calloc() doit avoir un free() correspondant"),
    _r("Memory leak", t("ui3.128"),
       r'\brealloc\s*\(',
       "Si realloc() retourne NULL, l'ancien bloc est perdu — toujours stocker dans une variable temporaire"),
    _r("Memory leak", "new sans delete (C++)",
       r'\bnew\b(?!\[\])',
       t("ui3.129")),
    _r("Memory leak", "new[] sans delete[] (C++)",
       r'\bnew\s*\[',
       t("ui3.130")),

    # ── 3. Pointeurs non initialisés / NULL déréférencement ──────────────────
    _r("Null dereference", t("ui3.131"),
       r'\bptr\s*=\s*malloc\s*\([^)]*\)\s*;(?!\s*(if|assert))',
       t("ui3.132")),
    _r("Null dereference", t("ui3.133"),
       r'\b(fopen|opendir|popen|socket|accept|connect)\s*\([^)]*\)(?!\s*[;,)]\s*(if|assert|\!))',
       t("ui3.134")),
    _r("Uninitialized pointer", t("ui3.135"),
       r'\b(int|char|float|double|long|short|unsigned)\s*\*\s*\w+\s*;',
       t("ui3.136")),

    # ── 4. Formatage (Format String Attacks) ─────────────────────────────────
    _r("Format string", "printf() avec variable directe",
       r'\bprintf\s*\(\s*\w+\s*\)',
       "printf(variable) sans format fixe — injection de format string possible ; utiliser printf(\"%s\", variable)"),
    _r("Format string", "fprintf() avec variable directe",
       r'\bfprintf\s*\(\s*\w+\s*,\s*\w+\s*\)',
       "fprintf sans format fixe — risque d'injection de format string"),
    _r("Format string", "syslog() avec variable directe",
       r'\bsyslog\s*\(\s*\w+\s*,\s*\w+\s*\)',
       "syslog sans format fixe — injection de format string possible"),

    # ── 5. Arithmétique sur entiers (Integer Overflow/Underflow) ─────────────
    _r("Integer overflow", "multiplication avant allocation",
       r'\bmalloc\s*\(\s*\w+\s*\*\s*\w+\s*\)',
       t("ui3.137")),
    _r("Integer overflow", "cast implicite int→unsigned",
       r'\(unsigned\s+(int|long|short)\)\s*-\d',
       t("ui3.138")),

    # ── 6. Tableau hors bornes ────────────────────────────────────────────────
    _r("Out-of-bounds", t("ui3.139"),
       r'\w+\s*\[\s*\w+\s*\](?!\s*=)',
       t("ui3.140")),
    _r("Out-of-bounds", t("ui3.141"),
       r'\b(int|char|float|double)\s+\w+\s*\[\s*\w+\s*\]\s*;',
       t("ui3.142")),

    # ── 7. Comparaisons et signes ─────────────────────────────────────────────
    _r("Signed/unsigned", "comparaison signed/unsigned",
       r'(int|signed)\s+\w+\s*[<>]=?\s*(strlen|sizeof|size_t)',
       t("ui3.143")),
    _r("Signed/unsigned", t("ui3.144"),
       r'\bstrlen\s*\([^)]*\)\s*[<>]=?\s*-?\d',
       t("ui3.145")),

    # ── 8. Fonctions dépréciées / dangereuses ─────────────────────────────────
    _r("Deprecated", t("ui3.146"),
       r'\bstrtok\s*\(',
       t("ui3.147")),
    _r("Deprecated", "tmpnam() / tempnam()",
       r'\b(tmpnam|tempnam)\s*\(',
       t("ui3.148")),
    _r("Deprecated", t("ui3.149"),
       r'\brand\s*\(\s*\)',
       t("ui3.150")),
    _r("Deprecated", "system() avec variable",
       r'\bsystem\s*\(\s*\w+',
       t("ui3.151")),
    _r("Deprecated", t("ui3.152"),
       r'\b(atoi|atof|atol|atoll)\s*\(',
       "atoi/atof ne signalent pas les erreurs de conversion — utiliser strtol() / strtod() avec errno"),

    # ── 9. Concurrence (Threads) ──────────────────────────────────────────────
    _r("Race condition", t("ui3.153"),
       r'\b(static|global)\s+(int|char|long|float|double|bool)\s+\w+\s*=',
       t("ui3.154")),

    # ── 10. Gestion des fichiers ──────────────────────────────────────────────
    _r("File handling", "fopen() sans fermeture visible",
       r'\bfopen\s*\(',
       "Chaque fopen() doit avoir un fclose() correspondant sur tous les chemins — inclus les cas d'erreur"),
    _r("File handling", "chmod() 0777",
       r'\bchmod\s*\([^,]+,\s*0?777\s*\)',
       t("ui3.155")),

    # ── 11. Comportement indéfini classique ───────────────────────────────────
    _r("Undefined behavior", t("ui3.156"),
       r'\b(int|signed\s+int|long)\s+\w+\s*<<',
       t("ui3.157")),
    _r("Undefined behavior", t("ui3.158"),
       r'[\w\)]\s*/\s*\w+(?!\s*(!=|==)\s*0)',
       t("ui3.159")),
    _r("Undefined behavior", t("ui3.160"),
       r'\bNULL\s*->',
       t("ui3.161")),
]


class CDangerScanner:
    """Scanner de patterns C/C++ dangereux.

    Instancier une fois, appeler scan() à chaque fichier.
    Thread-safe en lecture (les règles sont immuables)."""

    def scan(self, content: str, filename: str = "") -> List[CDangerHit]:
        """Scanne `content` et retourne la liste des patterns trouvés.

        Chaque hit indique la ligne, le pattern et l'explication du risque.
        L'ordre est celui d'apparition dans le fichier.
        """
        hits: List[CDangerHit] = []
        lines = content.splitlines()
        # Index inversé : pour chaque numéro de ligne, la ligne de commentaire
        # précédente (heuristique : si la ligne précédente est un commentaire,
        # c'est que le développeur sait ce qu'il fait — réduire les faux positifs).
        _comment_re = re.compile(r'^\s*(/\*|//|\*)')

        for lineno, line in enumerate(lines, start=1):
            # Ignorer les lignes qui sont elles-mêmes des commentaires
            if _comment_re.match(line):
                continue
            # Ignorer les lignes dont la partie pertinente est dans un commentaire
            # en ligne (ex. "// foo strcpy(a,b) — exemple")
            code_part = line.split("//")[0] if "//" in line else line

            for rule in _RULES:
                if rule.regex.search(code_part):
                    excerpt = code_part.strip()
                    if len(excerpt) > 80:
                        excerpt = excerpt[:77] + "…"
                    hits.append(CDangerHit(
                        category=t_const(rule.category, "widgets/c_danger_scanner.py"),
                        pattern_name=t_const(rule.name, "widgets/c_danger_scanner.py"),
                        line=lineno,
                        excerpt=excerpt,
                        explanation=t_const(rule.explanation, "widgets/c_danger_scanner.py"),
                    ))
                    break  # une seule règle par ligne pour éviter la redondance

        return hits

    @staticmethod
    def is_c_file(file_ext: str) -> bool:
        """Retourne True si l'extension correspond à un fichier C/C++."""
        return (file_ext or "").lower().lstrip(".") in C_EXTENSIONS
