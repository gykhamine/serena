"""Documentation du Canal et de l'API interne pour une IA, affichée par le serveur de fichiers (onglet Documentation API).
Les textes passent par l'i18n (clés « serveur_fichiers:page_api_* ») ; les blocs de code, communs à toutes les langues, sont ici.
À tenir à jour avec canal.py et plugin_api_server.py."""
from __future__ import annotations

import ast
import re

try:
    from .canal import FONCTION
except ImportError:
    from canal import FONCTION


def _sans_commentaires(source: str) -> str:
    """Les fonctions de `commun.py` sans docstrings ni commentaires : le texte explicatif est celui de la langue choisie."""
    arbre = ast.parse(source)
    for f in arbre.body:
        if ast.get_docstring(f):
            del f.body[0]
    return ast.unparse(arbre)


CODE = {
    "canal": _sans_commentaires(FONCTION),
    'projet': r"""import os, sys, time

root = os.environ["SERENA_PROJET"]
if (api("/project") or {}).get("path") != root:
    api("/project/open", {"path": root})
    for _ in range(30):
        time.sleep(1)
        if (api("/project") or {}).get("path") == root:
            break
    else:
        sys.exit("Project did not open")""",
    'actions': r"""api("/control/actions") -> {"actions": [...], "avec_arguments": {...}}
api("/control/action", {"name": "_run_pg_rundb"})
api("/control/action", {"name": "_run_manage_command", "args": ["migrate"]})""",
    'attente': r"""def wait_service(name, state=True, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        if (api("/control/services") or {}).get(name) is state:
            return
        time.sleep(2)
    raise RuntimeError("Service %s did not reach %s" % (name, state))""",
    'direct': r"""import subprocess
subprocess.run([sys.executable, "manage.py", "migrate", "--no-input"], check=True)""",
    'routes': r"""GET  /ping, /project, /project/recent, /editor/current
POST /files/read {path}        -> {content, path}   (absolute path inside the open project)
POST /files/write {path, content}
POST /files/create {path} | /files/delete {path} | /files/rename {path, new_name}
POST /terminal/run {cmd}       (visible in the Serena terminal; no output returned)
POST /terminal/log {msg}
POST /ui/toast {msg}
POST /ai/prompt {prompt}       -> {response}""",
    'pont': r"""import serena

serena.panneau._run_pg_rundb()
print(serena.panneau.liste())
print(serena.app.project_root.as_posix())
print(serena.app.config.get("language"))
print(serena.serena_hub.readme("repo"))""",
    'pont_erreur': r"""import sys, serena
try:
    serena.panneau._run_redis_start()
except RuntimeError as e:
    sys.exit(str(e))""",
    'extension': r"""def activate(api): ...
def deactivate(): ...
api.on("file.saved", cb)
api.add_command(id, title, cb, accel)          api.run_command(id)
api.add_widget(zone, widget), api.add_button(zone, label, cb)

api.wrap(obj, "method", f)
api.add_css(css), api.timeout(ms, cb), api.run_async(work, on_done), api.toast(text), api.log(text)
api.storage (persistent JSON), api.path (extension folder), api.config
api.window, api.editor, api.files, api.control_panel, api.app""",
    'boutons': r"""<input type="file" id="choix" multiple>
<button id="lancer">OK</button>
<div id="liens"></div>
<script>
const serena = m => parent.postMessage(m, "*");
lancer.onclick = () => serena({serena: "lancer", script: "actions/x.py",
  donnees: {titre: "CV"}, fichiers: [...choix.files]});
addEventListener("message", e => {
  if (e.source !== parent) return;
  const m = e.data;
  if (m.serena === "etat" && m.etat === "reussi") {
    liens.replaceChildren();
    m.fichiers.forEach(nom => serena({serena: "fichier", nom}));
  }
  if (m.serena === "fichier" && m.blob) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(m.blob);
    a.download = m.nom;
    a.textContent = m.nom;
    liens.append(a, document.createElement("br"));
  }
});
</script>""",
    'script_page': r"""d = donnees({})
for chemin in d.get("fichiers", []):
    envoyer_au_canal(chemin)
repondre_page({"titre": d.get("titre")})""",
    'page': r"""from commun import envoyer_page
envoyer_page("pages/home.html", "Home")""",
    'appareil': r"""audio = demander_appareil("micro", "Note")            # WAV
place = demander_appareil("localisation")              # dict

import cv2
for path in flux_appareil("camera", intervalle=0.5):
    image = cv2.imread(path)""",
}

# Ce qu'on veut construire -> numéros des sections (api_t<n>) copiées avec l'introduction.
BUTS = {"script": (21, 22, 1, 2, 3, 4, 5, 6, 8, 9, 10, 18, 20, 25, 17), "django": (21, 22, 23, 25, 17),
        "mobile": (21, 22, 24, 1, 2, 7, 15, 9, 10, 16, 18, 20, 25, 17), "pont": (1, 9, 10, 25, 17), "plugin": (21, 22, 13, 9, 10, 25, 17),
        "extension": (21, 22, 14, 9, 10, 25, 17), "gtk": (21, 22, 12, 9, 10, 25, 17), "gnome": (22, 19, 25, 17), "hub": (21, 11, 17)}

# Français par défaut (sans Serena) ; les autres langues viennent de i18n_defaults/.
TEXTES = {
    'api_hors': r"""Hors du projet : """,
    'api_aucun': r"""Aucun projet ouvert dans Serena""",
    'api_titre': r"""Documentation API""",
    'api_tout': r"""Tout copier""",
    'api_copier': r"""Copier""",
    'api_t1': r"""1. Contexte et règles""",
    'api_p1': r"""Cette documentation concerne les scripts d'automatisation Python exécutés par Serena, et chaque type de projet géré par Serena. Sauf mention contraire, « script » désigne un tel script, quel que soit le type du projet.
- Le script se trouve dans le projet de l'utilisateur, qui le lance depuis la page du serveur de fichiers (fichiers du projet > Exécuter).
- Il s'exécute sur l'ordinateur de Serena : dossier courant = racine du projet, aucun bac à sable, droits de Serena, pas de saisie au clavier (sauf applications mobiles, section 14).
- Les arguments de ligne de commande sont facultatifs (sys.argv).
- Les print() apparaissent dans l'onglet Log. Code de sortie 0 = réussite, autre = échec.
- Les fichiers rendus avec envoyer_au_canal() (section 2) se téléchargent depuis l'onglet Canal, ou depuis la page qui a lancé le script (section 15).
- Variables d'environnement : SERENA_PROJET (racine du projet), SERENA_CANAL (dossier des fichiers rendus), SERENA_API_URL, SERENA_API_TOKEN.
- L'API interne fonctionne même si le serveur API des plugins est éteint. Serena doit être en marche.
- N'utilise que la bibliothèque standard. N'affiche et n'enregistre jamais SERENA_API_TOKEN.""",
    'api_t2': r"""2. Fonctions de base (à copier dans chaque script)""",
    'api_p2': r"""api(route, corps) appelle l'API interne : GET sans corps, POST sinon ; elle renvoie le champ « data » (parfois None).
envoyer_au_canal(source, nom) rend un fichier, ou un dossier compressé en ZIP. envoyer_page(source, titre) rend une page web (section 15).
etape(nom, etat, port) annonce une étape, affichée sur la page pendant l'exécution (etat : cours, fait, pause, echec).
projet_ouvert() donne le dossier ouvert en ce moment (section 3).

[canal]""",
    'api_t3': r"""3. Ouvrir d'abord le bon projet""",
    'api_p3': r"""Le Control Panel agit sur le projet actuellement ouvert dans Serena, qui n'est pas forcément celui du script. Commence chaque script ainsi :

[projet]

Ouvrir un projet change ce que l'utilisateur voit sur l'écran de Serena.

Exception : si le script doit agir sur le dossier que l'utilisateur a ouvert EN CE MOMENT, n'ouvre rien. Utilise p = projet_ouvert() (section 2) à la place de SERENA_PROJET : p.lire(), p.ecrire(), p.chemin(), avec des chemins relatifs au projet ouvert.""",
    'api_t4': r"""4. Actions du Control Panel""",
    'api_p4': r"""La première route donne les actions sans argument (actions) et avec arguments (avec_arguments).

[actions]

Actions courantes sans argument :
Serveurs Django : _start_devserver, _start_gunicorn, _start_uvicorn, _stop_all_services
PostgreSQL : _run_pg_initdb, _run_pg_creatdb, _run_pg_rundb, _run_pg_stopdb, _run_pg_backup
Redis : _run_redis_start, _run_redis_stop
Nginx : _run_nginx_start, _run_nginx_stop, _run_nginx_restart
Coturn : _run_coturn_start, _run_coturn_stop
Venv : _run_venv_create, _run_venv_activate
Serveur de fichiers : _run_file_server_stop (coupe la page de l'utilisateur : ne l'appelle que s'il le demande)

Règles :
- Utilise les noms exacts listés par /control/actions, jamais le libellé d'un bouton : un libellé partiel peut cliquer le mauvais bouton.
- Certaines actions ouvrent un dialogue ou demandent un mot de passe sur l'écran de Serena : un script ne peut pas répondre.
- N'exécute jamais d'action destructrice (réinitialiser, restaurer, supprimer, promouvoir) sans demande explicite.""",
    'api_t5': r"""5. Attendre et vérifier les résultats (important)""",
    'api_p5': r"""- Une action acceptée est seulement lancée : elle ne renvoie ni code de sortie ni texte.
- Si l'interface de Serena est bloquée plus de 10 s, l'API peut répondre « réussi » alors que rien n'a tourné. Vérifie toujours l'effet.
- Pour les services, interroge api("/control/services") -> {nom: true/false}. Appelle-la une fois pour connaître les noms exacts.

[attente]

- Quand une étape exige un vrai résultat (migrations, tests, sauvegarde, vérification), n'utilise pas l'API, lance-la directement (sys.executable est l'interpréteur du projet) :

[direct]""",
    'api_t6': r"""6. Autres routes utiles""",
    'api_p6': r"""Les routes sont relatives à SERENA_API_URL. api("/routes") donne la liste complète.
/files/read attend un chemin absolu dans le projet ouvert. /terminal/run s'exécute dans le terminal visible et ne renvoie pas de texte.

[routes]""",
    'api_t7': r"""Boîte à compétences d'un projet""",
    'api_p7': r"""Un projet est une boîte à compétences, listée sous @projet, s'il a un dossier « skill » à sa racine ou s'il est ajouté aux boîtes à outils depuis cette page (rien n'est copié, et la boîte reste quand on change de projet).
Sont des compétences : les scripts dont la première ligne est « # nom_du_fichier.py — COMPÉTENCE », et ceux qui se servent de l'API Serena. Les autres scripts ne sont pas listés.
Le fichier facultatif skill/skill.json restreint encore la liste : {"scripts": ["tools/*.py"]}
La boîte est en lecture seule depuis l'onglet des compétences : modifie les fichiers dans le projet.""",
    'api_t8': r"""7. Structure attendue d'un script""",
    'api_p8': r"""1. Fonctions de base (section 2).
2. Ouvrir et vérifier le projet (section 3).
3. Une étape à la fois : agir, vérifier, afficher le résultat.
4. S'arrêter au premier échec avec sys.exit("message clair").
5. Rendre journaux ou sauvegardes avec envoyer_au_canal(chemin).
6. Le script doit pouvoir être lancé deux fois (vérifier avant de démarrer un service).
Rends un seul fichier .py complet et dis quelles étapes ne peuvent pas être vérifiées. Première ligne d'une compétence : « # nom_du_fichier.py — COMPÉTENCE ».""",
    'api_t9': r"""8. Module Serena : le pont (import serena)""",
    'api_p9': r"""Le module Serena (import serena) est un pont vers Serena en marche : au lieu de réécrire une fonction de Serena, ton script l'appelle. L'appel s'exécute dans Serena, sur la boucle principale GTK, et le résultat revient au script.

Disponibilité : dès que Serena est lancé. Scripts lancés par Serena : rien à faire. Scripts lancés à la main sur le même poste : dossier pont dans PYTHONPATH. Autre machine : API réseau avec SERENA_API_URL, SERENA_API_TOKEN et SERENA_API_CA.

Points d'entrée : serena.app, serena.panneau (Control Panel), serena.fichiers (gestionnaire de fichiers), serena.<module> (modules de la section 9), serena.module("os") (tout module Python).

[pont]

Opérations :
- objet(...) appelle, objet.lire() lit, objet.liste() donne les noms.
- objet.x = valeur et del objet.x modifient Serena.
- objet[cle], len(objet), for, in, if, str et with fonctionnent.
- serena.attr(objet, "nom") atteint tout attribut, y compris lire, liste et __class__.

Valeurs échangées :
- Textes, nombres, booléens, None, listes, tuples, ensembles, dictionnaires et octets sont copiés avec leur type.
- Tout autre objet revient comme un pont, sans limite de nombre ; serena.oublier() les libère.
- En argument : toutes ces valeurs, les ponts, les chemins et les fonctions.

Rappels : une fonction passée à Serena s'exécute dans ton script. Pour les signaux qui arrivent plus tard, termine par serena.attendre() ; serena.arreter() l'interrompt.

Durée : aucun délai limite. Un appel long fige la fenêtre de Serena ; serena.en_fond(fonction, ...) l'évite (sauf sur des widgets). Les dialogues s'ouvrent sur l'ordinateur de Serena.

Sécurité : aucune restriction. Le jeton est la seule barrière : qui l'obtient contrôle la machine avec tes droits.

Erreurs : un échec dans Serena lève RuntimeError avec le type et le message d'origine.

[pont_erreur]

Application mobile : le même module sert dans actions/<nom>.py. L'effet se produit sur l'ordinateur de Serena, pas sur le téléphone : affiche le résultat avec print() ou renvoie une page (section 15).""",
    'api_t10': r"""9. Modules de Serena (import serena)""",
    'api_p10': r"""serena.app       l'application : app.config, app.project_root, app.win, app.extensions
serena.panneau   le Control Panel (serveurs, bases, venv, git...) ; serena.panneau.liste() liste ce qu'il offre
serena.fichiers  le panneau des fichiers
serena.<module>  tout module du paquet, par exemple serena.serena_hub, serena.projet_gtk, serena.git_support
Modules utiles : canal (exécution des scripts), serveur_fichiers (cette page web), serena_hub et hub_installes (catalogue et installations), creation_projets et types_projets (nouveaux projets), extensions, widgets.plugin_loader (plugins), projet_gtk (interface GTK de projet), i18n (langues), authors (profil).
Avant d'appeler un module inconnu, lis-le : print(help(serena.<module>)) ou dir().
Aucun texte d'interface de Serena n'est écrit en dur : ce sont des clés de i18n_defaults/fr.json et en.json.""",
    'api_t11': r"""10. Types de projets""",
    'api_p11': r"""Serena reconnaît un projet à ses fichiers :
plugin.json -> plugin ; extension.json ou extension.py -> extension Serena ; mobile.json -> application mobile ; manage.py -> Django ; .gscode_gtk.json -> interface GTK ; sinon projet simple.
Publication sur Serena Hub (facultative) : deploy/hub.json {"nom","version","date","type","developpeur","compte","logo","captures"}, deploy/description.txt, deploy/logo.png.
Types : serena, plugin, extension, mobile, gtk, django, blackops, api, projet.""",
    'api_t12': r"""11. Projets GTK""",
    'api_p12': r"""Un projet peut afficher sa propre interface GTK 4 dans la fenêtre de Serena.
Réglage par projet, dans <projet>/.gscode_gtk.json : {"entree": "interface/main.py", "auto": true, "plein_ecran": true}
entree = fichier d'entrée relatif au projet ; auto = démarre à l'ouverture du projet ; plein_ecran = plein écran.
Le fichier d'entrée définit une sous-classe de Gtk.Window (même contrat qu'un plugin) :
    class Main(Gtk.Window):
        def __init__(self, parent=None, log_callback=None, on_open_in_editor=None): ...
En mode intégré, Serena importe le fichier et utilise sa propre boucle GTK : ne lance jamais de seconde boucle, n'appelle jamais sys.exit().
Il peut aussi tourner comme programme normal (Python du .venv ou venv du projet, dossier courant = racine).""",
    'api_t13': r"""12. Plugins""",
    'api_p13': r"""Un plugin ajoute un bouton et une fenêtre au Control Panel.
Forme dossier (conseillée) : <plugins>/<id>/ avec plugin.json {"name","id","main":"plugin.py","version","api_version":1,"description","languages":["fr","en"]}. L'ancienne forme <plugins>/nom.py marche aussi.
Le fichier d'entrée définit PLUGIN_NAME (libellé du bouton) et PLUGIN_DIALOG (la classe Gtk.Window) :
    class MaFenetre(Gtk.Window):
        def __init__(self, parent=None, log_callback=None, on_open_in_editor=None): ...
Place la logique dans un paquet au nom unique (le dossier du plugin est ajouté à sys.path), les textes dans i18n/fr.json et en.json, avec des tests exécutables sans GTK.""",
    'api_t14': r"""13. Extensions Serena""",
    'api_p14': r"""Une extension modifie l'interface de Serena : <plugins>/extensions/<id>/extension.py avec extension.json {"name","id","version","api":1,"enabled":true,"description","languages","settings"}.
activate(api) est obligatoire ; deactivate() est facultatif (tout ce qui est enregistré par api est retiré de toute façon).

[extension]

api.on : événements file.*, editor.tab_*, project.*, window.opened / window.closed.
Zones : "editor.toolbar", "editor.tabs", "control_panel", "file_panel".
api.wrap remplace un comportement : f(original, *args, **kwargs) ; api.before et api.after observent.
api.storage : JSON persistant ; api.path : dossier de l'extension ; window, editor, files, control_panel, app : objets réels de l'interface.
on_window, windows, window_of : fenêtres des plugins et des interfaces GTK de projet.
N'importe GTK que dans les fonctions qui en ont besoin. En cas de conflit, l'extension la plus récente l'emporte.""",
    'api_t15': r"""14. Applications mobiles""",
    'api_p15': r"""Une application mobile est un projet dont les scripts Python apparaissent comme boutons (compétences) sur cette page web.
mobile.json {"name","description","version"} ; skill/skill.json {"scripts": ["actions/*.py"]}
actions/<nom>.py = un bouton, lancé depuis la racine du projet. Fiche facultative : skill/actions/<nom>.txt et <nom>.png.
input() et getpass.getpass() ouvrent un formulaire sur le téléphone ; « (y/n) » donne des boutons Oui / Non ; une question contenant "file" ou "path" ouvre le sélecteur de fichiers.
commun.py contient les fonctions de la section 2.
Pour piloter Serena depuis un bouton : import serena (sections 8 et 9).""",
    'api_t16': r"""15. Renvoyer une page""",
    'api_p16': r"""Un script peut répondre par une page web avec envoyer_page (section 2) : un fichier .html, ou le HTML lui-même. À la fin du script, elle s'affiche à l'adresse même de Serena (redirection interne : même URL, même port, aucune nouvelle adresse), sous une barre « Retour à Serena » fournie par Serena : n'en ajoute pas. Recharger garde la page ; « Retour à Serena » la quitte. Ne lance pas de serveur sur un autre port et n'affiche pas d'URL pour la montrer.

[page]

La page doit tenir en un seul fichier (CSS, JS et images intégrés) : les liens relatifs ne marchent pas.
Elle est isolée : elle ne peut lire ni la page de Serena, ni son code d'accès, ni son API. 5 Mo au maximum.

Boutons d'une page : la page rendue par une compétence peut lancer les compétences de son projet et échanger des données et des fichiers avec elles. Définis serena() comme ci-dessous.

[boutons]

Côté script (donnees et repondre_page font partie des fonctions de base, section 2) :

[script_page]

Messages envoyés par la page :
- {serena: "lancer", script, donnees, fichiers} : lance la compétence ; donnees (1 Mo au maximum) et fichiers (50 Mo au maximum chacun) sont facultatifs. Ignoré tant qu'une exécution est en cours. Avec des fichiers, donnees doit être un objet : leurs chemins arrivent dans donnees()["fichiers"].
- {serena: "fichier", nom} : demande un fichier rendu par la dernière exécution ; réponse {serena: "fichier", nom, blob}, blob null s'il n'est pas disponible.
- {serena: "repondre", valeur} : répond à la question posée par input().
- {serena: "arreter"} : arrête l'exécution. Une saisie en attente peut alors lever EOFError.

Message reçu pendant l'exécution : {serena: "etat", script, etat, journal, demande, fichiers, resultat}. etat : cours, reussi, echec, arrete ou refuse. demande : la question en attente, ou null. fichiers : les noms rendus. resultat : la valeur de repondre_page.
Les fichiers rendus restent aussi affichés sous la page. Un téléchargement part d'un lien que la personne touche.""",
    'api_sommaire': 'Sommaire',
    'api_pour': r"""Copier pour l'IA, selon ce que je veux construire :""",
    'api_but_script': r"""Script""",
    'api_but_mobile': r"""Application mobile""",
    'api_but_pont': r"""Module Serena (pont)""",
    'api_but_plugin': r"""Plugin""",
    'api_but_extension': r"""Extension Serena""",
    'api_but_gtk': r"""Projet GTK""",
    'api_but_gnome': r"""Extension GNOME""",
    'api_but_hub': r"""Publication Hub""",
    'api_intro': r"""Tu travailles avec moi sur Serena, un environnement de développement sous Linux. Serena sert à créer et piloter des projets de natures différentes : projets Django, applications mobiles, extensions Serena, plugins, interfaces GTK, extensions GNOME, projets simples.
L'interface de Serena est en GTK 4, mais cela ne dit rien de la technologie de mon projet. Détermine d'abord le type du projet ; s'il n'est pas clair, demande-le. N'applique jamais les règles d'un type à un autre.
Voici le contrat à respecter.
- N'invente ni route, ni méthode, ni fichier : si une information manque, demande-la.
- Code court et intelligent ; réutilise ce qui existe.
- Interfaces : du texte, pas d'icônes ni d'emojis. Textes traduits (i18n, français et anglais).
Ma demande est à la suite de ce contrat.""",
    'api_t17': r"""Rendre le résultat (ZIP)""",
    'api_p17': r"""Rends un ZIP qui ne contient que le dossier du projet.
Je l'envoie depuis la page du serveur de fichiers : « Envoyer », puis « Ce zip est une mise à jour de projet » (projet existant) ou « Installer ce zip comme nouveau projet ».
Mise à jour : seuls les fichiers nouveaux ou modifiés sont écrits ; un fichier absent du ZIP est conservé. Pour supprimer, mets à la racine du projet le fichier .gyboard_delete.txt : un chemin relatif par ligne (# pour un commentaire).
Ne mets pas dans le ZIP : __pycache__, .git, venv, .venv, node_modules, .idea, .vscode.
Un fichier .py avec une erreur de syntaxe fait refuser la mise à jour : vérifie chaque fichier avant de rendre.
Rends des fichiers entiers, jamais des extraits ni « le reste est inchangé ».""",
    'api_t18': r"""Paramètres d'un script (formulaire automatique)""",
    'api_p18': r"""Serena lit le script sans l'exécuter et affiche un formulaire avant de le lancer.
- Préfère argparse, avec help= sur chaque argument (affiché dans le formulaire).
- choices= donne une liste ; action="store_true" une case ; nargs ou action="append" plusieurs valeurs ; required=True un champ obligatoire ; add_subparsers un choix de commande.
- Un nom contenant password, passwd, mot_de_passe, mdp, secret ou token est saisi masqué.
- Écris noms, choix et valeurs par défaut en valeurs littérales : une valeur calculée n'est pas lue.
- Sans argparse, les sys.argv[1], sys.argv[2]... deviennent des champs.""",
    'api_t19': r"""Extensions GNOME Shell""",
    'api_p19': r"""Cible : GNOME Shell 45 à 49, JavaScript en modules ES.
<uuid>/metadata.json : {"uuid": "nom@domaine", "name", "description", "shell-version": ["45", "46", "47", "48", "49"]} ; l'uuid est le nom du dossier.
<uuid>/extension.js : export default class ... extends Extension, avec enable() et disable().
Imports : import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
disable() retire tout ce que enable() a créé (widgets, signaux, minuteries). Aucune création dans le constructeur.
Les préférences vont dans prefs.js (GTK 4 et Adw) ; jamais de Gtk dans extension.js.""",
    'api_t20': r"""Demander un appareil (micro, caméra, localisation...)""",
    'api_p20': r"""Un script (compétence ou cellule de notebook) peut demander un appareil à la personne qui utilise la page. demander_appareil et flux_appareil font partie des fonctions de base (section 2).

[appareil]

demander_appareil(appareil, titre, **options) rend le chemin du fichier reçu ou un dict ; None si la personne ferme le panneau ; RuntimeError si l'appareil est refusé ou indisponible.
flux_appareil(appareil, titre, **options) est un générateur en direct, jusqu'à « Arrêter ». Le fichier d'un morceau est effacé au passage au suivant : copie-le pour le garder. Sortir de la boucle avant la fin ne ferme le panneau qu'à la fin du script.

Appareils, résultat et options (en plus de texte, affiché avant « Autoriser ») :
- micro : WAV 16 kHz mono ; format="original" garde le format du navigateur. En direct : secondes (3).
- camera : photo JPEG ou vidéo ; mode="photo" ou "video" ; son=True ; face="user" ou "environment". En direct : images JPEG ; intervalle (0.5), qualite (0.85).
- ecran : comme camera.
- localisation : dict latitude, longitude, precision, altitude, vitesse, cap, horodatage ; precision=False. En direct : oui.
- orientation : dict alpha, beta, gamma. En direct : oui.
- notification : texte affiche la notification ; dict accord.
- presse_papiers : dict texte.
- contacts : dict contacts ; champs, multiple.
- fichier : chemin ; accept, capture.
- infos : navigateur, langue, en_ligne, tactile, ecran, fuseau, batterie.

À savoir :
- Micro, caméra, écran, localisation, notification, presse-papiers, orientation et contacts exigent HTTPS ou localhost.
- La personne clique toujours sur « Autoriser » : un script ne peut pas l'imposer.
- Un navigateur n'offre pas tout : contacts et écran manquent sur beaucoup d'appareils.
- Fichier reçu : 50 Mo au maximum.
- OpenCV ne voit pas la caméra du navigateur : lis les images reçues avec cv2.imread.
- Entre deux morceaux audio en direct, une courte coupure est possible.""",
    'api_t21': r"""Identifier le type de projet (avant de coder)""",
    'api_p21': r"""Serena devine le type d'après les fichiers à la racine. Le premier cas vrai l'emporte :
1. plugin.json -> plugin (section 12)
2. extension.json ou extension.py -> extension Serena (section 13)
3. mobile.json -> application mobile (section 14)
4. manage.py -> projet Django
5. .gscode_gtk.json -> interface GTK de projet (section 11)
6. sinon -> projet simple

Le champ "type" de deploy/hub.json, s'il est valide, remplace le type affiché (Hub et page web). Il peut valoir aussi serena, api ou blackops.

Conséquences de l'ordre :
- Un projet Django qui contient mobile.json est affiché comme application mobile.
- Un projet Django qui contient aussi .gscode_gtk.json reste un projet Django ; son interface GTK est un complément, pas son interface web.
- Une extension GNOME Shell (metadata.json, extension.js) n'est pas une extension Serena. Elle n'est pas dans cette détection.

Si la demande ne nomme pas le type et que les fichiers ne sont pas fournis, pose la question avant d'écrire du code.""",
    'api_t22': r"""Où s'exécute le code, et quelle interface""",
    'api_p22': r"""Trois lieux à ne pas confondre :
- L'ordinateur de Serena : les scripts Python, les serveurs, les bases de données.
- Le processus GTK de Serena : plugins, extensions, interfaces GTK de projet, et les appels faits par import serena.
- Le navigateur (téléphone ou autre ordinateur) : la page web de Serena, les pages renvoyées par envoyer_page, les pages d'un site Django.

Interface à produire selon le type :
- Projet Django : HTML, CSS, JavaScript, gabarits Django. Pas de GTK.
- Application mobile : boutons et formulaires de la page web, et pages HTML renvoyées. Pas de GTK.
- Plugin : une fenêtre Gtk.Window.
- Extension Serena : des ajouts à l'interface GTK existante, par l'objet api.
- Interface GTK de projet : une sous-classe de Gtk.Window.
- Extension GNOME Shell : JavaScript (GJS). Pas de Python, pas de Gtk dans extension.js.
- Script ou projet simple : texte avec print(), sauf demande d'une interface.

L'interface web et le Control Panel GTK pilotent les mêmes services sur la même machine, avec des écrans différents. Un bouton cliqué sur le téléphone n'affiche rien sur le téléphone s'il ouvre un dialogue GTK : le dialogue apparaît sur l'ordinateur de Serena.""",
    'api_t23': r"""Projets Django""",
    'api_p23': r"""Reconnu à manage.py. C'est une application web : son interface est faite de gabarits et de fichiers statiques.

Un projet créé par Serena part de django-admin startproject, puis reçoit, s'ils manquent : .gitignore, .env.example, requirements.txt, templates/base.html, static/css/app.css, static/js/app.js, media/, logs/. Un projet existant peut être organisé autrement : lis-le avant de modifier.

Environnement Python : le venv du projet (dossier « venv » par défaut) voit aussi les paquets du système. S'il est complet, Serena l'utilise pour les commandes Django, gunicorn et uvicorn ; sinon son propre interpréteur.

Depuis un script :
- Serveurs : actions _start_devserver, _start_gunicorn, _start_uvicorn, _stop_all_services (section 4).
- Migrations et tests, quand le résultat compte : lance manage.py avec sys.executable (section 5).
- Services nécessaires (PostgreSQL, Redis) : démarre-les et vérifie leur état avant de migrer.

À ne pas faire : créer une fenêtre GTK pour une fonction du site, ni supposer des applications, modèles ou réglages que tu n'as pas lus.""",
    'api_t24': r"""Application mobile : ce qui change""",
    'api_p24': r"""Il n'y a pas d'application native à compiler : ni APK, ni Kotlin, ni Swift. L'application est un dossier de scripts Python présentés sur la page web de Serena.

Structure :
- mobile.json : nom, description, version.
- skill/skill.json : liste des scripts exposés. Un script absent de la liste n'a pas de bouton.
- actions/<nom>.py : un bouton.
- skill/actions/<nom>.txt et .png : fiche et logo facultatifs.
- pages/*.html : pages autonomes (section 15).
- i18n/fr.json et en.json : textes.

Règles :
- Le code s'exécute sur l'ordinateur de Serena, pas sur le téléphone. Un fichier ou un capteur du téléphone passe par la page (section 15) ou par demander_appareil.
- Saisies par input() ou getpass.getpass() ; ne lis pas sys.stdin directement.
- Résultat : print(), envoyer_au_canal() ou envoyer_page().
- Jamais de Gtk, ni de fenêtre, ni de serveur sur un autre port.
- Pense à un petit écran tactile.""",
    'api_t25': r"""Erreurs fréquentes à éviter""",
    'api_p25': r"""- « Serena est en GTK, donc mon projet aussi » : faux. Regarde le type du projet.
- Répondre à une demande d'application mobile par une fenêtre GTK ou un projet Android : faux, voir la section 14.
- Ajouter un bouton dans l'interface de Serena par un plugin : un plugin ouvre sa propre fenêtre ; pour modifier l'interface existante, il faut une extension.
- Confondre extension Serena (Python, activate(api)) et extension GNOME Shell (JavaScript, enable/disable).
- Importer serena dans le code d'un site Django : le pont sert aux scripts lancés par Serena ou reliés à elle (section 8), pas au site en production.
- Croire qu'une action du Control Panel acceptée a réussi : vérifie l'effet (section 5).
- Installer une extension comme un plugin : elle va dans <plugins>/extensions/<id>/.
- Réécrire un projet entier pour un petit changement : modifie seulement les fichiers concernés, rendus entiers.""",
    'api_but_django': r"""Projet Django""",
}


def sections(textes: dict) -> list[tuple[str, str]]:
    """(titre, texte) de chaque section dans la langue de `textes`, blocs de code insérés à leur marque [nom]."""
    code = {**CODE, "canal": CODE["canal"].replace("Hors du projet : ", textes["api_hors"]).replace("Aucun projet ouvert dans Serena", textes["api_aucun"])}
    return [(textes[f"api_t{i}"], re.sub(r"^\[(\w+)\]$", lambda m: code[m[1]], textes[f"api_p{i}"], flags=re.M))
            for i in range(1, 26)]
