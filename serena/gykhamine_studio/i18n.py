"""Système de langue par fichier JSON — runtime.

Principe (source de vérité = le JSON, jamais le code) : i18n_extract.py a
généré un JSON par langue, où chaque clé est "fichier.py:ligne:colonne"
(l'emplacement exact où le texte a été trouvé dans le code source) et la
valeur son texte français d'origine. i18n_patch.py a ensuite remplacé
chaque texte en dur dans le code par t("clé") — le texte lui-même NE VIT
PLUS DANS LE CODE, seulement dans ces fichiers JSON.

Pour ajouter une langue, on ajoute un fichier <code>.json dans
i18n_defaults/ (copier fr.json puis traduire les valeurs — les clés ne
changent jamais, donc aucune ligne de code des widgets n'est plus jamais
à toucher pour une traduction) et on recompile/reconditionne
l'application : les traductions sont préparées AVANT la mise en
production, pas ajoutées à chaud sur le poste de l'utilisateur.

Au runtime, t(key) cherche la clé dans le JSON de la langue active ; si
absente (langue incomplète), on retombe sur fr.json (toujours chargé en
mémoire comme filet), et en tout dernier recours sur la clé elle-même —
jamais d'exception, jamais de texte totalement manquant à l'écran.

UN SEUL emplacement, dans le code source lui-même :
  • LANGUES_DIR (= gykhamine_studio/i18n_defaults/) : les JSON de langue,
    EMBARQUÉS DANS LE PAQUET (pas un dossier voisin du code source, pas
    un dossier de travail choisi par l'utilisateur) — voyagent donc
    automatiquement avec le code, quel que soit l'endroit où l'application
    est installée/lancée, et sont lus directement, sans copie ni
    dossier intermédiaire. C'est CE dossier que le sélecteur de langue de
    l'interface (widgets/language_dialog.py) scanne pour lister les
    langues disponibles.

    (Historique : une version précédente recopiait ces JSON vers
    work_dir/local/langues/ au premier lancement sur chaque dossier de
    travail, pour permettre une personnalisation par dossier — abandonné :
    un dossier de travail non encore réglé, ou changé, laissait l'appli
    sans langue disponible. i18n_defaults/ est désormais la SEULE source,
    toujours présente puisqu'elle voyage avec le code.)
"""
from __future__ import annotations
from .erreurs import journaliser_erreur, signaler_erreur
import json
import os
import re
import threading
from contextlib import contextmanager
from pathlib import Path



def global_log(*a, **k):
    """Journal applicatif, résolu à l'appel : un `from .config import global_log` au chargement fait un cycle config -> block_devices -> async_utils -> i18n
    dès que i18n (ou autocomplete, async_utils...) est importé avant config."""
    from .config import global_log as _g
    return _g(*a, **k)


DEFAULT_LANGUAGE = "fr"   # catalogue SOURCE, toujours chargé comme filet (fr.json est complet)
FALLBACK_LANGUAGE = "en"  # langue du système absente de i18n_defaults/ -> anglais
AUTO_LANGUAGE = "auto"    # valeur du réglage "language" : suivre la langue du système

# JSON de langue, embarqués dans le paquet Python lui-même (à côté de ce
# fichier i18n.py) — seule et unique source, lue directement au runtime,
# jamais copiée ni déplacée.
LANGUES_DIR = Path(__file__).resolve().parent / "i18n_defaults"

_catalog: dict[str, str] = {}
_default_catalog: dict[str, str] = {}  # fr.json, toujours chargé comme filet
_current_language: str = DEFAULT_LANGUAGE
_missing_keys_warned: set[str] = set()  # évite de spammer les logs pour la même clé manquante
_show_keys: bool = False  # mode repérage : t()/tf() renvoient la clé au lieu du texte
_local = threading.local()  # catalogue imposé au fil d'exécution courant seulement (export dans une autre langue) : jamais l'interface


_DIAG = False  # repasser à True en cas de nouveau diagnostic nécessaire


def available_languages() -> list[str]:
    """Liste les codes langue disponibles (un par fichier .json dans LANGUES_DIR)."""
    if not LANGUES_DIR.is_dir():
        return [DEFAULT_LANGUAGE]
    codes = sorted(p.stem for p in LANGUES_DIR.glob("*.json"))
    return codes or [DEFAULT_LANGUAGE]


def _system_names() -> list[str]:
    """Noms de locale du système, par ordre de priorité (LANGUAGE, LC_ALL, LC_MESSAGES, LANG, GLib, /etc/locale.conf)."""
    names: list[str] = []
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        names += os.environ.get(var, "").split(":")
    try:
        from gi.repository import GLib
        names += list(GLib.get_language_names())
    except Exception:
        journaliser_erreur()
    try:
        for line in Path("/etc/locale.conf").read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:LANGUAGE|LC_MESSAGES|LANG)\s*=\s*\"?([^\"\s]+)", line)
            if m:
                names.append(m.group(1))
    except OSError:
        signaler_erreur()
    return names


_REGIONS = {"en": "US", "fr": "FR", "es": "ES", "de": "DE", "it": "IT", "pt": "PT"}  # région par défaut d'une langue sans région


def speech_language(cfg) -> str:
    """Langue de la reconnaissance vocale : réglage `stt_language` s'il est rempli, sinon la langue choisie pour
    l'application (réglage `language`), sinon celle du système (« fr_CA.UTF-8 » -> « fr-CA »), sinon l'anglais (en-US)."""
    v = str((cfg or {}).get("stt_language") or "").strip()
    if v:
        return v
    appli = str((cfg or {}).get("language") or "").strip().lower()
    if appli and appli != AUTO_LANGUAGE and appli in available_languages():
        return f"{appli}-{_REGIONS[appli]}" if appli in _REGIONS else appli
    for name in _system_names():
        m = re.match(r"([A-Za-z]{2,3})(?:[_-]([A-Za-z]{2}))?(?![A-Za-z])", name.strip())
        if m and m.group(1).lower() not in ("c", "posix"):
            lang = m.group(1).lower()
            region = (m.group(2) or _REGIONS.get(lang, "")).upper()
            return f"{lang}-{region}" if region else lang
    return "en-US"


def detect_system_language() -> str:
    """Langue du système (LANGUAGE, LC_ALL, LC_MESSAGES, LANG, GLib, puis
    /etc/locale.conf pour un lancement sans session, ex. systemd) pour
    laquelle un JSON existe dans i18n_defaults/ ; sinon FALLBACK_LANGUAGE
    (anglais). « C »/« POSIX » (aucune langue) sont ignorés."""
    names = _system_names()
    codes = available_languages()
    for name in names:
        code = re.split(r"[_.@-]", name.strip().lower())[0]
        if code in codes:
            return code
    return FALLBACK_LANGUAGE if FALLBACK_LANGUAGE in codes else DEFAULT_LANGUAGE


def resolve_language(code: str | None) -> str:
    """Code réellement chargé : `code` s'il existe dans i18n_defaults/, sinon
    (vide, "auto", langue absente) la langue du système, sinon l'anglais."""
    return code if code and code in available_languages() else detect_system_language()


def _load_json(code: str) -> dict[str, str]:
    path = LANGUES_DIR / f"{code}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        global_log(f"⚠️ Langue '{code}' introuvable ou invalide ({path}) : {type(e).__name__} - {e}")
        return {}


def init_default_catalog() -> None:
    """Charge fr.json comme filet de secours, une fois au démarrage — avant
    même que load_language() ait choisi la langue active. Sans ce filet,
    une clé absente d'une traduction incomplète (en.json partiel, par
    exemple) afficherait la clé technique brute plutôt que le français."""
    global _default_catalog
    _default_catalog = _load_json(DEFAULT_LANGUAGE)


def load_language(code: str | None = None) -> None:
    """Charge le fichier de langue `code`.json en mémoire comme catalogue actif.
    `code` vide, "auto" ou sans fichier : langue du système (voir
    resolve_language), anglais par défaut."""
    global _catalog, _current_language
    if not _default_catalog:
        init_default_catalog()
    code = resolve_language(code)
    _catalog = _load_json(code)
    _current_language = code
    if _DIAG:
        global_log(f"🔍 [i18n] load_language('{code}') depuis {LANGUES_DIR / f'{code}.json'} "
                    f"-> {len(_catalog)} clés chargées | filet fr.json -> {len(_default_catalog)} clés")
        probe = "widgets/control_panel.py:329:1"
        global_log(f"🔍 [i18n] sonde '{probe}' : dans _catalog={probe in _catalog} | "
                    f"dans _default_catalog={probe in _default_catalog}")


def current_language() -> str:
    return _current_language


def set_show_keys(enabled: bool) -> None:
    """Active/désactive le mode repérage : chaque t()/tf() affiche alors sa
    clé (fichier:ligne:colonne) à l'écran, pour retrouver à quelle entrée de
    fr.json correspond un texte visible. S'applique à la prochaine
    construction de l'interface (_rebuild_ui)."""
    global _show_keys
    _show_keys = bool(enabled)


def show_keys() -> bool:
    return _show_keys


def t(key: str) -> str:
    """Traduit `key` (clé fichier:ligne:colonne générée par i18n_extract.py)
    en utilisant le catalogue de la langue active. Si la clé y est absente,
    on retombe sur fr.json (le texte d'origine n'existe plus dans le code
    depuis i18n_patch.py) ; si même fr.json ne l'a pas (clé jamais
    extraite, ou extraction non synchronisée avec le code), voir
    _fallback_label() ci-dessous — jamais d'exception, jamais de texte
    inventé, jamais de plantage."""
    if _show_keys:
        return key
    if not _catalog and not _default_catalog:  # lancement sans load_language (écran des conditions d'utilisation autonome)
        load_language(AUTO_LANGUAGE)
    cat = getattr(_local, "cat", None) or _catalog  # langue imposée à CE fil (export) sinon langue active
    if cat.get(key):  # valeur vide = clé non traduite -> repli, comme côté Django
        return cat[key]
    if key in _default_catalog:
        return _default_catalog[key]
    if key not in _missing_keys_warned:
        _missing_keys_warned.add(key)
        print(f"⚠️ [i18n] clé sans traduction : '{key}'", flush=True)
    if _DIAG:
        global_log(f"⚠️ [i18n] clé introuvable : '{key}' | LANGUES_DIR={LANGUES_DIR} | "
                    f"_catalog a {len(_catalog)} clés, _default_catalog a {len(_default_catalog)} clés")
    return _fallback_label(key)


def t_ou(key: str, defaut: str) -> str:
    """t(key) si la clé existe dans un catalogue, sinon `defaut` (texte source) : pour les textes de données
    (catalogues no-code) dont le français reste dans le code — jamais de repère « ⚠ »."""
    if _show_keys:
        return key
    if not _catalog and not _default_catalog:
        load_language(AUTO_LANGUAGE)
    return t(key) if ((getattr(_local, "cat", None) or _catalog).get(key) or key in _default_catalog) else defaut


def t_const(texte: str, portee: str) -> str:
    """Texte d'une TABLE CONSTANTE (liste/dict/tuple de niveau module ou classe, évaluée avant le choix de la langue — donc
    sans t() possible). Le français reste dans la table ; le SITE D'AFFICHAGE appelle t_const(texte, "fichier.py").
    Clé du catalogue : « fichier.py:const:<texte français> ». Clé absente (texte dynamique, nom de variable…) -> `texte`
    inchangé, jamais de repère « ⚠ » : c'est une donnée, pas un libellé manquant."""
    if not texte:
        return texte
    return t_ou(f"{portee}:const:{texte}", texte)


def _catalogue(code: str) -> dict[str, str]:
    """Catalogue de la langue `code` (mis en cache) ; vide si cette langue n'existe pas."""
    if code == _current_language and _catalog:
        return _catalog
    if code not in _catalogues_lang:
        _catalogues_lang[code] = _load_json(code) if code in available_languages() else {}
    return _catalogues_lang[code]


def t_prompt(key: str, *args) -> str:
    """Texte d'un PROMPT ENVOYÉ À L'IA, dans la langue de l'interface (français -> prompt français, anglais -> prompt anglais).
    Langue active d'abord ; si elle n'a pas ce prompt (langue incomplète), l'ANGLAIS plutôt que le français (langue la plus
    comprise des modèles) ; en dernier recours fr.json. Chaîne vide si la clé n'existe nulle part. `args` : gabarit
    {0}, {1}… (str.format) ; gabarit invalide -> texte brut, jamais d'exception."""
    if not _catalog and not _default_catalog:
        load_language(AUTO_LANGUAGE)
    texte = (getattr(_local, "cat", None) or _catalog).get(key) or _catalogue("en").get(key) or _default_catalog.get(key, "")
    if texte and args:
        try:
            return texte.format(*args)
        except (KeyError, IndexError, ValueError):
            return texte
    return texte


def prompt_texts(key: str) -> set[str]:
    """Le texte d'un prompt dans TOUTES les langues installées (pour reconnaître un prompt resté tel que livré)."""
    out = {_default_catalog.get(key, "")}
    for code in available_languages():
        out.add(_catalogue(code).get(key, ""))
    out.discard("")
    return out


def _fallback_label(key: str) -> str:
    """Dernier recours quand `key` n'existe dans AUCUN catalogue : on ne
    fabrique jamais un texte de remplacement inventé à la place (un
    message d'état Tor/Gunicorn/service mal deviné afficherait alors une
    fausse confirmation ou une fausse erreur) — on affiche seulement un
    repère court, préfixé ⚠, plutôt que la clé technique brute complète
    (fichier:ligne:colonne) : assez lisible pour ne pas ressembler à un
    bug d'affichage, assez distinct pour rester repérable et grep-able
    par qui doit écrire la vraie traduction dans i18n_defaults/fr.json."""
    tail = key.rsplit("/", 1)[-1]
    return f"⚠ {tail}"


def tf(key: str, *args, **kwargs) -> str:
    """Comme t(key), mais pour les gabarits issus d'une f-string convertie
    par i18n_patch_fstrings.py (contient des emplacements {0}, {1}, ... au
    format str.format) : reconstruit dynamiquement le texte final en
    appliquant .format(*args, **kwargs) sur la traduction — à partir du
    MÊME catalogue JSON que t(), aucun fichier séparé. Si une traduction
    mal formée laisse un gabarit invalide (accolade orpheline, index hors
    limites), on retombe sur le gabarit brut plutôt que de planter
    l'interface."""
    if _show_keys:
        return key
    template = t(key)
    try:
        return template.format(*args, **kwargs)
    except (KeyError, IndexError, ValueError) as e:
        print(f"⚠️ Gabarit de traduction invalide pour '{key}' : {type(e).__name__} - {e}", flush=True)
        return template


_catalogues_lang: dict[str, dict[str, str]] = {}


def t_lang(key: str, code: str) -> str:
    """Texte de `key` dans la langue `code` (indépendamment de la langue active) : pour les écrans multilingues
    par nature (conditions d'utilisation affichées en plusieurs langues). Repli : langue active, puis fr.json."""
    if _show_keys:
        return key
    if code == _current_language:
        return t(key)
    if code in available_languages():
        if code not in _catalogues_lang:
            _catalogues_lang[code] = _load_json(code)
        v = _catalogues_lang[code].get(key)
        if v:
            return v
    return t(key)


@contextmanager
def langue_temporaire(code: str | None):
    """Dans ce bloc, t()/tf()/t_ou() du FIL COURANT répondent dans la langue `code` ; les autres fils (l'interface) gardent la langue active.
    Sert aux exports (PDF, Word) dans une autre langue sans reconstruire l'interface. `code` vide ou déjà active : rien ne change.
    Clé absente de cette langue : repli sur fr.json, comme t()."""
    prev = getattr(_local, "cat", None)
    if code and code != _current_language and code in available_languages():
        if code not in _catalogues_lang:
            _catalogues_lang[code] = _load_json(code)
        _local.cat = _catalogues_lang[code]
    try:
        yield
    finally:
        _local.cat = prev
