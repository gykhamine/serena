"""Serveur de fichiers — Serena.

Un appareil du réseau local (téléphone, autre PC) ouvre la page : il envoie des fichiers (ils arrivent dans le dossier choisi)
et télécharge ce que Serena met à disposition : les fichiers du bac et les projets exportés en ZIP.
Sans GTK ni dépendance : http.server (sockets) de la bibliothèque standard.
Sécurité : réseau local seulement, code à 6 chiffres, jamais d'écrasement, jamais de fichier caché créé.
"""
from __future__ import annotations

import hashlib
import hmac
import errno
import base64
import html
import importlib.util
import io
import ipaddress
import json
import os
import re
import secrets
import mimetypes
import shlex
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import unicodedata
import zipfile
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from . import serveurs_projet
    from . import inventaire
    from .canal import scripts_projet
    from .parametres_script import analyser, construire
    from .doc_api import BUTS as BUTS_API, TEXTES as TEXTES_API, sections as sections_api
    from .types_projets import COULEURS, type_carte
    from . import certificat_ssl
except ImportError:
    import serveurs_projet
    from types_projets import COULEURS, type_carte
    import inventaire
    import certificat_ssl
    from canal import scripts_projet
    from parametres_script import analyser, construire
    from doc_api import BUTS as BUTS_API, TEXTES as TEXTES_API, sections as sections_api
from urllib.parse import parse_qs, quote, unquote, urlsplit, urlencode

PORT = 8900      # le seul port du serveur : jamais un autre, même s'il est occupé
ESSAIS_TOTAL = 100         # accès public : au-delà, plus aucun envoi (jusqu'au redémarrage du serveur)
LONGUEUR_CODE = 8          # code permanent (gardé entre deux démarrages, réinitialisable depuis Serena)
CONNEXIONS_MAX = 64
SESSIONS_MAX = 10           # appareils externes connectés en même temps (même code)
LOGO = Path(__file__).resolve().parent / "icon" / "serena_logo.png"
ICONE = LOGO.with_name("serena_logo_192.png")   # légère : barre d'adresse, onglet, notifications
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

TEXTES = {**TEXTES_API, "sys_ia": "IA", "sys_ia_serveur": "Serveur local", "sys_ia_jeton": "Jeton (moteur externe)", "sys_actif": "Activé", "sys_inactif": "Désactivé", "page_retour": "Retour à Serena", "fp_ia": "Modifier par IA", "fp_ia_consigne": "Ce qu’il faut modifier", "langue_titre": "Langue de Serena", "langue_auto": "Suivre la langue du système", "sys_titre": "État du serveur", "sys_batterie": "Batterie", "sys_sans_batterie": "Aucune batterie détectée", "sys_charge": "(en charge)", "sys_decharge": "(sur batterie)", "sys_pleine": "(pleine)", "sys_uptime": "En fonctionnement depuis le dernier démarrage", "sys_depuis": "Démarré le", "sys_volumes": "Stockage", "sys_systeme": "Système", "sys_support": "Support de démarrage", "sys_disque": "Disque", "sys_wifi": "Wi-Fi", "sys_cable": "Câble réseau", "sys_cpu": "Processeur (CPU)", "sys_cpu_usage": "Utilisation", "sys_cpu_modele": "Modèle", "sys_cpu_coeurs": "Cœurs", "sys_cpu_physiques": "physiques", "sys_cpu_logiques": "logiques", "sys_cpu_arch": "Architecture", "sys_cpu_frequence": "Fréquence", "sys_cpu_max": "maximum", "sys_cpu_temperature": "Température", "sys_cpu_charge": "Charge moyenne (1, 5, 15 min)", "sys_ram": "Mémoire (RAM)", "sys_ram_utilisee": "Utilisée", "sys_ram_disponible": "Disponible", "sys_ram_cache": "Cache et tampons", "sys_ram_swap": "Échange (swap)", "sys_ram_sans_swap": "aucun", "sys_libres": "libres", "sys_non_monte": "branché, non monté", "sys_reseau": "Réseau (débit entrant ↓, sortant ↑)", "sys_coupee": "déconnectée", "ia_titre": "IA Serena", "ia_projet": "Projet", "ia_ouvrir": "Ouvrir le projet", "ia_dossier": "Dossier", "ia_fichier": "Fichier", "ia_nouveau": "Nouveau fichier", "ia_nom": "Nom du nouveau fichier", "ia_consigne": "Ce qu’il faut générer", "ia_generer": "Générer", "ia_enregistrer": "Enregistrer", "ia_cours": "L’IA travaille…", "ia_ecrit": "Fichier enregistré", "ia_consigne_vide": "Écrivez une consigne", "ia_trop_gros": "Fichier trop gros pour l’IA", "ia_absente": "IA indisponible : démarrez le serveur local ou réglez un moteur externe avec son jeton", "ia_coupe": "Réponse coupée par l’IA : rien n’est proposé", "ia_existe": "Ce fichier existe déjà : modifiez-le depuis les fichiers du projet", 
          "connexion_bouton": "Se connecter", "clone_titre": "Cloner un projet", "clone_bouton": "Cloner", "clone_ok": "Projet cloné et exposé : {0}", "clone_existe": "Ce projet existe déjà", "clone_invalide": "Adresse ou nom invalide (https ou ssh)", "clone_echec": "Clonage impossible", 
          "hub_source": "Source", "hub_ajouter": "Ajouter une source", "hub_serveur": "Serveur", "hub_compte": "Compte, ou adresses Git", "hub_ouvrir": "Ouvrir", "hub_retirer": "Retirer la source", "hub_actualiser": "Afficher / actualiser", "hub_explorer": "README et captures", "hub_installer": "Installer", "hub_verifier": "Vérifier la mise à jour", "hub_maj": "Mettre à jour", "hub_cours": "Serena Hub…", "hub_echec": "Échec", "hub_sans_readme": "Pas de README", "hub_serena": "Mise à jour de Serena : voir l’onglet Serena", "hub_installe": "Installé", "hub_absent": "Pas installé", "hub_a_jour": "À jour", "hub_dispo": "Mise à jour : {0} nouveaux, {1} modifiés", "hub_maj_ok": "Mise à jour appliquée", "hub_rien": "Rien d’installable dans ce dépôt", "hub_existe": "Ce dossier est déjà occupé : {0}", "hub_recharger": "Liste périmée : actualisez puis recommencez", "hub_tiers": "Code d’un tiers ({0}). Installer quand même ?", "hub_meme": "Le dossier {0} ressemble à ce dépôt ({1} %). Est-ce le même ? (OK : oui ; Annuler : non, installer)", 
          "fp_ext_finale": "Extension finale de {0} (py, js, html… ; vide : garder .txt ; - : enlever .txt)", "bac_envoyer": "Vers projet", "bac_faire_copie": "Copier", "bac_confirmer_deplacement": "Déplacer ? L'original sera retiré de son dossier.", "bac_existe_projet": "Des fichiers différents portent déjà ce nom dans le projet. Les remplacer ?", "bac_copie_projet": "Copié dans le projet", "bac_deplace_projet": "Déplacé dans le projet", "bac_config": "Configurer", "bac_fini": "Terminer", "bac_logo": "Logo", "bac_texte": "Texte .txt", "bac_sans_logo": "Retirer le logo", "bac_sans_texte": "Retirer le texte", "bac_info": "Info sur l'action", "bac_nom_complet": "Nom complet", "bac_prec": "Précédent", "bac_suiv": "Suivant", "notif_push": "Notifications activées : la fin d'un script arrive même si vous quittez la page", "notif_sans_push": "Notifications seulement tant que la page reste ouverte", "inv_titre": "Inventaire", "inv_copier": "Copier", "inv_cat_commandes": "Commande", "inv_cat_modules": "Module Python", "inv_cat_paquets": "Paquet RPM", "inv_natif": "natif", "inv_installe": "installé", "inv_generer": "Générer les listes", "inv_chercher": "Nom à rechercher", "inv_modules": "Modules Python", "inv_paquets": "Paquets RPM", "inv_commandes": "Commandes", "inv_present": "Présent", "inv_absent": "Absent", "inv_non_genere": "Liste non générée", "hors_ligne": "Pas d'accès à Internet : à refaire quand la connexion revient", "param_titre": "Paramètres de {0}", "param_commande": "Commande", "param_defaut": "(par défaut)", "param_si_vide": "Si vide : {0}", "param_plusieurs": "Plusieurs valeurs séparées par des espaces", "param_libres": "Arguments supplémentaires (facultatif)", "param_requis": "Champ obligatoire : {0}", "param_invalide": "Valeur invalide : {0}", "param_lancer": "Lancer", "otp_titre": "Code reçu par SMS ou e-mail", "otp_valider": "Valider le code", "otp_faux": "Code faux ou expiré", "otp_envoi": "Le code n'a pas pu être envoyé", "log": "Log", "log_vider": "Vider le log", "notif_activer": "Activer les notifications", "notif_desactiver": "Désactiver les notifications", "notif_ok": "Notifications activées : le log arrive sur les notifications du système", "notif_coupe": "Notifications désactivées", "notif_refus": "Notifications refusées : autorisez-les dans les réglages du navigateur pour ce site", "notif_https": "Les notifications exigent une connexion HTTPS", "notif_certificat": "Notifications impossibles : ce téléphone ne fait pas confiance au certificat du serveur. Installez le certificat de Serena (lien sous le bouton), puis fermez et rouvrez le navigateur.", "notif_ac": "Télécharger le certificat de Serena", "notif_absent": "Ce navigateur ne permet pas les notifications", "menu": "Menu", "actions": "Actions", "fermer": "Fermer", "arborescence": "Arborescence", "attente": "Chargement…", "traitement": "Traitement sur l'ordinateur…", "reste": "reste environ", 
          "titre": "Serena", "code": "Code affiché sur l'ordinateur", "choisir": "Fichiers",
          "envoyer": "Envoyer", "recu": "Reçu", "refus": "Code refusé", "occupe": "10 appareils sont déjà connectés : libérez la session sur l'un d'eux", "echec": "Échec",
          "telecharger": "À télécharger", "afficher": "Afficher la liste", "voir_code": "Afficher", "masquer_code": "Masquer", "projets": "Projets", "bac": "Fichiers",
          "vide": "Rien à télécharger",
          "git_message": "Message du commit", "git_commit": "Commit et Push", "git_push": "Push", "git_fetch_merge": "Fetch and Merge", "git_cours": "En cours…", "git_init": "Initialiser Git", "git_deploy": "Préparer le déploiement", "git_dossier_deploy": "Créer le dossier deploy", "git_restart": "Redémarrer le serveur", "restart_ok": "Serveur redémarré", "restart_rien": "Aucun serveur allumé pour ce projet", "restart_echec": "Le serveur ne repart pas : voyez le terminal de Serena", "git_ok": "Réussi", "git_refuse": "Action refusée : accès public ou projet non exposé",
          "git_cible": "Projet Git", "majg_titre": "Mettre à jour depuis un dépôt Git", "majg_url": "Adresse du dépôt", "majg_branche": "Branche (vide : par défaut)", "majg_analyser": "Analyser les différences", "majg_appliquer": "Appliquer la mise à jour", "majg_cours": "Comparaison avec le dépôt…", "majg_nouveaux": "Nouveaux", "majg_modifies": "Modifiés", "majg_supprimes": "Supprimés", "majg_rien": "Le projet est déjà à jour", "majg_absents": "Présents dans le projet mais absents du dépôt (conservés par défaut)", "majg_supprimer": "Supprimer", "majg_omettre": "Omettre", "majg_omis": "Éléments omis", "majg_reintegrer": "Réintégrer les éléments omis", "majg_confirmer": "Mettre à jour le projet ?", "majg_fait": "Projet mis à jour", "majg_url_vide": "Indiquez l’adresse du dépôt", "majg_occupe": "Une mise à jour est déjà en cours", "git_branche": "Branche", "git_nouvelle": "Nouvelle branche", "git_creer_branche": "Créer la branche",
          "fork_titre": "Forker un dépôt", "fork_url": "URL Git du dépôt", "fork_nom": "Nom (vide : celui de l'original)",
          "fork_hote": "Envoyer vers mon compte", "fork_prive": "Privé (hors vrai fork)", "fork_bouton": "Cloner et envoyer",
          "git_modifie": "Modifications non validées : faites « Commit et Push » avant de changer de branche", "git_branche_invalide": "Nom de branche refusé",
          "depot_titre": "Créer le dépôt distant", "depot_nom": "Nom du dépôt", "depot_description": "Description (facultative)", "depot_hote": "Hébergeur", "depot_prive": "Dépôt privé", "depot_bouton": "Créer le dépôt", "depot_confirmer": "Créer ce dépôt ?", "depot_public": "public", "depot_sans_login": "Aucun compte connecté : ajoutez un jeton dans Serena, sur l'ordinateur.", "depot_lie": "Ce projet est déjà relié à un dépôt distant : rien n'a été changé", "git_choisir": "Choisissez le projet",
          "serena_verifier": "Vérifier la mise à jour", "serena_maj": "Mettre Serena à jour", "serena_basculer": "Passer à la mise à jour par Git", "serena_bascule": "Mise à jour par Git activée", "serena_sans_git": "La source de mise à jour de Serena n'est pas un dépôt Git",
          "serena_redemarre": "Serena redémarre, la page se rechargera", "serena_occupe": "Une opération est déjà en cours",
          "serena_dispo": "Mise à jour disponible", "serena_admin": "Code administrateur", "serena_admin_refus": "Code administrateur incorrect ou bloqué", "serena_admin_seul": "Seul l'administrateur peut installer la mise à jour : prévenez-le.",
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
          "fp_titre": "Fichiers du projet", "fp_mettre_a_jour": "Terminé : mettre à jour", "fp_maj_message": "Mise à jour des fichiers du projet",
          "fp_projet": "Projet",
          "fp_choisir": "Choisissez le projet",
          "fp_parent": "Dossier parent",
          "fp_importer": "Importer ici",
          "fp_remplacer": "Remplacer",
          "fp_editer": "Éditer",
          "fp_enregistrer": "Enregistrer",
          "fp_copier": "Copier", "fp_coller": "Coller", "fp_copie": "Copié", "fp_lignes": "Lignes", "fp_coller_aide": "Collage bloqué par le navigateur : appui long ou Ctrl+V", "fp_annuler": "Fermer l'éditeur",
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
          "fp_renommer": "Renommer", "fp_nouveau_nom": "Nouveau nom", "fp_renomme": "Renommé", "fp_existe": "Ce nom est déjà pris", "fp_nom_invalide": "Nom invalide",
          "fp_encodage": "Un caractère n'existe pas dans l'encodage de ce fichier, rien n'est écrit",
          "fp_conflit": "Le fichier a changé sur l'ordinateur : rouvrez-le",
          "fp_python": "Code Python invalide, rien n'est écrit",
          "autres_adresses": "Autres adresses de connexion :", "port_occupe": "Le port {0} est déjà utilisé par un autre programme : le serveur de fichiers n'est pas démarré.", "tor_titre": "Tor", "tor_copier": "Copier l'adresse", "liberer": "Libérer la session", "canal_oui": "Oui", "canal_non": "Non", "canal_valider": "Valider", "canal_repondre": "Répondre", "canal_question": "Le script attend une réponse", "canal_arbre": "Fichiers du projet", "canal_appareil": "Envoyer depuis mon appareil", "canal_chemin": "Chemin sur le serveur", "canal_choisir": "Choisir un fichier", "cp_titre": "Comptes", "cp_admin": "Code administrateur", "cp_hote": "Serveur Git", "cp_utilisateur": "Nom d’utilisateur", "cp_jeton": "Token (GitHub, GitLab…)", "cp_nom": "Nom des commits", "cp_email": "E-mail", "cp_code": "Nouveau code de connexion", "cp_code_admin": "Nouveau code administrateur", "cp_api": "Nouveau token de l’API Serena", "cp_enregistrer": "Enregistrer", "cp_retirer": "Retirer", "cp_ok": "Enregistré", "cp_invalide": "Valeur refusée", "cp_http": "Connexion non chiffrée : les secrets circulent en clair sur le réseau.", "pj_titre": "Projets", "pj_ouvrir": "Ouvrir", "pj_actif": "Projet ouvert", "pj_supprimer": "Supprimer du disque", "pj_confirmer": "Suppression définitive. Tapez le nom du projet pour confirmer :", "pj_admin": "Code administrateur (pour supprimer)", "pj_nom": "Le nom ne correspond pas", "pj_ouvert": "Ouvrez d’abord un autre projet", "pj_protege": "Dossier protégé : suppression refusée", "pj_echecouvrir": "Le projet ne s’est pas ouvert", "bac_titre": "Compétences", "bac_ajouter": "Ajouter des scripts", "bac_aide": "Scripts rangés une fois, exécutés sur le projet sélectionné.", "bac_vide": "Le bac est vide.", "bac_confirmer": "Retirer cette compétence du bac ?", "bac_sans_projet": "Choisissez d'abord un projet", "bac_ranger": "Ranger dans les compétences", "bac_copier": "Copier dans le conteneur", "bac_existe": "Une compétence de ce nom existe déjà ici. La remplacer ?", "bac_sous": "Nouveau sous-dossier (facultatif)", "bac_deps": "Ajouter les modules importés", "bac_garder": "Garder l’arborescence du projet", "bac_tous_skills": "Les scripts de ce dossier sont des skills", "bac_range": "Rangé dans les compétences", "canal_titre": "Canal", "canal_ouvrir": "Ouvrir dans un onglet", "canal_executer": "Exécuter", "canal_tuer": "Tuer", "canal_pause": "Pause", "canal_reprendre": "Reprendre", "canal_nettoyer": "Nettoyer", "canal_en_pause": "En pause", "canal_actif": "processus encore actifs", "profil_titre": "Mon profil", "profil_prenom": "Prénom", "profil_nom": "Nom", "profil_profession": "Profession", "profil_raison": "Raison d'utiliser Serena", "profil_biographie": "Biographie", "profil_publier": "Ajouter aux nouveaux projets", "profil_ia": "Faire connaître mon profil à Serena (IA)", "profil_photo": "Changer la photo", "profil_retirer": "Retirer la photo", "profil_enregistrer": "Enregistrer", "profil_ok": "Profil enregistré", "profil_refus": "Image ou saisie refusée", "bac_dossier": "Nouveau dossier", "bac_deplacer": "Déplacer", "bac_ici": "Ajouter ici", "bac_racine": "Racine", "bac_dans": "Dossier de destination", "bac_nom": "Nom", "bac_valider": "Valider", "bac_annuler": "Annuler", "bac_boite": "Boîte", "bac_sans_boite": "Sans boîte", "bac_nouvelle_boite": "Nouvelle boîte", "bac_cartes": "Cartes", "bac_importer": "Importer du projet", "bac_gestion": "Gestion des boîtes", "bac_a_ranger": "À ranger", "canal_arreter": "Arrêter", "canal_supprimer": "Supprimer", "canal_confirmer": "Supprimer cette exécution et ses fichiers ?", "canal_tout": "Tout sélectionner", "canal_suppr_selection": "Supprimer la sélection", "canal_confirmer_selection": "Supprimer {0} exécution(s) et leurs fichiers ? Les scripts encore en cours seront arrêtés.", "canal_confirmer_tout": "Supprimer TOUTES les exécutions et leurs fichiers ? Les scripts encore en cours seront arrêtés.", "canal_vide": "Aucune exécution. Ouvrez un script Python dans « Fichiers du projet » puis « Exécuter ».", "canal_cours": "En cours", "canal_reussi": "Terminé", "canal_echec": "Échec", "canal_arrete": "Arrêté", "canal_journal": "Sortie du script"}
ZONES = ("projets", "bac")     # ce qui se télécharge : un dossier par zone
# À la racine du projet : un chemin par ligne, relatif au projet, à ne pas exporter (le fichier lui-même ne l'est jamais).
MEMOIRE_MAJ = 1_000_000      # demande de mise à jour d'un projet : liste des fichiers cochés « Supprimer »
FICHIER_EXCLUSIONS = "serena_excludes.txt"


def adresse_locale() -> str:
    """Adresse de ce PC sur le réseau local (aucun paquet envoyé)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


# mêmes fichiers que « Générer SSL » (Gunicorn, Uvicorn, Nginx)
CERTIFICAT_SERENA, CLE_SERENA = "/etc/pki/nginx/server.crt", "/etc/pki/nginx/private/server.key"


def chemins_certificat(cfg: dict) -> tuple[str, str] | None:
    """Certificat et clé déjà utilisés par les serveurs Django ; None s'ils n'ont pas été générés."""
    crt = cfg.get("gunicorn_ssl_cert_path") or CERTIFICAT_SERENA
    cle = cfg.get("gunicorn_ssl_key_path") or CLE_SERENA
    for chemin in (crt, cle):
        try:
            os.stat(chemin)
        except PermissionError:
            pass              # dossier réservé à root : le fichier sera lu avec les droits
        except OSError:
            return None
    return crt, cle


def contexte_tls(crt: str, cle: str, lire_protege) -> ssl.SSLContext:
    """Charge la paire telle quelle. Si elle est réservée à root, `lire_protege(chemin) -> bytes` la lit, et la copie
    privée (0600) est effacée dès le chargement : aucune clé n'est créée ni conservée."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    try:
        ctx.load_cert_chain(crt, cle, password=lambda: "")
        return ctx
    except PermissionError:
        pass
    with tempfile.TemporaryDirectory(prefix="serena-tls-") as d:
        copies = []
        for nom, chemin in (("c.crt", crt), ("c.key", cle)):
            copie = os.path.join(d, nom)
            with os.fdopen(os.open(copie, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
                f.write(lire_protege(chemin))
            copies.append(copie)
        ctx.load_cert_chain(*copies, password=lambda: "")
    return ctx


def dossier_personnel(utilisateur: str | None = None) -> Path:
    """Dossier personnel (~) de l'UTILISATEUR, jamais /root quand l'application tourne en root. `utilisateur` : celui de la session
    graphique ; inconnu, on prend le premier compte ordinaire connecté (/run/user/<uid>)."""
    if os.geteuid() != 0:
        return Path.home()
    import pwd
    try:
        if utilisateur:
            return Path(pwd.getpwnam(utilisateur).pw_dir)
        for uid in sorted(int(p.name) for p in Path("/run/user").iterdir() if p.name.isdigit()):
            if uid >= 1000:
                return Path(pwd.getpwuid(uid).pw_dir)
    except (KeyError, OSError):
        pass
    return Path.home()


def rendre_au_proprietaire(chemin, dossier) -> None:
    """Créé par root : `chemin` est donné au propriétaire de `dossier`, qui peut alors l'ouvrir, le modifier et le supprimer."""
    if os.geteuid() != 0:
        return
    try:
        s = os.stat(dossier)
        os.chown(chemin, s.st_uid, s.st_gid, follow_symlinks=False)
    except OSError:
        pass   # clé FAT, partage sans droits Unix


def telechargements(personnel: Path) -> Path:
    """Dossier des téléchargements de CET utilisateur (son user-dirs.dirs : « Téléchargements » en français), créé au besoin."""
    try:
        conf = (personnel / ".config" / "user-dirs.dirs").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        conf = ""
    m = re.search(r'^XDG_DOWNLOAD_DIR="(.+)"', conf, re.M)
    d = Path(m.group(1).replace("$HOME", str(personnel))) if m else None
    if d is None or not d.is_absolute() or d == personnel:
        d = next((p for n in ("Téléchargements", "Downloads") if (p := personnel / n).is_dir()), personnel / "Downloads")
    if not d.is_dir():
        d.mkdir(parents=True, exist_ok=True)
        rendre_au_proprietaire(d, d.parent)
    return d


def nom_sur(nom: str) -> str:
    """Nom de fichier sans chemin, sans caractère de contrôle, jamais caché (« .bashrc » devient « bashrc »)."""
    nom = unicodedata.normalize("NFC", nom or "").replace("\\", "/").rsplit("/", 1)[-1]
    nom = "".join(c for c in nom if c.isprintable()).strip().lstrip(". ")
    if not nom:
        return "fichier"
    base, ext = os.path.splitext(nom)
    ext = ext.encode()[:20].decode(errors="ignore")
    return base.encode()[:200].decode(errors="ignore") + ext


def avec_extension(nom: str, ext: str) -> str:
    """Code reçu en .txt : lui donne son extension finale (« - » : aucune). Le contenu n'est pas touché."""
    if not ext or not nom.lower().endswith(".txt"):
        return nom
    base = nom[:-4]
    if ext == "-":
        return base
    ext = ext.lstrip(".")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,19}", ext):
        raise ValueError(ext)
    return base if base.lower().endswith("." + ext.lower()) else f"{base}.{ext}"      # main.py.txt


def _reserver(dossier: Path, nom: str) -> Path:
    base, ext = os.path.splitext(nom)
    n = 1
    while True:
        cible = dossier / (nom if n == 1 else f"{base} ({n}){ext}")
        try:
            os.close(os.open(cible, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
            return cible
        except FileExistsError:
            n += 1


def nouveau_code() -> str:
    return f"{secrets.randbelow(10**LONGUEUR_CODE):0{LONGUEUR_CODE}d}"


def code_valide(code: str) -> bool:
    """Code de connexion accepté : 8 à 64 caractères ASCII visibles, sans espace (il voyage dans un en-tête HTTP)."""
    return 8 <= len(code) <= 64 and all("!" <= c <= "~" for c in code)


def suppression_permise(chemin, home, proteges=()) -> bool:
    """Garde-fou avant d'effacer un projet du disque : jamais un dossier système, personnel ou de Serena."""
    c, home = Path(chemin).resolve(), Path(home).resolve()
    proteges = [home, Path(__file__).resolve().parent, *(Path(p).resolve() for p in proteges)]
    if any(p == c or p.is_relative_to(c) for p in proteges):
        return False
    if not any(c.is_relative_to(b) for b in (home, *proteges[2:], Path("/media"), Path("/mnt"), Path("/run/media"))):
        return False
    personnels = {"Desktop", "Bureau", "Documents", "Downloads", "Téléchargements", "Pictures", "Images", "Music", "Musique",
                  "Videos", "Vidéos", "Public", "Templates", "Modèles"}
    if c.is_relative_to(home):
        parties = c.relative_to(home).parts
        if parties[0].startswith(".") or len(parties) == 1 and parties[0] in personnels:
            return False
    return True


def lire_etat(fichier) -> dict:
    """État retenu du serveur (actif, code, port, pare-feu) ; {} si absent ou illisible."""
    try:
        etat = json.loads(Path(fichier).read_text(encoding="utf-8"))
        return etat if isinstance(etat, dict) else {}
    except (OSError, ValueError):
        return {}


def ecrire_etat(fichier, **champs) -> None:
    """Fusionne `champs` dans l'état ; écriture atomique, lisible par le seul propriétaire (le code est un jeton d'accès)."""
    fichier = Path(fichier)
    etat = {**lire_etat(fichier), **champs}
    fd, temp = tempfile.mkstemp(prefix=".etat-", dir=fichier.parent)   # créé en 0600
    with os.fdopen(fd, "w", encoding="utf-8") as sortie:
        json.dump(etat, sortie)
    os.replace(temp, fichier)


def lister(dossier) -> list[tuple[str, int]]:
    """(nom, taille) des fichiers téléchargeables d'un dossier : fichiers ordinaires, ni cachés ni liens."""
    trouves = []
    try:
        with os.scandir(dossier) as entrees:
            for e in entrees:
                if not e.name.startswith(".") and e.is_file(follow_symlinks=False):
                    trouves.append((e.name, e.stat(follow_symlinks=False).st_size))
    except OSError:
        return []
    return sorted(trouves, key=lambda x: x[0].lower())


def preparer_partage(dossier) -> Path:
    """Crée le dossier d'une zone ; créé par root, il revient au propriétaire du dossier qui le contient."""
    d = Path(dossier)
    d.mkdir(parents=True, exist_ok=True)
    for chemin in (d.parent, d):
        rendre_au_proprietaire(chemin, chemin.parent)
    return d


def ajouter_au_bac(source, bac) -> Path:
    """Copie un fichier dans le bac (jamais d'écrasement) et renvoie la copie."""
    source, bac = Path(source), preparer_partage(bac)
    if not source.is_file():
        raise FileNotFoundError(str(source))
    if shutil.disk_usage(bac).free < source.stat().st_size + MARGE_DISQUE:
        raise OSError(28, os.strerror(28), str(bac))
    fd, temp = tempfile.mkstemp(prefix=".ajout-", suffix=".part", dir=bac)
    os.close(fd)
    try:
        shutil.copyfile(source, temp)
        cible = _reserver(bac, nom_sur(source.name))
        os.chmod(temp, 0o644)
        rendre_au_proprietaire(temp, bac)
        os.replace(temp, cible)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return cible


def _origine_zip(chemin: Path) -> str:
    """Dossier du projet dont ce ZIP est l'export (inscrit en commentaire), sinon chaîne vide."""
    try:        # la fin du fichier suffit : ZipFile lirait tout l'index, des secondes pour un gros projet
        with open(chemin, "rb") as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - 65557))
            fin = f.read()
    except OSError:
        return ""
    i = fin.rfind(b"PK\x05\x06")
    if i < 0 or len(fin) < i + 22:
        return ""
    return fin[i + 22:i + 22 + int.from_bytes(fin[i + 20:i + 22], "little")].decode("utf-8", errors="replace")


def lire_exclusions(racine) -> set[str]:
    """Chemins à ne pas exporter, relatifs au projet : ceux de serena_excludes.txt, et ce fichier. Lignes vides et « # » ignorées.
    Un fichier présent mais illisible fait échouer l'export : ce qu'il protège ne doit pas partir."""
    exclus = {FICHIER_EXCLUSIONS}
    liste = Path(racine) / FICHIER_EXCLUSIONS
    if not liste.is_file():
        return exclus
    for ligne in liste.read_text(encoding="utf-8-sig", errors="surrogateescape").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        chemin = os.path.normpath(ligne.replace("\\", "/").lstrip("/"))   # « ./a », « /a » et « a/ » désignent a
        if chemin != ".":
            exclus.add(chemin)
    return exclus


def _copier_projet(racine: Path, copie: Path, interdits: set[Path]) -> None:
    """Copie tout le projet dans `copie`, sans les exclusions. Les liens symboliques restent des liens (jamais suivis).
    `interdits` : les dossiers de l'export lui-même, s'ils se trouvent dans le projet."""
    exclus = lire_exclusions(racine)

    def ignorer(courant, noms):
        ecartes = set()
        for n in noms:
            chemin = Path(courant, n)
            mode = chemin.lstat().st_mode
            if (chemin.relative_to(racine).as_posix() in exclus or chemin in interdits
                    or not (stat.S_ISREG(mode) or stat.S_ISDIR(mode) or stat.S_ISLNK(mode))):   # socket, tube : rien à copier
                ecartes.add(n)
        return ecartes

    def copier(source, cible):
        if shutil.disk_usage(copie.parent).free < os.path.getsize(source) + MARGE_DISQUE:
            raise OSError(28, os.strerror(28), str(copie.parent))
        return shutil.copy2(source, cible)

    try:
        shutil.copytree(racine, copie, symlinks=True, ignore=ignorer, copy_function=copier)
    except shutil.Error as exc:      # un projet incomplet n'est pas livré
        source, _cible, motif = exc.args[0][0]
        raise OSError(f"{source} : {motif} ({len(exc.args[0])} fichier(s) non copié(s))") from exc


def _zipper(copie: Path, sortie: str, origine: str) -> None:
    """Zippe tout le contenu de `copie`, dossiers vides et liens symboliques compris, sous le nom du projet."""
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        z.comment = origine.encode("utf-8", errors="replace")
        for courant, sous, fichiers in os.walk(copie):
            sous.sort()
            for n in [*sous, *sorted(fichiers)]:
                chemin = Path(courant, n)
                nom = chemin.relative_to(copie.parent).as_posix()
                if chemin.is_symlink():
                    info = zipfile.ZipInfo(nom)
                    info.create_system = 3      # Unix : « unzip » recrée le lien
                    info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    z.writestr(info, os.readlink(chemin))
                else:
                    z.write(chemin, nom)


def exporter_projet(racine, dossier) -> Path:
    """Expose le projet : écrit dans `dossier` un <nom>.zip vide, qui ne porte que l'origine (le contenu est zippé au téléchargement).
    Réexporter un projet remplace son ancien fichier ; un autre projet de même nom reçoit « <nom> (2).zip »."""
    racine, dossier = Path(racine).resolve(), preparer_partage(dossier).resolve()
    if not racine.is_dir():
        raise NotADirectoryError(str(racine))
    nom, origine = nom_sur(racine.name), str(racine)
    fd, temp = tempfile.mkstemp(prefix=".export-", suffix=".part", dir=dossier)
    os.close(fd)
    try:
        with zipfile.ZipFile(temp, "w") as z:
            z.comment = origine.encode("utf-8", errors="replace")
        n = 1
        while True:
            cible = dossier / (f"{nom}.zip" if n == 1 else f"{nom} ({n}).zip")
            if not cible.exists() or _origine_zip(cible) == origine:
                break
            n += 1
        os.chmod(temp, 0o644)
        rendre_au_proprietaire(temp, dossier)
        os.replace(temp, cible)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return cible


DUREE_CACHE = 10        # secondes pendant lesquelles un ZIP construit est resservi
_cache_zip: dict[str, tuple] = {}        # origine -> (empreinte, fichier temporaire, minuterie)
_verrou_cache = threading.Lock()


def _etat_projet(racine: Path) -> str:
    """Empreinte des noms, tailles et dates de tout le projet : elle change à la moindre mise à jour."""
    h = hashlib.sha256()
    for courant, sous, fichiers in os.walk(racine):
        sous.sort()
        for n in [*sous, *sorted(fichiers)]:
            chemin = os.path.join(courant, n)
            try:
                s = os.lstat(chemin)
            except OSError:
                continue
            h.update(f"{chemin}\0{s.st_mode}\0{s.st_size}\0{s.st_mtime_ns}\0".encode("utf-8", errors="surrogateescape"))
    return h.hexdigest()


def _oublier_zip(origine: str, temp: str) -> None:
    with _verrou_cache:
        if origine in _cache_zip and _cache_zip[origine][1] == temp:
            del _cache_zip[origine]
        if os.path.exists(temp):
            os.unlink(temp)


def _zip_en_cache(origine: str, dossier) -> Path:
    """ZIP du projet, construit à la demande dans un fichier temporaire. Périmé : supprimé et reconstruit."""
    racine = Path(origine).resolve()
    if not racine.is_dir():
        raise NotADirectoryError(str(racine))
    with _verrou_cache:
        etat = _etat_projet(racine)
        ancien = _cache_zip.pop(origine, None)
        if ancien:
            ancien[2].cancel()
        if ancien and ancien[0] == etat and os.path.exists(ancien[1]):
            temp = ancien[1]
        else:
            if ancien and os.path.exists(ancien[1]):
                os.unlink(ancien[1])
            fd, temp = tempfile.mkstemp(prefix="serena-zip-", suffix=".zip")
            os.close(fd)
            try:
                with tempfile.TemporaryDirectory(prefix="serena-export-") as travail:
                    travail = Path(travail).resolve()
                    copie = travail / (racine.name or "projet")
                    _copier_projet(racine, copie, {travail, Path(dossier).resolve()})
                    _zipper(copie, temp, origine)
            except BaseException:
                os.unlink(temp)
                raise
        minuterie = threading.Timer(DUREE_CACHE, _oublier_zip, (origine, temp))
        minuterie.daemon = True
        minuterie.start()
        _cache_zip[origine] = (etat, temp, minuterie)
    return Path(temp)


def installer_projet(archive, projets, nom: str = "", secours: str = "projet") -> Path:
    """Extrait un zip en <projets>/<nom> (jamais d'écrasement : « nom (2) »). Le dossier unique qui enveloppe tout est retiré.
    Refuse les chemins et les liens qui sortent du projet ; les hooks Git du zip ne sont pas installés."""
    projets = preparer_partage(projets).resolve()
    with zipfile.ZipFile(archive) as z:
        entrees = []
        for info in z.infolist():
            parties = [p for p in info.filename.split("/") if p not in ("", ".")]
            if info.filename.startswith("/") or ".." in parties or "\0" in info.filename:
                raise ValueError(info.filename)
            if parties and parties[0] != "__MACOSX":
                entrees.append((parties, info))
        racines = {p[0] for p, _i in entrees}
        enveloppe = len(racines) == 1 and all(len(p) > 1 or i.is_dir() for p, i in entrees)
        if enveloppe:
            nom = nom.strip() or next(iter(racines))
            entrees = [(p[1:], i) for p, i in entrees if len(p) > 1]
        if not entrees:
            raise ValueError("zip vide")
        nom = nom_sur(nom.strip() or secours.strip() or "projet")
        if shutil.disk_usage(projets).free < sum(i.file_size for _p, i in entrees) + MARGE_DISQUE:
            raise OSError(28, os.strerror(28), str(projets))
        with tempfile.TemporaryDirectory(prefix=".installation-", dir=projets) as travail:
            racine = Path(travail).resolve() / "p"
            racine.mkdir()
            liens = []
            for parties, info in entrees:
                if any(parties[i:i + 2] == [".git", "hooks"] for i in range(len(parties))):
                    continue
                chemin, mode = racine.joinpath(*parties), info.external_attr >> 16
                if info.is_dir():
                    chemin.mkdir(parents=True, exist_ok=True)
                    continue
                chemin.parent.mkdir(parents=True, exist_ok=True)
                if stat.S_ISLNK(mode):
                    liens.append((chemin, z.read(info).decode("utf-8", errors="surrogateescape")))
                    continue
                with z.open(info) as source, open(chemin, "xb") as sortie:
                    shutil.copyfileobj(source, sortie, BLOC)
                os.chmod(chemin, 0o755 if mode & 0o111 else 0o644)
            for chemin, vise in liens:      # après les fichiers : rien n'est écrit à travers un lien
                if not chemin.parent.resolve().is_relative_to(racine):
                    raise ValueError(str(chemin.relative_to(racine)))
                os.symlink(vise, chemin)
            for chemin, _vise in liens:     # une fois tous posés : un lien peut passer par un autre
                if not chemin.resolve().is_relative_to(racine):
                    raise ValueError(str(chemin.relative_to(racine)))
            for courant, sous, fichiers in os.walk(racine):
                for n in [".", *sous, *fichiers]:
                    rendre_au_proprietaire(os.path.join(courant, n), projets)
            n = 1
            while os.path.lexists(cible := projets / (nom if n == 1 else f"{nom} ({n})")):
                n += 1
            os.rename(racine, cible)
    return cible


def dans_projet(racine, relatif: str) -> Path:
    """Chemin du projet que la page peut voir et écrire. Refuse (ValueError) : caché (dont « .. » et .git), __pycache__,
    exclu de l'export (serena_excludes.txt) et tout ce qui passe par un lien symbolique."""
    parties = [p for p in relatif.split("/") if p not in ("", ".")]
    exclus = lire_exclusions(racine)
    if any(p.startswith(".") or p == "__pycache__" or "\0" in p or "/".join(parties[:i + 1]) in exclus
           for i, p in enumerate(parties)):
        raise ValueError(relatif)
    chemin = Path(racine).resolve().joinpath(*parties)
    if chemin.resolve() != chemin:
        raise ValueError(relatif)
    return chemin


def contient_protege(racine, dossier: Path, caches: bool) -> bool:
    """Le dossier contient-il ce que la page ne voit pas : un chemin exclu de l'export et, si `caches`, un fichier caché
    (.gitkeep et __pycache__ ne comptent pas) ?"""
    base, exclus = Path(racine).resolve(), lire_exclusions(racine)
    for courant, dossiers, fichiers in os.walk(dossier):
        dossiers[:] = [d for d in dossiers if d != "__pycache__"]
        for n in (*dossiers, *fichiers):
            if (Path(courant) / n).relative_to(base).as_posix() in exclus or (caches and n.startswith(".") and n != ".gitkeep"):
                return True
    return False


def contenu_dossier(racine, relatif: str) -> dict:
    """Un niveau du projet : {"dossiers": [nom], "fichiers": [(nom, taille)]}."""
    dossiers, fichiers = [], []
    with os.scandir(dans_projet(racine, relatif)) as entrees:
        for e in entrees:
            try:
                dans_projet(racine, f"{relatif}/{e.name}")
            except ValueError:
                continue
            if e.is_dir(follow_symlinks=False):
                dossiers.append(e.name)
            elif e.is_file(follow_symlinks=False):
                fichiers.append((e.name, e.stat(follow_symlinks=False).st_size))
    return {"dossiers": sorted(dossiers, key=str.lower), "fichiers": sorted(fichiers, key=lambda x: x[0].lower())}


def modifies_git(racine, base: str) -> list[str]:
    """Chemins (relatifs à « base ») modifiés ou nouveaux d'après git ; liste vide hors dépôt git."""
    def git(*args):
        return subprocess.run(["git", "-C", str(racine), *args], capture_output=True, check=True, timeout=20).stdout.decode(errors="surrogateescape")
    try:
        prefixe = git("rev-parse", "--show-prefix").strip() + base
        champs = iter(git("status", "--porcelain", "-z", "-uall", "--", ".").split("\0"))
    except (OSError, subprocess.SubprocessError):
        return []
    chemins = []
    for champ in champs:
        if champ[3:].startswith(prefixe):
            chemins.append(champ[3 + len(prefixe):])
        if champ[:1] in ("R", "C"):
            next(champs, None)      # ancien nom d'un renommage
    return chemins


def empreinte(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def _crc(chemin: Path) -> int:
    crc = 0
    with open(chemin, "rb") as f:
        while bloc := f.read(BLOC):
            crc = zlib.crc32(bloc, crc)
    return crc


def fichiers_identiques(racine, entrees) -> dict:
    """« entrees » : [[nom dans le zip, crc32, taille]]. Renvoie {nom: fichier du projet au même contenu}.
    Le zip peut être emballé dans des dossiers : on retient le nombre de dossiers à ôter qui retrouve le plus de fichiers."""
    meilleur, crcs = {}, {}
    for k in range(5):
        trouves = {}
        for nom, crc, taille in entrees:
            parties = nom.split("/")[k:]
            if not parties or parties[-1] in ("", ".gyboard_delete.txt") or ".." in nom.split("/"):
                continue
            try:
                f = dans_projet(racine, "/".join(parties))
                if f.is_file() and f.stat().st_size == taille:
                    if f not in crcs:
                        crcs[f] = _crc(f)
                    if crcs[f] == crc:
                        trouves[nom] = (f, crc)
            except (OSError, ValueError):
                continue
        if len(trouves) > len(meilleur):
            meilleur = trouves
    return meilleur


def completer_zip(donnees: bytes, identiques: dict) -> bytes:
    """Remet dans le zip reçu les fichiers non envoyés : le moteur de mise à jour reçoit la même chose qu'avant."""
    tampon = io.BytesIO(donnees)
    with zipfile.ZipFile(tampon, "a", zipfile.ZIP_DEFLATED) as z:
        for nom, (fichier, crc) in identiques.items():
            contenu = fichier.read_bytes()
            if zlib.crc32(contenu) != crc:
                raise ValueError(f"{nom} : fichier modifié pendant l'envoi, recommencez")
            z.writestr(nom, contenu)
    return tampon.getvalue()


HORS_LIGNE = -2        # code rendu par depot.git : opération en ligne impossible, réponse 202, simplement notée au log
_SANS_RESEAU = re.compile(r"could not resolve host|timed out|operation too slow|failed to connect|network is unreachable|connection (refused|reset)", re.I)


def hors_ligne(message) -> bool:
    return bool(_SANS_RESEAU.search(str(message)))


def synchroniser_git(url: str, branche: str, dossier: Path, env=None) -> Path:
    """Copie locale du dépôt gardée d'une fois à l'autre : git ne télécharge que les objets dont le hash est nouveau.
    Copie absente, d'un autre dépôt ou abîmée : nouveau clonage."""
    git = shutil.which("git")
    if not git:
        raise RuntimeError("git introuvable")

    def lancer(*args):
        try:
            r = subprocess.run([git, *args], capture_output=True, text=True, errors="replace", timeout=600, env=env)
        except subprocess.TimeoutExpired:     # son message contiendrait l'adresse du dépôt (jeton possible)
            raise RuntimeError("timed out") from None
        if r.returncode:
            raise RuntimeError((r.stderr or r.stdout).strip()[-400:])

    dossier = Path(dossier)
    repere, source = dossier / ".git" / "serena_source", f"{url}\n{branche}"
    try:
        if repere.read_text(encoding="utf-8") == source:
            d = str(dossier)
            lancer("-C", d, "fetch", "--depth", "1", "--", "origin", branche or "HEAD")
            lancer("-C", d, "reset", "--hard", "-q", "FETCH_HEAD")
            lancer("-C", d, "clean", "-ffdxq")
            return dossier
    except (OSError, RuntimeError) as exc:
        if hors_ligne(exc):      # la copie est saine : on la garde pour la prochaine fois
            raise
    shutil.rmtree(dossier, ignore_errors=True)
    dossier.parent.mkdir(parents=True, exist_ok=True)
    lancer("clone", "--depth", "1", *(["--branch", branche] if branche else []), "--", url, str(dossier))
    os.chmod(dossier, 0o700)          # l'adresse du dépôt peut contenir un jeton
    repere.write_text(source, encoding="utf-8")
    return dossier


def decoder(donnees: bytes) -> tuple[str, str, bytes]:
    """(texte, codec, BOM) d'un fichier texte, quelle que soit sa taille : UTF-8, UTF-16 avec BOM, sinon Windows-1252
    ou Latin-1. ValueError si le fichier est binaire."""
    for bom, codec in ((b"\xef\xbb\xbf", "utf-8"), (b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be")):
        if donnees.startswith(bom):
            texte = donnees[len(bom):].decode(codec)
            if "\0" in texte:
                raise ValueError("binaire")
            return texte, codec, bom
    if b"\0" in donnees:
        raise ValueError("binaire")
    try:
        return donnees.decode("utf-8"), "utf-8", b""
    except UnicodeDecodeError:
        if re.search(rb"[\x01-\x08\x0e-\x1a\x1c-\x1f]", donnees):
            raise ValueError("binaire") from None
    try:
        return donnees.decode("cp1252"), "cp1252", b""
    except UnicodeDecodeError:
        return donnees.decode("latin-1"), "latin-1", b""


_IMAGES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def _type_lecture(nom: str, debut: bytes) -> str:
    """Type servi pour la lecture dans un onglet. HTML et tout texte : en texte brut, jamais exécutés."""
    type_ = mimetypes.guess_type(nom)[0] or ""
    if type_ == "application/pdf" or (type_.startswith(("image/", "audio/", "video/"))):
        return type_
    if b"\0" not in debut:
        return "text/plain; charset=utf-8"
    return "application/octet-stream"


def _charger_palette():
    spec = importlib.util.spec_from_file_location("_gy_palette", Path(__file__).parent / "widgets" / "nocode" / "syntax_palette.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_PALETTE = _charger_palette()
_LANGAGES = {".py": "python", ".pyw": "python", ".js": "js", ".mjs": "js", ".cjs": "js", ".jsx": "js", ".ts": "ts",
             ".tsx": "ts", ".c": "c", ".h": "c", ".cpp": "cpp", ".cc": "cpp", ".hpp": "cpp"}


def _colorer(texte: str, nom: str) -> str:
    """HTML échappé du code, coloré comme dans Serena ; texte simple si pas d'analyseur ou fichier trop gros."""
    jetons = _PALETTE.tokenize(texte, _LANGAGES.get(Path(nom).suffix.lower())) if len(texte) < 120000 else None
    if jetons is None:
        return html.escape(texte)
    return "".join(f'<span class="gy-{g}">{html.escape(t)}</span>' if g in _PALETTE.PALETTE else html.escape(t)
                   for g, t in jetons)


_MARQUES_TYPES = {"serena": "Serena", "plugin": "Plugin", "extension": "Extension", "mobile": "Mobile",
                  "gtk": "GTK", "django": "Django", "api": "API", "blackops": "Black Ops", "projet": ""}


def _libelle_projet(nom: str, type_: str) -> str:
    """Nom dans le sélecteur de projet : pastille et type, lisibles même quand le téléphone ignore les couleurs."""
    libelle = _MARQUES_TYPES.get(type_, _MARQUES_TYPES["projet"])
    return html.escape(nom) + (f" — {libelle}" if libelle else "")


def _css_types() -> str:
    """Couleurs des types de projet, comme les cartes du Serena Hub (fond léger, liseré en haut)."""
    projets = "".join(f'#sb[data-t="{t}"]{{background:color-mix(in srgb,{c} 14%,Canvas);border-top:8px solid {c}}}'
                      f'#fp[data-t="{t}"]{{background:{c}22!important;border-top:4px solid {c}!important}}[data-t="{t}"]>#fq,#sb[data-t="{t}"] #fq{{border:2px solid {c}}}'
                      for t, c in COULEURS.items())
    return projets + "".join(f".t-{t}{{background:{c}2e!important;border-top:3px solid {c}!important}}option.t-{t}{{background:color-mix(in srgb,{c} 25%,Canvas)!important}}"
                   for t, c in COULEURS.items())


def _css_code() -> str:
    def regles(clair):
        return "".join(f".gy-{g}{{color:{_PALETTE.lisible(c, clair)}}}" for g, c in _PALETTE.PALETTE.items())
    return (regles(True) + "@media(prefers-color-scheme:dark){" + regles(False) + "}"
            + ".gy-comment,.gy-builtin{font-style:italic}#fe,#ce{font:var(--z,14px) monospace;white-space:pre;overflow:auto;"
              "max-height:70vh;border:1px solid #8886;border-radius:8px;padding:12px;margin:8px 0;display:flex;align-items:flex-start}"
            "#fe code,#ce code{font:inherit}.nl{flex:none;color:#888;text-align:right;"
            "padding-right:.8em;margin-right:.8em;border-right:1px solid #8886;user-select:none;-webkit-user-select:none}")


# Champs de saisie : la même famille que les boutons (dégradé léger, bordure teintée, halo au focus). Partagé par la porte et la page.
_CSS_CHAMPS = """
input,select,textarea{--t:47,128,237;accent-color:rgb(var(--t))}
input:not([type=checkbox],[type=radio],[type=range],[type=file]),select,textarea{-webkit-appearance:none;appearance:none;box-sizing:border-box;font:inherit;color:inherit;padding:.7em .9em;border:1.5px solid rgba(var(--t),.45);border-radius:.7em;background:linear-gradient(135deg,rgba(var(--t),.13),rgba(var(--t),.04));box-shadow:inset 0 1px 3px rgba(var(--t),.18);outline:0;transition:border-color .15s,box-shadow .15s}
textarea{width:100%;min-height:6em;resize:vertical;line-height:1.4}
input::placeholder,textarea::placeholder{color:inherit;opacity:.5}
input:not([type=checkbox],[type=radio],[type=file]):hover,select:hover,textarea:hover{border-color:rgba(var(--t),.75)}
input:focus,select:focus,textarea:focus{border-color:rgb(var(--t))!important;box-shadow:0 0 0 3px rgba(var(--t),.28),0 2px 8px rgba(var(--t),.22)!important;outline:0}
input:disabled,select:disabled,textarea:disabled{opacity:.45}
select{padding-right:2.4em!important;cursor:pointer;background:linear-gradient(45deg,transparent 50%,rgb(var(--t)) 50%) right 1.15em center/.38em .38em no-repeat,linear-gradient(135deg,rgb(var(--t)) 50%,transparent 50%) right .77em center/.38em .38em no-repeat,linear-gradient(135deg,rgba(var(--t),.13),rgba(var(--t),.04))}
select[class^=t-]{background-image:linear-gradient(45deg,transparent 50%,rgb(var(--t)) 50%),linear-gradient(135deg,rgb(var(--t)) 50%,transparent 50%)!important;background-position:right 1.15em center,right .77em center!important;background-size:.38em .38em!important;background-repeat:no-repeat!important}
option{background:Canvas;color:CanvasText}
input[type=checkbox],input[type=radio]{-webkit-appearance:none;appearance:none;display:inline-grid!important;place-content:center;flex:none;width:1.25em!important;height:1.25em;margin:0 .55em 0 0!important;padding:0!important;vertical-align:-.25em;border:1.5px solid rgba(var(--t),.75);border-radius:.35em;background:linear-gradient(135deg,rgba(var(--t),.18),rgba(var(--t),.05));box-shadow:0 1px 4px rgba(var(--t),.22);cursor:pointer}
input[type=radio]{border-radius:50%}
input[type=checkbox]:checked,input[type=radio]:checked{background:rgb(var(--t));border-color:rgb(var(--t))}
input[type=checkbox]:checked::before{content:"";width:.3em;height:.62em;margin-top:-.12em;border:solid #fff;border-width:0 .16em .16em 0;transform:rotate(45deg)}
input[type=radio]:checked::before{content:"";width:.45em;height:.45em;border-radius:50%;background:#fff}
input[type=file]{box-sizing:border-box;font:inherit;font-size:.85em;padding:.7em;border:1.5px dashed rgba(var(--t),.6);border-radius:.8em;background:rgba(var(--t),.06);cursor:pointer}
input[type=file]:hover{background:rgba(var(--t),.14);border-color:rgb(var(--t))}
label{font-weight:600;font-size:.92em}
"""


# Toutes les pages : un mot n'est jamais coupé, son texte rétrécit (retour à la ligne aux espaces seulement)
_AJUSTE_TEXTE = b"""<style>button,summary,.app .nom{overflow-wrap:normal;word-break:normal}button{max-width:100%}.app>*,.app button{max-width:100%;min-width:0}.app .nom{align-self:stretch}</style>
<script>(()=>{const S="button,summary,.app .nom",deborde=e=>e.scrollWidth>e.clientWidth+1,
un=e=>{if(e.dataset.ajuste){e.style.fontSize=e.style.overflowWrap="";delete e.dataset.ajuste}if(!e.clientWidth||!deborde(e))return;e.dataset.ajuste=1;
 let t=parseFloat(getComputedStyle(e).fontSize);while(deborde(e)&&t>9)e.style.fontSize=--t+"px";if(deborde(e))e.style.overflowWrap="anywhere"},
tout=n=>{if(n.nodeType!=1)n=n.parentElement;if(!n)return;if(n.matches(S))un(n);n.querySelectorAll(S).forEach(un)};
new MutationObserver(m=>new Set(m.map(x=>x.target)).forEach(tout)).observe(document.body,{subtree:true,childList:true,characterData:true,attributeFilter:["open","hidden"]});
addEventListener("resize",()=>tout(document.body));tout(document.body)})()</script>"""


_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,minimum-scale=0.1,maximum-scale=10"><title>__TITRE__</title><link rel="icon" type="image/png" sizes="192x192" href="/icone.png"><link rel="apple-touch-icon" href="/icone.png"><style>
img{display:block;width:96px;height:96px;object-fit:contain;margin:0 auto}.nom{text-align:center;font-size:1.6em;font-weight:bold;margin:.2em 0 0}h1{text-align:center}
:root{background:Canvas;color-scheme:light dark;-webkit-text-size-adjust:none;text-size-adjust:none}body{overflow-wrap:anywhere;font:17px system-ui,sans-serif;max-width:30em;margin:0 auto;padding:1em}
label,input,button{display:block;width:100%;box-sizing:border-box;margin:.4em 0}select{display:block;width:100%;box-sizing:border-box;margin:.4em 0}input,button,select{font:inherit;padding:.7em}
.oeil{display:inline;width:auto;margin:0 0 0 .5em;padding:0 .25em;border:0;background:none;color:inherit;font-size:.8em;line-height:1;vertical-align:middle;cursor:pointer}#cv{position:fixed;inset:0;z-index:8;background:Canvas;overflow:auto;padding:.8em}#cv #ce{max-height:75vh}progress{width:100%}#a{margin:.6em 0}#a label,#a summary{overflow-wrap:anywhere;padding:.35em 0;margin:0}#a details>div{margin-left:1.1em}#a label{padding-left:1.1em}#a input{display:inline;width:auto;margin:0 .5em 0 0}li{overflow-wrap:anywhere}
[hidden]{display:none!important}#a{max-height:50vh;overflow:auto}.rg{display:flex;align-items:flex-start}.rg>.ln{flex:1;min-width:0}.rg>.pp{width:auto;flex:none;margin:0;padding:.35em .8em;border:0;background:none;color:inherit}.sm{margin:0 0 .4em 2em}
.go{width:auto!important;flex:none;margin:0 .4em 0 0!important;padding:.35em .7em!important}.sm button{margin:.2em 0;padding:.5em;text-align:left}.ln{margin:0;padding-block:.35em;border:0;background:none;text-align:left;overflow-wrap:anywhere}.mod{color:#c77700;font-weight:bold}.actions{display:flex;gap:.3em;flex-wrap:wrap}.actions button{flex:1;width:auto}.carte{border:1px solid #8886;border-radius:.5em;padding:.4em .8em;margin:.6em 0}.carte>summary{font-weight:bold;padding:.4em 0;overflow-wrap:anywhere}
body{padding-top:4.2em}#t h3{font-size:.8em;text-transform:uppercase;letter-spacing:.05em;opacity:.65;margin:1em 0 .4em}.dl{display:flex;align-items:center;gap:.75em;margin:.5em 0;padding:.65em;border:1px solid #8884;border-radius:.9em;background:#8881;color:inherit;text-decoration:none}.dl:active,.dl:hover{border-color:#2a7de1;background:#2a7de11a}.vg{flex:none;position:relative;width:3em;height:3em;border-radius:.7em;overflow:hidden;display:flex;align-items:center;justify-content:center;color:#fff;font-size:.9em;font-weight:bold;background:#667}.vg img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;background:Canvas}#invc{margin:.8em 0 .4em}#invc button[aria-pressed=true]{background:#2a7de1!important;border-color:#2a7de1!important;color:#fff!important}#invr .bilan{font-weight:bold;margin:.8em 0 .2em}.res .dn b{overflow-wrap:anywhere}
.dn{flex:1;min-width:0}.dn b,.dn small{display:block}.dn b{font-size:.95em;line-height:1.3}.dn small{opacity:.65;margin-top:.15em}.fl{flex:none;width:2.1em;height:2.1em;border-radius:50%;background:#2a7de1;color:#fff;display:flex;align-items:center;justify-content:center}#av{flex:none;position:relative;width:2.5em;height:2.5em;border-radius:50%;overflow:hidden;background:#667;color:#fff;border:1px solid #8886}#av:has(#ph:not([hidden])) svg{display:none}#av svg,#av img{position:absolute;inset:0;width:100%;height:100%;margin:0;object-fit:cover}#qd{white-space:pre}#tete{position:fixed;top:0;left:0;right:0;z-index:5;display:flex;justify-content:flex-end;align-items:center;gap:.5em;background:transparent;padding:.35em .6em;pointer-events:none}#tete>*{pointer-events:auto}#qui{margin-right:auto;min-width:0;font-size:.8em;line-height:1.25}#qui b,#qui span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#c{background:Canvas;color:CanvasText;flex:0 1 9em;width:9em;min-width:6.5em;margin:0;padding:.55em}#cc{flex:none;width:auto;margin:0;padding:.55em .6em}#barre{position:relative;flex:none;display:flex;gap:.4em;align-items:center}#barre>button{display:flex;gap:.4em;align-items:center;margin:0;padding:.55em .7em}#ot{max-width:7em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}@media(max-width:30em){body{padding-top:5.4em}#ot{display:none}#qui span{white-space:pre}#qui b{white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}}
.menu{display:grid;grid-template-rows:0fr;visibility:hidden;opacity:0;transition:grid-template-rows .25s,opacity .25s,visibility .25s}.menu>div{overflow:hidden;min-height:0}.menu.ouvert{grid-template-rows:1fr;visibility:visible;opacity:1}
.menu button{text-align:left}.menu button[aria-selected=true]{font-weight:bold;border-left:.3em solid #2a7de1}
#barre>button{width:auto}#mo{display:block;position:absolute;top:100%;right:0;width:max-content;min-width:14em;max-width:85vw;max-height:70vh;overflow:auto;background:Canvas;border:1px solid #8886;border-radius:.6em;box-shadow:0 .5em 1.5em #0006;padding:.3em;box-sizing:border-box;transition:opacity .15s,visibility .15s}
#mo button{display:block;width:100%;margin:0;border:0;border-left:.3em solid transparent;background:none;color:inherit;padding:.8em}#mo button[aria-selected=true]{border-left-color:#2a7de1}
#sb,#ma{position:fixed;top:0;bottom:0;left:0;width:min(22em,85vw);box-sizing:border-box;z-index:7;background:Canvas;border-right:1px solid #8886;padding:.8em;overflow:auto;overscroll-behavior:contain;transform:translateX(-105%);visibility:hidden;transition:transform .25s,visibility .25s}
#sb.ouvert,#ma.ouvert{transform:none;visibility:visible}#ma #a{max-height:none;overflow:visible}#vo,#mv{position:fixed;inset:0;z-index:6;background:#0007}
#w{position:fixed;left:.5em;right:.5em;bottom:.5em;margin:0 auto;max-width:30em;z-index:8;display:flex;gap:.7em;align-items:center;background:#222e;color:#fff;padding:.8em;border-radius:.5em;overflow-wrap:anywhere}
#sl i,#o .alerte::after,#om.alerte::after{content:"";display:inline-block;width:.7em;height:.7em;border-radius:50%;background:#f39c12;box-shadow:0 0 .5em #f39c12;margin:0 .5em;animation:veille 1.4s ease-in-out infinite}@keyframes veille{50%{opacity:.3}}@media(prefers-reduced-motion:reduce){#sl i,.alerte::after{animation:none}}
#w i{flex:none;width:1.4em;height:1.4em;border:.22em solid #fff5;border-top-color:#fff;border-radius:50%;animation:tourne .8s linear infinite}@keyframes tourne{to{transform:rotate(360deg)}}body{padding-bottom:5em}
@media(prefers-reduced-motion:reduce){.menu,#sb,#ma{transition:none}}
#n{position:fixed;top:.5em;left:.5em;right:.5em;margin:0 auto;max-width:30em;background:#1b6e3a;color:#fff;padding:.8em;border-radius:.5em;white-space:pre-wrap;overflow-wrap:anywhere;max-height:40vh;overflow:auto;z-index:9;display:flex;align-items:flex-start;gap:.7em}#n[hidden]{display:none}#n img{width:2.6em;height:2.6em;flex:none;margin:0;border-radius:.4em;background:#fff}#n div{min-width:0}#n b{display:block}#n.err{background:#a12a2a}#lj p{margin:.5em 0;padding:.4em .6em;border-left:.3em solid #1b6e3a;background:#8881;white-space:pre-wrap;overflow-wrap:anywhere;font-size:.85em}#lj p.err{border-left-color:#a12a2a}#lj small{display:flex;justify-content:space-between;align-items:center;gap:.5em;opacity:.65}#lj small button{width:auto;flex:none;margin:0;padding:.3em .7em;border:1px solid #8886;border-radius:.4em;background:none;color:inherit;font-size:1em}
button{width:fit-content;max-width:100%;padding:.3em .7em;font-size:.82em;border:1px solid #8886;border-radius:.5em;background:#8882;color:inherit;cursor:pointer}button:disabled{opacity:.45}
.ln,.sm button{width:100%}.ln{border:0;background:none}.oeil,.rg>.pp{border:0;background:none}
.tf{display:flex;align-items:center;gap:.5em}.tf>p{flex:1;min-width:0}.coin{position:relative;flex:none}#fa{margin:0;width:2em;height:2em;padding:0;border-radius:50%;font-size:1em}
#fm{position:absolute;top:calc(100% + .3em);right:0;width:max-content;min-width:11em;max-width:80vw;z-index:5}#fm>div{background:Canvas;border-radius:.7em;box-shadow:0 .5em 1.5em #0006}.menu.ouvert#fm>div{border:1px solid #8886;padding:.25em}
#fm button{width:100%;margin:0;border:0;background:none;padding:.45em .7em;border-radius:.4em}#fm button:hover,#fm button:active{background:#2a7de133}
__CSS_CODE__
button,a.dl,::file-selector-button{--t:47,128,237;border:1.5px solid rgba(var(--t),.75)!important;background:linear-gradient(135deg,rgba(var(--t),.30),rgba(var(--t),.12))!important;box-shadow:0 2px 8px rgba(var(--t),.22)}
::file-selector-button{color:inherit;font:inherit;border-radius:.5em;padding:.4em .8em;margin-right:.6em}
button:active,a.dl:active,#fm button:hover{background:rgba(var(--t),.45)!important}
[data-ton=vert]{--t:34,160,90}[data-ton=rouge]{--t:220,55,60}[data-ton=ambre]{--t:214,137,16}[data-ton=violet]{--t:142,68,200}[data-ton=gris]{--t:128,128,140}
.ln{border-width:1px!important;border-color:rgba(var(--t),.35)!important;background:rgba(var(--t),.08)!important;box-shadow:none;border-radius:.5em}
#mo button[aria-selected=true]{border-left:.35em solid rgb(var(--t))!important;background:rgba(var(--t),.35)!important}
.tuile{border:1px solid #8886;border-radius:.8em;padding:.8em .3em;background:none}.dossier{font-size:2.4em}.apps{display:grid;grid-template-columns:repeat(var(--c),minmax(0,1fr));gap:.6em}.app{display:flex;flex-direction:column;align-items:center;gap:.2em;min-width:0;text-align:center}.app button{width:auto;margin:.1em;padding:.2em .4em}.app button.envoi{font-size:.62em;line-height:1.2;padding:.2em .3em;border-radius:.4em}.app .logo{background:none;border:0;padding:0}.app .logo img{display:block;width:clamp(50px,18vw,100px);height:clamp(50px,18vw,100px);object-fit:contain;border-radius:18%}.app .nom{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden;overflow-wrap:anywhere;max-width:100%;font-size:.85em}#bl .carte>img{width:50px;height:50px;object-fit:contain;margin-right:.5em}.pop{width:min(30em,90vw);border-radius:.8em;white-space:pre-wrap;overflow-wrap:anywhere}
#bd{position:fixed;inset:5vh 0 auto;margin:auto;width:min(34em,94vw);max-height:88vh;box-sizing:border-box;overflow:auto;z-index:6;background:Canvas;color:CanvasText;border:1px solid #8886;border-radius:1em;padding:.8em;box-shadow:0 0 0 100vmax #000a}#bc>summary{list-style:none;pointer-events:none;font-weight:700;margin:.4em 0}
/* actions d'un fichier : une seule teinte, de plus en plus sombre jusqu'au noir de « Fermer » */
#fm>div{background:#000}#fm button{color:#fff!important;border:1px solid #fff3!important;box-shadow:none}#fm button:hover,#fm button:active{box-shadow:inset 0 0 0 2px #fff9}
#fm #fex{background:rgba(255,255,255,.45)!important}#fm #fbc{background:rgba(255,255,255,.39)!important}#fm #fcp{background:rgba(255,255,255,.33)!important}#fm #fdl{background:rgba(255,255,255,.27)!important}#fm #frp{background:rgba(255,255,255,.21)!important}#fm #frn{background:rgba(255,255,255,.15)!important}#fm #fsu{background:rgba(255,255,255,.09)!important}#fm #fx{background:rgba(255,255,255,0)!important}
dialog.integre{position:static;display:block;box-sizing:border-box;width:auto!important;max-width:100%;max-height:none!important;margin:.8em auto!important;grid-column:1/-1;border:1px solid #8886;border-radius:.8em;background:Canvas;color:CanvasText}dialog.integre:not([open]){display:none}
#etat{width:min(92vw,28em);max-height:85vh;overflow:auto;box-sizing:border-box;border:1px solid #8886;border-radius:1em;background:Canvas;color:CanvasText;text-align:left}#etat::backdrop{background:#000a}#etat section{border:1px solid #8884;border-radius:.8em;padding:.1em .8em .5em;margin:.6em 0}#etat h4{margin:.6em 0 .2em;opacity:.7;font-size:.85em}#etat section div{margin:.4em 0}#etat b,#etat small{display:block}#etat small{opacity:.7;white-space:pre-wrap}#etat progress{width:100%;height:.5em}#etat>button{position:sticky;bottom:0;float:right}
#tete:has(#c[type=text]:not([hidden])) #qui{display:none}#tete #c[type=text]{flex:1 1 9em}
__CSS_CHAMPS__#tete #c{margin:0;padding:.5em .7em;background:linear-gradient(135deg,rgba(var(--t),.13),rgba(var(--t),.04)),Canvas}
#qui:not([hidden]){background:Canvas;border-radius:.6em;padding:.2em .5em}
#tete>button,#barre>button{background:linear-gradient(135deg,rgba(var(--t),.30),rgba(var(--t),.12)),Canvas!important}
#tete>button:active,#barre>button:active{background:linear-gradient(rgba(var(--t),.45),rgba(var(--t),.45)),Canvas!important}
</style></head><body>
<header id="tete"><div id="av" hidden><svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><circle cx="12" cy="9" r="4.2"/><path d="M3.5 22c.6-4.8 4.1-7.5 8.5-7.5s7.9 2.7 8.5 7.5z"/></svg><img id="ph" alt="" hidden></div><div id="qui" hidden><b id="qn"></b><span id="qd"></span></div>
<input id="c" form="f" type="password" autocomplete="off" inputmode="numeric" maxlength="__LONGUEUR__" placeholder="__CODE__" aria-label="__CODE__" title="__CODE__" required>
<button id="cc" type="button" data-masquer="__MASQUER_CODE__">__VOIR_CODE__</button>
<div id="barre"><button id="sys" type="button" title="__SYS_TITRE__" aria-label="__SYS_TITRE__">__SYS_TITRE__</button><button id="om" type="button" aria-expanded="false" aria-controls="mo">☰ <b id="ot"></b></button><nav class="menu" id="mo" aria-label="__MENU__"><div id="o"></div></nav></div></header>
__LOGO__
<div class="nom">Serena</div>
<div id="n" role="alert" hidden></div>
<div id="w" role="status" hidden><i></i><span id="wt"></span></div>
<details class="carte" open data-onglet="__ENVOYER__"><summary>__ENVOYER__</summary><form id="f">
<label for="x">__CHOISIR__</label><input id="x" type="file" multiple required><div id="xn" role="status" style="white-space:pre-wrap;overflow-wrap:anywhere;font-weight:bold"></div>__MAJ____INSTALLER__<button id="b">__ENVOYER__</button></form>
<ul id="l"></ul></details>__GIT__
__TOR____FP____CANAL____DOCAPI____SERENA____HUB____IA__
<details class="carte" open data-onglet="__TELECHARGER__"><summary>__TELECHARGER__</summary><button id="v" type="button">__AFFICHER__</button><div id="t"></div></details>__CREER__<details class="carte" open id="lg" data-onglet="__LOG__"><summary>__LOG__</summary><button id="lv" type="button">__LOG_VIDER__</button><button id="bnotif" type="button" hidden></button><div id="lj" role="log"></div></details><div id="cv" hidden><div class="actions"><button type="button" class="zm" data-d="-2">A−</button><button type="button" class="zm" data-d="2">A+</button><button type="button" id="cx">✕</button></div><p><b id="cn"></b></p><pre id="ce" tabindex="0"></pre></div><script>
const T=__JS__,$=i=>document.getElementById(i);
function teinter(s){const t=s.selectedOptions[0]?.dataset.t;s.className=t?"t-"+t:""}
for(const s of document.querySelectorAll("select"))if(s.querySelector("option[data-t]")){
 for(const o of s.options)if(o.dataset.t)o.className="t-"+o.dataset.t;s.addEventListener("change",()=>teinter(s));setTimeout(()=>teinter(s))}
function memoire(){try{localStorage.removeItem("code")}catch(e){}}
memoire();$("c").value=decodeURIComponent(location.hash.slice(1))||$("c").value;
if(location.hash){history.replaceState(null,"",location.pathname+location.search)}
const champCode=()=>{$("c").hidden=$("c").type=="password"};
const voirCode=oui=>{$("c").type=oui?"text":"password";$("cc").textContent=oui?$("cc").dataset.masquer:$("cc").dataset.voir;champCode()};
$("cc").dataset.voir=$("cc").textContent;$("cc").onclick=()=>voirCode($("c").type=="password");champCode();
document.addEventListener("visibilitychange",()=>{if(document.hidden)voirCode(false)});
let minuterie;
let journal=[];try{journal=JSON.parse(sessionStorage.getItem("log"))||[]}catch(e){}
async function copier(t){try{await navigator.clipboard.writeText(t);return true}catch(e){const z=document.createElement("textarea");z.value=t;document.body.append(z);z.select();const ok=document.execCommand("copy");z.remove();return ok}}
const creerEl=(n,p={})=>Object.assign(document.createElement(n),p);
function boite(titre){const d=creerEl("dialog");d.style.cssText="width:min(26em,92vw);max-height:85vh;box-sizing:border-box;overflow:auto;border:1px solid #8886;border-radius:.8em;background:Canvas;color:CanvasText";
 d.append(creerEl("b",{textContent:titre}));document.body.append(d);d.addEventListener("close",()=>d.remove());return d}
const bouton=(texte,f)=>creerEl("button",{type:"button",textContent:texte,onclick:f});
const canalAppel=async(q,corps)=>{const r=await fetch("/canal?"+new URLSearchParams(q),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});if(!r.ok)throw await r.text()||T.echec;return r.json()};
// fichier : arbre du projet, envoi depuis l'appareil, ou chemin sur le serveur
function zoneFichier(projet,choisi){const z=creerEl("div"),arbre=creerEl("div"),envoi=creerEl("input",{type:"file"}),chemin=creerEl("input",{autocomplete:"off",autocapitalize:"none",spellcheck:false});
 z.append(bouton(T.canal_arbre,async()=>{try{const d=await canalAppel({action:"arbre",projet}),dossiers=new Map([["",arbre]]);arbre.replaceChildren();
   for(const f of d.fichiers){const parties=f.split("/");let cle="",parent=arbre;
    for(const nom of parties.slice(0,-1)){cle+=nom+"/";let n=dossiers.get(cle);if(!n){n=creerEl("details");n.style.marginLeft=".8em";n.append(creerEl("summary",{textContent:""+nom}));parent.append(n);dossiers.set(cle,n)}parent=n}
    parent.append(bouton(""+parties.at(-1),()=>choisi(f)))}}catch(e){noter(String(e),false)}}),arbre,
  creerEl("label",{textContent:T.canal_appareil}),envoi,creerEl("label",{textContent:T.canal_chemin}),chemin,bouton(T.canal_valider,()=>{if(chemin.value.trim())choisi(chemin.value.trim())}));
 envoi.onchange=async()=>{const f=envoi.files[0];if(!f)return;const w=attente(T.attente);try{choisi((await canalAppel({action:"envoyer",projet,nom:f.name},f)).chemin)}catch(e){noter(String(e),false)}w.fin()};
 return z}
const questions=new Set();let questionOuverte=null;
function questionner(e,suite,forcer){const q=e.demande;if(!q||questionOuverte||!forcer&&questions.has(q.n))return;questions.add(q.n);
 const d=questionOuverte=boite(e.projet+" / "+e.script);d.addEventListener("close",()=>{questionOuverte=null});
 const texte=creerEl("p",{textContent:q.invite||T.canal_question});texte.style.whiteSpace="pre-wrap";d.append(texte);
 let parti=false;const repondre=async v=>{if(parti)return;parti=true;try{await canalAppel({action:"repondre",id:e.id,n:q.n},v)}catch(x){noter(String(x),false)}d.close();suite()};
 if(q.genre=="oui_non")d.append(bouton(T.canal_oui,()=>repondre(q.oui)),bouton(T.canal_non,()=>repondre(q.non)));
 else if(q.genre=="chemin")d.append(zoneFichier(e.projet,repondre));
 else{const f=creerEl("form"),s=creerEl("input",{type:q.secret?"password":"text",autocomplete:"off",autocapitalize:"none",spellcheck:false});f.append(s,creerEl("button",{textContent:T.canal_valider}));f.onsubmit=x=>{x.preventDefault();repondre(s.value)};d.append(f)}
 d.append(bouton(T.fermer,()=>d.close()));d.classList.add("saisie");integrer(d,true);
 viser(d,q.genre=="oui_non"?null:d.querySelector("input:not([type=file]),button"))}
let dernierClic=null;addEventListener("click",e=>{dernierClic=e.target},true);
// tout s'affiche dans la page, à côté de ce qui l'a demandé ; partout=true : en tête de page
function integrer(d,partout){const c=!partout&&(dernierClic?.isConnected&&dernierClic.closest("dialog,aside,details.carte")||document.querySelector("#sb.ouvert,#ma.ouvert"));
 d.classList.add("integre");if(c&&c!==d&&c.firstElementChild)c.firstElementChild.after(d);else $("w").after(d);d.show();d.scrollIntoView({block:"nearest"})}
// demander(texte) : true ou false ; demander(texte,defaut) : texte saisi, ou null
function demander(texte,defaut){return new Promise(fin=>{const saisie=defaut!==undefined,d=boite(""),p=creerEl("p",{textContent:texte});let v=saisie?null:false;p.style.whiteSpace="pre-wrap";d.append(p);
 const clore=x=>{v=x;d.close()};d.addEventListener("close",()=>fin(v));
 if(saisie){const f=creerEl("form"),s=creerEl("input",{value:defaut,autocomplete:"off",autocapitalize:"none",spellcheck:false});f.append(s,creerEl("button",{textContent:T.canal_valider}),bouton(T.fermer,()=>d.close()));f.onsubmit=e=>{e.preventDefault();clore(s.value)};d.append(f);integrer(d);s.focus()}
 else{d.append(bouton(T.canal_oui,()=>clore(true)),bouton(T.canal_non,()=>clore(false)));integrer(d)}})}
const saisies=new Map();
if($("cp")){const v=n=>$("cp_"+n)?$("cp_"+n).value.trim():"";
 const agir=async(action,donnees)=>{try{const r=await fetch("/comptes?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent(v("admin"))},body:JSON.stringify(donnees||{})});
   if(!r.ok)throw await r.text()||T.echec;return await r.json()}catch(e){noter(String(e),false)}};
 const charger=async()=>{const d=await agir("etat");if(!d)return;$("cp_nom").value=d.nom;$("cp_email").value=d.email;
  $("cpl").replaceChildren(...d.logins.map(([hote,u])=>{const l=creerEl("p",{textContent:hote+" · "+u+" "});l.append(bouton($("cp").dataset.retirer,async()=>{if(await demander($("cp").dataset.retirer+" "+hote+" ?")&&await agir("retirer",{hote}))charger()}));return l}))};
 $("cp").addEventListener("toggle",()=>{if($("cp").open)charger()});
 for(const b of document.querySelectorAll("[data-cp]"))b.onclick=async()=>{const a=b.dataset.cp,champs={git:["hote","utilisateur","jeton"],identite:["nom","email"],api:["api"],code:["code"],admin:["code_admin"]}[a];
  const donnees=a=="git"||a=="identite"?Object.fromEntries(champs.map(n=>[n,v(n)])):{valeur:v(champs[0])};
  if(!await agir(a,donnees))return;noter($("cp").dataset.ok);
  if(a=="code"){$("c").value=donnees.valeur;location.reload();return}
  if(a=="admin"&&$("cp_admin"))$("cp_admin").value=donnees.valeur;
  for(const n of ["jeton","api","code_admin"])$("cp_"+n).value="";charger()}}
async function parametres(appel,q,titre,parti){
 const i=(await appel("/executer",{...q,formulaire:"champs"})).formulaire;
 if(!i)return parti(await appel("/executer",q,""));
 const el=(n,p={})=>Object.assign(document.createElement(n),p),cle=JSON.stringify(q),m=saisies.get(cle)||{v:{},commande:null,extra:""};
 const d=el("dialog"),f=el("form"),erreur=el("p",{role:"alert"}),lecteurs=[],lignes=[];
 d.style.cssText="width:min(26em,92vw);max-height:85vh;box-sizing:border-box;overflow:auto;border:1px solid #8886;border-radius:.8em;background:Canvas;color:CanvasText";erreur.style.color="#d33";
 f.append(el("b",{textContent:T.param_titre.replace("{0}",titre)}));
 let menu=null;
 if(i.commandes.length){menu=el("select");menu.append(...i.commandes.map(c=>new Option(c,c)));if(i.commandes.includes(m.commande))menu.value=m.commande;f.append(el("label",{textContent:T.param_commande}),menu)}
 for(const c of i.champs){const bloc=el("div"),nom=c.nom+(c.requis?" *":""),k=c.commande+"|"+c.nom,a=m.v[k];let w;
  if(c.genre=="drapeau"){w=el("input",{type:"checkbox",checked:!!a});w.style.cssText="display:inline;width:auto;margin-right:.6em";
   const l=el("label",{title:c.aide});l.append(w,nom);bloc.append(l)}
  else{bloc.append(el("label",{textContent:nom}));if(c.aide)bloc.append(el("small",{textContent:c.aide}));
   if(c.genre=="choix"||c.genre=="bascule"){const v=(c.requis?[]:[""]).concat(c.choix),p=a??c.defaut;w=el("select");w.append(...v.map(x=>new Option(x||T.param_defaut,x)));if(v.includes(p))w.value=p}
   else{w=el("input",{type:c.secret?"password":"text",value:a||"",autocomplete:"off",autocapitalize:"none",spellcheck:false,
     placeholder:c.defaut!==null?T.param_si_vide.replace("{0}",c.defaut):c.multiple||c.repeter?T.param_plusieurs:""})}
   bloc.append(w);
   if(!c.secret&&c.genre!="choix"&&c.genre!="bascule"&&["fichier","file","chemin","path"].some(x=>(c.nom+" "+c.aide).toLowerCase().includes(x))){
    const champ=w;bloc.append(bouton(""+T.canal_choisir,()=>{const b=boite(c.nom);b.append(zoneFichier(q.projet,v=>{const p=v.includes(" ")?"'"+v+"'":v;champ.value=c.multiple||c.repeter?(champ.value+" "+(c.multiple||c.repeter?p:v)).trim():v;b.close()}),bouton(T.fermer,()=>b.close()));integrer(b)}))}}
  lecteurs.push([k,c,()=>c.genre=="drapeau"?w.checked:w.value]);lignes.push([c,bloc]);f.append(bloc)}
 const extra=el("input",{value:m.extra,autocomplete:"off",autocapitalize:"none"}),ok=el("button",{textContent:T.param_lancer}),non=el("button",{type:"button",textContent:T.param_fermer,onclick:()=>d.close()});
 f.append(el("label",{textContent:T.param_libres}),extra,erreur,ok,non);
 const filtrer=()=>{for(const[c,b]of lignes)b.hidden=c.commande!==null&&c.commande!==menu?.value};
 if(menu)menu.onchange=filtrer;filtrer();
 f.onsubmit=async e=>{e.preventDefault();ok.disabled=true;erreur.textContent="";
  const valeurs=lecteurs.map(x=>x[2]()),commande=menu?menu.value:null;
  try{const r=await appel("/executer",{...q,formulaire:"valeurs"},JSON.stringify({valeurs,commande,extra:extra.value}));
   saisies.set(cle,{commande,extra:extra.value,v:Object.fromEntries(lecteurs.flatMap(([k,c],n)=>c.secret?[]:[[k,valeurs[n]]]))});
   d.close();await parti(r)}catch(x){erreur.textContent=String(x);ok.disabled=false;
   const fautif=i.champs.find(c=>String(x).endsWith(" "+c.nom));if(fautif)cibler(fautif.nom)}};
 const cibler=nom=>{const l=lignes.filter(([,b])=>!b.hidden),[,b]=(nom?l.find(([c])=>c.nom==nom):l.find(([c,b])=>c.requis&&!b.querySelector("input,select")?.value)||l[0])||[];
  viser(b||extra,b?b.querySelector("button")||b.querySelector("input,select"):extra)};
 d.onclose=()=>d.remove();d.append(f);document.body.append(d);d.classList.add("saisie");integrer(d);cibler()}
const lignes=new WeakMap();
const TONS={vert:["#b","#ba","#fb","#fdl","#nb","#kb","#gc","#commit","#mga","a[download]","fp_telecharger","maj_valider","otp_valider"],violet:["#fex","canal_executer","param_lancer"],
 ambre:["#fu","#push","#fm_git","#mgm","#sm","#sg","#frp","#frn","fp_renommer","fp_remplacer"],rouge:["#fsu","#lv","#exs","fp_supprimer","canal_supprimer","canal_arreter"],gris:["#cx","#sx","#fx","#mx","maj_annuler","param_fermer"]};
function teindre(){for(const b of document.querySelectorAll("button,a.dl")){const texte=b.textContent.trim();
 const ton=Object.keys(TONS).find(n=>TONS[n].some(c=>c[0]=="#"||c[0]=="a"&&c[1]=="["?b.matches(c):T[c]===texte));if(ton&&b.dataset.ton!=ton)b.dataset.ton=ton;else if(!ton&&b.dataset.ton)delete b.dataset.ton}}
new MutationObserver(teindre).observe(document.body,{childList:true,subtree:true,characterData:true});teindre();
function instant(){const d=new Date(),z=n=>String(n).padStart(2,"0");return d.getFullYear()+"-"+z(d.getMonth()+1)+"-"+z(d.getDate())+" "+z(d.getHours())+":"+z(d.getMinutes())+":"+z(d.getSeconds())}
// aperçu dans la page : image, vidéo, son, PDF et texte ; les autres fichiers gardent seulement leurs boutons
const GENRES=[["#c77700",/\\.(zip|tar|gz|xz|7z|rar)$/i],["#c0392b",/\\.pdf$/i],["#1e8e5a",/\\.(csv|xlsx?|json|parquet|ods)$/i],["#2a7de1",/\\.(py|js|ts|html|css|c|h|cpp|sh|md|txt|docx?|odt)$/i],["#8e44ad",/\\.(mp3|wav|ogg|mp4|mkv|webm)$/i],["#00838f",/\\.(png|jpe?g|gif|webp|bmp)$/i]];
function apercu(n,taille,url){const ext=n.split(".").pop().toLowerCase(),voir=url+"&voir=1";
 const creer=(t,attributs)=>{const e=Object.assign(document.createElement(t),attributs);e.style.cssText="display:block;max-width:100%;margin:.4em 0";return e};
 if(/^(png|jpe?g|gif|webp|bmp|svg)$/.test(ext))return creer("img",{src:voir,alt:n,loading:"lazy"});
 if(/^(mp4|webm|mkv|mov|m4v|ogv)$/.test(ext))return creer("video",{src:voir,controls:true,preload:"metadata",playsInline:true});
 if(/^(mp3|wav|ogg|m4a|aac|flac|opus)$/.test(ext)){const a=creer("audio",{src:voir,controls:true,preload:"metadata"});a.style.width="100%";return a}
 if(ext=="pdf"){if(!navigator.pdfViewerEnabled)return null;      // sans lecteur intégré (Android) : bouton Ouvrir
  const f=creer("iframe",{src:voir,title:n,loading:"lazy"});f.style.cssText="width:100%;height:70vh;border:0";return f}
 if(/^(txt|md|log|csv|tsv|json|xml|ya?ml|toml|ini|cfg|conf|py|js|ts|css|html|sh|sql|c|h|cpp|rs|go|java)$/.test(ext)){
  const t=creer("pre",{});t.style.cssText="max-height:18em;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere";
  fetch(voir,taille>100000?{headers:{Range:"bytes=0-99999"}}:{}).then(x=>x.ok?x.text():Promise.reject()).then(x=>t.textContent=x+(taille>100000?"\\n…":"")).catch(()=>t.remove());return t}
 return null}
function retours(liste){const boite=document.createElement("div");      // chaque fichier rendu : Télécharger toujours, Ouvrir en plus
 for(const[n,taille,url]of liste||[]){const c=document.createElement("div"),o=document.createElement("a");
  const page=n.endsWith(".page.html");o.textContent=T.canal_ouvrir+(page?"":" ↗");o.href=url+(page?"&page=1":"&voir=1");if(!page){o.target="_blank";o.rel="noopener"}o.className="dl";const v=apercu(n,taille,url);if(v)c.append(v);c.append(carte({nom:n,taille,url}),o);boite.append(c)}
 return boite}
function ligne(x){const p=document.createElement("p"),h=document.createElement("small"),s=document.createElement("span"),b=document.createElement("button");p.className=x.ok?"":"err";s.textContent=x.heure;
 b.type="button";b.textContent=T.fp_copier;b.onclick=async()=>{b.textContent=await copier(x.texte)?T.fp_copie:T.echec;setTimeout(()=>b.textContent=T.fp_copier,1500)};

 const d=document.createElement("button");d.type="button";d.textContent=T.fp_supprimer;d.onclick=()=>{journal=journal.filter(j=>j!==x);p.remove();try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(e){}garder()};
 const m=document.createElement("span");m.textContent=x.texte;
 h.append(s,b,d);p.append(h,m,retours(x.fichiers));lignes.set(x,p);$("lj").prepend(p)}
journal.forEach(ligne);
let garder=()=>{},fpEtat=null;
// log envoyé sur les notifications du système : permission demandée au navigateur, sur clic seulement
let notifOui=false,swPret=null,numero=0;try{notifOui=localStorage.getItem("notifs")=="1"}catch(e){}
const notifActives=()=>notifOui&&window.isSecureContext&&"Notification" in window&&Notification.permission=="granted";
// Web Push : c'est le serveur qui prévient à la fin d'un script, même page quittée
let pushActif=false;
const appelPush=async(action,corps)=>{const r=await fetch("/push?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});if(!r.ok)throw await r.text();return r.json()};
// certificat non reconnu : le service worker est refusé ; un seul message, avec le certificat à installer
let avisFait=false;
function avisCertificat(){if(avisFait)return;avisFait=true;const a=document.createElement("a");
 a.href="/ac.crt";a.download="serena-ac.crt";a.textContent=T.notif_ac;a.className="dl";$("bnotif").after(a);consigner(T.notif_certificat,false,true)}
const preparerSW=()=>swPret||=navigator.serviceWorker?navigator.serviceWorker.register("/sw.js").then(()=>navigator.serviceWorker.ready).catch(e=>{if(e.name=="SecurityError")avisCertificat();return null}):Promise.resolve(null);
async function abonnerPush(){if(!window.PushManager)throw"Push API";const r=await preparerSW();if(!r)throw"Service Worker";
 const{cle}=await appelPush("cle");
 const octets=Uint8Array.from(atob(cle.replace(/-/g,"+").replace(/_/g,"/")),c=>c.charCodeAt(0));
 let a=await r.pushManager.getSubscription();
 if(a&&new Uint8Array(a.options.applicationServerKey).join()!=octets.join()){await a.unsubscribe();a=null}
 a||=await r.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:octets});
 await appelPush("abonner",JSON.stringify(a));pushActif=true}
async function couperPush(){pushActif=false;try{const a=await(await navigator.serviceWorker.ready).pushManager.getSubscription();if(a){await appelPush("retirer",JSON.stringify(a));await a.unsubscribe()}}catch(e){consigner(String(e),false)}}
async function notifier(x){if(!notifActives()||pushActif&&/^\\d{15,}$/.test(x.id))return;
 const titre="Serena",options={body:x.texte.trim().slice(-300),tag:String(x.id||"log-"+Date.now()+"-"+ ++numero),renotify:true,icon:"/icone.png"};
 // Android n'accepte que la notification d'un service worker ; à défaut, notification directe
 try{const r=await preparerSW();if(r)await r.showNotification(titre.slice(0,120),options);else new Notification(titre.slice(0,120),options).onclick=()=>window.focus()}catch(e){if(e.name=="TypeError")avisCertificat();else consigner(String(e),false,true)}}
function consigner(texte,ok=true,muet=false){const x={texte:String(texte).slice(0,20000),ok,heure:instant()};journal=[...journal,x].slice(-200);ligne(x);if(!muet)notifier(x);try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(e){}garder()}
function sortie(id,texte,ok=true,fichiers=[]){let x=journal.find(j=>j.id==id);
 if(!x){x={id,texte,ok,fichiers,heure:instant()};journal=[...journal,x].slice(-200);ligne(x);notifier(x)}
 else if(x.texte!=texte||x.ok!=ok||JSON.stringify(x.fichiers||[])!=JSON.stringify(fichiers)){const memes=JSON.stringify(x.fichiers||[])==JSON.stringify(fichiers),change=x.ok!=ok||x.texte.split("\\n")[0]!=texte.split("\\n")[0];Object.assign(x,{texte,ok,fichiers});if(change)notifier(x);const p=lignes.get(x);if(p){p.className=ok?"":"err";p.childNodes[1].textContent=texte;if(!memes)p.lastChild.replaceWith(retours(fichiers))}}else return;
 try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(e){}garder()}
$("lv").onclick=()=>{journal=[];$("lj").replaceChildren();try{sessionStorage.removeItem("log")}catch(e){}};
function noter(texte,ok=true,duree=ok?4000:8000){consigner(texte,ok);clearTimeout(minuterie);const n=$("n");minuterie=setTimeout(()=>n.hidden=true,duree);{const i=new Image(),d=document.createElement("div"),t=document.createElement("b");i.src="/icone.png";i.alt="";i.onerror=()=>i.remove();t.textContent="Serena";d.append(t,String(texte).split("\\n")[0]);n.replaceChildren(i,d)}n.className=ok?"":"err";n.hidden=false;if(navigator.vibrate)navigator.vibrate(ok?200:[100,80,100])}
{const b=$("bnotif"),libelle=()=>b.textContent=notifActives()?T.notif_desactiver:T.notif_activer,
  choisir=oui=>{notifOui=oui;try{localStorage.setItem("notifs",oui?"1":"0")}catch(e){}libelle()};
 b.hidden=false;libelle();
 b.onclick=async()=>{if(notifActives()){choisir(false);await couperPush();return noter(T.notif_coupe)}
  if(!window.isSecureContext)return noter(T.notif_https,false);
  if(!("Notification" in window))return noter(T.notif_absent,false);
  if(await Notification.requestPermission()!="granted")return noter(T.notif_refus,false);
  swPret=null;avisFait=false;document.querySelector('a[href="/ac.crt"]')?.remove();
  if(!await preparerSW()&&/Android/i.test(navigator.userAgent)){choisir(false);return avisCertificat()}
  choisir(true);try{await abonnerPush();noter(T.notif_push)}catch(e){noter(T.notif_sans_push+" : "+e,false)}};
 if(notifActives()&&$("c").value.trim().length==$("c").maxLength)abonnerPush().catch(e=>{if(e!="Service Worker")consigner(String(e),false)})}
$("n").onclick=()=>{$("n").hidden=true;onglet(cartes.findIndex(c=>c.id=="lg"))};
for(const b of document.querySelectorAll(".dc"))b.onclick=async()=>{const d=b.dataset.s,t=[...document.querySelectorAll(d||"#intro,#doc h3,#doc pre")].map(p=>p.textContent).join("\\n\\n");
 const ok=await copier(t);noter(ok?T.fp_copie:T.echec,ok)};
const cartes=[...document.querySelectorAll("[data-onglet]")];
function deplier(bouton,menu,oui){menu.classList.toggle("ouvert",oui);bouton.setAttribute("aria-expanded",oui)}
function menu(bouton,boite){bouton.onclick=()=>deplier(bouton,boite,!boite.classList.contains("ouvert"));
 addEventListener("click",e=>{if(!bouton.contains(e.target))deplier(bouton,boite,false)});
 addEventListener("keydown",e=>{if(e.key=="Escape")deplier(bouton,boite,false)})}
menu($("om"),$("mo"));
function lateral(oui){if(!$("sb"))return;$("sb").classList.toggle("ouvert",oui);$("vo").hidden=!oui}
function volet(oui){if(!$("ma"))return;$("ma").classList.toggle("ouvert",oui);$("mv").hidden=!oui}
function onglet(i){volet(false);cartes.forEach((c,j)=>{c.hidden=i!=j;$("o").children[j].setAttribute("aria-selected",i==j)});$("ot").textContent=cartes[i].dataset.onglet;
 lateral(cartes[i].id=="fp"&&$("fz").hidden);try{sessionStorage.setItem("onglet",i)}catch(e){}}
// amène sur ce qui attend l'utilisateur : ouvre l'onglet et les blocs repliés, défile, place le curseur
function viser(n,saisie){if(!n)return;const i=cartes.findIndex(c=>c.contains(n));if(i>=0&&cartes[i].hidden)onglet(i);
 for(let d=n.closest("details");d;d=d.parentElement.closest("details"))d.open=true;
 setTimeout(()=>{n.scrollIntoView({block:"center",behavior:"smooth"});saisie?.focus({preventScroll:true})},150)}
// le log d'une exécution, ou directement son fichier s'il en a rendu un
function montrerLog(id){const x=journal.find(j=>j.id==id),p=x&&lignes.get(x);if(!p)return;
 lateral(false);onglet(cartes.findIndex(c=>c.id=="lg"));viser(x.fichiers?.length?p.lastChild.firstChild:p)}
cartes.forEach((c,i)=>{const b=document.createElement("button");b.type="button";b.textContent=c.dataset.onglet;b.onclick=()=>onglet(i);$("o").append(b)});
// chaque champ de code (administrateur, comptes, jeton) a son bouton Afficher ; celui du haut a déjà le sien
for(const c of document.querySelectorAll("input[type=password]:not(#c)")){const b=document.createElement("button");b.type="button";b.textContent=$("cc").dataset.voir||$("cc").textContent;
 const voir=b.textContent;b.onclick=()=>{const v=c.type=="password";c.type=v?"text":"password";b.textContent=v?$("cc").dataset.masquer:voir};c.after(b)}
// place de cet appareil rendue volontairement : depuis la page du profil (à défaut, le menu), ou en ouvrant une autre adresse depuis le Log
async function liberer(vers){const r=await fetch("/liberer",{method:"POST",headers:{"X-Code":$("c").value.trim()}}).catch(()=>null);
 if(!r||!r.ok)return noter(T.echec,false);try{sessionStorage.clear()}catch(e){}if(vers)location.assign(vers);else location.reload()}
{const b=document.createElement("button");b.type="button";b.textContent=T.liberer;b.onclick=()=>liberer();($("pr")||$("o")).append(b)}
$("lj").addEventListener("click",async e=>{const a=e.target.closest("a[href]");if(!a||!journal.some(x=>x.texte.startsWith(T.autres_adresses)&&x.texte.split("\\n").includes(a.textContent)))return;
 e.preventDefault();await copier(a.textContent);liberer(a.href)},true);
// le profil s'ouvre par l'avatar, pas par le menu (le bouton reste en place, masqué : le menu suit l'ordre des cartes)
{const i=cartes.findIndex(c=>c.id=="pr"),a=$("av");if(i>=0){$("o").children[i].style.display="none";a.style.cursor="pointer";a.tabIndex=0;a.setAttribute("role","button");
 a.title=a.ariaLabel=cartes[i].dataset.onglet;a.onclick=()=>onglet(i);a.onkeydown=e=>{if(e.key=="Enter"||e.key==" "){e.preventDefault();onglet(i)}}}}
let depart=0;try{depart=+sessionStorage.getItem("onglet")||0}catch(e){}onglet(cartes[depart]?depart:0);
const taches=new Set();let tictac=0;
function peindre(){const t=[...taches].pop();$("w").hidden=!t;if(!t){clearInterval(tictac);tictac=0;return}
 const s=Math.floor((Date.now()-t.debut)/1000),p=t.part;let x=t.texte;
 if(p!==null&&p<1){x+=" — "+Math.floor(p*100)+" %";if(s>=2&&p>0)x+=" — "+T.reste+" "+Math.ceil(s*(1-p)/p)+" s"}
 else{if(p!==null)x+=" — "+T.traitement;x+=" ("+s+" s)"}
 $("wt").textContent=x}
function attente(texte){const t={texte,debut:Date.now(),part:null};taches.add(t);tictac||=setInterval(peindre,500);peindre();
 return {avance(p){t.part=p;peindre()},fin(){taches.delete(t);peindre()}}}
// un .txt reçoit son extension finale ; null : annulé
async function extension(nom){if(!/\\.txt$/i.test(nom))return "";const dans=nom.slice(0,-4).match(/\\.([A-Za-z0-9]{1,8})$/);
 const e=await demander(T.fp_ext_finale.replace("{0}",nom),dans?dans[1]:"");if(e===null)return null;const x=e.trim().replace(/^\\./,"");
 if(x&&x!="-"&&!/^[A-Za-z0-9][A-Za-z0-9._+-]{0,19}$/.test(x)){noter(T.fp_nom_invalide+" : "+x,false);return null}return x}
async function un(file){const ext=await extension(file.name);if(ext===null)return Promise.resolve(true);return new Promise(fin=>{
 const li=document.createElement("li"),p=document.createElement("progress"),s=document.createElement("span");
 s.textContent=file.name;li.append(s,p);$("l").prepend(li);p.max=1;p.value=0;
 const w=attente(file.name),r=new XMLHttpRequest();r.open("POST","/envoi?"+new URLSearchParams({nom:file.name,ext}));
 r.setRequestHeader("X-Code",$("c").value.trim());
 r.upload.onprogress=e=>{if(e.lengthComputable){p.value=e.loaded/e.total;w.avance(p.value)}};
 r.onload=()=>{w.fin();li.remove();noter(file.name+" : "+(r.status==200?T.recu:r.status==403?T.refus:T.echec),r.status==200);fin(r.status!=403)};
 r.onerror=()=>{w.fin();li.remove();noter(file.name+" : "+T.echec,false);fin(true)};
 r.send(file)})}
let zip,entrees,fin,tour=0;
function arbre(noms){
  const racine={d:new Map(),f:[]};
  for(const nom of noms){const t=nom.split("/"),f=t.pop();let n=racine,chemin="";
   for(const x of t){chemin+=x+"/";if(!n.d.has(x))n.d.set(x,{d:new Map(),f:[],chemin});n=n.d.get(x)}
   if(f)n.f.push([f,nom])}
  return racine}
function caseACocher(valeur){const b=document.createElement("input");b.type="checkbox";b.value=valeur;return b}
function branche(n,ouverte){
  const bloc=document.createDocumentFragment(),tri=(x,y)=>x[0].localeCompare(y[0]);
  for(const [nom,enfant] of [...n.d].sort(tri)){
   const d=document.createElement("details"),s=document.createElement("summary"),c=document.createElement("div");
   d.open=ouverte;s.append(caseACocher(enfant.chemin),""+nom);c.append(branche(enfant,false));d.append(s,c);bloc.append(d)}
  for(const [nom,chemin] of [...n.f].sort(tri)){const l=document.createElement("label");const o=document.createElement("button");o.type="button";o.className="oeil";o.textContent=T.voir_code;o.setAttribute("aria-label",nom);o.onclick=()=>voirZip(chemin);l.append(caseACocher(chemin),""+nom,o);bloc.append(l)}
  return bloc}
function cocher(e){
  const b=e.target;let d=b.parentElement.parentElement;
  if(b.parentElement.tagName=="SUMMARY"){for(const x of d.querySelectorAll("input")){x.checked=b.checked;x.indeterminate=false}d=d.parentElement.closest("details")}
  else d=b.parentElement.closest("details");
  for(;d&&$("a").contains(d);d=d.parentElement.closest("details")){
   const p=d.querySelector(":scope>summary>input"),e=[...d.querySelectorAll(":scope>div>label>input,:scope>div>details>summary>input")];
   p.checked=e.length>0&&e.every(x=>x.checked);p.indeterminate=!p.checked&&e.some(x=>x.checked||x.indeterminate)}}
if($("m")){
 const voir=()=>{$("d").hidden=!$("m").checked;$("x").multiple=!$("m").checked};
 const lire=async()=>{const moi=++tour,a=$("a"),f=$("x").files[0];a.replaceChildren();$("r").textContent="";zip=null;if(!$("m").checked||!f){volet(false);return}volet(true);
  a.textContent=T.maj_analyse;const w=attente(T.maj_analyse);
  try{const octets=new Uint8Array(await f.arrayBuffer());await new Promise(ok=>setTimeout(ok,30));if(moi!=tour)return;
   const v=new DataView(octets.buffer);let e=octets.length-22;
   while(e>=0&&v.getUint32(e,true)!=0x06054b50)e--;
   if(e<0||v.getUint16(e+10,true)==65535)throw 0;
   let c=v.getUint32(e+16,true);const debutIndex=c,liste=[];
   for(let i=v.getUint16(e+10,true);i>0;i--){const l=v.getUint16(c+28,true),n=46+l+v.getUint16(c+30,true)+v.getUint16(c+32,true);
    liste.push({nom:new TextDecoder().decode(octets.subarray(c+46,c+46+l)),utf8:v.getUint16(c+8,true)&2048,crc:v.getUint32(c+16,true),taille:v.getUint32(c+24,true),cd:octets.slice(c,c+n),debut:v.getUint32(c+42,true)});c+=n}
   const racine=arbre(liste.map(x=>x.nom));
   const vue=branche(racine,racine.d.size==1&&!racine.f.length);
   zip=octets;entrees=liste;fin=debutIndex;a.replaceChildren(vue);
  }catch(e){if(moi==tour){zip=null;a.textContent=T.maj_illisible;noter(T.maj_illisible,false)}}finally{w.fin()}};
 $("a").onchange=cocher;$("mb").onclick=()=>volet(true);$("mx").onclick=$("mv").onclick=()=>volet(false);
 addEventListener("keydown",e=>{if(e.key=="Escape")volet(false)});
 $("m").onchange=()=>{voir();lire()};$("x").onchange=lire;voir()}
function numeroter(pre,html,titre,nom){
  const code=document.createElement("code");code.innerHTML=html;
  const n=code.textContent?code.textContent.replace(/\\r?\\n$/,"").split("\\n").length:0;
  const nums=document.createElement("span");nums.className="nl";nums.setAttribute("aria-hidden","true");nums.textContent=Array.from({length:n},(_,i)=>i+1).join("\\n");
  pre.replaceChildren(nums,code);titre.textContent=nom+" — "+T.fp_lignes+" : "+n}
async function voirZip(nom){const x=entrees.find(e=>e.nom==nom);if(!x||!zip)return;
 try{const v=new DataView(zip.buffer),d=x.debut+30+v.getUint16(x.debut+26,true)+v.getUint16(x.debut+28,true),c=new DataView(x.cd.buffer);
  let octets=new Blob([zip.subarray(d,d+c.getUint32(20,true))]);
  if(c.getUint16(10,true))octets=await new Response(octets.stream().pipeThrough(new DecompressionStream("deflate-raw"))).blob();
  const r=await fetch("/colorer?nom="+encodeURIComponent(nom.split("/").pop()),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:octets});
  if(!r.ok)throw r.status==403?T.refus:await r.text()||T.echec;
  numeroter($("ce"),(await r.json()).html,$("cn"),nom);$("cv").hidden=false;$("ce").scrollTo(0,0)
 }catch(e){noter(typeof e=="string"?e:T.echec,false)}}
let zoom=14;try{zoom=+localStorage.getItem("zoom")||14}catch(e){}
function zoomer(d){if(d)zoom=Math.max(.5,+(zoom*(d>0?1.2:1/1.2)).toFixed(2));document.documentElement.style.setProperty("--z",zoom+"px");try{localStorage.setItem("zoom",zoom)}catch(e){}}
zoomer(0);document.querySelectorAll(".zm").forEach(b=>b.onclick=()=>zoomer(+b.dataset.d));
$("cx").onclick=()=>$("cv").hidden=true;addEventListener("keydown",e=>{if(e.key=="Escape")$("cv").hidden=true});
function filtrer(exclus,deja=new Set()){
  const debuts=entrees.map(x=>x.debut).sort((x,y)=>x-y), corps=[], cds=[];let pos=0,taille=0;
  for(const x of entrees){ if(deja.has(x.nom)||exclus.some(n=>n.endsWith('/')?x.nom.startsWith(n):x.nom==n)) continue;
    const bloc=zip.subarray(x.debut,debuts[debuts.indexOf(x.debut)+1]??fin), cd=x.cd.slice(); new DataView(cd.buffer).setUint32(42,pos,true);
    corps.push(bloc);cds.push(cd);pos+=bloc.length;taille+=cd.length }
  if(!cds.length&&!deja.size) throw T.maj_vide;
  const f=new Uint8Array(22), v=new DataView(f.buffer);
  v.setUint32(0,0x06054b50,true);v.setUint16(8,cds.length,true);v.setUint16(10,cds.length,true);v.setUint32(12,taille,true);v.setUint32(16,pos,true);
  return new Blob([...corps,...cds,f]);
}
function valider(s,a){return new Promise(oui=>{
  const lignes=[[T.maj_nouveaux,a.nouveaux],[T.maj_modifies,a.modifies],[T.maj_supprimes,a.supprimes]].filter(x=>x[1].length).map(x=>x[0]+" : "+x[1].length+"\\n  "+x[1].join("\\n  "));
  const liste=document.createElement("div");liste.textContent=lignes.join("\\n")||T.maj_rien;liste.style.cssText="white-space:pre-wrap;max-height:40vh;overflow:auto;overflow-wrap:anywhere";
  s.replaceChildren(liste);s.scrollIntoView({block:"nearest"});
  for(const [texte,choix] of lignes.length?[[T.maj_valider,true],[T.maj_annuler,false]]:[]){const b=document.createElement("button");b.type="button";b.textContent=texte;b.onclick=()=>{s.textContent="";oui(choix)};s.append(b)}
  if(!lignes.length)oui(false)})}
async function appliquer(){
 const s=$("r");let w;
 try{if(!$("q").value)throw T.maj_choisir_cible;
  if(!zip)throw T.maj_choisir;
  const exclus=[...$("a").querySelectorAll(":checked")].map(b=>b.value),projet=encodeURIComponent($("q").value);
  filtrer(exclus);s.textContent="";w=attente(T.maj_examen);
  let jeton="",deja=new Set();
  try{const liste=entrees.filter(x=>!x.nom.endsWith("/")&&(x.utf8||/^[\\x00-\\x7f]*$/.test(x.nom))&&!exclus.some(n=>n.endsWith("/")?x.nom.startsWith(n):x.nom==n)).map(x=>[x.nom,x.crc,x.taille]);
   const c=await fetch("/comparer?projet="+projet,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(liste)});
   if(c.ok){const j=await c.json();jeton=j.jeton;deja=new Set(j.identiques)}}catch(e){}
  const corps=filtrer(exclus,deja);
  const envoi={method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps},url="/maj?projet="+projet+"&jeton="+jeton;
  const e=await fetch(url+"&examen=1",envoi);
  if(!e.ok)throw e.status==403?T.refus:await e.text()||T.echec;
  const plan=await e.json();w.fin();
  if(!await valider(s,plan))return;
  w=attente(T.maj_cours);
  const r=await fetch(url,envoi);
  if(!r.ok)throw r.status==403?T.refus:await r.text()||T.echec;
  const d=await r.json();
  noter(T.maj_ecrits+" : "+d.applied_files.length+", "+T.maj_supprimes+" : "+d.deleted_files.length+(d.committed?", "+T.maj_commit:"")+(deja.size?"\\n"+T.maj_identiques+" : "+deja.size:"")+(d.git_output?"\\n"+d.git_output:""))
 }catch(e){noter(typeof e=="string"?e:T.echec,false)}finally{w?.fin()}}
async function git(action){const q=$("gq"),projet=q.value;if(!projet)return noter(T.git_choisir,false,4000);
 $("n").hidden=true;q.disabled=$("gd").disabled=$("commit").disabled=$("push").disabled=$("fm_git").disabled=true;const w=attente(projet+" — "+action);
 try{const r=await fetch("/git?action="+action+"&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:$("gm").value});
  const texte=await r.text();if(r.status==202)consigner(projet+" — "+action+" : "+T.hors_ligne+"\\n"+texte);else noter(projet+" — "+action+" : "+(r.status==403?T.refus:(r.ok?T.git_ok:T.echec)+"\\n"+texte),r.ok,r.ok?5000:12000)
 }catch(e){noter(projet+" — "+action+" : "+T.echec,false,12000)}w.fin();q.disabled=$("gd").disabled=$("commit").disabled=$("push").disabled=$("fm_git").disabled=false}
if($("zz")){const q=$("q"),voir=()=>{const o=q.selectedOptions[0];$("zz").hidden=!q.value;$("zg").hidden=!o.dataset.sansgit;$("zf").hidden=true;$("zr").hidden=!o.dataset.serveur;$("zj").hidden=!o.dataset.django;
  if($("zn"))$("zn").value=q.value.replace(/[^A-Za-z0-9._-]+/g,"-").replace(/^[-.]+|[-.]+$/g,"")};
 const demander=async(action,corps,bouton)=>{bouton.disabled=q.disabled=true;const w=attente(q.value),nom=q.value+" — "+action+" : ";let ok=false;
  try{const r=await fetch("/git?action="+action+"&projet="+encodeURIComponent(q.value),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
   ok=r.ok;noter(nom+(r.status==403?T.refus:await r.text()||T.echec),ok,ok?5000:12000)
  }catch(e){noter(nom+T.echec,false,12000)}w.fin();bouton.disabled=q.disabled=false;return ok};
 q.addEventListener("change",voir);voir();$("zo").onclick=()=>{$("zf").hidden=!$("zf").hidden};$("zy").onclick=()=>demander("deploy","",$("zy"));$("zr").onclick=()=>demander("restart","",$("zr"));for(const b of $("zj").children)b.onclick=()=>demander(b.dataset.dj,"",b);
 if($("zb"))$("zb").onclick=async()=>{const nom=$("zn").value.trim(),prive=$("zp").checked;if(!nom)return $("zn").focus();
  if(!await demander(T.depot_confirmer+"\\n"+$("zh").value+" / "+nom+(prive?"":" ("+T.depot_public+")")))return;
  if(await demander("creer_depot",JSON.stringify({nom,prive,hote:$("zh").value,description:$("ze").value.trim()}),$("zb"))){delete q.selectedOptions[0].dataset.sansgit;$("zg").hidden=true}}}
if($("gq")){$("gq").onchange=()=>{$("n").hidden=true};$("gd").onclick=()=>git("deploy");$("commit").onclick=()=>git("commit");$("push").onclick=()=>git("push");$("fm_git").onclick=()=>git("fetch_merge")}
async function branches(){const q=$("gq"),b=$("gb"),projet=q.value;b.replaceChildren();if(!projet||!$("c").value)return;
 try{const r=await fetch("/git?action=branches&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(!r.ok||q.value!=projet)return;const d=await r.json();
  b.replaceChildren(...d.branches.map(n=>new Option(n,n,n==d.courante,n==d.courante)))}catch(e){}}
async function brancher(action,nom){const projet=$("gq").value;if(!projet)return noter(T.git_choisir,false,4000);if(!nom)return $("gn").focus();
 $("gq").disabled=$("gb").disabled=$("gc").disabled=true;const w=attente(projet+" — "+nom);
 try{const r=await fetch("/git?action="+action+"&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:nom});
  noter(projet+" — "+nom+" : "+(r.status==403?T.refus:await r.text()||(r.ok?T.git_ok:T.echec)),r.ok,r.ok?5000:12000);if(r.ok)$("gn").value=""
 }catch(e){noter(T.echec,false,12000)}w.fin();$("gq").disabled=$("gb").disabled=$("gc").disabled=false;branches()}
if($("gcf"))$("gcf").onsubmit=async ev=>{ev.preventDefault();const url=$("gcu").value.trim();
 $("gcb").disabled=true;const w=attente(url);let ok=false;
 try{const r=await fetch("/cloner",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify({copie:true,url,nom:$("gcn").value.trim()})});
  ok=r.ok;noter(r.status==403?T.refus:await r.text()||T.echec,ok,12000)
 }catch(e){noter(url+" : "+T.echec,false,12000)}w.fin();$("gcb").disabled=false;if(ok)setTimeout(()=>location.reload(),2000)};
if($("kf"))$("kf").onsubmit=async ev=>{ev.preventDefault();const url=$("ku").value.trim();
 $("kb").disabled=true;const w=attente(url);
 try{const r=await fetch("/cloner",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify({url,nom:$("kn").value.trim(),hote:$("kh").value,prive:$("kp").checked})});
  noter(url+" : "+(r.status==403?T.refus:await r.text()||T.echec),r.ok,12000)
 }catch(e){noter(url+" : "+T.echec,false,12000)}w.fin();$("kb").disabled=false};
if($("mga")){const zone=$("mgr"),boutons=()=>[$("gq"),$("mga"),$("mgm"),$("mgu"),$("mgb")].filter(Boolean);
 const creer=(n,t,p={})=>{const e=Object.assign(document.createElement(n),p);if(t)e.textContent=t;return e};
 const oublier=()=>{zone.replaceChildren();$("mgm").hidden=true};
 for(const id of ["gq","mgu","mgb"])$(id)?.addEventListener("change",oublier);
 const coches=nom=>[...zone.querySelectorAll("input[data-"+nom+"]:checked")].map(x=>x.entree);
 async function maj(action){const projet=$("gq")?.value,url=$("mgu").value.trim();
  if(!projet)return noter(T.git_choisir,false,4000);if(!url){noter(T.majg_url_vide,false,4000);return $("mgu").focus()}
  const demande={url,branche:$("mgb").value.trim(),reintegrer:!!$("mgi")?.checked};
  if(action=="maj_depot"){demande.supprimer=coches("sup").flatMap(x=>x.fichiers);demande.omettre=coches("om").map(x=>x.cle);
   if(!await demander(T.majg_confirmer+"\\n"+projet+(demande.supprimer.length?"\\n"+T.majg_supprimer+" : "+demande.supprimer.length:"")))return}
  boutons().forEach(b=>b.disabled=true);const w=attente(T.majg_cours),titre=projet+" — ";
  try{const r=await fetch("/git?action="+action+"&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(demande)});
   if(r.status==403)throw T.refus;const d=await r.json();
   if(r.status==202)consigner(titre+d.texte);else if(!r.ok)throw d.texte;
   else if(action=="maj_depot"){oublier();noter(titre+T.majg_fait+"\\n"+["nouveaux","modifies","supprimes"].map(k=>T["majg_"+k]+" : "+d[k].length).join(", "),true,8000);branches()}
   else montrer(d)
  }catch(e){oublier();noter(titre+(typeof e=="string"?e:T.echec),false,12000)}
  w.fin();boutons().forEach(b=>b.disabled=false)}
 function montrer(d){const reintegrer=!!$("mgi")?.checked;zone.replaceChildren();
  for(const k of ["nouveaux","modifies","supprimes"]){if(!d[k].length)continue;const bloc=creer("details");
   bloc.append(creer("summary",T["majg_"+k]+" : "+d[k].length),creer("pre",d[k].join("\\n")));zone.append(bloc)}
  const change=d.nouveaux.length+d.modifies.length+d.supprimes.length;
  if(!change)zone.append(creer("p",T.majg_rien));
  if(d.entrees.length){zone.append(creer("p",T.majg_absents));
   for(const x of d.entrees){const ligne=creer("p",x.cle+" ");
    for(const [nom,texte] of [["sup",T.majg_supprimer],["om",T.majg_omettre]]){const l=creer("label"),c=creer("input",0,{type:"checkbox",entree:x});
     c.style.cssText="display:inline;width:auto";c.dataset[nom]="1";l.append(c," "+texte+" ");ligne.append(l);
     c.onchange=()=>{if(c.checked)for(const a of ligne.querySelectorAll("input"))if(a!=c)a.checked=false}}
    zone.append(ligne)}}
  if(d.omis.length||reintegrer){const l=creer("label"),c=creer("input",0,{type:"checkbox",id:"mgi",checked:reintegrer});c.style.cssText="display:inline;width:auto";
   c.onchange=()=>maj("maj_examen");l.append(c," "+T.majg_reintegrer);
   if(d.omis.length)zone.append(creer("p",T.majg_omis+" : "+d.omis.join(", ")));zone.append(l)}
  $("mgm").hidden=!(change||d.entrees.length)}
 $("mga").onclick=()=>maj("maj_examen");$("mgm").onclick=()=>maj("maj_depot")}
if($("gb")){$("gq").addEventListener("change",branches);$("gb").onchange=()=>brancher("basculer",$("gb").value);$("gc").onclick=()=>brancher("nouvelle_branche",$("gn").value.trim())}
if($("rb")){const proposer=()=>{$("rn").value=$("gq").value.replace(/[^A-Za-z0-9._-]+/g,"-").replace(/^[-.]+|[-.]+$/g,"")};
 $("gq").addEventListener("change",proposer);proposer();
 $("rb").onclick=async()=>{const projet=$("gq").value,nom=$("rn").value.trim(),prive=$("rp").checked;
  if(!projet)return noter(T.git_choisir,false,4000);if(!nom)return $("rn").focus();
  if(!await demander(T.depot_confirmer+"\\n"+$("rh").value+" / "+nom+(prive?"":" ("+T.depot_public+")")))return;
  $("rb").disabled=true;const w=attente(nom);
  try{const r=await fetch("/git?action=creer_depot&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},
    body:JSON.stringify({nom,prive,hote:$("rh").value,description:$("re").value.trim()})});
   noter(nom+" : "+(r.status==403?T.refus:await r.text()||T.echec),r.ok,12000)
  }catch(e){noter(nom+" : "+T.echec,false,12000)}w.fin();$("rb").disabled=false}}
function installer(file){return new Promise(fin=>{
 const p=$("ip"),w=attente(T.installer_cours),dire=(t,ok)=>{w.fin();p.hidden=true;noter(t,ok);fin(ok)};
 const r=new XMLHttpRequest();r.open("POST","/installer?nom="+encodeURIComponent($("in").value.trim()||file.name.replace(/\\.zip$/i,""))+"&impose="+($("in").value.trim()?1:0));
 r.setRequestHeader("X-Code",$("c").value.trim());p.hidden=false;p.value=0;
 r.upload.onprogress=e=>{if(e.lengthComputable){p.value=e.loaded/e.total;w.avance(p.value)}};
 r.onload=()=>{if(r.status!=200)return dire(r.status==403?T.refus:r.responseText||T.echec,false);
  const d=JSON.parse(r.responseText);memoire($("c").value.trim());dire((d.expose?T.installer_ok:T.installer_non_expose)+" : "+d.nom,true);attente(T.attente);setTimeout(()=>location.reload(),4000)};
 r.onerror=()=>dire(T.echec,false);r.send(file)})}
if($("i")){const voir=()=>{const oui=$("i").checked;$("id").hidden=!oui;if(oui&&$("m")&&$("m").checked){$("m").checked=false;$("m").onchange()}$("x").multiple=!oui&&!($("m")&&$("m").checked)};
 $("i").onchange=voir;if($("m"))$("m").addEventListener("change",()=>{if($("m").checked){$("i").checked=false;$("id").hidden=true}})}
if($("nt")){const champs=()=>{const c=$("nt").selectedOptions[0].dataset.champs;for(const [bloc,n] of [["nu","uuid"],["nd","desc"]])$(bloc).hidden=!c.includes(n);$("ni").required=c.includes("uuid");$("nl").hidden=$("nt").value!="django"};$("nt").onchange=champs;champs()}
if($("nf"))$("nf").onsubmit=async e=>{e.preventDefault();const w=attente(T.creer_cours);$("nb").disabled=true;
 try{const r=await fetch("/creer?"+new URLSearchParams({type:$("nt").value,nom:$("nn").value.trim(),uuid:$("ni").value.trim(),desc:$("ne").value.trim(),dans:$("nt").value=="django"?$("nq").value:""}),{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(!r.ok)noter(r.status==403?T.refus:await r.text()||T.echec,false);
  else{const d=await r.json();memoire($("c").value.trim());noter((d.expose?T.creer_ok:T.creer_non_expose)+" : "+d.nom);setTimeout(()=>location.reload(),4000)}
 }catch(x){noter(T.echec,false)}w.fin();$("nb").disabled=false};
$("x").addEventListener("change",()=>{$("xn").textContent=[...$("x").files].map(f=>f.name).join("\\n")});
$("f").onsubmit=async e=>{e.preventDefault();$("b").disabled=true;
 if($("i")&&$("i").checked){await installer($("x").files[0]);$("b").disabled=false;return}
 if($("m")&&$("m").checked){await appliquer();$("b").disabled=false;return}
 for(const f of [...$("x").files])if(!await un(f))break;$("b").disabled=false};
function dire(texte){const p=document.createElement("p");p.textContent=texte;$("t").replaceChildren(p)}
function qui(u){if(!u)return;      // avatar et nom ne disparaissent jamais une fois affichés
 $("qui").hidden=$("av").hidden=!u;const p=$("ph");p.hidden=true;p.onload=()=>p.hidden=false;p.onerror=()=>p.hidden=true;
 if(u.photo)p.src=u.photo;else p.removeAttribute("src");$("qn").textContent=u.nom||u.compte;$("qd").textContent=u.profession||""}
function poids(n){const u=["o","Ko","Mo","Go"];let i=0;while(n>=1024&&i<3){n/=1024;i++}return (i?n.toFixed(1):n)+" "+u[i]}
function carte(f){const el=(t,c,x)=>{const e=document.createElement(t);e.className=c;if(x)e.textContent=x;return e};
 const a=el("a","dl"),v=el("span","vg"),n=el("span","dn"),ext=f.nom.includes(".")?f.nom.split(".").pop().slice(0,4).toUpperCase():"—";
 a.href=f.url;a.download=f.nom;v.textContent=ext;if(f.type)a.classList.add("t-"+f.type);const g=GENRES.find(x=>x[1].test(f.nom));if(g)v.style.background=g[0];
 if(/\\.(png|jpe?g|gif|webp|bmp)$/i.test(f.nom)&&f.taille<8388608){const i=el("img","");i.alt="";i.loading="lazy";i.onerror=()=>i.remove();i.src=f.url;v.append(i)}
 n.append(el("b","",f.nom),el("small","",[poids(f.taille),f.type,f.detail].filter(Boolean).join(" · ")));a.append(v,n,el("span","fl","↓"));return a}
function secondCode(){
 const el=(t,c,x)=>{const e=document.createElement(t);e.className=c;if(x)e.textContent=x;return e};
 const champ=el("input",""),bouton=el("button","",T.otp_valider);champ.inputMode="numeric";champ.maxLength=6;champ.autocomplete="one-time-code";champ.dataset.otp=1;
 bouton.type="button";$("t").replaceChildren(el("p","",T.otp_titre),champ,bouton);$("t").closest("details").open=true;
 const i=cartes.findIndex(c=>c.contains($("t")));if(i>=0)onglet(i);champ.focus();
 bouton.onclick=async()=>{bouton.disabled=true;
  const r=await fetch("/otp",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:champ.value}).catch(()=>null);
  if(r&&r.ok){memoire($("c").value.trim());location.reload()}else{bouton.disabled=false;noter(T.otp_faux,false)}}}
async function liste(){
 const w=attente(T.attente);
 try{const r=await fetch("/liste",{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(r.status==428){qui();return secondCode()}
  if(r.status==503){const m=await r.text();noter(m,false);return dire(m)}
  if(!r.ok){qui();const m=r.status==403?T.refus:r.status==423?T.occupe:T.echec;noter(m,false);return dire(m)}
  memoire($("c").value.trim());if($("gb"))branches();
  const d=await r.json();$("t").replaceChildren();qui(d.utilisateur);veiller(true);
  for(const z of ["projets","bac"]){if(!d[z].length)continue;
   const h=document.createElement("h3");h.textContent=T[z];$("t").append(h,...d[z].map(carte))}
  if(!$("t").children.length)dire(T.vide)
 }catch(e){noter(T.echec,false);dire(T.echec)}finally{w.fin()}}
let veille=false;
function signaler(texte){const i=cartes.indexOf($("s"));$("sl").hidden=!texte;$("sd").textContent=texte;if(!texte)$("sd").hidden=true;
 $("o").children[i].classList.toggle("alerte",!!texte);$("om").classList.toggle("alerte",!!texte)}
async function veiller(oui){if(oui!==undefined)veille=oui;if(!veille||!$("s")||document.hidden)return;
 try{const r=await fetch("/serena?action=etat",{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(!r.ok){veille=false;return}signaler((await r.json()).maj)}catch(e){}}
setInterval(veiller,60000);document.addEventListener("visibilitychange",()=>veiller());
if($("sl"))$("sl").onclick=()=>{$("sd").hidden=false;const a=$("sad");
 if(a&&!a.value){noter(T.serena_admin_seul,true,8000);a.focus()}else serena("maj")};
async function serena(action){if(action=="maj"&&!await demander(T.serena_maj+" ?"))return;const b=[$("sv"),$("sm"),$("sl")];b.forEach(x=>x.disabled=true);const w=attente(T.git_cours);
 try{const r=await fetch("/serena?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":$("sad")?encodeURIComponent($("sad").value.trim()):""}});
  if(r.status==403)throw T.refus;const d=await r.json();if(r.status==202)consigner(d.texte);else noter(d.texte,r.ok,12000);
  if(r.ok)memoire($("c").value.trim());
  if(d.redemarre){noter(T.serena_redemarre,true);attente(T.serena_redemarre);w.fin();await new Promise(ok=>setTimeout(ok,6000));
   for(;;){try{if((await fetch("/",{cache:"no-store"})).ok)break}catch(e){}await new Promise(ok=>setTimeout(ok,3000))}location.reload();return}
 }catch(e){noter(typeof e=="string"?e:T.echec,false)}w.fin();b.forEach(x=>x.disabled=false);veiller()}
if($("sg"))$("sg").onclick=async()=>{await serena("basculer");setTimeout(()=>location.reload(),2000)};
if($("s")){$("sv").onclick=()=>serena("verifier");$("sm").onclick=()=>serena("maj")}
$("v").onclick=liste;if($("c").value)liste();
$("c").oninput=()=>{if($("c").value.length==$("c").maxLength)liste();else qui()};
if($("fp")){let dossier="",ouvert=null,vise=null,lien=null;
 const q=$("fq"),dire=(t,ok=true)=>noter(t,ok,ok?4000:12000),joindre=n=>dossier?dossier+"/"+n:n;
 async function appel(route,params,corps){
  const w=attente(T.attente+" "+(params.chemin||q.value));
  try{const r=await fetch(route+"?"+new URLSearchParams({projet:q.value,...params}),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
   if(!r.ok)throw r.status==403?T.refus:await r.text()||T.echec;memoire($("c").value.trim());return await r.json()}finally{w.fin()}}
 $("fo").onclick=()=>lateral(true);$("sx").onclick=$("vo").onclick=()=>lateral(false);menu($("fa"),$("fm"));
 addEventListener("keydown",e=>{if(e.key=="Escape")lateral(false)});
 const essayer=async f=>{try{await f()}catch(e){dire(typeof e=="string"?e:T.echec,false)}};
 const bouton=(texte,action)=>{const b=document.createElement("button");b.type="button";b.textContent=texte;b.onclick=action;return b};
 const fermer=()=>{ouvert=null;$("fz").hidden=true};
 const ouverts=new Set();
 const niveau=async(d,boite,prof)=>{const c=await appel("/fichiers",{chemin:d}),m=new Set(c.modifies||[]),comp=new Set(c.competences||[]),pre=d?d+"/":"";boite.replaceChildren();
  const ligne=(texte,marque,action,choix)=>{const b=bouton(texte+(marque?"  "+marque:""),action);b.className="ln"+(marque?" mod":"");b.style.paddingLeft=(.4+prof)+"em";
   const r=document.createElement("div"),m=document.createElement("div"),p=bouton("⋮",()=>{m.hidden=!m.hidden;p.setAttribute("aria-expanded",!m.hidden)});
   r.className="rg";p.className="pp";p.setAttribute("aria-label",T.actions+" : "+texte);p.setAttribute("aria-expanded",false);m.className="sm";m.hidden=true;
   for(const [t,f] of choix)m.append(bouton(t,f));r.append(b,p);boite.append(r,m);return b};
  const lancer=(nom,f)=>{const b=bouton("▶",f);b.className="go";b.title=T.canal_executer;b.setAttribute("aria-label",T.canal_executer+" : "+nom);return b};
  for(const n of c.dossiers){const chemin=pre+n,sous=document.createElement("div");
   const b=ligne("▸ "+n,[...m].some(x=>x.startsWith(n+"/"))?"●":"",()=>essayer(async()=>{
    if(ouverts.delete(chemin)){sous.replaceChildren()}else{ouverts.add(chemin);dossier=chemin;await niveau(chemin,sous,prof+1)}
    $("fd").textContent="/"+dossier;b.textContent=b.textContent.replace(/^./,ouverts.has(chemin)?"▾":"▸");garder()}),
    [...(window.rangerCompetence?[[T.bac_ranger,()=>window.rangerCompetence(q.value,chemin)]]:[]),[T.fp_renommer,()=>renommer(chemin)],[T.fp_supprimer,()=>supprimer(chemin,true)]]);
   boite.append(sous);if(ouverts.has(chemin)){b.textContent=b.textContent.replace("▸","▾");await niveau(chemin,sous,prof+1)}}
  for(const [n,taille,url] of c.fichiers){const b=ligne(""+n,m.has(n)?"M":"",()=>{fermer();vise=pre+n;lien=[url,n];editer(pre+n)},
   [...($("exe")&&n.endsWith(".py")?[[T.canal_executer,()=>executer(pre+n)]]:[]),...($("ia")?[[T.fp_ia,()=>modifierIA(pre+n)]]:[]),...(window.rangerCompetence?[[T.bac_ranger,()=>window.rangerCompetence(q.value,pre+n)]]:[]),[T.fp_renommer,()=>renommer(pre+n)],[T.fp_remplacer,()=>{fermer();vise=pre+n;$("fr").value="";$("fr").click()}],
    [T.fp_telecharger,()=>{const a=document.createElement("a");a.href=url;a.download=n;a.click()}],[T.fp_supprimer,()=>supprimer(pre+n)]]);b.dataset.chemin=pre+n;
   if($("exe")&&comp.has(n))b.before(lancer(n,()=>executer(pre+n)))}
  if(!boite.children.length)boite.textContent=T.fp_vide};
 const montrer=(d="")=>essayer(async()=>{if(!q.value){$("fn").hidden=true;return}dossier=d;await niveau("",$("fl"),0);$("fn").hidden=false;$("fd").textContent="/"+d;garder()});
 window.majArbre=()=>montrer(dossier);
 const editer=chemin=>essayer(async()=>{const c=await appel("/lire",{chemin});$("fe").scrollTo(0,0);
  ouvert={chemin,texte:c.texte};$("fex").hidden=!($("exe")&&chemin.endsWith(".py"));$("fia").hidden=!$("ia");if($("fbc")){$("fbc").hidden=false;$("fbc").dataset.c=chemin}numeroter($("fe"),c.html,$("ft"),chemin);$("fz").hidden=false;lateral(false);$("fz").scrollIntoView();garder()});
  $("fx").onclick=fermer;
 $("fdl").onclick=()=>{const a=document.createElement("a");a.href=lien[0];a.download=lien[1];a.click()};
 $("frp").onclick=()=>{$("fr").value="";$("fr").click()};
 $("fcp").onclick=async()=>{const sel=getSelection(),choix=$("fe").contains(sel.anchorNode)?sel.toString():"";
  try{await navigator.clipboard.writeText(choix||ouvert.texte)}catch(e){if(!choix)sel.selectAllChildren($("fe"));if(!document.execCommand("copy"))return dire(T.echec,false)}dire(T.fp_copie)};
 $("fr").onchange=async()=>{const f=$("fr").files[0];if(f&&await demander(T.fp_confirmer+"\\n"+vise+"  <  "+f.name))essayer(async()=>{
  await appel("/ecrire",{chemin:vise,mode:"remplacer"},f);dire(T.fp_remplace+" : "+vise);ouvert=null;$("fz").hidden=true;await montrer(dossier)})};
 const parent=c=>c.split("/").slice(0,-1).join("/"),dedans=(x,c)=>x==c||x.startsWith(c+"/");
 const apres=async(chemin,neuf)=>{        // chemin renommé (neuf) ou supprimé (null) : dossiers ouverts et fichier affiché suivent
  for(const o of [...ouverts])if(dedans(o,chemin)){ouverts.delete(o);if(neuf!==null)ouverts.add(neuf+o.slice(chemin.length))}
  if(ouvert&&dedans(ouvert.chemin,chemin))fermer();
  await montrer(dedans(dossier,chemin)?(neuf===null?parent(chemin):neuf+dossier.slice(chemin.length)):dossier)};
 const renommer=async chemin=>{const ancien=chemin.split("/").pop(),nom=(await demander(T.fp_nouveau_nom,ancien)||"").trim();
  if(nom&&nom!=ancien)essayer(async()=>{const c=await appel("/ecrire",{chemin,mode:"renommer",nom});dire(T.fp_renomme+" : "+ancien+" → "+c.nom);
   await apres(chemin,(parent(chemin)?parent(chemin)+"/":"")+c.nom)})};
 const supprimer=async(chemin,estDossier)=>{if(await demander((estDossier?T.fp_confirmer_suppr_dossier:T.fp_confirmer_suppr)+"\\n"+chemin))
  essayer(async()=>{await appel("/ecrire",{chemin,mode:"supprimer"});dire(T.fp_supprime+" : "+chemin);await apres(chemin,null)})};
 const executer=chemin=>essayer(()=>parametres(appel,{projet:q.value,chemin},chemin.split("/").pop(),
  async r=>{window.attendrePage?.(r.id);sortie(r.id,T.canal_cours+" : "+q.value+" / "+chemin);montrerLog(r.id);await window.suivreCanal()}).catch(x=>{noter(String(x),false);viser(lignes.get(journal.at(-1)))}));
 $("fex").onclick=()=>executer(ouvert.chemin);
 // modifier un fichier par l'IA, dans un pop-up : proposition relue et corrigeable, enregistrée seulement sur confirmation
 const modifierIA=chemin=>{const projet=q.value,d=boite(T.fp_ia+" : "+chemin),champ=(n,p)=>Object.assign(document.createElement(n),p),
   large="width:100%;box-sizing:border-box;font:inherit",consigne=champ("textarea",{rows:4}),resultat=champ("textarea",{rows:16,spellcheck:false,hidden:true}),etat=champ("p",{role:"status"});
  d.style.width="min(46em,94vw)";consigne.style.cssText=large;resultat.style.cssText=large+";font-family:monospace;white-space:pre";etat.style.whiteSpace="pre-wrap";let empreinte="";
  const envoyer=async(url,corps)=>{etat.textContent=T.ia_cours;
   try{const r=await fetch(url,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps}),t=await r.text();
    if(!r.ok||r.status==202){etat.textContent=r.status==403?T.refus:t||T.echec;return null}etat.textContent="";return JSON.parse(t)}catch(e){etat.textContent=T.echec;return null}};
  const generer=bouton(T.ia_generer,async()=>{generer.disabled=true;resultat.hidden=garde.hidden=true;
   const j=await envoyer("/ia",JSON.stringify({projet,chemin,nouveau:false,instruction:consigne.value}));generer.disabled=false;
   if(j){empreinte=j.empreinte;resultat.value=j.texte;resultat.hidden=garde.hidden=false}});
  const garde=bouton(T.ia_enregistrer,async()=>{if(!await demander(T.ia_enregistrer+" : "+chemin+" ?"))return;garde.disabled=true;
   const j=await envoyer("/ecrire?"+new URLSearchParams({projet,chemin,mode:"editer",empreinte}),resultat.value);garde.disabled=false;
   if(!j)return;d.close();dire(T.ia_ecrit+" : "+chemin);if(q.value==projet){if(ouvert&&ouvert.chemin==chemin)await editer(chemin);await montrer(dossier)}});
  garde.hidden=true;generer.className="dep-ia";
  d.append(champ("label",{textContent:T.fp_ia_consigne}),consigne,generer,etat,resultat,garde,bouton(T.fermer,()=>d.close()));d.showModal();consigne.focus()};
 $("fia").onclick=()=>modifierIA(ouvert.chemin);
 $("frn").onclick=()=>renommer(vise);$("fsu").onclick=()=>supprimer(vise);
 $("fb").onclick=()=>{$("fi").value="";$("fi").click()};
 $("fi").onchange=()=>essayer(async()=>{const noms=[];
  try{for(const f of [...$("fi").files]){const ext=await extension(f.name);if(ext===null)continue;const c=await appel("/ecrire",{chemin:joindre(f.name),mode:"importer",ext},f);noms.push(c.nom)}}
  finally{await montrer(dossier)}dire(T.fp_importe+" : "+noms.join(", "))});
 const publiable=()=>{$("fu").hidden=!q.selectedOptions[0]?.dataset.git;const t=q.selectedOptions[0]?.dataset.t||"";$("sb").dataset.t=t;$("fp").dataset.t=t};publiable();
 $("fu").onclick=async()=>{const projet=q.value,titre=projet+" — "+$("fu").textContent+" : ",w=attente(titre);$("fu").disabled=q.disabled=true;
  try{const r=await fetch("/git?action=commit&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:T.fp_maj_message});
   const t=await r.text();if(r.status==202)consigner(titre+T.hors_ligne+"\\n"+t);else noter(titre+(r.status==403?T.refus:(r.ok?T.git_ok:T.echec)+"\\n"+t),r.ok,r.ok?5000:12000);if(r.ok)await montrer(dossier)
  }catch(e){noter(titre+T.echec,false,12000)}w.fin();$("fu").disabled=q.disabled=false};
 q.onchange=()=>{fermer();ouverts.clear();publiable();montrer();choisi()};
 // ouvrir ou supprimer le projet du sélecteur
 let connus=[];const courant=()=>connus.find(p=>p.cle==q.value);
 function choisi(){if(!$("pj"))return;const p=courant();$("pj").hidden=!p;if(p){$("pje").hidden=!p.actif;$("pjg").hidden=p.actif}}
 if($("pj")){const t=$("pj").dataset;
  const agir=async(action,donnees)=>{try{const r=await fetch("/gestion?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent($("pja")?$("pja").value.trim():"")},body:JSON.stringify(donnees||{})});
    if(!r.ok)throw await r.text()||T.echec;return await r.json()}catch(e){noter(String(e),false)}};
  $("pjo").onclick=async()=>{const p=courant();if(p&&await agir("ouvrir",{chemin:p.chemin}))location.reload()};
  $("pjs").onclick=async()=>{const p=courant();if(!p)return;const nom=await demander(t.confirmer+" "+p.nom,"");if(nom!==null&&await agir("supprimer",{chemin:p.chemin,nom}))location.reload()};
  agir("etat").then(d=>{if(d){connus=d.projets;choisi()}})}
 fpEtat={lire:()=>({projet:q.value,dossier,ouverts:[...ouverts],fichier:ouvert&&ouvert.chemin,lien}),
  restaurer:async e=>{if(e&&[...q.options].some(o=>o.value==e.projet)){q.value=e.projet;publiable();dossier=e.dossier||"";ouverts.clear();(e.ouverts||[]).forEach(o=>ouverts.add(o))}
   choisi();await montrer(dossier);if(e&&e.fichier&&q.value==e.projet){vise=e.fichier;lien=e.lien;await editer(e.fichier)}}};
 $("c").addEventListener("change",()=>{if(!ouvert)montrer(dossier)})}
if($("lg"))$("lg").onchange=async()=>{const s=$("lg");s.disabled=true;
 try{const r=await fetch("/langue?code="+encodeURIComponent(s.value),{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(r.ok){location.reload();return}noter(r.status==403?T.refus:await r.text()||T.echec,false)}catch(e){noter(T.echec,false)}s.disabled=false};
if($("pr")){const champs=["prenom","nom","profession","raison","biographie"],options=["publier","ia"];
 const envoyer=async(action,corps)=>{if($("c").value.trim().length!=$("c").maxLength)return null;
  try{const r=await fetch("/profil?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
   if(!r.ok){noter(r.status==403?T.refus:await r.text()||T.echec,false);return null}return await r.json()}catch(e){noter(T.echec,false);return null}};
 const montrerProfil=(p,textes=true)=>{if(!p)return false;if(textes){for(const c of champs)$("pr_"+c).value=p[c];for(const o of options)$("pr_"+o).checked=p[o]}
  const i=$("pri");i.hidden=!p.photo;if(p.photo)i.src=p.photo;$("pre").disabled=false;return true};
 const entete=p=>qui({nom:[p.prenom,p.nom].filter(Boolean).join(" "),compte:$("qn").textContent,profession:p.profession,photo:p.photo});
 // chargé à la première ouverture seulement : une saisie en cours n'est jamais écrasée
 let charge=false;const charger=async()=>{if(!charge&&!$("pr").hidden)charge=montrerProfil(await envoyer("lire"))};
 new MutationObserver(charger).observe($("pr"),{attributes:true,attributeFilter:["hidden"]});$("c").addEventListener("change",charger);$("pr").addEventListener("pointerenter",charger);
 const fini=(p,textes)=>{if(!montrerProfil(p,textes))return;entete(p);noter(T.profil_ok)};
 $("pre").onclick=async()=>fini(await envoyer("enregistrer",JSON.stringify(Object.fromEntries([...champs.map(c=>[c,$("pr_"+c).value]),...options.map(o=>[o,$("pr_"+o).checked])]))));
 $("prr").onclick=async()=>fini(await envoyer("retirer_photo"),false);
 $("prp").onclick=()=>{$("prf").value="";$("prf").click()};
 // photo réduite à 1024 px avant l'envoi : celles d'un téléphone dépassent souvent la limite
 $("prf").onchange=async()=>{const f=$("prf").files[0];if(!f)return;
  try{const m=await createImageBitmap(f),k=Math.min(1,1024/Math.max(m.width,m.height)),t=document.createElement("canvas");t.width=m.width*k;t.height=m.height*k;
   const x=t.getContext("2d");x.fillStyle="#fff";x.fillRect(0,0,t.width,t.height);x.drawImage(m,0,0,t.width,t.height);
   fini(await envoyer("photo",await new Promise(ok=>t.toBlob(ok,"image/jpeg",.9))),false)}catch(e){noter(T.profil_refus,false)}};
 charger()}
if($("exe")){let minuteur=0,dernier="";
 const tournent=new Map();      // spinner tant qu'un script tourne : une attente par exécution en cours
 const spinner=liste=>{const cours=liste.filter(e=>e.etat=="cours");
  for(const e of cours)if(!tournent.has(e.id))tournent.set(e.id,attente(T.canal_cours+" : "+e.projet+" / "+e.script));
  for(const[id,w]of tournent)if(!cours.some(e=>e.id==id)){w.fin();tournent.delete(id)}};
 const titre=e=>T["canal_"+e.etat]+" : "+e.projet+" / "+e.script+" ("+e.debut+(e.code?", code "+e.code:"")+")";
 const versLog=e=>sortie(e.id,titre(e)+(e.journal?"\\n"+e.journal:""),!["echec","arrete"].includes(e.etat),e.fichiers);
 const suivre=async(action="liste",id="")=>{clearTimeout(minuteur);if($("c").value.trim().length!=$("c").maxLength)return;let encours=false;
  try{const r=await fetch("/canal?"+new URLSearchParams({action,id}),{method:"POST",headers:{"X-Code":$("c").value.trim()}});
   if(!r.ok)return spinner([]);const d=await r.json(),brut=JSON.stringify(d);encours=d.executions.some(e=>e.etat=="cours"||e.ressources);spinner(d.executions);
   if(brut!=dernier){dernier=brut;for(const e of d.executions)if(journal.some(x=>x.id==e.id))versLog(e);afficher(d.executions)}
   for(const e of d.executions)questionner(e,suivre)}
  catch(e){encours=true}
  if(encours)minuteur=setTimeout(suivre,2000)};
 const el=(nom,texte)=>{const x=document.createElement(nom);if(texte!==undefined)x.textContent=texte;return x};
 const action=(c,texte,f)=>{const b=el("button",texte);b.type="button";b.onclick=f;c.append(b)};
 const skill=(c,e)=>{const i=new Image();i.src="/icone.png";i.alt="";i.style.cssText="width:2.6em;float:right";c.prepend(i);
  if(e.pause)c.append(el("p",""+T.canal_en_pause));
  for(const s of e.etapes)c.append(el("div",({cours:"…",fait:"✓",pause:"‖",echec:"✕"}[s.etat]||"•")+" "+s.nom+(s.port?" — :"+s.port+(s.ouvert?" ●":" ○"):"")));
  const r=e.ressources;if(r){c.append(el("p","CPU "+r.cpu+" % · "+(r.memoire/1048576).toFixed(0)+" Mo"+(r.ports.length?" · ports "+r.ports.join(", "):"")));
   c.append(el("small",r.processus.map(p=>p[1]+" ("+p[0]+")").join(", ")));if(e.etat!="cours")c.append(el("p",""+T.canal_actif))}
  action(c,T.canal_journal,()=>{versLog(e);montrerLog(e.id)});      // la sortie s'affiche dans le Log, pas dans la carte
  if(r){action(c,e.pause?T.canal_reprendre:T.canal_pause,()=>suivre(e.pause?"reprendre":"pause",e.id));action(c,T.canal_arreter,()=>suivre("terminer",e.id));action(c,T.canal_tuer,()=>suivre("arreter",e.id))}
  action(c,T.canal_nettoyer,()=>{demander(T.canal_confirmer).then(oui=>{if(oui)suivre("supprimer",e.id)})});return c};
 const gardees=new Map(),choisies=new Set();
 const barre=el("div"),tout=el("input"),etiquette=el("label"),effacer=el("button");
 tout.type="checkbox";tout.style.cssText="display:inline;width:auto;margin-right:.6em";etiquette.append(tout,T.canal_tout);
 effacer.type="button";effacer.id="exs";barre.append(etiquette,effacer);barre.hidden=true;$("exel").before(barre);
 const compter=()=>{const n=choisies.size;effacer.disabled=!n;effacer.textContent=T.canal_suppr_selection+(n?" ("+n+")":"");
  tout.checked=!!n&&n==gardees.size;tout.indeterminate=!!n&&n<gardees.size};
 tout.onchange=()=>{for(const[id,g]of gardees){g.coche.checked=tout.checked;tout.checked?choisies.add(id):choisies.delete(id)}compter()};
 // tout coché : on supprime aussi les exécutions plus anciennes que la liste affichée
 effacer.onclick=async()=>{const complet=choisies.size==gardees.size,ids=complet?"*":[...choisies].join(",");
  if(await demander(complet?T.canal_confirmer_tout:T.canal_confirmer_selection.replace("{0}",choisies.size))){choisies.clear();await suivre("supprimer_plusieurs",ids);
   for(const g of gardees.values())g.coche.checked=false;compter()}};
 const afficher=liste=>{const zone=$("exel");
  ouvrirPage(liste);
  for(const[id,g]of gardees)if(!liste.some(e=>e.id==id)){g.noeud.remove();gardees.delete(id);choisies.delete(id)}
  barre.hidden=!liste.length;
  if(!liste.length){compter();return zone.textContent=T.canal_vide}
  if(!gardees.size)zone.textContent="";
  let avant=zone.firstChild;
  for(const e of liste){let g=gardees.get(e.id);if(!g){g={noeud:el("div"),corps:el("div"),media:el("div"),vus:""};g.noeud.className="carte";
    g.coche=el("input");g.coche.type="checkbox";g.coche.style.cssText="display:inline;width:auto";g.coche.setAttribute("aria-label",e.projet+" / "+e.script);
    g.coche.onchange=()=>{g.coche.checked?choisies.add(e.id):choisies.delete(e.id);compter()};g.noeud.append(g.coche,g.corps,g.media);gardees.set(e.id,g)}
   g.corps.replaceChildren(...carte(e).childNodes);const vus=JSON.stringify(e.fichiers);if(vus!=g.vus){g.vus=vus;g.media.replaceChildren(retours(e.fichiers))}
   if(g.noeud==avant)avant=avant.nextSibling;else zone.insertBefore(g.noeud,avant)}
  compter()};
 const attendues=()=>{try{return JSON.parse(sessionStorage.getItem("pages"))||[]}catch(x){return[]}},noterPages=l=>{try{sessionStorage.setItem("pages",JSON.stringify(l.slice(-50)))}catch(x){}};
 window.attendrePage=id=>noterPages([...attendues(),id]);
 const ouvrirPage=liste=>{for(const e of liste){if(e.etat=="cours"||!attendues().includes(e.id))continue;noterPages(attendues().filter(i=>i!=e.id));
   const f=(e.fichiers||[]).find(x=>x[0].endsWith(".page.html"));if(f){garder();return location.assign(f[2]+"&page=1")}
   if(!document.querySelector("dialog.saisie[open]"))montrerLog(e.id)}};
 const carte=e=>{const c=el("div");
  c.append(el("b",titre(e)));
  if(e.demande)action(c,T.canal_repondre,()=>questionner(e,suivre,true));
  if(e.skill)return skill(c,e);
  const v=el("button",T.canal_journal);v.type="button";v.onclick=()=>{versLog(e);onglet(cartes.findIndex(x=>x.id=="lg"))};c.append(v);
  const b=el("button",e.etat=="cours"?T.canal_arreter:T.canal_supprimer);b.type="button";
  b.onclick=()=>{if(e.etat=="cours")suivre("arreter",e.id);else demander(T.canal_confirmer).then(oui=>{if(oui)suivre("supprimer",e.id)})};c.append(b);return c};
 window.suivreCanal=()=>{dernier="";return suivre()};
 new MutationObserver(()=>{if(!$("exe").hidden)suivre()}).observe($("exe"),{attributes:true,attributeFilter:["hidden"]});
 $("c").addEventListener("change",()=>suivre());suivre()}
if($("inv")){
 let tour=0;
 const demander=async q=>{const r=await fetch("/inventaire?"+new URLSearchParams(q),{method:"POST",headers:{"X-Code":$("c").value.trim()}});if(!r.ok)throw await r.text()||T.echec;return r.json()};
 const ligne=(balise,texte)=>{const e=document.createElement(balise);e.textContent=texte;return e};
 const copierListe=(cle,l)=>bouton(T.inv_copier+" : "+T["inv_"+cle],async()=>{const r=await fetch(l.url).catch(()=>null);
  const ok=r&&r.ok&&await copier(T["inv_"+cle]+" ("+l.total+", "+l.date+") :\\n"+await r.text());noter(ok?T.fp_copie:T.echec,!!ok)});
 const listes=d=>{$("invf").replaceChildren(...Object.entries(d.listes).flatMap(([cle,l])=>[carte({nom:l.nom,url:l.url,taille:l.taille,detail:T["inv_"+cle]+" : "+l.total+" · "+l.date}),copierListe(cle,l)]),
   ...Object.entries(d.erreurs||{}).map(([cle,m])=>ligne("p",""+T["inv_"+cle]+" : "+m)))};
 let categorie="commandes";
 const GENRE_INV={commandes:["CMD","#2a7de1"],modules:["PY","#1e8e5a"],paquets:["RPM","#c0392b"]};
 // une ligne de résultat : « nom<tab>détails » ; le nom exact est coché
 const resultat=(cle,texte,voulu)=>{const [nom,...reste]=texte.split("\\t"),e=ligne("div",""),v=ligne("span",GENRE_INV[cle][0]),n=ligne("span",""),min=nom.toLowerCase();e.className="dl res";v.className="vg";v.style.background=GENRE_INV[cle][1];n.className="dn";
  const detail=cle=="modules"?({natif:T.inv_natif,"installé":T.inv_installe}[reste[0]]||""):reste.join(" · ");n.append(ligne("b",nom));if(detail)n.append(ligne("small",detail));e.append(v,n);
  if(min==voulu||cle=="paquets"&&min.slice(0,min.lastIndexOf("."))==voulu){const ok=ligne("span","✓");ok.className="fl";ok.style.background="#1e8e5a";e.append(ok)}return e};
 const chercher=async()=>{const q=$("invq").value.trim(),cle=categorie,n=++tour;if(!q)return $("invr").replaceChildren();
  try{const d=await demander({action:"chercher",q,liste:cle});if(n!=tour)return;const r=d.resultats[cle],voulu=cle=="modules"?q.toLowerCase().split(".")[0]:q.toLowerCase();
   const h=ligne("p",r?(r.present?""+T.inv_present:""+T.inv_absent):T.inv_non_genere);h.className="bilan";$("invr").replaceChildren(h,...(r?r.resultats.map(x=>resultat(cle,x,voulu)):[]))}
  catch(e){noter(String(e),false)}};
 for(const b of $("invc").children)b.onclick=()=>{categorie=b.dataset.c;for(const x of $("invc").children)x.setAttribute("aria-pressed",x==b);chercher()};
 let delai;$("invq").oninput=()=>{clearTimeout(delai);delai=setTimeout(chercher,300)};
 $("invg").onclick=async()=>{$("invg").disabled=true;try{listes(await demander({action:"generer",projet:$("fq")?.value||""}));chercher()}catch(e){noter(String(e),false)}$("invg").disabled=false};
 const charger=async()=>{if($("c").value.trim().length==$("c").maxLength)try{listes(await demander({action:"liste"}))}catch(e){noter(String(e),false)}};
 new MutationObserver(()=>{if(!$("inv").hidden)charger()}).observe($("inv"),{attributes:true,attributeFilter:["hidden"]})}
if($("bc")){
 // pop-up des compétences : le choix du projet y reflète celui de l'arborescence
 const pop=$("bd"),choixProjet=pop.querySelector(":scope>select");
 $("bo").onclick=()=>{choixProjet.replaceChildren(...[...$("fq").options].map(o=>o.cloneNode(true)));choixProjet.value=$("fq").value;pop.show();charger()};
 $("bx").onclick=()=>pop.close();
 choixProjet.onchange=()=>{$("fq").value=choixProjet.value;$("fq").dispatchEvent(new Event("change",{bubbles:true}))};
 const appel=async(route,q,corps)=>{const r=await fetch(route+"?"+new URLSearchParams(q),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
  if(!r.ok)throw await r.text()||T.echec;return r.json()};
 const essayer=async f=>{try{await f()}catch(e){noter(String(e),false)}};
 const bouton=(texte,action)=>{const b=document.createElement("button");b.type="button";b.textContent=texte;b.onclick=action;return b};
 const ouvertsBac=new Set(),base=n=>n.split("/").pop(),parentBac=n=>n.split("/").slice(0,-1).join("/");
 const agir=q=>essayer(async()=>maj(await appel("/competences",q)));
 const nouveauDossier=async dans=>{const n=(await demander(T.bac_dossier,"")||"").trim();if(!n)return;if(dans)ouvertsBac.add(dans);agir({action:"creer_dossier",nom:(dans?dans+"/":"")+n})};
 // destination choisie dans la liste exacte des dossiers, nom modifiable
 const deplacement=(boite,nom,dossiers)=>{boite.querySelector(":scope>.dep")?.remove();const f=document.createElement("div"),s=document.createElement("select"),i=document.createElement("input");f.className="dep";
  for(const x of [...(nom.endsWith(".py")?[]:[""]),...dossiers].filter(x=>x!=nom&&!x.startsWith(nom+"/"))){const o=new Option(x||T.bac_racine,x);s.add(o)}
  s.value=parentBac(nom);i.value=base(nom);s.setAttribute("aria-label",T.bac_dans);i.setAttribute("aria-label",T.bac_nom);
  f.append(s,i,bouton(T.bac_valider,()=>{const vers=(s.value?s.value+"/":"")+i.value.trim();if(vers==nom)return f.remove();if(s.value)ouvertsBac.add(s.value);agir({action:"deplacer",nom,vers})}),bouton(T.bac_annuler,()=>f.remove()));boite.append(f)};
 const retirer=nom=>bouton(T.fp_supprimer,async()=>{if(await demander(T.bac_confirmer+"\\n"+nom))agir({action:"supprimer",nom})});
 const court=n=>base(n).replace(/\\.py$/,"");
 const lancer=nom=>{const projet=$("fq").value;if(!projet)return noter(T.bac_sans_projet,false);
  essayer(()=>parametres(appel,{projet,competence:nom},court(nom),async r=>{$("bd").close();window.attendrePage?.(r.id);sortie(r.id,T.canal_cours+" : "+projet+" / "+nom);montrerLog(r.id);await window.suivreCanal()}).catch(x=>{noter(String(x),false);viser(lignes.get(journal.at(-1)))}))};
 const montrerTexte=(titre,texte)=>{const p=document.createElement("dialog"),h=document.createElement("h3"),t=document.createElement("p");p.className="pop";h.textContent=titre;t.textContent=texte;p.append(h,t,bouton(T.fermer,()=>p.close()));p.onclose=()=>p.remove();document.body.append(p);integrer(p)};
 const logoDe=(nom,d)=>{const i=new Image();i.src=d.fiches[nom]?.logo||"/icone.png";i.alt="";return i};
 // image réduite dans le navigateur : une photo du téléphone convient telle quelle
 const reduire=async f=>{const b=await createImageBitmap(f),c=document.createElement("canvas"),k=Math.min(1,200/Math.max(b.width,b.height));c.width=c.height=Math.round(Math.max(b.width,b.height)*k);
  c.getContext("2d").drawImage(b,(c.width-b.width*k)/2,(c.height-b.height*k)/2,b.width*k,b.height*k);return new Promise(ok=>c.toBlob(ok,"image/png"))};
 const importer=(nom,action,accept,preparer)=>{const i=document.createElement("input");i.type="file";i.accept=accept;i.onchange=()=>essayer(async()=>maj(await appel("/competences",{action,nom},await preparer(i.files[0]))));i.click()};
 const fiche=(nom,d)=>{const c=document.createElement("div"),t=document.createElement("b"),f=d.fiches[nom]||{},vide=action=>essayer(async()=>maj(await appel("/competences",{action,nom},"")));c.className="carte";t.textContent=court(nom);
  c.append(logoDe(nom,d),t,bouton(T.bac_logo,()=>importer(nom,"logo","image/*",reduire)),bouton(T.bac_texte,()=>importer(nom,"info",".txt,text/plain",x=>x.text())));
  if(f.logo)c.append(bouton(T.bac_sans_logo,()=>vide("logo")));if(f.info)c.append(bouton(T.bac_sans_texte,()=>vide("info")));
  if(nom[0]=="@"){const [projet,...reste]=nom.slice(1).split("/");c.append(bouton(T.bac_copier,()=>prendre(projet,reste.join("/"))))}
  c.append(versProjet(nom));
  if(nom[0]!="@")c.append(bouton(T.bac_deplacer,()=>deplacement(c,nom,d.dossiers)),retirer(nom));return c};
 const application=(nom,d)=>{const c=document.createElement("div"),go=bouton("",()=>lancer(nom)),t=document.createElement("span"),o=document.createElement("div"),n=court(nom),info=d.fiches[nom]?.info;
  c.className="app";go.className="logo";go.title=T.canal_executer;go.setAttribute("aria-label",T.canal_executer+" : "+n);go.append(logoDe(nom,d));t.className="nom";t.textContent=n.slice(0,150);
  const plus=bouton("⋯",()=>montrerTexte(T.bac_nom_complet,n));plus.className="plus";plus.title=T.bac_nom_complet;plus.hidden=true;o.append(plus);
  if(info){const b=bouton(".TXT",()=>montrerTexte(n,info));b.title=T.bac_info;o.append(b)}
  const envoi=bouton(T.bac_envoyer,()=>envoyerProjet(nom));envoi.className="envoi";envoi.title=T.bac_envoyer;envoi.setAttribute("aria-label",T.bac_envoyer+" : "+n);o.append(envoi);
  c.append(go,t,o);return c};
 // grille selon le nom le plus long : 5×5, 3×3, 2×2, sinon liste
 let page=0,config=false,vue="";
 const grille=d=>{const g=document.createElement("div"),nav=document.createElement("div"),long=Math.max(0,...d.competences.map(x=>court(x).length)),cols=long<=12?5:long<=30?3:long<=60?2:1,par=cols>1?cols*cols:8,pages=Math.max(1,Math.ceil(d.competences.length/par));
  if(vue!=d.boite){vue=d.boite;page=0}page=Math.min(page,pages-1);g.className="apps";g.style.setProperty("--c",cols);g.append(...d.competences.slice(page*par,(page+1)*par).map(x=>application(x,d)));
  if(pages>1){const a=bouton("‹",()=>{page--;montrer(d)}),b=bouton("›",()=>{page++;montrer(d)});a.disabled=!page;b.disabled=page==pages-1;a.title=T.bac_prec;b.title=T.bac_suiv;nav.append(a," "+(page+1)+" / "+pages+" ",b)}
  // « ⋯ » seulement si le nom ne tient pas
  requestAnimationFrame(()=>{for(const c of g.children){const t=c.querySelector(".nom");c.querySelector(".plus").hidden=!(t.scrollHeight>t.clientHeight+1||court(d.competences[page*par+[...g.children].indexOf(c)]).length>150)}});
  return [g,nav]};
 const branche=(dans,d)=>[...d.dossiers.filter(x=>parentBac(x)==dans).map(x=>{const p=document.createElement("details"),s=document.createElement("summary");p.className="carte";s.textContent=""+base(x);p.open=ouvertsBac.has(x);
   p.ontoggle=()=>p.open?ouvertsBac.add(x):ouvertsBac.delete(x);
   p.append(s,bouton(T.bac_ici,()=>{ouvertsBac.add(x);choisirFichiers(x)}),bouton(T.bac_dossier,()=>nouveauDossier(x)),versProjet(x),bouton(T.bac_deplacer,()=>deplacement(p,x,d.dossiers)),retirer(x),...branche(x,d));return p}),
  ...d.competences.filter(x=>parentBac(x)==dans).map(x=>fiche(x,d))];
 // accueil : une carte par dossier racine (2 colonnes jusqu'à 4 cartes, 3 au-delà), la page défile
 const cartesBoites=d=>{const g=document.createElement("div");g.className="apps";g.style.setProperty("--c",d.boites.length>4?3:2);
  for(const x of d.boites){const c=bouton("",()=>agir({action:"boite",nom:x})),i=document.createElement("span"),t=document.createElement("span"),k=document.createElement("small");
   c.className="app tuile";i.className="dossier";i.textContent=x[0]=="@"?"🧰":"📦";t.className="nom";t.textContent=x;k.textContent=d.comptes[x];c.append(i,t,k);g.append(c)}
  return g};
 const nouvelleBoite=async()=>{const n=(await demander(T.bac_nouvelle_boite,"")||"").trim();if(!n||n.includes("/"))return;
  essayer(async()=>{await appel("/competences",{action:"creer_dossier",nom:n});maj(await appel("/competences",{action:"boite",nom:n}))})};
 // gestion de la boîte repliée par défaut, comme les cartes Git ; reste ouverte d'un rafraîchissement à l'autre
 let gestionOuverte=false;
 const montrer=d=>{boite=d.boite;const tete=document.createElement("details"),titre=document.createElement("summary"),duProjet=boite[0]=="@",regler=bouton("⚙ "+(config?T.bac_fini:T.bac_config),()=>{config=!config;montrer(d)});
  $("ba").hidden=!boite||duProjet||!config;
  tete.className="carte";titre.textContent=T.bac_gestion;tete.append(titre);tete.open=gestionOuverte;tete.ontoggle=()=>gestionOuverte=tete.open;
  if(!boite){tete.append(bouton("＋ "+T.bac_nouvelle_boite,nouvelleBoite));
   const reste=d.competences.length?[Object.assign(document.createElement("h3"),{textContent:T.bac_a_ranger}),...d.competences.map(x=>fiche(x,d))]:[];
   $("bl").replaceChildren(tete,cartesBoites(d),...reste);return}
  tete.append(bouton("‹ "+T.bac_cartes,()=>agir({action:"boite",nom:""})),regler,...(duProjet?[]:[bouton("⬇ "+T.bac_importer,()=>{const q=$("fq");if(!q?.value)return noter(T.bac_sans_projet,false);prendre(q.value,"")})]));
  if(config&&!duProjet)tete.append(bouton("📁 "+T.bac_dossier,()=>nouveauDossier(boite)),versProjet(boite),bouton(T.bac_deplacer,()=>deplacement(tete,boite,d.dossiers)),retirer(boite));
  $("bl").replaceChildren(tete,Object.assign(document.createElement("h3"),{textContent:"📦 "+boite}),...(!config?grille(d):!duProjet?branche(boite,d):d.competences.map(x=>fiche(x,d))));
  if(!d.competences.length&&!d.dossiers.some(x=>x.startsWith(boite+"/")))$("bl").append(T.bac_vide)};
 const maj=d=>{montrer(d);window.majArbre?.()};
 const charger=()=>{if($("c").value.trim().length==$("c").maxLength)essayer(async()=>montrer(await appel("/competences",{action:"liste"})))};
 let ajoutDans="";const choisirFichiers=dossier=>{ajoutDans=dossier;$("bi").value="";$("bi").click()};
 let boite="";
 $("ba").onclick=()=>choisirFichiers(boite);
 $("bi").onchange=()=>essayer(async()=>{for(const f of $("bi").files)if(!/\\.(py|txt)$/i.test(f.name))noter(T.fp_nom_invalide+" (.py) : "+f.name,false);else maj(await appel("/competences",{action:"ajouter",nom:(ajoutDans?ajoutDans+"/":"")+f.name,ext:"py"},f))});
 // copie d'un projet vers le conteneur : fichiers et dossiers cochés, dépendances, dossier exact ; rien remplacé sans accord
 const prendre=(projet,depart)=>essayer(async()=>{const d=await appel("/competences",{action:"liste"}),p=document.createElement("dialog"),h=document.createElement("h3"),s=document.createElement("select"),n=document.createElement("input"),i=document.createElement("input"),arbre=document.createElement("div");
  const choisis=new Set(depart?[depart]:[]),dossiersSkills=new Set(),estDossier=new Set();
  p.className="pop";h.textContent=T.bac_copier;for(const x of ["",...d.dossiers])s.add(new Option(x||T.bac_racine,x));s.value=d.boite[0]=="@"?"":d.boite;
  n.placeholder=T.bac_sous;i.value=base(depart);for(const [e,l] of [[s,T.bac_dans],[n,T.bac_sous],[i,T.bac_nom]])e.setAttribute("aria-label",l);
  arbre.style.cssText="max-height:35vh;overflow:auto;text-align:left;overflow-wrap:anywhere";
  const coche=(texte,oui,action)=>{const l=document.createElement("label"),c=document.createElement("input");l.style.cssText="display:flex;align-items:center;gap:.5em;margin:.35em 0";c.type="checkbox";c.style.cssText="width:auto;margin:0;flex:none";c.checked=oui;c.onchange=()=>action(c.checked);l.append(c," "+texte);return l};
  // le nom ne se change que pour un fichier seul
  const nommer=()=>{const [un]=choisis;i.hidden=choisis.size!=1||estDossier.has(un);if(!i.hidden)i.value=base(un)};
  const choisir=(c,oui)=>{oui?choisis.add(c):choisis.delete(c);nommer()};
  const niveau=async(dossier,zone)=>{const j=await appel("/fichiers",{projet,chemin:dossier}),pre=dossier?dossier+"/":"";
   for(const x of j.dossiers){const c=pre+x,bloc=document.createElement("details"),titre=document.createElement("summary"),sous=document.createElement("div");estDossier.add(c);sous.style.marginLeft="1.2em";
    const skills=coche(T.bac_tous_skills,false,oui=>oui?dossiersSkills.add(c):dossiersSkills.delete(c));skills.hidden=!choisis.has(c);
    titre.append(coche(""+x,choisis.has(c),oui=>{skills.hidden=!oui;choisir(c,oui)}));titre.firstChild.style.cssText+=";display:inline-flex;width:auto;vertical-align:middle";
    let lu=false;const ouvrir=()=>{if(bloc.open&&!lu){lu=true;essayer(()=>niveau(c,sous))}};bloc.ontoggle=ouvrir;
    bloc.append(titre,sous);zone.append(bloc,skills);if(depart.startsWith(c+"/"))bloc.open=true}
   for(const [x] of j.fichiers){const c=pre+x;zone.append(coche(x,choisis.has(c),oui=>choisir(c,oui)))}};
  await niveau("",arbre);nommer();
  let deps=true,garder=true;
  const copier=async(remplacer,deplacer)=>{if(deplacer&&!remplacer&&!await demander(T.bac_confirmer_deplacement+"\\n"+[...choisis].join("\\n")))return;const dossier=[s.value,n.value.trim()].filter(Boolean).join("/");if(!choisis.size)return;
   const demande={projet,chemins:[...choisis],dossier,nom:i.hidden||i.value.trim()==base([...choisis][0])?"":i.value.trim(),deps,garder,skills_dossiers:[...dossiersSkills],remplacer,deplacer};
   let r;try{r=await appel("/competences",{action:"ranger"},JSON.stringify(demande))}
   catch(e){if(typeof e=="string"&&e.startsWith(T.bac_existe)){if(await demander(e))await copier(true,deplacer);return}throw e}
   p.close();noter(T.bac_range+" :\\n"+[...r.copie.skills.map(x=>"★ "+x),...r.copie.accompagnement.map(x=>"· "+x)].join("\\n"));charger();window.majArbre?.()};
  p.append(h,arbre,coche(T.bac_deps,true,v=>deps=v),coche(T.bac_garder,true,v=>garder=v),s,n,i,bouton(T.bac_faire_copie,()=>essayer(()=>copier(false,false))),bouton(T.bac_deplacer,()=>essayer(()=>copier(false,true))),bouton(T.bac_annuler,()=>p.close()));p.onclose=()=>p.remove();document.body.append(p);integrer(p)});
 window.rangerCompetence=prendre;
 // compétence ou dossier du conteneur → dossier d'un projet, parcouru niveau par niveau
 const envoyerProjet=nom=>essayer(async()=>{const source=$("fq");if(!source)return noter(T.bac_sans_projet,false);
  const p=document.createElement("dialog"),h=document.createElement("h3"),s=source.cloneNode(true),ici=document.createElement("b"),liste=document.createElement("div"),n=document.createElement("input");
  s.removeAttribute("id");s.value=source.value;p.className="pop";h.textContent=T.bac_envoyer+" : "+nom;n.placeholder=T.bac_sous;n.setAttribute("aria-label",T.bac_sous);
  liste.style.cssText="max-height:35vh;overflow:auto";let dossier="";
  const parcourir=()=>essayer(async()=>{liste.replaceChildren();ici.textContent="/"+dossier;if(!s.value)return;
   const j=await appel("/fichiers",{projet:s.value,chemin:dossier});
   if(dossier)liste.append(bouton("⬆ ..",()=>{dossier=parentBac(dossier);parcourir()}));
   for(const x of j.dossiers)liste.append(bouton(""+x,()=>{dossier=(dossier?dossier+"/":"")+x;parcourir()}))});
  s.onchange=()=>{dossier="";parcourir()};
  const faire=async(deplacer,remplacer)=>{if(!s.value)return noter(T.bac_sans_projet,false);
   if(deplacer&&!remplacer&&!await demander(T.bac_confirmer_deplacement+"\\n"+nom))return;
   const demande={projet:s.value,dossier:[dossier,n.value.trim()].filter(Boolean).join("/"),deplacer,remplacer};
   let d;try{d=await appel("/competences",{action:"vers_projet",nom},JSON.stringify(demande))}
   catch(e){if(typeof e=="string"&&e.startsWith(T.bac_existe_projet)){if(await demander(e))await faire(deplacer,true);return}throw e}
   p.close();noter((deplacer?T.bac_deplace_projet:T.bac_copie_projet)+" : "+nom);maj(d)};
  p.append(h,s,ici,liste,n,bouton(T.bac_faire_copie,()=>essayer(()=>faire(false,false))));
  if(nom[0]!="@")p.append(bouton(T.bac_deplacer,()=>essayer(()=>faire(true,false))));
  p.append(bouton(T.bac_annuler,()=>p.close()));p.onclose=()=>p.remove();document.body.append(p);integrer(p);await parcourir()});
 const versProjet=nom=>bouton(T.bac_envoyer,()=>envoyerProjet(nom));
 $("fbc").onclick=()=>prendre($("fq").value,$("fbc").dataset.c);
 new MutationObserver(()=>{if(!$("fp").hidden)charger()}).observe($("fp"),{attributes:true,attributeFilter:["hidden"]});
 $("c").addEventListener("change",charger);charger()}
// état de la page gardé côté serveur : rendu à chaque rechargement
{let pret=false,enCours=false,minuteur;const avant=journal.length;
 const champs=()=>[...document.querySelectorAll("input[id],select[id]")].filter(x=>x.type!="file"&&!x.dataset.otp&&!["c","gb","lg"].includes(x.id));   // lg : la langue est un réglage de Serena, la rejouer rechargerait la page en boucle
 const envoyer=(corps,plus)=>fetch("/memoire",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps,...plus});
 const etat=()=>JSON.stringify({onglet:cartes.find(c=>!c.hidden)?.dataset.onglet,zoom,defile:scrollY,fp:fpEtat&&fpEtat.lire(),
  journal:journal.slice(-100).map(x=>({...x,texte:x.texte.slice(0,2000)})),
  champs:Object.fromEntries(champs().map(x=>[x.id,x.type=="checkbox"?x.checked:x.value]))});
 const ecrire=plus=>{clearTimeout(minuteur);minuteur=0;if(pret&&$("c").value)envoyer(etat(),plus).catch(()=>{})};
 garder=()=>{if(pret){clearTimeout(minuteur);minuteur=setTimeout(ecrire,400)}};
 async function restaurer(){
  if(pret||enCours||$("c").value.trim().length!=$("c").maxLength)return;enCours=true;
  let e=null;try{const r=await envoyer("");if(r.ok)e=await r.json()}catch(x){}
  if(!e){enCours=false;if(fpEtat)await fpEtat.restaurer();return}
  try{
   if(e.journal){journal=[...e.journal,...journal.slice(avant)].slice(-200);$("lj").replaceChildren();journal.forEach(ligne)}
   if(e.zoom){zoom=e.zoom;zoomer(0)}
   const v=e.champs||{},existe=x=>[...x.options].some(o=>o.value==v[x.id]);
   for(const x of champs())if(x.id in v&&x.id!="fq"){       // cases et listes d'abord : elles préremplissent des textes
    if(x.type=="checkbox"){if(x.checked!=v[x.id]){x.checked=v[x.id];x.dispatchEvent(new Event("change"))}}
    else if(x.tagName=="SELECT"&&existe(x)&&(v[x.id]||x.id!="q")){x.value=v[x.id];x.dispatchEvent(new Event("change"))}}
   for(const x of champs())if(x.id in v&&x.tagName=="INPUT"&&x.type!="checkbox")x.value=v[x.id];
   if(fpEtat)await fpEtat.restaurer(e.fp);
   if(window.suivreCanal)await window.suivreCanal();
   const i=cartes.findIndex(c=>c.dataset.onglet==e.onglet);if(i>=0)onglet(i);
   setTimeout(()=>scrollTo(0,e.defile||0),100)
  }finally{pret=true;enCours=false}}
 for(const t of ["input","change","click"])addEventListener(t,()=>garder(),true);
 addEventListener("scroll",()=>garder(),{passive:true});
 addEventListener("pagehide",()=>{if(minuteur)ecrire({keepalive:true})});
 if($("q")&&$("q").value)$("q").dispatchEvent(new Event("change"));
 $("c").addEventListener("input",restaurer);restaurer()}
// adresses reçues à la connexion : versées au Log (après « avant », la mémoire du serveur les garde)
try{const a=sessionStorage.getItem("adr");if(a){sessionStorage.removeItem("adr");consigner(a,true,true)}}catch(e){}
</script><script>
// État du serveur : pourcentage de batterie sur le bouton, détail dans une fenêtre rafraîchie tant qu'elle est ouverte.
(()=>{const b=document.getElementById("sys"),c=document.getElementById("c");if(!b)return;
const lire=async action=>{if(c.value.trim().length!=c.maxLength)return null;
 try{const r=await fetch("/systeme?action="+action,{method:"POST",headers:{"X-Code":c.value.trim()}});b.hidden=r.status==409;return r.ok?await r.json():null}catch(e){return null}};
// sans serveur local ni jeton, tout ce qui dépend de l'IA est grisé
let sansIA=false;const griser=()=>{for(const x of document.querySelectorAll("button")){if(!(x.id=="fia"||x.id=="iag"||x.classList.contains("dep-ia")||x.textContent==T.fp_ia))continue;
 if(sansIA&&!x.disabled){x.disabled=true;x.dataset.sansIa=1;x.style.cssText+=";opacity:.4;filter:grayscale(1)"}
 else if(!sansIA&&x.dataset.sansIa){x.disabled=false;delete x.dataset.sansIa;x.style.opacity=x.style.filter=""}}};
new MutationObserver(griser).observe(document.body,{childList:true,subtree:true});
function libelle(j){if(j&&j.ia){sansIA=!j.ia.serveur&&!j.ia.jeton;griser()}libelleBatterie(j)}
const libelleBatterie=j=>{if(j)b.textContent=j.batterie===null?b.title:j.batterie+" %"};
const relever=async()=>libelle(await lire("batterie"));
c.addEventListener("input",relever);setTimeout(relever,500);setInterval(relever,15000);
b.onclick=async()=>{const p=document.createElement("dialog"),h=document.createElement("h3"),t=document.createElement("p"),f=document.createElement("button");
 p.className="pop";h.textContent=b.title;t.textContent="…";t.textContent="…";p.id="etat";f.type="button";f.textContent="✕";f.onclick=()=>p.close();
 p.onclose=()=>p.remove();p.append(h,t,f);document.body.append(p);p.showModal();
 const n=(q,x)=>{const e=document.createElement(q);if(x!==undefined)e.textContent=x;return e};
 const carte=c=>{const s=n("section");s.append(n("h4",c.titre),...c.lignes.map(l=>{const d=n("div");d.append(n("b",l.nom),n("small",l.detail));if(l.plein!==null){const m=n("progress");m.max=100;m.value=l.plein;d.append(m)}return d}));return s};
 while(p.open){const j=await lire("tout");if(j){libelle(j);t.replaceChildren(...j.cartes.map(carte))}await new Promise(ok=>setTimeout(ok,j?2000:5000))}}})();
// Toute URL affichée devient un lien : logs, retours, descriptions, code. Le texte lui-même ne change pas.
(()=>{const URL_=/(?:https?:\\/\\/|www\\.)[^\\s<>"'`]+/gi,HORS="a,button,textarea,input,select,option,script,style,[contenteditable]",LOCAL=["127.0.0.1","0.0.0.0","localhost","[::1]","[::]"];
const couper=u=>{for(;;){const f=u.slice(-1),o={")":"(","]":"[","}":"{"}[f];if(".,;:!?…»".includes(f)||o&&u.split(o).length<u.split(f).length)u=u.slice(0,-1);else return u}};
const lien=texte=>{const a=document.createElement("a");a.textContent=texte;a.target="_blank";a.rel="noopener noreferrer";a.style.overflowWrap="anywhere";
 let cible=/^www\\./i.test(texte)?"https://"+texte:texte;
 // « 127.0.0.1 » écrit par l'ordinateur : depuis un autre appareil, c'est l'adresse de l'ordinateur qu'il faut ouvrir
 try{const u=new URL(cible);if(LOCAL.includes(u.hostname)&&!LOCAL.includes(location.hostname)){u.hostname=location.hostname;cible=u.href;a.title=cible}}catch(e){}
 a.href=cible;a.onclick=e=>e.stopPropagation();return a};
const copiable=a=>{const b=document.createElement("button");b.type="button";b.textContent=T.fp_copier;b.style.margin="0 .3em";
 b.onclick=async e=>{e.stopPropagation();b.textContent=await copier(a.href)?T.fp_copie:T.echec;setTimeout(()=>b.textContent=T.fp_copier,1500)};return b};
const lier=noeud=>{const t=noeud.nodeValue,parent=noeud.parentElement;if(!parent||!/https?:\\/\\/|www\\./i.test(t)||parent.closest(HORS))return;
 const morceaux=document.createDocumentFragment();let fin=0;
 for(const m of t.matchAll(URL_)){const u=couper(m[0]);if(/^(https?:\\/\\/|www\\.)$/i.test(u))continue;const a=lien(u);morceaux.append(t.slice(fin,m.index),a);if(parent.closest("#lj"))morceaux.append(copiable(a));fin=m.index+u.length}
 if(!fin)return;morceaux.append(t.slice(fin));noeud.replaceWith(morceaux)};
const parcourir=n=>{if(n.nodeType==3)return lier(n);if(n.nodeType!=1||n.matches(HORS))return;const w=document.createTreeWalker(n,NodeFilter.SHOW_TEXT),textes=[];while(w.nextNode())textes.push(w.currentNode);textes.forEach(lier)};
new MutationObserver(ms=>{for(const m of ms)m.type=="characterData"?lier(m.target):m.addedNodes.forEach(parcourir)}).observe(document.body,{childList:true,subtree:true,characterData:true});
parcourir(document.body)})()
</script></body></html>"""


def _uids_serveur() -> set[int]:
    """Comptes qui sont « Serena sur cette machine » : le sien ; sous root, aussi ceux de la session graphique."""
    uids = {os.getuid()}
    if os.geteuid() == 0:
        try:
            uids |= {int(p.name) for p in Path("/run/user").iterdir() if p.name.isdigit() and int(p.name) >= 1000}
        except OSError:
            pass
    return uids


def _uid_client(client: tuple, serveur: tuple) -> int | None:
    """Compte propriétaire de l'autre bout d'une connexion IPv4, s'il est sur cette machine (/proc/net) ; None sinon.
    Un appareil distant n'a aucune prise à ce bout : ni l'adresse ni les en-têtes ne sont crus."""
    def formes(adresse):
        ip, port = socket.inet_aton(adresse[0]), adresse[1]
        for brut in (ip, bytes(10) + b"\xff\xff" + ip):     # prise IPv4, ou IPv6 portant une adresse IPv4
            mots = (int.from_bytes(brut[i:i + 4], sys.byteorder) for i in range(0, len(brut), 4))
            yield "".join(f"{m:08X}" for m in mots) + f":{port:04X}"

    for table, local, distant in zip(("/proc/net/tcp", "/proc/net/tcp6"), formes(client), formes(serveur)):
        try:
            with open(table, encoding="ascii") as f:
                for ligne in f:
                    champs = ligne.split()
                    if len(champs) > 7 and champs[1] == local and champs[2] == distant:
                        return int(champs[7])
        except OSError:
            pass
    return None


def _cle_durable(memoire) -> bytes:
    """Clé des sessions de connexion, gardée sur disque (0600) : un redémarrage ne ramène pas à la page de connexion."""
    fichier = Path(memoire).with_name("serveur_fichiers_session.key")
    try:
        cle = fichier.read_bytes()
        if len(cle) == 32:
            return cle
    except OSError:
        pass
    cle = secrets.token_bytes(32)
    try:
        fichier.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(fichier, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as sortie:
            sortie.write(cle)
    except OSError:
        pass      # dossier en lecture seule : la session dure jusqu'à l'arrêt du serveur
    return cle


_CONNEXION = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Serena</title>
<link rel="icon" href="/icone.png"><style>[hidden]{display:none!important}:root{background:Canvas;color-scheme:light dark}body{overflow-wrap:anywhere;font:17px system-ui,sans-serif;max-width:30em;margin:0 auto;padding:1em}
input,button{display:block;width:100%;box-sizing:border-box;margin:.4em 0;font:inherit;padding:.7em}img{display:block;width:96px;height:96px;object-fit:contain;margin:0 auto}.nom{text-align:center;font-size:1.6em;font-weight:bold;margin:.2em 0 0}.carte{border:1px solid #8886;border-radius:.5em;padding:.4em .8em;margin:.6em 0}
button{width:fit-content;border-radius:.5em;color:inherit;cursor:pointer;padding:.45em .9em;--t:47,128,237;border:1.5px solid rgba(var(--t),.75);background:linear-gradient(135deg,rgba(var(--t),.30),rgba(var(--t),.12));box-shadow:0 2px 8px rgba(var(--t),.22)}
__CSS_CHAMPS__</style></head><body>
<img src="/logo.png" alt=""><div class="nom">Serena</div>
<div class="carte"><form id="f"><input id="c" type="password" autocomplete="new-password" inputmode="numeric" maxlength="__LONGUEUR__" placeholder="__code__" aria-label="__code__" required>
<button id="v" type="button">__voir_code__</button>
<input id="o" autocomplete="one-time-code" placeholder="__otp_titre__" aria-label="__otp_titre__" hidden><button id="b">__connexion_bouton__</button></form><p id="m" role="alert"></p></div>
<script>const T=__JS__,$=i=>document.getElementById(i);try{localStorage.removeItem("code")}catch(e){}
$("v").onclick=()=>{const v=$("c").type=="password";$("c").type=v?"text":"password";$("v").textContent=v?"__masquer_code__":"__voir_code__"};
const post=(u,corps)=>fetch(u,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
$("f").onsubmit=async e=>{e.preventDefault();$("b").disabled=true;$("m").textContent="";
try{if(!$("o").hidden){const r=await post("/otp",$("o").value.trim());if(!r.ok)throw T.otp_faux}
const r=await post("/connexion");if(r.status==428){$("o").hidden=false;$("o").required=true;$("b").textContent="__otp_valider__";$("o").focus()}
else if(r.ok){const u=await r.text();try{u&&sessionStorage.setItem("adr",u)}catch(x){}return location.reload()}else throw await r.text()||T.refus}catch(x){$("m").textContent=typeof x=="string"?x:T.echec}$("b").disabled=false};
const scan=decodeURIComponent(location.hash.slice(1));if(scan){history.replaceState(null,"",location.pathname);$("c").value=scan;$("f").requestSubmit()}</script></body></html>"""


class _Requete(BaseHTTPRequestHandler):
    server_version = "Serena"
    sys_version = ""
    timeout = 90

    def log_message(self, *_):
        pass

    def _repondre(self, statut: int, corps: bytes = b"", type_="text/plain; charset=utf-8"):
        avant, fin, apres = corps.rpartition(b"</body>")
        if fin and type_.startswith("text/html"):
            corps = avant + _AJUSTE_TEXTE + fin + apres
        self.send_response(statut)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        if self.nouveau_cookie:
            self.send_header("Set-Cookie", self.nouveau_cookie)
        if self.cookie_connexion:
            self.send_header("Set-Cookie", self.cookie_connexion)
        self.end_headers()
        self.wfile.write(corps)

    def _local(self) -> bool:
        if self.server.depot.public:
            return True
        ip = ipaddress.ip_address(self.client_address[0].split("%")[0])
        return ip.is_private or ip.is_loopback or ip.is_link_local

    nouveau_cookie = cookie_connexion = ""

    def _connecte(self) -> bool:
        """Cet appareil s'est déjà connecté (cookie lié au code et à ce démarrage du serveur) et garde la session."""
        depot = self.server.depot
        nom = f"serena_auth_{depot.port}="
        recus = [c.strip()[len(nom):] for c in self.headers.get("Cookie", "").split(";") if c.strip().startswith(nom)]
        attendu = depot.jeton("connexion", depot.code).encode()
        return any(secrets.compare_digest(v.encode(), attendu) for v in recus) and not self._occupe() and self._verifie()

    def _du_serveur(self) -> bool:
        """La requête vient de cette machine, d'un compte de Serena (pas de Tor ni d'un autre service) :
        la limite d'appareils, réservée aux externes, ne la concerne pas."""
        if self._par_tor():
            return False
        return _uid_client(self.client_address[:2], self.connection.getsockname()[:2]) in _uids_serveur()

    def _jetons_session(self) -> list[str]:
        nom = f"serena_{self.server.depot.port}="
        return [c.strip()[len(nom):] for c in self.headers.get("Cookie", "").split(";") if c.strip().startswith(nom)]

    def _a_une_place(self) -> bool:
        """La requête vient d'un appareil qui détient déjà l'une des sessions."""
        sessions = list(self.server.depot.sessions)
        return any(secrets.compare_digest(v.encode(), s.encode()) for v in self._jetons_session() for s in sessions)

    def _occupe(self) -> bool:
        """Vrai si toutes les places sont prises et que la requête ne vient pas d'un appareil déjà admis."""
        depot = self.server.depot
        if len(depot.sessions) < SESSIONS_MAX or self._du_serveur():
            return False
        return not self._a_une_place()

    def _prendre_session(self) -> bool:
        """Après un code juste : chaque appareil externe reçoit son cookie de session, jusqu'à SESSIONS_MAX appareils."""
        depot = self.server.depot
        if not depot.session_limitee or self._du_serveur():   # le serveur passe sans prendre de place
            return True
        with depot.verrou_session:
            if self._a_une_place():
                return True
            if urlsplit(self.path).path != "/connexion":
                jetons = self._jetons_session()
                # place rendue : les envois en retard de l'ancienne page ne la reprennent pas
                if depot.rendues.intersection(jetons) or (depot.rendues and not jetons and urlsplit(self.path).path != "/liste"):
                    return False
            if len(depot.sessions) >= SESSIONS_MAX:
                return False
            jeton = secrets.token_hex(32)
            depot.sessions.add(jeton)
            self.nouveau_cookie = (f"serena_{depot.port}={jeton}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Strict"
                                   + ("; Secure" if depot.https else ""))
            return True

    def _par_tor(self) -> bool:
        """Requête relayée par le service .onion : Tor, sur cette machine, avec l'adresse .onion demandée."""
        hote = self.headers.get("Host", "").strip().lower().split(":")[0]
        return hote.endswith(".onion") and ipaddress.ip_address(self.client_address[0].split("%")[0]).is_loopback

    def _autres_adresses(self) -> str:
        """Après une connexion réussie : les autres points d'accès (réseau local, .onion). Accès public restreint : aucun."""
        depot, hote = self.server.depot, self.headers.get("Host", "").strip().lower()
        if self._restreint():      # par Tor les droits sont ceux du réseau local : l'adresse n'est pas donnée au public
            return ""
        autres = [u for u in (depot.url, depot.onion) if u and "//127." not in u and urlsplit(u).hostname != urlsplit("//" + hote).hostname]
        return "\n".join([depot.textes["autres_adresses"], *autres]) if autres else ""

    def _liberer(self):
        """Rend la place de cet appareil et le déconnecte ; les autres appareils restent connectés."""
        depot = self.server.depot
        if not self._du_serveur():      # la machine elle-même n'occupe aucune place
            with depot.verrou_session:
                for jeton in self._jetons_session():
                    if jeton in depot.sessions:
                        depot.sessions.discard(jeton)
                        depot.rendues.add(jeton)
        fin = "=; Path=/; Max-Age=0; HttpOnly" + ("; Secure" if depot.https else "")
        self.nouveau_cookie, self.cookie_connexion = f"serena_{depot.port}{fin}", f"serena_auth_{depot.port}{fin}"
        return self._repondre(200)

    def _restreint(self) -> bool:
        """Limites de l'accès public. Par Tor : mêmes droits que sur le réseau local."""
        return self.server.depot.public and not self._par_tor()

    def _code_bon(self) -> bool:
        """Vérifie le code de la requête ; un échec est compté pour l'appareil."""
        depot, ip = self.server.depot, self.client_address[0]
        code = self.headers.get("X-Code", "")
        if depot.bloque(ip, self._restreint()) or not secrets.compare_digest(code.encode(), depot.code.encode()):
            depot.essais[ip] = depot.essais.get(ip, 0) + 1
            return False
        return True

    def _verifie(self) -> bool:
        """Vrai sans double facteur, ou si cet appareil a saisi le code reçu."""
        facteur = self.server.depot.facteur
        if facteur is None or not facteur.actif():
            return True
        nom = f"serena2f_{self.server.depot.port}="
        return facteur.reconnu(c.strip()[len(nom):] for c in self.headers.get("Cookie", "").split(";")
                               if c.strip().startswith(nom))

    def _second_code(self, taille: int):
        depot = self.server.depot
        saisi = self.rfile.read(min(taille, 64)).decode(errors="replace")
        jeton = depot.facteur.verifier(saisi) if depot.facteur else ""
        if not jeton:
            return self._repondre(401)
        self.nouveau_cookie = (f"serena2f_{depot.port}={jeton}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Strict"
                               + ("; Secure" if depot.https else ""))
        self._repondre(200)

    def _telecharger(self):
        """GET /f/<zone>/<nom>?j=<jeton> : le jeton n'est donné qu'à qui a fourni le bon code (/liste)."""
        depot, url = self.server.depot, urlsplit(self.path)
        zone, _, nom = url.path[len("/f/"):].partition("/")
        nom = unquote(nom)
        jeton = parse_qs(url.query).get("j", [""])[0]
        if not secrets.compare_digest(jeton.encode(), depot.jeton(zone, nom).encode()):
            return self._repondre(403)
        dossier = depot.partages.get(zone)
        if dossier is None or nom not in {n for n, _taille in lister(dossier)}:
            return self._repondre(404)
        origine = _origine_zip(Path(dossier) / nom) if zone == "projets" and nom.endswith(".zip") else ""
        if os.path.isabs(origine):   # export d'un projet : ZIP construit maintenant (ou repris du cache)
            try:
                frais = _zip_en_cache(origine, dossier)
            except OSError as exc:
                depot.sur_erreur(exc)
                return self._repondre(500, str(exc).encode("utf-8", errors="replace"))
            return self._envoyer_fichier(frais, nom)
        self._envoyer_fichier(Path(dossier) / nom, nom)

    def _telecharger_projet(self):
        """GET /p?projet=&chemin=&j=<jeton> : n'importe quel fichier visible d'un projet exposé. Jamais en accès public."""
        depot = self.server.depot
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        projet, chemin = q.get("projet", ""), q.get("chemin", "")
        if self._restreint() or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("p:" + projet, chemin).encode()):
            return self._repondre(403)
        racine = depot.cibles().get(projet)
        try:
            cible = dans_projet(racine, chemin) if racine else None
        except (OSError, ValueError):
            cible = None
        if cible is None or not cible.is_file():
            return self._repondre(404)
        self._envoyer_fichier(cible, cible.name)

    def _telecharger_canal(self):
        """GET /c?id=&nom=&j=<jeton> : un fichier rendu par un script. Jamais en accès public."""
        depot = self.server.depot
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        ident, nom = q.get("id", ""), q.get("nom", "")
        if self._restreint() or not depot.canal or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("c:" + ident, nom).encode()):
            return self._repondre(403)
        try:
            cible = depot.canal.fichier(ident, nom)
        except (OSError, ValueError):
            return self._repondre(404)
        if "page" in q and nom.endswith(".page.html"):
            return self._ouvrir_page(cible, {"id": ident, "nom": nom, "j": q["j"]})
        self._envoyer_fichier(cible, nom, "voir" in q)

    def _ouvrir_page(self, cible: Path, q: dict):
        """Retient la page à montrer et revient à « / » : la page s'affiche à l'adresse de Serena, sans nouvelle URL."""
        try:
            if cible.stat().st_size > 5_000_000:
                return self._repondre(413)
        except OSError:
            return self._repondre(404)
        depot = self.server.depot
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Set-Cookie", f"serena_page_{depot.port}={urlencode(q)}; Path=/; SameSite=Lax"
                                       + ("; Secure" if depot.https else ""))
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()

    def _page_ouverte(self):
        """(fichier, nom) de la page de script retenue par cet appareil, ou None (aucune, supprimée, jeton périmé)."""
        depot = self.server.depot
        prefixe = f"serena_page_{depot.port}="
        for c in self.headers.get("Cookie", "").split(";"):
            if not c.strip().startswith(prefixe) or self._restreint() or not depot.canal:
                continue
            q = {k: v[0] for k, v in parse_qs(c.strip()[len(prefixe):]).items()}
            ident, nom = q.get("id", ""), q.get("nom", "")
            if not nom.endswith(".page.html") or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("c:" + ident, nom).encode()):
                continue
            try:
                return depot.canal.fichier(ident, nom), nom
            except (OSError, ValueError):
                continue
        return None

    def _page_script(self, cible: Path, nom: str):
        """La page d'un script, sous une barre « Retour à Serena ». Son contenu est isolé (iframe sandbox) : il ne peut lire
        ni le code d'accès ni la page de Serena. La barre reste à Serena, donc le retour garde la session."""
        try:
            if cible.stat().st_size > 5_000_000:
                return self._repondre(413)
            contenu = cible.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return self._repondre(404)
        corps = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                 f'<title>{html.escape(nom.removesuffix(".page.html"))}</title><style>:root{{color-scheme:light dark}}'
                 'html,body{margin:0;height:100%}body{display:flex;flex-direction:column;font-family:system-ui,sans-serif}'
                 'a{padding:.8em 1em;border-bottom:1px solid #8886;color:inherit;text-decoration:none;font-weight:bold}'
                 'iframe{flex:1;border:0;width:100%;background:#fff}</style></head><body>'
                 f'<a href="/" onclick="document.cookie=\'serena_page_{self.server.depot.port}=; Path=/; Max-Age=0\'">&#8592; {html.escape(self.server.depot.textes["page_retour"])}</a>'
                 f'<iframe sandbox="allow-scripts allow-forms allow-popups allow-modals" srcdoc="{html.escape(contenu)}"></iframe></body></html>')
        self._repondre(200, corps.encode(errors="replace"), "text/html; charset=utf-8")

    def _push(self, taille: int, action: str):
        """Abonnement d'un navigateur aux notifications de fin de script. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.push or taille > 10_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            corps = self.rfile.read(taille)
            if action == "abonner":
                depot.push.abonner(json.loads(corps), depot.code)
            elif action == "retirer":
                depot.push.retirer(json.loads(corps)["endpoint"])
            donnees = {"cle": depot.push.cle_publique()}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return self._repondre(422, str(exc).encode())
        self._repondre(200, json.dumps(donnees).encode(), "application/json")

    def _inventaire(self, q: dict):
        """Listes des modules, paquets et commandes. Comme le canal : jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.canal:
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        dossier, action = depot.dossier_inventaire, q.get("action", "")
        donnees = {}
        if action == "chercher":
            donnees["resultats"] = inventaire.chercher(dossier, q.get("q", "")[:100], q.get("liste") or None)
        else:
            if action == "generer":      # l'interpréteur est celui du projet choisi, comme pour ses scripts
                racine = depot.cibles().get(q.get("projet", ""))
                donnees["erreurs"] = inventaire.generer(dossier, depot.canal.python(racine) if racine else sys.executable)
            donnees["listes"] = {cle: {**l, "url": f"/i?liste={cle}&j={depot.jeton('i', cle)}",
                                       "taille": (dossier / inventaire.FICHIERS[cle]).stat().st_size}
                                 for cle, l in inventaire.etat(dossier).items()}
        self._repondre(200, json.dumps(donnees).encode(), "application/json")

    def _logo(self):
        depot, q = self.server.depot, {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        nom = q.get("nom", "")
        if self._restreint() or not depot.canal or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("l", nom).encode()):
            return self._repondre(403)
        try:
            logo = depot.canal.fiche(nom)["logo"]
            if logo is None:
                return self._repondre(404)
            self._repondre(200, logo.read_bytes(), _IMAGES[logo.suffix])
        except (OSError, ValueError, KeyError):
            self._repondre(404)

    def _telecharger_inventaire(self):
        depot, q = self.server.depot, {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        cle = q.get("liste", "")
        if (self._restreint() or not depot.canal or cle not in inventaire.FICHIERS
                or not secrets.compare_digest(q.get("j", "").encode(), depot.jeton("i", cle).encode())):
            return self._repondre(403)
        chemin = depot.dossier_inventaire / inventaire.FICHIERS[cle]
        if not chemin.is_file():
            return self._repondre(404)
        self._envoyer_fichier(chemin, chemin.name)

    def _langue(self, taille: int, code: str):
        """Change la langue de Serena depuis « Mon profil », sans toucher à celle du système. Jamais en accès public."""
        depot = self.server.depot
        self._vider(taille)
        if self._restreint() or not depot.langue or code not in ("auto", *depot.langue[0]()[1]):
            return self._repondre(409, depot.textes["profil_refus"].encode())
        depot.langue[1](code)
        depot.rafraichir_textes()
        return self._repondre(200, b"{}", "application/json")

    def _profil(self, taille: int, action: str):
        """Lit ou modifie « Mon profil ». Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.profil or taille > (5 * 1024 * 1024 if action == "photo" else 100_000):
            self._vider(taille)
            return self._repondre(409, depot.textes["profil_refus"].encode())
        try:
            p = depot.profil(action, self.rfile.read(taille))
        except (ValueError, OSError):
            return self._repondre(422, depot.textes["profil_refus"].encode())
        chemin = p.pop("photo", "")
        if chemin and os.path.isfile(chemin):
            depot.photo = chemin
            p["photo"] = f"/photo?j={depot.jeton('photo', chemin)}&t={os.stat(chemin).st_mtime_ns}"
        return self._repondre(200, json.dumps(p).encode(), "application/json")

    def _canal(self, route: str, taille: int, q: dict):
        """Exécute un script Python d'un projet exposé, ou gère les exécutions du canal. Jamais en accès public."""
        depot = self.server.depot

        def refuser():
            self._repondre(409, depot.textes["fp_refuse"].encode())

        envoi = route == "/canal" and q.get("action") == "envoyer"
        if self._restreint() or not depot.canal or taille > (50_000_000 if envoi else 1_000_000 if route == "/competences" else 10_000):
            self._vider(taille)
            return refuser()
        try:
            brut = self.rfile.read(taille)
            if envoi or route == "/competences" and q.get("action") == "logo":
                corps = ""
            else:
                corps = brut.decode()
            if route == "/competences":
                action, nom = q.get("action", ""), q.get("nom", "")
                if action == "ajouter":
                    depot.canal.ranger(avec_extension(nom, q.get("ext", "")), corps.encode())
                elif action == "supprimer":
                    depot.canal.retirer(nom)
                elif action in ("logo", "info"):
                    depot.canal.definir_fiche(nom, action, brut)
                elif action == "boite":
                    depot.canal.choisir_boite(nom)
                elif action == "creer_dossier":
                    depot.canal.creer_dossier(nom)
                elif action == "deplacer":
                    depot.canal.deplacer(nom, q.get("vers", ""))
                elif action == "vers_projet":   # du conteneur vers le dossier d'un projet
                    d = json.loads(corps)
                    racine = depot.cibles().get(str(d.get("projet", "")))
                    if racine is None:
                        return refuser()

                    def permis(relatif, racine=racine):
                        try:
                            dans_projet(racine, relatif)
                            return True
                        except ValueError:
                            return False
                    try:
                        depot.canal.sortir(nom, racine, str(d.get("dossier", "")), bool(d.get("deplacer")), bool(d.get("remplacer")), permis)
                    except FileExistsError as exc:
                        return self._repondre(409, f'{depot.textes["bac_existe_projet"]}\n{exc}'.encode())
                elif action == "ranger":        # depuis les fichiers d'un projet
                    d = json.loads(corps)
                    racine = depot.cibles().get(str(d.get("projet", "")))
                    if racine is None:
                        return refuser()

                    def permis(relatif, racine=racine):      # mêmes exclusions que l'éditeur de la page
                        try:
                            dans_projet(racine, relatif)
                            return True
                        except ValueError:
                            return False
                    try:
                        copie = depot.canal.prendre(racine, [str(x) for x in d.get("chemins", [])], str(d.get("dossier", "")),
                                                    str(d.get("nom", "")), bool(d.get("deps")), bool(d.get("garder")),
                                                    [str(x) for x in d.get("skills_dossiers", [])], bool(d.get("remplacer")), permis, bool(d.get("deplacer")))
                    except FileExistsError as exc:
                        return self._repondre(409, f'{depot.textes["bac_existe"]}\n{exc}'.encode())
                donnees = {"competences": depot.canal.chargees(), "dossiers": depot.canal.dossiers_bac(),
                           "boite": depot.canal.boite(), "boites": depot.canal.boites(),
                           "comptes": depot.canal.comptes()}
                donnees["fiches"] = {}
                for n in donnees["competences"]:
                    f = depot.canal.fiche(n)
                    logo = f["logo"] and f"/l?nom={quote(n, safe='')}&j={depot.jeton('l', n)}&v={f['logo'].stat().st_mtime_ns}"
                    donnees["fiches"][n] = {"logo": logo, "info": f["info"]}
                if action == "ranger":
                    donnees["copie"] = copie
            elif route == "/executer":
                projet = q.get("projet", "")
                racine = depot.cibles().get(projet)
                if racine is None:
                    return refuser()
                if q.get("competence"):
                    cible = depot.canal.competence(q["competence"])
                else:
                    cible = dans_projet(racine, q.get("chemin", ""))
                    if cible is None or cible.suffix != ".py" or not cible.is_file():
                        return refuser()
                etape = q.get("formulaire")
                if etape == "champs":       # même analyse que le formulaire GTK ; None : rien à demander
                    infos = analyser(cible)
                    for c in infos["champs"] if infos else ():
                        c["defaut"] = None if c["defaut"] in (None, "", []) else str(c["defaut"])
                    donnees = {"formulaire": infos}
                else:
                    if etape == "valeurs":
                        infos, saisie = analyser(cible), json.loads(corps)
                        try:
                            corps = shlex.join(construire(infos["champs"] if infos else [], saisie["valeurs"],
                                                          saisie.get("commande"), saisie.get("extra", "")))
                        except ValueError as exc:
                            code, nom = exc.args[0]
                            return self._repondre(422, depot.textes["param_" + code].replace("{0}", nom).encode())
                    donnees = {"id": depot.canal.lancer(projet, racine.resolve(), cible, corps)}
            else:
                action = q.get("action", "")
                if action in ("arbre", "envoyer"):
                    racine = depot.cibles().get(q.get("projet", ""))
                    if racine is None:
                        return refuser()
                    d = ({"fichiers": depot.canal.arbre(racine)} if action == "arbre"
                         else {"chemin": depot.canal.recevoir(q.get("nom", ""), brut)})
                    return self._repondre(200, json.dumps(d).encode(), "application/json")
                if action == "repondre":
                    depot.canal.repondre(q.get("id", ""), q.get("n", ""), corps)
                    action = "liste"
                if action == "supprimer_plusieurs":
                    depot.canal.supprimer_plusieurs(q.get("id", ""))
                if action in ("terminer", "pause", "reprendre", "arreter", "supprimer"):
                    getattr(depot.canal, action)(q.get("id", ""))
                donnees = {"executions": depot.canal.liste()}
                for e in donnees["executions"]:
                    e["fichiers"] = [(n, t, f"/c?id={e['id']}&nom={quote(n, safe='', errors='surrogateescape')}"
                                           f"&j={depot.jeton('c:' + e['id'], n)}") for n, t in e["fichiers"]]
        except ValueError:
            return refuser()
        except OSError as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode())
        self._repondre(200, json.dumps(donnees).encode(), "application/json")

    def _envoyer_fichier(self, chemin: Path, nom: str, voir: bool = False):
        try:
            fichier = os.fdopen(os.open(chemin, os.O_RDONLY | os.O_NOFOLLOW), "rb")
        except OSError:
            return self._repondre(404)
        with fichier:
            total = os.fstat(fichier.fileno()).st_size
            type_, premier, dernier, statut = "application/octet-stream", 0, total - 1, 200
            if voir:
                type_ = _type_lecture(nom, fichier.read(4096))
                # les lecteurs audio et vidéo demandent le fichier par morceaux
                plage = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
                if plage and any(plage.groups()):
                    a, b = plage.groups()
                    premier = int(a) if a else max(0, total - int(b))
                    dernier = min(int(b), total - 1) if a and b else total - 1
                    if premier > dernier:
                        return self._repondre(416)
                    statut = 206
            self.send_response(statut)
            self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(dernier - premier + 1))
            if voir:
                self.send_header("Accept-Ranges", "bytes")
                if statut == 206:
                    self.send_header("Content-Range", f"bytes {premier}-{dernier}/{total}")
                if type_ == "image/svg+xml":        # un SVG peut porter du script : isolé de la page
                    self.send_header("Content-Security-Policy", "sandbox")
            self.send_header("Content-Disposition", ("inline" if voir and type_ != "application/octet-stream" else "attachment")
                             + "; filename*=UTF-8''" + quote(nom, safe=""))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            fichier.seek(premier)
            reste = dernier - premier + 1
            while reste > 0:
                bloc = fichier.read(min(BLOC, reste))
                if not bloc:
                    break
                self.wfile.write(bloc)
                reste -= len(bloc)

    def do_GET(self):
        if not self._local():
            return self._repondre(403)
        if urlsplit(self.path).path not in ("/", "/logo.png", "/icone.png", "/favicon.ico", "/sw.js", "/ac.crt") and self._occupe():   # lien recopié sur un autre appareil
            return self._repondre(423)
        if (urlsplit(self.path).path.startswith("/f/") or urlsplit(self.path).path in ("/p", "/c")) and not self._verifie():
            return self._repondre(403)
        if urlsplit(self.path).path.startswith("/f/"):
            return self._telecharger()
        if urlsplit(self.path).path == "/p":
            return self._telecharger_projet()
        if urlsplit(self.path).path == "/c":
            return self._telecharger_canal()
        if urlsplit(self.path).path == "/l":
            return self._logo()
        if urlsplit(self.path).path == "/i":
            return self._telecharger_inventaire()
        if urlsplit(self.path).path == "/logo.png" and LOGO.is_file():
            return self._repondre(200, LOGO.read_bytes(), "image/png")
        if urlsplit(self.path).path in ("/icone.png", "/favicon.ico") and ICONE.is_file():
            return self._repondre(200, ICONE.read_bytes(), "image/png")
        if urlsplit(self.path).path == "/sw.js":      # service worker des notifications du log
            return self._repondre(200, SERVICE_NOTIF, "text/javascript; charset=utf-8")
        if urlsplit(self.path).path == "/ac.crt":     # autorité à installer sur le téléphone (certificat public, sans clé)
            ac = certificat_ssl.certificat_autorite(certificat_ssl.CERT)
            return self._repondre(200, ac, "application/x-x509-ca-cert") if ac else self._repondre(404)
        if urlsplit(self.path).path == "/photo":
            depot, jeton = self.server.depot, parse_qs(urlsplit(self.path).query).get("j", [""])[0]
            chemin = depot.photo
            if self._restreint() or not chemin or not secrets.compare_digest(jeton.encode(), depot.jeton("photo", chemin).encode()):
                return self._repondre(403)
            try:
                return self._repondre(200, Path(chemin).read_bytes(), _IMAGES[Path(chemin).suffix.lower()])
            except OSError:
                return self._repondre(404)
        if urlsplit(self.path).path != "/":
            return self._repondre(404)
        depot = self.server.depot
        if not self._connecte():      # rien du serveur avant la connexion : ni noms de projets, ni onglets
            return self._repondre(200, depot.page_connexion().encode(), "text/html; charset=utf-8")
        if ouverte := self._page_ouverte():      # redirection interne : même adresse, contenu de la page du script
            return self._page_script(*ouverte)
        page = depot.page(self._restreint()).replace('id="c" ', f'id="c" value="{html.escape(depot.code)}" ', 1)
        self._repondre(200, page.encode(), "text/html; charset=utf-8")

    def do_POST(self):
        depot = self.server.depot
        url = urlsplit(self.path)
        if not self._local():
            return self._repondre(403)
        if url.path == "/connexion":
            if self._occupe():
                return self._repondre(423, depot.textes["occupe"].encode())
            if not self._code_bon():
                return self._repondre(403, depot.textes["refus"].encode())
            if not self._verifie():
                try:
                    depot.facteur.demander()
                except Exception as exc:
                    depot.sur_erreur(exc)
                    return self._repondre(503, depot.textes["otp_envoi"].encode())
                return self._repondre(428)
            if not self._prendre_session():
                return self._repondre(423, depot.textes["occupe"].encode())
            self.cookie_connexion = (f"serena_auth_{depot.port}={depot.jeton('connexion', depot.code)}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax"
                                     + ("; Secure" if depot.https else ""))
            return self._repondre(200, self._autres_adresses().encode())
        if url.path == "/liste":
            if self._occupe():
                return self._repondre(423, depot.textes["occupe"].encode())
            if not self._code_bon():
                return self._repondre(403)
            if not self._verifie():
                try:
                    depot.facteur.demander()
                except Exception as exc:
                    depot.sur_erreur(exc)
                    return self._repondre(503, depot.textes["otp_envoi"].encode())
                return self._repondre(428)
            if not self._prendre_session():
                return self._repondre(423, depot.textes["occupe"].encode())
            depot.exposer_projets(attente=5)      # projet ajouté depuis le démarrage
            contenu = depot.contenu()
            if not self._restreint():
                try:
                    u = depot.utilisateur()
                    if u:
                        u = dict(u)
                        chemin = str(u.pop("photo", "") or "")
                        if Path(chemin).suffix.lower() in _IMAGES and os.path.isfile(chemin):
                            depot.photo = chemin
                            u["photo"] = f"/photo?j={depot.jeton('photo', chemin)}"
                    contenu["utilisateur"] = u
                except Exception as exc:
                    depot.sur_erreur(exc)
            return self._repondre(200, json.dumps(contenu).encode(), "application/json")
        if url.path not in ("/push", "/inventaire", "/envoi", "/maj", "/comparer", "/git", "/serena", "/hub", "/ia", "/installer", "/creer", "/cloner", "/colorer", "/fichiers", "/lire", "/ecrire", "/memoire", "/otp", "/executer", "/canal", "/competences", "/langue", "/profil", "/systeme", "/comptes", "/gestion", "/liberer"):
            return self._repondre(404)
        try:
            taille = int(self.headers.get("Content-Length", ""))
            if taille < 0:
                raise ValueError
        except ValueError:
            return self._repondre(411)
        if self._occupe():      # avant le code : un autre appareil n'apprend même pas s'il est juste
            self._vider(taille)
            return self._repondre(423, depot.textes["occupe"].encode())
        if not self._code_bon():
            self._vider(taille)
            return self._repondre(403)
        if url.path == "/otp":      # avant la session : le code seul ne doit pas la réserver
            return self._second_code(taille)
        if not self._verifie():
            self._vider(taille)
            return self._repondre(428)
        if url.path == "/liberer":      # ici l'appareil détient la session (ou personne ne la détient)
            self._vider(taille)
            return self._liberer()
        if not self._prendre_session():
            self._vider(taille)
            return self._repondre(423, depot.textes["occupe"].encode())
        if url.path == "/systeme":
            self._vider(taille)
            return self._systeme(parse_qs(url.query).get("action", [""])[0] == "batterie")
        if url.path == "/langue":
            return self._langue(taille, parse_qs(url.query).get("code", [""])[0])
        if url.path == "/profil":
            return self._profil(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path == "/memoire":
            return self._memoriser(taille)
        if url.path == "/push":
            return self._push(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path == "/inventaire":
            self._vider(taille)
            return self._inventaire({k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path == "/gestion":
            return self._gestion(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path == "/comptes":
            return self._comptes(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path in ("/executer", "/canal", "/competences"):
            return self._canal(url.path, taille, {k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path in ("/fichiers", "/lire", "/ecrire"):
            return self._fichier_projet(url.path, taille, {k: v[0] for k, v in parse_qs(url.query).items()})
        if url.path == "/git":
            q = parse_qs(url.query)
            return self._git(taille, q.get("action", [""])[0], q.get("projet", [""])[0])
        if url.path == "/cloner":
            return self._cloner(taille)
        if url.path == "/serena":
            self._vider(taille)
            return self._serena(parse_qs(url.query).get("action", [""])[0])
        if url.path == "/hub":
            return self._hub(taille, parse_qs(url.query).get("action", [""])[0])
        if url.path == "/ia":
            return self._ia(taille)
        if url.path == "/colorer":
            return self._apercu(taille, parse_qs(url.query).get("nom", [""])[0])
        if url.path == "/creer":
            self._vider(taille)
            return self._creer({k: v[0].strip() for k, v in parse_qs(url.query).items()})
        if url.path == "/installer":
            q = parse_qs(url.query)
            return self._installer(taille, q.get("nom", [""])[0], q.get("impose", [""])[0] == "1")
        if url.path == "/comparer":
            return self._comparer(taille, parse_qs(url.query).get("projet", [""])[0])
        if url.path == "/maj":
            q = parse_qs(url.query)
            return self._mettre_a_jour(taille, q.get("projet", [""])[0], q.get("jeton", [""])[0], q.get("examen", [""])[0] == "1")
        temp = None
        try:
            if shutil.disk_usage(depot.dossier).free < taille + MARGE_DISQUE:
                self._vider(taille)
                return self._repondre(507)
            fd, temp = tempfile.mkstemp(prefix=".envoi-", suffix=".part", dir=depot.dossier)
            with os.fdopen(fd, "wb") as sortie:
                reste = taille
                while reste:
                    bloc = self.rfile.read(min(BLOC, reste))
                    if not bloc:
                        raise ConnectionError("envoi interrompu")
                    sortie.write(bloc)
                    reste -= len(bloc)
            q = parse_qs(url.query)
            cible = _reserver(depot.dossier, nom_sur(avec_extension(q.get("nom", [""])[0], q.get("ext", [""])[0])))
            os.chmod(temp, 0o644)
            rendre_au_proprietaire(temp, depot.dossier)
            os.replace(temp, cible)
            temp = None
            depot.sur_recu(cible)
            self._repondre(200)
        except Exception as exc:
            depot.sur_erreur(exc)
            try:
                self._repondre(500)
            except OSError:
                pass  # l'appareil a déjà coupé la connexion
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)

    def _memoriser(self, taille: int):
        """Corps vide : rend l'état de la page ; sinon le garde. L'accès public et le serveur lui-même ont leur propre état."""
        depot = self.server.depot
        cle = "serveur" if self._du_serveur() else "public" if self._restreint() else "prive"
        if taille > MEMOIRE_MAX:
            self._vider(taille)
            return self._repondre(413)
        try:
            if taille:
                etat = json.loads(self.rfile.read(taille))
                if not isinstance(etat, dict):
                    raise ValueError
                depot.garder_memoire(cle, etat)
                return self._repondre(200)
            self._repondre(200, json.dumps(depot.lire_memoire(cle)).encode(), "application/json")
        except ValueError:
            self._repondre(400)
        except OSError as exc:
            depot.sur_erreur(exc)
            self._repondre(500)

    def _fichier_projet(self, route: str, taille: int, q: dict):
        """Liste, lit ou écrit un fichier d'un projet exposé. Jamais en accès public."""
        depot = self.server.depot
        racine = depot.cibles().get(q.get("projet", ""))
        chemin, mode, temp = q.get("chemin", ""), q.get("mode", ""), None

        def refuser(statut, motif):
            self._vider(taille)
            self._repondre(statut, depot.textes["fp_" + motif].encode())

        def json_(donnees):
            self._repondre(200, json.dumps(donnees, ensure_ascii=False).encode(errors="replace"), "application/json")

        try:
            if self._restreint() or racine is None:
                return refuser(409, "refuse")
            if route == "/fichiers":
                self._vider(taille)
                contenu = contenu_dossier(racine, chemin)
                projet, base = q.get("projet", ""), "".join(x + "/" for x in chemin.split("/") if x not in ("", "."))
                contenu["fichiers"] = [
                    (n, t, f"/p?projet={quote(projet, safe='')}&chemin={quote(base + n, safe='', errors='surrogateescape')}"
                           f"&j={depot.jeton('p:' + projet, base + n)}") for n, t in contenu["fichiers"]]
                contenu["modifies"] = modifies_git(racine, base)
                rangees = {os.path.basename(n) for n in depot.canal.chargees()} if depot.canal else set()
                propres = set(scripts_projet(racine)) if depot.canal else set()
                contenu["competences"] = [n for n, *_ in contenu["fichiers"] if n in rangees or base + n in propres]
                return self._repondre(200, json.dumps(contenu).encode(), "application/json")
            cible = dans_projet(racine, chemin)
            if route == "/lire":
                self._vider(taille)
                if not cible.is_file():
                    return refuser(409, "refuse")
                donnees = cible.read_bytes()
                try:
                    texte = decoder(donnees)[0]
                except ValueError:
                    return refuser(415, "non_texte")
                return json_({"texte": texte, "html": _colorer(texte, cible.name), "empreinte": empreinte(donnees)})
            if mode in ("renommer", "supprimer"):      # fichier ou dossier, jamais le projet lui-même
                self._vider(taille)
                taille = 0
                base = racine.resolve()
                if cible == base or not (cible.is_file() or cible.is_dir()):
                    return refuser(409, "refuse")
                dossier = cible.is_dir()
                # renommer un dossier déplacerait un chemin exclu hors de son exclusion ; supprimer emporterait l'invisible
                if dossier and contient_protege(base, cible, caches=mode == "supprimer"):
                    return refuser(409, "protege")
                anciens = [f.relative_to(base).as_posix() for f in (cible.rglob("*") if dossier else [cible]) if f.is_file()]
                nouveaux, nom = [], cible.name
                if mode == "renommer":      # même dossier parent, jamais d'écrasement
                    nom = q.get("nom", "")
                    if nom != nom_sur(nom):
                        return refuser(400, "nom_invalide")
                    nouveau = dans_projet(racine, f"{chemin.rstrip('/').rpartition('/')[0]}/{nom}")
                    with depot.ecriture:
                        # samefile : changer seulement la casse sur une clé FAT
                        if os.path.lexists(nouveau) and not (nom.lower() == cible.name.lower() and nouveau.samefile(cible)):
                            return refuser(409, "existe")
                        os.rename(cible, nouveau)
                    ancien, neuf = cible.relative_to(base).as_posix(), nouveau.relative_to(base).as_posix()
                    nouveaux = [neuf + a[len(ancien):] for a in anciens]
                else:
                    with depot.ecriture:
                        shutil.rmtree(cible) if dossier else cible.unlink()
                try:
                    depot.sur_deplace(racine, nouveaux, anciens)
                except Exception as exc:
                    depot.sur_erreur(exc)
                return json_({"nom": nom})
            if mode == "importer":      # le nom reçu est nettoyé ; le dossier doit exister
                cible = dans_projet(racine, chemin.rpartition("/")[0])
                if not cible.is_dir():
                    return refuser(409, "refuse")
                try:
                    dossier, nom = cible, nom_sur(avec_extension(nom_sur(chemin), q.get("ext", "")))
                except ValueError:
                    return refuser(400, "nom_invalide")
                dans_projet(racine, f"{chemin.rpartition('/')[0]}/{nom}")
            elif mode in ("remplacer", "editer") and cible.is_file():
                dossier, nom = cible.parent, cible.name
            else:
                return refuser(409, "refuse")
            if shutil.disk_usage(dossier).free < taille + MARGE_DISQUE:
                self._vider(taille)
                return self._repondre(507)
            fd, temp = tempfile.mkstemp(prefix=".envoi-", suffix=".part", dir=dossier)
            with os.fdopen(fd, "wb") as sortie:
                reste = taille
                while reste:
                    bloc = self.rfile.read(min(BLOC, reste))
                    if not bloc:
                        raise ConnectionError("envoi interrompu")
                    sortie.write(bloc)
                    reste -= len(bloc)
            taille = 0      # corps lu : un refus n'a plus rien à vider
            with depot.ecriture:
                if mode == "editer":
                    ancien = cible.read_bytes()
                    if empreinte(ancien) != q.get("empreinte"):
                        return refuser(409, "conflit")
                    try:
                        ancien_texte, codec, bom = decoder(ancien)
                    except ValueError:
                        return refuser(415, "non_texte")
                    texte = Path(temp).read_bytes().decode("utf-8").replace("\r\n", "\n")
                    if "\r\n" in ancien_texte:      # le navigateur rend des fins de ligne Unix
                        texte = texte.replace("\n", "\r\n")
                    try:
                        donnees = bom + texte.encode(codec)
                    except UnicodeEncodeError:
                        return refuser(422, "encodage")
                    if cible.suffix == ".py":
                        try:
                            compile(donnees if codec == "utf-8" else texte, nom, "exec")
                        except (SyntaxError, ValueError) as exc:
                            detail = f" (ligne {exc.lineno})" if getattr(exc, "lineno", None) else ""
                            return self._repondre(422, (depot.textes["fp_python"] + detail).encode())
                    Path(temp).write_bytes(donnees)
                if mode == "importer":
                    cible = _reserver(dossier, nom)
                    os.chmod(temp, 0o644)
                    rendre_au_proprietaire(temp, dossier)
                else:           # droits et propriétaire du fichier remplacé
                    os.chmod(temp, stat.S_IMODE(cible.stat().st_mode))
                    rendre_au_proprietaire(temp, cible)
                nouvelle = empreinte(Path(temp).read_bytes()) if mode == "editer" else ""
                os.replace(temp, cible)
            try:
                depot.sur_modifie(racine, cible.relative_to(racine.resolve()).as_posix())
            except Exception as exc:        # le fichier est écrit : la page doit le savoir
                depot.sur_erreur(exc)
            json_({"nom": cible.name, "empreinte": nouvelle})
        except ValueError:
            refuser(409, "refuse")
        except Exception as exc:
            depot.sur_erreur(exc)
            try:
                self._repondre(500, str(exc).encode())
            except OSError:
                pass
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)

    def _apercu(self, taille: int, nom: str):
        """Colore le code d'un fichier du zip de mise à jour, sans rien écrire. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or taille > 1_000_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            texte = decoder(self.rfile.read(taille))[0]
        except ValueError:
            return self._repondre(415, depot.textes["fp_non_texte"].encode())
        self._repondre(200, json.dumps({"html": _colorer(texte, nom)}).encode(), "application/json")

    def _creer(self, q: dict):
        """Nouveau projet du type choisi dans le dossier des projets, exposé aussitôt. Jamais en accès public."""
        depot = self.server.depot
        genre, nom = q.get("type") or "dossier", q.get("nom", "")

        def refuser(statut, motif, detail=""):
            self._repondre(statut, (depot.textes["creer_" + motif] + (" : " + detail if detail else "")).encode(errors="replace"))

        if self._restreint() or depot.projets is None:
            return refuser(409, "refuse")
        if genre not in depot.types or not nom or (genre in ("dossier", "django", "agentgy") and nom != nom_sur(nom)):
            return refuser(400, "invalide")
        dans = None
        if genre == "django" and q.get("dans"):
            dans = depot.emplacements().get(q["dans"])
            if dans is None:
                return refuser(400, "invalide")
        try:
            projets = preparer_partage(depot.projets).resolve()
            if depot.createur:
                cible = depot.createur(genre, projets, nom, q.get("uuid", ""), q.get("desc", ""), **({"dans": dans} if dans else {}))
            else:
                cible = projets / nom
                cible.mkdir()
            for chemin in (cible, *cible.rglob("*")):
                rendre_au_proprietaire(chemin, cible if dans else projets)
        except FileExistsError:
            return refuser(409, "existe")
        except ValueError as exc:
            return refuser(400, "uuid_invalide" if type(exc).__name__ == "UuidInvalide" else "invalide")
        except Exception as exc:
            depot.sur_erreur(exc)
            return refuser(500, "echec", str(exc))
        self._exposer(cible)

    def _cloner(self, taille: int):
        """Dépôt d'un autre cloné dans les projets et envoyé sur mon compte. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or depot.projets is None or not depot.cloner or taille > 8192:
            self._vider(taille)
            return self._repondre(409, depot.textes["creer_refuse"].encode())
        try:
            demande = json.loads(self.rfile.read(taille) or b"{}")
            projets = preparer_partage(depot.projets).resolve()
            cle, cible, texte = depot.cloner(projets, demande)
            if cible and cle in ("ok", "sans_envoi"):
                cible = Path(cible)
                for chemin in (cible, *cible.rglob("*")):
                    rendre_au_proprietaire(chemin, projets)
                if "projets" in depot.partages:
                    exporter_projet(cible, depot.partages["projets"])
                depot.sur_installe(cible)
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200 if cle == "ok" else 409, texte.encode(errors="replace"))

    def _exposer(self, cible: Path):
        """Expose un projet tout juste ajouté et répond à la page."""
        depot = self.server.depot
        expose = False
        try:
            if "projets" in depot.partages:
                exporter_projet(cible, depot.partages["projets"])
                expose = True
        except Exception as exc:
            depot.sur_erreur(exc)
        depot.sur_installe(cible)
        self._repondre(200, json.dumps({"nom": cible.name, "expose": expose}).encode(), "application/json")

    def _installer(self, taille: int, nom: str, impose: bool):
        """Nouveau projet dans le dossier des projets, exposé aussitôt. Jamais en accès public."""
        depot = self.server.depot
        refus = depot.textes["installer_refuse"].encode()
        if self._restreint() or depot.projets is None:
            self._vider(taille)
            return self._repondre(409, refus)
        try:
            projets = preparer_partage(depot.projets)
            if shutil.disk_usage(projets).free < taille + MARGE_DISQUE:
                self._vider(taille)
                return self._repondre(507)
            with tempfile.TemporaryFile(prefix=".envoi-", dir=projets) as recu:
                reste = taille
                while reste:
                    bloc = self.rfile.read(min(BLOC, reste))
                    if not bloc:
                        raise ConnectionError("envoi interrompu")
                    recu.write(bloc)
                    reste -= len(bloc)
                recu.seek(0)
                # nom saisi : gardé ; sinon le dossier qui enveloppe le zip, à défaut le nom du fichier
                cible = installer_projet(recu, projets, nom if impose else "", nom)
        except (zipfile.BadZipFile, ValueError, RuntimeError, NotImplementedError) as exc:
            depot.sur_erreur(exc)
            return self._repondre(400, refus)
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode())
        self._exposer(cible)

    def _comparer(self, taille: int, nom: str):
        """Dit à la page quels fichiers du zip sont déjà identiques dans le projet : elle ne les envoie pas."""
        depot = self.server.depot
        projet = depot.cibles().get(nom)
        if self._restreint() or not depot.appliquer or projet is None or taille > 10 * 1024 * 1024:
            self._vider(taille)
            return self._repondre(409, depot.textes["maj_refusee"].encode())
        try:
            entrees = [(str(n), int(c), int(t)) for n, c, t in json.loads(self.rfile.read(taille))]
            identiques = fichiers_identiques(projet, entrees)
        except (OSError, ValueError, TypeError) as exc:
            return self._repondre(400, str(exc).encode())
        jeton = secrets.token_hex(16)
        depot.comparaisons[nom] = (jeton, identiques)
        self._repondre(200, json.dumps({"jeton": jeton, "identiques": list(identiques)}).encode(), "application/json")

    def _mettre_a_jour(self, taille: int, nom: str, jeton: str = "", examen: bool = False):
        """Passe le zip filtré par la page au moteur de mise à jour. Jamais en accès public."""
        depot = self.server.depot
        projet = depot.cibles().get(nom)      # seuls les projets exposés peuvent être visés
        if self._restreint() or not (depot.examiner if examen else depot.appliquer) or projet is None or taille > 200 * 1024 * 1024:
            self._vider(taille)
            return self._repondre(409, depot.textes["maj_refusee"].encode())
        try:
            donnees = self.rfile.read(taille)
            if jeton:
                attendu, identiques = (depot.comparaisons.get if examen else depot.comparaisons.pop)(nom, ("", {}))
                if jeton != attendu:
                    raise ValueError("Comparaison périmée, recommencez")
                donnees = completer_zip(donnees, identiques)
            resultat = (depot.examiner if examen else depot.appliquer)(projet, donnees)
            if not examen:      # présélectionné aux prochains chargements, sur tous les appareils
                try:
                    depot.garder_memoire("maj", {"projet": nom})
                except OSError as exc:
                    depot.sur_erreur(exc)
            self._repondre(200, json.dumps(resultat).encode(), "application/json")
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, str(exc).encode())

    def _git(self, taille: int, action: str, nom: str):
        """Commit, push ou fetch + merge du projet exposé choisi sur la page ; renvoie la sortie de git. Jamais en accès public."""
        depot = self.server.depot
        projet = depot.cibles().get(nom)      # même règle que la mise à jour : seuls les projets exposés
        if action in ("maj_examen", "maj_depot"):
            return self._maj_depot(taille, projet, action == "maj_depot")
        if self._restreint() or not depot.git or projet is None or action not in ("commit", "push", "fetch_merge", "creer_depot", "branches", "basculer", "nouvelle_branche", "deploy", "restart", *serveurs_projet.COMMANDES_DJANGO) or taille > 10000:
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        try:
            code, sortie = depot.git(projet, action, self.rfile.read(taille).decode(errors="replace").strip())
            self._repondre({0: 200, HORS_LIGNE: 202}.get(code, 500), sortie.encode(errors="replace"))
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, str(exc).encode())

    def _maj_depot(self, taille: int, projet, appliquer: bool):
        """Analyse ou applique la mise à jour d'un projet exposé depuis un dépôt Git (maj_depot.py). Jamais en accès public."""
        depot = self.server.depot

        def repondre(statut, donnees):
            self._repondre(statut, json.dumps(donnees).encode(errors="replace"), "application/json")

        if self._restreint() or not depot.git or projet is None or taille > MEMOIRE_MAJ:
            self._vider(taille)
            return repondre(409, {"texte": depot.textes["git_refuse"]})
        brut = self.rfile.read(taille)
        if not depot.maj_verrou.acquire(blocking=False):
            return repondre(409, {"texte": depot.textes["majg_occupe"]})
        try:
            try:
                from .maj_depot import executer
            except ImportError:      # importé hors du paquet (tests)
                from maj_depot import executer
            resultat = executer(projet, json.loads(brut or b"{}"), appliquer)
            if appliquer:
                try:
                    depot.sur_deplace(projet, resultat["nouveaux"] + resultat["modifies"], resultat["supprimes"])
                except Exception as exc:
                    depot.sur_erreur(exc)
            repondre(200, resultat)
        except ValueError:
            repondre(422, {"texte": depot.textes["majg_url_vide"]})
        except Exception as exc:
            if hors_ligne(exc):
                repondre(202, {"texte": depot.textes["hors_ligne"]})
            else:
                depot.sur_erreur(exc)
                repondre(500, {"texte": str(exc)})
        finally:
            depot.maj_verrou.release()

    def _admin(self) -> bool:
        """Installer une mise à jour demande le code administrateur ; trop d'erreurs le bloquent jusqu'à sa réinitialisation."""
        depot = self.server.depot
        if not depot.code_admin:
            return True
        if depot.essais_admin >= ESSAIS_MAX:
            return False
        bon = secrets.compare_digest(unquote(self.headers.get("X-Admin", "")).encode(), depot.code_admin.encode())
        depot.essais_admin += 0 if bon else 1
        return bon

    def _comptes(self, taille: int, action: str):
        """Identifiants réglés depuis la page. Jamais en accès public ; tout changement demande le code administrateur."""
        depot = self.server.depot
        if self._restreint() or not depot.comptes or taille > 10_000 or action not in ("etat", "git", "retirer", "identite", "api", "code", "admin"):
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        brut = self.rfile.read(taille)
        if action != "etat" and not self._admin():
            return self._repondre(403, depot.textes["refus"].encode())
        try:
            d = json.loads(brut or b"{}")
            d = {str(k): str(v).strip() for k, v in d.items()}
            if action in ("code", "admin"):
                neuf = d.get("valeur", "")
                if not code_valide(neuf):
                    raise ValueError(action)
            reponse = depot.comptes(action, d)
            if action == "code":      # cet appareil reste connecté avec le nouveau code
                depot.code = neuf
                self.cookie_connexion = (f"serena_auth_{depot.port}={depot.jeton('connexion', neuf)}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax"
                                         + ("; Secure" if depot.https else ""))
            elif action == "admin":
                depot.code_admin, depot.essais_admin = neuf, 0
            self._repondre(200, json.dumps(reponse).encode(), "application/json")
        except (ValueError, AttributeError):
            self._repondre(422, depot.textes["cp_invalide"].encode())
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, depot.textes["echec"].encode())

    def _gestion(self, taille: int, action: str):
        """Changer de projet ou en supprimer un (code administrateur). Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.gestion or taille > 10_000 or action not in ("etat", "ouvrir", "supprimer"):
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        brut = self.rfile.read(taille)
        if action == "supprimer" and not self._admin():
            return self._repondre(403, depot.textes["refus"].encode())
        try:
            reponse = depot.gestion(action, json.loads(brut or b"{}"))
            if action == "etat":      # « cle » : nom du projet dans le sélecteur de « Fichiers du projet »
                noms = {d.resolve(): n for n, d in depot.cibles().items()}
                for p in reponse["projets"]:
                    p["cle"] = noms.get(Path(p["chemin"]).resolve(), "")
            self._repondre(200, json.dumps(reponse).encode(), "application/json")
        except ValueError as exc:      # la raison est une clé de texte
            self._repondre(422, depot.textes.get(f"pj_{exc}", depot.textes["echec"]).encode())
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, str(exc).encode())

    def _serena(self, action: str):
        """Vérifie ou met à jour Serena. Jamais en accès public ; une seule opération à la fois."""
        depot = self.server.depot
        statut, reponse = 409, {"texte": depot.textes["serena_occupe"]}
        if self._restreint() or not depot.serena or action not in ("etat", "verifier", "maj", "basculer"):
            reponse = {"texte": depot.textes["git_refuse"]}
        elif action == "etat":      # lecture seule : sans verrou
            statut, reponse = 200, {"maj": depot.serena_etat()}
        elif action != "verifier" and not self._admin():
            statut, reponse = 401, {"texte": depot.textes["serena_admin_refus"]}
        elif not (depot.serena_depot() if action == "basculer" else depot.serena_git()):
            reponse = {"texte": depot.textes["serena_sans_git"]}
        elif depot.serena_verrou.acquire(blocking=False):
            try:
                statut, reponse = 200, depot.serena(action)
            except Exception as exc:
                if hors_ligne(exc):
                    statut, reponse = 202, {"texte": depot.textes["hors_ligne"]}
                else:
                    depot.sur_erreur(exc)
                    statut, reponse = 500, {"texte": str(exc)}
            finally:
                depot.serena_verrou.release()
        self._repondre(statut, json.dumps(reponse).encode(), "application/json")

    def _hub(self, taille: int, action: str):
        """Onglet Serena Hub (page_hub.py). Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.hub or taille > 8192:
            self._vider(taille)
            return self._repondre(409, json.dumps({"texte": depot.textes["git_refuse"]}).encode(), "application/json")
        statut = 200
        try:
            demande = json.loads(self.rfile.read(taille) or b"{}")
            reponse = depot.hub.action(action, demande, depot.textes)
            if reponse.get("installe") and action == "installer":
                depot.exposer_projets(attente=5)     # le nouveau projet apparaît dans les listes
        except ValueError as exc:
            statut, reponse = 400, {"texte": str(exc)}
        except Exception as exc:
            if hors_ligne(exc):
                statut, reponse = 202, {"texte": depot.textes["hors_ligne"]}
            else:
                depot.sur_erreur(exc)
                statut, reponse = 500, {"texte": str(exc)}
        self._repondre(statut, json.dumps(reponse).encode(), "application/json")

    def _systeme(self, batterie_seule: bool):
        """Batterie, durée de fonctionnement, volumes, débits (etat_systeme.py). Jamais en accès public."""
        depot = self.server.depot
        if self._restreint():
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            try:
                from .etat_systeme import rapport
            except ImportError:      # importé hors du paquet (tests)
                from etat_systeme import rapport
            donnees = rapport(depot.textes, 0 if batterie_seule else 1.0)
            t, ia = depot.textes, depot.ia.etat() if depot.ia else {"serveur": False, "jeton": False}
            donnees["ia"] = ia
            if not batterie_seule:
                donnees["cartes"].insert(0, {"titre": t["sys_ia"], "lignes": [
                    {"nom": t["sys_ia_" + k], "detail": t["sys_actif" if v else "sys_inactif"], "plein": None} for k, v in ia.items()]})
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200, json.dumps(donnees).encode(errors="replace"), "application/json")

    def _ia(self, taille: int):
        """Propose le texte d'un fichier d'un projet exposé (page_ia.py), sans rien écrire. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.ia or taille > 100_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            d = json.loads(self.rfile.read(taille))
            racine = depot.cibles().get(str(d.get("projet")))
            if racine is None:
                return self._repondre(409, depot.textes["fp_refuse"].encode())
            try:
                cible = dans_projet(racine, str(d.get("chemin")))      # mêmes exclusions que l'éditeur de la page
            except ValueError:
                return self._repondre(409, depot.textes["fp_refuse"].encode())
            contenu, marque = None, ""
            if d.get("nouveau"):
                if os.path.lexists(cible):
                    return self._repondre(409, depot.textes["ia_existe"].encode())
                if not cible.parent.is_dir() or cible.name != nom_sur(cible.name):
                    return self._repondre(409, depot.textes["fp_refuse"].encode())
            else:
                if not cible.is_file():
                    return self._repondre(409, depot.textes["fp_refuse"].encode())
                if cible.stat().st_size > 1_000_000:
                    return self._repondre(413, depot.textes["ia_trop_gros"].encode())
                donnees = cible.read_bytes()
                try:
                    contenu, marque = decoder(donnees)[0], empreinte(donnees)
                except ValueError:
                    return self._repondre(415, depot.textes["fp_non_texte"].encode())
            texte = depot.ia.generer(cible.name, contenu, str(d.get("instruction", "")), depot.textes)
        except ValueError as exc:
            return self._repondre(400, str(exc).encode(errors="replace"))
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200, json.dumps({"texte": texte, "empreinte": marque}).encode(errors="replace"), "application/json")

    def _vider(self, taille: int):
        """Lit (sans garder) un envoi refusé, pour que le navigateur reçoive la réponse au lieu d'une coupure."""
        reste = min(taille, 32 * 1024 * 1024)
        while reste > 0:
            bloc = self.rfile.read(min(BLOC, reste))
            if not bloc:
                break
            reste -= len(bloc)


def _png_qr(donnees: str):
    """Image PNG du QR code : module « qrcode », sinon commande « qrencode », sinon None."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        chemin = f.name
    try:
        import qrcode
        qrcode.make(donnees).save(chemin)
        return chemin
    except Exception:      # module absent ou incomplet (sans Pillow) : commande qrencode
        if not shutil.which("qrencode"):
            Path(chemin).unlink(missing_ok=True)
            return None
    r = subprocess.run(["qrencode", "-o", chemin, "-s", "8", donnees], capture_output=True, timeout=15)
    return chemin if r.returncode == 0 else None


class _Serveur(ThreadingHTTPServer):
    daemon_threads = True
    tls = None

    def __init__(self, *args):
        self._places = threading.BoundedSemaphore(CONNEXIONS_MAX)
        super().__init__(*args)

    def process_request(self, request, client_address):
        if not self._places.acquire(blocking=False):
            return self.shutdown_request(request)
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._places.release()

    def finish_request(self, request, client_address):
        if self.tls is None:
            return super().finish_request(request, client_address)
        request.settimeout(30)   # poignée de main dans le fil du client : n'arrête jamais les autres
        with self.tls.wrap_socket(request, server_side=True) as chiffre:
            super().finish_request(chiffre, client_address)

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if not isinstance(exc, OSError):   # certificat refusé ou connexion coupée : sans intérêt
            self.depot.sur_erreur(exc)


class ServeurDepot:
    def __init__(self, dossier, port: int = PORT, textes: dict | None = None,
                 sur_recu=lambda p: None, sur_erreur=lambda e: None,
                 public: bool = False, partages: dict | None = None,
                 projet=lambda: None, appliquer=None, examiner=None, git=None,
                 serena_etat=lambda: "", code_admin: str = "",
                 code: str = "", serena=None, serena_git=lambda: False, serena_depot=lambda: False,
                 projets=None, hub=None, ia=None, sur_installe=lambda p: None, sur_modifie=lambda racine, fichier: None,
                 langue=None, createur=None, comptes=None, gestion=None, types: dict | None = None, utilisateur=lambda: None, profil=None,
                 sur_deplace=lambda racine, ecrits, supprimes: None, hotes=lambda: (), session_unique: bool = False, tous_projets: bool = False, cloner=None, memoire=None, exclus=lambda: (), facteur=None, canal=None):
        self.hub, self.ia = hub, ia
        self.comptes, self.gestion = comptes, gestion
        self.canal = canal
        self.push = None
        if canal:
            try:
                try:
                    from .push import Push
                except ImportError:
                    from push import Push
                self.push = Push(canal.dossier.with_name("push.json"), sur_erreur)
            except ImportError as exc:
                sur_erreur(exc)
        if canal:
            canal.projets = self.cibles
            self.dossier_inventaire = canal.dossier.with_name("inventaire")
            canal.fin = self._fin_script
        self.facteur = facteur
        self.onion = ""      # adresse .onion du serveur, donnée par le panneau quand Tor est prêt
        self.exclus = exclus      # dossiers des projets retirés par l'utilisateur : jamais réexportés d'office
        self.fichier_memoire, self._memoire, self._verrou_memoire = memoire, {}, threading.Lock()
        self.hotes = hotes
        self.session_limitee, self.sessions, self.verrou_session = session_unique, set(), threading.Lock()
        self.rendues = set()      # places rendues volontairement
        self.sur_deplace = sur_deplace
        self.photo = ""
        self.createur, self.utilisateur = createur, utilisateur
        self.profil = profil
        self.langue = langue      # None (sans Serena) ou (lire() -> (choix, codes), changer(code), textes())
        self.types = dict(types) if createur and types else {"dossier": ()}
        self.sur_modifie, self.ecriture = sur_modifie, threading.Lock()
        self.comparaisons = {}
        self.projets, self.sur_installe = projets, sur_installe
        self.tous_projets, self._exposition, self._sans_export = tous_projets, None, set()
        self._verrou_exposition = threading.Lock()
        self.projet, self.appliquer, self.git = projet, appliquer, git
        self.examiner, self.cloner = examiner, cloner
        self.serena_depot = serena_depot
        self.serena_etat, self.code_admin, self.essais_admin = serena_etat, code_admin, 0
        self.serena, self.serena_git, self.serena_verrou = serena, serena_git, threading.Lock()
        self.maj_verrou = threading.Lock()
        self.dossier = Path(dossier).resolve()
        if not self.dossier.is_dir():
            raise NotADirectoryError(str(self.dossier))
        self.textes = {**TEXTES, **(textes or {})}
        self.sur_recu, self.sur_erreur = sur_recu, sur_erreur
        self.public, self.https = public, False
        self.partages = {z: Path(d) for z, d in (partages or {}).items() if z in ZONES}
        self._secret = secrets.token_bytes(32)     # signe les liens de téléchargement, jusqu'à l'arrêt du serveur
        self._cle_connexion = _cle_durable(memoire) if memoire else self._secret
        self.code = code if code_valide(code) else nouveau_code()
        self.essais: dict[str, int] = {}
        try:
            self._http = _Serveur(("0.0.0.0", port), _Requete)
        except OSError as exc:
            if exc.errno != errno.EADDRINUSE:
                raise
            raise OSError(self.textes["port_occupe"].format(port)) from exc
        self._http.depot = self
        self.port = self._http.server_address[1]

    @property
    def url(self) -> str:
        return f"{'https' if self.https else 'http'}://{adresse_locale()}:{self.port}/"

    def chiffrer(self, contexte: ssl.SSLContext):
        """Passe en HTTPS (à appeler avant demarrer)."""
        self._http.tls, self.https = contexte, True

    def bloque(self, ip: str, public: bool | None = None) -> bool:
        return self.essais.get(ip, 0) >= ESSAIS_MAX or ((self.public if public is None else public) and sum(self.essais.values()) >= ESSAIS_TOTAL)

    def lire_memoire(self, cle: str) -> dict:
        """Depuis le fichier s'il y en a un (survit au redémarrage), sinon depuis la mémoire du serveur."""
        with self._verrou_memoire:
            return (lire_etat(self.fichier_memoire) if self.fichier_memoire else self._memoire).get(cle, {})

    def garder_memoire(self, cle: str, etat: dict):
        with self._verrou_memoire:
            if self.fichier_memoire:
                ecrire_etat(self.fichier_memoire, **{cle: etat})
            else:
                self._memoire[cle] = etat

    def jeton(self, zone: str, nom: str) -> str:
        return hmac.new(self._cle_connexion if zone == "connexion" else self._secret, f"{zone}/{nom}".encode("utf-8", errors="surrogateescape"), hashlib.sha256).hexdigest()

    def _type(self, nom: str, dossier: Path | None = None) -> str:
        """Type Serena Hub d'un projet exposé (dossier donné) ou d'un zip de la zone « projets »."""
        if dossier is None:
            zone = self.partages.get("projets")
            origine = _origine_zip(zone / nom) if zone and nom.endswith(".zip") else ""
            dossier = Path(origine) if os.path.isabs(origine) and os.path.isdir(origine) else None
        return type_carte(dossier) if dossier else ""

    def _fin_script(self, etat: dict, journal: str):
        if self.push and not self.public:
            texte = f'{self.textes["canal_" + etat["etat"]]} : {etat["projet"]} / {etat["script"]}\n{journal.strip()[-300:]}'
            self.push.envoyer({"texte": texte, "tag": etat["id"]}, self.code)

    def contenu(self) -> dict:
        """Ce qui est téléchargeable maintenant (relu à chaque demande : le bac se remplit à tout moment)."""
        return {z: [{"nom": n, "taille": taille, "url": f"/f/{z}/{quote(n, safe='')}?j={self.jeton(z, n)}",
                     **({"type": self._type(n)} if z == "projets" else {})}
                    for n, taille in (lister(self.partages[z]) if z in self.partages else [])]
                for z in ZONES}

    def cibles(self) -> dict[str, Path]:
        """Projets exposés que la page peut mettre à jour : {nom du ZIP sans « .zip » : dossier d'origine}.
        Relu à chaque demande : un export retiré n'est plus une cible."""
        dossier = self.partages.get("projets")
        trouves = {}
        for nom, _taille in lister(dossier) if dossier else []:
            origine = _origine_zip(dossier / nom) if nom.endswith(".zip") else ""
            if os.path.isabs(origine) and os.path.isdir(origine):
                trouves[nom[:-4]] = Path(origine)
        return trouves

    def emplacements(self) -> dict[str, Path]:
        """Dossiers existants où un projet Django peut être créé : projet ouvert et projets exposés, sans manage.py."""
        trouves = self.cibles()
        ouvert = self.projet()
        if ouvert and ouvert.is_dir() and ouvert.resolve() not in [d.resolve() for d in trouves.values()]:
            trouves.setdefault(ouvert.name, ouvert)
        return {n: d for n, d in trouves.items() if not (d / "manage.py").exists()}

    def _bloc_emplacement(self) -> str:
        """Choix « nouveau projet » ou dossier existant ; le projet ouvert est présélectionné s'il est un dépôt Git."""
        ouvert = self.projet()
        options = f'<option value="">{html.escape(self.textes["creer_nouveau"])}</option>'
        for n, d in self.emplacements().items():
            ici = bool(ouvert) and d.resolve() == ouvert.resolve()
            libelle = self.textes["creer_ouvert" if ici else "creer_dans"]
            options += (f'<option value="{html.escape(n)}" {"selected " if ici and (d / ".git").exists() else ""}data-t="{self._type(n, d)}">'
                        f'{html.escape(libelle)} « {html.escape(n)} »</option>')
        return (f'<div id="nl" hidden><label for="nq">{html.escape(self.textes["creer_emplacement"])}</label>'
                f'<select id="nq">{options}</select></div>')

    def _bloc_preparation(self) -> str:
        """Sous la cible de la mise à jour : préparation du déploiement et, sans Git, initialisation avec dépôt distant."""
        if not self.git:
            return ""
        x = {k[6:]: html.escape(v) for k, v in self.textes.items() if k.startswith("depot_")}
        options = "".join(f'<option value="{html.escape(h)}">{html.escape(h)}</option>' for h in dict.fromkeys(self.hotes()))
        formulaire = f'<p>{x["sans_login"]}</p>' if not options else (
            f'<label for="zn">{x["nom"]}</label><input id="zn" form="" autocomplete="off" autocapitalize="none">'
            f'<label for="zh">{x["hote"]}</label><select id="zh">{options}</select>'
            f'<label for="ze">{x["description"]}</label><input id="ze" form="" autocomplete="off">'
            f'<label><input id="zp" type="checkbox" checked style="display:inline;width:auto"> {x["prive"]}</label>'
            f'<button id="zb" type="button">{x["bouton"]}</button>')
        return (f'<div id="zz" hidden><button id="zy" type="button">{html.escape(self.textes["git_deploy"])}</button>'
                f'<div id="zg" hidden><button id="zo" type="button">{html.escape(self.textes["git_init"])}</button><div id="zf" hidden>{formulaire}</div></div>'
                f'<button id="zr" type="button" hidden>{html.escape(self.textes["git_restart"])}</button>'
                '<div id="zj" hidden>' + "".join(f'<button type="button" data-dj="{c}">{c}</button>' for c in serveurs_projet.COMMANDES_DJANGO) + '</div>'
                '</div>')

    def _bloc_depot(self) -> str:
        """Formulaire « Créer le dépôt distant ». Aucun jeton n'est saisi ni montré ici : seuls les hébergeurs déjà connectés."""
        x = {k[6:]: html.escape(v) for k, v in self.textes.items() if k.startswith("depot_")}
        hotes = list(dict.fromkeys(self.hotes()))
        if not hotes:
            return f'<details class="carte" name="git"><summary>{x["titre"]}</summary><p>{x["sans_login"]}</p></details>'
        options = "".join(f'<option value="{html.escape(h)}">{html.escape(h)}</option>' for h in hotes)
        return (f'<details class="carte" name="git" id="rd"><summary>{x["titre"]}</summary><label for="rn">{x["nom"]}</label><input id="rn" autocomplete="off" autocapitalize="none">'
                f'<label for="rh">{x["hote"]}</label><select id="rh">{options}</select>'
                f'<label for="re">{x["description"]}</label><input id="re" autocomplete="off">'
                f'<label><input id="rp" type="checkbox" checked style="display:inline;width:auto"> {x["prive"]}</label>'
                f'<button id="rb" type="button">{x["bouton"]}</button></details>')

    def page_connexion(self) -> str:
        """La porte : un champ vide, jamais prérempli ; seul le QR (code après « # ») le remplit."""
        self.rafraichir_textes()
        t = self.textes
        page = _CONNEXION.replace("__CSS_CHAMPS__", _CSS_CHAMPS)
        for k in ("code", "connexion_bouton", "otp_titre", "otp_valider", "voir_code", "masquer_code"):
            page = page.replace(f"__{k}__", html.escape(t[k]))
        js = json.dumps({k: t[k] for k in ("refus", "echec", "otp_faux")}).replace("<", "\\u003c")
        if not self.code.isdigit():
            page = page.replace(' inputmode="numeric" maxlength', ' autocapitalize="none" spellcheck="false" maxlength')
        return page.replace("__LONGUEUR__", "64").replace("__JS__", js)

    def _carte_tor(self) -> str:
        """Onglet Tor : l'adresse .onion et le bouton pour la copier."""
        if not self.onion:
            return ""
        x = {k: html.escape(self.textes["tor_" + k]) for k in ("titre", "copier")}
        url = html.escape(self.onion)
        return (f'<details class="carte" open data-onglet="{x["titre"]}"><summary>{x["titre"]}</summary>'
                f'<p style="overflow-wrap:anywhere;user-select:all">{url}</p>'
                f'<button type="button" data-url="{url}" onclick="navigator.clipboard?navigator.clipboard.writeText(this.dataset.url):getSelection().selectAllChildren(this.previousElementSibling)">{x["copier"]}</button></details>')

    def rafraichir_textes(self):
        if self.langue:
            self.textes = {**TEXTES, **self.langue[2]()}

    def page(self, public: bool | None = None) -> str:
        self.rafraichir_textes()   # la langue a pu changer (page ou ordinateur)
        public = self.public if public is None else public
        page = _PAGE.replace("__CSS_CODE__", _css_code() + _css_types()).replace("__CSS_CHAMPS__", _CSS_CHAMPS)
        cibles = [] if public or not self.appliquer else list(self.cibles())
        x = {k: html.escape(self.textes["maj_" + k]) for k in ("case", "cible", "choisir_cible", "consigne")}
        dernier = self.lire_memoire("maj").get("projet") if cibles else None
        options = "".join(f'<option{" selected" if n == dernier else ""} value="{html.escape(n)}" data-t="{self._type(n, d)}"{"" if any((p / ".git").exists() for p in (d, *d.parents)) else " data-sansgit=1"}{" data-serveur=1" if serveurs_projet.detecter(d) else ""}{" data-django=1" if serveurs_projet.manage_py(d) else ""}>{html.escape(n)}</option>'
                          for n, d in (self.cibles().items() if cibles else ()))
        bloc = "" if not cibles else (
            f'<label><input id="m" type="checkbox" style="display:inline;width:auto"> {x["case"]}</label>'
            f'<div id="d" hidden><label for="q">{x["cible"]}</label>'
            f'<select id="q"><option value="">{x["choisir_cible"]}</option>{options}</select>{self._bloc_preparation()}'
            f'<button id="mb" type="button">{html.escape(self.textes["arborescence"])}</button><div id="mv" hidden></div>'
            f'<aside id="ma" aria-label="{x["consigne"]}"><button id="mx" type="button">✕ {html.escape(self.textes["fermer"])}</button>'
            f'<p><b>{x["consigne"]}</b></p><div id="a"></div></aside><p id="r" role="status"></p></div>')
        page = page.replace("__MAJ__", bloc)
        page = page.replace("__TOR__", "" if public else self._carte_tor())
        x = {k: html.escape(self.textes["installer_" + k]) for k in ("case", "nom")}
        y = {k: html.escape(self.textes["creer_" + k]) for k in ("titre", "nom", "bouton", "type", "uuid", "description")}
        hub = {"dossier": "projet", "agentgy": "django", "gnome": "extension"}      # type de création -> type Serena Hub
        types = "".join(f'<option value="{k}" data-t="{hub.get(k, k)}" data-champs="{" ".join(champs)}">{html.escape(self.textes["creer_type_" + k])}</option>'
                        for k, champs in self.types.items())
        page = page.replace("__CREER__", "" if public or self.projets is None else (
            f'<details class="carte" open data-onglet="{y["titre"]}"><summary>{y["titre"]}</summary><form id="nf">'
            f'<label for="nt">{y["type"]}</label><select id="nt">{types}</select>'
            f'<label for="nn">{y["nom"]}</label><input id="nn" required autocomplete="off">{self._bloc_emplacement()}'
            f'<div id="nu" hidden><label for="ni">{y["uuid"]}</label><input id="ni" autocomplete="off" autocapitalize="none"></div>'
            f'<div id="nd" hidden><label for="ne">{y["description"]}</label><input id="ne" autocomplete="off"></div>'
            f'<button id="nb">{y["bouton"]}</button></form></details>'))
        k = {c[5:]: html.escape(v) for c, v in self.textes.items() if c.startswith("fork_")}
        c = {n: html.escape(self.textes["clone_" + n]) for n in ("titre", "bouton")}
        clonage = "" if public or self.projets is None or not self.cloner else (
            f'<details class="carte" name="git"><summary>{c["titre"]}</summary><form id="gcf">'
            f'<label for="gcu">{k["url"]}</label><input id="gcu" required autocomplete="off" autocapitalize="none">'
            f'<label for="gcn">{k["nom"]}</label><input id="gcn" autocomplete="off" autocapitalize="none">'
            f'<button id="gcb">{c["bouton"]}</button></form></details>')
        comptes = "".join(f'<option value="{html.escape(h)}">{html.escape(h)}</option>' for h in dict.fromkeys(self.hotes()))
        clonage += ("" if public or self.projets is None or not self.cloner else (
            f'<details class="carte" name="git"><summary>{k["titre"]}</summary>' + (
                f'<p>{html.escape(self.textes.get("depot_sans_login", ""))}</p>' if not comptes else
                f'<form id="kf"><label for="ku">{k["url"]}</label><input id="ku" required autocomplete="off" autocapitalize="none">'
                f'<label for="kn">{k["nom"]}</label><input id="kn" autocomplete="off" autocapitalize="none">'
                f'<label for="kh">{k["hote"]}</label><select id="kh">{comptes}</select>'
                f'<label><input id="kp" type="checkbox" checked style="display:inline;width:auto"> {k["prive"]}</label>'
                f'<button id="kb">{k["bouton"]}</button></form>') + '</details>'))
        bouton_systeme = '<button id="sys" type="button" title="__SYS_TITRE__" aria-label="__SYS_TITRE__">__SYS_TITRE__</button>'
        page = page.replace(bouton_systeme, "" if public else bouton_systeme.replace("__SYS_TITRE__", html.escape(self.textes["sys_titre"])))
        page = page.replace("__INSTALLER__", "" if public or self.projets is None else (
            f'<label><input id="i" type="checkbox" style="display:inline;width:auto"> {x["case"]}</label>'
            f'<div id="id" hidden><label for="in">{x["nom"]}</label><input id="in" form="">'
            f'<progress id="ip" max="1" hidden></progress></div>'))
        exposes = {} if public or not self.git else self.cibles()
        ouvert = self.projet() if exposes else None
        x = {k: html.escape(self.textes["git_" + k]) for k in ("message", "commit", "push", "fetch_merge", "cible", "choisir", "branche", "nouvelle", "creer_branche")}
        liste = "".join(f'<option value="{html.escape(n)}" data-t="{self._type(n, d)}"{" selected" if ouvert and d == ouvert.resolve() else ""}>{html.escape(n)}</option>'
                        for n, d in exposes.items())
        projet_git = "" if not exposes else (
            f'<label for="gq">{x["cible"]}</label><select id="gq"><option value="">{x["choisir"]}</option>{liste}</select>'
            f'<button id="gd" type="button">{html.escape(self.textes["git_dossier_deploy"])}</button>'
            f'<label for="gb">{x["branche"]}</label><select id="gb"></select>'
            f'<label for="gn">{x["nouvelle"]}</label><input id="gn" autocomplete="off" autocapitalize="none">'
            f'<button id="gc" type="button">{x["creer_branche"]}</button>'
            f'<label for="gm">{x["message"]}</label><input id="gm">'
            f'<button id="commit" type="button">{x["commit"]}</button><button id="push" type="button">{x["push"]}</button><button id="fm_git" type="button">{x["fetch_merge"]}</button>'
            + self._bloc_depot() + self._bloc_maj_depot())
        # un seul onglet Git : projet, puis une carte repliée par action (une seule ouverte à la fois)
        page = page.replace("__GIT__", "" if not (projet_git or clonage) else (
            f'<details class="carte" open id="g" data-onglet="Git"><summary>Git</summary>{projet_git}{clonage}</details>'))
        onglet = comptes_bloc = ""
        if self.serena and not public:
            git = self.serena_git()
            actif = "" if git else " disabled"
            x = {k: html.escape(self.textes["serena_" + k]) for k in ("verifier", "maj", "sans_git", "basculer")}
            bascule = "" if git or not self.serena_depot() else f'<button id="sg" type="button">{x["basculer"]}</button>'
            a = {k: html.escape(self.textes["serena_" + k]) for k in ("dispo", "admin")}
            veilleuse = f'<button id="sl" type="button" hidden><i></i><b>{a["dispo"]}</b></button><p id="sd" role="status" hidden></p>'
            admin = f'<label for="sad">{a["admin"]}</label><input id="sad" type="password" autocomplete="off">' if self.code_admin else ""
            onglet = (f'<details class="carte" open id="s" data-onglet="Serena"><summary>Serena</summary>{veilleuse}{admin}{bascule}'
                      f'<button id="sv" type="button"{actif}>{x["verifier"]}</button><button id="sm" type="button"{actif}>{x["maj"]}</button>'
                      f'{"" if git else "<p>" + x["sans_git"] + "</p>"}</details>')
        if self.comptes and not public:
            x = {k[3:]: html.escape(v) for k, v in self.textes.items() if k.startswith("cp_")}
            def champ(nom, type_="text", valeur=""):
                return (f'<label for="cp_{nom}">{x[nom]}</label><input id="cp_{nom}" type="{type_}" value="{valeur}" '
                        f'autocomplete="{"new-password" if type_ == "password" else "off"}" autocapitalize="none" spellcheck="false">')
            def valider(action):
                return f'<button type="button" data-cp="{action}">{x["enregistrer"]}</button>'
            comptes_bloc = (f'<details class="carte" id="cp" data-onglet="{x["titre"]}" data-ok="{x["ok"]}" data-retirer="{x["retirer"]}"><summary>{x["titre"]}</summary>'
                       + ("" if self.https else f'<p>{x["http"]}</p>')
                       + (champ("admin", "password") if self.code_admin else "")
                       + champ("hote", valeur="github.com") + champ("utilisateur") + champ("jeton", "password") + valider("git") + '<div id="cpl"></div>'
                       + champ("nom") + champ("email", "email") + valider("identite")
                       + champ("api", "password") + valider("api")
                       + champ("code", "password") + valider("code")
                       + champ("code_admin", "password") + valider("admin") + '</details>')
        if public or not self.profil:
            onglet += comptes_bloc
        page = page.replace("__SERENA__", onglet)
        if self.hub and not public:
            try:
                from .page_hub import onglet as onglet_hub
            except ImportError:
                from page_hub import onglet as onglet_hub
        page = page.replace("__HUB__", onglet_hub(self.textes) if self.hub and not public else "")
        bloc_ia = ""
        if self.ia and not public and (projets_ia := list(self.cibles())):
            try:
                from .page_ia import onglet as onglet_ia
            except ImportError:
                from page_ia import onglet as onglet_ia
            bloc_ia = onglet_ia(self.textes, projets_ia)
        page = page.replace("__IA__", bloc_ia)
        k = {"titre": html.escape(self.textes["canal_titre"])}
        champs = "".join(f'<label for="pr_{c}">{html.escape(self.textes["profil_" + c])}</label>'
                         + (f'<textarea id="pr_{c}" rows="4" style="width:100%;box-sizing:border-box;font:inherit"></textarea>' if c in ("raison", "biographie") else f'<input id="pr_{c}">')
                         for c in ("prenom", "nom", "profession", "raison", "biographie"))
        y = {c: html.escape(self.textes["profil_" + c]) for c in ("titre", "publier", "ia", "photo", "retirer", "enregistrer")}
        choix_langue = ""
        if self.langue:
            actuelle, codes = self.langue[0]()
            noms = {"auto": self.textes["langue_auto"], "fr": "Français", "en": "English", "es": "Español", "de": "Deutsch"}
            choix_langue = (f'<label for="lg">{html.escape(self.textes["langue_titre"])}</label><select id="lg">'
                            + "".join(f'<option value="{c}"{" selected" if c == actuelle else ""}>{html.escape(noms.get(c, c))}</option>'
                                      for c in ("auto", *codes)) + '</select>')
        profil = "" if public or not self.profil else (
            f'<details class="carte" open id="pr" data-onglet="{y["titre"]}"><summary>{y["titre"]}</summary>{choix_langue}'
            f'<img id="pri" alt="" hidden style="width:8em;height:8em;object-fit:cover"><input id="prf" type="file" accept="image/*" hidden>'
            f'<button id="prp" type="button">{y["photo"]}</button><button id="prr" type="button">{y["retirer"]}</button>{champs}'
            + "".join(f'<label><input type="checkbox" id="pr_{o}" style="width:auto"> {y[o]}</label>' for o in ("publier", "ia"))
            + f'<button id="pre" type="button" disabled>{y["enregistrer"]}</button>'
            + comptes_bloc.replace(' data-onglet=', ' data-titre=', 1) + '</details>')
        page = page.replace("__CANAL__", profil + ("" if public or not self.canal else (
            f'<details class="carte" open id="exe" data-onglet="{k["titre"]}"><summary>{k["titre"]}</summary>'
            f'<div id="exel"></div></details>'
            f'<details class="carte" open id="inv" data-onglet="{html.escape(self.textes["inv_titre"])}"><summary>{html.escape(self.textes["inv_titre"])}</summary>'
            f'<button id="invg" type="button">{html.escape(self.textes["inv_generer"])}</button><div id="invf"></div>'
            '<div id="invc" class="actions" role="group">'
            + "".join(f'<button type="button" data-c="{c}" aria-pressed="{str(c == "commandes").lower()}">{html.escape(self.textes["inv_cat_" + c])}</button>'
                      for c in ("commandes", "modules", "paquets")) + '</div>'
            f'<input id="invq" type="search" placeholder="{html.escape(self.textes["inv_chercher"])}" aria-label="{html.escape(self.textes["inv_chercher"])}">'
            f'<div id="invr" aria-live="polite"></div></details>')))
        d = {c: html.escape(self.textes["api_" + c]) for c in ("titre", "tout", "copier", "pour")}
        buts = "".join(f'<button type="button" class="dc" style="width:auto" data-s="#intro,{",".join(f"#th{n},#doc{n}" for n in numeros)}">{html.escape(self.textes["api_but_" + but])}</button>'
                       for but, numeros in BUTS_API.items())
        page = page.replace("__DOCAPI__", "" if public or not self.canal else (
            f'<details class="carte" open id="doc" data-onglet="{d["titre"]}"><summary>{d["titre"]}</summary><p>{d["pour"]}</p><div style="display:flex;flex-wrap:wrap;gap:.3em">{buts}</div>'
            f'<button type="button" class="dc" data-s="">{d["tout"]}</button><pre id="intro" hidden>{html.escape(self.textes["api_intro"])}</pre>'
            + "".join(f'<h3 id="th{n}">{html.escape(titre)}</h3><button type="button" class="dc" data-s="#doc{n}">{d["copier"]}</button>'
                      f'<pre id="doc{n}" style="white-space:pre-wrap;overflow-wrap:anywhere">{html.escape(texte)}</pre>'
                      for n, (titre, texte) in enumerate(sections_api(self.textes), 1)) +
            '</details>'))
        noms = [] if public else list(self.cibles())
        x = {k[3:]: html.escape(v) for k, v in self.textes.items() if k.startswith("fp_")}
        dossiers = self.cibles() if noms else {}
        options = "".join(f'<option value="{html.escape(n)}" data-t="{self._type(n, dossiers.get(n))}"{" data-git=1" if self.git and n in dossiers and any((p / ".git").exists() for p in (dossiers[n], *dossiers[n].parents)) else ""}>{_libelle_projet(n, self._type(n, dossiers.get(n)))}</option>' for n in noms)
        choix = x["choisir"]
        y = {k: html.escape(self.textes[k]) for k in ("arborescence", "fermer", "actions")}
        gestion = ""
        if self.gestion and not public:
            p = {k[3:]: html.escape(v) for k, v in self.textes.items() if k.startswith("pj_")}
            admin = f'<label for="pja">{p["admin"]}</label><input id="pja" type="password" autocomplete="off">' if self.code_admin else ""
            gestion = (f'<div id="pj" hidden data-confirmer="{p["confirmer"]}"><p id="pje" hidden>{p["actif"]}</p><button id="pjo" type="button">{p["ouvrir"]}</button>'
                       f'<div id="pjg">{admin}<button id="pjs" type="button">{p["supprimer"]}</button></div></div>')
        page = page.replace("__FP__", "" if not noms else (
            f'<details class="carte" open id="fp" data-onglet="{x["titre"]}"><summary>{x["titre"]}</summary>'
            f'<button id="fo" type="button">{y["arborescence"]}</button>'
            + ("" if not self.canal else f'<button id="bo" type="button">{html.escape(self.textes["bac_titre"])}</button>') +
            f'<button id="fu" type="button" hidden>{x["mettre_a_jour"]}</button><div id="vo" hidden></div>'
            f'<aside id="sb" aria-label="{y["arborescence"]}"><button id="sx" type="button">✕ {y["fermer"]}</button>'
            f'<label for="fq">{x["projet"]}</label><select id="fq">{"" if len(noms) == 1 else f"<option value={chr(34) * 2}>{choix}</option>"}{options}</select>'
            f'{gestion}'
            f'<div id="fn" hidden><p><b id="fd"></b></p>'
            f'<button id="fb" type="button">{x["importer"]}</button><div id="fl"></div></div></aside>'
            + ("" if not self.canal else
               f'<dialog id="bd" aria-label="{html.escape(self.textes["bac_titre"])}"><button id="bx" type="button">✕ {y["fermer"]}</button>'
               f'<select aria-label="{x["projet"]}"></select>'
               f'<details id="bc" open><summary>{html.escape(self.textes["bac_titre"])}</summary>'
               f'<div id="bl"></div><button id="ba" type="button" hidden>{html.escape(self.textes["bac_ajouter"])}</button><input id="bi" type="file" multiple hidden></details></dialog>') +
            f'<div id="fz" hidden><div class="tf"><p><b id="ft"></b></p><div class="coin">'
            f'<button id="fa" type="button" aria-expanded="false" aria-controls="fm" aria-label="{y["actions"]}" title="{y["actions"]}">⋮</button><div class="menu" id="fm"><div>'
            f'<button id="fex" type="button" hidden>{html.escape(self.textes["canal_executer"])}</button><button id="fbc" type="button" hidden>{html.escape(self.textes["bac_ranger"])}</button><button id="fia" type="button" hidden>{x["ia"]}</button><button id="fcp" type="button">{x["copier"]}</button>'
            f'<button id="fdl" type="button">{x["telecharger"]}</button><button id="frp" type="button">{x["remplacer"]}</button><button id="frn" type="button">{x["renommer"]}</button><button id="fsu" type="button">{x["supprimer"]}</button><button id="fx" type="button">{y["fermer"]}</button></div></div></div></div>'
            '<div class="actions"><button type="button" class="zm" data-d="-2">A−</button><button type="button" class="zm" data-d="2">A+</button></div><pre id="fe" tabindex="0"></pre></div>'
            '<input id="fi" type="file" multiple hidden><input id="fr" type="file" hidden></details>'
        ))
        for cle in ("log", "log_vider", "titre", "code", "choisir", "envoyer", "telecharger", "afficher", "menu", "voir_code", "masquer_code"):
            page = page.replace(f"__{cle.upper()}__", html.escape(self.textes[cle]))
        js = json.dumps({**{k: v for k, v in self.textes.items() if k.startswith("param_")}, **{k: v for k, v in self.textes.items() if k.startswith("bac_")}, "profil_ok": self.textes["profil_ok"], "profil_refus": self.textes["profil_refus"], "param_fermer": self.textes["fermer"], **{k: self.textes[k] for k in ("otp_titre", "otp_valider", "otp_faux", "attente", "traitement", "reste", "recu", "refus", "occupe", "echec", "projets", "bac", "vide", "voir_code", "maj_analyse", "maj_illisible", "maj_choisir", "maj_choisir_cible", "maj_vide",
                                                    "maj_cours", "maj_identiques", "maj_examen", "maj_nouveaux", "maj_modifies", "maj_rien", "maj_valider", "maj_annuler", "maj_ecrits", "maj_supprimes", "maj_commit",
                                                    "hors_ligne", "git_cours", "git_ok", "git_choisir", "serena_redemarre", "serena_maj", "serena_admin_seul", "depot_confirmer", "depot_public",
                                                    "installer_cours", "installer_ok", "installer_non_expose",
                                                    "creer_cours", "creer_ok", "creer_non_expose", "compte", "fermer", "liberer", "autres_adresses",
                                                    *(k for k in self.textes if k.startswith(("fp_", "ia_", "canal_", "bac_", "notif_", "inv_", "majg_"))))}}).replace("<", "\\u003c")
        page = page.replace("__LOGO__", '<img src="/logo.png" alt="Serena">' if LOGO.is_file() else "")
        if not self.code.isdigit():
            page = page.replace(' inputmode="numeric" maxlength="__LONGUEUR__"', ' autocapitalize="none" spellcheck="false" maxlength="__LONGUEUR__"')
        page = page.replace("__LONGUEUR__", str(len(self.code)))
        return page.replace("__JS__", js)

    def _bloc_maj_depot(self) -> str:
        """Carte « Mettre à jour depuis un dépôt Git » de l'onglet Git ; le projet est celui choisi en tête d'onglet."""
        try:
            try:
                from .maj_depot import reglages
            except ImportError:
                from maj_depot import reglages
            url, branche = reglages()
        except Exception as exc:
            self.sur_erreur(exc)
            url = branche = ""
        x = {k: html.escape(self.textes["majg_" + k]) for k in ("titre", "url", "branche", "analyser", "appliquer")}
        return (f'<details class="carte" name="git"><summary>{x["titre"]}</summary>'
                f'<label for="mgu">{x["url"]}</label><input id="mgu" value="{html.escape(url)}" autocomplete="off" autocapitalize="none">'
                f'<label for="mgb">{x["branche"]}</label><input id="mgb" value="{html.escape(branche)}" autocomplete="off" autocapitalize="none">'
                f'<button id="mga" type="button">{x["analyser"]}</button><div id="mgr"></div>'
                f'<button id="mgm" type="button" hidden>{x["appliquer"]}</button></details>')

    def exposer_projets(self, attente: float = 0):
        """Tout dossier de `projets` sans ZIP est exporté, en tâche de fond (au plus `attente` secondes d'attente).
        Le ZIP n'est fait qu'une fois ici : chaque téléchargement le refabrique."""
        if not self.tous_projets or self.projets is None or "projets" not in self.partages:
            return
        with self._verrou_exposition:
            if self._exposition is None or not self._exposition.is_alive():
                self._exposition = threading.Thread(target=self._exporter_manquants, daemon=True)
                self._exposition.start()
            fil = self._exposition
        fil.join(attente)

    def _exporter_manquants(self):
        try:
            dossier = self.partages["projets"]
            exportes = {_origine_zip(dossier / n) for n, _t in lister(dossier) if n.endswith(".zip")}
            for projet in sorted(Path(self.projets).iterdir()):
                racine = str(projet.resolve())
                if projet.name.startswith(".") or not projet.is_dir() or racine in exportes | self._sans_export or racine in set(self.exclus()):
                    continue
                try:
                    exporter_projet(racine, dossier)
                except Exception as exc:      # un projet illisible n'empêche pas les autres
                    self._sans_export.add(racine)
                    self.sur_erreur(exc)
        except OSError as exc:
            self.sur_erreur(exc)

    def demarrer(self):
        threading.Thread(target=self._http.serve_forever, daemon=True).start()
        self.exposer_projets()

    def fermer(self):
        self._http.server_close()      # jamais démarré : libère seulement le port

    def arreter(self):
        self._http.shutdown()
        self._http.server_close()
