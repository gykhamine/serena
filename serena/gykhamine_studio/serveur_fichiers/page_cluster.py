"""page_cluster — page web : DNS + DHCP et cluster (route /ops, actions « cl_ », logique widgets/control_panel/web_cluster.py)."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("page_cluster.SCRIPT.1.js") + '</script>')
