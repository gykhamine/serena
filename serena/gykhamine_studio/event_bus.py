"""Bus d'événements interne pour l'API plugin — du push, en option.

L'API REST de Serena est fondamentalement PULL : un plugin appelle
un endpoint, obtient une réponse, point final. Elle ne peut pas, par nature,
notifier spontanément un plugin ("le fichier vient d'être sauvegardé", "le
projet a changé sur le disque").

Ce module ajoute une brique OPTIONNELLE au-dessus de ce socle pull, sans rien
changer pour les plugins qui n'en veulent pas :

  1. Long-polling — GET /events/poll?since=<id>&timeout=<s>
     Le plugin rappelle cet endpoint en boucle ; la requête reste en attente
     (bloquée côté serveur) jusqu'à ce qu'un nouvel événement survienne ou que
     le timeout expire, puis répond immédiatement. Toujours du pull au sens
     HTTP strict, mais quasi temps réel et sans qu'aucune inscription ne soit
     nécessaire.

  2. Webhook — POST /events/subscribe {url, events?}
     Là, c'est du vrai push HTTP : dès qu'un événement correspondant survient,
     le serveur envoie lui-même un POST vers `url`. Le plugin doit exposer son
     propre petit serveur HTTP pour le recevoir. Il peut se désinscrire à tout
     moment via /events/unsubscribe.

Dans les deux cas l'app ne pousse RIEN par défaut : sans /events/poll ni
/events/subscribe, aucun événement n'est jamais envoyé nulle part — un plugin
qui continue de poller /files/list toutes les 2 secondes fonctionne exactement
comme avant.

NOTE (async_utils) : ce module n'a pas été converti à run_async.
  - emit() (grep confirmé : appelée directement depuis le thread GTK
    principal par app.py à l'ouverture/fermeture d'un projet, et par les
    callbacks event_cb de block_editor_view.py/file_panel.py) ne fait que
    de la mémoire (verrou + append deque + notify_all) et démarre elle-même
    un thread daemon PAR webhook pour _post_webhook — jamais d'E/S ni
    d'appel réseau sur l'appelant. Rien à mettre en fond ici : c'est déjà
    la fonction "lancement rapide de travail de fond" que run_async
    généralise ailleurs, juste écrite à la main pour ce cas précis (un
    thread par webhook, pas un seul run_async générique, car il peut y en
    avoir plusieurs à notifier en parallèle).
  - poll() bloque intentionnellement (long-polling), mais n'est JAMAIS
    appelée depuis le thread GTK : ses deux seuls appelants
    (plugin_api_server.py, project_update_server.py) l'invoquent depuis un
    thread de requête HTTP (ThreadingHTTPServer, un thread par connexion),
    jamais depuis la boucle GTK — donc aucun risque de gel de l'interface.
"""

from .erreurs import signaler_erreur
import json
import threading
import time
import urllib.request
from collections import deque
from typing import Optional

# Catalogue indicatif des événements émis par l'app. Un plugin peut aussi
# s'abonner à "*" pour tout recevoir, y compris des types futurs non listés ici.
KNOWN_EVENTS = [
    "file.saved",
    "file.changed",
    "file.created",
    "file.deleted",
    "file.renamed",
    "project.opened",
    "editor.tab_opened",
    "editor.tab_closed",
    "window.opened",   # plugin ou interface GTK de projet ouvert : data {id, kind, name}
    "window.closed",
]


class EventBus:
    """Pub/sub thread-safe : historique en mémoire (pour le long-polling) +
    webhooks (pour le push réel). N'importe quel thread peut appeler emit()."""

    MAX_HISTORY = 500
    _WEBHOOK_TIMEOUT = 5  # secondes — un plugin lent ou hors-ligne ne doit jamais bloquer l'app

    def __init__(self):
        self._lock = threading.Condition()
        self._history: deque[dict] = deque(maxlen=self.MAX_HISTORY)
        self._next_id = 1
        self._webhooks: dict[str, set[str]] = {}  # url -> {"*"} ou {"file.saved", ...}
        self._listeners: list = []  # écouteurs en processus (extensions.py) : cb(evt), appelés sur le thread émetteur — doivent rendre la main aussitôt

    # ── Émission ─────────────────────────────────────────────────────────
    def emit(self, event_type: str, data: Optional[dict] = None) -> int:
        """Enregistre un événement, réveille les long-pollers en attente et
        déclenche (en tâche de fond) les webhooks concernés. Ne lève jamais
        d'exception : un événement raté ne doit jamais casser l'app."""
        try:
            with self._lock:
                evt = {
                    "id": self._next_id,
                    "type": event_type,
                    "data": data or {},
                    "ts": time.time(),
                }
                self._next_id += 1
                self._history.append(evt)
                self._lock.notify_all()
            self._dispatch_webhooks(evt)
            for cb in list(self._listeners):
                try:
                    cb(evt)
                except Exception:
                    signaler_erreur()
            return evt["id"]
        except Exception:
            return -1

    def add_listener(self, cb):
        """Écouteur en processus (extensions) ; renvoie la fonction qui le retire. Rien n'est ajouté si personne ne s'abonne."""
        self._listeners.append(cb)
        return lambda: cb in self._listeners and self._listeners.remove(cb)

    # ── Long-polling (pull quasi temps réel) ────────────────────────────
    def poll(self, since_id: int, timeout: float) -> list[dict]:
        """Bloque jusqu'à ce qu'au moins un événement d'id > since_id existe,
        ou que `timeout` secondes se soient écoulées. Renvoie la liste (peut
        être vide en cas de timeout)."""
        deadline = time.monotonic() + max(0.0, timeout)
        with self._lock:
            while True:
                pending = [e for e in self._history if e["id"] > since_id]
                if pending:
                    return pending
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return []
                # on se réveille au moins chaque seconde même sans notify,
                # par robustesse (pas de dépendance stricte à notify_all)
                self._lock.wait(timeout=min(remaining, 1.0))

    def latest_id(self) -> int:
        with self._lock:
            return self._history[-1]["id"] if self._history else 0

    # ── Webhooks (push réel, opt-in) ─────────────────────────────────────
    def subscribe(self, url: str, events: Optional[list] = None):
        """events=None (ou vide) => abonnement à tout ("*")."""
        with self._lock:
            self._webhooks[url] = set(events) if events else {"*"}

    def unsubscribe(self, url: str) -> bool:
        with self._lock:
            return self._webhooks.pop(url, None) is not None

    def subscriptions(self) -> dict:
        with self._lock:
            return {u: sorted(evs) for u, evs in self._webhooks.items()}

    def _dispatch_webhooks(self, evt: dict):
        with self._lock:
            targets = [u for u, evs in self._webhooks.items()
                       if "*" in evs or evt["type"] in evs]
        for url in targets:
            threading.Thread(
                target=self._post_webhook, args=(url, evt), daemon=True
            ).start()

    @classmethod
    def _post_webhook(cls, url: str, evt: dict):
        try:
            payload = json.dumps(evt, ensure_ascii=False, default=str).encode()
            req = urllib.request.Request(
                url, data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=cls._WEBHOOK_TIMEOUT)
        except Exception:
            # Best-effort : un plugin qui ne répond plus ne doit jamais
            # remonter d'erreur dans l'app ni bloquer d'autres threads.
            signaler_erreur()
