# Extensions (tunnel d'intégration)

Un plugin « extension » s'intègre **dans** l'interface (éditeur, panneau de contrôle, panneau fichiers, événements), comme une extension VS Code. Ajout pur : sans dossier `extensions/`, rien ne change. Les plugins-fenêtres historiques (`plugins/*.py`) ne sont pas touchés.

Installation : `<dossier plugins>/extensions/<id>/extension.py` (+ `extension.json` facultatif : `{"name","version","api","enabled"}`), ou `<id>.py` seul. Exemple prêt à copier : `docs/extensions_exemple/bonjour/`.

```python
def activate(api):                       # obligatoire
    api.on("file.saved", lambda evt: ...)                         # événements (« file.* » accepté)
    api.add_command("id", "Titre", cb, accel="<Ctrl><Alt>b")      # commande + raccourci
    api.add_button("editor.toolbar", cb, icon="face-smile-symbolic")   # zones : editor.toolbar, editor.tabs, control_panel, file_panel
    api.wrap(api.editor, "load_file", lambda orig, path, *a, **k: orig(path, *a, **k))   # changer un comportement
    api.before(obj, "m", cb)  # api.CANCEL annule l'appel ; api.after(obj, "m", cb)
    api.add_css(".x {…}"); api.timeout(ms, cb); api.run_async(travail, on_done); api.storage.set("k", 1)
def deactivate(): ...                    # facultatif : tout ce qui est passé par `api` est retiré tout seul
```

Accès direct aux objets réels : `api.window`, `api.editor`, `api.files`, `api.control_panel`, `api.app`. L'application peut exposer une nouvelle zone : `app.extensions.register_area("nom", lambda app: conteneur)`.

Garanties : chargement en fond puis `activate` en idle ; événements remis au thread GTK (l'émetteur n'attend jamais) ; toute exception est journalisée, jamais propagée ; un `wrap` en échec retombe sur l'original (appelé une seule fois) ; 5 erreurs = l'extension est désactivée seule et tout est restauré ; appels > 150 ms signalés dans le journal. Une extension tourne dans le processus, avec les droits de l'application : n'installer que des extensions de confiance.

Gestion : `app.extensions.status()`, `.set_enabled(id, bool)` (mémorisé dans `extensions/disabled.json`), `.load(id)` (rechargement à chaud). Désactivation globale : config `extensions_enabled = false`.
