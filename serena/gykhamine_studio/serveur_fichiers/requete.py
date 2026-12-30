"""Gestionnaire HTTP, assemblé à partir des mixins."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler
from .requete_acces import (_Acces)
from .requete_admin import (_Admin)
from .requete_canal import (_Canal)
from .requete_contenus import (_Contenus)
from .requete_projets import (_Projets)
from .requete_routes import (_Routes)
from .requete_taches import (_Taches)
from .page_appli import (_Appli)


from .page_llama import _Llama


class _Requete(_Llama, _Appli, _Taches, _Acces, _Contenus, _Canal, _Routes, _Projets, _Admin, BaseHTTPRequestHandler):
    server_version = "Serena"
    sys_version = ""
    timeout = 90
