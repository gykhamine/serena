"""ai_services — services IA : Llama, Whisper, CrispASR (statut, lancement, arret, installation) — PLUSIEURS serveurs par type, un par port.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier).

Chaque serveur lancé est une ligne de la liste de son type (voyant, adresse:port, modèle, relancer, arrêter). La logique pure (registre, découverte par
ligne de commande, construction des commandes) vit dans ai_instances.py, sans GTK. Les dialogues et l'automatisation appellent toujours les mêmes
`_start_*_sudo` : lancer sur un port où le type tourne déjà change le modèle à chaud (comportement d'avant) ; sur un autre port, c'est un nouveau serveur."""
from ...erreurs import signaler_erreur
from ...i18n import t, tf
import os, subprocess, threading, time
from gi.repository import GLib, Gtk
from ...config import global_log
from ...async_utils import run_async
from ...ai_engine import LlamaSetupDialog, WhisperSetupDialog, CrispTTSSetupDialog
from ...database import is_port_in_use, find_free_port
from ...net_dualstack import url_host, http_url
from ... import model_rotation as rot
from ... import ai_instances as ai
from pathlib import Path


class AiServicesMixin:
    """Méthodes de ControlPanel : services IA : Llama, Whisper, CrispASR (statut, lancement, arret, installation)."""

    # nom du service (base des clés de self.processes) -> (motif pgrep/pkill -f, méthode de mise à jour du voyant, libellé)
    # Un serveur = un process `<nom>_<port>` (llama_8080…) : un seul voyant par type, une ligne de liste par serveur.
    _AI_SERVICES = {
        "llama": ("llama-server", "_update_llama_status", "llama-server"),
        "whisper": ("whisper-server", "_update_whisper_status", "whisper-server"),
        "crispasr_tts": ("crispasr", "_update_crispasr_status", "crispasr"),
    }

    def _ai_reg(self):
        """Registre des serveurs de modèles (créé à la demande)."""
        if not hasattr(self, "_ai_registry"):
            self._ai_registry, self._ai_list_boxes, self._ai_sig = ai.Registry(), {}, {}
        return self._ai_registry

    def _update_llama_status(self, is_running):
        if is_running:
            self._set_dot("llama", True)
            self.llama_lamp.set_tooltip_text(t("widgets/control_panel.py:972:46"))
            self.llama_status_text.set_text(t("widgets/control_panel.py:973:45"))
            self.llama_status_text.remove_css_class("dim-label")
            self.btn_stop_llama.set_sensitive(True)
            self.btn_setup_llama.set_tooltip_text(t("widgets/control_panel.py:976:44"))
        else:
            self._set_dot("llama", False)
            self.llama_lamp.set_tooltip_text(t("widgets/control_panel.py:979:46"))
            self.llama_status_text.set_text(t("widgets/control_panel.py:980:45"))
            self.llama_status_text.add_css_class("dim-label")
            self.btn_stop_llama.set_sensitive(False)
            self.btn_setup_llama.set_tooltip_text(t("widgets/control_panel.py:983:44"))

    def _stop_llama(self, *_):
        self._stop_ai_service("llama")          # tous les serveurs Llama ; un seul : bouton de sa ligne

    # ── état réel ──────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _ai_service_alive(self, name, port=None):
        """Au moins un serveur de ce type vivant (process suivi, sinon recherche système : lancé via sudo ou ailleurs) ; `port` : celui-là seulement."""
        if port is not None:
            return self._ai_instance_alive(name, port)
        for _k, proc in self._service_procs(name):
            if proc.poll() is None:
                return True
        try:
            return subprocess.run(["pgrep", "-f", self._pat(self._AI_SERVICES[name][0])], capture_output=True, timeout=3).returncode == 0
        except Exception:
            return False

    def _ai_instance_alive(self, name, port):
        """Le serveur de ce type sur CE port tourne-t-il ? (process suivi, sinon ligne de commande --port)."""
        proc = self.processes.get(ai.proc_name(name, port))
        if proc is not None and proc.poll() is None:
            return True
        return self._pgrep_alive("-f", self._pat(ai.port_pattern(name, port)))

    def _ai_ports_suivis_vivants(self, name):
        return {k.rsplit("_", 1)[1] for k, proc in self._service_procs(name) if proc.poll() is None and k.rsplit("_", 1)[-1].isdigit()}

    def _ai_scan(self, names=None):
        """Relit l'état réel (hors thread GTK) puis recale registre, voyants et listes. Sans argument : les trois types."""
        noms = [n for n in (names or self._AI_SERVICES) if n in self._AI_SERVICES]
        self._ai_reg()

        def _work():
            res = {n: (ai.discover(n), self._ai_ports_suivis_vivants(n)) for n in noms}
            GLib.idle_add(self._ai_apply_scan, res)
        threading.Thread(target=_work, daemon=True).start()

    def _ai_apply_scan(self, res):
        reg = self._ai_reg()
        for n, (trouves, vivants) in res.items():
            try:
                reg.sync(n, trouves, vivants)
                self._ai_apply_status(n)
                self._ai_rebuild_list(n)
            except Exception as exc:
                global_log(tf("widgets/control_panel/ai_services.py:log:61:52", n, type(exc).__name__, exc))
        return False

    def _ai_apply_status(self, name):
        """Voyant + texte d'état d'un type : actif dès qu'un de ses serveurs tourne ; le nombre est indiqué à partir de deux."""
        n = self._ai_reg().alive_count(name)
        getattr(self, self._AI_SERVICES[name][1])(n > 0)
        if n > 1:
            getattr(self, f"{ai.KIND[name]}_status_text").set_text(tf("ai.multi.running", n))

    def _start_ai_services_sync(self):
        """Voyants, listes et boutons Arreter recales toutes les 3 s sur l'etat reel (scan hors thread GTK)."""
        self._ai_reg()

        def _tick():
            self._ai_scan()
            return True
        GLib.timeout_add_seconds(3, _tick); _tick()

    # ── arrêt / relance ────────────────────────────────────────────────────────────────────────────────────────────────────
    def _stop_ai_service(self, name, on_stopped=None, port=None):
        """Arret (llama/whisper/crispasr) : TOUS les serveurs du type, ou celui du `port` seulement. terminate, puis pkill, puis sudo -n pkill si le
        process resiste (un `sudo` root ne peut pas etre termine par une appli non root : l'ancien code levait PermissionError)."""
        _motif, _upd, label = self._AI_SERVICES[name]
        if port is None:
            procs = self._service_procs(name)
            for k, _p in procs:
                self.processes.pop(k, None)
            pattern, alive, shown = self._AI_SERVICES[name][0], (lambda: self._ai_service_alive(name)), label
        else:
            port = str(port)
            proc = self.processes.pop(ai.proc_name(name, port), None)
            procs = [("", proc)] if proc is not None else []
            pattern, alive, shown = ai.port_pattern(name, port), (lambda: self._ai_instance_alive(name, port)), f"{label} :{port}"
        self.terminal._log(tf("widgets/control_panel/ai_services.py:r:75:27", shown))

        def _work():
            for _k, proc in procs:
                try:
                    if proc.poll() is None: self._kill_proc_tree(proc)
                except Exception:
                    signaler_erreur()
            self._pkill_escalade(pattern, alive)
            return alive()

        def _done(still):
            self._ai_scan([name])
            self.terminal._log(tf("widgets/control_panel/ai_services.py:r:85:31", shown, self._survivors(pattern)) if still else tf("widgets/control_panel/ai_services.py:r:85:127", shown))
            if on_stopped is not None:
                on_stopped(still)      # relance automatique avec un autre modèle (model_rotation_ui), après le message d'arrêt

        def _err(exc):
            self._ai_scan([name])
            self.terminal._log(tf("widgets/control_panel/ai_services.py:r:88:31", shown, type(exc).__name__, exc))
            if on_stopped is not None:
                on_stopped(alive())
        run_async(_work, on_done=_done, on_error=_err)

    def _ai_restart(self, name, port, model=None, fin=None):
        """Relance un serveur de la liste (vivant : arrêt puis lancement ; arrêté : lancement), même port, mêmes réglages — `model` : autre modèle."""
        inst = self._ai_reg().get(name, port)
        if inst is None:
            return fin() if fin else None
        if model:
            ai.with_model(inst, model)
        vivant = inst.alive or self._ai_instance_alive(name, port)

        def _relancer(encore_vivant):
            if encore_vivant:
                self.terminal._log(tf("rotation.log.fail", self._AI_SERVICES[name][2], f":{port}"))
                return fin() if fin else None

            def _attendre_port():              # le port met un instant à se libérer après l'arrêt : sinon la relance croirait qu'il est pris
                fin_t = time.time() + 8
                while is_port_in_use(int(port), host=inst.host) and time.time() < fin_t:
                    time.sleep(0.4)
            run_async(_attendre_port, on_done=lambda _r: (self._ai_spawn(inst), fin() if fin else None),
                      on_error=lambda _e: (self._ai_spawn(inst), fin() if fin else None))
        if vivant:
            self._stop_ai_service(name, on_stopped=_relancer, port=port)
        else:
            _relancer(False)

    def _ai_spawn(self, inst):
        """(Re)lance un serveur connu : depuis ses réglages complets, sinon (serveur adopté) depuis sa ligne de commande d'origine."""
        if inst.params:
            return self._ai_launch(inst.name, dict(inst.params), rotation=False)
        self._retour_terminal()
        self._run_cmd(list(inst.argv), name=inst.pname, cwd=inst.cwd or None)

    def _ai_forget(self, name, port):
        self._ai_reg().forget(name, port)
        self._ai_rebuild_list(name, force=True)

    # ── liste des serveurs d'un type (sous ses boutons) ─────────────────────────────────────────────────────────────────────
    def _build_ai_list(self, name):
        """Conteneur de la liste des serveurs du type ; vide = masqué. Rempli par _ai_rebuild_list à chaque changement."""
        self._ai_reg()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_top=4, margin_bottom=2)
        box.set_visible(False)
        self._ai_list_boxes[name] = box
        return box

    def _ai_rebuild_list(self, name, force=False):
        box = self._ai_list_boxes.get(name)
        if box is None:
            return
        insts = self._ai_reg().list(name)
        sig = tuple((i.port, i.alive, i.model, i.host) for i in insts)
        if not force and self._ai_sig.get(name) == sig:
            return
        self._ai_sig[name] = sig
        enfant = box.get_first_child()
        while enfant is not None:
            suivant = enfant.get_next_sibling()
            box.remove(enfant)
            enfant = suivant
        box.set_visible(bool(insts))
        for inst in insts:
            box.append(self._ai_row(inst))

    def _ai_row(self, inst):
        name, port, vivant = inst.name, inst.port, inst.alive
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        lamp = Gtk.Label(label="⬤")
        lamp.add_css_class("status-dot-on" if vivant else "status-dot-off")
        adresse = f"{url_host(inst.host)}:{port}"
        modele = Path(inst.model).name if inst.model else "—"
        lbl = Gtk.Label(label=tf("ai.inst.label", adresse, modele), xalign=0, hexpand=True, ellipsize=3, max_width_chars=30)
        lbl.set_tooltip_text(tf("ai.inst.tooltip", adresse, inst.model or "—"))
        if not vivant:
            lbl.add_css_class("dim-label")
        btn_r = Gtk.Button(icon_name="view-refresh-symbolic" if vivant else "media-playback-start-symbolic")
        btn_r.add_css_class("ctrl-btn")
        btn_r.set_tooltip_text(t("ai.inst.restart" if vivant else "ai.inst.start"))
        btn_r.connect("clicked", lambda *_: self._ai_restart(name, port))
        btn_s = Gtk.Button(icon_name="media-playback-stop-symbolic" if vivant else "window-close-symbolic")
        btn_s.add_css_class("ctrl-btn-stop" if vivant else "ctrl-btn")
        btn_s.set_tooltip_text(t("ai.inst.stop" if vivant else "ai.inst.forget"))
        btn_s.connect("clicked", (lambda *_: self._stop_ai_service(name, port=port)) if vivant else (lambda *_: self._ai_forget(name, port)))
        for w in (lamp, lbl, btn_r, btn_s):
            row.append(w)
        return row

    def _ai_active_urls(self):
        """Adresses (libellé, url) des serveurs Llama et Whisper actifs, pour « ouvrir dans le navigateur »."""
        out = []
        for name, label in (("llama", "Llama.cpp"), ("whisper", "Whisper.cpp")):
            for i in self._ai_reg().list(name):
                if i.alive:
                    out.append((f"{label} :{i.port}", http_url(i.host, i.port)))
        return out

    def _update_whisper_status(self, is_running):
        if is_running:
            self._set_dot("whisper", True)
            self.whisper_lamp.set_tooltip_text(t("widgets/control_panel.py:1000:48"))
            self.whisper_status_text.set_text(t("widgets/control_panel.py:1001:47"))
            self.whisper_status_text.remove_css_class("dim-label")
            self.btn_stop_whisper.set_sensitive(True)
            self.btn_setup_whisper.set_tooltip_text(t("widgets/control_panel.py:1004:46"))
        else:
            self._set_dot("whisper", False)
            self.whisper_lamp.set_tooltip_text(t("widgets/control_panel.py:1007:48"))
            self.whisper_status_text.set_text(t("widgets/control_panel.py:1008:47"))
            self.whisper_status_text.add_css_class("dim-label")
            self.btn_stop_whisper.set_sensitive(False)
            self.btn_setup_whisper.set_tooltip_text(t("widgets/control_panel.py:1011:46"))

    def _stop_whisper(self, *_):
        self._stop_ai_service("whisper")

    def _update_crispasr_status(self, is_running):
        if is_running:
            self._set_dot("crispasr", True)
            self.crispasr_lamp.set_tooltip_text(t("widgets/control_panel.py:1028:49"))
            self.crispasr_status_text.set_text(t("widgets/control_panel.py:1029:48"))
            self.crispasr_status_text.remove_css_class("dim-label")
            self.btn_stop_crispasr.set_sensitive(True)
            self.btn_setup_crispasr.set_tooltip_text(t("widgets/control_panel.py:1032:47"))
        else:
            self._set_dot("crispasr", False)
            self.crispasr_lamp.set_tooltip_text(t("widgets/control_panel.py:1035:49"))
            self.crispasr_status_text.set_text(t("widgets/control_panel.py:1036:48"))
            self.crispasr_status_text.add_css_class("dim-label")
            self.btn_stop_crispasr.set_sensitive(False)
            self.btn_setup_crispasr.set_tooltip_text(t("widgets/control_panel.py:1039:47"))

    def _stop_crispasr(self, *_):
        self._stop_ai_service("crispasr_tts")

    def _open_llama_setup(self, *_):
        dialog = LlamaSetupDialog(self.get_root(), self.get_config(), self._start_llama_sudo)
        dialog.present()

    def _open_whisper_setup(self, *_):
        dialog = WhisperSetupDialog(self.get_root(), self.get_config(), self._start_whisper_sudo)
        dialog.present()

    def _open_crispasr_setup(self, *_):
        dialog = CrispTTSSetupDialog(self.get_root(), self.get_config(), self._start_crispasr_sudo)
        dialog.present()

    # ── lancement ──────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _ai_is_primary(self, kind, port):
        """Le serveur principal d'un type = celui du port de la configuration (les requêtes par défaut et le menu de modèles du compteur le visent)."""
        d = ai.SERVICES[ai.NAME[kind]][2]
        return str(self.get_config().get(f"{kind}_port") or d) == str(port)

    def _ai_cfg_for(self, kind, host, port):
        """Copie de la configuration pointant sur CE serveur (hôte + port) : ce qu'attend model_rotation, sans toucher à la vraie configuration."""
        return {**self.get_config(), f"{kind}_host": host, f"{kind}_port": str(port)}

    def _ai_launch(self, name, p, rotation=True):
        """Point UNIQUE de lancement d'un serveur de modèle (dialogues, automatisation, relance). p : server_path, model_path, host, port (+ CrispASR :
        codec_path, voice_dir, backend, voice). Port où ce type tourne déjà -> changement de modèle à chaud ; port occupé par autre chose -> port libre voisin
        (réglage <type>_auto_port) ; sinon NOUVEAU serveur, à côté des autres."""
        kind, cfg, host = ai.KIND[name], self.get_config(), p.get("host") or "127.0.0.1"
        p = {**p, "model_path": rot.resoudre(kind, p.get("model_path") or "")}
        try:
            port_int = int(p["port"])
        except (TypeError, ValueError, KeyError):
            port_int = ai.SERVICES[name][2]
        if rotation and self._ai_instance_alive(name, port_int):
            return self._rotate_model(kind, p["model_path"], port=str(port_int))   # déjà lancé sur ce port : le modèle change à chaud
        self._retour_terminal()
        if is_port_in_use(port_int, host=host):
            if cfg.get(f"{kind}_auto_port", True):
                debut = int(cfg.get(f"{kind}_port_range_start") or port_int + 1)
                fin = int(cfg.get(f"{kind}_port_range_end") or port_int + 20)
                libre = find_free_port(debut, fin, host=host)
                if not libre:
                    self.terminal._log(tf("ai.port.none", port_int, debut, fin))
                    return self.show_toast(tf("ai.port.none_toast", port_int))
                self.terminal._log(tf("ai.port.switch", self._AI_SERVICES[name][2], port_int, libre))
                if str(cfg.get(f"{kind}_port") or "") == str(port_int):
                    cfg[f"{kind}_port"] = str(libre)       # c'était le port du serveur principal : la configuration le suit (les clients le retrouvent)
                port_int = libre
            else:
                self.terminal._log(tf("ai.port.busy", port_int))
                return self.show_toast(tf("ai.port.busy", port_int))
        p = {**p, "host": host, "port": str(port_int)}
        if name == "llama":
            # Hors thread GTK : le --help du binaire peut charger les backends. Mode routeur = changement de modèle sans redémarrage.
            run_async(lambda: bool(cfg.get("llama_rotation", True)) and rot.llama_router_supported(p["server_path"]),
                      on_done=lambda r: self._ai_run(name, p, bool(r)), on_error=lambda _e: self._ai_run(name, p, False))
        else:
            self._ai_run(name, p, False)

    def _ai_run(self, name, p, routeur):
        kind, cfg, port, host = ai.KIND[name], self.get_config(), str(p["port"]), p["host"]
        modele, binary_dir = p["model_path"], os.path.dirname(os.path.abspath(p["server_path"]))
        argv = ai.build_cmd(name, {**p, "cfg": cfg}, routeur)
        reg = self._ai_reg()
        inst = reg.get(name, port) or ai.Instance(name, port)
        inst.host, inst.model, inst.argv, inst.cwd, inst.routeur, inst.adopted = host, modele, argv, binary_dir, routeur, False
        inst.params = {k: v for k, v in p.items() if k != "cfg"}
        reg.put(inst)
        cfgp, primaire = self._ai_cfg_for(kind, host, port), self._ai_is_primary(kind, port)
        if name == "llama":
            self.terminal._log(tf("widgets/control_panel/ai_services.py:log:136:27", url_host(host), port))
            self.terminal._log(tf("widgets/control_panel/ai_services.py:r:137:27", modele))
            rot.reset_router_id(cfgp, port=port, primary=primaire)
            if routeur:
                self.terminal._log(tf("rotation.log.router", argv[argv.index("--models-dir") + 1]))
            else:
                if cfg.get("llama_rotation", True):
                    self.terminal._log(t("rotation.log.classic"))
                rot.remember_loaded("llama", cfgp, modele)
        elif name == "whisper":
            self.terminal._log(tf("widgets/control_panel/ai_services.py:log:176:27", url_host(host), port))
            self.terminal._log(tf("widgets/control_panel/ai_services.py:r:177:27", modele))
            rot.remember_loaded("whisper", cfgp, modele)
        else:
            self.terminal._log(tf("widgets/control_panel/ai_services.py:log:213:27", url_host(host), port))
            self.terminal._log(tf("widgets/control_panel/ai_services.py:r:214:27", modele, p.get("backend") or "kokoro"))
            rot.remember_loaded("crispasr", cfgp, modele)
        self._run_cmd(argv, name=inst.pname, cwd=binary_dir)
        if name == "llama" and routeur:   # le routeur démarre sans modèle : on charge celui choisi, pour que la 1re requête soit rapide
            def _pre(res):
                self.terminal._log(tf("rotation.log.preload", Path(modele).name) if res.ok else tf("rotation.log.preload_fail", res.message))
                self._refresh_model_list("llama")
            run_async(lambda: rot.preload_llama(cfgp, modele, primary=primaire), on_done=_pre,
                      on_error=lambda exc: self.terminal._log(tf("rotation.log.preload_fail", f"{type(exc).__name__} : {exc}")))
        self._ai_scan([name])

    def _start_llama_sudo(self, server_path, model_path, port):
        cfg = self.get_config()
        self._ai_launch("llama", {"server_path": server_path, "model_path": model_path, "host": cfg.get("llama_host") or "127.0.0.1", "port": port or cfg.get("llama_port") or 8080})

    def _start_whisper_sudo(self, server_path, model_path, host, port):
        """Lance whisper-server comme llama.cpp (sudo). Un port déjà occupé par autre chose bascule sur un port libre voisin ; un autre port que
        celui d'un serveur déjà lancé = serveur supplémentaire."""
        self._ai_launch("whisper", {"server_path": server_path, "model_path": model_path, "host": host, "port": port})

    def _start_crispasr_sudo(self, server_path, model_path, codec_path, voice_dir, backend, voice, host, port):
        """Lance crispasr en mode --server (TTS) comme llama.cpp/whisper.cpp (sudo), avec la même gestion des ports."""
        self._ai_launch("crispasr_tts", {"server_path": server_path, "model_path": model_path, "codec_path": codec_path, "voice_dir": voice_dir,
                                         "backend": backend, "voice": voice, "host": host, "port": port})
