"""Manuel système de Serena pour la page : docstrings, man/help, paquets RPM et mots-clés. Lecture seule."""
from __future__ import annotations

from pathlib import Path

from .edition import _serena
from .explorateur import _OPS, explorer

_PAQUETS: list = []


def manuel(projet: str, racine: Path, action: str, q: dict) -> dict:
    i18n = _serena("i18n")
    if action == "accueil":
        rpm, mc = _serena("rpm_systeme"), _serena("mots_cles")
        return {"rpm": bool(rpm.disponible()), "langages": [(x, mc.NOMS[x]) for x in mc.LANGAGES]}
    if action == "liste":
        source = q.get("source", "")
        if source not in ("py_installed", "commands_path"):
            raise ValueError(source)
        return explorer(projet, racine, "py", {"action": "liste", "source": source})
    if action == "ouvrir":
        return explorer(projet, racine, "py", {"action": "ouvrir", "id": q["id"]})
    if action == "lire":
        op, doc = _OPS[projet, q["id"]], _serena("widgets.doc_blocs")
        if (op.extra or {}).get("_is_command_node"):
            aide = _serena("widgets.shell_command_analyzer")
            textes = {"man": aide.get_command_man_text(op.symbol) or "", "help": aide.get_command_builtin_help(op.symbol) or ""}
            choix = q.get("doc") or ("man" if textes["man"] else "help")
            return {"blocs": doc.blocs_commande(textes[choix]), "doc": choix, "docs": [k for k, v in textes.items() if v]}
        texte = _serena("widgets.manuel_systeme").doc_python(op)
        return {"blocs": doc.blocs_docstring(texte) if texte else []}
    if action == "mots":
        mc, lg = _serena("mots_cles"), q.get("langage", "")
        if lg not in mc.LANGAGES:
            raise ValueError(lg)
        return {"mots": [{"mot": m, "sens": i18n.t(mc.cle(lg, m, "meaning")), "usage": i18n.t(mc.cle(lg, m, "usage")),
                          "equivalents": [f"{mc.NOMS[x]} : {v}" for x, v in mc.equivalents(lg, m)]} for m in mc.MOTS[lg]]}
    rpm = _serena("rpm_systeme")
    if action == "paquets":
        _PAQUETS[:] = rpm.lister_installes()
        return {"paquets": [{"id": n, "nom": p.get("nom") or p.get("name") or str(p)} for n, p in enumerate(_PAQUETS)]}
    if action == "paquet":
        p, res = _PAQUETS[int(q["id"])], {}
        for cle, lire in (("info", rpm.explications), ("docs", rpm.documents), ("fichiers", rpm.fichiers)):
            try:
                res[cle] = lire(p)
            except Exception as exc:        # une lecture qui échoue n'empêche pas les deux autres
                res[cle] = str(exc)
        if isinstance(res["fichiers"], list):
            res["fichiers"] = res["fichiers"][:1000]
        return res
    raise ValueError(action)
