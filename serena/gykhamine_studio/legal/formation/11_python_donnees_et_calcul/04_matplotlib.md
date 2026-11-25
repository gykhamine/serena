```text
========================================================================================
  BIBLE MATPLOTLIB — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [plt] = matplotlib.pyplot | [fig] = Figure | [ax] = Axes | [s] = Series
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│ IMPORTS ET CONFIGURATION DE BASE
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Imports standards et configuration initiale de matplotlib
  POURQUOI     : Nécessaire avant toute utilisation de matplotlib.
  CONTEXTE     : Début de tout script ou notebook utilisant matplotlib.

 IMPORTS STANDARDS :
   import matplotlib.pyplot as plt              Import principal (interface pyplot)
   import matplotlib as mpl                     Accès au module racine
   import matplotlib.figure as mfig             Classe Figure directe
   import matplotlib.axes as maxes              Classe Axes directe
   import matplotlib.patches as mpatches        Formes géométriques
   import matplotlib.lines as mlines            Lignes personnalisées
   import matplotlib.colors as mcolors          Gestion des couleurs
   import matplotlib.cm as cm                   Colormaps
   import matplotlib.ticker as ticker           Formatage des axes
   import matplotlib.gridspec as gridspec       Grilles avancées
   import matplotlib.transforms as transforms   Transformations de coordonnées
   import matplotlib.patheffects as pe          Effets sur les tracés
   import matplotlib.animation as animation     Animations
   from matplotlib.patches import FancyArrowPatch, Rectangle, Circle, Ellipse
   from matplotlib.collections import LineCollection, PathCollection
   from mpl_toolkits.axes_grid1 import make_axes_locatable Colorbar avancée
   from mpl_toolkits.mplot3d import Axes3D      Graphiques 3D

 BACKENDS :
   mpl.use("Agg")                                Backend sans affichage (fichiers)
   mpl.use("TkAgg")                              Backend Tk (GUI)
   mpl.use("Qt5Agg")                             Backend Qt5 (GUI)
   mpl.get_backend()                             Affiche le backend actuel
   %matplotlib inline                            Jupyter : affichage dans le notebook
   %matplotlib widget                            Jupyter : graphiques interactifs

 STYLES GLOBAUX :
   plt.style.use("seaborn-v0_8")                 Applique un style prédéfini
   plt.style.use("ggplot")                       Style ggplot
   plt.style.use("dark_background")              Fond sombre
   plt.style.use("bmh")                          Style Bayesian Methods for Hackers
   plt.style.use("fivethirtyeight")              Style FiveThirtyEight
   plt.style.use("tableau-colorblind10")         Style accessible daltoniens
   plt.style.available                           Liste tous les styles disponibles
   with plt.style.context("seaborn-v0_8"):      Style temporaire (context manager)
       plt.plot(...)
   mpl.rcParams["figure.figsize"] = (10, 6)     Taille par défaut des figures
   mpl.rcParams["font.size"] = 12                Taille de police par défaut
   mpl.rcParams["font.family"] = "serif"         Famille de police
   mpl.rcParams["axes.grid"] = True              Grille activée par défaut
   mpl.rcParams["axes.spines.top"] = False       Supprime le bord supérieur
   mpl.rcParams["lines.linewidth"] = 1.5         Épaisseur de ligne par défaut
   mpl.rcParams["savefig.dpi"] = 150             DPI de sauvegarde par défaut
   mpl.rcParams["savefig.bbox"] = "tight"        Recadrage auto à la sauvegarde
   mpl.rcdefaults()                              Remet les paramètres par défaut
   mpl.rc("axes", labelsize=14, titlesize=16)   Raccourci pour plusieurs rc

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [plt] Création de figures — figure, subplots, subplot_mosaic
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Crée des figures et des axes (zones de tracé)
  POURQUOI     : La Figure est le conteneur principal ; l'Axes est la zone de dessin.
  CONTEXTE     : Début de tout graphique matplotlib.

 ── INTERFACE PYPLOT (RECOMMANDÉE POUR GRAPHIQUES SIMPLES) ───────────────────────
   plt.figure()                                 Crée une figure vide
   plt.figure(figsize=(10, 6))                  Taille en pouces (largeur, hauteur)
   plt.figure(dpi=150)                          Résolution en points par pouce
   plt.figure(facecolor="white")                Couleur de fond
   plt.figure(edgecolor="black")                Couleur du bord
   plt.figure(tight_layout=True)                Ajustement automatique des marges
   plt.figure(num=1)                            Numéro de figure (réutilise si existe)


                                                                                           bible_matplotlib — page 1/15

  plt.figure(num="mon_graphique")               Nom de figure
  plt.figure(constrained_layout=True)           Layout automatique avancé
  plt.axes()                                    Crée un axes dans la figure courante
  plt.axes([left,bottom,width,height])          Axes à position/taille relatives [0-1]
  plt.gca()                                     Retourne l'axes courant (Get Current Axes)
  plt.gcf()                                     Retourne la figure courante (Get Current Fig)
  plt.sca(ax)                                   Définit l'axes courant (Set Current Axes)
  plt.scf(fig)                                  Définit la figure courante
  plt.subplot(nrows, ncols, index)              Crée un axes dans une grille
  plt.subplot(2, 3, 1)                          2 lignes, 3 colonnes, 1er axes
  plt.subplot(231)                              Notation compacte (2,3,1)
  plt.subplot(projection="polar")              Axes polaire
  plt.subplot(projection="3d")                  Axes 3D
  plt.tight_layout()                            Ajuste les marges pour éviter les superpositions
  plt.tight_layout(pad=1.5)                     Marge de rembourrage
  plt.tight_layout(h_pad=2.0)                   Rembourrage vertical
  plt.tight_layout(w_pad=2.0)                   Rembourrage horizontal
  plt.tight_layout(rect=[0,0,1,0.95])           Limite la zone de layout
  plt.subplots_adjust(left=0.1, right=0.9,      Ajustement manuel des marges
                       top=0.9, bottom=0.1,
                       hspace=0.4, wspace=0.3)
  plt.show()                                    Affiche la figure
  plt.close()                                   Ferme la figure courante
  plt.close("all")                              Ferme toutes les figures
  plt.close(fig)                                Ferme une figure spécifique
  plt.clf()                                     Efface la figure courante
  plt.cla()                                     Efface l'axes courant
  plt.ion()                                     Mode interactif activé
  plt.ioff()                                    Mode interactif désactivé
  plt.isinteractive()                           Vrai si mode interactif

── SUBPLOTS (RECOMMANDÉ POUR PLUSIEURS AXES) ────────────────────────────────────
  fig, ax = plt.subplots()                      1 figure, 1 axes
  fig, axes = plt.subplots(2, 3)                2 lignes × 3 colonnes d'axes (array 2D)
  fig, axes = plt.subplots(1, 3)                1 ligne × 3 axes (array 1D)
  fig, axes = plt.subplots(3, 1, sharex=True) Axes avec axe X partagé
  fig, axes = plt.subplots(2, 2, sharey=True) Axes avec axe Y partagé
  fig, axes = plt.subplots(2, 2, sharex="col") Partage X par colonne
  fig, axes = plt.subplots(2, 2, sharey="row") Partage Y par ligne
  fig, axes = plt.subplots(2, 3, figsize=(15,8)) Avec taille personnalisée
  fig, axes = plt.subplots(2, 2, squeeze=False)     Toujours retourner tableau 2D
  fig, axes = plt.subplots(2, 2, squeeze=True)      Supprime les dimensions inutiles
  fig, axes = plt.subplots(1, 3, width_ratios=[1,2,1])    Ratios de largeur
  fig, axes = plt.subplots(3, 1, height_ratios=[2,1,1]) Ratios de hauteur
  plt.subplots_adjust(hspace=0.4, wspace=0.3)        Espacement entre axes

── SUBPLOT_MOSAIC (LAYOUTS COMPLEXES) ───────────────────────────────────────────
  fig, axd = plt.subplot_mosaic("AB;CC")             Layout 2×2 : A, B en haut ; C en bas
  fig, axd = plt.subplot_mosaic([["A","B"],           Notation liste
                                 ["C","C"]])
  fig, axd = plt.subplot_mosaic("AB;.C")              Point = espace vide
  fig, axd = plt.subplot_mosaic("AB;CC", figsize=(10,6))
  axd["A"].plot(...)                                   Accès par clé
  axd["B"].plot(...)

── GRIDSPEC (CONTRÔLE PRÉCIS) ────────────────────────────────────────────────────
  gs = gridspec.GridSpec(2, 3)                       Grille 2×3
  gs = gridspec.GridSpec(2, 3, width_ratios=[1,2,1]) Avec ratios
  gs = gridspec.GridSpec(2, 3, hspace=0.4)           Espacement vertical
  ax1 = fig.add_subplot(gs[0, 0])                    Axes en position (0,0)
  ax2 = fig.add_subplot(gs[0, 1:])                   Axes couvrant colonnes 1 et 2
  ax3 = fig.add_subplot(gs[1, :])                    Axes sur toute la deuxième ligne
  gs2 = gridspec.GridSpecFromSubplotSpec(2, 2,        GridSpec imbriqué
            subplot_spec=gs[0, 1])

── MÉTHODES DE LA FIGURE ─────────────────────────────────────────────────────────
  fig.add_subplot(2, 3, 1)                    Ajoute un axes à la figure
  fig.add_axes([l, b, w, h])                  Axes à position absolue relative
  fig.add_gridspec(2, 3)                      GridSpec depuis la figure
  fig.set_size_inches(10, 6)                  Redimensionne la figure
  fig.set_dpi(150)                            Change le DPI
  fig.set_facecolor("white")                  Couleur de fond
  fig.suptitle("Titre global", fontsize=16)   Titre de la figure entière
  fig.suptitle("Titre", y=1.02)               Position verticale du titre
  fig.colorbar(im, ax=ax)                     Ajoute une colorbar à un axes


                                                                                          bible_matplotlib — page 2/15

   fig.colorbar(im, ax=axes, shrink=0.6)        Colorbar pour plusieurs axes
   fig.legend(loc="upper right")                Légende globale de la figure
   fig.tight_layout()                            Ajuste les marges
   fig.savefig("fig.png")                        Sauvegarde la figure
   fig.canvas.draw()                             Redessine la figure
   fig.canvas.flush_events()                    Vide les événements de la fenêtre
   fig.get_axes()                                Liste des axes de la figure

 EXEMPLES     :
   fig, axes = plt.subplots(2, 3, figsize=(15, 8), sharex=True)
   for i, ax in enumerate(axes.flat):
       ax.plot(x, y[i])
   plt.tight_layout()
   plt.savefig("résultat.png", dpi=150, bbox_inches="tight")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [ax] Graphiques de base — plot, scatter, bar, hist...
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Fonctions de tracé principales disponibles sur un objet Axes
  POURQUOI     : Visualiser les données sous différentes formes.
  CONTEXTE     : Analyse exploratoire, rapports, publications.

 ── LIGNES ET COURBES ─────────────────────────────────────────────────────────────
   ax.plot(x, y)                                Courbe simple
   ax.plot(x, y, "r--")                         Couleur rouge, tirets
   ax.plot(x, y, color="steelblue")             Couleur nommée
   ax.plot(x, y, color="#2ecc71")               Couleur hexadécimale
   ax.plot(x, y, linestyle="-")                 Ligne continue
   ax.plot(x, y, linestyle="--")                Tirets
   ax.plot(x, y, linestyle="-.")                Tiret-point
   ax.plot(x, y, linestyle=":")                 Pointillés
   ax.plot(x, y, linewidth=2.5)                 Épaisseur de ligne
   ax.plot(x, y, lw=2.5)                        Alias de linewidth
   ax.plot(x, y, alpha=0.7)                     Transparence (0=invisible, 1=opaque)
   ax.plot(x, y, marker="o")                    Marqueur circulaire
   ax.plot(x, y, marker="s")                    Marqueur carré
   ax.plot(x, y, marker="^")                    Marqueur triangle
   ax.plot(x, y, marker="D")                    Marqueur diamant
   ax.plot(x, y, marker="+")                    Marqueur croix
   ax.plot(x, y, marker="x")                    Marqueur x
   ax.plot(x, y, marker="*")                    Marqueur étoile
   ax.plot(x, y, markersize=8)                  Taille du marqueur
   ax.plot(x, y, ms=8)                          Alias de markersize
   ax.plot(x, y, markerfacecolor="red")         Couleur intérieure marqueur
   ax.plot(x, y, markeredgecolor="black")       Couleur bordure marqueur
   ax.plot(x, y, markeredgewidth=1.5)           Épaisseur bordure marqueur
   ax.plot(x, y, label="Série 1")               Étiquette pour la légende
   ax.plot(x, y, zorder=3)                      Ordre de superposition
   ax.plot(x, y, drawstyle="steps-pre")         Style escalier (avant)
   ax.plot(x, y, drawstyle="steps-post")        Style escalier (après)
   ax.plot(x, y, drawstyle="steps-mid")         Style escalier (milieu)
   ax.plot(x, y, solid_capstyle="round")        Extrémités arrondies
   ax.plot(x, y, dash_capstyle="butt")          Extrémités des tirets
   ax.plot(x1, y1, x2, y2, x3, y3)             Plusieurs courbes en un appel
   plt.plot(x, y)                               Alias via pyplot (axes courant)

 ── NUAGE DE POINTS ───────────────────────────────────────────────────────────────
   ax.scatter(x, y)                             Nuage de points simple
   ax.scatter(x, y, s=50)                       Taille des points (en pt²)
   ax.scatter(x, y, s=tailles)                  Taille variable par point
   ax.scatter(x, y, c="red")                    Couleur uniforme
   ax.scatter(x, y, c=valeurs)                  Couleur selon une variable
   ax.scatter(x, y, c=valeurs, cmap="viridis") Colormap pour la couleur
   ax.scatter(x, y, c=valeurs, vmin=0, vmax=1) Plage de couleur
   ax.scatter(x, y, alpha=0.5)                  Transparence
   ax.scatter(x, y, edgecolors="black")         Bordure des points
   ax.scatter(x, y, linewidths=0.5)             Épaisseur de bordure
   ax.scatter(x, y, marker="^")                 Marqueur personnalisé
   ax.scatter(x, y, label="Points")             Étiquette légende
   sc = ax.scatter(x, y, c=z)                   Retourne le PathCollection
   plt.colorbar(sc, ax=ax)                      Colorbar depuis le scatter

 ── GRAPHIQUES EN BARRES ──────────────────────────────────────────────────────────
   ax.bar(x, height)                            Barres verticales
   ax.bar(x, height, width=0.8)                 Largeur des barres


                                                                                         bible_matplotlib — page 3/15

 ax.bar(x, height, color="steelblue")         Couleur
 ax.bar(x, height, color=["r","g","b"])       Couleur différente par barre
 ax.bar(x, height, edgecolor="black")         Bordure des barres
 ax.bar(x, height, linewidth=0.5)             Épaisseur de bordure
 ax.bar(x, height, alpha=0.7)                 Transparence
 ax.bar(x, height, bottom=base)              Barres empilées (base)
 ax.bar(x, height, align="center")            Alignement (défaut)
 ax.bar(x, height, align="edge")              Alignement sur le bord gauche
 ax.bar(x, height, capsize=5)                 Taille des barres d'erreur
 ax.bar(x, height, yerr=erreurs)              Barres d'erreur verticales
 ax.bar(x, height, xerr=erreurs)              Barres d'erreur horizontales
 ax.bar(x, height, log=True)                  Échelle logarithmique
 ax.bar(x, height, tick_label=étiquettes)     Étiquettes des ticks
 ax.barh(y, width)                            Barres horizontales
 ax.barh(y, width, height=0.8)                Hauteur des barres horizontales
 ax.barh(y, width, left=base)                 Barres empilées horizontales
 ax.barh(y, width, xerr=erreurs)              Barres d'erreur horizontales

── HISTOGRAMMES ──────────────────────────────────────────────────────────────────
  ax.hist(data)                                Histogramme simple
  ax.hist(data, bins=20)                       Nombre de classes
  ax.hist(data, bins="auto")                   Nombre de classes automatique
  ax.hist(data, bins="sturges")                Règle de Sturges
  ax.hist(data, bins="fd")                     Règle de Freedman-Diaconis
  ax.hist(data, bins=[0,10,20,50,100])         Classes personnalisées
  ax.hist(data, density=True)                  Densité (somme = 1)
  ax.hist(data, cumulative=True)               Histogramme cumulé
  ax.hist(data, histtype="bar")                Type barre (défaut)
  ax.hist(data, histtype="step")               Contour seulement
  ax.hist(data, histtype="stepfilled")         Contour rempli
  ax.hist(data, histtype="barstacked")         Barres empilées
  ax.hist(data, color="steelblue")             Couleur
  ax.hist(data, edgecolor="black")             Bordure des barres
  ax.hist(data, alpha=0.7)                     Transparence
  ax.hist(data, orientation="horizontal")      Histogramme horizontal
  ax.hist(data, log=True)                      Axe Y logarithmique
  ax.hist(data, range=(0, 100))                Plage des données
  ax.hist(data, weights=poids)                 Histogramme pondéré
  ax.hist(data, rwidth=0.8)                    Largeur relative des barres
  ax.hist([d1, d2, d3], bins=20)              Plusieurs datasets superposés
  ax.hist([d1, d2], stacked=True)             Histogrammes empilés
  ax.hist(data, label="Distribution")          Étiquette légende
  n, bins, patches = ax.hist(data)            Récupère les valeurs

── GRAPHIQUES EN BOÎTES ──────────────────────────────────────────────────────────
  ax.boxplot(data)                             Boîte à moustaches
  ax.boxplot([d1, d2, d3])                     Plusieurs boîtes
  ax.boxplot(data, vert=False)                 Boîtes horizontales
  ax.boxplot(data, notch=True)                 Avec encoche (IC médiane)
  ax.boxplot(data, patch_artist=True)          Boîtes remplies (pas juste contour)
  ax.boxplot(data, showfliers=True)            Affiche les valeurs aberrantes
  ax.boxplot(data, showfliers=False)           Masque les valeurs aberrantes
  ax.boxplot(data, showmeans=True)             Affiche la moyenne
  ax.boxplot(data, meanline=True)              Moyenne comme ligne
  ax.boxplot(data, whis=1.5)                   Facteur des moustaches (défaut 1.5)
  ax.boxplot(data, whis=(5, 95))               Moustaches aux percentiles
  ax.boxplot(data, widths=0.7)                 Largeur des boîtes
  ax.boxplot(data, labels=["A","B","C"])       Étiquettes des boîtes
  ax.boxplot(data, positions=[1,3,5])          Positions des boîtes
  ax.boxplot(data, sym="r+")                   Style des valeurs aberrantes
  ax.boxplot(data, medianprops={"color":"red"}) Style de la médiane
  ax.boxplot(data, boxprops={"color":"blue"})   Style des boîtes
  ax.boxplot(data, whiskerprops={"linestyle":"--"}) Style des moustaches
  ax.boxplot(data, flierprops={"marker":"o"})   Style des aberrants
  ax.violinplot(data)                          Diagramme en violon
  ax.violinplot(data, showmedians=True)        Avec médiane
  ax.violinplot(data, showmeans=True)          Avec moyenne
  ax.violinplot(data, showextrema=True)        Avec extrêmes
  ax.violinplot(data, vert=False)              Violons horizontaux
  ax.violinplot(data, positions=[1,2,3])       Positions

── GRAPHIQUES D'ERREUR ───────────────────────────────────────────────────────────
  ax.errorbar(x, y, yerr=err)                  Barres d'erreur verticales
  ax.errorbar(x, y, xerr=err)                  Barres d'erreur horizontales
  ax.errorbar(x, y, yerr=[lower, upper])       Barres asymétriques


                                                                                     bible_matplotlib — page 4/15

 ax.errorbar(x, y, yerr=err, fmt="o-")         Avec format de courbe
 ax.errorbar(x, y, yerr=err, capsize=5)        Taille des embouts
 ax.errorbar(x, y, yerr=err, capthick=2)       Épaisseur des embouts
 ax.errorbar(x, y, yerr=err, ecolor="red")     Couleur des barres d'erreur
 ax.errorbar(x, y, yerr=err, elinewidth=1.5)   Épaisseur des barres d'erreur
 ax.errorbar(x, y, yerr=err, barsabove=True)   Barres au-dessus des symboles

── ZONES REMPLIES ────────────────────────────────────────────────────────────────
  ax.fill_between(x, y1, y2)                   Remplit entre deux courbes
  ax.fill_between(x, y1, y2, color="blue")     Avec couleur
  ax.fill_between(x, y1, y2, alpha=0.3)        Avec transparence
  ax.fill_between(x, y1, y2, where=condition) Remplissage conditionnel
  ax.fill_between(x, y1, y2, interpolate=True) Interpolation aux intersections
  ax.fill_between(x, y1, y2, label="IC 95%")   Étiquette légende
  ax.fill_betweenx(y, x1, x2)                  Remplit entre deux courbes (axe Y)
  ax.fill(x, y, color="green", alpha=0.5)       Remplit un polygone fermé

── GRAPHIQUES EN CAMEMBERT ───────────────────────────────────────────────────────
  ax.pie(valeurs)                              Camembert simple
  ax.pie(valeurs, labels=étiquettes)           Avec étiquettes
  ax.pie(valeurs, autopct="%1.1f%%")           Pourcentages sur les parts
  ax.pie(valeurs, autopct="%1.0f%%")           Pourcentages sans décimale
  ax.pie(valeurs, explode=[0.1,0,0,0])         Détache une part
  ax.pie(valeurs, colors=["r","g","b","y"])    Couleurs personnalisées
  ax.pie(valeurs, shadow=True)                 Ombre
  ax.pie(valeurs, startangle=90)               Angle de départ
  ax.pie(valeurs, counterclock=False)          Sens horaire
  ax.pie(valeurs, wedgeprops={"edgecolor":"w"}) Style des parts
  ax.pie(valeurs, textprops={"fontsize":12})   Style du texte
  ax.pie(valeurs, radius=1.2)                  Rayon du camembert
  ax.pie(valeurs, normalize=True)              Normalise les valeurs
  ax.pie(valeurs, pctdistance=0.85)            Distance des pourcentages au centre
  ax.pie(valeurs, labeldistance=1.1)           Distance des étiquettes au centre

── GRAPHIQUES SPÉCIAUX ───────────────────────────────────────────────────────────
  ax.stem(x, y)                                Graphique en bâtons
  ax.stem(x, y, linefmt="b-")                 Format des tiges
  ax.stem(x, y, markerfmt="bo")               Format des marqueurs
  ax.stem(x, y, basefmt="r-")                 Format de la ligne de base
  ax.step(x, y)                                Graphique en escalier
  ax.step(x, y, where="pre")                   Marche avant le point
  ax.step(x, y, where="post")                  Marche après le point
  ax.step(x, y, where="mid")                   Marche au milieu
  ax.eventplot(positions)                       Événements discrets
  ax.eventplot(positions, orientation="vertical")   Vertical
  ax.eventplot(positions, colors=couleurs)      Couleurs par événement
  ax.broken_barh([(0,5),(10,3)], (5,2))        Barres discontinues
  ax.hexbin(x, y)                              Graphique hexagonal
  ax.hexbin(x, y, gridsize=30)                 Taille de la grille
  ax.hexbin(x, y, cmap="Blues")               Colormap
  ax.hexbin(x, y, C=valeurs, reduce_C_function=np.mean) Valeurs agrégées
  ax.hexbin(x, y, bins="log")                  Échelle log
  ax.quiver(X, Y, U, V)                        Champ de vecteurs
  ax.quiver(X, Y, U, V, scale=1)              Échelle des vecteurs
  ax.quiver(X, Y, U, V, color="red")           Couleur
  ax.streamplot(X, Y, U, V)                   Lignes de flux
  ax.streamplot(X, Y, U, V, density=1.5)      Densité des lignes
  ax.streamplot(X, Y, U, V, color=V)          Couleur selon vitesse
  ax.contour(X, Y, Z)                          Courbes de niveau
  ax.contour(X, Y, Z, levels=10)              Nombre de niveaux
  ax.contour(X, Y, Z, levels=[0,1,2,5])       Niveaux explicites
  ax.contour(X, Y, Z, cmap="viridis")         Colormap
  ax.contourf(X, Y, Z)                         Courbes de niveau remplies
  ax.contourf(X, Y, Z, levels=20)             Avec remplissage
  ax.imshow(image)                             Affiche une image/matrice
  ax.imshow(image, cmap="gray")               En niveaux de gris
  ax.imshow(image, interpolation="nearest")    Sans interpolation
  ax.imshow(image, aspect="equal")             Rapport d'aspect
  ax.imshow(image, origin="upper")             Origine en haut (défaut images)
  ax.imshow(image, origin="lower")             Origine en bas (maths)
  ax.imshow(image, extent=[x0,x1,y0,y1])      Étendue des axes
  ax.imshow(image, vmin=0, vmax=1)             Plage de couleur
  ax.pcolor(X, Y, Z)                           Pseudo-couleur
  ax.pcolormesh(X, Y, Z)                       Pseudo-couleur optimisée
  ax.pcolormesh(X, Y, Z, cmap="RdBu")         Colormap divergente


                                                                                     bible_matplotlib — page 5/15

   ax.pcolormesh(X, Y, Z, shading="auto")       Shading automatique
   ax.matshow(matrice)                           Affiche une matrice numérique
   ax.spy(matrice_creuse)                        Matrice creuse (positions non-nulles)
   ax.barbs(X, Y, U, V)                          Girouettes météo
   ax.cohere(x, y)                               Cohérence entre deux signaux
   ax.csd(x, y)                                  Densité spectrale croisée
   ax.psd(x)                                     Densité spectrale de puissance
   ax.specgram(x, Fs=1000)                       Spectrogramme
   ax.acorr(x)                                   Autocorrélation
   ax.xcorr(x, y)                                Corrélation croisée
   ax.magnitude_spectrum(x)                      Spectre de magnitude

 EXEMPLES      :
   fig, ax = plt.subplots(figsize=(10, 6))
   ax.plot(x, y, "b-o", lw=2, ms=8, label="Mesures")
   ax.fill_between(x, y-err, y+err, alpha=0.2, label="IC 95%")
   ax.legend()
   plt.tight_layout()

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [ax] Axes, titres, étiquettes — set_*, xlabel, ylabel, title
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Configure les axes, ajoute des titres et étiquettes
  POURQUOI     : Rendre les graphiques lisibles et informatifs.
  CONTEXTE     : Finition de tout graphique pour présentation ou publication.

 ── TITRES ET ÉTIQUETTES ──────────────────────────────────────────────────────────
   ax.set_title("Titre")                        Titre du graphique
   ax.set_title("Titre", fontsize=16)           Taille de police
   ax.set_title("Titre", fontweight="bold")     Gras
   ax.set_title("Titre", fontstyle="italic")    Italique
   ax.set_title("Titre", color="navy")          Couleur
   ax.set_title("Titre", pad=20)                Espace entre titre et graphique
   ax.set_title("Titre", loc="left")            Position : left, center, right
   ax.set_title("Titre $\mu$ = 5")              Avec formule LaTeX
   ax.set_xlabel("Axe X")                       Étiquette axe X
   ax.set_xlabel("Axe X", fontsize=14)          Avec taille de police
   ax.set_xlabel("Axe X", labelpad=10)          Espace étiquette ↔ axe
   ax.set_ylabel("Axe Y")                       Étiquette axe Y
   ax.set_ylabel("Axe Y", rotation=0)           Étiquette horizontale
   ax.set_ylabel("Axe Y", labelpad=15)          Espace étiquette ↔ axe
   # Méthode raccourci pour tout définir en une fois
   ax.set(title="Titre", xlabel="X", ylabel="Y", xlim=(0,10), ylim=(-1,1))

 ── LIMITES DES AXES ──────────────────────────────────────────────────────────────
   ax.set_xlim(0, 10)                           Limites de l'axe X
   ax.set_xlim(left=0)                          Seulement la borne gauche
   ax.set_xlim(right=10)                        Seulement la borne droite
   ax.set_ylim(-1, 1)                           Limites de l'axe Y
   ax.set_ylim(bottom=0)                        Seulement la borne inférieure
   ax.get_xlim()                                Retourne les limites X actuelles
   ax.get_ylim()                                Retourne les limites Y actuelles
   ax.autoscale()                               Ajuste automatiquement les limites
   ax.autoscale(axis="x")                       Seulement l'axe X
   ax.autoscale(tight=True)                     Ajustement au plus proche
   ax.margins(0.1)                              Marges proportionnelles
   ax.margins(x=0.05, y=0.1)                   Marges différentes par axe
   ax.relim()                                   Recalcule les limites depuis les données
   ax.set_xbound(lower=0, upper=10)             Borne sans modifier l'autoscale
   ax.invert_xaxis()                            Inverse l'axe X
   ax.invert_yaxis()                            Inverse l'axe Y
   ax.xaxis_inverted()                          Vrai si l'axe X est inversé

 ── ÉCHELLES ──────────────────────────────────────────────────────────────────────
   ax.set_xscale("linear")                      Échelle linéaire (défaut)
   ax.set_xscale("log")                         Échelle logarithmique
   ax.set_xscale("log", base=2)                 Log base 2
   ax.set_xscale("symlog")                      Log symétrique (valeurs neg.)
   ax.set_xscale("symlog", linthresh=0.01)      Seuil linéaire pour symlog
   ax.set_xscale("logit")                       Échelle logit
   ax.set_xscale("function", functions=(f,g))   Échelle personnalisée
   ax.set_yscale("log")                         Axe Y logarithmique
   ax.set_aspect("equal")                       Rapport d'aspect 1:1
   ax.set_aspect("auto")                        Rapport d'aspect automatique
   ax.set_aspect(2.0)                           Rapport d'aspect numérique


                                                                                           bible_matplotlib — page 6/15

 ax.set_aspect("equal", adjustable="box")     Ajuste la boîte
 ax.set_aspect("equal", adjustable="datalim") Ajuste les données

── TICKS (GRADUATIONS) ───────────────────────────────────────────────────────────
  ax.set_xticks([0, 1, 2, 3])                  Positions des ticks X
  ax.set_xticks(np.arange(0, 10, 0.5))         Ticks réguliers
  ax.set_xticklabels(["A","B","C"])            Étiquettes des ticks X
  ax.set_xticklabels(étiquettes, rotation=45) Étiquettes tournées
  ax.set_xticklabels(étiquettes, ha="right")   Alignement horizontal
  ax.set_xticklabels(étiquettes, fontsize=10) Taille de police
  ax.set_yticks([0, 0.5, 1.0])                 Positions des ticks Y
  ax.set_yticklabels([])                        Supprime les étiquettes Y
  ax.tick_params(axis="x", rotation=45)        Rotation des ticks
  ax.tick_params(axis="both", labelsize=10)    Taille des étiquettes
  ax.tick_params(axis="x", direction="in")     Ticks vers l'intérieur
  ax.tick_params(axis="x", direction="out")    Ticks vers l'extérieur (défaut)
  ax.tick_params(axis="x", length=5)           Longueur des ticks
  ax.tick_params(axis="x", width=1.5)          Épaisseur des ticks
  ax.tick_params(axis="x", color="red")        Couleur des ticks
  ax.tick_params(axis="x", pad=8)              Espace ticks ↔ étiquettes
  ax.tick_params(top=True, right=True)         Ticks sur les 4 côtés
  ax.tick_params(which="minor", length=3)      Style des ticks mineurs
  ax.minorticks_on()                           Active les ticks mineurs
  ax.minorticks_off()                          Désactive les ticks mineurs
  # Via le module ticker (contrôle avancé)
  ax.xaxis.set_major_locator(ticker.MultipleLocator(5))    Ticks tous les 5
  ax.xaxis.set_major_locator(ticker.MaxNLocator(10))       Max 10 ticks
  ax.xaxis.set_major_locator(ticker.LogLocator())          Ticks log
  ax.xaxis.set_major_locator(ticker.AutoLocator())         Automatique
  ax.xaxis.set_major_locator(ticker.FixedLocator([1,3,5])) Positions fixes
  ax.xaxis.set_major_locator(ticker.NullLocator())         Aucun tick
  ax.xaxis.set_minor_locator(ticker.AutoMinorLocator())    Ticks mineurs auto
  ax.xaxis.set_minor_locator(ticker.MultipleLocator(1))    Ticks mineurs tous les 1
  ax.xaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f")) Format printf
  ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x,p: f"{x:.1f}€"))
  ax.xaxis.set_major_formatter(ticker.PercentFormatter(xmax=1))    Pourcentages
  ax.xaxis.set_major_formatter(ticker.ScalarFormatter()) Scalaire standard
  ax.xaxis.set_major_formatter(ticker.NullFormatter())    Supprime étiquettes
  ax.xaxis.set_major_formatter(mpl.dates.DateFormatter("%d/%m")) Dates
  plt.xticks(rotation=45, ha="right")          Via pyplot (axes courant)
  plt.yticks(fontsize=10)                      Via pyplot

── GRILLE ────────────────────────────────────────────────────────────────────────
  ax.grid(True)                                Active la grille
  ax.grid(False)                               Désactive la grille
  ax.grid(axis="x")                            Grille verticale seulement
  ax.grid(axis="y")                            Grille horizontale seulement
  ax.grid(color="gray")                        Couleur de la grille
  ax.grid(linestyle="--")                      Style de ligne
  ax.grid(linewidth=0.5)                       Épaisseur de ligne
  ax.grid(alpha=0.5)                           Transparence
  ax.grid(which="major")                       Grille sur les ticks majeurs
  ax.grid(which="minor")                       Grille sur les ticks mineurs
  ax.grid(which="both")                        Grille sur tous les ticks
  ax.grid(zorder=0)                            Ordre (mettre derrière les données)

── SPINES (BORDURES DES AXES) ────────────────────────────────────────────────────
  ax.spines["top"].set_visible(False)          Supprime le bord supérieur
  ax.spines["right"].set_visible(False)        Supprime le bord droit
  ax.spines["bottom"].set_visible(True)        Affiche le bord inférieur
  ax.spines["left"].set_color("red")           Couleur du bord gauche
  ax.spines["bottom"].set_linewidth(2)         Épaisseur du bord
  ax.spines["left"].set_linestyle("--")        Style de ligne
  ax.spines["left"].set_position(("outward",10)) Déplace le bord vers l'extérieur
  ax.spines["bottom"].set_bounds(0, 10)        Borne le bord aux données
  for spine in ax.spines.values():             Tous les bords
      spine.set_visible(False)

EXEMPLES     :
  ax.set_title("Évolution mensuelle", fontsize=16, fontweight="bold", pad=15)
  ax.set_xlabel("Mois", fontsize=13)
  ax.set_ylabel("Ventes (k€)", fontsize=13)
  ax.set_xlim(0, 12)
  ax.set_ylim(bottom=0)
  ax.tick_params(axis="x", rotation=45)


                                                                                      bible_matplotlib — page 7/15

   ax.spines["top"].set_visible(False)
   ax.spines["right"].set_visible(False)
   ax.grid(axis="y", alpha=0.4)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [ax] Légende — legend, get_legend_handles_labels
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Ajoute et configure la légende d'un graphique
  POURQUOI     : Identifier les différentes séries ou éléments du graphique.
  CONTEXTE     : Graphiques multi-séries, comparaisons.

 FONCTIONS PRINCIPALES :
   ax.legend()                                  Légende automatique (depuis labels)
   ax.legend(loc="upper right")                 Position prédéfinie
   ax.legend(loc="upper left")                  En haut à gauche
   ax.legend(loc="lower right")                 En bas à droite
   ax.legend(loc="center")                      Centré
   ax.legend(loc="best")                        Meilleure position auto
   ax.legend(loc=(0.7, 0.2))                    Position manuelle (x, y) relatives
   ax.legend(bbox_to_anchor=(1, 1))             Ancrage hors du graphique
   ax.legend(bbox_to_anchor=(0.5, -0.1),        En dessous, centré
             loc="upper center")
   ax.legend(ncols=2)                           Légende sur 2 colonnes
   ax.legend(ncols=3, columnspacing=1.0)        Espacement entre colonnes
   ax.legend(fontsize=12)                       Taille de police
   ax.legend(title="Séries")                    Titre de la légende
   ax.legend(title="Séries", title_fontsize=13) Avec taille du titre
   ax.legend(frameon=True)                      Avec cadre (défaut)
   ax.legend(frameon=False)                     Sans cadre
   ax.legend(framealpha=0.8)                    Transparence du cadre
   ax.legend(facecolor="white")                 Couleur de fond
   ax.legend(edgecolor="gray")                  Couleur du bord du cadre
   ax.legend(shadow=True)                       Ombre
   ax.legend(fancybox=True)                     Bords arrondis
   ax.legend(markerscale=1.5)                   Taille des symboles dans la légende
   ax.legend(handlelength=2.0)                  Longueur des lignes de symbole
   ax.legend(handleheight=1.0)                  Hauteur des symboles
   ax.legend(handletextpad=0.5)                 Espace symbole ↔ texte
   ax.legend(labelspacing=0.5)                  Espace entre les entrées
   ax.legend(borderpad=1.0)                     Rembourrage intérieur
   ax.legend(reverse=True)                      Inverser l'ordre des entrées
   ax.legend(handles=[line1,line2],             Handles et labels manuels
             labels=["A","B"])
   ax.legend(handles, labels)                   Depuis get_legend_handles_labels
   handles, labels = ax.get_legend_handles_labels() Récupère les éléments
   leg = ax.legend()                            Retourne l'objet Legend
   leg.get_frame().set_alpha(0.5)               Modifie le cadre a posteriori
   leg.set_title("Titre")                       Modifie le titre a posteriori
   plt.legend()                                 Via pyplot (axes courant)
   # Légende avec éléments personnalisés
   from matplotlib.lines import Line2D
   custom = [Line2D([0],[0], color="r", lw=2, label="Rouge")]
   ax.legend(handles=custom)
   # Légende multi-axes (sur la figure)
   fig.legend(loc="upper right", bbox_to_anchor=(1,1),
               bbox_transform=ax.transAxes)
 EXEMPLES      :
   ax.legend(loc="upper left", fontsize=11, framealpha=0.9,
             ncols=2, title="Régions")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [ax] Texte et annotations — text, annotate, axvline, axhline
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Ajoute du texte, des flèches et des lignes de référence
  POURQUOI     : Mettre en valeur des points, expliquer des valeurs, ajouter du contexte.
  CONTEXTE     : Mise en forme finale, présentations, rapports.

 ── TEXTE ─────────────────────────────────────────────────────────────────────────
   ax.text(x, y, "Texte")                       Texte à la position (x, y)
   ax.text(x, y, "Texte", fontsize=12)          Taille de police
   ax.text(x, y, "Texte", color="red")          Couleur
   ax.text(x, y, "Texte", fontweight="bold")    Gras
   ax.text(x, y, "Texte", fontstyle="italic")   Italique
   ax.text(x, y, "Texte", ha="center")          Alignement horizontal
   ax.text(x, y, "Texte", ha="left")            Alignement gauche


                                                                                            bible_matplotlib — page 8/15

 ax.text(x, y, "Texte", ha="right")           Alignement droit
 ax.text(x, y, "Texte", va="center")          Alignement vertical
 ax.text(x, y, "Texte", va="top")             En haut
 ax.text(x, y, "Texte", va="bottom")          En bas
 ax.text(x, y, "Texte", rotation=45)          Rotation du texte
 ax.text(x, y, "Texte", alpha=0.5)            Transparence
 ax.text(x, y, "Texte", zorder=5)             Ordre de superposition
 ax.text(x, y, r"$\mu = \bar{x}$")            Formule LaTeX
 ax.text(x, y, "Texte",                        Avec boîte
         bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))
 ax.text(x, y, "Texte",
         transform=ax.transAxes)              Coordonnées relatives (0-1)
 ax.text(0.5, 0.95, "Titre",                   Texte en coordonnées d'axes
         transform=ax.transAxes, ha="center", va="top")
 fig.text(x, y, "Texte figure")               Texte en coordonnées de figure

── ANNOTATIONS ───────────────────────────────────────────────────────────────────
  ax.annotate("Label", xy=(x, y))               Annotation sans flèche
  ax.annotate("Label", xy=(x,y),                Annotation avec flèche
              xytext=(xt,yt),
              arrowprops=dict(arrowstyle="->"))
  ax.annotate("Label", xy=(x,y), xytext=(xt,yt),
              arrowprops=dict(arrowstyle="->", color="red"))
  ax.annotate("Label", xy=(x,y), xytext=(xt,yt),
              arrowprops=dict(arrowstyle="-|>", lw=2))
  ax.annotate("Label", xy=(x,y), xytext=(xt,yt),
              arrowprops=dict(arrowstyle="fancy",
                               facecolor="black"))
  ax.annotate("Label", xy=(x,y),
              xycoords="data",                  Coord. depuis les données (défaut)
              xytext=(0.5, 0.95),
              textcoords="axes fraction")       Coord. texte relatives
  ax.annotate("Label", xy=(x,y), xytext=(xt,yt),
              fontsize=12, ha="center",
              bbox=dict(boxstyle="round4", fc="w"))
  ax.annotate("", xy=(x2,y2), xytext=(x1,y1), Flèche sans texte
              arrowprops=dict(arrowstyle="<->"))
  # Styles de flèche : "-", "->", "<-", "<->", "-|>", "<|-|>", "fancy", "wedge"

── LIGNES DE RÉFÉRENCE ───────────────────────────────────────────────────────────
  ax.axhline(y=0)                              Ligne horizontale à y=0
  ax.axhline(y=0, color="r", linestyle="--")   Avec style
  ax.axhline(y=0, xmin=0.2, xmax=0.8)         Partielle (fractions 0-1)
  ax.axhline(y=0, linewidth=2, alpha=0.7)      Épaisseur et transparence
  ax.axvline(x=0)                              Ligne verticale à x=0
  ax.axvline(x=5, color="g", linestyle=":")    Avec style
  ax.axvline(x=5, ymin=0.1, ymax=0.9)         Partielle
  ax.axhspan(ymin=0, ymax=1)                   Zone horizontale colorée
  ax.axhspan(ymin=0, ymax=1, alpha=0.2,        Zone avec style
             facecolor="green")
  ax.axvspan(xmin=0, xmax=1)                   Zone verticale colorée
  ax.axvspan(xmin=2, xmax=4, alpha=0.2,
             facecolor="red", label="Zone")    Zone avec légende
  ax.axline((x1,y1), (x2,y2))                  Droite passant par 2 points
  ax.axline((x,y), slope=m)                    Droite par point et pente
  ax.axline((x,y), slope=m, color="r")         Avec style

── FORMES GÉOMÉTRIQUES ───────────────────────────────────────────────────────────
  from matplotlib.patches import Rectangle, Circle, Ellipse, Polygon, FancyArrow
  rect = Rectangle((x,y), width, height, fc="blue", ec="black", alpha=0.3)
  ax.add_patch(rect)
  circ = Circle((cx,cy), radius=r, fc="red", ec="black")
  ax.add_patch(circ)
  ell = Ellipse((cx,cy), width=w, height=h, angle=45, fc="green")
  ax.add_patch(ell)
  poly = Polygon([[x1,y1],[x2,y2],[x3,y3]], fc="yellow", ec="black")
  ax.add_patch(poly)
  arrow = FancyArrow(x, y, dx, dy, width=0.05, fc="purple")
  ax.add_patch(arrow)

EXEMPLES     :
  ax.axhline(y=df["montant"].mean(), color="r", linestyle="--",
             label=f"Moyenne = {df['montant'].mean():.1f}")
  ax.annotate("Pic max", xy=(x_max, y_max), xytext=(x_max+1, y_max*0.9),
               arrowprops=dict(arrowstyle="->", color="black"),


                                                                                     bible_matplotlib — page 9/15

               fontsize=11, ha="center")
   ax.text(0.02, 0.98, "n = 1234", transform=ax.transAxes,
           va="top", ha="left", fontsize=10)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [plt/ax] Couleurs, colormaps et styles visuels
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Gestion des couleurs, palettes et styles visuels
  POURQUOI     : Rendre les graphiques clairs, esthétiques et accessibles.
  CONTEXTE     : Cohérence visuelle, accessibilité, publications.

 ── SPÉCIFICATION DES COULEURS ────────────────────────────────────────────────────
   "blue"                                       Couleur nommée CSS
   "steelblue"                                  Couleur nommée avancée
   "#2ecc71"                                    Hexadécimal RGB
   "#2ecc7180"                                  Hexadécimal RGBA
   (0.2, 0.8, 0.4)                              Tuple RGB (0-1)
   (0.2, 0.8, 0.4, 0.5)                         Tuple RGBA (0-1)
   "C0", "C1", ..., "C9"                        Couleurs du cycle courant
   "tab:blue", "tab:orange", "tab:green"        Palette Tableau
   "0.5"                                        Niveau de gris (0=noir, 1=blanc)
   mcolors.to_rgba("steelblue")                Convertit en RGBA
   mcolors.to_hex("steelblue")                 Convertit en hex
   mcolors.CSS4_COLORS                          Dict de toutes les couleurs CSS4
   mcolors.TABLEAU_COLORS                       Dict des couleurs Tableau

 ── CYCLES DE COULEURS ────────────────────────────────────────────────────────────
   mpl.rcParams["axes.prop_cycle"]              Cycle actuel
   from cycler import cycler
   mpl.rcParams["axes.prop_cycle"] = cycler(color=["r","g","b"])
   ax.set_prop_cycle(color=["r","g","b"])       Cycle pour cet axes

 ── COLORMAPS ─────────────────────────────────────────────────────────────────────
   # Séquentielles
   "viridis"                                     Bleu → jaune (perceptuellement uniforme)
   "plasma"                                      Violet → jaune
   "magma"                                       Noir → blanc
   "inferno"                                     Noir → jaune
   "cividis"                                     Accessible daltoniens
   "Blues", "Greens", "Reds", "Greys"            Monochromes
   "YlOrRd", "YlGnBu", "PuBuGn"                Multi-couleurs séquentielles
   # Divergentes
   "RdBu", "RdYlGn", "PiYG", "BrBG"            Divergentes symétriques
   "coolwarm", "seismic", "bwr"                  Bleu-blanc-rouge
   # Cycliques
   "hsv", "twilight", "twilight_shifted"         Cycliques
   # Qualitatives
   "Set1", "Set2", "Set3", "tab10", "tab20"      Qualitatives
   "Pastel1", "Pastel2", "Paired", "Accent"      Pastels
   # Inverser une colormap
   "viridis_r"                                   Version inversée de viridis
   cm.get_cmap("viridis")                        Objet colormap
   cm.get_cmap("viridis", 10)                    Avec N couleurs discrètes
   cm.viridis(0.5)                               Couleur RGBA au niveau 0.5
   mpl.colormaps["viridis"]                      Accès dict aux colormaps
   plt.colormaps()                               Liste toutes les colormaps
   # Normalisation pour colormaps
   norm = mpl.colors.Normalize(vmin=0, vmax=100)     Normalisation linéaire
   norm = mpl.colors.LogNorm(vmin=1, vmax=1000)      Normalisation log
   norm = mpl.colors.TwoSlopeNorm(vcenter=0,         Normalisation bilatérale
                                    vmin=-10, vmax=20)
   norm = mpl.colors.BoundaryNorm([0,1,5,10], 4)     Normalisation par seuils

 ── COLORBAR ──────────────────────────────────────────────────────────────────────
   plt.colorbar(im)                             Colorbar depuis un mappable
   plt.colorbar(im, ax=ax)                      Attachée à un axes
   plt.colorbar(im, ax=ax, label="Valeur")      Avec étiquette
   plt.colorbar(im, ax=ax, orientation="horizontal") Horizontale
   plt.colorbar(im, ax=ax, shrink=0.8)          Taille réduite (80%)
   plt.colorbar(im, ax=ax, aspect=20)           Rapport d'aspect
   plt.colorbar(im, ax=ax, pad=0.05)            Espace axes ↔ colorbar
   plt.colorbar(im, ax=ax, fraction=0.046)      Fraction de la taille de l'axes
   plt.colorbar(im, ax=ax, ticks=[0,50,100])    Ticks personnalisés
   plt.colorbar(im, ax=ax, format="%.1f")       Format des étiquettes
   plt.colorbar(im, ax=ax, extend="max")        Flèche au-delà du max


                                                                                            bible_matplotlib — page 10/15

   plt.colorbar(im, ax=ax, extend="both")       Flèches au-delà des deux bornes
   cbar = plt.colorbar(im, ax=ax)               Objet colorbar
   cbar.set_label("Température", fontsize=12)   Étiquette a posteriori
   cbar.set_ticks([0,50,100])                   Ticks a posteriori
   cbar.ax.tick_params(labelsize=10)            Taille des ticks

 EXEMPLES     :
   sc = ax.scatter(x, y, c=z, cmap="RdBu", vmin=-3, vmax=3, s=50)
   cbar = plt.colorbar(sc, ax=ax, label="Valeur Z")
   cbar.set_ticks([-3, -1, 0, 1, 3])

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [plt] Sauvegarde — savefig
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Sauvegarde la figure dans différents formats
  POURQUOI     : Exporter les graphiques pour rapports, publications, présentations.
  CONTEXTE     : Finalisation d'un graphique, automatisation de rapports.

 FONCTIONS PRINCIPALES :
   plt.savefig("figure.png")                    Sauvegarde en PNG
   plt.savefig("figure.pdf")                    Sauvegarde en PDF (vectoriel)
   plt.savefig("figure.svg")                    Sauvegarde en SVG (vectoriel)
   plt.savefig("figure.eps")                    Sauvegarde en EPS (vectoriel)
   plt.savefig("figure.jpg")                    Sauvegarde en JPEG
   plt.savefig("figure.tiff")                   Sauvegarde en TIFF
   plt.savefig("figure.webp")                   Sauvegarde en WebP
   plt.savefig("fig.png", dpi=150)              Résolution 150 DPI
   plt.savefig("fig.png", dpi=300)              Haute résolution (publications)
   plt.savefig("fig.png", dpi=72)               Résolution web
   plt.savefig("fig.png", bbox_inches="tight") Recadrage auto (supprime les marges)
   plt.savefig("fig.png", bbox_inches="tight", pad_inches=0.1) Avec marge
   plt.savefig("fig.png", facecolor="white")    Fond blanc explicite
   plt.savefig("fig.png", facecolor="none")     Fond transparent
   plt.savefig("fig.png", edgecolor="none")     Sans bord
   plt.savefig("fig.png", transparent=True)     Arrière-plan transparent (PNG)
   plt.savefig("fig.pdf", bbox_inches="tight") PDF sans marges excessives
   plt.savefig("fig.pdf", metadata={"Author":"moi"}) Métadonnées PDF
   plt.savefig(buffer, format="png")            Sauvegarde dans un buffer
   plt.savefig(buffer, format="svg")            Buffer SVG
   fig.savefig("fig.png", dpi=150)              Méthode de la Figure
   # Sauvegarde dans un buffer mémoire (utile pour web)
   import io
   buf = io.BytesIO()
   plt.savefig(buf, format="png", bbox_inches="tight")
   buf.seek(0)

 FORMATS ET USAGES :
   PNG    → Web, présentations (raster, fond transparent possible)
   PDF    → Publications scientifiques (vectoriel, texte sélectionnable)
   SVG    → Web interactif, édition Inkscape (vectoriel)
   EPS    → LaTeX, anciens systèmes d'impression (vectoriel)
   JPEG   → Photos, lorsque la taille du fichier est prioritaire
   TIFF   → Impression haute qualité, archivage
   WebP   → Web moderne, bonne compression

 EXEMPLES     :
   plt.tight_layout()
   plt.savefig("rapport_mensuel.pdf", dpi=300, bbox_inches="tight", facecolor="white")
   plt.savefig("aperçu_web.png", dpi=100, bbox_inches="tight", transparent=False)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [ax] Axes secondaires et axes jumeaux — twinx, twiny, inset_axes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Crée des axes supplémentaires partageant une échelle
  POURQUOI     : Superposer deux séries avec des unités ou des échelles différentes.
  CONTEXTE     : Graphiques météo, finance, comparaisons multi-variables.

 FONCTIONS PRINCIPALES :
   ax2 = ax.twinx()                             Double axe Y (partage X)
   ax2 = ax.twiny()                             Double axe X (partage Y)
   ax.twinx()                                   Retourne le nouvel axes
   # Axes superposés
   ax1.plot(x, y1, color="blue")
   ax2 = ax1.twinx()
   ax2.plot(x, y2, color="red")


                                                                                         bible_matplotlib — page 11/15

   ax2.set_ylabel("Axe Y secondaire", color="red")
   ax2.tick_params(axis="y", labelcolor="red")
   # Axes insérés
   from mpl_toolkits.axes_grid1.inset_locator import inset_axes
   axins = inset_axes(ax, width="40%", height="30%", loc="upper right")
   axins = inset_axes(ax, width=2.0, height=1.5, loc="lower left")
   axins = ax.inset_axes([0.6, 0.1, 0.35, 0.35]) Via coordonnées relatives
   axins.plot(x_zoom, y_zoom)
   ax.indicate_inset_zoom(axins, edgecolor="black") Lien avec rectangle de zoom
   # Axe secondaire (méthode moderne)
   secax = ax.secondary_xaxis("top")            Axe X secondaire en haut
   secax = ax.secondary_xaxis("bottom")         Axe X secondaire en bas
   secax = ax.secondary_yaxis("right")           Axe Y secondaire à droite
   secax = ax.secondary_yaxis("left")            Axe Y secondaire à gauche
   secax = ax.secondary_xaxis("top",            Avec transformation
                               functions=(f_forward, f_inverse))
   secax.set_xlabel("Degrés Celsius")
 EXEMPLES     :
   fig, ax1 = plt.subplots()
   ax1.bar(x, volume, color="steelblue", alpha=0.7, label="Volume")
   ax2 = ax1.twinx()
   ax2.plot(x, prix, color="red", lw=2, label="Prix")
   ax1.set_ylabel("Volume", color="steelblue")
   ax2.set_ylabel("Prix (€)", color="red")

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [ax] Graphiques 3D — mpl_toolkits.mplot3d
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Graphiques en trois dimensions
  POURQUOI     : Visualiser des données à trois variables ou des surfaces.
  CONTEXTE     : Mathématiques, sciences, optimisation, exploration de données.

 SETUP :
   from mpl_toolkits.mplot3d import Axes3D
   fig = plt.figure()
   ax = fig.add_subplot(projection="3d")        Axes 3D
   ax = plt.axes(projection="3d")               Via pyplot
   fig, ax = plt.subplots(subplot_kw={"projection": "3d"})

 FONCTIONS PRINCIPALES :
   ax.plot3D(x, y, z)                           Courbe 3D
   ax.plot3D(x, y, z, "r-o")                   Avec style
   ax.scatter3D(x, y, z)                        Nuage de points 3D
   ax.scatter3D(x, y, z, c=couleurs, cmap="viridis") Couleur variable
   ax.scatter3D(x, y, z, s=tailles)             Taille variable
   ax.bar3d(x, y, z, dx, dy, dz)               Barres 3D
   ax.bar3d(x, y, z, dx, dy, dz, color="blue") Avec couleur
   ax.plot_surface(X, Y, Z)                     Surface 3D
   ax.plot_surface(X, Y, Z, cmap="viridis")    Avec colormap
   ax.plot_surface(X, Y, Z, alpha=0.7)          Avec transparence
   ax.plot_surface(X, Y, Z, rstride=1, cstride=1) Résolution de la surface
   ax.plot_wireframe(X, Y, Z)                   Surface en fil de fer
   ax.plot_wireframe(X, Y, Z, color="black", linewidth=0.5)
   ax.contour3D(X, Y, Z, 50)                   Contours 3D (50 niveaux)
   ax.contourf(X, Y, Z, zdir="z", offset=-1)   Contour projeté sur plan Z
   ax.quiver3D(X, Y, Z, U, V, W)               Champ de vecteurs 3D
   ax.set_xlabel("X"), ax.set_ylabel("Y"), ax.set_zlabel("Z")
   ax.set_xlim(0,10), ax.set_ylim(0,10), ax.set_zlim(0,10)
   ax.set_title("Surface 3D")
   ax.view_init(elev=30, azim=45)               Angle de vue (élévation, azimut)
   ax.view_init(elev=90, azim=0)                Vue de dessus
   ax.dist = 10                                 Distance de la caméra
   ax.set_box_aspect([1,1,0.5])                 Rapport d'aspect 3D
   ax.grid(True)                                Grille 3D
 EXEMPLES     :
   fig = plt.figure(figsize=(10, 7))
   ax = fig.add_subplot(projection="3d")
   X, Y = np.meshgrid(np.linspace(-5,5,50), np.linspace(-5,5,50))
   Z = np.sin(np.sqrt(X**2 + Y**2))
   surf = ax.plot_surface(X, Y, Z, cmap="viridis", alpha=0.8)
   fig.colorbar(surf, ax=ax, shrink=0.5)
   ax.view_init(elev=25, azim=135)

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [ax] Graphiques polaires — projection="polar"


                                                                                         bible_matplotlib — page 12/15

└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Graphiques en coordonnées polaires
  POURQUOI     : Données angulaires, roses des vents, diagrammes radar.
  CONTEXTE     : Météorologie, navigation, analyse de données circulaires.

 SETUP :
   ax = plt.subplot(projection="polar")
   fig, ax = plt.subplots(subplot_kw={"projection": "polar"})

 FONCTIONS PRINCIPALES :
   ax.plot(theta, r)                            Courbe polaire
   ax.scatter(theta, r)                         Points en polaire
   ax.bar(theta, r)                             Barres polaires (rose des vents)
   ax.bar(theta, r, width=np.pi/6)             Largeur angulaire des barres
   ax.fill(theta, r, alpha=0.3)                 Zone remplie en polaire
   ax.set_theta_zero_location("N")              0° en haut (Nord)
   ax.set_theta_zero_location("E")              0° à droite (Est, défaut)
   ax.set_theta_direction(1)                    Sens antihoraire (défaut)
   ax.set_theta_direction(-1)                   Sens horaire
   ax.set_thetagrids(range(0,360,30))           Graduations angulaires tous les 30°
   ax.set_thetagrids(range(0,360,45),           Avec étiquettes personnalisées
                     labels=["N","NE","E","SE","S","SO","O","NO"])
   ax.set_rgrids([0.2, 0.4, 0.6, 0.8, 1.0])   Graduations radiales
   ax.set_rmax(1.0)                             Rayon maximum
   ax.set_rmin(0)                               Rayon minimum
   ax.set_rlabel_position(90)                   Position des étiquettes radiales
   ax.set_rticks([0.5, 1.0])                    Ticks radiaux
   ax.set_rlim(0, 1.5)                          Limites radiales

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [plt] Animations — FuncAnimation, ArtistAnimation
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Crée des animations à partir de figures matplotlib
  POURQUOI     : Visualiser des évolutions temporelles ou des processus dynamiques.
  CONTEXTE     : Simulations, évolutions temporelles, tutoriels visuels.

 IMPORTS :
   from matplotlib.animation import FuncAnimation, ArtistAnimation

 FONCTIONS PRINCIPALES :
   # FuncAnimation — fonction de mise à jour appelée à chaque frame
   ani = FuncAnimation(fig, update_func, frames=100)
   ani = FuncAnimation(fig, update_func, frames=range(0,100))
   ani = FuncAnimation(fig, update_func, frames=iterable)
   ani = FuncAnimation(fig, update_func, frames=100, interval=50) ms entre frames
   ani = FuncAnimation(fig, update_func, frames=100, blit=True)     Optimisé
   ani = FuncAnimation(fig, update_func, frames=100, repeat=True) Boucle
   ani = FuncAnimation(fig, update_func, frames=100, repeat_delay=1000) Pause ms
   ani = FuncAnimation(fig, update_func, init_func=init)          Fonction init
   ani = FuncAnimation(fig, update_func, fargs=(arg1, arg2))      Arguments
   # ArtistAnimation — liste de frames pré-calculées
   frames = []
   for i in range(10):
       line, = ax.plot(x, y[i])
       frames.append([line])
   ani = ArtistAnimation(fig, frames, interval=100)
   # Sauvegarde de l'animation
   ani.save("animation.gif", writer="pillow", fps=30)
   ani.save("animation.gif", writer="pillow", dpi=100)
   ani.save("animation.mp4", writer="ffmpeg", fps=30)
   ani.save("animation.mp4", writer="ffmpeg", bitrate=1800)
   ani.to_html5_video()                         Exporte en HTML5 (Jupyter)
   ani.to_jshtml()                              Exporte en JS interactif
   plt.rcParams["animation.embed_limit"] = 50 Limite taille (MB) pour embed

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [plt/ax] Tableaux dans les graphiques — table
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Insère un tableau dans une figure matplotlib
  POURQUOI     : Afficher des données chiffrées à côté du graphique.
  CONTEXTE     : Rapports, dashboards, synthèses.

 FONCTIONS PRINCIPALES :
   tab = ax.table(cellText=données, colLabels=colonnes, loc="bottom")
   tab = ax.table(cellText=données, colLabels=colonnes, loc="top")


                                                                                         bible_matplotlib — page 13/15

   tab = ax.table(cellText=données, colLabels=colonnes, loc="center")
   tab = ax.table(cellText=données, rowLabels=lignes, loc="right")
   tab = ax.table(cellText=données,
                  colLabels=colonnes,
                  cellColours=couleurs,          Couleurs des cellules
                  loc="bottom")
   tab.auto_set_font_size(False)                Désactive auto-taille
   tab.set_fontsize(10)                         Taille de police
   tab.auto_set_column_width([0,1,2,3])         Ajuste les largeurs de colonnes
   tab.scale(1, 1.5)                            Redimensionne (x, y)
   tab[(0, 0)].set_facecolor("steelblue")       Couleur d'une cellule
   tab[(0, 0)].set_text_props(color="white")    Couleur du texte d'une cellule
   plt.table(cellText=données, ...)             Via pyplot

┌────────────────────────────────────────────────────────────────────────────────────┐
│ [plt/ax] Layouts et composition — tight_layout, constrained_layout
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION : Contrôle la mise en page et l'espacement des éléments
  POURQUOI     : Éviter les superpositions de titres, étiquettes et graphiques.
  CONTEXTE     : Graphiques multi-panneaux, publications, présentations.

 FONCTIONS PRINCIPALES :
   plt.tight_layout()                           Ajuste auto les marges
   plt.tight_layout(pad=1.0)                    Rembourrage global
   plt.tight_layout(h_pad=2.0)                  Rembourrage vertical entre axes
   plt.tight_layout(w_pad=2.0)                  Rembourrage horizontal entre axes
   plt.tight_layout(rect=[0,0,1,0.95])          Région du layout (pour suptitle)
   plt.subplots_adjust(                          Contrôle précis des marges
       left=0.1,                                Marge gauche
       right=0.95,                              Marge droite
       bottom=0.1,                              Marge basse
       top=0.95,                                Marge haute
       hspace=0.4,                              Espace vertical entre sous-graphiques
       wspace=0.3)                              Espace horizontal
   fig.set_constrained_layout(True)             Layout contraint activé
   fig.set_constrained_layout_pads(             Paramètres du layout contraint
       hspace=0.1, wspace=0.1,
       h_pad=0.05, w_pad=0.05)
   fig.suptitle("Titre global", y=0.98)         Titre de la figure
   fig.suptitle("Titre", fontsize=16,
                 fontweight="bold")
   # Espacement entre un suptitle et les sous-graphiques
   fig.suptitle("Titre")
   fig.tight_layout(rect=[0, 0, 1, 0.96])       Laisse de la place pour suptitle

┌────────────────────────────────────────────────────────────────────────────────────┐
│ RÉCAPITULATIF DES TYPES DE GRAPHIQUES
└────────────────────────────────────────────────────────────────────────────────────┘

 TYPE DE DONNÉES         GRAPHIQUE RECOMMANDÉ        FONCTION
 ─────────────────────────────────────────────────────────────────────────────────
 Évolution temporelle    Courbe                       ax.plot()
 Relation X/Y            Nuage de points              ax.scatter()
 Comparaison catégories Barres verticales             ax.bar()
 Comparaison catégories Barres horizontales           ax.barh()
 Distribution continue   Histogramme                  ax.hist()
 Distribution + quartiles Boîte à moustaches          ax.boxplot()
 Distribution (forme)    Violon                       ax.violinplot()
 Composition (%)         Camembert                    ax.pie()
 Composition (empilé)    Barres empilées              ax.bar(..., bottom=)
 Incertitude             Zone remplie                 ax.fill_between()
 Mesures + erreurs       Barres d'erreur              ax.errorbar()
 Deux échelles           Axes jumeaux                 ax.twinx()
 Matrice de valeurs      Heatmap / imshow             ax.imshow() / pcolormesh()
 Données géographiques   Contour                      ax.contourf()
 Densité 2D              Hexbin                       ax.hexbin()
 Données circulaires     Polaire                      projection="polar"
 3 variables             Surface / 3D                 projection="3d"
 Données discrètes       Tiges / bâtons               ax.stem()
 Événements              Eventplot                    ax.eventplot()
 Vecteurs                Quiver                       ax.quiver()

 ── RÉCAPITULATIF DES POSITIONS DE LÉGENDE ───────────────────────────────────────
 CODE              POSITION
 "best"            Meilleure position automatique


                                                                                         bible_matplotlib — page 14/15

 "upper right"     En haut à droite (défaut si best non spécifié)
 "upper left"      En haut à gauche
 "lower left"      En bas à gauche
 "lower right"     En bas à droite
 "right"           À droite (milieu)
 "center left"     À gauche (milieu)
 "center right"    À droite (milieu)
 "lower center"    En bas (milieu)
 "upper center"    En haut (milieu)
 "center"          Au centre
 (x, y)            Position manuelle (0-1, 0-1)
 bbox_to_anchor    Hors du graphique

 ── RÉCAPITULATIF DES FORMATS DE LIGNE ───────────────────────────────────────────
 CODE     SIGNIFICATION
 "-"      Ligne continue
 "--"     Tirets
 "-."     Tiret-point
 ":"      Pointillés
 "None"   Aucune ligne

 ── RÉCAPITULATIF DES MARQUEURS ───────────────────────────────────────────────────
 CODE     FORME
 "."      Point
 ","      Pixel
 "o"      Cercle
 "v"      Triangle bas
 "^"      Triangle haut
 "<"      Triangle gauche
 ">"      Triangle droit
 "s"      Carré
 "p"      Pentagone
 "*"      Étoile
 "h"      Hexagone
 "+"      Plus
 "x"      Croix
 "D"      Diamant
 "d"      Diamant fin
 "|"      Ligne verticale
 "_"      Ligne horizontale

 ── NOTATION COMPACTE FORMAT STRING ──────────────────────────────────────────────
 "b-"     Bleu, ligne continue
 "r--"    Rouge, tirets
 "g-o"    Vert, ligne avec cercles
 "k:"     Noir, pointillés
 "ms"     Magenta, carré
 FORMAT = [couleur][marqueur][ligne] (tous optionnels)
 Couleurs courtes : b=bleu, g=vert, r=rouge, c=cyan, m=magenta, y=jaune, k=noir, w=blanc

========================================================================================




                                                                                           bible_matplotlib — page 15/15
```
