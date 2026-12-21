"""Compteur de tokens IA — barre de navigation.

Objectif : donner une visibilité en un coup d'œil sur la consommation de
tokens (prompt + réponse) échangés avec le moteur d'inférence — local
(llama.cpp) ou fournisseur externe compatible OpenAI — pour contrôler la
consommation et la dépendance à ces fournisseurs externes.

Le compteur "vit" indépendamment de l'app : la valeur est persistée dans
l'unique base SQLite du projet (table token_usage, voir database.py) et
retrouvée telle quelle au prochain lancement, même après fermeture complète
de l'application. Il se réinitialise automatiquement selon une période
configurable (heure / jour / semaine / mois / jamais) ; un cumul "à vie"
séparé, lui, n'est jamais remis à 0.

Ce widget est purement un affichage + une petite UI de configuration : toute
la logique de comptage/persistance vit dans database.py
(get_token_usage / record_token_usage / reset_token_usage), déclenchée par
ai_engine._moteur_inference_appel à chaque réponse IA reçue."""
from ..i18n import t, tf, t_const
from ..popover_borne import borner_popover
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Pango
from ..config import register_token_listener, set_margins, global_log
from ..database import get_token_usage, reset_token_usage, save_config, TOKEN_RESET_PERIOD_LABELS
from ..async_utils import run_async, StaleGuard
from .. import model_rotation as rot

_PERIOD_KEYS = ["hour", "day", "week", "month", "never"]

# Intervalle du filet de sécurité périodique : sans lui, un changement de
# période (ex: passage à minuit, à un nouveau mois) ne serait détecté qu'au
# prochain appel IA. Ici on relit simplement l'état persisté (déjà remis à 0
# côté DB si besoin par _token_usage_row) pour que l'affichage suive, même
# sans aucune activité IA.
_REFRESH_INTERVAL_SEC = 30


def _format_count(n) -> str:
    n = int(n or 0)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def _format_thousands(n) -> str:
    return f"{int(n or 0):,}".replace(",", " ")


class TokenCounterWidget(Gtk.MenuButton):
    """Bouton compact "🔢 3.2k" dans la headerbar ; le popover donne le
    détail (prompt/réponse, période, cumul à vie) et permet de configurer
    la fréquence de réinitialisation ou de réinitialiser manuellement."""

    def __init__(self, get_config, get_control_panel=None):
        super().__init__()
        self._get_config = get_config
        self._get_control_panel = get_control_panel or (lambda: None)   # le panneau de contrôle naît après ce widget : accès différé
        self._rot_built = False
        self.add_css_class("flat")
        self.set_tooltip_text(t("widgets/token_counter.py:58:31"))

        _box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        _box.append(Gtk.Image.new_from_icon_name("accessories-calculator-symbolic"))
        self.label = Gtk.Label(label="…")
        _box.append(self.label)
        self.set_child(_box)

        self._build_popover()
        self.refresh()

        register_token_listener(lambda data: GLib.idle_add(self._apply, data))
        GLib.timeout_add_seconds(_REFRESH_INTERVAL_SEC, self._tick)

    def _tick(self):
        self.refresh()
        return True  # répéter

    # ── UI ────────────────────────────────────────────────────────────
    def _build_popover(self):
        pop = Gtk.Popover()
        borner_popover(pop, suivre=True)   # suit la taille de la fenêtre, se ferme au clic à côté
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 0)
        box.set_size_request(300, -1)

        title = Gtk.Label(label=t("widgets/token_counter.py:80:33"), xalign=0)
        title.add_css_class("heading")
        box.append(title)

        self.lbl_total = Gtk.Label(xalign=0)
        self.lbl_prompt = Gtk.Label(xalign=0)
        self.lbl_prompt.add_css_class("dim-label")
        self.lbl_completion = Gtk.Label(xalign=0)
        self.lbl_completion.add_css_class("dim-label")
        self.lbl_since = Gtk.Label(xalign=0, wrap=True)
        self.lbl_since.add_css_class("dim-label")
        self.lbl_lifetime = Gtk.Label(xalign=0, wrap=True)
        self.lbl_lifetime.add_css_class("dim-label")
        for w in (self.lbl_total, self.lbl_prompt, self.lbl_completion, self.lbl_since, self.lbl_lifetime):
            box.append(w)

        box.append(Gtk.Separator())

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.append(Gtk.Label(label=t("widgets/token_counter.py:99:36"), xalign=0))
        self.combo_period = Gtk.ComboBoxText()
        for key in _PERIOD_KEYS:
            self.combo_period.append(key, t_const(TOKEN_RESET_PERIOD_LABELS[key], "database.py"))
        self.combo_period.connect("changed", self._on_period_changed)
        row.append(self.combo_period)
        box.append(row)

        btn_reset = Gtk.Button(icon_name="object-select-symbolic")
        btn_reset.set_tooltip_text(t("widgets/token_counter.py:107:38"))
        btn_reset.connect("clicked", self._on_manual_reset)
        box.append(btn_reset)

        note = Gtk.Label(
            label=(t("widgets/token_counter.py:118:19")),
            wrap=True, xalign=0,
        )
        note.add_css_class("caption")
        note.add_css_class("dim-label")
        box.append(note)

        # ── Modèles IA : rotation à chaud (les menus vivent dans le panneau de contrôle, ils sont posés ici à la première ouverture) ──
        box.append(Gtk.Separator())
        lbl_models = Gtk.Label(label=t("token_counter.models.title"), xalign=0)
        lbl_models.add_css_class("heading")
        box.append(lbl_models)
        self._rot_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.append(self._rot_box)

        # ── Serveur d'inférence : bascule de port / adresse À CHAUD (jamais écrite dans la configuration) ──
        box.append(Gtk.Separator())
        lbl_ep = Gtk.Label(label=t("token_counter.endpoint.title"), xalign=0)
        lbl_ep.add_css_class("heading")
        box.append(lbl_ep)
        self.lbl_endpoint = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.lbl_endpoint.add_css_class("dim-label")
        box.append(self.lbl_endpoint)
        row_port = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_port = Gtk.Entry(placeholder_text=t("token_counter.endpoint.port"), hexpand=True, width_chars=8, input_purpose=Gtk.InputPurpose.DIGITS)
        self.entry_port.set_max_length(5)
        btn_port = Gtk.Button(icon_name="object-select-symbolic", tooltip_text=t("token_counter.endpoint.port_apply"))
        self.entry_port.connect("activate", self._on_port_apply)
        btn_port.connect("clicked", self._on_port_apply)
        row_port.append(self.entry_port)
        row_port.append(btn_port)
        box.append(row_port)
        row_addr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_addr = Gtk.Entry(placeholder_text=t("token_counter.endpoint.addr"), hexpand=True, width_chars=8)
        btn_addr = Gtk.Button(icon_name="object-select-symbolic", tooltip_text=t("token_counter.endpoint.addr_apply"))
        self.entry_addr.connect("activate", self._on_addr_apply)
        btn_addr.connect("clicked", self._on_addr_apply)
        row_addr.append(self.entry_addr)
        row_addr.append(btn_addr)
        box.append(row_addr)
        self.btn_ep_reset = Gtk.Button(label=t("token_counter.endpoint.reset"))
        self.btn_ep_reset.connect("clicked", self._on_endpoint_reset)
        box.append(self.btn_ep_reset)
        note_ep = Gtk.Label(label=t("token_counter.endpoint.note"), wrap=True, xalign=0)
        note_ep.add_css_class("caption")
        note_ep.add_css_class("dim-label")
        box.append(note_ep)
        # Tout le texte passe à la ligne : la largeur vient de la fenêtre, jamais du texte le plus long
        enfant = box.get_first_child()
        while enfant is not None:
            if isinstance(enfant, Gtk.Label):
                enfant.set_wrap(True)
                enfant.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
                enfant.set_max_width_chars(36)
            enfant = enfant.get_next_sibling()
        lbl_reset = Gtk.Label(label=self.btn_ep_reset.get_label(), wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=30)
        self.btn_ep_reset.set_child(lbl_reset)
        pop.connect("show", lambda *_: (self._build_rotation_rows(), self._refresh_endpoint()))   # « show » : avant le plafonnement de hauteur posé au « map »

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_width(True)
        scroller.set_propagate_natural_height(True)
        scroller.set_min_content_width(300)
        scroller.set_min_content_height(180)
        scroller.set_max_content_height(480)
        scroller.set_child(box)
        pop.set_child(scroller)
        self.set_popover(pop)

    # ── Rotation des modèles ─────────────────────────────────────────
    def _build_rotation_rows(self):
        """Pose les menus de modèle (Llama, Whisper, CrispASR) du panneau de contrôle, une seule fois : leur logique reste dans ControlPanel."""
        cp = self._get_control_panel()
        if self._rot_built or cp is None or not hasattr(cp, "_build_model_selector"):
            return
        self._rot_built = True
        for kind in ("llama", "whisper", "crispasr"):
            lbl = Gtk.Label(label=t("rotation.kind." + kind), xalign=0)
            lbl.add_css_class("caption")
            lbl.add_css_class("dim-label")
            self._rot_box.append(lbl)
            self._rot_box.append(cp._build_model_selector(kind))

    # ── Bascule de port / adresse à chaud ────────────────────────────
    def _say(self, msg: str):
        cp = self._get_control_panel()
        try:
            cp.show_toast(msg)
        except Exception:
            pass
        global_log(msg)

    def _refresh_endpoint(self):
        cfg = self._get_config() or {}
        actif = rot.endpoint_active()
        cible = rot.describe_target(cfg)
        self.lbl_endpoint.set_label(tf("token_counter.endpoint.current_hot" if actif else "token_counter.endpoint.current", cible))
        self.btn_ep_reset.set_sensitive(actif)

    def _on_port_apply(self, *_a):
        try:
            port = rot.valid_port(self.entry_port.get_text())
        except ValueError:
            return self._say(t("token_counter.endpoint.bad_port"))
        cur = rot.endpoint_override()
        rot.set_endpoint(host=cur["host"], port=port)          # même adresse, autre port (une adresse complète saisie avant est remplacée)
        self.entry_port.set_text("")
        self.popdown()
        self._say(tf("token_counter.endpoint.done_port", rot.describe_target(self._get_config() or {})))

    def _on_addr_apply(self, *_a):
        try:
            ep = rot.parse_endpoint(self.entry_addr.get_text())
        except ValueError:
            return self._say(t("token_counter.endpoint.bad_addr"))
        rot.set_endpoint(**ep)
        self.entry_addr.set_text("")
        self.popdown()
        self._say(tf("token_counter.endpoint.done_addr", rot.describe_target(self._get_config() or {})))

    def _on_endpoint_reset(self, *_a):
        rot.clear_endpoint()
        self.popdown()
        self._say(t("token_counter.endpoint.done_reset"))

    # ── Actions ──────────────────────────────────────────────────────
    def _on_period_changed(self, combo):
        key = combo.get_active_id()
        cfg = self._get_config()
        if not key or cfg is None or cfg.get("token_reset_period") == key:
            return
        cfg["token_reset_period"] = key
        if not getattr(self, "_applying", False):
            self.popdown()  # changement fait par la personne : le popover se rétracte (pas lors d'un set programmatique)

        def _work():
            error = None
            try:
                save_config(cfg)
            except Exception as e:
                error = str(e)
            return get_token_usage(cfg), error

        def _on_done(result):
            data, error = result
            if error:
                global_log(tf("widgets/token_counter.py:log:157:27", error))
            self._apply(data)

        run_async(_work, on_done=_on_done)

    def _on_manual_reset(self, *_a):
        cfg = self._get_config()
        if cfg is None:
            return
        self.popdown()  # se rétracte dès la validation
        run_async(lambda: reset_token_usage(cfg), on_done=self._apply)

    # ── Rafraîchissement ─────────────────────────────────────────────
    def refresh(self):
        cfg = self._get_config()
        if cfg is None:
            return
        guard = StaleGuard()
        if getattr(self, "_refresh_guard", None) is not None:
            self._refresh_guard.invalidate()
        self._refresh_guard = guard

        def _on_done(data):
            if guard.stale:
                return
            self._apply(data)

        run_async(lambda: get_token_usage(cfg), on_done=_on_done)

    def _apply(self, data: dict):
        if not data:
            return
        self.label.set_label(_format_count(data['total_tokens']))
        self.set_tooltip_text(
            tf("widgets/token_counter.py:g:188:12", _format_thousands(data['total_tokens']))
        )
        self.lbl_total.set_label(tf("widgets/token_counter.py:159:35", _format_thousands(data['total_tokens'])))
        self.lbl_prompt.set_label(tf("widgets/token_counter.py:160:36", _format_thousands(data['prompt_tokens'])))
        self.lbl_completion.set_label(tf("widgets/token_counter.py:161:40", _format_thousands(data['completion_tokens'])))
        self.lbl_since.set_label(tf("widgets/token_counter.py:162:35", data['period_start_display']))
        self.lbl_lifetime.set_label(tf("widgets/token_counter.py:163:38", _format_thousands(data['lifetime_total'])))
        key = data.get("reset_period", "month")
        if self.combo_period.get_active_id() != key:
            self._applying = True  # set programmatique : ne doit pas refermer le popover
            try:
                self.combo_period.set_active_id(key)
            finally:
                self._applying = False
