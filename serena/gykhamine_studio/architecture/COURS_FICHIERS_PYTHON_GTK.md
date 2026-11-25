# Cours : la gestion des fichiers de Gykhamine, avec Python et GTK 4

Cours en 16 leçons, construit sur le code réel du projet. Il prolonge `COURS_GTK.md` (les bases de GTK 4), `COURS_LINUX_SERVEUR.md` (subprocess, systemd, privilèges) en suivant **un seul fil** : comment l'application lit, affiche, crée, copie, déplace, enregistre et supprime des fichiers sans jamais figer l'interface. Chaque leçon : la notion, un extrait réel du projet, le fichier où le voir.

Les extraits sont raccourcis (les `…` marquent une coupe). L'application n'a pas été exécutée. En revanche, une douzaine de comportements de la bibliothèque standard que le code suppose ont été **vérifiés dans un bac à sable Python 3.12.3** (le projet vise Python 3.14.6) ; la section « Points à vérifier » dit pour chacun s'il a été vérifié ou seulement lu.

## Carte du système

```text
Interface GTK (thread principal)                 Thread d'arrière-plan
─────────────────────────────────                ──────────────────────────
FilePanel (arbre, menus, dialogues)
  │  clic / touche (Suppr, F2, Ctrl+R)
  ├─ run_async(_work, on_done, on_error) ───────► _work() : pathlib + shutil
  │                                                scan_project_tree, copie,
  │                                                suppression, écriture
  ◄──────────── GLib.idle_add(on_done) ◄─────────┘
  │  seul endroit où l'on touche aux widgets
  │
FileWatcher (thread, sondage 1 s) ──► GLib.idle_add ──► FilePanel._refresh_tree
Gtk.FileDialog (sélecteurs natifs)  ──► callback _finish() ──► Path(get_path())
BlockEditorView : load_file (lecture async) / _save_file (.bak + .tmp + move)
app/projects.py : copie du projet dans work_dir/projects + marqueur .gscode_origin
gyboard.py      : projet <-> archive ZIP (clair ou chiffré), dossier en RAM
maintenance_cleanup.py : effacement de traces listées dans des fichiers texte
```

| Fichier | Rôle dans ce cours |
|---|---|
| `async_utils.py` | `run_async`, `run_async_with_progress`, `StaleGuard` |
| `widgets/file_panel/tree_scan.py` | `scan_project_tree`, `render_tree_text`, icônes, dossiers ignorés |
| `widgets/file_panel/panel.py` | L'arbre (`Gtk.TreeStore`), rafraîchissement, watcher, nettoyage `.bak`, export `filetree.txt` |
| `widgets/file_panel/file_operations.py` | Créer, importer, copier/coller, déplacer, renommer, supprimer |
| `widgets/file_panel/selection_menu.py` | Mode sélection, menus contextuels |
| `widgets/file_panel/open_with_dialog.py` | « Ouvrir avec… » (`Gio.AppInfo`) |
| `watcher.py` | `FileWatcher` : surveillance par sondage |
| `widgets/block_editor_view.py` | Ouverture et enregistrement dans l'éditeur |
| `widgets/system_explorer_dialog.py` | Lecture paresseuse, fichiers binaires, écriture par morceaux |
| `widgets/text_file_editor_dialog.py` | Éditeur de fichier texte brut |
| `app/projects.py` | Ouvrir, copier et oublier un projet |
| `gyboard.py` | Archives `.gyboard` (ZIP) |
| `maintenance_cleanup.py` | Effacement de traces |
| `config.py` | `get_projects_root`, `retract_after` |

---

## Leçon 1. Le thread GTK ne touche pas au disque lourd

Une boucle GTK qui lit un gros dossier ou copie un fichier de 2 Go gèle la fenêtre. Le projet a une règle unique, écrite en tête de `async_utils.py` : le travail bloquant va sur un thread, le résultat revient sur le thread principal par `GLib.idle_add`.

```python
# async_utils.py
def run_async(work, on_done=None, on_error=None, log=None):
    def _runner():
        try:
            result = work()
        except Exception as exc:
            def _fail(exc=exc):      # exc est supprimé à la sortie du except : le lier ici
                if on_error is not None: on_error(exc)
                ...
                return False
            GLib.idle_add(_fail); return
        def _ok():
            if on_done is not None: on_done(result)
            return False
        GLib.idle_add(_ok)
    t = threading.Thread(target=_runner, daemon=True); t.start()
    return t
```

Le patron se lit partout dans le panneau fichiers. Exemple, le bouton qui supprime les `.bak` :

```python
# widgets/file_panel/panel.py :: _clean_bak_files
def _work():                       # thread d'arrière-plan : I/O seulement
    bak_files = list(root.rglob("*.bak"))
    ...
    return bak_files, errors
def _on_done(result):              # thread GTK : on peut toucher aux widgets
    self._show_toast(...); self._refresh_tree()
run_async(_work, on_done=_on_done, on_error=_on_error)
```

Trois règles qui en découlent, toutes présentes dans le code :

1. **`_work()` ne touche aucun widget.** `_log_message` écrit dans le terminal (un widget) : `_bulk_delete` ne l'appelle donc que depuis `_on_done`, jamais depuis `_work`.
2. **`on_done` est rappelé sans `try/except`.** Une exception dans `on_done` interrompt le reste de la fonction. C'est la cause du bug du 26/09 (dialogue de confirmation qui « restait là ») : `dialog.destroy()` était en dernier et n'était jamais atteint. Il est maintenant **la première ligne** de chaque `_on_done` et `_on_error`.
3. **Un résultat peut arriver trop tard.** `StaleGuard` (même fichier) marque un scan comme obsolète si un plus récent a été lancé. Il faut invalider l'ancien explicitement :

```python
# panel.py :: _refresh_tree
prev_guard = getattr(self, "_tree_scan_guard", None)
if prev_guard is not None:
    prev_guard.invalidate()
guard = StaleGuard(); self._tree_scan_guard = guard
...
def _on_done(scan_result):
    if guard.stale or self.project_root != root:
        return                     # un autre projet ou un autre scan a pris le relais
```

L'éditeur utilise la même idée sous une autre forme, un simple compteur `_load_token` (leçon 11).

## Leçon 2. Les chemins : `Path` partout, `str` aux frontières

Tout le code de fichiers est écrit avec `pathlib.Path` : jointure par `/`, `.exists()`, `.is_dir()`, `.read_text()`, `.rename()`, `.relative_to()`. Les `str` n'apparaissent qu'à deux frontières :

- le **modèle GTK** : le `Gtk.TreeStore` stocke des chaînes (colonne 1 = chemin complet) ;
- les **sélecteurs natifs** : `Gtk.FileDialog` renvoie un `Gio.File`, converti par `Path(f.get_path())`.

```python
# file_operations.py :: _on_import_files_selected
src_paths = [Path(files.get_item(i).get_path()) for i in range(files.get_n_items())]
# panel.py :: _on_row_activated
if Path(full_path).exists(): self.on_file_select(Path(full_path))
```

Deux outils servent à décider si un chemin est « dans » un autre : `resolve()` (chemin absolu, liens suivis) et `is_relative_to()`. L'éditeur les utilise pour savoir s'il doit faire une sauvegarde `.bak` :

```python
# block_editor_view.py :: _save_file
in_project = (project_root is not None
              and self.current_file.resolve().is_relative_to(Path(project_root).resolve()))
```

C'est la bonne manière. La leçon 8 montre deux endroits où la même question est posée avec des **chaînes** (`startswith`, `in`), et pourquoi c'est un défaut.

## Leçon 3. Lire une arborescence : une fonction pure, sans GTK

`scan_project_tree` renvoie une liste de dictionnaires `{name, path, is_folder, children}`. Aucun appel GTK : elle peut donc tourner sur le thread d'arrière-plan, et être réutilisée par Deeper (arbre du projet) et par l'export `filetree.txt`.

```python
# widgets/file_panel/tree_scan.py
IGNORED_DIRS = {"__pycache__", "node_modules", ".git", ".venv", "venv", ".mypy_cache",
                ".pytest_cache", ".tox", "dist", "build", ".eggs", "*.egg-info"}

def scan_project_tree(directory, show_hidden):
    entries = []
    for entry in directory.iterdir():
        if entry.name in IGNORED_DIRS: continue
        if entry.name.endswith('.egg-info'): continue
        if not show_hidden and entry.name.startswith('.'): continue
        entries.append(entry)
    entries.sort(key=lambda p: (not p.is_dir(), p.name.lower()))   # dossiers d'abord
    ...
            node = {"name": entry.name, "path": str(entry), "is_folder": is_folder,
                    "children": scan_project_tree(entry, show_hidden) if is_folder else []}
        except PermissionError: pass
```

Ce qu'il faut retenir :

- **Le tri** `(not p.is_dir(), p.name.lower())` : un tuple, `False` (dossier) avant `True`, puis ordre alphabétique insensible à la casse.
- **Les erreurs sont locales** : un `PermissionError` sur un sous-dossier ne fait pas échouer le scan entier, il retire seulement ce nœud.
- **`"*.egg-info"` dans `IGNORED_DIRS` ne fait rien** : l'appartenance à un `set` est une égalité exacte, pas un motif. Le cas est rattrapé par la ligne `endswith('.egg-info')`. L'entrée du set est inoffensive mais trompeuse.
- **Les liens symboliques vers un dossier sont suivis** (`entry.is_dir()` suit le lien). Une boucle de liens ne dure pas indéfiniment : le noyau coupe après une quarantaine de liens traversés, ce qui donne, vérifié dans le bac à sable, un arbre de **81 niveaux** pour une seule boucle. Pas de plantage, mais un arbre démesuré.

`render_tree_text` (même fichier) transforme ce résultat en texte façon `tree` (`├──`, `└──`, `│`). Comme les deux fonctions sont pures, elles se testent sans GTK (exercice 4).

## Leçon 4. Afficher, puis rafraîchir sans perdre sa place

Le modèle est un `Gtk.TreeStore` à quatre colonnes :

```python
# panel.py
self.tree_store = Gtk.TreeStore(str, str, bool, bool)  # name, full_path, is_folder, selected
...
def _populate_tree_from_scan(self, nodes, parent_iter):
    for node in nodes:
        new_iter = self.tree_store.append(parent_iter, [node["name"], node["path"], node["is_folder"], False])
        self._tree_path_map[node["path"]] = new_iter
        if node["is_folder"] and node["children"]:
            self._populate_tree_from_scan(node["children"], new_iter)
```

La colonne 1 (chemin complet) est **le seul lien** entre ce que l'on voit et le disque : toutes les actions (`_get_selected_paths`, `_get_cursor_item`) relisent cette colonne. L'apparence (icône, gras, couleur) n'est pas stockée : `set_cell_data_func` la calcule à l'affichage à partir du nom, via `file_row_props` (source unique, partagée avec Deeper).

Il existe **deux façons** de recharger l'arbre, et elles ne se valent pas :

| Méthode | Ce qu'elle fait | Ce qu'elle perd |
|---|---|---|
| `_refresh_tree()` | Sauvegarde les dossiers dépliés, les cases cochées et la position de défilement, rescanne, reconstruit, restaure | rien |
| `load_project(root, config)` | `tree_store.clear()`, rescanne, reconstruit, **redémarre le watcher** | les dossiers dépliés, la position |

Or, après créer, supprimer, renommer, coller ou déplacer, le code appelle `self.load_project(self.project_root, load_config())` et non `_refresh_tree()`. Conséquence lue dans le code : l'arbre se replie après chaque opération et le watcher repart avec un nouveau scan initial. Voir « Points à vérifier », n° 9.

## Leçon 5. Choisir des fichiers : `Gtk.FileDialog`

GTK 4 remplace `Gtk.FileChooserDialog` par `Gtk.FileDialog`, asynchrone : on lance l'ouverture avec un rappel, puis on appelle `*_finish` **dans un `try`** parce qu'une annulation lève une exception.

```python
# file_operations.py
Gtk.FileDialog(title=...).open_multiple(self.get_root(), None,
    self._retracting(lambda d, r: self._on_import_files_selected(d, r, target_dir)))

def _on_import_files_selected(self, dialog, result, target_dir):
    try:
        files = dialog.open_multiple_finish(result)
    except Exception:
        return                      # annulation : rien à faire
```

Les quatre variantes présentes dans le projet :

| Appel | Où | Sert à |
|---|---|---|
| `open_multiple` / `open_multiple_finish` | import | plusieurs fichiers existants |
| `select_folder` / `select_folder_finish` | dossier de destination, déplacement groupé | un dossier |
| `open` / `open_finish` | `TextFileEditorDialog._browse_path` | un fichier **existant** (la docstring explique pourquoi pas `save`) |
| `save` / `save_finish` + `set_initial_name` | `SystemExplorerDialog._save_as` | un nom de sortie, avec avertissement d'écrasement |

`set_initial_file` / `set_initial_folder` préremplissent le sélecteur. Le projet y ajoute `retract_after` (`config.py`) : le rappel est enveloppé pour que le panneau se rétracte **même si le choix est annulé ou si le rappel échoue** (bloc `finally`). C'est l'équivalent, pour un sélecteur natif, de la règle « le dialogue se ferme toujours » de la leçon 1.

Un piège : `Gio.File.get_path()` renvoie `None` pour un fichier non local. `Path(None)` lève `TypeError`. Voir n° 12.

## Leçon 6. Créer un fichier

```python
# file_operations.py :: _create_new_file (extrait)
def on_create(*_):
    filename = entry.get_text().strip()
    if not filename: return self._show_error("Nom requis")
    filepath = self.project_root / filename
    if filepath.exists(): return self._show_error(f"{filename} existe déjà")
    def _work():
        filepath.write_text(text, encoding='utf-8')
    def _on_done(_result):
        dialog.destroy()
        self.on_file_created(filepath); self.load_project(self.project_root, load_config())
    def _on_error(exc):
        dialog.destroy(); self._log_message(...); self._show_error(...)
    run_async(_work, on_done=_on_done, on_error=_on_error)
```

À noter : les contrôles rapides (nom vide, fichier existant) se font **avant** le thread et laissent le dialogue ouvert pour corriger la saisie ; l'écriture, elle, ferme toujours le dialogue, succès ou échec. Le paramètre `encoding='utf-8'` est systématique dans le projet : sans lui, Python utilise l'encodage de la locale.

Contrairement à `_rename_item`, **le nom n'est pas validé**. Jointure de chemin vérifiée dans le bac à sable :

```text
root / "sous/dossier/f.py"   -> reste dans le projet (mais le dossier "sous/dossier" n'existe pas : FileNotFoundError)
root / "../dehors.py"        -> sort du projet
root / "/tmp/absolu.py"      -> le côté droit absolu REMPLACE tout le côté gauche
```

Un nom contenant `..` ou commençant par `/` écrit donc hors du projet. C'est un outil local d'un utilisateur qui a déjà tous les droits sur ses fichiers, mais l'incohérence avec `_rename_item` (qui refuse `/` et `\`) est réelle. L'exercice 1 propose un `safe_join`.

## Leçon 7. Importer des fichiers : un bilan par fichier

`_show_import_dest_dialog` demande le dossier de destination et une case « écraser ». La copie se fait dans `_work` et renvoie **trois listes**, jamais une exception globale :

```python
def _work():
    errors, skipped, done = [], [], []
    for src in src_paths:
        dst = dst_dir / src.name
        if dst.exists() and not overwrite:
            skipped.append(src.name); continue
        try:
            shutil.copy2(src, dst); done.append(dst)
        except Exception as e:
            errors.append(f"{src.name}: {e}")
    return errors, skipped, done
```

C'est le bon patron pour une action sur plusieurs éléments : **une erreur n'arrête pas les suivants**, et le toast final résume (`importé(s)`, `ignoré(s)`, `erreur(s)`). `shutil.copy2` copie le contenu **et** les métadonnées (date de modification, droits), contrairement à `shutil.copy` qui ne garde que les droits.

Une remarque de lecture. La liste déroulante des sous-dossiers est construite par `sorted(self.project_root.rglob("*"))` **sur le thread GTK**, et le filtre ne regarde que le nom du dossier lui-même : les sous-dossiers situés *dans* `node_modules` ou `.git` sont proposés. Sur un gros projet, l'ouverture du dialogue peut donc ralentir.

## Leçon 8. Copier, couper, coller, déplacer

Le presse-papiers du panneau est interne : deux attributs, `clipboard_action` (`"copy"` ou `"cut"`) et `clipboard_path`. Le collage choisit la fonction de `shutil` :

```python
# _paste_clipboard :: _work
if action == "copy":
    if src.is_dir(): shutil.copytree(src, dst)
    else:            shutil.copy2(src, dst)
elif action == "cut":
    shutil.move(str(src), str(dst))
```

Après un « couper », le chemin source n'existe plus : `on_file_deleted()` est appelé pour que l'application quitte toute vue qui portait sur l'ancien chemin. Après un « copier », rien ne disparaît, rien à faire.

Le comportement sur conflit n'est **pas le même** selon la fonction (vérifié dans le bac à sable) :

| Cas | Résultat |
|---|---|
| `shutil.copy2` vers un fichier existant | écrase **sans prévenir** |
| `shutil.move` vers un fichier existant | écrase **sans prévenir** |
| `shutil.copytree` vers un dossier existant | `FileExistsError` |

L'import, lui, a sa case « écraser ». Coller et déplacer n'ont aucune confirmation.

Reste le garde-fou « impossible de coller dans lui-même », écrit avec des chaînes :

```python
# _paste_clipboard
if src.resolve() == dst.resolve() or str(src.resolve()) in str(dst.resolve()): ...
# _on_bulk_move_dest
if src.resolve() == dst.resolve() or str(dest_dir.resolve()).startswith(str(src.resolve())): ...
```

Vérifié : avec les dossiers `/m/a` et `/m/ab`, `str("/m/ab").startswith("/m/a")` est vrai. Déplacer `a` dans `ab` est donc refusé à tort. Le test juste est un test de **parenté de chemin** : `dest_dir.resolve().is_relative_to(src.resolve())` (exercice 2).

## Leçon 9. Renommer, supprimer, agir sur une sélection

**Renommer** est la seule opération synchrone du panneau, et c'est raisonnable : sur un même système de fichiers, `Path.rename` est un simple changement d'entrée de répertoire.

```python
new_name = entry.get_text().strip()
if not new_name or new_name == old_name: dialog.destroy(); return
if "/" in new_name or "\\" in new_name: self._show_error("Nom invalide"); return
new_path = Path(full_path).parent / new_name
if new_path.exists(): self._show_error(f"'{new_name}' existe déjà"); return
Path(full_path).rename(new_path)
```

Le contrôle `exists()` est nécessaire : sous Linux, `rename` **remplace** silencieusement un fichier existant.

**Supprimer** est asynchrone (un `rmtree` peut être long) :

```python
def _work():
    path = Path(full_path)
    if path.is_dir(): shutil.rmtree(path)
    else:             path.unlink()
```

Il n'y a **pas de corbeille** : aucun appel `Gio.File.trash`, aucune bibliothèque de corbeille dans le projet (vérifié par recherche). La suppression est définitive, d'où le dialogue de confirmation. Un cas limite, vérifié : `Path.is_dir()` est vrai pour un lien symbolique vers un dossier, mais `shutil.rmtree` refuse un lien (`OSError: Cannot call rmtree on a symbolic link`). Le panneau ne sait donc pas supprimer un tel lien (message d'erreur, lien intact). Le module `maintenance_cleanup` (leçon 16) traite ce cas correctement.

**La sélection groupée** : un `Gtk.CellRendererToggle` dans la colonne 3 du modèle, visible seulement en mode sélection. `_get_selected_paths` parcourt le modèle avec `foreach` et renvoie les triplets `(chemin, nom, est_dossier)`. Le clic sur n'importe quelle partie de la ligne coche la case (`GestureClick`, état `CLAIMED` pour empêcher la propagation).

**Le clavier** : `Gtk.EventControllerKey` sur le panneau — `Ctrl+R` rafraîchit, `Suppr` supprime la ligne sous le curseur, `F2` la renomme. `_get_cursor_item` relit la ligne par `tree_view.get_cursor()`.

Dans `_on_bulk_move_dest`, les éléments sautés (déjà au bon endroit) sont ajoutés à la liste d'erreurs sous forme de `None`, puis comptés dans `len(items) - len(errors)` : le toast « N/M déplacé(s) » est donc faux dans ce cas (n° 10).

## Leçon 10. « Ouvrir avec… » : `Gio.AppInfo` et le piège de root

Le dialogue liste les applications capables d'ouvrir le fichier, comme Nautilus :

```python
# open_with_dialog.py
mime_type, _ = mimetypes.guess_type(path)           # par EXTENSION, pas par contenu
recommended = Gio.AppInfo.get_all_for_type(mime_type)
others = [a for a in Gio.AppInfo.get_all() if a.get_id() not in rec_ids and a.should_show()]
```

Puis le lancement. Une application lancée par `Gio.AppInfo.launch_uris` **hérite de l'identité du processus courant**. Si Gykhamine tourne en root, l'application graphique démarre en root, sans accès au bus D-Bus de l'utilisateur, et beaucoup refusent de démarrer. Le code contourne le problème :

```python
if os.geteuid() == 0:
    argv = shlex.split(app_info.get_commandline() or app_info.get_executable())
    # %f %F %u %U -> le chemin ; les autres codes %x sont retirés
    subprocess.Popen(as_session_user(new_argv), start_new_session=True)
else:
    app_info.launch_uris([f"file://{path}"], None)
```

`as_session_user` (dans `config.py`) relance la commande dans la session de l'utilisateur graphique réel. `start_new_session=True` détache l'application : fermer Gykhamine ne la ferme pas.

Deux détails à surveiller (n° 13) : l'URI `file://{path}` n'est pas encodée (espaces, accents) ; `Gio.File.new_for_path(path).get_uri()` le ferait correctement. Et la commande personnalisée est passée telle quelle, `[cmd, path]` : `firefox --private` serait pris pour un nom d'exécutable.

## Leçon 11. Ouvrir un fichier dans l'éditeur

`BlockEditorView.load_file` enchaîne des décisions dans un ordre précis :

```text
1. le chemin existe ?                          sinon toast
2. PDF lisible par Poppler ?                   viewer PDF
3. image/audio/vidéo que WebKit sait lire ?    viewer média
4. binaire ?                                   « Ouvrir avec… »
5. sinon : texte, lecture UTF-8 asynchrone, découpage en blocs
```

La détection de binaire est l'heuristique de `grep -I` et de git :

```python
@staticmethod
def _looks_binary(path, sample_size=8192):
    with open(path, "rb") as f:
        chunk = f.read(sample_size)
    return b"\x00" in chunk
```

On ne lit que 8 Ko : inutile de charger un binaire de 500 Mo pour découvrir qu'il n'est pas du texte. La lecture elle-même est asynchrone, avec un jeton de fraîcheur :

```python
self._load_token = getattr(self, "_load_token", 0) + 1
token = self._load_token
def _work():
    content = path.read_text(encoding="utf-8")
    blocks = parse_blocks(content, str(path), strict=compact_mode)
    return content, blocks
def _on_done(result):
    if token != self._load_token: return     # un autre fichier a été ouvert entre-temps
```

Ce qui se passe en cas d'échec :

- `UnicodeDecodeError` (fichier Latin-1, par exemple) : `_propose_open_with` — pas de message d'erreur bloquant, on propose l'ouverture externe.
- Autre erreur : le libellé affiche l'erreur et l'onglet est quand même créé.

Il n'y a **aucune détection d'encodage** (ni `chardet`, ni `charset_normalizer` dans le projet) : tout est UTF-8 strict. Un texte UTF-16 contient des octets nuls, il est classé « binaire » ; un texte Latin-1 échoue au décodage ; dans les deux cas, la sortie est « Ouvrir avec… ».

## Leçon 12. Enregistrer sans perdre de données

Il y a **quatre façons d'écrire** dans le projet. Les comparer est la meilleure leçon :

| Où | Méthode | Atomique ? | Droits conservés ? |
|---|---|---|---|
| modèle `_atomic_write` (ci-dessous) | `.tmp` unique, droits posés à la création, `fsync`, `os.replace` | oui | oui (voulu) |
| `block_editor_view._save_file` | `.bak` horodaté, `.tmp`, `shutil.move` | oui (même dossier) | **non** |
| `text_file_editor_dialog._save` | `write_text` direct | non | oui |
| `system_explorer_dialog._save` | `open(…, "w")` ou `open(…, "r+b")` | non | oui |

Le modèle à suivre :

```python
# modèle (exemple)
def _atomic_write(path, text, mode):
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try: tmp.unlink()
        except OSError: pass
        raise
```

Chaque ligne a une raison : nom aléatoire (pas de collision), `O_EXCL` (échoue si le nom existe), droits donnés à `os.open` (jamais de fenêtre où le fichier est trop ouvert), `fsync` (les données sont sur le disque avant le renommage), `os.replace` (atomique : on voit l'ancien fichier ou le nouveau, jamais un fichier tronqué), nettoyage en cas d'échec.

La sauvegarde de l'éditeur reprend l'idée (écrire à côté puis renommer), avec une sauvegarde en plus :

```python
# block_editor_view.py :: _save_file
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
if in_project and self.current_file.exists():
    backup_path = self.current_file.with_suffix(f".{timestamp}{self.current_file.suffix}.bak")
    shutil.copy2(self.current_file, backup_path)
temp_path = self.current_file.with_suffix(f".{timestamp}.tmp")
temp_path.write_text(new_content, encoding="utf-8")
shutil.move(str(temp_path), str(self.current_file))
```

Ce qui est bien : sauvegarde seulement pour les fichiers **du projet** (pas pour un fichier indépendant), écriture à côté puis renommage, le `.bak` et le `.tmp` sont ignorés par le watcher, et le bouton 🧹 les nettoie. Ce que le bac à sable a montré :

- **Les droits sont perdus.** `write_text` crée le `.tmp` en `0o644` ; après `shutil.move`, un script `0o755` redevient `0o644` (vérifié). Enregistrer un `run.sh` depuis l'éditeur lui retire son bit exécutable. `shutil.copymode(original, temp_path)` avant le déplacement règle le problème.
- **Un lien symbolique est remplacé** par un fichier ordinaire (vérifié) : la cible du lien n'est pas modifiée, le lien disparaît.
- **`with_suffix` est piégeux.** Il *remplace* l'extension : le `.tmp` de `app.py` et celui de `app.js` portent le même nom `app.<horodatage>.tmp` ; et pour un fichier sans extension (`Makefile`), le `.bak` s'appelle `Makefile.<horodatage>.bak`.
- **L'écriture est synchrone sur le thread GTK**, alors que la lecture est asynchrone (n° 11).
- **Pas de `fsync`** : une coupure de courant juste après l'enregistrement peut laisser un fichier vide malgré le renommage atomique.

## Leçon 13. Gros fichiers et binaires : ne jamais tout charger

`SystemExplorerDialog` est l'exemple du travail « morceau par morceau ». Ses constantes disent la stratégie :

```python
LS_PAGE, LS_MAX = 500, 20000     # lignes affichées par page / lues au maximum
TEXT_MAX = 2 * 1024 * 1024       # au-delà : texte tronqué, lecture seule
ROWS, COLS_PAGE = 16, 32         # grille binaire : hauteur / colonnes chargées par lot
```

- **Lister un dossier** : `ls` est lancé en sous-processus et lu avec `itertools.islice(p.stdout, LS_MAX)` ; on arrête de lire (`p.kill()`) après 20 000 lignes. Un dossier de 2 millions d'entrées ne bloque pas.
- **Refuser les fichiers spéciaux** : `stat.S_ISREG(os.stat(path).st_mode)` avant d'ouvrir, sinon un `/dev/zero` ou un tube bloquerait la lecture.
- **Lire au plus `TEXT_MAX` octets** : `f.read(TEXT_MAX)`, puis un décodeur incrémental (`codecs.getincrementaldecoder("utf-8")().decode(data, final=size <= TEXT_MAX)`) : si la coupure tombe au milieu d'un caractère multi-octets, ce n'est pas une erreur tant que le fichier continue.
- **Texte ou binaire** : octet nul dans les 8 premiers Ko, ou échec de décodage, donc grille binaire.
- **Modifier un binaire** sans le réécrire : les cellules modifiées sont gardées dans un dictionnaire `self._patches` (`offset → octets`) ; `_read_patched` lit le morceau demandé avec `seek`/`read` puis y applique les modifications ; l'enregistrement ouvre en `"r+b"` et n'écrit que les octets changés.

```python
# system_explorer_dialog.py :: _save (extrait)
if dest: shutil.copyfile(self._path, dest)       # « Enregistrer sous » : copie d'abord
with open(target, "r+b") as f:                   # lecture/écriture binaire, sans troncature
    for off, b in self._patches.items():
        f.seek(off); f.write(b[:max(0, size - off)])
```

Le mode `"r+b"` ne tronque pas le fichier (contrairement à `"w"`), et `b[:max(0, size - off)]` empêche d'agrandir le fichier par erreur.

## Leçon 14. Un projet est un dossier copié, avec un marqueur

Ouvrir un dossier « n'importe où » ne le modifie jamais : `_open_project_path` le **copie** sous `work_dir/projects/<nom>` (`config.get_projects_root`) et travaille sur la copie. Un fichier marqueur dit d'où elle vient.

```python
# app/projects.py
_ORIGIN_MARKER = ".gscode_origin"
...
dest = projects_root / src.name
if dest.exists():
    if marker.exists() and marker.read_text(encoding="utf-8").strip() == str(src_resolved):
        # déjà importé depuis cette source : rouvrir la copie, sans la re-copier par-dessus
    else:
        n = 2; candidate = projects_root / f"{src.name}_{n}"       # nom voisin disponible
        while candidate.exists(): n += 1; candidate = projects_root / f"{src.name}_{n}"
def _thread():
    shutil.copytree(src, dest)
    marker.write_text(str(src_resolved), encoding="utf-8")
```

Les décisions sont toutes prises sur des **faits lisibles sur le disque** (le marqueur), pas sur un état mémorisé. Conséquences :

- Rouvrir la même source ne perd pas le travail déjà fait dans la copie.
- Un nom déjà pris par un autre projet reçoit un suffixe `_2`, `_3`… au lieu d'être écrasé.
- La copie tourne dans un thread (`threading.Thread` + `GLib.idle_add`, même principe que `run_async`) ; si le chargement est refusé, `shutil.rmtree(dest, ignore_errors=True)` nettoie.

Le bouton ⏏️ « Oublier le projet » (`_forget_project`) lit ce même marqueur pour décider de ce qu'il a le droit de supprimer :

```python
is_work_copy = (root / self._ORIGIN_MARKER).exists()
...
if is_work_copy:        # seulement la COPIE ; l'original n'est jamais touché
    def _thread():
        try:
            shutil.rmtree(root)
            GLib.idle_add(self._show_toast, f"Copie de travail « {root.name} » supprimée")
        except Exception as e:
            GLib.idle_add(self._show_toast, f"Échec suppression copie: {e}")
    threading.Thread(target=_thread, daemon=True).start()
```

Le message de confirmation change selon le cas (« sera aussi SUPPRIMÉE DU DISQUE » ou « rien n'est supprimé »), et le bouton passe en `destructive-action`. Principe général : **une suppression irréversible doit dépendre d'une preuve** (le marqueur), et l'interface doit dire laquelle des deux situations s'applique.

La liste des projets récents vit dans SQLite (`database.add_recent_project`, 20 entrées au plus, `INSERT OR REPLACE` puis `DELETE … NOT IN (… LIMIT 20)`) ; `get_recent_projects` ne renvoie que les chemins qui existent encore.

## Leçon 15. Archives `.gyboard` : le ZIP, le disque et la RAM

Un `.gyboard` est un ZIP contenant le projet et un fichier de métadonnées `.gyboard_meta.json`, éventuellement chiffré en AES-256 par `openssl`.

```python
# gyboard.py :: pack_project (extrait)
tmp_zip = gyboard_path.with_suffix(gyboard_path.suffix + ".tmp.zip")
with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr(GYBOARD_META_FILE, json.dumps(meta, indent=2, ensure_ascii=False))
    for file_path in source_dir.rglob("*"):
        if file_path.is_dir(): continue
        rel = file_path.relative_to(source_dir)
        if _is_ignored(rel): continue                # __pycache__, .git, venv, node_modules…
        zf.write(file_path, str(rel))
tmp_zip.replace(gyboard_path)                        # remplacement atomique
```

On retrouve le patron de la leçon 12 : construire à côté (`.tmp.zip`), puis `Path.replace`. En cas d'erreur, le `.tmp.zip` est supprimé. Le chemin stocké dans l'archive est **relatif** (`relative_to`), ce qui évite d'y mettre le chemin de la machine d'origine.

**Le dossier de travail est en mémoire** quand c'est possible :

```python
def get_memory_workdir_root():
    shm = Path("/dev/shm")
    if shm.exists() and shm.is_dir():
        try:
            probe = shm / f".gyboard_write_test_{uuid.uuid4().hex}"
            probe.touch(); probe.unlink(); return shm      # tmpfs inscriptible : on l'utilise
        except Exception: pass
    return Path(tempfile.gettempdir())
```

`/dev/shm` est un système de fichiers en RAM : un projet chiffré décompressé là ne touche jamais le disque. Le code **teste** que le dossier est inscriptible (créer puis supprimer un fichier-sonde) au lieu de supposer, et se replie sur `tempfile.gettempdir()`.

**Deux façons d'extraire, une seule est sûre.** `unpack_to_memory` utilise `zf.extractall(workdir)`, qui neutralise les composantes `..` et les chemins absolus des noms de membres. `install_gyboard`, elle, passe par `_extract_zip_to` :

```python
for member in zf.infolist():
    dest = target_dir / member.filename            # AUCUN contrôle de sortie
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not member.is_dir():
        dest.write_bytes(zf.read(member.filename))
```

Vérifié dans le bac à sable avec une archive contenant `../evade.txt` : `target / "../evade.txt"` donne `/tmp/t/cible/../evade.txt`, qui sort du dossier cible, alors que `extractall` place le fichier dans la cible. Un `.gyboard` reçu d'ailleurs peut donc écrire hors de `install_dir` à l'installation (n° 7 ; exercice 5). `zf.read(...)` charge aussi chaque membre entièrement en mémoire. Enfin `tempfile.mktemp` (utilisé pour le ZIP déchiffré) est déconseillé par la bibliothèque standard : il renvoie un nom sans créer le fichier ; `mkstemp` le crée atomiquement.

## Leçon 16. Effacer des traces : supprimer sans surprise

`maintenance_cleanup.py` supprime des traces d'usage (historiques shell, fichiers récents, logs) à partir de **deux listes combinées** : une liste figée dans le code (`PREDEFINED_TARGETS`) et un fichier texte éditable (`conf/cleanup_custom_list.txt`, un chemin par ligne, `#` = commentaire, `~` développé). Le fichier est édité par `TextFileEditorDialog` (leçon 12).

```python
def _read_path_list(list_path):
    out = []
    for line in list_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(Path(line).expanduser())
    return out

def _wipe(path):
    if not path.exists() and not path.is_symlink(): return False
    if path.is_dir() and not path.is_symlink():          # dossier : on vide, on garde le dossier
        for child in path.iterdir():
            _wipe(child) if child.is_dir() else child.unlink(missing_ok=True)
    else:
        path.unlink(missing_ok=True)                     # fichier OU lien : on retire l'entrée
    return True

def wipe_paths(paths):
    cleared, errors = 0, []
    for path in paths:
        try:
            if _wipe(path): cleared += 1
        except OSError as e:
            errors.append(f"{path} : {e}")               # n'interrompt jamais sur une erreur
    return cleared, errors
```

Ce qui est bien fait : `is_symlink()` est testé **avant** de descendre (on ne suit jamais un lien hors de la zone visée) ; `missing_ok=True` rend l'opération idempotente ; les erreurs sont collectées au lieu d'interrompre ; la même fonction `wipe_paths` sert aussi à la liste de suppression avant compilation ISO (aucune seconde implémentation).

Le même module contient un garde-fou, `_abs`, qui n'accepte que des chemins absolus d'au moins deux niveaux (« jamais `""`, `/` ni `/var` »). Il est appliqué aux réglages de `services_reset_script`, mais **pas** aux lignes de la liste personnalisée : une ligne `~` ou `/home/utilisateur` y viderait le dossier visé (n° 14). Le fichier est édité volontairement par le mainteneur, le risque est une faute de frappe, pas une attaque.

---

## Ce qui n'est pas implémenté (vérifié par recherche dans le code)

Un cours « fondé sur ce qui est implémenté » doit aussi dire ce qui manque, pour ne pas le supposer :

| Absent | Constat | Conséquence |
|---|---|---|
| Corbeille | aucun `Gio.File.trash`, aucune bibliothèque de corbeille | toute suppression est définitive |
| Surveillance par le noyau | ni `Gio.FileMonitor`, ni `inotify`, ni `watchdog` | le watcher sonde chaque seconde (voir le complément sur le watcher) |
| Glisser-déposer | aucun `DragSource`/`DropTarget` dans `widgets/file_panel/` | on importe par le bouton, pas en déposant |
| Annuler une opération de fichier | aucune annulation dans `file_operations.py` | déplacer/supprimer ne se défait pas |
| Détection d'une modification externe du fichier ouvert | `st_mtime` n'est lu que par le watcher et trois modules serveur/NFS | un fichier modifié ailleurs n'avertit pas l'éditeur |
| Détection d'encodage | ni `chardet` ni `charset_normalizer` | UTF-8 strict (leçon 11) |
| Verrouillage de fichier | `fcntl`/`flock` seulement dans `terminal_tty.py` | deux instances peuvent écrire le même fichier |

### À propos du watcher (complément de la leçon 4)

La leçon 4 traite l'affichage ; voici le mécanisme de surveillance, car il explique plusieurs lignes du tableau ci-dessus.

```python
# watcher.py :: FileWatcher(threading.Thread)
def run(self):
    self._update_snapshot()                       # scan initial, sur SON thread
    while self.running:
        time.sleep(1.0)
        current_files = {}
        for p in self.root_path.rglob('*'):
            if p.is_file() and p.suffix not in ('.bak', '.tmp'):
                current_files[str(p)] = p.stat().st_mtime
        # (simplifié) ajout, suppression ou mtime différent d'un fichier => changement
        if changement:
            self.snapshot = current_files
            self._schedule_refresh()              # debounce 0,8 s via threading.Timer
```

Chaque seconde, il liste **tous** les fichiers du projet, compare avec la liste précédente (ajouts, suppressions, `mtime` différent) et, s'il y a un changement, déclenche un rafraîchissement après 0,8 s de calme (`threading.Timer`, pour regrouper une rafale d'événements). Le rappel passe par `GLib.idle_add`, donc l'interface est touchée sur le bon thread. Le panneau relaie aussi un événement `file.changed` aux plugins (`event_cb`). Trois limites de lecture : `rglob('*')` descend dans `.git`, `node_modules`, `.venv` (`IGNORED_DIRS` n'est pas appliqué ici) ; la comparaison repose sur `mtime` seul (une modification dans la même granularité de date passe inaperçue) ; et une opération de l'application déclenche *deux* rafraîchissements (le sien et celui du watcher), que `StaleGuard` rend inoffensifs.

---

## Points à vérifier

Marqueur : **[bac à sable]** = comportement de la bibliothèque standard vérifié par un petit script (Python 3.12.3, pas l'application) ; **[lecture]** = observation de lecture du code, à confirmer sur une machine.

1. **[bac à sable]** `_save_file` : un fichier `0o755` redevient `0o644` après enregistrement (`write_text` + `shutil.move`). Piste : `shutil.copymode`.
2. **[bac à sable]** `_save_file` sur un lien symbolique : le lien est remplacé par un fichier ordinaire.
3. **[bac à sable]** Nom du `.tmp` : `app.py` et `app.js` donnent le même `app.<horodatage>.tmp` (collision possible seulement si deux enregistrements tombent dans la même seconde).
4. **[bac à sable]** Garde « dans lui-même » à base de chaînes : `a` → `ab` refusé à tort, dans `_paste_clipboard` (`in`) et `_on_bulk_move_dest` (`startswith`).
5. **[bac à sable]** `shutil.move` et `shutil.copy2` écrasent sans prévenir ; `copytree` échoue si la destination existe. Seul l'import a une case « écraser ».
6. **[bac à sable]** Création de fichier sans validation du nom : `../x.py` et `/chemin/absolu.py` sortent du projet ; `_rename_item` refuse `/` et `\`.
7. **[bac à sable]** `gyboard._extract_zip_to` (utilisée par `install_gyboard`) n'empêche pas un membre `../…` de sortir du dossier cible ; `extractall` (utilisée par `unpack_to_memory`) le neutralise.
8. **[lecture]** `FileWatcher` parcourt aussi `.git`, `node_modules`, `.venv` toutes les secondes ; le coût est à mesurer sur un gros projet (commande 4 ci-dessous).
9. **[lecture]** Après créer/supprimer/renommer/coller/déplacer, `load_project` est appelé au lieu de `_refresh_tree` : l'arbre se replie et le watcher est redémarré. À constater à l'écran.
10. **[lecture]** `_on_bulk_move_dest` : les éléments sautés comptent comme des erreurs (`errors.append(None)`), le toast « N/M » est faux dans ce cas.
11. **[lecture]** `_save_file` est synchrone sur le thread GTK ; sur un disque lent ou un montage NFS (le projet en gère), l'interface peut se figer le temps de la copie `.bak` et de l'écriture.
12. **[lecture]** `_on_import_files_selected` : `Path(files.get_item(i).get_path())` n'est pas dans le `try` ; un fichier non local (`get_path()` vaut `None`) lèverait `TypeError`.
13. **[lecture]** « Ouvrir avec » : URI `file://{path}` non encodée ; commande personnalisée passée en un seul argument (`[cmd, path]`, pas de `shlex.split`). **[bac à sable]** pour la partie suppression de lien : `shutil.rmtree` refuse un lien symbolique, que `Path.is_dir()` considère comme un dossier.
14. **[lecture]** `maintenance_cleanup._read_path_list` n'applique pas le garde-fou `_abs` : une ligne `~` viderait le dossier personnel.
15. **[lecture]** `tempfile.mktemp` dans `gyboard.py` (deux endroits) : préférer `mkstemp` / `NamedTemporaryFile`.

## Aide-mémoire de patrons

| Besoin | Patron du projet | Où |
|---|---|---|
| Travail long sans geler | `run_async(_work, on_done, on_error)` | `async_utils.py` |
| Résultat périmé | `StaleGuard` + `invalidate()` explicite, ou compteur `_load_token` | `panel.py`, `block_editor_view.py` |
| Dialogue de confirmation | `dialog.destroy()` **en premier** dans `_on_done` et `_on_error` | `file_operations.py` |
| Action sur N éléments | tuple `(errors, skipped, done)`, une erreur n'arrête pas les suivants | `_show_import_dest_dialog` |
| Sélecteur natif | `*_finish` dans un `try`, `retract_after` | `file_operations.py`, `config.py` |
| Écriture sûre | fichier à côté, `fsync`, `os.replace`, droits à la création | modèle `_atomic_write` (voir plus haut) |
| Fichier volumineux | lecture bornée, décodeur incrémental, `r+b` + `seek` | `system_explorer_dialog.py` |
| Texte ou binaire | octet nul dans les 8 premiers Ko | `_looks_binary` |
| Décision de suppression | marqueur lisible sur le disque | `.gscode_origin` |
| Dossier de travail temporaire | `/dev/shm` testé avant usage | `gyboard.get_memory_workdir_root` |
| Supprimer sans suivre les liens | tester `is_symlink()` avant `is_dir()` | `maintenance_cleanup._wipe` |

## Commandes de contrôle

Sur une machine, pour confirmer les points ci-dessus (aucune ne modifie le projet) :

```bash
# 1. Droits d'un script avant/après un enregistrement depuis l'éditeur
stat -c '%a %n' mon_projet/run.sh

# 2. Combien de sauvegardes .bak s'accumulent
find mon_projet -name '*.bak' | wc -l

# 3. Liens symboliques du projet (ils sont suivis par le scan et remplacés à l'enregistrement)
find mon_projet -type l -printf '%p -> %l\n'

# 4. Ce que le watcher parcourt vraiment, avec et sans les dossiers ignorés
python3 - <<'EOF'
from pathlib import Path
import time
root = Path("mon_projet")
ign = {"__pycache__", "node_modules", ".git", ".venv", "venv"}
t = time.perf_counter(); tous = [p for p in root.rglob("*") if p.is_file()]; a = time.perf_counter() - t
utiles = [p for p in tous if not (set(p.relative_to(root).parts) & ign)]
print(len(tous), "fichiers parcourus par le watcher,", len(utiles), "hors dossiers ignorés,", f"{a:.2f} s par passe")
EOF

# 5. Taille de la liste d'effacement et chemins qu'elle contient (relire avant de lancer le nettoyage)
cat conf/cleanup_custom_list.txt
```

## Exercices

1. **`safe_join`.** Écrire `safe_join(root: Path, name: str) -> Path` qui renvoie `root / name` ou lève `ValueError` si le résultat sort de `root` (noms `..`, chemins absolus). Indice : `p = (root / name).resolve()` puis `p.is_relative_to(root.resolve())`. Tester avec les trois noms de la leçon 6.
2. **`is_inside`.** Écrire `is_inside(src, dest_dir)` vrai si `dest_dir` est `src` ou un de ses descendants. Tester `a` → `ab` (faux), `a` → `a/b` (vrai), `a` → `a` (vrai). Remplacer les deux gardes de la leçon 8.
3. **Enregistrement qui garde les droits.** Réécrire le cœur de `_save_file` en s'inspirant de `_atomic_write` : `.tmp` unique, `shutil.copymode(original, tmp)`, `fsync`, `os.replace`. Ajouter la résolution d'un lien : `os.path.realpath(current_file)`. Vérifier avec `stat -c '%a'` avant/après.
4. **Test sans GTK.** Écrire un test (`unittest`) qui crée un dossier temporaire avec des sous-dossiers, `.git/` et `node_modules/`, appelle `scan_project_tree` puis `render_tree_text`, et vérifie que les dossiers ignorés sont absents et que dossiers précèdent fichiers. Comparer avec la sortie de `tree`.
5. **Extraction sûre.** Écrire `safe_extract(zf, target)` qui refuse tout membre dont `(target / name).resolve()` n'est pas dans `target.resolve()`, puis qui écrit par blocs (`zf.open(member)` + `shutil.copyfileobj`) au lieu de `zf.read`. Tester avec l'archive piégée de la leçon 15.

Corrigé de l'exercice 1 :

```python
def safe_join(root, name):
    root = Path(root).resolve()
    p = (root / name).resolve()
    if not p.is_relative_to(root):
        raise ValueError(f"{name!r} sort de {root}")
    return p
```

Corrigé de l'exercice 2 :

```python
def is_inside(src, dest_dir):
    return Path(dest_dir).resolve().is_relative_to(Path(src).resolve())
```
