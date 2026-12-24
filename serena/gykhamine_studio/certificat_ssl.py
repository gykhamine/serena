"""certificat_ssl — certificat serveur PERSISTANT, signé par une autorité locale propre à cette installation.

L'autorité (<dossier de travail>/ssl/ac) est stable : installée une fois sur un téléphone, elle reste valable quand l'adresse IP change
et que le certificat serveur est refait. Ses contraintes de noms la limitent au réseau local (et au domaine demandé).

L'original vit dans <dossier de travail>/ssl (seul dossier qui survit au redémarrage du système live) ; /etc/pki/nginx, lu par
Gunicorn, Uvicorn, Nginx et le serveur de fichiers, n'en reçoit qu'une copie, remise en place à chaque démarrage de Serena.
Module pur (ni GTK). `lancer(argv)` exécute une commande en root et renvoie un CompletedProcess."""
import ipaddress
import os
import socket
import subprocess
import tempfile
from pathlib import Path

CERT, CLE = "/etc/pki/nginx/server.crt", "/etc/pki/nginx/private/server.key"
SUFFIXES = ("localhost", "local", "lan", "home.arpa", "onion")
RESEAUX = tuple(ipaddress.ip_network(r) for r in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8",
                                                  "169.254.0.0/16", "100.64.0.0/10"))


def originaux() -> tuple[Path, Path]:
    from .config import work_subdir
    dossier = work_subdir("ssl")
    return dossier / "server.crt", dossier / "private" / "server.key"


def root_silencieux(argv: list) -> subprocess.CompletedProcess:
    """Root sans jamais de fenêtre de mot de passe (démarrage)."""
    return subprocess.run(argv if os.geteuid() == 0 else ["sudo", "-n", *argv], capture_output=True, text=True, timeout=30,
                          stdin=subprocess.DEVNULL)


def _exiger(r: subprocess.CompletedProcess) -> None:
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout or "").strip()[-300:] or f"code {r.returncode}")


def _valide(cert: Path, cle: Path) -> bool:
    """Paire présente et certificat valide encore 30 jours."""
    return cert.is_file() and cle.is_file() and subprocess.run(
        ["openssl", "x509", "-checkend", str(30 * 86400), "-noout", "-in", str(cert)], capture_output=True, timeout=30).returncode == 0


def _reprendre_existant(lancer) -> bool:
    """Aucun original : la paire déjà présente dans /etc est reprise telle quelle dans le dossier de travail."""
    cert, cle = originaux()
    if cert.is_file() and cle.is_file():
        return False
    lus = [lancer(["cat", chemin]) for chemin in (CERT, CLE)]
    if any(r.returncode != 0 or not r.stdout for r in lus):
        return False
    for chemin, r, mode in ((cert, lus[0], 0o644), (cle, lus[1], 0o600)):
        chemin.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(chemin, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode), "w") as f:
            f.write(r.stdout)
    return True


def installer(lancer=root_silencieux) -> bool:
    """Copie l'original vers /etc/pki/nginx s'il diffère ; vrai si un fichier a changé. Sans original : rien n'est touché."""
    cert, cle = originaux()
    if not (cert.is_file() and cle.is_file()):
        return False
    change = False
    for source, cible, mode in ((cert, CERT, "644"), (cle, CLE, "600")):
        if lancer(["cmp", "-s", str(source), cible]).returncode != 0:
            _exiger(lancer(["install", "-D", "-m", mode, str(source), cible]))
            change = True
    if change and lancer(["systemctl", "is-active", "--quiet", "nginx"]).returncode == 0:
        _exiger(lancer(["systemctl", "reload", "nginx"]))
    return change


def autorite() -> tuple[Path, Path]:
    dossier = originaux()[0].parent / "ac"
    return dossier / "ac.crt", dossier / "ac.key"


def _openssl(*args) -> str:
    r = subprocess.run(["openssl", *map(str, args)], capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL)
    _exiger(r)
    return r.stdout


def _ip(nom: str):
    try:
        return ipaddress.ip_address(nom)
    except ValueError:
        return None


def adresses_locales() -> list[str]:
    """Adresses IPv4 privées de ce PC, sur toutes ses cartes (aucun paquet envoyé)."""
    trouvees = []
    try:
        r = subprocess.run(["ip", "-4", "-o", "addr", "show", "scope", "global"], capture_output=True, text=True, timeout=10)
        trouvees = [ligne.split()[3].split("/")[0] for ligne in r.stdout.splitlines()]
    except (OSError, subprocess.SubprocessError, IndexError):
        pass
    if not trouvees:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("10.255.255.255", 1))
                trouvees = [s.getsockname()[0]]
        except OSError:
            pass
    return [a for a in trouvees if _ip(a) and any(_ip(a) in r for r in RESEAUX)]


def _permis(nom: str, extras: list[str]) -> bool:
    ip = _ip(nom)
    if nom in extras:
        return True
    if ip:
        return any(ip in r for r in RESEAUX)
    return any(nom == s or nom.endswith("." + s) for s in SUFFIXES)


def _noms_certificat(cert: Path) -> list[str]:
    """Noms et adresses (SAN) d'un certificat."""
    texte = _openssl("x509", "-in", cert, "-noout", "-ext", "subjectAltName")
    return [e.strip().split(":", 1)[1] for e in texte.replace("\n", ",").split(",")
            if e.strip().startswith(("DNS:", "IP Address:"))]


def _a_nous(cert: Path) -> bool:
    """Émis par Serena (ancien auto-signé compris) ; un certificat apporté par l'utilisateur n'est jamais remplacé."""
    return "Gykhamine" in _openssl("x509", "-in", cert, "-noout", "-issuer")


def _signe_par_ac(cert: Path) -> bool:
    ac = autorite()[0]
    return ac.is_file() and subprocess.run(["openssl", "verify", "-CAfile", str(ac), str(cert)],
                                           capture_output=True, timeout=30).returncode == 0


def _creer_autorite(noms: list[str]) -> None:
    """Crée l'autorité, ou la refait si un nom demandé sort de ses contraintes (il faudra alors la réinstaller)."""
    ac, cle = autorite()
    liste = ac.with_name("noms.txt")
    extras = liste.read_text().split() if liste.is_file() else []
    if _valide(ac, cle) and all(_permis(n, extras) for n in noms):
        return
    extras = sorted(set(extras + [n for n in noms if not _permis(n, [])]))
    regles = [f"permitted;DNS:{n}" for n in (*SUFFIXES, *(e for e in extras if not _ip(e)))]
    regles += [f"permitted;IP:{r.network_address}/{r.netmask}" for r in RESEAUX]
    regles += [f"permitted;IP:{e}/255.255.255.255" for e in extras if _ip(e) and _ip(e).version == 4]
    ac.parent.mkdir(parents=True, exist_ok=True)
    conf = ac.with_name("ac.cnf")
    conf.write_text("[req]\nprompt=no\ndistinguished_name=dn\nx509_extensions=v3\n"
                    f"[dn]\nO=Gykhamine\nCN=Serena AC {socket.gethostname()[:40]}\n"
                    "[v3]\nbasicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n"
                    f"subjectKeyIdentifier=hash\nnameConstraints=critical,{','.join(regles)}\n")
    neufs = [c.with_name(c.name + ".neuf") for c in (ac, cle)]
    try:
        _openssl("req", "-x509", "-newkey", "rsa:4096", "-nodes", "-days", 3650, "-config", conf,
                 "-keyout", neufs[1], "-out", neufs[0])
        os.replace(neufs[1], cle)
        os.replace(neufs[0], ac)
        liste.write_text("\n".join(extras))
    finally:
        for neuf in neufs:
            neuf.unlink(missing_ok=True)


def _signer(noms: list[str], jours: int) -> None:
    cert, cle = originaux()
    ac, cle_ac = autorite()
    cle.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(cle.parent, 0o700)
    except OSError:
        pass   # clé FAT : pas de droits Unix
    neufs = [c.with_name(c.name + ".neuf") for c in (cert, cle)]   # un échec ne casse jamais la paire en place
    san = ",".join(f"{'IP' if _ip(n) else 'DNS'}:{n}" for n in noms)
    try:
        with tempfile.TemporaryDirectory() as d:
            demande, ext = Path(d) / "s.csr", Path(d) / "s.ext"
            ext.write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\n"
                           f"extendedKeyUsage=serverAuth\nauthorityKeyIdentifier=keyid\nsubjectAltName={san}\n")
            _openssl("req", "-new", "-newkey", "rsa:2048", "-nodes", "-keyout", neufs[1], "-out", demande,
                     "-subj", "/O=Gykhamine/CN=Serena")
            _openssl("x509", "-req", "-in", demande, "-CA", ac, "-CAkey", cle_ac, "-days", jours, "-extfile", ext,
                     "-set_serial", "0x" + os.urandom(16).hex(), "-out", neufs[0])
        for neuf, final in zip(neufs, (cert, cle)):
            os.replace(neuf, final)
    finally:
        for neuf in neufs:
            neuf.unlink(missing_ok=True)


def assurer(domaine: str = "localhost", jours: int = 365, forcer: bool = False, lancer=root_silencieux) -> bool:
    """Certificat conservé tant qu'il est valide, signé par l'autorité et qu'il couvre les adresses actuelles ; sinon refait
    dans le dossier de travail ; puis installé. Vrai s'il vient d'être généré."""
    cert, cle = originaux()
    if not forcer:
        _reprendre_existant(lancer)
    valide = not forcer and _valide(cert, cle)
    if valide and not _a_nous(cert):
        installer(lancer)
        return False
    anciens = _noms_certificat(cert) if cert.is_file() else []
    gardes = [n for n in anciens if not _ip(n)]          # domaines déjà demandés ; les anciennes adresses sont oubliées
    voulus = list(dict.fromkeys([domaine, *gardes, "localhost", socket.gethostname().split(".")[0] + ".local",
                                 "127.0.0.1", *adresses_locales()]))
    creer = not valide or not _signe_par_ac(cert) or not set(voulus) <= set(anciens)
    if creer:
        _creer_autorite(voulus)
        _signer(voulus, jours)
    installer(lancer)
    return creer


def certificat_autorite(certificat_servi: str) -> bytes | None:
    """Certificat public de l'autorité, seulement si c'est bien elle qui a signé le certificat d'origine."""
    try:
        if certificat_servi == CERT and _signe_par_ac(originaux()[0]):
            return autorite()[0].read_bytes()
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def restaurer() -> None:
    """Au démarrage : remet la copie système en place (ou met à l'abri une paire qui n'existe encore que dans /etc)."""
    if not _reprendre_existant(root_silencieux):
        installer()
