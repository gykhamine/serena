# Récupération des textes via une version antérieure (2026-09-22)

## Première tentative — par numéro de ligne : abandonnée

Un premier croisement automatique (fichier + ligne indiqués dans le rapport)
avec une version antérieure du projet (2026-09-20/21) a été tenté. Sur les
1578 emplacements, seuls 8 semblaient correspondre exactement — mais
vérification manuelle : **fausses correspondances**, dues à la dérive des
numéros de ligne (deux jours de modifications sans rapport avec l'i18n :
docstrings, réorganisations de fonctions). Exemple concret trouvé : la ligne
219 de `django_views_builder_dialog.py` ne contenait aucun texte affichable
dans la version antérieure, alors que l'extraction automatique avait cru en
trouver un (coïncidence de motif `kwarg="..."`). Cette approche a été
abandonnée sans rien appliquer.

## Seconde tentative — par position dans la fonction : appliquée

Approche plus robuste : au lieu du numéro de ligne absolu, chaque appel
`t()`/`tf()` de la version actuelle est repéré par sa **fonction englobante**
et son **rang d'apparition à l'intérieur de cette fonction** (1er appel
traduisible de la fonction, 2e, etc.). Le même repérage est fait sur le
texte brut de la version antérieure. Une correspondance n'est acceptée que
si TROIS conditions sont réunies :

1. même fichier, même fonction, même rang ;
2. le nombre TOTAL d'appels traduisibles dans cette fonction est identique
   des deux côtés (sinon un appel a été ajouté/retiré entre les deux
   versions : rang non fiable, toute la fonction est rejetée) ;
3. pour les gabarits `tf()` (f-strings converties, `{0}`/`{1}`...) : le
   nombre de paramètres du gabarit récupéré correspond exactement au nombre
   d'arguments réellement passés à `tf()` dans le code actuel.

## Résultat de la 2e tentative

**93 clés récupérées avec certitude** et ajoutées à `i18n_defaults/fr.json`
(92 gabarits `tf()` avec paramètres vérifiés, 1 texte simple). Aucun rejet
sur le contrôle de cohérence des paramètres (condition 3). Les cas
précédemment faux de la première tentative (`django_views_builder_dialog.py`,
`block_editor_view.py`) n'apparaissent plus dans
ce résultat.

Reste alors 1485 clés sans texte retrouvé — la fonction englobante contenait
un nombre d'appels traduisibles différent entre les deux versions (souvent :
l'appel avait déjà été patché en `t()`/`tf()` avant même cette version
antérieure), donc le rang n'était pas fiable et aucune correspondance n'a été
forcée.

## Troisième tentative — version d'août 2026 (avant le tout premier i18n)

Une version bien antérieure (`gscode_corrige.zip`, août 2026) a été fournie —
antérieure à l'introduction même du système i18n (pas de `i18n.py`, tout le
texte encore en dur) et surtout antérieure à la scission en plusieurs
fichiers par `scripts/scinder_module.py` (un seul `ai_engine.py`, un seul
`control_panel.py`, etc.). La correspondance par (fichier, fonction, rang) de
la 2e tentative ne pouvait donc plus s'appliquer telle quelle (les chemins de
fichiers ne correspondent plus).

Adaptation : correspondance par **nom de fonction/méthode seul** (les 2
derniers niveaux de la pile d'imbrication, ex. `NomDeClasse.méthode`),
cherché dans **tout l'ancien projet** plutôt que dans le même fichier —
mais seulement si ce nom est **unique** dans l'ancien projet (sinon rejeté :
6 noms ambigus ignorés sur les 466 rencontrés). Mêmes contrôles de sécurité
que la 2e tentative (nombre total d'appels traduisibles identique dans la
fonction, nombre de placeholders `{0}`/`{1}` = nombre d'arguments `tf()`
actuels).

### Résultat

**138 clés supplémentaires récupérées avec certitude**, aucun rejet sur les
deux contrôles de sécurité (0 « rang trouvé mais pas de texte en face », 0
« placeholders ≠ arguments »). Le reste des rejets vient soit d'une fonction
introuvable dans cette version (707 — trop récente, n'existait pas encore en
août), soit d'un nombre d'appels traduisibles différent (295).

## Bilan cumulé

**231 clés récupérées au total** (93 + 138) sur les 1578 appels sans
traduction — ajoutées à `i18n_defaults/fr.json`. Il en reste **1346**.

## Chemins restants
- Une version encore plus ancienne, ou une version intermédiaire entre
  août et le 20 septembre, pourrait combler une partie des 707 « fonction
  introuvable » et des 295 « nombre d'appels différent ».
- Sinon : remplissage manuel de `docs/i18n_a_completer.json`, clé par clé ou
  groupe par groupe, avec relecture humaine (le fallback `⚠ ligne:col` reste
  actif et sans risque en attendant).
