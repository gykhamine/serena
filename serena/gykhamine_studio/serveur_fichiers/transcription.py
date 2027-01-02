"""Dictée de la page : le son reçu (WAV 16 kHz mono) suit la reconnaissance vocale réglée dans Serena,
comme le bouton micro du bureau (whisper.cpp, Google ou Sphinx)."""
from __future__ import annotations

import io
import json
import re

from .edition import _serena


def synthetiser(cfg: dict, demande: str) -> bytes:
    """Son WAV du texte demandé par parler(), par le serveur CrispASR réglé dans Serena. ValueError : à montrer."""
    import requests
    d = json.loads(demande)
    # sans le Markdown ni le code, illisibles à voix haute
    texte = re.sub(r"```.*?```|[*_#>`]+", " ", str(d["texte"]), flags=re.DOTALL)
    texte = " ".join(texte.split())
    if not texte:
        raise ValueError("")
    corps = {"model": cfg.get("crispasr_backend", "kokoro"), "input": texte, "response_format": "wav"}
    if voix := d.get("voix") or cfg.get("crispasr_voice", ""):
        corps["voice"] = voix
    url = _serena("net_dualstack").http_url(cfg.get("crispasr_host", "127.0.0.1"), cfg.get("crispasr_port", "8082"), "/v1/audio/speech")
    try:
        r = requests.post(url, json=corps, timeout=(10, 300))
    except requests.exceptions.RequestException as exc:
        raise ValueError(f"CrispASR : {exc}") from exc
    if not r.ok:
        raise ValueError(f"CrispASR : HTTP {r.status_code} {r.text[:200]}")
    return r.content


def transcrire(cfg: dict, wav: bytes, textes: dict) -> str:
    """Rend le texte reconnu. ValueError : message à montrer sur la page."""
    if not cfg.get("stt_enabled", True):
        raise ValueError(textes["fp_dictee_inactive"])
    stt = _serena("ai_engine.stt")
    moteur = cfg.get("stt_engine", "google")
    langue = _serena("i18n").speech_language(cfg)
    texte, erreur = "", ""
    if moteur == "whispercpp":
        import requests
        hote, port, erreur = stt._ensure_whisper_server(cfg)
        if not erreur:
            try:
                r = requests.post(_serena("net_dualstack").http_url(hote, port, "/inference"),
                                  files={"file": ("audio.wav", wav, "audio/wav")},
                                  data={"response_format": "text", "translate": "false", "language": (langue or "fr").split("-")[0]},
                                  timeout=(10, None))      # aucune limite sur la durée d'une longue dictée
            except requests.exceptions.RequestException as exc:
                raise ValueError(str(exc)) from exc
            if r.ok:
                texte = r.text.strip()
            else:
                erreur = f"HTTP {r.status_code} : {r.text}"
    else:
        import speech_recognition as sr
        reconnaisseur = sr.Recognizer()
        with sr.AudioFile(io.BytesIO(wav)) as source:
            audio = reconnaisseur.record(source)
        texte, erreur = stt._recognize_audio_standalone(
            reconnaisseur, audio, moteur, langue, *(str(cfg.get(c) or "").strip() for c in
                                                    ("sphinx_model_dir", "sphinx_lm_path", "sphinx_dict_path")), cfg)
    if not texte:
        raise ValueError(erreur or textes["fp_dictee_vide"])
    return texte
