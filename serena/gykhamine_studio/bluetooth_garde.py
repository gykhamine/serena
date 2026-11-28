"""bluetooth_garde — le Bluetooth est souvent activé par défaut au démarrage ; une tâche de fond le coupe (sécurité).

Au démarrage de l'application (app/core.py::_on_work_dir_confirmed ; réglage bluetooth_couper_demarrage = false pour s'en passer),
un fil daemon applique DIRECTEMENT les commandes Linux, sans attendre que l'adaptateur soit « actif » :
    rfkill block bluetooth          (le blocage tient même si bluetoothd/le bureau rallume l'adaptateur ensuite)
    bluetoothctl power off          (en plus, si l'adaptateur est déjà allumé)
On recommence toutes les 10 s pendant ~5 min tant qu'aucune radio Bluetooth n'est vue bloquée (l'adaptateur peut apparaître tard).
Ne lève jamais ; aucun privilège demandé. Un déblocage manuel ultérieur reste possible : la tâche s'arrête dès que la coupure est vérifiée."""
import json
import shutil
import subprocess
import threading
import time

from .erreurs import signaler_erreur

_ESSAIS, _PAUSE = 30, 10   # ~5 min de veille pour un adaptateur qui apparaît tard


def _run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=8)


def _rfkill_devs():
    """Liste des radios Bluetooth vues par rfkill ([] si aucune, None si rfkill absent/illisible)."""
    if not shutil.which("rfkill"):
        return None
    try:
        data = json.loads(_run("rfkill", "-J", "list", "bluetooth").stdout or "{}")
        return next(iter(data.values()), [])   # la clé racine change d'une version d'util-linux à l'autre
    except (OSError, ValueError, subprocess.SubprocessError):
        signaler_erreur()
        return None


def _powered():
    """True si bluetoothctl dit « Powered: yes », False sinon, None si bluetoothctl absent/illisible."""
    if not shutil.which("bluetoothctl"):
        return None
    try:
        return "Powered: yes" in _run("bluetoothctl", "show").stdout
    except (OSError, subprocess.SubprocessError):
        signaler_erreur()
        return None


def est_actif():
    """True si une radio Bluetooth est active (débloquée OU allumée), False si coupée/absente, None si illisible."""
    devs, powered = _rfkill_devs(), _powered()
    if devs is None and powered is None:
        return None
    debloquee = bool(devs) and any(d.get("soft") == "unblocked" and d.get("hard") == "unblocked" for d in devs)
    return debloquee or bool(powered)


def _coupe_verifiee():
    """True si la coupure est constatée : tous les adaptateurs rfkill bloqués, sinon (pas de rfkill) bluetoothctl « Powered: no »."""
    devs = _rfkill_devs()
    if devs:
        return all(d.get("soft") == "blocked" or d.get("hard") == "blocked" for d in devs)
    if devs is None:
        return _powered() is False
    return False   # rfkill n'a encore vu aucun adaptateur : on réessaiera


def desactiver():
    """Applique les commandes de coupure sans condition. Retourne True si la coupure est vérifiée."""
    for cmd in (("rfkill", "block", "bluetooth"), ("bluetoothctl", "power", "off")):
        if shutil.which(cmd[0]):
            try:
                _run(*cmd)
            except (OSError, subprocess.SubprocessError):
                signaler_erreur()
    return _coupe_verifiee()


def _boucle():
    from gi.repository import GLib
    from .config import global_log
    from .i18n import t
    try:
        if not shutil.which("rfkill") and not shutil.which("bluetoothctl"):
            return   # rien à faire
        for _ in range(_ESSAIS):
            if desactiver():
                GLib.idle_add(global_log, t("bluetooth_garde.py:desactive"))
                return
            time.sleep(_PAUSE)
        if est_actif():
            GLib.idle_add(global_log, t("bluetooth_garde.py:echec"))
    except Exception:
        signaler_erreur()


def demarrer():
    """Lance la tâche de fond (fil daemon) ; à appeler une seule fois, au démarrage."""
    threading.Thread(target=_boucle, name="bluetooth-garde", daemon=True).start()
