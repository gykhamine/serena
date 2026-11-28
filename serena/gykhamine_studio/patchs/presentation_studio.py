"""Studio de présentations : icônes (ui_icons), textes fr/en, bouton de la barre d'activité et ouverture des .gspres. Idempotent."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = "widgets/presentation_studio.py:"
ICONS = {  # clé : (icône GTK symbolique, fr, en)
    "pres_new": ("document-new-symbolic", "Nouvelle présentation", "New presentation"),
    "pres_open": ("document-open-symbolic", "Ouvrir une présentation (.gspres ou PowerPoint .pptx)", "Open a presentation (.gspres or PowerPoint .pptx)"),
    "pres_save": ("document-save-symbolic", "Enregistrer la présentation", "Save the presentation"),
    "pres_add": ("list-add-symbolic", "Ajouter une diapositive", "Add a slide"),
    "pres_dup": ("edit-copy-symbolic", "Dupliquer la diapositive", "Duplicate the slide"),
    "pres_up": ("go-up-symbolic", "Monter", "Move up"),
    "pres_down": ("go-down-symbolic", "Descendre", "Move down"),
    "pres_text": ("insert-text-symbolic", "Ajouter un texte", "Add a text"),
    "pres_image": ("insert-image-symbolic", "Ajouter une image", "Add an image"),
    "pres_shape": ("insert-object-symbolic", "Ajouter une forme", "Add a shape"),
    "pres_pptx": ("x-office-presentation-symbolic", "Exporter en fichier PowerPoint animé", "Export as an animated PowerPoint file"),
    "pres_images": ("image-x-generic-symbolic", "Exporter chaque diapositive en image PNG", "Export each slide as a PNG image"),
    "pres_undo": ("edit-undo-symbolic", "Annuler (Ctrl+Z)", "Undo (Ctrl+Z)"),
    "pres_redo": ("edit-redo-symbolic", "Rétablir (Ctrl+Y)", "Redo (Ctrl+Y)"),
    "pres_cut": ("edit-cut-symbolic", "Couper (Ctrl+X)", "Cut (Ctrl+X)"),
    "pres_copy": ("edit-copy-symbolic", "Copier (Ctrl+C)", "Copy (Ctrl+C)"),
    "pres_paste": ("edit-paste-symbolic", "Coller (Ctrl+V)", "Paste (Ctrl+V)"),
    "pres_dup_el": ("list-add-symbolic", "Dupliquer (Ctrl+D)", "Duplicate (Ctrl+D)"),
    "pres_group": ("view-grid-symbolic", "Grouper (Ctrl+G)", "Group (Ctrl+G)"),
    "pres_ungroup": ("view-app-grid-symbolic", "Dégrouper (Ctrl+Maj+G)", "Ungroup (Ctrl+Shift+G)"),
    "pres_front": ("go-top-symbolic", "Mettre tout devant", "Bring to front"),
    "pres_back": ("go-bottom-symbolic", "Mettre tout derrière", "Send to back"),
    "pres_al_left": ("format-justify-left-symbolic", "Aligner à gauche", "Align left"),
    "pres_al_hcenter": ("format-justify-center-symbolic", "Centrer horizontalement", "Center horizontally"),
    "pres_al_right": ("format-justify-right-symbolic", "Aligner à droite", "Align right"),
    "pres_al_top": ("format-indent-less-symbolic", "Aligner en haut", "Align top"),
    "pres_al_vcenter": ("format-justify-fill-symbolic", "Centrer verticalement", "Center vertically"),
    "pres_al_bottom": ("format-indent-more-symbolic", "Aligner en bas", "Align bottom"),
    "pres_dist_h": ("object-flip-horizontal-symbolic", "Répartir horizontalement", "Distribute horizontally"),
    "pres_dist_v": ("object-flip-vertical-symbolic", "Répartir verticalement", "Distribute vertically"),
    "pres_table": ("x-office-spreadsheet-symbolic", "Ajouter un tableau", "Add a table"),
    "pres_chart": ("x-office-drawing-symbolic", "Ajouter un graphique", "Add a chart"),
    "pres_bold": ("format-text-bold-symbolic", "Gras (Ctrl+B)", "Bold (Ctrl+B)"),
    "pres_italic": ("format-text-italic-symbolic", "Italique (Ctrl+I)", "Italic (Ctrl+I)"),
    "pres_underline": ("format-text-underline-symbolic", "Souligné (Ctrl+U)", "Underline (Ctrl+U)"),
    "pres_clear": ("edit-clear-symbolic", "Revenir au style du tableau", "Back to the table style"),
    "pres_bullets": ("view-list-bullet-symbolic", "Puces", "Bullets"),
    "pres_numbers": ("view-list-ordered-symbolic", "Numérotation", "Numbering"),
    "pres_row_add": ("list-add-symbolic", "Ajouter une ligne", "Add a row"),
    "pres_row_del": ("list-remove-symbolic", "Retirer la dernière ligne", "Remove the last row"),
    "pres_col_add": ("list-add-symbolic", "Ajouter une colonne", "Add a column"),
    "pres_col_del": ("list-remove-symbolic", "Retirer la dernière colonne", "Remove the last column"),
    "pres_mp4": ("video-x-generic-symbolic", "Exporter en vidéo MP4", "Export as an MP4 video"),
}
TEXTS = {  # clé : (fr, en)
    "untitled": ("Sans titre.gspres", "Untitled.gspres"),
    "fmt_desktop": ("Ordinateur (16:9, 1920×1080)", "Computer (16:9, 1920×1080)"),
    "fmt_mobile": ("Mobile portrait (9:16, 1080×1920)", "Mobile portrait (9:16, 1080×1920)"),
    "fps": ("Images/s", "Frames/s"),
    "audio": ("Musique ou son de fond", "Background music or sound"),
    "audio_none": ("Aucun son", "No sound"),
    "export_pptx": ("PowerPoint", "PowerPoint"),
    "export_images": ("Images", "Images"),
    "export_mp4": ("MP4", "MP4"),
    "slide": ("Diapositive", "Slide"),
    "elements": ("Éléments", "Elements"),
    "slide_duration": ("Durée (s)", "Duration (s)"),
    "transition": ("Transition", "Transition"),
    "tr_none": ("Aucune", "None"), "tr_fade": ("Fondu", "Fade"), "tr_push": ("Poussée", "Push"),
    "slide_bg": ("Couleur de fond", "Background color"),
    "notes": ("Notes de l'orateur", "Speaker notes"), "rotation": ("Rotation (degrés)", "Rotation (degrees)"),
    "cell_help": ("Cliquez dans une case, puis mettez en forme :", "Click in a cell, then format:"),
    "sc_cell": ("La case", "The cell"), "sc_row": ("Sa ligne", "Its row"), "sc_col": ("Sa colonne", "Its column"),
    "el_table": ("Tableau", "Table"), "el_chart": ("Graphique", "Chart"), "grouped": ("groupe", "group"),
    "italic": ("Italique", "Italic"), "underline": ("Souligné", "Underline"),
    "chart_type": ("Type de graphique", "Chart type"), "ch_bar": ("Histogramme", "Columns"), "ch_line": ("Courbes", "Lines"), "ch_pie": ("Secteurs", "Pie"),
    "chart_help": ("1re ligne : noms des séries. 1re colonne : catégories.", "1st row: series names. 1st column: categories."),
    "head_color": ("Couleur de l'en-tête", "Header color"), "fill_color": ("Couleur des cases", "Cell color"),
    "sel_color": ("Couleur des mots sélectionnés", "Color of the selected words"), "sel_size": ("Taille des mots sélectionnés", "Size of the selected words"),
    "selected": ("{0} éléments sélectionnés", "{0} items selected"),
    "el_text": ("Texte", "Text"), "el_image": ("Image", "Image"), "el_shape": ("Forme", "Shape"),
    "content": ("Texte", "Text"),
    "image_file": ("Image", "Image"),
    "choose": ("Choisir…", "Choose…"),
    "pos_x": ("Gauche (%)", "Left (%)"), "pos_y": ("Haut (%)", "Top (%)"), "pos_w": ("Largeur (%)", "Width (%)"), "pos_h": ("Hauteur (%)", "Height (%)"),
    "size": ("Taille (% de la hauteur)", "Size (% of height)"),
    "color": ("Couleur", "Color"),
    "bold": ("Gras", "Bold"),
    "align": ("Alignement", "Alignment"),
    "al_left": ("Gauche", "Left"), "al_center": ("Centré", "Center"), "al_right": ("Droite", "Right"),
    "font": ("Police", "Font"),
    "radius": ("Coins arrondis", "Rounded corners"),
    "anim": ("Animation d'entrée", "Entrance animation"),
    "an_none": ("Aucune", "None"), "an_fade": ("Fondu", "Fade"), "an_slide_left": ("Glisse depuis la gauche", "Slide from the left"),
    "an_slide_right": ("Glisse depuis la droite", "Slide from the right"), "an_slide_up": ("Glisse depuis le haut", "Slide from the top"),
    "an_slide_down": ("Glisse depuis le bas", "Slide from the bottom"), "an_zoom": ("Zoom", "Zoom"),
    "delay": ("Délai (s)", "Delay (s)"), "dur": ("Durée de l'animation (s)", "Animation duration (s)"),
    "default_title": ("Titre de la présentation", "Presentation title"),
    "default_text": ("Votre texte", "Your text"),
    "play": ("Lire la présentation depuis cette diapositive", "Play the presentation from this slide"),
    "missing": ("Impossible : il manque {0}. Installez-le avec pip (ou la commande Linux), puis réessayez.", "Cannot continue: {0} is missing. Install it with pip (or the Linux command), then try again."),
    "error": ("Erreur : {0}", "Error: {0}"),
    "exported": ("Exporté : {0}", "Exported: {0}"),
    "discard_title": ("Modifications non enregistrées", "Unsaved changes"),
    "discard_body": ("Enregistrer la présentation avant de continuer ?", "Save the presentation before continuing?"),
    "cancel": ("Annuler", "Cancel"), "discard": ("Ne pas enregistrer", "Don't save"), "save": ("Enregistrer", "Save"),
    "open": ("Ouvrir une présentation", "Open a presentation"),
    "rendering": ("Création de la vidéo…", "Creating the video…"),
    "stop": ("Arrêter", "Stop"),
    "import_lost": ("{0} élément(s) non pris en charge (objets incorporés, médias, traits, graphiques spéciaux…) ignoré(s). À l'enregistrement, l'original est gardé en .original.pptx.", "{0} unsupported item(s) (embedded objects, media, lines, special charts…) ignored. On save, the original is kept as .original.pptx."),
    "cancelled": ("Export interrompu.", "Export stopped."),
}
ACT = {"widgets/activity_bar.py:presentations": ("Présentations et motion design (.gspres)", "Presentations and motion design (.gspres)")}


def _write(code, entries):
    f = ROOT / "i18n_defaults" / f"{code}.json"
    d = json.loads(f.read_text(encoding="utf-8")); d.update(entries)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sub(rel, old, new):
    f = ROOT / rel; s = f.read_text(encoding="utf-8")
    if new.strip() in s: return  # déjà appliqué
    assert old in s, (rel, old)
    f.write_text(s.replace(old, new, 1), encoding="utf-8")


def _icons():
    f = ROOT / "ui_icons.py"; s = f.read_text(encoding="utf-8")
    new = "".join(f'    "{k}": ("{v[0]}", "ui_icons.py:{k}"),\n' for k, v in ICONS.items() if f'"{k}":' not in s)
    if new: _sub("ui_icons.py", '    "sys_automation":', new + '    "sys_automation":')
    _sub("ui_icons.py", '    "🖼":', '    "🎬":   "video-x-generic-symbolic",\n    "🖼":')


def _wiring():
    _sub("widgets/activity_bar.py", "on_settings=None, on_notebook=None):", "on_settings=None, on_notebook=None, on_presentations=None):")
    _sub("widgets/activity_bar.py", '(on_notebook, "📓", "widgets/activity_bar.py:notebook", "gy-band-nb")):',
         '(on_notebook, "📓", "widgets/activity_bar.py:notebook", "gy-band-nb"),\n                                     (on_presentations, "🎬", "widgets/activity_bar.py:presentations", "gy-band-nb")):')
    _sub("app/core.py", "            on_notebook=self._open_native_notebook,\n", "            on_notebook=self._open_native_notebook,\n            on_presentations=self._open_presentations,\n")
    _sub("app/workspace.py", "    def _open_env_mount(self, *_):",
         '    def _open_presentations(self, path=None, *_):\n        """Barre d\'activité : studio de présentations et de motion design (widgets/presentation_studio.py), fichiers .gspres."""\n'
         '        from ..widgets.presentation_studio import open_studio\n        open_studio(self, path)\n\n    def _open_env_mount(self, *_):')
    _sub("app/workspace.py", '        if path.suffix.lower() == ".ipynb":  # notebook Jupyter',
         '        if path.suffix.lower() in (".gspres", ".pptx"):  # présentation : studio natif (widgets/presentation_studio.py)\n            return self._open_presentations(path)\n        if path.suffix.lower() == ".ipynb":  # notebook Jupyter')
    _sub("app/workspace.py", '        if path.suffix.lower() == ".ipynb":\n            from ..widgets.notebook_launcher import open_native\n            return open_native(self, path)\n        self.editor_view.load_file(path, line)',
         '        if path.suffix.lower() in (".gspres", ".pptx"):\n            return self._open_presentations(path)\n        if path.suffix.lower() == ".ipynb":\n            from ..widgets.notebook_launcher import open_native\n            return open_native(self, path)\n        self.editor_view.load_file(path, line)')


if __name__ == "__main__":
    _icons(); _wiring()
    for i, code in enumerate(("fr", "en")):
        e = {f"ui_icons.py:{k}": v[1 + i] for k, v in ICONS.items()}
        e.update({V + k: v[i] for k, v in TEXTS.items()}); e.update({k: v[i] for k, v in ACT.items()})
        _write(code, e)
    print("OK")
