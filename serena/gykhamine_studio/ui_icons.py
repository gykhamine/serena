"""Catalogue partagé « icône + hoverdoc » pour les boutons d'action.
=====================================================================
But : un SEUL endroit qui décide, pour une action donnée (« renommer »,
« enregistrer », « démarrer une capture », etc.), quelle icône symbolique
GTK afficher et quel texte de survol (tooltip) expliquer — au lieu que
chaque dialogue choisisse au coup par coup un emoji + un mot.

Deux familles de boutons consomment ce catalogue :
  1. Les boutons "émoji + texte" (ex. Gtk.Button(label=t("ui_icons.py:9:56"))) —
     remplacés par une vraie icône symbolique + le texte en tooltip.
  2. Les boutons "..." (ex. le bouton paramètre-reste JS) — mêmes clés,
     même fonction : on leur trouve un contexte, un hoverdoc et une
     icône au lieu de laisser le libellé brut "...".

Usage :
    from ..ui_icons import icon_button
    btn = icon_button("rename")                      # Gtk.Button
    btn = icon_button("save_to_file", suggested=True)  # bouton d'action principale
    btn = icon_button("js_rest_param", label="...")    # garde un libellé texte + icône

Chaque entrée de ACTION_ICONS est : clé -> (icon_name GTK symbolique, tooltip FR).
"""
from __future__ import annotations
from .i18n import tf
from .i18n import t, t_const

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango
from pathlib import Path

# ── Icônes embarquées (dossier icon/hicolor/…) ───────────────────────────
# Les noms d'icônes de ce catalogue sont cherchés par GTK dans le thème du SYSTÈME ; selon sa version
# (Adwaita récent, thème tiers…) certains fichiers manquent et le bouton s'affiche vide. Le dossier
# icon/ du projet contient donc une copie de chaque icône utilisée (thème « hicolor », le thème de
# repli de GTK) : le thème du système garde la priorité, la copie embarquée ne sert qu'en l'absence.
_ICONES_EMBARQUEES = {"fait": False}


def _signaler_icones_introuvables(affichage) -> None:
    """Une fois au démarrage : écrit dans le journal chaque icône du catalogue que GTK ne trouve NI dans le thème du système
    NI dans icon/ (bouton qui s'afficherait vide). Ne bloque jamais l'application."""
    try:
        theme = Gtk.IconTheme.get_for_display(affichage)
        absentes = sorted({ic for ic, _tip in ACTION_ICONS.values() if ic and not theme.has_icon(ic)})
        if absentes:
            from .config import global_log
            global_log("⚠️ Icônes introuvables (boutons vides) : " + ", ".join(absentes))
    except Exception:
        pass


def register_bundled_icons() -> None:
    """Déclare icon/ à GTK comme dossier de repli des icônes. Idempotent ; sans effet tant qu'aucun
    affichage n'existe (rappelé au démarrage de l'application et à chaque resolve())."""
    if _ICONES_EMBARQUEES["fait"]:
        return
    try:
        from gi.repository import Gdk
        affichage = Gdk.Display.get_default()
        dossier = Path(__file__).parent / "icon"
        if affichage is None or not dossier.is_dir():
            return
        Gtk.IconTheme.get_for_display(affichage).add_search_path(str(dossier))
        _ICONES_EMBARQUEES["fait"] = True
        _signaler_icones_introuvables(affichage)
    except Exception:
        pass

# ── Catalogue action → (icône symbolique, hoverdoc) ──────────────────────
ACTION_ICONS: dict[str, tuple[str, str]] = {
    "hdr_panel":           ("open-menu-symbolic", "ui_icons.py:hdr_panel"),
    "panel_expand":        ("pan-down-symbolic", "ui_icons.py:panel_expand"),
    "panel_collapse":      ("pan-up-symbolic", "ui_icons.py:panel_collapse"),
    # Découpe visuelle d'un bloc long en sous-blocs (block_expand.py) : bouton de la rangée d'actions de chaque bloc
    "block_expand":        ("format-indent-more-symbolic", "ui_icons.py:block_expand"),
    "block_collapse":      ("format-indent-less-symbolic", "ui_icons.py:block_collapse"),
    # Édition / gestion de fichiers et d'entités
    "rename":              ("document-edit-symbolic", "Renommer"),
    "zoom_out":            ("zoom-out-symbolic", "ui_icons.py:zoom_out"),
    "zoom_reset":          ("zoom-original-symbolic", "ui_icons.py:zoom_reset"),
    "zoom_in":             ("zoom-in-symbolic", "ui_icons.py:zoom_in"),
    "save_to_file":        ("document-save-symbolic", "Enregistrer les modifications dans le fichier"),
    "open_file":           ("document-open-symbolic", "Choisir un fichier sur le disque"),
    "open_folder":         ("folder-open-symbolic", "Choisir un dossier sur le disque"),
    "terms_accept":        ("emblem-ok-symbolic", "Accepter les conditions d'utilisation"),
    "delete":              ("user-trash-symbolic", "Supprimer"),
    "refresh":             ("view-refresh-symbolic", "Actualiser"),
    "search":              ("edit-find-symbolic", "Rechercher"),
    "export_pdf":          ("document-save-as-symbolic", "Exporter en PDF"),

    # Table / données
    "view_table":          ("view-list-symbolic", "Afficher les données de la table"),

    # Explication / documentation
    "explain":             ("help-about-symbolic", "Expliquer cet élément"),
    "translate_ai":        ("preferences-desktop-locale-symbolic", "Traduire ce bloc par IA"),
    "explore":             ("system-search-symbolic",
                             "Explorer (sous-modules/dossiers, fonctions, classes, méthodes)"),
    "documentation":       ("help-contents-symbolic", "Ouvrir la documentation associée"),

    # Navigation
    "back":                ("go-previous-symbolic", "Revenir à l'étape précédente"),
    "preview_toggle":      ("view-reveal-symbolic", "Afficher/masquer l'aperçu rendu"),
    "count_files":         ("text-x-generic-symbolic", "Nombre de fichiers"),
    "count_dirs":          ("folder-symbolic", "Nombre de dossiers"),
    "fichier_nocode":      ("applications-development-symbolic", "ui_icons.py:fichier_nocode"),   # tout le fichier ouvert en no-code
    "py_notebook":         ("view-list-ordered-symbolic", "ui_icons.py:py_notebook"),         # fichier Python -> notebook, un bloc = une cellule
    "md_open_nocode":      ("document-edit-symbolic",
                             "Ouvrir tout le fichier dans le constructeur No Code (édition + enregistrement)"),

    # Insertion / génération de code (no-code)
    "insert_in_code":      ("list-add-symbolic", "Insérer dans le code"),
    "generate_method":     ("applications-development-symbolic",
                             "Générer comme méthode de classe"),
    "pick_dependency":     ("view-list-symbolic", "Choisir un appel de dépendance"),

    # Réseau / capture
    "debug":               ("utilities-terminal-symbolic", "Informations de débogage"),
    "copy":                ("edit-copy-symbolic", "Copier dans le presse-papiers"),
    "open_console":        ("document-properties-symbolic", "Console applicative : ce que le système dit de l'application (stdout/stderr du processus)"),
    "process_manager":     ("view-list-symbolic", "ui_icons.py:process_manager"),
    "process_stop":        ("media-playback-stop-symbolic", "ui_icons.py:process_stop"),
    "process_stop_all":    ("process-stop-symbolic", "ui_icons.py:process_stop_all"),
    "process_clear":       ("edit-clear-all-symbolic", "ui_icons.py:process_clear"),
    "process_manager":     ("view-list-symbolic", "ui_icons.py:process_manager"),
    "process_stop":        ("media-playback-stop-symbolic", "ui_icons.py:process_stop"),
    "process_stop_all":    ("process-stop-symbolic", "ui_icons.py:process_stop_all"),
    "process_clear":       ("edit-clear-all-symbolic", "ui_icons.py:process_clear"),
    "dj_assist_projet":   ("emblem-system-symbolic", "ui_icons.py:dj_assist_projet"),
    "dj_assist_app":      ("folder-new-symbolic", "ui_icons.py:dj_assist_app"),
    "dj_assist_install": ("system-software-install-symbolic", "ui_icons.py:dj_assist_install"),
    "docker_manager":     ("package-x-generic-symbolic", "ui_icons.py:docker_manager"),
    "docker_run":         ("system-run-symbolic", "ui_icons.py:docker_run"),
    "docker_create":      ("list-add-symbolic", "ui_icons.py:docker_create"),
    "docker_pull":        ("folder-download-symbolic", "ui_icons.py:docker_pull"),
    "docker_start":       ("media-playback-start-symbolic", "ui_icons.py:docker_start"),
    "docker_stop":        ("media-playback-stop-symbolic", "ui_icons.py:docker_stop"),
    "docker_rename":      ("document-edit-symbolic", "ui_icons.py:docker_rename"),
    "docker_rm":          ("user-trash-symbolic", "ui_icons.py:docker_rm"),
    "docker_dockerfile":  ("text-x-generic-symbolic", "ui_icons.py:docker_dockerfile"),
    "docker_restart":     ("view-refresh-symbolic", "ui_icons.py:docker_restart"),
    "docker_logs":        ("document-properties-symbolic", "ui_icons.py:docker_logs"),
    "docker_edit":        ("preferences-other-symbolic", "ui_icons.py:docker_edit"),
    "docker_build":       ("emblem-system-symbolic", "ui_icons.py:docker_build"),
    "docker_load":        ("document-open-symbolic", "ui_icons.py:docker_load"),
    "docker_import":      ("insert-object-symbolic", "ui_icons.py:docker_import"),
    "docker_save":        ("document-save-symbolic", "ui_icons.py:docker_save"),
    "docker_export":      ("document-send-symbolic", "ui_icons.py:docker_export"),
    "docker_commit":      ("document-new-symbolic", "ui_icons.py:docker_commit"),
    "docker_data_root":   ("drive-harddisk-symbolic", "ui_icons.py:docker_data_root"),
    "capture_start":       ("media-playback-start-symbolic", "Démarrer la capture"),
    "capture_stop":        ("media-playback-stop-symbolic", "Arrêter"),
    "disassemble":         ("edit-find-symbolic", "Désassembler le binaire sélectionné"),
    "advanced_mode":       ("preferences-other-symbolic", "Basculer vers le mode avancé"),
    "hex_view":            ("format-text-symbolic",
                             "Affiche le binaire traduit en hexadécimal (texte) ; "
                             "c'est ce texte que reçoit l'IA"),

    # Boutons "type" listés dynamiquement (ex. constructeur C/C++) : icône
    # de type + nom réel en texte, tooltip = nature de l'élément.
    "cpp_function_item":  ("system-run-symbolic", "Fonction"),
    "cpp_struct_item":    ("view-grid-symbolic", "Structure / classe"),

    # Boutons emoji-seul déjà pourvus d'un tooltip contextuel local :
    # ici on ne fournit qu'une icône cohérente, le tooltip existant
    # (spécifique à chaque appelant) est conservé tel quel par le script
    # de migration plutôt que remplacé par une entrée générique.
    "doc_toggle":          ("help-contents-symbolic", "Documenter"),
    "apply_use":           ("emblem-ok-symbolic", "Utiliser"),
    "pick_catalog":        ("view-grid-symbolic", "Choisir dans le catalogue"),
    "add_item":            ("list-add-symbolic", "Ajouter"),
    "edit_logic":          ("applications-development-symbolic", "Éditer la logique"),

    # Cas "..." : paramètre-reste JS (...nom), garde un libellé texte + icône dédiée
    "js_rest_param":       ("view-continuous-symbolic", "Paramètre-reste (...nom)"),

    # Navigateur intégré (WebKitGTK)
    "browser_embedded":    ("applications-internet-symbolic", "Ouvrir le navigateur intégré"),
    "tor_toggle":          ("network-vpn-symbolic", "Router via Tor (.onion)"),
    "clear_history":       ("user-trash-symbolic", "Vider l'historique de navigation"),

    # Deeper : passerelle vers les IA web (widgets/deeper.py)
    # Boutons de maintenance discrets (barre de statut, à côté du dossier de travail)
    "status_bar_ctx_toggle": ("view-list-symbolic",
                              "Contextes réduits : afficher/masquer la bande (les dialogues réduits restent "
                              "ouverts en arrière-plan — ce bouton ne fait que replier/déplier leur liste, "
                              "jamais les fermer)"),
    "status_bar_focus_info": ("view-fullscreen-symbolic",
                              "Barre du bas : donner toute la place au nom du projet et du fichier "
                              "(masque les boutons d'outils) — recliquer pour les réafficher"),
    "status_bar_tools":    ("view-more-symbolic",
                            "ui_icons.py:status_bar_tools"),  # tooltip traduit par resolve()
    "maint_app_root":      ("user-home-symbolic", "Maintenance : ouvrir la racine de l'application comme projet (édition directe)"),
    "maint_conf":          ("emblem-system-symbolic", "Maintenance : éditer .conf (configurations par défaut, chargées au démarrage)"),
    "maint_cleanup":       ("edit-clear-all-symbolic", "Maintenance : nettoyer les traces d'utilisation (historiques, logs) — liste prédéfinie + liste personnalisée (conf/cleanup_custom_list.txt)"),
    "maint_services_reset": ("view-restore-symbolic", "Maintenance : remettre PostgreSQL, Redis, NFS, Nginx et Tor à zéro — arrête les services et supprime leurs résidus d'exécution (journaux, WAL archivés, pid, états NFS, caches Tor, blocs de l'application dans nginx.conf et torrc, file de tâches) ; bases, clés .onion et données utilisateur conservées"),
    "maint_cleanup_list":  ("view-list-symbolic", "Maintenance : éditer la liste personnalisée de fichiers/dossiers à nettoyer (conf/cleanup_custom_list.txt)"),
    "maint_nuitka_exclude": ("text-x-generic-symbolic", "Maintenance : éditer directement l'exclude-list de penguins-eggs (/etc/penguins-eggs-legacy.d/exclude.list)"),
    "maint_sudoers":        ("text-x-generic-symbolic", "Maintenance : éditer directement les règles sudo dédiées à Gykhamine (/etc/sudoers.d/gykhamine — jamais /etc/sudoers lui-même)"),
    "maint_polkit":         ("text-x-generic-symbolic", "Maintenance : éditer directement les règles polkit dédiées à Gykhamine (/etc/polkit-1/rules.d/49-gykhamine.rules)"),
    "maint_selinux":        ("security-high-symbolic", "Maintenance : éditer directement la configuration SELinux (/etc/selinux/config) — chemin modifiable pour éditer n'importe quel autre fichier lié"),
    "maint_i18n":           ("preferences-desktop-locale-symbolic", "Maintenance : éditer graphiquement les traductions (i18n_defaults/fr.json et en.json) — formulaire clé/valeur no-code, clés en lecture seule"),
    "maint_serena_update": ("software-update-available-symbolic", "ui_icons.py:maint_serena_update"),
    "project_update":      ("software-update-available-symbolic", "ui_icons.py:project_update"),   # gestionnaire de fichiers : mise à jour du projet ouvert
    "maint_gnome_ext":     ("application-x-addon-symbolic", "ui_icons.py:maint_gnome_ext"),  # tooltip traduit par resolve()
    "maint_lid":           ("computer-symbolic", "ui_icons.py:maint_lid"),
    "maint_eggs_delete_list": ("view-list-symbolic", "ui_icons.py:maint_eggs_delete_list"),
    "maint_eggs_produce":  ("media-optical-symbolic", "ui_icons.py:maint_eggs_produce"),

    # Outils système — barre de statut, à côté de la famille de maintenance, mais visibles TOUJOURS
    # (utilisateur final et mode live compris). Chaque clé lance la commande du même nom, telle quelle.
    "sys_gestfile":        ("folder-symbolic", "Gestionnaire de fichiers (commande : gestfile)"),
    "sys_consol":          ("utilities-terminal-symbolic", "Console (commande : consol)"),
    "sys_monitor":         ("utilities-system-monitor-symbolic", "Moniteur système (commande : monitor)"),
    "sys_text":            ("text-editor-symbolic", "Éditeur de texte (commande : text)"),
    "sys_disk":            ("drive-harddisk-symbolic", "Disques (commande : disk)"),
    "sys_tw":              ("preferences-desktop-symbolic", "Réglages avancés (commande : tw)"),
    "sys_etx":             ("applications-graphics-symbolic", "Apparence (commande : etx)"),
    "sys_antimicrox":      ("input-gaming-symbolic", "Manettes (commande : antimicrox)"),
    "sys_coder":           ("applications-development-symbolic", "Coder (commande : coder)"),
    "sys_gy":              ("application-x-executable-symbolic", "Gy (commande : gy)"),
    "sys_find_module":    ("package-x-generic-symbolic", "ui_icons.py:sys_find_module"),  # tooltip traduit par resolve()
    "rpm_open":           ("folder-open-symbolic", "ui_icons.py:rpm_open"),        # paquet RPM : ouvrir comme projet enfant
    "rpm_step":           ("system-run-symbolic", "ui_icons.py:rpm_step"),         # étape de recompilation (préparer, compiler)
    "rpm_build":          ("applications-engineering-symbolic", "ui_icons.py:rpm_build"),   # construire un paquet
    "rpm_install":        ("system-software-install-symbolic", "ui_icons.py:rpm_install"),  # dépendances de compilation, installation
    "rpm_download":       ("folder-download-symbolic", "ui_icons.py:rpm_download"),         # récupérer les sources
    "rpm_bump":           ("go-up-symbolic", "ui_icons.py:rpm_bump"),              # nouvelle release + changelog
    "module_existe":       ("emblem-ok-symbolic", "ui_icons.py:module_existe"),
    "module_absent":       ("window-close-symbolic", "ui_icons.py:module_absent"),
    "sys_notebook":        ("document-edit-symbolic", "ui_icons.py:sys_notebook"),  # tooltip traduit par resolve()
    "nb_new": ("document-new-symbolic", "ui_icons.py:nb_new"),
    "nb_open": ("document-open-symbolic", "ui_icons.py:nb_open"),
    "nb_save": ("document-save-symbolic", "ui_icons.py:nb_save"),
    "nb_save_as": ("document-save-as-symbolic", "ui_icons.py:nb_save_as"),
    "nb_add": ("list-add-symbolic", "ui_icons.py:nb_add"),
    "nb_add_above": ("tab-new-symbolic", "ui_icons.py:nb_add_above"),   # insérer AU-DESSUS : icône différente de nb_add (en dessous)
    "nb_delete": ("user-trash-symbolic", "ui_icons.py:nb_delete"),
    "nb_up": ("go-up-symbolic", "ui_icons.py:nb_up"),
    "nb_down": ("go-down-symbolic", "ui_icons.py:nb_down"),
    "nb_run": ("media-playback-start-symbolic", "ui_icons.py:nb_run"),
    "nb_cell_run": ("media-playback-start-symbolic", "ui_icons.py:nb_cell_run"),
    "nb_run_all": ("media-seek-forward-symbolic", "ui_icons.py:nb_run_all"),
    "nb_interrupt": ("media-playback-stop-symbolic", "ui_icons.py:nb_interrupt"),
    "nb_restart": ("view-refresh-symbolic", "ui_icons.py:nb_restart"),
    "nb_pdf": ("document-print-symbolic", "ui_icons.py:nb_pdf"),
    "nb_docx": ("x-office-document-symbolic", "ui_icons.py:nb_docx"),
    "nb_dataset": ("x-office-spreadsheet-symbolic", "ui_icons.py:nb_dataset"),
    "nb_cell_deeper": ("web-browser-symbolic", "ui_icons.py:nb_cell_deeper"),
    "nb_script": ("text-x-script-symbolic", "ui_icons.py:nb_script"),
    "nb_cover": ("document-properties-symbolic", "ui_icons.py:nb_cover"),
    "nb_template": ("folder-templates-symbolic", "ui_icons.py:nb_template"),
    "media_play": ("media-playback-start-symbolic", "ui_icons.py:media_play"),
    "media_pause": ("media-playback-pause-symbolic", "ui_icons.py:media_pause"),
    "media_fit": ("zoom-fit-best-symbolic", "ui_icons.py:media_fit"),
    "nb_style": ("preferences-desktop-font-symbolic", "ui_icons.py:nb_style"),
    "pres_new": ("document-new-symbolic", "ui_icons.py:pres_new"),
    "pres_open": ("document-open-symbolic", "ui_icons.py:pres_open"),
    "pres_save": ("document-save-symbolic", "ui_icons.py:pres_save"),
    "pres_add": ("list-add-symbolic", "ui_icons.py:pres_add"),
    "pres_dup": ("edit-copy-symbolic", "ui_icons.py:pres_dup"),
    "pres_up": ("go-up-symbolic", "ui_icons.py:pres_up"),
    "pres_down": ("go-down-symbolic", "ui_icons.py:pres_down"),
    "pres_text": ("insert-text-symbolic", "ui_icons.py:pres_text"),
    "pres_image": ("insert-image-symbolic", "ui_icons.py:pres_image"),
    "pres_shape": ("insert-object-symbolic", "ui_icons.py:pres_shape"),
    "pres_pptx": ("x-office-presentation-symbolic", "ui_icons.py:pres_pptx"),
    "pres_images": ("image-x-generic-symbolic", "ui_icons.py:pres_images"),
    "pres_mp4": ("video-x-generic-symbolic", "ui_icons.py:pres_mp4"),
    "pres_pdf": ("x-office-document-symbolic", "ui_icons.py:pres_pdf"),
    "pres_presenter": ("view-dual-symbolic", "ui_icons.py:pres_presenter"),
    "pres_voice_import": ("audio-x-generic-symbolic", "ui_icons.py:pres_voice_import"),
    "pres_voice_rec": ("audio-input-microphone-symbolic", "ui_icons.py:pres_voice_rec"),
    "pres_voice_stop": ("media-playback-stop-symbolic", "ui_icons.py:pres_voice_stop"),
    "pres_voice_use": ("object-select-symbolic", "ui_icons.py:pres_voice_use"),
    "pres_voice_cancel": ("window-close-symbolic", "ui_icons.py:pres_voice_cancel"),
    "pres_undo": ("edit-undo-symbolic", "ui_icons.py:pres_undo"),
    "pres_redo": ("edit-redo-symbolic", "ui_icons.py:pres_redo"),
    "pres_cut": ("edit-cut-symbolic", "ui_icons.py:pres_cut"),
    "pres_copy": ("edit-copy-symbolic", "ui_icons.py:pres_copy"),
    "pres_paste": ("edit-paste-symbolic", "ui_icons.py:pres_paste"),
    "pres_dup_el": ("list-add-symbolic", "ui_icons.py:pres_dup_el"),
    "pres_group": ("view-grid-symbolic", "ui_icons.py:pres_group"),
    "pres_ungroup": ("view-app-grid-symbolic", "ui_icons.py:pres_ungroup"),
    "pres_front": ("go-top-symbolic", "ui_icons.py:pres_front"),
    "pres_back": ("go-bottom-symbolic", "ui_icons.py:pres_back"),
    "pres_al_left": ("format-justify-left-symbolic", "ui_icons.py:pres_al_left"),
    "pres_al_hcenter": ("format-justify-center-symbolic", "ui_icons.py:pres_al_hcenter"),
    "pres_al_right": ("format-justify-right-symbolic", "ui_icons.py:pres_al_right"),
    "pres_al_top": ("format-indent-less-symbolic", "ui_icons.py:pres_al_top"),
    "pres_al_vcenter": ("format-justify-fill-symbolic", "ui_icons.py:pres_al_vcenter"),
    "pres_al_bottom": ("format-indent-more-symbolic", "ui_icons.py:pres_al_bottom"),
    "pres_dist_h": ("object-flip-horizontal-symbolic", "ui_icons.py:pres_dist_h"),
    "pres_dist_v": ("object-flip-vertical-symbolic", "ui_icons.py:pres_dist_v"),
    "pres_table": ("x-office-spreadsheet-symbolic", "ui_icons.py:pres_table"),
    "pres_chart": ("x-office-drawing-symbolic", "ui_icons.py:pres_chart"),
    "pres_bold": ("format-text-bold-symbolic", "ui_icons.py:pres_bold"),
    "pres_italic": ("format-text-italic-symbolic", "ui_icons.py:pres_italic"),
    "pres_underline": ("format-text-underline-symbolic", "ui_icons.py:pres_underline"),
    "pres_bullets": ("view-list-bullet-symbolic", "ui_icons.py:pres_bullets"),
    "pres_numbers": ("view-list-ordered-symbolic", "ui_icons.py:pres_numbers"),
    "pres_row_add": ("list-add-symbolic", "ui_icons.py:pres_row_add"),
    "pres_row_del": ("list-remove-symbolic", "ui_icons.py:pres_row_del"),
    "pres_col_add": ("list-add-symbolic", "ui_icons.py:pres_col_add"),
    "pres_col_del": ("list-remove-symbolic", "ui_icons.py:pres_col_del"),
    "pres_clear": ("edit-clear-symbolic", "ui_icons.py:pres_clear"),
    "pres_panel_slides": ("sidebar-show-symbolic", "ui_icons.py:pres_panel_slides"),
    "pres_panel_settings": ("sidebar-show-right-symbolic", "ui_icons.py:pres_panel_settings"),
    "pres_panel_timeline": ("view-continuous-symbolic", "ui_icons.py:pres_panel_timeline"),
    "pres_panel_tools": ("applications-utilities-symbolic", "ui_icons.py:pres_panel_tools"),
    "pres_panel_all": ("view-fullscreen-symbolic", "ui_icons.py:pres_panel_all"),
    "pres_show": ("video-display-symbolic", "ui_icons.py:pres_show"),
    "pres_zoom_in": ("zoom-in-symbolic", "ui_icons.py:pres_zoom_in"),
    "pres_zoom_out": ("zoom-out-symbolic", "ui_icons.py:pres_zoom_out"),
    "pres_zoom_fit": ("zoom-fit-best-symbolic", "ui_icons.py:pres_zoom_fit"),
    "pres_prev":       ("go-previous-symbolic", t("ui2.029")),
    "pres_next":       ("go-next-symbolic", "Diapositive suivante"),
    "pres_stop":       ("process-stop-symbolic", "Arrêter"),
    "pres_audio":      ("audio-x-generic-symbolic", t("ui2.030")),
    "pres_pick_image": ("insert-image-symbolic", t("ui2.031")),
    "sys_automation":      ("emblem-system-symbolic", "ui_icons.py:sys_automation"),  # tooltip traduit par resolve()
    "sys_env_mount":       ("emblem-system-symbolic", "ui_icons.py:sys_env_mount"),  # tooltip traduit par resolve()
    "sys_mount":           ("drive-removable-media-symbolic", "ui_icons.py:sys_mount"),  # tooltip traduit par resolve()

    # Formation — à l'opposé de la famille de maintenance dans la barre de
    # statut (extrémité droite), en rouge.
    "official_docs":       ("help-contents-symbolic", "Formation — ouvre les cours (fichiers .md) livrés avec l'application, dans legal/formation/"),

    "deeper":              ("web-browser-symbolic", "Deeper — continuer avec une IA web (le contexte est gardé)"),
    "deeper_ais":          ("applications-science-symbolic", "IA web : afficher / masquer la liste"),
    "deeper_context":      ("edit-paste-symbolic", "Contexte : afficher / masquer la liste à copier"),
    "deeper_back":         ("go-jump-symbolic", "Ramener : proposer de rapatrier tout texte sélectionné"),
    "deeper_sidebar":      ("sidebar-show-symbolic", "Options : afficher / masquer le panneau (10 % de l'écran)"),
    "deeper_files":        ("document-symbolic", "Fichiers à partager : afficher / masquer la zone de dépôt"),
    "deeper_project":      ("folder-symbolic", "Fichiers du projet (Mode Projet) : afficher / masquer la liste"),
    "deeper_blocks":       ("text-editor-symbolic",
                             "Éditeur de blocs intégré : parcourir, visualiser et éditer le projet avec l'IA "
                             "sans quitter Deeper"),
    "deeper_github":       ("folder-remote-symbolic",
                             "Deeper GitHub — envoyer des fichiers sur GitHub (glisser-déposer, boutons)"),
    "deeper_mail":         ("mail-unread-symbolic", "ui_icons.py:deeper_mail"),
    "deeper_repos":        ("view-list-symbolic", "ui_icons.py:deeper_repos"),
    "gh_repo_local":       ("emblem-ok-symbolic", "ui_icons.py:gh_repo_local"),
    "gh_repo_remote":      ("folder-download-symbolic", "ui_icons.py:gh_repo_remote"),
    "deeper_use_context":  ("edit-paste-symbolic",
                             "Utiliser comme contexte — copie ce bloc, à coller dans le prompt de l'IA"),
    "deeper_zone_code":    ("text-editor-symbolic", "Zone : blocs et code envoyés comme contexte"),
    "deeper_zone_files":   ("document-symbolic", "Zone : fichiers envoyés comme contexte"),
    "deeper_zone_project": ("folder-symbolic", "Zone : projet et fichiers du projet"),
    "deeper_zone_logs":    ("view-list-symbolic", "Zone : logs envoyés comme contexte"),
    "deeper_zone_roles":   ("system-users-symbolic", "Zone : rôles envoyés comme contexte"),
    "deeper_zone_dictation": ("audio-input-microphone-symbolic", "Zone : textes dictés à l'oral"),
    "deeper_zone_other":   ("view-more-symbolic", "Zone : autres contextes"),
    "deeper_project_open": ("web-browser-symbolic",
                             "Deeper pour tout le projet — parcourir les fichiers, éditer avec l'IA et "
                             "envoyer/recevoir le zip, sans contexte particulier"),

    # Panneau de fichiers : générer/compiler un projet C/C++ (make · cmake)
    "build_native":        ("applications-engineering-symbolic",
                             "Générer / Compiler (make · cmake) — projet C/C++"),
}

# ── Table brute glyphe → icône symbolique GTK ────────────────────────────
# Utilisée pour les boutons emoji-seul qui ont déjà leur propre hoverdoc
# local (set_tooltip_text littéral ou i18n t(...)) : on ne touche qu'à
# l'icône, jamais au tooltip existant. Un même glyphe garde toujours la
# même icône dans toute l'app (cohérence visuelle).
EMOJI_ICON_MAP: dict[str, str] = {
    "▶":    "media-playback-start-symbolic",
    "⏹":    "media-playback-stop-symbolic",
    "⚙":    "applications-system-symbolic",
    "✔":    "emblem-ok-symbolic",
    "✕":    "window-close-symbolic",
    "➕":    "list-add-symbolic",
    "＋":    "list-add-symbolic",
    "⬆":    "go-up-symbolic",
    "⬇":    "go-down-symbolic",
    "🌐":   "network-wireless-symbolic",
    "🏗":   "applications-development-symbolic",
    "🏛":   "view-list-symbolic",
    "💡":   "help-about-symbolic",
    "💾":   "document-save-symbolic",
    "💾↗":  "document-save-as-symbolic",
    "📂":   "folder-open-symbolic",
    "📄":   "text-x-generic-symbolic",
    "📊":   "x-office-spreadsheet-symbolic",
    "📋":   "edit-copy-symbolic",
    "📍":   "mark-location-symbolic",
    "📥":   "document-open-symbolic",
    "📷":   "camera-photo-symbolic",
    "🔁":   "view-refresh-symbolic",
    "🔍":   "edit-find-symbolic",
    "🔏":   "document-send-symbolic",
    "🔐":   "channel-secure-symbolic",
    "🔑":   "dialog-password-symbolic",
    "🔗":   "insert-link-symbolic",
    "🔢":   "accessories-calculator-symbolic",
    "🎬":   "video-x-generic-symbolic",
    "🦾":   "system-run-symbolic",
    "🖼":   "image-x-generic-symbolic",
    "🗂":   "view-list-symbolic",
    "🛠":   "applications-engineering-symbolic",
    "🧩":   "view-grid-symbolic",
    "🧬":   "applications-development-symbolic",
    "🧮":   "accessories-calculator-symbolic",
    "🧱":   "view-grid-symbolic",
    "🗑":   "user-trash-symbolic",
    "🔄":   "view-refresh-symbolic",
    "✏":   "document-edit-symbolic",
    "👁":   "view-reveal-symbolic",
    "📖":   "help-contents-symbolic",
    "🔨":   "applications-engineering-symbolic",
    "⧉":   "edit-copy-symbolic",
    "📝":   "text-editor-symbolic",
    "✅":   "emblem-ok-symbolic",
    "🔎":   "edit-find-symbolic",
    "🏷":   "document-properties-symbolic",
    "📗":   "document-open-symbolic",
    "📘":   "x-office-document-symbolic",
    "📓":   "x-office-document-symbolic",
    "📦":   "package-x-generic-symbolic",
    "🆕":   "document-new-symbolic",
    "⚡":   "software-update-available-symbolic",
    "📱":   "phone-symbolic",
    "💽":   "drive-harddisk-symbolic",
    "🔧":   "emblem-system-symbolic",
    "✖":   "window-close-symbolic",
    "⟲":   "edit-undo-symbolic",
    "🚫":   "action-unavailable-symbolic",
    "⛔":   "process-stop-symbolic",
    "＠":   "bookmark-new-symbolic",
    "⏏":   "media-eject-symbolic",
    "📜":   "text-x-script-symbolic",
    "♻":   "document-revert-symbolic",
    "❓":   "help-faq-symbolic",
    "🔔":   "preferences-system-notifications-symbolic",
    "⏸":   "media-playback-pause-symbolic",
    "🪪":   "avatar-default-symbolic",
    "📁":   "folder-symbolic",
    "🤖":   "applications-science-symbolic",
    "▲":   "go-up-symbolic",
    "▼":   "go-down-symbolic",
    ".*":   "edit-find-replace-symbolic",
    "🔫":   "process-stop-symbolic",
    "🔓":   "changes-allow-symbolic",
    "🧑":   "avatar-default-symbolic",
    "👤":   "avatar-default-symbolic",
    "📐":   "system-run-symbolic",
    "🔀":   "media-playlist-shuffle-symbolic",
    "🗺":   "view-list-symbolic",
    "🎭":   "dialog-question-symbolic",
    "🐚":   "utilities-terminal-symbolic",
    "🗄":   "drive-multidisk-symbolic",
    "🧹":   "edit-clear-all-symbolic",
    "🗃":   "view-grid-symbolic",
    "🧾":   "text-x-generic-symbolic",
    "🗜":   "package-x-generic-symbolic",
    "⚖":   "view-dual-symbolic",
    "🧠":   "applications-science-symbolic",
    "🔬":   "system-search-symbolic",
    "🔒":   "changes-prevent-symbolic",
    "🧭":   "find-location-symbolic",
    "🦈":   "network-transmit-receive-symbolic",
    "🖵":   "utilities-terminal-symbolic",
    "📡":   "network-wireless-symbolic",
    "📶":   "network-wireless-signal-good-symbolic",
    "⚠":   "dialog-warning-symbolic",
    "❌":   "window-close-symbolic",
    "🐛":   "bug-symbolic",
    "📑":   "view-list-symbolic",
    "⏭":   "media-skip-forward-symbolic",
    "◀":   "go-previous-symbolic",
    "▷":   "go-next-symbolic",
    "•":   "view-list-bullet-symbolic",
    "1.":   "view-list-ordered-symbolic",
    "☑":   "checkbox-checked-symbolic",
    "❝":   "format-indent-more-symbolic",
    "```code```":   "utilities-terminal-symbolic",
    "─":   "view-more-horizontal-symbolic",
    "🧰":   "applications-utilities-symbolic",
    "🖥":   "computer-symbolic",
    "🪜":   "view-sort-ascending-symbolic",
    "🔩":   "preferences-other-symbolic",
    "🎨":   "applications-graphics-symbolic",
    "📈":   "utilities-system-monitor-symbolic",
    "🎛":   "preferences-desktop-symbolic",
    "🎮":   "input-gaming-symbolic",
    "🛰":   "network-transmit-receive-symbolic",
    "🙈":   "view-conceal-symbolic",
    "🧅":   "network-vpn-symbolic",
    "★":    "starred-symbolic",
    "🎤":   "audio-input-microphone-symbolic",
    "📤":   "mail-send-symbolic",
    "⏰":   "alarm-symbolic",
    "⚙️":   "applications-system-symbolic",
    "🎀":   "starred-symbolic",
    "🏷️":   "document-properties-symbolic",
    "🐍":   "applications-development-symbolic",
    "🔤":   "font-x-generic-symbolic",
    "🔡":   "font-x-generic-symbolic",
    "🗕":   "go-down-symbolic",
    "⏱":   "alarm-symbolic",
    "🡒":   "go-next-symbolic",
    "↳":    "go-next-symbolic",
    "▪":    "view-list-bullet-symbolic",
    "🧯":   "dialog-warning-symbolic",
    "🎯":   "find-location-symbolic",
    "▫":    "view-list-bullet-symbolic",
    "🔖":   "bookmark-new-symbolic",
    "💬":   "chat-message-new-symbolic",
    "🟢":   "emblem-ok-symbolic",
    "⚪":   "radio-symbolic",
    "👻":   "action-unavailable-symbolic",
    "🔗💥": "dialog-error-symbolic",
}


def icon_name_for_emoji(emoji: str) -> str:
    """Icône symbolique pour un glyphe emoji déjà cataloguée dans
    EMOJI_ICON_MAP. KeyError explicite si le glyphe n'y est pas encore —
    même logique que `resolve()` : jamais d'icône choisie au hasard."""
    try:
        return EMOJI_ICON_MAP[emoji]
    except KeyError as exc:
        raise KeyError(
            f"ui_icons: aucune icône cataloguée pour le glyphe {emoji!r} — "
            "ajoute une entrée dans gscode/ui_icons.py::EMOJI_ICON_MAP"
        ) from exc


def tab_label_box(icon_name: str, text: str) -> Gtk.Box:
    """Widget titre d'onglet Notebook : icône GTK symbolique + texte.
    Usage : notebook.append_page(page, tab_label_box("folder-symbolic", "Fichiers"))
    Règle : tout onglet DOIT avoir une icône contextuelle (jamais un Gtk.Label brut)."""
    register_bundled_icons()
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    box.append(Gtk.Image.new_from_icon_name(icon_name))
    box.append(Gtk.Label(label=text))
    return box


def resolve(key: str) -> tuple[str, str]:
    """Retourne (icon_name, tooltip) pour `key`. KeyError explicite si la
    clé n'est pas encore cataloguée : on ne veut jamais d'icône « au
    hasard », mais un rappel qu'il faut l'ajouter à ACTION_ICONS."""
    register_bundled_icons()
    try:
        icon, tip = ACTION_ICONS[key]
        return icon, (t(tip) if tip.startswith("ui_icons.py:") else t_const(tip, "ui_icons.py"))  # entrée à clé i18n : traduite ici
    except KeyError as exc:
        raise KeyError(
            f"ui_icons: aucune icône/hoverdoc cataloguée pour {key!r} — "
            "ajoute une entrée dans gscode/ui_icons.py::ACTION_ICONS"
        ) from exc


def icon_button(
    key: str,
    *,
    label: str | None = None,
    suggested: bool = False,
    destructive: bool = False,
    css_classes: list[str] | None = None,
    tooltip_override: str | None = None,
) -> Gtk.Button:
    """Construit un Gtk.Button pour l'action `key` du catalogue.

    - Sans `label` : bouton purement iconique (icon_name), le texte
      passe entièrement en hoverdoc (cas des boutons émoji-seul déjà
      compacts, ex. 🔍, 📂, 🔄).
    - Avec `label` : bouton icône + texte (ex. label="..." pour le
      paramètre-reste JS, ou un libellé métier court comme "Renommer"),
      le hoverdoc du catalogue reste disponible au survol pour le détail.
    """
    icon_name, tooltip = resolve(key)
    classes = list(css_classes or [])
    if key == "save_to_file":  # modification enregistrée : renvoie vers l'ouvreur du dialogue (nav_router.py)
        from .config import NAV_APPLY_CLASS
        classes.append(NAV_APPLY_CLASS)
    if suggested:
        classes.append("suggested-action")
    if destructive:
        classes.append("destructive-action")

    if label is not None:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.append(Gtk.Image.new_from_icon_name(icon_name))
        box.append(Gtk.Label(label=label))
        btn = Gtk.Button(css_classes=classes)
        btn.set_child(box)
    else:
        btn = Gtk.Button(icon_name=icon_name, css_classes=classes)

    btn.set_tooltip_text(tooltip_override or tooltip)
    return btn


def collapse_toggle(*targets, shown: bool = False, css_classes=None) -> Gtk.Button:
    """Petite flèche qui affiche/masque `targets` (masqués par défaut) ; icône et infobulle suivent l'état."""
    btn = icon_button("panel_expand", css_classes=["flat", "gy-collapse-btn"] + list(css_classes or []))
    def _sync():
        icon, tip = resolve("panel_collapse" if targets[0].get_visible() else "panel_expand")
        btn.set_icon_name(icon); btn.set_tooltip_text(tip)
    def _click(*_):
        vis = not targets[0].get_visible()
        for w in targets: w.set_visible(vis)
        _sync()
    for w in targets: w.set_visible(shown)
    btn.connect("clicked", _click); _sync()
    return btn


def icon_toggle_button(
    key: str,
    *,
    label: str | None = None,
    css_classes: list[str] | None = None,
    tooltip_override: str | None = None,
) -> Gtk.ToggleButton:
    """Équivalent de `icon_button` pour un Gtk.ToggleButton (bascule
    on/off : aperçu, mode avancé, affichage hexadécimal, etc.)."""
    icon_name, tooltip = resolve(key)
    btn = Gtk.ToggleButton(css_classes=list(css_classes or []))
    if label is not None:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.append(Gtk.Image.new_from_icon_name(icon_name))
        box.append(Gtk.Label(label=label))
        btn.set_child(box)
    else:
        btn.set_child(Gtk.Image.new_from_icon_name(icon_name))
    btn.set_tooltip_text(tooltip_override or tooltip)
    return btn


# ── Boutons « glyphe [texte] » -> icône seule (palettes de commandes, barre d'activité) ──
def _glyph_icon(label: str) -> str | None:
    glyph = label.strip().split(" ", 1)[0].replace("\ufe0f", "")
    return EMOJI_ICON_MAP.get(glyph)


def glyph_button(label: str, tooltip: str | None = None, *, css_classes: list[str] | None = None) -> Gtk.Button:
    """Bouton icône seule depuis un libellé « glyphe texte » : l'icône vient de EMOJI_ICON_MAP,
    le texte devient le tooltip (« texte — hoverdoc » si les deux existent). Glyphe non catalogué :
    bouton texte inchangé (jamais d'icône au hasard, jamais d'exception à la construction)."""
    icon = _glyph_icon(label)
    text = label.strip().partition(" ")[2].strip()
    tip = f"{text} — {tooltip}" if text and tooltip else (tooltip or text or None)
    classes = list(css_classes or [])
    btn = Gtk.Button(icon_name=icon, css_classes=classes) if icon else Gtk.Button(label=label, css_classes=classes)
    if tip:
        btn.set_tooltip_text(tip)
    return btn


def set_glyph(btn: Gtk.Button, label: str) -> None:
    """Change l'icône d'un bouton icône seule (remplace set_label(« emoji »))."""
    icon = _glyph_icon(label)
    if icon:
        btn.set_icon_name(icon)


# ── Contenu « icône + texte » pour les boutons de LISTE (données) ────────
def _icon_for_glyph(glyph: str) -> str | None:
    """Icône symbolique d'un glyphe (variation selector ignoré). Essaie le
    glyphe complet puis son premier caractère. None si non catalogué : on
    n'affiche alors AUCUNE icône plutôt qu'un emoji."""
    g = (glyph or "").strip().replace("\ufe0f", "")
    return EMOJI_ICON_MAP.get(g) or (EMOJI_ICON_MAP.get(g[:1]) if g else None)


def icon_label_child(glyphs, text: str, *, leading_only: bool = False, trailing=(),
                     ellipsize: bool = False, wrap: bool = False,
                     xalign: float = 0.0, spacing: int = 6) -> Gtk.Box:
    """Contenu de bouton « [icône(s)] texte [icône(s)] » : les glyphes
    (str ou liste de str) sont traduits via EMOJI_ICON_MAP en Gtk.Image
    symboliques ; le texte (donnée : nom de fichier, de fonction…) reste
    un Gtk.Label. À passer à `btn.set_child(...)`. Aucun emoji n'est
    jamais affiché dans le bouton."""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing)
    lead = [glyphs] if isinstance(glyphs, str) else list(glyphs or [])
    for g in lead:
        name = _icon_for_glyph(g)
        if name:
            box.append(Gtk.Image.new_from_icon_name(name))
    lbl = Gtk.Label(label=text, xalign=xalign, wrap=wrap, hexpand=True)
    if ellipsize:
        lbl.set_ellipsize(Pango.EllipsizeMode.END)
    box.append(lbl)
    tail = [trailing] if isinstance(trailing, str) else list(trailing or [])
    for g in tail:
        name = _icon_for_glyph(g)
        if name:
            box.append(Gtk.Image.new_from_icon_name(name))
    return box


def set_icon_label(btn: Gtk.Button, glyphs, text: str, **kw) -> Gtk.Button:
    """`btn.set_child(icon_label_child(...))` en une ligne ; retourne `btn`."""
    btn.set_child(icon_label_child(glyphs, text, **kw))
    return btn


register_bundled_icons()  # dès l'import si l'affichage existe déjà
