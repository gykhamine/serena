"""Pont vers Gykhamine Studio : journal, notifications, éditeur, projet ouvert, configuration et API HTTP locale.

Tout est facultatif : hors de l'application (tests, script) chaque méthode retombe sur un comportement neutre.
Deux niveaux d'intégration :
  1. EN PROCESSUS — `parent` (fenêtre principale), `log_callback`, `on_open_in_editor` reçus à la construction (contrat des plugins) ;
  2. HTTP — ApiClient, l'API locale http://127.0.0.1:47421/api/v1 (à activer : réglages « plugin_api_enabled »), voir README.md.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


class ApiClient:
    """Client de l'API HTTP des plugins (stdlib seule). Réponses : {"ok": true, "data": ...} ou {"ok": false, "error": ...}."""

    def __init__(self, port: int = 47421, token: str = "", host: str = "127.0.0.1"):
        self.base, self.token = f"http://{host}:{port}/api/v1", token

    def call(self, method: str, route: str, body: dict | None = None, timeout: float = 3.0) -> dict:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.base + route, data=data, method=method.upper())
        req.add_header("Content-Type", "application/json")
        if self.token:
            req.add_header("X-GY-Plugin-Token", self.token)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            try:
                return json.loads(e.read().decode("utf-8"))
            except ValueError:
                return {"ok": False, "error": f"HTTP {e.code}"}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "error": str(e)}

    def get(self, route: str, **kw) -> dict:
        return self.call("GET", route, **kw)

    def post(self, route: str, body: dict | None = None, **kw) -> dict:
        return self.call("POST", route, body or {}, **kw)

    def ping(self) -> bool:
        return bool(self.get("/ping").get("ok"))


class Host:
    def __init__(self, parent=None, log_callback=None, on_open_in_editor=None):
        self.parent, self._log, self._editeur = parent, log_callback, on_open_in_editor

    @property
    def app(self):
        """Application (Adw.Application de Gykhamine Studio) ou None hors application."""
        try:
            return self.parent.get_application() if self.parent is not None else None
        except Exception:
            return None

    @property
    def connected(self) -> bool:
        return self.app is not None

    def log(self, msg: str) -> None:
        if self._log:
            try:
                self._log(msg)
                return
            except Exception:
                pass
        print(msg)

    def toast(self, msg: str) -> None:
        app = self.app
        try:
            if app is not None:
                app._show_toast(msg)
                return
        except Exception:
            pass
        self.log(msg)

    def config(self, key: str, default=None):
        app = self.app
        try:
            return app.config.get(key, default) if app is not None else default
        except Exception:
            return default

    def project_root(self) -> Path | None:
        app = self.app
        root = getattr(app, "project_root", None) if app is not None else None
        return Path(root) if root else None

    def exports_dir(self) -> Path:
        """Où écrire les fichiers produits : <projet ouvert>/exports, sinon data/exports du plugin."""
        base = self.project_root() or (RACINE / "data")
        return base / "exports"

    def open_in_editor(self, path) -> bool:
        if self._editeur:
            try:
                self._editeur(str(path))
                return True
            except Exception:
                return False
        return False

    def api(self) -> ApiClient:
        return ApiClient(int(self.config("plugin_api_port", 47421) or 47421), str(self.config("plugin_api_token", "") or ""))

    def window_controls(self, win, title: str) -> bool:
        """Applique la règle de l'application « pas d'en-tête système sur les dialogues » (config.enable_window_controls) si elle existe."""
        for nom, mod in list(sys.modules.items()):
            fn = getattr(mod, "enable_window_controls", None) if nom.endswith(".config") else None
            if callable(fn):
                try:
                    fn(win, title)
                    return True
                except Exception:
                    return False
        return False
