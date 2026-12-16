"""traduction.py — Langue cible et consignes de traduction du manuel système. Module pur : ni GTK ni moteur d'IA.

Consignes entièrement rédigées dans la langue visée : français -> consignes en français, anglais -> consignes en anglais.
Autre langue : consignes en anglais qui nomment la langue demandée."""
from __future__ import annotations

NOMS = {"fr": "français", "en": "English", "es": "español", "de": "Deutsch", "it": "italiano", "pt": "português"}
_FR = {"fr", "français", "francais", "french"}
_EN = {"en", "english", "anglais"}
_choix = ("", "")   # (langue de l'interface au moment du choix, langue cible saisie)


def langue_cible(interface: str) -> str:
    """Langue proposée : celle de l'interface. Une saisie différente n'est gardée que tant que l'interface ne change pas."""
    return _choix[1] if _choix[0] == interface and _choix[1] else NOMS.get(interface, interface)


def memoriser(interface: str, cible: str) -> None:
    global _choix
    _choix = (interface, cible)


_SYS_FR = ("Tu es un traducteur technique. Tu réponds toujours en français, uniquement par la traduction, sans commentaire. "
           "Conserve tels quels les noms de commandes, d'options, de paquets, les chemins, les URL et le code ; garde les retours à la ligne.")
_SYS_AUTRE = ("You are a technical translator. You always answer in {langue}, with the translation only, without any comment. "
              "Keep command names, options, package names, paths, URLs and code unchanged; keep the line breaks.")


def _systeme(nom_prompt: str, defaut: str, **valeurs) -> str:
    """Prompt système lu dans le Gestionnaire de Prompts ; repli sur le texte d'origine (module utilisable sans GTK/base)."""
    try:
        from .database import prompt_systeme
        txt = prompt_systeme(nom_prompt, **valeurs)
        if txt:
            return txt
    except Exception:
        pass
    for cle, val in valeurs.items():
        defaut = defaut.replace("{" + cle + "}", str(val))
    return defaut


def consignes(langue: str, texte: str) -> tuple[str, str]:
    """(message système, message utilisateur)."""
    code = langue.strip().lower()
    if code in _FR:
        return (_systeme("Système: traducteur (français)", _SYS_FR),
                f"Traduis en français le texte suivant.\n\n<texte>\n{texte}\n</texte>\n\nTraduction en français :")
    nom = "English" if code in _EN else langue.strip()
    return (_systeme("Système: traducteur (autres langues)", _SYS_AUTRE, langue=nom),
            f"Translate the following text into {nom}.\n\n<text>\n{texte}\n</text>\n\nTranslation in {nom}:")
