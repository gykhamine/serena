```text
========================================================================================
  BIBLE PYTHON-DOCX — RÉFÉRENCE EXHAUSTIVE DU MODULE
  LÉGENDE : [doc] = Document | [par] = Paragraph | [run] = Run | [tbl] = Table
            [cell] = Cell | [sec] = Section | [sty] = Style | [img] = Image
            [lst] = List | [hdr] = Header/Footer | [fmt] = Format/Dimension
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [doc]  Créer et ouvrir un document  —  Document()                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Créer un nouveau document Word ou ouvrir un fichier .docx existant.
  POURQUOI     : Point d'entrée unique de toute opération python-docx.
  CONTEXTE     : Génération de rapports, lettres, factures, exports Word.

  ── CRÉATION / OUVERTURE ──────────────────────────────────────────────────────────
    from docx import Document

    doc = Document()                               Nouveau document vide (modèle défaut)
    doc = Document("fichier.docx")                 Ouvre un fichier existant
    doc = Document("modele.docx")                  Ouvre un modèle comme base
    doc = Document(io.BytesIO(bytes_data))          Ouvre depuis un objet bytes en mémoire

  ── SAUVEGARDE ────────────────────────────────────────────────────────────────────
    doc.save("sortie.docx")                        Sauvegarde dans un fichier
    doc.save(buffer)                               Sauvegarde dans un buffer (BytesIO, etc.)

    import io
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    contenu = buf.read()                           Récupère le .docx en bytes

  ── ATTRIBUTS DU DOCUMENT ─────────────────────────────────────────────────────────
    doc.paragraphs                                 Liste de tous les paragraphes
    doc.tables                                     Liste de tous les tableaux
    doc.sections                                   Liste des sections
    doc.styles                                     Gestionnaire de styles
    doc.part                                       Partie du document (OPC)
    doc.core_properties                            Métadonnées du document
    doc.settings                                   Paramètres du document
    doc.inline_shapes                              Images et objets inline
    doc.element                                    Élément XML racine (lxml)

  ── MÉTADONNÉES (core_properties) ────────────────────────────────────────────────
    doc.core_properties.title                      Titre du document
    doc.core_properties.title = "Mon Rapport"      Définit le titre
    doc.core_properties.author                     Auteur
    doc.core_properties.author = "Alice"           Définit l'auteur
    doc.core_properties.subject                    Sujet
    doc.core_properties.description                Description
    doc.core_properties.keywords                   Mots-clés
    doc.core_properties.created                    Date de création (datetime)
    doc.core_properties.modified                   Date de modification (datetime)
    doc.core_properties.last_modified_by           Dernier modificateur
    doc.core_properties.revision                   Numéro de révision
    doc.core_properties.category                   Catégorie
    doc.core_properties.content_status             Statut du contenu
    doc.core_properties.identifier                 Identifiant
    doc.core_properties.language                   Langue
    doc.core_properties.version                    Version

  ── ITÉRATION SUR LE CONTENU ─────────────────────────────────────────────────────
    for para in doc.paragraphs:                    Itère sur les paragraphes
        print(para.text)

    for table in doc.tables:                       Itère sur les tableaux
        for row in table.rows:
            for cell in row.cells:
                print(cell.text)

    # Itération complète (paragraphes ET tableaux, dans l'ordre)
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    def iter_block_items(document):
        """Itère sur paragraphes et tableaux dans l'ordre du document."""
        from docx.table import _Cell
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.text.paragraph import Paragraph
        from docx.table import Table
        parent = document.element.body
        for child in parent.iterchildren():
            if child.tag == qn("w:p"):
                yield Paragraph(child, parent)
            elif child.tag == qn("w:tbl"):
                yield Table(child, parent)

  EXEMPLES     :
    from docx import Document
    doc = Document()
    doc.core_properties.title = "Rapport Mensuel"
    doc.core_properties.author = "Service RH"
    doc.add_paragraph("Introduction du rapport.")
    doc.save("rapport.docx")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [par]  Paragraphes  —  add_paragraph / Paragraph                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Ajouter et formater des paragraphes de texte.
  POURQUOI     : Unité de base du contenu Word : titres, corps, listes, légendes.
  CONTEXTE     : Tout texte dans Word est contenu dans un paragraphe.

  ── AJOUT DE PARAGRAPHES ─────────────────────────────────────────────────────────
    doc.add_paragraph()                            Paragraphe vide
    doc.add_paragraph("Texte simple")              Paragraphe avec texte
    doc.add_paragraph("Texte", style="Normal")     Avec style nommé
    doc.add_paragraph("Titre 1", style="Heading 1") Titre de niveau 1
    doc.add_paragraph("Titre 2", style="Heading 2") Titre de niveau 2
    doc.add_paragraph("Titre 3", style="Heading 3") Titre de niveau 3
    doc.add_paragraph("Corps", style="Body Text")  Corps de texte
    doc.add_paragraph("• Élément", style="List Bullet") Puce
    doc.add_paragraph("1. Élément", style="List Number") Numérotée
    doc.add_paragraph("— Élément", style="List Bullet 2") Puce niveau 2
    doc.add_paragraph("", style="Normal")          Ligne vide

    # Insérer avant un paragraphe existant
    from docx.oxml import OxmlElement
    para_ref = doc.paragraphs[2]
    nouveau = doc.add_paragraph("Texte inséré")
    para_ref._element.addprevious(nouveau._element)

  ── PROPRIÉTÉS D'UN PARAGRAPHE ───────────────────────────────────────────────────
    para.text                                      Texte complet (lecture)
    para.runs                                      Liste des runs du paragraphe
    para.style                                     Style courant
    para.style.name                                Nom du style
    para.paragraph_format                          Objet de formatage
    para.alignment                                 Alignement (WD_ALIGN_PARAGRAPH)
    para.add_run("texte")                          Ajoute un run au paragraphe
    para.add_run("texte", style="Strong")          Run avec style
    para.insert_paragraph_before("texte")         Insère un paragraphe avant
    para.clear()                                   Supprime tous les runs
    para.add_hyperlink(url, text)                  Lien hypertexte (voir section dédiée)

  ── FORMATAGE DU PARAGRAPHE (paragraph_format) ───────────────────────────────────
    from docx.util import Pt, Cm, Inches, Emu

    pf = para.paragraph_format

    pf.alignment                                   Alignement horizontal
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT         Gauche
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER       Centré
    pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT        Droite
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY      Justifié
    pf.alignment = WD_ALIGN_PARAGRAPH.DISTRIBUTE   Distribué

    pf.space_before                                Espace avant (EMU)
    pf.space_before = Pt(6)                        6 pts avant le paragraphe
    pf.space_before = Pt(0)                        Aucun espace avant
    pf.space_after                                 Espace après
    pf.space_after = Pt(6)                         6 pts après
    pf.space_after = Pt(0)                         Aucun espace après

    pf.line_spacing                                Interligne (None=auto)
    pf.line_spacing = Pt(14)                       Interligne fixe 14 pts
    pf.line_spacing = 1.5                          Interligne 1,5× (float)
    pf.line_spacing = 2.0                          Double interligne
    pf.line_spacing_rule                           Règle d'interligne
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE  Simple
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE  Double
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY Fixe
    pf.line_spacing_rule = WD_LINE_SPACING.AT_LEAST Au moins
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE Multiple
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE 1,5×

    pf.left_indent                                 Retrait gauche
    pf.left_indent = Cm(1)                         1 cm gauche
    pf.left_indent = Pt(36)                        36 pts gauche
    pf.right_indent                                Retrait droit
    pf.right_indent = Cm(1)                        1 cm droit
    pf.first_line_indent                           Retrait première ligne
    pf.first_line_indent = Pt(18)                  Alinéa de 18 pts
    pf.first_line_indent = Pt(-18)                 Retrait négatif (liste)

    pf.keep_together                               Garde le paragraphe sur une page
    pf.keep_together = True
    pf.keep_with_next                              Lie au paragraphe suivant
    pf.keep_with_next = True
    pf.page_break_before                           Saut de page avant
    pf.page_break_before = True
    pf.widow_control                               Contrôle veuves/orphelines
    pf.widow_control = True

    pf.tab_stops                                   Collection de tabulations
    pf.tab_stops.add_tab_stop(Cm(5))              Tabulation à 5 cm
    pf.tab_stops.add_tab_stop(Cm(10),
        WD_TAB_ALIGNMENT.RIGHT)                    Tabulation droite à 10 cm
    pf.tab_stops.add_tab_stop(Cm(8),
        WD_TAB_ALIGNMENT.CENTER,
        WD_TAB_LEADER.DOTS)                        Tabulation avec points de conduite

  ── ALIGNEMENTS ──────────────────────────────────────────────────────────────────
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    WD_ALIGN_PARAGRAPH.LEFT                        Gauche (défaut)
    WD_ALIGN_PARAGRAPH.CENTER                      Centré
    WD_ALIGN_PARAGRAPH.RIGHT                       Droite
    WD_ALIGN_PARAGRAPH.JUSTIFY                     Justifié
    WD_ALIGN_PARAGRAPH.JUSTIFY_LOW                 Justifié faible
    WD_ALIGN_PARAGRAPH.JUSTIFY_MED                 Justifié moyen
    WD_ALIGN_PARAGRAPH.JUSTIFY_HI                  Justifié haut
    WD_ALIGN_PARAGRAPH.DISTRIBUTE                  Distribué
    WD_ALIGN_PARAGRAPH.THAI_JUSTIFY                Justifié thaï

  EXEMPLES     :
    from docx.util import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    para = doc.add_paragraph("Paragraphe justifié avec espacement.")
    pf = para.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.15
    pf.left_indent = Cm(0)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [run]  Runs — formatage du texte inline                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Un Run est une portion de texte dans un paragraphe partageant le même format.
  POURQUOI     : Appliquer gras, italique, couleur, police à des portions de texte.
  CONTEXTE     : Mise en valeur de mots, titres colorés, texte mixte.

  ── AJOUT ET ACCÈS ────────────────────────────────────────────────────────────────
    run = para.add_run("Texte")                    Ajoute un run au paragraphe
    run = para.add_run("Texte", style="Strong")    Avec style prédéfini
    para.runs                                      Liste de tous les runs
    run.text                                       Texte du run
    run.text = "Nouveau texte"                     Modifie le texte

  ── ATTRIBUTS DE FORMATAGE ────────────────────────────────────────────────────────
    run.bold                                       Gras (True/False/None)
    run.bold = True                                Active le gras
    run.bold = False                               Désactive explicitement
    run.bold = None                                Hérite du style

    run.italic                                     Italique
    run.italic = True
    run.italic = False

    run.underline                                  Souligné (True/False/None)
    run.underline = True                           Soulignement simple
    run.underline = WD_UNDERLINE.SINGLE            Simple
    run.underline = WD_UNDERLINE.DOUBLE            Double
    run.underline = WD_UNDERLINE.THICK             Épais
    run.underline = WD_UNDERLINE.DOTTED            Pointillé
    run.underline = WD_UNDERLINE.DASH              Tirets
    run.underline = WD_UNDERLINE.DOT_DASH          Point-tiret
    run.underline = WD_UNDERLINE.WAVE              Ondulé
    run.underline = WD_UNDERLINE.WORDS             Mots seulement

    run.strike                                     Barré simple
    run.strike = True
    run.double_strike                              Barré double
    run.double_strike = True

    run.all_caps                                   Majuscules
    run.all_caps = True
    run.small_caps                                 Petites majuscules
    run.small_caps = True
    run.shadow                                     Ombre
    run.shadow = True
    run.emboss                                     Relief
    run.emboss = True
    run.imprint                                    Empreinte
    run.imprint = True
    run.hidden                                     Texte masqué
    run.hidden = True

    run.subscript                                  Indice
    run.subscript = True
    run.superscript                                Exposant
    run.superscript = True

    run.no_proof                                   Désactive la vérification orthographique
    run.no_proof = True

    run.snap_to_grid                               Alignement sur grille
    run.rtl                                        Texte droite-à-gauche
    run.rtl = True

  ── POLICE (run.font) ─────────────────────────────────────────────────────────────
    from docx.util import Pt
    from docx.dml.color import RGBColor

    font = run.font

    font.name                                      Nom de la police
    font.name = "Calibri"                          Calibri
    font.name = "Arial"                            Arial
    font.name = "Times New Roman"                  Times New Roman
    font.name = "Courier New"                      Courier New (monospace)
    font.name = "Verdana"                          Verdana
    font.name = "Georgia"                          Georgia

    font.size                                      Taille (EMU)
    font.size = Pt(11)                             11 points
    font.size = Pt(14)                             14 points
    font.size = Pt(24)                             24 points

    font.bold                                      Gras (alias de run.bold)
    font.italic                                    Italique
    font.underline                                 Souligné
    font.strike                                    Barré
    font.color.rgb                                 Couleur en RGBColor
    font.color.rgb = RGBColor(0x1A, 0x47, 0x80)   Bleu foncé (#1A4780)
    font.color.rgb = RGBColor(0xFF, 0x00, 0x00)   Rouge
    font.color.rgb = RGBColor(0x00, 0x00, 0x00)   Noir
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)   Gris foncé
    font.color.type                                Type de couleur
    font.color.theme_color                         Couleur de thème
    font.highlight_color                           Couleur de surbrillance (fond)
    font.highlight_color = WD_COLOR_INDEX.YELLOW   Jaune
    font.highlight_color = WD_COLOR_INDEX.CYAN     Cyan
    font.highlight_color = WD_COLOR_INDEX.GREEN    Vert
    font.highlight_color = WD_COLOR_INDEX.PINK     Rose
    font.highlight_color = WD_COLOR_INDEX.RED      Rouge
    font.highlight_color = WD_COLOR_INDEX.TURQUOISE Turquoise
    font.highlight_color = WD_COLOR_INDEX.BLUE     Bleu
    font.highlight_color = WD_COLOR_INDEX.NONE     Aucune

    font.cs_bold                                   Gras pour scripts complexes
    font.cs_italic                                 Italique pour scripts complexes
    font.char_scale                                Mise à l'échelle horizontale (%)
    font.char_scale = 90                           90% de la largeur normale
    font.spacing                                   Espacement entre caractères (EMU)
    font.spacing = Pt(1)                           1 pt d'espacement
    font.kern                                      Valeur de crénage minimum
    font.kern = Pt(8)                              Crénage auto pour police >= 8 pts
    font.position                                  Décalage vertical (EMU)
    font.position = Pt(2)                          2 pts au-dessus de la ligne

  ── COULEURS UTILES (RGBColor) ────────────────────────────────────────────────────
    from docx.dml.color import RGBColor

    RGBColor(0x1A, 0x47, 0x80)                     Bleu institutionnel  #1A4780
    RGBColor(0x34, 0x98, 0xDB)                     Bleu clair           #3498DB
    RGBColor(0x2E, 0xCC, 0x71)                     Vert                 #2ECC71
    RGBColor(0xE7, 0x4C, 0x3C)                     Rouge                #E74C3C
    RGBColor(0xE6, 0x7E, 0x22)                     Orange               #E67E22
    RGBColor(0x8E, 0x44, 0xAD)                     Violet               #8E44AD
    RGBColor(0x16, 0xA0, 0x85)                     Vert foncé           #16A085
    RGBColor(0x95, 0xA5, 0xA6)                     Gris moyen           #95A5A6
    RGBColor(0x33, 0x33, 0x33)                     Gris foncé           #333333
    RGBColor(0xF5, 0xF5, 0xF5)                     Gris très clair      #F5F5F5

    # Convertisseur hex → RGBColor
    def hex_to_rgb(hex_str):
        h = hex_str.lstrip("#")
        return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

  ── CARACTÈRES SPÉCIAUX DANS UN RUN ──────────────────────────────────────────────
    run.add_break()                                Saut de ligne (↵ dans paragraphe)
    run.add_break(WD_BREAK.LINE)                   Saut de ligne
    run.add_break(WD_BREAK.PAGE)                   Saut de page
    run.add_break(WD_BREAK.COLUMN)                 Saut de colonne
    run.add_break(WD_BREAK.LINE_CLEAR_LEFT)        Saut effaçant flottants gauche
    run.add_break(WD_BREAK.LINE_CLEAR_RIGHT)       Saut effaçant flottants droit
    run.add_break(WD_BREAK.LINE_CLEAR_ALL)         Saut effaçant tous les flottants
    "\t"                                           Tabulation dans run.text
    "\n"                                           Retour à la ligne dans run.text

  EXEMPLES     :
    from docx.dml.color import RGBColor
    from docx.util import Pt

    para = doc.add_paragraph()
    run1 = para.add_run("Texte normal, ")
    run2 = para.add_run("gras")
    run2.bold = True
    run3 = para.add_run(" et ")
    run4 = para.add_run("rouge italique.")
    run4.italic = True
    run4.font.color.rgb = RGBColor(0xE7, 0x4C, 0x3C)
    run4.font.size = Pt(12)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sty]  Styles  —  styles intégrés et styles personnalisés                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Appliquer et créer des styles nommés pour paragraphes et caractères.
  POURQUOI     : Cohérence visuelle et maintenabilité des documents.
  CONTEXTE     : Titres, corps de texte, légendes, styles de tableau.

  ── STYLES INTÉGRÉS — PARAGRAPHES ────────────────────────────────────────────────
    "Normal"                                       Corps de texte par défaut
    "Body Text"                                    Corps de texte alternatif
    "Body Text 2"                                  Corps de texte 2
    "Body Text 3"                                  Corps de texte 3
    "Heading 1"                                    Titre de niveau 1
    "Heading 2"                                    Titre de niveau 2
    "Heading 3"                                    Titre de niveau 3
    "Heading 4"                                    Titre de niveau 4
    "Heading 5"                                    Titre de niveau 5
    "Heading 6"                                    Titre de niveau 6
    "Title"                                        Titre de document
    "Subtitle"                                     Sous-titre
    "Quote"                                        Citation
    "Intense Quote"                                Citation mise en valeur
    "Caption"                                      Légende d'image ou tableau
    "List Bullet"                                  Liste à puces niveau 1
    "List Bullet 2"                                Liste à puces niveau 2
    "List Bullet 3"                                Liste à puces niveau 3
    "List Number"                                  Liste numérotée niveau 1
    "List Number 2"                                Liste numérotée niveau 2
    "List Number 3"                                Liste numérotée niveau 3
    "List Paragraph"                               Paragraphe de liste indenté
    "No Spacing"                                   Sans espacement
    "TOC 1"                                        Table des matières niveau 1
    "TOC 2"                                        Table des matières niveau 2
    "TOC 3"                                        Table des matières niveau 3
    "TOC Heading"                                  En-tête de table des matières
    "Macro Text"                                   Texte de macro
    "HTML Preformatted"                            Texte préformaté HTML
    "Footer"                                       Pied de page
    "Header"                                       En-tête
    "Page Number"                                  Numéro de page
    "Footnote Text"                                Texte de note de bas de page
    "Endnote Text"                                 Texte de note de fin

  ── STYLES INTÉGRÉS — CARACTÈRES ─────────────────────────────────────────────────
    "Default Paragraph Font"                       Police de paragraphe par défaut
    "Strong"                                       Gras (fort)
    "Emphasis"                                     Italique (emphase)
    "Intense Emphasis"                             Italique intense
    "Book Title"                                   Titre de livre
    "Subtle Reference"                             Référence subtile
    "Intense Reference"                            Référence intense
    "Hyperlink"                                    Lien hypertexte (bleu souligné)
    "Followed Hyperlink"                           Lien visité
    "Footnote Reference"                           Exposant note de bas de page
    "Endnote Reference"                            Exposant note de fin

  ── STYLES DE TABLEAU ─────────────────────────────────────────────────────────────
    "Table Normal"                                 Tableau normal (par défaut)
    "Table Grid"                                   Tableau avec grille
    "Table Grid Light"                             Grille légère
    "Light Shading"                                Ombrage clair
    "Light Shading Accent 1"                       Ombrage clair accent 1 (bleu)
    "Light List"                                   Liste claire
    "Light List Accent 1"                          Liste claire accent 1
    "Light Grid"                                   Grille claire
    "Light Grid Accent 1"                          Grille claire accent 1
    "Medium Shading 1"                             Ombrage moyen 1
    "Medium Shading 1 Accent 1"                    Ombrage moyen 1 accent 1
    "Medium Shading 2"                             Ombrage moyen 2
    "Medium List 1"                                Liste moyenne 1
    "Medium List 1 Accent 1"                       Liste moyenne 1 accent 1
    "Medium List 2"                                Liste moyenne 2
    "Medium Grid 1"                                Grille moyenne 1
    "Medium Grid 2"                                Grille moyenne 2
    "Medium Grid 3"                                Grille moyenne 3
    "Dark List"                                    Liste sombre
    "Dark List Accent 1"                           Liste sombre accent 1
    "Colorful Shading"                             Ombrage coloré
    "Colorful Shading Accent 1"                    Ombrage coloré accent 1
    "Colorful List"                                Liste colorée
    "Colorful Grid"                                Grille colorée

  ── ACCÈS AUX STYLES ─────────────────────────────────────────────────────────────
    doc.styles                                     Gestionnaire de styles
    doc.styles["Heading 1"]                        Accès par nom
    doc.styles["Normal"]
    for style in doc.styles:                       Itère sur tous les styles
        print(style.name, style.type)
    doc.styles.latent_styles                       Styles latents (non chargés)

  ── PROPRIÉTÉS D'UN STYLE ────────────────────────────────────────────────────────
    style = doc.styles["Normal"]
    style.name                                     Nom du style
    style.type                                     Type (WD_STYLE_TYPE)
    style.base_style                               Style parent
    style.paragraph_format                         Formatage de paragraphe
    style.font                                     Police du style
    style.hidden                                   True si masqué
    style.priority                                 Priorité dans la liste des styles
    style.quick_style                              True si affiché dans la galerie
    style.unhide_when_used                         Rend visible à la première utilisation
    style.element                                  Élément XML

  ── CRÉER UN STYLE PERSONNALISÉ ──────────────────────────────────────────────────
    from docx.enum.style import WD_STYLE_TYPE

    # Style de paragraphe personnalisé
    style = doc.styles.add_style("MonStyle", WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = doc.styles["Normal"]
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    doc.add_paragraph("Texte avec mon style.", style="MonStyle")

    # Style de caractère personnalisé
    char_style = doc.styles.add_style("MaCouleur", WD_STYLE_TYPE.CHARACTER)
    char_style.font.color.rgb = RGBColor(0x1A, 0x47, 0x80)
    char_style.font.bold = True

  ── TYPES DE STYLE ────────────────────────────────────────────────────────────────
    WD_STYLE_TYPE.PARAGRAPH                        Style de paragraphe
    WD_STYLE_TYPE.CHARACTER                        Style de caractère
    WD_STYLE_TYPE.TABLE                            Style de tableau
    WD_STYLE_TYPE.LIST                             Style de liste

  EXEMPLES     :
    para = doc.add_paragraph("Titre principal", style="Heading 1")
    para = doc.add_paragraph("Sous-titre", style="Heading 2")
    para = doc.add_paragraph("Texte normal du rapport.", style="Normal")
    para = doc.add_paragraph("• Premier point", style="List Bullet")
    para = doc.add_paragraph("Note: Source interne.", style="Caption")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tbl]  Tableaux  —  add_table / Table / Cell                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Créer, remplir et formater des tableaux Word.
  POURQUOI     : Données tabulaires, factures, comparatifs, grilles.
  CONTEXTE     : Les tableaux Word supportent fusion de cellules, couleurs, bordures.

  ── CRÉATION ──────────────────────────────────────────────────────────────────────
    table = doc.add_table(rows=3, cols=4)          Tableau 3 lignes × 4 colonnes
    table = doc.add_table(rows=1, cols=3,
                          style="Table Grid")      Avec style prédéfini
    table = doc.add_table(rows=2, cols=5,
                          style="Light Shading Accent 1")

  ── NAVIGATION DANS LE TABLEAU ────────────────────────────────────────────────────
    table.rows                                     Liste de toutes les lignes
    table.columns                                  Liste de toutes les colonnes
    table.rows[0]                                  Première ligne (Row)
    table.columns[1]                               Deuxième colonne (Column)
    table.cell(i, j)                               Cellule à la ligne i, colonne j
    table.rows[i].cells                            Cellules de la ligne i
    table.columns[j].cells                         Cellules de la colonne j
    len(table.rows)                                Nombre de lignes
    len(table.columns)                             Nombre de colonnes

    for row in table.rows:
        for cell in row.cells:
            print(cell.text)

  ── AJOUTER DES LIGNES / COLONNES ────────────────────────────────────────────────
    table.add_row()                                Ajoute une ligne vide à la fin
    row = table.add_row()                          Récupère la ligne ajoutée
    row.cells[0].text = "Valeur"                   Remplit une cellule

  ── CELLULE — TEXTE ET PARAGRAPHES ───────────────────────────────────────────────
    cell = table.cell(0, 0)
    cell.text                                      Texte brut de la cellule (lecture)
    cell.text = "Contenu"                          Remplace le texte (efface le formatage)
    cell.paragraphs                                Liste des paragraphes de la cellule
    cell.paragraphs[0].text                        Premier paragraphe
    cell.add_paragraph("Texte")                    Ajoute un paragraphe dans la cellule
    cell.add_paragraph("Texte", style="Normal")    Avec style

    # Accès au run pour formatage
    para = cell.paragraphs[0]
    para.text = ""                                 Efface le texte du paragraphe
    run = para.add_run("Texte formaté")
    run.bold = True
    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Alignement dans la cellule
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER

  ── LARGEUR DES COLONNES ──────────────────────────────────────────────────────────
    from docx.util import Inches, Cm

    table.columns[0].width = Inches(1.5)           Largeur en pouces
    table.columns[1].width = Cm(3)                 Largeur en centimètres
    # Forcer la largeur de chaque cellule individuellement
    for cell in table.columns[0].cells:
        cell.width = Cm(2.5)

  ── HAUTEUR DES LIGNES ────────────────────────────────────────────────────────────
    from docx.enum.table import WD_ROW_HEIGHT_RULE
    from docx.util import Cm

    row = table.rows[0]
    row.height = Cm(1)                             Hauteur de ligne
    row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY   Hauteur exacte
    row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST  Hauteur minimale
    row.height_rule = WD_ROW_HEIGHT_RULE.AUTO      Automatique (défaut)

  ── FUSION DE CELLULES ────────────────────────────────────────────────────────────
    cell_a = table.cell(0, 0)
    cell_b = table.cell(0, 2)
    cell_a.merge(cell_b)                           Fusionne de (0,0) à (0,2) horizontalement

    cell_top = table.cell(0, 0)
    cell_bottom = table.cell(2, 0)
    cell_top.merge(cell_bottom)                    Fusionne verticalement de ligne 0 à 2

  ── ALIGNEMENT VERTICAL ───────────────────────────────────────────────────────────
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT

    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP     Haut
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER  Milieu
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.BOTTOM  Bas

  ── COULEUR DE FOND DE CELLULE ────────────────────────────────────────────────────
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    def set_cell_background(cell, hex_color):
        """Définit la couleur de fond d'une cellule. hex_color = 'FF0000' (sans #)."""
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hex_color)
        tcPr.append(shd)

    set_cell_background(table.cell(0, 0), "1A4780")   # Bleu foncé
    set_cell_background(table.cell(1, 0), "F5F5F5")   # Gris clair
    set_cell_background(table.cell(1, 1), "FFFFFF")    # Blanc

  ── COULEUR ALTERNÉE AUTOMATIQUE ─────────────────────────────────────────────────
    def colorier_tableau(table, couleur_entete="1A4780",
                         couleur_paire="EBF5FB", couleur_impaire="FFFFFF"):
        for j, cell in enumerate(table.rows[0].cells):
            set_cell_background(cell, couleur_entete)
            para = cell.paragraphs[0]
            for run in para.runs:
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                run.bold = True
        for i, row in enumerate(table.rows[1:], 1):
            couleur = couleur_paire if i % 2 == 0 else couleur_impaire
            for cell in row.cells:
                set_cell_background(cell, couleur)

  ── BORDURES DE CELLULE ───────────────────────────────────────────────────────────
    def set_cell_border(cell, top=None, bottom=None, left=None, right=None):
        """
        Définit les bordures d'une cellule.
        Chaque argument est un dict : {"val":"single","sz":"4","color":"000000"}
        val : "single","double","dashed","dotted","nil" (nil = pas de bordure)
        sz  : épaisseur en 1/8 de point (4 = 0.5 pt, 8 = 1 pt, 16 = 2 pt)
        """
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        tcBorders = OxmlElement("w:tcBorders")
        for edge, border in [("top",top),("bottom",bottom),
                              ("left",left),("right",right)]:
            if border:
                el = OxmlElement(f"w:{edge}")
                el.set(qn("w:val"),   border.get("val",   "single"))
                el.set(qn("w:sz"),    border.get("sz",    "4"))
                el.set(qn("w:color"), border.get("color", "000000"))
                el.set(qn("w:space"),"0")
                tcBorders.append(el)
        tcPr.append(tcBorders)

    # Supprimer toutes les bordures
    NIL = {"val": "nil"}
    for row in table.rows:
        for cell in row.cells:
            set_cell_border(cell, top=NIL, bottom=NIL, left=NIL, right=NIL)

  ── ALIGNEMENT HORIZONTAL DU TABLEAU ─────────────────────────────────────────────
    from docx.enum.table import WD_TABLE_ALIGNMENT
    table.alignment = WD_TABLE_ALIGNMENT.LEFT      Gauche
    table.alignment = WD_TABLE_ALIGNMENT.CENTER    Centré
    table.alignment = WD_TABLE_ALIGNMENT.RIGHT     Droite

  ── ESPACE AUTOUR DU TABLEAU ──────────────────────────────────────────────────────
    from docx.oxml.ns import qn
    tbl = table._tbl
    tblPr = tbl.find(qn("w:tblPr"))
    # Via XML direct pour des espacements fins

  EXEMPLES     :
    from docx.util import Cm
    from docx.dml.color import RGBColor

    colonnes = ["Produit", "Quantité", "Prix unitaire", "Total"]
    données  = [["Stylo", 100, "0,50 €", "50,00 €"],
                ["Cahier", 50, "2,00 €", "100,00 €"],
                ["Règle", 30, "1,20 €", "36,00 €"]]

    table = doc.add_table(rows=1, cols=4, style="Table Grid")
    # En-tête
    for i, col in enumerate(colonnes):
        cell = table.cell(0, i)
        cell.text = col
        set_cell_background(cell, "1A4780")
        run = cell.paragraphs[0].runs[0]
        run.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    # Données
    for ligne in données:
        row = table.add_row()
        for j, val in enumerate(ligne):
            row.cells[j].text = str(val)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [img]  Images  —  add_picture / add_picture inline                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Insérer des images dans le document.
  POURQUOI     : Logos, photos, graphiques, captures d'écran.
  CONTEXTE     : Les images python-docx sont toujours inline (dans un paragraphe).

  ── INSERTION ─────────────────────────────────────────────────────────────────────
    from docx.util import Inches, Cm

    doc.add_picture("logo.png")                    Image à taille naturelle
    doc.add_picture("logo.png", width=Inches(2))   Largeur fixée, hauteur proportionnelle
    doc.add_picture("logo.png", height=Cm(3))      Hauteur fixée, largeur proportionnelle
    doc.add_picture("logo.png",
        width=Inches(2), height=Inches(1))         Taille forcée (peut déformer)
    doc.add_picture(io.BytesIO(bytes_img))          Depuis bytes en mémoire
    doc.add_picture("photo.jpg", width=Cm(10))     JPEG

  ── FORMATS SUPPORTÉS ─────────────────────────────────────────────────────────────
    PNG, JPEG/JPG, GIF, BMP, TIFF, EMF, WMF

  ── CENTRER UNE IMAGE ─────────────────────────────────────────────────────────────
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run()
    run.add_picture("logo.png", width=Cm(6))

  ── LÉGENDE SOUS UNE IMAGE ───────────────────────────────────────────────────────
    para_img = doc.add_paragraph()
    para_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para_img.add_run()
    run.add_picture("figure.png", width=Cm(12))

    legende = doc.add_paragraph("Figure 1 : Description de l'image.", style="Caption")
    legende.alignment = WD_ALIGN_PARAGRAPH.CENTER

  ── DEPUIS MATPLOTLIB / PIL ──────────────────────────────────────────────────────
    import io
    import matplotlib.pyplot as plt

    # Matplotlib
    fig, ax = plt.subplots()
    ax.plot([1, 2, 3], [4, 5, 6])
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    buf.seek(0)
    doc.add_picture(buf, width=Cm(12))
    plt.close(fig)

    # PIL
    from PIL import Image as PILImage
    pil_img = PILImage.open("photo.jpg")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    buf.seek(0)
    doc.add_picture(buf, width=Cm(10))

  EXEMPLES     :
    # Logo centré en haut
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.add_run().add_picture("logo.png", width=Cm(5))
    # Espace après
    para.paragraph_format.space_after = Pt(12)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sec]  Sections  —  mise en page, marges, orientation, colonnes                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôler la mise en page : marges, taille, orientation, colonnes.
  POURQUOI     : Adapter chaque partie du document à son contenu.
  CONTEXTE     : Chaque document a au moins une section. On peut en ajouter.

  ── ACCÈS AUX SECTIONS ────────────────────────────────────────────────────────────
    doc.sections                                   Liste des sections
    section = doc.sections[0]                      Première section
    section = doc.sections[-1]                     Dernière section
    for section in doc.sections:
        print(section.orientation)

  ── AJOUTER UNE SECTION ───────────────────────────────────────────────────────────
    from docx.enum.section import WD_SECTION

    doc.add_section()                              Section continue
    doc.add_section(WD_SECTION.NEW_PAGE)           Commence sur une nouvelle page
    doc.add_section(WD_SECTION.ODD_PAGE)           Commence sur une page impaire
    doc.add_section(WD_SECTION.EVEN_PAGE)          Commence sur une page paire
    doc.add_section(WD_SECTION.CONTINUOUS)         Pas de saut (colonnes)

  ── TAILLE DE PAGE ────────────────────────────────────────────────────────────────
    from docx.util import Inches, Cm

    section.page_width                             Largeur de page (EMU)
    section.page_width = Cm(21)                    A4 : 21 cm
    section.page_width = Inches(8.27)              A4 en pouces
    section.page_height                            Hauteur de page
    section.page_height = Cm(29.7)                 A4 : 29,7 cm
    section.page_height = Inches(11.69)            A4 en pouces

    # US Letter
    section.page_width  = Inches(8.5)
    section.page_height = Inches(11)

    # A3
    section.page_width  = Cm(29.7)
    section.page_height = Cm(42.0)

  ── ORIENTATION ───────────────────────────────────────────────────────────────────
    from docx.enum.section import WD_ORIENT

    section.orientation                            Orientation courante
    section.orientation = WD_ORIENT.PORTRAIT       Portrait (défaut)
    section.orientation = WD_ORIENT.LANDSCAPE      Paysage

    # Passer en paysage A4
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width  = Cm(29.7)
    section.page_height = Cm(21.0)

  ── MARGES ────────────────────────────────────────────────────────────────────────
    section.left_margin                            Marge gauche (EMU)
    section.left_margin = Cm(2.5)                  2,5 cm
    section.left_margin = Inches(1)                1 pouce
    section.right_margin = Cm(2.5)                 Marge droite
    section.top_margin = Cm(2.5)                   Marge haute
    section.bottom_margin = Cm(2.5)                Marge basse
    section.gutter = Cm(0)                         Gouttière de reliure
    section.header_distance = Cm(1.25)             Distance en-tête / haut
    section.footer_distance = Cm(1.25)             Distance pied de page / bas

  ── PROPRIÉTÉS DIVERSES ───────────────────────────────────────────────────────────
    section.different_first_page_header_footer     En-tête/pied différent page 1
    section.different_first_page_header_footer = True
    section.left_margin                            Voir ci-dessus
    section.start_type                             Type de début de section

  ── COLONNES (XML direct) ─────────────────────────────────────────────────────────
    # python-docx ne supporte pas nativement les colonnes : injection XML requise
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    def set_columns(section, num_cols=2, space_between=Cm(1)):
        """Définit la mise en page en colonnes d'une section."""
        sectPr = section._sectPr
        cols_elem = OxmlElement("w:cols")
        cols_elem.set(qn("w:num"),   str(num_cols))
        cols_elem.set(qn("w:space"), str(int(space_between)))
        cols_elem.set(qn("w:equalWidth"), "1")
        sectPr.append(cols_elem)

    set_columns(doc.sections[0], num_cols=2)

  EXEMPLES     :
    from docx.util import Cm
    section = doc.sections[0]
    section.page_width   = Cm(21)
    section.page_height  = Cm(29.7)
    section.left_margin  = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.top_margin   = Cm(2.5)
    section.bottom_margin= Cm(2.5)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hdr]  En-têtes et pieds de page  —  Header / Footer                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Ajouter du contenu répété en haut et en bas de chaque page.
  POURQUOI     : Titre du document, numéros de page, logos, date.
  CONTEXTE     : Chaque section possède ses propres en-têtes et pieds.

  ── ACCÈS ─────────────────────────────────────────────────────────────────────────
    section = doc.sections[0]
    header = section.header                        En-tête de la section
    footer = section.footer                        Pied de page de la section

    header.is_linked_to_previous                   True si lié à la section précédente
    footer.is_linked_to_previous = False           Indépendant de la section précédente

  ── EN-TÊTE DIFFÉRENT EN PAGE 1 ───────────────────────────────────────────────────
    section.different_first_page_header_footer = True
    header_premiere = section.first_page_header   En-tête de la première page
    header_principal = section.header             En-tête des pages suivantes

  ── CONTENU DE L'EN-TÊTE ──────────────────────────────────────────────────────────
    # Texte simple
    para = header.paragraphs[0]                    Premier paragraphe (toujours présent)
    para.text = "Titre du document"
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Formatage du texte d'en-tête
    para = header.paragraphs[0]
    para.clear()
    run = para.add_run("Mon Entreprise  |  Rapport Annuel 2024")
    run.font.name  = "Calibri"
    run.font.size  = Pt(9)
    run.font.color.rgb = RGBColor(0x1A, 0x47, 0x80)

    # Ligne de séparation sous l'en-tête (bordure bas du paragraphe)
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    def add_bottom_border(paragraph, color="1A4780", size="6"):
        pPr = paragraph._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"),   "single")
        bottom.set(qn("w:sz"),    size)
        bottom.set(qn("w:color"), color)
        bottom.set(qn("w:space"), "1")
        pBdr.append(bottom)
        pPr.append(pBdr)

    add_bottom_border(header.paragraphs[0])

    # Ajout de paragraphes supplémentaires dans l'en-tête
    header.add_paragraph()
    header.paragraphs[-1].text = "Sous-ligne d'en-tête"

  ── NUMÉROS DE PAGE DANS LE PIED ─────────────────────────────────────────────────
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    def add_page_number(run):
        """Insère le champ PAGE dans un run."""
        fldChar1 = OxmlElement("w:fldChar")
        fldChar1.set(qn("w:fldCharType"), "begin")
        instrText = OxmlElement("w:instrText")
        instrText.set(qn("xml:space"), "preserve")
        instrText.text = "PAGE"
        fldChar2 = OxmlElement("w:fldChar")
        fldChar2.set(qn("w:fldCharType"), "end")
        run._r.append(fldChar1)
        run._r.append(instrText)
        run._r.append(fldChar2)

    def add_num_pages(run):
        """Insère le champ NUMPAGES dans un run."""
        fldChar1 = OxmlElement("w:fldChar")
        fldChar1.set(qn("w:fldCharType"), "begin")
        instrText = OxmlElement("w:instrText")
        instrText.set(qn("xml:space"), "preserve")
        instrText.text = "NUMPAGES"
        fldChar2 = OxmlElement("w:fldChar")
        fldChar2.set(qn("w:fldCharType"), "end")
        run._r.append(fldChar1)
        run._r.append(instrText)
        run._r.append(fldChar2)

    # Pied de page : "Page X / Y" centré
    para = footer.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run1 = para.add_run("Page ")
    add_page_number(run1)
    run2 = para.add_run(" / ")
    add_num_pages(run2)

  ── EN-TÊTE AVEC IMAGE (LOGO) ────────────────────────────────────────────────────
    para = header.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = para.add_run()
    run.add_picture("logo.png", width=Cm(3))

  EXEMPLES     :
    section = doc.sections[0]
    section.header_distance = Cm(1.25)

    # En-tête : titre à gauche, date à droite
    from datetime import date
    header_para = section.header.paragraphs[0]
    header_para.clear()
    header_para.add_run("Rapport Mensuel").bold = True
    header_para.add_run("\t\t" + date.today().strftime("%d/%m/%Y"))
    header_para.paragraph_format.tab_stops.add_tab_stop(
        Cm(15), WD_TAB_ALIGNMENT.RIGHT)

    # Pied : numéro de page centré
    footer_para = section.footer.paragraphs[0]
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(footer_para.add_run())


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [doc]  Sauts de page, de section et éléments structurels                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôle du flux du document : sauts, séparateurs, numérotation.
  POURQUOI     : Structurer le document en parties, chapitres, pages distinctes.

  ── SAUTS ─────────────────────────────────────────────────────────────────────────
    doc.add_page_break()                           Saut de page (paragraphe vide + saut)

    # Saut de page dans un run
    para = doc.add_paragraph()
    run = para.add_run()
    run.add_break(WD_BREAK.PAGE)                   Saut de page
    run.add_break(WD_BREAK.COLUMN)                 Saut de colonne
    run.add_break(WD_BREAK.LINE)                   Saut de ligne

    # Via XML direct (saut de page propre)
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    def page_break_before(paragraph):
        pPr = paragraph._p.get_or_add_pPr()
        pageBreak = OxmlElement("w:pageBreakBefore")
        pPr.append(pageBreak)

  ── SÉPARATEUR HORIZONTAL ─────────────────────────────────────────────────────────
    # python-docx ne supporte pas nativement add_horizontal_rule
    # Utiliser une bordure de paragraphe bas
    def add_horizontal_rule(doc, color="AAAAAA", size="6"):
        para = doc.add_paragraph()
        pPr  = para._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"),   "single")
        bottom.set(qn("w:sz"),    size)
        bottom.set(qn("w:color"), color)
        bottom.set(qn("w:space"), "1")
        pBdr.append(bottom)
        pPr.append(pBdr)
        return para

  ── TABLE DES MATIÈRES (champ TOC) ────────────────────────────────────────────────
    # Insertion d'un champ TOC (mis à jour à l'ouverture dans Word)
    def add_toc(doc):
        para = doc.add_paragraph()
        run  = para.add_run()
        fldChar1 = OxmlElement("w:fldChar")
        fldChar1.set(qn("w:fldCharType"), "begin")
        fldChar1.set(qn("w:dirty"), "true")
        instrText = OxmlElement("w:instrText")
        instrText.set(qn("xml:space"), "preserve")
        instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
        fldChar2 = OxmlElement("w:fldChar")
        fldChar2.set(qn("w:fldCharType"), "end")
        run._r.append(fldChar1)
        run._r.append(instrText)
        run._r.append(fldChar2)

  ── NOTES DE BAS DE PAGE ──────────────────────────────────────────────────────────
    # Ajout via XML direct
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    def add_footnote(paragraph, text):
        """Insère une note de bas de page après le run courant."""
        footnotes_part = paragraph.part.footnotes
        footnote = footnotes_part.add_footnote()
        p = footnote.add_paragraph(text)
        # Ajouter la référence dans le paragraphe principal
        run = paragraph.add_run()
        footnoteRef = OxmlElement("w:footnoteReference")
        footnoteRef.set(qn("w:id"), str(footnote._element.get(qn("w:id"))))
        run._r.append(footnoteRef)

  ── HYPERLIENS ────────────────────────────────────────────────────────────────────
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    def add_hyperlink(paragraph, url, text, color="0563C1", underline=True):
        """Ajoute un lien hypertexte dans un paragraphe."""
        part = paragraph.part
        r_id = part.relate_to(url,
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
            is_external=True)
        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("r:id"), r_id)
        new_run = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        if underline:
            u = OxmlElement("w:u")
            u.set(qn("w:val"), "single")
            rPr.append(u)
        color_elem = OxmlElement("w:color")
        color_elem.set(qn("w:val"), color)
        rPr.append(color_elem)
        new_run.append(rPr)
        t = OxmlElement("w:t")
        t.text = text
        new_run.append(t)
        hyperlink.append(new_run)
        paragraph._p.append(hyperlink)
        return hyperlink

    para = doc.add_paragraph("Consulter notre site : ")
    add_hyperlink(para, "https://example.com", "example.com")

  EXEMPLES     :
    # Structure d'un rapport complet
    doc.add_paragraph("RAPPORT ANNUEL 2024", style="Title")
    doc.add_paragraph("Direction Générale", style="Subtitle")
    doc.add_page_break()
    doc.add_paragraph("Table des matières", style="TOC Heading")
    add_toc(doc)
    doc.add_page_break()
    doc.add_paragraph("1. Introduction", style="Heading 1")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fmt]  Unités et dimensions  —  Pt, Cm, Inches, Emu                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Conversions entre les unités de mesure utilisées par python-docx.
  POURQUOI     : Toutes les dimensions sont stockées en EMU (English Metric Units).
  CONTEXTE     : 1 pouce = 914 400 EMU | 1 cm = 360 000 EMU | 1 pt = 12 700 EMU.

  ── IMPORTATION ───────────────────────────────────────────────────────────────────
    from docx.util import Pt, Cm, Mm, Inches, Emu, Twips

  ── CONVERSIONS ───────────────────────────────────────────────────────────────────
    Pt(11)                                         11 points → EMU (139 700)
    Pt(12)                                         12 points → EMU
    Pt(14)                                         14 points → EMU
    Pt(0)                                          0 points → 0 EMU
    Cm(1)                                          1 centimètre → 360 000 EMU
    Cm(2.5)                                        2,5 cm → 900 000 EMU
    Mm(10)                                         10 millimètres → 360 000 EMU
    Inches(1)                                      1 pouce → 914 400 EMU
    Inches(0.5)                                    0,5 pouce → 457 200 EMU
    Emu(914400)                                    1 pouce en EMU (passthrough)
    Twips(1440)                                    1440 twips = 1 pouce

  ── INVERSIONS ────────────────────────────────────────────────────────────────────
    from docx.util import Pt
    valeur_emu = section.left_margin               Valeur en EMU
    valeur_cm  = valeur_emu / 360000               Conversion en cm
    valeur_pt  = valeur_emu / 12700                Conversion en points
    valeur_in  = valeur_emu / 914400               Conversion en pouces

  ── TAILLES DE POLICE COURANTES ──────────────────────────────────────────────────
    Pt(8)    Très petite (légendes)
    Pt(9)    Petite (pied de page, notes)
    Pt(10)   Petite normale
    Pt(11)   Corps standard (Calibri 11 = défaut Word)
    Pt(12)   Corps standard alternatif
    Pt(14)   Titre de section
    Pt(16)   Titre moyen
    Pt(18)   Grand titre
    Pt(24)   Titre de page
    Pt(36)   Très grand titre

  ── MARGES STANDARD ──────────────────────────────────────────────────────────────
    Cm(2.5)    Marge standard Word France (2,5 cm)
    Inches(1)  Marge standard Word US (1 pouce)
    Cm(1.5)    Marge réduite
    Cm(3)      Marge reliure


┌────────────────────────────────────────────────────────────────────────────────────┐
│  Patterns et bonnes pratiques                                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Recettes complètes, helpers réutilisables et structure de document.
  POURQUOI     : Accélérer la génération de documents professionnels.
  CONTEXTE     : Rapports, lettres, factures, exports de données.

  ── INITIALISATION STANDARD D'UN DOCUMENT ────────────────────────────────────────
    from docx import Document
    from docx.util import Pt, Cm
    from docx.dml.color import RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    doc = Document()
    doc.core_properties.title  = "Mon Document"
    doc.core_properties.author = "Auteur"

    # Marges A4
    section = doc.sections[0]
    section.page_width   = Cm(21)
    section.page_height  = Cm(29.7)
    section.left_margin  = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.top_margin   = Cm(2.5)
    section.bottom_margin= Cm(2.5)

  ── HELPER : TITRE AVEC STYLE INLINE ─────────────────────────────────────────────
    def titre(doc, texte, niveau=1, couleur=None):
        """Ajoute un titre avec couleur optionnelle."""
        para = doc.add_paragraph(style=f"Heading {niveau}")
        run  = para.add_run(texte)
        if couleur:
            run.font.color.rgb = RGBColor(*[int(couleur.lstrip("#")[i:i+2],16)
                                            for i in (0,2,4)])
        return para

    titre(doc, "1. Introduction", niveau=1)
    titre(doc, "1.1 Contexte", niveau=2, couleur="#1A4780")

  ── HELPER : PARAGRAPHE FORMATÉ ──────────────────────────────────────────────────
    def para_style(doc, texte, gras=False, italique=False,
                   taille=11, couleur=None, alignement=WD_ALIGN_PARAGRAPH.LEFT,
                   espace_avant=0, espace_apres=6):
        para = doc.add_paragraph()
        pf   = para.paragraph_format
        pf.alignment   = alignement
        pf.space_before= Pt(espace_avant)
        pf.space_after = Pt(espace_apres)
        run = para.add_run(texte)
        run.bold   = gras
        run.italic = italique
        run.font.size = Pt(taille)
        if couleur:
            h = couleur.lstrip("#")
            run.font.color.rgb = RGBColor(int(h[0:2],16),int(h[2:4],16),int(h[4:6],16))
        return para

    para_style(doc, "Corps du rapport.", taille=11,
               alignement=WD_ALIGN_PARAGRAPH.JUSTIFY, espace_apres=6)

  ── HELPER : TABLEAU DE DONNÉES COMPLET ──────────────────────────────────────────
    def creer_tableau(doc, colonnes, données,
                      style="Table Grid",
                      couleur_entete="1A4780",
                      couleur_paire="EBF5FB"):
        table = doc.add_table(rows=1, cols=len(colonnes), style=style)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        # En-tête
        for i, col in enumerate(colonnes):
            cell = table.rows[0].cells[i]
            set_cell_background(cell, couleur_entete)
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run  = para.add_run(col)
            run.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            run.font.size = Pt(10)

        # Données
        for idx, ligne in enumerate(données):
            row = table.add_row()
            fond = couleur_paire if idx % 2 == 0 else "FFFFFF"
            for j, val in enumerate(ligne):
                cell = row.cells[j]
                set_cell_background(cell, fond)
                para = cell.paragraphs[0]
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run  = para.add_run(str(val))
                run.font.size = Pt(10)
        return table

  ── HELPER : LISTE À PUCES / NUMÉROTÉE ───────────────────────────────────────────
    def ajouter_liste(doc, items, numerotee=False, niveau=1):
        style = "List Number" if numerotee else "List Bullet"
        if niveau == 2:
            style += " 2"
        elif niveau == 3:
            style += " 3"
        for item in items:
            doc.add_paragraph(item, style=style)

    ajouter_liste(doc, ["Premier point", "Deuxième point", "Troisième point"])
    ajouter_liste(doc, ["Étape 1", "Étape 2"], numerotee=True)
    ajouter_liste(doc, ["Sous-point A", "Sous-point B"], niveau=2)

  ── STRUCTURE D'UN RAPPORT COMPLET ───────────────────────────────────────────────
    from docx import Document
    from docx.util import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.dml.color import RGBColor

    doc = Document()

    # Mise en page
    section = doc.sections[0]
    for attr, val in [("page_width", Cm(21)), ("page_height", Cm(29.7)),
                      ("left_margin", Cm(2.5)), ("right_margin", Cm(2.5)),
                      ("top_margin", Cm(2.5)), ("bottom_margin", Cm(2.5))]:
        setattr(section, attr, val)

    # En-tête
    header_para = section.header.paragraphs[0]
    header_para.text = "Rapport Annuel 2024"
    header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Pied de page avec numéro
    footer_para = section.footer.paragraphs[0]
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(footer_para.add_run())

    # Page de titre
    titre_para = doc.add_paragraph("RAPPORT ANNUEL 2024", style="Title")
    doc.add_paragraph("Direction Générale", style="Subtitle")
    doc.add_page_break()

    # Sommaire
    doc.add_paragraph("Table des matières", style="TOC Heading")
    add_toc(doc)
    doc.add_page_break()

    # Contenu
    doc.add_paragraph("1. Introduction", style="Heading 1")
    doc.add_paragraph(
        "Ce rapport présente les résultats de l'exercice 2024.",
        style="Normal"
    ).paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    doc.add_paragraph("1.1 Contexte", style="Heading 2")
    # ... contenu ...

    doc.save("rapport_annuel_2024.docx")

  ── IMPORTS COMPLETS ─────────────────────────────────────────────────────────────
    from docx import Document
    from docx.util import Pt, Cm, Mm, Inches, Emu
    from docx.dml.color import RGBColor
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from docx.enum.text import (
        WD_ALIGN_PARAGRAPH, WD_BREAK, WD_UNDERLINE, WD_COLOR_INDEX,
        WD_TAB_ALIGNMENT, WD_TAB_LEADER, WD_LINE_SPACING
    )
    from docx.enum.table import (
        WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE
    )
    from docx.enum.section import WD_SECTION, WD_ORIENT
    from docx.enum.style import WD_STYLE_TYPE

========================================================================================
  FIN DU DOCUMENT
========================================================================================
  Module couvert : python-docx
  Classes documentées : Document, Paragraph, Run, Font, Table, Row, Cell,
                        Section, Header, Footer, Style, ParagraphFormat
  Helpers inclus : set_cell_background, set_cell_border, colorier_tableau,
                   add_horizontal_rule, add_page_number, add_num_pages,
                   add_hyperlink, add_toc, add_bottom_border, set_columns,
                   titre, para_style, creer_tableau, ajouter_liste
  Mars 2026
========================================================================================
```
