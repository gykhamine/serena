#!/usr/bin/env python3
"""Identifie les normes réellement en usage dans le code (front-end, back-end, données, processus, signaux) — analyse statique, rien n'est exécuté.
Sert de base à spec.txt : les normes y sont écrites d'après ces mesures, jamais inventées.
Usage : python3 scripts/identifier_normes.py [frontend backend donnees processus signaux]   (défaut : tous)"""
import re, sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DJ_DIR = RACINE / "base_projects" / "agentgy"
HORS = {"base_projects", "patchs", "scripts", "tests", "__pycache__"}
GTK = {p: p.read_text(errors="ignore") for p in RACINE.rglob("*.py") if not HORS & set(p.relative_to(RACINE).parts)}
DJ = {p: p.read_text(errors="ignore") for p in DJ_DIR.rglob("*.py") if "migrations" not in p.parts}
TPL = {p: p.read_text(errors="ignore") for p in DJ_DIR.rglob("*.html")}

def _g1(m):
    return m.group(1)

def mesurer(rx, textes, n=12, fmt=_g1):
    c = Counter()
    for t in textes.values():
        c.update(fmt(m) for m in re.finditer(rx, t, re.M))
    return c.most_common(n)

def nb(rx, textes):
    return [("total", sum(len(re.findall(rx, t, re.M)) for t in textes.values()))]

def frontend():
    styles = {p: t for p, t in GTK.items() if p.name == "styles.py"}
    css = {p: p.read_text(errors="ignore") for p in DJ_DIR.rglob("*.css")}
    return [
        ("GTK marges set_margins(px)", mesurer(r"set_margins\([\w.]+,\s*(\d+)\)", GTK)),
        ("GTK espacement Box spacing=", mesurer(r"spacing=(\d+)", GTK)),
        ("GTK tailles de fenêtre (largeur x hauteur)", mesurer(r"set_default_size\((\d+),\s*(\d+)\)", GTK, 10, lambda m: f"{m.group(1)}x{m.group(2)}")),
        ("GTK classes CSS posées", mesurer(r"add_css_class\(\"([\w-]+)\"\)", GTK, 20)),
        ("GTK widgets Gtk.*", mesurer(r"Gtk\.(\w+)\(", GTK, 16)),
        ("GTK widgets Adw.*", mesurer(r"Adw\.(\w+)\(", GTK, 10)),
        ("GTK alignements", mesurer(r"set_([hv]align)\(Gtk\.Align\.(\w+)\)", GTK, 8, lambda m: f"{m.group(1)}={m.group(2)}")),
        ("GTK boutons icône seule Gtk.Button(icon_name=", nb(r"Gtk\.(?:Toggle)?Button\(\s*icon_name=", GTK)),
        ("GTK boutons via icon_button()/icon_toggle_button()", nb(r"icon(?:_toggle)?_button\(", GTK)),
        ("GTK onglets via tab_label_box()", nb(r"tab_label_box\(", GTK)),
        ("GTK info-bulles set_tooltip_text", nb(r"set_tooltip_text\(", GTK)),
        ("GTK textes via t(...) (i18n)", nb(r"\bt\(\"", GTK)),
        ("GTK couleurs du thème (styles.py)", mesurer(r"(#[0-9a-fA-F]{6})\b", styles, 12)),
        ("GTK règles CSS (styles.py)", nb(r"^[^\s/@][^{;]*\{", styles)),
        ("GTK écart : titres de fenêtre avec emoji", nb(r"enable_window_controls\([^\n]*[\U0001F300-\U0001FAFF\u2600-\u27BF]", GTK)),
        ("Django gabarits HTML", [("fichiers", len(TPL))]),
        ("Django écart : coins arrondis (border-radius non nul)", nb(r"border-radius:\s*[1-9]", css)),
        ("Django CSS variables (app.css)", mesurer(r"(--[\w-]+)\s*:", css, 14)),
        ("Django couleurs (app.css)", mesurer(r"(#[0-9a-fA-F]{6})\b", css, 10)),
    ]

def backend():
    urls = {p: t for p, t in DJ.items() if p.name.startswith("urls")}
    settings = {p: t for p, t in DJ.items() if p.name == "settings.py"}
    return [
        ("Django préfixes de routes name=", mesurer(r"name=\"([a-z]+)_", urls, 8)),
        ("Django routes déclarées", nb(r"\bpath\(", urls)),
        ("Django décorateurs de vue", mesurer(r"^@(\w+)", {p: t for p, t in DJ.items() if p.name.startswith("views")}, 10)),
        ("Django réponses JsonResponse", nb(r"JsonResponse\(", DJ)),
        ("Django statuts (STATUT_CHOICES)", mesurer(r"\(\"([a-z_]+)\",\s*\"[^\"]*\"\)", {p: "".join(re.findall(r"STATUT_CHOICES = \[.*?\n\s*\]", t, re.S)) for p, t in DJ.items() if p.name == "models.py"}, 14)),
        ("Django middlewares (settings)", mesurer(r"['\"]([\w.]*[Mm]iddleware[\w.]*)['\"]", settings, 12)),
        ("Django limitation de débit ratelimit", nb(r"ratelimit|limiter\(", DJ)),
    ]

def donnees():
    models = {p: t for p, t in DJ.items() if p.name == "models.py"}
    return [
        ("Django modèles", nb(r"^class \w+\(models\.Model\)", models)),
        ("Django types de champs", mesurer(r"models\.(\w+Field|ForeignKey|OneToOneField|ManyToManyField)\(", models, 12)),
        ("Django on_delete", mesurer(r"on_delete=models\.(\w+)", models, 6)),
        ("Django related_name", nb(r"related_name=", models)),
        ("Django migrations (fichiers)", [("fichiers", len(list(DJ_DIR.rglob("migrations/0*.py"))))]),
        ("GTK stockage (config/JSON/SQLite)", mesurer(r"\b(json\.(?:load|dump)s?|sqlite3\.connect|get_config|save_config)\(", GTK, 8)),
        ("GTK journalisation global_log(", nb(r"global_log\(", GTK)),
    ]

def processus():
    return [
        ("GTK tâches de fond", mesurer(r"\b(run_async|threading\.Thread|GLib\.idle_add|GLib\.timeout_add|StaleGuard)\b", GTK, 8)),
        ("GTK sous-processus", mesurer(r"subprocess\.(run|Popen|check_output)\(", GTK, 4)),
        ("GTK timeout= sur sous-processus", mesurer(r"timeout=(\d+)", GTK, 8)),
        ("Django tâches Celery", mesurer(r"@(shared_task|app\.task)|\.(delay|apply_async)\(", DJ, 6, lambda m: m.group(0))),
        ("Django exécution IA en bac à sable (executor)", nb(r"def executer|timeout", {p: t for p, t in DJ.items() if p.name == "executor.py"})),
    ]

def signaux():
    return [
        ("GTK signaux connect(\"…\")", mesurer(r"\.connect\(\"([\w:-]+)\"", GTK, 20)),
        ("GTK notify::propriété", mesurer(r"\.connect\(\"(notify::[\w-]+)\"", GTK, 8)),
        ("Django signaux (@receiver / Signal)", mesurer(r"(@receiver\(\w+|\bSignal\()", DJ, 6)),
        ("Django apps.ready()", nb(r"def ready\(", DJ)),
    ]

DOMAINES = {"frontend": frontend, "backend": backend, "donnees": donnees, "processus": processus, "signaux": signaux}

if __name__ == "__main__":
    for d in [a for a in sys.argv[1:] if a in DOMAINES] or DOMAINES:
        print(f"\n== {d.upper()}")
        for nom, res in DOMAINES[d]():
            print(f"  {nom}: " + (", ".join(f"{k} x{v}" for k, v in res) or "aucune occurrence"))
