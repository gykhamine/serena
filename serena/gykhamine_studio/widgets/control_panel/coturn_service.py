"""coturn_service — serveur TURN/STUN des appels audio/vidéo d'Agentgy : démarrage et arrêt en UN clic.

Pensé pour un décideur non technicien : aucun fichier à éditer. Le secret est généré tout seul, l'adresse (turn:<ip>:3478) est
déduite du réseau et enregistrée dans les réglages de Studio, que Django lit (engine/appels.py). Tout est FACULTATIF : sans coturn,
les appels passent par le STUN public et la messagerie texte n'est jamais affectée."""
import os, secrets, shutil, socket, subprocess, threading, time
from pathlib import Path
from gi.repository import GLib

from ...config import work_subdir
from ...ip_auto import ip_disponible
from ...database import save_config
from ...i18n import t, tf

PORT_TURN = 3478
PLAGE_RELAIS = (49152, 50151)       # 1000 ports UDP à ouvrir sur le pare-feu


def _ip_reseau():
    """Adresse de ce PC sur le réseau (aucun paquet envoyé)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def configuration_turnserver(secret, realm, journal, pidfile, port=PORT_TURN, plage=PLAGE_RELAIS, ip_externe=""):
    """Texte de turnserver.conf (pur : testable sans coturn)."""
    lignes = [f"listening-port={port}", "fingerprint", "use-auth-secret", f"static-auth-secret={secret}", f"realm={realm}",
              f"min-port={plage[0]}", f"max-port={plage[1]}", "no-cli", "no-tls", "no-dtls", "no-multicast-peers", "no-loopback-peers",
              f"log-file={journal}", f"pidfile={pidfile}", "simple-log"]
    if ip_externe:
        lignes.append(f"external-ip={ip_externe}")
    return "\n".join(lignes) + "\n"


class CoturnServiceMixin:
    """Méthodes de ControlPanel : coturn (TURN/STUN) : démarrage, arrêt."""

    def _coturn_dir(self, cfg):
        d = Path(cfg.get("coturn_dir") or work_subdir("coturn"))
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _run_coturn_start(self, *_):
        cfg = self.get_config()
        self.terminal._log(t("widgets/control_panel/coturn_service.py:r:48:27"))

        def _thread():
            log = lambda m: GLib.idle_add(self.terminal._log, m)
            try:
                binaire = shutil.which("turnserver")
                if not binaire:
                    log(t("widgets/control_panel/coturn_service.py:r:55:24"))
                    log(t("widgets/control_panel/coturn_service.py:r:56:24"))
                    GLib.idle_add(self._set_dot, "coturn", False); GLib.idle_add(self.show_toast, t("widgets/control_panel/coturn_service.py:r:58:98"))
                    return
                dossier = self._coturn_dir(cfg)
                conf, journal, pid = dossier / "turnserver.conf", dossier / "turnserver.log", dossier / "turnserver.pid"
                nouveau = dict(cfg)
                secret = str(cfg.get("turn_secret") or "").strip() or secrets.token_hex(24)
                ip = ip_disponible()
                # turn_urls / stun_urls vides = « auto » : Django prend l'adresse par laquelle le client est arrivé (suit l'IP).
                urls = str(cfg.get("turn_urls") or "").strip() or f"auto ({ip}:{PORT_TURN})"
                nouveau["turn_secret"] = secret
                conf.write_text(configuration_turnserver(secret, str(cfg.get("turn_realm") or "gykhamine"), journal, pid,
                                                         ip_externe=str(cfg.get("turn_external_ip") or "").strip()), encoding="utf-8")
                os.chmod(conf, 0o600)
                subprocess.run(["pkill", "-F", str(pid)], capture_output=True)          # relance propre si déjà lancé
                cmd = [binaire, "-c", str(conf), "--daemon"]
                log(t("widgets/control_panel/coturn_service.py:r:72:20") + " ".join(cmd))
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                if r.returncode == 0:
                    save_config(nouveau)       # Django lit ces réglages (lecture seule) : rien d'autre à configurer
                    GLib.idle_add(self._set_dot, "coturn", True); GLib.idle_add(self.show_toast, t("widgets/control_panel/coturn_service.py:r:77:97"))
                    log(f"=== READY : {urls} ===")
                    log(tf("widgets/control_panel/coturn_service.py:r:78:24", PORT_TURN, PLAGE_RELAIS[0], PLAGE_RELAIS[1]))
                else:
                    GLib.idle_add(self._set_dot, "coturn", False); GLib.idle_add(self.show_toast, t("widgets/control_panel/coturn_service.py:r:81:98"))
                    log("❌ " + ((r.stderr or r.stdout or "coturn n'a pas démarré").strip().splitlines() or ["erreur inconnue"])[-1][:200])
            except Exception as e:
                GLib.idle_add(self._set_dot, "coturn", False); log(f"❌ Exception: {e}")
        threading.Thread(target=_thread, daemon=True).start()

    def _run_coturn_stop(self, *_):
        cfg = self.get_config()
        self.terminal._log(t("widgets/control_panel/coturn_service.py:r:88:27"))

        def _thread():
            try:
                pid = Path(cfg.get("coturn_dir") or work_subdir("coturn")) / "turnserver.pid"
                alive = lambda: self._pgrep_alive("-x", "turnserver")
                if pid.is_file(): subprocess.run(["pkill", "-F", str(pid)], capture_output=True, timeout=10); time.sleep(1)
                if alive(): self._pkill_escalade("turnserver", alive)
                still = alive()
                GLib.idle_add(self._set_dot, "coturn", still)
                if still:
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/coturn_service.py:r:100:51"))
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/coturn_service.py:r:101:54"))
                else:
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/coturn_service.py:r:103:51"))
                    GLib.idle_add(self.terminal._log, "=== STOPPED ===")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        threading.Thread(target=_thread, daemon=True).start()
