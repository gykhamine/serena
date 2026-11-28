"""Signaleur de longueur : un point rouge quand un bloc ou un fichier de code dépasse la norme.
==========================================================================================
Demande du 02/11/2026 : un bloc de plus de 200 lignes devient dangereux, un fichier de plus de 1000 lignes aussi.
On les SIGNALE seulement (point rouge + infobulle) : rien ne bloque, rien ne casse, aucune sauvegarde refusée.
Source unique : les deux seuils ci-dessous, la pastille et son CSS. Utilisée par BlockCard (blocs) et BlockEditorView
(fichier) ; tout autre éditeur de code qui veut le signal appelle pastille() puis signaler().
"""
from __future__ import annotations

from ...i18n import tf

SEUIL_BLOC = 200       # lignes : au-delà, le bloc est signalé
SEUIL_FICHIER = 1000   # lignes : au-delà, le fichier est signalé
_CLE = {"bloc": "widgets/nocode/signaleur_longueur.py:tip:bloc",
        "fichier": "widgets/nocode/signaleur_longueur.py:tip:fichier"}


def nb_lignes(texte) -> int:
    """Nombre de lignes d'un texte (même calcul partout : badge « N l. », pastille, barre d'état)."""
    return len((texte or "").splitlines())


def pastille():
    """Point rouge (dessiné en CSS, ni emoji ni icône), caché tant que la longueur reste dans la norme."""
    from gi.repository import Gtk   # import tardif : css() reste utilisable hors GTK (tests)
    p = Gtk.Box(valign=Gtk.Align.CENTER, visible=False)
    p.add_css_class("gy-alerte-longueur")
    return p


def signaler(p, n: int, genre: str) -> bool:
    """Affiche/cache la pastille selon n lignes pour `genre` (« bloc » ou « fichier »). Ne bloque jamais rien."""
    seuil = SEUIL_BLOC if genre == "bloc" else SEUIL_FICHIER
    trop = n > seuil
    p.set_visible(trop)
    p.set_tooltip_text(tf(_CLE[genre], n, seuil) if trop else None)
    return trop


def css() -> str:
    return (".gy-alerte-longueur { min-width: 9px; min-height: 9px; border-radius: 50%; background-color: #e5484d; "
            "margin: 0 4px; }\n")
