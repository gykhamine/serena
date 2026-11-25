#!/usr/bin/env python3
"""agentgy_i18n_attributs.py — passe en catalogue les attributs d'interface restés en français
(data-guide, title, placeholder, alt, aria-label…) que i18n_patch_js_html.py n'avait pas vus :
data-guide n'était pas dans sa liste, et les title="…" des gabarits JS longs lui échappaient.

HTML : attr="Texte"  ->  attr="{% t 'engine/templates/…:a:L:C' %}"
JS   : attr="Texte"  ->  attr="${tj("engine/static/…:a:L:C")}"   (dans un gabarit `…` seulement)

Clés : « <chemin>:a:<ligne>:<colonne> » (jamais en collision). fr.json = texte d'origine ;
en.json = traduction de EN ci-dessous (vide si absente : retombe sur le français).
Idempotent (2e passage = 0), .bak par fichier, jamais de texte « Agent GY » / slogan.

Usage (depuis base_projects/agentgy/) :  python3 ../../patchs/agentgy_i18n_attributs.py [--dry-run]
"""
import json, os, re, sys, shutil

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base_projects", "agentgy")
if os.path.exists("manage.py"):
    RACINE = "."
ENG = os.path.join(RACINE, "engine")
ATTR = re.compile(r'(?<![\w-])\b(data-guide|title|placeholder|alt|aria-label|data-tip|data-title)=(\\?)"([^"<>{}$]{4,}?)\2"')
FR = re.compile(r"[àâçéèêëîïôûùüÿœ]|\b(le|la|les|des|une|vos|votre|pour|avec|dans|ajouter|supprimer|ouvrir|fermer|nom|choisir|cliquez|saisir)\b", re.I)
PROTEGES = ("Agent GY", "Plateforme de gestion de données")
EXCL = ("migrations", "tests", "vendor", "marque", "personnalisation", ".min.", "i18n_defaults")

EN = {
 "Ouvrir dans un espace dédié": "Open in a dedicated space",
 "Statut calculé automatiquement (aucun réglage manuel) : au moins une fusion couvre plusieurs cellules, ou une cellule a une autre nature que sa colonne : la table est donc ignorée par les calculs automatiques et les dashboards tant que cela dure. Données toujours consultables.":
   "Status computed automatically (no manual setting): at least one merge spans several cells, or a cell has a different type than its column. The table is therefore ignored by automatic calculations and dashboards for as long as this lasts. Data remains viewable.",
 "🔍 Rechercher dans toute la table…": "🔍 Search the whole table…",
 "Afficher / masquer la ligne de filtres sous les en-têtes": "Show / hide the filter row under the headers",
 "Formule de colonne (façon Excel)": "Column formula (Excel-style)",
 "Transformer la colonne (remplacer, extraire, mettre en forme — expressions régulières)": "Transform the column (replace, extract, format — regular expressions)",
 "Couleur de la colonne (nom, code hexadécimal ou palette) — reprise dans le PDF": "Column colour (name, hex code or palette) — carried over to the PDF",
 "Couleur de ce champ (nom, code hexadécimal, palette ou charte) — aussi celle de la colonne et du PDF": "Colour of this field (name, hex code, palette or brand guide) — also used for the column and the PDF",
 "Couleur de cette section (nom, code hexadécimal, palette ou charte) — reprise dans le PDF": "Colour of this section (name, hex code, palette or brand guide) — carried over to the PDF",
 "Couleur de ce calcul (nom, code hexadécimal, palette ou charte) — reprise dans le PDF": "Colour of this calculation (name, hex code, palette or brand guide) — carried over to the PDF",
 "Couleur de cette table de calcul (nom, code hexadécimal, palette ou charte) — reprise dans le PDF": "Colour of this calculation table (name, hex code, palette or brand guide) — carried over to the PDF",
 "modifier la valeur (répercutée sur la table liée)": "edit the value (applied to the linked table)",
 "Supprimer": "Delete",
 "Partager cette cellule avec une autre table": "Share this cell with another table",
 "Nom du champ": "Field name",
 "Contexte : un paragraphe pour expliquer": "Context: a paragraph to explain",
 "Créez une nouvelle table pour structurer et collecter vos données. Vous définirez ensuite ses colonnes.": "Create a new table to structure and collect your data. You will then define its columns.",
 "Importez un fichier CSV, Excel ou JSON : une table est créée avec les colonnes détectées. Un export « Exporter la table » (JSON ou Excel de la plateforme) est restauré à l'identique, sur la table d'origine si elle existe encore.":
   "Import a CSV, Excel or JSON file: a table is created with the detected columns. A “Export the table” file (the platform's JSON or Excel) is restored identically, onto the original table if it still exists.",
 "Connectez une base de données externe (PostgreSQL, MySQL, SQL Server, Oracle, MongoDB) par son adresse IP et son port, puis importez-en une table.":
   "Connect an external database (PostgreSQL, MySQL, SQL Server, Oracle, MongoDB) by its IP address and port, then import a table from it.",
 "Réunissez plusieurs tables en un groupe pour les traiter comme une seule grande table. Un fichier trop volumineux est découpé et regroupé automatiquement.":
   "Gather several tables into a group to treat them as one large table. A file that is too large is split and regrouped automatically.",
 "Rangez ensemble des tables et des groupes différents et indépendants dans un conteneur. Un groupe y compte comme une seule table, analysable dans les dashboards et les pages d'analyse.":
   "Store different, independent tables and groups together in a container. A group counts there as a single table, analysable in dashboards and analysis pages.",
 "Configurez le modèle IA, le canal (Dashboard ou Document) et les colonnes autorisées pour chaque table.": "Configure the AI model, the channel (Dashboard or Document) and the allowed columns for each table.",
 "Tâches planifiées (heure/intervalle) ou déclenchées automatiquement par un événement de données (nouvel enregistrement, relation créée, KPI en alerte, événement blockchain...).":
   "Scheduled tasks (time/interval) or tasks triggered automatically by a data event (new record, relation created, KPI alert, blockchain event...).",
 "Recommandations : le moteur fusionne l’état de toutes vos données (tables, relations, KPI, blockchain, tâches) et signale manques, surplus, tendances, concentrations, baisses et anomalies.":
   "Recommendations: the engine merges the state of all your data (tables, relations, KPIs, blockchain, tasks) and flags gaps, surpluses, trends, concentrations, drops and anomalies.",
 "Nom de l'assistant": "Assistant name",
 "Type d'événement (vide = tous), ex: creation_table": "Event type (empty = all), e.g. creation_table",
 "aperçu": "preview",
 "Nom / fonction": "Name / role",
 "Votre message…": "Your message…",
 "Votre commentaire": "Your comment",
}

def main():
    dry = "--dry-run" in sys.argv
    fr_p, en_p = (os.path.join(ENG, "i18n_defaults", n) for n in ("fr.json", "en.json"))
    fr = json.load(open(fr_p, encoding="utf-8")); en = json.load(open(en_p, encoding="utf-8"))
    nb = 0; ignores = []; sans_en = set()
    for r, _, fs in os.walk(ENG):
        if any(x in r for x in EXCL): continue
        for fn in fs:
            ext = fn.rsplit(".", 1)[-1]
            if ext not in ("html", "js") or any(x in fn for x in EXCL): continue
            p = os.path.join(r, fn); rel = os.path.relpath(p, RACINE).replace(os.sep, "/")
            lignes = open(p, encoding="utf-8").read().split("\n"); change = False
            for i, l in enumerate(lignes):
                def sub(m):
                    nonlocal nb, change
                    t = m.group(3)
                    if not FR.search(t) or any(x.lower() in t.lower() for x in PROTEGES): return m.group(0)
                    if ext == "js" and not ("`" in l or "${" in l):
                        ignores.append((rel, i + 1, t[:50])); return m.group(0)
                    cle = f"{rel}:a:{i + 1}:{m.start(3)}"
                    fr[cle] = t
                    en[cle] = EN.get(t, "")
                    if t not in EN: sans_en.add(t)
                    nb += 1; change = True
                    ref = f'${{tj("{cle}")}}' if ext == "js" else "{% t '" + cle + "' %}"
                    return f'{m.group(1)}={m.group(2)}"{ref}{m.group(2)}"'
                lignes[i] = ATTR.sub(sub, l)
            if change and not dry:
                shutil.copy(p, p + ".bak")
                open(p, "w", encoding="utf-8").write("\n".join(lignes))
    if not dry:
        json.dump(fr, open(fr_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(en, open(en_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{nb} attribut(s) {'à passer' if dry else 'passés'} en catalogue ; {len(ignores)} ignoré(s) ; {len(sans_en)} sans traduction EN")
    for x in ignores: print("  ignoré :", x)
    for x in sans_en: print("  sans EN :", x[:60])

if __name__ == "__main__":
    main()
