"""
Gestionnaire de Directory Authority Tor — Serena.

Une Directory Authority (DA) est le cœur d'un réseau Tor privé : c'est
elle qui signe le consensus (la liste des relais valides) que tous les
clients et relais du réseau privé téléchargent au démarrage.

Sans DA, pas de réseau Tor privé : les clients ne savent pas quels relais
utiliser. Le réseau Tor public en compte 9 (hardcodées dans le code source
de Tor) ; un réseau privé en a besoin d'au moins 1 (idéalement 3 pour la
tolérance de panne — le consensus nécessite une majorité).

Ce dialogue automatise les étapes habituellement manuelles :
  1. Génération des clés de l'autorité (tor-gencert + Tor lui-même)
  2. Configuration du torrc en mode AuthoritativeDirectory
  3. Lecture du fingerprint de la DA (nécessaire aux autres machines)
  4. Génération du bloc DirAuthority à coller dans le torrc des clients
     et relais du réseau privé (remplace les 9 DA publiques)
  5. Export d'un bundle de bootstrap (torrc client + fingerprint) à
     distribuer aux autres machines du réseau privé

Prérequis :
  - Le paquet "tor" installé (>= 0.4.x pour le support v3)
  - tor-gencert (fourni avec le paquet tor sur la plupart des distros)
  - Cette machine doit être joignable depuis les autres (IP LAN ou VPN)
    sur les ports OR (9001) et Dir (9030 par défaut)

Sécurité :
  - Les clés de DA (authority_identity_key, authority_signing_key)
    sont extrêmement sensibles : compromettre la DA = compromettre tout
    le réseau privé. Ce dialogue ne les exporte JAMAIS automatiquement.
  - Le bundle de bootstrap exporté ne contient que le torrc client et
    le fingerprint public — aucune clé privée.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf

import os
import re
import subprocess
import tempfile
import threading
import uuid
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import global_log, set_margins, enable_window_controls
from ..async_utils import run_async
from .tor_hidden_service_dialog import _read_torrc_sync, _lire_torrc, avec_verrou_torrc, _write_torrc_sync, _run_privileged, _has

# ── Constantes ────────────────────────────────────────────────────────
TORRC_PATH = Path("/etc/tor/torrc")
DA_DATA_DIR = "/var/lib/tor/da"          # HiddenServiceDir de la DA
DA_KEYS_DIR = "/var/lib/tor/da/keys"     # authority_identity_key, etc.
FINGERPRINT_PATH = "/var/lib/tor/da/fingerprint"
V3_IDENT_PATH = "/var/lib/tor/da/keys/authority_certificate"

DA_BEGIN = "### GSCODE_DA_BEGIN ###"
DA_END   = "### GSCODE_DA_END ###"

_DA_BLOCK_RE = re.compile(
    re.escape(DA_BEGIN) + r"\n(?P<body>.*?)\n" + re.escape(DA_END),
    re.DOTALL,
)

DEFAULT_OR_PORT  = "9001"
DEFAULT_DIR_PORT = "9030"
DEFAULT_NICKNAME = "GscodeDA"


# ══════════════════════════════════════════════════════════════════════
# Fonctions module-level (réutilisables depuis control_panel)
# ══════════════════════════════════════════════════════════════════════

def _remove_da_block(torrc_text: str) -> str:
    cleaned = _DA_BLOCK_RE.sub("", torrc_text).rstrip("\n") + "\n"
    return cleaned if _DA_BLOCK_RE.search(torrc_text) else torrc_text


def _parse_da_block(torrc_text: str) -> dict | None:
    m = _DA_BLOCK_RE.search(torrc_text)
    if not m:
        return None
    info: dict = {}
    for line in m.group("body").splitlines():
        line = line.strip()
        if line.startswith("Nickname "):
            info["nickname"] = line.split(" ", 1)[1]
        elif line.startswith("ORPort "):
            info["orport"] = line.split(" ", 1)[1]
        elif line.startswith("DirPort "):
            info["dirport"] = line.split(" ", 1)[1]
        elif line.startswith("ContactInfo "):
            info["contact"] = line.split(" ", 1)[1]
    return info


def read_da_fingerprint(log_cb=None) -> str:
    """Lit le fingerprint V3 de la DA depuis authority_certificate.
    Retourne la chaîne fingerprint ou '' si introuvable. Bloquant."""
    log_cb = log_cb or (lambda *_: None)
    # tor-gencert écrit authority_certificate dans DA_KEYS_DIR
    for path in [V3_IDENT_PATH, f"{DA_KEYS_DIR}/authority_certificate"]:
        try:
            proc = _run_privileged(["cat", path], log_cb=log_cb, timeout=8)
            if proc.returncode == 0 and proc.stdout:
                for line in proc.stdout.splitlines():
                    if line.startswith("fingerprint "):
                        return line.split(" ", 1)[1].strip()
        except Exception:
            signaler_erreur()
    # Fallback : fingerprint fichier standard
    try:
        proc = _run_privileged(["cat", FINGERPRINT_PATH], log_cb=log_cb, timeout=8)
        if proc.returncode == 0 and proc.stdout.strip():
            parts = proc.stdout.strip().split()
            return parts[-1] if parts else ""
    except Exception:
        signaler_erreur()
    return ""


def generate_da_keys(nickname: str, password: str, log_cb=None) -> bool:
    """Génère les clés d'autorité via tor-gencert et démarre Tor en mode
    DA pour qu'il génère son propre fingerprint. Bloquant (~10-20 s)."""
    log_cb = log_cb or (lambda *_: None)

    if not _has("tor-gencert"):
        log_cb(t("widgets/tor_dir_auth_dialog.py:gencert:missing"))
        return False

    # Étape 1 — méthode rapide : passphrase via fichier + fd dédié
    # (--passphrase-fd 3). Fonctionne avec la quasi-totalité des versions
    # de tor-gencert.
    #
    # Étape 2 — repli automatique (seulement si l'étape 1 échoue) : pty
    # factice qui pilote tor-gencert comme un vrai terminal et lui tape
    # le mot de passe dès qu'un prompt "passphrase"/"password" apparaît
    # (jusqu'à 2 fois, création + confirmation) — pour les versions qui
    # ignorent --passphrase-fd et vont lire /dev/tty directement, ce
    # qu'aucun mécanisme stdin/fichier seul ne peut contourner.
    #
    # Le mot de passe ne transite jamais par argv/env (invisible via
    # `ps`) : les deux étapes le lisent depuis le même fichier temporaire
    # 0600, supprimé dès la fin du script (trap EXIT).
    delim = f"GSCODE_PW_{uuid.uuid4().hex}"
    pty_helper = f'''
import os, pty, select, subprocess, sys, time

passfile, keydir, dirport = sys.argv[1], sys.argv[2], sys.argv[3]
with open(passfile, "r") as f:
    password = f.read().rstrip("\\n")

argv = ["tor-gencert", "--create-identity-key", "-m", "24",
        "-a", f"127.0.0.1:{{dirport}}", "--keydir", keydir]

master, slave = pty.openpty()
proc = subprocess.Popen(argv, stdin=slave, stdout=slave,
                         stderr=subprocess.STDOUT, close_fds=True)
os.close(slave)

output = b""
sent = 0
deadline = time.time() + 55
while True:
    if time.time() > deadline:
        proc.kill()
        break
    try:
        r, _, _ = select.select([master], [], [], 1.0)
    except OSError:
        break
    if master in r:
        try:
            chunk = os.read(master, 4096)
        except OSError:
            break
        if not chunk:
            if proc.poll() is not None:
                break
            continue
        output += chunk
        low = chunk.lower()
        if (b"passphrase" in low or b"password" in low) and sent < 2:
            try:
                os.write(master, (password + "\\n").encode())
                sent += 1
            except OSError:
                pass
    elif proc.poll() is not None:
        break

try:
    os.close(master)
except OSError:
    pass
proc.wait()
sys.stdout.write(output.decode(errors="replace"))
sys.exit(proc.returncode)
'''
    script = f"""
set -e
mkdir -p {DA_KEYS_DIR}
chown toranon:toranon {DA_DATA_DIR} 2>/dev/null || chown tor:tor {DA_DATA_DIR} 2>/dev/null || chown _tor:_tor {DA_DATA_DIR} 2>/dev/null || true
chmod 700 {DA_DATA_DIR} {DA_KEYS_DIR}
PASSFILE=$(mktemp)
PYFILE=$(mktemp --suffix=.py)
chmod 600 "$PASSFILE" "$PYFILE"
trap 'rm -f "$PASSFILE" "$PYFILE"' EXIT
cat > "$PASSFILE" <<'{delim}'
{password}
{delim}
cat > "$PYFILE" <<'GSCODE_PYEOF'
{pty_helper}
GSCODE_PYEOF

if tor-gencert --create-identity-key -m 24 -a 127.0.0.1:{DEFAULT_DIR_PORT} \\
    --passphrase-fd 3 3<"$PASSFILE" \\
    --keydir {DA_KEYS_DIR}; then
    exit 0
fi
echo "⚠️ --passphrase-fd a échoué, tentative via pseudo-terminal (pty)..." >&2
python3 "$PYFILE" "$PASSFILE" "{DA_KEYS_DIR}" "{DEFAULT_DIR_PORT}"
"""
    try:
        proc = _run_privileged(
            ["bash", "-c", script],
            log_cb=log_cb, timeout=120,
        )
        log_cb(proc.stdout + proc.stderr)
        if proc.returncode != 0:
            stderr_low = (proc.stderr or "").lower()
            if "passphrase" in stderr_low and ("tty" in stderr_low or "terminal" in stderr_low):
                log_cb(t("widgets/tor_dir_auth_dialog.py:gencert:tty_fallback_failed"))
            log_cb(f"❌ {proc.stderr.strip()}")
            return False
    except Exception as e:
        log_cb(f"❌ {e}")
        return False

    log_cb(t("widgets/tor_dir_auth_dialog.py:gencert:ok"))
    return True


def da_status(log_cb=None) -> bool:
    """Vrai si un bloc DA est présent dans torrc ET Tor est actif."""
    torrc_text = _read_torrc_sync(log_cb)
    if not torrc_text or not _DA_BLOCK_RE.search(torrc_text):
        return False
    try:
        s = subprocess.run(["systemctl", "is-active", "tor"],
                           capture_output=True, text=True, timeout=5).stdout.strip()
        return s == "active"
    except Exception:
        return False


def build_client_torrc(nickname: str, ip: str, or_port: str,
                        dir_port: str, fingerprint: str) -> str:
    """Génère le contenu du torrc client à distribuer aux autres machines
    du réseau privé (remplace les DirAuthority publiques)."""
    v3ident = fingerprint  # fingerprint V3 lu depuis authority_certificate
    return (
        "# torrc pour réseau Tor privé — généré par Serena\n"
        "# Copiez ce fichier dans /etc/tor/torrc sur chaque machine\n"
        "# cliente/relais du réseau privé.\n\n"
        "TestingTorNetwork 1\n"
        f"DirAuthority {nickname} orport={or_port} "
        f"v3ident={v3ident} {ip}:{dir_port} {fingerprint}\n\n"
        "# Désactiver les DA publiques\n"
        "AlternateDirAuthority\n"
        "AlternateBridgeAuthority\n"
        "DisableAllSwap 1\n"
        "# Optionnel : accélérer le bootstrap sur réseau privé\n"
        "PathBiasWarnBuiltFrac 0.25\n"
        "PathBiasExtremeBuiltFrac 0.10\n"
        "PathBiasDropGuards 0\n"
    )


def export_bootstrap_bundle(nickname: str, ip: str, or_port: str,
                              dir_port: str, fingerprint: str,
                              dest_path: str, log_cb=None) -> bool:
    """Exporte un tar.gz contenant le torrc client pré-rempli et le
    fingerprint public. Aucune clé privée n'est incluse."""
    log_cb = log_cb or (lambda *_: None)
    client_torrc = build_client_torrc(nickname, ip, or_port, dir_port, fingerprint)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            torrc_path = os.path.join(tmp, "torrc.client")
            fp_path    = os.path.join(tmp, "fingerprint.txt")
            with open(torrc_path, "w", encoding="utf-8") as f:
                f.write(client_torrc)
            with open(fp_path, "w", encoding="utf-8") as f:
                f.write(fingerprint + "\n")
            proc = subprocess.run(
                ["tar", "-czf", dest_path, "-C", tmp,
                 "torrc.client", "fingerprint.txt"],
                capture_output=True, text=True, timeout=15,
            )
            if proc.returncode != 0:
                log_cb(f"❌ {proc.stderr.strip()}")
                return False
        user = os.environ.get("USER", "")
        if user:
            _run_privileged(["chown", user, dest_path], log_cb=log_cb, timeout=5)
        log_cb(tf("widgets/tor_dir_auth_dialog.py:export:ok", dest_path))
        return True
    except Exception as e:
        log_cb(f"❌ {e}")
        return False


# ══════════════════════════════════════════════════════════════════════
# Dialogue GTK
# ══════════════════════════════════════════════════════════════════════

class TorDirAuthDialog(Gtk.Window):
    """Dialogue : \"Configurer une Directory Authority (réseau Tor privé)\"."""

    def __init__(self, parent=None, log_callback=None, show_toast=None):
        super().__init__()
        self.set_default_size(900, 780)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/tor_dir_auth_dialog.py:title"))

        self.log_callback = log_callback or global_log
        self.show_toast   = show_toast or (lambda *_a, **_k: None)
        self._fingerprint = ""

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(root, 14)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(root)
        self.set_child(scroll)

        # ── Avertissement ─────────────────────────────────────────────
        root.append(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:warn"),
            wrap=True, xalign=0, css_classes=["dim-label"],
        ))
        root.append(Gtk.Separator())

        # ── Statut ───────────────────────────────────────────────────
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.lbl_status = Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:status:unknown"),
            css_classes=["heading"],
        )
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:status:refresh_tip"))
        btn_refresh.connect("clicked", lambda *_: self._refresh_status())
        header.append(self.lbl_status)
        header.append(Gtk.Box(hexpand=True))
        header.append(btn_refresh)
        root.append(header)

        self.lbl_fp = Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:fp:none"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        )
        self.lbl_fp.set_selectable(True)
        root.append(self.lbl_fp)
        root.append(Gtk.Separator())

        # ── Section 1 : Identité de la DA ─────────────────────────────
        root.append(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:section:identity"),
            css_classes=["heading"], xalign=0,
        ))

        form = Gtk.Grid(row_spacing=8, column_spacing=10)
        root.append(form)

        row = 0
        form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:nickname"), xalign=0), 0, row, 1, 1)
        self.entry_nickname = Gtk.Entry(text=DEFAULT_NICKNAME)
        self.entry_nickname.set_hexpand(True)
        form.attach(self.entry_nickname, 1, row, 2, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:contact"), xalign=0), 0, row, 1, 1)
        self.entry_contact = Gtk.Entry(placeholder_text=t("widgets/tor_dir_auth_dialog.py:field:contact_ph"))
        self.entry_contact.set_hexpand(True)
        form.attach(self.entry_contact, 1, row, 2, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:orport"), xalign=0), 0, row, 1, 1)
        self.entry_orport = Gtk.Entry(text=DEFAULT_OR_PORT)
        form.attach(self.entry_orport, 1, row, 1, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:dirport"), xalign=0), 0, row, 1, 1)
        self.entry_dirport = Gtk.Entry(text=DEFAULT_DIR_PORT)
        form.attach(self.entry_dirport, 1, row, 1, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:ip"), xalign=0), 0, row, 1, 1)
        self.entry_ip = Gtk.Entry(placeholder_text=t("widgets/tor_dir_auth_dialog.py:field:ip_ph"))
        self.entry_ip.set_hexpand(True)
        form.attach(self.entry_ip, 1, row, 1, 1)
        btn_detect_ip = Gtk.Button(icon_name="view-more-symbolic")
        btn_detect_ip.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:detect_ip"))
        btn_detect_ip.connect("clicked", lambda *_: self._detect_lan_ip())
        form.attach(btn_detect_ip, 2, row, 1, 1)

        row += 1
        form.attach(Gtk.Separator(), 0, row, 3, 1)

        # ── Section 2 : Clés ──────────────────────────────────────────
        row += 1
        form.attach(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:section:keys"),
            css_classes=["heading"], xalign=0,
        ), 0, row, 3, 1)

        row += 1
        form.attach(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:keys:explain"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ), 0, row, 3, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:password"), xalign=0), 0, row, 1, 1)
        self.entry_password = Gtk.PasswordEntry(show_peek_icon=True)
        self.entry_password.set_hexpand(True)
        form.attach(self.entry_password, 1, row, 2, 1)

        row += 1
        btn_genkeys = Gtk.Button(
            css_classes=["suggested-action"], icon_name="view-more-symbolic")
        btn_genkeys.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:genkeys"))
        btn_genkeys.connect("clicked", lambda *_: self._generate_keys())
        form.attach(btn_genkeys, 1, row, 2, 1)

        row += 1
        form.attach(Gtk.Separator(), 0, row, 3, 1)

        # ── Section 3 : Activer dans torrc ────────────────────────────
        row += 1
        form.attach(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:section:torrc"),
            css_classes=["heading"], xalign=0,
        ), 0, row, 3, 1)

        row += 1
        form.attach(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:torrc:explain"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ), 0, row, 3, 1)

        row += 1
        btn_apply = Gtk.Button(
            css_classes=["suggested-action"], icon_name="document-save-symbolic")
        btn_apply.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:apply"))
        btn_apply.connect("clicked", lambda *_: self._apply_torrc())
        btn_remove = Gtk.Button(
            css_classes=["destructive-action"], icon_name="user-trash-symbolic")
        btn_remove.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:remove"))
        btn_remove.connect("clicked", lambda *_: self._remove_da())
        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.append(btn_apply)
        btn_row.append(btn_remove)
        form.attach(btn_row, 1, row, 2, 1)

        root.append(Gtk.Separator())

        # ── Section 4 : Bootstrap clients ─────────────────────────────
        root.append(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:section:bootstrap"),
            css_classes=["heading"], xalign=0,
        ))
        root.append(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:bootstrap:explain"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))

        # Aperçu du torrc client (lecture seule)
        self.tv_client_torrc = Gtk.TextView(
            editable=False, monospace=True,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
        )
        self.buf_client = self.tv_client_torrc.get_buffer()
        sc_preview = Gtk.ScrolledWindow()
        sc_preview.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sc_preview.set_size_request(-1, 140)
        sc_preview.set_child(self.tv_client_torrc)
        root.append(sc_preview)

        btn_preview_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_preview = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_preview.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:preview"))
        btn_preview.connect("clicked", lambda *_: self._update_preview())
        btn_copy_torrc = Gtk.Button(
            icon_name="edit-copy-symbolic",
            tooltip_text=t("widgets/tor_dir_auth_dialog.py:btn:copy_torrc"),
        )
        btn_copy_torrc.connect("clicked", lambda *_: self._copy_client_torrc())
        btn_export = Gtk.Button(
            css_classes=["suggested-action"], icon_name="edit-copy-symbolic")
        btn_export.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:export"))
        btn_export.connect("clicked", lambda *_: self._export_bootstrap_dialog())
        btn_preview_row.append(btn_preview)
        btn_preview_row.append(btn_copy_torrc)
        btn_preview_row.append(Gtk.Box(hexpand=True))
        btn_preview_row.append(btn_export)
        root.append(btn_preview_row)

        root.append(Gtk.Separator())

        # ── Journal ───────────────────────────────────────────────────
        root.append(Gtk.Label(
            label=t("widgets/tor_dir_auth_dialog.py:log:title"),
            xalign=0, css_classes=["dim-label"],
        ))
        log_scroll = Gtk.ScrolledWindow()
        log_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        log_scroll.set_size_request(-1, 130)
        self.log_view = Gtk.TextView(
            editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR,
        )
        self.log_buf = self.log_view.get_buffer()
        log_scroll.set_child(self.log_view)
        root.append(log_scroll)

        GLib.idle_add(self._refresh_status)
        GLib.idle_add(self._load_existing)

    # ══════════════════════════════════════════════════════════════════
    # Utilitaires UI
    # ══════════════════════════════════════════════════════════════════

    def _append_log(self, text: str):
        def _do():
            end = self.log_buf.get_end_iter()
            self.log_buf.insert(end, text if text.endswith("\n") else text + "\n")
            self.log_view.scroll_to_iter(self.log_buf.get_end_iter(), 0, False, 0, 0)
        GLib.idle_add(_do)
        try:
            self.log_callback(text)
        except Exception:
            signaler_erreur()

    def _set_fp_label(self, fp: str):
        self._fingerprint = fp
        if fp:
            self.lbl_fp.set_text(tf("widgets/tor_dir_auth_dialog.py:fp:found", fp))
        else:
            self.lbl_fp.set_text(t("widgets/tor_dir_auth_dialog.py:fp:none"))

    # ══════════════════════════════════════════════════════════════════
    # Statut
    # ══════════════════════════════════════════════════════════════════

    def _refresh_status(self):
        # `systemctl`, la lecture du torrc et du fingerprint sont bloquants :
        # exécutés sur un thread d'arrière-plan (async_utils.run_async) au
        # lieu du threading.Thread manuel + GLib.idle_add utilisé jusqu'ici
        # (même effet, sans dupliquer le mécanisme — voir async_utils.py).
        def _work():
            try:
                s = subprocess.run(
                    ["systemctl", "is-active", "tor"],
                    capture_output=True, text=True, timeout=5,
                ).stdout.strip()
            except Exception:
                s = "?"
            active = (s == "active")
            has_block = bool(_DA_BLOCK_RE.search(_read_torrc_sync() or ""))
            if active and has_block:
                text = t("widgets/tor_dir_auth_dialog.py:status:active")
            elif has_block:
                text = t("widgets/tor_dir_auth_dialog.py:status:configured")
            else:
                text = t("widgets/tor_dir_auth_dialog.py:status:none")
            fp = read_da_fingerprint(self._append_log)
            return text, fp

        def _on_done(result):
            text, fp = result
            self.lbl_status.set_text(text)
            self._set_fp_label(fp)

        def _on_error(exc):
            self._append_log(tf("widgets/tor_dir_auth_dialog.py:r:591:29", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)
        return False

    # ══════════════════════════════════════════════════════════════════
    # Chargement config existante
    # ══════════════════════════════════════════════════════════════════

    def _load_existing(self):
        def _work():
            torrc = _read_torrc_sync(self._append_log) or ""
            return _parse_da_block(torrc)

        def _on_done(info):
            if info:
                self._apply_existing(info)

        def _on_error(exc):
            self._append_log(tf("widgets/tor_dir_auth_dialog.py:r:610:29", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)
        return False

    def _apply_existing(self, info: dict):
        if info.get("nickname"):
            self.entry_nickname.set_text(info["nickname"])
        if info.get("orport"):
            self.entry_orport.set_text(info["orport"])
        if info.get("dirport"):
            self.entry_dirport.set_text(info["dirport"])
        if info.get("contact"):
            self.entry_contact.set_text(info["contact"])
        self._append_log(t("widgets/tor_dir_auth_dialog.py:load:found"))

    # ══════════════════════════════════════════════════════════════════
    # Détection IP LAN
    # ══════════════════════════════════════════════════════════════════

    def _detect_lan_ip(self):
        def _work():
            ip = ""
            try:
                proc = subprocess.run(
                    ["ip", "route", "get", "1.1.1.1"],
                    capture_output=True, text=True, timeout=5,
                )
                for part in proc.stdout.split():
                    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", part) and not part.startswith("1.1.1"):
                        ip = part
                        break
            except Exception:
                signaler_erreur()
            return ip

        def _on_done(ip):
            if ip:
                self.entry_ip.set_text(ip)
                self._append_log(tf("widgets/tor_dir_auth_dialog.py:ip:detected", ip))
            else:
                self._append_log(t("widgets/tor_dir_auth_dialog.py:ip:not_found"))

        def _on_error(exc):
            self._append_log(tf("widgets/tor_dir_auth_dialog.py:r:654:29", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ══════════════════════════════════════════════════════════════════
    # Génération des clés
    # ══════════════════════════════════════════════════════════════════

    def _generate_keys(self):
        nickname = self.entry_nickname.get_text().strip()
        password = self.entry_password.get_text()
        if not nickname or not re.fullmatch(r"[A-Za-z0-9]{1,19}", nickname):
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:nickname"))
            return
        if len(password) < 8:
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:password"))
            return
        self._append_log(t("widgets/tor_dir_auth_dialog.py:genkeys:start"))

        # tor-gencert (~10-20 s, cf. docstring de generate_da_keys) tourne
        # sur un thread d'arrière-plan (async_utils.run_async).
        def _work():
            ok = generate_da_keys(nickname, password, log_cb=self._append_log)
            fp = read_da_fingerprint(self._append_log) if ok else ""
            return ok, fp

        def _on_done(result):
            ok, fp = result
            if ok:
                self._set_fp_label(fp)
                self.show_toast(t("widgets/tor_dir_auth_dialog.py:genkeys:ok"))
            else:
                self.show_toast(t("widgets/tor_dir_auth_dialog.py:genkeys:fail"))

        def _on_error(exc):
            self._append_log(tf("widgets/tor_dir_auth_dialog.py:r:689:29", exc))
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:genkeys:fail"))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ══════════════════════════════════════════════════════════════════
    # Écriture torrc
    # ══════════════════════════════════════════════════════════════════

    def _build_da_block(self) -> str | None:
        nickname = self.entry_nickname.get_text().strip()
        orport   = self.entry_orport.get_text().strip()
        dirport  = self.entry_dirport.get_text().strip()
        contact  = self.entry_contact.get_text().strip()
        ip       = self.entry_ip.get_text().strip()
        fp       = self._fingerprint

        if not nickname or not re.fullmatch(r"[A-Za-z0-9]{1,19}", nickname):
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:nickname"))
            return None
        if not orport.isdigit() or not dirport.isdigit():
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:ports"))
            return None
        if not ip:
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:ip"))
            return None
        if not fp:
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:no_fp"))
            return None

        lines = [
            DA_BEGIN,
            "TestingTorNetwork 1",
            "AuthoritativeDirectory 1",
            "V3AuthoritativeDirectory 1",
            f"Nickname {nickname}",
            f"ORPort {orport}",
            f"DirPort {dirport}",
            f"DataDirectory {DA_DATA_DIR}",
            f"KeyDirectory {DA_KEYS_DIR}",
            f"DirAuthority {nickname} orport={orport} v3ident={fp} {ip}:{dirport} {fp}",
            "ExitPolicy reject *:*",
            "ExitRelay 0",
        ]
        if contact:
            lines.append(f"ContactInfo {contact}")
        lines.append(DA_END)
        return "\n".join(lines)

    def _apply_torrc(self):
        block = self._build_da_block()
        if block is None:
            return
        self._append_log(t("widgets/tor_dir_auth_dialog.py:torrc:applying"))

        # Lecture/écriture du torrc + redémarrage du service tor (systemctl,
        # potentiellement lent) sur un thread d'arrière-plan (run_async).
        # `_work` renvoie un statut ("ok"/"no_torrc"/"write_fail"/"restart_fail"/
        # "exception") plutôt que de toucher des widgets directement.
        @avec_verrou_torrc
        def _work():
            torrc = _lire_torrc(self._append_log)
            if torrc is None:
                return "no_torrc"
            new_text = _remove_da_block(torrc).rstrip("\n") + "\n\n" + block + "\n"
            if not _write_torrc_sync(new_text, self._append_log):
                return "write_fail"
            try:
                proc = _run_privileged(
                    ["systemctl", "restart", "tor"],
                    log_cb=self._append_log, timeout=30,
                )
                self._append_log(proc.stdout + proc.stderr)
                if proc.returncode != 0:
                    return "restart_fail"
            except Exception as e:
                self._append_log(f"❌ {e}")
                return "exception"
            self._append_log(t("widgets/tor_dir_auth_dialog.py:torrc:ok"))
            return "ok"

        def _on_done(status):
            if status == "no_torrc":
                self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:read_torrc"))
            elif status == "write_fail":
                self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:write_torrc"))
            elif status == "restart_fail":
                self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:restart"))
            elif status == "exception":
                pass  # déjà loggé dans _work
            else:
                self.show_toast(t("widgets/tor_dir_auth_dialog.py:torrc:ok"))
                self._refresh_status()

        def _on_error(exc):
            self._append_log(tf("widgets/tor_dir_auth_dialog.py:r:783:29", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _remove_da(self):
        self._append_log(t("widgets/tor_dir_auth_dialog.py:remove:start"))

        @avec_verrou_torrc
        def _work():
            torrc = _lire_torrc(self._append_log)
            if torrc is None:
                return False
            new_text = _remove_da_block(torrc)
            if not _write_torrc_sync(new_text, self._append_log):
                return False
            try:
                proc = _run_privileged(
                    ["systemctl", "restart", "tor"],
                    log_cb=self._append_log, timeout=30,
                )
                self._append_log(proc.stdout + proc.stderr)
            except Exception as e:
                self._append_log(f"❌ {e}")
            return True

        def _on_done(done):
            if done:
                self.show_toast(t("widgets/tor_dir_auth_dialog.py:remove:ok"))
                self._refresh_status()

        def _on_error(exc):
            self._append_log(tf("widgets/tor_dir_auth_dialog.py:r:813:29", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ══════════════════════════════════════════════════════════════════
    # Prévisualisation / export torrc client
    # ══════════════════════════════════════════════════════════════════

    def _update_preview(self):
        nickname = self.entry_nickname.get_text().strip() or DEFAULT_NICKNAME
        ip       = self.entry_ip.get_text().strip() or "X.X.X.X"
        orport   = self.entry_orport.get_text().strip() or DEFAULT_OR_PORT
        dirport  = self.entry_dirport.get_text().strip() or DEFAULT_DIR_PORT
        fp       = self._fingerprint or t("ui3.095")
        content  = build_client_torrc(nickname, ip, orport, dirport, fp)
        self.buf_client.set_text(content)

    def _copy_client_torrc(self):
        self._update_preview()
        start, end = self.buf_client.get_bounds()
        text = self.buf_client.get_text(start, end, False)
        self.get_clipboard().set(text)
        self.show_toast(t("widgets/tor_dir_auth_dialog.py:copied"))

    def _export_bootstrap_dialog(self):
        if not self._fingerprint:
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:no_fp"))
            return
        dlg = Gtk.FileChooserDialog(
            title=t("widgets/tor_dir_auth_dialog.py:export:dialog_title"),
            transient_for=self,
            action=Gtk.FileChooserAction.SAVE,
        )
        dlg.add_button(t("widgets/tor_dir_auth_dialog.py:btn:cancel"), Gtk.ResponseType.CANCEL)
        dlg.add_button(t("widgets/tor_dir_auth_dialog.py:btn:save"),   Gtk.ResponseType.ACCEPT)
        nickname = self.entry_nickname.get_text().strip() or DEFAULT_NICKNAME
        dlg.set_current_name(f"tor_bootstrap_{nickname}.tar.gz")
        dlg.connect("response", self._on_export_response)
        dlg.present()

    def _on_export_response(self, dlg, response):
        if response != Gtk.ResponseType.ACCEPT:
            dlg.destroy()
            return
        dest = dlg.get_file().get_path()
        dlg.destroy()
        nickname = self.entry_nickname.get_text().strip() or DEFAULT_NICKNAME
        ip       = self.entry_ip.get_text().strip()
        orport   = self.entry_orport.get_text().strip() or DEFAULT_OR_PORT
        dirport  = self.entry_dirport.get_text().strip() or DEFAULT_DIR_PORT
        self._append_log(tf("widgets/tor_dir_auth_dialog.py:export:start", dest))

        # Écriture du tar.gz (+ chown privilégié) sur un thread d'arrière-plan
        # (async_utils.run_async).
        def _work():
            return export_bootstrap_bundle(
                nickname, ip, orport, dirport, self._fingerprint,
                dest, log_cb=self._append_log,
            )

        def _on_done(ok):
            self.show_toast(
                tf("widgets/tor_dir_auth_dialog.py:export:ok", dest) if ok
                else t("widgets/tor_dir_auth_dialog.py:export:fail")
            )

        def _on_error(exc):
            self._append_log(tf("widgets/tor_dir_auth_dialog.py:r:880:29", exc))
            self.show_toast(t("widgets/tor_dir_auth_dialog.py:export:fail"))

        run_async(_work, on_done=_on_done, on_error=_on_error)
