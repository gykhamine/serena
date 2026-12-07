```text
========================================================================================
  BIBLE SCRAPY — RÉFÉRENCE EXHAUSTIVE DU FRAMEWORK
  LÉGENDE : [sp] = Spider | [it] = Item | [pip] = Pipeline | [mw] = Middleware
            [set] = Settings | [sel] = Selector | [req] = Request | [res] = Response
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Création d'un projet et structure  —  scrapy startproject                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Initialiser un projet Scrapy et comprendre sa structure.
  POURQUOI     : Convention de projet, configuration centralisée, CLI intégrée.
  CONTEXTE     : Tout nouveau projet de scraping industriel.

  ── COMMANDES CLI ─────────────────────────────────────────────────────────────────
    scrapy startproject mon_projet               Crée la structure du projet
    scrapy startproject mon_projet ./dossier     Dans un dossier existant
    scrapy genspider nom_spider domaine.com      Génère un spider de base
    scrapy genspider -t crawl nom domaine.com    Spider de type CrawlSpider
    scrapy genspider -t csvfeed nom url          Spider de type CSVFeed
    scrapy genspider -t xmlfeed nom url          Spider de type XMLFeed
    scrapy crawl nom_spider                      Lance un spider
    scrapy crawl nom_spider -o output.json       Lance et exporte en JSON
    scrapy crawl nom_spider -o output.csv        Lance et exporte en CSV
    scrapy crawl nom_spider -o output.jsonl      Lance et exporte en JSON Lines
    scrapy crawl nom_spider -s SETTING=valeur    Override d'un paramètre
    scrapy crawl nom_spider -L DEBUG             Niveau de log
    scrapy crawl nom_spider --logfile log.txt    Log dans un fichier
    scrapy list                                  Liste tous les spiders du projet
    scrapy check nom_spider                      Vérifie les contrats du spider
    scrapy shell "https://url.com"               Shell interactif sur une URL
    scrapy shell fichier.html                    Shell sur un fichier local
    scrapy fetch "https://url.com"               Télécharge et affiche la page
    scrapy fetch --headers "https://url.com"     Avec les headers de réponse
    scrapy view "https://url.com"                Ouvre la page dans le navigateur
    scrapy runspider spider.py                   Lance un spider sans projet
    scrapy version                               Affiche la version de Scrapy
    scrapy bench                                 Benchmark de performance

  ── STRUCTURE DU PROJET ───────────────────────────────────────────────────────────
    mon_projet/
    ├── scrapy.cfg                               Config de déploiement
    └── mon_projet/
        ├── __init__.py
        ├── items.py                             Définition des Items
        ├── middlewares.py                       Middlewares personnalisés
        ├── pipelines.py                         Pipelines de traitement
        ├── settings.py                          Configuration globale
        └── spiders/
            ├── __init__.py
            └── mon_spider.py                    Le spider


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Spider de base  —  scrapy.Spider                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Classe de base pour tous les spiders Scrapy.
  POURQUOI     : Définir les URLs de départ, parser les réponses, yielder des items.
  CONTEXTE     : Spider standard pour pages simples ou semi-complexes.

  ── ATTRIBUTS DE CLASSE ───────────────────────────────────────────────────────────
    name = "mon_spider"                          Identifiant unique (obligatoire)
    allowed_domains = ["example.com"]            Filtre de domaines (optionnel)
    start_urls = ["https://example.com"]         URLs de départ
    custom_settings = {}                         Settings spécifiques au spider
    handle_httpstatus_list = [404, 403]          Codes HTTP à ne pas ignorer

  ── MÉTHODES PRINCIPALES ──────────────────────────────────────────────────────────
    def start_requests(self):                    Génère les requêtes initiales
        yield scrapy.Request(url, callback=...)

    def parse(self, response):                   Parser par défaut (callback)
        yield item                               Retourne un item
        yield scrapy.Request(url, callback=...)  Retourne une requête

    def parse_detail(self, response):            Parser secondaire (nommé librement)
        pass

    def closed(self, reason):                    Appelé à la fermeture du spider
        pass

    def errback(self, failure):                  Gestion des erreurs de requête
        pass

  ── SPIDER COMPLET EXEMPLE ────────────────────────────────────────────────────────
    import scrapy

    class MonSpider(scrapy.Spider):
        name = "mon_spider"
        allowed_domains = ["example.com"]
        start_urls = ["https://example.com/liste"]

        def parse(self, response):
            for article in response.css("article"):
                yield {
                    "titre": article.css("h2::text").get(),
                    "lien":  article.css("a::attr(href)").get(),
                }
            prochain = response.css("a.next::attr(href)").get()
            if prochain:
                yield response.follow(prochain, self.parse)

  ── MÉTHODES UTILES ───────────────────────────────────────────────────────────────
    self.logger.info("message")                  Logger intégré au spider
    self.logger.warning("attention")
    self.logger.error("erreur")
    self.crawler                                 Accès au Crawler
    self.settings                                Accès aux settings
    self.name                                    Nom du spider
    response.follow(url, callback)               Crée une requête relative
    response.follow_all(urls, callback)          Crée des requêtes pour une liste
    response.follow_all(css="a", callback)       Suit tous les liens d'un sélecteur


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sel]  Sélecteurs  —  CSS et XPath                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Extraire des données du HTML via CSS ou XPath.
  POURQUOI     : Interface unifiée de sélection, plus puissante que bs4 seul.
  CONTEXTE     : Cœur de l'extraction de données dans les parsers.

  ── MÉTHODES DE BASE ──────────────────────────────────────────────────────────────
    response.css("p")                            Sélecteur CSS → SelectorList
    response.xpath("//p")                        Sélecteur XPath → SelectorList
    response.css("p").get()                      Premier résultat (str) ou None
    response.css("p").getall()                   Tous les résultats (liste de str)
    response.css("p").get(default="")            Avec valeur par défaut
    response.css("p")[0]                         Accès par index → Selector
    response.css("p").extract()                  Alias de getall() (legacy)
    response.css("p").extract_first()            Alias de get() (legacy)
    response.css("p").re(r"\d+")                 Filtre regex → liste
    response.css("p").re_first(r"\d+")           Filtre regex → premier

  ── SÉLECTEURS CSS SPÉCIAUX SCRAPY ────────────────────────────────────────────────
    response.css("h1::text")                     Texte direct d'un h1
    response.css("h1 *::text")                   Tout le texte descendant
    response.css("a::attr(href)")                Valeur d'un attribut
    response.css("img::attr(src)")               src d'une image
    response.css("input::attr(value)")           Value d'un input
    response.css("div.classe")                   Élément avec classe
    response.css("div#id")                       Élément avec id
    response.css("ul > li")                      Enfant direct
    response.css("a[href^='http']")              href commençant par http

  ── XPATH COURANT ─────────────────────────────────────────────────────────────────
    response.xpath("//h1/text()")                Texte d'un h1
    response.xpath("//a/@href")                  Attribut href
    response.xpath("//div[@class='item']")       Div avec classe exacte
    response.xpath("//div[contains(@class,'item')]") Div contenant classe
    response.xpath("//p[contains(text(),'prix')]") Paragraphe contenant "prix"
    response.xpath("//tr[td[1]='Total']")        Ligne dont 1ère cellule = "Total"
    response.xpath("normalize-space(//h1)")      Texte normalisé
    response.xpath("//a/@href").getall()         Tous les href
    response.xpath(".//span")                    Relatif à un noeud courant
    response.xpath("//div[not(@class)]")         Sans attribut class
    response.xpath("(//table)[2]//tr")           Deuxième table, toutes ses lignes
    response.xpath("string(//article)")          Tout le texte de l'article

  ── CHAÎNAGE ──────────────────────────────────────────────────────────────────────
    for sel in response.css("article"):
        titre = sel.css("h2::text").get()
        lien  = sel.css("a::attr(href)").get()

    # CSS puis XPath
    response.css("div.content").xpath(".//p/text()").getall()

  ── SCRAPY SELECTOR STANDALONE ───────────────────────────────────────────────────
    from scrapy import Selector
    sel = Selector(text="<p>Bonjour</p>")
    sel.css("p::text").get()                     # "Bonjour"


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [req]  Requêtes  —  scrapy.Request                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Créer et configurer des requêtes HTTP.
  POURQUOI     : Contrôler URL, headers, méthode, cookies, métadonnées.
  CONTEXTE     : Navigation, authentification, pagination, POST.

  ── CRÉATION ──────────────────────────────────────────────────────────────────────
    scrapy.Request(url)                          Requête GET simple
    scrapy.Request(url, callback=self.parse)     Avec callback
    scrapy.Request(url, callback=self.parse,     Avec errback
                        errback=self.errback)
    scrapy.Request(url, method="POST")           Requête POST
    scrapy.Request(url, headers={"User-Agent": "..."}) Headers personnalisés
    scrapy.Request(url, cookies={"session": "x"}) Cookies
    scrapy.Request(url, meta={"cle": "valeur"})  Métadonnées transmises au callback
    scrapy.Request(url, dont_filter=True)        Ignore le filtre de duplication
    scrapy.Request(url, priority=10)             Priorité (plus élevé = plus tôt)
    scrapy.Request(url, cb_kwargs={"arg": val})  Arguments nommés pour le callback

  ── REQUÊTE POST ──────────────────────────────────────────────────────────────────
    scrapy.FormRequest(url,
        formdata={"user": "x", "pass": "y"},
        callback=self.apres_login)               Formulaire POST
    scrapy.FormRequest.from_response(
        response,
        formdata={"user": "x", "pass": "y"},
        callback=self.apres_login)               POST en remplissant un formulaire existant

  ── MÉTADONNÉES META ──────────────────────────────────────────────────────────────
    request.meta["cle"]                          Accède à une métadonnée
    response.meta["cle"]                         Accède dans le callback
    meta={"dont_redirect": True}                 Désactive les redirections
    meta={"dont_retry": True}                    Désactive les retry
    meta={"handle_httpstatus_all": True}         Tous les codes HTTP
    meta={"proxy": "http://proxy:8080"}          Utilise un proxy
    meta={"download_timeout": 30}               Timeout spécifique
    meta={"download_maxsize": 1048576}           Taille max de téléchargement
    meta={"cookiejar": N}                        Jar de cookies isolé (N = int)
    meta={"dont_merge_cookies": True}            N'incorpore pas les cookies

  ── RESPONSE.FOLLOW ───────────────────────────────────────────────────────────────
    response.follow("chemin/relatif", callback)  URL relative automatiquement résolue
    response.follow("https://abs.com", callback) URL absolue
    response.follow(selector, callback)          Suit un sélecteur <a>
    response.follow_all(["url1","url2"], cb)     Suit une liste d'URLs
    response.follow_all(css="a.lien", cb)        Suit tous les <a class="lien">
    response.follow_all(xpath="//a", cb)         Suit tous les liens XPath

  EXEMPLES     :
    # Transmettre des données via meta
    yield scrapy.Request(
        url=detail_url,
        callback=self.parse_detail,
        meta={"titre": titre, "date": date}
    )

    def parse_detail(self, response):
        titre = response.meta["titre"]
        yield {"titre": titre, "contenu": response.css("p::text").getall()}

    # Login par formulaire
    def start_requests(self):
        yield scrapy.FormRequest(
            "https://example.com/login",
            formdata={"username": "user", "password": "pass"},
            callback=self.apres_login
        )
    def apres_login(self, response):
        yield scrapy.Request("https://example.com/data", self.parse)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [res]  Objet Response  —  attributs et méthodes                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : L'objet réponse HTTP reçu dans les callbacks.
  POURQUOI     : Accéder au HTML, aux headers, à l'URL, au statut.

  ATTRIBUTS :
    response.url                                 URL finale (après redirections)
    response.status                              Code HTTP (200, 404…)
    response.headers                             Headers HTTP (dict-like)
    response.headers.get("Content-Type")         Un header spécifique
    response.body                                Corps en bytes
    response.text                                Corps en str (décodé)
    response.encoding                            Encodage détecté
    response.meta                                Métadonnées de la requête
    response.request                             Objet Request d'origine
    response.request.url                         URL de la requête
    response.request.headers                     Headers envoyés
    response.ip_address                          IP du serveur
    response.flags                               Drapeaux de la réponse
    response.certificate                         Certificat SSL (si HTTPS)

  MÉTHODES :
    response.css("sélecteur")                    Sélecteur CSS
    response.xpath("//xpath")                    Sélecteur XPath
    response.follow(url, callback)               Crée une requête relative
    response.follow_all(urls, callback)          Crée des requêtes multiples
    response.urljoin("/chemin")                  Résout une URL relative
    response.json()                              Parse le corps JSON → dict
    response.copy()                              Copie la réponse


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [it]  Items  —  scrapy.Item et dataclasses                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Structures de données pour les données extraites.
  POURQUOI     : Typage, validation, compatibilité avec les pipelines.
  CONTEXTE     : Définir le schéma des données scrapées.

  ── SCRAPY.ITEM (CLASSIQUE) ───────────────────────────────────────────────────────
    import scrapy

    class ArticleItem(scrapy.Item):
        titre   = scrapy.Field()
        url     = scrapy.Field()
        date    = scrapy.Field()
        contenu = scrapy.Field()

    # Utilisation
    item = ArticleItem()
    item["titre"] = "Mon titre"
    item.get("date", "")                         Avec valeur par défaut

  ── DATACLASS (RECOMMANDÉ Python 3.7+) ───────────────────────────────────────────
    from dataclasses import dataclass, field
    from typing import Optional, List

    @dataclass
    class ArticleItem:
        titre:   str = ""
        url:     str = ""
        date:    Optional[str] = None
        tags:    List[str] = field(default_factory=list)

  ── ITEMLOADER — REMPLISSAGE AVANCÉ ──────────────────────────────────────────────
    from itemloaders import ItemLoader
    from itemloaders.processors import TakeFirst, MapCompose, Join
    import w3lib.html

    class ArticleLoader(ItemLoader):
        default_output_processor = TakeFirst()

        titre_in   = MapCompose(str.strip)
        contenu_in = MapCompose(w3lib.html.remove_tags, str.strip)
        tags_out   = Join(", ")

    # Utilisation dans parse()
    loader = ArticleLoader(item=ArticleItem(), response=response)
    loader.add_css("titre",   "h1::text")
    loader.add_css("contenu", "article p::text")
    loader.add_css("tags",    "span.tag::text")
    loader.add_value("url",   response.url)
    yield loader.load_item()

  ── PROCESSEURS ITEMLOADER ────────────────────────────────────────────────────────
    TakeFirst()                                  Prend le premier élément non vide
    Join(separator=" ")                          Joint les valeurs en str
    MapCompose(fn1, fn2)                         Applique des fonctions en séquence
    Compose(fn1, fn2)                            Compose des fonctions sur la liste
    Identity()                                   Ne fait rien (passthrough)
    SelectJmes(expression)                       Sélecteur JMESPath (pour JSON)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pip]  Pipelines  —  traitement et stockage des items                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Traiter, valider, transformer et stocker les items extraits.
  POURQUOI     : Séparer extraction et traitement, chaîner les opérations.
  CONTEXTE     : Nettoyage, déduplication, insertion BDD, export fichier.

  ── STRUCTURE DE BASE ─────────────────────────────────────────────────────────────
    class MonPipeline:
        def open_spider(self, spider):           Appelé à l'ouverture du spider
            pass

        def close_spider(self, spider):          Appelé à la fermeture du spider
            pass

        def process_item(self, item, spider):    Appelé pour chaque item
            return item                          Doit retourner l'item ou lever DropItem

  ── ACTIVATION DANS SETTINGS ─────────────────────────────────────────────────────
    ITEM_PIPELINES = {
        "mon_projet.pipelines.ValidationPipeline": 100,   # Priorité 1-1000
        "mon_projet.pipelines.DedupPipeline":      200,
        "mon_projet.pipelines.StockagePipeline":   300,
    }

  ── PIPELINES COURANTS ────────────────────────────────────────────────────────────
    # Déduplication
    class DedupPipeline:
        def __init__(self):
            self.vus = set()
        def process_item(self, item, spider):
            if item["url"] in self.vus:
                raise DropItem(f"Doublon : {item['url']}")
            self.vus.add(item["url"])
            return item

    # Export JSON Lines
    import json
    class JsonPipeline:
        def open_spider(self, spider):
            self.fichier = open("output.jsonl", "w", encoding="utf-8")
        def close_spider(self, spider):
            self.fichier.close()
        def process_item(self, item, spider):
            self.fichier.write(json.dumps(dict(item), ensure_ascii=False) + "\n")
            return item

    # Insertion SQLite
    import sqlite3
    class SQLitePipeline:
        def open_spider(self, spider):
            self.conn = sqlite3.connect("data.db")
            self.conn.execute("CREATE TABLE IF NOT EXISTS items (titre TEXT, url TEXT)")
        def close_spider(self, spider):
            self.conn.close()
        def process_item(self, item, spider):
            self.conn.execute("INSERT INTO items VALUES (?,?)",
                              (item.get("titre"), item.get("url")))
            self.conn.commit()
            return item

  ── DROPPER UN ITEM ───────────────────────────────────────────────────────────────
    from scrapy.exceptions import DropItem
    raise DropItem("Raison")                     Item ignoré, pas transmis aux suivants


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [set]  Settings  —  configuration principale                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Paramètres globaux du spider et du framework.
  POURQUOI     : Contrôler politesse, performance, export, middlewares.
  CONTEXTE     : Fichier settings.py du projet ou custom_settings dans le spider.

  ── IDENTITÉ ──────────────────────────────────────────────────────────────────────
    BOT_NAME = "mon_projet"
    USER_AGENT = "Mozilla/5.0 (...)"             User-Agent des requêtes

  ── POLITESSE ET DÉLAIS ───────────────────────────────────────────────────────────
    DOWNLOAD_DELAY = 1                           Délai entre requêtes (secondes)
    DOWNLOAD_DELAY = 0.5                         Demi-seconde
    RANDOMIZE_DOWNLOAD_DELAY = True              Délai aléatoire (0.5x à 1.5x)
    AUTOTHROTTLE_ENABLED = True                  Régulation automatique de la vitesse
    AUTOTHROTTLE_START_DELAY = 1                 Délai initial AutoThrottle
    AUTOTHROTTLE_MAX_DELAY = 10                  Délai max AutoThrottle
    AUTOTHROTTLE_TARGET_CONCURRENCY = 2.0        Requêtes parallèles cibles
    AUTOTHROTTLE_DEBUG = False                   Log des stats AutoThrottle
    ROBOTSTXT_OBEY = True                        Respecte robots.txt (défaut True)
    COOKIES_ENABLED = True                       Active les cookies

  ── CONCURRENCE ───────────────────────────────────────────────────────────────────
    CONCURRENT_REQUESTS = 16                     Requêtes simultanées globales
    CONCURRENT_REQUESTS_PER_DOMAIN = 8           Par domaine
    CONCURRENT_REQUESTS_PER_IP = 0               Par IP (0 = désactivé)
    CONCURRENT_ITEMS = 100                       Items traités en parallèle

  ── TIMEOUTS ET RETRY ─────────────────────────────────────────────────────────────
    DOWNLOAD_TIMEOUT = 15                        Timeout de téléchargement (s)
    RETRY_ENABLED = True                         Active les retry
    RETRY_TIMES = 2                              Nombre de tentatives
    RETRY_HTTP_CODES = [500, 502, 503, 504, 429] Codes déclenchant un retry
    REDIRECT_ENABLED = True                      Suit les redirections
    REDIRECT_MAX_TIMES = 20                      Max redirections

  ── EXPORT ────────────────────────────────────────────────────────────────────────
    FEEDS = {
        "output.json":  {"format": "json",  "encoding": "utf8"},
        "output.csv":   {"format": "csv"},
        "output.jsonl": {"format": "jsonlines"},
        "output.xml":   {"format": "xml"},
    }
    FEED_EXPORT_ENCODING = "utf-8"
    FEED_EXPORT_FIELDS = ["titre", "url", "date"]   # Ordre et sélection des champs

  ── FILTRES ───────────────────────────────────────────────────────────────────────
    DUPEFILTER_CLASS = "scrapy.dupefilters.RFPDupeFilter"  # Défaut
    DUPEFILTER_DEBUG = False

  ── CACHE ─────────────────────────────────────────────────────────────────────────
    HTTPCACHE_ENABLED = True                     Active le cache HTTP
    HTTPCACHE_EXPIRATION_SECS = 3600             Durée de vie du cache (s)
    HTTPCACHE_DIR = ".scrapy/httpcache"          Répertoire du cache
    HTTPCACHE_IGNORE_HTTP_CODES = [503]          Codes non mis en cache
    HTTPCACHE_STORAGE = "scrapy.extensions.httpcache.FilesystemCacheStorage"

  ── LOGS ──────────────────────────────────────────────────────────────────────────
    LOG_LEVEL = "INFO"                           DEBUG / INFO / WARNING / ERROR
    LOG_FILE = "scrapy.log"                      Fichier de log
    LOG_FORMAT = "%(levelname)s: %(message)s"    Format des logs
    LOG_ENABLED = True

  ── PIPELINES ET MIDDLEWARES ──────────────────────────────────────────────────────
    ITEM_PIPELINES = {"mon_projet.pipelines.MaPipeline": 300}
    DOWNLOADER_MIDDLEWARES = {"mon_projet.middlewares.MonMW": 543}
    SPIDER_MIDDLEWARES = {"mon_projet.middlewares.MonSpiderMW": 543}
    EXTENSIONS = {"scrapy.extensions.telnet.TelnetConsole": None}  # Désactiver

  ── TAILLE ET MÉMOIRE ─────────────────────────────────────────────────────────────
    DOWNLOAD_MAXSIZE = 1073741824                Taille max de réponse (bytes, 1Go)
    DOWNLOAD_WARNSIZE = 33554432                 Avertissement si > (32Mo)
    MEMUSAGE_ENABLED = True                      Surveille l'usage mémoire
    MEMUSAGE_LIMIT_MB = 512                      Arrête si dépasse (Mo)
    DEPTH_LIMIT = 0                              Profondeur max (0 = illimitée)
    CLOSESPIDER_ITEMCOUNT = 0                    Arrête après N items (0 = illimité)
    CLOSESPIDER_PAGECOUNT = 0                    Arrête après N pages
    CLOSESPIDER_ERRORCOUNT = 0                   Arrête après N erreurs
    CLOSESPIDER_TIMEOUT = 0                      Arrête après N secondes


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mw]  Middlewares  —  Downloader et Spider                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Intercepter et modifier requêtes, réponses et exceptions.
  POURQUOI     : Rotation de proxies, User-Agent, authentification, retry custom.
  CONTEXTE     : Anti-détection, gestion de session, transformation de réponses.

  ── DOWNLOADER MIDDLEWARE ─────────────────────────────────────────────────────────
    class MonDownloaderMW:
        @classmethod
        def from_crawler(cls, crawler):          Accès aux settings
            return cls(crawler.settings)

        def process_request(self, request, spider):
            # Modifier la requête avant envoi
            # Retourner None → continue la chaîne
            # Retourner Response → court-circuite le download
            # Retourner Request → recommence avec cette requête
            # Lever IgnoreRequest → ignorer
            request.headers["User-Agent"] = random.choice(USER_AGENTS)
            return None

        def process_response(self, request, response, spider):
            # Modifier la réponse reçue
            # Retourner Response → continue
            # Retourner Request → re-télécharge
            # Lever IgnoreRequest → ignore
            if response.status == 403:
                return request.copy()            # Retry
            return response

        def process_exception(self, request, exception, spider):
            # Gérer les exceptions de téléchargement
            # Retourner None → prochain middleware
            # Retourner Response ou Request → court-circuite
            pass

  ── SPIDER MIDDLEWARE ─────────────────────────────────────────────────────────────
    class MonSpiderMW:
        def process_spider_input(self, response, spider):
            return None                          # Passe au spider

        def process_spider_output(self, response, result, spider):
            for item in result:
                yield item                       # Passe chaque item/requête

        def process_spider_exception(self, response, exception, spider):
            pass

        def process_start_requests(self, start_requests, spider):
            for req in start_requests:
                yield req

  ── MIDDLEWARES INTÉGRÉS UTILES ──────────────────────────────────────────────────
    # Désactiver dans DOWNLOADER_MIDDLEWARES (valeur None)
    "scrapy.downloadermiddlewares.retry.RetryMiddleware": 550
    "scrapy.downloadermiddlewares.redirect.RedirectMiddleware": 600
    "scrapy.downloadermiddlewares.cookies.CookiesMiddleware": 700
    "scrapy.downloadermiddlewares.useragent.UserAgentMiddleware": 400
    "scrapy.downloadermiddlewares.httpproxy.HttpProxyMiddleware": 750
    "scrapy.downloadermiddlewares.httpcompression.HttpCompressionMiddleware": 810
    "scrapy.downloadermiddlewares.httpcache.HttpCacheMiddleware": 900

  EXEMPLES     :
    # Rotation de User-Agents
    import random
    USER_AGENTS = ["Mozilla/5.0 ...", "Chrome/...", "Safari/..."]

    class RotateUserAgentMW:
        def process_request(self, request, spider):
            request.headers["User-Agent"] = random.choice(USER_AGENTS)

    # Proxy rotatif
    class ProxyMW:
        PROXIES = ["http://proxy1:8080", "http://proxy2:8080"]
        def process_request(self, request, spider):
            request.meta["proxy"] = random.choice(self.PROXIES)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Types de spiders spécialisés  —  CrawlSpider / SitemapSpider               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Spiders avec comportement de crawl automatisé.
  POURQUOI     : Crawl de sites entiers, sitemaps, flux de données.

  ── CRAWLSPIDER ───────────────────────────────────────────────────────────────────
    from scrapy.spiders import CrawlSpider, Rule
    from scrapy.linkextractors import LinkExtractor

    class MonCrawler(CrawlSpider):
        name = "mon_crawler"
        allowed_domains = ["example.com"]
        start_urls = ["https://example.com"]

        rules = (
            Rule(LinkExtractor(allow=r"/categorie/"),
                 follow=True),                   Suit les liens, ne parse pas
            Rule(LinkExtractor(allow=r"/article/\d+"),
                 callback="parse_article"),      Parse les articles trouvés
        )

        def parse_article(self, response):
            yield {"titre": response.css("h1::text").get(),
                   "url":   response.url}

  ── LINKEXTRACTOR OPTIONS ─────────────────────────────────────────────────────────
    LinkExtractor(allow=r"motif")                Inclut les URLs matchant le regex
    LinkExtractor(deny=r"motif")                 Exclut les URLs matchant
    LinkExtractor(allow_domains=["dom.com"])     Filtre de domaines
    LinkExtractor(deny_domains=["spam.com"])     Domaines exclus
    LinkExtractor(restrict_css="nav a")          Liens seulement dans ce sélecteur CSS
    LinkExtractor(restrict_xpaths="//nav//a")    Liens dans ce XPath
    LinkExtractor(tags=["a", "area"])            Balises à chercher
    LinkExtractor(attrs=["href", "src"])         Attributs à chercher
    LinkExtractor(unique=True)                   Déduplique les liens
    LinkExtractor(process_value=fn)              Transforme les URLs extraites

  ── SITEMAPSPIDER ─────────────────────────────────────────────────────────────────
    from scrapy.spiders import SitemapSpider

    class MonSitemapSpider(SitemapSpider):
        name = "sitemap"
        sitemap_urls = ["https://example.com/sitemap.xml"]
        sitemap_rules = [
            ("/article/", "parse_article"),
            ("/produit/", "parse_produit"),
        ]
        sitemap_follow = ["/sitemap_articles"]   Suit les sous-sitemaps matchant

        def parse_article(self, response):
            yield {"url": response.url}

  ── AUTRES TYPES DE SPIDERS ───────────────────────────────────────────────────────
    scrapy.spiders.XMLFeedSpider                 Parse des flux XML
    scrapy.spiders.CSVFeedSpider                 Parse des flux CSV
    scrapy.spiders.Feed.iterator = "iternodes"  Itérateur XML (iternodes/xml/html)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Shell interactif  —  scrapy shell                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Tester des sélecteurs interactivement sans lancer le spider.
  POURQUOI     : Développement rapide, débogage de sélecteurs CSS/XPath.
  CONTEXTE     : Phase de développement du spider.

  COMMANDES SHELL :
    scrapy shell "https://example.com"           Lance le shell sur une URL
    scrapy shell --spider=mon_spider "https://…" Avec le spider spécifié

  VARIABLES DISPONIBLES :
    response                                     Objet Response
    request                                      Objet Request
    spider                                       Instance du spider par défaut
    crawler                                      Objet Crawler
    settings                                     Settings du projet
    sel                                          Selector sur la réponse

  COMMANDES DANS LE SHELL :
    fetch("https://autre-url.com")               Charge une nouvelle URL
    view(response)                               Ouvre dans le navigateur
    response.css("h1::text").get()               Teste un sélecteur
    response.xpath("//title/text()").get()       Teste un XPath
    response.url                                 URL courante
    response.status                              Code HTTP


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Lancer Scrapy depuis Python  —  CrawlerProcess / CrawlerRunner             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exécuter Scrapy dans un script Python sans CLI.
  POURQUOI     : Intégration dans des applications, orchestration, tests.
  CONTEXTE     : Notebooks, scripts d'automatisation, pipelines de données.

  ── CRAWLERPROCESS (UN SEUL SPIDER) ───────────────────────────────────────────────
    from scrapy.crawler import CrawlerProcess
    from scrapy.utils.project import get_project_settings

    process = CrawlerProcess(get_project_settings())
    process.crawl(MonSpider)
    process.start()                              Bloquant jusqu'à la fin

    # Avec settings custom
    process = CrawlerProcess(settings={
        "FEEDS": {"output.json": {"format": "json"}},
        "LOG_LEVEL": "WARNING",
    })
    process.crawl(MonSpider, arg1="val1")
    process.start()

  ── CRAWLERRUNNER (PLUSIEURS SPIDERS / TWISTED) ───────────────────────────────────
    from scrapy.crawler import CrawlerRunner
    from twisted.internet import reactor, defer

    runner = CrawlerRunner()

    @defer.inlineCallbacks
    def crawl():
        yield runner.crawl(Spider1)
        yield runner.crawl(Spider2)
        reactor.stop()

    crawl()
    reactor.run()

  ── COLLECTER LES ITEMS EN MÉMOIRE ───────────────────────────────────────────────
    from scrapy import signals
    items = []

    def item_scraped(item, response, spider):
        items.append(dict(item))

    process = CrawlerProcess()
    crawler = process.create_crawler(MonSpider)
    crawler.signals.connect(item_scraped, signal=signals.item_scraped)
    process.crawl(crawler)
    process.start()
    print(items)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sp]  Extensions et signaux  —  scrapy.signals                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Réagir aux événements du cycle de vie de Scrapy.
  POURQUOI     : Monitoring, notifications, collecte de stats personnalisées.

  SIGNAUX PRINCIPAUX :
    signals.spider_opened                        Spider démarré
    signals.spider_closed                        Spider terminé
    signals.spider_error                         Erreur dans le spider
    signals.item_scraped                         Item extrait avec succès
    signals.item_dropped                         Item rejeté (DropItem)
    signals.item_error                           Erreur dans une pipeline
    signals.request_scheduled                    Requête planifiée
    signals.request_dropped                      Requête rejetée (doublon)
    signals.response_received                    Réponse reçue
    signals.response_downloaded                  Réponse téléchargée

  CONNEXION :
    from scrapy import signals
    from scrapy.exceptions import NotConfigured

    class MonExtension:
        @classmethod
        def from_crawler(cls, crawler):
            ext = cls()
            crawler.signals.connect(ext.spider_opened, signal=signals.spider_opened)
            crawler.signals.connect(ext.item_scraped,  signal=signals.item_scraped)
            return ext

        def spider_opened(self, spider):
            spider.logger.info("Spider ouvert")

        def item_scraped(self, item, response, spider):
            spider.logger.info(f"Item : {item.get('url')}")

  STATS :
    self.crawler.stats.get_value("item_scraped_count")   Nombre d'items
    self.crawler.stats.get_value("downloader/request_count")
    self.crawler.stats.set_value("ma_stat", 42)
    self.crawler.stats.inc_value("mon_compteur")


========================================================================================
  RÉCAPITULATIF SCRAPY
========================================================================================

  COMPOSANT              RÔLE                                  FICHIER
  ─────────────────────────────────────────────────────────────────────────────────
  Spider                 Définir URLs, parser les réponses      spiders/mon_spider.py
  Selector (CSS/XPath)   Extraire les données du HTML           dans le spider
  Request                Configurer les requêtes HTTP           dans le spider
  Response               Accéder au HTML reçu                   dans le spider
  Item / dataclass       Schéma des données extraites           items.py
  ItemLoader             Remplissage et nettoyage des items     dans le spider
  Pipeline               Traiter et stocker les items           pipelines.py
  Downloader Middleware  Modifier requêtes et réponses          middlewares.py
  Spider Middleware      Modifier items et requêtes du spider   middlewares.py
  Settings               Configuration globale                  settings.py
  Extension              Réagir aux événements du cycle         extensions.py

  ── SÉLECTEURS : CSS vs XPath ────────────────────────────────────────────────────
  BESOIN                                         PRÉFÉRER
  ─────────────────────────────────────────────────────────────────────────────────
  Sélection simple par classe/id/balise          CSS  (plus lisible)
  Texte d'un noeud                               CSS  (::text)
  Attribut d'un noeud                            CSS  (::attr(x))
  Conditions complexes / position                XPath
  Texte contenant un motif                       XPath (contains(text(),'x'))
  Noeud parent / preceding-sibling              XPath (pas possible en CSS)
  Fonctions string / normalize-space             XPath

  ── COMMANDES CLI ESSENTIELLES ───────────────────────────────────────────────────
  scrapy startproject NOM        Créer un projet
  scrapy genspider NOM DOMAINE   Générer un spider
  scrapy crawl NOM               Lancer le spider
  scrapy shell "URL"             Tester des sélecteurs
  scrapy crawl NOM -o out.json   Lancer et exporter
  scrapy list                    Lister les spiders

========================================================================================
```
