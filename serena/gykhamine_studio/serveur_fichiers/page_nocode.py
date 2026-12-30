"""Vue no code de la page : arbre de nœuds d'un bloc (ajouter, modifier, déplacer, supprimer)."""
from .charger_js import js as _js

SCRIPT = ('<script>' + _js("page_nocode.SCRIPT.1.js") + '</script>')

SCRIPT = SCRIPT[:-len("</script>")] + (_js("page_nocode.SCRIPT.2.js") + '</script>')

SCRIPT = SCRIPT[:-len("</script>")] + (_js("page_nocode.SCRIPT.3.js") + '</script>')

SCRIPT = SCRIPT[:-len("</script>")] + (_js("page_nocode.SCRIPT.4.js") + '</script>')
