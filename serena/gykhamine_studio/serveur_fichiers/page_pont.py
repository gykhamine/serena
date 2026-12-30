"""Pont entre la page d'un script (iframe isolée) et le serveur : ses boutons lancent les compétences de son projet.

La page envoie à son parent {serena: "lancer", script, donnees?, fichiers?} | {serena: "fichier", nom} | {serena: "repondre", valeur} | {serena: "arreter"} et reçoit
{serena: "etat", script, etat, journal, demande, fichiers, resultat}. Le code d'accès reste dans la page de Serena."""
from .charger_js import js as _js
import json

from .page_appareil import SCRIPT as _APPAREIL

SCRIPT = ('<script>' + _js("page_pont.SCRIPT.1.js") + '</script>')


def script_pont(code: str, projet: str, boite: str, scripts: list[str], fermer: str, textes: dict | None = None) -> str:
    conf = json.dumps({"code": code, "projet": projet, "boite": boite, "scripts": scripts, "fermer": fermer,
                       "introuvable": (textes or {}).get("fp_pont_introuvable", ""), "nonExpose": (textes or {}).get("fp_pont_non_expose", "")})
    t = {k: v for k, v in (textes or {}).items() if k.startswith("ap_")}
    libelles = json.dumps({**t, "fermer": fermer}).replace("<", "\\u003c")
    return (f"<script>window.APPAREIL_T={libelles}</script>" + _APPAREIL
            + SCRIPT.replace("__CONF__", conf.replace("<", "\\u003c")))
