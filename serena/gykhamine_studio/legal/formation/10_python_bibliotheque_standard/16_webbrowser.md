```text
========================================================================================
  BIBLE WEBBROWSER — RÉFÉRENCE EXHAUSTIVE DU MODULE
  LÉGENDE : [wb] = webbrowser | [ctrl] = controller | [reg] = registration
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wb]  Ouvrir une URL  —  webbrowser.open()                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Ouvrir une URL dans le navigateur par défaut du système.
  POURQUOI     : Lancer des pages web, de la documentation, des fichiers HTML locaux.
  CONTEXTE     : Scripts d'automatisation, ouverture de rapports, liens d'aide.

  ── FONCTIONS PRINCIPALES ────────────────────────────────────────────────────────
    import webbrowser

    webbrowser.open("https://example.com")               Ouvre dans le navigateur par défaut
    webbrowser.open("https://example.com",
        new=0)                                           new=0 : même onglet si possible
    webbrowser.open("https://example.com",
        new=1)                                           new=1 : nouvelle fenêtre si possible
    webbrowser.open("https://example.com",
        new=2)                                           new=2 : nouvel onglet si possible
    webbrowser.open("https://example.com",
        autoraise=True)                                  Met la fenêtre au premier plan (défaut)
    webbrowser.open("https://example.com",
        autoraise=False)                                 N'amène pas au premier plan

    webbrowser.open_new("https://example.com")           Alias de open(url, new=1)
    webbrowser.open_new_tab("https://example.com")       Alias de open(url, new=2)

  ── VALEURS DU PARAMÈTRE new ─────────────────────────────────────────────────────
    new=0    SAME_WINDOW    Même fenêtre / onglet si possible, sinon nouvelle fenêtre
    new=1    NEW_WINDOW     Nouvelle fenêtre si possible
    new=2    NEW_TAB        Nouvel onglet si possible

  ── TYPES D'URL SUPPORTÉES ───────────────────────────────────────────────────────
    webbrowser.open("https://example.com")               HTTPS
    webbrowser.open("http://example.com")                HTTP
    webbrowser.open("file:///chemin/vers/page.html")     Fichier HTML local
    webbrowser.open("file:///C:/rapport/index.html")     Windows
    webbrowser.open("ftp://ftp.example.com")             FTP
    webbrowser.open("mailto:user@example.com")           Client mail
    webbrowser.open("mailto:user@example.com"
        "?subject=Bonjour&body=Message")                 Mail avec sujet et corps

  ── RETOUR DE open() ─────────────────────────────────────────────────────────────
    # open() retourne True si un navigateur a été trouvé, False sinon
    ok = webbrowser.open("https://example.com")
    if not ok:
        print("Aucun navigateur disponible")

  EXEMPLES     :
    import webbrowser, os

    # Ouvrir la doc Python
    webbrowser.open("https://docs.python.org/3/")

    # Ouvrir un rapport HTML local
    chemin = os.path.abspath("rapport.html")
    webbrowser.open(f"file://{chemin}")

    # Ouvrir dans un nouvel onglet
    webbrowser.open_new_tab("https://github.com")

    # Ouvrir une recherche Google
    import urllib.parse
    terme = "python webbrowser module"
    url = f"https://www.google.com/search?q={urllib.parse.quote(terme)}"
    webbrowser.open(url)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ctrl]  Contrôleurs  —  get() / navigateurs spécifiques                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Obtenir un contrôleur pour un navigateur spécifique.
  POURQUOI     : Forcer l'utilisation de Chrome, Firefox ou un autre navigateur.
  CONTEXTE     : Tests cross-browser, environnements avec plusieurs navigateurs.

  ── OBTENIR UN CONTRÔLEUR ────────────────────────────────────────────────────────
    webbrowser.get()                             Contrôleur du navigateur par défaut
    webbrowser.get("firefox")                    Contrôleur Firefox
    webbrowser.get("chrome")                     Contrôleur Chrome
    webbrowser.get("chromium")                   Contrôleur Chromium
    webbrowser.get("safari")                     Contrôleur Safari (macOS)
    webbrowser.get("opera")                      Contrôleur Opera
    webbrowser.get("windows-default")            Navigateur par défaut Windows
    webbrowser.get("macosx")                     Navigateur par défaut macOS
    webbrowser.get("/usr/bin/firefox %s")        Chemin explicite vers l'exécutable

  ── MÉTHODES DU CONTRÔLEUR ───────────────────────────────────────────────────────
    ctrl = webbrowser.get("firefox")
    ctrl.open("https://example.com")             Ouvre dans ce navigateur
    ctrl.open("https://example.com", new=2)      Nouvel onglet dans ce navigateur
    ctrl.open_new("https://example.com")         Nouvelle fenêtre
    ctrl.open_new_tab("https://example.com")     Nouvel onglet
    ctrl.name                                    Nom du navigateur
    ctrl.basename                                Nom de l'exécutable

  ── NOMS DE NAVIGATEURS RECONNUS ─────────────────────────────────────────────────
    "mozilla"           "firefox"           "netscape"
    "galeon"            "epiphany"          "skipstone"
    "kfmclient"         "konqueror"         "kfm"
    "mosaic"            "opera"             "grail"
    "links"             "elinks"            "lynx"
    "w3m"               "windows-default"   "macosx"
    "safari"            "google-chrome"     "chrome"
    "chromium"          "chromium-browser"

  EXEMPLES     :
    # Ouvrir avec Firefox spécifiquement
    try:
        firefox = webbrowser.get("firefox")
        firefox.open("https://example.com")
    except webbrowser.Error:
        print("Firefox non trouvé, utilisation du navigateur par défaut")
        webbrowser.open("https://example.com")

    # Ouvrir plusieurs URLs dans le même navigateur
    ctrl = webbrowser.get()
    urls = ["https://site1.com", "https://site2.com", "https://site3.com"]
    ctrl.open(urls[0], new=1)           # Nouvelle fenêtre
    for url in urls[1:]:
        ctrl.open(url, new=2)           # Onglets suivants


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [reg]  Enregistrer un navigateur  —  register()                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Enregistrer un navigateur personnalisé ou non standard.
  POURQUOI     : Ajouter un navigateur absent de la liste par défaut, prioriser.
  CONTEXTE     : Navigateurs portables, environnements custom, CI/CD.

  ── ENREGISTREMENT ───────────────────────────────────────────────────────────────
    webbrowser.register(
        name,                                    Nom d'enregistrement (clé de get())
        klass,                                   Classe de contrôleur (ou None)
        instance=None,                           Instance de contrôleur (ou None)
        preferred=False)                         True = priorité sur le navigateur par défaut

  ── CLASSES DE CONTRÔLEURS ───────────────────────────────────────────────────────
    webbrowser.BackgroundBrowser(name)           Navigateur en arrière-plan (Unix)
    webbrowser.GenericBrowser(name)              Navigateur générique
    webbrowser.Mozilla(name)                     Navigateur type Mozilla
    webbrowser.Galeon(name)                      Galeon
    webbrowser.Opera()                           Opera
    webbrowser.Elinks(name)                      Elinks (texte)
    webbrowser.Konqueror()                       Konqueror (KDE)
    webbrowser.MacOSX(name)                      macOS open command
    webbrowser.MacOSXOSAScript(name)             macOS AppleScript

  EXEMPLES     :
    # Enregistrer Chrome avec son chemin absolu
    chrome_path = "/usr/bin/google-chrome"
    webbrowser.register(
        "mon-chrome",
        None,
        webbrowser.BackgroundBrowser(chrome_path),
        preferred=True)
    webbrowser.get("mon-chrome").open("https://example.com")

    # Windows — Chrome
    import os
    chrome_win = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    webbrowser.register(
        "chrome-win",
        None,
        webbrowser.BackgroundBrowser(chrome_win))
    webbrowser.get("chrome-win").open("https://example.com")

    # Enregistrer comme navigateur préféré (remplace le défaut)
    webbrowser.register(
        "mon-nav",
        None,
        webbrowser.BackgroundBrowser("/opt/mon_navigateur"),
        preferred=True)
    webbrowser.open("https://example.com")   # Utilisera "mon-nav"


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wb]  Ouvrir des fichiers locaux  —  file:// et chemins absolus                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Ouvrir des fichiers HTML, PDF ou autres locaux dans le navigateur.
  POURQUOI     : Afficher des rapports générés, de la documentation locale.

  FONCTIONS PRINCIPALES :
    import webbrowser, os, pathlib

    # Chemin absolu → URL file://
    chemin = os.path.abspath("rapport.html")
    webbrowser.open(f"file://{chemin}")

    # Avec pathlib (plus propre)
    chemin = pathlib.Path("rapport.html").resolve()
    webbrowser.open(chemin.as_uri())             # → file:///chemin/absolu/rapport.html

    # Windows (avec backslashes → convertir)
    chemin = pathlib.Path(r"C:\rapports\index.html").resolve()
    webbrowser.open(chemin.as_uri())

  EXEMPLES     :
    import webbrowser, pathlib, tempfile

    # Générer un rapport HTML et l'ouvrir
    html = """<!DOCTYPE html>
    <html><body>
    <h1>Rapport</h1>
    <p>Résultats : <strong>42</strong></p>
    </body></html>"""

    with tempfile.NamedTemporaryFile(
            mode="w", suffix=".html",
            delete=False, encoding="utf-8") as f:
        f.write(html)
        chemin = f.name

    webbrowser.open(pathlib.Path(chemin).as_uri())


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wb]  Construction d'URLs  —  urllib.parse                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Construire des URLs correctement encodées à ouvrir dans le navigateur.
  POURQUOI     : Éviter les erreurs avec les espaces et caractères spéciaux.
  CONTEXTE     : Recherches, formulaires pré-remplis, liens avec paramètres.

  FONCTIONS PRINCIPALES :
    from urllib.parse import urlencode, quote, quote_plus

    # Encoder un terme de recherche
    terme = "python webbrowser tutoriel"
    webbrowser.open(
        f"https://www.google.com/search?q={quote_plus(terme)}")

    # Encoder des paramètres multiples
    params = {"q": "python", "hl": "fr", "num": "20"}
    webbrowser.open(
        f"https://www.google.com/search?{urlencode(params)}")

    # Recherches sur différents moteurs
    webbrowser.open(
        f"https://duckduckgo.com/?q={quote_plus(terme)}")
    webbrowser.open(
        f"https://github.com/search?q={quote_plus(terme)}&type=repositories")
    webbrowser.open(
        f"https://stackoverflow.com/search?q={quote_plus(terme)}")
    webbrowser.open(
        f"https://pypi.org/search/?q={quote_plus(terme)}")
    webbrowser.open(
        f"https://docs.python.org/3/search.html?q={quote_plus(terme)}")

  EXEMPLES     :
    import webbrowser
    from urllib.parse import urlencode

    def rechercher(terme, moteur="google"):
        moteurs = {
            "google":    f"https://www.google.com/search?q={terme}",
            "duckduckgo":f"https://duckduckgo.com/?q={terme}",
            "bing":      f"https://www.bing.com/search?q={terme}",
            "github":    f"https://github.com/search?q={terme}",
            "pypi":      f"https://pypi.org/search/?q={terme}",
        }
        from urllib.parse import quote_plus
        url = moteurs.get(moteur, moteurs["google"])
        webbrowser.open(url.replace(terme, quote_plus(terme)))

    rechercher("asyncio tutorial", "google")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wb]  Recettes avancées  —  patterns courants                                    │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── OUVRIR LA DOCUMENTATION D'UN MODULE ─────────────────────────────────────────
    import webbrowser

    def ouvrir_doc(module):
        webbrowser.open(
            f"https://docs.python.org/3/library/{module}.html")

    ouvrir_doc("os")
    ouvrir_doc("pathlib")
    ouvrir_doc("asyncio")

  ── OUVRIR PLUSIEURS URLS EN RAFALE ──────────────────────────────────────────────
    import webbrowser, time

    urls = [
        "https://site1.com",
        "https://site2.com",
        "https://site3.com",
    ]
    for i, url in enumerate(urls):
        webbrowser.open(url, new=2 if i > 0 else 1)
        time.sleep(0.5)                          # Petite pause entre les ouvertures

  ── OUVRIR UN RAPPORT PANDAS EN HTML ────────────────────────────────────────────
    import webbrowser, pathlib, tempfile
    import pandas as pd

    df = pd.DataFrame({"A": [1,2,3], "B": [4,5,6]})
    html = df.to_html()

    with tempfile.NamedTemporaryFile(
            "w", suffix=".html", delete=False) as f:
        f.write(f"<html><body>{html}</body></html>")
        webbrowser.open(pathlib.Path(f.name).as_uri())

  ── OUVRIR SELON LA PLATEFORME ───────────────────────────────────────────────────
    import sys, webbrowser

    def ouvrir_url(url):
        if sys.platform == "win32":
            webbrowser.get("windows-default").open(url)
        elif sys.platform == "darwin":
            webbrowser.get("safari").open(url)
        else:
            webbrowser.open(url)   # Linux : utilise le défaut

  ── VÉRIFIER QU'UN NAVIGATEUR EST DISPONIBLE ─────────────────────────────────────
    import webbrowser

    def navigateur_disponible(nom):
        try:
            webbrowser.get(nom)
            return True
        except webbrowser.Error:
            return False

    for nav in ["firefox", "chrome", "chromium", "safari"]:
        print(f"{nav}: {'✅' if navigateur_disponible(nav) else '❌'}")

  ── OUVRIR DEPUIS UN SCRIPT CLI ──────────────────────────────────────────────────
    # Lancement en ligne de commande :
    # python -m webbrowser "https://example.com"
    # python -m webbrowser -t "https://example.com"    (nouvel onglet)
    # python -m webbrowser -n "https://example.com"    (nouvelle fenêtre)

    import subprocess, sys
    subprocess.run([sys.executable, "-m", "webbrowser",
                    "-t", "https://example.com"])


========================================================================================
  RÉCAPITULATIF WEBBROWSER
========================================================================================

  TÂCHE                              FONCTION
  ─────────────────────────────────────────────────────────────────────────────────
  Ouvrir une URL (défaut)            webbrowser.open("https://...")
  Ouvrir dans un nouvel onglet       webbrowser.open_new_tab("https://...")
  Ouvrir dans une nouvelle fenêtre   webbrowser.open_new("https://...")
  Contrôler le comportement          webbrowser.open(url, new=0/1/2)
  Navigateur spécifique              webbrowser.get("firefox").open(url)
  Enregistrer un navigateur          webbrowser.register("nom", None, instance)
  Fichier local                      webbrowser.open(pathlib.Path(f).as_uri())
  URL avec paramètres                urllib.parse.urlencode(params)
  Vérifier disponibilité             try: webbrowser.get(nom) except webbrowser.Error
  CLI                                python -m webbrowser -t "https://..."

  ── PARAMÈTRE new ────────────────────────────────────────────────────────────────
  new=0    Même fenêtre/onglet    webbrowser.open(url)           ← comportement par défaut
  new=1    Nouvelle fenêtre       webbrowser.open_new(url)
  new=2    Nouvel onglet          webbrowser.open_new_tab(url)

  ── NOTES IMPORTANTES ────────────────────────────────────────────────────────────
  - webbrowser est un module de la stdlib Python (aucune installation requise)
  - Le comportement réel dépend du navigateur et du système d'exploitation
  - new=1 et new=2 sont des suggestions : le navigateur peut les ignorer
  - autoraise=False ne fonctionne pas sur tous les systèmes
  - Sur les serveurs sans interface graphique (headless), open() retourne False
  - Pour les fichiers locaux, toujours utiliser pathlib.Path.as_uri() ou os.path.abspath()

========================================================================================
```
