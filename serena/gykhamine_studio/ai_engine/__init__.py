"""Module généré automatiquement depuis gy.py

NOTE (passage à async_utils.run_async) : la quasi-totalité des appels
bloquants de ce fichier (appels réseau à l'IA via _moteur_inference_appel,
sous-processus git/whisper.cpp/lecteur audio, capture micro PyAudio...)
étaient DÉJÀ sortis du thread GTK principal via le patron manuel
`threading.Thread(target=..., daemon=True).start()` + `GLib.idle_add(...)`
pour chaque mise à jour de widget — c'est justement ce patron, observé ici
en premier, qui a inspiré la généralisation faite dans async_utils.py (voir
sa docstring). Ces call-sites remplissent déjà l'objectif (ne jamais geler
l'UI) et n'ont pas été réécrits avec run_async/StaleGuard un par un : le
risque de régression sur ce fichier volumineux et généré dépassait le
bénéfice (aucun changement de comportement, juste un nom d'API différent).
Seul un VRAI point bloquant non threadé a été trouvé et corrigé :
ProjectGeneratorDialog._on_write_files (écriture disque de plusieurs
fichiers, exécutée directement dans le gestionnaire de clic) — désormais
sur run_async, cf. plus bas.

[Package scinde de `ai_engine.py` — voir scripts/scinder_module.py. Les noms d'origine sont re-exportes ici.]
"""
from .stt import (
    _whisper_lock, _ensure_whisper_server, _ensure_pipewire_env_for_root, _safe_pyaudio_new,
    _recognize_audio_standalone,
)
from .inference import _hard_wrap, _moteur_inference_appel
from .tts import _tts_play_lock, _tts_clean_text, _tts_play_audio_file, _tts_speak_thread, speak_ai_response
from .chat_view import _ChatView
from .block_engine import BlockAIEngine
from .explain_dialogs import AIModificationDialog, LineRangeBar, AIExplainPane, AIExplainDialog
from .setup_dialogs import LlamaSetupDialog, WhisperSetupDialog, CrispTTSSetupDialog
from .assist_dialogs import LogAnalyzerDialog, AICmdGeneratorDialog, BusinessProcessDialog
from .project_generator import ProjectGeneratorDialog
from .file_generator import FileAIGeneratorDialog
