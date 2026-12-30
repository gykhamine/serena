"""Rotation à chaud des modèles (model_rotation.py) contre de faux serveurs HTTP locaux.

    python3 -m unittest tests.test_model_rotation        (depuis le dossier PARENT du paquet)

Sans GTK ni vrai binaire : un faux routeur Llama (GET /models, POST /models/load), un faux whisper-server et un faux crispasr
(POST /load multipart, GET /health). Ce qui n'est PAS couvert : le comportement des vrais binaires."""
import importlib
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PKG = Path(os.environ.get("SERENA_PKG_DIR") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(PKG.parent))
mr = importlib.import_module(PKG.name + ".model_rotation")


class Faux(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, kind):
        self.kind, self.charge, self.posts, self.refuse_load = kind, "a", [], False
        self.entrees = [{"id": "a.gguf", "status": {"value": "loaded"}}, {"id": "b.gguf", "status": {"value": "unloaded"}}]
        super().__init__(("127.0.0.1", 0), _H)
        threading.Thread(target=self.serve_forever, daemon=True).start()


class _H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _rep(self, code, corps, ctype="application/json"):
        data = corps if isinstance(corps, bytes) else corps.encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        s = self.server
        if self.path == "/health":
            return self._rep(200, '{"status":"ok"}')
        if self.path == "/models" and s.kind == "llama":
            return self._rep(200, json.dumps({"data": s.entrees}))
        self._rep(404, "nope")

    def do_POST(self):
        s = self.server
        corps = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        s.posts.append((self.path, corps))
        if s.refuse_load:
            return self._rep(404, "not found")
        if self.path == "/models/load" and s.kind == "llama":
            mid = json.loads(corps)["model"]
            for e in s.entrees:
                e["status"] = {"value": "loaded" if e["id"] == mid else "unloaded"}
            return self._rep(200, '{"success":true}')
        if self.path == "/load" and s.kind != "llama":
            return self._rep(200, "Load was successful!", "text/plain")
        self._rep(404, "nope")


class Rotation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.racine = Path(self.tmp.name)
        for serveur in ("llama", "whisper", "crispasr"):      # un sous-dossier de modèles par serveur
            (self.racine / serveur).mkdir()
            for n in ("a.gguf", "b.gguf", "mmproj-x.gguf", "ggml-base.bin", "ggml-small.bin", "ggml-silero-v5.bin", "notes.txt"):
                (self.racine / serveur / n).write_bytes(b"x")
        self.d = self.racine / "llama"
        self.srv = []

    def tearDown(self):
        for s in self.srv:
            s.shutdown(); s.server_close()
        self.tmp.cleanup()
        mr._CHARGES.clear()

    def faux(self, kind):
        s = Faux(kind); self.srv.append(s); return s

    def cfg(self, kind, srv):
        cle = {"llama": "llama", "whisper": "whisper", "crispasr": "crispasr"}[kind]
        return {f"{cle}_host": "127.0.0.1", f"{cle}_port": str(srv.server_port),
                f"{cle}_model_path": str(self.racine / kind / ("ggml-base.bin" if kind == "whisper" else "a.gguf"))}

    def test_liste_ecarte_projecteur_vad_et_autres_extensions(self):
        cfg = self.cfg("llama", self.faux("llama"))
        self.assertEqual([Path(p).name for p in mr.list_models("llama", cfg)], ["a.gguf", "b.gguf"])
        cfg = self.cfg("whisper", self.faux("whisper"))
        self.assertEqual([Path(p).name for p in mr.list_models("whisper", cfg)], ["ggml-base.bin", "ggml-small.bin"])

    def test_un_sous_dossier_par_serveur(self):
        (self.racine / "ancien.gguf").write_bytes(b"x")
        cfg = {"llama_model_path": str(self.racine / "ancien.gguf")}      # ancien réglage, à la racine
        self.assertEqual({Path(p).parent.name for p in mr.list_models("llama", cfg)}, {"llama"})
        self.assertEqual(mr.resoudre("llama", str(self.racine / "a.gguf")), str(self.racine / "llama" / "a.gguf"))
        self.assertEqual(mr.resoudre("llama", str(self.racine / "ancien.gguf")), str(self.racine / "ancien.gguf"))

    def test_llama_bascule_sans_couper(self):
        s = self.faux("llama"); cfg = self.cfg("llama", s)
        r = mr.swap("llama", cfg, str(self.d / "b.gguf"))
        self.assertTrue(r.ok, r.message)
        self.assertEqual(cfg["llama_router_model_id"], "b.gguf")
        self.assertEqual(mr.loaded_model("llama", cfg), str(self.d / "b.gguf"))
        self.assertEqual(json.loads(s.posts[-1][1]), {"model": "b.gguf"})
        self.assertEqual(mr.llama_request_model(cfg), "b.gguf")

    def test_llama_id_sans_extension(self):
        s = self.faux("llama"); s.entrees = [{"id": "a", "status": "loaded"}, {"id": "b", "status": "unloaded"}]
        cfg = self.cfg("llama", s)
        self.assertTrue(mr.swap("llama", cfg, str(self.d / "b.gguf")).ok)
        self.assertEqual(cfg["llama_router_model_id"], "b")

    def test_llama_classique_demande_la_relance(self):
        s = self.faux("llama"); s.refuse_load = True
        r = mr.swap("llama", self.cfg("llama", s), str(self.d / "b.gguf"))
        self.assertFalse(r.ok); self.assertTrue(r.fallback)

    def test_whisper_et_crispasr_load(self):
        for kind, f in (("whisper", "ggml-small.bin"), ("crispasr", "b.gguf")):
            s = self.faux(kind); cfg = self.cfg(kind, s); cfg["crispasr_backend"] = "kokoro"
            r = mr.swap(kind, cfg, str(self.racine / kind / f))
            self.assertTrue(r.ok, r.message)
            chemin, corps = s.posts[-1]
            self.assertEqual(chemin, "/load"); self.assertIn(str(self.racine / kind / f).encode(), corps)
            self.assertEqual(mr.loaded_model(kind, cfg), str(self.racine / kind / f))
        self.assertIn(b"kokoro", corps)

    def test_load_refuse_demande_la_relance(self):
        s = self.faux("whisper"); s.refuse_load = True
        r = mr.swap("whisper", self.cfg("whisper", s), str(self.racine / "whisper" / "ggml-small.bin"))
        self.assertFalse(r.ok); self.assertTrue(r.fallback)

    def test_echecs_definitifs(self):
        s = self.faux("whisper"); cfg = self.cfg("whisper", s)
        r = mr.swap("whisper", cfg, str(self.racine / "whisper" / "absent.bin"))
        self.assertFalse(r.ok); self.assertFalse(r.fallback)
        s.shutdown(); s.server_close(); self.srv.remove(s)
        r = mr.swap("whisper", cfg, str(self.racine / "whisper" / "ggml-small.bin"))
        self.assertFalse(r.ok); self.assertFalse(r.fallback)

    def test_arguments_routeur(self):
        self.assertEqual(mr.llama_router_args({"llama_models_max": 2}, str(self.d / "a.gguf")),
                         ["--models-dir", str(self.d), "--models-max", "2"])
        self.assertEqual(mr.llama_router_args({}, str(self.d / "a.gguf"))[-1], "1")


class _Chat(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        corps = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.server.vus.append((self.path, json.loads(corps), self.headers.get("Authorization")))
        data = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)


class TestAiguillageAChaud(unittest.TestCase):
    """Bascule de port / adresse à chaud : la requête suivante part ailleurs, la configuration reste intacte."""

    def setUp(self):
        mr.clear_endpoint()
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), _Chat)
        self.srv.vus = []
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.port = str(self.srv.server_address[1])

    def tearDown(self):
        mr.clear_endpoint()
        self.srv.shutdown(); self.srv.server_close()

    def test_analyse_adresse(self):
        self.assertEqual(mr.parse_endpoint("http://h:8000")["url"], "http://h:8000/v1/chat/completions")
        self.assertEqual(mr.parse_endpoint("http://h/v1")["url"], "http://h/v1/chat/completions")
        self.assertEqual(mr.parse_endpoint("[::1]:8081"), {"host": "::1", "port": "8081", "url": ""})
        self.assertEqual(mr.parse_endpoint(":8081")["port"], "8081")
        for mauvais in ("", "h:0", "h:70000", "h:abc", "a b", "ftp://h", "[::1"):
            with self.assertRaises(ValueError):
                mr.parse_endpoint(mauvais)
        self.assertEqual(mr.valid_port(" 8081 "), "8081")
        with self.assertRaises(ValueError):
            mr.valid_port("99999")

    def test_cible_sans_et_avec_bascule(self):
        cfg = {"llama_host": "10.1.1.1", "llama_port": "8080"}
        self.assertEqual(mr.inference_target(cfg), ("", ""))
        mr.set_endpoint(port="9090")
        self.assertEqual(mr.inference_target(cfg), ("http://10.1.1.1:9090/v1/chat/completions", "local"))
        self.assertEqual(cfg, {"llama_host": "10.1.1.1", "llama_port": "8080"})        # configuration jamais touchée
        mr.set_endpoint(**mr.parse_endpoint("http://autre:1234"))
        self.assertEqual(mr.inference_target(cfg), ("http://autre:1234/v1/chat/completions", "libre"))
        mr.clear_endpoint()
        self.assertFalse(mr.endpoint_active())

    def test_port_sur_moteur_externe(self):
        mr.set_endpoint(port="9090")
        url, mode = mr.inference_target({"llama_url_externe": "https://api.exemple.com/v1"})
        self.assertEqual((url, mode), ("https://api.exemple.com:9090/v1/chat/completions", "externe"))

    def test_requete_suivante_part_par_le_nouveau_port(self):
        try:
            inf = importlib.import_module(PKG.name + ".ai_engine.inference")
        except Exception as exc:                                    # GTK/BD absents de cet environnement de test
            self.skipTest(f"inference non importable ici : {type(exc).__name__}")
        cfg = {"llama_host": "127.0.0.1", "llama_port": "1", "llama_cle_api": "SECRET", "llama_url_externe": ""}
        mr.set_endpoint(port=self.port)
        inf.record_token_usage = lambda *a, **k: None
        inf._moteur_inference_appel(cfg, {"messages": [], "stream": False}, timeout=10)
        self.assertEqual(self.srv.vus[-1][0], "/v1/chat/completions")
        mr.set_endpoint(**mr.parse_endpoint(f"http://127.0.0.1:{self.port}/v1"))
        inf._moteur_inference_appel(cfg, {"messages": []}, timeout=10)
        self.assertEqual(len(self.srv.vus), 2)
        self.assertIsNone(self.srv.vus[-1][2])                      # aucune clé d'API envoyée à une adresse saisie à la volée


if __name__ == "__main__":
    unittest.main()
