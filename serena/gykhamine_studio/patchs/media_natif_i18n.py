"""Visionneuse média native : icônes (ui_icons.ACTION_ICONS) et clés i18n fr/en. Idempotent : relancer ne change rien."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = "widgets/media_viewer.py:"
ICONS = {  # clé : (icône GTK symbolique, texte fr, texte en)
    "media_play": ("media-playback-start-symbolic", "Lecture (Espace)", "Play (Space)"),
    "media_pause": ("media-playback-pause-symbolic", "Pause (Espace)", "Pause (Space)"),
    "media_fit": ("zoom-fit-best-symbolic", "Ajuster à la fenêtre", "Fit to window"),
}
TEXTS = {  # clé : (fr, en)
    "missing": ("Impossible d'afficher ce fichier : il manque {0}. Installez-le avec pip, puis rouvrez le fichier.",
                "Cannot display this file: {0} is missing. Install it with pip, then reopen the file."),
    "unreadable": ("Fichier illisible : {0}", "Unreadable file: {0}"),
    "loading": ("Chargement…", "Loading…"),
    "no_sound": ("son indisponible (sounddevice ou PortAudio manquant)", "no sound (sounddevice or PortAudio missing)"),
    "no_output": ("lecture impossible (sounddevice ou PortAudio manquant)", "playback impossible (sounddevice or PortAudio missing)"),
    "channels": ("canal(aux)", "channel(s)"),
}


def _write(code, entries):
    f = ROOT / "i18n_defaults" / f"{code}.json"
    d = json.loads(f.read_text(encoding="utf-8")); d.update(entries)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _icons():
    f = ROOT / "ui_icons.py"; s = f.read_text(encoding="utf-8")
    new = "".join(f'    "{k}": ("{v[0]}", "ui_icons.py:{k}"),\n' for k, v in ICONS.items() if f'"{k}":' not in s)
    if new:
        anchor = '    "sys_automation":'
        assert anchor in s
        f.write_text(s.replace(anchor, new + anchor, 1), encoding="utf-8")


if __name__ == "__main__":
    _icons()
    for i, code in enumerate(("fr", "en")):
        e = {f"ui_icons.py:{k}": v[1 + i] for k, v in ICONS.items()}
        e.update({V + k: v[i] for k, v in TEXTS.items()})
        _write(code, e)
    print("OK")
