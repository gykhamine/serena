"""push — notifications envoyées par le serveur au navigateur (Web Push : RFC 8030, 8291, 8292), page fermée ou quittée.

Le message est chiffré pour le navigateur abonné ; il transite par le service push de son éditeur (Internet requis).
Tests : tests/test_push.py"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import struct
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


def _b64(donnees: bytes) -> str:
    return base64.urlsafe_b64encode(donnees).rstrip(b"=").decode()


def _octets(texte: str) -> bytes:
    return base64.urlsafe_b64decode(texte + "=" * (-len(texte) % 4))


def _point(cle) -> bytes:
    return cle.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def _hkdf(sel: bytes, secret: bytes, info: bytes, taille: int) -> bytes:
    return HKDF(hashes.SHA256(), taille, sel, info).derive(secret)


def chiffrer(message: bytes, p256dh: str, auth: str) -> bytes:
    """Corps « aes128gcm » que seul le navigateur abonné peut lire."""
    public_navigateur = _octets(p256dh)
    ephemere = ec.generate_private_key(ec.SECP256R1())
    public = _point(ephemere.public_key())
    partage = ephemere.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), public_navigateur))
    secret = _hkdf(_octets(auth), partage, b"WebPush: info\0" + public_navigateur + public, 32)
    sel = os.urandom(16)
    cle = _hkdf(sel, secret, b"Content-Encoding: aes128gcm\0", 16)
    nonce = _hkdf(sel, secret, b"Content-Encoding: nonce\0", 12)
    return sel + struct.pack("!IB", 4096, len(public)) + public + AESGCM(cle).encrypt(nonce, message + b"\x02", None)


class Push:
    def __init__(self, fichier, sur_erreur=lambda e: None):
        self.fichier, self.sur_erreur = Path(fichier), sur_erreur
        self._verrou = threading.Lock()

    def _lire(self) -> dict:
        try:
            return json.loads(self.fichier.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"abonnes": {}}

    def _ecrire(self, etat: dict):
        self.fichier.parent.mkdir(parents=True, exist_ok=True)
        temp = self.fichier.with_suffix(".tmp")
        with open(os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(etat, f)
        os.replace(temp, self.fichier)

    def _cle(self):
        with self._verrou:
            etat = self._lire()
            if "cle" not in etat:
                etat["cle"] = ec.generate_private_key(ec.SECP256R1()).private_bytes(
                    serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
                self._ecrire(etat)
        return serialization.load_pem_private_key(etat["cle"].encode(), None)

    def cle_publique(self) -> str:
        return _b64(_point(self._cle().public_key()))

    def abonner(self, abonnement: dict, code: str):
        adresse, cles = str(abonnement["endpoint"]), abonnement["keys"]
        if urlsplit(adresse).scheme != "https":
            raise ValueError(adresse)
        chiffrer(b"", cles["p256dh"], cles["auth"])      # clés invalides : refusées tout de suite
        self._cle()
        with self._verrou:
            etat = self._lire()
            etat["abonnes"][adresse] = {"p256dh": cles["p256dh"], "auth": cles["auth"],
                                        "code": hashlib.sha256(code.encode()).hexdigest()}
            self._ecrire(etat)

    def retirer(self, adresse: str):
        with self._verrou:
            etat = self._lire()
            if etat["abonnes"].pop(adresse, None):
                self._ecrire(etat)

    def _jeton(self, adresse: str, cle) -> str:
        cible = urlsplit(adresse)
        corps = ".".join(_b64(json.dumps(x).encode()) for x in (
            {"typ": "JWT", "alg": "ES256"},
            {"aud": f"{cible.scheme}://{cible.netloc}", "exp": int(time.time()) + 3600, "sub": "mailto:serena@example.com"}))
        r, s = decode_dss_signature(cle.sign(corps.encode(), ec.ECDSA(hashes.SHA256())))
        return corps + "." + _b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))

    def envoyer(self, message: dict, code: str):
        """Aux appareils abonnés avec le code d'accès actuel : un code réinitialisé coupe les anciens."""
        abonnes = self._lire()["abonnes"]
        attendu = hashlib.sha256(code.encode()).hexdigest()
        cle = self._cle() if abonnes else None
        for adresse, a in abonnes.items():
            if a["code"] != attendu:
                continue
            try:
                requete = urllib.request.Request(adresse, chiffrer(json.dumps(message).encode(), a["p256dh"], a["auth"]), {
                    "TTL": "86400", "Urgency": "high", "Content-Type": "application/octet-stream",
                    "Content-Encoding": "aes128gcm",
                    "Authorization": f"vapid t={self._jeton(adresse, cle)}, k={_b64(_point(cle.public_key()))}"})
                urllib.request.urlopen(requete, timeout=20).close()
            except urllib.error.HTTPError as exc:
                if exc.code in (404, 410):      # abonnement périmé
                    self.retirer(adresse)
                else:
                    self.sur_erreur(exc)
            except (OSError, ValueError) as exc:
                self.sur_erreur(exc)
