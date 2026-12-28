"""redis_service — Redis : demarrage, replication.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...i18n import t
from ...i18n import t
from ...ip_auto import est_auto, ip_disponible
import os, shlex, subprocess, threading, time
from pathlib import Path
import gi
from ...i18n import tf
from ...config import work_subdir
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib


def _redis_supports_optional_bind() -> bool:
    """Le préfixe « - » (adresse optionnelle : `-::1`) existe depuis Redis 6.2."""
    try:
        out = subprocess.run(["redis-server", "--version"], capture_output=True, text=True, timeout=5).stdout
        import re as _re
        m = _re.search(r"v=(\d+)\.(\d+)", out)
        return bool(m) and (int(m.group(1)), int(m.group(2))) >= (6, 2)
    except Exception:
        return False


def _redis_bind_args(redis_ip: str) -> str:
    """Valeur de `--bind` (prête pour le shell) en IPv4 + IPv6.
    Le « - » rend l'adresse IPv6 facultative : si IPv6 est désactivé sur la machine,
    Redis démarre quand même en IPv4. Redis < 6.2 : comportement historique (IPv4 seul)."""
    ip = str(redis_ip).strip()
    if est_auto(ip):   # par défaut : la boucle locale ET l'adresse disponible du PC (suit l'IP à chaque démarrage)
        return f"127.0.0.1 {ip_disponible()}"
    if not _redis_supports_optional_bind():
        return ip
    if ip in ("0.0.0.0", "*", ""):
        return "'*' '-::*'"
    if ip in ("127.0.0.1", "localhost"):
        return "127.0.0.1 -::1"
    return ip


class RedisServiceMixin:
    """Méthodes de ControlPanel : Redis : demarrage, replication."""

    def _run_redis_start(self, *_):
        cfg = self.get_config()
        redis_ip = cfg.get("redis_ip", "127.0.0.1")
        redis_port = cfg.get("redis_port", 6379)
        data_dir = cfg.get("redis_data_dir", str(work_subdir("redis", "data")))
        use_persistence = cfg.get("redis_use_persistence", True)
        
        # Note: Les variables env_path et update_env ne sont plus utilisées pour la modification
        # mais on les garde si vous voulez juste les afficher dans les logs ou pour d'autres usages futurs
        env_path = cfg.get("redis_env_path", "")
        
        self.terminal._log(t("widgets/control_panel/redis_service.py:r:56:27"))
        
        def _thread():
            try:
                # --- DÉBUT DE LA SUPPRESSION ---
                # Tout le bloc 'if update_env and env_path...' a été retiré ici.
                # Redis démarrera simplement avec les paramètres fournis.
                # --- FIN DE LA SUPPRESSION ---

                if use_persistence:
                    os.makedirs(data_dir, exist_ok=True)
                    cmd = f"redis-server --bind {_redis_bind_args(redis_ip)} --port {redis_port} --dir {shlex.quote(str(data_dir))} --appendonly yes --daemonize yes"
                else:
                    cmd = f"redis-server --bind {_redis_bind_args(redis_ip)} --port {redis_port} --daemonize yes"
                
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:71:50", cmd))
                status = subprocess.run(cmd, shell=True).returncode   # code de sortie réel (os.system rend un statut d'attente encodé)
                
                if status == 0:
                    GLib.idle_add(self._set_dot, "redis", True)
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/redis_service.py:r:76:51"))
                    GLib.idle_add(self.terminal._log, f"=== READY : {redis_ip}:{redis_port} ===")
                else:
                    GLib.idle_add(self._set_dot, "redis", False)
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/redis_service.py:r:80:51"))
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:81:54"))
            except Exception as e:
                GLib.idle_add(self._set_dot, "redis", False)
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        
        fil = threading.Thread(target=_thread, daemon=True)
        fil.start()
        return fil

    def _run_redis_stop(self, *_):
        cfg = self.get_config()
        redis_ip = cfg.get("redis_ip", "127.0.0.1")
        # Correction : S'assurer que le port est une chaîne de caractères
        redis_port = str(cfg.get("redis_port", 6379)) 
        self.terminal._log(t("widgets/control_panel/redis_service.py:r:93:27"))
        def _thread():
            try:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:96:50", redis_ip, redis_port))
                # Utilisation explicite de strings pour tous les arguments
                subprocess.run(["redis-cli", "-h", str(redis_ip), "-p", str(redis_port), "shutdown", "nosave"], capture_output=True, timeout=10)
                alive = lambda: self._pgrep_alive("-x", "redis-server")
                if alive(): self._pkill_escalade("redis-server", alive)
                still = alive()
                GLib.idle_add(self._set_dot, "redis", still)
                if still:
                    GLib.idle_add(self.show_toast, "❌ Redis toujours actif")
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:105:54"))
                else:
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/redis_service.py:r:107:51"))
                    GLib.idle_add(self.terminal._log, "=== STOPPED ===")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        fil = threading.Thread(target=_thread, daemon=True)
        fil.start()
        return fil

    def _redis_cli_base(self, cfg):
        """Args redis-cli de base pour parler à CETTE instance locale."""
        return ["redis-cli", "-h", str(cfg.get("redis_ip", "127.0.0.1") or "127.0.0.1"), "-p", str(cfg.get("redis_port", 6379))]

    def _run_redis_setup_primary(self, *_):
        """Configure CETTE instance Redis comme serveur principal pour la
        réplication continue : REPLICAOF NO ONE (au cas où elle était déjà
        réplica d'un autre serveur), puis vérifie le rôle."""
        cfg = self.get_config()
        base = self._redis_cli_base(cfg)
        password = cfg.get("redis_repl_password", "")

        self.terminal._log(t("widgets/control_panel/redis_service.py:r:125:27"))

        def _thread():
            try:
                if password:
                    subprocess.run(base + ["CONFIG", "SET", "masterauth", password], capture_output=True, text=True)
                GLib.idle_add(self.terminal._log, "▶ REPLICAOF NO ONE...")
                out = subprocess.run(base + ["REPLICAOF", "NO", "ONE"], capture_output=True, text=True)
                GLib.idle_add(self.terminal._log, f"↳ {out.stdout.strip() or out.stderr.strip()}")

                role = subprocess.run(base + ["ROLE"], capture_output=True, text=True).stdout.strip().splitlines()
                if role and role[0] == "master":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:137:54"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/redis_service.py:r:138:51"))
                else:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:140:54", role))
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:141:50"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()

    def _run_redis_setup_replica(self, *_):
        cfg = self.get_config()
        primary_host = cfg.get("redis_primary_host", "")
        primary_port = cfg.get("redis_primary_port", "6379")
        if not primary_host:
            self.show_toast(t("widgets/control_panel/redis_service.py:115:29"))
            return

        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/control_panel/redis_service.py:120:21"),
            body=tf("widgets/control_panel/redis_service.py:g:151:17", primary_host, primary_port),
        )
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t("widgets/control_panel/redis_service.py:g:155:35"))
        dlg.add_response("replica", t("ui.054"))
        dlg.set_response_appearance("replica", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def on_resp(d, response):
            d.close()
            if response == "replica":
                self._do_redis_setup_replica()

        dlg.connect("response", on_resp)
        dlg.present()

    def _do_redis_setup_replica(self):
        cfg = self.get_config()
        base = self._redis_cli_base(cfg)
        primary_host = cfg.get("redis_primary_host", "")
        primary_port = str(cfg.get("redis_primary_port", "6379"))
        password = cfg.get("redis_repl_password", "")

        self.terminal._log(tf("widgets/control_panel/redis_service.py:r:182:27", primary_host, primary_port))

        def _thread():
            try:
                if password:
                    subprocess.run(base + ["CONFIG", "SET", "masterauth", password], capture_output=True, text=True)
                GLib.idle_add(self.terminal._log, f"▶ REPLICAOF {primary_host} {primary_port}...")
                out = subprocess.run(base + ["REPLICAOF", primary_host, primary_port], capture_output=True, text=True)
                GLib.idle_add(self.terminal._log, f"↳ {out.stdout.strip() or out.stderr.strip()}")

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:192:50"))
                link_up = False
                for _ in range(20):
                    time.sleep(1)
                    info = subprocess.run(base + ["INFO", "replication"], capture_output=True, text=True).stdout
                    if "master_link_status:up" in info:
                        link_up = True
                        break

                if link_up:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:202:54"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/redis_service.py:r:203:51"))
                    GLib.idle_add(self._set_dot, "redis", True)
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:206:54"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/redis_service.py:r:207:51"))
                GLib.idle_add(self.terminal._log, "=== OK ===")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()

    def _run_redis_promote(self, *_):
        """Bascule manuelle (failover) : promeut CETTE instance réplica en
        nouveau serveur principal. Aucune bascule automatique — c'est à
        l'utilisateur de déclencher ce bouton et de repointer les autres
        réplicas/applications vers ce serveur ensuite."""
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/control_panel/redis_service.py:185:21"),
            body=t("widgets/control_panel/redis_service.py:187:17"),
        )
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t("widgets/control_panel/redis_service.py:g:219:35"))
        dlg.add_response("promote", t("ui.055"))
        dlg.set_response_appearance("promote", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def on_resp(d, response):
            d.close()
            if response == "promote":
                self._do_redis_promote()

        dlg.connect("response", on_resp)
        dlg.present()

    def _do_redis_promote(self):
        cfg = self.get_config()
        base = self._redis_cli_base(cfg)
        self.terminal._log(t("widgets/control_panel/redis_service.py:r:242:27"))

        def _thread():
            try:
                role_before = subprocess.run(base + ["ROLE"], capture_output=True, text=True).stdout.strip().splitlines()
                if role_before and role_before[0] == "master":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:248:54"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/redis_service.py:r:249:51"))
                    return

                GLib.idle_add(self.terminal._log, "▶ REPLICAOF NO ONE...")
                subprocess.run(base + ["REPLICAOF", "NO", "ONE"], capture_output=True, text=True)

                role_after = subprocess.run(base + ["ROLE"], capture_output=True, text=True).stdout.strip().splitlines()
                if role_after and role_after[0] == "master":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:257:54"))
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:258:54"))
                    GLib.idle_add(self.show_toast, "✅ Instance Redis promue en principale")
                    GLib.idle_add(self._set_dot, "redis", True)
                else:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:262:54", role_after))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/redis_service.py:r:263:51"))
                GLib.idle_add(self.terminal._log, "=== OK ===")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()

    def _show_redis_connection_info(self, *_):
        """Affiche dans le terminal les informations de connexion réplication
        Redis actuellement configurées (Settings → Redis / Réplication
        continue) : l'adresse d'écoute de CETTE instance et l'hôte principal
        que CETTE instance utiliserait pour un REPLICAOF. Champs en texte
        libre — accepte tout serveur Redis réel (IP, nom de domaine, port non
        standard), pas nécessairement une autre installation de Gykhamine
        Studio."""
        cfg = self.get_config()
        own_ip = cfg.get("redis_ip", "") or "127.0.0.1"
        own_port = cfg.get("redis_port", "") or "6379"
        primary_host = (cfg.get("redis_primary_host", "") or "").strip() or t("widgets/control_panel/redis_service.py:r:281:76")
        primary_port = cfg.get("redis_primary_port", "6379") or "6379"
        has_auth = bool(str(cfg.get("redis_repl_password", "") or "").strip())
        self.terminal._log(t("ui.056"))
        self.terminal._log(tf("widgets/control_panel/redis_service.py:r:285:27", own_ip, own_port))
        self.terminal._log(tf("widgets/control_panel/redis_service.py:r:286:27", 'configuré' if has_auth else 'aucun'))
        self.terminal._log(tf("widgets/control_panel/redis_service.py:r:287:27", primary_host, primary_port))
        self.terminal._log(t("widgets/control_panel/redis_service.py:r:288:27"))
        self.terminal._log("=== OK ===")

    def _run_redis_repl_status(self, *_):
        """État de réplication Redis à la demande : rôle (principal/réplica),
        statut coloré, et détail (réplicas connectés côté principal ; liaison
        + retard côté réplica), via INFO replication."""
        LAG_WARN_SECONDS = 10
        cfg = self.get_config()
        base = self._redis_cli_base(cfg)
        self.terminal._log(t("widgets/control_panel/redis_service.py:r:298:27"))

        def _thread():
            try:
                info_raw = subprocess.run(base + ["INFO", "replication"], capture_output=True, text=True).stdout
                info = {}
                for line in info_raw.splitlines():
                    if ":" in line and not line.startswith("#"):
                        k, _, v = line.partition(":")
                        info[k.strip()] = v.strip()

                role = info.get("role", "?")
                if role == "slave":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:311:54"))
                    link = info.get("master_link_status", "?")
                    last_io = info.get("master_last_io_seconds_ago", "-1")
                    try:
                        last_io_i = int(last_io)
                    except ValueError:
                        last_io_i = -1
                    if link != "up":
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:319:58", link))
                    elif last_io_i < 0:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:321:58"))
                    elif last_io_i > LAG_WARN_SECONDS:
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:323:58", last_io_i))
                    else:
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:325:58", last_io_i))
                    GLib.idle_add(self.terminal._log, f"📥 master_host={info.get('master_host','?')}:{info.get('master_port','?')}  |  master_repl_offset={info.get('slave_repl_offset','?')}")
                elif role == "master":
                    n_slaves = int(info.get("connected_slaves", "0") or "0")
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:329:54"))
                    if n_slaves == 0:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:331:58"))
                    else:
                        worst_lag = -1
                        master_offset = info.get("master_repl_offset", "0")
                        for i in range(n_slaves):
                            slave = info.get(f"slave{i}", "")
                            parts = dict(p.split("=") for p in slave.split(",") if "=" in p)
                            offset = parts.get("offset", "?")
                            try:
                                lag_bytes = int(master_offset) - int(offset)
                            except ValueError:
                                lag_bytes = "?"
                            GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:343:62", parts.get('ip','?'), parts.get('port','?'), parts.get('state','?'), lag_bytes))
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/redis_service.py:r:344:58", n_slaves))
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/redis_service.py:r:346:54"))
                GLib.idle_add(self.terminal._log, "=== OK ===")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()
