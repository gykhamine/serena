"""nfs_server — NFS : serveur, client, authentification.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from ...i18n import t
from ...ip_auto import est_auto, reseau_24
import os, subprocess, threading, shutil, json, tempfile, time, socket, hashlib, hmac, ipaddress, random
from pathlib import Path
import gi
from ...i18n import t
from gi.repository import GLib
from ...config import global_log, work_subdir
from ...net_dualstack import open_tcp_listeners, accept_any, normalize_ip, ban_key, hostport, is_all_interfaces, parse_networks
from ...i18n import tf


class NfsServerMixin:
    """Méthodes de ControlPanel : NFS : serveur, client, authentification."""

    def _run_nfs_server_start(self, *_):
        cfg = self.get_config()
        export_dir = cfg.get("nfs_export_dir", str(work_subdir("nfs", "export")))
        mode = cfg.get("nfs_server_mode", "auto")
        if mode in ("auto", "") or (mode == "network" and est_auto(cfg.get("nfs_lan_network", ""))):
            lan_network = reseau_24()      # défaut : suit l'adresse IP disponible (127.0.0.1 si aucun réseau)
            self.terminal._log(tf("widgets/control_panel/nfs_server.py:r:24:31", lan_network))
        elif mode == "network":
            lan_network = cfg.get("nfs_lan_network", "").strip()
            if not lan_network:
                self.show_toast(t("widgets/control_panel/nfs_server.py:22:33"))
                self.terminal._log(t("widgets/control_panel/nfs_server.py:r:29:35"))
                return
        else:
            lan_network = "127.0.0.1"
        
        self.terminal._log(t("widgets/control_panel/nfs_server.py:r:34:27"))
        
        def _thread():
            try:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:39:50", export_dir))
                # Création du dossier (si possible)
                try:
                    os.makedirs(export_dir, exist_ok=True)
                except Exception as e:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:44:54", e))
                
                # Tentative de chmod, mais on ignore l'erreur si c'est un système de fichiers non-Linux (NTFS/exFAT)
                try:
                    subprocess.run(["chmod", "777", export_dir], check=True)
                except subprocess.CalledProcessError:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_server.py:r:50:54"))
                
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_server.py:r:52:50"))
                exports_path = "/etc/exports"
                try:
                    with open(exports_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                except FileNotFoundError:
                    lines = []
                
                # Nettoyer les anciennes entrées Gykhamine
                lines = [l for l in lines if not l.strip().startswith("# --- Gykhamine NFS ---") and not l.strip().startswith(export_dir)]
                
                # « Réseau autorisé » peut lister plusieurs réseaux (IPv4 et/ou IPv6) séparés par des virgules.
                # nfsd (noyau) écoute déjà en IPv4+IPv6 ; /etc/exports reçoit ici les réseaux IPv4 (format
                # historique, éprouvé). Les réseaux IPv6 ne sont pas ajoutés automatiquement : signalés ci-dessous.
                _nets = [n.strip() for n in lan_network.replace(";", ",").split(",") if n.strip()]
                _v4 = [n for n in _nets if ":" not in n]
                _v6 = [n for n in _nets if ":" in n]
                if _v4 and _v6:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:70:54", ', '.join(_v6)))
                _clients = " ".join(f"{n}(rw,sync,no_subtree_check,no_root_squash)" for n in (_v4 or _nets))
                new_entry = f"# --- Gykhamine NFS ---\n{export_dir} {_clients}\n"
                lines.append(new_entry)
                content = "".join(lines)
                
                # Écriture avec SUDO
                proc = self._sudo_run(["sudo", "tee", exports_path], input=content, text=True, capture_output=True)
                if proc.returncode != 0:
                    raise Exception(tf("widgets/control_panel/nfs_server.py:r:78:36", proc.stderr))

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_server.py:r:81:50"))
                self._sudo_run(["sudo", "exportfs", "-ra"], check=True)
                
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_server.py:r:84:50"))
                self._sudo_run(["sudo", "systemctl", "restart", "nfs-server.service"], check=True)
                
                GLib.idle_add(self._set_dot, "nfs_server", True)
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:88:47"))
                GLib.idle_add(self.terminal._log, f"=== READY : Export {export_dir} vers {lan_network} ===")
                
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self._set_dot, "nfs_server", False)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:93:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:94:47"))
            except Exception as e:
                GLib.idle_add(self._set_dot, "nfs_server", False)
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        
        fil = threading.Thread(target=_thread, daemon=True)
        fil.start()
        return fil

    def _run_nfs_server_stop(self, *_):
        cfg = self.get_config()
        export_dir = cfg.get("nfs_export_dir", str(work_subdir("nfs", "export")))
        self.terminal._log(t("widgets/control_panel/nfs_server.py:r:103:27"))
        def _thread():
            try:
                exports_path = "/etc/exports"
                try:
                    with open(exports_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    lines = [l for l in lines if not l.strip().startswith("# --- Gykhamine NFS ---") and not l.strip().startswith(export_dir)]
                    content = "".join(lines)
                    _r = self._priv(["tee", exports_path], input_text=content)
                    if _r.returncode != 0: GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:114:77", (_r.stderr or '').strip()[-200:]))
                except Exception as e:
                    global_log(tf("widgets/control_panel/nfs_server.py:log:116:31", type(e).__name__, e))
                self._priv(["exportfs", "-ra"])
                r = self._priv(["systemctl", "stop", "nfs-server.service"])
                alive = self._pgrep_alive("-x", "nfsd") or subprocess.run(["systemctl", "is-active", "--quiet", "nfs-server.service"], capture_output=True).returncode == 0
                GLib.idle_add(self._set_dot, "nfs_server", alive)
                if alive:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:122:54", (r.stderr or r.stdout or '').strip()[-300:]))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:123:51"))
                else:
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:125:51"))
                    GLib.idle_add(self.terminal._log, "=== STOPPED ===")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        fil = threading.Thread(target=_thread, daemon=True)
        fil.start()
        return fil

    def _run_nfs_client_mount(self, *_):
        cfg = self.get_config()
        server_ip = cfg.get("nfs_client_server_ip", "").strip()
        if not server_ip:
            self.show_toast(t("widgets/control_panel/nfs_server.py:113:29"))
            self.terminal._log(t("widgets/control_panel/nfs_server.py:r:135:31"))
            return
        export_dir = cfg.get("nfs_client_export_dir", "/srv/nfs")
        mount_point = cfg.get("nfs_client_mount_point", str(work_subdir("nfs", "mount")))
        self.terminal._log(t("ui.034"))
        def _thread():
            try:
                subprocess.run(["mkdir", "-p", mount_point], check=True)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:144:50", server_ip))
                ping = subprocess.run(["ping", "-c", "1", "-W", "2", server_ip], capture_output=True)
                if ping.returncode != 0:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_server.py:r:147:54"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:148:51"))
                    return
                GLib.idle_add(self.terminal._log, tf("ui2.075", server_ip, export_dir, mount_point))
                self._sudo_run(["sudo", "mount", "-t", "nfs", f"{server_ip}:{export_dir}", mount_point], check=True)
                GLib.idle_add(self._set_dot, "nfs_client", True)
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:153:47"))
                GLib.idle_add(self.terminal._log, f"=== MOUNTED : {mount_point} ===")
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self._set_dot, "nfs_client", False)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:157:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:158:47"))
            except Exception as e:
                GLib.idle_add(self._set_dot, "nfs_client", False)
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        threading.Thread(target=_thread, daemon=True).start()

    def _run_nfs_client_umount(self, *_):
        cfg = self.get_config()
        mount_point = cfg.get("nfs_client_mount_point", str(work_subdir("nfs", "mount")))
        self.terminal._log(t("widgets/control_panel/nfs_server.py:r:166:27"))
        def _thread():
            try:
                r = self._priv(["umount", "-l", mount_point])
                if r.returncode != 0: raise subprocess.CalledProcessError(r.returncode, "umount", stderr=r.stderr)
                GLib.idle_add(self._set_dot, "nfs_client", False)
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:173:47"))
                GLib.idle_add(self.terminal._log, "=== UNMOUNTED ===")
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:176:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_server.py:r:177:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        threading.Thread(target=_thread, daemon=True).start()

    # ── 🔁 Réplication continue NFS (socket Python pur, sans SSH/rsync) ──
    # NFS n'a pas de mécanisme de réplication natif comme le streaming
    # PostgreSQL ou le REPLICAOF Redis : on obtient un système équivalent
    # avec un petit protocole maison au-dessus de socket — le serveur
    # principal expose son dossier d'export (listing + envoi de fichiers),
    # chaque redondant s'y connecte en TCP et se resynchronise à intervalle
    # régulier (fichiers ajoutés/modifiés téléchargés, fichiers disparus
    # supprimés localement — équivalent d'un rsync --delete, en pur Python).

    def _nfs_repl_marker_path(self, export_dir):
        return os.path.join(export_dir, ".gykhamine_nfs_repl_last_sync")

    def _nfs_repl_allowed_network(self, cfg, bind_host):
        """Réseau autorisé à se connecter au serveur de réplication NFS,
        réutilisant le champ « Réseau autorisé » déjà utilisé pour l'export
        NFS classique. None ⇒ pas de filtrage (mode local, aucun risque
        réseau) ou champ non renseigné (pas de restriction supplémentaire)."""
        if not is_all_interfaces(bind_host):
            return None
        lan_network = str(cfg.get("nfs_lan_network", "") or "").strip()
        if not lan_network:
            return None
        try:
            return parse_networks(lan_network)  # IPv4 et/ou IPv6, séparés par des virgules
        except ValueError:
            GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:207:46", lan_network))
            return None

    # -- Anti brute-force sur l'authentification de réplication -------------

    def _nfsd_cleanup_auth_state(self, now=None):
        """Purge les entrées périmées de _nfsd_auth_failures/_nfsd_banned_ips
        et remet à zéro le compteur de bans d'une IP qui s'est bien tenue
        longtemps — sans ce nettoyage, ces dicts grossiraient indéfiniment
        sur un serveur exposé longtemps à des tentatives dispersées. Appelé
        au fil de l'eau (pas de thread dédié) à chaque tentative de
        connexion, mais au plus une fois par minute."""
        if now is None:
            now = time.time()
        if now - self._nfsd_auth_last_cleanup < 60.0:
            return
        self._nfsd_auth_last_cleanup = now
        window = 60.0
        for ip in [ip for ip, attempts in self._nfsd_auth_failures.items() if not attempts or now - attempts[-1] >= window]:
            self._nfsd_auth_failures.pop(ip, None)
        for ip in [ip for ip, until in self._nfsd_banned_ips.items() if now >= until]:
            self._nfsd_banned_ips.pop(ip, None)
        # Une IP qui n'a plus été bannie depuis longtemps (1h) repart avec un
        # compteur d'escalade à zéro plutôt que de rester punie indéfiniment
        # pour une faute ancienne.
        stale_reset = 3600.0
        for ip in list(self._nfsd_ban_count.keys()):
            if ip not in self._nfsd_banned_ips and ip not in self._nfsd_auth_failures:
                self._nfsd_ban_count.pop(ip, None)

    def _nfsd_is_banned(self, ip):
        ip = ban_key(ip)
        self._nfsd_cleanup_auth_state()
        until = self._nfsd_banned_ips.get(ip)
        if until is None:
            return False
        if time.time() >= until:
            self._nfsd_banned_ips.pop(ip, None)
            return False
        return True

    def _nfsd_register_auth_failure(self, ip):
        ip = ban_key(ip)  # IPv4 telle quelle, IPv6 → préfixe /64
        now = time.time()
        self._nfsd_cleanup_auth_state(now)
        window = 60.0
        max_failures = 5
        base_ban_seconds = 300.0
        max_ban_seconds = 3600.0  # plafond 1h même pour un récidiviste
        attempts = [t for t in self._nfsd_auth_failures.get(ip, []) if now - t < window]
        attempts.append(now)
        self._nfsd_auth_failures[ip] = attempts
        if len(attempts) >= max_failures:
            # Bannissement progressif : chaque nouveau ban de la même IP double
            # la durée du précédent (300s, 600s, 1200s, ... plafonné à 1h),
            # au lieu d'une punition fixe qu'un attaquant patient peut
            # simplement attendre indéfiniment.
            ban_index = self._nfsd_ban_count.get(ip, 0)
            ban_seconds = min(base_ban_seconds * (2 ** ban_index), max_ban_seconds)
            self._nfsd_ban_count[ip] = ban_index + 1
            self._nfsd_banned_ips[ip] = now + ban_seconds
            self._nfsd_auth_failures.pop(ip, None)
            GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:269:46", ip, int(ban_seconds), ban_index + 1, max_failures))

    def _nfsd_register_auth_success(self, ip):
        self._nfsd_auth_failures.pop(ban_key(ip), None)

    # -- Côté serveur (instance principale) --------------------------------

    def _nfsd_handle_client(self, conn, export_dir, password, peer_ip="?"):
        try:
            # Timeout court pour l'échange de contrôle (AUTH/LIST/commandes) ;
            # élargi ensuite juste pour le transfert de fichiers (GET), qui
            # peut légitimement prendre plus de temps sur un gros fichier ou
            # un lien lent.
            conn.settimeout(30)
            f = conn.makefile("rwb")

            # -- Authentification obligatoire avant toute commande --
            auth_line = f.readline()
            auth_cmd = auth_line.decode("utf-8", "replace").strip() if auth_line else ""
            client_password = auth_cmd[5:] if auth_cmd.startswith("AUTH ") else ""
            # hmac.compare_digest plutôt que != : comparaison à temps constant,
            # pour ne pas laisser un attaquant deviner le mot de passe caractère
            # par caractère via le temps de réponse.
            if password and not hmac.compare_digest(client_password, password):
                f.write(b"ERR auth\n")
                f.flush()
                self._nfsd_register_auth_failure(peer_ip)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:296:50", peer_ip))
                return
            if password:
                self._nfsd_register_auth_success(peer_ip)
            f.write(b"OK\n")
            f.flush()

            while True:
                line = f.readline()
                if not line:
                    break
                cmd = line.decode("utf-8", "replace").strip()
                if not cmd:
                    continue
                if cmd == "LIST":
                    listing = {}
                    dirs = []
                    for root, _dirs, files in os.walk(export_dir):
                        rel_root = os.path.relpath(root, export_dir)
                        if rel_root != ".":
                            dirs.append(rel_root.replace(os.sep, "/"))
                        for name in files:
                            full = os.path.join(root, name)
                            if os.path.basename(full) == os.path.basename(self._nfs_repl_marker_path(export_dir)):
                                continue
                            rel = os.path.relpath(full, export_dir).replace(os.sep, "/")
                            try:
                                st = os.stat(full)
                                listing[rel] = [st.st_size, st.st_mtime_ns]
                            except OSError:
                                signaler_erreur()
                    payload = json.dumps({"files": listing, "dirs": dirs}).encode("utf-8")
                    f.write((str(len(payload)) + "\n").encode("utf-8"))
                    f.write(payload)
                    f.flush()
                elif cmd.startswith("GET "):
                    rel = cmd[4:]
                    full = os.path.join(export_dir, rel.replace("/", os.sep))
                    if os.path.isfile(full) and os.path.commonpath([os.path.abspath(full), os.path.abspath(export_dir)]) == os.path.abspath(export_dir):
                        # Snapshot dans un fichier temporaire avant l'envoi : la taille
                        # annoncée au client correspond exactement à ce qui sera transmis
                        # même si le fichier source est modifié pendant l'opération
                        # (évite un désynchronisme du protocole en cas d'écriture concurrente).
                        tmp_fd, tmp_path = tempfile.mkstemp(dir=export_dir, prefix=".gykhamine_nfs_snap_")
                        try:
                            os.close(tmp_fd)
                            shutil.copyfile(full, tmp_path)
                            size = os.path.getsize(tmp_path)
                            f.write(f"OK {size}\n".encode("utf-8"))
                            f.flush()
                            conn.settimeout(120)  # élargi le temps du transfert (gros fichier / lien lent)
                            try:
                                with open(tmp_path, "rb") as fh:
                                    shutil.copyfileobj(fh, f)
                                f.flush()
                            finally:
                                conn.settimeout(30)  # revient au timeout de contrôle pour la commande suivante
                        finally:
                            try:
                                os.remove(tmp_path)
                            except OSError:
                                signaler_erreur()
                    else:
                        f.write(b"ERR 0\n")
                        f.flush()
                elif cmd.startswith("HASH "):
                    rel = cmd[5:]
                    full = os.path.join(export_dir, rel.replace("/", os.sep))
                    if os.path.isfile(full) and os.path.commonpath([os.path.abspath(full), os.path.abspath(export_dir)]) == os.path.abspath(export_dir):
                        try:
                            h = hashlib.sha256()
                            with open(full, "rb") as fh:
                                for chunk in iter(lambda: fh.read(262144), b""):
                                    h.update(chunk)
                            f.write(f"OK {h.hexdigest()}\n".encode("utf-8"))
                        except OSError:
                            f.write(b"ERR 0\n")
                    else:
                        f.write(b"ERR 0\n")
                    f.flush()
                elif cmd == "QUIT":
                    break
        except Exception as e:
            global_log(tf("widgets/control_panel/nfs_server.py:log:379:23", type(e).__name__, e))
        finally:
            try:
                conn.close()
            except Exception:
                signaler_erreur()

    def _nfsd_serve_loop(self, export_dir, host, port, stop_event, password="", allowed_network=None):
        # Double pile IPv4 + IPv6 (voir net_dualstack) : « 0.0.0.0 » → socket "::" acceptant les deux,
        # « 127.0.0.1 » → 127.0.0.1 ET ::1. Plusieurs sockets d'écoute possibles → accept_any().
        try:
            listeners = open_tcp_listeners(host, port, backlog=5, timeout=1.0)
        except Exception as e:
            GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:392:46", host, port, e))
            self._nfsd_stop_event = None
            return
        bound = ", ".join(hostport(s_.getsockname()[0], port) for s_ in listeners)
        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:396:42", bound))
        while not stop_event.is_set():
            try:
                got = accept_any(listeners, 1.0)
            except (OSError, ValueError) as e:
                if stop_event.is_set():
                    break
                # Erreur inattendue (ex: trop de descripteurs ouverts) : on logue et on
                # continue plutôt que d'arrêter tout le serveur pour un incident ponctuel.
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:405:50", e))
                time.sleep(0.5)
                continue
            if got is None:
                continue
            conn, addr = got
            # Un client IPv4 arrive en ::ffff:a.b.c.d sur un socket double pile : on le ramène à a.b.c.d
            # (sinon filtrage « réseau autorisé » et bannissements ne le reconnaîtraient jamais).
            peer_ip = normalize_ip(addr[0]) if addr else "?"
            if self._nfsd_is_banned(peer_ip):
                try:
                    conn.close()
                except Exception:
                    signaler_erreur()
                continue
            if allowed_network is not None:
                try:
                    if ipaddress.ip_address(peer_ip) not in allowed_network:
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:423:58", peer_ip, allowed_network))
                        conn.close()
                        continue
                except ValueError:
                    conn.close()
                    continue
            threading.Thread(target=self._nfsd_handle_client, args=(conn, export_dir, password, peer_ip), daemon=True).start()
        for s_ in listeners:
            try:
                s_.close()
            except Exception:
                signaler_erreur()
        GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_server.py:r:435:42"))


    def _nfsd_serve_loop_watchdog(self, export_dir, host, port, stop_event, password="", allowed_network=None):
        """Enveloppe _nfsd_serve_loop et la relance automatiquement (avec un
        délai croissant) si elle s'interrompt sur une exception imprévue,
        au lieu de laisser la réplication NFS mourir silencieusement."""
        attempt = 0
        while not stop_event.is_set():
            try:
                self._nfsd_serve_loop(export_dir, host, port, stop_event, password, allowed_network)
                return  # arrêt propre (stop_event déclenché à l'intérieur de la boucle)
            except Exception as e:
                attempt += 1
                # Recul exponentiel plafonné à 60s + jitter (±20%) pour éviter
                # que plusieurs instances relancées en même temps (coupure
                # électrique/réseau générale) ne retentent toutes exactement
                # à la même seconde ("effet troupeau").
                base_wait = min(5 * (2 ** min(attempt - 1, 4)), 60)
                wait_s = base_wait * random.uniform(0.8, 1.2)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_server.py:r:455:50", type(e).__name__, e, wait_s, attempt))
                stop_event.wait(wait_s)
