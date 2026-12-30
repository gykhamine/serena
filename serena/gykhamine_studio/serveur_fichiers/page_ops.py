"""page_ops — page web : réplication PostgreSQL / Redis / NFS et venv du projet ouvert (route /ops, logique widgets/control_panel/web_ops.py)."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("page_ops.SCRIPT.1.js") + '</script>')
