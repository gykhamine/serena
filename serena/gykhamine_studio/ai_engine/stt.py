"""stt — reconnaissance vocale (whisper.cpp, PyAudio).

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..erreurs import signaler_erreur
import threading, subprocess, os, re, time, traceback
from pathlib import Path
from ..config import global_log, get_graphical_session_user
from ..database import is_port_in_use, find_free_port
from ..i18n import speech_language, tf
from ..net_dualstack import url_host
from .. import ai_instances, model_rotation
from ..i18n import t


#  SERVEUR WHISPER.CPP (STT) — lancé et géré comme llama.cpp (processus HTTP
#  local), avec gestion des conflits de port au moment de l'inférence.
# ═══════════════════════════════════════════════════════════════════════
_whisper_proc = None          # processus whisper-server lancé par l'app (ou None)


_whisper_host_port = (None, None)  # (host, port) réellement utilisés par ce processus


_whisper_lock = threading.Lock()


_whisper_model = ""            # modèle réellement chargé par ce processus (pour un changement de modèle à chaud)


def _ensure_whisper_server(cfg: dict) -> tuple[str, int, str]:
    """S'assure qu'un serveur whisper.cpp (whisper-server) tourne et renvoie
    (host, port, erreur). Gère les conflits de port *au moment de l'inférence*
    (et non au démarrage de l'app) : si le port configuré est déjà occupé —
    que ce soit par une instance perdue (redémarrage de l'app) ou par un
    processus tiers — on bascule automatiquement sur un port libre du pool
    configuré (comme le fait déjà l'app pour Django/Gunicorn/llama.cpp), au
    lieu d'échouer sèchement. Le serveur déjà lancé par l'app est réutilisé
    tant qu'il répond, pour éviter d'en relancer un à chaque dictée."""
    global _whisper_proc, _whisper_host_port, _whisper_model
    modele = Path(str(cfg.get("whisper_model_path") or "")).name
    if re.search(r"\.en(-\w+)?\.bin$", modele) and not speech_language(cfg).lower().startswith("en"):
        return None, None, tf("stt:whisper_anglais_seul", modele)
    # Serveur déjà lancé sur le port réglé (Control Panel, page web) : utilisé tel quel, sans en démarrer un second.
    with _whisper_lock:
        hote_regle, port_regle = cfg.get("whisper_host") or "127.0.0.1", int(cfg.get("whisper_port") or 8081)
        a_nous = _whisper_proc is not None and _whisper_proc.poll() is None
        if not a_nous and is_port_in_use(port_regle, host=hote_regle) and str(port_regle) in map(str, ai_instances.discover("whisper")):
            return hote_regle, port_regle, None
    bin_path = (cfg.get("whisper_server_path") or "").strip()
    model_path = (cfg.get("whisper_model_path") or "").strip()
    if not bin_path or not model_path:
        return None, None, t("ai_engine/stt.py:v:36:27")
    if not Path(bin_path).exists():
        return None, None, tf("ai_engine/stt.py:v:38:27", bin_path)
    if not Path(model_path).exists():
        return None, None, tf("ai_engine/stt.py:v:40:27", model_path)

    host = cfg.get("whisper_host", "127.0.0.1") or "127.0.0.1"

    with _whisper_lock:
        # Un serveur déjà lancé par nous, toujours vivant et toujours à
        # l'écoute sur son port ? On le réutilise tel quel (pas de relance
        # inutile à chaque clic sur le micro).
        if _whisper_proc and _whisper_proc.poll() is None:
            h, p = _whisper_host_port
            if p and is_port_in_use(p, host=host):
                if not _whisper_model or _whisper_model == model_path:
                    return h, p, None
                # Modèle changé dans les réglages : rechargement à chaud (POST /load), le serveur n'est pas coupé.
                # Échec -> on retombe sur la relance ci-dessous.
                res = model_rotation.swap("whisper", {**cfg, "whisper_host": h, "whisper_port": str(p)}, model_path)
                if res.ok:
                    _whisper_model = model_path
                    return h, p, None
                global_log(res.message)
            # Le process existe encore mais n'écoute plus (crash silencieux) :
            # on le nettoie et on relance ci-dessous.
            try:
                _whisper_proc.terminate()
            except Exception:
                signaler_erreur()
            _whisper_proc = None

        preferred = int(cfg.get("whisper_port") or 8081)
        port = preferred
        if is_port_in_use(port, host=host):
            # Conflit détecté seulement maintenant, à l'inférence : soit un
            # autre service occupe déjà ce port, soit c'est une instance de
            # whisper-server orpheline d'une précédente session — dans les
            # deux cas on ne coupe rien qui ne nous appartient pas, on
            # bascule simplement sur un autre port libre.
            #
            # Recherche dédiée AUTOUR du port whisper (8081, 8082, …) plutôt
            # que dans le pool générique "default_port_range" (utilisé par
            # Django/Gunicorn) ou sur le port de llama.cpp (8080) : on évite
            # ainsi de rebondir sur un port déjà occupé par un autre service
            # de l'app elle-même.
            if cfg.get("whisper_auto_port", True):
                start = int(cfg.get("whisper_port_range_start") or preferred + 1)
                end = int(cfg.get("whisper_port_range_end") or preferred + 20)
                new_port = find_free_port(start, end, host=host)
                if not new_port:
                    return None, None, tf("ai_engine/stt.py:v:79:39", port, start, end)
                global_log(tf("ai_engine/stt.py:log:81:27", port, new_port))
                port = new_port
            else:
                return None, None, tf("ai_engine/stt.py:v:83:35", port)

        cmd = [bin_path, "-m", model_path, "--host", host, "--port", str(port)]
        global_log(tf("ai_engine/stt.py:log:87:19", url_host(host), port))
        try:
            _whisper_proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except Exception as e:
            global_log(tf("ai_engine/stt.py:log:91:23", type(e).__name__, e, traceback.format_exc()))
            return None, None, tf("ai_engine/stt.py:v:91:31", e)

        # Attente courte que le port soit effectivement à l'écoute (le
        # chargement du modèle peut prendre quelques secondes).
        for _ in range(50):  # jusqu'à ~10s
            if _whisper_proc.poll() is not None:
                return None, None, t("ai_engine/stt.py:v:97:35")
            if is_port_in_use(port, host=host):
                break
            time.sleep(0.2)
        else:
            return None, None, t("ai_engine/stt.py:v:102:31")

        _whisper_host_port = (host, port)
        _whisper_model = model_path
        return host, port, None


# ═══════════════════════════════════════════════════════════════════════


def _ensure_pipewire_env_for_root():
    """Si ce process tourne en root (app lancée avec sudo pour d'autres
    fonctions système du Panneau de contrôle), PortAudio ne trouve jamais le
    micro : root a son propre XDG_RUNTIME_DIR (/run/user/0), où aucun
    serveur PipeWire/Pulse ne tourne réellement, donc aucun device 'pulse'
    valide n'est énuméré — exactement le même problème déjà rencontré et
    corrigé pour le bus D-Bus de session (gnome-extensions, dconf, voir
    config.as_session_user). Le micro fonctionne pourtant très bien dans
    les autres applications, lancées elles dans la vraie session utilisateur.

    On force donc XDG_RUNTIME_DIR (+ PULSE_SERVER en filet de sécurité) vers
    le runtime dir de l'utilisateur graphique réel avant toute init de
    PyAudio. Sans effet si le process ne tourne pas en root."""
    if os.geteuid() != 0:
        return
    uid, uname = get_graphical_session_user()
    if not uname:
        return
    os.environ["XDG_RUNTIME_DIR"] = f"/run/user/{uid}"
    os.environ.setdefault("PULSE_SERVER", f"unix:/run/user/{uid}/pulse/native")


def _safe_pyaudio_new():
    """Instancie pyaudio.PyAudio() en forçant explicitement le device PipeWire.

    Sur Fedora Workstation (PipeWire par défaut depuis Fedora 35, confirmé
    sur Fedora 44 avec les paquets pipewire / pipewire-pulseaudio /
    wireplumber), PortAudio énumère plusieurs devices ALSA "fantômes"
    (surround40, surround51, iec958, dmix, hw:X,Y bruts...) dont l'ouverture
    provoque un SIGABRT (Assertion failed dans PortAudio) ou un simple
    échec silencieux. Le seul device fiable est celui exposé par le plugin
    ALSA de PipeWire, nommé 'pulse' (paquet pipewire-pulseaudio) ou parfois
    'pipewire' selon la version. On EXIGE ce device : aucun fallback vers
    un device ALSA brut n'est tenté, pour éviter tout crash.

    Retourne un PyAudio déjà configuré, avec pa._gscode_input_index pointant
    vers le device PipeWire sélectionné, ou lève RuntimeError si PipeWire
    n'est pas détecté.
    """
    import sys

    _ensure_pipewire_env_for_root()

    # Supprimer stderr de PortAudio (warnings ALSA) sans toucher stdout
    devnull_fd = os.open(os.devnull, os.O_WRONLY)
    old_stderr = os.dup(2)
    os.dup2(devnull_fd, 2)
    os.close(devnull_fd)
    try:
        import pyaudio as _pa
        pa = _pa.PyAudio()
    except Exception as e:
        os.dup2(old_stderr, 2)
        os.close(old_stderr)
        raise RuntimeError(
            f"PortAudio indisponible : {e}\n"
            "Sur Fedora Workstation (44+) : sudo dnf install pipewire-alsa pipewire-pulseaudio"
        )
    finally:
        os.dup2(old_stderr, 2)
        os.close(old_stderr)

    # Ne retenir QUE les devices d'entrée exposés par PipeWire (nom exact
    # 'pulse', ou contenant 'pipewire'/'pulse'). Priorité au nom exact
    # 'pulse', qui est celui du plugin ALSA généré par pipewire-pulseaudio
    # sur Fedora. Aucun fallback vers un device ALSA brut : un device
    # fantôme (surround*, iec958, hw:X,Y, dmix...) peut faire planter
    # PortAudio (SIGABRT) au lieu de simplement échouer proprement.
    best_index = None
    best_rank = -1  # 2 = nom exact "pulse", 1 = contient pipewire/pulse
    candidates = []
    for i in range(pa.get_device_count()):
        try:
            info = pa.get_device_info_by_index(i)
        except Exception:
            continue
        if info.get("maxInputChannels", 0) < 1:
            continue
        raw_name = info.get("name") or ""
        name = raw_name.strip().lower()
        if name == "pulse":
            rank = 2
        elif "pipewire" in name or "pulse" in name:
            rank = 1
        else:
            continue  # device ALSA brut : ignoré, jamais utilisé en fallback
        candidates.append((rank, i, raw_name))
        if rank > best_rank:
            best_rank = rank
            best_index = i

    if best_index is None:
        pa.terminate()
        hint_root = (
            "  0) L'app tourne en root et aucune session graphique n'a pu être "
            "détectée pour s'y rattacher (voir _ensure_pipewire_env_for_root) — "
            "relancez-la normalement, ou vérifiez que SUDO_USER est bien défini.\n"
            if os.geteuid() == 0 else ""
        )
        raise RuntimeError(
            tf("ai_engine/stt.py:r:210:12", hint_root)
        )

    pa._gscode_input_index = best_index
    return pa


def _recognize_audio_standalone(r, audio, engine: str, lang: str,
                                 sphinx_model_dir: str, sphinx_lm_path: str, sphinx_dict_path: str,
                                 cfg: dict = None) -> tuple[str, str]:
    """Reconnaissance via SpeechRecognition (moteurs google/sphinx) à partir
    d'un objet AudioData déjà construit (audio capturé manuellement puis
    rejoué via sr.AudioFile). Fonction module-level (aucune dépendance à
    self) afin d'être appelable depuis n'importe quel thread."""
    import speech_recognition as sr
    text, error = "", ""
    if engine == "sphinx":
        try:
            if sphinx_model_dir and sphinx_lm_path and sphinx_dict_path:
                text = r.recognize_sphinx(audio, language=(sphinx_model_dir, sphinx_lm_path, sphinx_dict_path))
            else:
                text = r.recognize_sphinx(audio, language=lang.replace("-", "_"))
        except sr.UnknownValueError:
            error = t("stt:sphinx_incompris")
        except sr.RequestError as e:
            error = tf("stt:sphinx_absent", e)
        except Exception as e:
            error = tf("ai_engine/stt.py:r:238:20", type(e).__name__, e)
    else:
        try:
            text = r.recognize_google(audio, language=lang)
        except sr.UnknownValueError:
            error = t("stt:google_incompris")
        except sr.RequestError as e:
            error = tf("stt:google_absent", e)
        except Exception as e:
            error = tf("ai_engine/stt.py:r:247:20", type(e).__name__, e)
    return text, error
