"""Constantes et textes."""
from __future__ import annotations

from pathlib import Path
try:
    from ..doc_api import TEXTES as TEXTES_API
except ImportError:
    from doc_api import TEXTES as TEXTES_API

from .doc_notebook import TEXTES as TEXTES_DOC_NB


PORT = 8900      # le seul port du serveur : jamais un autre, même s'il est occupé
ESSAIS_TOTAL = 100         # accès public : au-delà, plus aucun envoi (jusqu'au redémarrage du serveur)
LONGUEUR_CODE = 8          # code permanent (gardé entre deux démarrages, réinitialisable depuis Serena)
CONNEXIONS_MAX = 64
SESSION_INACTIVE = 3600     # secondes sans geste de l'utilisateur avant que sa session soit libérée
SESSIONS_MAX = 10           # appareils externes connectés en même temps (même code)
LOGO = Path(__file__).resolve().parent.parent / "icon" / "serena_logo.png"
ICONE = LOGO.with_name("serena_logo_192.png")   # légère : barre d'adresse, onglet, notifications
FENETRE_RELAIS = 900       # Tor et proxy local : tous les visiteurs partagent 127.0.0.1, le blocage expire (secondes)
SOURCE_ZIP_MAX = 500 * 1024 * 1024   # zip de mise à jour de Serena envoyé depuis la page
ESSAIS_MAX = 10            # codes faux avant blocage d'un appareil (jusqu'à l'arrêt du serveur)
BLOC = 256 * 1024
MARGE_DISQUE = 200 * 1024 * 1024
MEMOIRE_MAX = 1024 * 1024      # état de la page gardé côté serveur

# Service worker minimal : un clic sur une notification ramène la page au premier plan.
SERVICE_NOTIF = (b'self.addEventListener("install",()=>self.skipWaiting());'
                 b'self.addEventListener("push",e=>{const m=e.data.json();e.waitUntil(self.registration.showNotification("Serena",'
                 b'{body:m.texte,tag:m.tag,icon:"/icone.png"}))});'
                 b'self.addEventListener("notificationclick",e=>{e.notification.close();'
                 b'e.waitUntil(clients.matchAll({type:"window",includeUncontrolled:true}).then(l=>l[0]?l[0].focus():clients.openWindow("/")))});')

TEXTES = {**TEXTES_API, **TEXTES_DOC_NB, "fp_nc_element": "Balise", "fp_nc_var": "Variable", "fp_nc_django_tag": "Tag Django", "fp_nc_django_block": "Bloc Django", "fp_nc_text": "Texte", "fp_nc_decl": "Déclaration", "fp_nc_raw": "Texte brut", "fp_serena": "Documentation du module serena", "fp_serena_tout": "Toute la documentation (.md)", "bac_delier": "Retirer des boîtes à outils", "bac_lier": "Ajouter le projet choisi aux boîtes à outils", "bac_signe": "Signature ajoutée", "bac_signer": "Signer comme compétence", "sys_temperatures": "Températures", "sys_ports": "Ports ouverts", "sys_port_fermer": "Fermer le port", "sys_port_confirmer": "Arrêter le programme qui écoute sur ce port ?", "sys_port_inaccessible": "Port non fermable d’ici", "sys_proto_inconnu": "protocole inconnu", "sys_session_ici": "cet appareil", "sys_session_inconnue": "Appareil inconnu", "sys_session_debut": "Connecté le", "sys_session_vu": "Vu le", "sys_session_fermer": "Fermer cette session", "sys_session_confirmer": "Déconnecter", "sys_session_absente": "Cette session est déjà fermée", "sys_sessions": "Sessions", "sys_sessions_actives": "Appareils connectés", "sys_sessions_fermer": "Fermer les autres sessions", "sys_sessions_confirmer": "Déconnecter tous les autres appareils ?", "sys_admin": "Code administrateur", "sys_refus": "Réservé à la machine du serveur ou au code administrateur", 
          "sys_ia": "IA", "sys_ia_serveur": "Serveur local", "sys_ia_jeton": "Jeton (moteur externe)", "sys_actif": "Activé", "sys_inactif": "Désactivé", "page_retour": "Retour à Serena", "fp_ia": "Modifier par IA", "fp_ia_consigne": "Ce qu’il faut modifier", "langue_titre": "Langue de Serena", "langue_auto": "Suivre la langue du système", "sys_titre": "État du serveur", "sys_batterie": "Batterie", "sys_sans_batterie": "Aucune batterie détectée", "sys_charge": "(en charge)", "sys_decharge": "(sur batterie)", "sys_pleine": "(pleine)", "sys_uptime": "En fonctionnement depuis le dernier démarrage", "sys_depuis": "Démarré le", "sys_volumes": "Stockage", "sys_systeme": "Système", "sys_support": "Support de démarrage", "sys_disque": "Disque", "sys_wifi": "Wi-Fi", "sys_cable": "Câble réseau", "sys_cpu": "Processeur (CPU)", "sys_cpu_usage": "Utilisation", "sys_cpu_modele": "Modèle", "sys_cpu_coeurs": "Cœurs", "sys_cpu_physiques": "physiques", "sys_cpu_logiques": "logiques", "sys_cpu_arch": "Architecture", "sys_cpu_frequence": "Fréquence", "sys_cpu_max": "maximum", "sys_cpu_temperature": "Température", "sys_cpu_charge": "Charge moyenne (1, 5, 15 min)", "sys_ram": "Mémoire (RAM)", "sys_ram_utilisee": "Utilisée", "sys_ram_disponible": "Disponible", "sys_ram_cache": "Cache et tampons", "sys_ram_swap": "Échange (swap)", "sys_ram_sans_swap": "aucun", "sys_libres": "libres", "sys_non_monte": "branché, non monté", "sys_reseau": "Réseau (débit entrant ↓, sortant ↑)", "sys_coupee": "déconnectée", "ia_titre": "IA Serena", "ia_projet": "Projet", "ia_ouvrir": "Ouvrir le projet", "ia_dossier": "Dossier", "ia_fichier": "Fichier", "ia_nouveau": "Nouveau fichier", "ia_nom": "Nom du nouveau fichier", "ia_consigne": "Ce qu’il faut générer", "ia_generer": "Générer", "ia_enregistrer": "Enregistrer", "ia_cours": "L’IA travaille…", "ia_ecrit": "Fichier enregistré", "ia_consigne_vide": "Écrivez une consigne", "ia_trop_gros": "Fichier trop gros pour l’IA", "ia_absente": "IA indisponible : démarrez le serveur local ou réglez un moteur externe avec son jeton", "ia_coupe": "Réponse coupée par l’IA : rien n’est proposé", "ia_existe": "Ce fichier existe déjà : modifiez-le depuis les fichiers du projet", 
          "connexion_bouton": "Se connecter", "clone_titre": "Cloner un projet", "clone_bouton": "Cloner", "clone_ok": "Projet cloné et exposé : {0}", "clone_existe": "Ce projet existe déjà", "clone_invalide": "Adresse ou nom invalide (https ou ssh)", "clone_echec": "Clonage impossible", 
          "hub_source": "Source", "hub_ajouter": "Ajouter une source", "hub_serveur": "Serveur", "hub_compte": "Compte, ou adresses Git", "hub_ouvrir": "Ouvrir", "hub_retirer": "Retirer la source", "hub_actualiser": "Afficher / actualiser", "hub_explorer": "README et captures", "hub_installer": "Installer", "hub_verifier": "Vérifier la mise à jour", "hub_maj": "Mettre à jour", "hub_cours": "Serena Hub…", "hub_echec": "Échec", "hub_sans_readme": "Pas de README", "hub_serena": "Mise à jour de Serena : voir l’onglet Serena", "hub_installe": "Installé", "hub_absent": "Pas installé", "hub_a_jour": "À jour", "hub_dispo": "Mise à jour : {0} nouveaux, {1} modifiés", "hub_maj_ok": "Mise à jour appliquée", "hub_rien": "Rien d’installable dans ce dépôt", "hub_existe": "Ce dossier est déjà occupé : {0}", "hub_recharger": "Liste périmée : actualisez puis recommencez", "hub_tiers": "Code d’un tiers ({0}). Installer quand même ?", "hub_meme": "Le dossier {0} ressemble à ce dépôt ({1} %). Est-ce le même ? (OK : oui ; Annuler : non, installer)", 
          "fp_ext_finale": "Extension finale de {0} (py, js, html… ; vide : garder .txt ; - : enlever .txt)", "bac_envoyer": "Vers projet", "bac_faire_copie": "Copier", "bac_confirmer_deplacement": "Déplacer ? L'original sera retiré de son dossier.", "bac_existe_projet": "Des fichiers différents portent déjà ce nom dans le projet. Les remplacer ?", "bac_copie_projet": "Copié dans le projet", "bac_deplace_projet": "Déplacé dans le projet", "bac_config": "Configurer", "bac_fini": "Terminer", "bac_logo": "Logo", "bac_texte": "Texte .txt", "bac_sans_logo": "Retirer le logo", "bac_sans_texte": "Retirer le texte", "bac_info": "Info sur l'action", "bac_nom_complet": "Nom complet", "bac_chercher": "Rechercher un script", "bac_chercher_boite": "Rechercher une boîte à outils", "bac_aucun": "Aucun résultat", "bac_prec": "Précédent", "bac_suiv": "Suivant", "notif_push": "Notifications activées : la fin d'un script arrive même si vous quittez la page", "notif_sans_push": "Notifications seulement tant que la page reste ouverte", "inv_titre": "Inventaire", "inv_copier": "Copier", "inv_cat_commandes": "Commande", "inv_cat_modules": "Module Python", "inv_cat_paquets": "Paquet RPM", "inv_natif": "natif", "inv_installe": "installé", "inv_generer": "Générer les listes", "inv_chercher": "Rechercher", "inv_modules": "Modules Python", "inv_paquets": "Paquets RPM", "inv_commandes": "Commandes", "inv_present": "Présent", "inv_absent": "Absent", "inv_non_genere": "Liste non générée", "hors_ligne": "Pas d'accès à Internet : à refaire quand la connexion revient", "param_titre": "Paramètres de {0}", "param_commande": "Commande", "param_defaut": "(par défaut)", "param_si_vide": "Si vide : {0}", "param_plusieurs": "Plusieurs valeurs séparées par des espaces", "param_libres": "Arguments supplémentaires (facultatif)", "param_requis": "Champ obligatoire : {0}", "param_invalide": "Valeur invalide : {0}", "param_lancer": "Lancer", "otp_titre": "Code reçu par SMS ou e-mail", "otp_valider": "Valider le code", "otp_faux": "Code faux ou expiré", "otp_envoi": "Le code n'a pas pu être envoyé", "log": "Log", "log_vider": "Vider le log", "notif_activer": "Activer les notifications", "notif_desactiver": "Désactiver les notifications", "notif_ok": "Notifications activées : le log arrive sur les notifications du système", "notif_coupe": "Notifications désactivées", "notif_refus": "Notifications refusées : autorisez-les dans les réglages du navigateur pour ce site", "notif_https": "Les notifications exigent une connexion HTTPS", "notif_certificat": "Notifications impossibles : ce téléphone ne fait pas confiance au certificat du serveur. Installez le certificat de Serena (lien sous le bouton), puis fermez et rouvrez le navigateur.", "notif_ac": "Télécharger le certificat de Serena", "notif_absent": "Ce navigateur ne permet pas les notifications", "menu": "Menu", "actions": "Actions", "fermer": "Fermer", "arborescence": "Arborescence", "attente": "Chargement…", "traitement": "Traitement sur l'ordinateur…", "reste": "reste environ", 
          "titre": "Serena", "code": "Code affiché sur l'ordinateur", "choisir": "Fichiers",
          "envoyer": "Envoyer", "recu": "Reçu", "refus": "Code refusé", "occupe": "10 appareils sont déjà connectés : libérez la session sur l'un d'eux", "echec": "Échec",
          "telecharger": "À télécharger", "afficher": "Afficher la liste", "voir_code": "Afficher", "masquer_code": "Masquer", "projets": "Projets", "bac": "Fichiers",
          "vide": "Rien à télécharger",
          "fp_app_partage": "Ouvrir aux autres appareils du réseau, sans le code de Serena", "fp_app_ouvrir": "Ouvrir Agent GY", "fp_app_arret": "Le serveur est arrêté : lancez-le depuis Serena.", "git_message": "Message du commit", "git_commit": "Commit et Push", "git_push": "Push", "git_fetch_merge": "Fetch and Merge", "git_cours": "En cours…", "git_init": "Initialiser Git", "git_deploy": "Préparer le déploiement", "git_dossier_deploy": "Créer le dossier deploy", "git_restart": "Redémarrer le serveur", "restart_ok": "Serveur redémarré", "restart_rien": "Aucun serveur allumé pour ce projet", "restart_echec": "Le serveur ne repart pas : voyez le terminal de Serena", "git_ok": "Réussi", "git_refuse": "Action refusée : accès public ou projet non exposé",
          "git_cible": "Projet Git", "majg_titre": "Mettre à jour depuis un dépôt Git", "majg_url": "Adresse du dépôt", "majg_branche": "Branche (vide : par défaut)", "majg_analyser": "Analyser les différences", "majg_appliquer": "Appliquer la mise à jour", "majg_cours": "Comparaison avec le dépôt…", "majg_nouveaux": "Nouveaux", "majg_modifies": "Modifiés", "majg_supprimes": "Supprimés", "majg_rien": "Le projet est déjà à jour", "majg_absents": "Présents dans le projet mais absents du dépôt (conservés par défaut)", "majg_supprimer": "Supprimer", "majg_omettre": "Omettre", "majg_omis": "Éléments omis", "majg_reintegrer": "Réintégrer les éléments omis", "majg_confirmer": "Mettre à jour le projet ?", "majg_fait": "Projet mis à jour", "majg_url_vide": "Indiquez l’adresse du dépôt", "majg_occupe": "Une mise à jour est déjà en cours", "git_branche": "Branche", "git_nouvelle": "Nouvelle branche", "git_creer_branche": "Créer la branche",
          "fork_titre": "Forker un dépôt", "fork_url": "URL Git du dépôt", "fork_nom": "Nom (vide : celui de l'original)",
          "fork_hote": "Envoyer vers mon compte", "fork_prive": "Privé (hors vrai fork)", "fork_bouton": "Cloner et envoyer",
          "git_modifie": "Modifications non validées : faites « Commit et Push » avant de changer de branche", "git_branche_invalide": "Nom de branche refusé",
          "depot_titre": "Créer le dépôt distant", "depot_nom": "Nom du dépôt", "depot_description": "Description (facultative)", "depot_hote": "Hébergeur", "depot_prive": "Dépôt privé", "depot_bouton": "Créer le dépôt", "depot_confirmer": "Créer ce dépôt ?", "depot_public": "public", "depot_sans_login": "Aucun compte connecté : ajoutez un jeton dans Serena, sur l'ordinateur.", "depot_lie": "Ce projet est déjà relié à un dépôt distant : rien n'a été changé", "git_choisir": "Choisissez le projet",
          "serena_verifier": "Vérifier la mise à jour", "serena_maj": "Mettre Serena à jour", "serena_basculer": "Passer à la mise à jour par Git", "serena_bascule": "Mise à jour par Git activée", "serena_sans_git": "La source de mise à jour de Serena n'est pas un dépôt Git",
          "serena_redemarre": "Serena redémarre, la page se rechargera", "serena_occupe": "Une opération est déjà en cours",
          "serena_source": "Source de la mise à jour", "serena_src_reglee": "Dépôt réglé dans Serena", "serena_src_git": "Git (adresse)", "serena_src_zip": "Fichier ZIP", "serena_src_dossier": "Dossier sur l'ordinateur", "serena_url": "Adresse du dépôt", "serena_branche": "Branche (facultatif)", "serena_zip": "Archive ZIP de Serena", "serena_chemin": "Chemin complet du dossier sur l'ordinateur", "serena_source_vide": "Indiquez d'abord la source", "serena_admin_requis": "Code administrateur exigé pour une source choisie ici (à définir dans Serena s'il n'existe pas)", "serena_trop_gros": "Envoi trop volumineux", "serena_zip_invalide": "Ce fichier n'est pas un ZIP lisible", "serena_url_invalide": "Adresse Git invalide (https://, ssh:// ou git@)", "serena_dossier_invalide": "Indiquez le chemin complet du dossier", "serena_src_projet": "Un de mes projets", "serena_projet": "Projet contenant Serena", "serena_projet_invalide": "Ce projet n'est plus disponible ou ne contient pas Serena", "serena_ouvrir": "Ouvrir Serena installée (fichiers)", "serena_installee": "Serena installée (en cours d'exécution)", "serena_dispo": "Mise à jour disponible", "serena_admin": "Code administrateur", "serena_admin_refus": "Code administrateur incorrect ou bloqué", "serena_admin_seul": "Seul l'administrateur peut installer la mise à jour : prévenez-le.",
          "maj_case": "Ce zip est une mise à jour de projet",
          "maj_cible": "Cible de la mise à jour",
          "maj_choisir_cible": "Choisissez le projet à mettre à jour",
          "maj_consigne": "Cochez les dossiers et fichiers à écarter.",
          "maj_analyse": "Analyse du zip…",
          "maj_illisible": "Zip illisible",
          "maj_choisir": "Choisissez un zip lisible",
          "maj_vide": "Tout est exclu",
          "maj_cours": "Mise à jour en cours…",
          "maj_identiques": "Fichiers identiques non envoyés",
          "maj_examen": "Analyse de la mise à jour…", "maj_nouveaux": "Nouveaux", "maj_modifies": "Modifiés", "maj_rien": "Aucun changement",
          "maj_valider": "Appliquer la mise à jour", "maj_annuler": "Annuler",
          "maj_ecrits": "Fichiers écrits",
          "maj_supprimes": "Fichiers supprimés",
          "maj_commit": "Commit effectué",
          "maj_refusee": "Mise à jour refusée : accès public, projet non exposé ou zip de plus de 200 Mo",
          "maj_message": "Mise à jour par zip (serveur de fichiers)",
          "creer_titre": "Créer un projet", "creer_nom": "Nom du projet", "creer_bouton": "Créer",
          "creer_cours": "Création…", "creer_ok": "Projet créé et exposé", "creer_non_expose": "Projet créé, mais non exposé",
          "creer_invalide": "Nom de projet invalide",
          "creer_type": "Type de projet", "creer_uuid": "Identifiant (nom@domaine)", "creer_description": "Description (facultative)", "creer_type_dossier": "Dossier vide", "creer_type_django": "Projet Django", "creer_type_mobile": "Application mobile", "creer_type_agentgy": "Plateforme agentgy (projet de base)", "creer_type_plugin": "Plugin Serena", "creer_type_extension": "Extension Serena", "creer_type_gnome": "Extension GNOME Shell", "creer_uuid_invalide": "Identifiant invalide : forme attendue nom@domaine", "creer_echec": "Création impossible", "compte": "Compte",
          "creer_existe": "Ce projet existe déjà", "creer_emplacement": "Emplacement", "creer_nouveau": "Nouveau projet (nouveau dossier)", "creer_ouvert": "Dans le projet ouvert", "creer_dans": "Dans le dossier de", "creer_refuse": "Création refusée : accès public",
          "installer_case": "Installer ce zip comme nouveau projet",
          "installer_nom": "Nom du projet (facultatif)",
          "installer_cours": "Installation…",
          "installer_ok": "Projet installé et exposé",
          "installer_non_expose": "Projet installé, mais non exposé",
          "installer_refuse": "Installation refusée : accès public ou zip invalide",
          "fp_chercher": "Rechercher", "fp_chercher_contenu": "Rechercher", "fp_contenu": "Contenu des fichiers", "fp_aucun": "Aucun résultat", "fp_limite": "Résultats limités : précisez la recherche.", "fp_chercher_bloc": "Rechercher", "tache_perdue": "Serveur redémarré : vérifiez le résultat.", "fp_formateur": "Question courte au formateur", "fp_demander": "Demander", "fp_annuler_ia": "Annuler l'IA", "fp_titre": "Fichiers du projet", "fp_mettre_a_jour": "Terminé : mettre à jour", "fp_maj_message": "Mise à jour des fichiers du projet",
          "fp_projet": "Projet",
          "fp_choisir": "Choisissez le projet",
          "fp_parent": "Dossier parent",
          "fp_importer": "Importer ici",
          "fp_remplacer": "Remplacer",
          "fp_editer": "Éditer",
          "fp_enregistrer": "Enregistrer",
          "fp_copier": "Copier", "fp_coller": "Coller", "fp_tout_selectionner": "Tout sélectionner", "fp_copie": "Copié", "fp_lignes": "Lignes", "fp_coller_aide": "Collage bloqué par le navigateur : appui long ou Ctrl+V", "fp_annuler": "Fermer l'éditeur",
          "fp_vide": "Dossier vide",
          "fp_confirmer": "Remplacer ce fichier ?",
          "fp_abandonner": "Abandonner les modifications non enregistrées ?",
          "fp_enregistre": "Enregistré",
          "fp_importe": "Importé",
          "fp_remplace": "Remplacé",
          "fp_refuse": "Refusé : accès public, projet non exposé ou fichier non accessible",
          "fp_non_texte": "Fichier binaire : il ne s'édite pas comme un texte (utilisez Télécharger ou Remplacer)",
          "fp_telecharger": "Télécharger",
          "fp_supprimer": "Supprimer", "fp_supprime": "Supprimé", "fp_confirmer_suppr": "Supprimer définitivement ce fichier ?", "fp_confirmer_suppr_dossier": "Supprimer définitivement ce dossier et tout son contenu ?", "fp_protege": "Refusé : ce dossier contient des fichiers cachés ou exclus",
          "fp_nouveau_fichier": "Nouveau fichier", "fp_nom_fichier": "Nom du fichier, avec son extension", "fp_cree": "Fichier créé", "fp_caches_voir": "Afficher les fichiers cachés", "fp_caches_masquer": "Masquer les fichiers cachés", "fp_parcourir": "Parcourir depuis /", "fp_choisir_dossier": "Choisir ce dossier", "fp_liste_coupee": "Liste coupée : tapez la suite du chemin, puis « Parcourir »", "sys_alim": "Alimentation", "sys_veille": "Mettre en veille", "sys_veille_detail": "Le réveil se fait sur la machine elle-même", "sys_veille_confirmer": "Mettre le serveur en veille ? La page ne répondra plus jusqu’au réveil de la machine.", "sys_veille_ok": "Le serveur se met en veille.", "sys_veille_refus": "Veille impossible : le système ne l’autorise pas à Serena sans mot de passe.", "fp_renommer": "Renommer", "fp_nouveau_nom": "Nouveau nom", "fp_renomme": "Renommé", "fp_existe": "Ce nom est déjà pris", "fp_nom_invalide": "Nom invalide",
          "fp_dicter": "Dicter", "fp_dictee_pause": "Pause", "fp_dictee_reprendre": "Reprendre", "fp_dictee_terminer": "Terminer", "fp_dictee_annuler": "Annuler", "fp_dictee_cours": "Transcription…", "fp_dictee_micro": "Micro inaccessible : autorisez-le et ouvrez la page en HTTPS", "fp_dictee_inactive": "La reconnaissance vocale est désactivée dans Serena", "fp_dictee_vide": "Parole non reconnue", "fp_nb_panneau": "Panneau", "fp_encodage": "Un caractère n'existe pas dans l'encodage de ce fichier, rien n'est écrit",
          "fp_conflit": "Le fichier a changé sur l'ordinateur : rouvrez-le",
          "fp_python": "Code Python invalide, rien n'est écrit",
          "fp_syntaxe": "Erreur de syntaxe, rien n'est écrit",
          "fp_nb_pas_python": "Cellule Script Python : seul du Python est accepté. Pour une commande, choisissez le type Commande. Ligne", "fp_nb_pas_executable": "Cette cellule ne s'exécute pas.", "fp_nocode": "No code", "fp_nb_import_echec": "Import automatique échoué", "fp_fermer_arbre": "Fermer l'exploration", "fp_nb_sauter": "Sauter la cellule", "fp_nb_tout_arreter": "Tout arrêter", "fp_nb_sautee": "Cellule sautée", "fp_nb_voir": "Voir la cellule", "fp_nb_avec_code": "Inclure le code", "fp_nb_nouveau": "Nouveau notebook", "fp_nb_cellules": "Cellules", "fp_stats_detail": "Code : {0} · Commentaires : {1} · Vides : {2} · Fonctions : {3} · Classes : {4}", "fp_nb_stats": "{0} cellule(s) · {1} l.", "fp_nb_decouper": "Découper en cellules", "fp_nb_un_bloc": "Rien à découper (un seul bloc ou erreur de syntaxe)", "fp_nb_page": "Ouvrir la page", "fp_nb_canal": "Voir dans le canal", "fp_nb_journal": "Voir le journal", "fp_nb_tout": "Tout exécuter", "fp_nb_effacer": "Effacer les retours", "fp_nb_script": "Script .py", "fp_nb_script_projet": "Enregistrer le script dans le projet", "fp_nb_carnet_projet": "Enregistrer le notebook dans le projet", "fp_nb_nom": "Nom du fichier dans le projet", "fp_nb_trop": "Retours trop volumineux pour être gardés", "fp_nb_interprete": "Interpréteur arrêté", "fp_nb_cellule": "Cellule", "fp_nb_contexte": "Copier le contexte", "fp_nb_maj_script": "Mettre à jour le script", "fp_nb_chemin_script": "Chemin du script dans le projet", "fp_nb_haut": "Tout en haut", "fp_nb_bas": "Tout en bas", "fp_nb_ouvrir": "Ouvrir en notebook", "fp_nb_effacer_un": "Effacer le retour", "fp_nb_jusquici": "Exécuter depuis le début", "fp_nb_executer": "Exécuter", "fp_nb_type": "Type de cellule", "fp_nb_python": "Script Python", "fp_nb_commande": "Commande", "fp_nb_arreter": "Arrêter", "fp_nb_redemarrer": "Redémarrer le noyau",  "fp_copier_tout": "Tout copier", "fp_copier_liste": "Copier la liste",  "fp_formation": "Formation", "fp_outils": "Outils du projet", "fp_outil_arbre": "Exporter l’arborescence", "fp_outil_hub": "Préparer pour Serena Hub", "fp_outil_pycache": "Supprimer les __pycache__", "fp_outil_bak": "Supprimer les fichiers .bak", "fp_stats": "Blocs : {0} · Lignes : {1}", "fp_formation_vide": "Aucun cours dans legal/formation/", "fp_manuel": "Manuel système", "fp_manuel_suite": "Afficher la suite", "fp_manuel_vide": "Aucune documentation pour cet élément.", "fp_manuel_docs": "Documents", "fp_manuel_fichiers": "Fichiers", "fp_manuel_paquets": "Paquets système", "fp_manuel_mots": "Mots-clés",  "fp_livre": "Livre de docstrings", "fp_nc_explorer": "Explorateur de dépendances", "fp_nc_chercher": "Rechercher", "fp_nc_importes": "Déjà importés seulement", "fp_nc_retour": "Retour", "fp_nc_resultat": "Variable qui reçoit le résultat", "fp_nc_entrees": "Entrées (une par ligne)", "fp_nc_capturer": "Capturer la sortie", "fp_nc_reference": "Passer comme objet", "fp_nc_objet": "Objet porteur", "fp_nc_alias": "Alias d'import", "fp_nc_direct": "Importer directement le symbole", "fp_nc_inserer": "Insérer", "fp_nc_methode": "Insérer comme méthode", "fp_nc_src_py_project": "Python du projet", "fp_nc_src_py_installed": "Python installé", "fp_nc_src_commands_path": "Commandes système", "fp_nc_src_c_project": "C/C++ du projet", "fp_nc_src_c_system": "C/C++ système", "fp_nc_src_js_project": "JavaScript du projet",  "fp_nc_bloc": "Bloc", "fp_nc_ajouter": "Ajouter", "fp_nc_monter": "Monter", "fp_nc_descendre": "Descendre", "fp_nc_enregistrer": "Enregistrer", "fp_nc_sinon": "+ Sinon", "fp_nc_leaf": "Instruction", "fp_nc_comment": "Commentaire", "fp_nc_if": "Si", "fp_nc_for": "Pour", "fp_nc_while": "Tant que", "fp_nc_try": "Essayer", "fp_nc_def": "Fonction", "fp_nc_class": "Classe", "fp_nc_with": "Avec", "fp_nc_switch": "Selon", "fp_nc_case": "Selon", "fp_nc_match": "Selon",
          "fp_editer": "Éditer", "fp_apercu": "Aperçu", "fp_blocs": "Découper en blocs", "fp_entier": "Fichier complet", "fp_regenerer": "Régénérer le bloc", "fp_fiche": "Fiche", "fp_statistiques": "Statistiques", "fp_stats_blocs": "Blocs", "fp_tableau": "Tableau de bord", "fp_copier_fiche": "Copier",
          "fp_autres_saisies": "Les autres blocs en cours d'édition seront abandonnés. Continuer ?",
          "ap_autoriser": "Autoriser", "ap_attente": "En attente de l'autorisation…", "ap_demarrer": "● Démarrer", "ap_pause": "⏸ Pause", "ap_reprendre": "▶ Reprendre", "ap_arreter": "■ Arrêter", "ap_envoyer": "Envoyer", "ap_recommencer": "Recommencer", "ap_photo": "📷 Photo", "ap_envoi": "Envoi…", "ap_refus": "Demande impossible", "ap_indisponible": "Non disponible sur ce navigateur", "ap_non_securise": "Le navigateur exige HTTPS (ou localhost)", "autres_adresses": "Autres adresses de connexion :", "port_occupe": "Le port {0} est déjà utilisé par un autre programme : le serveur de fichiers n'est pas démarré.", "tor_titre": "Tor", "tor_copier": "Copier l'adresse", "liberer": "Libérer la session", "canal_oui": "Oui", "canal_non": "Non", "canal_valider": "Valider", "canal_repondre": "Répondre", "canal_question": "Le script attend une réponse", "canal_arbre": "Fichiers du projet", "canal_appareil": "Envoyer depuis mon appareil", "canal_chemin": "Chemin sur le serveur", "canal_choisir": "Choisir un fichier", "cp_titre": "Comptes", "cp_admin": "Code administrateur", "cp_hote": "Serveur Git", "cp_utilisateur": "Nom d’utilisateur", "cp_jeton": "Token (GitHub, GitLab…)", "cp_nom": "Nom des commits", "cp_email": "E-mail", "cp_code": "Nouveau code de connexion", "cp_code_admin": "Nouveau code administrateur", "cp_api": "Nouveau token de l’API Serena", "cp_enregistrer": "Enregistrer", "cp_retirer": "Retirer", "cp_ok": "Enregistré", "cp_invalide": "Valeur refusée", "cp_http": "Connexion non chiffrée : les secrets circulent en clair sur le réseau.", "pj_titre": "Projets", "pj_ouvrir": "Ouvrir", "pj_actif": "Projet ouvert", "pj_supprimer": "Supprimer du disque", "pj_confirmer": "Suppression définitive. Tapez le nom du projet pour confirmer :", "pj_admin": "Code administrateur (pour supprimer)", "pj_nom": "Le nom ne correspond pas", "pj_ouvert": "Ouvrez d’abord un autre projet", "pj_protege": "Dossier protégé : suppression refusée", "pj_echecouvrir": "Le projet ne s’est pas ouvert", "bac_titre": "Compétences", "bac_ajouter": "Ajouter des scripts", "bac_aide": "Scripts rangés une fois, exécutés sur le projet sélectionné.", "bac_vide": "Le bac est vide.", "bac_confirmer": "Retirer cette compétence du bac ?", "bac_sans_projet": "Choisissez d'abord un projet", "bac_ranger": "Ranger dans les compétences", "bac_copier": "Copier dans le conteneur", "bac_existe": "Une compétence de ce nom existe déjà ici. La remplacer ?", "bac_sous": "Nouveau sous-dossier (facultatif)", "bac_deps": "Ajouter les modules importés", "bac_garder": "Garder l’arborescence du projet", "bac_tous_skills": "Les scripts de ce dossier sont des skills", "bac_range": "Rangé dans les compétences", "canal_titre": "Canal", "canal_ouvrir": "Ouvrir dans un onglet", "canal_executer": "Exécuter", "canal_tuer": "Tuer", "canal_pause": "Pause", "canal_reprendre": "Reprendre", "canal_nettoyer": "Nettoyer", "canal_en_pause": "En pause", "canal_actif": "processus encore actifs", "profil_titre": "Mon profil", "profil_prenom": "Prénom", "profil_nom": "Nom", "profil_profession": "Profession", "profil_raison": "Raison d'utiliser Serena", "profil_biographie": "Biographie", "profil_publier": "Ajouter aux nouveaux projets", "profil_ia": "Faire connaître mon profil à Serena (IA)", "profil_photo": "Changer la photo", "profil_retirer": "Retirer la photo", "profil_enregistrer": "Enregistrer", "profil_ok": "Profil enregistré", "profil_refus": "Image ou saisie refusée", "bac_dossier": "Nouveau dossier", "bac_deplacer": "Déplacer", "bac_ici": "Ajouter ici", "bac_racine": "Racine", "bac_dans": "Dossier de destination", "bac_nom": "Nom", "bac_valider": "Valider", "bac_annuler": "Annuler", "bac_boite": "Boîte", "bac_sans_boite": "Sans boîte", "bac_nouvelle_boite": "Nouvelle boîte", "bac_cartes": "Cartes", "bac_importer": "Importer du projet", "bac_gestion": "Gestion des boîtes", "bac_a_ranger": "À ranger", "canal_arreter": "Arrêter", "canal_supprimer": "Supprimer", "canal_confirmer": "Supprimer cette exécution et ses fichiers ?", "canal_tout": "Tout sélectionner", "canal_arret_demande": "Arrêt demandé", "canal_pas_arretable": "Cette étape ne peut pas être arrêtée (écriture ou traitement en cours)", "canal_relancer": "Relancer", "canal_processus": "Processus en cours", "canal_non_interruptible": "Ne peut pas être interrompu", "canal_aucun_processus": "Aucun processus en cours.", "canal_log_confirmer": "Supprimer {0} entrée(s) du log ?", "canal_suppr_selection": "Supprimer la sélection", "canal_confirmer_selection": "Supprimer {0} exécution(s) et leurs fichiers ? Les scripts encore en cours seront arrêtés.", "canal_confirmer_tout": "Supprimer TOUTES les exécutions et leurs fichiers ? Les scripts encore en cours seront arrêtés.", "canal_vide": "Aucune exécution. Ouvrez un script Python dans « Fichiers du projet » puis « Exécuter ».", "canal_cours": "En cours", "canal_reussi": "Terminé", "canal_echec": "Échec", "canal_arrete": "Arrêté", "canal_journal": "Sortie du script"}
ZONES = ("projets", "bac")     # ce qui se télécharge : un dossier par zone
# À la racine du projet : un chemin par ligne, relatif au projet, à ne pas exporter (le fichier lui-même ne l'est jamais).
MEMOIRE_MAJ = 1_000_000      # demande de mise à jour d'un projet : liste des fichiers cochés « Supprimer »
FICHIER_EXCLUSIONS = "serena_excludes.txt"

# textes qui étaient écrits dans le code des pages (traductions : serveur_fichiers:page_<clé> dans i18n_defaults)
TEXTES.update({
    "fp_bo_installer_projet": "Installer depuis ce projet",
    "fp_bo_detacher": "Ne plus suivre",
    "fp_bo_code": "Code de Black Ops",
    "fp_agy_code": "Projet Agent GY",
    "fp_agy_choisir": "Utiliser ce projet",
    "fp_sd_titre": "Serveurs Django",
    "fp_sd_source": "Projet source",
    "fp_sd_port": "Port",
    "fp_sd_ajouter": "Ajouter le serveur",
    "fp_sd_retirer": "Retirer ce serveur",
    "fp_sd_confirmer": "Arrêter et retirer ce serveur ? Le projet n'est pas touché.",
    "fp_sd_vide": "Aucun serveur ajouté.",
    "fp_sd_ouvrir": "Ouvrir le site",
    "fp_bo_suit": "Suit le projet : ",
    "fp_bo_aucun": "Aucun projet suivi.",
    "fp_bo_installation": " — Installation : ",
    "fp_bo_refus": " — Mise à jour refusée : ",
    "fp_bo_arretee": "Mise à jour automatique arrêtée. Le code installé reste en place.",
    "fp_bo_installe": "Code installé ({0} fichiers). Il suivra ce projet.",
    "fp_etendre": "⤵ Étendre",
    "fp_decoupage_normal": "Découpage normal",
    "fp_decoupage_compact": "Découpage compact",
    "fp_eleve": " (élevé)",
    "fp_importer_zip_ici": "Importer un projet (.zip) ici",
    "fp_aj_if": "Si / Sinon si / Sinon",
    "fp_aj_for": "Boucle Pour",
    "fp_aj_while": "Boucle Tant que",
    "fp_aj_try": "Essayer / Sauf / Finalement",
    "fp_aj_match": "Selon / Cas",
    "fp_aj_def": "Définir une fonction",
    "fp_aj_async_def": "Définir une fonction asynchrone",
    "fp_aj_class": "Définir une classe",
    "fp_aj_with": "Avec contexte (with open(...) as f)",
    "fp_aj_async_with": "Avec contexte asynchrone (async with)",
    "fp_aj_assign": "Affecter (nom = valeur)",
    "fp_aj_ann_assign": "Affecter avec annotation (nom: type = valeur)",
    "fp_aj_aug_assign": "Affecter en combinant (+=, -=, ...)",
    "fp_aj_return": "Retourner (return)",
    "fp_aj_raise": "Lever une exception (raise)",
    "fp_aj_assert": "Vérifier une condition (assert)",
    "fp_aj_delete": "Supprimer (del)",
    "fp_aj_global": "Rendre une variable globale",
    "fp_aj_nonlocal": "Rendre une variable non locale",
    "fp_aj_yield": "Produire une valeur (yield)",
    "fp_aj_yield_from": "Produire depuis un itérable (yield from)",
    "fp_aj_break_stmt": "Sortir de la boucle (break)",
    "fp_aj_continue_stmt": "Passer à l'itération suivante (continue)",
    "fp_aj_pass_stmt": "Ne rien faire (pass)",
    "fp_aj_leaf": "Instruction Python simple (appel, autre...)",
    "fp_nc_lever": "Lever",
    "fp_nc_retourner": "Retourner",
    "fp_nc_affecter": "Affecter",
    "fp_nc_calculer": "Calculer",
    "fp_nc_valeur": "Valeur",
    "fp_nc_variable": "Variable",
    "fp_nc_non": "NON ",
    "fp_nc_attributs": "Attributs",
    "fp_nc_contenu": "Contenu",
    "fp_nc_propriete": "Propriété",
    "fp_nc_balise": "Nom de la balise",
    "fp_nc_aucun_op": "(aucun opérateur)",
    "fp_nc_actions": "Actions",
    "fp_pont_introuvable": "Exécution introuvable",
    "fp_pont_non_expose": "Script non exposé : ",
    "fp_copie_incomplete": "{0} : {1} ({2} fichier(s) non copié(s))",
    "fp_modifie_envoi": "{0} : fichier modifié pendant l'envoi, recommencez",
    "fp_comparaison_perimee": "Comparaison périmée, recommencez",
    "fp_nocode_indisponible": "no code indisponible pour ce bloc"
})
