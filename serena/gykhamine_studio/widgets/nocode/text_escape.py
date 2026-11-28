"""Affichage/édition des séquences d'échappement ``\\n`` / ``\\t`` des champs no-code.

Cas réel (2026-10-24) : une chaîne ou docstring Python/JS/C affichait ses ``\\n`` comme du
texte et étalait tout sur une ligne. Ici : ``\\n`` -> vrai retour à la ligne (affichage et saisie),
et retour -> ``\\n`` à la lecture du texte. HTML/XML/templates : jamais touchés."""
import re

_RAW_LANGS = {"html", "htm", "xml", "django", "jinja", "markdown", "md"}
_ESC = re.compile(r"(?<!\\)((?:\\\\)*)\\([nt])")


def a_echappements(lang: str | None) -> bool:
    return (lang or "").lower() not in _RAW_LANGS


def vers_affichage(text: str, lang: str | None = "python") -> str:
    """``\\n`` / ``\\t`` (un nombre impair de barres) -> vrai retour / tabulation."""
    if not text or not a_echappements(lang):
        return text or ""
    return _ESC.sub(lambda m: m.group(1) + ("\n" if m.group(2) == "n" else "\t"), text)


def vers_source(text: str, lang: str | None = "python") -> str:
    """Vrai retour / tabulation / retour chariot -> ``\\n`` / ``\\t`` (inverse de vers_affichage)."""
    if not text or not a_echappements(lang):
        return text or ""
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n").replace("\t", "\\t")
