"""lid_switch — « Ignorer la fermeture du capot » (générique, indépendant d'Agent GY).

Pilote systemd-logind par un drop-in dédié /etc/systemd/logind.conf.d/90-gykhamine-lid.conf : logind.conf n'est JAMAIS
modifié (ses autres paramètres restent intacts) et la désactivation supprime simplement ce drop-in, ce qui restitue exactement
le comportement précédent (aucune copie de sauvegarde à restaurer, donc rien à corrompre). Un seul pkexec par bascule ;
la configuration est rechargée par SIGHUP (les sessions ouvertes ne sont pas interrompues). L'état affiché est relu depuis la
configuration FUSIONNÉE réelle (systemd-analyze cat-config), donc fidèle après redémarrage ou si un autre drop-in prend le dessus."""
import re, shutil, subprocess
from .i18n import t

DROPIN = "/etc/systemd/logind.conf.d/90-gykhamine-lid.conf"
_CONTENT = "[Login]\nHandleLidSwitch=ignore\nHandleLidSwitchExternalPower=ignore\n"


def available() -> bool:
    """Vrai si systemd-logind est présent et gérable (sinon le bouton n'a aucun effet)."""
    return bool(shutil.which("systemctl") and shutil.which("systemd-analyze")
                and subprocess.run(["systemctl", "cat", "systemd-logind.service"], capture_output=True).returncode == 0)


def is_ignored():
    """True/False d'après la configuration effective de logind ; None si illisible."""
    try:
        out = subprocess.run(["systemd-analyze", "cat-config", "systemd/logind.conf"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    val = {}
    for k, v in re.findall(r"^\s*(HandleLidSwitch(?:ExternalPower)?)\s*=\s*(\S*)", out, re.M):
        val[k] = v.lower()  # la dernière occurrence l'emporte, comme dans systemd
    base = val.get("HandleLidSwitch", "suspend")
    return base == "ignore" and val.get("HandleLidSwitchExternalPower", base) == "ignore"


def set_ignored(active: bool) -> tuple[bool, str]:
    """Applique la bascule (pkexec) puis relit l'état réel. Retourne (succès, message d'erreur éventuel)."""
    if not available():
        return False, t("lid_switch.py:r:36:22")
    sh = ("set -e; d=$(dirname '%s'); " % DROPIN + (
        "mkdir -p \"$d\"; t=$(mktemp \"$d/.lid.XXXXXX\"); printf '%%s' '%s' > \"$t\"; chmod 644 \"$t\"; mv -f \"$t\" '%s'; " % (_CONTENT, DROPIN)
        if active else "rm -f '%s'; " % DROPIN) + "systemctl kill -s HUP systemd-logind.service")
    try:
        proc = subprocess.run(["pkexec", "bash", "-c", sh], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    if proc.returncode != 0:
        return False, ((proc.stderr or proc.stdout).strip() or f"code {proc.returncode}")  # 126/127 = refus ou annulation pkexec
    if is_ignored() != active:
        return False, t("lid_switch.py:r:47:22")
    return True, ""
