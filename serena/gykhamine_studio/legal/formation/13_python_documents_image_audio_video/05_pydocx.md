```text
========================================================================================
  PYDOCX — GÉNÉRATION DE DOCUMENTS WORD : MISE EN FORME, COULEURS, FORMES, IMAGES
  LÉGENDE : [doc] = Document | [page] = Section/page | [par] = Paragraphe | [run] = Run
            [img] = image | [tbl] = tableau | [style] = Style | [hdft] = En-tête/Pied
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [doc]  Créer un document Word  —  Document()                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Initialiser un document Word vide et y ajouter des éléments.
  POURQUOI     : Tout document Word généré from scratch commence ici.

  ── CRÉATION ET STRUCTURE ────────────────────────────────────────────────────────
    from docx import Document
    from docx.shared import Pt, Cm, Mm, Inches

    doc = Document()                              Nouveau document vide
    doc.add_heading('Titre du document', 0)       Titre principal (niveau 0)

    # Ajouter une section (propriétés de page)
    section = doc.sections[0]                      Section par défaut
    section.page_width = Mm(210)                   Largeur A4 (210 mm)
    section.page_height = Mm(297)                   Hauteur A4 (297 mm)
    section.left_margin = Mm(25)                    Marge gauche 25 mm
    section.right_margin = Mm(25)                   Marge droite 25 mm
    section.top_margin = Mm(25)                     Marge haute 25 mm
    section.bottom_margin = Mm(25)                  Marge basse 25 mm

    # Nouvelle section (page suivante avec orientation différente)
    from docx.enum.section import WD_SECTION
    section = doc.add_section(WD_SECTION.NEW_PAGE)  Saut de page + nouvelle section
    section.orientation = WD_ORIENT.LANDSCAPE        Orientation paysage
    section.page_width = Mm(297)                     Largeur = hauteur A4
    section.page_height = Mm(210)                    Hauteur = largeur A4

  ── UNITÉS DE MESURE ─────────────────────────────────────────────────────────────
    from docx.shared import Pt, Cm, Mm, Inches

    Pt(12)             12 points (1 pt = 1/72 pouce)
    Cm(2.5)            2.5 centimètres
    Mm(25)             25 millimètres
    Inches(1)          1 pouce

  ── SAUVEGARDE ───────────────────────────────────────────────────────────────────
    doc.save("sortie.docx")                        Sauvegarde simple
    doc.save("sortie.docx")                        Pas de compression spécifique

  EXEMPLES     :
    from docx import Document
    from docx.shared import Cm

    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.5)

    doc.add_heading('Mon Rapport', 0)
    doc.save("mon_document.docx")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [style]  Styles et couleurs  —  police, taille, gras, etc.                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Appliquer des styles au texte via les objets Run et Paragraph.
  POURQUOI     : Contrôler l'apparence du texte (gras, italique, couleur, police).

  ── COULEURS (RGB) ────────────────────────────────────────────────────────────────
    from docx.shared import RGBColor

    # Définir une couleur (valeurs 0-255)
    RGBColor(0, 0, 0)                    Noir
    RGBColor(255, 255, 255)              Blanc
    RGBColor(255, 0, 0)                  Rouge
    RGBColor(0, 255, 0)                  Vert
    RGBColor(0, 0, 255)                  Bleu
    RGBColor(255, 255, 0)                Jaune
    RGBColor(128, 128, 128)              Gris moyen

    # Convertisseur hex → RGB
    def hex_to_rgb(hex_str):
        """Convertit '#RRGGBB' ou 'RRGGBB' en RGBColor pour docx."""
        h = hex_str.lstrip('#')
        return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    hex_to_rgb('#3498DB')                 Bleu Material
    hex_to_rgb('#2ECC71')                 Vert Material
    hex_to_rgb('#E74C3C')                 Rouge Material

  ── PALETTE MATERIELLE PRÊTE À L'EMPLOI ─────────────────────────────────────────
    from docx.shared import RGBColor

    BLEU_FONCE   = RGBColor(26, 71, 128)          #1A4780
    BLEU         = RGBColor(52, 152, 219)         #3498DB
    BLEU_CLAIR   = RGBColor(174, 214, 247)        #AED8F7
    VERT         = RGBColor(46, 204, 113)         #2ECC71
    ROUGE        = RGBColor(231, 76, 60)          #E74C3C
    ORANGE       = RGBColor(230, 126, 34)         #E67E22
    VIOLET       = RGBColor(142, 68, 173)         #8E44AD
    GRIS_FONCE   = RGBColor(51, 51, 51)           #333333
    GRIS         = RGBColor(128, 128, 128)        #808080
    GRIS_CLAIR   = RGBColor(241, 241, 241)        #F1F1F1
    BLANC        = RGBColor(255, 255, 255)
    NOIR         = RGBColor(0, 0, 0)

  ── POLICES ───────────────────────────────────────────────────────────────────────
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # Police et taille
    run.font.name = 'Arial'
    run.font.size = Pt(12)

    # Style de caractère
    run.bold = True                              Gras
    run.italic = True                            Italique
    run.underline = True                          Souligné
    run.font.color.rgb = RGBColor(255, 0, 0)     Couleur du texte

    # Police par défaut du document
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    def set_font(doc, font_name):
        """Définit la police par défaut pour tout le document."""
        style = doc.styles['Normal']
        style.font.name = font_name
        # Pour les caractères asiatiques
        style._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)

  ── PARAGRAPHES ───────────────────────────────────────────────────────────────────
    p = doc.add_paragraph('Texte du paragraphe')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER        Centré
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT         Droite
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY       Justifié
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT          Gauche (défaut)

    # Espacement
    from docx.shared import Pt
    p.paragraph_format.space_before = Pt(12)      Espace avant
    p.paragraph_format.space_after = Pt(12)       Espace après
    p.paragraph_format.line_spacing = 1.5          Interligne 1.5

  ── RUNS (morceaux de texte dans un paragraphe) ──────────────────────────────────
    p = doc.add_paragraph()
    run1 = p.add_run('Texte en ')
    run1.font.name = 'Arial'
    run1.font.size = Pt(12)

    run2 = p.add_run('gras')
    run2.bold = True
    run2.font.color.rgb = RGBColor(255, 0, 0)

    run3 = p.add_run(' et normal.')
    run3.font.name = 'Arial'

  ── STYLES PRÉDÉFINIS ─────────────────────────────────────────────────────────────
    doc.add_heading('Titre niveau 1', level=1)     Style 'Heading 1'
    doc.add_heading('Titre niveau 2', level=2)     Style 'Heading 2'
    doc.add_paragraph('Normal', style='Normal')     Style Normal
    doc.add_paragraph('Liste', style='List Bullet') Liste à puces
    doc.add_paragraph('Liste numérotée', style='List Number') Liste numérotée

    # Personnaliser un style existant
    from docx.enum.style import WD_STYLE_TYPE
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [par]  Paragraphes et texte  —  insertions avancées                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Ajouter du texte formaté, des listes, des tabulations.
  POURQUOI     : Contrôle fin du contenu textuel.

  ── LISTES ────────────────────────────────────────────────────────────────────────
    # Liste à puces
    doc.add_paragraph('Premier élément', style='List Bullet')
    doc.add_paragraph('Deuxième élément', style='List Bullet')

    # Liste numérotée
    doc.add_paragraph('Premier', style='List Number')
    doc.add_paragraph('Deuxième', style='List Number')

    # Liste à plusieurs niveaux
    p = doc.add_paragraph('Niveau 1', style='List Number')
    p = doc.add_paragraph('Niveau 2', style='List Number 2')
    p = doc.add_paragraph('Niveau 3', style='List Number 3')

  ── TABULATIONS ───────────────────────────────────────────────────────────────────
    from docx.shared import Cm
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER

    p = doc.add_paragraph()
    p.paragraph_format.tab_stops.add_tab_stop(
        Cm(2), alignment=WD_TAB_ALIGNMENT.LEFT, leader=WD_TAB_LEADER.DOTS)
    p.paragraph_format.tab_stops.add_tab_stop(
        Cm(10), alignment=WD_TAB_ALIGNMENT.RIGHT)

    p.add_run('Gauche\tDroite')                    Tabulation entre les deux

  ── SAUTS ─────────────────────────────────────────────────────────────────────────
    from docx.enum.text import WD_BREAK

    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.LINE)            Saut de ligne simple
    p.add_run().add_break(WD_BREAK.PAGE)            Saut de page
    p.add_run().add_break(WD_BREAK.COLUMN)          Saut de colonne

  ── CARACTÈRES SPÉCIAUX ───────────────────────────────────────────────────────────
    run.add_text('\u2022')                           Bullet point (•)
    run.add_text('\u2014')                           Tiret cadratin (—)
    run.add_text('\u00A0')                           Espace insécable


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tbl]  Tableaux  —  création et mise en forme                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Créer des tableaux avec lignes, colonnes, fusion, couleurs.
  POURQUOI     : Factures, rapports, données structurées.

  ── CRÉATION DE BASE ──────────────────────────────────────────────────────────────
    from docx.shared import Cm

    # Tableau 3 lignes x 4 colonnes
    table = doc.add_table(rows=3, cols=4)
    table.style = 'Table Grid'                       Style avec bordures

    # Accès aux cellules
    cell = table.cell(0, 0)                           Ligne 0, colonne 0
    cell.text = 'Contenu'

    # Parcourir les lignes et cellules
    for row in table.rows:
        for cell in row.cells:
            cell.text = 'Texte'

  ── REMPLISSAGE DE DONNÉES ────────────────────────────────────────────────────────
    data = [
        ['Nom', 'Âge', 'Ville'],
        ['Alice', '28', 'Paris'],
        ['Bob', '32', 'Lyon'],
        ['Charlie', '24', 'Marseille'],
    ]

    table = doc.add_table(rows=len(data), cols=len(data[0]))
    table.style = 'Table Grid'

    for i, row_data in enumerate(data):
        row = table.rows[i].cells
        for j, val in enumerate(row_data):
            row[j].text = str(val)

  ── FUSION DE CELLULES ───────────────────────────────────────────────────────────
    table = doc.add_table(rows=3, cols=3)
    table.style = 'Table Grid'

    # Fusion horizontale (ligne 0, colonnes 0-2)
    table.cell(0, 0).merge(table.cell(0, 2)).text = 'Cellule fusionnée'

    # Fusion verticale (colonne 0, lignes 1-2)
    table.cell(1, 0).merge(table.cell(2, 0)).text = 'Fusion verticale'

  ── LARGEUR DES COLONNES ─────────────────────────────────────────────────────────
    from docx.shared import Cm

    table = doc.add_table(rows=3, cols=4)
    table.style = 'Table Grid'

    # Définir la largeur de chaque colonne
    table.columns[0].width = Cm(3)
    table.columns[1].width = Cm(5)
    table.columns[2].width = Cm(4)
    table.columns[3].width = Cm(3)

    # Largeur préférée d'une cellule
    cell = table.cell(0, 0)
    cell.width = Cm(3)

  ── COULEURS DE FOND ET BORDURES ─────────────────────────────────────────────────
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    def set_cell_background(cell, color):
        """Définit la couleur de fond d'une cellule (format RGB hex: '1A4780')"""
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        shade = OxmlElement('w:shd')
        shade.set(qn('w:fill'), color)
        tcPr.append(shade)

    def set_cell_border(cell, border_color='000000', border_size=4):
        """Définit les bordures d'une cellule"""
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        for border_name in ['top', 'left', 'bottom', 'right']:
            border = OxmlElement(f'w:{border_name}')
            border.set(qn('w:val'), 'single')
            border.set(qn('w:sz'), str(border_size))
            border.set(qn('w:color'), border_color)
            tcPr.append(border)

    # Utilisation
    table = doc.add_table(rows=2, cols=2)
    set_cell_background(table.cell(0, 0), '3498DB')   Fond bleu
    set_cell_border(table.cell(0, 0), '000000', 4)    Bordure noire épaisse

  ── STYLES DE TABLEAU PRÉDÉFINIS ─────────────────────────────────────────────────
    table.style = 'Table Grid'                         Grille avec bordures
    table.style = 'Light Shading Accent 1'             Fond gris clair
    table.style = 'Medium Shading 1 Accent 2'          Fond coloré
    table.style = 'Colorful Grid Accent 3'             Grille colorée
    table.style = 'List Table 4'                       Tableau de liste

  ── ALIGNEMENT DANS LES CELLULES ─────────────────────────────────────────────────
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    cell = table.cell(0, 0)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER  Centré vertical

    # Alignement horizontal via le paragraphe
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER              Centré horizontal

  ── TABLEAU AVEC EN-TÊTE RÉPÉTÉ ──────────────────────────────────────────────────
    from docx.oxml import OxmlElement

    def set_repeat_header_row(table):
        """La première ligne se répète en haut de chaque page"""
        tbl = table._tbl
        tr = tbl.tr_lst[0]
        trPr = tr.get_or_add_trPr()
        tblHeader = OxmlElement('w:tblHeader')
        tblHeader.set(qn('w:val'), 'true')
        trPr.append(tblHeader)

  ── EXEMPLE : TABLEAU COMPLET ────────────────────────────────────────────────────
    def creer_tableau_facture(doc, data):
        table = doc.add_table(rows=1, cols=5)
        table.style = 'Table Grid'

        # En-tête
        header_cells = table.rows[0].cells
        header_cells[0].text = 'Désignation'
        header_cells[1].text = 'Qté'
        header_cells[2].text = 'Prix unitaire'
        header_cells[3].text = 'TVA'
        header_cells[4].text = 'Total'

        # Style en-tête
        for cell in header_cells:
            set_cell_background(cell, '1A4780')            Fond bleu foncé
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.color.rgb = RGBColor(255,255,255) Texte blanc
                    run.font.bold = True
                    run.font.name = 'Arial'
                    run.font.size = Pt(11)

        # Largeurs colonnes
        table.columns[0].width = Cm(8)                     Désignation
        table.columns[1].width = Cm(2)                     Qté
        table.columns[2].width = Cm(3)                     Prix unitaire
        table.columns[3].width = Cm(2.5)                   TVA
        table.columns[4].width = Cm(3)                     Total

        # Données
        for ligne in data:
            row_cells = table.add_row().cells
            row_cells[0].text = ligne['designation']
            row_cells[1].text = str(ligne['qte'])
            row_cells[2].text = f"{ligne['prix']:.2f} €"
            row_cells[3].text = f"{ligne['tva']}%"
            row_cells[4].text = f"{ligne['total']:.2f} €"

            # Alternance de couleurs
            if len(table.rows) % 2 == 1:                     Lignes paires
                for cell in row_cells:
                    set_cell_background(cell, 'F2F2F2')      Gris clair

        return table


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [img]  Insertion d'images  —  ajouter des images                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Insérer des images PNG, JPEG, etc. dans le document.
  POURQUOI     : Logos, photos, graphiques, signatures.

  ── INSERTION SIMPLE ──────────────────────────────────────────────────────────────
    from docx.shared import Cm

    # Depuis un fichier
    doc.add_picture('logo.png', width=Cm(3), height=Cm(2))

    # Sans spécifier la hauteur (conservation du ratio)
    doc.add_picture('photo.jpg', width=Cm(10))

    # Dans un paragraphe existant
    p = doc.add_paragraph()
    run = p.add_run()
    run.add_picture('image.png', width=Cm(5))

  ── IMAGE DEPUIS BYTES (PIL, QR, etc.) ───────────────────────────────────────────
    import io
    from PIL import Image as PILImage
    from docx.shared import Cm

    # PIL → bytes → docx
    pil_img = PILImage.open('photo.jpg')
    buf = io.BytesIO()
    pil_img.save(buf, format='PNG')
    doc.add_picture(buf, width=Cm(8))

    # QR code → bytes → docx
    import qrcode
    qr = qrcode.make('https://example.com')
    buf = io.BytesIO()
    qr.save(buf, format='PNG')
    doc.add_picture(buf, width=Cm(3))

  ── POSITIONNEMENT AVANCÉ ─────────────────────────────────────────────────────────
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # Image centrée
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture('logo.png', width=Cm(5))

    # Image à droite
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run()
    run.add_picture('logo.png', width=Cm(5))

  ── IMAGE EN FOND D'EAU / WATERMARK ───────────────────────────────────────────────
    # Pas de support direct, utiliser l'en-tête avec image positionnée
    section = doc.sections[0]
    header = section.header
    p = header.paragraphs[0]
    run = p.add_run()
    run.add_picture('watermark.png', width=Cm(21))
    # Ajuster l'opacité via l'image source


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hdft]  En-têtes et pieds de page                                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Ajouter des en-têtes et pieds de page récurrents.
  POURQUOI     : Documents professionnels avec logo, titre, numéros de page.

  ── EN-TÊTE SIMPLE ────────────────────────────────────────────────────────────────
    section = doc.sections[0]

    # En-tête (première page)
    header = section.header
    p = header.paragraphs[0]
    p.text = 'Mon Document Professionnel'
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.font.size = Pt(10)
    p.font.color.rgb = RGBColor(128, 128, 128)

    # En-tête pour pages paires/impaires différentes
    section.different_first_page_header_footer = True   Première page différente
    section.header.is_linked_to_previous = False

  ── PIED DE PAGE AVEC NUMÉRO ──────────────────────────────────────────────────────
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    section = doc.sections[0]
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Insertion du numéro de page
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    def add_page_number(paragraph):
        """Ajoute un champ de numéro de page dans un paragraphe"""
        run = paragraph.add_run()
        fldChar = OxmlElement('w:fldChar')
        fldChar.set(qn('w:fldCharType'), 'begin'
```
