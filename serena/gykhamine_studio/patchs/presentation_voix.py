"""Voix par diapositive dans le studio de présentations : icônes (ui_icons) et textes fr/en. Idempotent. Le code (presentation_core.py,
widgets/presentation_voice.py, widgets/presentation_studio.py) est livré directement dans le projet."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S, V, U = "widgets/presentation_studio.py:", "widgets/presentation_voice.py:", "ui_icons.py:"
ICONS = {  # clé : (icône GTK symbolique, fr, en)
    "pres_voice_import": ("audio-x-generic-symbolic", "Importer la voix : un fichier audio, quelle que soit son extension", "Import the voice: an audio file, whatever its extension"),
    "pres_voice_rec": ("audio-input-microphone-symbolic", "Enregistrer la voix au micro", "Record the voice with the microphone"),
    "pres_voice_stop": ("media-playback-stop-symbolic", "Arrêter l'enregistrement", "Stop recording"),
    "pres_voice_use": ("object-select-symbolic", "Utiliser cet enregistrement comme voix de la diapositive", "Use this recording as the slide voice"),
    "pres_voice_cancel": ("window-close-symbolic", "Annuler", "Cancel"),
}
TEXTS = {  # clé : (fr, en)
    S + "voice": ("Voix (lecture complète et vidéo MP4 seulement, pas le fichier PowerPoint)", "Voice (full playback and MP4 video only, not the PowerPoint file)"),
    S + "voice_none": ("Aucune voix", "No voice"),
    S + "voice_gone": ("Fichier de voix introuvable", "Voice file not found"),
    S + "voice_info": ("{0} — {1} s", "{0} — {1} s"),
    S + "voice_import": ("Choisir un fichier audio pour la voix", "Choose an audio file for the voice"),
    S + "voice_longer": ("Voix ajoutée : la diapositive passe à {0} s pour ne pas la couper.", "Voice added: the slide now lasts {0} s so the voice is not cut."),
    V + "title": ("Enregistrer la voix", "Record the voice"),
    V + "hint": ("Appuyez sur le micro pour commencer, puis sur l'arrêt.", "Press the microphone to start, then stop."),
    V + "recording": ("Enregistrement en cours…", "Recording…"),
    V + "ready": ("Enregistrement prêt : {0} s. Vous pouvez l'utiliser ou recommencer.", "Recording ready: {0} s. You can use it or start over."),
    V + "error": ("Micro indisponible : {0}", "Microphone unavailable: {0}"),
}


def main():
    p = ROOT / "ui_icons.py"; src = p.read_text(encoding="utf-8")
    anchor = '    "pres_mp4": ("video-x-generic-symbolic", "ui_icons.py:pres_mp4"),\n'
    add = "".join(f'    "{k}": ("{ic}", "{U}{k}"),\n' for k, (ic, _f, _e) in ICONS.items() if f'"{k}":' not in src)
    if add:
        assert anchor in src; p.write_text(src.replace(anchor, anchor + add, 1), encoding="utf-8")
    for lang, idx in (("fr", 0), ("en", 1)):
        p = ROOT / "i18n_defaults" / f"{lang}.json"; d = json.loads(p.read_text(encoding="utf-8"))
        for k, v in ICONS.items(): d.setdefault(U + k, v[1 + idx])
        for k, v in TEXTS.items(): d.setdefault(k, v[idx])
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
