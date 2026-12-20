"""Démonstration de api.wrap / api.before / api.after (désactivée par défaut : réglage « demo_wrap »).

`api.after(obj, "methode", cb)` observe une méthode existante de l'application SANS la remplacer : cb(résultat, *args, **kwargs) est appelé après
l'original ; si cb échoue, l'erreur est journalisée et l'original a déjà eu lieu. Ici : on compte les notifications que Serena affiche.
Pour CHANGER un comportement : api.wrap(obj, "methode", lambda orig, *a, **k: ...) ; pour l'annuler : api.before(...) puis `return api.CANCEL`.
Tout est retiré automatiquement à la désactivation (même si une autre extension a enveloppé la même méthode entre-temps).
"""
from __future__ import annotations


def attach(api, journal, t) -> bool:
    app = api.app
    if not hasattr(app, "_show_toast"):   # méthode interne de Serena : absente = on n'enveloppe rien
        api.log(t("log.no_toast_method"))
        return False
    if "toast" not in journal.settings["track"]:
        journal.settings["track"].append("toast")

    def apres(_resultat, *a, **k):
        message = str(a[0]) if a else ""
        journal.record("toast", extra=message[:80])

    api.after(app, "_show_toast", apres)
    return True
