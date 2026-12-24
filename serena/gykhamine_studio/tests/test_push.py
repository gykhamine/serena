"""La fin d'un script part en Web Push, lisible par le seul navigateur abonné."""
import importlib, json, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG.parent))
push = importlib.import_module(PKG.name + ".push")
sf = importlib.import_module(PKG.name + ".serveur_fichiers")
canal = importlib.import_module(PKG.name + ".canal")
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class Push(unittest.TestCase):
    def test_fin_de_script(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        (base / "s.py").write_text("print('termine')")
        navigateur, auth = ec.generate_private_key(ec.SECP256R1()), b"a" * 16
        public = push._point(navigateur.public_key())
        k = canal.Canal(base / "canal")
        depot = sf.ServeurDepot(base, 0, canal=k)
        self.addCleanup(depot._http.server_close)
        depot.push.abonner({"endpoint": "https://push.example/x", "keys": {"p256dh": push._b64(public), "auth": push._b64(auth)}}, depot.code)
        with mock.patch.object(push.urllib.request, "urlopen") as envoi:
            k.lancer("p", base, base / "s.py")
            for _ in range(100):
                if envoi.called:
                    break
                time.sleep(.05)
            corps = envoi.call_args.args[0].data
            depot.push.envoyer({}, "autre code")
            self.assertEqual(envoi.call_count, 1)
        sel, serveur, chiffre = corps[:16], corps[21:86], corps[86:]
        partage = navigateur.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), serveur))
        secret = push._hkdf(auth, partage, b"WebPush: info\0" + public + serveur, 32)
        clair = AESGCM(push._hkdf(sel, secret, b"Content-Encoding: aes128gcm\0", 16)).decrypt(
            push._hkdf(sel, secret, b"Content-Encoding: nonce\0", 12), chiffre, None)
        self.assertIn("termine", json.loads(clair[:-1])["texte"])


if __name__ == "__main__":
    unittest.main()
