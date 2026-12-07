```text
========================================================================================
  BIBLE TRIMESH — RÉFÉRENCE EXHAUSTIVE DU MODULE PYTHON
  LÉGENDE : [tm] = Trimesh objet | [cr] = creation | [pr] = primitives
             [tr] = transformations | [sc] = scene | [io] = import/export
             [an] = analyse | [vi] = visuels | [ray] = raycasting
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Installation et imports                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Bibliothèque Python pour le chargement et la manipulation de maillages 3D
  POURQUOI     : Manipuler, analyser et exporter des maillages triangulaires.
  CONTEXTE     : CAO, impression 3D, simulation, robotique, vision 3D, jeux, rendu.

  INSTALLATION :
    pip install trimesh                          Installation minimale (numpy uniquement)
    pip install trimesh[easy]                    Dépendances courantes (scipy, shapely...)
    pip install trimesh[all]                     Toutes les dépendances optionnelles
    pip install trimesh[recommend]              Recommandées sans trop de poids

  DÉPENDANCES OPTIONNELLES CLÉS :
    scipy                                        Convex hull, graphes, spatial
    shapely                                      Opérations 2D, sections
    networkx                                     Graphes de connectivité
    pyglet                                       Visualisation OpenGL interactive
    pyembree                                     Ray casting rapide (Intel Embree)
    rtree                                        Index spatial R-tree
    manifold3d                                   Opérations booléennes rapides
    blender                                      Booléens via interface Blender
    pyVHACD                                      Décomposition convexe approximative
    PIL / Pillow                                 Textures et images

  IMPORTS PRINCIPAUX :
    import trimesh                               Module principal
    import numpy as np                           Obligatoire (seule vraie dépendance)
    from trimesh import creation, primitives, transformations, sample
    from trimesh import boolean, repair, remesh, smoothing, proximity
    from trimesh.scene import Scene
    from trimesh.visual import ColorVisuals, TextureVisuals
    from trimesh.visual.color import vertex_to_face_color

  VÉRIFICATION :
    trimesh.__version__                          Version installée
    trimesh.available_formats()                  Formats d'import/export disponibles


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [io]  Chargement et export  —  trimesh.load / mesh.export                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lit et écrit des maillages dans de nombreux formats
  POURQUOI     : Interopérabilité avec les logiciels 3D (Blender, FreeCAD, Unity...).
  CONTEXTE     : Import de modèles CAO, export pour impression 3D, pipelines de données.

  FORMATS SUPPORTÉS :
    STL  — impression 3D, binaire ou ASCII
    OBJ  — interopérabilité générale (avec .mtl pour les matériaux)
    PLY  — nuages de points et maillages colorisés
    GLTF / GLB — format web 3D moderne (recommandé)
    DAE / Collada — animation, scènes
    3MF  — impression 3D avancée
    OFF  — format simple
    XYZ  — nuages de points
    URDF — robotique (export)
    STEP — CAO (via cascade / opencascade)
    Binvox — voxels

  ── CHARGEMENT ────────────────────────────────────────────────────────────────────
    trimesh.load("fichier.stl")                  Charge depuis un fichier
    trimesh.load("fichier.obj")                  OBJ (retourne Trimesh ou Scene)
    trimesh.load("fichier.glb")                  GLB (retourne souvent une Scene)
    trimesh.load("fichier.ply")                  PLY
    trimesh.load(file_obj, file_type="stl")      Depuis un objet fichier (BytesIO...)
    trimesh.load_mesh("fichier.stl")             Retourne toujours un Trimesh
    trimesh.load_remote("https://url/mesh.stl")  Depuis une URL (nécessite requests)
    trimesh.available_formats()                  Liste des formats disponibles
    trimesh.exchange.load.mesh_formats()         Formats mesh disponibles

  ── EXPORT ────────────────────────────────────────────────────────────────────────
    mesh.export("fichier.stl")                   Exporte vers un fichier (auto-détecte)
    mesh.export("fichier.obj")                   Export OBJ
    mesh.export("fichier.glb")                   Export GLB (recommandé)
    mesh.export("fichier.ply")                   Export PLY
    mesh.export("fichier.off")                   Export OFF
    mesh.export(file_type="stl")                 Retourne les bytes du fichier
    mesh.export(file_obj, file_type="stl")       Vers un objet fichier

  ── FORMATS SPÉCIAUX ──────────────────────────────────────────────────────────────
    scene.export("scene.glb")                    Exporte une scène entière
    scene.export("scene.gltf")                   GLTF (JSON + binaire séparé)
    trimesh.exchange.export.export_urdf(mesh, "dossier/") Export URDF robotique

  EXEMPLES :
    mesh = trimesh.load("modele.stl")
    print(type(mesh))                            # <class 'trimesh.base.Trimesh'>

    scene = trimesh.load("scene.glb")            # Peut retourner une Scene
    if isinstance(scene, trimesh.Scene):
        mesh = scene.dump(concatenate=True)      # Fusionne tout en un Trimesh

    data = mesh.export(file_type="stl")          # Bytes STL en mémoire
    with open("sortie.stl", "wb") as f:
        f.write(data)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tm]  Création manuelle  —  trimesh.Trimesh                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Crée un maillage à partir de vertices et faces numpy
  POURQUOI     : Construire des maillages programmatiques ou issus de calculs.
  CONTEXTE     : Génération procédurale, conversion depuis d'autres représentations.

  CONSTRUCTEUR :
    trimesh.Trimesh(vertices, faces)             Construction minimale
    trimesh.Trimesh(
        vertices=vertices,                       (N, 3) float — coordonnées des sommets
        faces=faces,                             (M, 3) int   — indices des faces
        face_normals=face_normals,               (M, 3) float — normales par face
        vertex_normals=vertex_normals,           (N, 3) float — normales par sommet
        face_colors=face_colors,                 (M, 3|4) uint8 — couleurs par face
        vertex_colors=vertex_colors,             (N, 3|4) uint8 — couleurs par sommet
        face_attributes={"key": array},          Attributs par face (dict)
        vertex_attributes={"key": array},        Attributs par sommet (dict)
        metadata={"nom": "valeur"},              Métadonnées libres
        process=True,                            Nettoie NaN/Inf et merge vertices
        validate=False,                          Supprime faces dégénérées (plus lent)
    )

  EXEMPLES :
    import trimesh, numpy as np

    # Tétraèdre simple
    vertices = np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]], dtype=float)
    faces    = np.array([[0,1,2],[0,1,3],[0,2,3],[1,2,3]])
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces)

    # Depuis un dictionnaire
    data = {"vertices": vertices.tolist(), "faces": faces.tolist()}
    mesh = trimesh.load(data)

    # Avec couleurs par face
    couleurs = np.random.randint(0, 255, (len(faces), 4), dtype=np.uint8)
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, face_colors=couleurs)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tm]  Propriétés du maillage  —  vertices, faces, normals, bounds...             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accès aux données géométriques et métriques du maillage
  POURQUOI     : Interroger la géométrie pour l'analyse, le débogage ou le traitement.
  CONTEXTE     : Inspection, filtrage, préparation de données ML, analyse structurelle.

  ── DONNÉES GÉOMÉTRIQUES DE BASE ──────────────────────────────────────────────────
    mesh.vertices                                (N, 3) float — coordonnées des sommets
    mesh.faces                                   (M, 3) int   — indices des triangles
    mesh.face_normals                            (M, 3) float — normale par face (unitaire)
    mesh.vertex_normals                          (N, 3) float — normale par sommet
    mesh.edges                                   (E, 2) int   — arêtes (avec doublons)
    mesh.edges_unique                            Arêtes uniques
    mesh.edges_unique_length                     Longueur de chaque arête unique
    mesh.faces_unique_edges                      Index d'arête unique par face

  ── MÉTRIQUES ─────────────────────────────────────────────────────────────────────
    mesh.area                                    Surface totale (float)
    mesh.area_faces                              (M,) float — aire de chaque face
    mesh.volume                                  Volume (float, mesh watertight requis)
    mesh.center_mass                             (3,) float — centre de masse (watertight)
    mesh.centroid                                (3,) float — centroïde pondéré par aire
    mesh.moment_inertia                          (3, 3) float — tenseur d'inertie
    mesh.density                                 Densité (défaut 1.0)
    mesh.mass                                    Masse = volume × densité (watertight)
    mesh.triangles                               (M, 3, 3) float — coordonnées par triangle
    mesh.triangles_center                        (M, 3) float — centre de chaque triangle
    mesh.triangles_cross                         (M, 3) float — produit vectoriel par face

  ── TOPOLOGIE ─────────────────────────────────────────────────────────────────────
    mesh.is_watertight                           Vrai si le maillage est fermé (manifold)
    mesh.is_winding_consistent                   Vrai si orientation cohérente
    mesh.is_volume                               Vrai si watertight et volume positif
    mesh.is_empty                                Vrai si aucune géométrie
    mesh.euler_number                            Nombre d'Euler (V - E + F)
    mesh.body_count                              Nombre de composantes connexes (par vertex)

  ── BOÎTES ENGLOBANTES ────────────────────────────────────────────────────────────
    mesh.bounds                                  (2, 3) float — [min, max] AABB
    mesh.extents                                 (3,) float — dimensions de l'AABB
    mesh.scale                                   Diagonale de la boîte englobante
    mesh.bounding_box                            Box primitive AABB
    mesh.bounding_box_oriented                   Box primitive OBB (volume minimum)
    mesh.bounding_sphere                         Sphere primitive englobante min volume
    mesh.bounding_cylinder                       Cylinder primitive englobant min volume
    mesh.bounding_primitive                      Primitive englobante de volume minimum

  ── ADJACENCE ET GRAPHES ──────────────────────────────────────────────────────────
    mesh.face_adjacency                          (P, 2) int — paires de faces adjacentes
    mesh.face_adjacency_edges                    Arêtes partagées entre faces adjacentes
    mesh.face_adjacency_angles                   Angle dièdre entre faces adjacentes
    mesh.face_adjacency_convex                   Faces adjacentes localement convexes
    mesh.face_neighborhood                       Faces voisines par sommet partagé
    mesh.facets                                  Groupes de faces coplanaires adjacentes
    mesh.facets_area                             Aire de chaque facette coplanaire
    mesh.facets_normal                           Normale de chaque facette
    mesh.facets_boundary                         Arêtes de bord de chaque facette
    mesh.vertex_adjacency_graph                  Graphe networkx des adjacences

  EXEMPLES :
    mesh = trimesh.load("modele.stl")
    print(f"Vertices : {len(mesh.vertices)}")
    print(f"Faces    : {len(mesh.faces)}")
    print(f"Aire     : {mesh.area:.4f}")
    print(f"Volume   : {mesh.volume:.4f}")
    print(f"Watertight: {mesh.is_watertight}")
    print(f"Bounds   : {mesh.bounds}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tr]  Transformations  —  apply_transform, apply_translation, apply_scale        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Applique des transformations géométriques au maillage
  POURQUOI     : Déplacer, tourner, mettre à l'échelle des objets 3D.
  CONTEXTE     : Assemblage de scènes, normalisation, alignement, animation.

  ── TRANSFORMATIONS DIRECTES ──────────────────────────────────────────────────────
    mesh.apply_transform(matrix)                 Applique une matrice (4, 4) homogène
    mesh.apply_translation([x, y, z])            Translation (préserve le cache)
    mesh.apply_scale(facteur)                    Mise à l'échelle uniforme
    mesh.apply_scale([sx, sy, sz])               Mise à l'échelle non uniforme

  ── CRÉATION DE MATRICES ──────────────────────────────────────────────────────────
    from trimesh import transformations as tf

    tf.identity_matrix()                         Matrice identité (4, 4)
    tf.translation_matrix([x, y, z])             Matrice de translation
    tf.rotation_matrix(angle, direction)         Rotation autour d'un axe
    tf.rotation_matrix(np.pi/2, [0, 0, 1])      Rotation 90° autour de Z
    tf.rotation_matrix(angle, direction, point)  Rotation autour d'un point
    tf.scale_matrix(facteur)                     Mise à l'échelle uniforme
    tf.scale_matrix(facteur, origin)             Mise à l'échelle depuis un point
    tf.reflection_matrix(point, normal)          Réflexion par rapport à un plan
    tf.random_rotation_matrix()                  Matrice de rotation aléatoire
    tf.compose_matrix(                           Compose une matrice complète
        translate=[x, y, z],
        angles=[rx, ry, rz],
        scale=s
    )
    tf.decompose_matrix(matrix)                  Décompose en translate/rotate/scale
    tf.concatenate_matrices(M1, M2, M3)          Concatène plusieurs matrices
    tf.inverse_matrix(matrix)                    Inverse d'une matrice de transformation

  ── QUATERNIONS ET ROTATIONS ──────────────────────────────────────────────────────
    tf.quaternion_from_matrix(matrix)            Quaternion depuis une matrice
    tf.quaternion_matrix(quaternion)             Matrice depuis un quaternion
    tf.quaternion_multiply(q1, q2)               Multiplication de quaternions
    tf.quaternion_slerp(q1, q2, t)              Interpolation sphérique
    tf.quaternion_about_axis(angle, axis)        Quaternion depuis axe + angle
    tf.euler_from_matrix(matrix, axes="sxyz")   Angles d'Euler depuis matrice
    tf.euler_matrix(ai, aj, ak, axes="sxyz")    Matrice depuis angles d'Euler

  ── CONVERSION D'UNITÉS ───────────────────────────────────────────────────────────
    mesh.convert_units("mm")                     Convertit vers mm
    mesh.convert_units("inches", guess=True)     Devine l'unité actuelle
    mesh.metadata["units"]                       Unité déclarée du maillage

  EXEMPLES :
    import trimesh
    from trimesh import transformations as tf
    import numpy as np

    mesh = trimesh.load("modele.stl")

    # Centrer sur l'origine
    mesh.apply_translation(-mesh.centroid)

    # Rotation 45° autour de Z
    R = tf.rotation_matrix(np.radians(45), [0, 0, 1])
    mesh.apply_transform(R)

    # Mise à l'échelle x2
    mesh.apply_scale(2.0)

    # Translation puis rotation
    T = tf.translation_matrix([1, 0, 0])
    mesh.apply_transform(T)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [cr]  Création de primitives  —  trimesh.creation                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Génère des maillages géométriques standards
  POURQUOI     : Créer des formes de base pour les tests, l'assemblage ou la simulation.
  CONTEXTE     : Scènes 3D, tests unitaires, visualisation, géométrie procédurale.

  ── FORMES DE BASE ────────────────────────────────────────────────────────────────
    trimesh.creation.box()                       Cube unitaire centré à l'origine
    trimesh.creation.box(extents=[l, w, h])      Boîte de dimensions données
    trimesh.creation.box(extents=[1,2,3], transform=M) Boîte transformée

    trimesh.creation.cylinder(radius, height)    Cylindre le long de Z
    trimesh.creation.cylinder(1.0, 2.0)          r=1, h=2
    trimesh.creation.cylinder(radius, height, sections=32)  Nombre de segments
    trimesh.creation.cylinder(radius, segment=[[p1], [p2]])  Axe personnalisé

    trimesh.creation.cone(radius, height)        Cône le long de Z
    trimesh.creation.cone(1.0, 2.0, sections=32) Avec nombre de segments

    trimesh.creation.capsule(radius, height)     Cylindre + hémisphères aux extrémités
    trimesh.creation.capsule(1.0, 2.0)

    trimesh.creation.icosphere(subdivisions=3)   Sphère icosaédrique (tessellation uniforme)
    trimesh.creation.icosphere(subdivisions=4)   Plus de détails (16× plus de faces)
    trimesh.creation.icosphere(radius=2.0)       Rayon personnalisé

    trimesh.creation.uv_sphere(radius=1.0)       Sphère UV (latitude/longitude, plus rapide)
    trimesh.creation.uv_sphere(radius=1.0, count=[32, 32]) Résolution lon/lat

    trimesh.creation.annulus(r_min, r_max, height)   Anneau (cylindre creux)
    trimesh.creation.annulus(0.5, 1.0, 0.5, sections=64)

  ── FORMES AVANCÉES ───────────────────────────────────────────────────────────────
    trimesh.creation.extrude_polygon(polygon, height)       Extrude un Polygon 2D
    trimesh.creation.extrude_polygon(poly, 1.0, mid_plane=True)  Centré en Z
    trimesh.creation.sweep_polygon(polygon, path)           Sweep le long d'un chemin
    trimesh.creation.revolve(linestring, angle=2*np.pi)     Révolution d'un profil 2D
    trimesh.creation.revolve(pts, sections=64)              Avec résolution

    trimesh.creation.truncated_prisms(triangles)            Prismes tronqués
    trimesh.creation.triangulate_quads(quads)               Quadrilatères en triangles

  ── UTILITAIRES DE SCÈNE ──────────────────────────────────────────────────────────
    trimesh.creation.axis(origin_size=0.04)      Marqueur XYZ colorisé
    trimesh.creation.axis(axis_length=1.0, axis_radius=0.02)

  EXEMPLES :
    import trimesh

    boite     = trimesh.creation.box([2, 1, 0.5])
    sphere    = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
    cylindre  = trimesh.creation.cylinder(radius=0.5, height=2.0, sections=64)
    cone      = trimesh.creation.cone(radius=1.0, height=2.0)
    capsule   = trimesh.creation.capsule(radius=0.5, height=1.5)
    anneau    = trimesh.creation.annulus(r_min=0.8, r_max=1.0, height=0.3)

    # Extrusion d'un polygone Shapely
    from shapely.geometry import Polygon
    poly = Polygon([(0,0),(1,0),(1,1),(0,1)])
    solide = trimesh.creation.extrude_polygon(poly, height=2.0)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pr]  Primitives paramétriques  —  trimesh.primitives                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Sous-classes de Trimesh avec paramètres modifiables après création
  POURQUOI     : Modifier les dimensions d'une primitive sans recréer le maillage.
  CONTEXTE     : Simulations paramétriques, optimisation de forme, scènes interactives.

  ── BOX ───────────────────────────────────────────────────────────────────────────
    from trimesh.primitives import Box
    Box()                                        Cube unitaire
    Box(extents=[l, w, h])                       Boîte avec dimensions
    Box(extents=[1,2,3], transform=M)            Boîte orientée
    Box(bounds=[[0,0,0],[1,1,1]])               Depuis bornes AABB
    box.extents                                  (3,) dimensions
    box.transform                                (4, 4) transformation
    box.volume                                   Volume analytique
    box.is_oriented                              Vrai si rotée
    box.sample_grid(step=0.1)                    Grille 3D intérieure

  ── SPHERE ────────────────────────────────────────────────────────────────────────
    from trimesh.primitives import Sphere
    Sphere()                                     Sphère unité
    Sphere(radius=2.0)                           Rayon personnalisé
    Sphere(radius=1.0, center=[x, y, z])         Centrée ailleurs
    Sphere(subdivisions=4)                       Résolution de tessellation
    sphere.radius                                Rayon
    sphere.center                                Centre (3,)
    sphere.area                                  Aire analytique (4πr²)
    sphere.volume                                Volume analytique (4/3 πr³)
    sphere.moment_inertia                        Tenseur d'inertie analytique

  ── CYLINDER ──────────────────────────────────────────────────────────────────────
    from trimesh.primitives import Cylinder
    Cylinder(radius=1.0, height=2.0)             Cylindre standard
    Cylinder(radius, height, sections=32)        Résolution angulaire
    cylinder.radius                              Rayon
    cylinder.height                              Hauteur
    cylinder.direction                           Vecteur axial (3,)
    cylinder.segment                             Segment [[p1], [p2]] définissant l'axe
    cylinder.volume                              Volume analytique (πr²h)

  ── EXTRUSION ─────────────────────────────────────────────────────────────────────
    from trimesh.primitives import Extrusion
    Extrusion(polygon=poly, height=2.0)          Extrusion d'un polygon Shapely
    Extrusion(polygon, height, mid_plane=True)   Centré en Z
    extrusion.polygon                            Polygon 2D source
    extrusion.height                             Hauteur d'extrusion

  EXEMPLES :
    from trimesh.primitives import Box, Sphere, Cylinder

    b = Box(extents=[2, 1, 3])
    s = Sphere(radius=1.5, center=[0, 0, 2])
    c = Cylinder(radius=0.5, height=4.0)

    print(b.volume)                              # 6.0
    print(s.area)                                # ~28.27
    # Toutes sont des Trimesh → accès à toutes les méthodes
    print(b.is_watertight)                       # True


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [an]  Opérations booléennes  —  trimesh.boolean                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Union, intersection et différence de maillages
  POURQUOI     : Combiner des solides pour la CAO et la modélisation 3D.
  CONTEXTE     : Impression 3D, moulage, simulation physique, jeux.

  MOTEURS DISPONIBLES :
    "manifold"                                   manifold3d — rapide, recommandé ✅
    "blender"                                    Interface Blender (nécessite Blender installé)
    None                                         Détection automatique

  FONCTIONS PRINCIPALES :
    mesh.difference(other)                       this - other
    mesh.difference(other, engine="manifold")    Avec moteur explicite
    mesh.difference([mesh2, mesh3])              Différence avec plusieurs
    mesh.union(other)                            this ∪ other
    mesh.union([mesh2, mesh3])                   Union multiple
    mesh.intersection(other)                     this ∩ other
    mesh.intersection([mesh2, mesh3])            Intersection multiple

    trimesh.boolean.difference([mesh1, mesh2])   API bas niveau
    trimesh.boolean.union([mesh1, mesh2])        API bas niveau
    trimesh.boolean.intersection([mesh1, mesh2]) API bas niveau

  ⚠  PRÉREQUIS :
    # Les maillages doivent être watertight (fermés) pour de bons résultats
    # check_volume=True (défaut) lève une erreur si non watertight
    mesh.difference(other, check_volume=False)   Désactive la vérification

  EXEMPLES :
    from trimesh.primitives import Box, Sphere

    boite   = Box(extents=[2, 2, 2])
    sphere  = Sphere(radius=1.2)

    # Boîte avec trou sphérique
    resultat = boite.difference(sphere, engine="manifold")
    print(resultat.is_watertight)                # True

    # Union de deux boîtes
    b1 = Box(extents=[2, 1, 1])
    b2 = Box(extents=[1, 2, 1])
    union = b1.union(b2)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [an]  Analyse et réparation  —  repair, remesh, smoothing                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Corrige les défauts, re-maille et lisse un maillage
  POURQUOI     : Les maillages du monde réel sont souvent imparfaits.
  CONTEXTE     : Préparation pour l'impression 3D, simulation physique, export.

  ── RÉPARATION ────────────────────────────────────────────────────────────────────
    trimesh.repair.fix_winding(mesh)             Corrige l'orientation des normales
    trimesh.repair.fix_normals(mesh)             Recalcule les normales
    trimesh.repair.fix_inversion(mesh)           Inverse si le volume est négatif
    trimesh.repair.fill_holes(mesh)              Remplit les trous (nécessite scipy)
    trimesh.repair.broken_faces(mesh)            Retourne les faces défectueuses
    mesh.process()                               Nettoyage complet (merge, NaN, dégénéré)
    mesh.remove_duplicate_faces()               Supprime les faces en double
    mesh.remove_degenerate_faces()              Supprime les faces dégénérées (aire = 0)
    mesh.remove_infinite_values()               Supprime les NaN et Inf
    mesh.merge_vertices()                        Fusionne les vertices dupliqués
    mesh.merge_vertices(merge_tex=False)         Garde les vertices UV séparés
    mesh.update_faces(mask)                      Met à jour les faces avec un masque bool
    mesh.update_vertices(mask)                   Met à jour les vertices avec un masque

  ── REMAILLAGE ────────────────────────────────────────────────────────────────────
    trimesh.remesh.subdivide(mesh)               Subdivise chaque face en 4
    trimesh.remesh.subdivide(mesh, face_index)   Subdivise seulement certaines faces
    trimesh.remesh.subdivide_to_size(mesh, max_edge) Subdivise jusqu'à longueur max
    trimesh.remesh.subdivide_loop(mesh)          Subdivision Loop (plus lisse)
    trimesh.remesh.subdivide_loop(mesh, iterations=3)

  ── LISSAGE ───────────────────────────────────────────────────────────────────────
    trimesh.smoothing.filter_laplacian(mesh)     Lissage laplacien
    trimesh.smoothing.filter_laplacian(mesh, lamb=0.5, iterations=10)
    trimesh.smoothing.filter_humphrey(mesh)      Filtre Humphrey (préserve le volume)
    trimesh.smoothing.filter_mut_dif_laplacian(mesh)  Lissage différentiel

  ── DÉCOMPOSITION CONVEXE ─────────────────────────────────────────────────────────
    mesh.convex_decomposition()                  Liste de Trimesh convexes (pyVHACD requis)
    mesh.convex_hull                             Enveloppe convexe du maillage

  ── SPLIT ET COMPOSANTES ──────────────────────────────────────────────────────────
    mesh.split()                                 Liste de maillages par composante connexe
    mesh.split(only_watertight=True)             Seulement les composantes fermées
    mesh.body_count                              Nombre de composantes
    trimesh.graph.connected_components(mesh.face_adjacency, node_count=len(mesh.faces))

  EXEMPLES :
    mesh = trimesh.load("modele_defectueux.stl")

    if not mesh.is_watertight:
        trimesh.repair.fix_winding(mesh)
        trimesh.repair.fill_holes(mesh)
        mesh.process()

    # Remaillage pour améliorer la qualité
    mesh_lisse = trimesh.smoothing.filter_laplacian(mesh, iterations=5)
    mesh_sub   = trimesh.remesh.subdivide_to_size(mesh, max_edge=0.1)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ray]  Ray casting et proximité  —  trimesh.ray / trimesh.proximity              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lance des rayons et trouve les points les plus proches sur le maillage
  POURQUOI     : Collision, simulation LiDAR, rendu, distance signée, vision 3D.
  CONTEXTE     : Robotique, jeux, simulation, vision par ordinateur, scan 3D.

  ── RAY CASTING ───────────────────────────────────────────────────────────────────
    ray = mesh.ray                               Objet RayMeshIntersector
    # Avec pyembree (rapide) ou numpy (lent selon config)

    ray.intersects_location(ray_origins, ray_directions)
    # Retourne (locations, index_ray, index_tri) :
    # locations   — (N, 3) coordonnées d'intersection
    # index_ray   — (N,) index du rayon pour chaque intersection
    # index_tri   — (N,) index de la face intersectée

    ray.intersects_id(ray_origins, ray_directions)
    # Retourne (index_tri, index_ray)

    ray.intersects_first(ray_origins, ray_directions)
    # Retourne seulement la première intersection par rayon → (N,) index_tri

    ray.intersects_any(ray_origins, ray_directions)
    # Retourne (N,) bool — est-ce qu'au moins une intersection existe ?

  ── PROXIMITÉ ─────────────────────────────────────────────────────────────────────
    trimesh.proximity.closest_point(mesh, points)
    # Retourne (closest_points, distances, triangle_id)
    # closest_points — (N, 3) point le plus proche sur le maillage
    # distances      — (N,) distance euclidienne
    # triangle_id    — (N,) index de la face la plus proche

    trimesh.proximity.signed_distance(mesh, points)
    # Distance signée : négative si à l'intérieur (watertight requis)

    mesh.nearest.vertex(points)                  Vertex le plus proche
    mesh.nearest.on_surface(points)             Point le plus proche sur la surface

  ── CONTENU ───────────────────────────────────────────────────────────────────────
    mesh.contains(points)                        (N,) bool — points à l'intérieur ?
    # Nécessite un maillage watertight

  EXEMPLES :
    import numpy as np

    mesh = trimesh.load("modele.stl")

    # Ray casting simple
    origines    = np.array([[0, 0, 5], [1, 0, 5]])
    directions  = np.array([[0, 0,-1], [0, 0,-1]])
    locs, idx_r, idx_t = mesh.ray.intersects_location(origines, directions)
    print(f"Intersections : {len(locs)}")

    # Point le plus proche
    points = np.random.uniform(-1, 1, (100, 3))
    proches, distances, tri_ids = trimesh.proximity.closest_point(mesh, points)

    # Test d'inclusion
    dedans = mesh.contains(points)
    print(f"{dedans.sum()} points à l'intérieur")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [an]  Échantillonnage  —  trimesh.sample                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Échantillonne des points sur la surface ou dans le volume
  POURQUOI     : Générer des nuages de points, entraîner des modèles 3D, tester.
  CONTEXTE     : Machine learning 3D, simulation de capteurs, tests de collision.

  FONCTIONS PRINCIPALES :
    trimesh.sample.sample_surface(mesh, count)                Points sur la surface
    # Retourne (points, face_index) — pondéré par aire de face
    trimesh.sample.sample_surface(mesh, 1000)                 1000 points
    trimesh.sample.sample_surface_even(mesh, count)           Distribution uniforme
    trimesh.sample.sample_surface_sphere(count)               Sphère unité
    trimesh.sample.volume_mesh(mesh, count)                   Points dans le volume
    trimesh.sample.volume_rectangular(bounds, count)          Dans un rectangle 3D

  ── VIA L'OBJET MESH ──────────────────────────────────────────────────────────────
    mesh.sample(count)                           Points sur la surface (pondéré aire)
    mesh.sample(1000, return_index=True)         Avec index de face

  EXEMPLES :
    points, face_ids = trimesh.sample.sample_surface(mesh, 10000)
    # points   — (10000, 3) coordonnées sur la surface
    # face_ids — (10000,)  index des faces source

    points_vol = trimesh.sample.volume_mesh(mesh, 5000)  # (5000, 3) dans le volume


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [an]  Sections et coupes  —  mesh.section / mesh.section_multiplane              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Coupe le maillage par un plan pour obtenir un profil 2D
  POURQUOI     : Analyse en coupe, coupes pour l'impression 3D, profils 2D.
  CONTEXTE     : Impression 3D (slicing), analyse structurelle, visualisation 2D.

  FONCTIONS PRINCIPALES :
    mesh.section(plane_origin, plane_normal)     Coupe par un plan → Path3D
    mesh.section([0,0,0], [0,0,1])              Coupe en Z=0, normale Z
    mesh.section_multiplane(origin, normal, heights)   Coupes multiples
    # Retourne une liste de Path3D (ou None si pas d'intersection)

  ── CONVERSION 2D ─────────────────────────────────────────────────────────────────
    section = mesh.section([0,0,0], [0,0,1])
    path2d, transform = section.to_planar()     Path2D + matrice de passage 3D→2D
    path2d.area                                 Aire de la section
    path2d.bounds                               Limites 2D
    path2d.polygons_closed                      Polygones shapely fermés

  EXEMPLES :
    mesh = trimesh.load("modele.stl")

    # Coupe horizontale à Z=0.5
    section = mesh.section(plane_origin=[0, 0, 0.5], plane_normal=[0, 0, 1])
    if section is not None:
        path2d, _ = section.to_planar()
        print(f"Aire section : {path2d.area:.4f}")

    # Coupes multiples (slicing)
    hauteurs = np.linspace(mesh.bounds[0][2], mesh.bounds[1][2], 50)
    coupes   = mesh.section_multiplane([0,0,0], [0,0,1], hauteurs)
    coupes_valides = [c for c in coupes if c is not None]


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [vi]  Visuels et couleurs  —  mesh.visual                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gère les couleurs, matériaux et textures d'un maillage
  POURQUOI     : Visualisation colorisée, export avec matériaux, rendu.
  CONTEXTE     : Visualisation scientifique, jeux, rendu 3D, export GLTF.

  ── COULEURS PAR FACE ─────────────────────────────────────────────────────────────
    mesh.visual.face_colors                      (M, 4) uint8 RGBA par face
    mesh.visual.face_colors = [255, 0, 0, 255]  Toutes les faces en rouge
    mesh.visual.face_colors = couleurs_array     Array (M, 4) uint8
    mesh.visual.face_colors[masque] = couleur   Faces filtrées

  ── COULEURS PAR VERTEX ───────────────────────────────────────────────────────────
    mesh.visual.vertex_colors                    (N, 4) uint8 RGBA par sommet
    mesh.visual.vertex_colors = [0, 255, 0, 255] Tous les sommets en vert
    mesh.visual.to_color()                       Convertit en ColorVisuals

  ── COULEURS ALÉATOIRES ───────────────────────────────────────────────────────────
    trimesh.visual.random_color()                Couleur RGBA aléatoire (4,) uint8
    for facet in mesh.facets:
        mesh.visual.face_colors[facet] = trimesh.visual.random_color()

  ── CONVERSION ────────────────────────────────────────────────────────────────────
    mesh.visual.to_color()                       → ColorVisuals
    mesh.visual.to_texture()                     → TextureVisuals

  ── SUPPRESSION DES VISUELS ───────────────────────────────────────────────────────
    mesh.visual = trimesh.visual.ColorVisuals()  Visuels vides

  EXEMPLES :
    mesh = trimesh.load("modele.stl")

    # Colorier les facettes coplanaires aléatoirement
    for facet in mesh.facets:
        mesh.visual.face_colors[facet] = trimesh.visual.random_color()

    # Gradient de couleur selon la hauteur Z
    z = mesh.vertices[:, 2]
    z_norm = (z - z.min()) / (z.max() - z.min())
    couleurs = np.zeros((len(mesh.vertices), 4), dtype=np.uint8)
    couleurs[:, 0] = (z_norm * 255).astype(np.uint8)       # Rouge
    couleurs[:, 2] = ((1 - z_norm) * 255).astype(np.uint8) # Bleu
    couleurs[:, 3] = 255                                     # Alpha
    mesh.visual.vertex_colors = couleurs


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sc]  Scènes  —  trimesh.Scene                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Conteneur de plusieurs géométries avec un graphe de transformation
  POURQUOI     : Gérer des assemblages 3D avec des relations hiérarchiques.
  CONTEXTE     : Assemblages de pièces, scènes de rendu, robots articulés, GLTF.

  FONCTIONS PRINCIPALES :
    trimesh.Scene()                              Scène vide
    trimesh.Scene(geometry={"nom": mesh})        Scène avec géométries
    trimesh.scene.scene.Scene()                  Import direct

  ── GESTION DES GÉOMÉTRIES ────────────────────────────────────────────────────────
    scene.add_geometry(mesh)                     Ajoute une géométrie (auto-nommée)
    scene.add_geometry(mesh, node_name="pied")   Avec nom de nœud
    scene.add_geometry(mesh, geom_name="cube")   Avec nom de géométrie
    scene.add_geometry(mesh, transform=M)        Avec transformation initiale
    scene.add_geometry(mesh, parent_node_name="base") Attaché à un nœud parent
    scene.geometry                               Dict {nom: Trimesh} des géométries
    scene.graph                                  Graphe de transformation

  ── PROPRIÉTÉS ────────────────────────────────────────────────────────────────────
    scene.bounds                                 AABB globale de la scène (2, 3)
    scene.extents                                Dimensions globales (3,)
    scene.center_mass                            Centre de masse global
    scene.scale                                  Échelle globale
    scene.is_empty                               Vrai si la scène est vide

  ── TRANSFORMATIONS ────────────────────────────────────────────────────────────────
    scene.graph[node_name]                       Transformation d'un nœud
    scene.graph.update(node, matrix=M)           Met à jour la transformation
    scene.apply_transform(M)                     Transforme toute la scène

  ── EXPORT ET CONVERSION ──────────────────────────────────────────────────────────
    scene.dump()                                 Liste de Trimesh (avec transforms)
    scene.dump(concatenate=True)                 Un seul Trimesh fusionné
    scene.export("scene.glb")                    Export GLB
    scene.export("scene.gltf")                   Export GLTF
    scene.show()                                 Visualisation (pyglet)

  ── CAMÉRA ET LUMIÈRES ────────────────────────────────────────────────────────────
    scene.camera                                 Objet Camera de la scène
    scene.camera.resolution                      Résolution (width, height)
    scene.camera.fov                             Champ de vision (degrees)
    scene.lights                                 Liste de sources lumineuses
    scene.set_camera(angles, distance)           Positionne la caméra
    scene.camera_ray_origins                     Origines des rayons caméra
    scene.camera_ray_directions                  Directions des rayons caméra

  ── RENDU HORS-ÉCRAN ──────────────────────────────────────────────────────────────
    png = scene.save_image(resolution=[1920, 1080]) Bytes PNG
    png = scene.save_image(resolution=[800, 600], visible=True)
    with open("rendu.png", "wb") as f:
        f.write(png)

  EXEMPLES :
    scene = trimesh.Scene()

    boite   = trimesh.creation.box([1, 1, 1])
    sphere  = trimesh.creation.icosphere(radius=0.6)

    scene.add_geometry(boite,  node_name="boite",  transform=tf.translation_matrix([0,0,0]))
    scene.add_geometry(sphere, node_name="sphere", transform=tf.translation_matrix([2,0,0]))

    scene.show()
    scene.export("scene.glb")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Voxelisation  —  mesh.voxelized                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Convertit un maillage en grille de voxels
  POURQUOI     : Représentation volumique discrète pour la simulation ou le ML.
  CONTEXTE     : Impression 3D, deep learning 3D, simulation physique.

  FONCTIONS PRINCIPALES :
    mesh.voxelized(pitch)                        Voxelise avec un pas donné
    mesh.voxelized(0.05)                         Voxels de 5cm
    voxels = mesh.voxelized(pitch)
    voxels.points                                Centres des voxels actifs (N, 3)
    voxels.matrix                                Grille booléenne 3D
    voxels.volume                                Volume total des voxels
    voxels.filled                                Voxels + intérieur rempli
    voxels.hollow                                Seulement l'enveloppe
    voxels.as_boxes()                            Maillage de boîtes (Trimesh)
    voxels.marching_cubes                        Maillage via marching cubes
    voxels.export("fichier.binvox")             Export binvox

  EXEMPLES :
    mesh = trimesh.creation.icosphere(radius=1.0)
    voxels = mesh.voxelized(pitch=0.1)
    print(f"Voxels actifs : {voxels.matrix.sum()}")
    maillage_voxels = voxels.as_boxes()
    maillage_voxels.show()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Visualisation  —  mesh.show / scene.show                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Affiche le maillage dans une fenêtre interactive ou un notebook
  POURQUOI     : Déboguer, explorer et présenter les maillages.
  CONTEXTE     : Développement interactif, notebooks Jupyter, documentation.

  FONCTIONS PRINCIPALES :
    mesh.show()                                  Fenêtre OpenGL (nécessite pyglet)
    mesh.show(smooth=False)                      Sans lissage des normales
    mesh.show(flags={"wireframe": True})         Mode fil de fer
    mesh.show(flags={"grid": True})              Affiche la grille
    mesh.show(flags={"axis": True})              Affiche les axes XYZ
    scene.show()                                 Affiche la scène complète

  ── NOTEBOOK JUPYTER ──────────────────────────────────────────────────────────────
    trimesh.viewer.notebook.in_notebook()        Vrai si dans Jupyter
    # Dans un notebook, mesh.show() retourne un widget three.js automatiquement

  ── RENDU HORS-ÉCRAN ──────────────────────────────────────────────────────────────
    scene = mesh.scene()                         Crée une scène depuis le maillage
    png = scene.save_image(resolution=[800, 600])  Rendu PNG bytes

  EXEMPLES :
    mesh = trimesh.creation.icosphere()
    mesh.visual.face_colors = [100, 200, 100, 255]
    mesh.show()                                  # Fenêtre interactive

    # Rendu PNG headless
    scene = mesh.scene()
    png_bytes = scene.save_image(resolution=[1024, 768])
    with open("rendu.png", "wb") as f:
        f.write(png_bytes)


========================================================================================
  RÉCAPITULATIF DES IMPORTS
========================================================================================

  import trimesh                                   Module principal
  import numpy as np                               Indispensable

  from trimesh import transformations as tf        Matrices, quaternions, rotations
  from trimesh import creation                     Primitives procédurales
  from trimesh import repair, remesh, smoothing    Correction et amélioration
  from trimesh import boolean                      Opérations booléennes
  from trimesh import proximity                    Proximité et distance signée
  from trimesh import sample                       Échantillonnage de surface/volume

  from trimesh.primitives import Box, Sphere, Cylinder, Extrusion
  from trimesh.scene import Scene

  # ── GUIDE DE DÉCISION ─────────────────────────────────────────────────────────
  # Charger un fichier 3D          → trimesh.load("fichier.stl")
  # Créer une forme               → trimesh.creation.box() / cylinder() / icosphere()
  # Primitive paramétrique        → Box() / Sphere() / Cylinder()
  # Booléens                      → mesh.union() / .difference() / .intersection()
  # Vérifier un maillage          → mesh.is_watertight, .is_volume
  # Réparer un maillage           → trimesh.repair.fix_winding(mesh)
  # Ray casting                   → mesh.ray.intersects_location(origins, dirs)
  # Point le plus proche          → trimesh.proximity.closest_point(mesh, pts)
  # Couper en tranches            → mesh.section_multiplane(...)
  # Échantillonner la surface     → trimesh.sample.sample_surface(mesh, N)
  # Voxeliser                     → mesh.voxelized(pitch=0.1)
  # Exporter                      → mesh.export("fichier.glb")
  # Visualiser                    → mesh.show()

========================================================================================
```
