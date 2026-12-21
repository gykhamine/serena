"""model_rotation_ui — sélecteur de modèle des services IA (Llama, Whisper, CrispASR) : changement à chaud, sans éteindre ni rallumer.

Un menu déroulant par service, sous ses boutons : choisir un modèle le charge dans le serveur DÉJÀ lancé (model_rotation.swap).
Serveur arrêté : le choix est seulement mémorisé pour le prochain lancement. Si la bascule à chaud est impossible (binaire ancien,
/load refusé), le serveur est relancé automatiquement avec le nouveau modèle, sans dialogue : jamais d'impasse.

Plusieurs serveurs d'un même type peuvent tourner en parallèle (un par port, voir ai_instances.py) : les menus visent le serveur principal (port de
la configuration), `_rotate_model(kind, path, port=…)` n'importe quel autre."""
from pathlib import Path

from gi.repository import Gtk, Pango

from ... import model_rotation as rot
from ... import ai_instances as ai
from ...async_utils import run_async
from ...config import global_log
from ...erreurs import signaler_erreur
from ...i18n import t, tf


class ModelRotationMixin:
    """Méthodes de ControlPanel : sélecteurs de modèle et rotation à chaud des services IA."""

    _ROT_PROC = {"llama": "llama", "whisper": "whisper", "crispasr": "crispasr_tts"}   # service -> clé de self.processes / _AI_SERVICES
    _ROT_KEY = {"llama": "llama_model_path", "whisper": "whisper_model_path", "crispasr": "crispasr_model_path"}

    def _rot_init(self):
        if not hasattr(self, "_rot"):
            self._rot, self._rot_busy = {}, set()
        return self._rot

    # ── interface ──────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _build_model_selector(self, kind):
        """Ligne « menu des modèles + relire le dossier » d'un service."""
        st = self._rot_init()
        drop = Gtk.DropDown(model=Gtk.StringList.new([]), hexpand=True, tooltip_text=t("rotation.tooltip." + kind))
        btn = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=t("rotation.refresh"))
        btn.add_css_class("ctrl-btn")
        # nom de modèle long : abrégé au milieu (« … »), il n'élargit jamais le panneau ni le pop-up
        fabrique = Gtk.SignalListItemFactory()
        fabrique.connect("setup", lambda _f, item: item.set_child(
            Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE, width_chars=12, max_width_chars=36)))

        def _lier(_f, item):
            nom = item.get_item().get_string()
            item.get_child().set_label(nom)
            item.get_child().set_tooltip_text(nom)

        fabrique.connect("bind", _lier)
        drop.set_factory(fabrique)
        st[kind] = {"drop": drop, "paths": [], "silent": False}
        drop.connect("notify::selected", self._on_model_picked, kind)
        drop.connect("map", lambda *_: self._refresh_model_list(kind))       # panneau affiché : liste toujours à jour
        btn.connect("clicked", lambda *_: self._refresh_model_list(kind))
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, margin_top=4)
        box.append(drop)
        box.append(btn)
        self._refresh_model_list(kind)
        return box

    def _refresh_model_list(self, kind, *_):
        """Relit le dossier des modèles et place la sélection sur le modèle réellement chargé (sans déclencher de bascule) : celui du serveur principal."""
        st = self._rot_init().get(kind)
        if st is None:
            return
        cfg = self.get_config()
        paths = rot.list_models(kind, cfg)
        courant = rot.loaded_model(kind, cfg) or str(cfg.get(self._ROT_KEY[kind]) or "")
        st["silent"] = True
        try:
            st["paths"] = paths
            st["drop"].set_model(Gtk.StringList.new([Path(p).name for p in paths] or [t("rotation.none")]))
            st["drop"].set_sensitive(bool(paths) and kind not in self._rot_busy)
            if courant in paths:
                st["drop"].set_selected(paths.index(courant))
        finally:
            st["silent"] = False

    def _on_model_picked(self, drop, _pspec, kind):
        st = self._rot_init()[kind]
        i = drop.get_selected()
        if st["silent"] or i >= len(st["paths"]):
            return
        self._rotate_model(kind, st["paths"][i])

    def _rot_occupe(self, kind, occupe):
        """Menu grisé pendant un changement de modèle (une seule bascule à la fois par service)."""
        (self._rot_busy.add if occupe else self._rot_busy.discard)(kind)
        st = self._rot_init().get(kind)
        if st is not None:
            st["drop"].set_sensitive((not occupe) and bool(st["paths"]))

    def _rot_save(self, cfg):
        try:
            from ...database import save_config
            save_config(cfg)
        except Exception:
            signaler_erreur()

    # ── rotation ───────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _rotate_model(self, kind, path, port=None):
        """Point d'entrée UNIQUE du changement de modèle (menu, dialogues Llama/Whisper/CrispASR, boutons ▶ avec un autre modèle).
        `port` : serveur visé quand plusieurs tournent en parallèle ; sans lui, le serveur principal (port de la configuration)."""
        self._rot_init()
        cfg, label, name = self.get_config(), t("rotation.kind." + kind), self._ROT_PROC[kind]
        principal_port = str(cfg.get(f"{kind}_port") or ai.SERVICES[name][2])
        port = str(port or principal_port)
        principal = port == principal_port
        inst = self._ai_reg().get(name, port)
        cfgp = cfg if principal else self._ai_cfg_for(kind, (inst.host if inst else None) or "127.0.0.1", port)
        if not principal:
            label = f"{label} :{port}"
        if kind in self._rot_busy:
            self.show_toast(t("rotation.busy"))
            return self._refresh_model_list(kind)
        if not self._ai_instance_alive(name, port):
            if principal:
                cfg[self._ROT_KEY[kind]] = path                  # serveur arrêté : choix mémorisé pour le prochain lancement
                self._rot_save(cfg)
            if inst:
                ai.with_model(inst, path)                        # la relance de ce serveur prendra ce modèle
            self.show_toast(tf("rotation.next_start", label))
            return self._refresh_model_list(kind)
        if rot.loaded_model(kind, cfgp) == path:
            self.show_toast(tf("rotation.already", label))
            return self._refresh_model_list(kind)
        self._rot_occupe(kind, True)
        self.terminal._log(tf("rotation.log.start", label, Path(path).name))

        def _fin():
            self._rot_occupe(kind, False)
            self._refresh_model_list(kind)
            self._ai_rebuild_list(name)

        def _done(res):
            if res.ok:
                if principal:
                    cfg[self._ROT_KEY[kind]] = path
                    self._rot_save(cfg)
                if inst:
                    ai.with_model(inst, path)
                self._ai_rebuild_list(name, force=True)
                self.terminal._log(tf("rotation.log.done", label, Path(path).name))
                self.show_toast(tf("rotation.toast.done", Path(path).name))
                return _fin()
            if res.fallback:
                self.terminal._log(tf("rotation.log.fallback", label, res.message))
                return self._relaunch_with_model(kind, path, _fin, port=port)
            self.terminal._log(tf("rotation.log.fail", label, res.message))
            self.show_toast(tf("rotation.toast.fail", res.message))
            _fin()

        def _err(exc):
            self.terminal._log(tf("rotation.log.fail", label, f"{type(exc).__name__} : {exc}"))
            _fin()

        run_async(lambda: rot.swap(kind, cfgp, path, primary=principal), on_done=_done, on_error=_err)

    def _relaunch_with_model(self, kind, path, fin, port=None):
        """Dernier recours : relance CE serveur (arrêt puis lancement, mêmes réglages) avec `path`. Sans fiche du serveur (lancé hors de l'appli et
        introuvable), repli sur les réglages de la configuration."""
        name, cfg = self._ROT_PROC[kind], self.get_config()
        port = str(port or cfg.get(f"{kind}_port") or ai.SERVICES[name][2])
        if self._ai_reg().get(name, port) is not None:
            if port == str(cfg.get(f"{kind}_port") or ""):
                cfg[self._ROT_KEY[kind]] = path
                self._rot_save(cfg)
            return self._ai_restart(name, port, model=path, fin=fin)
        cfg[self._ROT_KEY[kind]] = path
        self._rot_save(cfg)

        def _apres_arret(encore_vivant):
            try:
                if encore_vivant:
                    self.terminal._log(tf("rotation.log.fail", t("rotation.kind." + kind), name))
                else:
                    self._lancer_depuis_config(kind)
            except Exception:
                signaler_erreur()
            finally:
                fin()

        self._stop_ai_service(name, on_stopped=_apres_arret, port=port)

    def _lancer_depuis_config(self, kind):
        """Lance le service avec exactement les réglages de la configuration (mêmes arguments que les dialogues et l'automatisation)."""
        cfg = self.get_config()
        g = lambda k, d="": str(cfg.get(k) or d)
        if kind == "llama":
            self._start_llama_sudo(g("llama_server_path"), g("llama_model_path"), g("llama_port", "8080"))
        elif kind == "whisper":
            self._start_whisper_sudo(g("whisper_server_path"), g("whisper_model_path"), g("whisper_host", "127.0.0.1"), g("whisper_port", "8081"))
        else:
            self._start_crispasr_sudo(g("crispasr_server_path"), g("crispasr_model_path"), g("crispasr_codec_model_path"), g("crispasr_voice_dir"),
                                      g("crispasr_backend", "kokoro"), g("crispasr_voice"), g("crispasr_host", "127.0.0.1"), g("crispasr_port", "8082"))
