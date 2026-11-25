```text
========================================================================================
  BIBLE CSV · JSON · XML · LXML — RÉFÉRENCE EXHAUSTIVE
  LÉGENDE : [csv] = module csv | [json] = module json | [xml] = xml stdlib
            [lx] = lxml | [et] = ElementTree | [py] = Python
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [csv]  Module csv  —  Lecture & Écriture CSV                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lit et écrit des fichiers CSV (Comma-Separated Values)
  POURQUOI     : Format universel d'échange de données tabulaires
  CONTEXTE     : Import/export données, ETL, pipelines, interop Excel

  ── LECTURE ──────────────────────────────────────────────────────────────────────
    import csv

    # Reader de base
    with open("fichier.csv", newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        for ligne in reader:
            print(ligne)                         Liste de chaînes

    with open("fichier.csv", newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        en_tetes = next(reader)                  Lire la première ligne
        for ligne in reader:
            print(ligne)

    # DictReader — retourne des dicts
    with open("fichier.csv", newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for ligne in reader:
            print(ligne)                         OrderedDict / dict
            print(ligne["Nom"], ligne["Age"])    Accès par clé

    csv.DictReader(f, fieldnames=["a","b","c"])  En-têtes explicites
    csv.DictReader(f, fieldnames=None)           Auto depuis ligne 1 (défaut)
    csv.DictReader(f, restkey="extra")           Clé pour colonnes supplémentaires
    csv.DictReader(f, restval="")                Valeur par défaut pour colonnes manquantes
    csv.DictReader(f, delimiter=';')             Séparateur

    reader.fieldnames                            En-têtes détectés
    reader.line_num                              Numéro de ligne courant
    reader.dialect                               Dialecte utilisé

  ── ÉCRITURE ─────────────────────────────────────────────────────────────────────
    with open("sortie.csv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Nom", "Age", "Ville"])  Une ligne
        writer.writerows([["Alice", 30, "Paris"],  Plusieurs lignes
                          ["Bob", 25, "Lyon"]])

    # DictWriter
    with open("sortie.csv", 'w', newline='', encoding='utf-8') as f:
        champs = ["Nom", "Age", "Ville"]
        writer = csv.DictWriter(f, fieldnames=champs)
        writer.writeheader()                     Écrit la ligne d'en-têtes
        writer.writerow({"Nom": "Alice", "Age": 30, "Ville": "Paris"})
        writer.writerows([{"Nom": "Bob", "Age": 25, "Ville": "Lyon"}])

    csv.DictWriter(f, fieldnames, extrasaction='raise')    Lève si clé inconnue
    csv.DictWriter(f, fieldnames, extrasaction='ignore')   Ignore les clés inconnues
    csv.DictWriter(f, fieldnames, restval='')              Valeur pour champ manquant

  ── PARAMÈTRES READER / WRITER ───────────────────────────────────────────────────
    csv.reader(f, delimiter=',')                 Séparateur (défaut virgule)
    csv.reader(f, delimiter=';')                 Séparateur point-virgule
    csv.reader(f, delimiter='\t')                Tabulation (TSV)
    csv.reader(f, delimiter='|')                 Pipe
    csv.reader(f, quotechar='"')                 Caractère de citation (défaut)
    csv.reader(f, quoting=csv.QUOTE_ALL)         Toujours citer
    csv.reader(f, quoting=csv.QUOTE_MINIMAL)     Citer si nécessaire (défaut)
    csv.reader(f, quoting=csv.QUOTE_NONNUMERIC)  Citer tout sauf nombres
    csv.reader(f, quoting=csv.QUOTE_NONE)        Jamais citer
    csv.reader(f, escapechar='\\')               Caractère d'échappement
    csv.reader(f, skipinitialspace=True)         Ignorer espace après délimiteur
    csv.reader(f, strict=True)                   Lever exception sur erreur
    csv.reader(f, doublequote=True)              Doubler les guillemets (défaut)
    csv.reader(f, lineterminator='\r\n')         Fin de ligne (défaut)

  ── DIALECTES ────────────────────────────────────────────────────────────────────
    csv.list_dialects()                          ['excel', 'excel-tab', 'unix']
    csv.get_dialect('excel')                     Attributs du dialecte
    csv.register_dialect('moncsv',               Enregistrer un dialecte custom
        delimiter=';',
        quotechar='"',
        quoting=csv.QUOTE_MINIMAL,
        lineterminator='\n')
    csv.unregister_dialect('moncsv')
    csv.reader(f, dialect='excel')               Utiliser un dialecte
    csv.reader(f, dialect='excel-tab')           TSV
    csv.reader(f, dialect='unix')                Unix (LF)

    # Dialecte excel (défaut)  : delimiter=',', quotechar='"', lineterminator='\r\n'
    # Dialecte excel-tab       : delimiter='\t'
    # Dialecte unix            : quoting=QUOTE_ALL, lineterminator='\n'

  ── SNIFFER ──────────────────────────────────────────────────────────────────────
    sniffer = csv.Sniffer()
    with open("fichier.csv") as f:
        échantillon = f.read(4096)
    dialect = sniffer.sniff(échantillon)         Devine le dialecte
    dialect = sniffer.sniff(échantillon, delimiters=',;\t|')
    a_entete = sniffer.has_header(échantillon)   True si première ligne = en-tête

  ── CONSTANTES ───────────────────────────────────────────────────────────────────
    csv.QUOTE_ALL        = 1                     Citer tous les champs
    csv.QUOTE_MINIMAL    = 0                     Citer si nécessaire (défaut)
    csv.QUOTE_NONNUMERIC = 2                     Citer non-numériques
    csv.QUOTE_NONE       = 3                     Ne pas citer
    csv.field_size_limit()                       Taille max d'un champ
    csv.field_size_limit(2**20)                  Augmenter la limite (1 Mo)

  ── ENCODAGE & BOM ───────────────────────────────────────────────────────────────
    open("f.csv", encoding='utf-8')              UTF-8 standard
    open("f.csv", encoding='utf-8-sig')          UTF-8 avec BOM (Excel Windows)
    open("f.csv", encoding='latin-1')            ISO-8859-1
    open("f.csv", encoding='cp1252')             Windows-1252
    # Toujours newline='' pour éviter double \r\n sur Windows

  ── EXEMPLES COMPLETS ────────────────────────────────────────────────────────────
    import csv, io

    # Lire dans une liste de dicts
    def lire_csv(chemin):
        with open(chemin, newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))

    # Écrire une liste de dicts
    def écrire_csv(données, chemin, champs=None):
        if not données:
            return
        champs = champs or list(données[0].keys())
        with open(chemin, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=champs)
            w.writeheader()
            w.writerows(données)

    # CSV en mémoire (StringIO)
    sortie = io.StringIO()
    writer = csv.writer(sortie)
    writer.writerows([[1,2,3],[4,5,6]])
    contenu = sortie.getvalue()

    # Lire CSV depuis string
    source = "a,b,c\n1,2,3\n4,5,6"
    reader = csv.DictReader(io.StringIO(source))
    for ligne in reader:
        print(ligne)

    # Détecter le dialecte
    with open("inconnu.csv") as f:
        sample = f.read(2048)
        f.seek(0)
        dialect = csv.Sniffer().sniff(sample)
        reader = csv.reader(f, dialect)
        for row in reader:
            print(row)

    # Filtrer et transformer
    with open("entrée.csv", newline='', encoding='utf-8') as fin, \
         open("sortie.csv", 'w', newline='', encoding='utf-8') as fout:
        reader = csv.DictReader(fin)
        writer = csv.DictWriter(fout, fieldnames=["Nom", "Ville"])
        writer.writeheader()
        for ligne in reader:
            if int(ligne["Age"]) >= 18:
                writer.writerow({"Nom": ligne["Nom"], "Ville": ligne["Ville"]})


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [json]  Module json  —  Sérialisation JSON                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Encode et décode des données au format JSON
  POURQUOI     : Format universel d'échange entre services, APIs, configs
  CONTEXTE     : APIs REST, fichiers de config, sérialisation de données

  ── DÉCODAGE (JSON → Python) ─────────────────────────────────────────────────────
    import json

    json.loads('{"a": 1, "b": true}')            Depuis chaîne → dict Python
    json.loads(b'{"a": 1}')                      Depuis bytes
    json.loads(bytearray(b'{"a": 1}'))           Depuis bytearray
    json.load(fichier)                           Depuis objet fichier

    with open("données.json", encoding='utf-8') as f:
        data = json.load(f)

    # Options de décodage
    json.loads(s, object_hook=ma_fonction)       Appelée sur chaque objet {}
    json.loads(s, object_pairs_hook=OrderedDict) Conserver l'ordre des clés
    json.loads(s, parse_float=Decimal)           Parser les flottants
    json.loads(s, parse_int=int)                 Parser les entiers
    json.loads(s, parse_constant=None)           Parser -Infinity, Infinity, NaN
    json.loads(s, cls=MonDecoder)                Décodeur personnalisé

  ── ENCODAGE (Python → JSON) ─────────────────────────────────────────────────────
    json.dumps({"a": 1, "b": True})              Dict → chaîne JSON
    json.dumps(data, indent=4)                   Indenté 4 espaces
    json.dumps(data, indent=2)                   Indenté 2 espaces
    json.dumps(data, indent='\t')                Indenté avec tabulation
    json.dumps(data, sort_keys=True)             Clés triées alphabétiquement
    json.dumps(data, ensure_ascii=True)          Échapper non-ASCII (défaut)
    json.dumps(data, ensure_ascii=False)         Conserver Unicode (UTF-8 natif)
    json.dumps(data, separators=(',', ':'))      Compact (sans espaces)
    json.dumps(data, separators=(', ', ': '))    Espacé
    json.dumps(data, allow_nan=True)             Autoriser NaN/Infinity (défaut)
    json.dumps(data, allow_nan=False)            Lever ValueError si NaN
    json.dumps(data, cls=MonEncoder)             Encodeur personnalisé
    json.dumps(data, default=str)                Fallback pour types inconnus

    json.dump(data, fichier)                     Vers objet fichier
    json.dump(data, fichier, indent=4, ensure_ascii=False)

    with open("sortie.json", 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

  ── CORRESPONDANCES DE TYPES ─────────────────────────────────────────────────────
  JSON             Python (loads)    Python (dumps)
  ─────────────────────────────────────────────────────────────────────────────────
  object {}        dict              dict
  array []         list              list, tuple
  string ""        str               str
  number (int)     int               int
  number (float)   float             float
  true             True              True
  false            False             False
  null             None              None
  —                —                 bytes → TypeError (non sérialisable)
  —                —                 datetime → TypeError (non sérialisable)

  ── ENCODEUR PERSONNALISÉ ────────────────────────────────────────────────────────
    import json
    from datetime import datetime, date
    from decimal import Decimal
    from uuid import UUID
    import enum

    class MonEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            if isinstance(obj, date):
                return obj.isoformat()
            if isinstance(obj, Decimal):
                return float(obj)
            if isinstance(obj, UUID):
                return str(obj)
            if isinstance(obj, bytes):
                return obj.hex()
            if isinstance(obj, set):
                return sorted(obj)
            if isinstance(obj, enum.Enum):
                return obj.value
            if hasattr(obj, '__dict__'):
                return obj.__dict__
            return super().default(obj)

    json.dumps(data, cls=MonEncoder, indent=2)

    # Approche alternative avec default=
    def convertisseur(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return str(obj)
        raise TypeError(f"Non sérialisable : {type(obj)}")

    json.dumps(data, default=convertisseur)

  ── DÉCODEUR PERSONNALISÉ ────────────────────────────────────────────────────────
    from datetime import datetime

    def object_hook(d):
        if 'date' in d:
            d['date'] = datetime.fromisoformat(d['date'])
        return d

    data = json.loads(s, object_hook=object_hook)

    # Conserver l'ordre
    from collections import OrderedDict
    data = json.loads(s, object_pairs_hook=OrderedDict)

    # Décimaux précis
    from decimal import Decimal
    data = json.loads(s, parse_float=Decimal)

  ── JSONLINES (.jsonl / .ndjson) ─────────────────────────────────────────────────
    # Lecture : un objet JSON par ligne
    with open("données.jsonl", encoding='utf-8') as f:
        objets = [json.loads(ligne) for ligne in f if ligne.strip()]

    # Écriture
    with open("sortie.jsonl", 'w', encoding='utf-8') as f:
        for obj in objets:
            f.write(json.dumps(obj, ensure_ascii=False) + '\n')

  ── JSON5 / JSONC ─────────────────────────────────────────────────────────────────
    # pip install json5  (commentaires, virgules finales, clés sans guillemets)
    import json5
    json5.loads('{ a: 1, // commentaire\n b: 2, }')
    json5.dumps(data)

  ── ORJSON (ultra-rapide) ─────────────────────────────────────────────────────────
    # pip install orjson
    import orjson
    orjson.dumps(data)                           bytes (pas str)
    orjson.dumps(data, option=orjson.OPT_INDENT_2)  Indenté
    orjson.dumps(data, option=orjson.OPT_SORT_KEYS)  Clés triées
    orjson.dumps(data, option=orjson.OPT_NON_STR_KEYS)  Clés non-string
    orjson.dumps(data, option=orjson.OPT_SERIALIZE_NUMPY)  NumPy
    orjson.dumps(data, option=orjson.OPT_SERIALIZE_DATACLASS)
    orjson.dumps(data, option=orjson.OPT_UTC_Z)  Dates UTC avec Z
    orjson.dumps(data, option=orjson.OPT_PASSTHROUGH_DATETIME)
    orjson.dumps(data, option=orjson.OPT_APPEND_NEWLINE)
    orjson.loads(b'{"a": 1}')                   Bytes ou str
    orjson.loads(s.encode())

  ── UJSON (rapide) ────────────────────────────────────────────────────────────────
    # pip install ujson
    import ujson
    ujson.dumps(data)
    ujson.loads(s)
    ujson.dumps(data, indent=4)
    ujson.dumps(data, sort_keys=True)
    ujson.dumps(data, ensure_ascii=False)
    ujson.dumps(data, double_precision=6)        Précision des flottants

  ── JSONSCHEMA (validation) ───────────────────────────────────────────────────────
    # pip install jsonschema
    import jsonschema

    schéma = {
        "type": "object",
        "properties": {
            "nom": {"type": "string"},
            "age": {"type": "integer", "minimum": 0},
        },
        "required": ["nom", "age"],
    }
    jsonschema.validate(instance=data, schema=schéma)     Lève ValidationError
    jsonschema.validate(data, schéma)

    validator = jsonschema.Draft7Validator(schéma)
    erreurs = list(validator.iter_errors(data))
    validator.is_valid(data)                     True / False

  ── EXEMPLES COMPLETS ────────────────────────────────────────────────────────────
    # API REST : réponse → objet Python
    import json, urllib.request

    with urllib.request.urlopen("https://api.example.com/data") as resp:
        data = json.loads(resp.read().decode('utf-8'))

    # Config depuis fichier JSON avec commentaires (json5)
    import json
    with open("config.json", encoding='utf-8') as f:
        config = json.load(f)

    # Fusion de JSON
    def fusionner(base, surcharge):
        résultat = base.copy()
        for k, v in surcharge.items():
            if isinstance(v, dict) and isinstance(résultat.get(k), dict):
                résultat[k] = fusionner(résultat[k], v)
            else:
                résultat[k] = v
        return résultat

    # Pretty print
    print(json.dumps(data, indent=2, ensure_ascii=False, default=str))

    # Extraction de chemins imbriqués
    def extraire(data, *chemin, défaut=None):
        for clé in chemin:
            try:
                data = data[clé]
            except (KeyError, IndexError, TypeError):
                return défaut
        return data

    extraire(data, "utilisateur", "adresse", "ville")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [et]  xml.etree.ElementTree  —  XML stdlib légère                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Parse et génère du XML avec la bibliothèque standard Python
  POURQUOI     : Disponible sans installation, adapté aux XML simples
  CONTEXTE     : Fichiers de config XML, flux RSS/Atom, APIs XML basiques

  ── PARSING ──────────────────────────────────────────────────────────────────────
    import xml.etree.ElementTree as ET

    tree = ET.parse("fichier.xml")               Parse un fichier → ElementTree
    root = tree.getroot()                        Élément racine
    root = ET.fromstring("<root><a>1</a></root>")  Depuis chaîne → Element
    root = ET.fromstringlist(["<root>", "<a>1</a>", "</root>"])
    tree = ET.ElementTree(ET.fromstring(xml_str))

    # XML avec namespaces
    ET.register_namespace('ns', 'http://example.com/ns')
    root = ET.fromstring(xml_avec_ns)

    # Itération
    for enfant in root:                          Enfants directs
        print(enfant.tag, enfant.text, enfant.attrib)

    for elem in root.iter():                     Tous les descendants
        print(elem.tag)

    for elem in root.iter('balise'):             Descendants d'un tag précis
        print(elem.text)

  ── ACCÈS AUX ÉLÉMENTS ───────────────────────────────────────────────────────────
    elem.tag                                     Nom de la balise (str)
    elem.text                                    Texte contenu (avant premier enfant)
    elem.tail                                    Texte après la balise fermante
    elem.attrib                                  Dict des attributs
    elem.attrib.get('id', '')                    Attribut avec défaut
    elem.get('id')                               Raccourci get attribut
    elem.get('id', défaut)                       Avec valeur par défaut
    elem.keys()                                  Noms des attributs
    elem.items()                                 (nom, valeur) des attributs
    elem.set('id', 'val')                        Définir un attribut
    len(elem)                                    Nombre d'enfants directs
    list(elem)                                   Liste des enfants
    elem[0]                                      Premier enfant
    elem[-1]                                     Dernier enfant
    elem[1:3]                                    Slice d'enfants

  ── RECHERCHE (XPATH LIMITÉ) ─────────────────────────────────────────────────────
    root.find('balise')                          Premier enfant de ce tag (direct)
    root.find('a/b')                             Premier b enfant de a
    root.find('.//balise')                       Premier descendant de ce tag
    root.find('.//{ns}balise')                   Avec namespace
    root.find('balise[@attr="val"]')             Avec attribut
    root.find('balise[@attr]')                   Avec attribut présent
    root.find('balise[1]')                       Deuxième balise (1-indexed!)
    root.find('balise[last()]')                  Dernière balise
    root.findall('balise')                       Tous les enfants directs
    root.findall('.//balise')                    Tous les descendants
    root.findall('a/b')                          Tous les b enfants de a
    root.findall('balise[@attr="val"]')          Avec attribut filtré
    root.findtext('balise')                      Texte du premier enfant
    root.findtext('balise', default='')          Avec valeur par défaut
    root.iterfind('balise')                      Générateur find
    root.iter('balise')                          Tous descendants de ce tag
    ET.xpath(...)                                NON DISPONIBLE (utiliser lxml)

  ── MODIFICATION ─────────────────────────────────────────────────────────────────
    elem.append(enfant)                          Ajouter un enfant
    elem.extend([e1, e2])                        Ajouter plusieurs enfants
    elem.insert(0, enfant)                       Insérer à l'index
    elem.remove(enfant)                          Supprimer un enfant
    elem.clear()                                 Vider tag, texte, attribs, enfants
    elem.text = "nouveau texte"
    elem.set('attr', 'valeur')
    parent.append(ET.SubElement(parent, 'tag'))  Ajouter sous-élément

  ── CRÉATION ─────────────────────────────────────────────────────────────────────
    racine = ET.Element('racine')
    enfant = ET.SubElement(racine, 'enfant')
    enfant.text = "contenu"
    enfant.set('id', '1')
    sous = ET.SubElement(enfant, 'sous')
    sous.text = "sous-contenu"
    sous.tail = " texte tail"

    ET.Element('tag', attrib={'id': '1', 'class': 'main'})
    ET.Element('tag', id='1', classe='main')

    # Commentaire et PI
    ET.Comment("Mon commentaire")
    ET.ProcessingInstruction("xml-stylesheet", 'type="text/xsl" href="style.xsl"')

  ── SÉRIALISATION ────────────────────────────────────────────────────────────────
    tree.write("sortie.xml")                     Écriture (UTF-8 défaut)
    tree.write("sortie.xml", encoding='unicode')  Chaîne (pas bytes)
    tree.write("sortie.xml", encoding='utf-8', xml_declaration=True)
    tree.write("sortie.xml", short_empty_elements=True)    <br/> au lieu de <br></br>
    tree.write("sortie.xml", method='xml')       XML (défaut)
    tree.write("sortie.xml", method='html')      HTML
    tree.write("sortie.xml", method='text')      Texte seul
    tree.write("sortie.xml", method='c14n')      Canonicalisation XML

    ET.indent(tree, space='  ')                  Indentation (Python 3.9+)
    ET.indent(tree, space='\t')
    ET.indent(root, space='  ')                  Sur un Element

    ET.tostring(elem)                            Bytes
    ET.tostring(elem, encoding='unicode')        Chaîne
    ET.tostring(elem, encoding='utf-8',
                xml_declaration=True)
    ET.tostring(elem, method='html')
    ET.tostring(elem, short_empty_elements=False)
    ET.tostringlist(elem)                        Liste de fragments

  ── NAMESPACES ───────────────────────────────────────────────────────────────────
    # Dans ElementTree, les tags avec NS ont la forme {uri}local
    elem.tag                                     "{http://example.com}balise"
    ET.register_namespace('ns', 'http://example.com')  Enregistrer préfixe
    ET.register_namespace('', 'http://example.com')    Namespace par défaut
    ET.register_namespace('xsi', 'http://www.w3.org/2001/XMLSchema-instance')

    ns = {'ns': 'http://example.com'}
    root.find('ns:balise', ns)                   Recherche avec namespace
    root.findall('ns:a/ns:b', ns)

  ── ITERPARSING (streaming gros fichiers) ────────────────────────────────────────
    for event, elem in ET.iterparse("gros.xml"):
        if elem.tag == 'item':
            traiter(elem)
            elem.clear()                         Libérer la mémoire

    for event, elem in ET.iterparse("gros.xml",
                                    events=('start', 'end', 'start-ns', 'end-ns')):
        if event == 'end' and elem.tag == 'item':
            traiter(elem)
            elem.clear()

    # events disponibles : 'start', 'end', 'start-ns', 'end-ns', 'comment', 'pi'

  ── XMLPULLPARSER ────────────────────────────────────────────────────────────────
    parser = ET.XMLPullParser(['end'])
    parser.feed(données_bytes)
    for event, elem in parser.read_events():
        print(event, elem.tag)
    parser.close()

  ── EXEMPLES COMPLETS ────────────────────────────────────────────────────────────
    import xml.etree.ElementTree as ET

    # Lire un flux RSS
    tree = ET.parse("feed.rss")
    root = tree.getroot()
    for item in root.findall('.//item'):
        titre = item.findtext('title', '')
        lien  = item.findtext('link', '')
        print(titre, lien)

    # Créer un XML structuré
    racine = ET.Element('catalogue')
    racine.set('version', '1.0')
    ET.SubElement(racine, 'livre', id='1').text = "Python Avancé"
    ET.SubElement(racine, 'livre', id='2').text = "Algorithmique"
    ET.indent(racine, space='  ')
    tree = ET.ElementTree(racine)
    tree.write("catalogue.xml", encoding='unicode', xml_declaration=True)

    # Modifier un XML existant
    tree = ET.parse("config.xml")
    for elem in tree.findall('.//setting[@key="debug"]'):
        elem.set('value', 'true')
    ET.indent(tree, space='  ')
    tree.write("config.xml", encoding='unicode', xml_declaration=True)

    # Streaming grand fichier
    def lire_grand_xml(chemin):
        for _, elem in ET.iterparse(chemin, events=('end',)):
            if elem.tag == 'record':
                yield {c.tag: c.text for c in elem}
                elem.clear()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [xml]  xml.dom.minidom  —  DOM XML stdlib                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Interface DOM (Document Object Model) pour XML
  POURQUOI     : Indentation propre en sortie, navigation bidirectionnelle
  CONTEXTE     : Génération de XML bien formaté, édition fine du DOM

    from xml.dom import minidom

    dom = minidom.parse("fichier.xml")
    dom = minidom.parseString("<root><a>1</a></root>".encode())
    root = dom.documentElement                   Élément racine
    doc = minidom.Document()                     Nouveau document vide

    dom.getElementsByTagName('balise')           NodeList de tous les éléments
    dom.getElementById('mon_id')                 Élément par ID
    elem.getAttribute('attr')                    Valeur d'attribut
    elem.setAttribute('attr', 'valeur')
    elem.hasAttribute('attr')                    True si attribut présent
    elem.firstChild                              Premier enfant
    elem.lastChild                               Dernier enfant
    elem.parentNode                              Nœud parent
    elem.childNodes                              NodeList des enfants
    elem.nextSibling                             Frère suivant
    elem.previousSibling                         Frère précédent
    elem.nodeName                                Nom du nœud
    elem.nodeValue                               Valeur (pour TextNode)
    elem.nodeType                                Type de nœud
    elem.tagName                                 Nom du tag (Element)
    elem.textContent                             Texte concaténé

    # Création
    doc = minidom.Document()
    racine = doc.createElement('racine')
    doc.appendChild(racine)
    enfant = doc.createElement('enfant')
    enfant.setAttribute('id', '1')
    texte = doc.createTextNode('contenu')
    enfant.appendChild(texte)
    racine.appendChild(enfant)
    commentaire = doc.createComment('mon commentaire')
    racine.appendChild(commentaire)
    cdata = doc.createCDATASection('<données>')
    racine.appendChild(cdata)

    # Sérialisation (formatée)
    dom.toprettyxml(indent='  ')                 Chaîne XML indenté
    dom.toprettyxml(indent='\t', newl='\n')
    dom.toprettyxml(indent='  ', encoding='utf-8')  Bytes
    dom.toxml()                                  Sans indentation
    dom.toxml(encoding='utf-8')                  Bytes
    dom.writexml(fichier, indent='', addindent='  ', newl='\n')

    # Suppression des lignes vides (toprettyxml en crée)
    import re
    xml_prop = re.sub(r'\n\s*\n', '\n', dom.toprettyxml(indent='  '))

    minidom.Node.ELEMENT_NODE       = 1
    minidom.Node.TEXT_NODE          = 3
    minidom.Node.CDATA_SECTION_NODE = 4
    minidom.Node.COMMENT_NODE       = 8
    minidom.Node.DOCUMENT_NODE      = 9


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [xml]  xml.sax  —  SAX (événementiel, streaming)                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Parser SAX événementiel, très faible empreinte mémoire
  POURQUOI     : Traiter des fichiers XML gigantesques en streaming
  CONTEXTE     : Fichiers XML > 1 Go, transformations à la volée

    import xml.sax
    import xml.sax.handler

    class MonHandler(xml.sax.ContentHandler):
        def startDocument(self):                 Début du document
            pass
        def endDocument(self):                   Fin du document
            pass
        def startElement(self, name, attrs):     Ouverture d'un tag
            print(f"<{name}> {dict(attrs)}")
        def endElement(self, name):              Fermeture d'un tag
            pass
        def characters(self, content):          Contenu texte
            pass
        def startPrefixMapping(self, prefix, uri)  Début NS
        def endPrefixMapping(self, prefix)       Fin NS
        def processingInstruction(self, target, data)
        def ignorableWhitespace(self, whitespace)
        def skippedEntity(self, name)

    handler = MonHandler()
    xml.sax.parse("fichier.xml", handler)
    xml.sax.parseString(xml_bytes, handler)

    # Avec XMLReader pour options
    parser = xml.sax.make_parser()
    parser.setContentHandler(handler)
    parser.setFeature(xml.sax.handler.feature_namespaces, True)
    parser.parse("fichier.xml")

    xml.sax.handler.feature_namespaces           Activer namespaces
    xml.sax.handler.feature_validation           Valider DTD
    xml.sax.handler.feature_external_ges         Entités générales externes


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [lx]  lxml.etree  —  XML haute performance avec XPath complet                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Bibliothèque XML/HTML la plus puissante et rapide pour Python
  POURQUOI     : XPath 1.0 complet, XSLT, validation DTD/Schema, HUGE fichiers
  CONTEXTE     : Scraping, transformation, validation, traitement XML professionnel
  INSTALL      : pip install lxml

  ── PARSING ──────────────────────────────────────────────────────────────────────
    from lxml import etree

    # Depuis fichier
    tree = etree.parse("fichier.xml")
    root = tree.getroot()

    # Depuis chaîne / bytes
    root = etree.fromstring(b"<root><a>1</a></root>")
    root = etree.fromstring("<root/>".encode())
    tree = etree.parse(io.BytesIO(xml_bytes))

    # Depuis URL (nécessite lxml[html])
    tree = etree.parse("http://example.com/feed.xml")

    # Options du parser
    parser = etree.XMLParser(
        remove_blank_text=True,                  Supprimer espaces insignifiants
        remove_comments=True,                    Supprimer les commentaires
        remove_pis=True,                         Supprimer les instructions de traitement
        resolve_entities=True,                   Résoudre les entités XML
        load_dtd=True,                           Charger la DTD
        no_network=True,                         Pas d'accès réseau (sécurité)
        ns_clean=True,                           Nettoyer les namespaces inutilisés
        recover=True,                            Mode récupération sur XML malformé
        encoding='utf-8',                        Encodage explicite
        huge_tree=True,                          Autoriser très grands arbres
        collect_ids=True,                        Collecter les IDs
        schema=schéma,                           Validation à la volée
    )
    tree = etree.parse("fichier.xml", parser)
    root = etree.fromstring(xml_bytes, parser)

  ── ACCÈS AUX ÉLÉMENTS ───────────────────────────────────────────────────────────
    elem.tag                                     Nom de la balise
    elem.text                                    Texte direct
    elem.tail                                    Texte après la balise fermante
    elem.attrib                                  Dict des attributs
    elem.get('attr')                             Valeur d'attribut
    elem.get('attr', défaut)                     Avec valeur par défaut
    elem.set('attr', 'val')                      Définir un attribut
    elem.keys()                                  Noms des attributs
    elem.values()                                Valeurs des attributs
    elem.items()                                 (nom, valeur) des attributs
    elem.nsmap                                   Dict {préfixe: URI} des namespaces
    elem.prefix                                  Préfixe du namespace
    elem.sourceline                              Numéro de ligne dans la source
    len(elem)                                    Nombre d'enfants
    list(elem)                                   Liste des enfants
    elem[0]                                      Premier enfant
    elem[-1]                                     Dernier enfant
    elem[1:3]                                    Slice
    elem.getparent()                             Élément parent
    elem.getprevious()                           Frère précédent
    elem.getnext()                               Frère suivant
    elem.getroottree()                           Objet ElementTree racine
    elem.getroot()                               Racine depuis ElementTree
    elem.getchildren()                           Liste des enfants (déprécié → list())
    tree.getpath(elem)                           Chemin XPath vers cet élément
    tree.getelementpath(elem)                    Chemin element (avec namespaces)
    elem.base                                    URL de base de l'élément

  ── XPATH COMPLET ────────────────────────────────────────────────────────────────
    root.xpath('//balise')                       Tous les éléments de ce tag
    root.xpath('/root/enfant')                   Chemin absolu
    root.xpath('enfant')                         Enfants directs
    root.xpath('.//balise')                      Descendants
    root.xpath('//balise/@attr')                 Valeurs d'attribut
    root.xpath('//balise/text()')                Textes
    root.xpath('//balise[@attr]')                Avec attribut présent
    root.xpath('//balise[@attr="val"]')          Valeur exacte
    root.xpath('//balise[@attr!="val"]')         Différent de
    root.xpath('//balise[contains(@attr,"val")]') Contient
    root.xpath('//balise[starts-with(@attr,"v")]') Commence par
    root.xpath('//b[not(@attr)]')                Sans attribut
    root.xpath('//b[position()=1]')              Premier
    root.xpath('//b[last()]')                    Dernier
    root.xpath('//b[position() <= 3]')           3 premiers
    root.xpath('count(//balise)')                Compter
    root.xpath('//b[count(enfant) > 0]')         Avec enfants
    root.xpath('normalize-space(//titre/text())') Normaliser espaces
    root.xpath('string(//titre)')                Texte concaténé
    root.xpath('//b | //c')                      Union
    root.xpath('//b/ancestor::a')                Ancêtres
    root.xpath('//b/following-sibling::c')       Frères suivants
    root.xpath('//b/preceding-sibling::c')       Frères précédents
    root.xpath('//b/descendant::c')              Descendants
    root.xpath('//b/..')                         Parent
    root.xpath('sum(//prix/text())')             Somme

    # XPath avec namespaces
    ns = {'ns': 'http://example.com', 'xs': 'http://www.w3.org/2001/XMLSchema'}
    root.xpath('//ns:balise', namespaces=ns)
    root.xpath('//ns:a/ns:b/@attr', namespaces=ns)

    # XPath avec variables
    root.xpath('//balise[@id=$id]', id='42')
    root.xpath('//b[text()=$val]', val='contenu')

    # XPathEvaluator (plus efficace pour requêtes répétées)
    evaluator = etree.XPathEvaluator(root)
    evaluator('//balise')
    evaluator('//balise[@id=$id]', id='42')
    evaluator = etree.XPathEvaluator(root, namespaces=ns)

    # Compiler une expression XPath (performance)
    expr = etree.XPath('//balise')
    résultats = expr(root)
    expr = etree.XPath('//balise[@id=$id]')
    résultats = expr(root, id='42')
    expr = etree.XPath('count(//b)', smart_strings=False)

  ── MODIFICATION ─────────────────────────────────────────────────────────────────
    parent.append(enfant)                        Ajouter un enfant
    parent.insert(0, enfant)                     Insérer à l'index
    parent.remove(enfant)                        Supprimer
    parent.replace(ancien, nouveau)              Remplacer
    parent.extend([e1, e2])                      Ajouter plusieurs
    elem.clear()                                 Vider
    etree.strip_elements(root, 'balise')         Supprimer tous les éléments de ce tag
    etree.strip_elements(root, '{*}balise')      Supprimer avec tout NS
    etree.strip_attributes(root, 'attr')         Supprimer un attribut partout
    etree.cleanup_namespaces(root)               Nettoyer NS inutilisés
    etree.strip_tags(root, 'b', 'i')             Supprimer tags mais garder texte

  ── CRÉATION ─────────────────────────────────────────────────────────────────────
    racine = etree.Element('racine')
    racine = etree.Element('racine', attrib={'id': '1'})
    racine = etree.Element('{http://ns.example.com}racine')  Avec namespace
    enfant = etree.SubElement(racine, 'enfant')
    enfant = etree.SubElement(racine, 'enfant', id='1', class_='main')
    commentaire = etree.Comment("Mon commentaire")
    pi = etree.ProcessingInstruction("stylesheet", 'href="style.xsl"')
    cdata = etree.CDATA("<données non parsées>")
    elem.text = cdata

    # Builder (API fluide)
    from lxml.builder import E
    page = E.html(
        E.head(E.title("Ma Page")),
        E.body(
            E.h1("Titre", id="titre"),
            E.p("Paragraphe", class_="intro"),
            E.ul(
                E.li("Item 1"),
                E.li("Item 2"),
            ),
        ),
    )

    from lxml.builder import ElementMaker
    F = ElementMaker(namespace='http://ns.example.com', nsmap={'ns': 'http://ns.example.com'})
    doc = F.root(F.child("contenu"))

  ── SÉRIALISATION ────────────────────────────────────────────────────────────────
    etree.tostring(elem)                         Bytes (non indenté)
    etree.tostring(elem, encoding='unicode')     Chaîne
    etree.tostring(elem, pretty_print=True)      Indenté
    etree.tostring(elem, xml_declaration=True,
                   encoding='utf-8')             Avec déclaration XML
    etree.tostring(elem, method='xml')           XML (défaut)
    etree.tostring(elem, method='html')          HTML (balises vides sans /)
    etree.tostring(elem, method='text')          Texte seul
    etree.tostring(elem, method='c14n')          Canonicalisation C14N
    etree.tostring(elem, method='c14n2')         C14N version 2
    etree.tostring(elem, with_tail=False)        Sans texte tail
    etree.tostring(elem, exclusive=True)         C14N exclusif
    etree.tostring(elem,
        with_comments=True)                      Inclure commentaires
    etree.tostring(elem, standalone=True)        standalone="yes"
    etree.tostring(elem, doctype='<!DOCTYPE html>')  DocType
    etree.tostring(elem, compression=9)          Compression zlib

    tree.write("sortie.xml")
    tree.write("sortie.xml", pretty_print=True)
    tree.write("sortie.xml", encoding='utf-8', xml_declaration=True)
    tree.write(fichier_objet, pretty_print=True)
    tree.write("sortie.xml", compression=9)     Fichier .gz si compression

  ── NAMESPACES ───────────────────────────────────────────────────────────────────
    # Définir avec nsmap
    NS = 'http://example.com/ns'
    racine = etree.Element(f'{{{NS}}}racine',
                           nsmap={'ns': NS, None: 'http://default.com'})
    enfant = etree.SubElement(racine, f'{{{NS}}}enfant')

    etree.QName('http://example.com', 'balise')  QName complet
    etree.QName('{http://example.com}balise')
    etree.QName(elem)                            QName d'un élément
    qname.localname                              Partie locale
    qname.namespace                              URI du namespace
    qname.text                                   "{uri}local"

    etree.cleanup_namespaces(root)               Supprimer NS non utilisés

  ── XSLT ─────────────────────────────────────────────────────────────────────────
    xslt_tree = etree.parse("style.xslt")
    transform = etree.XSLT(xslt_tree)
    résultat = transform(source_tree)
    résultat = transform(source_tree,
                         param=etree.XSLT.strparam("valeur"))
    str(résultat)                                Résultat en chaîne
    résultat.getroot()                           ElementTree résultat
    transform.error_log                          Journal des erreurs XSLT
    etree.tostring(résultat)                     Bytes du résultat

  ── VALIDATION ───────────────────────────────────────────────────────────────────
    # DTD
    dtd = etree.DTD("fichier.dtd")
    dtd = etree.DTD(io.StringIO(dtd_string))
    dtd.validate(root)                           True / False
    dtd.error_log                                Erreurs de validation

    # XML Schema (XSD)
    schema_doc = etree.parse("schema.xsd")
    schema = etree.XMLSchema(schema_doc)
    schema.validate(root)                        True / False
    schema.error_log                             Erreurs
    schema.assertValid(root)                     Lève DocumentInvalid si invalide
    try:
        schema.assertValid(doc)
    except etree.DocumentInvalid as e:
        print(e.error_log)

    # RelaxNG
    relaxng_doc = etree.parse("schema.rng")
    relaxng = etree.RelaxNG(relaxng_doc)
    relaxng.validate(root)
    relaxng.assertValid(root)
    relaxng.error_log

    # Schematron
    from lxml.isoschematron import Schematron
    schema = Schematron(etree.parse("schema.sch"))
    schema.validate(root)

  ── INCREMENTAL PARSING ──────────────────────────────────────────────────────────
    # iterparse (streaming, faible mémoire)
    for event, elem in etree.iterparse("gros.xml"):
        if elem.tag == 'item':
            traiter(elem)
            elem.clear()                         Libérer mémoire
            while elem.getprevious() is not None:
                del elem.getparent()[0]

    for event, elem in etree.iterparse("gros.xml",
                                       events=('start', 'end')):
        pass

    for event, elem in etree.iterparse("gros.xml",
                                       tag='item'):                   Filtrer par tag
        traiter(elem)
        elem.clear()

    for event, elem in etree.iterparse("gros.xml",
                                       tag='{http://ns}item',
                                       events=('end',)):
        pass

    # iterwalk (sur un arbre en mémoire)
    for event, elem in etree.iterwalk(root, events=('start', 'end')):
        if event == 'end' and elem.tag == 'item':
            traiter(elem)

    # XMLPullParser
    parser = etree.XMLPullParser(events=('end',))
    parser.feed(données_fragment)
    for event, elem in parser.read_events():
        pass
    tree = parser.close()

  ── OBJECTIFY (XML → objets Python) ──────────────────────────────────────────────
    from lxml import objectify

    root = objectify.parse("fichier.xml").getroot()
    root.enfant                                  Accès attribut-like
    root.enfant[0]                               Si plusieurs
    root.enfant.text                             Texte
    root.enfant.pyval                            Valeur Python (int, float, str...)
    root.get('attr')                             Attribut XML
    objectify.deannotate(root)                   Supprimer annotations py:type
    etree.cleanup_namespaces(root)

  ── CSSELECT (sélecteurs CSS) ────────────────────────────────────────────────────
    # pip install cssselect
    from lxml.cssselect import CSSSelector

    sel = CSSSelector('div.article > p')
    sel = CSSSelector('a[href^="https"]')
    sel = CSSSelector('ul li:first-child')
    éléments = sel(root)
    éléments = root.cssselect('div.article')     Raccourci (si cssselect installé)

  ── EXEMPLES COMPLETS ────────────────────────────────────────────────────────────
    from lxml import etree

    # Parser avec récupération (XML malformé)
    parser = etree.XMLParser(recover=True, remove_blank_text=True)
    root = etree.fromstring(xml_malformé, parser)

    # XPath complexe
    ns = {'atom': 'http://www.w3.org/2005/Atom'}
    tree = etree.parse("feed.atom")
    entrées = tree.xpath('//atom:entry', namespaces=ns)
    for entrée in entrées:
        titre = entrée.findtext('{http://www.w3.org/2005/Atom}title')
        lien  = entrée.xpath('atom:link/@href', namespaces=ns)[0]
        print(titre, lien)

    # Transformation XSLT
    xslt = etree.parse("style.xslt")
    transform = etree.XSLT(xslt)
    résultat = transform(etree.parse("données.xml"))
    with open("sortie.html", 'wb') as f:
        f.write(bytes(résultat))

    # Validation XSD + rapport d'erreurs
    schema = etree.XMLSchema(etree.parse("schema.xsd"))
    doc = etree.parse("données.xml")
    if not schema.validate(doc):
        for err in schema.error_log:
            print(f"Ligne {err.line}: {err.message}")

    # Streaming grand fichier avec accumulation
    résultats = []
    context = etree.iterparse("gros.xml", events=('end',), tag='produit')
    for _, elem in context:
        résultats.append({
            'id': elem.get('id'),
            'nom': elem.findtext('nom', ''),
            'prix': float(elem.findtext('prix', '0')),
        })
        elem.clear()
    print(f"{len(résultats)} produits lus")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [lx]  lxml.html  —  Parsing HTML                                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Parse du HTML (même malformé) avec la puissance de lxml
  POURQUOI     : Scraping web, extraction de données, nettoyage de HTML
  CONTEXTE     : Web scraping, transformation HTML, sanitisation

  ── PARSING HTML ─────────────────────────────────────────────────────────────────
    from lxml import html

    root = html.fromstring("<html><body><p>Bonjour</p></body></html>")
    doc = html.document_fromstring(contenu_html)  Document complet (ajoute html/body)
    frag = html.fragment_fromstring("<p>paragraphe</p>")  Fragment
    frags = html.fragments_fromstring("<p>a</p><p>b</p>")  Plusieurs fragments
    tree = html.parse("fichier.html")
    tree = html.parse("http://example.com")       Depuis URL
    tree = html.parse(io.BytesIO(html_bytes))

    # Parser avec options
    parser = html.HTMLParser(encoding='utf-8',
                             remove_comments=True,
                             remove_blank_text=True,
                             no_network=True)
    root = html.fromstring(contenu, parser=parser)

    # Depuis requests
    import requests
    from lxml import html
    resp = requests.get("https://example.com")
    root = html.fromstring(resp.content)
    root.make_links_absolute("https://example.com")   Rendre les liens absolus

  ── NAVIGATION HTML ──────────────────────────────────────────────────────────────
    root.cssselect('div.article')                Sélecteurs CSS
    root.cssselect('a[href]')
    root.cssselect('ul > li:first-child')
    root.cssselect('#mon-id')
    root.cssselect('.ma-classe')
    root.xpath('//div[@class="article"]')
    root.xpath('//a/@href')
    root.text_content()                          Tout le texte (sans balises)
    elem.text_content()                          Texte de l'élément
    elem.get('href')                             Attribut href
    elem.get('class')                            Attribut class
    elem.classes                                 Set des classes CSS
    'ma-classe' in elem.classes                  Test de classe
    elem.classes.add('nouvelle')
    elem.classes.discard('ancienne')

  ── LIENS ────────────────────────────────────────────────────────────────────────
    root.make_links_absolute("https://base.com")
    root.resolve_base_href()
    for elem, attr, lien, pos in root.iterlinks():
        print(lien)
    root.rewrite_links(lambda url: url.replace('http://', 'https://'))

  ── FORMULAIRES ──────────────────────────────────────────────────────────────────
    forms = root.forms                           Liste des formulaires
    form = forms[0]
    form.action                                  URL d'action
    form.method                                  GET / POST
    form.fields                                  Dict des champs
    form.inputs                                  Éléments input
    form.fields['username'] = 'user'
    form.fields['password'] = 'pass'

  ── NETTOYAGE / SÉCURITÉ ─────────────────────────────────────────────────────────
    from lxml.html.clean import Cleaner, clean_html

    clean_html(html_str)                         Nettoyage rapide
    cleaner = Cleaner(
        tags=['script', 'style'],                Tags à supprimer
        attributes={'*': ['onclick', 'onload']}, Attributs à supprimer
        scripts=True,                            Supprimer <script>
        javascript=True,                         Supprimer JS dans href
        comments=True,                           Supprimer commentaires
        links=True,                              Supprimer <link>
        meta=True,                               Supprimer <meta>
        page_structure=False,                    Garder html/head/body
        processing_instructions=True,
        embedded=True,                           Supprimer flash/media
        frames=True,                             Supprimer frames
        forms=True,                              Supprimer formulaires
        annoying_tags=True,                      Supprimer blink/marquee
        remove_tags=['span', 'div'],             Tags à supprimer (garder contenu)
        kill_tags=['script'],                    Tags à tuer (avec contenu)
        allow_tags=['p', 'a', 'b', 'i'],         Tags autorisés seulement
        safe_attrs_only=True,                    Attributs sécurisés seulement
        safe_attrs={'href', 'src', 'class'},
        host_whitelist=['example.com'],          Hosts autorisés pour liens
        whitelist_tags={'iframe', 'embed'},      Tags whitelist
    )
    html_propre = cleaner.clean_html(html_str)

  ── SÉRIALISATION HTML ────────────────────────────────────────────────────────────
    html.tostring(elem)                          Bytes HTML
    html.tostring(elem, encoding='unicode')      Chaîne
    html.tostring(elem, pretty_print=True)       Indenté
    html.tostring(elem, method='html')           Mode HTML (défaut)
    html.tostring(elem, include_meta_content_type=True)  Ajouter <meta charset>
    html.tostring(doc, full_document=True)       Document complet
    html.open_in_browser(elem)                   Ouvrir dans le navigateur

  ── EXEMPLES ─────────────────────────────────────────────────────────────────────
    from lxml import html
    import requests

    # Scraping basique
    resp = requests.get("https://example.com")
    root = html.fromstring(resp.content)
    root.make_links_absolute("https://example.com")
    liens = root.cssselect('a.article-link')
    for lien in liens:
        print(lien.get('href'), lien.text_content().strip())

    # Extraction de tableau HTML
    tableau = root.cssselect('table.données')[0]
    en_têtes = [th.text_content().strip()
                for th in tableau.cssselect('th')]
    lignes = []
    for tr in tableau.cssselect('tr')[1:]:
        cellules = [td.text_content().strip()
                    for td in tr.cssselect('td')]
        if cellules:
            lignes.append(dict(zip(en_têtes, cellules)))


========================================================================================
  RÉCAPITULATIF — CHOISIR LE BON OUTIL
========================================================================================

  ── CSV ───────────────────────────────────────────────────────────────────────────
  BESOIN                              OUTIL
  ─────────────────────────────────────────────────────────────────────────────────
  Lire CSV basique                    csv.reader
  Lire CSV → dicts                    csv.DictReader
  Écrire CSV depuis dicts             csv.DictWriter
  Détecter le dialecte automatique    csv.Sniffer
  Transformer CSV massif              csv.reader + generator
  Intégration pandas                  pd.read_csv() / df.to_csv()
  Encodage Windows (BOM)              encoding='utf-8-sig'
  CSV en mémoire                      io.StringIO + csv.writer

  ── JSON ──────────────────────────────────────────────────────────────────────────
  BESOIN                              OUTIL
  ─────────────────────────────────────────────────────────────────────────────────
  JSON standard                       json.loads / json.dumps
  Types custom (datetime, Decimal…)   json.JSONEncoder.default()
  Performance maximale                orjson (5-10x plus rapide)
  JSON5 (commentaires, souple)        json5
  Validation de schéma                jsonschema
  JSON Lines (.jsonl)                 json.loads() par ligne
  Fusion profonde de dicts JSON       récursion personnalisée

  ── XML ───────────────────────────────────────────────────────────────────────────
  BESOIN                              OUTIL         NOTES
  ─────────────────────────────────────────────────────────────────────────────────
  XML simple, stdlib                  ET (ElementTree)  XPath limité, pas XSLT
  XML professionnel, XPath complet    lxml.etree    XPath 1.0, XSLT, validation
  XML malformé, récupération          lxml (recover=True)
  HTML (même malformé)                lxml.html     Meilleur que html.parser
  Scraping web                        lxml.html + cssselect
  Grand fichier XML (>100 Mo)         iterparse (ET ou lxml)
  Validation DTD/XSD/RelaxNG          lxml uniquement
  Transformation XSLT                 lxml uniquement
  Output formaté (pretty print)       lxml pretty_print=True / minidom.toprettyxml
  Navigation bidirectionnelle DOM     minidom ou lxml (getparent/getnext)
  XML → objets Python                 lxml.objectify
  SAX streaming minimal               xml.sax

  ── RÈGLES D'OR ───────────────────────────────────────────────────────────────────
  ✓  CSV : toujours newline='' à l'ouverture du fichier
  ✓  CSV : encoding='utf-8-sig' pour compatibilité Excel Windows
  ✓  JSON : ensure_ascii=False + encoding='utf-8' pour Unicode correct
  ✓  JSON : utiliser default=str comme fallback pour les types inconnus
  ✓  JSON : ne jamais eval() du JSON — toujours json.loads()
  ✓  XML  : toujours libérer elem.clear() après iterparse (mémoire)
  ✓  XML  : lxml recover=True pour HTML ou XML potentiellement malformé
  ✓  XML  : nettoyer le HTML avec lxml Cleaner avant affichage (XSS)
  ✓  XML  : utiliser etree.XPath() compilé pour requêtes répétées
  ✗  XML  : ne jamais parser du XML non contrôlé sans no_network=True (XXE)
  ✗  XML  : éviter xml.etree sur gros fichiers sans iterparse
  ✗  CSV  : ne pas utiliser newline='\n' explicite (géré par Python)
  ✗  JSON : ne pas stocker de bytes bruts (base64.b64encode().decode() à la place)

========================================================================================
```
