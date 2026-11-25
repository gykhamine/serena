"""Déployer (compiler le projet en .so) — Serena
=============================================================
Bouton du panneau de fichiers (widgets/file_panel/panel.py) : lance
scripts/compiler_vers_so.py (embarqué avec l'application, donc
disponible pour N'IMPORTE QUEL projet ouvert — Django ou autre) sur le
projet courant et livre un .zip à l'emplacement choisi PAR L'UTILISATEUR
AVANT le lancement de la compilation.

Mise à jour incrémentale : un cache (.gy_deploy_cache.json, racine du projet)
garde la signature et l'état de chaque fichier, synchronisé avec le .zip
livré. Au clic, seuls les fichiers modifiés sont listés puis recompilés (les
cases permettent de n'en traiter que certains, et un bouton ajoute n'importe
quel fichier du projet) ; le reste du .zip est repris tel quel. Un .zip déjà
compilé avant le cache peut être choisi comme base : le cache s'aligne dessus.
Tout le travail (signatures, zip, cache) est dans scripts/compiler_vers_so.py ;
ce dialogue n'en affiche que l'état et lance la commande.

Le dossier source d'origine n'est jamais touché (le script lui-même ne
travaille que sur une COPIE, voir scripts/compiler_vers_so.py). Aucun
timeout : la compilation va jusqu'au bout, aussi longtemps qu'il le
faut — seule une annulation explicite de l'utilisateur interrompt le
processus.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import gi
from ..i18n import t, tf, current_language
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio

from ..config import set_margins, enable_window_controls, global_log
from .deploy_sortie_i18n import traduire_ligne

_SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "compiler_vers_so.py"
_RE_PROGRESS = re.compile(r"^\[(\d+)/(\d+)\]")
_RE_TOTAL = re.compile(r"Fichiers \.py à compiler\s*:\s*(\d+)")
_K = "widgets/deploy_compile_dialog.py:deploy:"   # clés i18n nommées de ce dialogue (voir i18n_defaults/*.json)
_EVT = "@@GY "                                      # préfixe des événements émis par le script (traduits ici)


class DeployCompileDialog(Gtk.Window):
    """Compile le projet courant en .so (Nuitka) puis livre un .zip prêt
    à redéployer — redécompressé, il se rouvre comme un projet normal."""

    def __init__(self, parent, project_root: Path | None):
        super().__init__()
        self.set_default_size(680, 680)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/deploy_compile_dialog.py:38:30"))
        self.project_root = project_root
        self._proc: subprocess.Popen | None = None
        self._temp_out: Path | None = None
        self._dest_dir: Path | None = None
        self._dest_choisi = False          # vrai si l'utilisateur a choisi un autre dossier : on ne réécrit plus le zip du cache
        self._base_zip: Path | None = None  # zip déjà compilé choisi comme base (facultatif)
        self._etat: dict = {}              # dernier état renvoyé par le script (--etat-json)
        self._lignes: dict[str, Gtk.CheckButton] = {}
        self._en_cours = False
        self._zip_pret: Path | None = None
        self._cible_zip: Path | None = None
        self._choisis: list[str] = []
        self._cible_dossier: Path | None = None   # sortie « dossier de travail » : projet compilé directement là, sans zip
        self._dossier_pret: Path | None = None
        self._bin_pret: Path | None = None        # binaire complet livré (événement « bin_pret » du script)
        self._args_bin: list[str] = []
        self._pulse = 0                            # animation de la barre pendant un binaire complet (durée inconnue)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(root, 14)
        self.set_child(root)

        if not project_root:
            root.append(Gtk.Label(label=t("widgets/deploy_compile_dialog.py:48:22"), xalign=0, wrap=True))
            return

        root.append(Gtk.Label(
            label=tf("widgets/deploy_compile_dialog.py:52:16", project_root.name),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))

        # Sortie : un .zip (d'origine) OU le projet compilé directement dans le dossier de travail (il rejoint la liste des projets).
        mode_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.mode_zip = Gtk.CheckButton(label=t(_K + "mode_zip"), active=True)
        self.mode_dossier = Gtk.CheckButton(label=t(_K + "mode_dossier"), group=self.mode_zip)
        self.mode_dossier.connect("toggled", self._on_mode)
        self.mode_binaire = Gtk.CheckButton(label=t(_K + "mode_binaire"), group=self.mode_zip, tooltip_text=t(_K + "mode_binaire_tip"))
        self.mode_binaire.connect("toggled", self._on_mode)
        mode_box.append(self.mode_zip); mode_box.append(self.mode_dossier); mode_box.append(self.mode_binaire)
        root.append(mode_box)

        # Options du binaire complet (visibles seulement dans ce mode) : tout le projet en un exécutable avec ses dépendances.
        self.bin_entree = Gtk.Entry(placeholder_text=t(_K + "bin_entree_ph"), tooltip_text=t(_K + "bin_entree_tip"))
        self.bin_nom = Gtk.Entry(placeholder_text=t(_K + "bin_nom_ph"))
        self.bin_unique = Gtk.CheckButton(label=t(_K + "bin_unique"), tooltip_text=t(_K + "bin_unique_tip"), active=True)
        self.bin_lto = Gtk.CheckButton(label=t(_K + "bin_lto"))
        self.bin_docs = Gtk.CheckButton(label=t(_K + "bin_docs"), tooltip_text=t(_K + "bin_docs_tip"))
        self.bin_extra = Gtk.Entry(placeholder_text=t(_K + "bin_extra_ph"), tooltip_text=t(_K + "bin_extra_tip"))
        opts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(opts, 8)
        for w in (self.bin_entree, self.bin_nom, self.bin_unique, self.bin_lto, self.bin_docs, self.bin_extra):
            opts.append(w)
        self.bin_exp = Gtk.Expander(label=t(_K + "bin_options"), expanded=True, visible=False)
        self.bin_exp.set_child(opts)
        root.append(self.bin_exp)

        # Dossier de destination du .zip — choisi AVANT toute compilation.
        dest_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.dest_label = Gtk.Label(label=t("widgets/deploy_compile_dialog.py:59:33"), xalign=0)
        dest_box.append(self.dest_label)
        self.dest_entry = Gtk.Entry()
        self.dest_entry.set_hexpand(True)
        self.dest_entry.set_editable(False)
        self.dest_entry.set_placeholder_text(t("widgets/deploy_compile_dialog.py:63:49"))
        btn_browse = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse.set_tooltip_text(t("widgets/deploy_compile_dialog.py:65:39"))
        btn_browse.connect("clicked", self._choose_dest)
        dest_box.append(self.dest_entry); dest_box.append(btn_browse)
        root.append(dest_box)

        # Zip déjà compilé (facultatif) : base de la mise à jour quand le cache ne le connaît pas
        zip_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        zip_box.append(Gtk.Label(label=t(_K + "zip_label"), xalign=0))
        self.zip_entry = Gtk.Entry()
        self.zip_entry.set_hexpand(True)
        self.zip_entry.set_editable(False)
        self.zip_entry.set_placeholder_text(t(_K + "zip_placeholder"))
        self.btn_zip = Gtk.Button(icon_name="document-open-symbolic")
        self.btn_zip.set_tooltip_text(t(_K + "zip_browse_tip"))
        self.btn_zip.connect("clicked", self._choose_zip)
        self.btn_zip_clear = Gtk.Button(icon_name="edit-clear-symbolic")
        self.btn_zip_clear.set_tooltip_text(t(_K + "zip_clear_tip"))
        self.btn_zip_clear.set_sensitive(False)
        self.btn_zip_clear.connect("clicked", self._clear_zip)
        zip_box.append(self.zip_entry); zip_box.append(self.btn_zip); zip_box.append(self.btn_zip_clear)
        root.append(zip_box)

        # Ce qui a changé (cases à cocher) + état
        self.etat_label = Gtk.Label(label=t(_K + "state_loading"), xalign=0, wrap=True, css_classes=["dim-label"])
        root.append(self.etat_label)
        self.files_list = Gtk.ListBox()
        self.files_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self.files_scroll = Gtk.ScrolledWindow()
        self.files_scroll.set_child(self.files_list)
        self.files_scroll.set_propagate_natural_height(True)
        self.files_scroll.set_min_content_height(40)
        self.files_scroll.set_max_content_height(200)
        self.files_scroll.set_visible(False)
        root.append(self.files_scroll)

        # Boutons d'action
        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.btn_compile = Gtk.Button(icon_name="media-playback-start-symbolic", css_classes=["suggested-action"])
        self.btn_compile.set_tooltip_text(t("widgets/deploy_compile_dialog.py:74:33"))
        self.btn_compile.set_sensitive(False)
        self.btn_compile.connect("clicked", self._on_compile)
        self.btn_cancel = Gtk.Button(icon_name="process-stop-symbolic", css_classes=["destructive-action"])
        self.btn_cancel.set_tooltip_text(t("widgets/deploy_compile_dialog.py:78:32"))
        self.btn_cancel.set_sensitive(False)
        self.btn_cancel.connect("clicked", self._on_cancel)
        self.btn_open_dest = Gtk.Button(icon_name="folder-open-symbolic")
        self.btn_open_dest.set_tooltip_text(t("widgets/deploy_compile_dialog.py:82:37"))
        self.btn_open_dest.set_sensitive(False)
        self.btn_open_dest.connect("clicked", self._open_dest_folder)
        self.btn_add_file = Gtk.Button(icon_name="list-add-symbolic")
        self.btn_add_file.set_tooltip_text(t(_K + "add_tip"))
        self.btn_add_file.set_sensitive(False)
        self.btn_add_file.connect("clicked", self._add_files)
        btn_row.append(self.btn_compile); btn_row.append(self.btn_cancel); btn_row.append(self.btn_open_dest); btn_row.append(self.btn_add_file)
        root.append(btn_row)

        # Progression
        self.progress = Gtk.ProgressBar(show_text=True)
        self.progress.set_visible(False)
        root.append(self.progress)

        # Journal
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_monospace(True)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_view.add_css_class("log-view")
        log_scroll = Gtk.ScrolledWindow()
        log_scroll.set_vexpand(True)
        log_scroll.set_child(self.log_view)
        root.append(log_scroll)

        self.dest_entry.set_text(str(project_root.parent))
        self._dest_dir = project_root.parent
        self._charger_etat()

    # ── Journal ──────────────────────────────────────────────────────
    def _log(self, text: str):
        buf = self.log_view.get_buffer()
        buf.insert(buf.get_end_iter(), f"{text}\n")
        adj = self.log_view.get_parent().get_vadjustment()
        if adj:
            adj.set_value(adj.get_upper())

    # ── Sortie : .zip ou dossier de travail ────────────────────────────
    def _dossier(self) -> bool:
        return self.mode_dossier.get_active()

    def _binaire(self) -> bool:
        return self.mode_binaire.get_active()

    def _direct(self) -> bool:
        """Sortie sans zip ni cache : projet compilé en dossier, ou binaire complet, directement dans le dossier de travail."""
        return self.mode_dossier.get_active() or self.mode_binaire.get_active()

    def _args_binaire(self) -> list[str] | None:
        """Arguments du mode binaire complet, lus ICI (fil principal) : jamais un widget depuis le thread de compilation."""
        a = ["--binaire-complet"]
        if not self.bin_unique.get_active():
            a.append("--binaire-dossier")
        if not self.bin_lto.get_active():
            a.append("--no-lto")
        if not self.bin_docs.get_active():
            a.append("--keep-docstrings")
        for opt, champ in (("--binaire-entree", self.bin_entree), ("--binaire-nom", self.bin_nom)):
            if champ.get_text().strip():
                a += [opt, champ.get_text().strip()]
        try:
            for x in shlex.split(self.bin_extra.get_text()):
                a += ["--nuitka-arg", x]
        except ValueError:
            self._log(t(_K + "extra_invalide"))
            return None
        return a

    def _on_mode(self, *_):
        """Seul le chemin de sortie change. Tant que l'utilisateur n'a pas choisi de dossier, la destination suit le mode."""
        if not self._dest_choisi:
            from ..config import _work_root
            self._dest_dir = _work_root() if self._direct() else self.project_root.parent
            self.dest_entry.set_text(str(self._dest_dir))
        self.dest_label.set_text(t(_K + "dest_dossier_label") if self._direct() else t("widgets/deploy_compile_dialog.py:59:33"))
        self.bin_exp.set_visible(self._binaire())
        self._maj_bouton()

    # ── Choix du dossier de destination du .zip ────────────────────────
    def _choose_dest(self, *_):
        dlg = Gtk.FileDialog()
        dlg.set_title(t("widgets/deploy_compile_dialog.py:117:19"))

        def cb(d, res):
            try:
                f = d.select_folder_finish(res)
                self._dest_dir = Path(f.get_path())
                self.dest_entry.set_text(str(self._dest_dir))
                self._dest_choisi = True
                self._maj_bouton()
            except Exception:
                signaler_erreur()
        dlg.select_folder(self, None, cb)

    # ── État des changements (cache + zip), liste à cocher, zip de départ ──
    def _charger_etat(self):
        self.etat_label.set_text(t(_K + "state_loading"))
        self.btn_compile.set_sensitive(False)
        threading.Thread(target=self._etat_thread, args=(self._base_zip,), daemon=True).start()

    def _etat_thread(self, base: Path | None):
        cmd = [sys.executable, str(_SCRIPT_PATH), "--root", str(self.project_root), "--etat-json"]
        if base:
            cmd += ["--base-zip", str(base)]
        try:
            sortie = subprocess.run(cmd, cwd=str(self.project_root), capture_output=True, text=True).stdout.strip().splitlines()
            etat = json.loads(sortie[-1])
        except Exception as exc:
            GLib.idle_add(self.etat_label.set_text, tf(_K + "state_error", f"{type(exc).__name__} - {exc}"))
            return
        GLib.idle_add(self._appliquer_etat, etat)

    def _appliquer_etat(self, etat: dict):
        if etat.get("erreur"):   # zip choisi illisible : on l'abandonne et on revient à l'état du cache
            self._log(tf(_K + "zip_invalid", str(self._base_zip)))
            self._clear_zip()
            return False
        self._etat = etat
        while (ligne := self.files_list.get_first_child()):
            self.files_list.remove(ligne)
        self._lignes.clear()
        for cle, tag in (("modifies", "tag_modified"), ("nouveaux", "tag_new"), ("supprimes", "tag_removed")):
            for rel in etat.get(cle, []):
                self._ajouter_ligne(rel, tag)
        mode = etat.get("mode")
        if mode == "complet":
            texte = t(_K + "state_complet_" + (etat.get("raison") or "aucun_cache"))
        elif mode == "zip_externe":
            texte = tf(_K + "state_zip", Path(etat.get("zip") or "").name)
        elif self._lignes:
            texte = tf(_K + "state_cache", len(etat["modifies"]), len(etat["nouveaux"]), len(etat["supprimes"]))
        else:
            texte = t(_K + "state_none")
        self.etat_label.set_text(texte)
        self.files_scroll.set_visible(bool(self._lignes))
        self.btn_add_file.set_sensitive(mode != "complet" and not self._en_cours)
        self._maj_bouton()
        return False

    def _ajouter_ligne(self, rel: str, tag: str):
        if rel in self._lignes:
            self._lignes[rel].set_active(True)
            return
        case = Gtk.CheckButton(label=rel, active=True, hexpand=True)
        case.connect("toggled", lambda *_: self._maj_bouton())
        ligne = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        ligne.append(case)
        ligne.append(Gtk.Label(label=t(_K + tag), xalign=1, css_classes=["dim-label"]))
        self.files_list.append(ligne)
        self._lignes[rel] = case
        self.files_scroll.set_visible(True)

    def _maj_bouton(self):
        a_faire = self._direct() or self._etat.get("mode") == "complet" or any(c.get_active() for c in self._lignes.values())
        self.btn_compile.set_sensitive(bool(self._dest_dir) and (self._direct() or bool(self._etat)) and a_faire and not self._en_cours)

    def _choose_zip(self, *_):
        dlg = Gtk.FileDialog()
        dlg.set_title(t(_K + "zip_dialog_title"))
        filtre = Gtk.FileFilter(); filtre.set_name(t(_K + "zip_filter")); filtre.add_pattern("*.zip")
        filtres = Gio.ListStore.new(Gtk.FileFilter); filtres.append(filtre)
        dlg.set_filters(filtres); dlg.set_default_filter(filtre)

        def cb(d, res):
            try:
                f = d.open_finish(res)
            except Exception:
                return
            self._base_zip = Path(f.get_path())
            self.zip_entry.set_text(str(self._base_zip))
            self.btn_zip_clear.set_sensitive(True)
            self._charger_etat()
        dlg.open(self, None, cb)

    def _clear_zip(self, *_):
        self._base_zip = None
        self.zip_entry.set_text("")
        self.btn_zip_clear.set_sensitive(False)
        self._charger_etat()

    def _add_files(self, *_):
        dlg = Gtk.FileDialog()
        dlg.set_title(t(_K + "add_title"))
        dlg.set_initial_folder(Gio.File.new_for_path(str(self.project_root)))

        def cb(d, res):
            try:
                fichiers = d.open_multiple_finish(res)
            except Exception:
                return
            for i in range(fichiers.get_n_items()):
                chemin = Path(fichiers.get_item(i).get_path())
                try:
                    rel = chemin.resolve().relative_to(self.project_root.resolve()).as_posix()
                except ValueError:
                    self._log(tf(_K + "add_outside", str(chemin)))
                    continue
                self._ajouter_ligne(rel, "tag_chosen")
            self._maj_bouton()
        dlg.open_multiple(self, None, cb)

    def _open_dest_folder(self, *_):
        dossier = self._dossier_pret or (self._zip_pret.parent if self._zip_pret else self._dest_dir)   # le zip mis à jour sur place peut être ailleurs
        if dossier and dossier.is_dir():
            try:
                Gio.AppInfo.launch_default_for_uri(dossier.as_uri(), None)
            except Exception:
                signaler_erreur()

    # ── Compilation (thread + sous-processus, aucun timeout) ──────────
    def _cible_du_zip(self) -> Path:
        """Mise à jour du zip du cache sur place ; sinon nouveau zip dans le dossier choisi (nom suivi de _1, _2… s'il existe)."""
        if self._etat.get("mode") == "cache" and not self._dest_choisi and self._etat.get("zip"):
            return Path(self._etat["zip"])
        nom = f"{self.project_root.name}_deploy"
        cible, n = self._dest_dir / f"{nom}.zip", 0
        while cible.exists():
            n += 1
            cible = self._dest_dir / f"{nom}_{n}.zip"
        return cible

    def _on_compile(self, *_):
        if not self._dest_dir:
            return
        self._cible_dossier = None
        self._dossier_pret = None
        self._bin_pret = None
        if self._direct():   # projet compilé en dossier (<dossier de travail>/<nom>_so) ou binaire complet : jamais à l'intérieur du projet source
            cible = self._dest_dir if self._binaire() else self._dest_dir / f"{self.project_root.name}_so"
            racine = self.project_root.resolve()
            if cible.resolve() == racine or racine in cible.resolve().parents:
                self._log(t(_K + "err_dans_projet"))
                return
            self._cible_dossier = cible
        self._args_bin = []
        if self._binaire():
            self._args_bin = self._args_binaire()
            if self._args_bin is None:
                self._args_bin = []
                return
        self._en_cours = True
        self._zip_pret = None
        self._cible_zip = None if self._cible_dossier else self._cible_du_zip()
        self._choisis = [rel for rel, c in self._lignes.items() if c.get_active()] if (self._etat.get("mode") != "complet" and not self._cible_dossier) else []
        for w in (self.btn_zip, self.btn_zip_clear, self.btn_add_file, self.mode_zip, self.mode_dossier, self.mode_binaire, self.bin_exp):
            w.set_sensitive(False)
        self.btn_compile.set_sensitive(False)
        self.btn_cancel.set_sensitive(True)
        self.btn_open_dest.set_sensitive(False)
        self.progress.set_visible(True)
        self.progress.set_fraction(0.0)
        self.progress.set_text(t("widgets/deploy_compile_dialog.py:141:17"))
        self._log(tf("widgets/deploy_compile_dialog.py:142:17", self.project_root.name))
        if self._binaire():   # durée inconnue : la barre s'anime jusqu'à la fin
            self._pulse = GLib.timeout_add(300, lambda: (self.progress.pulse(), True)[1])

        self._temp_out = None if self._cible_dossier else Path(tempfile.mkdtemp(prefix="gy_deploy_so_"))
        threading.Thread(target=self._run_compile_thread, daemon=True).start()

    def _run_compile_thread(self):
        cmd = [sys.executable, str(_SCRIPT_PATH), "--root", str(self.project_root)]
        if self._cible_dossier:   # sortie = dossier de travail : même compilation, pas de zip ni de cache
            cmd += ["--output-dir", str(self._cible_dossier), *self._args_bin]
        else:
            cmd += ["--output-dir", str(self._temp_out), "--zip-out", str(self._cible_zip)]
            if self._base_zip:
                cmd += ["--base-zip", str(self._base_zip)]
            for rel in self._choisis:
                cmd += ["--only", rel]
        try:
            proc = subprocess.Popen(
                cmd, cwd=str(self.project_root), stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, bufsize=1, start_new_session=True,
                env={**os.environ, "PYTHONUNBUFFERED": "1", "GY_EVT": "1", "LANGUAGE": current_language()},
            )
        except Exception as exc:
            GLib.idle_add(self._on_compile_failed, f"{type(exc).__name__} - {exc}")
            return
        self._proc = proc
        total = 0
        for line in proc.stdout:  # pas de timeout : on lit jusqu'à la fin du processus
            line = line.rstrip("\n")
            if line.startswith(_EVT):   # événement du script : traduit ici (i18n), jamais affiché brut
                code, *args = line[len(_EVT):].split("\t")
                GLib.idle_add(self._on_evt, code, args)
                continue
            m_total = _RE_TOTAL.search(line)
            if m_total:
                total = int(m_total.group(1))
            m_prog = _RE_PROGRESS.match(line)
            if m_prog:
                fait, sur = int(m_prog.group(1)), int(m_prog.group(2)) or total
                if sur:
                    GLib.idle_add(self._update_progress, fait / sur, f"{fait}/{sur}")
            GLib.idle_add(self._log, traduire_ligne(line))   # sortie brute Nuitka/gcc/Python traduite (i18n)
        returncode = proc.wait()
        GLib.idle_add(self._on_compile_finished, returncode)

    def _traduire_raison(self, raison: str) -> str:
        """Raison d'exclusion émise par le script (« @init », « @entree », « @motif:... ») -> texte traduit."""
        if raison == "@init":
            return t(_K + "evt_raison_init")
        if raison == "@entree":
            return t(_K + "evt_raison_entree")
        if raison.startswith("@motif:"):
            return tf(_K + "evt_raison_motif", raison[7:])
        return raison

    def _on_evt(self, code: str, args: list):
        if code == "zip_pret":
            self._zip_pret = Path(args[0])
            return False
        if code == "bin_pret":
            self._bin_pret = Path(args[0])
        if code == "a_compiler" and args:
            self._total_a_compiler = int(args[0])
        elif code in ("ok", "echec") and len(args) >= 2:
            fait, sur = int(args[0]), int(args[1]) or getattr(self, "_total_a_compiler", 0)
            if sur:
                self._update_progress(fait / sur, f"{fait}/{sur}")
        elif code == "laisse_py" and len(args) >= 2:
            args = [args[0], self._traduire_raison(args[1])]
        elif code in ("durcissement", "bin_debut"):
            args = [t(_K + "evt_" + a) if a.startswith("v_") else a for a in args]
        if code.startswith("complet_"):
            cle = _K + "state_" + code
        else:
            cle = _K + "evt_" + code
        self._log(tf(cle, *args))
        return False

    def _update_progress(self, fraction: float, text: str):
        self.progress.set_fraction(min(1.0, max(0.0, fraction)))
        self.progress.set_text(text)
        return False

    def _on_cancel(self, *_):
        if self._proc and self._proc.poll() is None:
            try:
                os.killpg(self._proc.pid, signal.SIGTERM)   # tout le groupe : le script ET Nuitka/gcc qu'il a lancés
            except ProcessLookupError:   # terminé entre-temps : rien à arrêter
                self._proc.terminate()
            self._log(t("widgets/deploy_compile_dialog.py:179:17"))
        self.btn_cancel.set_sensitive(False)

    def _on_compile_failed(self, message: str):
        self._log(tf("widgets/deploy_compile_dialog.py:184:17", message))
        self._fin_de_traitement()
        self.btn_cancel.set_sensitive(False)
        return False

    def _fin_de_traitement(self):
        """Rend la main : boutons réactivés et état relu (le cache vient peut-être de changer)."""
        self._en_cours = False
        if self._pulse:
            GLib.source_remove(self._pulse)
            self._pulse = 0
        self.mode_zip.set_sensitive(True); self.mode_dossier.set_sensitive(True)
        self.mode_binaire.set_sensitive(True); self.bin_exp.set_sensitive(True)
        self.btn_zip.set_sensitive(True)
        self.btn_zip_clear.set_sensitive(self._base_zip is not None)
        self._charger_etat()

    def _on_compile_finished(self, returncode: int):
        self.btn_cancel.set_sensitive(False)
        # 0 = tout compilé ; 1 = quelques fichiers en échec, laissés en .py
        # dans la sortie par le script lui-même (projet quand même livrable,
        # rien de cassé) ; 2/3 = échec fatal (racine invalide, Nuitka absent)
        # -> dans ce cas, aucun .zip n'est produit.
        if returncode not in (0, 1):
            self._log(t("widgets/deploy_compile_dialog.py:195:17"))
            self._fin_de_traitement()
            self._cleanup_temp()
            return False
        if returncode == 1:
            self._log(t("widgets/deploy_compile_dialog.py:200:17"))
        if self._binaire():   # binaire complet : livré par le script (événement « bin_pret »), rien d'autre à finaliser
            if not self._bin_pret:
                self._log(t("widgets/deploy_compile_dialog.py:195:17"))
                self._fin_de_traitement()
                return False
            self.progress.set_fraction(1.0)
            self.progress.set_text(t("widgets/deploy_compile_dialog.py:228:17"))
            self._dossier_pret = self._bin_pret.parent   # « ouvrir le dossier » montre l'endroit de livraison
            self.btn_open_dest.set_sensitive(True)
            self._fin_de_traitement()
            return False
        if self._cible_dossier:   # sortie dossier : le projet compilé est déjà en place
            self._on_dossier_done(self._cible_dossier)
            return False
        if not self._zip_pret:   # le script écrit lui-même le zip et le cache ; sans « zip_pret », rien n'a été livré
            self._log(t("widgets/deploy_compile_dialog.py:195:17"))
            self._fin_de_traitement()
            self._cleanup_temp()
            return False
        self._on_zip_done(self._zip_pret)
        return False

    def _on_dossier_done(self, dossier: Path):
        """Le projet compilé est dans le dossier de travail : il rejoint la liste des projets (recent_projects)."""
        self.progress.set_fraction(1.0)
        self.progress.set_text(t("widgets/deploy_compile_dialog.py:228:17"))
        self._log(tf("widgets/deploy_compile_dialog.py:229:17", str(dossier)))
        try:
            from ..database import add_recent_project, load_config
            add_recent_project(str(dossier), load_config())
        except Exception:
            signaler_erreur()
        self._dossier_pret = dossier
        self.btn_open_dest.set_sensitive(True)
        self._fin_de_traitement()
        self._cleanup_temp()
        return False

    def _on_zip_done(self, zip_path: Path):
        self.progress.set_fraction(1.0)
        self.progress.set_text(t("widgets/deploy_compile_dialog.py:228:17"))
        self._log(tf("widgets/deploy_compile_dialog.py:229:17", str(zip_path)))
        self.btn_open_dest.set_sensitive(True)
        self._base_zip = None   # le zip livré devient la base (cache) : plus besoin du zip choisi
        self.zip_entry.set_text("")
        self._fin_de_traitement()
        self._cleanup_temp()
        return False

    def _cleanup_temp(self):
        if self._temp_out and self._temp_out.is_dir():
            try:
                shutil.rmtree(self._temp_out)
            except OSError as exc:
                global_log(tf("widgets/deploy_compile_dialog.py:log:474:27", exc))
        self._temp_out = None
