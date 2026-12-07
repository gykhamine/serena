```text
========================================================================================
  BIBLE FITZ — GÉNÉRATION DE PDF : MISE EN FORME, COULEURS, FORMES, IMAGES
  LÉGENDE : [doc] = Document | [page] = Page | [shape] = Shape | [txt] = texte
            [img] = image | [col] = couleur | [tbl] = tableau | [lay] = layout
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [doc]  Créer un document PDF  —  fitz.open() vide                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Initialiser un PDF vide et y ajouter des pages.
  POURQUOI     : Tout PDF généré from scratch commence ici.

  ── CRÉATION ET STRUCTURE ────────────────────────────────────────────────────────
    import fitz

    doc = fitz.open()                            Nouveau PDF vide
    page = doc.new_page()                        Page A4 portrait (595×842 pts)
    page = doc.new_page(width=595, height=842)   A4 portrait explicite
    page = doc.new_page(width=842, height=595)   A4 paysage
    page = doc.new_page(width=612, height=792)   US Letter
    page = doc.new_page(pno=-1)                  Insère à la fin (défaut)
    page = doc.new_page(pno=0)                   Insère en première position

  ── FORMATS DE PAGE COURANTS (en points : 1pt = 1/72 pouce) ─────────────────────
    A4  portrait  : width=595,  height=842
    A4  paysage   : width=842,  height=595
    A3  portrait  : width=842,  height=1191
    Letter        : width=612,  height=792
    Legal         : width=612,  height=1008

  ── CONSTANTES UTILES ────────────────────────────────────────────────────────────
    # Convertir mm → pts
    def mm(v): return v * 72 / 25.4
    def cm(v): return v * 72 / 2.54

    # Marges classiques (en pts)
    MARGE = 56        # ~2 cm
    HAUT  = 56
    BAS   = 56

  ── SAUVEGARDE ───────────────────────────────────────────────────────────────────
    doc.save("sortie.pdf")                       Sauvegarde simple
    doc.ez_save("sortie.pdf")                    Sauvegarde optimisée (garbage+deflate)
    doc.save("sortie.pdf",
        garbage=4,                               Nettoyage maximal
        deflate=True,                            Compression des flux
        deflate_images=True,                     Compression des images
        clean=True)                              Nettoyage du contenu
    doc.tobytes()                                PDF en bytes (pour API/mémoire)

  EXEMPLES     :
    import fitz

    doc  = fitz.open()
    page = doc.new_page(width=595, height=842)   # A4 portrait

    # ... insérer du contenu ...

    doc.ez_save("mon_document.pdf")
    doc.close()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [col]  Couleurs  —  conventions et palette                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Toutes les couleurs dans fitz sont des tuples RGB normalisés (0.0-1.0).
  POURQUOI     : Comprendre la convention avant de dessiner quoi que ce soit.

  ── CONVENTION FITZ ──────────────────────────────────────────────────────────────
    # RGB : chaque composante entre 0.0 et 1.0
    (0, 0, 0)              Noir
    (1, 1, 1)              Blanc
    (1, 0, 0)              Rouge
    (0, 1, 0)              Vert
    (0, 0, 1)              Bleu
    (1, 1, 0)              Jaune
    (1, 0, 1)              Magenta
    (0, 1, 1)              Cyan
    (0.5, 0.5, 0.5)        Gris moyen
    (0.2, 0.2, 0.2)        Gris foncé
    (0.9, 0.9, 0.9)        Gris clair
    None                   Transparent (pas de trait ou pas de remplissage)

  ── CONVERTISSEUR HEX → RGB ──────────────────────────────────────────────────────
    def hex_to_rgb(hex_str):
        """Convertit '#RRGGBB' ou 'RRGGBB' en tuple (r, g, b) pour fitz."""
        h = hex_str.lstrip("#")
        return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))

    hex_to_rgb("#3498DB")   # (0.204, 0.596, 0.859) — bleu Material
    hex_to_rgb("#2ECC71")   # (0.180, 0.800, 0.443) — vert Material
    hex_to_rgb("#E74C3C")   # (0.906, 0.298, 0.235) — rouge Material

  ── PALETTE MATERIELLE PRÊTE À L'EMPLOI ─────────────────────────────────────────
    BLEU_FONCE   = (0.102, 0.278, 0.502)         #1A4780
    BLEU         = (0.204, 0.596, 0.859)         #3498DB
    BLEU_CLAIR   = (0.686, 0.851, 0.969)         #AED8F7
    VERT         = (0.180, 0.800, 0.443)         #2ECC71
    ROUGE        = (0.906, 0.298, 0.235)         #E74C3C
    ORANGE       = (0.902, 0.494, 0.133)         #E67E22
    VIOLET       = (0.557, 0.267, 0.678)         #8E44AD
    GRIS_FONCE   = (0.200, 0.200, 0.200)         #333333
    GRIS         = (0.502, 0.502, 0.502)         #808080
    GRIS_CLAIR   = (0.945, 0.945, 0.945)         #F1F1F1
    BLANC        = (1.000, 1.000, 1.000)
    NOIR         = (0.000, 0.000, 0.000)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [shape]  Dessin de formes  —  new_shape() + draw_* + finish() + commit()         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Dessiner des formes géométriques (rectangles, lignes, cercles…).
  POURQUOI     : Encadrés, séparateurs, fonds colorés, graphiques simples.
  CONTEXTE     : Toujours utiliser new_shape() → draw_*() → finish() → commit().

  ── WORKFLOW SHAPE ────────────────────────────────────────────────────────────────
    shape = page.new_shape()             ① Crée un objet Shape

    shape.draw_rect(rect)                ② Dessine une ou plusieurs formes
    shape.draw_line(p1, p2)
    # ...

    shape.finish(                        ③ Applique le style à TOUTES les formes précédentes
        color=None,                         Couleur du trait (None = pas de trait)
        fill=None,                          Couleur de remplissage (None = transparent)
        width=1,                            Épaisseur du trait
        dashes=None,                        Pointillés (ex: "[3 2] 0")
        even_odd=False,                     Règle de remplissage
        closePath=True,                     Ferme le chemin
        lineCap=0,                          Extrémité : 0=butt, 1=round, 2=square
        lineJoin=0,                         Jonction : 0=miter, 1=round, 2=bevel
        opacity=1.0,                        Opacité (0.0–1.0)
        stroke_opacity=1.0,                 Opacité du trait seulement
        fill_opacity=1.0,                   Opacité du remplissage seulement
    )

    shape.commit()                       ④ Inscrit définitivement dans la page

  ── FORMES DISPONIBLES ───────────────────────────────────────────────────────────
    shape.draw_rect(fitz.Rect(x0,y0,x1,y1))          Rectangle
    shape.draw_rect(fitz.Rect(50,50,300,150))         Rectangle 250×100 pts
    shape.draw_line(fitz.Point(x1,y1),
                    fitz.Point(x2,y2))                Ligne
    shape.draw_circle(fitz.Point(cx,cy), r)           Cercle (centre, rayon)
    shape.draw_oval(fitz.Rect(x0,y0,x1,y1))          Ellipse dans un rectangle
    shape.draw_bezier(p1, p2, p3, p4)                 Courbe de Bézier cubique
    shape.draw_curve(p1, p2, p3)                      Courbe quadratique
    shape.draw_polyline([p1, p2, p3, p4])             Polyligne
    shape.draw_squiggle(p1, p2, breadth=2)            Ligne ondulée
    shape.draw_sector(fitz.Point(cx,cy),
                      fitz.Point(px,py),
                      beta, fullSector=True)          Secteur/camembert
    shape.draw_quad(fitz.Quad(ul,ur,ll,lr))           Quadrilatère

  ── RECTANGLE AVEC COINS ARRONDIS ────────────────────────────────────────────────
    # Simuler coins arrondis avec clip et remplissage
    rect = fitz.Rect(50, 100, 300, 200)
    shape = page.new_shape()
    shape.draw_rect(rect)
    shape.finish(fill=(0.2, 0.5, 0.8), color=None)
    shape.commit()

  ── EXEMPLES PRATIQUES ────────────────────────────────────────────────────────────
    # ── Fond coloré pleine page ──
    shape = page.new_shape()
    shape.draw_rect(page.rect)
    shape.finish(fill=(0.97, 0.97, 0.97), color=None)
    shape.commit()

    # ── Ligne séparatrice ──
    shape = page.new_shape()
    shape.draw_line(fitz.Point(50, 200), fitz.Point(545, 200))
    shape.finish(color=(0.7, 0.7, 0.7), width=0.5)
    shape.commit()

    # ── Rectangle coloré avec bordure ──
    shape = page.new_shape()
    shape.draw_rect(fitz.Rect(50, 50, 300, 120))
    shape.finish(fill=(0.9, 0.95, 1.0),
                 color=(0.2, 0.5, 0.8), width=1.5)
    shape.commit()

    # ── Cercle rempli ──
    shape = page.new_shape()
    shape.draw_circle(fitz.Point(100, 100), 30)
    shape.finish(fill=(1, 0.4, 0.1), color=None)
    shape.commit()

    # ── Ligne pointillée ──
    shape = page.new_shape()
    shape.draw_line(fitz.Point(50, 300), fitz.Point(545, 300))
    shape.finish(color=(0.5, 0.5, 0.5), width=1,
                 dashes="[4 3] 0")
    shape.commit()

    # ── Triangle ──
    shape = page.new_shape()
    shape.draw_polyline([
        fitz.Point(100, 200),
        fitz.Point(200, 50),
        fitz.Point(300, 200),
        fitz.Point(100, 200),   # fermer
    ])
    shape.finish(fill=(0.2, 0.8, 0.4), color=(0,0,0), width=1)
    shape.commit()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [txt]  Insertion de texte  —  insert_text / insert_textbox / insert_htmlbox      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Insérer du texte simple, dans une zone, ou formaté en HTML.
  POURQUOI     : Titres, corps de texte, labels, numéros de page.

  ── INSERT_TEXT — TEXTE À POSITION FIXE ─────────────────────────────────────────
    page.insert_text(
        fitz.Point(x, y),                        Point de départ (bas-gauche du texte)
        "Texte à insérer",
        fontsize=12,                             Taille en points
        fontname="helv",                         Police intégrée
        fontfile=None,                           Chemin vers une police TTF/OTF
        color=(0, 0, 0),                         Couleur RGB (0-1)
        fill=None,                               Couleur de remplissage (contour)
        rotate=0,                                Rotation (0, 90, 180, 270)
        morph=None,                              Transformation géométrique
        stroke_opacity=1,                        Opacité du trait
        fill_opacity=1,                          Opacité du remplissage
        overlay=True,                            True = au-dessus du contenu existant
        encoding=fitz.TEXT_ENCODING_LATIN,       Encodage
    )

  ── INSERT_TEXTBOX — TEXTE DANS UN RECTANGLE ────────────────────────────────────
    reste = page.insert_textbox(
        fitz.Rect(x0, y0, x1, y1),              Rectangle cible
        "Texte long qui s'adapte automatiquement...",
        fontsize=11,
        fontname="helv",
        fontfile=None,
        color=(0, 0, 0),
        fill=None,
        expandtabs=4,                            Taille des tabulations
        align=fitz.TEXT_ALIGN_LEFT,              Alignement
        rotate=0,                                Rotation (0, 90, 180, 270)
        overlay=True,
        stroke_opacity=1,
        fill_opacity=1,
    )
    # reste < 0 → texte tronqué (ne rentrait pas dans le rectangle)
    # reste >= 0 → espace restant en pixels

  ── ALIGNEMENTS ──────────────────────────────────────────────────────────────────
    fitz.TEXT_ALIGN_LEFT                         Gauche (défaut)
    fitz.TEXT_ALIGN_CENTER                       Centré
    fitz.TEXT_ALIGN_RIGHT                        Droite
    fitz.TEXT_ALIGN_JUSTIFY                      Justifié

  ── POLICES INTÉGRÉES (fontname) ─────────────────────────────────────────────────
    "helv"      Helvetica (sans-serif, polyvalent)
    "hebo"      Helvetica Bold
    "heit"      Helvetica Italic
    "hebi"      Helvetica Bold Italic
    "cour"      Courier (monospace)
    "cobo"      Courier Bold
    "coit"      Courier Italic
    "cobi"      Courier Bold Italic
    "tiro"      Times Roman (serif)
    "tibo"      Times Bold
    "tiit"      Times Italic
    "tibi"      Times Bold Italic
    "symb"      Symbol
    "zadb"      ZapfDingbats

  ── POLICES EXTERNES (TTF / OTF) ─────────────────────────────────────────────────
    # Utiliser n'importe quelle police TTF/OTF
    page.insert_text(
        fitz.Point(72, 200),
        "Texte avec police personnalisée",
        fontfile="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        fontname="custom",                       Nom interne (au choix)
        fontsize=14,
        color=(0, 0, 0),
    )

    # Enregistrer la police dans le document (réutilisation)
    page.insert_font(fontfile="/chemin/police.ttf", fontname="mafont")
    page.insert_text(fitz.Point(72, 200), "Texte", fontname="mafont")

  ── INSERT_HTMLBOX — TEXTE FORMATÉ HTML ─────────────────────────────────────────
    # PyMuPDF 1.23+ — HTML dans une zone
    page.insert_htmlbox(
        fitz.Rect(50, 50, 545, 400),
        """<h1 style="color:#1a4780;">Titre Principal</h1>
           <p>Paragraphe avec du texte <b>gras</b> et <i>italique</i>.</p>
           <ul>
             <li>Premier élément</li>
             <li>Deuxième élément</li>
           </ul>
           <p style="color:red;">Texte en rouge</p>""",
        css="* { font-family: sans-serif; font-size: 11pt; }",
    )

  ── MESURER LE TEXTE AVANT INSERTION ────────────────────────────────────────────
    # Taille d'un texte pour centrage ou alignement
    tw = fitz.get_text_length(
        "Mon texte", fontname="helv", fontsize=12)   Largeur en pts

  EXEMPLES     :
    import fitz

    doc  = fitz.open()
    page = doc.new_page(width=595, height=842)
    W, H = page.rect.width, page.rect.height

    # Titre centré
    titre = "Mon Document"
    fs = 24
    tw = fitz.get_text_length(titre, fontname="hebo", fontsize=fs)
    page.insert_text(
        fitz.Point((W - tw) / 2, 100),
        titre, fontsize=fs, fontname="hebo",
        color=(0.1, 0.3, 0.6))

    # Corps de texte justifié
    page.insert_textbox(
        fitz.Rect(56, 130, W - 56, 400),
        "Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 10,
        fontsize=11, fontname="tiro",
        align=fitz.TEXT_ALIGN_JUSTIFY,
        color=(0.1, 0.1, 0.1))

    doc.ez_save("test_texte.pdf")
    doc.close()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [img]  Insertion d'images  —  insert_image / show_pdf_page                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Insérer des images PNG, JPEG, SVG ou des pages PDF dans une page.
  POURQUOI     : Logos, photos, graphiques, tampons, QR codes.

  ── INSERT_IMAGE ─────────────────────────────────────────────────────────────────
    page.insert_image(
        fitz.Rect(x0, y0, x1, y1),              Rectangle de destination
        filename="logo.png",                     Depuis un fichier
    )
    page.insert_image(rect, stream=img_bytes)    Depuis bytes en mémoire
    page.insert_image(rect, pixmap=pix)          Depuis un Pixmap fitz
    page.insert_image(rect, filename="f.png",
        keep_proportion=True)                    Conserve le ratio (défaut True)
    page.insert_image(rect, filename="f.png",
        rotate=0)                                Rotation (0, 90, 180, 270)
    page.insert_image(rect, filename="f.png",
        overlay=True)                            Au-dessus du contenu existant
    page.insert_image(rect, filename="f.png",
        overlay=False)                           En dessous (fond)

  ── DEPUIS BYTES (PIL, QR, etc.) ─────────────────────────────────────────────────
    import io
    from PIL import Image as PILImage

    # PIL → bytes → fitz
    pil_img = PILImage.open("photo.jpg")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    page.insert_image(rect, stream=buf.getvalue())

    # QR code → bytes → fitz
    import qrcode
    qr = qrcode.make("https://example.com")
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    page.insert_image(fitz.Rect(400, 700, 540, 820),
                      stream=buf.getvalue())

  ── SHOW_PDF_PAGE (PDF dans PDF) ─────────────────────────────────────────────────
    with fitz.open("template.pdf") as src:
        page.show_pdf_page(
            fitz.Rect(0, 0, 595, 842),           Zone de destination
            src, pno=0,                           Page source
            keep_proportion=True,
            overlay=True)

  ── PLACEMENT INTELLIGENT ────────────────────────────────────────────────────────
    def rect_image(page, x, y, largeur, fichier):
        """Place une image à (x,y) avec la largeur donnée en conservant le ratio."""
        import fitz
        pix = fitz.open(fichier)[0].get_pixmap()
        ratio = pix.height / pix.width
        hauteur = largeur * ratio
        rect = fitz.Rect(x, y, x + largeur, y + hauteur)
        page.insert_image(rect, filename=fichier, keep_proportion=True)
        return hauteur   # Retourne la hauteur réelle

  EXEMPLES     :
    # Logo en haut à droite
    page.insert_image(
        fitz.Rect(450, 30, 545, 90),
        filename="logo.png", keep_proportion=True)

    # Photo centrée
    W = page.rect.width
    img_w = 300
    page.insert_image(
        fitz.Rect((W-img_w)/2, 200, (W+img_w)/2, 450),
        filename="photo.jpg", keep_proportion=True)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [lay]  Mise en page avancée  —  en-tête, pied de page, colonnes                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Structurer une page avec des zones dédiées.
  POURQUOI     : Documents professionnels, rapports, factures, lettres.

  ── EN-TÊTE ──────────────────────────────────────────────────────────────────────
    def entete(page, titre, sous_titre="", logo=None):
        W = page.rect.width
        # Bande de fond
        shape = page.new_shape()
        shape.draw_rect(fitz.Rect(0, 0, W, 80))
        shape.finish(fill=(0.1, 0.3, 0.6), color=None)
        shape.commit()
        # Titre
        tw = fitz.get_text_length(titre, "hebo", 20)
        page.insert_text(fitz.Point((W-tw)/2, 35),
            titre, fontsize=20, fontname="hebo", color=(1,1,1))
        # Sous-titre
        if sous_titre:
            tw2 = fitz.get_text_length(sous_titre, "helv", 11)
            page.insert_text(fitz.Point((W-tw2)/2, 58),
                sous_titre, fontsize=11, fontname="helv",
                color=(0.8, 0.9, 1.0))
        # Logo
        if logo:
            page.insert_image(fitz.Rect(W-90, 10, W-10, 70),
                filename=logo, keep_proportion=True)
        # Ligne séparatrice
        shape = page.new_shape()
        shape.draw_line(fitz.Point(0, 80), fitz.Point(W, 80))
        shape.finish(color=(0.1, 0.3, 0.6), width=2)
        shape.commit()

  ── PIED DE PAGE ─────────────────────────────────────────────────────────────────
    def pied_de_page(page, texte_gauche="", texte_droite="", num_page=None):
        W, H = page.rect.width, page.rect.height
        y_ligne = H - 40
        # Ligne
        shape = page.new_shape()
        shape.draw_line(fitz.Point(40, y_ligne), fitz.Point(W-40, y_ligne))
        shape.finish(color=(0.7, 0.7, 0.7), width=0.5)
        shape.commit()
        # Texte gauche
        if texte_gauche:
            page.insert_text(fitz.Point(40, H-20),
                texte_gauche, fontsize=9, fontname="helv",
                color=(0.5, 0.5, 0.5))
        # Numéro de page (centré)
        if num_page is not None:
            label = str(num_page)
            tw = fitz.get_text_length(label, "helv", 9)
            page.insert_text(fitz.Point((W-tw)/2, H-20),
                label, fontsize=9, fontname="helv",
                color=(0.5, 0.5, 0.5))
        # Texte droite
        if texte_droite:
            tw = fitz.get_text_length(texte_droite, "helv", 9)
            page.insert_text(fitz.Point(W-40-tw, H-20),
                texte_droite, fontsize=9, fontname="helv",
                color=(0.5, 0.5, 0.5))

  ── MISE EN PAGE 2 COLONNES ─────────────────────────────────────────────────────
    W, H = page.rect.width, page.rect.height
    MARGE   = 50
    GOUTTIERE = 15
    col_w   = (W - 2*MARGE - GOUTTIERE) / 2
    col1    = fitz.Rect(MARGE,          100, MARGE + col_w,          H - 60)
    col2    = fitz.Rect(MARGE+col_w+GOUTTIERE, 100, W-MARGE, H - 60)

    page.insert_textbox(col1, texte1,
        fontsize=10, fontname="tiro",
        align=fitz.TEXT_ALIGN_JUSTIFY)
    page.insert_textbox(col2, texte2,
        fontsize=10, fontname="tiro",
        align=fitz.TEXT_ALIGN_JUSTIFY)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tbl]  Tableaux  —  dessin manuel de grilles                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Générer des tableaux avec lignes, colonnes et couleurs alternées.
  POURQUOI     : Factures, rapports, listes de données, comparatifs.

  ── TABLEAU COMPLET ───────────────────────────────────────────────────────────────
    def dessiner_tableau(page, x, y, colonnes, lignes,
                         col_widths=None, row_height=22,
                         header_color=(0.1, 0.3, 0.6),
                         alt_color=(0.95, 0.97, 1.0),
                         border_color=(0.7, 0.7, 0.7),
                         text_header=(1,1,1),
                         text_body=(0.1, 0.1, 0.1),
                         fontsize=10):
        """
        colonnes  : liste de noms de colonnes
        lignes    : liste de lignes (chaque ligne = liste de valeurs)
        col_widths: liste de largeurs (None = égales)
        """
        nb_cols = len(colonnes)
        if col_widths is None:
            largeur_totale = page.rect.width - 2 * x
            col_widths = [largeur_totale / nb_cols] * nb_cols

        shape = page.new_shape()

        # ── En-tête ──
        cx = x
        for i, (col, cw) in enumerate(zip(colonnes, col_widths)):
            rect_h = fitz.Rect(cx, y, cx + cw, y + row_height)
            shape.draw_rect(rect_h)
            shape.finish(fill=header_color, color=border_color, width=0.5)
            shape.commit()
            tw = fitz.get_text_length(col, "hebo", fontsize)
            page.insert_text(
                fitz.Point(cx + (cw - tw) / 2, y + row_height - 6),
                col, fontsize=fontsize, fontname="hebo",
                color=text_header)
            cx += cw

        # ── Lignes de données ──
        for j, ligne in enumerate(lignes):
            ry = y + (j + 1) * row_height
            fond = alt_color if j % 2 == 0 else (1, 1, 1)
            cx = x
            for k, (val, cw) in enumerate(zip(ligne, col_widths)):
                rect_c = fitz.Rect(cx, ry, cx + cw, ry + row_height)
                shape = page.new_shape()
                shape.draw_rect(rect_c)
                shape.finish(fill=fond, color=border_color, width=0.3)
                shape.commit()
                texte = str(val)
                # Alignement numérique à droite
                if isinstance(val, (int, float)):
                    tw = fitz.get_text_length(texte, "helv", fontsize)
                    px = cx + cw - tw - 5
                else:
                    px = cx + 5
                page.insert_text(
                    fitz.Point(px, ry + row_height - 6),
                    texte, fontsize=fontsize, fontname="helv",
                    color=text_body)
                cx += cw

        hauteur_totale = (len(lignes) + 1) * row_height
        return y + hauteur_totale   # Retourne la position Y de fin

  ── USAGE ────────────────────────────────────────────────────────────────────────
    colonnes = ["Réf.", "Désignation", "Qté", "Prix unit.", "Total"]
    lignes   = [
        ["P001", "Produit A",   2, "15,00 €", "30,00 €"],
        ["P002", "Produit B",   1, "45,00 €", "45,00 €"],
        ["P003", "Service C",   3, "20,00 €", "60,00 €"],
    ]
    col_widths = [60, 180, 40, 80, 80]

    y_fin = dessiner_tableau(page, x=50, y=200,
        colonnes=colonnes, lignes=lignes,
        col_widths=col_widths, row_height=24)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [lay]  Recettes complètes  —  documents types                                    │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── FACTURE COMPLÈTE ──────────────────────────────────────────────────────────────
    import fitz, io

    def generer_facture(data, sortie="facture.pdf"):
        doc  = fitz.open()
        page = doc.new_page(width=595, height=842)
        W, H = page.rect.width, page.rect.height
        M    = 50   # Marge

        # ── Fond de page légèrement gris ──
        shape = page.new_shape()
        shape.draw_rect(page.rect)
        shape.finish(fill=(0.98, 0.98, 0.98), color=None)
        shape.commit()

        # ── Bande en-tête bleue ──
        shape = page.new_shape()
        shape.draw_rect(fitz.Rect(0, 0, W, 90))
        shape.finish(fill=(0.10, 0.28, 0.50), color=None)
        shape.commit()

        # ── Nom de la société (en-tête) ──
        page.insert_text(fitz.Point(M, 45),
            data["societe"], fontsize=22, fontname="hebo",
            color=(1, 1, 1))
        page.insert_text(fitz.Point(M, 68),
            data["slogan"], fontsize=10, fontname="helv",
            color=(0.7, 0.85, 1.0))

        # ── Titre FACTURE ──
        titre = "FACTURE"
        tw = fitz.get_text_length(titre, "hebo", 28)
        page.insert_text(fitz.Point(W - M - tw, 55),
            titre, fontsize=28, fontname="hebo",
            color=(1, 1, 1))

        # ── Numéro et date ──
        page.insert_text(fitz.Point(M, 120),
            f"N° {data['numero']}", fontsize=12, fontname="hebo",
            color=(0.1, 0.3, 0.6))
        tw_date = fitz.get_text_length(f"Date : {data['date']}", "helv", 10)
        page.insert_text(fitz.Point(W - M - tw_date, 120),
            f"Date : {data['date']}", fontsize=10, fontname="helv",
            color=(0.3, 0.3, 0.3))

        # ── Ligne séparatrice ──
        shape = page.new_shape()
        shape.draw_line(fitz.Point(M, 130), fitz.Point(W-M, 130))
        shape.finish(color=(0.1, 0.3, 0.6), width=1.5)
        shape.commit()

        # ── Blocs adresse (émetteur / destinataire) ──
        page.insert_textbox(fitz.Rect(M, 145, 280, 230),
            data["adresse_emetteur"],
            fontsize=9, fontname="helv", color=(0.3, 0.3, 0.3))

        # Encadré destinataire
        shape = page.new_shape()
        shape.draw_rect(fitz.Rect(310, 140, W-M, 230))
        shape.finish(fill=(1,1,1), color=(0.7,0.7,0.7), width=0.5)
        shape.commit()
        page.insert_text(fitz.Point(315, 158),
            "Facturer à :", fontsize=9, fontname="hebo",
            color=(0.1, 0.3, 0.6))
        page.insert_textbox(fitz.Rect(315, 163, W-M-5, 228),
            data["adresse_client"],
            fontsize=9, fontname="helv", color=(0.2, 0.2, 0.2))

        # ── Tableau des produits ──
        colonnes   = ["Désignation", "Qté", "Prix unit. HT", "TVA", "Total TTC"]
        col_widths = [195, 40, 90, 60, 80]
        y_fin = dessiner_tableau(page, x=M, y=250,
            colonnes=colonnes, lignes=data["lignes"],
            col_widths=col_widths, row_height=24)

        # ── Totaux ──
        shape = page.new_shape()
        shape.draw_rect(fitz.Rect(350, y_fin + 10, W-M, y_fin + 80))
        shape.finish(fill=(0.97, 0.97, 1.0),
                     color=(0.1, 0.3, 0.6), width=1)
        shape.commit()

        for i, (label, val) in enumerate([
            ("Sous-total HT :", data["ht"]),
            ("TVA (20%) :",     data["tva"]),
            ("TOTAL TTC :",     data["ttc"]),
        ]):
            y_t = y_fin + 28 + i * 18
            page.insert_text(fitz.Point(355, y_t), label,
                fontsize=10,
                fontname="hebo" if i == 2 else "helv",
                color=(0.1, 0.3, 0.6) if i == 2 else (0.3,0.3,0.3))
            tw = fitz.get_text_length(val, "hebo" if i==2 else "helv", 10)
            page.insert_text(fitz.Point(W-M-tw-5, y_t), val,
                fontsize=10,
                fontname="hebo" if i == 2 else "helv",
                color=(0.1, 0.1, 0.1))

        # ── Mentions légales (pied de page) ──
        shape = page.new_shape()
        shape.draw_line(fitz.Point(M, H-60), fitz.Point(W-M, H-60))
        shape.finish(color=(0.7,0.7,0.7), width=0.5)
        shape.commit()
        page.insert_textbox(fitz.Rect(M, H-55, W-M, H-10),
            data.get("mentions", "Mentions légales — SIRET : 000 000 000 00000"),
            fontsize=8, fontname="helv",
            align=fitz.TEXT_ALIGN_CENTER,
            color=(0.5, 0.5, 0.5))

        doc.ez_save(sortie)
        doc.close()
        return sortie

  ── RAPPORT MULTI-PAGES ───────────────────────────────────────────────────────────
    import fitz

    def rapport(titre_doc, sections, sortie="rapport.pdf"):
        doc  = fitz.open()
        W, H = 595, 842
        M    = 56

        for num_page, section in enumerate(sections, 1):
            page = doc.new_page(width=W, height=H)

            entete(page, titre_doc, section.get("sous_titre",""))
            pied_de_page(page, "Confidentiel", "2024", num_page)

            y = 110
            # Titre de section
            if section.get("titre"):
                page.insert_text(fitz.Point(M, y),
                    section["titre"], fontsize=16, fontname="hebo",
                    color=(0.1, 0.3, 0.6))
                shape = page.new_shape()
                shape.draw_line(fitz.Point(M, y+5),
                                fitz.Point(M+200, y+5))
                shape.finish(color=(0.1,0.3,0.6), width=2)
                shape.commit()
                y += 25

            # Corps de texte
            if section.get("texte"):
                reste = page.insert_textbox(
                    fitz.Rect(M, y, W-M, H-80),
                    section["texte"],
                    fontsize=11, fontname="tiro",
                    align=fitz.TEXT_ALIGN_JUSTIFY,
                    color=(0.1, 0.1, 0.1))
                y = H - 80 - max(reste, 0)

            # Image optionnelle
            if section.get("image"):
                img_h = 200
                page.insert_image(
                    fitz.Rect(M, y+10, W-M, y+10+img_h),
                    filename=section["image"],
                    keep_proportion=True)

        doc.ez_save(sortie)
        doc.close()


========================================================================================
  RÉCAPITULATIF FITZ GÉNÉRATION PDF
========================================================================================

  TÂCHE                              MÉTHODE
  ─────────────────────────────────────────────────────────────────────────────────
  Créer un PDF vide                  fitz.open()
  Ajouter une page A4                doc.new_page(width=595, height=842)
  Fond coloré pleine page            shape.draw_rect(page.rect) + finish(fill=...)
  Rectangle rempli                   shape.draw_rect(rect) + finish(fill=, color=, width=)
  Ligne                              shape.draw_line(p1, p2) + finish(color=, width=)
  Ligne pointillée                   finish(..., dashes="[4 3] 0")
  Cercle                             shape.draw_circle(centre, rayon)
  Ellipse                            shape.draw_oval(rect)
  Polygone / triangle                shape.draw_polyline([p1,p2,p3,p1])
  Texte à position fixe              page.insert_text(Point(x,y), texte, fontsize=, fontname=)
  Texte dans une zone                page.insert_textbox(rect, texte, align=)
  Texte HTML formaté                 page.insert_htmlbox(rect, html, css=)
  Texte centré                       fitz.get_text_length() pour calculer l'offset
  Police externe TTF                 page.insert_text(..., fontfile="police.ttf")
  Insérer une image                  page.insert_image(rect, filename=) ou stream=
  Image depuis PIL/QR                img → BytesIO → page.insert_image(rect, stream=)
  Tableau                            Boucle draw_rect + insert_text par cellule
  En-tête / pied de page             Fonctions réutilisables + formes + texte
  Sauvegarde                         doc.ez_save("fichier.pdf")
  Sauvegarde en mémoire              doc.tobytes()

  ── COULEURS ─────────────────────────────────────────────────────────────────────
  ⚠️  Toujours des tuples RGB normalisés (0.0–1.0), jamais 0–255
  (0,0,0)=Noir  (1,1,1)=Blanc  None=Transparent
  Convertir hex : tuple(int(h[i:i+2],16)/255 for i in (0,2,4))

  ── SHAPE : ORDRE DES OPÉRATIONS ─────────────────────────────────────────────────
  ① page.new_shape()    ② shape.draw_*()    ③ shape.finish()    ④ shape.commit()
  Un finish() s'applique à TOUS les draw_* précédents non encore finalisés.
  Plusieurs groupes style = plusieurs paires finish/commit.

  ── COORDONNÉES ──────────────────────────────────────────────────────────────────
  Origine (0,0) = coin HAUT-GAUCHE (Y augmente vers le BAS)
  A4 portrait : 595 × 842 pts  |  1 pt = 1/72 pouce ≈ 0.353 mm
  Convertir mm → pts : valeur_mm × 72 / 25.4

========================================================================================
```
