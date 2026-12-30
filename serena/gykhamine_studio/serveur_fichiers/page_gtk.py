"""Dernier onglet de la page : le projet ouvert dans GTK (l'application sur le serveur), et en ouvrir un autre.

Passe par /gestion (actions « etat » et « ouvrir »). Jamais en accès public.
"""
from __future__ import annotations
from .charger_js import js as _js

import html

CARTE = ('<details class="carte" open id="gtkp" data-onglet="{titre}"><summary>{titre}</summary>\n<p>{courant}<br><b id="gtka" aria-live="polite">…</b></p>\n<label for="gtks">{choisir}</label><select id="gtks" disabled></select>\n<button id="gtko" type="button" disabled data-cours="{cours}" data-aucun="{aucun}" data-erreur="{erreur}">{ouvrir}</button>\n<button id="gtkr" type="button" hidden>{retour}</button>\n<div id="gtkg" hidden data-ok="{reglage_ok}"><label for="gtkn">{entree}</label><select id="gtkn"></select>\n<label><input id="gtkau" type="checkbox" style="width:auto"> {auto}</label><label><input id="gtkpl" type="checkbox" style="width:auto"> {plein}</label>\n<button id="gtkl" type="button">{lancer}</button><button id="gtkls" type="button">{separe}</button></div>\n<div id="gtkx" hidden data-admin="{code_requis}"><p id="gtkq"></p>\n<button id="gtki" type="button" data-eq="{ext_question}" data-ei="{ext_installer}" data-em="{ext_maj}" data-pq="{plugin_question}" data-pi="{plugin_installer}" data-pm="{plugin_maj}"></button></div>\n<p id="gtkok" role="status"></p>\n<p id="gtke" role="alert" hidden></p></details>\n<script>' + _js("page_gtk.CARTE.1.js") + '</script>')


def onglet(textes: dict) -> str:
    return CARTE.format(**{c: html.escape(textes["gtk_" + c]) for c in ("titre", "courant", "choisir", "ouvrir", "retour", "ext_question", "ext_installer", "ext_maj", "plugin_question", "plugin_installer", "plugin_maj", "entree", "auto", "plein", "lancer", "separe", "reglage_ok", "cours", "aucun", "erreur")}, code_requis=html.escape(textes["sys_admin"]))
