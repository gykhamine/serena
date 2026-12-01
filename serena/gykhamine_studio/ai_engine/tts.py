"""tts — réponse vocale automatique (TTS).

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..erreurs import signaler_erreur
import re, requests, threading, subprocess, os, traceback
from ..config import global_log
from ..net_dualstack import http_url, url_host
from ..i18n import t, tf


#  RÉPONSE VOCALE AUTOMATIQUE (TTS) — synthétise et joue à voix haute le
#  texte d'une réponse IA via le serveur crispasr déjà configuré (Réglages
#  → CrispASR), sans bloquer l'UI GTK. Contrôlé par le toggle "tts_auto_speak".
# ═══════════════════════════════════════════════════════════════════════
_tts_play_lock = threading.Lock()   # évite de superposer plusieurs lectures simultanées


_tts_current_proc = None            # processus de lecture audio en cours (paplay/aplay/ffplay)


def _tts_clean_text(text: str) -> str:
    """Nettoie le texte avant synthèse : retire le Markdown/code lourd pour
    éviter de faire lire des blocs de code, des URLs ou des symboles bruts."""
    if not text:
        return ""
    # Retire les blocs de code ```...``` (souvent illisibles à l'oral)
    text = re.sub(r"```.*?```", " (bloc de code) ", text, flags=re.DOTALL)
    # Retire le code inline `...`
    text = re.sub(r"`([^`]*)`", r"\1", text)
    # Retire les emojis/décorations Markdown simples
    text = re.sub(r"[*_#>]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _tts_play_audio_file(path: str):
    """Joue un fichier audio via le premier lecteur disponible sur le système
    (paplay pour PulseAudio/PipeWire, sinon aplay, sinon ffplay)."""
    global _tts_current_proc
    players = [
        ["paplay", path],
        ["aplay", path],
        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path],
    ]
    for cmd in players:
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            _tts_current_proc = proc
            proc.wait()
            return
        except FileNotFoundError:
            continue
        except Exception as e:
            global_log(tf("ai_engine/tts.py:log:51:23", cmd[0], e))
            return
    global_log(t("ai_engine/tts.py:log:53:15"))


def _tts_speak_thread(text: str, cfg: dict):
    clean = _tts_clean_text(text)
    if not clean:
        return
    host = cfg.get("crispasr_host", "127.0.0.1")
    port = cfg.get("crispasr_port", "8082")
    backend = cfg.get("crispasr_backend", "kokoro")
    voice = cfg.get("crispasr_voice", "")
    with _tts_play_lock:
        try:
            payload = {"model": backend, "input": clean, "response_format": "wav"}
            if voice:
                payload["voice"] = voice
            resp = requests.post(
                http_url(host, port, "/v1/audio/speech"),
                json=payload,
                timeout=60,
            )
            if not resp.ok:
                global_log(tf("ai_engine/tts.py:log:75:27", resp.status_code, resp.text[:200]))
                return
            import tempfile
            fd, wav_path = tempfile.mkstemp(prefix="gscode_tts_", suffix=".wav")
            with os.fdopen(fd, "wb") as f:
                f.write(resp.content)
            try:
                _tts_play_audio_file(wav_path)
            finally:
                try:
                    os.remove(wav_path)
                except Exception:
                    signaler_erreur()
        except requests.exceptions.RequestException as e:
            global_log(tf("ai_engine/tts.py:log:89:23", url_host(host), port, e))
        except Exception as e:
            global_log(tf("ai_engine/tts.py:log:92:23", type(e).__name__, e, traceback.format_exc()))


def speak_ai_response(text: str, cfg: dict):
    """Lance la synthèse + lecture vocale d'une réponse IA dans un thread
    séparé, si le toggle "tts_auto_speak" est actif dans la config fournie."""
    if not cfg or not cfg.get("tts_auto_speak", False):
        return
    if not text or not text.strip():
        return
    threading.Thread(target=_tts_speak_thread, args=(text, cfg), daemon=True).start()
