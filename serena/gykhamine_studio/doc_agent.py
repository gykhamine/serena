"""Documentation des scripts de l'agent (sous-onglet « Agent » de la Documentation API), à copier pour une IA.
Textes en i18n (clés « serveur_fichiers:page_agent_* ») ; les blocs de code sont communs, leurs textes «x» sont traduits.
À tenir à jour avec engine/executor.py et engine/inference.py de l'agent."""
from __future__ import annotations

import re

CODE = {
    'analyse': r'''def executer(dataframe):
    cols = list(dataframe.select_dtypes(include="number").columns)
    n = len(dataframe)
    stats = {"nb_lignes": n, "nb_colonnes": len(dataframe.columns)}
    kpi = {"completude_pct": round(100 * float(dataframe.notna().mean().mean()), 1) if n else 0.0}
    totaux = []
    for c in cols:
        stats[c + "_total"] = float(dataframe[c].sum())
        totaux.append(float(dataframe[c].sum()))
    figures = [{"type": "bar", "x": cols or ["n"], "y": totaux or [n], "titre": "«chart»"}]
    complet = kpi["completude_pct"] >= 90
    return {
        "titre": "«title»",
        "pourquoi": "«why_ok»" if complet else "«why_bad»",
        "comment": "«how»",
        "table_statistiques": stats,
        "figures": figures,
        "explication": "«rows»: " + str(n),
        "analyse_predictive": "«pred_ok»" if n >= 30 else "«pred_bad»",
        "kpi": kpi,
        "conclusion": "«ok»" if complet else "«fix»",
        "recommandations": ["«ok»" if complet else "«fix»"],
    }''',
    'document': r'''def executer(enregistrement):
    textes, nombres = [], []
    for cle, valeur in enregistrement.items():
        if cle == "id" or valeur is None or valeur == "":
            continue
        if isinstance(valeur, (int, float)) and not isinstance(valeur, bool):
            nombres.append((cle, float(valeur)))
        else:
            textes.append(str(valeur))
    nom = textes[0] if textes else "«unknown»"
    total = sum(v for _, v in nombres)
    partie = {"nom": nom, "adresse": "«unknown»", "contact": "«unknown»"}
    return {
        "type_document": "rapport",
        "titre": "«title» - " + nom,
        "reference": "DOC-" + str(enregistrement.get("id", 0)),
        "date": "«unknown»",
        "emetteur": {"nom": "«issuer»", "adresse": "«unknown»", "contact": "«unknown»"},
        "destinataire": partie,
        "lignes": [{"description": c, "quantite": 1.0, "prix_unitaire": v, "montant": v} for c, v in nombres]
                  or [{"description": nom, "quantite": 1.0, "prix_unitaire": 0.0, "montant": 0.0}],
        "totaux": {"sous_total": total, "tva": 0.0, "total": total},
        "notes": "«rows»: " + str(len(textes) + len(nombres)),
        "pied_page": "«footer»",
    }''',
    'formule': r'''def formule(cible):
    import pandas as pd
    serie = pd.to_numeric(pd.Series(cible), errors="coerce").dropna()
    if serie.empty:
        return None
    return float(serie.mean())''',
    'graphique': r'''def dessiner(dataframe, colonnes):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4))
    if len(colonnes) < 2:
        ax.text(0.5, 0.5, "«two»", ha="center")
        ax.axis("off")
        return fig
    df = dataframe[colonnes[:2]].dropna()
    ax.bar(df[colonnes[0]].astype(str), df[colonnes[1]].astype(float))
    ax.set_xlabel(colonnes[0])
    ax.set_ylabel(colonnes[1])
    fig.tight_layout()
    return fig''',
    'ontologie': r'''def etendre(graphe):
    for noeud, attrs in list(graphe.nodes(data=True)):
        if attrs.get("kind", attrs.get("type")) != "table" or attrs.get("nb_enregistrements", 0) > 0:
            continue
        nouveau = "alerte:" + str(noeud)
        graphe.add_node(nouveau, type="alerte", label="«empty» - " + str(attrs.get("label", noeud)), couleur="#e74c3c")
        graphe.add_edge(noeud, nouveau, relation="alerte_vide")
    return graphe''',
    'modele': r'''import numpy
from sklearn.linear_model import Ridge

NOM = "ridge_exemple"


def entrainer(X, y, alpha=1.0, seed=42, on_epoch=None):
    X = numpy.asarray(X, dtype=float)
    y = numpy.asarray(y, dtype=float).reshape(-1)
    est = Ridge(alpha=alpha, random_state=seed).fit(X, y)
    classes = numpy.unique(y)
    entier = bool(numpy.all(classes == numpy.round(classes)) and len(classes) <= 20)
    weights = {"coef": numpy.asarray(est.coef_), "intercept": numpy.array([est.intercept_]), "classes": classes}
    config = {"classification": entier}
    pred = predire(weights, config, X)
    if entier:
        score = float(numpy.mean(pred == y))
    else:
        score = max(0.0, 1.0 - float(numpy.sum((y - pred) ** 2) / (numpy.sum((y - y.mean()) ** 2) + 1e-9)))
    return {"weights": weights, "config": config, "accuracy": 100.0 * score}


def predire(weights, config, X):
    brut = numpy.asarray(X, dtype=float) @ weights["coef"] + weights["intercept"][0]
    if not config["classification"]:
        return brut
    classes = weights["classes"]
    return classes[numpy.argmin(numpy.abs(brut[:, None] - classes[None, :]), axis=1)].astype(int)''',
    'tache': r'''from datetime import datetime

ENTREPRISE_ID = globals().get("ENTREPRISE_ID")


def executer(contexte=None):
    contexte = contexte or {}
    identifiant = contexte.get("enregistrement_id")
    resume = "«run» " + datetime.now().strftime("%H:%M")
    if identifiant and ENTREPRISE_ID:
        from engine.models import Enregistrement
        ligne = Enregistrement.objects.filter(id=identifiant, table__entreprise_id=ENTREPRISE_ID).first()
        if ligne is not None:
            resume = "«done» " + str(identifiant)
    return {"resume": resume, "fichiers": []}''',
}

# Français par défaut ; les autres langues viennent de i18n_defaults/.
TEXTES = {
    'agent_onglet': 'Agent',
    'agent_onglet_serena': 'Serena',
    'agent_copier_tout': 'Tout copier (agent)',
    'agent_intro': "Tu écris un script pour l'agent d'analyse de données (application Django). Ce n'est pas un script Serena : n'utilise ni les fonctions de la documentation Serena, ni GTK.\n- Écris un seul script, du type que je demande. S'il n'est pas clair, demande-le.\n- N'invente ni colonne, ni table, ni module : utilise le contexte fourni, sinon demande-le.\n- Réponds uniquement par un bloc de code Python.",
    'agent_t1': '1. Choisir le type de script',
    'agent_p1': 'Analyse ou compétence : executer(dataframe) -> dict de 10 clés (section 4).\nDocument (facture, reçu, devis...) : executer(enregistrement) -> dict de 10 clés (section 5).\nFormule de calcul : formule(cible) -> nombre, texte, liste ou dict (section 6).\nGraphique de tableau de bord : dessiner(dataframe, colonnes) -> figure matplotlib (section 7).\nCouche d\'ontologie : etendre(graphe) -> networkx.DiGraph (section 8).\nModèle IA : NOM, entrainer(), predire() (section 9).\nTâche planifiée ou déclenchée : executer(contexte=None) -> {"resume", "fichiers"} (section 10).',
    'agent_t2': '2. Le contexte à fournir',
    'agent_p2': "Le mieux : dans l'agent, le bouton qui copie le contexte donne le texte exact qui serait envoyé à l'IA (règles de l'entreprise comprises). S'il diffère de cette page, c'est lui qui prime.\n\nSinon, remplis ce modèle :\nType de script :\nDemande :\nTable (slug) et description :\nColonnes, une par ligne : slug | type | description | options\nQuelques lignes d'exemple en CSV, avec les slugs en en-tête (données fictives si elles sont sensibles) :\nTables liées (leurs colonnes arrivent préfixées : <table_liée>__<slug>) :\nModules autorisés par l'entreprise, s'ils diffèrent des valeurs ci-dessous :\n\nTypes des colonnes dans le DataFrame (déjà convertis, ne pas les reconvertir) :\nnombre, note, barre_progression -> Int64 ; decimal, monnaie, pourcentage, constante -> Float64 ; booleen, switch -> boolean ; date, datetime, horodatage -> datetime64 ; duree -> timedelta ; choix_multiple -> listes ; autres -> texte (object).\nLes valeurs manquantes existent : NaN, NaT ou NA.",
    'agent_t3': '3. Règles du bac à sable (tous les types sauf les tâches)',
    'agent_p3': "Le script est contrôlé avant exécution, puis lancé dans un processus isolé avec une durée limite.\n- Interdit, même dans un commentaire : true, false, null hors guillemets ; input( ; open(.\n- Noms interdits : getattr, setattr, delattr, type, object, eval, exec, compile, breakpoint, globals, locals, vars, dir, et tout nom __x__.\n- Attributs interdits : format (utilise les f-strings ou str()), query, savefig, save, load, eval, os, sys, io, et tout attribut commençant par _, read_, load_, fetch_, scan_ ou sink_.\n- Pas de global ni nonlocal, pas d'import *, pas d'import relatif.\n- Aucun accès fichier, réseau, base de données, ni à django ou engine.\n\nModules par défaut (l'entreprise peut les modifier) :\n- analyse : pandas, numpy, scipy, statsmodels, sklearn, matplotlib, networkx, math, statistics, json, prophet\n- document : datetime, math, json, decimal\n- formule : pandas, numpy, scipy, statsmodels, math, statistics, decimal, prophet\n- graphique : pandas, numpy, scipy, matplotlib, math, statistics, prophet\n- ontologie : networkx, math, statistics, collections, itertools\n- modèle IA : numpy, sklearn, jax, flax, optax, math, statistics, json\nUn module listé peut manquer sur l'installation (prophet, jax...).",
    'agent_t4': '4. Analyse et compétence',
    'agent_p4': 'Signature : executer(dataframe). La seule source est le DataFrame.\nRetour : exactement ces 10 clés, dans cet ordre, aucune vide : titre (str), pourquoi (str), comment (str), table_statistiques (dict), figures (list), explication (str), analyse_predictive (str), kpi (dict), conclusion (str), recommandations (list).\nFigure : {"type": "line"|"bar"|"scatter"|"hist", "x": [...], "y": [...], "titre": "..."} (bins facultatif pour hist).\npourquoi, explication, analyse_predictive, conclusion et recommandations découlent de conditions sur des valeurs calculées.\n\nExemple :\n\n[analyse]',
    'agent_t5': '5. Document',
    'agent_p5': 'Signature : executer(enregistrement), un dict représentant une seule ligne (clés = slugs, plus id).\nRetour : exactement ces 10 clés, dans cet ordre : type_document ("facture", "recu", "bon", "devis", "rapport" ou "autre"), titre, reference, date, emetteur {nom, adresse, contact}, destinataire {nom, adresse, contact}, lignes [{description, quantite, prix_unitaire, montant}], totaux {sous_total, tva, total}, notes, pied_page.\nAucune valeur vide, notes et pied_page compris. N\'ajoute pas les clés blocs ou images, même si une consigne les annonce facultatives : le contrôle actuel les refuse.\nAucun slug écrit en dur : découvre les champs avec enregistrement.items().\n\nExemple :\n\n[document]',
    'agent_t6': '6. Formule de calcul',
    'agent_p6': 'Signature : formule(cible). cible est une Series (formule de colonne) ou un DataFrame (formule de table).\nRetour : le résultat ; None si les données sont vides. Pas de print.\n\nExemple :\n\n[formule]',
    'agent_t7': '7. Graphique de tableau de bord',
    'agent_p7': "Signature : dessiner(dataframe, colonnes). colonnes : slugs choisis, dans l'ordre. N'utilise que ceux-là.\nRetour : la figure matplotlib. Jamais plt.show() ni savefig.\n\nExemple :\n\n[graphique]",
    'agent_t8': "8. Couche d'ontologie",
    'agent_p8': "Signature : etendre(graphe), un networkx.DiGraph déjà construit.\nAjoute seulement des nœuds (id unique préfixé par le type, attributs type et label) et des arêtes (attribut relation). Ne modifie ni ne supprime l'existant. Retourne le graphe.\n\nExemple :\n\n[ontologie]",
    'agent_t9': '9. Modèle IA',
    'agent_p9': 'Définis NOM (a-z, 0-9, _ ; 3 à 30 caractères ; nouveau), entrainer(X, y, ...) et predire(weights, config, X). Pas de classe.\nentrainer renvoie {"weights": {nom: numpy.ndarray}, "config": {...}, "accuracy": 0 à 100}.\npredire reconstruit le modèle à partir de weights et config seulement. lr, epochs, seed et on_epoch sont facultatifs.\n\nExemple :\n\n[modele]',
    'agent_t10': '10. Tâche',
    'agent_p10': 'Signature : executer(contexte=None). Retour : {"resume": str, "fichiers": list}.\ncontexte vaut None pour une tâche planifiée ; pour une tâche déclenchée : categorie, table_id et selon le cas enregistrement_id, champ_id.\nATTENTION : pas de bac à sable. Seul un script défini par un super-administrateur s\'exécute. Rien de destructeur sans demande explicite. Filtre toujours par entreprise, sans id en dur.\nENTREPRISE_ID est fourni par l\'agent : ne l\'écrase pas avec « ENTREPRISE_ID = None ».\nUn script peut utiliser « import serena » si la tâche le demande.\n\nExemple :\n\n[tache]',
    'agent_t11': '11. Corriger un script qui échoue',
    'agent_p11': "Envoie à l'IA : le type de script, le script complet, le message d'erreur exact et le contexte (section 2).\nDemande le script entier corrigé, pas un extrait.",
    'agent_x_chart': 'Totaux',
    'agent_x_title': 'Synthèse',
    'agent_x_why_ok': 'Données complètes',
    'agent_x_why_bad': 'Données incomplètes',
    'agent_x_how': 'Totaux des colonnes numériques',
    'agent_x_rows': 'Éléments lus',
    'agent_x_pred_ok': 'Volume suffisant pour suivre une tendance',
    'agent_x_pred_bad': 'Trop peu de lignes pour prévoir',
    'agent_x_ok': 'Continuer le suivi',
    'agent_x_fix': 'Compléter les valeurs manquantes',
    'agent_x_unknown': 'Non renseigné',
    'agent_x_issuer': 'Mon entreprise',
    'agent_x_footer': 'Document généré',
    'agent_x_two': 'Choisir deux colonnes',
    'agent_x_empty': 'Table vide',
    'agent_x_run': 'Tâche exécutée à',
    'agent_x_done': 'Ligne traitée :',
}

NOMBRE = 11


def sections(textes: dict) -> list[tuple[str, str]]:
    """(titre, texte) de chaque section, exemples insérés à leur marque [nom] et traduits."""
    def code(m):
        return re.sub("«(\\w+)»", lambda x: textes["agent_x_" + x[1]].replace('"', "'"), CODE[m[1]])
    return [(textes[f"agent_t{i}"], re.sub(r"^\[(\w+)\]$", code, textes[f"agent_p{i}"], flags=re.M)) for i in range(1, NOMBRE + 1)]
