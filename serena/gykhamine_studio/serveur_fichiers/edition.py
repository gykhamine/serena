"""Édition manuelle d'un fichier depuis la page : découpage en blocs, remplacement et contrôle avec les fonctions de Serena."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
import json
from types import FunctionType, SimpleNamespace

from .rendu import _colorer


def _serena(nom: str):
    """Module de Serena. Ses imports sont relatifs : il se charge toujours comme membre de son paquet."""
    paquet = __package__.rpartition(".")[0]
    if not paquet:      # serveur lancé hors du paquet
        racine = Path(__file__).resolve().parents[1]
        paquet = racine.name
        if str(racine.parent) not in sys.path:
            sys.path.append(str(racine.parent))
    return importlib.import_module(f"{paquet}.{nom}")


def decouper(texte: str, nom: str, vue: str = "") -> list[dict]:
    """Blocs selon la vue de la page, avec les fonctions du bureau (parser strict = Compact, block_expand = Étendre).
    vue : JSON {"c": compact, "e": [clés étendues, dans l'ordre]} ; clé « type|nom|rang », stable quand des lignes bougent."""
    try:
        v = json.loads(vue or "{}")
        compact, ouverts = bool(v.get("c")), [str(x) for x in v.get("e", [])][:200]
    except (ValueError, AttributeError, TypeError):
        compact, ouverts = False, []
    liste = _serena("parser").parse_blocks(texte, nom, strict=compact)
    ext, x = Path(nom).suffix, _serena("block_expand")

    def cles():
        vus: dict = {}
        for b in liste:
            if not b.get("_xhead"):
                base = f'{b.get("type", "")}|{b.get("name", "")}'
                vus[base] = vus.get(base, -1) + 1
                b["_cle"] = f"{base}|{vus[base]}"
    groupes: list = []
    cles()
    for cle in ouverts:
        for i, b in enumerate(liste):
            if not b.get("_xhead") and b.get("_cle") == cle and x.can_expand(b, ext):
                parts = x.split_block(b, ext, len(groupes))
                if parts:
                    groupes.append(cle)
                    liste[i:i + 1] = parts
                    cles()
                break
    for b in liste:
        b["_replis"] = [(groupes[g], str(groupes[g].split("|")[1])) for g in b.get("_xpath", ())]
        b["_etendre"] = b.get("_cle") if not b.get("_xhead") and x.can_expand(b, ext) else None
    return liste


def _rangs(liste: list[dict]) -> list[tuple[str, int]]:
    """(numéro, niveau de décalage) de chaque bloc, comme BlockEditorView._flat_items sur le bureau : 3 -> 3.1, 3.2 ;
    l'en-tête d'un bloc étendu reste au niveau de son parent. Un bloc vide n'a pas de numéro."""
    etiquettes: dict = {}
    compteurs: dict = {}
    sortie = []

    def suivant(parent):
        compteurs[parent] = compteurs.get(parent, 0) + 1
        prefixe = etiquette(parent) if parent else ""
        return f"{prefixe}.{compteurs[parent]}" if prefixe else str(compteurs[parent])

    def etiquette(chemin):
        if chemin not in etiquettes:
            etiquettes[chemin] = suivant(chemin[:-1])
        return etiquettes[chemin]

    for b in liste:
        if not b["code"].strip():
            sortie.append(("", 0))
            continue
        chemin = tuple(b.get("_xpath") or ())
        sortie.append((suivant(chemin), len(chemin) - (1 if chemin and b.get("_xhead") else 0)))
    return sortie


def blocs(texte: str, nom: str, vue: str = "") -> list[dict]:
    """Blocs du fichier, dans l'ordre : mis bout à bout, ils redonnent exactement le texte."""
    from .nocode import disponible
    liste = decouper(texte, nom, vue)
    return [{"num": num, "niveau": niveau, "nom": str(b.get("name") or b.get("type") or ""), "texte": b["code"], "html": _colorer(b["code"], nom),
             "type": b.get("type", ""), "lignes": len(b["code"].splitlines()), "nc": disponible(b.get("type", ""), nom),
             "etendre": b["_etendre"], "replis": b["_replis"]}
            for b, (num, niveau) in zip(liste, _rangs(liste))]


def assembler(chemin: Path, ancien: str, saisie: str, bloc: int | None = None, vue: str = "") -> str:
    """Nouveau contenu du fichier (fins de ligne Unix). `saisie` remplace le fichier, ou seulement le bloc `bloc`.
    Les lignes vides de fin sont gardées et l'indentation Python décalée est réalignée quand cela rend le fichier valide.
    IndexError si le bloc n'existe pas."""
    avant, vise, apres = "", ancien, ""
    if bloc is not None:
        codes = [b["code"] for b in decouper(ancien, chemin.name, vue)]
        if not 0 <= bloc < len(codes):
            raise IndexError(bloc)
        avant, vise, apres = "".join(codes[:bloc]), codes[bloc], "".join(codes[bloc + 1:])
    if saisie.strip():
        fin = vise[len(vise.rstrip()):]       # sans cela, le bloc suivant se collerait à la dernière ligne
        saisie = saisie.rstrip() + fin
        corrige = _serena("code_guard").corriger_indentation_python(chemin, avant, vise, saisie, apres)
        if corrige is not None:
            saisie = corrige
    return avant + saisie + apres


def situer(chemin: Path, contenu: str) -> str:
    """Détail, contenu et position de l'erreur de syntaxe, à la suite du message de refus."""
    garde = _serena("code_guard")
    pb = garde.diagnostiquer(contenu, chemin)
    if pb is None:
        return ""
    lignes = contenu.split("\n")
    texte = lignes[pb.ligne - 1] if 0 < pb.ligne <= len(lignes) else ""
    return (f"\n{pb.detail}" if pb.detail else "") + "\n" + garde.montrer(pb.ligne, texte, pb.colonne)


def erreur(chemin: Path, ancien: str, nouveau: str):
    """Ligne (1-indexée) de l'erreur de syntaxe qui interdit d'écrire, ou None.
    Python : jamais de fichier invalide. Autres langages : jamais de fichier valide rendu invalide."""
    probleme = _serena("code_guard").verifier_ecriture(chemin, nouveau, ancien)
    return probleme.ligne if probleme and (probleme.regression or probleme.fiable and chemin.suffix == ".py") else None


_FICHES: dict = {}     # (projet, fichier, bloc) -> (état du projet et langue, texte)


def fiche(racine: Path, rel: str, texte: str, bloc: int | None = None, vue: str = "") -> str:
    """Fiche d'un fichier, ou d'un de ses blocs, avec l'analyse et le texte copié de Serena. Gardée en cache tant que
    le projet et la langue ne changent pas. IndexError si le bloc n'existe pas."""
    analyse, i18n = _serena("fiche_fichier"), _serena("i18n")
    vue = _serena("widgets.file_panel.fiche_dialog")
    racine = racine.resolve()
    cle = (str(racine), rel, bloc)
    etat = (analyse._signature(racine), i18n.t("widgets/file_panel/fiche_dialog.py:window_title"))
    if (garde := _FICHES.get(cle)) and garde[0] == etat:
        return garde[1]

    if bloc is None:
        d = analyse.fiche(racine, rel)
        lignes = [f"# {rel}"]
        if d.get("found"):
            k = "widgets/file_panel/fiche_dialog.py:"
            entrants = len({e["src"] for e in d["inn"]})
            utilises = len({e["dst"] for e in d["out"] if e["dst"]})
            lignes += [i18n.tf(k + "meta", vue._lang_text(d["lang"]), vue._size_text(d["size"]), d["lines"]),
                       i18n.tf(k + "summary", utilises, entrants, sum(map(len, d["impact"])))]
            if d.get("error"):
                lignes.append(i18n.tf(k + "syntax_error", d["error"]))
            lignes.append("")
            _onglets(racine, rel, d, lignes)
        else:
            lignes.append(i18n.tf("widgets/file_panel/fiche_dialog.py:not_found", rel))
    else:
        liste = decouper(texte, Path(rel).name, vue)
        if not 0 <= bloc < len(liste):
            raise IndexError(bloc)
        lignes = _fiche_bloc(racine, rel, liste[bloc])
    resultat = "\n".join(lignes)
    _FICHES[cle] = (etat, resultat)
    return resultat


def _fiche_bloc(racine: Path, rel: str, bloc: dict) -> list[str]:
    analyse, i18n = _serena("block_fiche"), _serena("i18n")
    dialogue = _serena("widgets.block_fiche_dialog")
    origine = dialogue.BlockFicheDialog
    lignes: list[str] = []

    class Bloc:     # le contenu de la fiche d'un bloc de Serena, écrit au lieu d'être affiché
        _render, _render_python = origine._render, origine._render_python
        _render_css, _render_markup, _counted = origine._render_css, origine._render_markup, origine._counted

        def _bh(self, titre):
            lignes.extend(("", titre.upper()))

        def _bn(self, texte):
            lignes.append(texte)

        def _rows(self, rangs):
            lignes.extend(f"{c} : {v}" for c, v in rangs if v not in ("", None))

        def _lines(self, elements, mono=True):
            lignes.extend(f"  {x}" + (f"  ({s})" if s else "") for x, s in elements)

    vue = Bloc()
    vue.d = analyse.analyser(bloc, Path(rel).suffix)
    vue.path = racine / rel
    vue._name = i18n.t_const(bloc.get("name", ""), "parser.py")
    lignes.append(f"# {rel} · {vue._name or vue.d['type']}")
    vue._render()
    contexte = analyse.contexte(racine, rel, vue.d, bloc["code"])
    if contexte:
        lignes.append("")
        _onglets(racine, rel, contexte, lignes)
    return lignes


def _onglets(racine: Path, rel: str, d: dict, lignes: list) -> None:
    """Les 8 onglets de la fiche GTK, tout déplié : impact, arbre, utilise, utilisé par, définitions (avec « Explorer »),
    mentions, diagnostic et modules. Mêmes textes (catalogue i18n) que les fenêtres de Serena."""
    analyse, i18n = _serena("fiche_fichier"), _serena("i18n")
    vue = _serena("widgets.file_panel.fiche_dialog")
    rendu = vue.FicheRendu
    k = "widgets/file_panel/fiche_dialog.py:"
    t = lambda cle: i18n.t(k + cle)
    tf = lambda cle, *a: i18n.tf(k + cle, *a)
    ecrire = lignes.append
    titre = lambda texte, niveau=2: lignes.extend(("", "#" * niveau + " " + texte))
    nom_module = rendu._mod_name
    ligne = lambda n: tf("line_fmt", n)

    def niveaux(valeurs, tete, vide, un, plusieurs, nom=str):
        if not valeurs:
            if vide:
                ecrire(t(vide))
            return
        ecrire(tf(tete, sum(map(len, valeurs))))
        for i, lot in enumerate(valeurs, 1):
            titre(tf(un, len(lot)) if i == 1 else tf(plusieurs, i, len(lot)), 3)
            lignes.extend(f"- {nom(x)}" for x in lot)

    titre(t("tab_impact"))
    niveaux(d["impact"], "impact_head", "impact_none", "impact_level_1", "impact_level_n")
    ecrire("")
    niveaux(d["needs"], "needs_head", "needs_none", "needs_level_1", "needs_level_n")

    titre(t("tab_tree"))
    for cle, vide, tete in (("needs", "needs_none", "tree_needs_head"), ("impact", "impact_none", "tree_impact_head")):
        adj = d["tree"][cle]
        titre(t(tete), 3)
        if not adj.get(d["rel"]):
            ecrire(t(vide))
            continue
        deja, pile = set(), [(d["rel"], 0, frozenset())]
        while pile:     # chaque fichier est déplié une fois ; « ↑ » : sa branche est déjà écrite plus haut
            f, rang, chemin = pile.pop()
            enfants = adj.get(f, [])
            suite = f" ({t('tree_cycle')})" if f in chemin else f" ({tf('tree_count', len(enfants))})" if enfants else ""
            vu = f in deja and enfants and f not in chemin
            ecrire("  " * rang + f"- {f}{suite}" + (" ↑" if vu else ""))
            if f not in chemin and f not in deja:
                deja.add(f)
                pile.extend((e, rang + 1, chemin | {f}) for e in reversed(enfants))

    internes = [e for e in d["out"] if e["dst"]]
    externes = [e for e in d["out"] if not e["dst"]]
    for onglet, aretes, cote, dehors, vide in (("tab_out", internes, "dst", externes, "out_empty"),
                                              ("tab_in", d["inn"], "src", [], "in_empty")):
        groupes = vue._group(aretes, lambda e: e[cote])
        titre(tf(onglet, len(groupes)))
        if not aretes and not dehors:
            ecrire(t(vide))
        lignes.extend(f"- {f} ({rendu._edge_sub(None, es)})" for f, es in groupes.items())
        if dehors:
            titre(t("external_head"), 3)
            for (label, genre), es in vue._group(dehors, lambda e: (e["label"], e["external"])).items():
                noms = sorted({n for e in es for n in e["names"]})
                ecrire(f"- {label} ({vue._external_text(genre)}" + (" · " + tf("names_fmt", ", ".join(noms)) if noms else "") + ")")

    titre(tf("tab_defs", len(d["defs"])))
    if not d["defs"]:
        ecrire(t("defs_empty"))
    for x in d["defs"]:
        nom = f"{x['parent']}.{x['name']}" if x["parent"] else x["name"]
        morceaux = [vue._def_kind_text(x["kind"]), ligne(x["line"]),
                    tf("def_usage_approx" if x["approx"] else "def_usage", x["used_total"])]
        if x["internal"]:
            morceaux.append(tf("def_internal", x["internal"]))
        titre(f"{nom} — {' · '.join(morceaux)}", 3)
        ecrire(t("used_by") + " :")
        for f, us in vue._group(x["used_by"], lambda u: u["rel"]).items():
            comment = ", ".join(sorted({vue._how_text(u["how"]) for u in us}))
            ecrire(f"- {f} ({comment} · {vue._lines_text([u['line'] for u in us])})")
        if not x["used_by"]:
            ecrire(t("no_use"))
        if x["calls_same"]:
            ecrire(t("calls_same") + " : " + ", ".join(x["calls_same"]))
        if x["calls_other"]:
            ecrire(t("calls_other") + " :")
            lignes.extend(f"- {c['rel']} : {c['name']}" for c in x["calls_other"])
        u = analyse.usages(racine, rel, x["name"], x["parent"], x["line"])
        ecrire(tf("explore_head", u["total"], u["n_files"], u["scanned"]) if u["files"] else t("explore_none"))
        for f in u["files"]:
            ecrire(f"- {f['rel']} ({tf('explore_file_sub', len(f['hits']), t('explore_linked' if f['linked'] else 'explore_byname'))})")
            lignes.extend(f"  - {ligne(h['line'])} [{vue._hit_how_text(h['how'])}] {h['text']}" for h in f["hits"])

    titre(tf("tab_mentions", len(d["mentions"])))
    if not d["mentions"]:
        ecrire(t("mentions_empty"))
    lignes.extend(f"- {m['rel']} (" + (t("mention_doc") + " · " if m["doc"] else "") + vue._lines_text(m["lines"]) + ")"
                  for m in d["mentions"])

    g = d["diag"]
    titre(t("tab_diag"))
    ecrire(tf("diag_risk", t("diag_risk_" + g["risk"])))
    ecrire(t("diag_role_" + g["role"]) + " · " + tf("diag_coupling", g["ca"], g["ce"], g["instab"]))
    if g.get("metrics"):
        ecrire(tf("diag_metrics", *(g["metrics"][c] for c in ("code", "comment", "blank", "ratio"))))
    constats = [c for c in rendu._diag_sections(None, g) if c[1]]
    for cle, elements, avec_ligne in constats:
        titre(i18n.tf(cle, len(elements)), 3)
        lignes.extend(f"- {e[0]} ({ligne(e[2])}" + (f" · {e[1]}" if e[1] else "") + ")" if avec_ligne else f"- {e}" for e in elements)
    if not constats:
        ecrire(t("diag_none"))

    mp = d["modules"]
    moi = mp["self"]
    titre(tf("tab_modules", len({i["mod"] for i in mp["uses"] + mp["used_by"]})))
    ecrire(tf("mod_head", nom_module(moi["mod"])))
    ecrire(rendu._mod_stats(None, moi))
    if mp["cycles"]:
        titre(tf("mod_cycles", len(mp["cycles"])), 3)
        lignes.extend(f"- {nom_module(m)}" for m in mp["cycles"])
    if not (mp["file_uses"] or mp["file_used_by"]):
        ecrire(t("mod_file_none"))

    def bloc_modules(elements, tete, par):
        titre(tf(tete, len(elements)), 3)
        for i in elements:
            ecrire("- " + tf("mod_link_label", nom_module(i["mod"]), i["n"]))
            lignes.extend(f"  - {f['rel']}" + (f" ({tf(par, ', '.join(f['by']))})" if f["by"] else "") for f in i["files"])

    for cle, tete, par in (("file_uses", "mod_file_uses", "mod_by_fmt"), ("file_used_by", "mod_file_used_by", "mod_uses_fmt")):
        if mp[cle]:
            bloc_modules(mp[cle], tete, par)
    titre(tf("mod_files_head", len(mp["files"])), 3)
    lignes.extend(f"- {f['rel']} (" + (t("mod_this_file") + " · " if f["rel"] == rel else "")
                  + tf("mod_file_fmt", f["lines"], f["ext_in"], f["ext_out"], f["int_in"], f["int_out"]) + ")" for f in mp["files"])
    for cle, tete, vide, par in (("uses", "mod_uses_head", "mod_uses_none", "mod_by_fmt"),
                                 ("used_by", "mod_used_by_head", "mod_used_by_none", "mod_uses_fmt")):
        if mp[cle]:
            bloc_modules(mp[cle], tete, par)
        else:
            ecrire(t(vide))
    for cle, tete in (("needs", "mod_needs_head"), ("impact", "mod_impact_head")):
        ecrire("")
        niveaux(mp[cle], tete, "", "mod_level_1", "mod_level_n", nom_module)
    titre(tf("mod_all_head", len(mp["all"])), 3)
    lignes.extend(f"- {nom_module(m['mod'])} (" + (t("mod_this_module") + " · " if m["mod"] == moi["mod"] else "")
                  + rendu._mod_stats(None, m) + ")" for m in mp["all"])


_TABLEAUX: dict = {}      # projet -> (état du projet, statistiques du code)


def tableau(racine: Path) -> str:
    """Tableau de bord du projet (celui de Serena) en texte : mêmes onglets, mêmes valeurs, tables entières.
    Son rendu GTK est rejoué avec des widgets remplacés par du texte. L'analyse du code reste en cache tant que le
    projet ne change pas ; l'état système est relu à chaque fois."""
    mod = _serena("widgets.project_dashboard")
    analyse, i18n = _serena("fiche_fichier"), _serena("i18n")
    classe = mod.ProjectDashboardDialog
    racine = racine.resolve()
    porteur = SimpleNamespace(project_root=racine)
    etat = analyse._signature(racine)
    garde = _TABLEAUX.get(str(racine))
    if not garde or garde[0] != etat:
        garde = _TABLEAUX[str(racine)] = (etat, classe._collect_project_stats(porteur))
    stats = garde[1]

    class Libelle(str):               # un Gtk.Label ou un séparateur : son texte, ses réglages sans effet
        def __getattr__(self, _nom):
            return lambda *a, **k: None

    def table(titre, colonnes, rangees):
        cellule = lambda v: str(v).replace("|", "\\|").replace("\n", " ")
        entete = [f"| {' | '.join(colonnes)} |", f"|{'---|' * len(colonnes)}"] if rangees else []
        return "\n".join(["", f"### {titre} ({len(rangees)})", *entete,
                          *(f"| {' | '.join(map(cellule, r))} |" for r in rangees)])

    onglets: list[list[str]] = [[] for _ in mod._DASHBOARD_TABS]
    courant = [0]
    porteur.content = SimpleNamespace(append=lambda x: onglets[courant[0]].append(x), get_first_child=lambda: None)
    porteur._set_tab = lambda i: courant.__setitem__(0, i)
    porteur._section_title = lambda texte: f"\n## {texte}"
    porteur._stat_row = lambda libelle, valeur: f"- {libelle} : {valeur}"
    gtk = SimpleNamespace(Label=lambda label="", **k: Libelle(label), Separator=lambda *a, **k: Libelle(""))
    rendu = classe._render_dashboard
    rejoue = FunctionType(rendu.__code__, {**vars(mod), "Gtk": gtk, "table_section": table, "HAS_CHARTS": True})
    rejoue(porteur, stats, classe._collect_system_stats(porteur), None, {})
    # les graphiques sont des images : leurs valeurs en tables
    onglets[courant[0]].append(table("Lignes par extension", ("extension", "fichiers", "lignes"),
                                     [(e, stats["ext_files"][e], n) for e, n in stats["ext_lines"].most_common()]))
    lignes = [f"# {racine.name}"]
    for (_icone, titre), contenu in zip(mod._DASHBOARD_TABS, onglets):
        if contenu:
            lignes += ["", f"# {i18n.t_const(titre, 'widgets/project_dashboard.py')}", *contenu]
    return "\n".join(lignes)


_LIVRES: dict = {}      # projet -> (état du projet, docstrings, fichiers non lus)


def livre(racine: Path, filtre: str = "", page: int = 0, relire: bool = False) -> dict:
    """Une page du « Livre de docstrings » de Serena, son sommaire et ses textes (mêmes clés i18n que la fenêtre GTK)."""
    analyse, i18n, doc = _serena("fiche_fichier"), _serena("i18n"), _serena("livre_docstrings")
    racine = racine.resolve()
    etat = analyse._signature(racine)
    garde = _LIVRES.get(str(racine))
    if relire or not garde or garde[0] != etat:
        ignores: list = []
        garde = _LIVRES[str(racine)] = (etat, doc.scanner(racine, ignores=ignores), ignores)
    pages = doc.paginer(garde[1], filtre=filtre)
    som = doc.sommaire(pages)
    page = max(0, min(page, len(pages) - 1))
    cles = ("window_title", "btn_toc", "btn_prev", "btn_next", "btn_refresh", "search_ph", "scanning", "empty", "no_match",
            "kind_module", "kind_class", "kind_function", "kind_method", "line_fmt", "page_fmt", "part_fmt", "summary",
            "skipped", "btn_open", "btn_open_block", "more", "less", "toc_count", "toc_page")
    return {"page": pages[page] if pages else None, "i": page, "n": len(pages), "sommaire": som,
            "docstrings": sum(r[2] for r in som), "ignores": len(garde[2]),
            "textes": {c: i18n.t("widgets/file_panel/livre_dialog.py:" + c) for c in cles}}
