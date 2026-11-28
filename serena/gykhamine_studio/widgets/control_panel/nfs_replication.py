"""nfs_replication — NFS : synchronisation, replication, integrite.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from ...i18n import t
from ...i18n import t
from ...ip_auto import ip_disponible
import os, threading, json, time, socket, hashlib, random
from pathlib import Path
from datetime import datetime
import gi
from ...i18n import tf
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib
from ...config import global_log, work_subdir


class NfsReplicationMixin:
    """Méthodes de ControlPanel : NFS : synchronisation, replication, integrite."""

    # -- Côté client (instance redondante) ----------------------------------

    def _nfs_socket_sync(self, host, port, export_dir, password=""):
        try:
            # Timeout court réservé à l'établissement de la connexion TCP ;
            # élargi juste après pour le reste de l'échange (listing +
            # transferts), qui peut légitimement prendre plus de 15s sur un
            # gros fichier ou un lien lent.
            sock = socket.create_connection((host, int(port)), timeout=15)
            sock.settimeout(120)
        except Exception as e:
            return False, tf("widgets/control_panel/nfs_replication.py:r:31:26", host, port, e)
        try:
            f = sock.makefile("rwb")
            f.write(f"AUTH {password}\n".encode("utf-8"))
            f.flush()
            auth_resp = f.readline().decode("utf-8", "replace").strip()
            if auth_resp != "OK":
                return False, t("widgets/control_panel/nfs_replication.py:r:38:30")
            f.write(b"LIST\n")
            f.flush()
            size_line = f.readline().decode("utf-8", "replace").strip()
            size = int(size_line)
            payload = b""
            while len(payload) < size:
                chunk = f.read(size - len(payload))
                if not chunk:
                    break
                payload += chunk
            remote_listing = json.loads(payload.decode("utf-8"))
            remote_files = remote_listing.get("files", remote_listing)  # tolère un ancien serveur (liste plate)
            remote_dirs = remote_listing.get("dirs", [])

            # Recrée d'abord les dossiers (y compris vides) présents côté principal
            for d in remote_dirs:
                try:
                    os.makedirs(os.path.join(export_dir, d.replace("/", os.sep)), exist_ok=True)
                except OSError:
                    signaler_erreur()

            local_files = {}
            local_dirs = []
            for root, _dirs, files in os.walk(export_dir):
                rel_root = os.path.relpath(root, export_dir)
                if rel_root != ".":
                    local_dirs.append(rel_root.replace(os.sep, "/"))
                for name in files:
                    full = os.path.join(root, name)
                    if os.path.basename(full) == os.path.basename(self._nfs_repl_marker_path(export_dir)):
                        continue
                    if full.endswith(".gykhamine_nfs_tmp"):
                        continue
                    rel = os.path.relpath(full, export_dir).replace(os.sep, "/")
                    local_files[rel] = full

            # Fenêtre de grâce : un fichier local modifié il y a moins de
            # cette durée est considéré "en cours d'écriture" par un autre
            # processus (l'app Django elle-même, un upload en cours, etc.)
            # et n'est ni écrasé ni supprimé pendant CE cycle — il sera
            # réévalué au cycle suivant, une fois l'écriture locale terminée.
            # Sans ça, une réplication qui tombe pile pendant qu'un autre
            # processus écrit un fichier pourrait le remplacer ou le
            # supprimer en pleine écriture.
            write_grace_s = 2.0
            now = time.time()
            deferred = 0

            transferred = 0
            for rel, meta in remote_files.items():
                rsize, rmtime_ns = meta[0], meta[1]
                local_path = os.path.join(export_dir, rel.replace("/", os.sep))
                need = True
                if os.path.isfile(local_path):
                    st = os.stat(local_path)
                    if st.st_size == rsize and st.st_mtime_ns == rmtime_ns:
                        need = False
                    elif now - st.st_mtime < write_grace_s:
                        need = False
                        deferred += 1
                if need:
                    # Verrou par fichier : évite qu'un GET concurrent (ex. la
                    # vérification manuelle de checksums lancée pendant que la
                    # boucle automatique tourne) ne touche le même fichier
                    # local en même temps que ce transfert.
                    with self._nfs_get_file_lock(rel):
                        os.makedirs(os.path.dirname(local_path) or export_dir, exist_ok=True)
                        f.write(f"GET {rel}\n".encode("utf-8"))
                        f.flush()
                        resp = f.readline().decode("utf-8", "replace").strip()
                        if resp.startswith("OK"):
                            fsize = int(resp.split(" ", 1)[1])
                            remaining = fsize
                            # Écriture dans un fichier temporaire puis remplacement atomique :
                            # si le transfert est interrompu (réseau, arrêt), le fichier local
                            # existant (s'il y en a un) n'est jamais laissé à moitié écrit.
                            tmp_local = local_path + ".gykhamine_nfs_tmp"
                            ok_transfer = True
                            with open(tmp_local, "wb") as out:
                                while remaining > 0:
                                    chunk = f.read(min(65536, remaining))
                                    if not chunk:
                                        ok_transfer = False
                                        break
                                    out.write(chunk)
                                    remaining -= len(chunk)
                            if ok_transfer and remaining == 0:
                                try:
                                    os.utime(tmp_local, ns=(rmtime_ns, rmtime_ns))
                                except OSError:
                                    signaler_erreur()
                                os.replace(tmp_local, local_path)  # remplacement atomique (même système de fichiers)
                                transferred += 1
                            else:
                                try:
                                    os.remove(tmp_local)
                                except OSError:
                                    signaler_erreur()
                local_files.pop(rel, None)

            # Supprime localement ce qui n'existe plus côté principal (équivalent --delete),
            # sauf un fichier tombé dans la fenêtre de grâce ci-dessus (en cours d'écriture
            # locale probable) — il sera réévalué au cycle suivant plutôt que supprimé ici.
            deleted = 0
            for _rel, full in local_files.items():
                try:
                    if now - os.stat(full).st_mtime < write_grace_s:
                        deferred += 1
                        continue
                    os.remove(full)
                    deleted += 1
                except OSError:
                    signaler_erreur()

            # Supprime les dossiers locaux qui n'existent plus côté principal,
            # des plus profonds vers les plus superficiels (échoue silencieusement
            # si un dossier n'est pas vide, par sécurité)
            remote_dirs_set = set(remote_dirs)
            for d in sorted(local_dirs, key=lambda p: p.count("/"), reverse=True):
                if d not in remote_dirs_set:
                    try:
                        os.rmdir(os.path.join(export_dir, d.replace("/", os.sep)))
                    except OSError:
                        signaler_erreur()

            try:
                f.write(b"QUIT\n")
                f.flush()
            except Exception:
                signaler_erreur()
            suffix = tf("widgets/control_panel/nfs_replication.py:r:169:21", deferred) if deferred else ""
            return True, tf("widgets/control_panel/nfs_replication.py:r:170:25", transferred, deleted, suffix)
        except Exception as e:
            return False, str(e)
        finally:
            try:
                sock.close()
            except Exception:
                signaler_erreur()

    def _nfs_get_file_lock(self, rel_path):
        """Retourne (en la créant si besoin) le verrou dédié à `rel_path`,
        pour sérialiser tout accès concurrent à CE fichier précis entre
        plusieurs opérations socket (sync auto, vérification manuelle...)
        exécutées par cette même instance — sans bloquer inutilement les
        transferts de fichiers différents entre eux. Les verrous eux-mêmes
        sont nettoyés périodiquement pour ne pas grossir indéfiniment sur
        un gros dossier synchronisé longtemps."""
        with self._nfs_write_locks_guard:
            if len(self._nfs_write_locks) > 2000:
                # Nettoyage grossier mais sûr : ne retire que les verrous non
                # actuellement détenus (locked() False), jamais un verrou en
                # cours d'utilisation.
                for k in [k for k, lock in self._nfs_write_locks.items() if not lock.locked()]:
                    self._nfs_write_locks.pop(k, None)
            lock = self._nfs_write_locks.get(rel_path)
            if lock is None:
                lock = threading.Lock()
                self._nfs_write_locks[rel_path] = lock
            return lock

    def _nfs_socket_verify_checksums(self, host, port, export_dir, password=""):
        """Vérification à la demande (plus coûteuse, pas exécutée à chaque
        synchronisation automatique) : pour les fichiers que taille+date
        considèrent comme identiques, compare en plus un vrai checksum
        SHA-256 calculé des deux côtés, afin de détecter le cas résiduel
        d'un fichier modifié avec une taille et un horodatage identiques."""
        try:
            sock = socket.create_connection((host, int(port)), timeout=15)
            sock.settimeout(120)
        except Exception as e:
            return False, tf("widgets/control_panel/nfs_replication.py:r:210:26", host, port, e), []
        try:
            f = sock.makefile("rwb")
            f.write(f"AUTH {password}\n".encode("utf-8"))
            f.flush()
            auth_resp = f.readline().decode("utf-8", "replace").strip()
            if auth_resp != "OK":
                return False, t("widgets/control_panel/nfs_replication.py:r:217:30"), []
            f.write(b"LIST\n")
            f.flush()
            size_line = f.readline().decode("utf-8", "replace").strip()
            size = int(size_line)
            payload = b""
            while len(payload) < size:
                chunk = f.read(size - len(payload))
                if not chunk:
                    break
                payload += chunk
            remote_listing = json.loads(payload.decode("utf-8"))
            remote_files = remote_listing.get("files", remote_listing)

            mismatches = []
            checked = 0
            for rel, meta in remote_files.items():
                rsize, rmtime_ns = meta[0], meta[1]
                local_path = os.path.join(export_dir, rel.replace("/", os.sep))
                if not os.path.isfile(local_path):
                    continue
                st = os.stat(local_path)
                if st.st_size != rsize or st.st_mtime_ns != rmtime_ns:
                    continue  # déjà considéré comme différent par la sync normale
                f.write(f"HASH {rel}\n".encode("utf-8"))
                f.flush()
                resp = f.readline().decode("utf-8", "replace").strip()
                if not resp.startswith("OK"):
                    continue
                remote_hash = resp.split(" ", 1)[1]
                h = hashlib.sha256()
                try:
                    with open(local_path, "rb") as fh:
                        for chunk in iter(lambda: fh.read(262144), b""):
                            h.update(chunk)
                except OSError:
                    continue
                checked += 1
                if h.hexdigest() != remote_hash:
                    mismatches.append(rel)

            try:
                f.write(b"QUIT\n")
                f.flush()
            except Exception:
                signaler_erreur()
            return True, tf("widgets/control_panel/nfs_replication.py:r:263:25", checked, len(mismatches)), mismatches
        except Exception as e:
            return False, str(e), []
        finally:
            try:
                sock.close()
            except Exception:
                signaler_erreur()

    def _nfs_repl_loop(self, host, port, export_dir, interval, stop_event, password="", max_backoff=None, checksum_interval=None):
        marker_path = self._nfs_repl_marker_path(export_dir)
        consecutive_failures = 0
        # Plafond configurable (par défaut 15 min, contre 5 min auparavant) :
        # une panne prolongée du principal ne doit pas faire marteler le
        # réseau/les logs indéfiniment toutes les 5 minutes.
        if max_backoff is None:
            max_backoff = max(interval, 900)
        # Vérification checksum SHA-256 automatique et périodique (par défaut
        # toutes les 30 min) : la comparaison taille+mtime de chaque cycle
        # normal est rapide mais laisse un cas résiduel (fichier modifié avec
        # taille et horodatage identiques) — ce passage plus coûteux vient le
        # couvrir sans l'exécuter à CHAQUE cycle, pour rester léger en I/O.
        if checksum_interval is None:
            checksum_interval = 1800.0
        last_checksum_check = 0.0
        while not stop_event.is_set():
            # Sérialise avec toute autre opération d'écriture sur ce même
            # export_dir (vérification manuelle de checksums, promotion...) :
            # deux opérations concurrentes pourraient sinon transférer/
            # supprimer les mêmes fichiers en parallèle et se marcher dessus.
            with self._nfs_sync_lock:
                try:
                    ok, msg = self._nfs_socket_sync(host, port, export_dir, password)
                except Exception as e:
                    # Filet de sécurité : une exception vraiment inattendue ici ne doit
                    # jamais tuer la boucle et arrêter silencieusement la réplication.
                    ok, msg = False, tf("widgets/control_panel/nfs_replication.py:v:299:37", type(e).__name__, e)
                if ok and checksum_interval > 0 and (time.time() - last_checksum_check) >= checksum_interval:
                    last_checksum_check = time.time()
                    try:
                        cok, cmsg, mismatches = self._nfs_socket_verify_checksums(host, port, export_dir, password)
                    except Exception as e:
                        cok, cmsg, mismatches = False, tf("widgets/control_panel/nfs_replication.py:v:305:55", type(e).__name__, e), []
                    if cok:
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:307:58", cmsg))
                        if mismatches:
                            shown = ", ".join(mismatches[:10]) + ("…" if len(mismatches) > 10 else "")
                            GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:310:62", shown))
                            for rel in mismatches:
                                try:
                                    with self._nfs_get_file_lock(rel):
                                        os.remove(os.path.join(export_dir, rel.replace("/", os.sep)))
                                except OSError:
                                    signaler_erreur()
                            try:
                                self._nfs_socket_sync(host, port, export_dir, password)
                            except Exception:
                                signaler_erreur()
                    else:
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:322:58", cmsg))
            if ok:
                consecutive_failures = 0
                try:
                    with open(marker_path, "w", encoding="utf-8") as fp:
                        fp.write(datetime.now().isoformat())
                except Exception as e:
                    global_log(tf("widgets/control_panel/nfs_replication.py:log:329:31", type(e).__name__, e))
                GLib.idle_add(self.terminal._log, f"🔁 Synchronisation NFS OK ({datetime.now().strftime('%H:%M:%S')}) — {msg}")
                wait_s = interval
            else:
                consecutive_failures += 1
                # Recul exponentiel après des échecs répétés (ex: principal injoignable
                # un moment), avec jitter (±20%) pour désynchroniser plusieurs replicas
                # qui échoueraient en même temps et éviter qu'ils ne retentent tous à
                # l'unisson ("effet troupeau" au retour du réseau).
                base_wait = min(interval * (2 ** min(consecutive_failures, 8)), max_backoff)
                wait_s = base_wait * random.uniform(0.8, 1.2)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:340:50", consecutive_failures, msg, wait_s))
            stop_event.wait(wait_s)
        GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_replication.py:r:342:42"))

    def _run_nfs_setup_primary(self, *_):
        """Configure CETTE instance NFS comme serveur principal : arrête une
        éventuelle boucle de réplication entrante (au cas où elle était déjà
        redondante d'un autre serveur), puis démarre le serveur de
        réplication (socket Python) qui sert le dossier d'export."""
        cfg = self.get_config()
        export_dir = cfg.get("nfs_export_dir", str(work_subdir("nfs", "export")))
        bind_host = ip_disponible() if cfg.get("nfs_server_mode", "auto") in ("auto", "") else ("0.0.0.0" if cfg.get("nfs_server_mode") == "network" else "127.0.0.1")   # auto : suit l'IP
        password = str(cfg.get("nfs_repl_password", "") or "").strip()
        try:
            port = int(cfg.get("nfs_repl_port", 9099) or 9099)
        except (TypeError, ValueError):
            port = 9099
        self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:357:27"))
        if not password:
            GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_replication.py:r:359:46"))
        allowed_network = self._nfs_repl_allowed_network(cfg, bind_host)
        if bind_host == "0.0.0.0" and allowed_network is None:
            GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_replication.py:r:362:46"))

        def _thread():
            try:
                if self._nfs_repl_stop_event is not None:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_replication.py:r:367:54"))
                    self._nfs_repl_stop_event.set()
                    self._nfs_repl_stop_event = None
                    self._nfs_repl_thread = None
                try:
                    os.makedirs(export_dir, exist_ok=True)
                except Exception as e:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:374:54", e))

                if self._nfsd_stop_event is not None:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_replication.py:r:377:54"))
                    self._nfsd_stop_event.set()
                    self._nfsd_stop_event = None
                    self._nfsd_thread = None

                stop_event = threading.Event()
                self._nfsd_stop_event = stop_event
                self._nfsd_thread = threading.Thread(target=self._nfsd_serve_loop_watchdog, args=(export_dir, bind_host, port, stop_event, password, allowed_network), daemon=True)
                self._nfsd_thread.start()

                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:387:50", export_dir))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_replication.py:r:388:47"))
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_replication.py:r:389:50"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()

    def _run_nfs_setup_replica(self, *_):
        cfg = self.get_config()
        primary_host = cfg.get("nfs_primary_host", "").strip()
        if not primary_host:
            self.show_toast(t("widgets/control_panel/nfs_replication.py:395:29"))
            self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:400:31"))
            return
        port = cfg.get("nfs_repl_port", "9099")

        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/control_panel/nfs_replication.py:402:21"),
            body=tf("widgets/control_panel/nfs_replication.py:g:406:17", primary_host, port),
        )
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t("widgets/control_panel/nfs_replication.py:g:410:35"))
        dlg.add_response("replica", "Transformer en redondant")
        dlg.set_response_appearance("replica", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def on_resp(d, response):
            d.close()
            if response == "replica":
                self._do_nfs_setup_replica()

        dlg.connect("response", on_resp)
        dlg.present()

    def _do_nfs_setup_replica(self):
        cfg = self.get_config()
        export_dir = cfg.get("nfs_export_dir", str(work_subdir("nfs", "export")))
        primary_host = cfg.get("nfs_primary_host", "").strip()
        password = str(cfg.get("nfs_repl_password", "") or "").strip()
        try:
            port = int(cfg.get("nfs_repl_port", 9099) or 9099)
        except (TypeError, ValueError):
            port = 9099
        try:
            interval = max(1, int(cfg.get("nfs_repl_interval_sec", 3) or 3))
        except (TypeError, ValueError):
            interval = 3
        try:
            # 0 = désactive la vérification checksum automatique périodique
            # (repli sur la seule comparaison taille+mtime de chaque cycle).
            checksum_interval = max(0, int(cfg.get("nfs_checksum_interval_sec", 1800) or 1800))
        except (TypeError, ValueError):
            checksum_interval = 1800

        self.terminal._log(tf("widgets/control_panel/nfs_replication.py:r:444:27", primary_host, port))

        # Coupe une éventuelle boucle déjà en cours avant d'en démarrer une nouvelle
        if self._nfs_repl_stop_event is not None:
            self._nfs_repl_stop_event.set()
        stop_event = threading.Event()
        self._nfs_repl_stop_event = stop_event

        def _thread():
            try:
                os.makedirs(export_dir, exist_ok=True)
            except Exception as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:456:50", e))
            GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_replication.py:r:457:46"))
            ok, msg = self._nfs_socket_sync(primary_host, port, export_dir, password)
            if ok:
                try:
                    with open(self._nfs_repl_marker_path(export_dir), "w", encoding="utf-8") as fp:
                        fp.write(datetime.now().isoformat())
                except Exception as e:
                    global_log(tf("widgets/control_panel/nfs_replication.py:log:464:31", type(e).__name__, e))
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:465:50", msg))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_replication.py:r:466:47"))
                GLib.idle_add(self._set_dot, "nfs_server", True)
            else:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:469:50", msg))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_replication.py:r:470:47"))
            GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:471:46", interval, 'toutes les ' + str(checksum_interval) + 's' if checksum_interval else 'désactivée'))
            self._nfs_repl_loop(primary_host, port, export_dir, interval, stop_event, password, checksum_interval=checksum_interval)

        self._nfs_repl_thread = threading.Thread(target=_thread, daemon=True)
        self._nfs_repl_thread.start()

    def _run_nfs_promote(self, *_):
        """Bascule manuelle (failover) : arrête la synchronisation entrante et
        promeut CETTE copie en nouveau serveur principal (démarre à son tour
        le serveur de réplication). Aucune bascule automatique — c'est à
        l'utilisateur de déclencher ce bouton puis de repointer les clients
        NFS et les autres serveurs redondants."""
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/control_panel/nfs_replication.py:484:21"),
            body=t("widgets/control_panel/nfs_replication.py:486:17"),
        )
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t("widgets/control_panel/nfs_replication.py:g:489:35"))
        dlg.add_response("promote", "Promouvoir")
        dlg.set_response_appearance("promote", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def on_resp(d, response):
            d.close()
            if response == "promote":
                self._do_nfs_promote()

        dlg.connect("response", on_resp)
        dlg.present()

    def _do_nfs_promote(self):
        self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:504:27"))
        if self._nfs_repl_stop_event is None:
            self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:506:31"))
            self.show_toast(t("widgets/control_panel/nfs_replication.py:510:29"))
            return
        self._nfs_repl_stop_event.set()
        self._nfs_repl_stop_event = None
        self._nfs_repl_thread = None

        cfg = self.get_config()
        export_dir = cfg.get("nfs_export_dir", str(work_subdir("nfs", "export")))
        bind_host = ip_disponible() if cfg.get("nfs_server_mode", "auto") in ("auto", "") else ("0.0.0.0" if cfg.get("nfs_server_mode") == "network" else "127.0.0.1")   # auto : suit l'IP
        password = str(cfg.get("nfs_repl_password", "") or "").strip()
        try:
            port = int(cfg.get("nfs_repl_port", 9099) or 9099)
        except (TypeError, ValueError):
            port = 9099
        if self._nfsd_stop_event is not None:
            self._nfsd_stop_event.set()
        stop_event = threading.Event()
        self._nfsd_stop_event = stop_event
        allowed_network = self._nfs_repl_allowed_network(cfg, bind_host)
        self._nfsd_thread = threading.Thread(target=self._nfsd_serve_loop_watchdog, args=(export_dir, bind_host, port, stop_event, password, allowed_network), daemon=True)
        self._nfsd_thread.start()

        self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:529:27"))
        self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:530:27"))
        self.show_toast(t("widgets/control_panel/nfs_replication.py:534:25"))
        self._set_dot("nfs_server", True)
        self.terminal._log("=== OK ===")

    def _show_nfs_connection_info(self, *_):
        """Affiche dans le terminal les informations de connexion de la
        réplication NFS actuellement configurées (Settings → NFS / Réplication
        continue) : l'adresse d'écoute de CETTE instance et l'hôte principal
        qu'elle utiliserait en serveur redondant. Contrairement à PostgreSQL/
        Redis (protocoles standard, tout serveur tiers réel convient), ce canal
        de réplication est un socket Python propriétaire propre à Gykhamine
        Studio (parser du serveur de fichiers `_nfsd_serve_loop_watchdog`,
        aucune compatibilité NFS/rsync standard) : le pair doit FORCÉMENT être
        une autre installation de Serena."""
        cfg = self.get_config()
        bind_host = ip_disponible() if cfg.get("nfs_server_mode", "auto") in ("auto", "") else ("0.0.0.0" if cfg.get("nfs_server_mode") == "network" else "127.0.0.1")   # auto : suit l'IP
        try:
            port = int(cfg.get("nfs_repl_port", 9099) or 9099)
        except (TypeError, ValueError):
            port = 9099
        primary_host = cfg.get("nfs_primary_host", "").strip() or t("widgets/control_panel/nfs_replication.py:r:551:66")
        has_password = bool(str(cfg.get("nfs_repl_password", "") or "").strip())
        allowed_network = cfg.get("nfs_lan_network", "").strip() or t("widgets/control_panel/nfs_replication.py:r:553:68")
        self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:554:27"))
        self.terminal._log(tf("widgets/control_panel/nfs_replication.py:r:555:27", bind_host, port, allowed_network))
        self.terminal._log(tf("widgets/control_panel/nfs_replication.py:r:556:27", 'configuré' if has_password else 'aucun ⚠️'))
        self.terminal._log(tf("widgets/control_panel/nfs_replication.py:r:557:27", primary_host, port))
        self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:558:27"))
        self.terminal._log("=== OK ===")

    def _run_nfs_repl_status(self, *_):
        """État de réplication NFS à la demande : boucle active ou non sur
        cette instance (rôle probable), et ancienneté de la dernière
        synchronisation réussie via le fichier marqueur local."""
        LAG_WARN_SECONDS = 120
        cfg = self.get_config()
        export_dir = cfg.get("nfs_export_dir", str(work_subdir("nfs", "export")))
        marker_path = self._nfs_repl_marker_path(export_dir)
        self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:569:27"))

        age_s = None
        if os.path.isfile(marker_path):
            try:
                with open(marker_path, "r", encoding="utf-8") as fp:
                    ts = datetime.fromisoformat(fp.read().strip())
                age_s = (datetime.now() - ts).total_seconds()
            except Exception as e:
                global_log(tf("widgets/control_panel/nfs_replication.py:log:578:27", type(e).__name__, e))

        if self._nfs_repl_stop_event is not None:
            self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:581:31"))
            if age_s is None:
                self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:583:35"))
            elif age_s > LAG_WARN_SECONDS:
                self.terminal._log(tf("widgets/control_panel/nfs_replication.py:r:585:35", int(age_s)))
            else:
                self.terminal._log(tf("widgets/control_panel/nfs_replication.py:r:587:35", int(age_s)))
        else:
            server_state = "actif" if self._nfsd_stop_event is not None else "inactif"
            self.terminal._log(tf("widgets/control_panel/nfs_replication.py:r:590:31", server_state))
            if age_s is not None:
                self.terminal._log(tf("widgets/control_panel/nfs_replication.py:r:592:35", int(age_s)))
        self.terminal._log("=== OK ===")

    def _run_nfs_verify_integrity(self, *_):
        """Vérification à la demande par checksum SHA-256 : ne concerne que
        les fichiers que taille+date considèrent déjà comme synchronisés
        (voir _nfs_socket_verify_checksums). En cas de divergence, supprime
        la copie locale fautive puis relance une synchronisation normale
        pour la retélécharger."""
        cfg = self.get_config()
        export_dir = cfg.get("nfs_export_dir", str(work_subdir("nfs", "export")))
        primary_host = cfg.get("nfs_primary_host", "").strip()
        password = str(cfg.get("nfs_repl_password", "") or "").strip()
        if not primary_host:
            self.show_toast(t("widgets/control_panel/nfs_replication.py:583:29"))
            self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:607:31"))
            return
        try:
            port = int(cfg.get("nfs_repl_port", 9099) or 9099)
        except (TypeError, ValueError):
            port = 9099
        self.terminal._log(t("widgets/control_panel/nfs_replication.py:r:613:27"))

        def _thread():
            # Même verrou global que la boucle de synchronisation automatique :
            # évite qu'une vérification manuelle et un cycle auto ne
            # parcourent/modifient le même export_dir en même temps (l'un
            # pourrait supprimer un fichier que l'autre est en train de
            # retélécharger, par exemple).
            with self._nfs_sync_lock:
                ok, msg, mismatches = self._nfs_socket_verify_checksums(primary_host, port, export_dir, password)
                if not ok:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:624:54", msg))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_replication.py:r:625:51"))
                    return
                GLib.idle_add(self.terminal._log, f"ℹ️ {msg}")
                if mismatches:
                    shown = ", ".join(mismatches[:10]) + ("…" if len(mismatches) > 10 else "")
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:630:54", shown))
                    for rel in mismatches:
                        try:
                            with self._nfs_get_file_lock(rel):
                                os.remove(os.path.join(export_dir, rel.replace("/", os.sep)))
                        except OSError:
                            signaler_erreur()
                    ok2, msg2 = self._nfs_socket_sync(primary_host, port, export_dir, password)
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nfs_replication.py:r:638:54", '✅' if ok2 else '🔴', msg2))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_replication.py:r:639:51") if ok2 else t("widgets/control_panel/nfs_replication.py:r:639:129"))
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nfs_replication.py:r:641:54"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nfs_replication.py:r:642:51"))
                GLib.idle_add(self.terminal._log, "=== OK ===")

        threading.Thread(target=_thread, daemon=True).start()
