"""Recherche de la page : par nom et par contenu (projet), filtre des arbres et des blocs."""
from .charger_js import js as _js

SCRIPT = ('<style>.rch input[type=search]{width:100%;box-sizing:border-box}.rch-res{max-height:45vh;overflow:auto}\n.rch-res button{display:block;width:100%;text-align:left;overflow-wrap:anywhere}.rch-res small{display:block;opacity:.7}</style>\n<script>' + _js("page_recherche.SCRIPT.1.js") + '</script>')
