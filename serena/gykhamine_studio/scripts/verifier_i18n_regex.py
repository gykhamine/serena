#!/usr/bin/env python3
"""verifier_i18n_regex.py — détecte, par REGEX, le texte français présenté à l'utilisateur qui n'est pas passé par t()/tf().

Complète scripts/verifier_i18n_affiche.py (AST) : ici, un lexeur à une seule regex découpe chaque fichier en chaînes /
commentaires (une apostrophe de commentaire ou un « # » dans une chaîne ne désynchronise donc jamais le balayage), puis des
regex de CONTEXTE décident si la chaîne est affichée : argument d'un appel d'affichage (set_label, toast, _log de terminal,
_set_status, _stat_row, tab_label_box…), argument nommé d'affichage (label=, title=, placeholder=, tooltip…), variable de
message (msg = …), message d'exception (raise XError("…")), ligne de statut (.append("✅ …")). Les chaînes implicitement
concaténées ("a" "b") sont une seule chaîne. Une chaîne déjà dans t()/tf() n'est jamais signalée.

Classes de résultat :
  A  patchable : dans une fonction -> patchs/i18n_residuel_patch.py les traite
  B  à relire  : niveau module/classe (évalué avant le choix de la langue : jamais modifié automatiquement)
Exclus (pas du texte d'interface) : patchs/ scripts/ docs/ tests/ …, modules de génération de code (*_ir.py, *_catalog.py,
parser.py…), consoles/API serveur (project_update_server, plugin_api_server), config.py.
Usage : python3 scripts/verifier_i18n_regex.py [racine] [--tout]   (0 = rien à traduire, 1 = reste du français)"""
import os, re, sys

RACINE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EXCL_DIRS = {"base_projects", "migrations", "tests", "patchs", "scripts", "experience", "etape", "docs", "documentation_officielle",
             "log_de_maintenace_ia_ign", "i18n_defaults", "__pycache__", "legal", "architecture", "conf"}
EXCL_FILES = {"config.py", "i18n.py", "project_update_server.py", "plugin_api_server.py",
              "net_dualstack.py", "parser.py", "ui_icons.py", "database.py", "ts_core.py", "graph_compiler.py", "split_tabs_to_pages.py", "integration_paiement.py"}
EXCL_SUFFIX = ("_ir.py", "_catalog.py", "_catalogue.py")

# ── lexeur : UNE regex = chaîne (préfixe + triple ou simple guillemet) | commentaire ───────────────────────────────────────
LEX = re.compile(r'''(?P<s>(?i:(?:rb|br|fr|rf|r|b|f|u)?)(?:"""(?:\\.|[^\\])*?"""|\'\'\'(?:\\.|[^\\])*?\'\'\'|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'))|(?P<c>\#[^\n]*)''', re.S)

# ── détection du français ─────────────────────────────────────────────────────────────────────────────────────────────────
FR = re.compile(r"[àâçéèêëîïôûùüÿœ]|\b(le|la|les|des|une|vos|votre|pour|avec|dans|ajouter|supprimer|ouvrir|fermer|choisir|erreur|impossible|cette|pas|est|sont|sans|vous|nous|annuler|aucun\w*|enregistr\w+|fichiers?|dossiers?|projets?|serveur|lancer|activer|disponible|adresse|introuvable|requis|invalide|échec|termin\w+|créé\w*|ouvert|ferm\w+|nouveau|nouvelle|mot de passe|ajouté|supprimé|copié|chargement|analyse|génération)\b", re.I)
LETTRES = re.compile(r"[A-Za-zÀ-ÿ]{3,}")

# ── contextes d'affichage ─────────────────────────────────────────────────────────────────────────────────────────────────
TOUS = None  # tout argument positionnel de l'appel peut être un texte affiché
_NOMS_TEXTE = (
    "set_label", "set_title", "set_text", "set_tooltip_text", "set_tooltip_markup", "set_placeholder_text", "set_subtitle",
    "set_markup", "set_heading", "set_body", "set_message", "set_detail", "set_description", "show_toast", "_show_toast",
    "_toast", "toast_cb", "toast", "Label", "Button", "new_with_label", "new_with_mnemonic", "_set_status",
    "_set_cipher_status", "_set_hash_result", "_show_error", "_stat_row", "_detail_row", "_list_section", "_btn", "_ib",
    "_entry", "_switch", "_combo", "_section_header", "_add_button", "_add_custom_service_row", "_build_full_view_box",
    "_copy_to_clipboard", "_run_stat_cmd", "_export_report", "_run_system_script", "_bm_toast", "_generate_qr_code",
    "open_toplevel_js_editor", "open_toplevel_logic_editor", "_browse_file", "_browse_folder", "TreeViewColumn", "_append",
    "_append_log", "_log", "log", "log_callback", "log_fn", "log_cb", "progress_cb", "_reload_graph", "_qr_panel", "_add_web",
    "set_status", "_set_msg", "_status", "GraphDiagnostic", "tab_label_box", "enable_window_controls")
APPELS = {n: TOUS for n in _NOMS_TEXTE}
APPELS["idle_add"] = "apres_rappel"  # GLib.idle_add(rappel, "texte", …) : les arguments APRÈS le rappel sont affichés
KWARGS = {"label", "title", "subtitle", "tooltip_text", "tooltip", "placeholder_text", "placeholder", "heading", "body",
          "delete_tooltip", "button_label", "empty_text", "dir_label", "file_label", "ip_label", "verdict", "msg", "error_msg",
          "status_msg", "err", "sub", "ip_addr", "own_addr", "error", "documentation", "source_label", "prefix", "suffix",
          "tpl_mark", "debug_label", "primary_host", "allowed_network"}
ERREURS = re.compile(r"(?:^|\.)\w*(?:Error|Exception)$")
NON_UI = ("KeyError", "ImportError", "AttributeError", "NotImplementedError", "TypeError")
GLYPHE = re.compile(r"^\s*(?:[✅❌⚠♻⏳ℹ✔✖▶⏹]|\u200d|\ufe0f)")
LOGGERS = re.compile(r"(?:^|\.)(?:logger|logging|LOG|_LOG|_logger|log_)\.\w+$")  # receveur logger : console, pas interface
PREFIXE_OK = re.compile(r"(?:\belse|\bor|\band|\+)\s*$")


def lexer(src):
    """[(debut, fin)] des chaînes + copie « code » (chaînes -> 'S…S', commentaires -> espaces) pour lire le contexte."""
    code, jetons, dernier = [], [], 0
    for m in LEX.finditer(src):
        code.append(src[dernier:m.start()])
        bloc = src[m.start():m.end()]
        if m.group("s") is not None:
            jetons.append((m.start(), m.end()))
            code.append(re.sub(r"[^\n]", "S", bloc))
        else:
            code.append(re.sub(r"[^\n]", " ", bloc))
        dernier = m.end()
    code.append(src[dernier:])
    return jetons, "".join(code)


def groupes(src, jetons, code):
    """Fusionne les chaînes séparées par des blancs seulement (concaténation implicite) en un seul littéral."""
    out = []
    for d, f in jetons:
        if out and not code[out[-1][1]:d].strip():
            out[-1] = (out[-1][0], f)
        else:
            out.append((d, f))
    return out


def remonter(code, p):
    """Remonte depuis p : (position de la parenthèse/crochet ouvrant englobant ou -1, nombre de virgules de niveau 0, début du
    segment courant). S'arrête à la fin de l'instruction (saut de ligne de niveau 0 sans continuation)."""
    depth, i, virgules, debut = 0, p - 1, 0, None
    while i >= 0:
        c = code[i]
        if c in ")]}":
            depth += 1
        elif c in "([{":
            if depth == 0:
                return i, virgules, (i + 1 if debut is None else debut)
            depth -= 1
        elif c == "," and depth == 0:
            virgules += 1
            if debut is None:
                debut = i + 1
        elif c == "\n" and depth == 0 and not re.search(r"[\\,(\[{]\s*$", code[:i].rstrip(" \t")):
            return -1, virgules, (i + 1 if debut is None else debut)
        i -= 1
    return -1, virgules, (0 if debut is None else debut)


def contexte(code, p):
    """(genre, nom) si la chaîne qui commence en p est affichée, sinon None. genre : appel|kw|var|raise|append|retour."""
    j, idx, debut = remonter(code, p)
    seg = code[debut:p]
    m = re.match(r"\s*(\w+)\s*=(?!=)\s*(.*)$", seg, re.S)
    reste, nom_kw = (m.group(2), m.group(1)) if m else (seg, None)
    if reste.strip() and not PREFIXE_OK.search(reste):
        return None  # la chaîne n'est pas la valeur directe (appel imbriqué, opération…)
    if nom_kw:
        if nom_kw not in KWARGS:
            return None
        return ("kw" if j >= 0 and code[j] == "(" else "var", nom_kw)
    if j < 0:  # niveau instruction : return False, "message"
        ligne = code[code.rfind("\n", 0, p) + 1:p]
        return ("retour", "return") if re.match(r"\s*return\s+\(?\s*(?:True|False|None)\s*,\s*(?:.*\b(?:or|else)\s*)?$", ligne) else None
    if code[j] != "(":
        return None
    mm = re.search(r"([\w.]*\w)\s*$", code[:j])
    if not mm:  # tuple (False, "message")
        return ("retour", "tuple") if idx == 1 and re.match(r"\s*(?:True|False|None)\s*,", code[j + 1:p]) else None
    nom = mm.group(1)
    court = nom.split(".")[-1]
    if re.search(r"\braise\s+$", code[:mm.start()]) and ERREURS.search(nom) and court not in NON_UI:
        return ("raise", nom)
    if court == "append" and idx == 0:
        return ("append", nom)
    if court in APPELS:
        regle = APPELS[court]
        if regle == "apres_rappel" and idx < 1:
            return None
        if court in ("log", "_log", "log_callback", "log_fn", "log_cb") and LOGGERS.search(nom):
            return None
        return ("appel", court)
    return None


def dans_fonction(code, p, internes=frozenset()):
    """True si la position p est DANS le corps d'un def (on remonte les blocs englobants par indentation). `internes` :
    numéros de lignes (0-based) situés à l'intérieur d'une chaîne multiligne (texte de docstring : indentation sans sens)."""
    lignes = code[:p].split("\n")
    courant = len(lignes[-1]) - len(lignes[-1].lstrip())
    for n in range(len(lignes) - 2, -1, -1):
        l = lignes[n]
        if not l.strip() or n in internes:
            continue
        ind = len(l) - len(l.lstrip())
        if ind < courant:
            if re.match(r"\s*(?:async\s+)?def\s", l):
                return True
            courant = ind
            if ind == 0:
                return False
    return False


def detecter(racine=RACINE, tout=False):
    """[dict(fichier, ligne, col, fin_ligne, genre, nom, texte, classe, debut, fin)] pour chaque chaîne française affichée."""
    res = []
    racine = os.path.normpath(racine)
    for r, ds, fs in os.walk(racine):
        ds[:] = [d for d in ds if d not in EXCL_DIRS]
        for fn in sorted(fs):
            if not fn.endswith(".py") or fn in EXCL_FILES or fn.endswith(EXCL_SUFFIX) or fn.endswith(".bak"):
                continue
            p = os.path.join(r, fn)
            rel = os.path.relpath(p, racine).replace(os.sep, "/")
            try:
                src = open(p, encoding="utf-8").read()
            except Exception:
                continue
            jetons, code = lexer(src)
            internes = {n for d, f in jetons for n in range(src.count("\n", 0, d) + 1, src.count("\n", 0, f) + 1)}
            for d, f in groupes(src, jetons, code):
                txt = src[d:f]
                if txt[:3] in ('"""', "'''") or re.match(r"(?i)[a-z]{1,2}('''|\"\"\")", txt):
                    continue  # docstring / bloc : hors périmètre
                if not (FR.search(txt) and LETTRES.search(txt)):
                    continue
                ctx = contexte(code, d)
                if ctx is None:
                    continue
                genre, nom = ctx
                if genre == "append" and not GLYPHE.match(re.sub(r"^(?i:[a-z]{0,2})[\"']+", "", txt)):
                    continue
                if re.match(r"(?i)[rb]{1,2}['\"]", txt):
                    continue  # r"…" / b"…" : regex ou octets, pas un texte affiché
                ligne = src.count("\n", 0, d) + 1
                col = d - (src.rfind("\n", 0, d) + 1)
                classe = "A" if dans_fonction(code, d, internes) else "B"
                res.append(dict(fichier=rel, ligne=ligne, col=col, genre=genre, nom=nom, texte=txt, classe=classe, debut=d, fin=f))
    return res


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    racine = args[0] if args else RACINE
    hits = detecter(racine, "--tout" in sys.argv)
    for h in hits:
        print(f"{h['classe']} {h['fichier']}:{h['ligne']} [{h['genre']}:{h['nom']}] {h['texte'].strip()[:90]}")
    a = sum(h["classe"] == "A" for h in hits)
    print(f"\n{len(hits)} texte(s) français affiché(s) hors t()/tf() : {a} patchable(s) (A), {len(hits) - a} à relire (B : niveau module/classe, évalué avant le choix de la langue).")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
