"""Bouton « Utiliser » (§14 du cahier des charges) — transforme une
fonction/méthode déjà détectée par n'importe quel analyseur (Python, C/C++,
JS, commandes système) en appel no-code, sans jamais faire écrire de
syntaxe.

Générique et partagé (§4 : ne jamais dupliquer) : ce module ne connaît rien
de Python/C/JS/shell — chaque dialogue lui fournit juste (nom, liste de
paramètres affichés en texte, éventuellement le fichier source pour
l'actualisation dynamique). Il construit le formulaire et rend l'appel
texte, soit vers le presse-papiers (`use_and_copy`), soit directement dans
l'éditeur de logique ouvert via `on_insert_code` (voir
`universal_builder_dialog.py`).
"""
from __future__ import annotations
from ..i18n import t, tf
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk

from ..config import set_margins, enable_window_controls
from ..watcher import FileWatcher
from ..async_utils import run_async


def read_code_slice(source_file: Path | None, line_start: int, line_end: int) -> str:
    """Relit le texte réel entre deux lignes (1-indexée, inclusives) du
    fichier réel — jamais de reconstruction devinée. Utilisé par les
    analyseurs dont le schema ne conserve pas déjà le texte du bloc
    (`code`), ex. ViewSchema/FunctionSchema (contrairement à
    NativeFunctionSchema/JsFunctionSchema qui l'ont déjà)."""
    if not source_file or not line_start or not line_end:
        return ""
    try:
        lines = Path(source_file).read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[max(line_start - 1, 0):line_end])
    except Exception:
        return ""


def read_code_slice_async(source_file: Path | None, line_start: int, line_end: int,
                           on_done=None, on_error=None):
    """Variante asynchrone de `read_code_slice` — à utiliser à la place de
    l'appel direct quand `source_file` peut être un gros fichier de projet
    (models.py/views.py volumineux) juste avant `open_explain_dialog`, pour
    ne jamais lire le disque sur le thread GTK. `on_done(code_str)` est
    rappelé sur le thread principal."""
    return run_async(lambda: read_code_slice(source_file, line_start, line_end),
                      on_done=on_done, on_error=on_error)


def open_explain_dialog(parent, name: str, kind: str, code: str, ai_engine, log=None,
                         initial_question: str = ""):
    """Bouton 💡 « Expliquer » — pendant de 🧩 « Utiliser » ci-dessous, pour
    n'importe quelle opération détectée par n'importe quel analyseur
    (vue Django, fonction de logique, fonction JS, fonction C/C++, …).

    Réutilise AIExplainDialog (ai_engine.py), déjà générique sur un simple
    ``block = {name, type, code}`` et déjà utilisé par l'éditeur de blocs —
    on ne duplique pas un deuxième mécanisme d'explication (§4 du cahier :
    « ne pas créer un deuxième moteur parallèle »). L'IA ne modifie jamais
    le code ici, elle le traduit seulement en langage courant (§18 :
    Que fait ce code ? Pourquoi l'utiliser ? Comment l'utiliser ?)."""
    if not ai_engine:
        if log:
            log(t("widgets/use_dialog.py:r:66:16"))
        return
    if not code:
        if log:
            log(t("widgets/use_dialog.py:r:70:16"))
        return
    from ..ai_engine import AIExplainDialog
    block = {"name": name, "type": kind, "code": code}
    AIExplainDialog(parent, block, ai_engine, initial_question=initial_question).present()


def params_from_raw(raw: str) -> list[tuple[str, str]]:
    """Découpe naïvement un texte de paramètres brut (C/C++, JS) en
    (libellé, défaut) — jamais sur-interprété, même règle que
    native_module_analyzer.py."""
    out = []
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        name, sep, default = part.partition("=")
        out.append((name.strip(), default.strip()))
    return out


def params_from_signature(signature: str) -> list[tuple[str, str]]:
    """Convertit une signature `inspect.signature()` (ex. "(url, params=None,
    *, timeout=None)") en (libellé, défaut) exploitable par le formulaire
    « Utiliser » — réutilise params_from_raw ci-dessus (même convention que
    C/C++/JS) plutôt que de dupliquer le découpage, une fois les parenthèses
    et le séparateur "*" isolé (arguments keyword-only sans *args, pas un
    paramètre réel) retirés."""
    raw = (signature or "").strip()
    if raw.startswith("(") and raw.endswith(")"):
        raw = raw[1:-1]
    parts = [p.strip() for p in raw.split(",")]
    parts = [p for p in parts if p and p != "*"]
    return params_from_raw(", ".join(parts))


def _default_render(name: str, values: dict) -> str:
    args = ", ".join(f"{lbl}={v}" for lbl, v in values.items() if v)
    return f"{name}({args})"


def open_use_dialog(parent, name: str, params: list[tuple[str, str]], on_confirm,
                     render=_default_render, source_file: Path | None = None):
    """params : liste de (libellé, valeur par défaut affichée). on_confirm
    reçoit le texte final construit par `render(name, {libellé: valeur})`.

    §Actualisation dynamique : si `source_file` est fourni, le formulaire
    surveille ce fichier pendant qu'il est ouvert (réutilise watcher.
    FileWatcher) et se désactive avec un avertissement si le code change
    sous les pieds de l'utilisateur — jamais d'appel silencieusement
    obsolète."""
    dlg = Gtk.Window()
    title = tf("widgets/use_dialog.py:122:14", name)
    dlg.set_title(title)
    dlg.set_default_size(420, 110 + 44 * max(len(params), 1))
    dlg.set_transient_for(parent)
    enable_window_controls(dlg, title)

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    set_margins(outer, 12)
    dlg.set_child(outer)

    entries: list[tuple[str, Gtk.Entry]] = []
    for label, default in params:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.append(Gtk.Label(label=label, xalign=0, width_chars=14))
        entry = Gtk.Entry()
        entry.set_text(default)
        entry.set_hexpand(True)
        row.append(entry)
        outer.append(row)
        entries.append((label, entry))
    if not params:
        outer.append(Gtk.Label(label=t("widgets/use_dialog.py:142:38"), xalign=0, css_classes=["dim-label"]))

    warn = Gtk.Label(xalign=0, wrap=True, visible=False, css_classes=["ctrl-btn-warn-label"],
                      label=t("widgets/use_dialog.py:146:28"))
    outer.append(warn)

    def _confirm(*_):
        values = {lbl: e.get_text() for lbl, e in entries}
        on_confirm(render(name, values))
        dlg.close()

    btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    btn_row.set_halign(Gtk.Align.END)
    btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
    btn_cancel.set_tooltip_text(t("widgets/use_dialog.py:157:33"))
    btn_cancel.connect("clicked", lambda *_: dlg.close())
    btn_use = Gtk.Button(icon_name="view-more-symbolic")
    btn_use.set_tooltip_text(t("widgets/use_dialog.py:160:30"))
    btn_use.add_css_class("suggested-action")
    btn_use.connect("clicked", _confirm)
    btn_row.append(btn_cancel)
    btn_row.append(btn_use)
    outer.append(btn_row)

    watcher = None
    if source_file is not None:
        def _on_stale():
            warn.set_visible(True)
            btn_use.set_sensitive(False)
        watcher = FileWatcher(source_file.parent, _on_stale)
        watcher.start()
    dlg.connect("close-request", lambda *_: watcher.stop() if watcher else None)
    dlg.present()


def use_and_copy(parent, name: str, params: list[tuple[str, str]], log, source_file: Path | None = None):
    """Ouvre le formulaire puis copie l'appel dans le presse-papiers (même
    geste que ⧉ Copier)."""
    def _on_confirm(call_text: str):
        Gdk.Display.get_default().get_clipboard().set(call_text)
        log(tf("widgets/use_dialog.py:r:183:12", call_text))
    open_use_dialog(parent, name, params, _on_confirm, source_file=source_file)



