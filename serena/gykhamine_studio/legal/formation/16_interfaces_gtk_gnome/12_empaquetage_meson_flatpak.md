# 12 — Empaqueter : Meson, `.desktop`, icône et Flatpak

## Pourquoi ?
Un script `app.py` fonctionne sur ta machine. Pour qu'il apparaisse dans la **grille d'applications** de GNOME, avec son icône et ses réglages, il faut l'**installer** proprement. Le moyen standard : un projet **Meson** distribué en **Flatpak**.

> Conseil pratique : crée le projet avec **GNOME Builder** (modèle « GNOME Application », langage Python ou JavaScript). Il génère un squelette correct. Ce README explique ce que contient ce squelette.

## Structure typique
```
org.exemple.Notes/
├── meson.build                          # projet
├── org.exemple.Notes.json               # manifeste Flatpak
├── data/
│   ├── meson.build
│   ├── org.exemple.Notes.desktop.in     # lanceur
│   ├── org.exemple.Notes.metainfo.xml.in  # description pour les logithèques
│   ├── org.exemple.Notes.gschema.xml    # réglages (README 11)
│   └── icons/hicolor/
│       ├── scalable/apps/org.exemple.Notes.svg
│       └── symbolic/apps/org.exemple.Notes-symbolic.svg
├── src/
│   ├── meson.build
│   ├── notes.in                         # script de lancement
│   ├── main.py                          # Application
│   ├── window.py                        # Fenetre
│   ├── window.blp                       # interface (README 08)
│   ├── style.css
│   └── notes.gresource.xml
└── po/                                  # traductions
```

## Le fichier `.desktop`
Il rend l'application visible dans le système. **Son nom doit être l'`application_id`.**
```ini
[Desktop Entry]
Name=Notes
Comment=Prendre des notes
Exec=notes
Icon=org.exemple.Notes
Terminal=false
Type=Application
Categories=GNOME;GTK;Utility;
StartupNotify=true
```

## Le projet Meson (squelette)
`meson.build` (racine) :
```meson
project('notes', version: '0.1.0', meson_version: '>= 1.0.0')

python = import('python')
gnome  = import('gnome')
i18n   = import('i18n')

subdir('data')
subdir('src')

gnome.post_install(
  glib_compile_schemas: true,
  gtk_update_icon_cache: true,
  update_desktop_database: true,
)
```
`src/meson.build` (idée générale) :
```meson
pkgdatadir = get_option('prefix') / get_option('datadir') / meson.project_name()

gnome.compile_resources('notes',
  'notes.gresource.xml',
  gresource_bundle: true, install: true, install_dir: pkgdatadir)

python_sources = ['main.py', 'window.py']
install_data(python_sources, install_dir: pkgdatadir / 'notes')
# + configure_file() pour générer le script de lancement `notes`
```
Les détails (script de lancement, chemins, Blueprint) sont délicats : pars du modèle de Builder plutôt que de les réécrire à la main.

## Flatpak : manifeste
`org.exemple.Notes.json` :
```json
{
  "app-id": "org.exemple.Notes",
  "runtime": "org.gnome.Platform",
  "runtime-version": "51",
  "sdk": "org.gnome.Sdk",
  "command": "notes",
  "finish-args": [
    "--share=ipc",
    "--socket=fallback-x11",
    "--socket=wayland",
    "--device=dri"
  ],
  "modules": [
    {
      "name": "notes",
      "buildsystem": "meson",
      "sources": [ { "type": "dir", "path": "." } ]
    }
  ]
}
```
- `runtime-version` = la version de GNOME visée (ici 51) ;
- `finish-args` : les **permissions**. Demande le **minimum**. Pas `--filesystem=home` si un portail suffit (`Gtk.FileDialog`).

Commandes :
```bash
flatpak install flathub org.gnome.Platform//51 org.gnome.Sdk//51
flatpak-builder --user --install --force-clean build-dir org.exemple.Notes.json
flatpak run org.exemple.Notes
```
Avantage : la même application tourne sur toutes les distributions, avec la version de GTK/libadwaita du **runtime** (pas celle du système).

## Traductions (gettext)
Dans le code :
```python
import gettext
_ = gettext.gettext
bouton = Gtk.Button(label=_("Enregistrer"))
```
En Blueprint : `label: _("Enregistrer");`. Les fichiers `po/fr.po` sont générés avec `xgettext` / `meson` (`meson compile notes-pot`, `notes-update-po`). Écris tes chaînes sources dans **une** langue et traduis ensuite.

## Métadonnées (`metainfo`)
Fichier XML (AppStream) : nom, résumé, description, captures d'écran, licence, versions. Indispensable pour GNOME Software et Flathub. Valide-le avec `appstreamcli validate`.

## Publier
- **Flathub** : dépôt central Flatpak. Il impose les métadonnées, une licence libre claire, des permissions minimales et le respect de la HIG.
- Alternative : paquet de distribution, ou dépôt Flatpak personnel.

## Lancer en développement sans empaqueter
```bash
GSETTINGS_SCHEMA_DIR=./data python3 src/main.py
```
(après `glib-compile-schemas data/`) ; ou « Exécuter » dans GNOME Builder.

## À retenir
`.desktop` + icône + `metainfo` + schéma = une vraie application. Meson installe ; Flatpak isole et distribue. Pars du modèle de Builder. Permissions minimales.

## Exercices
1. Crée un projet « GNOME Application » (Python) dans Builder et lis les fichiers générés.
2. Ajoute une chaîne traduisible et sa traduction française.
3. Construis le Flatpak avec `flatpak-builder` et lance-le.
