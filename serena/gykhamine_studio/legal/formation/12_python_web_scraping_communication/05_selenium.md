```text
========================================================================================
  BIBLE SELENIUM — RÉFÉRENCE EXHAUSTIVE DU MODULE PYTHON
  LÉGENDE : [wd] = WebDriver | [el] = WebElement | [by] = By / locators
             [wait] = attentes | [act] = Actions | [js] = JavaScript
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Installation et imports                                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Dépendances et imports nécessaires pour utiliser Selenium en Python
  POURQUOI     : Selenium 4 a introduit des changements majeurs (WebDriver Manager intégré).
  CONTEXTE     : Setup initial de tout projet d'automatisation web ou de scraping.

  INSTALLATION :
    pip install selenium                         Package principal Selenium
    pip install webdriver-manager               Gestion automatique des drivers

  IMPORTS PRINCIPAUX :
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.firefox.options import Options as FirefoxOptions
    from selenium.webdriver.chrome.service import Service as ChromeService
    from selenium.webdriver.firefox.service import Service as FirefoxService
    from selenium.common.exceptions import (
        NoSuchElementException, TimeoutException,
        StaleElementReferenceException, ElementNotInteractableException,
        ElementClickInterceptedException, WebDriverException
    )


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Initialisation du WebDriver  —  webdriver.Chrome / Firefox / Edge / Safari │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Crée et configure une instance de navigateur contrôlé
  POURQUOI     : Point d'entrée de tout script Selenium.
  CONTEXTE     : Tests automatisés, scraping, automatisation de formulaires.

  ── CHROME ────────────────────────────────────────────────────────────────────────
    webdriver.Chrome()                           Chrome avec driver dans PATH
    webdriver.Chrome(options=options)            Chrome avec options personnalisées
    webdriver.Chrome(service=ChromeService("/chemin/chromedriver"))  Driver explicite

  ── FIREFOX ───────────────────────────────────────────────────────────────────────
    webdriver.Firefox()                          Firefox avec driver dans PATH
    webdriver.Firefox(options=options)           Firefox avec options
    webdriver.Firefox(service=FirefoxService("/chemin/geckodriver"))

  ── EDGE ──────────────────────────────────────────────────────────────────────────
    webdriver.Edge()                             Microsoft Edge
    webdriver.Edge(options=options)

  ── SAFARI ────────────────────────────────────────────────────────────────────────
    webdriver.Safari()                           Safari (macOS uniquement)

  ── REMOTE (Grid / Cloud) ─────────────────────────────────────────────────────────
    webdriver.Remote(                            Connexion à un Grid distant
        command_executor="http://localhost:4444",
        options=options
    )

  ── OPTIONS CHROME ────────────────────────────────────────────────────────────────
    options = ChromeOptions()
    options.add_argument("--headless")           Mode sans interface graphique
    options.add_argument("--headless=new")       Headless nouvelle génération (Chrome 112+)
    options.add_argument("--no-sandbox")         Désactive le sandbox (Docker/CI)
    options.add_argument("--disable-dev-shm-usage")  Évite les erreurs mémoire partagée
    options.add_argument("--disable-gpu")        Désactive GPU (headless)
    options.add_argument("--window-size=1920,1080")  Résolution fixe
    options.add_argument("--start-maximized")    Démarrer en plein écran
    options.add_argument("--incognito")          Mode navigation privée
    options.add_argument("--disable-notifications")  Désactive les notifications
    options.add_argument("--disable-popup-blocking")  Désactive le bloqueur de popups
    options.add_argument("--disable-extensions") Désactive les extensions
    options.add_argument("--disable-infobars")   Désactive la barre d'info Chrome
    options.add_argument(f"--proxy-server=http://proxy:port")  Utilise un proxy
    options.add_argument("--user-agent=Mozilla/5.0 ...")       Spécifie un User-Agent
    options.add_argument(f"--user-data-dir=/chemin/profil")    Profil Chrome existant
    options.add_experimental_option("detach", True)    Garde le navigateur ouvert
    options.add_experimental_option("excludeSwitches", ["enable-automation"])  Masque l'automation
    options.add_experimental_option("useAutomationExtension", False)
    options.add_experimental_option("prefs", {          Préférences avancées
        "download.default_directory": "/tmp/downloads",
        "download.prompt_for_download": False,
        "profile.default_content_setting_values.notifications": 2
    })
    options.binary_location = "/chemin/chrome"   Chemin vers l'exécutable Chrome

  ── OPTIONS FIREFOX ───────────────────────────────────────────────────────────────
    options = FirefoxOptions()
    options.add_argument("--headless")           Mode headless
    options.add_argument("--width=1920")         Largeur fenêtre
    options.add_argument("--height=1080")        Hauteur fenêtre
    options.set_preference("dom.webnotifications.enabled", False)  Désactive notifications
    options.set_preference("browser.download.dir", "/tmp")         Dossier téléchargement

  EXEMPLES :
    # Chrome headless sans détection d'automatisation
    options = ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    driver = webdriver.Chrome(options=options)

    # Utilisation recommandée avec context manager
    with webdriver.Chrome(options=options) as driver:
        driver.get("https://exemple.com")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Navigation  —  get, back, forward, refresh                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôle la navigation dans le navigateur
  POURQUOI     : Parcourir des pages, simuler les boutons back/forward du navigateur.
  CONTEXTE     : Tests de flux de navigation, scraping multi-pages.

  FONCTIONS PRINCIPALES :
    driver.get("https://exemple.com")            Navigue vers une URL
    driver.back()                                Retourne à la page précédente
    driver.forward()                             Va à la page suivante
    driver.refresh()                             Recharge la page courante
    driver.current_url                           URL actuelle (str)
    driver.title                                 Titre de la page (str)
    driver.page_source                           Source HTML complète de la page (str)
    driver.close()                               Ferme l'onglet courant
    driver.quit()                                Ferme le navigateur entier + driver

  ── FENÊTRES ET ONGLETS ────────────────────────────────────────────────────────────
    driver.current_window_handle                 Handle de la fenêtre/onglet courant
    driver.window_handles                        Liste de tous les handles ouverts
    driver.switch_to.window(handle)              Bascule vers un onglet/fenêtre
    driver.switch_to.new_window("tab")           Ouvre un nouvel onglet
    driver.switch_to.new_window("window")        Ouvre une nouvelle fenêtre

  ── TAILLE ET POSITION ────────────────────────────────────────────────────────────
    driver.maximize_window()                     Maximise la fenêtre
    driver.minimize_window()                     Minimise la fenêtre
    driver.fullscreen_window()                   Passe en plein écran
    driver.set_window_size(1920, 1080)           Définit la taille
    driver.get_window_size()                     Retourne {"width": ..., "height": ...}
    driver.set_window_position(0, 0)             Positionne la fenêtre
    driver.get_window_position()                 Retourne {"x": ..., "y": ...}

  ── TIMEOUTS ──────────────────────────────────────────────────────────────────────
    driver.implicitly_wait(10)                   Attente implicite globale (secondes)
    driver.set_page_load_timeout(30)             Timeout de chargement de page
    driver.set_script_timeout(30)               Timeout d'exécution de script JS

  EXEMPLES :
    driver.get("https://google.com")
    print(driver.title)                          # "Google"

    # Ouvrir un lien dans un nouvel onglet et y basculer
    driver.switch_to.new_window("tab")
    driver.get("https://exemple.com")
    handles = driver.window_handles
    driver.switch_to.window(handles[-1])


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [by]  Localisation d'éléments  —  find_element / find_elements                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Trouve un ou plusieurs éléments dans le DOM
  POURQUOI     : Toute interaction nécessite d'abord de localiser l'élément cible.
  CONTEXTE     : Sélection de boutons, champs, liens, tableaux, listes...

  FONCTIONS PRINCIPALES :
    driver.find_element(By.*, valeur)            Trouve le 1er élément correspondant
    driver.find_elements(By.*, valeur)           Trouve TOUS les éléments (liste)
    element.find_element(By.*, valeur)           Cherche dans le sous-arbre d'un élément
    element.find_elements(By.*, valeur)          Idem, retourne une liste

  ── STRATÉGIES DE LOCALISATION ────────────────────────────────────────────────────
    By.ID                                        Attribut id (le plus rapide)
    By.NAME                                      Attribut name
    By.CLASS_NAME                                Attribut class (une seule classe)
    By.TAG_NAME                                  Balise HTML (input, button, a...)
    By.LINK_TEXT                                 Texte exact d'un lien <a>
    By.PARTIAL_LINK_TEXT                         Texte partiel d'un lien <a>
    By.CSS_SELECTOR                              Sélecteur CSS (puissant et rapide)
    By.XPATH                                     XPath (le plus flexible)

  ── SÉLECTEURS CSS ────────────────────────────────────────────────────────────────
    driver.find_element(By.CSS_SELECTOR, "#id")               Par ID
    driver.find_element(By.CSS_SELECTOR, ".classe")           Par classe
    driver.find_element(By.CSS_SELECTOR, "div.classe")        Balise + classe
    driver.find_element(By.CSS_SELECTOR, "input[type='text']")  Attribut
    driver.find_element(By.CSS_SELECTOR, "input[name='q']")   Attribut name
    driver.find_element(By.CSS_SELECTOR, "div > p")           Enfant direct
    driver.find_element(By.CSS_SELECTOR, "div p")             Descendant
    driver.find_element(By.CSS_SELECTOR, "li:first-child")    Premier enfant
    driver.find_element(By.CSS_SELECTOR, "li:last-child")     Dernier enfant
    driver.find_element(By.CSS_SELECTOR, "li:nth-child(2)")   Nième enfant
    driver.find_element(By.CSS_SELECTOR, "a[href*='exemple']") Attribut contenant
    driver.find_element(By.CSS_SELECTOR, "a[href^='https']")  Attribut commençant par
    driver.find_element(By.CSS_SELECTOR, "a[href$='.pdf']")   Attribut finissant par
    driver.find_element(By.CSS_SELECTOR, "input:not([type='hidden'])")  Négation

  ── XPATH ─────────────────────────────────────────────────────────────────────────
    driver.find_element(By.XPATH, "/html/body/div")           Chemin absolu
    driver.find_element(By.XPATH, "//div")                    N'importe quel div
    driver.find_element(By.XPATH, "//div[@id='mon-id']")      Par attribut id
    driver.find_element(By.XPATH, "//input[@name='q']")       Par attribut name
    driver.find_element(By.XPATH, "//button[@type='submit']") Par type
    driver.find_element(By.XPATH, "//a[text()='Connexion']")  Par texte exact
    driver.find_element(By.XPATH, "//a[contains(text(),'Conn')]")  Texte partiel
    driver.find_element(By.XPATH, "//div[contains(@class,'btn')]")  Classe partielle
    driver.find_element(By.XPATH, "//label[text()='Email']/following-sibling::input")
    driver.find_element(By.XPATH, "//input[@id='user']/ancestor::form")  Ancêtre
    driver.find_element(By.XPATH, "(//tr)[2]")                2ème élément tr
    driver.find_element(By.XPATH, "//div[@data-testid='login']")  Attribut data-*
    driver.find_element(By.XPATH, "//*[local-name()='svg']")  Namespace agnostique
    driver.find_element(By.XPATH, "//input[not(@disabled)]")  Négation
    driver.find_element(By.XPATH, "//div[@class='a' and @id='b']")  ET logique
    driver.find_element(By.XPATH, "//button[@type='submit' or @type='button']")  OU

  EXEMPLES :
    el    = driver.find_element(By.ID, "username")
    tous  = driver.find_elements(By.CSS_SELECTOR, "ul li")
    lien  = driver.find_element(By.XPATH, "//a[contains(text(),'Connexion')]")
    rows  = driver.find_elements(By.XPATH, "//table//tr")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [el]  Interactions avec les éléments  —  click, send_keys, clear, submit         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Interagit avec les éléments du DOM (clic, saisie, soumission...)
  POURQUOI     : Simuler les actions de l'utilisateur.
  CONTEXTE     : Remplissage de formulaires, navigation par clic, tests UI.

  FONCTIONS PRINCIPALES :
    element.click()                              Clique sur l'élément
    element.send_keys("texte")                   Saisit du texte
    element.send_keys(Keys.ENTER)                Envoie une touche spéciale
    element.send_keys(Keys.CONTROL, "a")         Combinaison de touches (Ctrl+A)
    element.clear()                              Efface le contenu d'un champ
    element.submit()                             Soumet le formulaire parent

  ── LECTURE D'ÉTAT ────────────────────────────────────────────────────────────────
    element.text                                 Texte visible de l'élément (str)
    element.get_attribute("value")              Valeur de l'attribut
    element.get_attribute("href")               Lien d'un élément <a>
    element.get_attribute("class")              Classes CSS
    element.get_attribute("innerHTML")          HTML interne
    element.get_attribute("outerHTML")          HTML complet de l'élément
    element.get_attribute("textContent")        Contenu textuel brut
    element.get_dom_attribute("attribut")       Attribut DOM (pas les propriétés)
    element.get_property("checked")             Propriété JS (checked, disabled...)
    element.get_property("value")               Valeur actuelle du champ JS
    element.tag_name                             Nom de la balise (str)
    element.is_displayed()                       Vrai si visible
    element.is_enabled()                         Vrai si activé
    element.is_selected()                        Vrai si coché/sélectionné (checkbox, radio)
    element.rect                                 {"x", "y", "width", "height"}
    element.location                             {"x": ..., "y": ...} position dans page
    element.size                                 {"width": ..., "height": ...}
    element.screenshot_as_png                    Capture en bytes PNG
    element.screenshot("element.png")           Capture sauvegardée en fichier

  ── TOUCHES SPÉCIALES (Keys) ──────────────────────────────────────────────────────
    Keys.ENTER                                   Touche Entrée
    Keys.RETURN                                  Touche Retour (alias)
    Keys.TAB                                     Touche Tabulation
    Keys.SPACE                                   Espace
    Keys.BACKSPACE                               Retour arrière
    Keys.DELETE                                  Supprimer
    Keys.ESCAPE                                  Échap
    Keys.ARROW_UP / DOWN / LEFT / RIGHT          Flèches directionnelles
    Keys.HOME / END                              Début / Fin
    Keys.PAGE_UP / PAGE_DOWN                     Page précédente / suivante
    Keys.F1 ... Keys.F12                         Touches de fonction
    Keys.CONTROL                                 Ctrl
    Keys.SHIFT                                   Shift
    Keys.ALT                                     Alt
    Keys.COMMAND / Keys.META                     Cmd (macOS)

  ── LISTES DÉROULANTES (Select) ───────────────────────────────────────────────────
    from selenium.webdriver.support.ui import Select
    sel = Select(driver.find_element(By.ID, "ma-liste"))
    sel.select_by_visible_text("Option 1")       Sélectionne par texte affiché
    sel.select_by_value("val1")                  Sélectionne par attribut value
    sel.select_by_index(0)                       Sélectionne par index (0 = premier)
    sel.deselect_by_visible_text("Option 1")     Désélectionne (liste multiple)
    sel.deselect_by_value("val1")               Désélectionne par value
    sel.deselect_by_index(0)                    Désélectionne par index
    sel.deselect_all()                           Désélectionne tout
    sel.options                                  Liste de tous les WebElement <option>
    sel.all_selected_options                     Liste des options sélectionnées
    sel.first_selected_option                    Première option sélectionnée

  EXEMPLES :
    driver.find_element(By.ID, "username").send_keys("admin")
    driver.find_element(By.ID, "password").send_keys("secret", Keys.ENTER)
    el = driver.find_element(By.NAME, "recherche")
    el.clear()
    el.send_keys("selenium python")
    el.send_keys(Keys.RETURN)

    sel = Select(driver.find_element(By.ID, "pays"))
    sel.select_by_visible_text("France")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wait]  Attentes  —  implicit_wait / WebDriverWait / expected_conditions          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Synchronise le script avec le chargement dynamique de la page
  POURQUOI     : Les pages modernes sont asynchrones (JS, AJAX). Sans attente → erreurs.
  CONTEXTE     : SPAs, pages avec chargement dynamique, animations, requêtes AJAX.

  ── ATTENTE IMPLICITE ─────────────────────────────────────────────────────────────
    driver.implicitly_wait(10)                   Attend jusqu'à 10s pour chaque find_element
                                                 ⚠ S'applique globalement, non recommandé
                                                 avec les attentes explicites

  ── ATTENTE EXPLICITE ─────────────────────────────────────────────────────────────
    wait = WebDriverWait(driver, timeout=10)     Crée un objet d'attente (10s max)
    wait = WebDriverWait(driver, 10, poll_frequency=0.5)   Sonde toutes les 0.5s
    wait = WebDriverWait(driver, 10,             Ignore certaines exceptions pendant l'attente
        ignored_exceptions=[StaleElementReferenceException])
    wait.until(condition)                        Attend que la condition soit vraie
    wait.until_not(condition)                    Attend que la condition soit fausse

  ── CONDITIONS ATTENDUES (EC) ─────────────────────────────────────────────────────
    EC.presence_of_element_located((By.ID, "id"))         Élément présent dans le DOM
    EC.visibility_of_element_located((By.ID, "id"))       Élément visible
    EC.visibility_of(element)                             WebElement visible
    EC.invisibility_of_element_located((By.ID, "id"))     Élément invisible/absent
    EC.element_to_be_clickable((By.ID, "id"))             Élément cliquable
    EC.element_to_be_selected(element)                    Élément sélectionné
    EC.element_located_to_be_selected((By.ID, "id"))      Idem par locator
    EC.text_to_be_present_in_element((By.ID, "id"), "texte")  Texte dans l'élément
    EC.text_to_be_present_in_element_value((By.ID, "id"), "v") Texte dans value
    EC.title_is("Titre exact")                            Titre exact de la page
    EC.title_contains("Titre")                            Titre contient une chaîne
    EC.url_to_be("https://exemple.com")                   URL exacte
    EC.url_contains("exemple")                            URL contient une chaîne
    EC.url_matches("https://.*\.com")                     URL correspond à un regex
    EC.url_changes("https://ancienne.com")                URL a changé
    EC.presence_of_all_elements_located((By.CLASS_NAME, "c")) Tous les éléments présents
    EC.visibility_of_all_elements_located((By.CLASS_NAME, "c")) Tous visibles
    EC.visibility_of_any_elements_located((By.CLASS_NAME, "c")) Au moins un visible
    EC.frame_to_be_available_and_switch_to_it("frame_id")  Frame disponible + bascule
    EC.alert_is_present()                                 Alerte JS présente
    EC.staleness_of(element)                              Élément devenu obsolète
    EC.new_window_is_opened(current_handles)              Nouvelle fenêtre ouverte
    EC.number_of_windows_to_be(n)                        Nombre de fenêtres exact

  ── CONDITION PERSONNALISÉE ────────────────────────────────────────────────────────
    wait.until(lambda d: d.find_element(By.ID, "el").text != "")   Lambda custom
    wait.until(lambda d: len(d.find_elements(By.CLASS_NAME, "item")) > 5)

  EXEMPLES :
    wait = WebDriverWait(driver, 10)

    # Attendre qu'un bouton soit cliquable puis cliquer
    btn = wait.until(EC.element_to_be_clickable((By.ID, "submit")))
    btn.click()

    # Attendre la disparition d'un spinner de chargement
    wait.until(EC.invisibility_of_element_located((By.ID, "spinner")))

    # Attendre une URL après soumission de formulaire
    wait.until(EC.url_contains("/dashboard"))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [act]  Actions avancées  —  ActionChains                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Simule des interactions complexes de la souris et du clavier
  POURQUOI     : Certaines interactions nécessitent du mouvement de souris ou du multi-touch.
  CONTEXTE     : Drag & drop, hover, menus déroulants CSS, glisser-déposer, sélection.

  FONCTIONS PRINCIPALES :
    from selenium.webdriver.common.action_chains import ActionChains
    actions = ActionChains(driver)               Crée un objet ActionChains

  ── SOURIS ────────────────────────────────────────────────────────────────────────
    actions.click(element)                       Clic gauche sur l'élément
    actions.click()                              Clic à la position courante
    actions.double_click(element)                Double-clic
    actions.context_click(element)               Clic droit (menu contextuel)
    actions.click_and_hold(element)              Maintient le clic enfoncé
    actions.release(element)                     Relâche le bouton de souris
    actions.move_to_element(element)             Déplace la souris sur l'élément (hover)
    actions.move_to_element_with_offset(el, x, y)  Déplace avec offset
    actions.move_by_offset(x, y)                 Déplace de x,y pixels depuis position actuelle
    actions.drag_and_drop(source, target)        Glisse source et dépose sur target
    actions.drag_and_drop_by_offset(source, x, y)  Glisse et dépose par offset
    actions.scroll_to_element(element)           Fait défiler jusqu'à l'élément
    actions.scroll_by_amount(delta_x, delta_y)   Fait défiler de N pixels
    actions.scroll_from_origin(origin, 0, 200)   Défilement depuis un point d'origine

  ── CLAVIER ───────────────────────────────────────────────────────────────────────
    actions.send_keys("texte")                   Tape du texte
    actions.send_keys_to_element(el, "texte")    Tape dans un élément spécifique
    actions.key_down(Keys.CONTROL)               Maintient une touche enfoncée
    actions.key_up(Keys.CONTROL)                 Relâche une touche
    actions.key_down(Keys.CONTROL).send_keys("a").key_up(Keys.CONTROL)  Ctrl+A
    actions.key_down(Keys.SHIFT).click(el).key_up(Keys.SHIFT)  Shift+Clic

  ── EXÉCUTION ─────────────────────────────────────────────────────────────────────
    actions.perform()                            Exécute la chaîne d'actions
    actions.reset_actions()                      Réinitialise toutes les actions

  ── CHAÎNAGE ──────────────────────────────────────────────────────────────────────
    actions.move_to_element(menu).click().perform()
    (ActionChains(driver)
        .move_to_element(el)
        .pause(0.5)
        .click()
        .perform())

    actions.pause(seconds)                       Pause entre deux actions

  EXEMPLES :
    # Hover sur un menu pour révéler un sous-menu
    actions = ActionChains(driver)
    actions.move_to_element(driver.find_element(By.ID, "menu")).perform()
    sous_menu = wait.until(EC.visibility_of_element_located((By.ID, "sous-menu")))
    sous_menu.click()

    # Drag & Drop
    source = driver.find_element(By.ID, "draggable")
    target = driver.find_element(By.ID, "droppable")
    ActionChains(driver).drag_and_drop(source, target).perform()

    # Sélection de texte avec Ctrl+A puis copie
    (ActionChains(driver)
        .click(champ)
        .key_down(Keys.CONTROL).send_keys("a").key_up(Keys.CONTROL)
        .key_down(Keys.CONTROL).send_keys("c").key_up(Keys.CONTROL)
        .perform())


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [js]  Exécution JavaScript  —  execute_script / execute_async_script              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exécute du code JavaScript directement dans le navigateur
  POURQUOI     : Contourner des limitations de Selenium, accéder à des propriétés JS,
                 faire défiler, cliquer sur des éléments non interactifs.
  CONTEXTE     : Scroll, clic forcé, modification du DOM, récupération de valeurs JS.

  FONCTIONS PRINCIPALES :
    driver.execute_script(script, *args)         Exécute du JS synchrone
    driver.execute_async_script(script, *args)   Exécute du JS asynchrone

  ── SCROLL ────────────────────────────────────────────────────────────────────────
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")  Bas de page
    driver.execute_script("window.scrollTo(0, 0)")                  Haut de page
    driver.execute_script("window.scrollBy(0, 300)")                Défile de 300px
    driver.execute_script("arguments[0].scrollIntoView();", element) Scroll vers l'élément
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)

  ── CLIC ET INTERACTIONS ──────────────────────────────────────────────────────────
    driver.execute_script("arguments[0].click();", element)          Clic JS (bypass)
    driver.execute_script("arguments[0].focus();", element)          Focus sur l'élément
    driver.execute_script("arguments[0].blur();", element)           Retire le focus

  ── MODIFICATION DU DOM ───────────────────────────────────────────────────────────
    driver.execute_script("arguments[0].value='texte';", element)    Modifie value
    driver.execute_script("arguments[0].setAttribute('style','display:block');", el)
    driver.execute_script("arguments[0].removeAttribute('disabled');", el)
    driver.execute_script("arguments[0].innerHTML='<b>Nouveau</b>';", el)
    driver.execute_script("document.getElementById('id').style.display='none';")

  ── LECTURE DE VALEURS ────────────────────────────────────────────────────────────
    driver.execute_script("return document.title;")                  Titre de la page
    driver.execute_script("return window.location.href;")            URL courante
    driver.execute_script("return arguments[0].value;", element)     Valeur JS
    driver.execute_script("return document.cookie;")                 Cookies
    driver.execute_script("return window.scrollY;")                  Position scroll Y
    driver.execute_script("return document.readyState;")             État du document

  ── SCRIPT ASYNCHRONE ─────────────────────────────────────────────────────────────
    driver.execute_async_script("""
        var callback = arguments[arguments.length - 1];
        setTimeout(function() { callback('résultat'); }, 1000);
    """)

  EXEMPLES :
    # Clic sur un élément masqué par un overlay
    el = driver.find_element(By.ID, "bouton-cache")
    driver.execute_script("arguments[0].click();", el)

    # Scroll infini : charger tous les résultats
    derniere_hauteur = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)
        nouvelle_hauteur = driver.execute_script("return document.body.scrollHeight")
        if nouvelle_hauteur == derniere_hauteur:
            break
        derniere_hauteur = nouvelle_hauteur


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Iframes et Frames  —  switch_to.frame                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Bascule le contexte d'interaction vers un iframe ou frame
  POURQUOI     : Selenium ne peut pas interagir avec le contenu d'un iframe sans y basculer.
  CONTEXTE     : iframes de paiement, widgets tiers, éditeurs WYSIWYG, reCAPTCHA.

  FONCTIONS PRINCIPALES :
    driver.switch_to.frame("nom_ou_id")          Bascule par nom ou id
    driver.switch_to.frame(0)                    Bascule par index (0 = premier)
    driver.switch_to.frame(element)             Bascule vers un WebElement iframe
    driver.switch_to.default_content()          Retourne au contexte principal
    driver.switch_to.parent_frame()             Remonte d'un niveau de frame

  EXEMPLES :
    # Basculer dans un iframe et interagir
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.ID, "mon-iframe")))
    driver.find_element(By.ID, "champ-dans-iframe").send_keys("texte")
    driver.switch_to.default_content()          # Retour au DOM principal


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Alertes JavaScript  —  switch_to.alert                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gère les boîtes de dialogue JavaScript (alert, confirm, prompt)
  POURQUOI     : Les alertes JS bloquent l'exécution et ne peuvent être gérées qu'ainsi.
  CONTEXTE     : Confirmations de suppression, popups natifs, prompts de saisie.

  FONCTIONS PRINCIPALES :
    driver.switch_to.alert                       Retourne l'objet Alert
    alert = driver.switch_to.alert
    alert.text                                   Texte de l'alerte (str)
    alert.accept()                               Clique sur OK / Confirmer
    alert.dismiss()                              Clique sur Annuler / Fermer
    alert.send_keys("texte")                     Saisit du texte (prompt uniquement)

  EXEMPLES :
    wait.until(EC.alert_is_present())
    alert = driver.switch_to.alert
    print(alert.text)
    alert.accept()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Cookies  —  get_cookie / add_cookie / delete_cookie                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lit, ajoute, modifie et supprime les cookies du navigateur
  POURQUOI     : Persister des sessions, tester des fonctionnalités liées aux cookies.
  CONTEXTE     : Authentification par cookie, tests de panier, sessions persistantes.

  FONCTIONS PRINCIPALES :
    driver.get_cookies()                         Liste tous les cookies (list de dict)
    driver.get_cookie("nom")                     Récupère un cookie par nom
    driver.add_cookie({"name": "n", "value": "v"})  Ajoute un cookie
    driver.add_cookie({                          Cookie complet
        "name": "session",
        "value": "abc123",
        "domain": "exemple.com",
        "path": "/",
        "secure": True,
        "httpOnly": True,
        "expiry": 1700000000
    })
    driver.delete_cookie("nom")                  Supprime un cookie par nom
    driver.delete_all_cookies()                 Supprime tous les cookies

  EXEMPLES :
    driver.get("https://exemple.com")
    driver.add_cookie({"name": "auth_token", "value": "mon_token_jwt"})
    driver.refresh()                             # Le cookie est pris en compte


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Screenshots et captures  —  save_screenshot / get_screenshot_as_*          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Capture l'état visuel du navigateur ou d'un élément
  POURQUOI     : Débogage, rapports de tests, comparaison visuelle.
  CONTEXTE     : CI/CD, rapports de tests automatisés, preuves de régression.

  FONCTIONS PRINCIPALES :
    driver.save_screenshot("capture.png")        Sauvegarde un PNG de la page
    driver.get_screenshot_as_file("f.png")       Idem (alias)
    driver.get_screenshot_as_png()               Retourne les bytes PNG
    driver.get_screenshot_as_base64()            Retourne une string Base64
    element.screenshot("element.png")           Capture uniquement l'élément
    element.screenshot_as_png                    Bytes PNG de l'élément

  EXEMPLES :
    driver.save_screenshot("erreur.png")

    # Capture d'un élément spécifique
    tableau = driver.find_element(By.ID, "tableau-resultats")
    tableau.screenshot("tableau.png")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Gestion des exceptions  —  selenium.common.exceptions                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exceptions levées par Selenium selon les situations d'erreur
  POURQUOI     : Anticiper et gérer proprement les pannes du script.
  CONTEXTE     : Robustesse des scripts, retry logic, rapports d'erreurs.

  EXCEPTIONS PRINCIPALES :
    NoSuchElementException                       Élément introuvable dans le DOM
    TimeoutException                             Délai d'attente dépassé (WebDriverWait)
    StaleElementReferenceException               Élément obsolète (DOM rechargé)
    ElementNotInteractableException              Élément non interactable (caché, désactivé)
    ElementClickInterceptedException             Clic intercepté par un autre élément
    NoSuchFrameException                         Frame introuvable
    NoSuchWindowException                        Fenêtre introuvable
    NoAlertPresentException                      Aucune alerte présente
    InvalidSelectorException                     Sélecteur CSS/XPath invalide
    WebDriverException                           Erreur générique WebDriver
    SessionNotCreatedException                   Session impossible à créer (driver incompatible)
    InvalidArgumentException                     Argument invalide passé à une commande
    MoveTargetOutOfBoundsException               Cible de déplacement hors de la fenêtre
    InsecureCertificateException                 Certificat SSL invalide
    UnexpectedAlertPresentException              Alerte non gérée bloque une action

  EXEMPLES :
    from selenium.common.exceptions import NoSuchElementException, TimeoutException

    try:
        el = driver.find_element(By.ID, "bouton")
        el.click()
    except NoSuchElementException:
        print("Élément introuvable")
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", el)
    except StaleElementReferenceException:
        el = driver.find_element(By.ID, "bouton")  # Re-localiser
        el.click()
    finally:
        driver.save_screenshot("debug.png")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wd]  Patterns utiles  —  Page Object Model, retry, scroll infini                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Patterns de code récurrents pour des scripts robustes et maintenables
  POURQUOI     : Éviter la duplication, améliorer la lisibilité et la maintenabilité.
  CONTEXTE     : Tests automatisés en production, scraping à grande échelle.

  ── SAFE CLICK (robuste aux interceptions) ────────────────────────────────────────
    def safe_click(driver, element):
        try:
            element.click()
        except ElementClickInterceptedException:
            driver.execute_script("arguments[0].click();", element)

  ── ATTENTE D'UN TEXTE NON VIDE ───────────────────────────────────────────────────
    wait.until(lambda d: d.find_element(By.ID, "result").text.strip() != "")

  ── RE-LOCALISATION APRÈS STALE ───────────────────────────────────────────────────
    def get_fresh(driver, by, valeur):
        return WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((by, valeur)))

  ── SCROLL INFINI ─────────────────────────────────────────────────────────────────
    import time
    def scroll_jusqu_en_bas(driver, pause=1.5):
        h = driver.execute_script("return document.body.scrollHeight")
        while True:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(pause)
            nh = driver.execute_script("return document.body.scrollHeight")
            if nh == h:
                break
            h = nh

  ── PAGE OBJECT MODEL (POM) ───────────────────────────────────────────────────────
    class LoginPage:
        def __init__(self, driver):
            self.driver = driver
            self.wait   = WebDriverWait(driver, 10)

        def entrer_email(self, email):
            self.wait.until(EC.visibility_of_element_located((By.ID, "email")))
            self.driver.find_element(By.ID, "email").send_keys(email)

        def entrer_mot_de_passe(self, mdp):
            self.driver.find_element(By.ID, "password").send_keys(mdp)

        def cliquer_connexion(self):
            self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        def se_connecter(self, email, mdp):
            self.entrer_email(email)
            self.entrer_mot_de_passe(mdp)
            self.cliquer_connexion()

  ── CONTEXT MANAGER RECOMMANDÉ ────────────────────────────────────────────────────
    from contextlib import contextmanager

    @contextmanager
    def ouvrir_navigateur(headless=True):
        options = ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        driver = webdriver.Chrome(options=options)
        try:
            yield driver
        finally:
            driver.quit()

    with ouvrir_navigateur() as driver:
        driver.get("https://exemple.com")


========================================================================================
  RÉCAPITULATIF DES IMPORTS
========================================================================================

  from selenium import webdriver
  from selenium.webdriver.common.by import By
  from selenium.webdriver.common.keys import Keys
  from selenium.webdriver.common.action_chains import ActionChains
  from selenium.webdriver.support.ui import WebDriverWait, Select
  from selenium.webdriver.support import expected_conditions as EC
  from selenium.webdriver.chrome.options import Options as ChromeOptions
  from selenium.webdriver.firefox.options import Options as FirefoxOptions
  from selenium.webdriver.chrome.service import Service as ChromeService
  from selenium.webdriver.firefox.service import Service as FirefoxService
  from selenium.common.exceptions import (
      NoSuchElementException,
      TimeoutException,
      StaleElementReferenceException,
      ElementNotInteractableException,
      ElementClickInterceptedException,
      WebDriverException,
      NoAlertPresentException,
      NoSuchFrameException,
  )
  import time

========================================================================================
```
