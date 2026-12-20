"""ai_instances — serveurs de modèles IA lancés EN PARALLÈLE (Llama, Whisper, CrispASR), un par port. Zéro GTK, testable sans interface.

Avant : un seul serveur par type, nommé « llama » / « whisper » / « crispasr_tts ». Maintenant : une liste. Chaque serveur est identifié par son
port ; son process s'appelle `<service>_<port>` (llama_8080, llama_8083, crispasr_tts_8082…), ce que le panneau sait déjà regrouper en un seul
voyant (même convention que gunicorn_8001). Le registre garde de quoi RELANCER chaque serveur (réglages complets), même arrêté ; les serveurs
encore vivants mais lancés avant (ou hors de l'appli) sont découverts par leur ligne de commande et adoptés : on peut les arrêter et les relancer.

Noms de service (clés de `AiServicesMixin._AI_SERVICES`) : llama, whisper, crispasr_tts. Types de rotation (model_rotation) : llama, whisper, crispasr."""
from __future__ import annotations

import os
import shlex
import subprocess
from dataclasses import dataclass, field

from . import model_rotation as rot
from .net_dualstack import to_dual_stack_host

# service -> (motif pgrep/pkill -f, type de rotation, port par défaut)
SERVICES = {"llama": ("llama-server", "llama", 8080), "whisper": ("whisper-server", "whisper", 8081), "crispasr_tts": ("crispasr", "crispasr", 8082)}
KIND = {n: v[1] for n, v in SERVICES.items()}
NAME = {v[1]: n for n, v in SERVICES.items()}


def proc_name(name: str, port) -> str:
    """Clé de `ControlPanel.processes` du serveur de ce service sur ce port."""
    return f"{name}_{int(port)}"


def port_pattern(name: str, port) -> str:
    """Motif (regex étendue, pour pgrep/pkill -f) des processus de CE serveur seulement : le service ET son port exact (8080 ≠ 80800)."""
    return f"{SERVICES[name][0]}.*--port {int(port)}( |$)"


# ───────────────────────────── découverte ─────────────────────────────
def parse_cmdline(name: str, ligne: str):
    """Ligne `pid commande…` de pgrep -a -> {"port","host","model","models_dir","argv"} ; None si ce n'est pas un serveur de ce service avec un --port.
    Les enveloppes (sudo -n, pkexec --keep-cwd env X=…) sont retirées : `argv` repart du binaire, préfixé de `sudo` pour une relance identique."""
    try:
        parts = shlex.split(ligne)
    except ValueError:
        parts = ligne.split()
    if parts and parts[0].isdigit():
        parts = parts[1:]
    motif = SERVICES[name][0]
    idx = next((i for i, a in enumerate(parts) if os.path.basename(a).startswith(motif)), None)
    if idx is None:
        return None
    argv = parts[idx:]

    def opt(*noms):
        for i, a in enumerate(argv[:-1]):
            if a in noms:
                return argv[i + 1]
        return ""

    port = opt("--port")
    if not port.isdigit():
        return None
    return {"port": str(int(port)), "host": opt("--host"), "model": opt("-m", "--model"), "models_dir": opt("--models-dir"), "argv": ["sudo", *argv]}


def discover(name: str) -> dict:
    """Serveurs de ce service actuellement vivants sur la machine : {port: infos}. Un appel pgrep (à faire hors thread GTK)."""
    motif = SERVICES[name][0]
    try:
        sortie = subprocess.run(["pgrep", "-af", f"[{motif[0]}]{motif[1:]}"], capture_output=True, text=True, timeout=3).stdout.splitlines()
    except Exception:
        return {}
    trouves: dict = {}
    for ligne in sortie:
        info = parse_cmdline(name, ligne)
        if info and info["port"] not in trouves:
            trouves[info["port"]] = info
    return trouves


# ───────────────────────────── registre ─────────────────────────────
@dataclass
class Instance:
    name: str
    port: str
    host: str = "127.0.0.1"
    model: str = ""
    params: dict = field(default_factory=dict)   # réglages complets du lancement (vide pour un serveur adopté)
    argv: list = field(default_factory=list)
    cwd: str = ""
    routeur: bool = False
    adopted: bool = False
    alive: bool = False

    @property
    def pname(self) -> str:
        return proc_name(self.name, self.port)


class Registry:
    def __init__(self):
        self._d: dict = {n: {} for n in SERVICES}

    def get(self, name, port):
        return self._d[name].get(str(port))

    def put(self, inst: Instance) -> Instance:
        self._d[inst.name][str(inst.port)] = inst
        return inst

    def forget(self, name, port) -> None:
        self._d[name].pop(str(port), None)

    def list(self, name) -> list:
        return sorted(self._d[name].values(), key=lambda i: int(i.port))

    def alive_count(self, name) -> int:
        return sum(1 for i in self._d[name].values() if i.alive)

    def sync(self, name, trouves: dict, ports_vivants) -> None:
        """Recale le registre sur l'état réel : adopte les serveurs découverts, met à jour « vivant », oublie un serveur adopté disparu
        (un serveur lancé ici reste listé une fois arrêté : on peut le relancer)."""
        vivants = {str(p) for p in ports_vivants} | set(trouves)
        for port, info in trouves.items():
            if port not in self._d[name]:
                argv = info["argv"]
                self._d[name][port] = Instance(name, port, host=info["host"] or "127.0.0.1", model=info["model"] or info["models_dir"],
                                               argv=argv, cwd=os.path.dirname(os.path.abspath(argv[1])) if len(argv) > 1 else "",
                                               routeur=bool(info["models_dir"] and not info["model"]), adopted=True)
        for port, inst in list(self._d[name].items()):
            inst.alive = port in vivants
            if inst.adopted and not inst.alive:
                del self._d[name][port]


# ───────────────────────────── commandes ─────────────────────────────
def build_cmd(name: str, p: dict, routeur: bool = False) -> list:
    """Commande complète (sudo en tête, repris par _run_cmd : sudo -n puis pkexec) d'un serveur. p : server_path, model_path, host, port,
    et pour CrispASR codec_path, voice_dir, backend, voice ; cfg (facultatif) pour --models-max en mode routeur Llama."""
    hote, port, serveur, modele = to_dual_stack_host(p.get("host") or "127.0.0.1"), str(p["port"]), p["server_path"], p["model_path"]
    if name == "llama":
        if routeur:
            return ["sudo", serveur, *rot.llama_router_args(p.get("cfg") or {}, modele), "--host", hote, "--port", port]
        return ["sudo", serveur, "-m", modele, "--host", hote, "--port", port]
    if name == "whisper":
        return ["sudo", serveur, "-m", modele, "--host", hote, "--port", port]
    cmd = ["sudo", serveur, "--server", "-m", modele, "--backend", p.get("backend") or "kokoro", "--host", hote, "--port", port]
    if p.get("codec_path"):
        cmd += ["--codec-model", p["codec_path"]]
    if p.get("voice_dir"):
        cmd += ["--voice-dir", p["voice_dir"]]
    if p.get("voice"):
        cmd += ["--voice", p["voice"]]
    return cmd


def with_model(inst: Instance, path: str) -> None:
    """Nouveau modèle d'un serveur (après changement à chaud ou relance) : la prochaine relance utilisera celui-là."""
    inst.model = path
    if inst.params:
        inst.params["model_path"] = path
    for i, a in enumerate(inst.argv[:-1]):
        if a in ("-m", "--model"):
            inst.argv[i + 1] = path
