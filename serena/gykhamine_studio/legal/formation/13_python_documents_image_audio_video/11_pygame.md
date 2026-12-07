```text
========================================================================================
  BIBLE PYGAME — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [pg] = pygame | [surf] = Surface | [rect] = Rect | [evt] = Event
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Initialisation & Contrôle global  —  pygame / pygame.init                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Démarre, configure et arrête le moteur pygame
  POURQUOI     : Toute utilisation de pygame nécessite une initialisation préalable
  CONTEXTE     : Toujours en début et fin de programme

  FONCTIONS PRINCIPALES :
    pygame.init()                                Initialise tous les modules pygame
    pygame.quit()                                Désinitialise tous les modules
    pygame.get_init()                            True si pygame est initialisé
    pygame.get_error()                           Retourne le dernier message d'erreur
    pygame.set_error("msg")                      Définit un message d'erreur interne
    pygame.get_sdl_version()                     Retourne (major, minor, patch) de SDL
    pygame.get_sdl_byteorder()                   Endianness du système (LIL ou BIG)
    pygame.register_quit(fonction)               Enregistre une fonction à appeler à quit()
    pygame.version.ver                           Chaîne de version pygame ex: "2.5.0"
    pygame.version.vernum                        Tuple de version ex: (2, 5, 0)
    pygame.version.rev                           Révision de build

  MODULES INDIVIDUELS :
    pygame.display.init()                        Initialise uniquement l'affichage
    pygame.display.quit()                        Désinitialise l'affichage
    pygame.font.init()                           Initialise le module de polices
    pygame.font.quit()                           Désinitialise les polices
    pygame.mixer.init()                          Initialise le module audio
    pygame.mixer.quit()                          Désinitialise l'audio
    pygame.joystick.init()                       Initialise les joysticks
    pygame.joystick.quit()                       Désinitialise les joysticks

  EXEMPLES :
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Affichage & Fenêtre  —  pygame.display                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Crée et gère la fenêtre d'affichage principale
  POURQUOI     : Toute sortie graphique passe par la surface d'affichage
  CONTEXTE     : Création de fenêtre, mise à jour de l'écran, plein écran

  CRÉATION DE FENÊTRE :
    pygame.display.set_mode((w, h))              Fenêtre standard
    pygame.display.set_mode((w, h), flags)       Avec drapeaux
    pygame.display.set_mode((w, h), flags, depth) Avec profondeur de couleur
    pygame.display.set_mode((0, 0))              Taille du bureau entier
    pygame.display.set_mode((w, h), pygame.FULLSCREEN)     Plein écran
    pygame.display.set_mode((w, h), pygame.RESIZABLE)      Redimensionnable
    pygame.display.set_mode((w, h), pygame.NOFRAME)        Sans bordure
    pygame.display.set_mode((w, h), pygame.HWSURFACE)      Surface matérielle
    pygame.display.set_mode((w, h), pygame.DOUBLEBUF)      Double tampon
    pygame.display.set_mode((w, h), pygame.OPENGL)         Contexte OpenGL
    pygame.display.set_mode((w, h), pygame.SCALED)         Mise à l'échelle auto
    pygame.display.set_mode((w, h), pygame.SHOWN)          Fenêtre visible
    pygame.display.set_mode((w, h), pygame.HIDDEN)         Fenêtre cachée

  MISE À JOUR ÉCRAN :
    pygame.display.flip()                        Met à jour l'écran entier
    pygame.display.update()                      Met à jour l'écran entier (alias)
    pygame.display.update(rect)                  Met à jour une zone rectangulaire
    pygame.display.update([rect1, rect2])        Met à jour plusieurs zones

  INFORMATIONS ÉCRAN :
    pygame.display.get_surface()                 Retourne la surface d'affichage actuelle
    pygame.display.Info()                        Infos sur l'écran courant
    pygame.display.get_wm_info()                 Infos sur le gestionnaire de fenêtres
    pygame.display.get_desktop_sizes()           Liste des tailles de bureau disponibles
    pygame.display.list_modes()                  Liste les résolutions supportées
    pygame.display.list_modes(depth)             Modes pour une profondeur donnée
    pygame.display.list_modes(depth, flags)      Modes pour profondeur + drapeaux
    pygame.display.mode_ok((w, h))               Vérifie si un mode est supporté
    pygame.display.mode_ok((w, h), flags, depth) Vérifie avec drapeaux et profondeur
    pygame.display.get_driver()                  Nom du pilote vidéo utilisé
    pygame.display.get_init()                    True si display est initialisé

  PARAMÈTRES FENÊTRE :
    pygame.display.set_caption("Titre")          Définit le titre de la fenêtre
    pygame.display.set_caption("Titre", "Icon")  Titre + nom icône taskbar
    pygame.display.get_caption()                 Retourne (titre, icontitle)
    pygame.display.set_icon(surface)             Définit l'icône de la fenêtre
    pygame.display.iconify()                     Réduit la fenêtre dans la barre
    pygame.display.toggle_fullscreen()           Bascule plein écran / fenêtré
    pygame.display.set_allow_screensaver(True)   Autorise l'économiseur d'écran
    pygame.display.get_allow_screensaver()       Retourne l'état économiseur

  EXEMPLES :
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.display.set_caption("Mon Jeu")
    info = pygame.display.Info()
    print(info.current_w, info.current_h)        # Résolution bureau
    pygame.display.toggle_fullscreen()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [surf]  Surfaces  —  pygame.Surface                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Objet image en mémoire sur lequel dessiner
  POURQUOI     : Toute image, sprite ou fond est une Surface
  CONTEXTE     : Création d'images, composition, transformations

  CRÉATION :
    pygame.Surface((w, h))                       Surface vide noire
    pygame.Surface((w, h), flags)                Avec drapeaux
    pygame.Surface((w, h), flags, depth)         Avec profondeur de couleur
    pygame.Surface((w, h), pygame.SRCALPHA)      Surface avec canal alpha
    pygame.Surface((w, h), pygame.HWSURFACE)     Surface matérielle
    pygame.Surface((w, h), 0, surface_ref)       Même format qu'une autre surface

  DESSIN SUR SURFACE :
    surf.fill(color)                             Remplit toute la surface
    surf.fill(color, rect)                       Remplit une zone rectangulaire
    surf.fill(color, rect, special_flags)        Avec flags de mélange
    surf.blit(source, dest)                      Copie une surface sur cette surface
    surf.blit(source, dest, area)                Copie une zone source
    surf.blit(source, dest, area, special_flags) Avec flags de mélange
    surf.blits([(surf, dest), ...])              Copie multiple en une passe
    surf.blits([(surf, dest, area), ...])        Multiple avec zones source

  INFORMATIONS :
    surf.get_width()                             Largeur en pixels
    surf.get_height()                            Hauteur en pixels
    surf.get_size()                              Tuple (largeur, hauteur)
    surf.get_rect()                              Retourne un Rect de la surface
    surf.get_rect(center=(x, y))                 Rect avec center positionné
    surf.get_rect(topleft=(x, y))                Rect avec topleft positionné
    surf.get_rect(**kwargs)                      Rect avec attribut quelconque
    surf.get_bitsize()                           Bits par pixel (8, 16, 24, 32)
    surf.get_bytesize()                          Octets par pixel
    surf.get_flags()                             Drapeaux de la surface
    surf.get_pitch()                             Octets par ligne (stride)
    surf.get_masks()                             Masques RGBA
    surf.get_shifts()                            Décalages RGBA
    surf.get_losses()                            Pertes de précision RGBA

  PIXELS & COULEURS :
    surf.get_at((x, y))                          Couleur RGBA du pixel (x, y)
    surf.set_at((x, y), color)                   Définit la couleur d'un pixel
    surf.get_at_mapped((x, y))                   Couleur mappée (entier brut)
    surf.map_rgb(r, g, b)                        Convertit RGB en entier mappé
    surf.map_rgb(r, g, b, a)                     Convertit RGBA en entier mappé
    surf.unmap_rgb(mapped)                       Convertit entier mappé en RGBA
    surf.get_palette()                           Retourne la palette (mode 8-bit)
    surf.get_palette_at(index)                   Couleur à un index de palette
    surf.set_palette(palette)                    Définit la palette
    surf.set_palette_at(index, color)            Définit une couleur de palette

  TRANSPARENCE & ALPHA :
    surf.set_colorkey(color)                     Couleur transparente (chroma key)
    surf.set_colorkey(color, flags)              Avec pygame.RLEACCEL
    surf.set_colorkey(None)                      Supprime la colorkey
    surf.get_colorkey()                          Retourne la colorkey courante
    surf.set_alpha(255)                          Transparence globale (0-255)
    surf.set_alpha(255, flags)                   Avec RLEACCEL
    surf.set_alpha(None)                         Supprime l'alpha global
    surf.get_alpha()                             Retourne la valeur alpha globale
    surf.set_clip(rect)                          Définit la zone de découpe
    surf.set_clip(None)                          Supprime la découpe
    surf.get_clip()                              Retourne la zone de découpe

  ACCÈS PIXELS RAPIDE :
    pygame.PixelArray(surf)                      Accès direct aux pixels
    surf.get_buffer()                            Buffer brut de la surface
    surf.get_view('2')                           Vue 2D des pixels
    surf.lock()                                  Verrouille pour accès direct
    surf.unlock()                                Déverrouille
    surf.get_locked()                            True si verrouillée
    surf.get_locks()                             Nombre de verrous actifs
    surf.mustlock()                              True si verrouillage requis

  CONVERSION :
    surf.convert()                               Convertit au format d'affichage
    surf.convert(depth)                          Convertit avec profondeur spécifique
    surf.convert(surface)                        Convertit au format d'une surface
    surf.convert_alpha()                         Convertit avec alpha (pour SRCALPHA)
    surf.copy()                                  Retourne une copie identique

  EXEMPLES :
    fond = pygame.Surface((800, 600))
    fond.fill((30, 30, 30))
    joueur = pygame.Surface((32, 32), pygame.SRCALPHA)
    joueur.fill((255, 0, 0, 200))
    screen.blit(fond, (0, 0))
    screen.blit(joueur, (100, 100))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [rect]  Rectangles  —  pygame.Rect                                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Rectangle entier pour positions, collisions et zones
  POURQUOI     : Gestion des positions, hitboxes et détection de collisions
  CONTEXTE     : Sprites, collisions, positionnement d'éléments

  CRÉATION :
    pygame.Rect(x, y, w, h)                      Depuis coordonnées et taille
    pygame.Rect((x, y), (w, h))                  Depuis tuples
    pygame.Rect((x, y, w, h))                    Depuis un tuple de 4 valeurs
    surf.get_rect()                              Rect correspondant à une surface
    surf.get_rect(center=(cx, cy))               Rect centré à (cx, cy)

  ATTRIBUTS DE POSITION :
    rect.x, rect.y                               Coin supérieur gauche
    rect.top, rect.bottom                        Bords haut et bas
    rect.left, rect.right                        Bords gauche et droit
    rect.topleft                                 Tuple (left, top)
    rect.topright                                Tuple (right, top)
    rect.bottomleft                              Tuple (left, bottom)
    rect.bottomright                             Tuple (right, bottom)
    rect.midtop                                  Tuple (centerx, top)
    rect.midbottom                               Tuple (centerx, bottom)
    rect.midleft                                 Tuple (left, centery)
    rect.midright                                Tuple (right, centery)
    rect.center                                  Tuple (centerx, centery)
    rect.centerx, rect.centery                   Centre x et y séparément
    rect.width, rect.height                      Dimensions
    rect.w, rect.h                               Alias de width / height
    rect.size                                    Tuple (width, height)

  MÉTHODES :
    rect.copy()                                  Retourne une copie
    rect.move(dx, dy)                            Nouveau rect déplacé
    rect.move_ip(dx, dy)                         Déplace en place (in-place)
    rect.inflate(dw, dh)                         Nouveau rect agrandi
    rect.inflate_ip(dw, dh)                      Agrandit en place
    rect.scale_by(factor)                        Nouveau rect mis à l'échelle
    rect.scale_by(fx, fy)                        Mise à l'échelle non uniforme
    rect.scale_by_ip(factor)                     Mise à l'échelle en place
    rect.update(x, y, w, h)                      Modifie les valeurs en place
    rect.clamp(other_rect)                       Nouveau rect dans les limites
    rect.clamp_ip(other_rect)                    Contraint en place
    rect.clip(other_rect)                        Intersection des deux rects
    rect.clipline(x1, y1, x2, y2)               Coupe une ligne dans le rect
    rect.union(other_rect)                       Rect englobant les deux
    rect.union_ip(other_rect)                    Union en place
    rect.unionall([rect1, rect2, ...])            Rect englobant une liste
    rect.unionall_ip([rect1, rect2, ...])         Union liste en place
    rect.fit(other_rect)                         Redimentionne dans un autre rect
    rect.normalize()                             Garantit w et h positifs
    rect.contains(other_rect)                    True si autre rect entièrement dedans
    rect.collidepoint(x, y)                      True si point dans le rect
    rect.collidepoint((x, y))                    Idem avec tuple
    rect.colliderect(other_rect)                 True si deux rects se chevauchent
    rect.collidelist([rect1, rect2, ...])         Index du premier rect en collision
    rect.collidelistall([rect1, rect2, ...])      Tous les index en collision
    rect.collidedict(dict)                       Première clé en collision
    rect.collidedict(dict, use_values=1)         Collision sur les valeurs du dict
    rect.collidedictall(dict)                    Toutes les clés en collision

  EXEMPLES :
    joueur_rect = pygame.Rect(100, 200, 32, 48)
    joueur_rect.move_ip(5, 0)                    # Déplace de 5 pixels à droite
    if joueur_rect.colliderect(ennemi_rect):
        print("Collision!")
    joueur_rect.clamp_ip(screen.get_rect())      # Garde dans l'écran
    texte_rect = texte_surf.get_rect(center=(400, 300))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Dessin  —  pygame.draw                                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Dessine des formes géométriques sur une surface
  POURQUOI     : Créer des éléments visuels sans images
  CONTEXTE     : HUD, effets, prototypage, formes simples

  FORMES :
    pygame.draw.rect(surf, color, rect)          Rectangle plein
    pygame.draw.rect(surf, color, rect, width)   Rectangle contour (width px)
    pygame.draw.rect(surf, color, rect, 0, r)    Rectangle coins arrondis r px
    pygame.draw.rect(surf, color, rect, w, r, r, r, r)  Coins arrondis individuels
    pygame.draw.polygon(surf, color, points)     Polygone plein
    pygame.draw.polygon(surf, color, points, width)  Polygone contour
    pygame.draw.circle(surf, color, center, radius)   Cercle plein
    pygame.draw.circle(surf, color, center, radius, width)  Cercle contour
    pygame.draw.circle(surf, color, center, r, 0, draw_top_right=True)  Arc de cercle
    pygame.draw.ellipse(surf, color, rect)       Ellipse pleine
    pygame.draw.ellipse(surf, color, rect, width) Ellipse contour
    pygame.draw.arc(surf, color, rect, start_angle, stop_angle)     Arc
    pygame.draw.arc(surf, color, rect, start_angle, stop_angle, width) Arc épais

  LIGNES :
    pygame.draw.line(surf, color, start, end)    Ligne simple (1px)
    pygame.draw.line(surf, color, start, end, width)  Ligne épaisse
    pygame.draw.lines(surf, color, closed, points)     Lignes connectées
    pygame.draw.lines(surf, color, closed, points, width)  Épaisseur
    pygame.draw.aaline(surf, color, start, end)  Ligne antialiasée
    pygame.draw.aaline(surf, color, start, end, blend)   Avec blend
    pygame.draw.aalines(surf, color, closed, points)     Lignes antialiasées
    pygame.draw.aalines(surf, color, closed, points, blend)  Avec blend

  COULEURS :
    color = (255, 0, 0)                          RGB
    color = (255, 0, 0, 128)                     RGBA (semi-transparent)
    color = pygame.Color("red")                  Couleur nommée
    color = pygame.Color("#FF0000")              Hexadécimal
    color = pygame.Color(255, 0, 0)              RGB via Color

  EXEMPLES :
    pygame.draw.rect(screen, (255, 0, 0), (10, 10, 100, 50))
    pygame.draw.rect(screen, (0, 255, 0), rect_obj, 3)      # Contour 3px
    pygame.draw.circle(screen, (0, 0, 255), (400, 300), 50)
    pygame.draw.line(screen, (255, 255, 0), (0, 0), (100, 100), 2)
    pygame.draw.polygon(screen, (200, 100, 50), [(0,0),(100,0),(50,100)])


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Images  —  pygame.image                                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Charge et sauvegarde des fichiers image
  POURQUOI     : Importer des sprites, fonds, textures depuis des fichiers
  CONTEXTE     : Chargement d'assets, export de captures d'écran

  CHARGEMENT :
    pygame.image.load("fichier.png")             Charge une image (Surface)
    pygame.image.load("fichier.jpg")             JPEG
    pygame.image.load("fichier.bmp")             BMP
    pygame.image.load("fichier.gif")             GIF (pas animé)
    pygame.image.load("fichier.tga")             TGA
    pygame.image.load("fichier.pcx")             PCX
    pygame.image.load("fichier.tif")             TIFF
    pygame.image.load("fichier.lbm")             LBM / IFF
    pygame.image.load("fichier.pbm")             PBM / PGM / PPM / PNM
    pygame.image.load("fichier.xpm")             XPM
    pygame.image.load(file_object)               Depuis un objet fichier
    pygame.image.load(file_object, "ext")        Objet fichier avec extension

  OPTIMISATION AU CHARGEMENT :
    pygame.image.load("img.png").convert()       Convertit au format écran (plus rapide)
    pygame.image.load("img.png").convert_alpha() Avec alpha (pour PNG transparents)

  SAUVEGARDE :
    pygame.image.save(surface, "sortie.png")     Sauvegarde en PNG
    pygame.image.save(surface, "sortie.jpg")     Sauvegarde en JPEG
    pygame.image.save(surface, "sortie.bmp")     Sauvegarde en BMP
    pygame.image.save(surface, "sortie.tga")     Sauvegarde en TGA
    pygame.image.save(surface, file_object)      Vers objet fichier
    pygame.image.save_extended(surf, "f.png")    Sauvegarde étendue (même API)

  FORMATS AVANCÉS :
    pygame.image.frombuffer(bytes, size, format) Surface depuis buffer brut
    pygame.image.frombuffer(bytes, (w,h), "RGBA")  Format RGBA
    pygame.image.frombuffer(bytes, (w,h), "RGB")   Format RGB
    pygame.image.tobuffer(surf, format)          Surface vers buffer brut
    pygame.image.tobuffer(surf, "RGBA")          Surface vers bytes RGBA
    pygame.image.fromstring(bytes, size, format) Surface depuis chaîne de bytes
    pygame.image.tostring(surf, format)          Surface vers chaîne bytes
    pygame.image.tostring(surf, "RGBA", False)   False = pas de retournement
    pygame.image.frompil(pil_image)              Depuis image Pillow (PIL)
    pygame.image.topil(surface)                  Surface vers image Pillow
    pygame.image.get_extended()                  True si formats étendus disponibles

  EXEMPLES :
    sprite = pygame.image.load("player.png").convert_alpha()
    fond = pygame.image.load("background.jpg").convert()
    pygame.image.save(screen, "screenshot.png")

    # Chargement avec gestion d'erreur
    try:
        img = pygame.image.load("sprite.png").convert_alpha()
    except pygame.error as e:
        print(f"Impossible de charger l'image: {e}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Polices & Texte  —  pygame.font                                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Rend du texte sous forme de Surface
  POURQUOI     : Afficher scores, dialogues, menus, UI
  CONTEXTE     : Tout affichage de texte dans le jeu

  CHARGEMENT DE POLICES :
    pygame.font.Font(None, size)                 Police par défaut système
    pygame.font.Font("police.ttf", size)         Police TTF depuis fichier
    pygame.font.Font("police.otf", size)         Police OTF depuis fichier
    pygame.font.Font(file_object, size)          Depuis objet fichier
    pygame.font.SysFont("arial", size)           Police système par nom
    pygame.font.SysFont("arial", size, bold=True)  Police grasse
    pygame.font.SysFont("arial", size, italic=True) Police italique
    pygame.font.SysFont("arial", size, True, True)  Gras + italique
    pygame.font.get_default_font()               Nom du fichier de police par défaut
    pygame.font.get_fonts()                      Liste des polices système disponibles
    pygame.font.match_font("arial")              Chemin vers la police correspondante
    pygame.font.match_font("arial", bold=True)   Avec gras
    pygame.font.match_font("arial", italic=True) Avec italique
    pygame.font.get_init()                       True si module initialisé

  RENDU DE TEXTE :
    font.render("Texte", antialias, color)       Surface avec le texte
    font.render("Texte", True, (255,255,255))    Texte blanc antialiasé
    font.render("Texte", False, (255,255,255))   Sans antialiasing
    font.render("Texte", True, color, bgcolor)   Avec couleur de fond
    font.render("Texte", True, color, None)      Fond transparent

  ATTRIBUTS DE POLICE :
    font.bold                                    True / False (modifiable)
    font.italic                                  True / False (modifiable)
    font.underline                               True / False (modifiable)
    font.strikethrough                           True / False (modifiable)
    font.set_bold(True)                          Active le gras
    font.set_italic(True)                        Active l'italique
    font.set_underline(True)                     Active le souligné
    font.set_strikethrough(True)                 Active le barré
    font.get_bold()                              Retourne état gras
    font.get_italic()                            Retourne état italique
    font.get_underline()                         Retourne état souligné
    font.get_strikethrough()                     Retourne état barré

  MÉTRIQUES :
    font.size("Texte")                           Tuple (largeur, hauteur) du texte rendu
    font.get_height()                            Hauteur totale de la police
    font.get_ascent()                            Montée au-dessus de la ligne de base
    font.get_descent()                           Descente sous la ligne de base
    font.get_linesize()                          Hauteur de ligne recommandée
    font.metrics("Texte")                        Métriques par caractère

  MODULE FREETYPE (plus avancé) :
    import pygame.freetype
    pygame.freetype.init()                       Initialise FreeType
    pygame.freetype.Font("police.ttf", size)     Police FreeType
    ft_font.render("Texte", fgcolor, bgcolor, size)  Rendu avec taille dynamique
    ft_font.render_to(surf, pos, "Texte", color) Rendu direct sur surface
    ft_font.get_rect("Texte")                    Rect du texte
    ft_font.get_rect("Texte", size=32)           Rect avec taille spécifiée
    ft_font.pad                                  True = padding autour du texte
    ft_font.ucs4                                 True = Unicode 4 bytes
    ft_font.origin                               True = position = origine police

  EXEMPLES :
    font = pygame.font.Font(None, 36)
    texte_surf = font.render("Score: 100", True, (255, 255, 0))
    texte_rect = texte_surf.get_rect(center=(400, 50))
    screen.blit(texte_surf, texte_rect)

    # Police personnalisée centrée
    font = pygame.font.Font("assets/fonts/mafonte.ttf", 48)
    titre = font.render("GAME OVER", True, (255, 0, 0))
    screen.blit(titre, titre.get_rect(center=screen.get_rect().center))

    # Texte multiligne
    for i, ligne in enumerate(["Ligne 1", "Ligne 2", "Ligne 3"]):
        surf = font.render(ligne, True, (255, 255, 255))
        screen.blit(surf, (50, 100 + i * font.get_linesize()))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [evt]  Événements  —  pygame.event                                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gestion de la file d'événements (clavier, souris, fenêtre...)
  POURQUOI     : Réagir aux actions de l'utilisateur et aux événements système
  CONTEXTE     : Boucle de jeu principale

  LECTURE D'ÉVÉNEMENTS :
    pygame.event.get()                           Liste de tous les événements en attente
    pygame.event.get(type)                       Filtré par type
    pygame.event.get([type1, type2])             Filtré par liste de types
    pygame.event.poll()                          Un seul événement (sans blocage)
    pygame.event.wait()                          Attend un événement (bloquant)
    pygame.event.wait(timeout)                   Attend avec délai max (ms)
    pygame.event.peek()                          True si événement en attente
    pygame.event.peek(type)                      Peek par type
    pygame.event.peek([type1, type2])            Peek par liste

  GESTION DE LA FILE :
    pygame.event.clear()                         Vide la file d'événements
    pygame.event.clear(type)                     Vide pour un type
    pygame.event.clear([type1, type2])           Vide pour plusieurs types
    pygame.event.set_blocked(type)               Bloque un type d'événement
    pygame.event.set_blocked([type1, type2])     Bloque plusieurs types
    pygame.event.set_blocked(None)               Bloque tous les types
    pygame.event.set_allowed(type)               Autorise un type d'événement
    pygame.event.set_allowed([type1, type2])     Autorise plusieurs types
    pygame.event.set_allowed(None)               Autorise tous les types
    pygame.event.get_blocked(type)               True si type est bloqué

  CRÉATION D'ÉVÉNEMENTS :
    pygame.event.post(event)                     Poste un événement dans la file
    pygame.event.Event(type)                     Crée un événement
    pygame.event.Event(type, dict)               Avec attributs
    pygame.event.Event(pygame.USEREVENT, action="tir")  Événement personnalisé
    pygame.event.custom_type()                   Retourne un type utilisateur unique

  TYPES D'ÉVÉNEMENTS COMMUNS :
    pygame.QUIT                                  Fermeture de fenêtre
    pygame.ACTIVEEVENT                           Focus fenêtre changé
    pygame.KEYDOWN                               Touche enfoncée
    pygame.KEYUP                                 Touche relâchée
    pygame.MOUSEMOTION                           Mouvement de la souris
    pygame.MOUSEBUTTONDOWN                       Bouton souris enfoncé
    pygame.MOUSEBUTTONUP                         Bouton souris relâché
    pygame.MOUSEWHEEL                            Molette de souris
    pygame.JOYAXISMOTION                         Axe joystick déplacé
    pygame.JOYBALLMOTION                         Trackball joystick
    pygame.JOYHATMOTION                          Hat joystick
    pygame.JOYBUTTONDOWN                         Bouton joystick enfoncé
    pygame.JOYBUTTONUP                           Bouton joystick relâché
    pygame.JOYDEVICEADDED                        Joystick connecté
    pygame.JOYDEVICEREMOVED                      Joystick déconnecté
    pygame.VIDEORESIZE                           Fenêtre redimensionnée
    pygame.VIDEOEXPOSE                           Portion de fenêtre exposée
    pygame.USEREVENT                             Événement utilisateur (base)
    pygame.TEXTINPUT                             Saisie de texte (Unicode)
    pygame.TEXTEDITING                           Composition IME en cours
    pygame.WINDOWRESIZED                         Fenêtre redimensionnée (SDL2)
    pygame.WINDOWMOVED                           Fenêtre déplacée
    pygame.WINDOWFOCUSGAINED                     Focus fenêtre gagné
    pygame.WINDOWFOCUSLOST                       Focus fenêtre perdu
    pygame.WINDOWMINIMIZED                       Fenêtre minimisée
    pygame.WINDOWMAXIMIZED                       Fenêtre maximisée
    pygame.WINDOWRESTORED                        Fenêtre restaurée
    pygame.WINDOWCLOSE                           Demande fermeture fenêtre

  ATTRIBUTS D'ÉVÉNEMENTS :
    event.type                                   Type de l'événement
    event.key        (KEYDOWN/UP)                Code de la touche
    event.mod        (KEYDOWN/UP)                Modificateurs (SHIFT, CTRL...)
    event.unicode    (KEYDOWN)                   Caractère Unicode
    event.scancode   (KEYDOWN/UP)                Scancode physique
    event.pos        (MOUSE*)                    Position (x, y) de la souris
    event.rel        (MOUSEMOTION)               Déplacement relatif (dx, dy)
    event.button     (MOUSEBUTTONDOWN/UP)        Numéro du bouton (1=gauche, 3=droit)
    event.buttons    (MOUSEMOTION)               Tuple de l'état des boutons
    event.x, event.y (MOUSEWHEEL)               Défilement horizontal / vertical
    event.flipped    (MOUSEWHEEL)                True si axe inversé
    event.joy        (JOY*)                      Index du joystick
    event.axis       (JOYAXISMOTION)             Index de l'axe
    event.value      (JOYAXISMOTION)             Valeur de l'axe (-1.0 à 1.0)
    event.ball       (JOYBALLMOTION)             Index de la trackball
    event.hat        (JOYHATMOTION)              Index du hat
    event.value      (JOYHATMOTION)              Valeur hat (dx, dy)
    event.button     (JOYBUTTONDOWN/UP)          Index du bouton
    event.size       (VIDEORESIZE)               Nouvelle taille (w, h)
    event.w, event.h (WINDOWRESIZED)             Nouvelle largeur / hauteur
    event.text       (TEXTINPUT)                 Texte saisi
    event.text       (TEXTEDITING)               Texte en cours de composition
    event.start      (TEXTEDITING)               Position du curseur IME
    event.length     (TEXTEDITING)               Longueur de la sélection IME

  EXEMPLES :
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_SPACE:
                joueur.tirer()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:               # Clic gauche
                print(f"Clic en {event.pos}")
        elif event.type == pygame.MOUSEWHEEL:
            zoom += event.y * 0.1

    # Événement personnalisé
    MON_EVENEMENT = pygame.event.custom_type()
    pygame.event.post(pygame.event.Event(MON_EVENEMENT, message="bonjour"))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Clavier  —  pygame.key                                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Interroge l'état du clavier et gère les touches
  POURQUOI     : Contrôles continus du joueur, combos de touches
  CONTEXTE     : Déplacement personnage, raccourcis, saisie de texte

  ÉTAT DU CLAVIER :
    pygame.key.get_pressed()                     Tuple d'état de toutes les touches
    touches = pygame.key.get_pressed()
    touches[pygame.K_LEFT]                       True si flèche gauche enfoncée
    pygame.key.get_mods()                        Masque des modificateurs actifs

  MODIFICATEURS :
    pygame.KMOD_NONE                             Aucun modificateur
    pygame.KMOD_LSHIFT                           Shift gauche
    pygame.KMOD_RSHIFT                           Shift droit
    pygame.KMOD_SHIFT                            Shift gauche ou droit
    pygame.KMOD_LCTRL                            Ctrl gauche
    pygame.KMOD_RCTRL                            Ctrl droit
    pygame.KMOD_CTRL                             Ctrl gauche ou droit
    pygame.KMOD_LALT                             Alt gauche
    pygame.KMOD_RALT                             Alt droit
    pygame.KMOD_ALT                              Alt gauche ou droit
    pygame.KMOD_LMETA                            Meta (Win/Cmd) gauche
    pygame.KMOD_RMETA                            Meta droit
    pygame.KMOD_META                             Meta gauche ou droit
    pygame.KMOD_CAPS                             Verrouillage majuscules
    pygame.KMOD_NUM                              Verr Num
    pygame.KMOD_MODE                             Mode (AltGr)
    mods & pygame.KMOD_CTRL                      Tester Ctrl enfoncé

  CONFIGURATION :
    pygame.key.set_repeat(delay, interval)       Répétition des touches (ms)
    pygame.key.set_repeat()                      Désactive la répétition
    pygame.key.get_repeat()                      Retourne (delay, interval)
    pygame.key.set_mods(mod_mask)                Définit les modificateurs actifs
    pygame.key.name(key)                         Nom d'une touche ex: "a", "space"
    pygame.key.key_code("a")                     Code d'une touche depuis son nom
    pygame.key.start_text_input()                Active la saisie de texte (TEXTINPUT)
    pygame.key.stop_text_input()                 Désactive la saisie de texte
    pygame.key.set_text_input_rect(rect)         Zone pour IME (saisie asiatique)
    pygame.key.get_focused()                     True si fenêtre a le focus clavier
    pygame.key.get_just_pressed()                Touches enfoncées ce frame (2.2+)
    pygame.key.get_just_released()               Touches relâchées ce frame (2.2+)

  CODES DE TOUCHES (K_*) :
    pygame.K_BACKSPACE                           Retour arrière
    pygame.K_TAB                                 Tabulation
    pygame.K_RETURN                              Entrée
    pygame.K_ESCAPE                              Échap
    pygame.K_SPACE                               Espace
    pygame.K_UP, K_DOWN, K_LEFT, K_RIGHT         Flèches directionnelles
    pygame.K_a ... pygame.K_z                    Lettres
    pygame.K_0 ... pygame.K_9                    Chiffres rangée du haut
    pygame.K_KP0 ... pygame.K_KP9               Pavé numérique
    pygame.K_F1 ... pygame.K_F15                 Touches de fonction
    pygame.K_LSHIFT, pygame.K_RSHIFT             Shift gauche / droit
    pygame.K_LCTRL, pygame.K_RCTRL               Ctrl gauche / droit
    pygame.K_LALT, pygame.K_RALT                 Alt gauche / droit
    pygame.K_LGUI, pygame.K_RGUI                 Touche Win / Cmd
    pygame.K_CAPSLOCK                            Verr Maj
    pygame.K_NUMLOCK                             Verr Num
    pygame.K_SCROLLOCK                           Arrêt défilement
    pygame.K_DELETE                              Suppr
    pygame.K_INSERT                              Inser
    pygame.K_HOME, pygame.K_END                  Début / Fin
    pygame.K_PAGEUP, pygame.K_PAGEDOWN           Page préc / suiv
    pygame.K_PRINT                               Impr écran
    pygame.K_PAUSE                               Pause
    pygame.K_PLUS, pygame.K_MINUS                + et -
    pygame.K_EQUALS                              =
    pygame.K_UNDERSCORE                          _

  EXEMPLES :
    touches = pygame.key.get_pressed()
    if touches[pygame.K_LEFT]:
        joueur.x -= 5
    if touches[pygame.K_RIGHT]:
        joueur.x += 5

    mods = pygame.key.get_mods()
    if mods & pygame.KMOD_CTRL:
        print("Ctrl tenu")

    pygame.key.set_repeat(300, 50)               # 300ms délai, 50ms intervalle


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Souris  —  pygame.mouse                                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Interroge et contrôle la souris
  POURQUOI     : Contrôle pointage, clic, curseur dans les jeux et menus
  CONTEXTE     : Menus, sélection, FPS (capture de souris)

  POSITION & BOUTONS :
    pygame.mouse.get_pos()                       Tuple (x, y) de la souris
    pygame.mouse.get_rel()                       Déplacement relatif depuis dernier appel
    pygame.mouse.get_pressed()                   Tuple (bouton1, 2, 3) état boutons
    pygame.mouse.get_pressed(num_buttons=5)      5 boutons (souris avancée)
    pygame.mouse.get_just_pressed()              Boutons enfoncés ce frame (2.2+)
    pygame.mouse.get_just_released()             Boutons relâchés ce frame (2.2+)

  CONTRÔLE CURSEUR :
    pygame.mouse.set_pos((x, y))                 Déplace le curseur
    pygame.mouse.set_visible(True)               Affiche le curseur
    pygame.mouse.set_visible(False)              Cache le curseur
    pygame.mouse.get_visible()                   True si curseur visible
    pygame.mouse.get_focused()                   True si souris dans la fenêtre

  CURSEURS PERSONNALISÉS :
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)    Flèche
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_IBEAM)    Curseur texte
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_WAIT)     Attente
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_CROSSHAIR)  Croix
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)     Main
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_SIZEALL)  Déplacement
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_SIZENS)   Redim vertical
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_SIZEWE)   Redim horizontal
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_SIZENWSE) Redim diagonal
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_SIZENESW) Redim diagonal 2
    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_NO)       Interdit
    pygame.mouse.set_cursor(cursor_object)       Curseur personnalisé
    pygame.mouse.get_cursor()                    Retourne le curseur actuel
    pygame.Cursor(size, hotspot, xormasks, andmasks)  Curseur depuis bitmask
    pygame.Cursor(hotspot, surface)              Curseur depuis Surface
    pygame.Cursor(pygame.SYSTEM_CURSOR_ARROW)    Curseur système
    pygame.cursors.arrow                         Curseur flèche prédéfini
    pygame.cursors.diamond                       Curseur diamant prédéfini
    pygame.cursors.broken_x                      Curseur X cassé
    pygame.cursors.tri_left                      Triangle gauche
    pygame.cursors.tri_right                     Triangle droit
    pygame.cursors.thickarrow_strings            Flèche épaisse (chaînes ASCII)
    pygame.cursors.compile(strings)              Compile des chaînes en bitmask

  MODE CAPTURE (FPS) :
    pygame.event.set_grab(True)                  Capture tous les événements
    pygame.event.set_grab(False)                 Libère les événements
    pygame.event.get_grab()                      True si capture active
    pygame.mouse.set_visible(False)              Cache curseur pour FPS
    # Pour FPS: combiner set_visible(False) + get_rel()

  EXEMPLES :
    x, y = pygame.mouse.get_pos()
    boutons = pygame.mouse.get_pressed()
    if boutons[0]:                               # Clic gauche tenu
        dessiner_en(x, y)

    # Mode FPS
    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)
    dx, dy = pygame.mouse.get_rel()
    camera.rotation_y += dx * sensibilite


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Joysticks & Manettes  —  pygame.joystick                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gère les manettes, joysticks et gamepads
  POURQUOI     : Support manette Xbox, PS, joystick pour les jeux
  CONTEXTE     : Jeux avec support manette

  GESTION GLOBALE :
    pygame.joystick.init()                       Initialise le module
    pygame.joystick.quit()                       Désinitialise
    pygame.joystick.get_init()                   True si initialisé
    pygame.joystick.get_count()                  Nombre de joysticks connectés

  INSTANCE JOYSTICK :
    joy = pygame.joystick.Joystick(id)           Crée l'objet joystick (id=0, 1...)
    joy.init()                                   Initialise le joystick
    joy.quit()                                   Désinitialise
    joy.get_init()                               True si initialisé
    joy.get_id()                                 Identifiant numérique
    joy.get_instance_id()                        ID d'instance (unique par session)
    joy.get_guid()                               GUID (identifiant matériel unique)
    joy.get_name()                               Nom du joystick
    joy.get_numaxes()                            Nombre d'axes
    joy.get_numbuttons()                         Nombre de boutons
    joy.get_numhats()                            Nombre de hats (D-pad)
    joy.get_numballs()                           Nombre de trackballs
    joy.get_axis(axis_id)                        Valeur axe (-1.0 à 1.0)
    joy.get_button(button_id)                    Valeur bouton (0 ou 1)
    joy.get_hat(hat_id)                          Valeur hat (dx, dy) entre -1 et 1
    joy.get_ball(ball_id)                        Déplacement trackball (dx, dy)
    joy.rumble(low, high, duration)              Vibration (0.0 à 1.0)
    joy.stop_rumble()                            Arrête la vibration

  AXES COMMUNS (manette standard) :
    Axe 0                                        Stick gauche horizontal
    Axe 1                                        Stick gauche vertical
    Axe 2                                        Stick droit horizontal
    Axe 3                                        Stick droit vertical
    Axe 4                                        Gâchette gauche (LT/L2)
    Axe 5                                        Gâchette droite (RT/R2)

  EXEMPLES :
    pygame.joystick.init()
    if pygame.joystick.get_count() > 0:
        joy = pygame.joystick.Joystick(0)
        joy.init()
        ax_x = joy.get_axis(0)
        ax_y = joy.get_axis(1)
        if joy.get_button(0):                    # Bouton A (Xbox) / Croix (PS)
            joueur.sauter()
        joy.rumble(0.5, 0.5, 200)               # Vibration 200ms


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Audio & Son  —  pygame.mixer                                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lit des sons et de la musique
  POURQUOI     : Effets sonores, musique de fond, ambiance
  CONTEXTE     : Sons d'action, musique de niveau, alertes

  INITIALISATION :
    pygame.mixer.init()                          Init avec paramètres par défaut
    pygame.mixer.init(frequency=44100)           Fréquence Hz (22050, 44100, 48000)
    pygame.mixer.init(size=-16)                  16-bit signé (défaut)
    pygame.mixer.init(channels=2)                Stéréo (1=mono, 2=stéréo)
    pygame.mixer.init(buffer=512)                Taille du buffer (latence vs stabilité)
    pygame.mixer.init(44100, -16, 2, 512)        Init complète
    pygame.mixer.pre_init(44100, -16, 2, 512)    Pré-init avant pygame.init()
    pygame.mixer.quit()                          Désinitialise
    pygame.mixer.get_init()                      Retourne (freq, size, channels) ou None
    pygame.mixer.get_num_channels()              Nombre de canaux disponibles
    pygame.mixer.set_num_channels(n)             Définit le nombre de canaux

  SONS (effets courts) :
    son = pygame.mixer.Sound("fichier.wav")      Charge un son WAV
    son = pygame.mixer.Sound("fichier.ogg")      Charge un son OGG
    son = pygame.mixer.Sound("fichier.mp3")      Charge un son MP3
    son = pygame.mixer.Sound(array)              Depuis tableau numpy
    son = pygame.mixer.Sound(buffer=bytes_data)  Depuis buffer
    son.play()                                   Joue le son
    son.play(loops=0)                            Nombre de répétitions (-1=infini)
    son.play(loops=0, maxtime=0)                 Durée max en ms
    son.play(loops=0, maxtime=0, fade_ms=0)      Fondu entrant
    son.stop()                                   Arrête le son
    son.fadeout(time_ms)                         Fondu sortant en ms
    son.set_volume(0.5)                          Volume (0.0 à 1.0)
    son.get_volume()                             Retourne le volume
    son.get_length()                             Durée en secondes
    son.get_num_channels()                       Canaux jouant ce son
    son.get_raw()                                Buffer brut du son

  CANAUX :
    canal = pygame.mixer.Channel(id)             Accès à un canal spécifique
    canal.play(son)                              Joue un son sur ce canal
    canal.play(son, loops=0, maxtime=0)          Avec options
    canal.stop()                                 Arrête le canal
    canal.pause()                                Met en pause
    canal.unpause()                              Reprend
    canal.fadeout(time_ms)                       Fondu sortant
    canal.set_volume(0.5)                        Volume gauche et droit identique
    canal.set_volume(left, right)                Volume stéréo
    canal.get_volume()                           Retourne le volume
    canal.get_busy()                             True si son en cours
    canal.get_sound()                            Son actuellement joué
    canal.queue(son)                             Met en file d'attente
    canal.get_queue()                            Son en file d'attente
    canal.set_endevent(type)                     Événement à la fin du son
    canal.get_endevent()                         Retourne le type d'événement
    pygame.mixer.find_channel()                  Trouve un canal libre
    pygame.mixer.find_channel(force=True)        Force (prend le plus ancien)
    pygame.mixer.get_busy()                      True si un son est en cours

  CONTRÔLE GLOBAL :
    pygame.mixer.pause()                         Pause tous les canaux
    pygame.mixer.unpause()                       Reprend tous les canaux
    pygame.mixer.stop()                          Arrête tous les canaux
    pygame.mixer.fadeout(time_ms)                Fondu sortant global
    pygame.mixer.set_reserved(n)                 Réserve n canaux
    pygame.mixer.set_num_channels(n)             Nombre total de canaux

  MUSIQUE DE FOND :
    pygame.mixer.music.load("musique.mp3")       Charge un fichier musical
    pygame.mixer.music.load("musique.ogg")       OGG (recommandé pour la musique)
    pygame.mixer.music.load("musique.wav")       WAV
    pygame.mixer.music.load("musique.xm")        XM (module tracker)
    pygame.mixer.music.load("musique.mid")       MIDI (si supporté)
    pygame.mixer.music.play()                    Joue une fois
    pygame.mixer.music.play(-1)                  Joue en boucle infinie
    pygame.mixer.music.play(loops, start=0.0)    Depuis start secondes
    pygame.mixer.music.play(loops, start, fade_ms)  Avec fondu entrant
    pygame.mixer.music.rewind()                  Remet au début
    pygame.mixer.music.stop()                    Arrête la musique
    pygame.mixer.music.pause()                   Met en pause
    pygame.mixer.music.unpause()                 Reprend
    pygame.mixer.music.fadeout(time_ms)          Fondu sortant
    pygame.mixer.music.set_volume(0.5)           Volume (0.0 à 1.0)
    pygame.mixer.music.get_volume()              Retourne le volume
    pygame.mixer.music.get_busy()                True si musique en cours
    pygame.mixer.music.get_pos()                 Position en ms
    pygame.mixer.music.set_pos(pos)              Déplace à une position (sec)
    pygame.mixer.music.get_endevent()            Événement de fin
    pygame.mixer.music.set_endevent(type)        Définit l'événement de fin
    pygame.mixer.music.queue("suite.ogg")        Met en file une prochaine piste
    pygame.mixer.music.unload()                  Libère le fichier musical

  EXEMPLES :
    son_tir = pygame.mixer.Sound("tir.wav")
    son_tir.set_volume(0.7)
    son_tir.play()

    pygame.mixer.music.load("niveau1.ogg")
    pygame.mixer.music.set_volume(0.5)
    pygame.mixer.music.play(-1)                  # Boucle infinie

    # Son sur un canal dédié (pour contrôle fin)
    canal_sfx = pygame.mixer.Channel(0)
    canal_sfx.set_volume(0.8, 0.8)
    canal_sfx.play(son_explosion)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Temps & Horloge  —  pygame.time                                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôle le temps, le FPS et les timers
  POURQUOI     : Limiter la vitesse, animer, déclencher des événements périodiques
  CONTEXTE     : Boucle de jeu, animations, cooldowns

  TEMPS :
    pygame.time.get_ticks()                      Millisecondes depuis pygame.init()
    pygame.time.wait(ms)                         Attend ms millisecondes (bloquant)
    pygame.time.delay(ms)                        Attend ms ms (plus précis, consomme CPU)

  HORLOGE :
    clock = pygame.time.Clock()                  Crée une horloge
    clock.tick()                                 Enregistre le temps et retourne delta ms
    clock.tick(fps)                              Limite à fps images par seconde
    clock.tick_busy_loop(fps)                    Limite FPS (plus précis, consomme CPU)
    clock.get_fps()                              FPS lissés actuels
    clock.get_rawtime()                          Temps brut du dernier tick (ms)
    clock.get_time()                             Temps du dernier tick (ms)

  TIMERS D'ÉVÉNEMENTS :
    pygame.time.set_timer(type, ms)              Poste l'événement toutes les ms ms
    pygame.time.set_timer(type, ms, loops)       Avec nombre de répétitions
    pygame.time.set_timer(type, 0)               Annule le timer
    pygame.time.set_timer(event, ms)             Avec objet Event

  EXEMPLES :
    clock = pygame.time.Clock()
    delta_time = 0

    while running:
        delta_time = clock.tick(60) / 1000.0     # Delta en secondes
        joueur.x += vitesse * delta_time         # Mouvement indépendant du FPS

    # Timer pour événements périodiques
    SPAWN_ENNEMI = pygame.event.custom_type()
    pygame.time.set_timer(SPAWN_ENNEMI, 3000)    # Spawn toutes les 3 secondes

    # Mesurer le temps
    debut = pygame.time.get_ticks()
    # ... opération ...
    duree = pygame.time.get_ticks() - debut
    print(f"Durée: {duree} ms")

    # Cooldown
    dernier_tir = 0
    COOLDOWN_TIR = 500  # 500ms entre chaque tir
    maintenant = pygame.time.get_ticks()
    if maintenant - dernier_tir >= COOLDOWN_TIR:
        tirer()
        dernier_tir = maintenant


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Transformations  —  pygame.transform                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Transforme les surfaces (redimensionner, rotation, miroir...)
  POURQUOI     : Animer des sprites, effets visuels, adapter les assets
  CONTEXTE     : Sprites animés, effets, interface adaptative

  REDIMENSIONNEMENT :
    pygame.transform.scale(surf, (w, h))         Redimensionne (nouvelle surface)
    pygame.transform.scale(surf, (w, h), dest)   Redimensionne vers dest surface
    pygame.transform.scale_by(surf, factor)      Mise à l'échelle par facteur
    pygame.transform.scale_by(surf, (fx, fy))    Mise à l'échelle non uniforme
    pygame.transform.smoothscale(surf, (w, h))   Redim. lissé (meilleure qualité)
    pygame.transform.smoothscale(surf, (w, h), dest)  Vers dest surface
    pygame.transform.smoothscale_by(surf, factor)  Facteur avec lissage
    pygame.transform.smoothscale_by(surf, (fx, fy))  Non uniforme avec lissage

  ROTATION :
    pygame.transform.rotate(surf, angle)         Rotation antihoraire en degrés
    pygame.transform.rotozoom(surf, angle, scale) Rotation + zoom simultanés
    pygame.transform.rotate(surf, 90)            Rotation 90°
    pygame.transform.rotate(surf, -45)           Rotation 45° horaire

  MIROIR & RETOURNEMENT :
    pygame.transform.flip(surf, flipx, flipy)    Miroir horizontal et/ou vertical
    pygame.transform.flip(surf, True, False)     Miroir horizontal seulement
    pygame.transform.flip(surf, False, True)     Miroir vertical seulement
    pygame.transform.flip(surf, True, True)      Les deux

  EFFETS :
    pygame.transform.chop(surf, rect)            Supprime une zone de la surface
    pygame.transform.grayscale(surf)             Convertit en niveaux de gris
    pygame.transform.grayscale(surf, dest)       Vers surface destination
    pygame.transform.threshold(dest, surf, color, threshold, diff_color, change_return)
    pygame.transform.hsl(surf, hue, saturation, lightness)  Ajustement HSL (2.4+)
    pygame.transform.laplacian(surf)             Filtre Laplacien (détection bords)
    pygame.transform.average_surfaces(surfs)     Moyenne de plusieurs surfaces
    pygame.transform.average_color(surf)         Couleur moyenne de la surface
    pygame.transform.average_color(surf, rect)   Couleur moyenne d'une zone
    pygame.transform.box_blur(surf, radius)      Flou par boîte
    pygame.transform.gaussian_blur(surf, radius) Flou gaussien (2.4+)

  EXEMPLES :
    # Rotation de sprite
    sprite_tourne = pygame.transform.rotate(sprite_original, angle)
    rect_tourne = sprite_tourne.get_rect(center=rect_original.center)

    # Redimensionnement proportionnel
    ratio = 2.0
    grand = pygame.transform.scale_by(sprite, ratio)

    # Miroir pour direction gauche/droite
    if direction == "gauche":
        sprite_affiche = pygame.transform.flip(sprite_droite, True, False)
    else:
        sprite_affiche = sprite_droite

    # Optimisation : cacher la rotation originale
    sprite_original = pygame.image.load("sprite.png").convert_alpha()
    angle = 0
    while running:
        angle += 1
        sprite_tourne = pygame.transform.rotate(sprite_original, angle)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Sprites  —  pygame.sprite                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Système de sprites et groupes pour la gestion d'entités
  POURQUOI     : Organiser et gérer des centaines d'entités efficacement
  CONTEXTE     : Ennemis, projectiles, objets interactifs, UI

  SPRITE DE BASE :
    class MonSprite(pygame.sprite.Sprite):       Héritage de base
        def __init__(self):
            super().__init__()
            self.image = pygame.Surface((32, 32))  Attribut obligatoire
            self.rect = self.image.get_rect()     Attribut obligatoire
        def update(self):                         Méthode appelée par les groupes
            pass

  MÉTHODES SPRITE :
    sprite.kill()                                Retire de tous les groupes
    sprite.alive()                               True si dans au moins un groupe
    sprite.groups()                              Liste des groupes contenant le sprite
    sprite.add(groupe)                           Ajoute à un groupe
    sprite.remove(groupe)                        Retire d'un groupe
    sprite.image                                 Surface du sprite
    sprite.rect                                  Rectangle de position / hitbox
    sprite.mask                                  Masque de pixels (pour collisions pixel)

  GROUPES :
    groupe = pygame.sprite.Group()               Groupe standard
    groupe = pygame.sprite.GroupSingle()         Un seul sprite
    groupe = pygame.sprite.RenderPlain()         Alias de Group
    groupe = pygame.sprite.RenderClear()         Comme Group, efface l'ancienne pos
    groupe = pygame.sprite.RenderUpdates()       Retourne les rects modifiés
    groupe = pygame.sprite.LayeredUpdates()      Rendu par couches
    groupe = pygame.sprite.LayeredDirty()        Rendu sale (optimisé)
    groupe = pygame.sprite.OrderedUpdates()      Mise à jour dans l'ordre d'ajout

  MÉTHODES GROUPE :
    groupe.add(sprite)                           Ajoute un sprite
    groupe.add(sprite1, sprite2)                 Ajoute plusieurs sprites
    groupe.add([sprite1, sprite2])               Ajoute depuis liste
    groupe.remove(sprite)                        Retire un sprite
    groupe.has(sprite)                           True si sprite dans le groupe
    groupe.update()                              Appelle update() sur tous les sprites
    groupe.update(*args, **kwargs)               Avec arguments
    groupe.draw(surface)                         Dessine tous les sprites
    groupe.clear(surface, fond)                  Efface les sprites avec le fond
    groupe.empty()                               Retire tous les sprites
    groupe.copy()                                Copie du groupe
    groupe.sprites()                             Liste des sprites
    len(groupe)                                  Nombre de sprites
    for sprite in groupe                         Itération sur les sprites

  LAYERED UPDATES :
    groupe = pygame.sprite.LayeredUpdates()
    groupe.add(sprite, layer=0)                  Ajoute avec couche spécifique
    groupe.get_layer_of_sprite(sprite)           Couche d'un sprite
    groupe.change_layer(sprite, layer)           Change la couche d'un sprite
    groupe.get_sprites_at(pos)                   Sprites à une position
    groupe.get_sprites_from_layer(layer)         Sprites d'une couche
    groupe.move_to_front(sprite)                 Met en avant-plan
    groupe.move_to_back(sprite)                  Met en arrière-plan
    groupe.get_top_layer()                       Couche la plus haute
    groupe.get_bottom_layer()                    Couche la plus basse
    groupe.layers()                              Liste des couches

  DÉTECTION DE COLLISIONS :
    pygame.sprite.spritecollide(sprite, groupe, dokill)              Sprites en collision
    pygame.sprite.spritecollide(sprite, groupe, True)                Tue les touchés
    pygame.sprite.spritecollide(sprite, groupe, False, collided)     Avec fonction custom
    pygame.sprite.spritecollideany(sprite, groupe)                   Premier en collision
    pygame.sprite.groupcollide(groupe1, groupe2, dokill1, dokill2)   Deux groupes
    pygame.sprite.groupcollide(g1, g2, True, True)                   Les deux meurent
    pygame.sprite.groupcollide(g1, g2, False, False, collided)       Avec fonction
    pygame.sprite.collide_rect(sprite1, sprite2)                     Collision rect
    pygame.sprite.collide_rect_ratio(ratio)(sprite1, sprite2)        Avec ratio
    pygame.sprite.collide_circle(sprite1, sprite2)                   Collision cercle
    pygame.sprite.collide_circle_ratio(ratio)(sprite1, sprite2)      Avec ratio
    pygame.sprite.collide_mask(sprite1, sprite2)                     Collision pixel

  MASQUES :
    pygame.mask.from_surface(surf)               Crée un masque depuis surface
    pygame.mask.from_threshold(surf, color, threshold)  Depuis seuil de couleur
    masque.get_size()                            Taille (w, h)
    masque.get_at((x, y))                        1 si opaque, 0 si transparent
    masque.set_at((x, y), 1)                     Définit un pixel
    masque.overlap(autre, offset)                Point de chevauchement
    masque.overlap_area(autre, offset)           Surface de chevauchement
    masque.overlap_mask(autre, offset)           Masque du chevauchement
    masque.fill()                                Remplit tout le masque
    masque.clear()                               Efface tout le masque
    masque.invert()                              Inverse le masque
    masque.scale((w, h))                         Redimensionne le masque
    masque.draw(autre, offset)                   Dessine un masque sur un autre
    masque.erase(autre, offset)                  Efface avec un masque
    masque.count()                               Nombre de pixels actifs
    masque.centroid()                            Centroïde des pixels actifs
    masque.angle()                               Angle du masque
    masque.outline(every=1)                      Contour du masque
    masque.convolve(autre, output, offset)       Convolution
    masque.connected_component()                 Composante connexe
    masque.connected_components()               Toutes les composantes connexes
    masque.get_bounding_rects()                  Rects englobants des composantes
    masque.to_surface()                          Surface depuis masque

  EXEMPLES :
    class Ennemi(pygame.sprite.Sprite):
        def __init__(self, x, y):
            super().__init__()
            self.image = pygame.image.load("ennemi.png").convert_alpha()
            self.rect = self.image.get_rect(topleft=(x, y))
            self.vitesse = 2

        def update(self):
            self.rect.x -= self.vitesse
            if self.rect.right < 0:
                self.kill()

    ennemis = pygame.sprite.Group()
    ennemis.add(Ennemi(800, 300))
    ennemis.update()
    ennemis.draw(screen)

    # Collision joueur-ennemis avec kill
    touches = pygame.sprite.spritecollide(joueur, ennemis, True)
    if touches:
        joueur.vie -= len(touches)

    # Collision pixel-parfaite
    joueur.mask = pygame.mask.from_surface(joueur.image)
    for ennemi in ennemis:
        ennemi.mask = pygame.mask.from_surface(ennemi.image)
    touches_px = pygame.sprite.spritecollide(joueur, ennemis, False,
                                              pygame.sprite.collide_mask)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Couleurs  —  pygame.Color                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Objet couleur RGBA avec opérations et conversions
  POURQUOI     : Manipuler, mélanger et convertir des couleurs facilement
  CONTEXTE     : Theming, effets, interpolation de couleur

  CRÉATION :
    pygame.Color(r, g, b)                        RGB (alpha=255 par défaut)
    pygame.Color(r, g, b, a)                     RGBA
    pygame.Color(255, 0, 0)                      Rouge
    pygame.Color("red")                          Couleur nommée
    pygame.Color("blue")                         Bleue
    pygame.Color("#FF0000")                      Hexadécimal
    pygame.Color("#FF000080")                    Hex avec alpha
    pygame.Color(0xFF0000FF)                     Entier 32-bit RGBA

  ATTRIBUTS :
    color.r                                      Rouge (0-255)
    color.g                                      Vert (0-255)
    color.b                                      Bleu (0-255)
    color.a                                      Alpha (0-255)
    color.cmy                                    Tuple CMY (0.0-1.0)
    color.hsva                                   Tuple HSVA (H:0-360, S/V/A:0-100)
    color.hsla                                   Tuple HSLA (H:0-360, S/L:0-100, A:0-100)
    color.i1i2i3                                 Tuple I1I2I3

  MÉTHODES :
    color.normalize()                            Retourne (r, g, b, a) en 0.0-1.0
    color.correct_gamma(gamma)                   Correction gamma
    color.set_length(n)                          Longueur de l'objet (1-4)
    color.lerp(autre, t)                         Interpolation linéaire (t: 0.0-1.0)
    color.premul_alpha()                         Couleur avec alpha pré-multiplié
    color.update(r, g, b)                        Met à jour les valeurs
    color.update(r, g, b, a)                     Met à jour RGBA

  OPÉRATIONS :
    color1 + color2                              Addition de couleurs
    color1 - color2                              Soustraction
    color1 * color2                              Multiplication
    color1 == color2                             Comparaison
    tuple(color)                                 Convertit en tuple

  COULEURS NOMMÉES COURANTES :
    "black", "white", "red", "green", "blue"
    "yellow", "cyan", "magenta", "orange"
    "purple", "pink", "brown", "gray", "grey"
    "darkred", "darkgreen", "darkblue"
    "lightblue", "lightgreen", "lightyellow"
    "gold", "silver", "navy", "teal", "coral"
    "salmon", "khaki", "ivory", "lavender"

  EXEMPLES :
    rouge = pygame.Color(255, 0, 0)
    vert = pygame.Color("green")
    couleur_fade = rouge.lerp(vert, 0.5)         # Couleur à mi-chemin

    # Clignotement
    t = (pygame.time.get_ticks() % 1000) / 1000.0
    blanc = pygame.Color(255, 255, 255)
    noir = pygame.Color(0, 0, 0)
    couleur = blanc.lerp(noir, t)

    # HSL pour teinte cyclique
    c = pygame.Color(255, 0, 0)
    h, s, l, a = c.hsla
    c.hsla = ((h + 1) % 360, s, l, a)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  PixelArray  —  pygame.PixelArray                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accès direct et modification pixel par pixel
  POURQUOI     : Effets de post-traitement, génération procédurale, filtres
  CONTEXTE     : Shaders CPU, effets de couleur, génération de terrain

  UTILISATION :
    px = pygame.PixelArray(surface)              Crée un tableau de pixels
    px[x, y]                                     Lit la couleur mappée à (x, y)
    px[x, y] = color                             Définit la couleur à (x, y)
    px[10:50, 20:60] = (255, 0, 0)               Remplit une zone en rouge
    px[:, :] = (0, 0, 0)                         Noircit tout
    px[::2, :] = (255, 0, 0)                     Une colonne sur deux en rouge
    del px                                       Libère le verrouillage (obligatoire)

  MÉTHODES :
    px.make_surface()                            Nouvelle surface depuis le tableau
    px.replace(old_color, new_color)             Remplace une couleur
    px.replace(old_color, new_color, distance)   Avec tolérance de distance
    px.extract(color)                            Tableau booléen de la couleur
    px.extract(color, distance)                  Avec tolérance
    px.compare(autre_px, distance)               Compare deux tableaux
    px.transpose()                               Transposé (échange x et y)
    px.close()                                   Ferme le PixelArray (libère verrou)

  EXEMPLES :
    surf = pygame.Surface((100, 100))
    px = pygame.PixelArray(surf)
    for x in range(100):
        for y in range(100):
            px[x, y] = (x * 2, y * 2, 128)
    del px                                       # Toujours libérer !

    # Effet de colorisation
    px = pygame.PixelArray(screen)
    px.replace((255, 0, 0), (0, 255, 0))         # Rouge → Vert
    del px


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Réseau  —  pygame.socket (via Python socket)                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Pygame n'a pas de module réseau natif ; utiliser Python socket
  POURQUOI     : Jeux multijoueurs en réseau
  CONTEXTE     : Jeux LAN, scores en ligne, salons de jeu

  PATRON TCP :
    import socket
    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serveur.bind(("0.0.0.0", 5000))
    serveur.listen(4)
    conn, addr = serveur.accept()
    conn.send(b"data")
    data = conn.recv(1024)
    conn.close()

  PATRON UDP :
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", 5000))
    sock.sendto(b"data", ("ip", 5000))
    data, addr = sock.recvfrom(1024)

  ALTERNATIVES :
    # pygame-net (pas officiel)
    # Twisted
    # asyncio + pygame
    # enet (bibliothèque)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Caméra  —  pygame.camera                                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accès à la webcam / caméra physique
  POURQUOI     : Jeux basés sur la vidéo, réalité augmentée
  CONTEXTE     : Projets expérimentaux, AR, capture vidéo

  UTILISATION :
    pygame.camera.init()                         Initialise le module
    pygame.camera.quit()                         Désinitialise
    pygame.camera.list_cameras()                 Liste les caméras disponibles
    cam = pygame.camera.Camera("/dev/video0")    Ouvre une caméra (Linux)
    cam = pygame.camera.Camera("/dev/video0", (640, 480))  Avec résolution
    cam = pygame.camera.Camera("/dev/video0", (640, 480), "RGB")  Colorspace
    cam.start()                                  Démarre la capture
    cam.stop()                                   Arrête la capture
    cam.get_image()                              Surface avec le dernier frame
    cam.get_image(surface)                       Vers une surface existante
    cam.query_image()                            True si nouvelle image disponible
    cam.get_size()                               Taille de capture (w, h)
    cam.set_controls(hflip=False, vflip=False)   Contrôles caméra
    cam.get_controls()                           Retourne les contrôles


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  MIDI  —  pygame.midi                                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Interface MIDI pour instruments et contrôleurs
  POURQUOI     : Composition musicale, contrôleurs MIDI dans un jeu
  CONTEXTE     : Jeux musicaux, instruments virtuels

  UTILISATION :
    pygame.midi.init()                           Initialise MIDI
    pygame.midi.quit()                           Désinitialise
    pygame.midi.get_init()                       True si initialisé
    pygame.midi.get_count()                      Nombre d'appareils MIDI
    pygame.midi.get_device_info(id)              Infos sur un appareil
    pygame.midi.get_default_input_id()           ID entrée par défaut
    pygame.midi.get_default_output_id()          ID sortie par défaut
    pygame.midi.MidiInput(device_id)             Entrée MIDI
    pygame.midi.MidiOutput(device_id)            Sortie MIDI
    out = pygame.midi.MidiOutput(0)
    out.note_on(60, 127)                         Note on (note, velocity)
    out.note_off(60, 0)                          Note off
    out.set_instrument(0)                        Instrument (0-127)
    out.close()                                  Ferme la sortie
    inp = pygame.midi.MidiInput(0)
    inp.read(10)                                 Lit jusqu'à 10 événements
    inp.poll()                                   True si données disponibles
    inp.close()                                  Ferme l'entrée
    pygame.midi.midis2events(midi_events, dev)   Convertit en pygame Events
    pygame.midi.time()                           Temps MIDI courant


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Miscellaneous  —  pygame.math, pygame.gfxdraw                               │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── pygame.math ──────────────────────────────────────────────────────────────────

  DESCRIPTION  : Vecteurs 2D et 3D pour les mathématiques de jeu
  POURQUOI     : Calculs de direction, physique, rotations
  CONTEXTE     : Mouvements, IA, physique basique

  VECTOR2 :
    v = pygame.math.Vector2(x, y)                Vecteur 2D
    v = pygame.math.Vector2((x, y))              Depuis tuple
    v = pygame.math.Vector2(angle_deg)           Depuis angle
    v.x, v.y                                     Composantes
    v + w                                        Addition
    v - w                                        Soustraction
    v * scalaire                                 Multiplication scalaire
    v / scalaire                                 Division scalaire
    v.length()                                   Longueur (magnitude)
    v.length_squared()                           Longueur au carré (plus rapide)
    v.normalize()                                Vecteur normalisé (longueur 1)
    v.normalize_ip()                             Normalise en place
    v.dot(w)                                     Produit scalaire
    v.cross(w)                                   Produit croisé (scalaire en 2D)
    v.distance_to(w)                             Distance entre deux vecteurs
    v.distance_squared_to(w)                     Distance au carré
    v.angle_to(w)                                Angle entre deux vecteurs (degrés)
    v.rotate(angle_deg)                          Rotation du vecteur
    v.rotate_ip(angle_deg)                       Rotation en place
    v.rotate_rad(angle_rad)                      Rotation en radians
    v.rotate_rad_ip(angle_rad)                   Rotation radians en place
    v.lerp(w, t)                                 Interpolation linéaire
    v.slerp(w, t)                                Interpolation sphérique
    v.reflect(normal)                            Réflexion sur une normale
    v.reflect_ip(normal)                         Réflexion en place
    v.move_towards(cible, max_dist)              Déplace vers cible
    v.move_towards_ip(cible, max_dist)           Déplace en place
    v.clamp_magnitude(max)                       Limite la magnitude
    v.clamp_magnitude(min, max)                  Limite entre min et max
    v.clamp_magnitude_ip(max)                    En place
    v.scale_to_length(longueur)                  Met à une longueur précise
    v.project(w)                                 Projection sur un vecteur
    v.as_polar()                                 (rayon, angle) polaire
    v.from_polar((r, angle))                     Depuis coordonnées polaires
    v.elementwise()                              Opérations élément par élément
    v.epsilon                                    Précision pour comparaison
    pygame.math.Vector2.zero()                   Vecteur nul (2.4+)
    pygame.math.Vector2.up()                     (0, -1)
    pygame.math.Vector2.down()                   (0, 1)
    pygame.math.Vector2.left()                   (-1, 0)
    pygame.math.Vector2.right()                  (1, 0)

  VECTOR3 :
    v = pygame.math.Vector3(x, y, z)             Vecteur 3D
    v.cross(w)                                   Produit croisé 3D (vecteur)
    v.rotate(angle, axe)                         Rotation autour d'un axe
    v.rotate_rad(angle, axe)                     Rotation en radians
    v.rotate_x(angle_deg)                        Rotation autour de X
    v.rotate_y(angle_deg)                        Rotation autour de Y
    v.rotate_z(angle_deg)                        Rotation autour de Z
    v.xyz, v.xz, v.yx ...                        Swizzle (sous-vecteurs)
    # (Mêmes méthodes que Vector2 + spécifiques 3D)

  MATH GÉNÉRALE :
    pygame.math.clamp(valeur, min, max)          Contraint entre min et max
    pygame.math.lerp(a, b, t)                    Interpolation scalaire
    pygame.math.invlerp(a, b, valeur)            Inverse de lerp
    pygame.math.remap(omin, omax, nmin, nmax, v) Remappe une valeur
    pygame.math.smoothstep(min, max, x)          Interpolation douce (Hermite)
    pygame.math.enable_swizzling()               Active le swizzle pour vecteurs
    pygame.math.disable_swizzling()              Désactive le swizzle

  ── pygame.gfxdraw ───────────────────────────────────────────────────────────────

  DESCRIPTION  : Formes antialiasées et effets supplémentaires
  POURQUOI     : Visuels plus propres que pygame.draw standard
  CONTEXTE     : UI soignée, graphismes de qualité

    import pygame.gfxdraw
    pygame.gfxdraw.pixel(surf, x, y, color)      Pixel individuel
    pygame.gfxdraw.hline(surf, x1, x2, y, color) Ligne horizontale
    pygame.gfxdraw.vline(surf, x, y1, y2, color) Ligne verticale
    pygame.gfxdraw.line(surf, x1, y1, x2, y2, color)  Ligne
    pygame.gfxdraw.rectangle(surf, rect, color)  Rectangle (contour)
    pygame.gfxdraw.box(surf, rect, color)        Rectangle plein
    pygame.gfxdraw.circle(surf, x, y, r, color)  Cercle (contour)
    pygame.gfxdraw.aacircle(surf, x, y, r, color)  Cercle antialiasé
    pygame.gfxdraw.filled_circle(surf, x, y, r, color)  Cercle plein
    pygame.gfxdraw.ellipse(surf, x, y, rx, ry, color)  Ellipse
    pygame.gfxdraw.aaellipse(surf, x, y, rx, ry, color)  Ellipse AA
    pygame.gfxdraw.filled_ellipse(surf, x, y, rx, ry, color)  Pleine
    pygame.gfxdraw.arc(surf, x, y, r, start, end, color)  Arc
    pygame.gfxdraw.pie(surf, x, y, r, start, end, color)  Secteur
    pygame.gfxdraw.trigon(surf, x1,y1,x2,y2,x3,y3, color)  Triangle
    pygame.gfxdraw.aatrigon(surf, x1,y1,x2,y2,x3,y3, color)  Triangle AA
    pygame.gfxdraw.filled_trigon(surf, x1,y1,x2,y2,x3,y3, color)  Plein
    pygame.gfxdraw.polygon(surf, points, color)  Polygone
    pygame.gfxdraw.aapolygon(surf, points, color)  Polygone antialiasé
    pygame.gfxdraw.filled_polygon(surf, points, color)  Plein
    pygame.gfxdraw.textured_polygon(surf, points, texture, tx, ty)  Texturé
    pygame.gfxdraw.bezier(surf, points, steps, color)  Courbe de Bézier


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Scaler & Screensaver  —  pygame.scrap, pygame.cursors                       │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── pygame.scrap (presse-papiers) ────────────────────────────────────────────────
    pygame.scrap.init()                          Initialise le presse-papiers
    pygame.scrap.get_init()                      True si initialisé
    pygame.scrap.get(type)                       Récupère depuis le presse-papiers
    pygame.scrap.get(pygame.SCRAP_TEXT)          Récupère du texte
    pygame.scrap.get(pygame.SCRAP_BMP)           Récupère une image BMP
    pygame.scrap.get_types()                     Types disponibles
    pygame.scrap.put(type, data)                 Copie dans le presse-papiers
    pygame.scrap.put(pygame.SCRAP_TEXT, b"texte") Copie du texte
    pygame.scrap.contains(type)                  True si type disponible
    pygame.scrap.lost()                          True si ownership perdu


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pg]  Patterns & Architecture                                                     │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── BOUCLE DE JEU STANDARD ───────────────────────────────────────────────────────
    import pygame
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption("Mon Jeu")
    clock = pygame.time.Clock()
    FPS = 60

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0            # Delta time en secondes

        # 1. Événements
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # 2. Mise à jour
        # joueur.update(dt)
        # ennemis.update(dt)

        # 3. Dessin
        screen.fill((0, 0, 0))
        # ennemis.draw(screen)
        # joueur.draw(screen)
        pygame.display.flip()

    pygame.quit()

  ── GESTIONNAIRE D'ÉTATS (State Machine) ─────────────────────────────────────────
    class GestionnaireEtats:
        def __init__(self):
            self.etats = {}
            self.etat_actuel = None

        def ajouter(self, nom, etat):
            self.etats[nom] = etat

        def changer(self, nom):
            if self.etat_actuel:
                self.etat_actuel.quitter()
            self.etat_actuel = self.etats[nom]
            self.etat_actuel.entrer()

        def update(self, dt):
            self.etat_actuel.update(dt)

        def draw(self, screen):
            self.etat_actuel.draw(screen)

  ── CHARGEMENT D'ASSETS ───────────────────────────────────────────────────────────
    class Assets:
        images = {}
        sons = {}
        polices = {}

        @classmethod
        def charger(cls):
            cls.images["joueur"] = pygame.image.load("joueur.png").convert_alpha()
            cls.images["fond"]   = pygame.image.load("fond.jpg").convert()
            cls.sons["tir"]      = pygame.mixer.Sound("tir.wav")
            cls.polices["ui"]    = pygame.font.Font("police.ttf", 24)

  ── CAMÉRA 2D ────────────────────────────────────────────────────────────────────
    class Camera:
        def __init__(self, largeur, hauteur):
            self.offset = pygame.math.Vector2(0, 0)
            self.largeur = largeur
            self.hauteur = hauteur

        def centrer_sur(self, cible_rect):
            self.offset.x = cible_rect.centerx - self.largeur // 2
            self.offset.y = cible_rect.centery - self.hauteur // 2

        def appliquer(self, rect):
            return rect.move(-self.offset.x, -self.offset.y)

  ── TILEMAP ───────────────────────────────────────────────────────────────────────
    TAILLE_TUILE = 32
    carte = [
        [1, 1, 1, 1, 1],
        [1, 0, 0, 0, 1],
        [1, 0, 0, 0, 1],
        [1, 1, 1, 1, 1],
    ]
    for y, ligne in enumerate(carte):
        for x, tuile in enumerate(ligne):
            if tuile == 1:
                pygame.draw.rect(screen, (100,100,100),
                    (x*TAILLE_TUILE, y*TAILLE_TUILE, TAILLE_TUILE, TAILLE_TUILE))

  ── ANIMATION DE SPRITE ───────────────────────────────────────────────────────────
    class Anime(pygame.sprite.Sprite):
        def __init__(self, frames, fps_anime):
            super().__init__()
            self.frames = frames
            self.frame_actuel = 0
            self.delai = 1000 / fps_anime
            self.dernier_changement = pygame.time.get_ticks()
            self.image = self.frames[0]
            self.rect = self.image.get_rect()

        def update(self):
            maintenant = pygame.time.get_ticks()
            if maintenant - self.dernier_changement >= self.delai:
                self.frame_actuel = (self.frame_actuel + 1) % len(self.frames)
                self.image = self.frames[self.frame_actuel]
                self.dernier_changement = maintenant

  ── SPRITESHEET ───────────────────────────────────────────────────────────────────
    class Spritesheet:
        def __init__(self, chemin):
            self.feuille = pygame.image.load(chemin).convert_alpha()

        def decouper(self, x, y, w, h):
            surf = pygame.Surface((w, h), pygame.SRCALPHA)
            surf.blit(self.feuille, (0, 0), (x, y, w, h))
            return surf

        def sequence(self, y, nb_frames, w, h):
            return [self.decouper(i*w, y, w, h) for i in range(nb_frames)]

  ── PARTICULES ────────────────────────────────────────────────────────────────────
    class Particule:
        def __init__(self, x, y):
            self.pos = pygame.math.Vector2(x, y)
            self.vel = pygame.math.Vector2(random.uniform(-2,2), random.uniform(-5,0))
            self.vie = 1.0
            self.couleur = (255, 200, 50)

        def update(self, dt):
            self.pos += self.vel
            self.vel.y += 0.1                    # Gravité
            self.vie -= dt * 0.5
            return self.vie > 0

        def draw(self, surf):
            alpha = int(self.vie * 255)
            r = int(self.vie * 6)
            if r > 0:
                pygame.draw.circle(surf, (*self.couleur, alpha), (int(self.pos.x), int(self.pos.y)), r)

    particules = []
    # Mise à jour : particules = [p for p in particules if p.update(dt)]
    # Ajout      : particules.append(Particule(x, y))

========================================================================================
  RÉCAPITULATIF DES MODULES PYGAME
========================================================================================

  MODULE                    USAGE PRINCIPAL
  ─────────────────────────────────────────────────────────────────────────────────
  pygame                    Core, init, quit, version, Color, Rect, Surface
  pygame.display            Fenêtre, plein écran, flip/update
  pygame.draw               Formes géométriques (rect, circle, line, polygon...)
  pygame.event              File d'événements, clavier, souris, joystick
  pygame.font               Rendu de texte TTF
  pygame.freetype           Rendu de texte avancé (FreeType)
  pygame.gfxdraw            Formes antialiasées supplémentaires
  pygame.image              Chargement / sauvegarde d'images
  pygame.joystick           Manettes et joysticks
  pygame.key                État du clavier, codes de touches
  pygame.mask               Masques de pixels pour collisions précises
  pygame.math               Vector2, Vector3, math utilitaire
  pygame.midi               Interface MIDI
  pygame.mixer              Sons et musique
  pygame.mixer.music        Musique de fond longue durée
  pygame.mouse              État de la souris, curseur
  pygame.scrap              Presse-papiers système
  pygame.sprite             Sprites, groupes, collisions
  pygame.time               Horloge, FPS, timers
  pygame.transform          Rotation, mise à l'échelle, flip, effets
  pygame.camera             Webcam / caméra physique
  pygame.surfarray          Accès numpy aux pixels (numpy requis)
  pygame.pixelcopy          Copies de pixels entre surfaces

  ── CONSTANTES DE DRAPEAUX SURFACE ───────────────────────────────────────────────
  DRAPEAU               VALEUR    EFFET
  ─────────────────────────────────────────────────────────────────────────────────
  HWSURFACE             0x1       Surface en mémoire vidéo
  ASYNCBLIT             0x4       Blit asynchrone
  ANYFORMAT             0x10      Accepte tout format de pixel
  HWPALETTE             0x20      Palette matérielle exclusive
  DOUBLEBUF             0x40      Double tampon pour l'affichage
  FULLSCREEN            0x80      Mode plein écran
  OPENGL                0x200     Contexte OpenGL
  RESIZABLE             0x10000   Fenêtre redimensionnable
  NOFRAME               0x20000   Sans bordure / décoration
  SCALED                0x4000    Mise à l'échelle automatique
  SRCALPHA              0x10000   Surface avec canal alpha (non display)
  SRCCOLORKEY           0x1000    Couleur clé de transparence
  RLEACCEL              0x4000    Accélération RLE pour colorkey

  ── CONSTANTES SPECIAL_FLAGS POUR BLIT ───────────────────────────────────────────
  BLEND_ADD                        Addition de couleurs
  BLEND_SUB                        Soustraction
  BLEND_MULT                       Multiplication
  BLEND_MIN                        Minimum
  BLEND_MAX                        Maximum
  BLEND_RGBA_ADD                   Addition RGBA
  BLEND_RGBA_SUB                   Soustraction RGBA
  BLEND_RGBA_MULT                  Multiplication RGBA
  BLEND_RGBA_MIN                   Minimum RGBA
  BLEND_RGBA_MAX                   Maximum RGBA
  BLEND_PREMULTIPLIED              Alpha pré-multiplié
  BLEND_ALPHA_SDL2                 Mélange alpha SDL2

  ── VERSIONS ET COMPATIBILITÉ ─────────────────────────────────────────────────────
  FONCTIONNALITÉ                              VERSION MINIMUM
  ─────────────────────────────────────────────────────────────────────────────────
  pygame.math (Vector2, Vector3)              1.9.2
  pygame.gfxdraw                              1.9.x
  pygame.freetype                             1.9.2
  pygame.sprite.collide_mask                  1.8.0
  Surface.blits()                             1.9.4
  pygame.MOUSEWHEEL event                     2.0.0
  pygame.WINDOW* events                       2.0.0
  pygame.display.get_desktop_sizes()          2.0.0
  pygame.display.set_mode SCALED flag         2.0.0
  pygame.sprite.LayeredDirty                  1.8.0
  pygame.math.clamp, lerp, smoothstep         2.1.3
  Vector2.move_towards                        2.1.3
  pygame.transform.grayscale                  2.1.3
  pygame.transform.hsl                        2.4.0
  pygame.transform.gaussian_blur              2.4.0
  pygame.key.get_just_pressed                 2.2.0
  pygame.mouse.get_just_pressed               2.2.0
  pygame.joystick.rumble                      2.0.0
  pygame.image.frompil / topil                2.1.3

========================================================================================
```
