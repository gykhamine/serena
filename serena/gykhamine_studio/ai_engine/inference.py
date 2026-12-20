"""inference — appel du moteur d'inférence et mise en forme du texte.

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..erreurs import signaler_erreur
import requests, textwrap
from ..net_dualstack import http_url
from ..model_rotation import llama_request_model, inference_target, endpoint_override
from ..database import record_token_usage


def _hard_wrap(text: str, width: int = 70) -> str:
    """Force des retours à la ligne réels (\\n) tous les `width` caractères.
    Contrairement au wrap automatique d'un Gtk.Label (qui dépend de la
    négociation de taille GTK/Pango et peut échouer à se déclencher assez
    tôt sur du texte dense type JSON), ceci insère les sauts de ligne
    directement dans la chaîne AVANT affichage : la largeur de la bulle ne
    peut alors plus jamais dépasser `width` caractères, quel que soit le
    contenu ni le comportement du moteur de layout."""
    if not text:
        return text
    out_lines = []
    for line in text.split("\n"):
        if len(line) <= width:
            out_lines.append(line)
            continue
        # On préserve l'indentation de tête (utile pour le JSON) sur chaque
        # ligne recoupée. On ne coupe qu'aux espaces (break_long_words=False)
        # pour ne jamais scinder un mot normal en deux ; un mot isolé plus
        # long que `width` (ex: chemin de fichier) dépassera alors la bulle
        # sur cette seule ligne, mais c'est un cas rare — le wrap GTK du
        # Gtk.Label (WORD_CHAR) sert de filet pour ce cas précis.
        indent = line[:len(line) - len(line.lstrip())]
        wrapped = textwrap.wrap(
            line, width=width, initial_indent=indent, subsequent_indent=indent,
            break_long_words=False, break_on_hyphens=False,
        )
        out_lines.extend(wrapped or [""])
    return "\n".join(out_lines)


def _moteur_inference_appel(cfg, payload, timeout=12000):
    """Point UNIQUE de communication avec le serveur d'inférence LLM (chat
    completions), utilisé par tous les modes (édition, fichier entier, mode
    Projet…). Local (llama.cpp) par défaut ; si `llama_url_externe` est
    renseigné dans la config, bascule automatiquement sur ce moteur externe
    (compatible OpenAI, potentiellement bien plus rapide) — de façon
    totalement transparente : même schéma d'appel, même format de réponse,
    l'utilisateur ne voit qu'un éventuel gain de vitesse."""
    # Aiguillage à chaud (menu du compteur de tokens) : prioritaire sur tout, valable dès cette requête, sans toucher à la configuration.
    chaud, mode_chaud = inference_target(cfg)
    externe = (cfg.get("llama_url_externe") or "").strip()
    if chaud and mode_chaud != "externe":
        url, headers = chaud, {}
        mid = llama_request_model(cfg, port=endpoint_override()["port"] or None) if mode_chaud == "local" else ""   # port basculé = autre serveur Llama, son propre modèle
        if mid:
            payload = {**payload, "model": mid}
    elif externe:
        url = chaud or externe.rstrip("/")   # « externe » à chaud : même adresse, port changé
        url = url if url.endswith("/chat/completions") else f"{url}/chat/completions"
        headers = {"Authorization": f"Bearer {cfg.get('llama_cle_api', '')}"} if cfg.get("llama_cle_api") else {}
        if cfg.get("llama_modele_externe"):
            payload = {**payload, "model": cfg["llama_modele_externe"]}
    else:
        host = cfg.get("llama_host", "127.0.0.1")
        port = cfg.get("llama_port", 8080) or 8080
        url, headers = http_url(host, port, "/v1/chat/completions"), {}
        mid = llama_request_model(cfg)   # llama-server en mode routeur : la requête nomme le modèle actif (vide en lancement classique)
        if mid:
            payload = {**payload, "model": mid}
    resp = requests.post(url, json=payload, headers=headers, timeout=timeout)
    # Compteur de tokens (headerbar) : les réponses chat/completions non
    # streamées (toujours le cas ici, "stream": False) incluent un objet
    # "usage" (format OpenAI, respecté aussi par llama.cpp) — comptabilisé
    # ici, au point unique d'appel, pour couvrir tous les modes (édition,
    # fichier entier, mode Projet, chats...) sans instrumenter chaque appelant.
    try:
        if resp.ok:
            usage = resp.json().get("usage")
            if usage:
                record_token_usage(cfg, usage)
    except Exception:
        signaler_erreur()  # jamais bloquant pour la réponse IA elle-même
    return resp
