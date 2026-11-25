# 🧬 Graphe d'Ontologie Dynamique — Guide d'Installation & Utilisation

## 📋 Aperçu

Un nouvel onglet **🧬 Ontologie** a été ajouté au dashboard du projet Serena. Ce graphe affiche de manière interactive et dynamique toutes les relations entre :

- **Modèles Django** (base de données)
- **Vues** (logique métier)
- **Formulaires** (entrées utilisateur)
- **Templates** (présentation)
- **ModelAdmin** (interface d'administration)

Le graphe est entièrement dynamique : il se reconstruit en temps réel selon le contenu du projet Django ouvert, sans données codées en dur.

## ⚙️ Dépendances Requises

Le widget d'ontologie nécessite deux bibliothèques Python supplémentaires. Installez-les avec :

```bash
pip install networkx pyvis
```

### Détail des dépendances

| Paquet | Version | Rôle |
|--------|---------|------|
| `networkx` | ≥ 2.6 | Construction et manipulation du graphe dirigé |
| `pyvis` | ≥ 0.3.1 | Visualisation HTML/JS interactive du graphe |
| `gi` (PyGObject) | ≥ 3.42 | Intégration WebView GTK (déjà présent) |

## 📁 Fichiers Modifiés

### 1. **Nouveau Widget**
- **Fichier** : `widgets/ontology_graph_widget.py` (~430 lignes)
- **Classes** :
  - `OntologyGraph` : Construit et gère le graphe networkx
  - `OntologyGraphWidget` : Widget GTK affichant le graphe via pyvis

### 2. **Dashboard mis à jour**
- **Fichier** : `widgets/project_dashboard.py`
- **Modifications** :
  - Liste `_DASHBOARD_TABS` : Ajout du 6e onglet `"🧬 Ontologie"`
  - Section finale de `_render_dashboard()` : Création et rendu du widget d'ontologie
  - Import : `from .ontology_graph_widget import OntologyGraphWidget`

## 🎨 Architecture du Graphe

### Nœuds (Types & Couleurs)

| Type | Couleur | Icône | Taille |
|------|---------|-------|--------|
| Modèle | 🔵 Bleu (#4A90E2) | 🏛️ | Variable (champs) |
| Vue | 🩵 Cyan (#50E3C2) | ⚡ | Fixe |
| Formulaire | 🟠 Orange (#F5A623) | 📋 | Variable (champs) |
| ModelAdmin | 🟣 Violet (#BD10E0) | 🛠️ | Fixe |
| Template | 🔴 Rouge (#FF6B6B) | 📄 | Fixe |

### Arêtes (Types de Relations)

| Relation | Couleur | Signification |
|----------|---------|---------------|
| `uses` | 🩵 Cyan | Utilise (vue→modèle, formulaire→modèle, etc.) |
| `renders` | 🟢 Vert (#50E3C2) | Rend un template (vue→template) |
| `inherits` | 🔴 Rouge | Héritage de modèle |
| `fk` | 🔵 Bleu | Clé étrangère |
| `m2m` | 🟠 Orange | Relation many-to-many |
| `defines` | 🟣 Violet | Définit |
| `belongs_to` | 🟡 Vert clair | Appartient à |
| `signals` | 🔴 Rouge | Signaux Django |

## 🚀 Utilisation

### Ouverture du Dashboard

1. Ouvrir un projet Django dans Serena
2. Cliquer sur le bouton **Tableau de bord** (📊) dans la barre d'activité
3. La fenêtre du dashboard apparaît avec 6 onglets

### Navigation vers l'Onglet Ontologie

1. Cliquer sur l'onglet **🧬 Ontologie** (le 6e onglet, à droite du schéma)
2. Le graphe se charge et s'affiche dans un WebView interactif

### Interactions avec le Graphe

#### Souris

- **Drag** : Cliquer et traîner pour déplacer le graphe
- **Scroll** : Molette pour zoomer in/out
- **Click** : Cliquer sur un nœud pour voir ses détails (toast)
- **Hover** : Survoler un nœud pour voir son titre complet

#### Boutons

- **🔄 Réinitialiser** : Remet le graphe à sa position initiale
- **💾 Exporter** : Exporte le graphe en JSON
- **🧊 3D** (si pyvis l'offre) : Basculer entre 2D et 3D (optionnel)

### Statistiques

En haut à droite du widget :
- **Nœuds** : Nombre total de nœuds dans le graphe
- **Arêtes** : Nombre de relations détectées

## 🔄 Reconstruction Dynamique

Le graphe se reconstruira automatiquement dans ces cas :

1. **Clic sur 🔄 Rafraîchir** (dans la barre du dashboard)
   - Re-scanne le projet Django
   - Reconstruit tous les onglets, y compris l'ontologie

2. **Changement de projet**
   - Fermer le dashboard, ouvrir un autre projet
   - Le graphe se peuple avec les nouvelles données

3. **Modification du code** (si observé)
   - *Fonctionnalité future* : Re-scan incrémental si fichiers modifiés

## 📊 Exemples de Graphes Générés

### Exemple 1 : Blog Django Simple

```
Modèle "Post"
  ↓ (utilise)
Vue "PostListView"
  ↓ (rend)
Template "post_list.html"

ModelAdmin "PostAdmin"
  ↓ (gère)
Modèle "Post"

Formulaire "PostForm"
  ↓ (utilise)
Modèle "Post"
```

### Exemple 2 : Système d'Authentification

```
Vue "LoginView"
  ↓ (utilise)
Formulaire "AuthenticationForm"

Formulaire "UserCreationForm"
  ↓ (utilise)
Modèle "User"

ModelAdmin "UserAdmin"
  ↓ (gère)
Modèle "User"
```

## ⚠️ Limitations Actuelles

1. **Pas d'édition du graphe** — Graphe en lecture seule pour l'instant
2. **Modèles externes** — Les modèles importés d'autres apps ne sont pas toujours détectés
3. **Relations implicites** — Les relations via QuerySet/ORM ne sont pas toutes tracées
4. **Performance** — Graphes > 200 nœuds ralentissent les interactions (optimisation future)

## 🛠️ Personnalisation

Pour modifier les couleurs ou styles, éditez les constantes en haut de `widgets/ontology_graph_widget.py` :

```python
NODE_COLORS = {
    "model": "#4A90E2",         # Couleur des modèles
    "view": "#50E3C2",          # Couleur des vues
    ...
}

EDGE_COLORS = {
    "uses": "#50E3C2",          # Couleur des relations "utilise"
    ...
}
```

## 🐛 Dépannage

### Le graphe n'apparaît pas

**Symptôme** : Onglet vide ou message d'erreur

**Solutions** :
1. Vérifier que `networkx` et `pyvis` sont installés : `pip list | grep -E "networkx|pyvis"`
2. Vérifier que le projet est un projet Django valide (présence de `manage.py`)
3. Regarder les logs pour erreurs spécifiques (console ou fichier log)

### Le graphe est vide

**Cause** : Aucun modèle/vue/formulaire détecté dans le projet

**Solutions** :
1. Attendre que le scan du dashboard soit complet
2. Vérifier que le projet a au moins un fichier `models.py` avec une classe `Model`
3. Cliquer 🔄 **Rafraîchir** pour re-scanner

### Le graphe est trop lent

**Cause** : Trop de nœuds/arêtes (> 200)

**Solutions** :
1. Patienter quelques secondes au chargement
2. Éviter les interactions rapides (drag/zoom) pendant le chargement
3. Réduire le nombre de templates/vues temporairement (future optimisation)

### "pyvis non installé"

**Message d'erreur** : "pyvis non installé. Installez: pip install pyvis"

**Solution** : Ouvrir un terminal et exécuter :
```bash
pip install pyvis networkx
```

## 📝 Notes Techniques

### Construction du Graphe

La construction suit ce pipeline :

1. **Collecte** : Scanner Django extrait modèles, vues, formulaires, templates
2. **Construction nœuds** : Chaque entité devient un nœud avec ID unique (ex. `model_Post`)
3. **Construction arêtes** : Détection des relations via analyse des imports et références
4. **Rendu pyvis** : Export JSON vers WebView + layout physique interactif

### Layout Physique

Le graphe utilise un layout à ressorts (force-directed graph) :

```python
spring_layout(graph, dim=2, seed=42)  # Reproductible
```

- Les nœuds se repoussent mutuellement (évite les chevauchements)
- Les arêtes créent des attractions entre nœuds liés
- Après convergence, le résultat est reproductible et stable

### HTML Généré

Le widget exporte le graphe via pyvis, qui génère du HTML/JS :

```html
<script src="https://cdn.jsdelivr.net/npm/vis-network@latest/..."></script>
<canvas id="mynetwork"></canvas>
<script>
  var network = new vis.Network(container, data, options);
</script>
```

Le CSS personnalisé améliore l'apparence (thème sombre, boutons gradients).

## 🔮 Améliorations Futures

1. **Édition du graphe** — Ajouter/modifier/supprimer nœuds visuellement
2. **Filtres** — Afficher/masquer types de nœuds (ex. "Masquer les templates")
3. **Recherche** — Surligner nœud/chemin par mot-clé
4. **Export PDF** — Exporter le graphe en PDF vectoriel (sans perte)
5. **Analyse de dépendances** — Détecter cycles, chemins critiques
6. **3D** — Rendu 3D interactif (like agentgy)
7. **Synchronisation bidirectionnelle** — Modification graphe = mise à jour code

## 📚 Références

- [NetworkX Documentation](https://networkx.org/)
- [Pyvis Documentation](https://pyvis.readthedocs.io/)
- [Vis.js Network](https://visjs.github.io/vis-network/)
- [Django Models Reference](https://docs.djangoproject.com/en/stable/topics/db/models/)

## 📞 Support

Pour toute question ou bug report :
1. Consulter le dossier `etape/` pour les notes de développement
2. Vérifier les logs de l'application
3. Reporter sur le système de tickets du projet Serena

## Couche communication (agentgy, 2026-10-06)
Nœuds `publicite` (likes, dislikes, commentaires) et `conversation` (nb_messages). Relations : `publie` (agent -> publicité), `reagit` (client -> publicité), `participe` (membre -> discussion), `echange` (expéditeur -> destinataire d'une discussion à deux), `influence` (agent -> client : réactions + messages, à partir de 2 interactions) et `partage_publicite` (client -> client : publicités communes). Ce sont des volumes observés, pas une causalité. Le texte n'entre jamais dans le graphe ; le client ne voit que ses propres liens, l'agent ses publicités et ses discussions, l'administrateur tout. Code : `engine/ontologie_communication.py`.
