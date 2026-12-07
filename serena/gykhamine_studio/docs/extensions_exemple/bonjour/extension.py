"""Extension d'exemple : copier le dossier « bonjour » dans <dossier plugins>/extensions/ pour l'essayer."""


def activate(api):
    # 1. réagir à un événement de l'application
    api.on("file.saved", lambda evt: api.toast("Enregistré : " + str(evt["data"].get("path", ""))))

    # 2. ajouter une commande (palette/menus via l'action « app.ext-bonjour-dire ») et un raccourci
    api.add_command("dire", "Dire bonjour", lambda: api.toast("Bonjour !"), accel="<Ctrl><Alt>b")

    # 3. ajouter un bouton dans la barre d'outils de l'éditeur
    api.add_button("editor.toolbar", lambda: api.run_command("dire"), icon="face-smile-symbolic", tooltip="Dire bonjour")

    # 4. modifier un comportement : ici, observer chaque ouverture de fichier dans l'éditeur (sans rien changer)
    if api.editor is not None:
        api.after(api.editor, "load_file", lambda res, path, *a, **k: api.log("ouvert : " + str(path)))

    # 5. mémoire persistante de l'extension
    n = api.storage.get("lancements", 0) + 1
    api.storage.set("lancements", n)
    api.log(f"lancement n°{n}")
