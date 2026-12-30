"""page_services — page web : mini control panel PostgreSQL, Redis, NFS (route /services, logique widgets/mini_services.py)."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("page_services.SCRIPT.1.js") + '</script>')


def carte(textes: dict) -> str:
    from html import escape
    t = {k: escape(textes["ms_" + k]) for k in ("titre", "code_admin", "actualiser")}
    return (f'<details class="carte" open id="msc" data-onglet="{t["titre"]}"><summary>{t["titre"]}</summary>'
            f'<button id="msr" type="button">{t["actualiser"]}</button><div id="msz"></div><div id="opz"></div><div id="clz"></div></details>')
