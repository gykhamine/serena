"""Commandes (palette / actions GIO « app.ext-… » / raccourcis) et export Markdown."""
from __future__ import annotations

import os
import time
from pathlib import Path

from ..core import summary


def target_folder(ext_dir, project_root, sub: str) -> Path:
    """<projet>/<sub> si un projet est ouvert, sinon <dossier de l'extension>/exports. `sub` ne peut jamais sortir du projet."""
    p = Path(sub or "exports")
    if p.is_absolute() or ".." in p.parts:
        p = Path("exports")
    if project_root:
        racine = Path(str(project_root))
        if racine.is_dir():
            return racine / p
    return Path(ext_dir) / "exports"


def write_export(texte: str, dossier: Path, now: float) -> Path:
    """Écrit journal-AAAAMMJJ-HHMMSS[-n].md de façon atomique (fichier temporaire puis remplacement). Sans interface : sûr en tâche de fond."""
    dossier.mkdir(parents=True, exist_ok=True)
    base = "journal-" + time.strftime("%Y%m%d-%H%M%S", time.localtime(now))
    cible, n = dossier / (base + ".md"), 1
    while cible.exists():
        n += 1
        cible = dossier / f"{base}-{n}.md"
    tmp = cible.with_suffix(".tmp")
    tmp.write_text(texte, encoding="utf-8")
    os.replace(tmp, cible)
    return cible


def export(api, journal, settings, t) -> None:
    texte = summary.render_markdown(journal, t)   # rendu ICI (thread GTK, seul à modifier le journal) ; seule l'écriture part en fond
    dossier = target_folder(api.path, getattr(api.app, "project_root", None), settings["export_dir"])
    api.run_async(lambda: write_export(texte, dossier, time.time()),
                  on_done=lambda p: api.toast(t("toast.exported", p)),
                  on_error=lambda e: api.toast(t("toast.export_failed", e)))


def register(api, journal, settings, t, refresh, save) -> None:
    api.add_command("summary", t("cmd.summary"), lambda *_: api.toast(summary.short_text(journal, t)), settings["accel_summary"] or None)
    api.add_command("export", t("cmd.export"), lambda *_: export(api, journal, settings, t))

    def reset(*_):
        journal.reset()
        save()
        refresh()
        api.toast(t("toast.reset"))
    api.add_command("reset", t("cmd.reset"), reset)
