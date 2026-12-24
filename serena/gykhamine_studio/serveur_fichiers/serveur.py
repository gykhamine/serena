"""Serveur HTTP et QR code."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from .reglages import (CONNEXIONS_MAX)


def _png_qr(donnees: str):
    """Image PNG du QR code : module « qrcode », sinon commande « qrencode », sinon None."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        chemin = f.name
    try:
        import qrcode
        qrcode.make(donnees).save(chemin)
        return chemin
    except Exception:      # module absent ou incomplet (sans Pillow) : commande qrencode
        if not shutil.which("qrencode"):
            Path(chemin).unlink(missing_ok=True)
            return None
    r = subprocess.run(["qrencode", "-o", chemin, "-s", "8", donnees], capture_output=True, timeout=15)
    return chemin if r.returncode == 0 else None


class _Serveur(ThreadingHTTPServer):
    daemon_threads = True
    tls = None

    def __init__(self, *args):
        self._places = threading.BoundedSemaphore(CONNEXIONS_MAX)
        super().__init__(*args)

    def process_request(self, request, client_address):
        if not self._places.acquire(blocking=False):
            return self.shutdown_request(request)
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._places.release()

    def finish_request(self, request, client_address):
        if self.tls is None:
            return super().finish_request(request, client_address)
        request.settimeout(30)   # poignée de main dans le fil du client : n'arrête jamais les autres
        with self.tls.wrap_socket(request, server_side=True) as chiffre:
            super().finish_request(chiffre, client_address)

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if not isinstance(exc, OSError):   # certificat refusé ou connexion coupée : sans intérêt
            self.depot.sur_erreur(exc)
