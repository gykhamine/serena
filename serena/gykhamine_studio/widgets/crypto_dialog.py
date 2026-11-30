"""
Utilitaire Cryptographie — Serena
============================================
Deux grandes familles :

  HACHAGE (hash / empreinte)
    • Tous les algos de hashlib (sha256, sha3_512, blake2b, md5, …)
    • Outils système détectés : md5sum, sha1sum, sha256sum, sha512sum,
      sha224sum, sha384sum, b2sum, xxhsum
    • Source : texte saisi ou fichier
    • Actions : Calculer | Comparer avec une empreinte de référence

  CHIFFREMENT SYMÉTRIQUE (via openssl enc)
    • Tous les chiffrements détectés par `openssl list -cipher-algorithms`
    • Source : texte saisi ou fichier
    • Clé : mot de passe (openssl dérive la clé avec PBKDF2/salt)
    • Actions : Chiffrer → base64 | Déchiffrer depuis base64
    • Pour les fichiers : choisir fichier source et fichier de destination

Structure : Gtk.Notebook avec 2 onglets (Hash | Chiffrement)
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t
from ..ui_icons import tab_label_box
import hashlib, shutil, subprocess, threading, tempfile, os, base64
from pathlib import Path

import gi
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, GtkSource, Pango

from ..config import global_log, set_margins, enable_window_controls, apply_dark_source_scheme
from ..database import load_config, save_config


# ── Détection des ressources disponibles ────────────────────────────────────

def _detect_hash_algos() -> list[str]:
    """Retourne la liste unifiée de tous les algos de hachage disponibles."""
    algos: list[str] = []
    # hashlib
    for a in sorted(hashlib.algorithms_available):
        algos.append(f"hashlib:{a}")
    # outils système
    for cmd in ["md5sum", "sha1sum", "sha224sum", "sha256sum",
                "sha384sum", "sha512sum", "b2sum", "xxhsum"]:
        if shutil.which(cmd):
            algos.append(f"cmd:{cmd}")
    return algos


def _detect_cipher_algos() -> list[str]:
    """Retourne les chiffrements openssl enc disponibles."""
    try:
        out = subprocess.check_output(
            ["openssl", "list", "-cipher-algorithms"],
            stderr=subprocess.DEVNULL, text=True
        )
        algos = []
        for line in out.splitlines():
            line = line.strip()
            if not line or "=>" in line or line.startswith("Legacy") \
               or line.startswith("Default") or line.startswith("Provided"):
                continue
            algo = line.split("@")[0].strip()
            if algo:
                algos.append(algo)
        return sorted(set(algos))
    except Exception:
        return []


HASH_ALGOS   = _detect_hash_algos()
CIPHER_ALGOS = _detect_cipher_algos()

HASH_LABELS  = [a.split(":", 1)[1] for a in HASH_ALGOS]   # pour l'affichage
CIPHER_LABELS = CIPHER_ALGOS                               # déjà lisibles


# ── Helpers ──────────────────────────────────────────────────────────────────

def _run_hash_on_data(algo_key: str, data: bytes) -> str:
    """Calcule l'empreinte d'un bloc de données brutes."""
    kind, name = algo_key.split(":", 1)
    if kind == "hashlib":
        h = hashlib.new(name)
        h.update(data)
        return h.hexdigest()
    else:  # cmd
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(data); fname = f.name
        try:
            out = subprocess.check_output([name, fname],
                                          stderr=subprocess.DEVNULL, text=True)
            return out.split()[0]
        finally:
            os.unlink(fname)


def _run_hash_on_file(algo_key: str, path: str) -> str:
    kind, name = algo_key.split(":", 1)
    if kind == "hashlib":
        h = hashlib.new(name)
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    else:
        out = subprocess.check_output([name, path],
                                      stderr=subprocess.DEVNULL, text=True)
        return out.split()[0]


def _openssl_enc(cipher: str, password: str, data: bytes,
                 decrypt: bool = False) -> bytes:
    """Chiffre/déchiffre via `openssl enc`."""
    cmd = ["openssl", "enc", f"-{cipher}",
           "-pbkdf2", "-iter", "100000",
           "-pass", f"pass:{password}"]
    if decrypt:
        cmd += ["-d", "-base64"]
    else:
        cmd += ["-base64"]
    result = subprocess.run(cmd, input=data,
                            capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode(errors="replace").strip())
    return result.stdout


# ── Dialog principal ─────────────────────────────────────────────────────────

class CryptoDialog(Gtk.Window):
    """Fenêtre utilitaire Cryptographie (Hash + Chiffrement)."""

    def __init__(self, parent=None, log_callback=None):
        super().__init__()
        self.set_default_size(900, 680)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "🔐 Cryptographie — Hash & Chiffrement")

        self.log = log_callback or global_log
        self._file_hash: str | None = None
        self._file_enc_src: str | None = None
        self._file_enc_dst: str | None = None

        cfg = load_config()
        self._cipher_output_dir: str = cfg.get("crypto_output_dir", "")

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        self.notebook = Gtk.Notebook()
        self.notebook.set_vexpand(True)
        root.append(self.notebook)

        self.notebook.append_page(self._build_hash_tab(),
                                  tab_label_box("fingerprint2-symbolic", t("widgets/crypto_dialog.py:159:51")))
        self.notebook.append_page(self._build_cipher_tab(),
                                  tab_label_box("channel-secure-symbolic", t("widgets/crypto_dialog.py:161:51")))

    # ── Onglet HASH ──────────────────────────────────────────────────────────

    def _build_hash_tab(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(page, 12)

        # Sélecteur algorithme
        algo_row = Gtk.Box(spacing=8)
        algo_row.append(Gtk.Label(label=t("widgets/crypto_dialog.py:171:41")))
        self.hash_algo_combo = Gtk.DropDown.new_from_strings(HASH_LABELS)
        # pré-sélectionner sha256
        for i, lbl in enumerate(HASH_LABELS):
            if lbl == "sha256":
                self.hash_algo_combo.set_selected(i); break
        self.hash_algo_combo.set_hexpand(True)
        algo_row.append(self.hash_algo_combo)
        page.append(algo_row)

        # Source : texte ou fichier
        src_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:182:37"))
        src_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(src_box, 8)
        src_frame.set_child(src_box)

        # Switcher texte / fichier
        mode_row = Gtk.Box(spacing=6)
        self.hash_radio_text = Gtk.CheckButton(label=t("widgets/crypto_dialog.py:189:54"))
        self.hash_radio_text.set_active(True)
        self.hash_radio_file = Gtk.CheckButton(label=t("widgets/crypto_dialog.py:191:54"))
        self.hash_radio_file.set_group(self.hash_radio_text)
        self.hash_radio_text.connect("toggled", self._on_hash_mode_toggle)
        mode_row.append(self.hash_radio_text)
        mode_row.append(self.hash_radio_file)
        src_box.append(mode_row)

        # Zone texte
        self.hash_text_scroll = Gtk.ScrolledWindow()
        self.hash_text_scroll.set_min_content_height(90)
        self.hash_text_view = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.hash_text_view.set_monospace(True)
        self.hash_text_scroll.set_child(self.hash_text_view)
        src_box.append(self.hash_text_scroll)

        # Ligne fichier (cachée par défaut)
        self.hash_file_row = Gtk.Box(spacing=6)
        self.hash_file_row.set_visible(False)
        self.hash_file_entry = Gtk.Entry(placeholder_text=t("widgets/crypto_dialog.py:209:59"))
        self.hash_file_entry.set_hexpand(True)
        btn_browse_hash = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse_hash.set_tooltip_text(t("widgets/crypto_dialog.py:tip_browse_hash"))
        btn_browse_hash.connect("clicked", self._browse_hash_file)
        self.hash_file_row.append(self.hash_file_entry)
        self.hash_file_row.append(btn_browse_hash)
        src_box.append(self.hash_file_row)

        page.append(src_frame)

        # Boutons d'action
        action_row = Gtk.Box(spacing=8)
        btn_calc = Gtk.Button(icon_name="list-add-symbolic")
        btn_calc.set_tooltip_text(t("widgets/crypto_dialog.py:221:37"))
        btn_calc.add_css_class("suggested-action")
        btn_calc.connect("clicked", self._do_hash_calc)
        action_row.append(btn_calc)

        btn_compare = Gtk.Button(icon_name="list-add-symbolic")
        btn_compare.set_tooltip_text(t("widgets/crypto_dialog.py:226:40"))
        btn_compare.connect("clicked", self._do_hash_compare)
        action_row.append(btn_compare)

        btn_clear_h = Gtk.Button(icon_name="edit-clear-symbolic")
        btn_clear_h.set_tooltip_text(t("widgets/crypto_dialog.py:230:40"))
        btn_clear_h.add_css_class("destructive-action")
        btn_clear_h.connect("clicked", self._clear_hash)
        action_row.append(btn_clear_h)
        page.append(action_row)

        # Résultat
        res_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:237:37"))
        res_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(res_inner, 8)
        res_frame.set_child(res_inner)

        self.hash_result_buf = GtkSource.Buffer()
        apply_dark_source_scheme(self.hash_result_buf)
        self.hash_result_view = GtkSource.View(buffer=self.hash_result_buf)
        self.hash_result_view.set_editable(False)
        self.hash_result_view.set_monospace(True)
        self.hash_result_view.set_wrap_mode(Gtk.WrapMode.CHAR)
        scr = Gtk.ScrolledWindow(); scr.set_min_content_height(80)
        scr.set_child(self.hash_result_view)
        res_inner.append(scr)

        copy_row = Gtk.Box(spacing=6)
        btn_copy_hash = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy_hash.set_tooltip_text(t("widgets/crypto_dialog.py:253:42"))
        btn_copy_hash.connect("clicked", lambda *_: self._copy_buf(self.hash_result_buf))
        copy_row.append(btn_copy_hash)
        res_inner.append(copy_row)
        page.append(res_frame)

        # Zone comparaison
        cmp_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:260:37"))
        cmp_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(cmp_inner, 8)
        cmp_frame.set_child(cmp_inner)

        self.hash_ref_entry = Gtk.Entry(placeholder_text=t("widgets/crypto_dialog.py:265:58"))
        self.hash_ref_entry.set_hexpand(True)
        _mono_attrs = Pango.AttrList()
        _mono_attrs.insert(Pango.attr_family_new("monospace"))
        self.hash_ref_entry.set_attributes(_mono_attrs)
        cmp_inner.append(self.hash_ref_entry)

        self.hash_cmp_label = Gtk.Label(label="—", xalign=0)
        self.hash_cmp_label.add_css_class("monospace")
        cmp_inner.append(self.hash_cmp_label)
        page.append(cmp_frame)

        return page

    def _on_hash_mode_toggle(self, btn):
        text_mode = btn.get_active()
        self.hash_text_scroll.set_visible(text_mode)
        self.hash_file_row.set_visible(not text_mode)

    def _browse_hash_file(self, *_):
        dlg = Gtk.FileDialog(title=t("widgets/crypto_dialog.py:285:36"))
        dlg.open(self, None, self._on_hash_file_chosen)

    def _on_hash_file_chosen(self, dlg, result):
        try:
            f = dlg.open_finish(result)
            self._file_hash = f.get_path()
            self.hash_file_entry.set_text(self._file_hash)
        except Exception:
            signaler_erreur()

    def _get_hash_algo_key(self) -> str:
        idx = self.hash_algo_combo.get_selected()
        return HASH_ALGOS[idx]

    def _do_hash_calc(self, *_):
        algo = self._get_hash_algo_key()
        use_file = self.hash_radio_file.get_active()
        if use_file:
            path = self.hash_file_entry.get_text().strip()
            if not path or not Path(path).is_file():
                self._set_hash_result(t("widgets/crypto_dialog.py:r:312:38"))
                return
            def _worker():
                try:
                    h = _run_hash_on_file(algo, path)
                    GLib.idle_add(self._set_hash_result, h)
                except Exception as e:
                    GLib.idle_add(self._set_hash_result, tf("widgets/crypto_dialog.py:r:319:57", e))
            threading.Thread(target=_worker, daemon=True).start()
        else:
            buf = self.hash_text_view.get_buffer()
            text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
            data = text.encode()
            def _worker():
                try:
                    h = _run_hash_on_data(algo, data)
                    GLib.idle_add(self._set_hash_result, h)
                except Exception as e:
                    GLib.idle_add(self._set_hash_result, tf("widgets/crypto_dialog.py:r:330:57", e))
            threading.Thread(target=_worker, daemon=True).start()

    def _do_hash_compare(self, *_):
        ref = self.hash_ref_entry.get_text().strip().lower()
        if not ref:
            self.hash_cmp_label.set_label(t("widgets/crypto_dialog.py:330:43"))
            return
        # Calculer d'abord si pas encore fait
        self._do_hash_calc()
        # Vérifier après un court délai (le calcul est threadé)
        GLib.timeout_add(400, self._compare_after_calc, ref)

    def _compare_after_calc(self, ref: str):
        current = self.hash_result_buf.get_text(
            self.hash_result_buf.get_start_iter(),
            self.hash_result_buf.get_end_iter(), True).strip().lower()
        if not current or current.startswith("⚠") or current.startswith("❌"):
            self.hash_cmp_label.set_label(t("widgets/crypto_dialog.py:342:43"))
        elif current == ref:
            self.hash_cmp_label.set_label(t("widgets/crypto_dialog.py:344:43"))
            self.hash_cmp_label.remove_css_class("error")
            self.hash_cmp_label.add_css_class("success")
        else:
            self.hash_cmp_label.set_label(t("widgets/crypto_dialog.py:348:43"))
            self.hash_cmp_label.remove_css_class("success")
            self.hash_cmp_label.add_css_class("error")
        return False  # ne pas répéter

    def _set_hash_result(self, text: str):
        self.hash_result_buf.set_text(text)

    def _clear_hash(self, *_):
        self.hash_text_view.get_buffer().set_text("")
        self.hash_result_buf.set_text("")
        self.hash_ref_entry.set_text("")
        self.hash_cmp_label.set_label("—")
        self.hash_cmp_label.remove_css_class("success")
        self.hash_cmp_label.remove_css_class("error")

    # ── Onglet CHIFFREMENT ───────────────────────────────────────────────────

    def _build_cipher_tab(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(page, 12)

        # Algorithme
        algo_row = Gtk.Box(spacing=8)
        algo_row.append(Gtk.Label(label=t("widgets/crypto_dialog.py:372:41")))
        self.cipher_algo_combo = Gtk.DropDown.new_from_strings(
            CIPHER_LABELS if CIPHER_LABELS else ["(openssl indisponible)"])
        for i, lbl in enumerate(CIPHER_LABELS):
            if lbl == "AES-256-CBC":
                self.cipher_algo_combo.set_selected(i); break
        self.cipher_algo_combo.set_hexpand(True)
        algo_row.append(self.cipher_algo_combo)
        page.append(algo_row)

        # Mot de passe
        pwd_row = Gtk.Box(spacing=8)
        pwd_row.append(Gtk.Label(label=t("widgets/crypto_dialog.py:384:40")))
        self.cipher_pwd_entry = Gtk.PasswordEntry()
        self.cipher_pwd_entry.set_show_peek_icon(True)
        self.cipher_pwd_entry.set_hexpand(True)
        pwd_row.append(self.cipher_pwd_entry)
        page.append(pwd_row)

        # Source : texte ou fichier
        src_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:392:37"))
        src_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(src_box, 8)
        src_frame.set_child(src_box)

        mode_row = Gtk.Box(spacing=6)
        self.cipher_radio_text = Gtk.CheckButton(label=t("widgets/crypto_dialog.py:398:56"))
        self.cipher_radio_text.set_active(True)
        self.cipher_radio_file = Gtk.CheckButton(label=t("widgets/crypto_dialog.py:400:56"))
        self.cipher_radio_file.set_group(self.cipher_radio_text)
        self.cipher_radio_text.connect("toggled", self._on_cipher_mode_toggle)
        mode_row.append(self.cipher_radio_text)
        mode_row.append(self.cipher_radio_file)
        src_box.append(mode_row)

        # Zone texte source
        self.cipher_src_scroll = Gtk.ScrolledWindow()
        self.cipher_src_scroll.set_min_content_height(90)
        self.cipher_src_view = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.cipher_src_view.set_monospace(True)
        self.cipher_src_scroll.set_child(self.cipher_src_view)
        src_box.append(self.cipher_src_scroll)

        # Ligne fichier source (cachée par défaut)
        self.cipher_file_src_row = Gtk.Box(spacing=6)
        self.cipher_file_src_row.set_visible(False)
        lbl_src = Gtk.Label(label=t("widgets/crypto_dialog.py:418:35"))
        self.cipher_src_entry = Gtk.Entry(placeholder_text=t("widgets/crypto_dialog.py:419:60"))
        self.cipher_src_entry.set_hexpand(True)
        btn_src = Gtk.Button(icon_name="folder-open-symbolic")
        btn_src.set_tooltip_text(t("widgets/crypto_dialog.py:tip_browse_src"))
        btn_src.connect("clicked", self._browse_cipher_src)
        self.cipher_file_src_row.append(lbl_src)
        self.cipher_file_src_row.append(self.cipher_src_entry)
        self.cipher_file_src_row.append(btn_src)
        src_box.append(self.cipher_file_src_row)

        # Ligne fichier destination
        self.cipher_file_dst_row = Gtk.Box(spacing=6)
        self.cipher_file_dst_row.set_visible(False)
        lbl_dst = Gtk.Label(label=t("widgets/crypto_dialog.py:431:35"))
        self.cipher_dst_entry = Gtk.Entry(placeholder_text=t("widgets/crypto_dialog.py:432:60"))
        self.cipher_dst_entry.set_hexpand(True)
        btn_dst = Gtk.Button(icon_name="folder-open-symbolic")
        btn_dst.set_tooltip_text(t("widgets/crypto_dialog.py:tip_browse_dst"))
        btn_dst.connect("clicked", self._browse_cipher_dst)
        self.cipher_file_dst_row.append(lbl_dst)
        self.cipher_file_dst_row.append(self.cipher_dst_entry)
        self.cipher_file_dst_row.append(btn_dst)
        src_box.append(self.cipher_file_dst_row)

        page.append(src_frame)

        # Dossier de sortie par défaut (persisté)
        out_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:444:37"))
        out_inner = Gtk.Box(spacing=6)
        set_margins(out_inner, 8)
        out_frame.set_child(out_inner)
        self.cipher_outdir_entry = Gtk.Entry()
        self.cipher_outdir_entry.set_placeholder_text(t("widgets/crypto_dialog.py:449:55"))
        self.cipher_outdir_entry.set_hexpand(True)
        self.cipher_outdir_entry.set_text(self._cipher_output_dir)
        self.cipher_outdir_entry.connect("changed", self._on_outdir_changed)
        btn_browse_out = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse_out.set_tooltip_text(t("widgets/crypto_dialog.py:454:41"))
        btn_browse_out.connect("clicked", self._browse_cipher_outdir)
        btn_clear_out = Gtk.Button(icon_name="window-close-symbolic")
        btn_clear_out.set_tooltip_text(t("widgets/crypto_dialog.py:457:40"))
        btn_clear_out.connect("clicked", lambda *_: self.cipher_outdir_entry.set_text(""))
        out_inner.append(self.cipher_outdir_entry)
        out_inner.append(btn_browse_out)
        out_inner.append(btn_clear_out)
        page.append(out_frame)

        # Boutons d'action
        action_row = Gtk.Box(spacing=8)
        btn_enc = Gtk.Button(icon_name="changes-prevent-symbolic")
        btn_enc.set_tooltip_text(t("widgets/crypto_dialog.py:466:36"))
        btn_enc.add_css_class("suggested-action")
        btn_enc.connect("clicked", self._do_encrypt)
        action_row.append(btn_enc)

        btn_dec = Gtk.Button(icon_name="changes-allow-symbolic")
        btn_dec.set_tooltip_text(t("widgets/crypto_dialog.py:471:36"))
        btn_dec.connect("clicked", self._do_decrypt)
        action_row.append(btn_dec)

        btn_clear_c = Gtk.Button(icon_name="edit-clear-symbolic")
        btn_clear_c.set_tooltip_text(t("widgets/crypto_dialog.py:475:40"))
        btn_clear_c.add_css_class("destructive-action")
        btn_clear_c.connect("clicked", self._clear_cipher)
        action_row.append(btn_clear_c)
        page.append(action_row)

        # Résultat texte
        res_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:482:37"))
        res_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(res_inner, 8)
        res_frame.set_child(res_inner)

        self.cipher_result_buf = GtkSource.Buffer()
        apply_dark_source_scheme(self.cipher_result_buf)
        self.cipher_result_view = GtkSource.View(buffer=self.cipher_result_buf)
        self.cipher_result_view.set_editable(False)
        self.cipher_result_view.set_monospace(True)
        self.cipher_result_view.set_wrap_mode(Gtk.WrapMode.CHAR)
        scr2 = Gtk.ScrolledWindow(); scr2.set_min_content_height(120)
        scr2.set_vexpand(True)
        scr2.set_child(self.cipher_result_view)
        res_inner.append(scr2)

        copy_row2 = Gtk.Box(spacing=6)
        btn_copy_c = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy_c.set_tooltip_text(t("widgets/crypto_dialog.py:499:39"))
        btn_copy_c.connect("clicked", lambda *_: self._copy_buf(self.cipher_result_buf))
        copy_row2.append(btn_copy_c)
        btn_result_to_src = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_result_to_src.set_tooltip_text(t("widgets/crypto_dialog.py:503:44"))
        btn_result_to_src.connect("clicked", self._result_to_src)
        copy_row2.append(btn_result_to_src)
        res_inner.append(copy_row2)

        self.cipher_status_label = Gtk.Label(label="", xalign=0)
        res_inner.append(self.cipher_status_label)
        page.append(res_frame)

        return page

    def _on_cipher_mode_toggle(self, btn):
        text_mode = btn.get_active()
        self.cipher_src_scroll.set_visible(text_mode)
        self.cipher_file_src_row.set_visible(not text_mode)
        self.cipher_file_dst_row.set_visible(not text_mode)

    def _on_outdir_changed(self, entry):
        self._cipher_output_dir = entry.get_text().strip()
        cfg = load_config()
        cfg["crypto_output_dir"] = self._cipher_output_dir
        save_config(cfg)

    def _browse_cipher_outdir(self, *_):
        dlg = Gtk.FileDialog(title=t("widgets/crypto_dialog.py:527:36"))
        dlg.select_folder(self, None, self._on_outdir_folder_chosen)

    def _on_outdir_folder_chosen(self, dlg, result):
        try:
            folder = dlg.select_folder_finish(result)
            if folder:
                self.cipher_outdir_entry.set_text(folder.get_path())
        except Exception:
            signaler_erreur()

    def _auto_fill_dst(self, src_path: str, decrypt: bool = False):
        """Auto-complète le champ destination à partir de la source et du dossier de sortie."""
        src = Path(src_path)
        from ..config import work_subdir
        out_dir = Path(self._cipher_output_dir) if self._cipher_output_dir else work_subdir("exports", "chiffrement")
        suffix = ".dec" if decrypt else ".enc"
        dst = out_dir / (src.name + suffix)
        self.cipher_dst_entry.set_text(str(dst))

    def _browse_cipher_src(self, *_):
        dlg = Gtk.FileDialog(title=t("widgets/crypto_dialog.py:547:36"))
        dlg.open(self, None, self._on_src_file_chosen)

    def _on_src_file_chosen(self, dlg, result):
        try:
            path = dlg.open_finish(result).get_path()
            self.cipher_src_entry.set_text(path)
            self._auto_fill_dst(path)
        except Exception:
            signaler_erreur()

    def _browse_cipher_dst(self, *_):
        dlg = Gtk.FileDialog(title=t("widgets/crypto_dialog.py:559:36"))
        dlg.save(self, None, lambda d, r: self._on_file_save_chosen(d, r, self.cipher_dst_entry))

    def _on_file_chosen(self, dlg, result, entry):
        try:
            entry.set_text(dlg.open_finish(result).get_path())
        except Exception:
            signaler_erreur()

    def _on_file_save_chosen(self, dlg, result, entry):
        try:
            entry.set_text(dlg.save_finish(result).get_path())
        except Exception:
            signaler_erreur()

    def _get_cipher_algo(self) -> str:
        if not CIPHER_LABELS:
            return ""
        return CIPHER_LABELS[self.cipher_algo_combo.get_selected()]

    def _get_cipher_password(self) -> str:
        return self.cipher_pwd_entry.get_text()

    def _do_encrypt(self, *_):
        self._run_cipher(decrypt=False)

    def _do_decrypt(self, *_):
        self._run_cipher(decrypt=True)

    def _run_cipher(self, decrypt: bool):
        algo = self._get_cipher_algo()
        pwd  = self._get_cipher_password()
        if not algo:
            self._set_cipher_status("⚠️ OpenSSL indisponible.", error=True); return
        if not pwd:
            self._set_cipher_status(t("widgets/crypto_dialog.py:r:604:36"), error=True); return

        use_file = self.cipher_radio_file.get_active()
        if use_file:
            src = self.cipher_src_entry.get_text().strip()
            dst = self.cipher_dst_entry.get_text().strip()
            if not src or not Path(src).is_file():
                self._set_cipher_status(t("widgets/crypto_dialog.py:r:611:40"), error=True); return
            if not dst:
                self._auto_fill_dst(src, decrypt=decrypt)
                dst = self.cipher_dst_entry.get_text().strip()
            def _worker():
                try:
                    with open(src, "rb") as f:
                        data = f.read()
                    result = _openssl_enc(algo, pwd, data, decrypt=decrypt)
                    with open(dst, "wb") as f:
                        f.write(result)
                    label = t("widgets/crypto_dialog.py:612:29") if decrypt else t("widgets/crypto_dialog.py:r:622:81")
                    GLib.idle_add(self._set_cipher_status,
                                  f"✅ {label} → {dst}", False)
                    GLib.idle_add(self.cipher_result_buf.set_text,
                                  tf("widgets/crypto_dialog.py:r:626:34", dst))
                except Exception as e:
                    GLib.idle_add(self._set_cipher_status, f"❌ {e}", True)
            threading.Thread(target=_worker, daemon=True).start()
        else:
            buf = self.cipher_src_view.get_buffer()
            text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
            if not text:
                self._set_cipher_status(t("widgets/crypto_dialog.py:r:634:40"), error=True); return
            data = text.encode()
            def _worker():
                try:
                    result = _openssl_enc(algo, pwd, data, decrypt=decrypt)
                    GLib.idle_add(self.cipher_result_buf.set_text,
                                  result.decode(errors="replace").strip())
                    label = t("widgets/crypto_dialog.py:631:29") if decrypt else "Chiffrement"
                    GLib.idle_add(self._set_cipher_status,
                                  f"✅ {label} OK ({algo})", False)
                except Exception as e:
                    GLib.idle_add(self._set_cipher_status, f"❌ {e}", True)
            threading.Thread(target=_worker, daemon=True).start()

    def _set_cipher_status(self, text: str, error: bool = False):
        self.cipher_status_label.set_label(text)
        if error:
            self.cipher_status_label.add_css_class("error")
            self.cipher_status_label.remove_css_class("success")
        else:
            self.cipher_status_label.add_css_class("success")
            self.cipher_status_label.remove_css_class("error")

    def _clear_cipher(self, *_):
        self.cipher_src_view.get_buffer().set_text("")
        self.cipher_result_buf.set_text("")
        self.cipher_pwd_entry.set_text("")
        self.cipher_src_entry.set_text("")
        self.cipher_dst_entry.set_text("")
        self.cipher_status_label.set_label("")

    def _result_to_src(self, *_):
        text = self.cipher_result_buf.get_text(
            self.cipher_result_buf.get_start_iter(),
            self.cipher_result_buf.get_end_iter(), True)
        self.cipher_src_view.get_buffer().set_text(text)
        self.cipher_radio_text.set_active(True)

    # ── Utilitaires communs ──────────────────────────────────────────────────

    def _copy_buf(self, buf: GtkSource.Buffer):
        text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        clipboard = self.get_clipboard()
        clipboard.set(text)
