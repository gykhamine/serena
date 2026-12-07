```text
========================================================================================
  BIBLE PANDAS — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [pd] = pandas | [df] = DataFrame | [s] = Series
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [pd] Lecture de fichiers — read_*
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Charge des données depuis des fichiers ou sources externes en DataFrame
  POURQUOI     : Point d'entrée principal de pandas. Supporte des dizaines de formats.
  CONTEXTE     : Import de données, ETL, pipelines de traitement.

 ── CSV / TEXTE ───────────────────────────────────────────────────────────────────
 FONCTIONS PRINCIPALES :
   pd.read_csv("f.csv")                         Lit un fichier CSV
   pd.read_csv("f.csv", sep=";")                Séparateur personnalisé
   pd.read_csv("f.csv", sep="\t")               Séparateur tabulation
   pd.read_csv("f.csv", delimiter="|")          Alias de sep
   pd.read_csv("f.csv", header=None)            Sans ligne d'en-tête
   pd.read_csv("f.csv", header=0)               En-tête à la ligne 0 (défaut)
   pd.read_csv("f.csv", header=[0,1])           En-tête multi-niveaux (MultiIndex)
   pd.read_csv("f.csv", names=["a","b"])        Noms de colonnes personnalisés
   pd.read_csv("f.csv", index_col=0)            Première colonne comme index
   pd.read_csv("f.csv", index_col="col")        Colonne nommée comme index
   pd.read_csv("f.csv", index_col=[0,1])        Multi-index depuis colonnes
   pd.read_csv("f.csv", usecols=["a","b"])      Colonnes spécifiques seulement
   pd.read_csv("f.csv", usecols=[0,2])          Colonnes par position
   pd.read_csv("f.csv", usecols=lambda c: c.startswith("val")) Par condition
   pd.read_csv("f.csv", dtype={"col": int})     Types forcés
   pd.read_csv("f.csv", dtype=str)              Tout lire en chaîne
   pd.read_csv("f.csv", nrows=100)              Lit seulement N lignes
   pd.read_csv("f.csv", skiprows=5)             Saute les N premières lignes
   pd.read_csv("f.csv", skiprows=[1,3,5])       Saute des lignes spécifiques
   pd.read_csv("f.csv", skiprows=lambda i: i%2) Saute une ligne sur deux
   pd.read_csv("f.csv", skipfooter=2)           Saute les N dernières lignes
   pd.read_csv("f.csv", chunksize=1000)         Lit par chunks (gros fichiers)
   pd.read_csv("f.csv", compression="gzip")     Lit un fichier .gz compressé
   pd.read_csv("f.csv", compression="zip")      Lit un fichier .zip
   pd.read_csv("f.csv", compression="bz2")      Lit un fichier .bz2
   pd.read_csv("f.csv", compression="xz")       Lit un fichier .xz
   pd.read_csv("f.csv", compression="zstd")     Lit un fichier .zst
   pd.read_csv("f.csv", encoding="utf-8")       Encodage UTF-8
   pd.read_csv("f.csv", encoding="latin-1")     Encodage latin-1 / ISO-8859-1
   pd.read_csv("f.csv", encoding="utf-8-sig")   UTF-8 avec BOM (fichiers Windows)
   pd.read_csv("f.csv", encoding_errors="replace") Remplace les erreurs d'encodage
   pd.read_csv("f.csv", na_values=["N/A","-"]) Valeurs considérées comme NaN
   pd.read_csv("f.csv", keep_default_na=False) Ne pas inférer les NaN par défaut
   pd.read_csv("f.csv", parse_dates=["date"])   Parse une colonne en datetime
   pd.read_csv("f.csv", parse_dates=[["d","h"]]) Combine colonnes date + heure
   pd.read_csv("f.csv", dayfirst=True)          Format JJ/MM/AAAA
   pd.read_csv("f.csv", on_bad_lines="skip")    Ignore les lignes malformées
   pd.read_csv("f.csv", on_bad_lines="warn")    Avertit sur les lignes malformées
   pd.read_csv("f.csv", comment="#")            Ignore les lignes de commentaires
   pd.read_csv("f.csv", thousands=",")          Séparateur de milliers
   pd.read_csv("f.csv", decimal=",")            Séparateur décimal (ex: français)
   pd.read_csv("f.csv", quotechar='"')          Caractère de citation
   pd.read_csv("f.csv", escapechar="\\")        Caractère d'échappement
   pd.read_csv("f.csv", quoting=0)              Mode citation (0=MINIMAL)
   pd.read_csv("f.csv", doublequote=True)       Double quote comme échappement
   pd.read_csv("f.csv", low_memory=False)       Désactive inférence de type mixte
   pd.read_csv("f.csv", memory_map=True)        Utilise memory-mapped I/O
   pd.read_csv("f.csv", float_precision="high") Précision flottante haute
   pd.read_csv("f.csv", true_values=["oui"])    Valeurs interprétées comme True
   pd.read_csv("f.csv", false_values=["non"])   Valeurs interprétées comme False
   pd.read_csv("f.csv", verbose=True)           Affiche les infos de lecture
   pd.read_csv(io.StringIO(texte))              Lit depuis une chaîne en mémoire
   pd.read_csv(io.BytesIO(bytes_data))          Lit depuis des bytes en mémoire
   pd.read_csv(url)                             Lit depuis une URL HTTP/FTP/S3
   pd.read_table("f.tsv")                       Lit un fichier délimité (sep=\t)
   pd.read_table("f.txt", sep="\s+")            Séparateur espace(s)
   pd.read_fwf("f.txt")                         Lit un fichier à largeur de colonnes fixe
   pd.read_fwf("f.txt", widths=[10,5,8])        Largeurs de colonnes spécifiées
   pd.read_fwf("f.txt", colspecs=[(0,10),(10,15)]) Positions de colonnes
   pd.read_clipboard()                          Lit depuis le presse-papiers
   pd.read_clipboard(sep="\s+")                 Presse-papiers avec séparateur


                                                                                    bible_pandas_exhaustive — page 1/20

── EXCEL ──────────────────────────────────────────────────────────────────────────
  pd.read_excel("f.xlsx")                      Lit la première feuille
  pd.read_excel("f.xlsx", sheet_name="Sheet1") Feuille par nom
  pd.read_excel("f.xlsx", sheet_name=0)        Feuille par index (0 = première)
  pd.read_excel("f.xlsx", sheet_name=2)        Troisième feuille
  pd.read_excel("f.xlsx", sheet_name=[0,1])    Plusieurs feuilles → dict de df
  pd.read_excel("f.xlsx", sheet_name=["A","B"]) Feuilles par nom → dict de df
  pd.read_excel("f.xlsx", sheet_name=None)     Toutes les feuilles → dict de df
  pd.read_excel("f.xlsx", header=0)            Ligne d'en-tête (défaut=0)
  pd.read_excel("f.xlsx", header=None)         Sans en-tête
  pd.read_excel("f.xlsx", header=[0,1])        En-tête multi-niveaux (MultiIndex)
  pd.read_excel("f.xlsx", index_col=0)         Première colonne comme index
  pd.read_excel("f.xlsx", index_col=[0,1])     Multi-index depuis colonnes
  pd.read_excel("f.xlsx", usecols="A:D")       Colonnes A à D (notation Excel)
  pd.read_excel("f.xlsx", usecols="A,C,E")     Colonnes spécifiques (notation Excel)
  pd.read_excel("f.xlsx", usecols=[0,2,4])     Colonnes par index
  pd.read_excel("f.xlsx", usecols=["Nom","Age"]) Colonnes par nom
  pd.read_excel("f.xlsx", nrows=100)           Lit seulement N lignes
  pd.read_excel("f.xlsx", skiprows=2)          Saute les N premières lignes
  pd.read_excel("f.xlsx", skiprows=[1,3])      Saute des lignes spécifiques
  pd.read_excel("f.xlsx", skipfooter=1)        Saute les N dernières lignes
  pd.read_excel("f.xlsx", dtype={"col": str}) Forcer le type d'une colonne
  pd.read_excel("f.xlsx", dtype=str)           Tout lire en chaîne
  pd.read_excel("f.xlsx", na_values=["N/A"])   Valeurs NaN personnalisées
  pd.read_excel("f.xlsx", keep_default_na=False) Ne pas inférer NaN
  pd.read_excel("f.xlsx", parse_dates=["date"]) Convertit une colonne en datetime
  pd.read_excel("f.xlsx", parse_dates=[["d","h"]]) Combine colonnes date + heure
  pd.read_excel("f.xlsx", thousands=",")       Séparateur de milliers
  pd.read_excel("f.xlsx", decimal=",")         Séparateur décimal
  pd.read_excel("f.xlsx", true_values=["oui"]) Valeurs interprétées comme True
  pd.read_excel("f.xlsx", false_values=["non"]) Valeurs interprétées comme False
  pd.read_excel("f.xlsx", comment="#")         Ignore les lignes de commentaires
  pd.read_excel("f.xlsx", names=["a","b"])     Renomme les colonnes à la lecture
  pd.read_excel("f.xlsx", converters={"col": str.strip}) Convertisseurs par colonne
  pd.read_excel("f.xlsx", verbose=True)        Affiche infos de lecture
EXEMPLES (EXCEL) :
  # Lire une seule feuille
  df = pd.read_excel("rapport.xlsx", sheet_name="Ventes", usecols="A:D")
  # Lire toutes les feuilles dans un dict
  dfs = pd.read_excel("rapport.xlsx", sheet_name=None)
  df_ventes   = dfs["Ventes"]
  df_clients = dfs["Clients"]
  # Fusionner toutes les feuilles en un seul DataFrame
  dfs = pd.read_excel("rapport.xlsx", sheet_name=None)
  df_all = pd.concat(dfs.values(), ignore_index=True)
  # Lire plusieurs feuilles nommées
  dfs = pd.read_excel("rapport.xlsx", sheet_name=["Jan","Fév","Mar"])
  df_q1 = pd.concat(dfs.values(), ignore_index=True)
  # En-tête multi-niveaux
  df = pd.read_excel("rapport.xlsx", header=[0,1]) # MultiIndex de colonnes

── JSON ───────────────────────────────────────────────────────────────────────────
  pd.read_json("f.json")                       Lit un fichier JSON
  pd.read_json("f.json", orient="records")     Liste d'objets [{"a":1},{"a":2}]
  pd.read_json("f.json", orient="index")       Dict de dicts {"0":{"a":1}}
  pd.read_json("f.json", orient="columns")     Dict de colonnes {"a":{"0":1}}
  pd.read_json("f.json", orient="values")      Tableau de valeurs [[1,2],[3,4]]
  pd.read_json("f.json", orient="split")       Dict avec keys/index/data
  pd.read_json("f.json", orient="table")       Format JSON Table Schema
  pd.read_json("f.json", lines=True)           Lit le format JSONL (une ligne = un objet)
  pd.read_json("f.json", dtype={"col": str})   Types forcés
  pd.read_json("f.json", encoding="utf-8")     Encodage spécifique
  pd.read_json("f.json", chunksize=1000)       Lit par chunks (avec lines=True)
  pd.read_json("f.json", nrows=100)            Lit N lignes (avec lines=True)
  pd.read_json("f.json", convert_dates=True)   Convertit les dates automatiquement
  pd.read_json("f.json", convert_dates=["date"]) Convertit colonnes spécifiques
  pd.read_json("f.json", keep_default_dates=False) Désactive la conversion auto
  pd.read_json("f.json", precise_float=True)   Précision flottante maximale
  pd.read_json(url)                            Lit depuis une URL
  pd.json_normalize(data)                      Normalise un JSON imbriqué en df
  pd.json_normalize(data, record_path="items") Normalise un sous-champ liste
  pd.json_normalize(data, meta=["id","date"]) Conserve des champs meta
  pd.json_normalize(data, max_level=2)         Profondeur maximale d'expansion
  pd.json_normalize(data, sep=".")             Séparateur pour les clés imbriquées


                                                                                  bible_pandas_exhaustive — page 2/20

 ── PARQUET ────────────────────────────────────────────────────────────────────────
   pd.read_parquet("f.parquet")                 Lit un fichier Parquet
   pd.read_parquet("f.parquet", columns=["a"]) Colonnes spécifiques seulement
   pd.read_parquet("f.parquet", filters=...)    Filtre lors de la lecture (pushdown)
   pd.read_parquet("dossier/")                  Lit un dossier Parquet partitionné
   pd.read_parquet("f.parquet", dtype_backend="numpy_nullable") Types nullable
   pd.read_parquet("f.parquet", dtype_backend="pyarrow") Types PyArrow

 ── FEATHER ────────────────────────────────────────────────────────────────────────
   pd.read_feather("f.feather")                 Lit un fichier Feather
   pd.read_feather("f.feather", columns=["a"]) Colonnes spécifiques
   pd.read_fequet("f.feather", use_threads=True) Lecture multi-thread

 ── HDF5 ───────────────────────────────────────────────────────────────────────────
   pd.read_hdf("f.h5", key="data")              Lit un fichier HDF5
   pd.read_hdf("f.h5", key="/groupe/data")      Chemin de clé imbriqué
   pd.read_hdf("f.h5", where="col > 5")         Filtre lors de la lecture
   pd.read_hdf("f.h5", columns=["a","b"])       Colonnes spécifiques
   pd.read_hdf("f.h5", start=0, stop=1000)      Plage de lignes

 ── PICKLE ─────────────────────────────────────────────────────────────────────────
   pd.read_pickle("f.pkl")                      Lit un fichier Pickle
   pd.read_pickle("f.pkl", compression="gzip") Lit un pickle compressé

 ── SQL ────────────────────────────────────────────────────────────────────────────
   pd.read_sql("SELECT * FROM t", conn)         Requête ou nom de table
   pd.read_sql_query("SELECT ...", conn)        Requête SQL explicite
   pd.read_sql_query("SELECT ...", conn, index_col="id")   Index depuis colonne
   pd.read_sql_query("SELECT ...", conn, parse_dates=["date"]) Parse dates
   pd.read_sql_query("SELECT ...", conn, chunksize=1000)        Par chunks
   pd.read_sql_query("SELECT ...", conn, params={"id": 5})      Paramètres liés
   pd.read_sql_table("ma_table", conn)          Lit une table entière
   pd.read_sql_table("t", conn, schema="public") Schéma SQL spécifique
   pd.read_sql_table("t", conn, columns=["a"]) Colonnes spécifiques
   pd.read_sql_table("t", conn, index_col="id") Index depuis colonne

 ── AUTRES FORMATS ────────────────────────────────────────────────────────────────
   pd.read_html("url")                          Lit les tableaux HTML d'une page
   pd.read_html("url", match="Tableau")         Filtre par texte dans la page
   pd.read_html("url", header=0)                Ligne d'en-tête
   pd.read_html("url", index_col=0)             Colonne comme index
   pd.read_html("url", na_values=["—"])         Valeurs NaN
   pd.read_html("url", encoding="utf-8")        Encodage
   pd.read_html("f.html")                       Depuis un fichier HTML local
   pd.read_xml("f.xml")                         Lit un fichier XML
   pd.read_xml("f.xml", xpath=".//item")        Nœuds XML ciblés par XPath
   pd.read_xml("f.xml", namespaces={"ns":"url"}) Espaces de noms XML
   pd.read_xml("f.xml", elems_only=True)        Éléments uniquement
   pd.read_xml("f.xml", attrs_only=True)        Attributs uniquement
   pd.read_xml("f.xml", encoding="utf-8")       Encodage
   pd.read_stata("f.dta")                       Lit un fichier Stata
   pd.read_stata("f.dta", columns=["a","b"])    Colonnes spécifiques
   pd.read_stata("f.dta", chunksize=1000)       Par chunks
   pd.read_stata("f.dta", convert_categoricals=False) Ne pas convertir catégories
   pd.read_sas("f.sas7bdat")                    Lit un fichier SAS
   pd.read_sas("f.xpt")                         Lit un fichier SAS Transport
   pd.read_sas("f.sas7bdat", chunksize=5000)    Par chunks
   pd.read_sas("f.sas7bdat", encoding="utf-8") Encodage
   pd.read_spss("f.sav")                        Lit un fichier SPSS
   pd.read_spss("f.sav", usecols=["a","b"])     Colonnes spécifiques
   pd.read_spss("f.sav", convert_categoricals=True) Convertit les catégories
   pd.read_orc("f.orc")                         Lit un fichier ORC
   pd.read_orc("f.orc", columns=["a","b"])      Colonnes spécifiques

 EXEMPLES GÉNÉRAUX :
   df = pd.read_csv("data.csv", sep=";", encoding="utf-8", parse_dates=["date"])
   for chunk in pd.read_csv("gros.csv", chunksize=10000):
       traiter(chunk)
   df = pd.read_sql("SELECT * FROM clients WHERE actif=1", connexion)
   data = pd.json_normalize(json_data, record_path="items", meta=["date","source"])

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Écriture de fichiers — to_*
└────────────────────────────────────────────────────────────────────────────────────┘


                                                                                      bible_pandas_exhaustive — page 3/20

DESCRIPTION   : Exporte un DataFrame vers différents formats de fichiers
POURQUOI      : Sauvegarde des résultats d'analyse, échange de données entre systèmes.
CONTEXTE      : Export de rapports, pipelines de données, sauvegardes.

── CSV / TEXTE ───────────────────────────────────────────────────────────────────
FONCTIONS PRINCIPALES :
  df.to_csv("f.csv")                           Exporte en CSV (avec index)
  df.to_csv("f.csv", index=False)              Sans index
  df.to_csv("f.csv", sep=";")                  Séparateur personnalisé
  df.to_csv("f.csv", sep="\t")                 Séparateur tabulation
  df.to_csv("f.csv", encoding="utf-8")         Encodage UTF-8
  df.to_csv("f.csv", encoding="utf-8-sig")     UTF-8 avec BOM (pour Excel Windows)
  df.to_csv("f.csv", compression="gzip")       Compresse en .gz automatiquement
  df.to_csv("f.csv", compression="zip")        Compresse en .zip
  df.to_csv("f.csv", compression="bz2")        Compresse en .bz2
  df.to_csv("f.csv", compression="xz")         Compresse en .xz
  df.to_csv("f.csv", compression="zstd")       Compresse en .zst
  df.to_csv("f.csv", compression={"method":"gzip","compresslevel":9}) Options avancées
  df.to_csv("f.csv", mode="a", header=False)   Ajoute à un fichier existant
  df.to_csv("f.csv", columns=["a","b"])        Exporte seulement certaines colonnes
  df.to_csv("f.csv", float_format="%.2f")      Format des flottants
  df.to_csv("f.csv", date_format="%d/%m/%Y")   Format des dates
  df.to_csv("f.csv", na_rep="N/A")             Représentation des NaN
  df.to_csv("f.csv", header=True)              Inclut l'en-tête (défaut)
  df.to_csv("f.csv", header=["a","b"])         Noms d'en-tête personnalisés
  df.to_csv("f.csv", quotechar='"')            Caractère de citation
  df.to_csv("f.csv", quoting=2)               Mode citation (2=NONNUMERIC)
  df.to_csv("f.csv", doublequote=True)         Double quote comme échappement
  df.to_csv("f.csv", escapechar="\\")          Caractère d'échappement
  df.to_csv("f.csv", lineterminator="\n")      Fin de ligne
  df.to_csv(None)                              Retourne une chaîne (pas de fichier)
  df.to_csv(buffer)                            Écrit dans un buffer (StringIO, etc.)

── EXCEL ──────────────────────────────────────────────────────────────────────────
  df.to_excel("f.xlsx")                        Exporte en Excel (avec index)
  df.to_excel("f.xlsx", index=False)           Sans index
  df.to_excel("f.xlsx", sheet_name="Données") Nom de feuille personnalisé
  df.to_excel("f.xlsx", columns=["a","b"])     Colonnes spécifiques
  df.to_excel("f.xlsx", header=True)           Avec en-tête (défaut)
  df.to_excel("f.xlsx", header=["X","Y"])      Noms d'en-tête personnalisés
  df.to_excel("f.xlsx", startrow=2)            Commence à écrire à la ligne 2
  df.to_excel("f.xlsx", startcol=1)            Commence à écrire à la colonne 1
  df.to_excel("f.xlsx", na_rep="")             Représentation des NaN
  df.to_excel("f.xlsx", float_format="%.2f")   Format des flottants
  df.to_excel("f.xlsx", freeze_panes=(1,0))    Fige la première ligne
  df.to_excel("f.xlsx", freeze_panes=(0,1))    Fige la première colonne
  df.to_excel("f.xlsx", freeze_panes=(1,1))    Fige ligne ET colonne
  df.to_excel("f.xlsx", merge_cells=True)      Fusionne les cellules MultiIndex
  df.to_excel("f.xlsx", inf_rep="Inf")         Représentation des infinis
  df.to_excel(writer, sheet_name="S1")         Via ExcelWriter (multi-feuilles)

── ÉCRITURE MULTI-FEUILLES AVEC ExcelWriter ─────────────────────────────────────
  DESCRIPTION : pd.ExcelWriter est le moyen natif pandas d'écrire plusieurs
                 DataFrames dans un seul fichier Excel, chacun dans sa propre feuille.

 # Syntaxe de base (context manager recommandé)
 with pd.ExcelWriter("rapport.xlsx") as writer:
     df1.to_excel(writer, sheet_name="Ventes")
     df2.to_excel(writer, sheet_name="Clients")
     df3.to_excel(writer, sheet_name="Produits")

 # Sans context manager (nécessite writer.save() ou writer.close())
 writer = pd.ExcelWriter("rapport.xlsx")
 df1.to_excel(writer, sheet_name="Feuille1")
 df2.to_excel(writer, sheet_name="Feuille2")
 writer.close()

 # Options de ExcelWriter
 pd.ExcelWriter("f.xlsx", mode="w")           Créer / écraser (défaut)
 pd.ExcelWriter("f.xlsx", mode="a")           Ajouter des feuilles à un fichier existant
 pd.ExcelWriter("f.xlsx", if_sheet_exists="replace") Remplace la feuille si elle existe
 pd.ExcelWriter("f.xlsx", if_sheet_exists="new")      Crée une nouvelle feuille
 pd.ExcelWriter("f.xlsx", if_sheet_exists="overlay") Superpose les données
 pd.ExcelWriter("f.xlsx", if_sheet_exists="error")    Lève une erreur (défaut)
 pd.ExcelWriter("f.xlsx", date_format="DD/MM/YYYY")   Format de date


                                                                                   bible_pandas_exhaustive — page 4/20

 pd.ExcelWriter("f.xlsx", datetime_format="DD/MM/YYYY HH:MM") Format datetime

 # Accès aux attributs de l'ExcelWriter
 writer.sheets                                Dict {nom_feuille: objet_feuille}
 writer.book                                  Le classeur sous-jacent
 writer.path                                  Chemin du fichier

EXEMPLES (EXCEL) :
  # Export simple une feuille
  df.to_excel("résultat.xlsx", sheet_name="Résultat", index=False,
              freeze_panes=(1,0))

 # Export multi-feuilles avec options
 with pd.ExcelWriter("rapport_mensuel.xlsx") as writer:
     df_ventes.to_excel(writer, sheet_name="Ventes", index=False)
     df_clients.to_excel(writer, sheet_name="Clients", index=False)
     df_stats.to_excel(writer, sheet_name="Statistiques", startrow=1)

 # Ajouter une feuille à un fichier existant
 with pd.ExcelWriter("rapport.xlsx", mode="a",
                      if_sheet_exists="replace") as writer:
     df_nouveau.to_excel(writer, sheet_name="NouvelleFeille")

 # Plusieurs df sur la même feuille, positionnés différemment
 with pd.ExcelWriter("dashboard.xlsx") as writer:
     df_nord.to_excel(writer, sheet_name="Régions", startrow=0, startcol=0)
     df_sud.to_excel(writer, sheet_name="Régions", startrow=0, startcol=5)

 # Boucle sur des groupes pour créer une feuille par groupe
 with pd.ExcelWriter("par_region.xlsx") as writer:
     for region, groupe in df.groupby("région"):
         groupe.to_excel(writer, sheet_name=region, index=False)

── JSON ───────────────────────────────────────────────────────────────────────────
  df.to_json("f.json")                         Exporte en JSON (orient=columns)
  df.to_json("f.json", orient="records")       Liste d'objets [{"a":1},{"a":2}]
  df.to_json("f.json", orient="index")         Dict de dicts {"0":{"a":1}}
  df.to_json("f.json", orient="columns")       Dict de colonnes (défaut)
  df.to_json("f.json", orient="values")        Tableau de valeurs brutes
  df.to_json("f.json", orient="split")         Dict avec keys/index/data
  df.to_json("f.json", orient="table")         JSON Table Schema
  df.to_json("f.json", indent=2)               JSON indenté lisible
  df.to_json("f.json", lines=True)             Format JSONL (une ligne = un objet)
  df.to_json("f.json", date_format="iso")      Dates en format ISO 8601
  df.to_json("f.json", date_format="epoch")    Dates en timestamp Unix
  df.to_json("f.json", date_unit="s")          Unité des timestamps (s/ms/us/ns)
  df.to_json("f.json", double_precision=10)    Précision des flottants
  df.to_json("f.json", force_ascii=True)       Force l'encodage ASCII
  df.to_json("f.json", force_ascii=False)      Conserve les caractères unicode
  df.to_json("f.json", default_handler=str)    Gère les types non sérialisables
  df.to_json("f.json", compression="gzip")     Compresse le JSON
  df.to_json(None)                             Retourne une chaîne JSON

── PARQUET ────────────────────────────────────────────────────────────────────────
  df.to_parquet("f.parquet")                   Exporte en Parquet
  df.to_parquet("f.parquet", index=False)      Sans index
  df.to_parquet("f.parquet", compression="snappy") Compression Snappy (défaut)
  df.to_parquet("f.parquet", compression="gzip")    Compression GZIP
  df.to_parquet("f.parquet", compression="brotli") Compression Brotli
  df.to_parquet("f.parquet", compression="zstd")    Compression Zstandard
  df.to_parquet("f.parquet", compression=None)      Sans compression
  df.to_parquet("f.parquet", partition_cols=["année","mois"]) Partitionné
  df.to_parquet("dossier/", partition_cols=["région"])         En dossier partitionné
  df.to_parquet("f.parquet", schema=schema)    Schéma PyArrow explicite

── FEATHER ────────────────────────────────────────────────────────────────────────
  df.to_feather("f.feather")                   Exporte en Feather
  df.to_feather("f.feather", compression="zstd") Avec compression

── HDF5 ───────────────────────────────────────────────────────────────────────────
  df.to_hdf("f.h5", key="data")                Exporte en HDF5 (mode fixe)
  df.to_hdf("f.h5", key="data", mode="w")      Crée / écrase le fichier
  df.to_hdf("f.h5", key="data", mode="a")      Ajoute au fichier
  df.to_hdf("f.h5", key="data", format="table") Format table (requêtable)
  df.to_hdf("f.h5", key="data", format="fixed") Format fixe (rapide)


                                                                                  bible_pandas_exhaustive — page 5/20

 df.to_hdf("f.h5", key="data", complevel=9)   Niveau de compression (0-9)
 df.to_hdf("f.h5", key="data", complib="zlib") Bibliothèque de compression
 df.to_hdf("f.h5", key="data", append=True)   Ajoute des données
 df.to_hdf("f.h5", key="data", data_columns=True) Indexe toutes les colonnes
 df.to_hdf("f.h5", key="data", min_itemsize={"col": 50}) Taille min. chaînes

── PICKLE ─────────────────────────────────────────────────────────────────────────
  df.to_pickle("f.pkl")                        Sérialise en Pickle
  df.to_pickle("f.pkl", compression="gzip")    Pickle compressé
  df.to_pickle("f.pkl", protocol=4)            Protocole Pickle spécifique

── SQL ────────────────────────────────────────────────────────────────────────────
  df.to_sql("table", conn)                     Exporte en base SQL
  df.to_sql("table", conn, if_exists="fail")   Erreur si la table existe (défaut)
  df.to_sql("table", conn, if_exists="replace") Remplace la table
  df.to_sql("table", conn, if_exists="append") Ajoute les données
  df.to_sql("table", conn, index=False)         Sans index
  df.to_sql("table", conn, index_label="id")    Nom de la colonne d'index
  df.to_sql("table", conn, chunksize=1000)      Insère par lots
  df.to_sql("table", conn, dtype={"col": sqlalchemy.Text}) Types SQL explicites
  df.to_sql("table", conn, schema="public")     Schéma SQL spécifique
  df.to_sql("table", conn, method="multi")      INSERT multi-valeurs (plus rapide)
  df.to_sql("table", conn, method=insert_func) Méthode d'insertion personnalisée

── AUTRES FORMATS ────────────────────────────────────────────────────────────────
  df.to_html("f.html")                         Exporte en HTML
  df.to_html("f.html", index=False)            Sans index
  df.to_html("f.html", border=0)               Sans bordure
  df.to_html("f.html", classes="tableau")      Classe CSS
  df.to_html("f.html", na_rep="—")             Représentation NaN
  df.to_html("f.html", float_format="%.2f")    Format des flottants
  df.to_html("f.html", bold_rows=True)         Lignes en gras
  df.to_html("f.html", escape=True)            Échappe le HTML dans les données
  df.to_html("f.html", render_links=True)      Rend les URLs cliquables
  df.to_html(None)                             Retourne une chaîne HTML
  df.to_xml("f.xml")                           Exporte en XML
  df.to_xml("f.xml", index=False)              Sans index
  df.to_xml("f.xml", root_name="données")      Nom de l'élément racine
  df.to_xml("f.xml", row_name="ligne")         Nom des éléments lignes
  df.to_xml("f.xml", attr_cols=["id"])         Colonnes exportées comme attributs
  df.to_xml("f.xml", elem_cols=["nom"])        Colonnes exportées comme éléments
  df.to_xml("f.xml", namespaces={"ns":"url"}) Espaces de noms XML
  df.to_xml("f.xml", encoding="utf-8")         Encodage
  df.to_xml(None)                              Retourne une chaîne XML
  df.to_markdown()                             Retourne une chaîne Markdown
  df.to_markdown(index=False)                  Sans index
  df.to_markdown(tablefmt="grid")              Style de tableau
  df.to_latex()                                Retourne une chaîne LaTeX
  df.to_latex(index=False)                     Sans index
  df.to_latex(caption="Mon tableau")           Légende
  df.to_latex(label="tab:monlabel")            Label de référence
  df.to_latex(longtable=True)                  Tableau long (multi-pages)
  df.to_latex(float_format="%.2f")             Format des flottants
  df.to_clipboard()                            Copie dans le presse-papiers
  df.to_clipboard(index=False)                 Sans index
  df.to_clipboard(sep="\t")                    Séparateur
  df.to_string()                               Retourne une chaîne lisible
  df.to_string(index=False)                    Sans index
  df.to_string(max_rows=20)                    Nombre max de lignes
  df.to_string(max_cols=10)                    Nombre max de colonnes
  df.to_string(float_format="%.3f")            Format des flottants
  df.to_string(na_rep="NaN")                   Représentation NaN
  df.to_dict()                                 Convertit en dictionnaire Python
  df.to_dict("records")                        Liste de dicts (une ligne = un dict)
  df.to_dict("list")                           Dict de listes par colonne
  df.to_dict("series")                         Dict de Series par colonne
  df.to_dict("split")                          Dict avec keys/index/data
  df.to_dict("index")                          Dict de dicts indexé par l'index
  df.to_dict("tight")                          Dict compact avec toutes infos
  df.to_records()                              Convertit en tableau numpy recarray
  df.to_records(index=True)                    Avec index (défaut)
  df.to_numpy()                                Retourne un array numpy 2D
  df.to_numpy(dtype=float)                     Array numpy typé
  df.to_numpy(na_value=0)                      Remplace NaN avant conversion



                                                                                  bible_pandas_exhaustive — page 6/20

 EXEMPLES GÉNÉRAUX :
   df.to_csv("résultat.csv", index=False, sep=";", encoding="utf-8")
   df.to_parquet("archive.parquet", compression="zstd", index=False)
   with pd.ExcelWriter("rapport.xlsx") as writer:
       df1.to_excel(writer, sheet_name="Ventes", index=False)
       df2.to_excel(writer, sheet_name="Clients", index=False)
   df.to_json("data.jsonl", orient="records", lines=True)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Exploration — info, describe, head, tail, shape...
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Inspecte la structure, les types et le contenu d'un DataFrame
  POURQUOI     : Première étape de toute analyse de données.
  CONTEXTE     : EDA (Exploratory Data Analysis), diagnostic, audit de données.
  FONCTIONS PRINCIPALES :
    df.head(n=5)                                 N premières lignes
    df.tail(n=5)                                 N dernières lignes
    df.sample(n=10)                              N lignes aléatoires
    df.sample(frac=0.1)                          Fraction aléatoire (10%)
    df.sample(n=10, random_state=42)             Reproductible
    df.sample(weights="col")                     Échantillonnage pondéré
    df.shape                                     (nb_lignes, nb_colonnes)
    df.size                                      Nombre total de cellules
    df.ndim                                      Nombre de dimensions
    df.dtypes                                    Types de chaque colonne
    df.columns                                   Liste des colonnes
    df.index                                     Index du DataFrame
    df.axes                                      [index, colonnes]
    df.values                                    Données brutes (array numpy)
    df.info()                                    Résumé : types, nulls, mémoire
    df.info(memory_usage="deep")                 Taille mémoire précise
    df.info(verbose=False)                       Résumé compact
    df.describe()                                Statistiques descriptives (num)
    df.describe(include="all")                   Inclut colonnes catégorielles
    df.describe(include="object")                Colonnes texte seulement
    df.describe(include=[np.number])             Colonnes numériques seulement
    df.describe(percentiles=[.1,.5,.9])          Percentiles personnalisés
    df.memory_usage(deep=True)                   Mémoire par colonne en octets
    df.memory_usage(deep=True).sum()             Mémoire totale
    df.count()                                   Nombre de valeurs non-nulles
    df.nunique()                                 Nombre de valeurs uniques/colonne
    df.nunique(axis=1)                           Nombre de valeurs uniques/ligne
    df["col"].unique()                           Valeurs uniques d'une colonne
    df["col"].value_counts()                     Fréquences des valeurs
    df["col"].value_counts(normalize=True)       Fréquences relatives (%)
    df["col"].value_counts(ascending=True)       Ordre croissant
    df["col"].value_counts(dropna=False)         Inclut les NaN
    df["col"].value_counts(bins=5)               Par intervalles (colonnes numériques)
    df.empty                                     True si le DataFrame est vide
  EXEMPLES     :
    print(df.shape, df.dtypes)
    df.info(memory_usage="deep")
    df["catégorie"].value_counts().head(10)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Création et construction
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Crée des DataFrames et Series depuis diverses sources
  POURQUOI     : Construire des données de test, transformer des structures existantes.
  CONTEXTE     : Tests unitaires, données synthétiques, conversion de structures Python.
  FONCTIONS PRINCIPALES :
    pd.DataFrame({"a": [1,2], "b": [3,4]})       Depuis un dictionnaire
    pd.DataFrame([(1,2),(3,4)], columns=["a","b"]) Depuis une liste de tuples
    pd.DataFrame(array, columns=["a","b"])        Depuis un array numpy
    pd.DataFrame.from_dict(d)                     Depuis un dictionnaire
    pd.DataFrame.from_dict(d, orient="index")     Dict inversé (index=clés)
    pd.DataFrame.from_records(liste)              Depuis une liste de dicts
    pd.Series([1, 2, 3])                          Crée une Series
    pd.Series({"a": 1, "b": 2})                  Series depuis un dict
    pd.RangeIndex(start=0, stop=10, step=1)       Index numérique
    pd.Index(["a", "b", "c"])                     Index personnalisé
    pd.MultiIndex.from_tuples([("a",1),("b",2)]) Index multi-niveaux
    pd.date_range("2024-01-01", periods=365)      Index de dates
    pd.date_range("2024-01-01", "2024-12-31", freq="D") Plage de dates
    pd.date_range("2024-01-01", periods=12, freq="MS")   Début de mois


                                                                                    bible_pandas_exhaustive — page 7/20

   pd.date_range("2024-01-01", periods=12, freq="ME")   Fin de mois
   pd.timedelta_range("0 days", periods=10)      Index de durées
   pd.period_range("2024-01", periods=12, freq="M")     Index de périodes
   pd.interval_range(start=0, end=10, periods=5) Index d'intervalles
   pd.bdate_range("2024-01-01", periods=20)      Jours ouvrables
 EXEMPLES     :
   df = pd.DataFrame({"nom": ["Alice","Bob"], "age": [30, 25], "ville": ["Paris","Lyon"]})
   dates = pd.date_range("2024-01-01", periods=100, freq="D")
   df = pd.DataFrame({"valeur": range(100)}, index=dates)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Sélection et indexation — loc, iloc, at, iat
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Accède et sélectionne des sous-ensembles du DataFrame
  POURQUOI      : Extraire des lignes, colonnes, cellules spécifiques.
  CONTEXTE      : Filtrage, extraction, mise à jour ciblée.
  FONCTIONS PRINCIPALES :
    df["col"]                                     Sélectionne une colonne (Series)
    df[["col1","col2"]]                           Sélectionne plusieurs colonnes
    df.loc[label]                                 Ligne par label d'index
    df.loc["a":"c"]                               Plage de labels
    df.loc[:, "col"]                              Toutes lignes, une colonne
    df.loc[df["col"] > 5]                         Sélection par condition
    df.loc[condition, "col"]                      Ligne+colonne par condition
    df.loc[condition, ["c1","c2"]]                Lignes + plusieurs colonnes
    df.iloc[0]                                    Première ligne (par position)
    df.iloc[0:5]                                  5 premières lignes
    df.iloc[:, 0]                                 Première colonne
    df.iloc[0:5, 1:3]                             Sous-matrice par position
    df.iloc[-1]                                   Dernière ligne
    df.iloc[:, -1]                                Dernière colonne
    df.at[label, "col"]                           Valeur unique par label (rapide)
    df.iat[0, 1]                                  Valeur unique par position (rapide)
    df.get("col", default=None)                   Colonne avec valeur par défaut
    df.xs("label", level=0)                       Coupe transversale (MultiIndex)
    df.take([0, 2, 4])                            Lignes par position (liste)
    pd.IndexSlice[:]                              Raccourci pour slicing MultiIndex
  EXEMPLES      :
    df.loc[df["age"] > 30, ["nom", "ville"]]
    df.iloc[0:100, [0, 2, 5]]
    df.at[0, "nom"] = "Charlie"

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Filtrage et requêtes — query, filter, where, mask, isin
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Filtre les lignes et colonnes selon des conditions
  POURQUOI     : Sélectionner des sous-ensembles de données pertinents.
  CONTEXTE     : Analyse exploratoire, nettoyage, segmentation.
  FONCTIONS PRINCIPALES :
    df[df["col"] > 10]                           Filtre par condition simple
    df[(df["a"] > 5) & (df["b"] == "X")]        Conditions multiples (ET)
    df[(df["a"] > 5) | (df["b"] == "X")]        Conditions multiples (OU)
    df[~(df["col"] > 10)]                        Négation d'une condition
    df.query("col > 10")                         Filtre par expression string
    df.query("a > @seuil")                       Utilise une variable locale
    df.query("col in @liste")                    Filtre avec une liste
    df.query("col.str.startswith('A')")          Méthode str dans query
    df.query("index > 5")                        Filtre sur l'index
    df["col"].isin([1, 2, 3])                    Masque : valeurs dans une liste
    df[df["col"].isin([1, 2, 3])]               Filtre avec isin
    df[~df["col"].isin([1, 2, 3])]              Exclusion avec isin
    df.filter(items=["col1","col2"])             Filtre les colonnes par nom
    df.filter(like="prix")                       Colonnes contenant "prix"
    df.filter(regex="^col_")                     Colonnes par regex
    df.filter(axis=0, like="Paris")              Filtre les lignes par label
    df.where(condition)                          Garde les vrais, NaN ailleurs
    df.where(condition, other=-1)               Remplace les faux par -1
    df.mask(condition)                           Remplace les vrais par NaN
    df.mask(condition, other=0)                 Remplace les vrais par 0
    df["col"].between(a, b)                      Valeurs entre a et b inclus
    df["col"].between(a, b, inclusive="left")   Borne gauche incluse seulement
    df.truncate(before=5, after=10)              Tronque par index
    df.asof(index)                               Dernière valeur connue avant index
  EXEMPLES     :
    df.query("age >= 18 and ville == 'Paris'")


                                                                                    bible_pandas_exhaustive — page 8/20

    df[df["catégorie"].isin(["A", "B", "C"])]
    df.filter(regex="^montant_")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Modification et transformation
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Modifie la structure ou les valeurs d'un DataFrame
  POURQUOI     : Préparer, nettoyer et enrichir les données.
  CONTEXTE     : Feature engineering, nettoyage, transformation de colonnes.
  FONCTIONS PRINCIPALES :
    df["col"] = valeur                           Ajoute ou modifie une colonne
    df.assign(col=valeur)                        Ajoute une colonne (retourne copie)
    df.assign(col=lambda x: x["a"] + x["b"])    Colonne calculée
    df.assign(c1=..., c2=...)                    Plusieurs colonnes en une fois
    df.insert(pos, "col", valeur)               Insère une colonne à la position
    df.pop("col")                                Supprime et retourne une colonne
    df.drop("col", axis=1)                       Supprime une colonne
    df.drop(["c1","c2"], axis=1)                 Supprime plusieurs colonnes
    df.drop(index=0)                             Supprime une ligne
    df.drop(index=[0,1,2])                       Supprime plusieurs lignes
    df.drop(labels=["a","b"], axis=0)            Supprime des lignes par label
    df.rename(columns={"ancien": "nouveau"})    Renomme des colonnes
    df.rename(columns=str.lower)                Renomme toutes les colonnes (fonction)
    df.rename(index={0: "a"})                    Renomme des lignes
    df.rename_axis("nom_index")                  Renomme l'axe d'index
    df.set_index("col")                          Définit une colonne comme index
    df.reset_index()                             Réinitialise l'index (en colonne)
    df.reset_index(drop=True)                    Réinitialise sans garder l'ancien
    df.set_axis(["a","b"], axis=1)              Redéfinit les noms d'axes
    df.reindex(nouvel_index)                     Réindexe (ajoute NaN si manquant)
    df.reindex_like(autre_df)                    Réindexe comme un autre DataFrame
    df.copy()                                    Copie complète (deep copy)
    df.copy(deep=False)                          Copie superficielle (vue)
    df.astype({"col": float})                    Change le type d'une colonne
    df.astype(str)                               Tout convertir en string
    df.convert_dtypes()                          Inférence automatique des types
    df.infer_objects()                           Inférence des types objets
    df.add_prefix("préfixe_")                   Ajoute un préfixe aux colonnes
    df.add_suffix("_suffixe")                   Ajoute un suffixe aux colonnes
    df.pipe(fonction)                            Applique une fonction au DataFrame
    df.eval("c = a + b")                         Évalue une expression
    df.eval("c = a + b", inplace=True)           Évalue en place
    df.update(autre_df)                          Met à jour avec un autre DataFrame
    df.set_flags(allows_duplicate_labels=False) Interdit les labels dupliqués
  EXEMPLES     :
    df = df.assign(total=df["qté"] * df["prix"], tva=lambda x: x["total"] * 0.2)
    df.rename(columns=str.lower).reset_index(drop=True)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Nettoyage — dropna, fillna, replace, duplicates
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Gère les valeurs manquantes, doublons et données invalides
  POURQUOI      : Les données réelles sont rarement propres. Étape cruciale avant analyse.
  CONTEXTE      : Préparation de données, qualité des données, data cleaning.
  FONCTIONS PRINCIPALES :
    df.isnull()                                   Masque des valeurs nulles
    df.isna()                                     Identique à isnull()
    df.notnull()                                  Masque des valeurs non-nulles
    df.notna()                                    Identique à notnull()
    df.isnull().sum()                             Nombre de nulls par colonne
    df.isnull().sum().sum()                       Nombre total de nulls
    df.isnull().mean()                            Proportion de nulls par colonne
    df.dropna()                                   Supprime les lignes avec NaN
    df.dropna(axis=1)                             Supprime les colonnes avec NaN
    df.dropna(how="all")                          Supprime seulement si tout NaN
    df.dropna(how="any")                          Supprime si au moins un NaN (défaut)
    df.dropna(subset=["col"])                     Supprime si NaN dans col spécifique
    df.dropna(subset=["c1","c2"])                Supprime si NaN dans l'une des cols
    df.dropna(thresh=N)                           Garde si au moins N valeurs non-null
    df.fillna(0)                                  Remplace NaN par 0
    df.fillna(method="ffill")                     Forward fill (propagation avant)
    df.fillna(method="bfill")                     Backward fill (propagation arrière)
    df.fillna(limit=3)                            Limite le nombre de remplissages
    df.ffill()                                    Raccourci forward fill
    df.ffill(axis=1)                              Forward fill sur les colonnes


                                                                                     bible_pandas_exhaustive — page 9/20

   df.bfill()                                   Raccourci backward fill
   df.fillna(df.mean())                         Remplace par la moyenne
   df.fillna(df.median())                       Remplace par la médiane
   df.fillna(df.mode().iloc[0])                 Remplace par le mode
   df.fillna({"col1": 0, "col2": "inconnu"})   Valeurs différentes par colonne
   df.interpolate()                             Interpolation linéaire
   df.interpolate(method="time")               Interpolation temporelle
   df.interpolate(method="polynomial", order=2) Interpolation polynomiale
   df.interpolate(method="spline", order=3)     Interpolation spline
   df.interpolate(limit=2)                      Limite l'interpolation
   df.interpolate(limit_direction="both")       Dans les deux sens
   df.replace(ancien, nouveau)                  Remplace une valeur
   df.replace([1,2], [10,20])                   Remplace plusieurs valeurs
   df.replace({"col": {1: 10}})                Remplace dans une colonne
   df.replace(regex=True, to_replace=r"\s+", value=" ") Remplacement par regex
   df.replace({np.nan: 0})                      Remplace NaN
   df.duplicated()                              Masque des lignes dupliquées
   df.duplicated(subset=["col"])               Dupliqués sur une colonne
   df.duplicated(keep="first")                 Garde la première occurrence (défaut)
   df.duplicated(keep="last")                  Garde la dernière occurrence
   df.duplicated(keep=False)                   Marque toutes les occurrences
   df.drop_duplicates()                         Supprime les doublons
   df.drop_duplicates(subset=["col"])          Déduplique sur une colonne
   df.drop_duplicates(keep=False)              Supprime toutes les occurrences
   pd.isna(valeur)                              Teste si une valeur est NaN
   pd.notna(valeur)                             Teste si une valeur n'est pas NaN
 EXEMPLES     :
   df = df.dropna(subset=["id", "date"]).fillna({"montant": 0, "statut": "inconnu"})
   df = df.drop_duplicates(subset=["id"], keep="last")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Opérations sur les chaînes — str.*
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Applique des opérations de chaîne à une colonne de type texte
  POURQUOI     : Nettoyage et transformation de données textuelles.
  CONTEXTE     : Normalisation de données, extraction d'informations, parsing.
  FONCTIONS PRINCIPALES :
    df["col"].str.lower()                        Minuscules
    df["col"].str.upper()                        Majuscules
    df["col"].str.strip()                        Supprime espaces début/fin
    df["col"].str.lstrip()                       Supprime espaces à gauche
    df["col"].str.rstrip()                       Supprime espaces à droite
    df["col"].str.strip("_")                     Supprime un caractère spécifique
    df["col"].str.replace("a","b")              Remplace une sous-chaîne
    df["col"].str.replace(r"\s+", " ", regex=True) Remplacement par regex
    df["col"].str.replace(r"[^a-z]", "", regex=True) Supprime les non-lettres
    df["col"].str.contains("motif")             Test d'inclusion (masque bool)
    df["col"].str.contains("motif", na=False)   Gère les NaN
    df["col"].str.contains("motif", case=False) Insensible à la casse
    df["col"].str.contains("motif", regex=True) Recherche regex
    df["col"].str.startswith("préfixe")         Commence par
    df["col"].str.endswith("suffixe")           Finit par
    df["col"].str.match("^regex$")              Correspond à un regex (depuis début)
    df["col"].str.fullmatch("^regex$")          Correspondance totale
    df["col"].str.extract(r"(\d+)")             Extrait le premier groupe regex
    df["col"].str.extract(r"(\d+)", expand=True) Retourne un DataFrame
    df["col"].str.extractall(r"(\d+)")          Extrait tous les groupes
    df["col"].str.findall(r"\d+")              Trouve toutes les occurrences (liste)
    df["col"].str.split(",")                    Divise en liste
    df["col"].str.split(",", expand=True)       Divise en colonnes
    df["col"].str.split(",", n=1)               Divise au maximum N fois
    df["col"].str.rsplit(",", n=1)              Divise depuis la droite
    df["col"].str.join(sep)                     Joint une liste en chaîne
    df["col"].str.cat(sep=", ")                Concatène toutes les valeurs
    df["col"].str.cat(other_series, sep="-")   Concatène avec une autre Series
    df["col"].str.len()                         Longueur de chaque chaîne
    df["col"].str.count("motif")               Compte les occurrences
    df["col"].str.get(i)                        i-ème caractère
    df["col"].str[0]                            Premier caractère (raccourci)
    df["col"].str[1:4]                          Sous-chaîne [1:4]
    df["col"].str.slice(0, 5)                   Sous-chaîne [0:5]
    df["col"].str.slice_replace(1, 3, "XX")    Remplace une portion
    df["col"].str.pad(width=10, fillchar=" ")   Aligne sur N caractères (centre)
    df["col"].str.pad(width=10, side="right")   Aligne à gauche
    df["col"].str.zfill(5)                      Complète avec des zéros


                                                                                   bible_pandas_exhaustive — page 10/20

   df["col"].str.ljust(10)                     Aligne à gauche
   df["col"].str.rjust(10)                     Aligne à droite
   df["col"].str.center(10)                    Centre la chaîne
   df["col"].str.title()                       Première lettre de chaque mot en maj
   df["col"].str.capitalize()                  Première lettre maj, reste min
   df["col"].str.swapcase()                    Inverse la casse
   df["col"].str.isdigit()                     Teste si numérique
   df["col"].str.isalpha()                     Teste si alphabétique
   df["col"].str.isalnum()                     Teste si alphanumérique
   df["col"].str.isnumeric()                   Teste si numérique (unicode)
   df["col"].str.isspace()                     Teste si que des espaces
   df["col"].str.islower()                     Teste si tout en minuscules
   df["col"].str.isupper()                     Teste si tout en majuscules
   df["col"].str.istitle()                     Teste si titre
   df["col"].str.encode("utf-8")              Encode en bytes
   df["col"].str.decode("utf-8")              Décode des bytes
   df["col"].str.normalize("NFC")             Normalisation unicode
   df["col"].str.translate(table)             Traduction de caractères
   df["col"].str.wrap(width=80)               Retour à la ligne automatique
   df["col"].str.removeprefix("préfixe")      Supprime un préfixe (Python 3.9+)
   df["col"].str.removesuffix("suffixe")      Supprime un suffixe (Python 3.9+)
   df["col"].str.repeat(3)                     Répète la chaîne N fois
   df["col"].str.get_dummies(sep="|")         One-hot encoding sur séparateur
 EXEMPLES     :
   df["nom"] = df["nom"].str.strip().str.lower()
   df[df["email"].str.contains(r"@\w+\.\w+", regex=True, na=False)]
   df[["prénom","nom"]] = df["nom_complet"].str.split(" ", n=1, expand=True)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Dates et temps — dt.* / to_datetime / date_range
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Manipule les données temporelles et les séries chronologiques
  POURQUOI     : Les données temporelles nécessitent un traitement spécifique.
  CONTEXTE     : Séries temporelles, analyses par période, resampling.
  FONCTIONS PRINCIPALES :
    pd.to_datetime(df["col"])                    Convertit en datetime
    pd.to_datetime(df["col"], format="%d/%m/%Y") Format personnalisé
    pd.to_datetime(df["col"], errors="coerce")   NaT si invalide
    pd.to_datetime(df["col"], errors="ignore")   Laisse la valeur d'origine si erreur
    pd.to_datetime(df["col"], utc=True)          Force UTC
    pd.to_datetime(df["col"], dayfirst=True)     Format JJ/MM/AAAA
    pd.to_datetime(df["col"], unit="s")          Timestamp Unix en secondes
    pd.to_datetime(df["col"], unit="ms")         Timestamp Unix en ms
    pd.to_datetime({"year":..., "month":..., "day":...}) Depuis colonnes séparées
    pd.to_timedelta(df["col"])                   Convertit en timedelta
    pd.to_timedelta(df["col"], unit="s")         Depuis secondes
    pd.Timestamp("2024-01-01")                   Crée un timestamp
    pd.Timestamp("now")                          Timestamp actuel
    pd.NaT                                       Valeur manquante temporelle
    df["col"].dt.year                            Année
    df["col"].dt.month                           Mois (1-12)
    df["col"].dt.day                             Jour (1-31)
    df["col"].dt.hour                            Heure (0-23)
    df["col"].dt.minute                          Minute (0-59)
    df["col"].dt.second                          Seconde (0-59)
    df["col"].dt.microsecond                     Microseconde
    df["col"].dt.nanosecond                      Nanoseconde
    df["col"].dt.dayofweek                       Jour de la semaine (0=lundi)
    df["col"].dt.day_of_week                     Identique (alias)
    df["col"].dt.day_name()                      Nom du jour ("Monday"...)
    df["col"].dt.day_name(locale="fr_FR")        Nom du jour en français
    df["col"].dt.month_name()                    Nom du mois ("January"...)
    df["col"].dt.month_name(locale="fr_FR")      Nom du mois en français
    df["col"].dt.dayofyear                       Jour de l'année (1-365/366)
    df["col"].dt.day_of_year                     Identique (alias)
    df["col"].dt.weekofyear                      Semaine ISO de l'année
    df["col"].dt.isocalendar()                   Année, semaine et jour ISO
    df["col"].dt.quarter                         Trimestre (1-4)
    df["col"].dt.is_month_start                  Vrai si début de mois
    df["col"].dt.is_month_end                    Vrai si fin de mois
    df["col"].dt.is_quarter_start               Vrai si début de trimestre
    df["col"].dt.is_quarter_end                 Vrai si fin de trimestre
    df["col"].dt.is_year_start                   Vrai si début d'année
    df["col"].dt.is_year_end                     Vrai si fin d'année
    df["col"].dt.is_leap_year                    Vrai si année bissextile


                                                                                   bible_pandas_exhaustive — page 11/20

   df["col"].dt.days_in_month                   Nombre de jours dans le mois
   df["col"].dt.date                            Date seule (sans heure)
   df["col"].dt.time                            Heure seule (sans date)
   df["col"].dt.timetz                          Heure avec timezone
   df["col"].dt.normalize()                     Réinitialise l'heure à 00:00
   df["col"].dt.floor("h")                      Arrondi à l'heure inférieure
   df["col"].dt.ceil("h")                       Arrondi à l'heure supérieure
   df["col"].dt.round("h")                      Arrondi à l'heure la plus proche
   df["col"].dt.tz_localize("UTC")              Applique un fuseau horaire
   df["col"].dt.tz_localize(None)               Supprime le fuseau horaire
   df["col"].dt.tz_convert("Europe/Paris")      Convertit le fuseau horaire
   df["col"].dt.tz                              Fuseau horaire de la colonne
   df["col"].dt.strftime("%d/%m/%Y")            Formate en chaîne
   df["col"].dt.strftime("%Y-%m-%d %H:%M")      Format avec heure
   df["col"].dt.total_seconds()                 Durée totale en secondes (timedelta)
   df["col"].dt.days                            Jours entiers (timedelta)
   df["col"].dt.seconds                         Secondes restantes (timedelta)
   df["col"].dt.microseconds                    Microsecondes restantes
   df["col"].dt.components                      Décompose un timedelta en colonnes
   df["col"].dt.to_period("M")                  Convertit en période mensuelle
   df["col"].dt.to_period("Q")                  Convertit en période trimestrielle
   df["col"].dt.to_pydatetime()                 Convertit en datetime Python
   df["col"].dt.to_pytimedelta()                Convertit en timedelta Python
   df.resample("ME").sum()                      Agrège par fin de mois
   df.resample("W").mean()                      Agrège par semaine
   df.resample("QE").agg({"col":"sum"})         Agrège par trimestre
   df.resample("D").interpolate()               Resampling + interpolation
   df.resample("h").ffill()                     Resampling + forward fill
   df.asfreq("D")                               Change la fréquence (sans agréger)
   df.asfreq("D", method="ffill")               Change freq avec remplissage
   df.at_time("09:00")                          Filtre par heure exacte
   df.between_time("09:00","17:00")             Filtre par plage horaire
   df.shift(1)                                  Décale d'une période
   df.shift(1, freq="D")                        Décale d'un jour
   df.diff()                                    Différence avec la période précédente
   df.pct_change()                              Variation en pourcentage
   pd.offsets.Day(1)                            Offset d'un jour
   pd.offsets.MonthEnd()                        Offset fin de mois
   pd.offsets.BusinessDay()                     Offset jour ouvrable
   pd.offsets.YearEnd()                         Offset fin d'année
   pd.offsets.Hour(3)                           Offset de 3 heures
 EXEMPLES      :
   df["date"] = pd.to_datetime(df["date"], format="%d/%m/%Y")
   df["année"] = df["date"].dt.year
   df.set_index("date").resample("ME").agg({"ventes": "sum", "clients": "nunique"})
   df["date"] = pd.to_datetime(df[["year","month","day"]])

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Statistiques et mathématiques
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Calcule des statistiques descriptives et des opérations mathématiques
  POURQUOI      : Analyser et résumer les données numériques.
  CONTEXTE      : Analyse exploratoire, rapports statistiques, feature engineering.
  FONCTIONS PRINCIPALES :
    df.sum()                                      Somme par colonne
    df.sum(axis=1)                                Somme par ligne
    df.sum(skipna=True)                           Ignore les NaN (défaut)
    df.mean()                                     Moyenne
    df.mean(numeric_only=True)                    Colonnes numériques seulement
    df.median()                                   Médiane
    df.mode()                                     Mode (valeur la plus fréquente)
    df.min()                                      Minimum
    df.max()                                      Maximum
    df.std()                                      Écart-type
    df.std(ddof=1)                                Écart-type échantillon (défaut)
    df.std(ddof=0)                                Écart-type population
    df.var()                                      Variance
    df.sem()                                      Erreur standard de la moyenne
    df.skew()                                     Asymétrie (skewness)
    df.kurt()                                     Kurtosis
    df.abs()                                      Valeur absolue
    df.round(2)                                   Arrondi à N décimales
    df.round({"a": 2, "b": 0})                   Arrondi différent par colonne
    df.clip(lower=0, upper=100)                   Borne les valeurs
    df.clip(lower=df["col"].quantile(0.01))       Borne par quantile


                                                                                   bible_pandas_exhaustive — page 12/20

   df.quantile(0.25)                            1er quartile
   df.quantile([0.25, 0.5, 0.75])              Quartiles multiples
   df.quantile(q=0.95, interpolation="linear") Interpolation du quantile
   df.cumsum()                                  Somme cumulée
   df.cumprod()                                 Produit cumulé
   df.cummax()                                  Maximum cumulé
   df.cummin()                                  Minimum cumulé
   df.diff(periods=1)                           Différence avec la ligne N-1
   df.diff(periods=-1)                          Différence avec la ligne suivante
   df.pct_change()                              Variation en %
   df.pct_change(periods=12)                    Variation sur 12 périodes
   df.rank()                                    Rang de chaque valeur
   df.rank(method="dense")                      Rang dense (sans saut)
   df.rank(method="min")                        Rang minimum (ex-aequo)
   df.rank(method="average")                    Rang moyen (ex-aequo, défaut)
   df.rank(pct=True)                            Rang en percentile
   df.rank(ascending=False)                     Rang décroissant
   df.corr()                                    Matrice de corrélation (Pearson)
   df.corr(method="spearman")                  Corrélation de Spearman
   df.corr(method="kendall")                   Corrélation de Kendall
   df.cov()                                     Matrice de covariance
   df["a"].corr(df["b"])                        Corrélation entre deux Series
   df["a"].cov(df["b"])                         Covariance entre deux Series
   df.dot(autre)                                Produit matriciel
   df.prod()                                    Produit de toutes les valeurs
   df.idxmax()                                  Index de la valeur max
   df.idxmin()                                  Index de la valeur min
   df.nlargest(n, "col")                        N plus grandes valeurs
   df.nsmallest(n, "col")                       N plus petites valeurs
   df.count()                                   Nombre de valeurs non-nulles
   df.eval("c = a + b", inplace=True)           Calcul d'expression
   df.add(autre, fill_value=0)                  Addition avec fill
   df.sub(autre, fill_value=0)                  Soustraction avec fill
   df.mul(autre, fill_value=1)                  Multiplication avec fill
   df.div(autre, fill_value=1)                  Division avec fill
   df.pow(2)                                    Élévation à la puissance
   df.mod(autre)                                Modulo
   df.floordiv(autre)                           Division entière
   df.truediv(autre)                            Division réelle
   df.all()                                     Vrai si toutes valeurs vraies
   df.any()                                     Vrai si au moins une valeur vraie
 EXEMPLES      :
   df[["a","b"]].corr()
   df.nlargest(10, "montant")[["client","montant"]]

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Tri — sort_values, sort_index
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Trie les lignes ou colonnes d'un DataFrame
  POURQUOI     : Ordonner les données pour l'affichage, les analyses ou les jointures.
  CONTEXTE     : Rapports classés, préparation de jointures, classements.
  FONCTIONS PRINCIPALES :
    df.sort_values("col")                        Tri croissant par colonne
    df.sort_values("col", ascending=False)       Tri décroissant
    df.sort_values(["col1","col2"])              Tri multi-colonnes
    df.sort_values(["col1","col2"], ascending=[True,False]) Ordre mixte
    df.sort_values("col", na_position="first") NaN en premier
    df.sort_values("col", na_position="last")   NaN en dernier (défaut)
    df.sort_values("col", key=lambda x: x.str.lower()) Tri avec transformation
    df.sort_values("col", inplace=True)          Tri en place
    df.sort_index()                              Tri par index croissant
    df.sort_index(ascending=False)              Tri par index décroissant
    df.sort_index(axis=1)                        Tri des colonnes par nom
    df.sort_index(level=0)                       Tri sur un niveau de MultiIndex
    df.sort_index(sort_remaining=False)          Ne trie pas les niveaux restants
    df.nlargest(n, "col")                        N plus grandes valeurs (trié)
    df.nsmallest(n, "col")                       N plus petites valeurs (trié)
    df["col"].argsort()                          Indices qui trieraient la colonne
  EXEMPLES     :
    df.sort_values(["région","ca"], ascending=[True, False])
    df.nlargest(5, "chiffre_affaires")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Regroupement et agrégation — groupby
└────────────────────────────────────────────────────────────────────────────────────┘


                                                                                    bible_pandas_exhaustive — page 13/20

 DESCRIPTION : Regroupe les lignes par valeurs et applique des fonctions d'agrégation
 POURQUOI     : Calculer des statistiques par groupe (par région, par catégorie...).
 CONTEXTE     : Tableaux de synthèse, rapports d'agrégation, analyses par segment.
 FONCTIONS PRINCIPALES :
   df.groupby("col")                            Groupe par une colonne
   df.groupby(["col1","col2"])                  Groupe par plusieurs colonnes
   df.groupby("col", as_index=False)            Résultat sans index groupé
   df.groupby("col", dropna=False)              Inclut les groupes NaN
   df.groupby("col", sort=False)                Ne trie pas les groupes
   df.groupby("col", observed=True)             Seulement les catégories observées
   df.groupby("col").sum()                      Somme par groupe
   df.groupby("col").mean()                     Moyenne par groupe
   df.groupby("col").median()                   Médiane par groupe
   df.groupby("col").min()                      Minimum par groupe
   df.groupby("col").max()                      Maximum par groupe
   df.groupby("col").count()                    Comptage (hors NaN) par groupe
   df.groupby("col").std()                      Écart-type par groupe
   df.groupby("col").var()                      Variance par groupe
   df.groupby("col").first()                    Première valeur par groupe
   df.groupby("col").last()                     Dernière valeur par groupe
   df.groupby("col").nunique()                  Valeurs uniques par groupe
   df.groupby("col").size()                     Taille de chaque groupe (avec NaN)
   df.groupby("col").agg("sum")                 Agrégation simple
   df.groupby("col").agg(["sum","mean"])        Plusieurs agrégations
   df.groupby("col").agg({"a":"sum","b":"mean"}) Agrégation différente par col
   df.groupby("col").agg(total=("val","sum"))   Avec renommage (NamedAgg)
   df.groupby("col").agg(                       Exemple complet avec NamedAgg
       total=("montant","sum"),
       moyenne=("montant","mean"),
       nb=("id","nunique"))
   df.groupby("col").apply(fonction)            Fonction personnalisée
   df.groupby("col").transform("mean")          Transforme (même shape que df)
   df.groupby("col").transform(lambda x: x - x.mean()) Transform lambda
   df.groupby("col").filter(lambda x: len(x)>5) Filtre des groupes entiers
   df.groupby("col").cumsum()                   Somme cumulée par groupe
   df.groupby("col").rank()                     Rang au sein du groupe
   df.groupby("col").diff()                     Différence au sein du groupe
   df.groupby("col").pct_change()              Variation % au sein du groupe
   df.groupby("col").head(3)                    3 premières lignes par groupe
   df.groupby("col").tail(3)                    3 dernières lignes par groupe
   df.groupby("col").nth(0)                     N-ième ligne par groupe
   df.groupby("col").sample(n=2)               Échantillon aléatoire par groupe
   df.groupby("col").ngroups                    Nombre de groupes
   df.groupby("col").groups                     Dictionnaire des groupes
   df.groupby("col").get_group("valeur")        Obtient un groupe spécifique
   df.groupby("col").describe()                 Statistiques par groupe
   df.groupby("col").value_counts()             Comptage par groupe
   df.groupby("col").rolling(3).mean()          Rolling au sein du groupe
   df.groupby("col").expanding().sum()          Expanding au sein du groupe
   df.groupby("col").resample("M").sum()        Resample au sein du groupe
   pd.NamedAgg(column="val", aggfunc="sum")     Agrégation nommée
   pd.Grouper(freq="ME")                        Grouper temporel mensuel
   pd.Grouper(key="date", freq="W")             Grouper sur une colonne date
 EXEMPLES     :
   df.groupby("région", as_index=False).agg(
       ca_total=("montant", "sum"),
       nb_clients=("client_id", "nunique"),
       panier_moyen=("montant", "mean")
   )

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Fusion et jointure — merge, join, concat
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Combine plusieurs DataFrames entre eux
  POURQUOI     : Enrichir les données, recouper des tables, assembler des datasets.
  CONTEXTE     : Jointures de tables, assemblage de datasets, ETL.
  FONCTIONS PRINCIPALES :
    pd.merge(df1, df2, on="col")                 Jointure sur une colonne commune
    pd.merge(df1, df2, on=["c1","c2"])          Jointure multi-colonnes
    pd.merge(df1, df2, how="inner")              Jointure interne (défaut)
    pd.merge(df1, df2, how="left")               Jointure gauche
    pd.merge(df1, df2, how="right")              Jointure droite
    pd.merge(df1, df2, how="outer")              Jointure externe complète
    pd.merge(df1, df2, how="cross")              Produit cartésien
    pd.merge(df1, df2, left_on="a", right_on="b") Colonnes de jointure différentes


                                                                                   bible_pandas_exhaustive — page 14/20

   pd.merge(df1, df2, left_index=True, right_on="col") Index gauche + col droite
   pd.merge(df1, df2, left_on="col", right_index=True) Col gauche + index droit
   pd.merge(df1, df2, left_index=True, right_index=True) Sur les index
   pd.merge(df1, df2, suffixes=("_g","_d"))     Suffixes en cas de doublon
   pd.merge(df1, df2, indicator=True)           Colonne _merge pour diagnostic
   pd.merge(df1, df2, validate="one_to_one")    Valide le type de relation
   pd.merge(df1, df2, validate="one_to_many")   Valide relation 1-N
   pd.merge(df1, df2, validate="many_to_one")   Valide relation N-1
   pd.merge_asof(df1, df2, on="date")           Jointure approximative (timeseries)
   pd.merge_asof(df1, df2, on="date", direction="backward") Valeur précédente
   pd.merge_asof(df1, df2, on="date", direction="forward") Valeur suivante
   pd.merge_asof(df1, df2, on="date", direction="nearest") Valeur la plus proche
   pd.merge_asof(df1, df2, on="date", tolerance=pd.Timedelta("1D")) Tolérance
   pd.merge_ordered(df1, df2, on="date")        Jointure avec tri
   pd.merge_ordered(df1, df2, on="date", fill_method="ffill") Avec remplissage
   df1.join(df2, how="left")                    Jointure sur les index
   df1.join(df2, on="col")                      Jointure df1.col = df2.index
   df1.join([df2, df3])                         Jointure multiple
   df1.join(df2, lsuffix="_g", rsuffix="_d")   Suffixes
   pd.concat([df1, df2])                        Empile verticalement (axis=0)
   pd.concat([df1, df2], axis=1)               Empile horizontalement
   pd.concat([df1, df2], ignore_index=True)     Réinitialise l'index
   pd.concat([df1, df2], keys=["a","b"])        Ajoute un niveau d'index
   pd.concat([df1, df2], join="inner")          Garde seulement les colonnes communes
   pd.concat([df1, df2], join="outer")          Garde toutes les colonnes (défaut)
   pd.concat([df1, df2], verify_integrity=True) Vérifie les index dupliqués
   pd.concat([df1, df2], sort=True)             Trie les colonnes
   df1.combine(df2, func)                        Combine avec une fonction
   df1.combine_first(df2)                        df1 prioritaire, df2 pour combler
   df1.update(df2)                               Met à jour df1 avec df2 (in-place)
   df1.align(df2)                               Aligne deux DataFrames sur les index
   df1.align(df2, join="inner")                 Aligne avec jointure interne
 EXEMPLES     :
   df = pd.merge(clients, commandes, on="client_id", how="left")
   df = pd.concat([df_2022, df_2023, df_2024], ignore_index=True)
   df = pd.merge_asof(prix, événements, on="date", direction="backward")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Pivotement et restructuration
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Restructure la forme du DataFrame (long/large, pivot, melt)
  POURQUOI     : Passer d'un format long à large ou inversement selon les besoins.
  CONTEXTE     : Préparation pour visualisation, tableaux croisés, reshaping.
  FONCTIONS PRINCIPALES :
    df.pivot(index="i", columns="c", values="v") Pivote sans agrégation
    df.pivot(index="i", columns="c")              Pivote toutes les colonnes
    df.pivot_table(index="i", columns="c",         Pivote avec agrégation
                    values="v", aggfunc="sum")
    df.pivot_table(..., fill_value=0)             Remplace NaN par 0
    df.pivot_table(..., margins=True)             Ajoute les totaux (ligne/colonne)
    df.pivot_table(..., margins_name="Total")     Nom des totaux
    df.pivot_table(..., aggfunc=["sum","mean"])   Plusieurs fonctions d'agrégation
    pd.pivot_table(df, values="v", index="i",      Fonction top-level
                    columns="c", aggfunc="mean")
    df.melt(id_vars=["id"])                         Long format (toutes colonnes)
    df.melt(id_vars=["id"], value_vars=["a","b"])   Long format (colonnes choisies)
    df.melt(var_name="variable", value_name="val") Noms personnalisés
    df.melt(id_vars=["id"], ignore_index=False)    Conserve l'index d'origine
    pd.melt(df, id_vars=["id"])                     Fonction top-level
    pd.wide_to_long(df, stubnames=["val"],          Large → long avec suffixes
                     i="id", j="année")
    pd.wide_to_long(df, stubnames=["val"],
                     i="id", j="année", sep="_")   Avec séparateur
    df.stack()                                       Colonnes → index (long)
    df.stack(level=-1)                               Dernier niveau de colonnes
    df.stack(future_stack=True)                      Nouveau comportement (pandas 2.x)
    df.unstack()                                     Index → colonnes (large)
    df.unstack(level=0)                              Premier niveau d'index
    df.unstack(fill_value=0)                         Remplace NaN
    pd.crosstab(df["a"], df["b"])                   Tableau croisé de fréquences
    pd.crosstab(df["a"], df["b"], normalize=True)   En proportions
    pd.crosstab(df["a"], df["b"], normalize="index") Normalise par ligne
    pd.crosstab(df["a"], df["b"], values=df["v"],   Tableau croisé avec valeurs
                 aggfunc="sum")
    pd.crosstab(df["a"], df["b"], margins=True)     Avec totaux


                                                                                   bible_pandas_exhaustive — page 15/20

   df.explode("col")                                Explose une liste en lignes
   df.explode(["c1","c2"])                          Explose plusieurs colonnes
   df.explode("col", ignore_index=True)             Réinitialise l'index
   df.squeeze()                                     Réduit les dimensions inutiles
   df.transpose()                                   Transpose lignes/colonnes
   df.T                                             Raccourci transpose
 EXEMPLES     :
   tableau = df.pivot_table(index="région", columns="catégorie",
                            values="montant", aggfunc="sum", fill_value=0,
                            margins=True, margins_name="TOTAL")
   df_long = df.melt(id_vars=["date","région"], var_name="produit", value_name="ventes")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Fenêtres glissantes — rolling, expanding, ewm
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Calcule des statistiques sur des fenêtres glissantes ou cumulées
  POURQUOI     : Lissage de séries temporelles, moyennes mobiles, tendances.
  CONTEXTE     : Finance, séries temporelles, détection de tendances.
  FONCTIONS PRINCIPALES :
    df.rolling(N)                                Fenêtre glissante de N périodes
    df.rolling(N).mean()                         Moyenne mobile
    df.rolling(N).sum()                          Somme glissante
    df.rolling(N).std()                          Écart-type glissant
    df.rolling(N).var()                          Variance glissante
    df.rolling(N).min()                          Minimum glissant
    df.rolling(N).max()                          Maximum glissant
    df.rolling(N).median()                       Médiane glissante
    df.rolling(N).quantile(0.25)                Quantile glissant
    df.rolling(N).corr(autre)                    Corrélation glissante
    df.rolling(N).cov(autre)                     Covariance glissante
    df.rolling(N).apply(func)                    Fonction personnalisée glissante
    df.rolling(N).apply(func, raw=True)          Passe un array numpy (plus rapide)
    df.rolling(N).agg(["mean","std"])            Plusieurs agrégations
    df.rolling(N, min_periods=1)                 Périodes minimum requises
    df.rolling(N, center=True)                   Fenêtre centrée
    df.rolling(N, win_type="gaussian")           Fenêtre gaussienne
    df.rolling(N, win_type="hamming")            Fenêtre de Hamming
    df.rolling("7D")                             Fenêtre glissante temporelle
    df.rolling("30D", min_periods=1)             30 jours, dès 1 valeur disponible
    df.expanding()                               Fenêtre croissante depuis début
    df.expanding().mean()                        Moyenne cumulative
    df.expanding().sum()                         Somme cumulative
    df.expanding().std()                         Écart-type cumulé
    df.expanding().min()                         Minimum cumulé
    df.expanding().max()                         Maximum cumulé
    df.expanding(min_periods=10)                 Minimum de périodes
    df.ewm(span=N)                               Lissage exponentiel (par span)
    df.ewm(span=N).mean()                        Moyenne mobile exponentielle
    df.ewm(span=N).std()                         Écart-type exponentiel
    df.ewm(span=N).var()                         Variance exponentielle
    df.ewm(span=N).corr()                        Corrélation exponentielle
    df.ewm(alpha=0.3)                            Lissage avec alpha (0 < α ≤ 1)
    df.ewm(halflife="7D")                        Demi-vie temporelle
    df.ewm(halflife=7, times=df["date"])         Demi-vie en unités de temps réelles
    df.ewm(com=N)                                Centre de masse
    df.ewm(adjust=True)                          Avec biais initial (défaut)
    df.ewm(adjust=False)                         Sans correction de biais
    df.ewm(ignore_na=True)                       Ignore les NaN dans le calcul
  EXEMPLES     :
    df["ma_7j"] = df["close"].rolling(7).mean()
    df["ema_30"] = df["close"].ewm(span=30).mean()
    df["vol_30j"] = df["rendement"].rolling(30).std() * (252**0.5)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Application de fonctions — apply, map, transform, pipe
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Applique des fonctions personnalisées sur les données
  POURQUOI     : Transformer les données avec une logique métier personnalisée.
  CONTEXTE     : Feature engineering, transformations complexes, normalisation.
  FONCTIONS PRINCIPALES :
    df.apply(func)                               Applique func sur chaque colonne
    df.apply(func, axis=1)                       Applique func sur chaque ligne
    df.apply(func, result_type="expand")         Résultat expansé en colonnes
    df.apply(func, result_type="reduce")         Résultat réduit
    df.apply(func, result_type="broadcast")      Même shape que l'entrée


                                                                                   bible_pandas_exhaustive — page 16/20

   df.apply(func, args=(arg1,))                 Arguments positionnels
   df.apply(func, kwarg=val)                    Arguments nommés
   df["col"].apply(func)                        Applique func sur une Series
   df["col"].apply(func, convert_dtype=True)   Infère le type de retour
   df["col"].map(func)                          Mappe element-par-element
   df["col"].map({"a": 1, "b": 2})             Mappe via un dictionnaire
   df["col"].map({"a": 1}, na_action="ignore") Ignore les NaN
   df.map(func)                                 Applique func sur chaque cellule
   df.map(func, na_action="ignore")            Ignore les NaN
   df.applymap(func)                            Identique à map (déprécié)
   df.transform(func)                           Transforme, retourne même shape
   df.transform(["mean","std"])                 Plusieurs transformations
   df.transform({"col1":"sum","col2":"mean"}) Différentes transfo par colonne
   df.groupby("col").transform("mean")          Transforme par groupe
   df.groupby("col").transform(lambda x: (x - x.mean()) / x.std())
   df.agg(func)                                 Agrège sur l'axe
   df.agg(["sum","mean"])                       Plusieurs agrégations
   df.agg({"col1":"sum","col2":"mean"})         Agrégation par colonne
   df.pipe(func)                                Applique func au DataFrame entier
   df.pipe(func, arg=val)                       Avec arguments supplémentaires
   df.pipe(func1).pipe(func2).pipe(func3)       Chaînage de fonctions
   pd.eval("df['c'] = df['a'] + df['b']")      Évalue une expression globale
 EXEMPLES     :
   df["score_norm"] = df.groupby("groupe")["score"].transform(
       lambda x: (x - x.mean()) / x.std())
   df.apply(lambda row: row["a"] * row["b"] if row["flag"] else 0, axis=1)
   df.pipe(nettoyer).pipe(enrichir).pipe(normaliser)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [df] Catégories — astype("category"), cat.*
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Gère les données catégorielles pour optimiser mémoire et performance
  POURQUOI     : Les colonnes catégorielles occupent moins de mémoire et
                 permettent un tri ordonné et des opérations groupby plus rapides.
  CONTEXTE     : Variables qualitatives, encodage, optimisation mémoire.
  FONCTIONS PRINCIPALES :
    df["col"].astype("category")                  Convertit en catégorielle
    pd.Categorical(["a","b","a"])                Crée une Series catégorielle
    pd.CategoricalDtype(categories=["a","b"],    Dtype ordonné
                        ordered=True)
    df["col"].cat.categories                      Liste des catégories
    df["col"].cat.codes                           Codes numériques des catégories
    df["col"].cat.ordered                         Vrai si ordonné
    df["col"].cat.add_categories(["c"])          Ajoute des catégories
    df["col"].cat.remove_categories(["a"])       Supprime des catégories
    df["col"].cat.remove_unused_categories()     Supprime les catégories vides
    df["col"].cat.set_categories(["a","b"])      Redéfinit les catégories
    df["col"].cat.rename_categories({"a":"A"}) Renomme les catégories
    df["col"].cat.reorder_categories(liste)      Réordonne les catégories
    df["col"].cat.as_ordered()                   Rend la colonne ordonnée
    df["col"].cat.as_unordered()                Rend la colonne non-ordonnée
    pd.get_dummies(df["col"])                    One-hot encoding
    pd.get_dummies(df, columns=["c1","c2"])      One-hot sur colonnes spécifiques
    pd.get_dummies(df, drop_first=True)          One-hot sans première catégorie
    pd.get_dummies(df, dtype=int)                Résultat en entiers (0/1)
    pd.from_dummies(df_dummies)                  Inverse du one-hot encoding
    pd.factorize(df["col"])                      Encodage numérique + index
    pd.factorize(df["col"], sort=True)           Encodage trié
    pd.factorize(df["col"], na_sentinel=-1)      Sentinel pour NaN
    pd.cut(df["col"], bins=5)                    Discrétisation en intervalles égaux
    pd.cut(df["col"], bins=[0,10,50,100])        Discrétisation avec bornes
    pd.cut(df["col"], bins=5, labels=["TBas","Bas","Moy","Haut","THaut"])
    pd.cut(df["col"], bins=5, right=False)       Intervalles ouverts à droite
    pd.cut(df["col"], bins=5, include_lowest=True) Inclut la valeur minimale
    pd.cut(df["col"], bins=5, retbins=True)      Retourne aussi les bornes
    pd.qcut(df["col"], q=4)                      Discrétisation par quantiles
    pd.qcut(df["col"], q=4, labels=["Q1","Q2","Q3","Q4"])
    pd.qcut(df["col"], q=4, duplicates="drop") Supprime les bornes dupliquées
  EXEMPLES     :
    df["taille"] = pd.Categorical(df["taille"], categories=["S","M","L","XL"], ordered=True)
    dummies = pd.get_dummies(df[["sexe","région"]], drop_first=True, dtype=int)
    df["tranche_age"] = pd.cut(df["age"], bins=[0,18,35,60,100],
                                labels=["mineur","jeune","adulte","senior"])

┌────────────────────────────────────────────────────────────────────────────────────┐


                                                                                    bible_pandas_exhaustive — page 17/20

│ [df] Index et MultiIndex
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Manipule les index simples et hiérarchiques
  POURQUOI     : L'index est la clé d'accès aux données et des jointures efficaces.
  CONTEXTE     : Données hiérarchiques, séries temporelles, jointures par index.
  FONCTIONS PRINCIPALES :
    df.set_index("col")                          Définit une colonne comme index
    df.set_index(["col1","col2"])               Index MultiIndex
    df.set_index("col", drop=False)             Garde la colonne dans le df
    df.set_index("col", append=True)            Ajoute au MultiIndex existant
    df.reset_index()                             Remet l'index en colonne
    df.reset_index(drop=True)                    Supprime l'index
    df.reset_index(level=0)                      Remet seulement le niveau 0
    df.index.rename("nom")                       Renomme l'index
    df.index.rename(["n1","n2"])                Renomme un MultiIndex
    df.reindex(nouvel_index)                     Réindexe (NaN si manquant)
    df.reindex(nouvel_index, method="ffill")    Remplit les valeurs manquantes
    df.reindex(nouvel_index, fill_value=0)      Remplit avec une valeur fixe
    df.reindex(colonnes, axis=1)                Réindexe les colonnes
    df.sort_index()                              Trie par index
    df.sort_index(ascending=False)              Trie par index décroissant
    df.sort_index(level=0)                       Trie par niveau d'index
    df.index.is_unique                           Vrai si l'index est unique
    df.index.is_monotonic_increasing            Vrai si index croissant
    df.index.is_monotonic_decreasing            Vrai si index décroissant
    df.index.duplicated()                        Masque des index dupliqués
    df.index.get_loc("label")                   Position d'un label dans l'index
    df.index.get_level_values(0)                Valeurs d'un niveau de MultiIndex
    pd.MultiIndex.from_tuples(liste)            MultiIndex depuis tuples
    pd.MultiIndex.from_product([L1,L2])         MultiIndex produit cartésien
    pd.MultiIndex.from_frame(df)               MultiIndex depuis DataFrame
    pd.MultiIndex.from_arrays([a1,a2])          MultiIndex depuis arrays
    df.xs("val", level=0)                        Coupe transversale niveau 0
    df.xs(("val1","val2"))                       Coupe transversale MultiIndex
    df.swaplevel(0, 1)                           Échange deux niveaux d'index
    df.droplevel(0)                              Supprime un niveau d'index
    df.unstack(level=0)                          Transforme niveau index en colonnes
    df.unstack(level="nom")                      Par nom de niveau
    df.stack()                                   Transforme colonnes en index
    pd.IndexSlice                               Objet pour slicing MultiIndex
    df.loc[pd.IndexSlice[:,"val"], :]           Slice sur niveau 1
  EXEMPLES     :
    df = df.set_index(["année","mois"]).sort_index()
    df.xs(2024, level="année")
    idx = pd.IndexSlice
    df.loc[idx[2024, "Jan":"Mar"], :]

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [pd] Fonctions utilitaires top-level
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Fonctions pandas accessibles directement via pd.*
  POURQUOI      : Opérations générales non liées à un DataFrame spécifique.
  CONTEXTE      : Manipulation de données, conversions, utilitaires.
  FONCTIONS PRINCIPALES :
    pd.to_numeric(série, errors="coerce")        Convertit en numérique
    pd.to_numeric(série, errors="ignore")        Laisse tel quel si erreur
    pd.to_numeric(série, downcast="integer")     Downcast vers entier minimal
    pd.to_datetime(série)                         Convertit en datetime
    pd.to_timedelta(série)                        Convertit en timedelta
    pd.to_pickle(obj, "f.pkl")                   Sérialise un objet
    pd.unique(série)                              Valeurs uniques (plus rapide que .unique())
    pd.isna(valeur)                               Teste si NaN / NaT / None
    pd.notna(valeur)                              Teste si non-nul
    pd.isnull(valeur)                             Identique à isna
    pd.notnull(valeur)                            Identique à notna
    pd.concat(liste_df)                           Concatène des DataFrames
    pd.merge(df1, df2)                            Fusionne deux DataFrames
    pd.pivot(df)                                  Pivote un DataFrame
    pd.pivot_table(df)                            Tableau croisé dynamique
    pd.melt(df)                                   Format long
    pd.crosstab(a, b)                             Tableau croisé de fréquences
    pd.cut(série, bins)                           Discrétisation par intervalles
    pd.qcut(série, q)                             Discrétisation par quantiles
    pd.factorize(série)                           Encodage numérique
    pd.get_dummies(df)                            One-hot encoding


                                                                                    bible_pandas_exhaustive — page 18/20

   pd.from_dummies(df)                          Inverse one-hot
   pd.json_normalize(data)                     Normalise un JSON imbriqué
   pd.lreshape(df, groups)                      Reshape format long
   pd.wide_to_long(df, stubnames, i, j)        Large → long
   pd.eval(expression)                          Évalue une expression string
   pd.eval(expression, target=df)              Évalue et stocke dans un df
   pd.set_option("display.max_rows", 100)       Configure l'affichage
   pd.set_option("display.max_columns", None)   Affiche toutes les colonnes
   pd.set_option("display.width", None)         Largeur d'affichage automatique
   pd.set_option("display.float_format", "{:.2f}".format)   Format flottants
   pd.set_option("display.max_colwidth", None) Largeur max des colonnes texte
   pd.set_option("mode.chained_assignment", None) Désactive l'avertissement
   pd.get_option("display.max_rows")            Lit une option
   pd.reset_option("display.max_rows")          Remet l'option par défaut
   pd.reset_option("all")                       Remet toutes les options par défaut
   pd.describe_option("display.max_rows")       Décrit une option
   pd.option_context("display.max_rows", 50)   Contexte d'option temporaire
   pd.options.display.max_rows = 100            Accès direct aux options
   pd.show_versions()                           Affiche les versions installées
   pd.infer_freq(index)                         Infère la fréquence d'un index
   pd.offsets.Day(1)                            Offset d'un jour
   pd.offsets.MonthEnd()                        Fin de mois
   pd.offsets.BusinessDay()                     Jour ouvrable
   pd.testing.assert_frame_equal(df1, df2)     Teste l'égalité (tests unitaires)
   pd.testing.assert_frame_equal(df1, df2,     Test avec tolérance numérique
       check_exact=False, rtol=1e-5)
   pd.testing.assert_series_equal(s1, s2)      Teste l'égalité de Series
   pd.testing.assert_index_equal(i1, i2)       Teste l'égalité d'index
   pd.array(data, dtype)                        Crée un ExtensionArray
   pd.api.types.is_numeric_dtype(df["col"])    Teste si type numérique
   pd.api.types.is_string_dtype(df["col"])     Teste si type chaîne
   pd.api.types.is_datetime64_dtype(df["col"]) Teste si type datetime
   pd.api.types.is_categorical_dtype(df["col"]) Teste si type catégoriel
 EXEMPLES     :
   pd.set_option("display.max_columns", None)
   with pd.option_context("display.float_format", "{:.2f}".format):
       print(df)
   df["id"] = pd.to_numeric(df["id"], errors="coerce")
   data = pd.json_normalize(json_data, record_path="items", meta=["date","source"])

========================================================================================
  RÉCAPITULATIF DES FORMATS DE FICHIERS SUPPORTÉS PAR PANDAS
========================================================================================

 FORMAT      LECTURE                ÉCRITURE             NOTES
 ─────────────────────────────────────────────────────────────────────────────────
 CSV         pd.read_csv()          df.to_csv()          Format universel
 TSV         pd.read_table()        df.to_csv(sep="\t") Tabulation comme sépar.
 FWF         pd.read_fwf()          —                    Largeur fixe
 Excel .xlsx pd.read_excel()        df.to_excel()        Multi-feuilles via ExcelWriter
 Excel .xls pd.read_excel()         df.to_excel()        Ancien format Excel
 Excel .ods pd.read_excel()         df.to_excel()        OpenDocument Spreadsheet
 JSON        pd.read_json()         df.to_json()         Multiples orientations
 JSONL       pd.read_json(lines=T) df.to_json(lines=T) Une ligne = un objet
 JSON imbriq pd.json_normalize()    —                    Normalise les sous-objets
 Parquet     pd.read_parquet()      df.to_parquet()      Colonnaire, compressé
 Feather     pd.read_feather()      df.to_feather()      Échange rapide Python/R
 HDF5        pd.read_hdf()          df.to_hdf()          Requêtable, gros volumes
 Pickle      pd.read_pickle()       df.to_pickle()       Sérialisation Python
 SQL         pd.read_sql()          df.to_sql()          Toutes bases via connexion
 HTML        pd.read_html()         df.to_html()         Tableaux web
 XML         pd.read_xml()          df.to_xml()          Données structurées
 Stata .dta pd.read_stata()         df.to_stata()        Logiciel statistique
 SAS         pd.read_sas()          —                    Logiciel SAS
 SPSS .sav   pd.read_spss()         —                    Logiciel SPSS
 ORC         pd.read_orc()          df.to_orc()          Colonnaire (Big Data)
 Clipboard   pd.read_clipboard()    df.to_clipboard()    Presse-papiers système
 Markdown    —                      df.to_markdown()     Retourne une chaîne
 LaTeX       —                      df.to_latex()        Retourne une chaîne
 dict Python —                      df.to_dict()         Vers structure Python
 numpy array —                      df.to_numpy()        Vers array NumPy

 ── RÉCAPITULATIF ExcelWriter ────────────────────────────────────────────────────
 USE CASE                                  SOLUTION
 ─────────────────────────────────────────────────────────────────────────────────


                                                                                     bible_pandas_exhaustive — page 19/20

 1 df → 1 feuille                          df.to_excel("f.xlsx")
 N df → N feuilles                         pd.ExcelWriter + .to_excel() dans with
 Ajouter une feuille à un fichier existant pd.ExcelWriter(mode="a")
 Remplacer une feuille existante           pd.ExcelWriter(if_sheet_exists="replace")
 Plusieurs df sur la même feuille          to_excel(writer, startrow=..., startcol=...)
 Une feuille par groupe                    groupby() + boucle + ExcelWriter
 Figer lignes/colonnes                     to_excel(freeze_panes=(1,0))
 Lire toutes les feuilles                  pd.read_excel(sheet_name=None) → dict

========================================================================================




                                                                                   bible_pandas_exhaustive — page 20/20
```
