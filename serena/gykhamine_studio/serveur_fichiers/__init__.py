"""Serveur de fichiers — Serena.

Un appareil du réseau local (téléphone, autre PC) ouvre la page : il envoie des fichiers (ils arrivent dans le dossier choisi)
et télécharge ce que Serena met à disposition : les fichiers du bac et les projets exportés en ZIP.
Sans GTK ni dépendance : http.server (sockets) de la bibliothèque standard.
Sécurité : réseau local seulement, code à 6 chiffres, jamais d'écrasement, jamais de fichier caché créé.
"""
from __future__ import annotations

import hashlib
import hmac
import errno
import base64
import html
import importlib.util
import io
import ipaddress
import json
import os
import re
import secrets
import mimetypes
import shlex
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import unicodedata
import zipfile
import zlib
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from urllib.parse import quote
from urllib.parse import unquote
from urllib.parse import urlsplit
from urllib.parse import urlencode
try:
    from .. import serveurs_projet
except ImportError:
    import serveurs_projet
try:
    from .. import inventaire
except ImportError:
    import inventaire
try:
    from ..canal import scripts_projet
except ImportError:
    from canal import scripts_projet
try:
    from ..parametres_script import analyser
except ImportError:
    from parametres_script import analyser
try:
    from ..parametres_script import construire
except ImportError:
    from parametres_script import construire
try:
    from ..doc_api import BUTS as BUTS_API
except ImportError:
    from doc_api import BUTS as BUTS_API
try:
    from ..doc_api import TEXTES as TEXTES_API
except ImportError:
    from doc_api import TEXTES as TEXTES_API
try:
    from ..doc_api import sections as sections_api
except ImportError:
    from doc_api import sections as sections_api
try:
    from ..types_projets import COULEURS
except ImportError:
    from types_projets import COULEURS
try:
    from ..types_projets import type_carte
except ImportError:
    from types_projets import type_carte
try:
    from .. import certificat_ssl
except ImportError:
    import certificat_ssl
from .reglages import (PORT, ESSAIS_TOTAL, LONGUEUR_CODE, CONNEXIONS_MAX, SESSIONS_MAX, LOGO, ICONE,
    ESSAIS_MAX, BLOC, MARGE_DISQUE, MEMOIRE_MAX, SERVICE_NOTIF, TEXTES, ZONES, MEMOIRE_MAJ,
    FICHIER_EXCLUSIONS)
from .reseau import (adresse_locale, CERTIFICAT_SERENA, CLE_SERENA, chemins_certificat, contexte_tls)
from .fichiers import (dossier_personnel, rendre_au_proprietaire, telechargements, nom_sur, avec_extension,
    _reserver, nouveau_code, code_valide, suppression_permise, lire_etat, ecrire_etat, lister,
    preparer_partage, ajouter_au_bac)
from .projets import (_origine_zip, lire_exclusions, _copier_projet, _zipper, exporter_projet, DUREE_CACHE,
    _cache_zip, _verrou_cache, _etat_projet, _oublier_zip, _zip_en_cache, installer_projet, dans_projet,
    contient_protege, contenu_dossier, modifies_git, empreinte, _crc, fichiers_identiques, completer_zip)
from .depot_git import (HORS_LIGNE, _SANS_RESEAU, hors_ligne, synchroniser_git)
from .rendu import (decoder, _IMAGES, _type_lecture, _charger_palette, _PALETTE, _LANGAGES, _colorer,
    _MARQUES_TYPES, _libelle_projet, _css_types, _css_code, _CSS_CHAMPS, _AJUSTE_TEXTE)
from .page_modele import (_PAGE)
from .session import (_uids_serveur, _uid_client, _cle_durable)
from .connexion import (_CONNEXION)
from .requete_acces import (_Acces)
from .requete_contenus import (_Contenus)
from .requete_canal import (_Canal)
from .requete_routes import (_Routes)
from .requete_projets import (_Projets)
from .requete_admin import (_Admin)
from .requete import (_Requete)
from .serveur import (_png_qr, _Serveur)
from .depot import (ServeurDepot)
