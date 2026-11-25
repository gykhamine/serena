#!/usr/bin/env python3
"""Scinde un gros module .py en PACKAGE (dossier) : MAX_LIGNES lignes maximum par fichier.

Le module `x.py` devient `x/` ; `x/__init__.py` re-exporte les noms d'origine, donc
`from .x import Nom` continue de marcher partout. Le decoupage est decrit a la main
dans PLANS (par contexte/fonctionnalite) ; le script fait le reste :
  - une classe entiere reste dans un seul fichier ; une classe qui depasse la limite
    est scindee en mixins (les methodes listees), la classe principale les herite ;
  - imports recalcules par fichier (seuls les noms utilises), imports relatifs decales
    d'un niveau (module -> package), imports croises entre fichiers generes ;
  - garde-fous : etat partage (`global`) interdit entre fichiers, cycles d'imports,
    limite de lignes, code identique a l'original (comparaison AST), noms indefinis.

Usage : python3 scripts/scinder_module.py [--dry] [chemin_module.py ...]  (defaut : tous)
"""
import ast, builtins, copy, re, symtable, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
MAX_LIGNES = 1000

# nom_fichier, description, elements ; element = "NomTopLevel" | ("Mixin", "Classe", ["methode", ...])
# "prelude_jusqua" : lignes 1..N recopiees telles quelles dans __init__.py (effets de bord d'import).
PLANS = {
    "widgets/file_panel.py": {"parts": [
        ("tree_scan.py", "icônes et scan de l'arbre de fichiers", ["TYPE_ICONS", "IGNORED_DIRS", "EXT_ICONS", "file_row_props", "scan_project_tree"]),
        ("open_with_dialog.py", "dialogue « Ouvrir avec »", ["show_open_with_dialog"]),
        ("file_operations.py", "création, import, presse-papier, renommage, suppression, actions groupées", [("FileOperationsMixin", "FilePanel", [
            "_create_new_file", "_import_file", "_show_import_dialog", "_on_import_files_selected", "_show_import_dest_dialog",
            "_bulk_delete", "_bulk_move", "_on_bulk_move_dest", "_set_clipboard", "_paste_clipboard",
            "_create_file_in_dir", "_rename_item", "_delete_item"])]),
        ("selection_menu.py", "mode sélection, clic droit, menus contextuels, ouvrir avec", [("SelectionMenuMixin", "FilePanel", [
            "_get_selected_paths", "_on_select_mode_toggled", "_toggle_row_at_path", "_on_row_toggled", "_on_row_left_click",
            "_update_bulk_bar", "_on_right_click", "_show_bulk_context_menu", "_show_context_menu",
            "_open_with_xdg", "_show_open_with_dialog", "_on_edit_file_clicked"])]),
        ("panel.py", "panneau explorateur : construction, arbre, surveillance, projet", ["FilePanel"]),
    ]},
    "ai_engine.py": {"parts": [
        ("stt.py", "reconnaissance vocale (whisper.cpp, PyAudio)", ["_whisper_proc", "_whisper_host_port", "_whisper_lock", "_ensure_whisper_server",
            "_ensure_pipewire_env_for_root", "_safe_pyaudio_new", "_recognize_audio_standalone"]),
        ("inference.py", "appel du moteur d'inférence et mise en forme du texte", ["_hard_wrap", "_moteur_inference_appel"]),
        ("tts.py", "réponse vocale automatique (TTS)", ["_tts_play_lock", "_tts_current_proc", "_tts_clean_text", "_tts_play_audio_file", "_tts_speak_thread", "speak_ai_response"]),
        ("chat_view.py", "vue de conversation IA", ["_ChatView"]),
        ("block_engine.py", "moteur IA par bloc", ["BlockAIEngine"]),
        ("explain_dialogs.py", "modification / explication de code par l'IA", ["AIModificationDialog", "LineRangeBar", "AIExplainPane", "AIExplainDialog"]),
        ("setup_dialogs.py", "installation de Llama, Whisper, CrispTTS", ["LlamaSetupDialog", "WhisperSetupDialog", "CrispTTSSetupDialog"]),
        ("assist_dialogs.py", "analyse de logs, générateur de commandes, processus métier", ["LogAnalyzerDialog", "AICmdGeneratorDialog", "BusinessProcessDialog"]),
        ("project_generator.py", "Mode Projet IA", ["ProjectGeneratorDialog"]),
        ("file_generator.py", "génération de fichier par l'IA", ["FileAIGeneratorDialog"]),
    ]},
    "app.py": {"prelude_jusqua": 127, "parts": [
        ("servers.py", "API plugins et canal de mise à jour projet", [("ServersMixin", "GykhamineStudioApp", [
            "_PLUGIN_API_MODE_TOAST", "_save_server_config", "_toggle_plugin_api_enabled", "_apply_plugin_api_mode", "_open_plugin_connections_monitor",
            "_regenerate_plugin_api_token", "_plugin_api_onion_url", "_show_plugin_api_token_qr", "_PLUGIN_API_MODE_LABELS", "_open_plugin_api_config_dialog",
            "_PROJECT_UPDATE_MODE_TOAST", "_toggle_project_update_enabled", "_apply_project_update_mode", "_regenerate_project_update_token",
            "_open_project_update_config_dialog"])]),
        ("shell.py", "barre d'état, raccourcis, focus, onglets, panneaux, dialogues simples", [("ShellMixin", "GykhamineStudioApp", [
            "_build_status_bar", "_update_status_bar", "_setup_keyboard_shortcuts", "_focus_file_panel", "_focus_editor_panel", "_focus_control_panel",
            "_focus_terminal_panel", "_close_active_tab", "_switch_tab", "_toggle_fullscreen", "_toggle_left_panel", "_toggle_right_panel",
            "_toggle_terminal_panel", "_on_window_resize", "_open_project_dialog", "_open_project_dashboard", "_open_prompt_manager",
            "_open_crypto_dialog", "_open_console_dialog", "_open_wallpaper_slideshow", "_open_wifi_dialog", "_open_update_dialog",
            "_on_browser_fullscreen", "_open_embedded_browser", "_open_settings"])]),
        ("network.py", "IP / QR codes / WiFi", [("NetworkMixin", "GykhamineStudioApp", [
            "_show_ip_qr_dialog", "_get_local_ips", "_get_local_ip", "_detect_wifi_info", "_generate_qr_code", "_copy_text", "_autoconnect_wifi_startup"])]),
        ("projects.py", "ouverture, chargement, oubli, création et clonage de projets", [("ProjectsMixin", "GykhamineStudioApp", [
            "_on_project_selected", "_ORIGIN_MARKER", "_open_project_path", "_open_recent_entry", "_load_project", "_forget_project",
            "_maybe_autorun_capsule", "_install_agentgy", "_open_new_project_dialog", "_open_clone_dialog"])]),
        ("gyboard.py", "export, ouverture et sauvegarde .gyboard", [("GyboardMixin", "GykhamineStudioApp", [
            "_export_project_as_gyboard", "_on_gyboard_export_path_chosen", "_open_gyboard_dialog", "_on_gyboard_file_selected", "_open_gyboard_file",
            "_prompt_gyboard_password", "_unpack_and_open_gyboard", "_autosave_gyboard_tick", "_save_to_gyboard"])]),
        ("workspace.py", "fichiers, dossier de travail, réglages, reconstruction de l'UI, thème", [("WorkspaceMixin", "GykhamineStudioApp", [
            "_LIVE_EDIT_EXTENSIONS", "_open_file_for_edit", "_on_file_selected", "_on_file_created", "_on_file_imported", "_run_python_file",
            "_change_work_dir", "_on_work_dir_selected", "_switch_work_dir", "_on_settings_saved", "_rebuild_ui", "_apply_theme", "_show_toast"])]),
        ("core.py", "classe principale : cycle de vie et fenêtre principale", ["GykhamineStudioApp"]),
        ("__main__.py", "point d'entrée `python -m gykhamine_studio.app`", ["@main"]),
    ]},
}


def monter_imports(src):
    """Module -> package : chaque `from .x` / `from ..x` (meme dans une fonction) gagne un point."""
    L = src.split("\n")
    for n in sorted((n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom) and n.level),
                    key=lambda n: (n.lineno, n.col_offset), reverse=True):
        b = L[n.lineno - 1].encode()
        L[n.lineno - 1] = (b[:n.col_offset] + re.sub(rb"^from(\s+)(\.+)", rb"from\1\2.", b[n.col_offset:], count=1)).decode()
    return "\n".join(L)


def noms_def(n):
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): return [n.name]
    if isinstance(n, (ast.Assign, ast.AnnAssign)):
        cibles = n.targets if isinstance(n, ast.Assign) else [n.target]
        return [x.id for c in cibles for x in ast.walk(c) if isinstance(x, ast.Name)]
    if isinstance(n, ast.If) and "__main__" in ast.unparse(n.test): return ["@main"]
    return []


def debut(n): return min([d.lineno for d in getattr(n, "decorator_list", [])] + [n.lineno])


def nettoyer(lignes):
    while lignes and not lignes[0].strip(): lignes = lignes[1:]
    while lignes and not lignes[-1].strip(): lignes = lignes[:-1]
    return lignes


def morceaux(L, noeuds, fin_prec):
    """[(noeud, lignes)] : chaque morceau reprend les commentaires qui precedent le noeud."""
    res = []
    for n in noeuds:
        res.append((n, nettoyer(L[fin_prec:n.end_lineno]))); fin_prec = n.end_lineno
    return res


def ligne_import(niveau, module, alias):
    noms = [a.name + (f" as {a.asname}" if a.asname else "") for a in alias]
    tete = "from " + "." * niveau + (module or "") + " import "
    if len(tete + ", ".join(noms)) <= 110: return tete + ", ".join(noms)
    corps, cur = [], "   "
    for x in noms:
        if len(cur) + len(x) + 2 > 100: corps.append(cur.rstrip()); cur = "   "
        cur += " " + x + ","
    return tete + "(\n" + "\n".join(corps + [cur.rstrip()]) + "\n)"


def scinder(rel, plan, dry):
    chemin = RACINE / rel
    src = monter_imports(chemin.read_text())
    for ancien, nouveau in plan.get("corrections", []):
        assert src.count(ancien) == 1, f"correction introuvable ou ambigue : {ancien}"
        src = src.replace(ancien, nouveau); print(f"  correction : {ancien}  ->  {nouveau}")
    L = src.split("\n"); arbre = ast.parse(src)
    limite = plan.get("prelude_jusqua", 0)
    en_tete, prelude, reste = [], [], []
    for n in arbre.body:
        if isinstance(n, (ast.Import, ast.ImportFrom)): en_tete.append(n)
        elif isinstance(n, ast.Expr) and (isinstance(n.value, ast.Constant) or "require_version" in ast.unparse(n)) and n.end_lineno <= max(limite, 60):
            en_tete.append(n)
        elif n.end_lineno <= limite: prelude.append(n)
        else: reste.append(n)
    doc = ast.get_docstring(arbre)
    items, tous = {}, dict((id(n), lg) for n, lg in morceaux(L, arbre.body, 0))
    for n in reste:
        for nom in noms_def(n): items[nom] = (n, tous[id(n)])
    classes_scindees = {e[1] for _, _, els in plan["parts"] for e in els if isinstance(e, tuple)}
    fournis_init = {nom for n in prelude for nom in noms_def(n)}
    alias_en_tete = {}
    for n in en_tete:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names: alias_en_tete[(a.asname or a.name.split(".")[0])] = (n, a)
    # -- corps de chaque fichier
    corps, definis, methodes_orig, mixin_de = {}, {}, {}, {}
    for cl in classes_scindees:
        n, lg = items[cl]
        assert re.match(rf"^class\s+{cl}\b.*:\s*(#.*)?$", L[n.lineno - 1]), f"entete de {cl} sur plusieurs lignes"
        methodes_orig[cl] = dict(((noms_def(m) or [f"@{i}"])[0], (m, c)) for i, (m, c) in enumerate(morceaux(L, n.body, n.lineno)))
    def developper(noms, ordre):
        res = []
        for x in noms:
            if isinstance(x, tuple):
                res += ordre[ordre.index(x[0]):ordre.index(x[1]) + 1]
            else: res.append(x)
        return res
    plan = dict(plan); plan["parts"] = [(f, d, [(e[0], e[1], developper(e[2], list(methodes_orig[e[1]]))) if isinstance(e, tuple) else e for e in els]) for f, d, els in plan["parts"]]
    reclames = [(e[1], m) for _, _, els in plan["parts"] for e in els if isinstance(e, tuple) for m in e[2]]
    assert len(reclames) == len(set(reclames)), f"methodes reclamees deux fois : {sorted(x for x in set(reclames) if reclames.count(x) > 1)}"
    deplaces = {cl: set() for cl in classes_scindees}
    for fichier, _, els in plan["parts"]:
        for e in els:
            if isinstance(e, tuple): deplaces[e[1]] |= set(e[2])
    utilises_claim = set()
    for fichier, desc, els in plan["parts"]:
        blocs, noms_ici = [], []
        for e in els:
            if isinstance(e, tuple):
                mixin, cl, meths = e
                mo = methodes_orig[cl]; manque = [m for m in meths if m not in mo]
                assert not manque, f"{cl}: methodes inconnues {manque}"
                lm = [mo[m][1] for m in mo if m in meths]
                for m in meths:
                    t = ast.unparse(mo[m][0]); assert "super(" not in t and "GObject" not in t, f"{cl}.{m} : super()/GObject, a garder dans la classe principale"
                    assert not re.search(r"\bself\.__[a-zA-Z]", t), f"{cl}.{m} : attribut prive mangle"
                blocs.append("\n\n".join(["class %s:\n    \"\"\"Méthodes de %s : %s.\"\"\"" % (mixin, cl, desc)] + ["\n".join(c) for c in lm]))
                noms_ici.append(mixin); mixin_de.setdefault(cl, []).append((mixin, fichier)); utilises_claim.update(meths)
            elif e in classes_scindees:
                n = items[e][0]; mixins = [m for m, _ in mixin_de.get(e, [])]
                entete = re.sub(rf"^(\s*class\s+{e})(\((.*)\))?(\s*:.*)$",
                                lambda m: f"{m.group(1)}({', '.join(mixins + ([m.group(3)] if m.group(3) else []))}){m.group(4)}", L[n.lineno - 1])
                rest = [c for nm, (mm, c) in methodes_orig[e].items() if nm not in deplaces[e]]
                blocs.append(entete + "\n" + "\n\n".join("\n".join(c) for c in rest)); noms_ici.append(e)
            else:
                blocs.append("\n".join(items[e][1])); noms_ici.append(e)
            if isinstance(e, str): utilises_claim.add(e)
        corps[fichier] = "\n\n\n".join(blocs); definis[fichier] = [x for x in noms_ici]
    non_affectes = [k for k in items if k not in utilises_claim]
    assert not non_affectes, f"elements non affectes dans le plan : {non_affectes}"
    # -- etat partage
    partages = {x for n, _ in items.values() for g in ast.walk(n) if isinstance(g, ast.Global) for x in g.names}
    for nom in partages:
        parts = {f for f, c in corps.items() if any(isinstance(x, ast.Name) and x.id == nom for x in ast.walk(ast.parse(c)))}
        assert len(parts) <= 1, f"etat partage `{nom}` (global) utilise dans plusieurs fichiers : {sorted(parts)}"
    # -- fournisseurs de noms
    def noms_top(c): return {nm for n in ast.parse(c).body for nm in noms_def(n)}
    top_par_fichier = {f: noms_top(c) for f, c in corps.items()}
    proprietaire = {nm: f for f, s in top_par_fichier.items() for nm in s}
    graphe, sorties = {}, {}
    for fichier, desc, _ in plan["parts"]:
        utilises = {x.id for x in ast.walk(ast.parse(corps[fichier])) if isinstance(x, ast.Name)}
        a_garder, lies, sib, init_imp = {}, set(), {}, []
        for nm in sorted(utilises):
            if nm in top_par_fichier[fichier]: continue
            if nm in proprietaire: sib.setdefault(proprietaire[nm], []).append(nm)
            elif nm in alias_en_tete: a_garder[nm] = alias_en_tete[nm]
            elif nm in fournis_init: init_imp.append(nm)
        graphe[fichier] = set(sib)
        lignes_h = ['"""%s — %s.\n\nExtrait de `%s` (scission par scripts/scinder_module.py, %d lignes maximum par fichier)."""' % (Path(fichier).stem, desc, rel, MAX_LIGNES)]
        besoin_gi = "gi" in a_garder or any(isinstance(a_garder[k][0], ast.ImportFrom) and a_garder[k][0].module == "gi.repository" for k in a_garder)
        if besoin_gi and "gi" in alias_en_tete: a_garder["gi"] = alias_en_tete["gi"]
        for n in en_tete:
            if isinstance(n, ast.Expr):
                if "require_version" in ast.unparse(n) and besoin_gi and n.value.args[0].value in a_garder: lignes_h.append("\n".join(L[n.lineno - 1:n.end_lineno]))
                continue
            noms_n = [a for a in n.names if a_garder.get(a.asname or a.name.split(".")[0]) == (n, a)]
            if noms_n: lignes_h.append(ligne_import(n.level, n.module, noms_n) if isinstance(n, ast.ImportFrom)
                                       else "import " + ", ".join(a.name + (f" as {a.asname}" if a.asname else "") for a in noms_n))
        lignes_h.append("")
        for f, ns in sorted(sib.items(), key=lambda kv: [p[0] for p in plan["parts"]].index(kv[0])): lignes_h.append(ligne_import(1, Path(f).stem, [ast.alias(name=x) for x in ns]))
        if init_imp: lignes_h.append(ligne_import(1, None, [ast.alias(name=x) for x in init_imp]))
        sorties[fichier] = "\n".join(lignes_h).rstrip("\n") + "\n\n\n" + corps[fichier].rstrip("\n") + "\n"
    # -- cycles
    def cycle(n, pile):
        if n in pile: return pile[pile.index(n):] + [n]
        for m in sorted(graphe.get(n, ())):
            c = cycle(m, pile + [n])
            if c: return c
    for f in graphe:
        c = cycle(f, [])
        assert not c, f"cycle d'imports : {' -> '.join(c)}"
    # -- __init__.py
    exportes = {}
    for f, _, els in plan["parts"]:
        for e in els:
            if isinstance(e, str) and e != "@main" and e not in partages: exportes.setdefault(f, []).append(e)
    if limite:
        init = "\n".join(L[:limite]).rstrip("\n") + "\n\n# Classe principale (definie dans core.py, assemblee avec ses mixins) :\nfrom .core import GykhamineStudioApp\n"
    else:
        init = '"""%s\n\n[Package scinde de `%s` — voir scripts/scinder_module.py. Les noms d\'origine sont re-exportes ici.]\n"""\n' % (doc or Path(rel).stem, rel)
        for f, ns in exportes.items(): init += ligne_import(1, Path(f).stem, [ast.alias(name=x) for x in ns]) + "\n"
    sorties["__init__.py"] = init
    # -- ecriture
    for f, c in sorties.items():
        nb = len(c.split("\n")) - 1
        print(f"  {f:28} {nb:5} lignes" + ("   <-- TROP LONG" if nb > MAX_LIGNES else "") + f"   deps: {sorted(graphe.get(f, []))}")
        assert nb <= MAX_LIGNES, f"{f} depasse {MAX_LIGNES} lignes"
    if dry: return
    dossier = chemin.with_suffix("")
    dossier.mkdir(exist_ok=True)
    for f, c in sorties.items(): (dossier / f).write_text(c)
    chemin.unlink()
    verifier(rel, plan, src)


def normaliser(n):
    n = copy.deepcopy(n)
    for x in ast.walk(n):
        if isinstance(x, ast.ImportFrom): x.level = 0
    return ast.dump(n)


def cles(arbre, plan_classes=()):
    """{ 'nom' ou 'Classe.methode' : dump } d'un module."""
    res = {}
    for n in arbre.body:
        for nm in noms_def(n):
            if isinstance(n, ast.ClassDef):
                for m in n.body:
                    for mn in (noms_def(m) or ["@doc"]): res[f"{n.name}.{mn}"] = normaliser(m)
            else: res[nm] = normaliser(n)
    return res


def indefinis(chemin):
    haut = symtable.symtable(Path(chemin).read_text(), str(chemin), "exec")
    connus = {s.get_name() for s in haut.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()} | set(dir(builtins)) | {"__file__", "__name__", "__class__", "__compiled__"}
    manque = set()
    def parcours(t):
        for s in t.get_symbols():
            if s.is_referenced() and s.is_global() and s.get_name() not in connus: manque.add(s.get_name())
        for c in t.get_children(): parcours(c)
    parcours(haut)
    return manque


def verifier(rel, plan, src):
    dossier = (RACINE / rel).with_suffix("")
    orig = cles(ast.parse(src)); nouv = {}
    for f in dossier.glob("*.py"):
        compile(f.read_text(), str(f), "exec")
        for k, v in cles(ast.parse(f.read_text())).items(): nouv[k] = v
    # les mixins : Mixin.methode -> Classe.methode
    corr = {e[0]: e[1] for _, _, els in plan["parts"] for e in els if isinstance(e, tuple)}
    nouv = {(f"{corr[k.split('.')[0]]}.{k.split('.', 1)[1]}" if k.split(".")[0] in corr else k): v for k, v in nouv.items()}
    nouv = {k: v for k, v in nouv.items() if not k.endswith(".@doc") or k.split(".")[0] not in corr.values()}
    ecarts = [k for k in set(orig) | set(nouv) if orig.get(k) != nouv.get(k)]
    print("  code identique a l'original :", "OUI" if not ecarts else f"NON -> {ecarts[:10]}")
    for f in sorted(dossier.glob("*.py")):
        m = indefinis(f)
        if m: print(f"  noms indefinis dans {f.name} : {sorted(m)}")
    print("  compilation : OK")


if __name__ == "__main__":
    dry = "--dry" in sys.argv
    cibles = [a for a in sys.argv[1:] if not a.startswith("--")] or list(PLANS)
    for rel in cibles:
        print(f"== {rel}")
        scinder(rel, PLANS[rel], dry)
