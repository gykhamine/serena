"""Générer / Compiler un projet C/C++ (make · cmake) — Serena
=======================================================================
Bouton du panneau de fichiers (widgets/file_panel/panel.py) : à la
différence de widgets/c_compiler_dialog.CCompilerDialog (compile UN
fichier depuis l'éditeur, gcc/g++ directement) et de
widgets/native_cpp_builder_dialog.NativeCppBuilderDialog (édition
fonction par fonction), ce dialogue travaille sur TOUT LE PROJET :

    SCAN (widgets/native_module_analyzer.find_native_files, §6)
    → GÉNÉRER un Makefile ou un CMakeLists.txt à la racine du projet
    → COMPILER (make, ou cmake + make dans build/)

Jamais de réécriture silencieuse d'un Makefile/CMakeLists.txt déjà
présent : une sauvegarde .bak est créée avant toute régénération
(même patron que native_module_analyzer.rewrite_function_body).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
import subprocess
from pathlib import Path

import gi
from ..i18n import t
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..config import set_margins, enable_window_controls
from ..async_utils import run_async
from .native_module_analyzer import find_native_files, _SOURCE_EXTS, _HEADER_EXTS


def _project_target_name(project_root: Path) -> str:
    name = project_root.name.strip() if project_root else ""
    safe = "".join(c if (c.isalnum() or c in "_-") else "_" for c in name)
    return safe or "gy_app"


class NativeBuildDialog(Gtk.Window):
    """Génère un Makefile/CMakeLists.txt pour le projet courant puis
    lance la compilation (make, ou cmake + make), journal en direct."""

    def __init__(self, parent, project_root: Path | None, log_callback=None):
        super().__init__()
        self.set_default_size(760, 640)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/native_build_dialog.py:r:48:37"))
        self.project_root = project_root
        self.terminal_log = log_callback or (lambda _m: None)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(root, 14)
        self.set_child(root)

        if not project_root:
            root.append(Gtk.Label(
                label=t("widgets/native_build_dialog.py:g:56:22"),
                xalign=0, wrap=True))
            return

        sources = [p for p in find_native_files(project_root) if p.suffix in _SOURCE_EXTS]
        headers = [p for p in find_native_files(project_root) if p.suffix in _HEADER_EXTS]
        info = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        if sources:
            info.set_label(
                tf("widgets/native_build_dialog.py:g:66:16", len(sources), len(headers), project_root.name)
            )
        else:
            info.set_label(
                tf("widgets/native_build_dialog.py:g:71:16", project_root.name)
            )
        root.append(info)
        self._sources = sources

        # Système de build ───────────────────────────────────────────
        sys_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        sys_box.append(Gtk.Label(label=t("widgets/native_build_dialog.py:g:78:39"), xalign=0))
        self.radio_make = Gtk.CheckButton(label="Makefile (make)")
        self.radio_cmake = Gtk.CheckButton(label="CMake (cmake + make)")
        self.radio_cmake.set_group(self.radio_make)
        self.radio_make.set_active(True)
        sys_box.append(self.radio_make)
        sys_box.append(self.radio_cmake)
        root.append(sys_box)

        # Nom de la cible (exécutable) ─────────────────────────────────
        target_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        target_box.append(Gtk.Label(label=t("widgets/native_build_dialog.py:g:89:42"), xalign=0))
        self.entry_target = Gtk.Entry()
        self.entry_target.set_text(_project_target_name(project_root))
        self.entry_target.set_hexpand(True)
        target_box.append(self.entry_target)
        root.append(target_box)

        # Boutons ───────────────────────────────────────────────────
        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_generate = Gtk.Button(icon_name="document-new-symbolic")
        btn_generate.set_tooltip_text(
            t("widgets/native_build_dialog.py:g:100:12"))
        btn_generate.connect("clicked", self._on_generate)
        btn_compile = Gtk.Button(icon_name="media-playback-start-symbolic", css_classes=["suggested-action"])
        btn_compile.set_tooltip_text(t("widgets/native_build_dialog.py:g:104:37"))
        btn_compile.connect("clicked", self._on_compile)
        btn_row.append(btn_generate)
        btn_row.append(btn_compile)
        root.append(btn_row)

        # Journal ───────────────────────────────────────────────────
        root.append(Gtk.Label(label=t("widgets/native_build_dialog.py:g:110:36"), xalign=0))
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_monospace(True)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_view.add_css_class("log-view")
        log_scroll = Gtk.ScrolledWindow()
        log_scroll.set_vexpand(True)
        log_scroll.set_child(self.log_view)
        root.append(log_scroll)

    # ── Journal (widget + terminal principal, même patron que
    # widgets/c_compiler_dialog.CCompilerDialog._log) ──────────────────
    def _log(self, text: str):
        buf = self.log_view.get_buffer()
        buf.insert(buf.get_end_iter(), f"{text}\n")
        adj = self.log_view.get_parent().get_vadjustment()
        if adj:
            adj.set_value(adj.get_upper())
        try:
            self.terminal_log(text)
        except Exception:
            signaler_erreur()

    # ── Génération du Makefile / CMakeLists.txt ─────────────────────
    def _on_generate(self, *_):
        project_root = self.project_root
        target = "".join(
            c if (c.isalnum() or c in "_-") else "_"
            for c in (self.entry_target.get_text().strip() or _project_target_name(project_root))
        )
        use_cmake = self.radio_cmake.get_active()
        rel_sources = sorted(str(p.relative_to(project_root)) for p in self._sources)

        if use_cmake:
            out_path = project_root / "CMakeLists.txt"
            content = self._render_cmakelists(target, rel_sources)
        else:
            out_path = project_root / "Makefile"
            content = self._render_makefile(target, rel_sources)

        def _work():
            if out_path.exists():
                backup = out_path.with_suffix(out_path.suffix + ".bak")
                backup.write_text(out_path.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
            out_path.write_text(content, encoding="utf-8")
            return out_path

        def _on_done(path):
            self._log(tf("widgets/native_build_dialog.py:r:159:22", path.name, path))

        def _on_error(exc):
            self._log(tf("widgets/native_build_dialog.py:r:162:22", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    @staticmethod
    def _render_makefile(target: str, rel_sources: list[str]) -> str:
        srcs = " \\\n    ".join(rel_sources) if rel_sources else ""
        return (
            "# Makefile généré par Serena — voir widgets/native_build_dialog.py\n"
            "CC := gcc\n"
            "CXX := g++\n"
            "CFLAGS := -Wall -O2\n"
            "CXXFLAGS := -Wall -O2 -std=c++17\n"
            "LDFLAGS :=\n"
            f"TARGET := {target}\n"
            f"SRCS := {srcs}\n"
            "OBJS := $(patsubst %.c,%.o,$(patsubst %.cpp,%.o,$(patsubst %.cc,%.o,$(patsubst %.cxx,%.o,$(SRCS)))))\n\n"
            "all: $(TARGET)\n\n"
            "$(TARGET): $(OBJS)\n"
            "\t$(CXX) $(OBJS) -o $@ $(LDFLAGS)\n\n"
            "%.o: %.c\n"
            "\t$(CC) $(CFLAGS) -c $< -o $@\n\n"
            "%.o: %.cpp\n"
            "\t$(CXX) $(CXXFLAGS) -c $< -o $@\n\n"
            "%.o: %.cc\n"
            "\t$(CXX) $(CXXFLAGS) -c $< -o $@\n\n"
            "%.o: %.cxx\n"
            "\t$(CXX) $(CXXFLAGS) -c $< -o $@\n\n"
            "clean:\n"
            "\trm -f $(OBJS) $(TARGET)\n\n"
            ".PHONY: all clean\n"
        )

    @staticmethod
    def _render_cmakelists(target: str, rel_sources: list[str]) -> str:
        srcs = "\n    ".join(rel_sources) if rel_sources else "# aucun fichier source détecté"
        return (
            "# CMakeLists.txt généré par Serena — voir widgets/native_build_dialog.py\n"
            "cmake_minimum_required(VERSION 3.10)\n"
            f"project({target} LANGUAGES C CXX)\n\n"
            "set(CMAKE_C_STANDARD 11)\n"
            "set(CMAKE_CXX_STANDARD 17)\n"
            "set(CMAKE_CXX_STANDARD_REQUIRED ON)\n\n"
            f"add_executable({target}\n"
            f"    {srcs}\n"
            ")\n"
        )

    # ── Compilation (make, ou cmake + make dans build/) ──────────────
    def _on_compile(self, *_):
        project_root = self.project_root
        use_cmake = self.radio_cmake.get_active()

        def _run(cmd, cwd):
            self._log(tf("widgets/native_build_dialog.py:r:216:22", ' '.join(cmd), cwd))

        def _work():
            results = []
            if use_cmake:
                build_dir = project_root / "build"
                build_dir.mkdir(parents=True, exist_ok=True)
                for cmd in (["cmake", ".."], ["make"]):
                    proc = subprocess.run(cmd, cwd=str(build_dir), capture_output=True, text=True)
                    results.append((cmd, str(build_dir), proc))
                    if proc.returncode != 0:
                        break
            else:
                cmd = ["make"]
                proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True)
                results.append((cmd, str(project_root), proc))
            return results

        def _on_done(results):
            for cmd, cwd, proc in results:
                self._log(tf("widgets/native_build_dialog.py:r:236:26", ' '.join(cmd), cwd))
                if proc.stdout:
                    self._log(proc.stdout.rstrip())
                if proc.returncode != 0:
                    self._log(tf("widgets/native_build_dialog.py:r:240:30", proc.returncode))
                    self._log(proc.stderr.rstrip())
                    return
            self._log(t("widgets/native_build_dialog.py:r:243:22"))

        def _on_error(exc):
            self._log(tf("widgets/native_build_dialog.py:r:246:22", type(exc).__name__, exc))
            if isinstance(exc, FileNotFoundError):
                self._log(t("widgets/native_build_dialog.py:r:248:26"))

        run_async(_work, on_done=_on_done, on_error=_on_error)
