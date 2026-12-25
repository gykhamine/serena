"""
Gestionnaire de RELAIS Tor (contribution au réseau) — Serena.

À ne pas confondre avec tor_hidden_service_dialog.py (qui EXPOSE un
service local, ex. Gunicorn, en tant que service caché .onion) : ce
dialogue configure la machine elle-même comme RELAIS du réseau Tor, càd
un nœud qui transporte du trafic pour les AUTRES utilisateurs de Tor.

Trois types de relais, du plus sûr au plus sensible :
  - Relais non-sortie (Middle/Guard) : ne fait que relayer du trafic
    déjà chiffré entre d'autres relais. Aucun trafic ne "sort" depuis
    cette machine vers Internet en clair. Risque très faible.
  - Pont (Bridge) : comme un relais non-sortie, mais non listé dans
    l'annuaire public Tor — aide les utilisateurs dans les pays qui
    censurent Tor.
  - Relais de sortie (Exit) : le trafic des utilisateurs de Tor sort
    vers Internet DEPUIS l'IP de cette machine. Risque juridique réel
    (abus signalés à ce FAI/cette IP) — à réserver aux personnes qui
    savent ce qu'elles font (hébergement dédié, accord du FAI, etc.).

Un relais (même non-sortie) publie l'IP publique de la machine dans
l'annuaire Tor — contrairement à un service caché, qui ne révèle jamais
l'IP réelle du service exposé.

Écrit un unique bloc dédié dans /etc/tor/torrc, délimité par des
marqueurs GSCODE_RELAY_BEGIN/END, pour ne jamais toucher au reste de la
configuration Tor de l'utilisateur (torrc ne supporte qu'une seule
identité de relais par démon Tor, donc un seul bloc, contrairement aux
services cachés qui peuvent être multiples).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf

import random
import re
import subprocess
import threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import global_log, set_margins, enable_window_controls
from .tor_hidden_service_dialog import _read_torrc_sync, _lire_torrc, avec_verrou_torrc, _write_torrc_sync, _has, _run_privileged

RELAY_BEGIN = "### GSCODE_RELAY_BEGIN ###"
RELAY_END = "### GSCODE_RELAY_END ###"
FINGERPRINT_PATH = "/var/lib/tor/fingerprint"

_RELAY_BLOCK_RE = re.compile(
    re.escape(RELAY_BEGIN) + r"\n(?P<body>.*?)\n" + re.escape(RELAY_END),
    re.DOTALL,
)

# Politique de sortie réduite standard du projet Tor (best-effort, à
# revérifier sur la page officielle avant mise en production — voir le
# lien affiché dans le dialogue) : autorise les ports de services usuels
# les plus demandés, bloque tout le reste.
REDUCED_EXIT_POLICY_PORTS = [
    "20-21", "22", "23", "43", "53", "79-81", "88", "110", "143", "194",
    "220", "389", "443", "464", "465", "531", "543-544", "554", "563",
    "587", "636", "706", "749", "873", "902-904", "981", "989-995",
    "1194", "1220", "1293", "1500", "1533", "1677", "1723", "1755",
    "1863", "2082", "2083", "2086-2087", "2095-2096", "2102-2104",
    "3128", "3389", "3690", "4321", "4643", "5050", "5190", "5222-5223",
    "5228", "5900", "6660-6669", "6679", "6697", "8000", "8008", "8074",
    "8080", "8082", "8087-8088", "8232-8233", "8332-8333", "8443",
    "8888", "9418", "9999", "10000", "11371", "19294", "19638", "50002",
    "64738",
]


def _reduced_exit_policy_lines() -> str:
    lines = [f"ExitPolicy accept *:{p}" for p in REDUCED_EXIT_POLICY_PORTS]
    lines.append("ExitPolicy reject *:*")
    return "\n".join(lines)


def _parse_relay_block(torrc_text: str) -> dict | None:
    m = _RELAY_BLOCK_RE.search(torrc_text)
    if not m:
        return None
    body = m.group("body")
    info: dict = {"raw": body}
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("ORPort "):
            info["orport"] = line.split(" ", 1)[1].strip()
        elif line.startswith("Nickname "):
            info["nickname"] = line.split(" ", 1)[1].strip()
        elif line.startswith("ContactInfo "):
            info["contact"] = line.split(" ", 1)[1].strip()
        elif line.startswith("ExitRelay "):
            info["exit_relay"] = line.split(" ", 1)[1].strip()
        elif line.startswith("BridgeRelay "):
            info["bridge"] = True
        elif line.startswith("DirPort "):
            info["dirport"] = line.split(" ", 1)[1].strip()
    return info


def _remove_relay_block(torrc_text: str) -> str:
    return _RELAY_BLOCK_RE.sub("", torrc_text).rstrip("\n") + "\n" if _RELAY_BLOCK_RE.search(torrc_text) else torrc_text


def _generate_default_nickname() -> str:
    """Pseudonyme aléatoire respectant la contrainte torrc ([A-Za-z0-9]{1,19})."""
    return "GscodeRelay" + str(random.randint(1000, 9999))


@avec_verrou_torrc
def start_default_relay(log_cb=None) -> tuple[bool, str]:
    """Démarrage direct (sans dialogue) d'un relais Tor non-sortie.

    Bouton "tout-en-un", pendant du bouton "démarrer directement le
    service" de la section Django/Gunicorn : réutilise le relais déjà
    configuré s'il existe (mêmes nickname/ORPort/etc., pour ne pas
    perdre l'identité déjà publiée dans l'annuaire Tor), sinon crée un
    relais non-sortie par défaut (ORPort 9001, ExitPolicy reject *:*,
    pas de DirPort) — jamais un relais de sortie ni un pont par défaut,
    ces choix plus sensibles restent réservés au dialogue dédié
    (TorRelayDialog).
    """
    log = log_cb or global_log
    if not _has("tor"):
        log(t("widgets/tor_relay_dialog.py:r:127:12"))
        return False, t("widgets/tor_relay_dialog.py:r:128:22")

    torrc_text = _lire_torrc(log)
    if torrc_text is None:
        log(t("widgets/tor_relay_dialog.py:r:132:12"))
        return False, t("widgets/tor_relay_dialog.py:r:133:22")

    existing = _parse_relay_block(torrc_text)
    if existing:
        log(tf("widgets/tor_relay_dialog.py:r:137:12", existing.get('nickname', '?')))
        without_old = _remove_relay_block(torrc_text)
        block = existing["raw"]
        block = RELAY_BEGIN + "\n" + block + "\n" + RELAY_END
    else:
        nickname = _generate_default_nickname()
        log(tf("widgets/tor_relay_dialog.py:r:143:12", nickname))
        without_old = torrc_text
        block = "\n".join([
            RELAY_BEGIN,
            "ORPort 9001",
            f"Nickname {nickname}",
            "ExitRelay 0",
            "ExitPolicy reject *:*",
            RELAY_END,
        ])

    new_text = without_old.rstrip("\n") + "\n\n" + block + "\n"
    if not _write_torrc_sync(new_text, log):
        log(t("widgets/tor_relay_dialog.py:r:156:12"))
        return False, t("widgets/tor_relay_dialog.py:r:157:22")

    try:
        proc = _run_privileged(["systemctl", "restart", "tor"], log_cb=log, timeout=60)
        log((proc.stdout or "") + (proc.stderr or ""))
        if proc.returncode != 0:
            log(t("widgets/tor_relay_dialog.py:r:163:16"))
            return False, t("widgets/tor_relay_dialog.py:r:164:26")
    except Exception as e:
        log(f"❌ {e}")
        return False, str(e)

    log(t("widgets/tor_relay_dialog.py:r:169:8"))
    return True, t("widgets/tor_relay_dialog.py:r:170:17")


def relay_status(log_cb=None) -> bool:
    """Vrai seulement si un bloc relais est configuré dans torrc ET si le
    démon Tor est actif — même sémantique que hidden_service_status côté
    service caché. Bloquant — à appeler depuis un thread."""
    torrc_text = _read_torrc_sync(log_cb)
    if not torrc_text or not _RELAY_BLOCK_RE.search(torrc_text):
        return False
    try:
        status = subprocess.run(["systemctl", "is-active", "tor"],
                                 capture_output=True, text=True, timeout=5).stdout.strip()
        return status == "active"
    except Exception:
        return False


@avec_verrou_torrc
def stop_default_relay(log_cb=None) -> tuple[bool, str]:
    """Arrêt direct (sans dialogue) du relais Tor : retire le bloc torrc
    (le démon Tor continue de tourner normalement, seule la fonction de
    relais est retirée) et redémarre le service. Équivalent du bouton
    "Supprimer" du dialogue TorRelayDialog, mais accessible en un clic
    depuis la section Django/Gunicorn."""
    log = log_cb or global_log
    if not _has("tor"):
        log(t("widgets/tor_relay_dialog.py:r:196:12"))
        return False, t("widgets/tor_relay_dialog.py:r:197:22")

    torrc_text = _lire_torrc(log)
    if torrc_text is None:
        log(t("widgets/tor_relay_dialog.py:r:201:12"))
        return False, t("widgets/tor_relay_dialog.py:r:202:22")

    if not _RELAY_BLOCK_RE.search(torrc_text):
        log(t("widgets/tor_relay_dialog.py:r:205:12"))
        return False, t("widgets/tor_relay_dialog.py:r:206:22")

    new_text = _remove_relay_block(torrc_text)
    if not _write_torrc_sync(new_text, log):
        log(t("widgets/tor_relay_dialog.py:r:210:12"))
        return False, t("widgets/tor_relay_dialog.py:r:211:22")

    try:
        proc = _run_privileged(["systemctl", "restart", "tor"], log_cb=log, timeout=60)
        log((proc.stdout or "") + (proc.stderr or ""))
        if proc.returncode != 0:
            log(t("widgets/tor_relay_dialog.py:r:217:16"))
            return False, t("widgets/tor_relay_dialog.py:r:218:26")
    except Exception as e:
        log(f"❌ {e}")
        return False, str(e)

    log(t("widgets/tor_relay_dialog.py:r:223:8"))
    return True, t("widgets/tor_relay_dialog.py:r:224:17")


class TorRelayDialog(Gtk.Window):
    """Dialogue : "Configurer un relais Tor (contribuer au réseau)"."""

    def __init__(self, parent=None, log_callback=None, show_toast=None):
        super().__init__()
        self.set_default_size(880, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/tor_relay_dialog.py:1:1"))

        self.log_callback = log_callback or global_log
        self.show_toast = show_toast or (lambda *_a, **_k: None)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(root, 14)
        scroll_outer = Gtk.ScrolledWindow()
        scroll_outer.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll_outer.set_child(root)
        self.set_child(scroll_outer)

        if not _has("tor"):
            root.append(Gtk.Label(
                label=t("widgets/tor_relay_dialog.py:2:1"),
                wrap=True, xalign=0, css_classes=["dim-label"],
            ))

        # ── Avertissement ──────────────────────────────────────────
        warn = Gtk.Label(
            label=t("widgets/tor_relay_dialog.py:3:1"),
            wrap=True, xalign=0, css_classes=["dim-label"],
        )
        root.append(warn)
        root.append(Gtk.Separator())

        # ── En-tête statut ────────────────────────────────────────────
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.lbl_status = Gtk.Label(label=t("widgets/tor_relay_dialog.py:4:1"), css_classes=["heading"])
        btn_refresh_status = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh_status.set_tooltip_text(t("widgets/tor_relay_dialog.py:5:1"))
        btn_refresh_status.connect("clicked", lambda *_: self._refresh_status())
        header.append(self.lbl_status)
        header.append(Gtk.Box(hexpand=True))
        header.append(btn_refresh_status)
        root.append(header)
        self.lbl_fingerprint = Gtk.Label(label=t("widgets/tor_relay_dialog.py:6:1"), xalign=0, css_classes=["dim-label"], wrap=True)
        self.lbl_fingerprint.set_selectable(True)
        root.append(self.lbl_fingerprint)
        root.append(Gtk.Separator())

        # ── Formulaire ──────────────────────────────────────────────
        root.append(Gtk.Label(label=t("widgets/tor_relay_dialog.py:7:1"), css_classes=["heading"], xalign=0))

        form = Gtk.Grid(row_spacing=8, column_spacing=10)
        root.append(form)

        row = 0
        form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:8:1"), xalign=0), 0, row, 1, 1)
        self.entry_nickname = Gtk.Entry(placeholder_text=t("widgets/tor_relay_dialog.py:9:1"))
        self.entry_nickname.set_hexpand(True)
        form.attach(self.entry_nickname, 1, row, 2, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:10:1"), xalign=0), 0, row, 1, 1)
        self.entry_contact = Gtk.Entry(placeholder_text=t("widgets/tor_relay_dialog.py:11:1"))
        self.entry_contact.set_hexpand(True)
        form.attach(self.entry_contact, 1, row, 2, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:12:1"), xalign=0), 0, row, 1, 1)
        self.entry_orport = Gtk.Entry(text="9001")
        form.attach(self.entry_orport, 1, row, 1, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:13:1"), xalign=0), 0, row, 1, 1)
        self.combo_type = Gtk.DropDown.new_from_strings([
            t("widgets/tor_relay_dialog.py:14:1"),
            t("widgets/tor_relay_dialog.py:15:1"),
            t("widgets/tor_relay_dialog.py:16:1"),
        ])
        self.combo_type.connect("notify::selected", self._on_type_changed)
        form.attach(self.combo_type, 1, row, 2, 1)

        row += 1
        self.lbl_exit_policy_title = Gtk.Label(label=t("widgets/tor_relay_dialog.py:17:1"), xalign=0)
        form.attach(self.lbl_exit_policy_title, 0, row, 1, 1)
        self.combo_exit_policy = Gtk.DropDown.new_from_strings([
            t("widgets/tor_relay_dialog.py:18:1"),
            t("widgets/tor_relay_dialog.py:19:1"),
        ])
        self.combo_exit_policy.connect("notify::selected", self._on_exit_policy_changed)
        form.attach(self.combo_exit_policy, 1, row, 2, 1)

        row += 1
        self.lbl_exit_policy_hint = Gtk.Label(
            label=t("widgets/tor_relay_dialog.py:20:1"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        )
        form.attach(self.lbl_exit_policy_hint, 1, row, 2, 1)

        row += 1
        form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:21:1"), xalign=0), 0, row, 1, 1)
        bw_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_bw_rate = Gtk.Entry(placeholder_text=t("widgets/tor_relay_dialog.py:22:1"))
        self.entry_bw_rate.set_hexpand(True)
        self.entry_bw_burst = Gtk.Entry(placeholder_text=t("widgets/tor_relay_dialog.py:23:1"))
        self.entry_bw_burst.set_hexpand(True)
        bw_box.append(self.entry_bw_rate); bw_box.append(self.entry_bw_burst)
        form.attach(bw_box, 1, row, 2, 1)

        row += 1
        self.switch_dirport = Gtk.Switch(active=False, halign=Gtk.Align.START)
        form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:24:1"), xalign=0), 0, row, 1, 1)
        form.attach(self.switch_dirport, 1, row, 1, 1)
        self.entry_dirport = Gtk.Entry(text="9030")
        self.switch_dirport.bind_property("active", self.entry_dirport, "sensitive", 0)
        form.attach(self.entry_dirport, 2, row, 1, 1)

        self._on_type_changed(self.combo_type, None)
        self._on_exit_policy_changed(self.combo_exit_policy, None)

        row += 1
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        btn_create = Gtk.Button( css_classes=["ctrl-btn-tor-start"], icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/tor_relay_dialog.py:25:1"))
        btn_create.connect("clicked", lambda *_: self._create_or_update_relay())
        btn_delete = Gtk.Button( css_classes=["destructive-action"], icon_name="user-trash-symbolic")
        btn_delete.set_tooltip_text(t("widgets/tor_relay_dialog.py:26:1"))
        btn_delete.connect("clicked", lambda *_: self._delete_relay())
        btn_box.append(btn_create); btn_box.append(btn_delete)
        form.attach(btn_box, 1, row, 2, 1)

        root.append(Gtk.Separator())

        # ── Journal ──────────────────────────────────────────────────
        root.append(Gtk.Label(label=t("widgets/tor_relay_dialog.py:27:1"), xalign=0, css_classes=["dim-label"]))
        log_scroll = Gtk.ScrolledWindow()
        log_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        log_scroll.set_size_request(-1, 130)
        self.log_view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.log_buf = self.log_view.get_buffer()
        log_scroll.set_child(self.log_view)
        root.append(log_scroll)

        GLib.idle_add(self._refresh_status)
        GLib.idle_add(self._load_existing_relay)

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

    def _on_type_changed(self, combo, _pspec):
        idx = combo.get_selected()  # 0 = non-sortie, 1 = exit, 2 = pont
        is_exit = (idx == 1)
        self.lbl_exit_policy_title.set_visible(is_exit)
        self.combo_exit_policy.set_visible(is_exit)
        self.lbl_exit_policy_hint.set_visible(is_exit)

    def _on_exit_policy_changed(self, combo, _pspec):
        idx = combo.get_selected()
        self.lbl_exit_policy_hint.set_text(
            t("widgets/tor_relay_dialog.py:28:1") if idx == 0 else t("widgets/tor_relay_dialog.py:29:1")
        )

    # ══════════════════════════════════════════════════════════════════
    # Statut Tor / fingerprint
    # ══════════════════════════════════════════════════════════════════

    def _refresh_status(self):
        def thread():
            try:
                status = subprocess.run(["systemctl", "is-active", "tor"],
                                         capture_output=True, text=True).stdout.strip()
            except Exception:
                status = "?"
            active = (status == "active")
            text = t("widgets/tor_relay_dialog.py:30:1") if active else tf("widgets/tor_relay_dialog.py:31:1", status or "inactif")
            GLib.idle_add(lambda: self.lbl_status.set_text(text))

            fp_text = t("widgets/tor_relay_dialog.py:32:1")
            try:
                proc = _run_privileged(["cat", FINGERPRINT_PATH], log_cb=self._append_log, timeout=8)
                if proc.returncode == 0 and proc.stdout.strip():
                    fp_line = proc.stdout.strip()
                    parts = fp_line.split()
                    fp = parts[-1] if parts else fp_line
                    fp_text = tf("widgets/tor_relay_dialog.py:33:1", fp_line, fp)
            except Exception:
                signaler_erreur()
            GLib.idle_add(lambda: self.lbl_fingerprint.set_text(fp_text))
        threading.Thread(target=thread, daemon=True).start()
        return False

    # ══════════════════════════════════════════════════════════════════
    # Lecture de la config existante
    # ══════════════════════════════════════════════════════════════════

    def _load_existing_relay(self):
        def thread():
            torrc_text = _read_torrc_sync(self._append_log)
            info = _parse_relay_block(torrc_text) if torrc_text else None
            if info:
                GLib.idle_add(lambda: self._apply_existing(info))
        threading.Thread(target=thread, daemon=True).start()
        return False

    def _apply_existing(self, info: dict):
        if info.get("nickname"):
            self.entry_nickname.set_text(info["nickname"])
        if info.get("contact"):
            self.entry_contact.set_text(info["contact"])
        if info.get("orport"):
            self.entry_orport.set_text(info["orport"])
        if info.get("dirport"):
            self.switch_dirport.set_active(True)
            self.entry_dirport.set_text(info["dirport"])
        if info.get("bridge"):
            self.combo_type.set_selected(2)
        elif info.get("exit_relay") == "1":
            self.combo_type.set_selected(1)
        else:
            self.combo_type.set_selected(0)
        self._append_log(t("widgets/tor_relay_dialog.py:34:1"))

    # ══════════════════════════════════════════════════════════════════
    # Création / mise à jour
    # ══════════════════════════════════════════════════════════════════

    def _build_block(self) -> str | None:
        nickname = self.entry_nickname.get_text().strip()
        if not nickname or not re.fullmatch(r"[A-Za-z0-9]{1,19}", nickname):
            self.show_toast(t("widgets/tor_relay_dialog.py:35:1"))
            return None

        orport = self.entry_orport.get_text().strip()
        if not orport.isdigit():
            self.show_toast(t("widgets/tor_relay_dialog.py:36:1"))
            return None

        contact = self.entry_contact.get_text().strip()
        idx_type = self.combo_type.get_selected()
        is_exit = (idx_type == 1)
        is_bridge = (idx_type == 2)

        lines = [RELAY_BEGIN, f"ORPort {orport}", f"Nickname {nickname}"]
        if contact:
            lines.append(f"ContactInfo {contact}")
        lines.append(f"ExitRelay {1 if is_exit else 0}")
        if is_exit:
            idx_policy = self.combo_exit_policy.get_selected()
            if idx_policy == 1:
                lines.append(_reduced_exit_policy_lines())
            else:
                lines.append("ExitPolicy reject *:*")
        else:
            lines.append("ExitPolicy reject *:*")

        rate = self.entry_bw_rate.get_text().strip()
        burst = self.entry_bw_burst.get_text().strip()
        if rate.isdigit():
            lines.append(f"RelayBandwidthRate {rate} KBytes")
        if burst.isdigit():
            lines.append(f"RelayBandwidthBurst {burst} KBytes")

        if self.switch_dirport.get_active():
            dirport = self.entry_dirport.get_text().strip() or "9030"
            if dirport.isdigit():
                lines.append(f"DirPort {dirport}")

        if is_bridge:
            lines.append("BridgeRelay 1")
            lines.append("PublishServerDescriptor bridge")

        lines.append(RELAY_END)
        return "\n".join(lines)

    def _create_or_update_relay(self):
        block = self._build_block()
        if block is None:
            return
        self._append_log(t("widgets/tor_relay_dialog.py:37:1"))

        @avec_verrou_torrc
        def thread():
            torrc_text = _lire_torrc(self._append_log)
            if torrc_text is None:
                GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:38:1")))
                return
            without_old = _remove_relay_block(torrc_text)
            new_text = without_old.rstrip("\n") + "\n\n" + block + "\n"
            if not _write_torrc_sync(new_text, self._append_log):
                GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:39:1")))
                return
            try:
                proc = _run_privileged(["systemctl", "restart", "tor"], log_cb=self._append_log, timeout=60)
                self._append_log(proc.stdout + proc.stderr)
                if proc.returncode != 0:
                    GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:40:1")))
                    return
            except Exception as e:
                self._append_log(f"❌ {e}")
                return
            self._append_log(t("widgets/tor_relay_dialog.py:41:1"))
            GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:42:1")))
            GLib.idle_add(self._refresh_status)

        threading.Thread(target=thread, daemon=True).start()

    # ══════════════════════════════════════════════════════════════════
    # Suppression
    # ══════════════════════════════════════════════════════════════════

    def _delete_relay(self):
        self._append_log(t("widgets/tor_relay_dialog.py:43:1"))

        @avec_verrou_torrc
        def thread():
            torrc_text = _lire_torrc(self._append_log)
            if torrc_text is None:
                return
            new_text = _remove_relay_block(torrc_text)
            if not _write_torrc_sync(new_text, self._append_log):
                return
            try:
                proc = _run_privileged(["systemctl", "restart", "tor"], log_cb=self._append_log, timeout=60)
                self._append_log(proc.stdout + proc.stderr)
            except Exception as e:
                self._append_log(f"❌ {e}")
            GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:44:1")))
            GLib.idle_add(self._refresh_status)

        threading.Thread(target=thread, daemon=True).start()
