"""Second facteur du serveur de fichiers : code à usage unique envoyé par SMS ou USSD (ModemManager), ou par e-mail."""
import re
import secrets
import shutil
import smtplib
import ssl
import subprocess
import threading
import time
from email.message import EmailMessage

VALIDITE, DELAI_RENVOI, ESSAIS = 300, 60, 5


def modem_disponible() -> bool:
    return bool(shutil.which("mmcli"))


def _mmcli(*args) -> str:
    r = subprocess.run(["mmcli", *args], capture_output=True, text=True, timeout=45)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip() or "mmcli")
    return r.stdout


def _modem() -> str:
    trouve = re.search(r"/Modem/(\d+)", _mmcli("-L"))
    if not trouve:
        raise RuntimeError("ModemManager: no modem")
    return trouve.group(1)


def modele_ussd(regles: str, operateur: str) -> str:
    """« Airtel=*123*{numero}*{code}#; MTN=… » -> modèle de l'opérateur de la SIM, sinon vide (SMS)."""
    for regle in regles.split(";"):
        nom, _, modele = regle.partition("=")
        if nom.strip() and nom.strip().lower() in operateur.lower() and "{code}" in modele:
            return modele.strip()
    return ""


def envoyer_modem(numero: str, texte: str, code: str, regles: str = "") -> None:
    if not re.fullmatch(r"\+?\d{6,15}", numero):
        raise ValueError(numero)
    modem = _modem()
    operateur = re.search(r"operator-name\s*:\s*(.+)", _mmcli("-m", modem, "-K"))
    ussd = modele_ussd(regles, operateur.group(1) if operateur else "")
    if ussd:
        commande = ussd.replace("{numero}", numero).replace("{code}", code)
        try:
            _mmcli("-m", modem, f"--3gpp-ussd-initiate={commande}")
        finally:
            subprocess.run(["mmcli", "-m", modem, "--3gpp-ussd-cancel"], capture_output=True, timeout=15)
        return
    texte = texte.replace("'", " ")
    sms = re.search(r"/SMS/\d+", _mmcli("-m", modem, f"--messaging-create-sms=text='{texte}',number='{numero}'"))
    if not sms:
        raise RuntimeError("ModemManager: SMS")
    try:
        _mmcli("-s", sms.group(0).rsplit("/", 1)[1], "--send")
    finally:
        subprocess.run(["mmcli", "-m", modem, f"--messaging-delete-sms={sms.group(0).rsplit('/', 1)[1]}"],
                       capture_output=True, timeout=15)


def envoyer_mail(cfg: dict, texte: str) -> None:
    message = EmailMessage()
    message["Subject"], message["From"], message["To"] = "Serena", cfg["smtp_user"], cfg["email"]
    message.set_content(texte)
    hote, port = cfg["smtp_hote"], int(cfg.get("smtp_port") or 465)
    contexte = ssl.create_default_context()
    if port == 465:
        serveur = smtplib.SMTP_SSL(hote, port, timeout=30, context=contexte)
    else:
        serveur = smtplib.SMTP(hote, port, timeout=30)
    with serveur:
        if port != 465:
            serveur.starttls(context=contexte)
        serveur.login(cfg["smtp_user"], cfg.get("smtp_mdp", ""))
        serveur.send_message(message)


def complet(cfg: dict) -> bool:
    """Le canal choisi a-t-il tout ce qu'il faut ?"""
    if cfg.get("canal") == "email":
        return all(cfg.get(k) for k in ("email", "smtp_hote", "smtp_user", "smtp_mdp"))
    return modem_disponible() and bool(re.fullmatch(r"\+?\d{6,15}", cfg.get("numero", "")))


def envoyer(cfg: dict, texte: str, code: str) -> None:
    if cfg.get("canal") == "email":
        envoyer_mail(cfg, texte)
    else:
        envoyer_modem(cfg.get("numero", ""), texte, code, cfg.get("ussd", ""))


class DoubleFacteur:
    def __init__(self, config=lambda: {}, envoi=envoyer):
        self.config, self._envoi = config, envoi        # relue à chaque fois : réglages pris sans redémarrage
        self._verrou = threading.Lock()
        self._code, self._expire, self._parti, self._essais = "", 0.0, 0.0, 0
        self._appareils = set()

    def actif(self) -> bool:
        return bool(self.config().get("actif"))

    def reconnu(self, jetons) -> bool:
        return any(j in self._appareils for j in jetons)

    def demander(self) -> None:
        """Envoie un code, sauf si le précédent vient de partir. Lève une exception si l'envoi échoue."""
        with self._verrou:
            maintenant = time.monotonic()
            if self._code and maintenant - self._parti < DELAI_RENVOI:
                return
            code = f"{secrets.randbelow(1_000_000):06d}"
            self._envoi(self.config(), f"Serena : {code}", code)
            self._code, self._parti, self._expire, self._essais = code, maintenant, maintenant + VALIDITE, 0

    def verifier(self, saisi: str) -> str:
        """Jeton de l'appareil si le code est juste (utilisable une fois), sinon vide."""
        with self._verrou:
            if not self._code or time.monotonic() > self._expire or self._essais >= ESSAIS:
                return ""
            self._essais += 1
            if not secrets.compare_digest(saisi.strip().encode(), self._code.encode()):
                return ""
            self._code = ""
            jeton = secrets.token_hex(32)
            self._appareils.add(jeton)
            return jeton
